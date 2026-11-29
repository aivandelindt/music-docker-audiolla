"""Unit tests for subtractive No-Drums and Stage-3 drum de-bleed."""

from __future__ import annotations

import math

from audiolla.cascade import subtract_waveforms
from audiolla.drum_debleed import debleed_kit_stems
from audiolla.ensemble import decode_wav_bytes, encode_wav_f32


def _tone(
    freq: float,
    amp: float = 0.5,
    seconds: float = 0.2,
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


def test_subtract_waveforms_removes_matching_content():
    a = _tone(100.0, amp=0.5)
    b = _tone(100.0, amp=0.5)
    out = subtract_waveforms(a, b)
    audio, _, _ = decode_wav_bytes(out)
    assert max(abs(s) for s in audio) < 1e-3


def test_debleed_wiener_sum_near_reference():
    rate = 44100
    seconds = 0.2
    n = int(rate * seconds)
    kick = []
    snare = []
    for i in range(n):
        k = 0.6 * math.sin(2.0 * math.pi * 60.0 * (i / rate))
        s = 0.4 * math.sin(2.0 * math.pi * 200.0 * (i / rate))
        kick.extend([k, k])
        snare.extend([s, s])
    ref = [kick[i] + snare[i] for i in range(len(kick))]
    # Bleed: snare track has some kick low end
    kit_kick = [v * 0.85 for v in kick]
    kit_snare = [snare[i] + kick[i] * 0.15 for i in range(len(snare))]

    def enc(samples: list[float]) -> bytes:
        return encode_wav_f32(samples, rate=rate, channels=2)

    out = debleed_kit_stems(
        {"Kick": enc(kit_kick), "Snare": enc(kit_snare)},
        enc(ref),
    )
    summed = None
    for raw in out.values():
        a, _, _ = decode_wav_bytes(raw)
        if summed is None:
            summed = list(a)
        else:
            for i in range(len(summed)):
                summed[i] += a[i]
    assert summed is not None
    err = (
        sum((summed[i] - ref[i]) ** 2 for i in range(len(ref))) / len(ref)
    ) ** 0.5
    assert err < 0.05
