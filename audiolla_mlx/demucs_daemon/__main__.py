"""``python -m audiolla_mlx.demucs_daemon`` entrypoint.

Named ``audiolla_mlx`` (not ``mlx``) so ``PYTHONPATH=.`` does not shadow
Apple's ``mlx`` package (``mlx.core``) required by demucs-mlx.
"""

from __future__ import annotations

import os

import uvicorn


def main() -> None:
    # Bind all interfaces so Colima/Docker can reach the host daemon.
    host = os.environ.get("AUDIOLLA_DEMUCS_MLX_HOST", "0.0.0.0").strip() or "0.0.0.0"
    port = int(os.environ.get("AUDIOLLA_DEMUCS_MLX_PORT", "12436").strip() or "12436")
    uvicorn.run(
        "audiolla_mlx.demucs_daemon.app:app",
        host=host,
        port=port,
        log_level=os.environ.get("LOG_LEVEL", "info").strip().lower() or "info",
    )


if __name__ == "__main__":
    main()
