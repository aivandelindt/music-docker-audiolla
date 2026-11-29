"""Crate-digging cascade — stage graph and shared waveform helpers.

Stage orchestration and artifact packaging land in later tasks; this
module starts with Stage-2 subtractive No-Drums (instrumental − drums).
"""

from __future__ import annotations

from .ensemble import decode_wav_bytes, encode_wav_f32


def subtract_waveforms(minuend: bytes, subtrahend: bytes) -> bytes:
    """Time-domain subtract ``subtrahend`` from ``minuend`` (float32 WAV).

    Used for Stage-2 **No Drums** with Combine Stems off: keep 100% of the
    bass/other content by subtracting only the drums estimate.
    """
    a, rate_a, ch_a = decode_wav_bytes(minuend)
    b, rate_b, ch_b = decode_wav_bytes(subtrahend)
    if rate_a != rate_b or ch_a != ch_b:
        raise ValueError("subtract_waveforms: sample rate/channel mismatch")
    n = min(len(a), len(b))
    n -= n % ch_a
    out = [a[i] - b[i] for i in range(n)]
    return encode_wav_f32(out, rate=rate_a, channels=ch_a)
