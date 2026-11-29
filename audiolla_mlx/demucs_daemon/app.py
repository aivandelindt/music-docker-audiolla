"""FastAPI app wrapping demucs-mlx for Metal stem separation."""

from __future__ import annotations

import io
import logging
import os
import subprocess
import tempfile
import threading
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

logger = logging.getLogger("audiolla.demucs_mlx_daemon")

app = FastAPI(title="audiolla Demucs-MLX daemon", version="0.1.0")

_separators: dict[str, Any] = {}
_lock = threading.Lock()

# Match audiolla's common REST output formats (see audio.SUPPORTED_OUTPUT_FORMATS).
_SUPPORTED_FORMATS = frozenset({"wav", "flac", "mp3"})


def _get_separator(model: str) -> Any:
    with _lock:
        sep = _separators.get(model)
        if sep is not None:
            return sep
        from demucs_mlx import Separator

        # shifts=0 matches in-process DemucsEngine defaults (~2× faster than shifts=1).
        logger.info("loading demucs-mlx model=%s", model)
        sep = Separator(model=model, shifts=0)
        _separators[model] = sep
        logger.info("loaded demucs-mlx model=%s", model)
        return sep


def _separator_samplerate(separator: Any) -> int:
    value = getattr(separator, "samplerate", None) or getattr(separator, "sample_rate", None)
    if value is not None:
        return int(value)
    model_obj = getattr(separator, "model", None)
    if model_obj is not None:
        value = getattr(model_obj, "samplerate", None) or getattr(
            model_obj, "sample_rate", None
        )
        if value is not None:
            return int(value)
    return 44100


def _parse_stems(raw: str) -> list[str]:
    return [s.strip() for s in (raw or "").split(",") if s.strip()]


def _array_to_wav_bytes(audio: Any, samplerate: int) -> bytes:
    arr = np.asarray(audio)
    if arr.ndim == 1:
        data = arr
    elif arr.ndim == 2:
        # demucs-mlx: (channels, samples) → soundfile (samples, channels)
        data = arr.T if arr.shape[0] < arr.shape[1] else arr
    else:
        raise ValueError(f"unexpected stem array shape {arr.shape}")

    buf = io.BytesIO()
    sf.write(buf, data, samplerate, format="WAV", subtype="FLOAT")
    return buf.getvalue()


def _encode_stem(wav_bytes: bytes, stem: str, output_format: str) -> tuple[str, bytes]:
    fmt = output_format.lower().lstrip(".")
    if fmt == "wav":
        return f"{stem}.wav", wav_bytes

    suffix = f".{fmt}"
    with tempfile.TemporaryDirectory(prefix="audiolla-mlx-stem-") as tmp:
        wav_path = Path(tmp) / f"{stem}.wav"
        out_path = Path(tmp) / f"{stem}{suffix}"
        wav_path.write_bytes(wav_bytes)
        try:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(wav_path), str(out_path),
                ],
                check=True,
                capture_output=True,
            )
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=500,
                detail="ffmpeg not found on host; install it or use output_format=wav",
            ) from exc
        except subprocess.CalledProcessError as exc:
            err = (exc.stderr or b"").decode("utf-8", errors="replace")
            raise HTTPException(status_code=500, detail=f"ffmpeg encode failed: {err}") from exc
        return f"{stem}{suffix}", out_path.read_bytes()


@app.get("/health")
def health() -> dict[str, Any]:
    with _lock:
        loaded = sorted(_separators)
    return {
        "ok": True,
        "backend": "demucs-mlx",
        "loaded_models": loaded,
        "port": int(os.environ.get("AUDIOLLA_DEMUCS_MLX_PORT", "12436") or "12436"),
    }


@app.post("/v1/separate")
def separate(
    file: UploadFile = File(...),
    model: str = Form("htdemucs"),
    stems: str = Form(""),
    output_format: str = Form("wav"),
) -> Response:
    """Sync route so FastAPI runs Metal work in a threadpool (keeps /health responsive)."""
    model_name = model.strip() or "htdemucs"
    fmt = output_format.strip().lower().lstrip(".") or "wav"
    if fmt not in _SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"output_format={fmt!r} not in {sorted(_SUPPORTED_FORMATS)}",
        )

    requested = _parse_stems(stems)
    raw = file.file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="empty audio upload")

    suffix = Path(file.filename or "input.wav").suffix or ".wav"
    with tempfile.TemporaryDirectory(prefix="audiolla-mlx-in-") as tmp:
        in_path = Path(tmp) / f"input{suffix}"
        in_path.write_bytes(raw)
        try:
            separator = _get_separator(model_name)
            _origin, stem_map = separator.separate_audio_file(str(in_path))
        except Exception as exc:  # noqa: BLE001 — demucs-mlx raises varied errors
            logger.exception("demucs-mlx separate failed model=%s", model_name)
            raise HTTPException(status_code=500, detail=f"demucs-mlx failed: {exc}") from exc

    available = list(stem_map.keys())
    if not requested:
        requested = available
    missing = [s for s in requested if s not in stem_map]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"model {model_name!r} sources={available}; requested {missing} unavailable",
        )

    samplerate = _separator_samplerate(separator)
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", compression=zipfile.ZIP_STORED) as zf:
        for stem in requested:
            wav_bytes = _array_to_wav_bytes(stem_map[stem], samplerate)
            name, payload = _encode_stem(wav_bytes, stem, fmt)
            zf.writestr(name, payload)

    return Response(
        content=zip_buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="stems.zip"'},
    )
