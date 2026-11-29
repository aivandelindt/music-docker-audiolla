# Apple Silicon default local — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or executing-plans. Steps use `- [ ]` checkboxes.

**Goal:** Darwin arm64 `make run` auto-starts Demucs-MLX and wires Metal offload; delete obsolete `mlx/`; docs default Mac users to Metal.

**Architecture:** Host script manages daemon lifecycle; Makefile branches on `uname`; Docker flags match today’s `run-mlx`.

**Tech stack:** bash, Make, existing `audiolla_mlx.demucs_daemon`, demucs-mlx.

---

### Task 1: Daemon helper script

**Files:** Create `scripts/demucs-mlx-daemon.sh`

- [x] start / stop / status / ensure (start if `/health` down)
- [x] venv at `~/.audiolla-demucs-mlx-venv`, `PYTHONPATH=<repo>`, bind `0.0.0.0:12436`
- [x] pidfile under `~/.audiolla-data/demucs-mlx-daemon.pid`

### Task 2: Makefile

**Files:** Modify `Makefile`

- [x] Darwin arm64: `run` → ensure daemon + MLX docker flags
- [x] `run-cpu` → plain CPU (no URL)
- [x] `run-mlx` → ensure daemon + MLX flags
- [x] Update `.PHONY` and `help`

### Task 3: Remove obsolete `mlx/`

**Files:** Delete `mlx/**`

- [x] Removed

### Task 4: Docs / skill / AGENTS / compose / CHANGELOG

- [x] Updated deployment, development, README, AGENTS, skill setup, compose, CHANGELOG, config, .env.example

### Task 5: Smoke

- [x] `scripts/demucs-mlx-daemon.sh ensure` → healthy
- [x] `make help` lists run / run-cpu / run-mlx / demucs-mlx-*
