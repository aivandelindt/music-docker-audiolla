"""Crate-digging cascade — 3-stage studio stem graph + artifact packaging.

Implements the Sanes Medicine UVR5 workflow as a shared runner used by
``POST /v1/audio/crate-dig``, the ``crate-digging`` preset, and MCP
``crate_dig``.
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from . import config
from . import files as files_mod
from .drum_debleed import debleed_kit_stems
from .ensemble import EnsembleSeparator, decode_wav_bytes, encode_wav_f32, normalize_stem_name
from .files import FilePathError


STAGE1_SLUGS = [
    "uvr-bs-roformer-viperx-1297",
    "uvr-mb-roformer-inst-v1-e",
    "uvr-mb-roformer-inst-v2",
    "uvr-mb-roformer-instvoc-duality-v2",
]
STAGE2_SLUGS = [
    "uvr-scnet-xl-zfturbo",
    "uvr-scnet-large-starrytong",
    "uvr-scnet-large",
    "htdemucs_ft",
]
STAGE3_SLUGS = [
    "uvr-drumsep-bs-roformer-5s",
    "uvr-drumsep-ht-roformer-6s",
    "uvr-drumsep-aufr33-jarredou",
]

# Archive filenames inside the per-song folder.
_ARCHIVE_NAMES = {
    "Vocals": "Vocals.wav",
    "Instrumental": "Instrumental.wav",
    "No Drums": "No Drums.wav",
    "Drums": "Drums.wav",
    "Kick": "Kick.wav",
    "Snare": "Snare.wav",
    "Hh": "Hh.wav",
    "Cymbals": "Cymbals.wav",
    "Toms": "Toms.wav",
    "Ride": "Ride.wav",
    "Crash": "Crash.wav",
}

_LOGICAL = {
    "Vocals": "vocals",
    "Instrumental": "instrumental",
    "No Drums": "no_drums",
    "Drums": "drums",
    "Kick": "kick",
    "Snare": "snare",
    "Hh": "hh",
    "Cymbals": "cymbals",
    "Toms": "toms",
    "Ride": "ride",
    "Crash": "crash",
}


@dataclass
class ArtifactEntry:
    name: str
    path: str


@dataclass
class ArtifactBundle:
    artifacts: list[ArtifactEntry]
    folder_name: str
    files: dict[str, bytes] = field(default_factory=dict)
    bundle_path: str | None = None
    bundle_zip: str | None = None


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


def _default_folder_name(filename: str) -> str:
    base = Path(filename).name
    stem = Path(base).stem.strip() or "crate-dig"
    # Sanitize path segments: no slashes or nulls.
    for bad in ("/", "\\", "\x00"):
        stem = stem.replace(bad, "_")
    return stem


def _pick_drums(stem_dict: dict[str, bytes]) -> bytes:
    normalized = {normalize_stem_name(k): v for k, v in stem_dict.items()}
    if "Drums" not in normalized:
        raise ValueError("stage 2 ensemble produced no Drums stem")
    return normalized["Drums"]


async def run_crate_dig(
    engines: dict[str, Any],
    raw: bytes,
    filename: str,
    *,
    folder_name: str | None = None,
    include_intermediates: bool = False,
) -> ArtifactBundle:
    """Run Stage1 → Stage2 → Stage3 + de-bleed; return an in-memory bundle."""
    folder = (folder_name or "").strip() or _default_folder_name(filename)
    for bad in ("/", "\\", "\x00"):
        if bad in folder:
            raise ValueError("folder_name must not contain path separators")

    ens = EnsembleSeparator()

    stage1 = await ens.separate(
        engines,
        STAGE1_SLUGS,
        raw,
        filename,
        stems=["Vocals", "Instrumental"],
    )
    vocals = stage1["Vocals"]
    instrumental = stage1["Instrumental"]

    # Stage 2: average Drums from each member (request drums where possible).
    stage2_members: list[dict[str, bytes]] = []
    intermediates: dict[str, bytes] = {}
    for slug in STAGE2_SLUGS:
        eng = engines.get(slug)
        if eng is None:
            from .ensemble import MissingEngineError

            raise MissingEngineError(slug)
        # Ask for drums; engines that ignore stems still return a full dict.
        result = await eng.separate(
            instrumental, f"instrumental-{filename}", stems=["drums", "Drums"]
        )
        if not isinstance(result, dict) or not result:
            raise ValueError(f"{slug} produced no stems")
        drums_bytes = _pick_drums(result)
        stage2_members.append({"Drums": drums_bytes})
        if include_intermediates:
            intermediates[f"stage2/{slug}_Drums.wav"] = drums_bytes

    from .ensemble import average_stem_dicts

    drums = average_stem_dicts(stage2_members, required_stems=["Drums"])["Drums"]
    no_drums = subtract_waveforms(instrumental, drums)

    stage3 = await ens.separate(
        engines,
        STAGE3_SLUGS,
        drums,
        f"drums-{filename}",
    )
    # Normalize kit keys; keep known kit stems only for de-bleed.
    kit_raw = {normalize_stem_name(k): v for k, v in stage3.items()}
    kit_keys = ["Kick", "Snare", "Hh", "Cymbals", "Toms", "Ride", "Crash"]
    kit = {k: kit_raw[k] for k in kit_keys if k in kit_raw}
    if "Kick" not in kit and "Snare" not in kit:
        raise ValueError("stage 3 ensemble produced no kit stems")
    if include_intermediates:
        for k, v in kit.items():
            intermediates[f"stage3/pre_debleed_{k}.wav"] = v

    kit = debleed_kit_stems(kit, drums)

    published: dict[str, bytes] = {
        "Vocals": vocals,
        "Instrumental": instrumental,
        "No Drums": no_drums,
        "Drums": drums,
    }
    published.update(kit)

    files: dict[str, bytes] = {}
    artifacts: list[ArtifactEntry] = []
    for canon, audio in published.items():
        archive = _ARCHIVE_NAMES.get(canon, f"{canon}.wav")
        rel = f"{folder}/{archive}"
        files[rel] = audio
        artifacts.append(
            ArtifactEntry(name=_LOGICAL.get(canon, canon.lower()), path=rel)
        )

    if include_intermediates:
        for rel, audio in intermediates.items():
            full = f"{folder}/Intermediate_Stages_Individual_Models/{rel}"
            files[full] = audio
            artifacts.append(
                ArtifactEntry(name=f"intermediate:{rel}", path=full)
            )

    return ArtifactBundle(
        artifacts=artifacts,
        folder_name=folder,
        files=files,
    )


def bundle_to_zip_bytes(bundle: ArtifactBundle) -> bytes:
    """Pack bundle.files into a DEFLATE zip (member paths as stored)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, data in bundle.files.items():
            zf.writestr(rel, data)
    return buf.getvalue()


def write_bundle_to_staging(bundle: ArtifactBundle, output_path: str) -> ArtifactBundle:
    """Write the bundle under FILES_DIR as a zip or directory tree.

    - ``output_path`` ending in ``.zip`` → single zip file; sets ``bundle_zip``.
    - otherwise treated as a directory prefix; each file is written; sets
      ``bundle_path``.
    """
    if not output_path or not str(output_path).strip():
        raise FilePathError("output_path is empty")
    raw = str(output_path).strip().rstrip("/")
    is_zip = raw.lower().endswith(".zip")

    if is_zip:
        rel = files_mod.sanitize_path(raw)
        dest = files_mod.resolve_under(config.FILES_DIR, rel)
        files_mod.ensure_base(config.FILES_DIR)
        files_mod.write_atomic(dest, bundle_to_zip_bytes(bundle))
        # Remap artifact paths to zip-relative conceptually; path field stays
        # archive-internal paths; bundle_zip is the staging zip.
        return ArtifactBundle(
            artifacts=list(bundle.artifacts),
            folder_name=bundle.folder_name,
            files=dict(bundle.files),
            bundle_path=None,
            bundle_zip=str(PurePosixPath(*rel.parts)),
        )

    # Directory prefix: output_path is the parent; files already include folder_name.
    # If output_path equals folder_name or ends with it, write files as-is under it.
    prefix = files_mod.sanitize_path(raw)
    files_mod.ensure_base(config.FILES_DIR)
    written_artifacts: list[ArtifactEntry] = []
    new_files: dict[str, bytes] = {}
    for member_rel, data in bundle.files.items():
        # Place under prefix/: nest archive-relative paths under the prefix.
        member = f"{PurePosixPath(*prefix.parts)}/{member_rel}"
        dest_rel = files_mod.sanitize_path(member)
        dest = files_mod.resolve_under(config.FILES_DIR, dest_rel)
        files_mod.write_atomic(dest, data)
        path_str = str(PurePosixPath(*dest_rel.parts))
        new_files[path_str] = data
        # Match artifact by trailing archive name.
        logical = next(
            (a.name for a in bundle.artifacts if a.path == member_rel),
            Path(member_rel).stem.lower().replace(" ", "_"),
        )
        written_artifacts.append(ArtifactEntry(name=logical, path=path_str))

    return ArtifactBundle(
        artifacts=written_artifacts,
        folder_name=bundle.folder_name,
        files=new_files,
        bundle_path=str(PurePosixPath(*prefix.parts)),
        bundle_zip=None,
    )
