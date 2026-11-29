# MLX Demucs host offload (Apple Silicon Metal)

**Date:** 2026-11-29  
**Status:** Approved for implementation  
**Pattern source:** [RobotFlow-Labs/docker_mlx_cpp](https://github.com/RobotFlow-Labs/docker_mlx_cpp) (host Metal daemon + HTTP from Docker)  
**Inference backend:** [ssmall256/demucs-mlx](https://github.com/ssmall256/demucs-mlx)

## Goal

Let audiolla’s Demucs engines (`htdemucs`, `htdemucs_ft`, `htdemucs_6s`, `mdx_extra`) run on Apple Silicon Metal when the server itself is still inside a Linux Docker container. Crate-dig Stage 2 and `/v1/audio/separate` keep the same API; only the Demucs backend moves to a host daemon.

## Decisions (locked)

| Topic | Choice |
| --- | --- |
| Pattern | Host-native Metal process; containers call it over HTTP via `host.docker.internal` |
| docker_mlx_cpp | Adopt the networking pattern only — do not fork the repo or route Demucs through `mlx-gateway` |
| Inference | `demucs-mlx` on the macOS host (supports the same model names as audiolla’s Demucs slugs) |
| Opt-in | `AUDIOLLA_DEMUCS_MLX_URL` empty → in-process Torch Demucs; set → HTTP offload |
| Transport | Dedicated daemon multipart → ZIP of stems (not OpenAI-compatible gateway routes) |
| Workers | HTTP Demucs engines are not wrapped in `ModelProcess` (no in-container Torch Demucs load) |

## Out of scope

- Forking or vendoring docker_mlx_cpp
- MLX ports of UVR / audio-separator / MusicGen
- Whisper / TTS routes via mlx-gateway
- Changing crate-dig Stage 1 / Stage 3 models
- Making Demucs MLX the default on Linux or CUDA images

## Architecture

```text
Client → audiolla (Linux container, CPU image)
           │
           │  when AUDIOLLA_DEMUCS_MLX_URL is set
           ▼
         POST http://host.docker.internal:12436/v1/separate
           │
           ▼
         audiolla-demucs-mlx daemon (macOS host)
           │
           ▼
         demucs-mlx Separator → Metal GPU
```

Duck-typed contract unchanged:

```text
separate(raw, filename, stems, output_format) -> dict[str, bytes]
```

Call sites (`/v1/audio/separate`, remix, `cascade.py` Stage 2, MCP) need no changes.

## Components

### Host daemon (`audiolla_mlx/demucs_daemon/`)

- FastAPI on `0.0.0.0:12436` (configurable; was `127.0.0.1` in the first draft)
- `GET /health` — liveness + loaded model names
- `POST /v1/separate` — multipart `file`, form fields `model`, `stems`, `output_format`; response `application/zip` of `{stem}.{ext}`
- One long-lived `demucs_mlx.Separator` per model name
- Excluded from the Docker build context

### Audiolla client

- `AUDIOLLA_DEMUCS_MLX_URL` in `config.py`
- `DemucsHttpEngine` built for every `executor: demucs` slug when the URL is set
- Entrypoint skips Torch Demucs prefetch when the URL is set
- Engine URL is a trusted operator setting (not subject to client `file_url` SSRF policy)

### Mac run path

- Example compose: `docker-compose.mlx.example.yml`
- On Darwin arm64, `make run` / `make run-mlx` ensure the host daemon and start the CPU image with the URL; `make run-cpu` skips Metal

## Success criteria

1. With the host daemon running and `AUDIOLLA_DEMUCS_MLX_URL` set, `htdemucs_ft.separate` succeeds from the arm64 CPU container without loading Torch Demucs in-container.
2. With the URL unset, behaviour matches today’s Torch Demucs path.
3. Unit tests cover the HTTP engine with mocked transport; Metal is not required in CI.
