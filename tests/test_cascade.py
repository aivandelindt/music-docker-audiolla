"""Unit tests for crate-dig CascadeRunner with stub engines."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from audiolla.cascade import (
    STAGE1_SLUGS,
    STAGE2_SLUGS,
    STAGE3_SLUGS,
    ArtifactBundle,
    bundle_to_zip_bytes,
    run_crate_dig,
    write_bundle_to_staging,
)
from audiolla.ensemble import MissingEngineError, decode_wav_bytes, encode_wav_f32
from audiolla import config


def _wav(amp: float = 0.3, seconds: float = 0.05, freq: float = 220.0) -> bytes:
    rate = 44100
    n = int(rate * seconds)
    frames: list[float] = []
    for i in range(n):
        sample = amp * math.sin(2.0 * math.pi * freq * (i / rate))
        frames.extend([sample, sample])
    return encode_wav_f32(frames, rate=rate, channels=2)


class StubSep:
    def __init__(self, stems: dict[str, bytes]) -> None:
        self._stems = stems

    async def separate(self, raw, filename, stems=None, output_format="wav"):
        if stems:
            return {k: self._stems[k] for k in stems if k in self._stems}
        return dict(self._stems)


def _all_engines() -> dict:
    vox = _wav(0.4, freq=300)
    inst = _wav(0.35, freq=110)
    drums = _wav(0.5, freq=60)
    engines: dict = {}
    for slug in STAGE1_SLUGS:
        engines[slug] = StubSep({"Vocals": vox, "Instrumental": inst})
    for slug in STAGE2_SLUGS:
        engines[slug] = StubSep(
            {"Drums": drums, "drums": drums, "Bass": _wav(0.2), "Other": _wav(0.2)}
        )
    kit = {
        "Kick": _wav(0.4, freq=55),
        "Snare": _wav(0.3, freq=200),
        "Hh": _wav(0.2, freq=8000),
        "Cymbals": _wav(0.15, freq=6000),
        "Toms": _wav(0.25, freq=120),
        "Ride": _wav(0.1, freq=5000),
        "HH": _wav(0.2, freq=8000),
    }
    for slug in STAGE3_SLUGS:
        engines[slug] = StubSep(kit)
    return engines


@pytest.mark.asyncio
async def test_run_crate_dig_layout_with_stubs():
    bundle = await run_crate_dig(
        _all_engines(),
        _wav(),
        "Artist - Song.wav",
        folder_name=None,
        include_intermediates=False,
    )
    assert isinstance(bundle, ArtifactBundle)
    assert bundle.folder_name == "Artist - Song"
    names = {a.name for a in bundle.artifacts}
    assert {
        "vocals",
        "instrumental",
        "no_drums",
        "drums",
        "kick",
        "snare",
        "hh",
        "cymbals",
        "toms",
    } <= names
    assert any(p.endswith("Vocals.wav") for p in bundle.files)
    assert any("No Drums.wav" in p for p in bundle.files)


@pytest.mark.asyncio
async def test_run_crate_dig_missing_slug():
    engines = _all_engines()
    del engines[STAGE2_SLUGS[-1]]  # htdemucs_ft
    with pytest.raises(MissingEngineError) as ei:
        await run_crate_dig(engines, _wav(), "a.wav")
    assert ei.value.slug == "htdemucs_ft"


@pytest.mark.asyncio
async def test_write_bundle_zip(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "FILES_DIR", tmp_path)
    bundle = await run_crate_dig(_all_engines(), _wav(), "song.wav", folder_name="Song")
    written = write_bundle_to_staging(bundle, "out/Song.zip")
    assert written.bundle_zip == "out/Song.zip"
    dest = tmp_path / "out" / "Song.zip"
    assert dest.is_file()
    assert dest.stat().st_size > 0
    z = bundle_to_zip_bytes(bundle)
    assert z[:2] == b"PK"
