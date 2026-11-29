# syntax=docker/dockerfile:1.7
#
# CPU image: multi-arch linux/amd64 + linux/arm64.
#   amd64  — Torchbase (Python 3.12, Torch 2.5.1+cpu) + heavy ML/DSP stack
#   arm64  — same Python/Torch versions from slim-bookworm (Torchbase is
#            amd64-only); aarch64 wheels report version 2.5.1 (no +cpu)
#
# Note on GPL: matchering and pedalboard are GPL v3. This image is for
# self-hosted / internal use. If you distribute the image as a product,
# GPL compliance review is required.
#
# Supply chain:
#   - Lightweight runtime deps exported with `uv export --frozen --no-dev`
#     against uv.lock — uv verifies sdist/wheel hashes from the lockfile.
#   - Heavy ML/DSP deps installed via `uv pip install --require-hashes -r
#     requirements-heavy-cpu.txt` (amd64) or
#     requirements-heavy-cpu-arm64.txt (arm64) — hashes pinned via
#     scripts/compile_heavy_deps.sh.

ARG TORCHBASE_IMAGE=psyb0t/torchbase:py3.12-torch2.5.1-v0.1.1-cpu@sha256:805f9ea0ad6a815b144e5d110cc762bd4e976e5ba1f6682ea347a485db0d7b37
# Same slim-bookworm digest Torchbase uses as its CPU runtime (tuples.json).
ARG ARM64_BASE_IMAGE=python:3.12-slim-bookworm@sha256:d193c6f51a7dbd10395d6328de3a7edb0516fb0608ca138036576f574c3e07d2
# Do not declare ARG TARGETARCH here — an empty declaration shadows BuildKit's
# automatic platform ARG and breaks `FROM base-${TARGETARCH}`.

FROM ${TORCHBASE_IMAGE} AS base-amd64

FROM ${ARM64_BASE_IMAGE} AS base-arm64
USER root
# Mirror Torchbase layout: venv at /opt/torch-venv, non-root uid 1000.
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3-venv \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/torch-venv \
    && groupadd --gid 1000 app \
    && useradd --uid 1000 --gid 1000 --create-home --home-dir /home/app app

FROM base-${TARGETARCH} AS dependencies

# Re-declare after FROM so RUN layers can branch on arch.
ARG TARGETARCH

USER root

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/torch-venv \
    VIRTUAL_ENV=/opt/torch-venv \
    PATH="/opt/torch-venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
        git \
        ffmpeg sox libsndfile1 libgomp1 libatomic1 \
        fluidsynth fluid-soundfont-gm libchromaprint-tools \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.11.15@sha256:e590846f4776907b254ac0f44b5b380347af5d90d668138ca7938d1b0c2f98d3 /uv /usr/local/bin/uv

WORKDIR /app

# 1) Lightweight runtime deps from the lockfile. Frozen install fails if
#    uv.lock is out of date relative to pyproject.toml.
#    amd64 Torchbase already has Torch; arm64 gets Torch in the heavy layer.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv export --frozen --no-dev --group build --no-emit-project --format requirements.txt --output-file /tmp/runtime-requirements.txt \
    && uv pip install --python /opt/torch-venv/bin/python --require-hashes -r /tmp/runtime-requirements.txt \
    && if [ "$TARGETARCH" = "amd64" ]; then \
         python -c "import torch; assert torch.__version__ == '2.5.1+cpu', torch.__version__"; \
       fi

# Bookworm apt cargo is too old for sphn's Cargo.lock v4 (demucs v4.1.0).
# sphn ships manylinux x86_64 wheels but not linux/aarch64, so arm64 builds
# the sdist with maturin and needs a current Rust toolchain plus system Opus
# (audiopus_sys otherwise builds a vendored Opus whose CMakeLists requires
# CMake < 3.5, which modern CMake rejects).
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential curl pkg-config libopus-dev \
    && curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \
         | sh -s -- -y --default-toolchain 1.85.0 --profile minimal \
    && rm -rf /var/lib/apt/lists/*
ENV PATH="/root/.cargo/bin:${PATH}"

# 2) Heavy ML / DSP deps — CPU torch for demucs, hash-locked requirements.
#    See scripts/heavy-deps-cpu.in / heavy-deps-cpu-arm64.in. Pins/licenses:
#    demucs v4.1.0 from https://github.com/adefossez/demucs (MIT; VCS, installed
#    after the hashed set), matchering 2.0.6 (GPL v3), pedalboard 0.9.20 (GPL v3),
#    pyloudnorm 0.1.1 (MIT), librosa 0.10.2 (ISC), sox 1.4.1 (BSD-3),
#    torch/torchaudio 2.5.1(+cpu on amd64), numpy 2.1.3,
#    soundfile 0.12.1, huggingface-hub 0.34.6.
COPY requirements-heavy-cpu.txt requirements-heavy-cpu-arm64.txt ./
# deepfilternet==0.5.6 declares numpy<2.0 (overly conservative; works fine
# with 2.x). Extract the full numpy block (with hashes) from the requirements
# file and pass it as --override so uv accepts the constraint conflict.
# Tensorflow exclusion prevents resolution of basic-pitch's optional dep.
# Demucs is pinned to the adefossez GitHub tag; VCS lines have no wheel hash,
# so strip them before --require-hashes and install from git afterward.
RUN --mount=type=cache,target=/root/.cache/uv \
    HEAVY_REQ=requirements-heavy-cpu.txt; \
    if [ "$TARGETARCH" = "arm64" ]; then HEAVY_REQ=requirements-heavy-cpu-arm64.txt; fi; \
    python3 -c "import re,sys; txt=open(sys.argv[1]).read(); m=re.search(r'(numpy==[\d.]+(?:\s*\\\\\n\s+--hash=sha256:[a-f0-9]+)+)', txt); open('/tmp/np-override.txt','w').write(m.group(1).rstrip(' \\\\\n')+'\ntensorflow ; sys_platform == \"never\"\ntensorflow-cpu ; sys_platform == \"never\"\n') if m else sys.exit('numpy block not found')" "$HEAVY_REQ" && \
    grep -vE '^demucs @ git\+' "$HEAVY_REQ" > /tmp/heavy-hashed.txt && \
    uv pip install --python /opt/torch-venv/bin/python --no-config \
        --extra-index-url https://download.pytorch.org/whl/cpu \
        --index-strategy unsafe-best-match \
        --require-hashes \
        --override /tmp/np-override.txt \
        -r /tmp/heavy-hashed.txt \
    && uv pip install --python /opt/torch-venv/bin/python --no-config \
        "demucs @ git+https://github.com/adefossez/demucs.git@v4.1.0" \
    && python -c "import torch, torchaudio, demucs; assert torch.__version__ in ('2.5.1+cpu', '2.5.1'), torch.__version__; assert torchaudio.__version__ in ('2.5.1+cpu', '2.5.1'), torchaudio.__version__; assert demucs.__version__ == '4.1.0', demucs.__version__"

RUN apt-get purge -y --auto-remove build-essential curl pkg-config \
    && rm -rf /root/.cargo /root/.rustup /root/.cache /tmp/np-override.txt /tmp/heavy-hashed.txt
# Keep libopus0 (shared lib) for runtime; drop -dev headers after the build.
RUN apt-get purge -y --auto-remove libopus-dev \
    && apt-get update && apt-get install -y --no-install-recommends libopus0 \
    && rm -rf /var/lib/apt/lists/*

# -----------------------------------------------------------------------------
FROM dependencies AS runtime

# MCP Registry ownership label — required for io.github.psyb0t/audiolla publishing.
LABEL io.modelcontextprotocol.server.name="io.github.psyb0t/audiolla"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/torch-venv/bin:$PATH" \
    VIRTUAL_ENV=/opt/torch-venv \
    PYTHONPATH=/app/src \
    TZ=UTC \
    AUDIOLLA_DEVICE=cpu \
    AUDIOLLA_ENGINES_FILE=/app/engines.json \
    AUDIOLLA_DATA_DIR=/data \
    AUDIOLLA_SOUNDFONT=/usr/share/sounds/sf2/FluidR3_GM.sf2 \
    HF_HOME=/data/hf \
    HF_HUB_OFFLINE=0

RUN mkdir -p /data && chown 1000:1000 /data

WORKDIR /app

COPY --chown=1000:1000 src ./src
COPY --chown=1000:1000 pyproject.toml ./
RUN uv pip install --python /opt/torch-venv/bin/python --no-deps --no-build-isolation .
COPY --chown=1000:1000 engines-cpu.json /app/engines.json
COPY --chown=1000:1000 openapi.yaml /app/openapi.yaml
COPY --chown=1000:1000 presets /app/presets
COPY --chown=1000:1000 entrypoint.sh /usr/local/bin/audiolla-entrypoint
RUN chmod +x /usr/local/bin/audiolla-entrypoint

USER 1000:1000

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz').status==200 else 1)" || exit 1

ENTRYPOINT ["/usr/local/bin/audiolla-entrypoint"]
