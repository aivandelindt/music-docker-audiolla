"""Multi-engine stem ensemble — average separation outputs across models.

Used by the crate-digging cascade to blend Roformer / SCNet / DrumSep
members the way UVR5 Ensemble Mode does with Average/Average.
"""

from __future__ import annotations

import struct
from typing import Any


# Canonical names used by the cascade after normalization.
_CANONICAL_STEMS = {
    "vocals": "Vocals",
    "instrumental": "Instrumental",
    "drums": "Drums",
    "no drums": "No Drums",
    "nodrums": "No Drums",
    "bass": "Bass",
    "other": "Other",
    "kick": "Kick",
    "snare": "Snare",
    "hh": "Hh",
    "hihat": "Hh",
    "hi-hat": "Hh",
    "hi hat": "Hh",
    "cymbals": "Cymbals",
    "cymbal": "Cymbals",
    "toms": "Toms",
    "tom": "Toms",
    "ride": "Ride",
    "crash": "Crash",
}


class MissingEngineError(Exception):
    """A required ensemble member slug is not in the engine registry."""

    def __init__(self, slug: str) -> None:
        self.slug = slug
        super().__init__(f"{slug} engine not configured")


def normalize_stem_name(name: str) -> str:
    """Map UVR / Demucs stem tags onto cascade canonical names."""
    key = name.strip().lower().replace("_", " ")
    if key in _CANONICAL_STEMS:
        return _CANONICAL_STEMS[key]
    # Already canonical (exact match ignoring case on known values).
    for canon in _CANONICAL_STEMS.values():
        if canon.lower() == name.strip().lower():
            return canon
    return name.strip()


def stems_alias_equal(a: str, b: str) -> bool:
    """True if stem labels match, treating Other ↔ Instrumental as aliases.

    MelBand Inst and some Demucs bags emit ``other`` for the instrumental
    half; crate-dig Stage 1 asks for ``Instrumental``.
    """
    left = a.strip().lower()
    right = b.strip().lower()
    if left == right:
        return True
    return {left, right} <= {"other", "instrumental"}


def promote_other_to_instrumental(
    canon: dict[str, bytes],
    required_stems: list[str] | None,
) -> None:
    """In-place: map Other → Instrumental when the ensemble asked for it."""
    if not required_stems:
        return
    if (
        "Instrumental" in required_stems
        and "Instrumental" not in canon
        and "Other" in canon
    ):
        canon["Instrumental"] = canon.pop("Other")


def encode_wav_f32(
    samples: list[float] | tuple[float, ...],
    *,
    rate: int,
    channels: int,
) -> bytes:
    """Encode interleaved float32 samples as an IEEE-float WAV blob."""
    if channels < 1:
        raise ValueError("channels must be >= 1")
    if len(samples) % channels != 0:
        raise ValueError("sample count must be divisible by channels")
    data = struct.pack(f"<{len(samples)}f", *samples)
    # fmt chunk: audio_format=3 (IEEE float), 32 bits
    fmt = struct.pack(
        "<HHIIHH",
        3,  # WAVE_FORMAT_IEEE_FLOAT
        channels,
        rate,
        rate * channels * 4,
        channels * 4,
        32,
    )
    riff_size = 4 + (8 + len(fmt)) + (8 + len(data))
    return b"".join(
        [
            b"RIFF",
            struct.pack("<I", riff_size),
            b"WAVE",
            b"fmt ",
            struct.pack("<I", len(fmt)),
            fmt,
            b"data",
            struct.pack("<I", len(data)),
            data,
        ]
    )


def decode_wav_bytes(raw: bytes) -> tuple[list[float], int, int]:
    """Decode a PCM or IEEE-float WAV into interleaved float samples.

    Returns ``(samples, sample_rate, channels)``.
    """
    if len(raw) < 12 or raw[0:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise ValueError("not a RIFF/WAVE blob")
    pos = 12
    fmt_audio = None
    channels = None
    rate = None
    bits = None
    data = None
    while pos + 8 <= len(raw):
        chunk_id = raw[pos : pos + 4]
        chunk_size = struct.unpack_from("<I", raw, pos + 4)[0]
        pos += 8
        chunk = raw[pos : pos + chunk_size]
        pos += chunk_size + (chunk_size & 1)  # word align
        if chunk_id == b"fmt ":
            fmt_audio, channels, rate, _byte_rate, _block, bits = struct.unpack_from(
                "<HHIIHH", chunk, 0
            )
        elif chunk_id == b"data":
            data = chunk
    if None in (fmt_audio, channels, rate, bits) or data is None:
        raise ValueError("WAVE missing fmt or data chunk")
    assert channels is not None and rate is not None and bits is not None
    if fmt_audio == 3 and bits == 32:
        n = len(data) // 4
        samples = list(struct.unpack(f"<{n}f", data[: n * 4]))
        return samples, rate, channels
    if fmt_audio == 1 and bits == 16:
        n = len(data) // 2
        ints = struct.unpack(f"<{n}h", data[: n * 2])
        samples = [v / 32768.0 for v in ints]
        return samples, rate, channels
    raise ValueError(f"unsupported WAVE format audio={fmt_audio} bits={bits}")


def average_stem_dicts(
    members: list[dict[str, bytes]],
    *,
    required_stems: list[str] | None = None,
) -> dict[str, bytes]:
    """Average matching stems across member separation results."""
    if not members:
        raise ValueError("ensemble requires at least one member result")

    normalized: list[dict[str, bytes]] = []
    for member in members:
        canon = {normalize_stem_name(k): v for k, v in member.items()}
        promote_other_to_instrumental(canon, required_stems)
        normalized.append(canon)

    stems = required_stems
    if stems is None:
        # Intersection: ensemble members often expose different optional
        # stems (e.g. Ride/Crash). Only average stems every member has.
        key_iter = iter(normalized)
        keys = set(next(key_iter))
        for m in key_iter:
            keys &= set(m)
        stems = sorted(keys)
        if not stems:
            raise ValueError("ensemble members share no common stems")

    out: dict[str, bytes] = {}
    for stem in stems:
        blobs: list[bytes] = []
        for m in normalized:
            if stem not in m:
                raise ValueError(f"missing stem {stem!r} in ensemble member")
            blobs.append(m[stem])
        decoded = [decode_wav_bytes(b) for b in blobs]
        rate0 = decoded[0][1]
        ch0 = decoded[0][2]
        for samples, rate, channels in decoded:
            if rate != rate0 or channels != ch0:
                raise ValueError(
                    f"stem {stem!r}: sample rate/channel mismatch across ensemble"
                )
        lengths = [len(s[0]) for s in decoded]
        n = min(lengths)
        if n == 0:
            raise ValueError(f"stem {stem!r}: empty audio")
        # Truncate to common length (channel-aligned).
        n -= n % ch0
        acc = [0.0] * n
        for samples, _rate, _ch in decoded:
            for i in range(n):
                acc[i] += samples[i]
        scale = 1.0 / len(decoded)
        averaged = [v * scale for v in acc]
        out[stem] = encode_wav_f32(averaged, rate=rate0, channels=ch0)
    return out


class EnsembleSeparator:
    """Run N separation engines and average their stem dicts."""

    async def separate(
        self,
        engines: dict[str, Any],
        slugs: list[str],
        raw: bytes,
        filename: str,
        *,
        stems: list[str] | None = None,
        output_format: str = "wav",
    ) -> dict[str, bytes]:
        if not slugs:
            raise ValueError("ensemble requires at least one engine slug")
        members: list[dict[str, bytes]] = []
        for slug in slugs:
            eng = engines.get(slug)
            if eng is None:
                raise MissingEngineError(slug)
            if not hasattr(eng, "separate"):
                raise MissingEngineError(slug)
            result = await eng.separate(
                raw, filename, stems=stems, output_format=output_format
            )
            if not isinstance(result, dict) or not result:
                raise ValueError(f"{slug} produced no stems")
            members.append(result)
        required = [normalize_stem_name(s) for s in stems] if stems else None
        return average_stem_dicts(members, required_stems=required)
