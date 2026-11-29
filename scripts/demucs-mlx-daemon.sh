#!/usr/bin/env bash
# Host-side Demucs-MLX Metal daemon lifecycle for Apple Silicon.
# Usage: scripts/demucs-mlx-daemon.sh {ensure|start|stop|status|wait}
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOST="${AUDIOLLA_DEMUCS_MLX_HOST:-0.0.0.0}"
PORT="${AUDIOLLA_DEMUCS_MLX_PORT:-12436}"
VENV="${AUDIOLLA_DEMUCS_MLX_VENV:-$HOME/.audiolla-demucs-mlx-venv}"
DATA_DIR="${AUDIOLLA_DATA_DIR_HOST:-$HOME/.audiolla-data}"
PIDFILE="${AUDIOLLA_DEMUCS_MLX_PIDFILE:-$DATA_DIR/demucs-mlx-daemon.pid}"
LOGFILE="${AUDIOLLA_DEMUCS_MLX_LOG:-$DATA_DIR/demucs-mlx-daemon.log}"
HEALTH_URL="http://127.0.0.1:${PORT}/health"
PY="${VENV}/bin/python"

health_ok() {
  curl -sf --max-time 2 "$HEALTH_URL" >/dev/null 2>&1
}

ensure_venv() {
  if [[ ! -x "$PY" ]]; then
    echo "[demucs-mlx] creating venv at $VENV" >&2
    python3 -m venv "$VENV"
    "$PY" -m pip install -q -U pip
    "$PY" -m pip install -q demucs-mlx fastapi 'uvicorn[standard]' python-multipart soundfile
  fi
  if ! "$PY" -c 'import mlx.core' 2>/dev/null; then
    echo "[demucs-mlx] error: mlx.core missing in $VENV (pip install demucs-mlx)" >&2
    exit 1
  fi
}

start_daemon() {
  if health_ok; then
    echo "[demucs-mlx] already healthy at $HEALTH_URL" >&2
    return 0
  fi
  ensure_venv
  mkdir -p "$DATA_DIR"
  echo "[demucs-mlx] starting on ${HOST}:${PORT}" >&2
  (
    cd "$ROOT"
    export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
    export AUDIOLLA_DEMUCS_MLX_HOST="$HOST"
    export AUDIOLLA_DEMUCS_MLX_PORT="$PORT"
    exec "$PY" -m audiolla_mlx.demucs_daemon
  ) >>"$LOGFILE" 2>&1 &
  echo $! >"$PIDFILE"
  wait_healthy 60
}

wait_healthy() {
  local seconds="${1:-60}"
  local i
  for ((i = 0; i < seconds; i++)); do
    if health_ok; then
      echo "[demucs-mlx] healthy at $HEALTH_URL" >&2
      return 0
    fi
    sleep 1
  done
  echo "[demucs-mlx] timed out waiting for $HEALTH_URL (log: $LOGFILE)" >&2
  exit 1
}

stop_daemon() {
  if [[ -f "$PIDFILE" ]]; then
    local pid
    pid="$(cat "$PIDFILE" 2>/dev/null || true)"
    if [[ -n "${pid}" ]] && kill -0 "$pid" 2>/dev/null; then
      echo "[demucs-mlx] stopping pid $pid" >&2
      kill "$pid" 2>/dev/null || true
      sleep 1
      kill -9 "$pid" 2>/dev/null || true
    fi
    rm -f "$PIDFILE"
  fi
  if command -v lsof >/dev/null 2>&1; then
    local pids
    pids="$(lsof -nP -iTCP:"$PORT" -sTCP:LISTEN -t 2>/dev/null || true)"
    if [[ -n "$pids" ]]; then
      echo "[demucs-mlx] killing listeners on :$PORT: $pids" >&2
      # shellcheck disable=SC2086
      kill $pids 2>/dev/null || true
    fi
  fi
}

status_daemon() {
  if health_ok; then
    echo "healthy $HEALTH_URL"
    curl -sf --max-time 2 "$HEALTH_URL" || true
    echo
    exit 0
  fi
  echo "unhealthy $HEALTH_URL"
  exit 1
}

cmd="${1:-ensure}"
case "$cmd" in
  ensure|start) start_daemon ;;
  stop) stop_daemon ;;
  status) status_daemon ;;
  wait) wait_healthy "${2:-60}" ;;
  *)
    echo "usage: $0 {ensure|start|stop|status|wait}" >&2
    exit 2
    ;;
esac
