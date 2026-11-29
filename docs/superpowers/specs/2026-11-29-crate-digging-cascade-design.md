# Crate-digging cascade (audiolla-native UVR5 workflow)

**Date:** 2026-11-29  
**Status:** Approved for planning (design review complete)  
**Source workflow:** `UVR5/workflow.md` (Sanes Medicine 3-stage UVR5 cascade)

## Goal

Ship a studio-faithful, audiolla-native automation of the Sanes Medicine UVR5 crate-digging workflow: three staged ensembles that produce vocals, a drumless instrumental with full bass retention, an isolated drum loop, and individual kit stems — exposed both as a dedicated REST/MCP surface and as a multi-artifact curated preset.

## Decisions (locked)

| Topic | Choice |
| --- | --- |
| Fidelity | Studio-faithful: full 3-stage ensembles (11 models), not single-model shortcuts |
| API surface | Both: dedicated `POST /v1/audio/crate-dig` and shared multi-artifact runner reused by `presets/crate-digging.yaml` |
| Stage-3 post | Cross-band transient reconstruction + Wiener de-bleed in v1 |
| Runtime | CUDA preferred; CPU allowed when engines are present (may be very slow). No MPS path in this ship |

## Out of scope

- Apple Silicon MPS / native GPU acceleration
- Driving the UVR5 GUI or Starter Pack installer
- Changing behaviour of existing single-stream `/v1/pipeline` ops or presets
- Committing model weights to git or Docker layers (download on first use, as today)

## Architecture

```text
engines.json / engines-cpu.json (new UVR/Demucs slugs)
  → EnsembleSeparator (N separation engines → Average per stem)
  → CascadeRunner (Stage1 → Stage2 → Stage3 + de-bleed)
  → ArtifactBundle (named WAVs under staging prefix, or one zip)

Surfaces (all call CascadeRunner):
  POST /v1/audio/crate-dig
  POST /v1/presets/crate-digging   (kind: multi_artifact)
  MCP tool crate_dig
```

New modules (proposed names):

- `src/audiolla/ensemble.py` — average multi-engine separation results
- `src/audiolla/drum_debleed.py` — Stage-3 cross-band + Wiener projection (pure DSP)
- `src/audiolla/cascade.py` — fixed stage graph + artifact packaging
- Optional thin `artifacts.py` helpers shared with multi-artifact presets

Existing `uvr_separator` / `demucs` executors remain the inference backends. `EnsembleSeparator` is a helper, not a registry engine.

### Stage graph

| Stage | Input | Ensemble members | Algorithm / notes | Outputs kept |
| --- | --- | --- | --- | --- |
| 1 Vocalsplitter | Original song | 4 Roformers (see Engines) | Average / Average | `Vocals`, `Instrumental` |
| 2 Drumsplitter | Stage-1 `Instrumental` | 3 SCNet + `htdemucs_ft` | Average; Combine Stems off — **No Drums** via time-domain subtract (instrumental − drums) | `No Drums`, `Drums` |
| 3 DrumSep | Stage-2 `Drums` | 3 DrumSep models | Average + cross-band Wiener de-bleed | Kick, Snare, Hh, Cymbals, Toms, Ride, Crash (Ride/Crash optional) |

Output package matches the workflow archive: one folder (or zip) per song with finished stems at the top level; optional `Intermediate_Stages_Individual_Models/` when `include_intermediates` is true.

Stem files are always WAV 32-bit float. Lossy `output_format` does not apply to individual stems; the product is the folder or zip.

## Engines

Proposed registry slugs (add to `engines.json` and to `engines-cpu.json` where the model runs on CPU):

**Stage 1**

- `uvr-bs-roformer-viperx-1297`
- `uvr-mb-roformer-inst-v1-e`
- `uvr-mb-roformer-inst-v2`
- `uvr-mb-roformer-instvoc-duality-v2`

**Stage 2**

- `uvr-scnet-xl-zfturbo`
- `uvr-scnet-large-starrytong`
- `uvr-scnet-large`
- Existing `htdemucs_ft` (CUDA registry already; CPU image may 404 if absent — surface as missing slug)

**Stage 3**

- `uvr-drumsep-bs-roformer-5s`
- `uvr-drumsep-ht-roformer-6s`
- `uvr-drumsep-aufr33-jarredou`

Executor: `uvr_separator` for UVR models; `demucs` for `htdemucs_ft`. Exact `model` filenames match UVR5 / HuggingFace names from `UVR5/workflow.md`.

### EnsembleSeparator behaviour

1. For each member slug, call `engine.separate(...)` → stem dict.
2. Normalize UVR stem tags to canonical names.
3. Average float32 waveforms per stem (align length / resample if needed).
4. Return `{stem_name: audio_bytes}`.

Missing member slug in the running registry → **404** `"<slug> engine not configured"`. No silent substitution with fewer models.

## API

### Shared result: ArtifactBundle

Response / job result includes:

- `artifacts`: list of `{ name, path }` for each published stem
- `bundle_path`: staging directory prefix, **or**
- `bundle_zip`: path when `output_path` ends in `.zip`

### `POST /v1/audio/crate-dig`

Request (spec-first in `openapi.yaml`):

- `BaseAudioInputRequest` (`file_path` | `file_url`)
- `BaseAudioOutputRequest` (`output_path` | `output_url`, `async_job`, `webhook_url`)
- `folder_name` (optional; default from input basename)
- `include_intermediates` (bool, default `false`)

Behaviour:

- Sync: write folder or zip under `FILES_DIR`; return JSON with artifacts + bundle path
- Async: 202 job; completion webhook / job record points at the same bundle
- Catalog entry under separation / workflow in `_CATALOG_GROUPS`

### Multi-artifact presets

- Extend preset YAML with `kind: multi_artifact` (default remains single-stream for existing presets).
- `presets/crate-digging.yaml` points at the cascade runner (`runner: crate_dig` or equivalent) so `POST /v1/presets/crate-digging` uses the same `CascadeRunner`.
- Existing single-stream presets unchanged.

### MCP

- Tool `crate_dig` with the same fields; returns artifact paths (no base64 audio).

## Stage-3 de-bleed

After the three DrumSep models are averaged into kit stems (`drum_debleed.py`):

1. Align Kick / Snare / Hh / Cymbals / Toms (+ Ride/Crash if present) to the Stage-2 `Drums` reference (float32, same length).
2. Cross-band transient reconstruction:
   - Kick-dominant frames: restore mid/high energy (~140 Hz–8.5 kHz) into Kick; reduce bleed into Snare/Hh.
   - Snare-dominant frames: keep low fundamental (~55–185 Hz) in Snare; suppress false Kick assignment.
3. Wiener projection onto the original drum loop so the sum of kit stems matches the reference within numerical noise (near-lossless reconstruction target).
4. Ride/Crash: when MDX23C provides them, optional split from Cymbals using that model’s masks after the ensemble average; if absent, emit unified `Cymbals` only.

Pure DSP (numpy/scipy-style), no ML weights — unit-testable offline with synthetic kicks/snares.

## Errors

| Case | HTTP | Detail |
| --- | --- | --- |
| Missing cascade engine slug | 404 | `"<slug> engine not configured"` |
| Bad input / resolve failure | 400 | Existing input/URL patterns |
| Separation / de-bleed failure | 400 | `AudioConversionError` → string detail |
| Unsupported bundle target | 400 | e.g. non-zip path that is not a directory prefix |

Failed async jobs mark failed and fire webhook with error. Partial stage files stay under a job temp prefix and are not published as success artifacts.

## Testing

**Unit (offline, no ML stack)**

- Ensemble average of synthetic multi-stem dicts; length/channel mismatch handling
- Stage-2 subtractive No Drums = instrumental − drums
- De-bleed band transfer on synthetic hits; Wiener sum ≈ reference
- Cascade runner with stub engines; assert artifact names + folder/zip layout
- Preset loader: `kind: multi_artifact` + existing presets still load
- Handler/registry: 404 when a cascade slug is absent

**Integration / smoke (follow-up, not merge-blocking)**

- CUDA: short fixture through `/v1/audio/crate-dig` with `async_job`
- CPU: path allowed; document long runtime; CI may mock engines

## Docs & release

- Guide section for crate-digging cascade; link from stem-separation docs
- CHANGELOG entry; README / `docs/engines.md` engine counts
- MCP skill / agent docs mention `crate_dig`

## Implementation order

1. `openapi.yaml` + `make generate`
2. Registry entries + `ensemble` + `drum_debleed` + `cascade` runner
3. REST handler + multi-artifact preset + MCP tool
4. Unit tests + docs / CHANGELOG

## Success criteria

- One song in → studio folder/zip with Vocals, Instrumental, No Drums, Drums, and kit stems
- Stage-2 No Drums retains bass via subtractive path (not bass+other recombine)
- Stage-3 de-bleed runs and kit stems sum near the drum reference
- Dedicated route, preset, and MCP tool share one runner
- Works on CUDA; CPU allowed when configured; missing slug → 404
- Offline unit tests cover ensemble, subtract, de-bleed, and packaging without the ML stack
