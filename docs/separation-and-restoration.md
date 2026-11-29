---
title: "Separation and restoration"
description: "Split stems with Demucs or UVR, run the crate-digging cascade for studio kit stems, remix, split harmonic from percussive, and remove reverb, echo, noise, clipping and mains hum."
nav_order: 6
---

# Separation and restoration

Use separation to isolate parts of a mix. Use restoration to clean up the recording itself. See [Engines](engines.md) for model availability and [Async jobs](jobs.md) for long requests.

## Split stems

Ask for one stem to get an audio file. Asking for several stems or leaving the selection empty produces a ZIP. Demucs uses lowercase stem names such as `vocals`. The UVR vocal and karaoke models use `Vocals` and `Instrumental`. These names are case-sensitive. Demucs weights for enabled variants download at startup.

API reference: [Separate stems](/reference/separate/).

## Crate-digging cascade (studio 10+ stems)

For sampling and MPC-style kits, one Demucs or UVR pass is often not enough: vocals bleed into hats, drumless “instrumentals” lose bass, and kit splits dull kicks and snares. `POST /v1/audio/crate-dig` runs the Sanes Medicine **three-stage** cascade instead:

1. **Vocalsplitter** — four Roformer models, averaged → `Vocals` + `Instrumental`
2. **Drumsplitter** — three SCNet models + `htdemucs_ft`, averaged; **No Drums** is the instrumental minus drums (bass stays in the sample)
3. **DrumSep** — three DrumSep models, averaged, then cross-band de-bleed → Kick, Snare, Hh, Cymbals, Toms (Ride/Crash when the models provide them)

Prefer a `.zip` `output_path` (or `output_url` / `async_job`) — the cascade is heavy and can take a long time. Folder mode is allowed for a sync directory prefix under staging. Stem files are always WAV 32-bit float.

```bash
curl -X PUT --data-binary @song.wav \
  -H 'Content-Type: application/octet-stream' \
  http://localhost:8000/v1/files/uploads/song.wav

curl -X POST http://localhost:8000/v1/audio/crate-dig \
  -H 'Content-Type: application/json' \
  -d '{
    "file_path": "uploads/song.wav",
    "folder_name": "Artist - Song",
    "output_path": "digs/song.zip",
    "async_job": true
  }'
# -> {"job_id":"...","status":"pending","status_url":"/v1/jobs/..."}
```

Optional body fields: `folder_name` (default: input basename), `include_intermediates` (writes per-model intermediates under `Intermediate_Stages_Individual_Models/`).

The same cascade is the shipped preset `crate-digging` (`POST /v1/presets/crate-digging`) and the MCP tool `crate_dig`. See [Presets, pipelines and batch](workflows.md#crate-digging-preset) and [Engines](engines.md) for the Stage 1–3 slugs.

**Runtime:** CUDA preferred. Stage 2 needs `htdemucs_ft`, which is CUDA-image only — on the CPU image the cascade answers **404** `htdemucs_ft engine not configured`. Even when every UVR slug is present on CPU, studio ensembles are very slow.

API reference: [Crate-dig cascade](/reference/crate-dig/).

## Remix stems

Separate and mix again in one request. In `stem_mix`, zero mutes, values above zero through one are linear gain, and negative values or values above one are dB. Omitted stems keep their original level.

API reference: [Remix stems](/reference/remix/).

## Harmonic/percussive split

Separate tonal sound from transients without downloading a model. The result is a ZIP with both stems.

API reference: [Split harmonic and percussive audio](/reference/hpss/).

## De-reverb, de-echo, de-noise

Pick the UVR restoration engine for the problem you hear. The aggressive model option applies to `uvr-deecho`.

API reference: [Restore a recording](/reference/restore/).

## Noise reduction

Use stationary reduction for a steady noise floor. Use adaptive reduction or a UVR model when the noise changes over time.

API reference: [Reduce noise](/reference/noise-reduce/).

## Repair

Use declipping for distorted peaks and dehum for a steady mains tone. Match the hum setting to the source, typically 50 Hz or 60 Hz.

API reference: [Repair audio](/reference/repair/).
