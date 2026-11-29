"""Stage-3 drum kit cross-band de-bleed + Wiener projection.

Pure stdlib DSP so unit tests run in the light Dockerfile.dev image.
Approximates the Sanes Medicine cross-band transfer (kick click /
snare body) then projects kit stems onto the Stage-2 drum reference.
"""

from __future__ import annotations

from .ensemble import decode_wav_bytes, encode_wav_f32, normalize_stem_name

# Spec bands (Hz) from the crate-digging design.
_KICK_CLICK_LOW_HZ = 140.0
_KICK_CLICK_HIGH_HZ = 8500.0
_SNARE_BODY_LOW_HZ = 55.0
_SNARE_BODY_HIGH_HZ = 185.0

_FRAME_MS = 20.0
_EPS = 1e-8


def _one_pole_lowpass(
    samples: list[float], channels: int, rate: int, cutoff_hz: float
) -> list[float]:
    """Simple one-pole low-pass (per channel), returns same length."""
    if cutoff_hz <= 0:
        return list(samples)
    # alpha ≈ dt / (rc + dt); rc = 1/(2πf)
    dt = 1.0 / rate
    rc = 1.0 / (2.0 * 3.141592653589793 * cutoff_hz)
    alpha = dt / (rc + dt)
    out = [0.0] * len(samples)
    prev = [0.0] * channels
    nframes = len(samples) // channels
    for f in range(nframes):
        base = f * channels
        for c in range(channels):
            x = samples[base + c]
            y = prev[c] + alpha * (x - prev[c])
            prev[c] = y
            out[base + c] = y
    return out


def _band_extract(
    samples: list[float], channels: int, rate: int, low_hz: float, high_hz: float
) -> list[float]:
    """Approximate band-pass as lowpass(high) − lowpass(low)."""
    hi = _one_pole_lowpass(samples, channels, rate, high_hz)
    lo = _one_pole_lowpass(samples, channels, rate, low_hz)
    return [hi[i] - lo[i] for i in range(len(samples))]


def _frame_rms(
    samples: list[float], channels: int, frame_samples: int
) -> list[float]:
    """Per-frame mono RMS (averaging channels)."""
    nframes_audio = len(samples) // channels
    out: list[float] = []
    f = 0
    while f < nframes_audio:
        end = min(f + frame_samples, nframes_audio)
        acc = 0.0
        count = 0
        for i in range(f, end):
            base = i * channels
            for c in range(channels):
                v = samples[base + c]
                acc += v * v
                count += 1
        out.append((acc / count) ** 0.5 if count else 0.0)
        f = end
    return out


def _apply_band_transfer(
    donor: list[float],
    receiver: list[float],
    band: list[float],
    mask: list[float],
    channels: int,
    frame_samples: int,
    amount: float,
) -> tuple[list[float], list[float]]:
    """Move ``amount * mask * band`` from donor to receiver."""
    donor_out = list(donor)
    recv_out = list(receiver)
    nframes_audio = len(donor) // channels
    for fi, m in enumerate(mask):
        if m <= 0:
            continue
        start = fi * frame_samples
        end = min(start + frame_samples, nframes_audio)
        gain = amount * m
        for i in range(start, end):
            base = i * channels
            for c in range(channels):
                idx = base + c
                delta = gain * band[idx]
                recv_out[idx] += delta
                donor_out[idx] -= delta
    return donor_out, recv_out


def _wiener_project(
    stems: dict[str, list[float]], reference: list[float]
) -> dict[str, list[float]]:
    """Scale stems sample-wise so their sum matches ``reference``."""
    keys = list(stems)
    if not keys:
        return {}
    n = len(reference)
    for k in keys:
        if len(stems[k]) != n:
            raise ValueError("debleed: stem/reference length mismatch")
    out = {k: [0.0] * n for k in keys}
    for i in range(n):
        total = sum(stems[k][i] for k in keys)
        if abs(total) > _EPS:
            scale = reference[i] / total
        else:
            scale = 0.0
        for k in keys:
            out[k][i] = stems[k][i] * scale
    return out


def debleed_kit_stems(kit: dict[str, bytes], drums_ref: bytes) -> dict[str, bytes]:
    """Cross-band transient repair + Wiener projection onto the drum loop."""
    if not kit:
        raise ValueError("debleed_kit_stems requires at least one kit stem")

    ref_samples, rate, channels = decode_wav_bytes(drums_ref)
    decoded: dict[str, list[float]] = {}
    for name, raw in kit.items():
        canon = normalize_stem_name(name)
        samples, r, ch = decode_wav_bytes(raw)
        if r != rate or ch != channels:
            raise ValueError(f"debleed: {canon} rate/channel mismatch vs drums ref")
        decoded[canon] = samples

    n = min([len(ref_samples)] + [len(v) for v in decoded.values()])
    n -= n % channels
    ref_samples = ref_samples[:n]
    for k in list(decoded):
        decoded[k] = decoded[k][:n]

    frame_samples = max(channels, int(rate * (_FRAME_MS / 1000.0)))
    # Ensure frame length in frames (not interleaved samples).
    frame_frames = max(1, frame_samples)

    kick = decoded.get("Kick")
    snare = decoded.get("Snare")
    hh = decoded.get("Hh")

    if kick is not None and snare is not None:
        kick_rms = _frame_rms(kick, channels, frame_frames)
        snare_rms = _frame_rms(snare, channels, frame_frames)
        kick_mask = [
            1.0 if kick_rms[i] > snare_rms[i] * 1.2 else 0.0
            for i in range(len(kick_rms))
        ]
        snare_mask = [
            1.0 if snare_rms[i] > kick_rms[i] * 1.2 else 0.0
            for i in range(len(snare_rms))
        ]

        # Kick-dominant: restore mid/high click into Kick from Snare (and Hh).
        click_from_snare = _band_extract(
            snare, channels, rate, _KICK_CLICK_LOW_HZ, _KICK_CLICK_HIGH_HZ
        )
        snare, kick = _apply_band_transfer(
            snare, kick, click_from_snare, kick_mask, channels, frame_frames, 0.85
        )
        if hh is not None:
            click_from_hh = _band_extract(
                hh, channels, rate, _KICK_CLICK_LOW_HZ, _KICK_CLICK_HIGH_HZ
            )
            hh, kick = _apply_band_transfer(
                hh, kick, click_from_hh, kick_mask, channels, frame_frames, 0.5
            )
            decoded["Hh"] = hh

        # Snare-dominant: keep low body in Snare, pull false Kick lows.
        body_from_kick = _band_extract(
            kick, channels, rate, _SNARE_BODY_LOW_HZ, _SNARE_BODY_HIGH_HZ
        )
        kick, snare = _apply_band_transfer(
            kick, snare, body_from_kick, snare_mask, channels, frame_frames, 0.9
        )
        decoded["Kick"] = kick
        decoded["Snare"] = snare

    projected = _wiener_project(decoded, ref_samples)
    return {
        name: encode_wav_f32(samples, rate=rate, channels=channels)
        for name, samples in projected.items()
    }
