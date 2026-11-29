# Apple Silicon default local path

**Date:** 2026-11-29  
**Status:** Approved  
**Builds on:** [2026-11-29-mlx-demucs-offload-design.md](./2026-11-29-mlx-demucs-offload-design.md)

## Goal

On Apple Silicon Macs, the default local audiolla path is Docker (linux/arm64 CPU image) with host Metal Demucs via `audiolla_mlx.demucs_daemon`. Docs and Make targets steer Mac users there first. Linux/CUDA paths stay unchanged.

## Decisions

| Topic | Choice |
| --- | --- |
| Default `make run` on Darwin arm64/aarch64 | Start Demucs-MLX daemon if needed, then CPU image with `AUDIOLLA_DEMUCS_MLX_URL` |
| Escape hatch | `make run-cpu` — container Torch Demucs, no Metal URL |
| Explicit Metal | `make run-mlx` — same as Mac default `run` |
| Daemon package | `audiolla_mlx/` only; delete obsolete `mlx/` |
| Bind | Daemon `0.0.0.0:12436` (Colima / Docker Desktop) |
| UVR / generators | Still in-container Torch CPU; out of scope for Metal |

## Out of scope

- Native macOS audiolla (no Docker)
- MLX ports of UVR or generators
- Requiring Metal in CI

## Success criteria

1. On Darwin arm64, `make run` reaches a healthy daemon and serves with Metal Demucs offload.
2. `make run-cpu` runs without `AUDIOLLA_DEMUCS_MLX_URL`.
3. No `mlx/` package remains that shadows Apple’s `mlx`.
4. README, deployment, skill, AGENTS describe Mac → Metal as the default local path.
