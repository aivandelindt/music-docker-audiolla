"""Unit tests for DemucsHttpEngine — mocked httpx, no Metal required."""

from __future__ import annotations

import io
import zipfile
from collections.abc import Callable

import httpx
import pytest

from audiolla.audio import AudioConversionError
from audiolla.engines.demucs_http import DemucsHttpEngine


def _zip_bytes(stems: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, payload in stems.items():
            zf.writestr(f"{name}.wav", payload)
    return buf.getvalue()


def _engine() -> DemucsHttpEngine:
    return DemucsHttpEngine(
        slug="htdemucs_ft",
        entry={"executor": "demucs", "variant": "htdemucs_ft"},
        base_url="http://host.docker.internal:12436",
        timeout_seconds=5.0,
    )


def _patch_async_client(
    monkeypatch: pytest.MonkeyPatch,
    handler: Callable[[httpx.Request], httpx.Response],
) -> None:
    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient

    def fake_client(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", fake_client)


@pytest.mark.asyncio
async def test_separate_success(monkeypatch):
    payload = _zip_bytes({"drums": b"DRUM", "bass": b"BASS"})

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/separate"
        assert request.method == "POST"
        return httpx.Response(200, content=payload)

    _patch_async_client(monkeypatch, handler)
    out = await _engine().separate(
        b"fake-audio",
        "song.wav",
        stems=["drums", "bass"],
        output_format="wav",
    )
    assert out == {"drums": b"DRUM", "bass": b"BASS"}


@pytest.mark.asyncio
async def test_separate_missing_stem(monkeypatch):
    _patch_async_client(
        monkeypatch,
        lambda _req: httpx.Response(200, content=_zip_bytes({"drums": b"DRUM"})),
    )
    with pytest.raises(AudioConversionError, match="missing stem"):
        await _engine().separate(
            b"x", "a.wav", stems=["drums", "vocals"], output_format="wav"
        )


@pytest.mark.asyncio
async def test_separate_daemon_http_error(monkeypatch):
    _patch_async_client(
        monkeypatch, lambda _req: httpx.Response(500, text="boom")
    )
    with pytest.raises(AudioConversionError, match="500"):
        await _engine().separate(b"x", "a.wav", stems=["drums"], output_format="wav")


@pytest.mark.asyncio
async def test_separate_daemon_unreachable(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    _patch_async_client(monkeypatch, handler)
    with pytest.raises(AudioConversionError, match="unreachable"):
        await _engine().separate(b"x", "a.wav", stems=["drums"], output_format="wav")


@pytest.mark.asyncio
async def test_separate_bad_zip(monkeypatch):
    _patch_async_client(
        monkeypatch, lambda _req: httpx.Response(200, content=b"not-a-zip")
    )
    with pytest.raises(AudioConversionError, match="not a ZIP"):
        await _engine().separate(b"x", "a.wav", stems=["drums"], output_format="wav")


def test_build_engines_uses_http_when_mlx_url_set(monkeypatch):
    from audiolla import config
    from audiolla.engines import DemucsHttpEngine, build_engines

    monkeypatch.setattr(
        config, "DEMUCS_MLX_URL", "http://host.docker.internal:12436"
    )
    monkeypatch.setattr(config, "DEMUCS_MLX_TIMEOUT_SECONDS", 5.0)
    registry = {
        "htdemucs": {
            "executor": "demucs",
            "variant": "htdemucs",
            "stems": ["drums", "bass", "other", "vocals"],
        },
    }
    built = build_engines(registry, "cpu")
    assert isinstance(built["htdemucs"], DemucsHttpEngine)
