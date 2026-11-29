"""Unit tests for audiolla.ensemble — stdlib-only (no numpy/soundfile)."""

from __future__ import annotations

import math
import struct
import pytest

from audiolla.ensemble import (
    EnsembleSeparator,
    MissingEngineError,
    average_stem_dicts,
    decode_wav_bytes,
    encode_wav_f32,
    normalize_stem_name,
)


def _wav(
    *,
    seconds: float = 0.1,
    freq: float = 440.0,
    amp: float = 0.5,
    rate: int = 44100,
    channels: int = 2,
) -> bytes:
    n = int(rate * seconds)
    frames: list[float] = []
    for i in range(n):
        sample = amp * math.sin(2.0 * math.pi * freq * (i / rate))
        for _ in range(channels):
            frames.append(sample)
    return encode_wav_f32(frames, rate=rate, channels=channels)


def test_normalize_stem_name_maps_common_aliases():
    assert normalize_stem_name("vocals") == "Vocals"
    assert normalize_stem_name("No Drums") == "No Drums"
    assert normalize_stem_name("hh") == "Hh"
    assert normalize_stem_name("drums") == "Drums"


def test_average_stem_dicts_averages_matching_stems():
    a = {"Vocals": _wav(amp=0.4), "Instrumental": _wav(amp=0.2)}
    b = {"Vocals": _wav(amp=0.6), "Instrumental": _wav(amp=0.4)}
    out = average_stem_dicts([a, b], required_stems=["Vocals", "Instrumental"])
    assert set(out) == {"Vocals", "Instrumental"}
    samples, rate, channels = decode_wav_bytes(out["Vocals"])
    assert rate == 44100
    assert channels == 2
    peak = max(abs(s) for s in samples)
    assert abs(peak - 0.5) < 0.05


def test_average_stem_dicts_requires_stem():
    with pytest.raises(ValueError, match="missing stem"):
        average_stem_dicts(
            [{"Vocals": _wav()}],
            required_stems=["Vocals", "Instrumental"],
        )


def test_average_stem_dicts_maps_other_to_instrumental():
    a = {"Vocals": _wav(amp=0.4), "other": _wav(amp=0.2)}
    b = {"vocals": _wav(amp=0.6), "Instrumental": _wav(amp=0.4)}
    out = average_stem_dicts([a, b], required_stems=["Vocals", "Instrumental"])
    assert set(out) == {"Vocals", "Instrumental"}


@pytest.mark.asyncio
async def test_ensemble_separator_404_on_missing_slug():
    ens = EnsembleSeparator()
    with pytest.raises(MissingEngineError) as ei:
        await ens.separate({}, ["uvr-missing"], b"x", "a.wav")
    assert ei.value.slug == "uvr-missing"


@pytest.mark.asyncio
async def test_ensemble_separator_averages_stub_engines():
    class Stub:
        def __init__(self, amp: float) -> None:
            self._amp = amp

        async def separate(self, raw, filename, stems=None, output_format="wav"):
            return {
                "Vocals": _wav(amp=self._amp),
                "Instrumental": _wav(amp=self._amp / 2),
            }

    engines = {
        "a": Stub(0.4),
        "b": Stub(0.6),
    }
    ens = EnsembleSeparator()
    out = await ens.separate(
        engines,
        ["a", "b"],
        b"ignored",
        "song.wav",
        stems=["Vocals", "Instrumental"],
    )
    samples, _, _ = decode_wav_bytes(out["Vocals"])
    peak = max(abs(s) for s in samples)
    assert abs(peak - 0.5) < 0.05
