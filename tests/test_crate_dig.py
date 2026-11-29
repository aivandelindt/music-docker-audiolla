"""HTTP tests for POST /v1/audio/crate-dig."""

from __future__ import annotations

import math
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

import audiolla.server as _server_mod
from audiolla.cascade import STAGE1_SLUGS, STAGE2_SLUGS, STAGE3_SLUGS
from audiolla.ensemble import encode_wav_f32


@asynccontextmanager
async def _noop_session():
    yield


def _noop_mcp() -> MagicMock:
    m = MagicMock()
    m.session_manager.run = _noop_session
    return m


def _wav(amp: float = 0.3) -> bytes:
    rate = 44100
    n = int(rate * 0.05)
    frames: list[float] = []
    for i in range(n):
        sample = amp * math.sin(2.0 * math.pi * 220.0 * (i / rate))
        frames.extend([sample, sample])
    return encode_wav_f32(frames, rate=rate, channels=2)


class StubSep:
    def __init__(self, stems: dict[str, bytes]) -> None:
        self._stems = stems
        self.loaded = MagicMock(return_value=False)
        self.last_used_secs_ago = MagicMock(return_value=None)

    async def separate(self, raw, filename, stems=None, output_format="wav"):
        if stems:
            out = {}
            for s in stems:
                if s in self._stems:
                    out[s] = self._stems[s]
                elif s.lower() == "drums" and "Drums" in self._stems:
                    out["Drums"] = self._stems["Drums"]
            return out or dict(self._stems)
        return dict(self._stems)


def _engines() -> dict:
    vox = _wav(0.4)
    inst = _wav(0.35)
    drums = _wav(0.5)
    engines: dict = {}
    for slug in STAGE1_SLUGS:
        engines[slug] = StubSep({"Vocals": vox, "Instrumental": inst})
    for slug in STAGE2_SLUGS:
        engines[slug] = StubSep({"Drums": drums, "drums": drums})
    kit = {
        "Kick": _wav(0.4),
        "Snare": _wav(0.3),
        "Hh": _wav(0.2),
        "Cymbals": _wav(0.15),
        "Toms": _wav(0.25),
    }
    for slug in STAGE3_SLUGS:
        engines[slug] = StubSep(kit)
    return engines


def test_crate_dig_zip_200(tmp_path):
    engines = _engines()
    with patch.object(_server_mod, "ENGINES", engines), patch.object(
        _server_mod, "MCP_SERVER", _noop_mcp()
    ), patch.object(_server_mod.config, "FILES_DIR", tmp_path):
        with TestClient(_server_mod.app) as c:
            # stage a tiny input
            (tmp_path / "in").mkdir()
            (tmp_path / "in" / "song.wav").write_bytes(_wav())
            resp = c.post(
                "/v1/audio/crate-dig",
                json={
                    "file_path": "in/song.wav",
                    "output_path": "out/song.zip",
                    "folder_name": "Song",
                },
            )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["path"] == "out/song.zip"
    assert (tmp_path / "out" / "song.zip").is_file()


def test_crate_dig_404_missing_engine(tmp_path):
    engines = _engines()
    del engines["htdemucs_ft"]
    with patch.object(_server_mod, "ENGINES", engines), patch.object(
        _server_mod, "MCP_SERVER", _noop_mcp()
    ), patch.object(_server_mod.config, "FILES_DIR", tmp_path):
        with TestClient(_server_mod.app) as c:
            (tmp_path / "in").mkdir()
            (tmp_path / "in" / "song.wav").write_bytes(_wav())
            resp = c.post(
                "/v1/audio/crate-dig",
                json={
                    "file_path": "in/song.wav",
                    "output_path": "out/song.zip",
                },
            )
    assert resp.status_code == 404
    assert "htdemucs_ft" in resp.json()["detail"]
