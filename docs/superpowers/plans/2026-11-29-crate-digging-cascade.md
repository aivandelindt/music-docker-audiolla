# Crate-digging Cascade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship studio-faithful Sanes Medicine 3-stage UVR5 stem cascade as `POST /v1/audio/crate-dig`, multi-artifact preset `crate-digging`, and MCP `crate_dig`.

**Architecture:** New `ensemble.py` averages multiple separation engines; `drum_debleed.py` does Stage-3 cross-band + Wiener projection; `cascade.py` runs the fixed stage graph and packs an `ArtifactBundle` (folder or zip). REST, preset, and MCP all call the same runner. New UVR registry slugs reuse `uvr_separator`; Stage 2 also uses existing `htdemucs_ft`.

**Tech Stack:** FastAPI, OpenAPI → Pydantic (`make generate`), `audio-separator` / Demucs engines, numpy/scipy DSP, YAML presets, FastMCP, pytest (offline stubs).

**Spec:** `docs/superpowers/specs/2026-11-29-crate-digging-cascade-design.md`

## Global Constraints

- Spec-first: edit `openapi.yaml`, then `make generate`, then handlers (API1–API6). Never hand-edit `_generated.py`.
- `server.py` must NOT add `from __future__ import annotations`.
- Missing engine slug → 404 `"<slug> engine not configured"` (not 503).
- Weights never committed; UVR models download into `AUDIOLLA_UVR_MODELS_DIR` on first use (ENG6).
- CUDA preferred; CPU allowed when slug present. `htdemucs_ft` stays CUDA-only / absent from `engines-cpu.json` → Stage 2 404 on CPU images until that slug exists (do not silently substitute).
- Stem files always WAV pcm_f32le. Bundle product is folder or zip.
- No inline imports except documented circular-import cases; prefer top-of-file imports.
- Follow `.agents/rules/` for api-contract, engines, mcp, testing, docs-and-releases.
- Do not edit the plan file's checkbox state unless executing; implementers tick steps as they go.

## File map

| Path | Responsibility |
| --- | --- |
| `openapi.yaml` + `src/audiolla/schema/_generated.py` | `AudioCrateDigRequest`, `ArtifactBundle`, `ArtifactEntry`, path `/v1/audio/crate-dig` |
| `src/audiolla/schema/__init__.py` | Re-export new models if needed (alias subclass pattern) |
| `engines.json`, `engines-cpu.json` | 10 new UVR slugs (+ Stage 2 uses existing `htdemucs_ft` on CUDA) |
| `src/audiolla/ensemble.py` | `average_stem_dicts`, `EnsembleSeparator.separate` |
| `src/audiolla/drum_debleed.py` | Cross-band transfer + Wiener projection |
| `src/audiolla/cascade.py` | Stage graph, packaging, `run_crate_dig` |
| `src/audiolla/presets.py` | `kind: multi_artifact`, `runner` field |
| `presets/crate-digging.yaml` | Curated multi-artifact preset |
| `src/audiolla/server.py` | Handler, catalog, preset branch for multi-artifact |
| `src/audiolla/mcp_server.py` | `crate_dig` tool |
| `tests/test_ensemble.py`, `tests/test_drum_debleed.py`, `tests/test_cascade.py`, `tests/test_presets.py` (extend), `tests/test_server_new_endpoints.py` (extend) |
| `docs/engines.md`, stem/workflow guide, `CHANGELOG.md`, README counts, `.agents/skills/audiolla/` | DOC2 |

Exact HuggingFace / UVR model filenames (lock these in registry `model` fields):

| Slug | Model filename (UVR download name) |
| --- | --- |
| `uvr-bs-roformer-viperx-1297` | Use audio-separator name for BS-Roformer-Viperx-1297 (verify against audio-separator model list at implement time; common: `model_bs_roformer_ep_317_sdr_12.9755.ckpt` is existing vocal — Viperx-1297 may differ; **confirm exact string from UVR Download Center / HF before commit**) |
| `uvr-mb-roformer-inst-v1-e` | MelBand Roformer Inst V1 E (unwa) — confirm exact `.ckpt` name |
| `uvr-mb-roformer-inst-v2` | MelBand Roformer Inst V2 — confirm |
| `uvr-mb-roformer-instvoc-duality-v2` | MelBand Roformer InstVoc Duality V2 — confirm |
| `uvr-scnet-xl-zfturbo` | 4S-SCNet-XL-ZFTurbo — confirm |
| `uvr-scnet-large-starrytong` | 4S-SCNet-Large-Starrytong — confirm |
| `uvr-scnet-large` | 4S-SCNet-Large — confirm |
| `uvr-drumsep-bs-roformer-5s` | DrumSep BS-Roformer 5S (`drumsep_1.3`) — confirm |
| `uvr-drumsep-ht-roformer-6s` | DrumSep HT-Roformer 6S — confirm |
| `uvr-drumsep-aufr33-jarredou` | MDX23C DrumSep Aufr33-Jarredou — confirm |

**Implementation gate:** Task 4 includes a verification step that records the exact filenames that `audio-separator` accepts; do not invent filenames.

Canonical stem names used everywhere after normalize:

`Vocals`, `Instrumental`, `Drums`, `No Drums`, `Kick`, `Snare`, `Hh`, `Cymbals`, `Toms`, `Ride`, `Crash`

---

### Task 1: OpenAPI contract + generate

**Files:**
- Modify: `openapi.yaml`
- Regenerate: `src/audiolla/schema/_generated.py` via `make generate`
- Modify: `src/audiolla/schema/__init__.py` only if alias subclass needed for FastAPI body detection
- Test: `make generate` clean + import check

**Interfaces:**
- Produces: `AudioCrateDigRequest`, `ArtifactEntry`, `ArtifactBundleResponse` (names may match OpenAPI `title`s)

- [ ] **Step 1: Add schemas under `components/schemas` in `openapi.yaml`**

Add (near other audio request schemas):

```yaml
    ArtifactEntry:
      type: object
      required: [name, path]
      properties:
        name:
          type: string
          description: Logical stem id (e.g. vocals, no_drums, kick).
        path:
          type: string
          description: Relative staging path under FILES_DIR.

    ArtifactBundleResponse:
      type: object
      required: [artifacts]
      properties:
        artifacts:
          type: array
          items: { $ref: "#/components/schemas/ArtifactEntry" }
        bundle_path:
          type: string
          nullable: true
          description: Staging directory prefix when output is a folder.
        bundle_zip:
          type: string
          nullable: true
          description: Staging path of the zip when output_path ends in .zip.
        folder_name:
          type: string
          nullable: true

    AudioCrateDigRequest:
      allOf:
        - $ref: "#/components/schemas/BaseAudioInputRequest"
        - $ref: "#/components/schemas/BaseAudioOutputRequest"
        - type: object
          properties:
            folder_name:
              type: string
              nullable: true
              description: >
                Name of the per-song archive folder (default: input basename
                without extension).
            include_intermediates:
              type: boolean
              default: false
              description: >
                When true, also write Intermediate_Stages_Individual_Models/
                with per-model stage outputs.
```

- [ ] **Step 2: Add path `POST /v1/audio/crate-dig`**

Document 200 JSON (`ArtifactBundleResponse`), 202 job, 400, 404, 422. Example body with `file_path` + `output_path: digs/song.zip` and `async_job: true`.

- [ ] **Step 3: Generate models**

Run: `make generate`  
Expected: `src/audiolla/schema/_generated.py` updates; no manual edits.

- [ ] **Step 4: Re-export if required**

If FastAPI needs a concrete subclass for body detection, add empty subclass in `schema/__init__.py` following existing alias pattern for `AudioSeparateRequest`.

- [ ] **Step 5: Commit**

```bash
git add openapi.yaml src/audiolla/schema/_generated.py src/audiolla/schema/__init__.py
git commit -m "$(cat <<'EOF'
Add OpenAPI contract for crate-dig artifact bundles.

EOF
)"
```

---

### Task 2: Ensemble averaging (TDD)

**Files:**
- Create: `src/audiolla/ensemble.py`
- Create: `tests/test_ensemble.py`

**Interfaces:**
- Produces:
  - `normalize_stem_name(name: str) -> str`
  - `decode_wav_bytes(raw: bytes) -> tuple[np.ndarray, int]`  # shape (n, ch), sr
  - `encode_wav_f32(audio: np.ndarray, sr: int) -> bytes`
  - `average_stem_dicts(members: list[dict[str, bytes]], *, required_stems: list[str] | None = None) -> dict[str, bytes]`
  - `class EnsembleSeparator` with  
    `async def separate(self, engines: dict[str, Any], slugs: list[str], raw: bytes, filename: str, *, stems: list[str] | None = None, output_format: str = "wav") -> dict[str, bytes]`  
    Missing slug raises a small error type that handlers map to 404 (e.g. `MissingEngineError(slug)`).

- [ ] **Step 1: Write failing tests**

```python
# tests/test_ensemble.py
from __future__ import annotations

import io
import numpy as np
import soundfile as sf
import pytest

from audiolla.ensemble import (
    average_stem_dicts,
    normalize_stem_name,
    encode_wav_f32,
    EnsembleSeparator,
    MissingEngineError,
)


def _wav(seconds: float = 0.1, freq: float = 440.0, amp: float = 0.5) -> bytes:
    sr = 44100
    t = np.linspace(0, seconds, int(sr * seconds), endpoint=False)
    mono = (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)
    stereo = np.stack([mono, mono], axis=1)
    buf = io.BytesIO()
    sf.write(buf, stereo, sr, format="WAV", subtype="FLOAT")
    return buf.getvalue()


def test_normalize_stem_name_maps_common_aliases():
    assert normalize_stem_name("vocals") == "Vocals"
    assert normalize_stem_name("No Drums") == "No Drums"
    assert normalize_stem_name("hh") == "Hh"


def test_average_stem_dicts_averages_matching_stems():
    a = {"Vocals": _wav(amp=0.4), "Instrumental": _wav(amp=0.2)}
    b = {"Vocals": _wav(amp=0.6), "Instrumental": _wav(amp=0.4)}
    out = average_stem_dicts([a, b], required_stems=["Vocals", "Instrumental"])
    assert set(out) == {"Vocals", "Instrumental"}
    # Vocals amp should land near 0.5 (average of 0.4 and 0.6)
    audio, sr = sf.read(io.BytesIO(out["Vocals"]), dtype="float32")
    assert abs(float(np.max(np.abs(audio))) - 0.5) < 0.05


@pytest.mark.asyncio
async def test_ensemble_separator_404_on_missing_slug():
    ens = EnsembleSeparator()
    with pytest.raises(MissingEngineError) as ei:
        await ens.separate({}, ["uvr-missing"], b"x", "a.wav")
    assert ei.value.slug == "uvr-missing"
```

- [ ] **Step 2: Run tests — expect FAIL**

Run: `make test-unit` is heavy; prefer  
`docker`-backed target or:  
`make shell` then `pytest tests/test_ensemble.py -v`  
Expected: import errors / missing module.

- [ ] **Step 3: Implement `src/audiolla/ensemble.py`**

Minimal behaviour:

- `normalize_stem_name`: casefold map for known aliases; else title-case first letter of known set; pass through if already canonical.
- Decode member WAVs with soundfile; truncate/pad to min length across members for each stem; mean axis=0; encode FLOAT WAV.
- `EnsembleSeparator.separate`: for each slug, `eng = engines.get(slug)`; if None raise `MissingEngineError(slug)`; require `hasattr(eng, "separate")`; `await eng.separate(...)`; normalize keys; then `average_stem_dicts`.

- [ ] **Step 4: Run tests — expect PASS**

Run: `pytest tests/test_ensemble.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/audiolla/ensemble.py tests/test_ensemble.py
git commit -m "$(cat <<'EOF'
Add ensemble stem averaging for multi-model separation.

EOF
)"
```

---

### Task 3: Stage-2 subtract helper + Stage-3 de-bleed (TDD)

**Files:**
- Create: `src/audiolla/drum_debleed.py`
- Create: `tests/test_drum_debleed.py`
- Optionally put `subtractive_complement` in `ensemble.py` or `cascade.py` — prefer `cascade.py` helper used by Stage 2: `no_drums_bytes = subtract_waveforms(instrumental, drums)`.

**Interfaces:**
- Produces:
  - `subtract_waveforms(minuend: bytes, subtrahend: bytes) -> bytes`  # float32 WAV
  - `debleed_kit_stems(kit: dict[str, bytes], drums_ref: bytes) -> dict[str, bytes]`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_drum_debleed.py
from __future__ import annotations

import io
import numpy as np
import soundfile as sf
import pytest

from audiolla.cascade import subtract_waveforms  # or ensemble if placed there
from audiolla.drum_debleed import debleed_kit_stems


def _tone(freq: float, amp: float = 0.5, seconds: float = 0.2) -> bytes:
    sr = 44100
    t = np.linspace(0, seconds, int(sr * seconds), endpoint=False)
    mono = (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)
    stereo = np.stack([mono, mono], axis=1)
    buf = io.BytesIO()
    sf.write(buf, stereo, sr, format="WAV", subtype="FLOAT")
    return buf.getvalue()


def test_subtract_waveforms_removes_matching_content():
    a = _tone(100.0, amp=0.5)
    b = _tone(100.0, amp=0.5)
    out = subtract_waveforms(a, b)
    audio, _ = sf.read(io.BytesIO(out), dtype="float32")
    assert float(np.max(np.abs(audio))) < 1e-3


def test_debleed_wiener_sum_near_reference():
    # Synthetic: kick-ish low + snare-ish mid in reference; imperfect split in kit
    sr = 44100
    n = sr // 5
    t = np.linspace(0, 0.2, n, endpoint=False)
    kick = (0.6 * np.sin(2 * np.pi * 60 * t)).astype(np.float32)
    snare = (0.4 * np.sin(2 * np.pi * 200 * t)).astype(np.float32)
    ref = np.stack([kick + snare, kick + snare], axis=1)
    # Bleed: snare track has some kick low end
    kit_kick = np.stack([kick * 0.85, kick * 0.85], axis=1)
    kit_snare = np.stack([snare + kick * 0.15, snare + kick * 0.15], axis=1)

    def enc(x: np.ndarray) -> bytes:
        buf = io.BytesIO()
        sf.write(buf, x, sr, format="WAV", subtype="FLOAT")
        return buf.getvalue()

    out = debleed_kit_stems(
        {"Kick": enc(kit_kick), "Snare": enc(kit_snare)},
        enc(ref),
    )
    summed = None
    for raw in out.values():
        a, _ = sf.read(io.BytesIO(raw), dtype="float32")
        summed = a if summed is None else summed + a
    err = float(np.sqrt(np.mean((summed - ref) ** 2)))
    assert err < 0.05
```

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement DSP**

`debleed_kit_stems` algorithm (v1, matches spec bands):

1. Decode all stems + reference to float32, align to min length.
2. Build soft masks from short-time energy per stem (frame RMS).
3. Kick-dominant frames: for bands ~140 Hz–8.5 kHz, transfer energy from Snare/Hh into Kick (add delta to Kick, subtract from donors).
4. Snare-dominant frames: for bands ~55–185 Hz, keep energy in Snare vs Kick.
5. Stack kit stems; Wiener-scale each frame/bin (or time-domain gain per channel) so `sum(stems) ≈ drums_ref` (minimize `||sum - ref||` with non-negative projection / least-squares gains).
6. Re-encode FLOAT WAV; preserve keys present in input (Ride/Crash optional).

Use numpy; scipy.signal.stft/istft if already a project dependency via scipy (librosa stack). Prefer scipy already pulled by heavy deps; for **unit tests in Dockerfile.dev**, ensure tests only need packages available in the light test env — if scipy is missing from `Dockerfile.dev`, implement with numpy FFT only or add scipy to light test deps only if already present. Check `Dockerfile.dev` / `pyproject.toml` before choosing; audiolla unit tests already use librosa paths in some modules — follow whatever `tests/test_audio.py` imports.

- [ ] **Step 4: Tests PASS**

- [ ] **Step 5: Commit**

```bash
git add src/audiolla/drum_debleed.py src/audiolla/cascade.py tests/test_drum_debleed.py
git commit -m "$(cat <<'EOF'
Add subtractive No-Drums helper and Stage-3 drum de-bleed DSP.

EOF
)"
```

(If `cascade.py` does not exist yet, put `subtract_waveforms` in `ensemble.py` for this task and move in Task 5 — prefer creating a thin `cascade.py` with just the helper.)

---

### Task 4: Registry engine entries

**Files:**
- Modify: `engines.json`
- Modify: `engines-cpu.json` (all 10 UVR slugs that run on CPU; do **not** add `htdemucs_ft`)
- Modify: `docs/engines.md` (engine list)
- Test: load_registry unit coverage in `tests/test_config.py` if patterns exist; else smoke import

**Interfaces:**
- Produces: slugs listed in the File map table, each `"executor": "uvr_separator"` with `model`, `stems` arrays matching UVR output tags.

- [ ] **Step 1: Verify exact model filenames**

Run a short research step against audio-separator’s known model list / HF paths cited in `UVR5/workflow.md`. Record the exact `model` string for each slug in the PR description / commit body. If a model is not downloadable via audio-separator’s default downloader, document the required filename in `UVR_MODELS_DIR` and still register that filename (same pattern as existing UVR engines).

- [ ] **Step 2: Add entries to both registries**

Example shape:

```json
"uvr-drumsep-bs-roformer-5s": {
  "executor": "uvr_separator",
  "model": "<exact-filename>",
  "stems": ["Kick", "Snare", "Hh", "Cymbals", "Toms"],
  "description": "DrumSep BS-Roformer 5S — kit stems for crate-dig Stage 3"
}
```

Stage 1 stems: `["Vocals", "Instrumental"]`.  
Stage 2 SCNet: `["Drums", "Bass", "Other", "Vocals"]` or whatever the model emits — cascade will request/normalize to `Drums` and compute `No Drums` via subtract from Stage-1 Instrumental (not from model’s “No Drums” if absent).

- [ ] **Step 3: Confirm `load_registry()` accepts entries**

Run: `python -c "from audiolla.config import load_registry; ..."` inside dev container with `AUDIOLLA_ENGINES_FILE` pointing at the edited file, or unit test that parses JSON.

- [ ] **Step 4: Update `docs/engines.md` counts/lists**

- [ ] **Step 5: Commit**

```bash
git add engines.json engines-cpu.json docs/engines.md
git commit -m "$(cat <<'EOF'
Register UVR Roformer/SCNet/DrumSep engines for crate-dig cascade.

EOF
)"
```

---

### Task 5: CascadeRunner + artifact packaging (TDD)

**Files:**
- Create/expand: `src/audiolla/cascade.py`
- Create: `tests/test_cascade.py`

**Interfaces:**
- Consumes: `EnsembleSeparator`, `subtract_waveforms`, `debleed_kit_stems`, engine dict
- Produces:
  - `STAGE1_SLUGS`, `STAGE2_SLUGS`, `STAGE3_SLUGS` constants
  - `@dataclass ArtifactEntry: name: str; path: str`
  - `@dataclass ArtifactBundle: artifacts: list[ArtifactEntry]; bundle_path: str | None; bundle_zip: str | None; folder_name: str; files: dict[str, bytes]`  
    (`files` is in-memory map of relative path → bytes before write)
  - `async def run_crate_dig(engines, raw, filename, *, folder_name: str | None = None, include_intermediates: bool = False) -> ArtifactBundle`

Stage constants:

```python
STAGE1_SLUGS = [
    "uvr-bs-roformer-viperx-1297",
    "uvr-mb-roformer-inst-v1-e",
    "uvr-mb-roformer-inst-v2",
    "uvr-mb-roformer-instvoc-duality-v2",
]
STAGE2_SLUGS = [
    "uvr-scnet-xl-zfturbo",
    "uvr-scnet-large-starrytong",
    "uvr-scnet-large",
    "htdemucs_ft",
]
STAGE3_SLUGS = [
    "uvr-drumsep-bs-roformer-5s",
    "uvr-drumsep-ht-roformer-6s",
    "uvr-drumsep-aufr33-jarredou",
]
```

Flow:

1. Stage1 ensemble → Vocals, Instrumental  
2. Stage2 ensemble on Instrumental → get Drums (from ensemble; for Demucs member map `drums`→`Drums`); `No Drums = subtract(Instrumental, Drums)`  
3. Stage3 ensemble on Drums → kit stems; `debleed_kit_stems(kit, Drums)`  
4. Build `files` dict with archive names from workflow.md (`01_Vocals.wav` … or `Song (Vocals).wav` — pick one scheme and document; recommend `{folder}/Vocals.wav`, `{folder}/Instrumental.wav`, `{folder}/No Drums.wav`, `{folder}/Drums.wav`, `{folder}/Kick.wav`, …)  
5. If `include_intermediates`, also store per-model outputs under `{folder}/Intermediate_Stages_Individual_Models/`

- [ ] **Step 1: Write failing tests with stub engines**

```python
class StubSep:
    def __init__(self, stems: dict[str, bytes]):
        self._stems = stems
    async def separate(self, raw, filename, stems=None, output_format="wav"):
        return dict(self._stems)

@pytest.mark.asyncio
async def test_run_crate_dig_layout_with_stubs():
    # Build engines dict covering all STAGE*_SLUGS with StubSep returning
    # coherent synthetic WAVs; assert artifact names and No Drums ≈ Instrumental - Drums
    ...
```

- [ ] **Step 2: Implement `run_crate_dig`**

Raise `MissingEngineError` if any required slug missing (including `htdemucs_ft` on CPU).

- [ ] **Step 3: Packaging helpers**

```python
def bundle_to_zip_bytes(bundle: ArtifactBundle) -> bytes:
    # zip members = relative paths inside folder_name/
    ...

def write_bundle_to_staging(bundle: ArtifactBundle, output_path: str) -> ArtifactBundle:
    # If output_path endswith .zip → write zip via files.sanitize_path + atomic write
    # Else treat as directory prefix under FILES_DIR; write each file
    # Return bundle with paths filled
```

Use existing `audiolla.files` sanitize/atomic write patterns (see `output_writer.py` / `files.py`).

- [ ] **Step 4: Tests PASS**

- [ ] **Step 5: Commit**

```bash
git add src/audiolla/cascade.py tests/test_cascade.py
git commit -m "$(cat <<'EOF'
Add crate-dig cascade runner and artifact packaging.

EOF
)"
```

---

### Task 6: REST handler + catalog

**Files:**
- Modify: `src/audiolla/server.py` (handler + `_CATALOG_GROUPS`; no `from __future__`)
- Extend: `tests/test_server_new_endpoints.py` (or new `tests/test_crate_dig.py` with TestClient + monkeypatched engines)

**Interfaces:**
- Consumes: `AudioCrateDigRequest`, `run_crate_dig`, `write_bundle_to_staging`
- Produces: `POST /v1/audio/crate-dig` returning JSON ArtifactBundle (200) or 202 job

- [ ] **Step 1: Write failing API test**

Use FastAPI TestClient pattern from existing server tests: monkeypatch `ENGINES` / cascade to stubs; POST JSON; assert 200 + artifacts list; assert 404 when a stage slug removed.

- [ ] **Step 2: Implement handler**

Pattern:

```python
@app.post("/v1/audio/crate-dig")
async def audio_crate_dig(req: AudioCrateDigRequest) -> Response:
    validate_input_xor(...)
    validate_output_xor(...)
    raw, filename = await resolve_input(...)
    # For zip outputs, media_type application/zip; for folder, return JSON only
    # Prefer: always run cascade in _produce; write bundle; return JSONResponse
    # with artifact paths. When output_url set, PUT the zip bytes.
```

Job path: wrap produce with `_run_with_optional_job`. If folder mode cannot fit single-blob jobs cleanly, **v1 rule:** require `output_path` ending in `.zip` OR `async_job` (job always writes `jobs/{id}.zip`). Document that folder sync write is allowed only for `output_path` directory prefixes without `output_url`.

Evict siblings before heavy stages (`await _evict_siblings` for first loaded slug or each stage first member).

- [ ] **Step 3: Add catalog entries** under separation/workflow groups.

- [ ] **Step 4: Tests PASS**

- [ ] **Step 5: Commit**

```bash
git add src/audiolla/server.py tests/test_crate_dig.py
git commit -m "$(cat <<'EOF'
Expose POST /v1/audio/crate-dig for the studio stem cascade.

EOF
)"
```

---

### Task 7: Multi-artifact presets

**Files:**
- Modify: `src/audiolla/presets.py`
- Create: `presets/crate-digging.yaml`
- Modify: `src/audiolla/server.py` `run_preset` to branch on `kind`
- Extend: `tests/test_presets.py`

**Interfaces:**
- Produces: `Preset.kind: str` default `"pipeline"`; `Preset.runner: str | None`
- `presets/crate-digging.yaml`:

```yaml
name: crate-digging
kind: multi_artifact
runner: crate_dig
description: |
  Sanes Medicine 3-stage studio stem cascade (Vocalsplitter → Drumsplitter →
  DrumSep + de-bleed). Same engine as POST /v1/audio/crate-dig.
steps: []   # unused for runner-based presets; keep empty list for validator OR relax validator
```

Relax `_validate_preset_dict`: if `kind == multi_artifact` and `runner` is non-empty string, `steps` may be empty.

`run_preset`: if preset.kind == multi_artifact and runner == crate_dig, call `run_crate_dig` + packaging (same as Task 6); else existing `run_pipeline`.

- [ ] **Step 1: Failing tests for validator + load**

- [ ] **Step 2: Implement loader + YAML + handler branch**

- [ ] **Step 3: Tests PASS**

- [ ] **Step 4: Commit**

```bash
git add src/audiolla/presets.py presets/crate-digging.yaml src/audiolla/server.py tests/test_presets.py
git commit -m "$(cat <<'EOF'
Add multi-artifact crate-digging preset wired to CascadeRunner.

EOF
)"
```

---

### Task 8: MCP tool + docs

**Files:**
- Modify: `src/audiolla/mcp_server.py` (`build_mcp_server` gains cascade tool; inject engines)
- Modify: tool count docs — README, `docs/mcp.md`, `docs/architecture.md`, `AGENTS.md` (MCP8)
- Modify: `.agents/skills/audiolla/SKILL.md` (mention `crate_dig`)
- Modify: `CHANGELOG.md`, stem-separation / workflow guide under `docs/`
- Update engine counts in README tagline if listed (ENG8)

**Interfaces:**
- Produces: MCP tool `crate_dig(file_path|file_url, output_path|output_url, folder_name=None, include_intermediates=False)` → dict with `artifacts`, `bundle_path`/`bundle_zip` (no base64). Errors → `ValueError` (MCP3). Use `_load_input` + staging/upload helpers (MCP4–MCP5), never bare httpx.

- [ ] **Step 1: Add tool + bump documented counts (82 → 83)**

- [ ] **Step 2: Docs + CHANGELOG**

- [ ] **Step 3: Unit-level smoke if MCP tools are tested; otherwise manual checklist**

- [ ] **Step 4: Commit**

```bash
git add src/audiolla/mcp_server.py docs/ README.md CHANGELOG.md AGENTS.md .agents/skills/audiolla/
git commit -m "$(cat <<'EOF'
Add crate_dig MCP tool and document the cascade surfaces.

EOF
)"
```

---

### Task 9: Full offline check

**Files:** none new

- [ ] **Step 1: Run** `make lint` and `make test-unit` (or `make check`)

Expected: green offline suite; no ML weight downloads required for new tests.

- [ ] **Step 2: Confirm** `make generate` is clean (no dirty tree)

- [ ] **Step 3: Final commit only if lint/format touched files**

---

## Spec coverage checklist

| Spec requirement | Task |
| --- | --- |
| Studio 3-stage ensembles (11 models) | 4, 5 |
| Dedicated `POST /v1/audio/crate-dig` | 1, 6 |
| Multi-artifact preset + shared runner | 5, 7 |
| MCP `crate_dig` | 8 |
| Stage-2 subtractive No Drums | 3, 5 |
| Stage-3 cross-band + Wiener de-bleed | 3, 5 |
| CUDA preferred / CPU allowed; missing slug 404 | 4, 5, 6 |
| Folder or zip artifact bundle | 5, 6 |
| WAV 32-bit float stems | 2, 5 |
| Offline unit tests | 2, 3, 5, 6, 7, 9 |
| Docs / CHANGELOG / engine counts | 4, 8 |
| No MPS / no UVR GUI | out of scope (honoured) |

## Placeholder / consistency review

- Model filenames explicitly gated on verification in Task 4 (not invented in this plan).
- `MissingEngineError.slug` used consistently for 404 mapping.
- Canonical stem names listed once in File map.
- Job/folder interaction rule fixed in Task 6 (zip for jobs / output_url).
