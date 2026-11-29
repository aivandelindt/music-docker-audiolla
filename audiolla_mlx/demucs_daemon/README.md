# audiolla Demucs-MLX daemon

Host-side Metal Demucs for Apple Silicon. The audiolla Linux container cannot
see Metal; this process runs on macOS and exposes stem separation over HTTP.

Pattern matches [docker_mlx_cpp](https://github.com/RobotFlow-Labs/docker_mlx_cpp)
(host Metal service + `host.docker.internal` from Docker). Inference uses
[demucs-mlx](https://github.com/ssmall256/demucs-mlx), not docker_mlx_cpp’s
Whisper/LLM gateway.

The package is named `audiolla_mlx` (not `mlx`) so `PYTHONPATH=.` does not
shadow Apple’s `mlx` / `mlx.core` required by demucs-mlx.

## Requirements

- macOS 14+ on Apple Silicon
- Python 3.10+
- ffmpeg on `PATH` if you need non-WAV output formats

## Recommended: Makefile

On Darwin arm64, `make run` calls `scripts/demucs-mlx-daemon.sh ensure` then
starts the CPU image with `AUDIOLLA_DEMUCS_MLX_URL`.

```bash
make run                 # default Apple Silicon local path
make demucs-mlx-status
make demucs-mlx-stop
make run-cpu             # Torch Demucs inside the container (no Metal)
```

## Manual install and run

From the audiolla repository root:

```bash
bash scripts/demucs-mlx-daemon.sh ensure
# or:
python3 -m venv ~/.audiolla-demucs-mlx-venv
source ~/.audiolla-demucs-mlx-venv/bin/activate
pip install demucs-mlx fastapi 'uvicorn[standard]' python-multipart soundfile
PYTHONPATH=. python -m audiolla_mlx.demucs_daemon
```

Defaults: `0.0.0.0:12436` (so Colima/Docker Desktop can reach the host).
Override with `AUDIOLLA_DEMUCS_MLX_HOST` / `AUDIOLLA_DEMUCS_MLX_PORT`.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Liveness + loaded model names |
| `POST` | `/v1/separate` | Multipart `file` + form `model`, `stems`, `output_format` → ZIP of stems |

Example:

```bash
curl -sS -X POST http://127.0.0.1:12436/v1/separate \
  -F file=@track.wav \
  -F model=htdemucs_ft \
  -F stems=drums,bass,other,vocals \
  -F output_format=wav \
  -o stems.zip
```
