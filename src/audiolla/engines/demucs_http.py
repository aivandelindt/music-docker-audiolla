"""HTTP client for the host-side Demucs-MLX Metal daemon.

When ``AUDIOLLA_DEMUCS_MLX_URL`` is set, ``build_engines`` builds this
instead of in-process ``DemucsEngine`` for every ``executor: demucs`` slug.
"""

from __future__ import annotations

import io
import time
import zipfile

import httpx

from ..audio import AudioConversionError
from .base import EngineBase


class DemucsHttpEngine(EngineBase):
    """Separation engine that POSTs audio to the Demucs-MLX host daemon."""

    def __init__(
        self,
        slug: str,
        entry: dict,
        base_url: str,
        timeout_seconds: float = 1800.0,
    ) -> None:
        super().__init__(slug, entry)
        self._variant = entry.get("variant", slug)
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds

    async def separate(
        self,
        raw: bytes,
        filename: str,
        stems: list[str],
        output_format: str = "wav",
    ) -> dict[str, bytes]:
        self._log.info(
            "demucs-http separate start: variant=%s url=%s filename=%s "
            "input_bytes=%d stems=%s output_format=%s",
            self._variant,
            self._base_url,
            filename,
            len(raw),
            stems,
            output_format,
        )
        t0 = time.perf_counter()
        async with self._lock:
            result = await self._separate_async(raw, filename, stems, output_format)
            self._touch()
            self._log.info(
                "demucs-http separate done: variant=%s filename=%s "
                "duration_ms=%.1f stems=%s total_bytes=%d",
                self._variant,
                filename,
                (time.perf_counter() - t0) * 1000.0,
                sorted(result.keys()),
                sum(len(v) for v in result.values()),
            )
            return result

    async def _separate_async(
        self,
        raw: bytes,
        filename: str,
        stems: list[str],
        output_format: str,
    ) -> dict[str, bytes]:
        url = f"{self._base_url}/v1/separate"
        files = {
            "file": (filename or "input.wav", raw, "application/octet-stream"),
        }
        data = {
            "model": self._variant,
            "stems": ",".join(stems),
            "output_format": output_format,
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(url, files=files, data=data)
        except httpx.RequestError as exc:
            self._log.exception(
                "demucs-http daemon unreachable: variant=%s url=%s",
                self._variant,
                url,
            )
            raise AudioConversionError(
                f"Demucs-MLX daemon unreachable at {self._base_url}: {exc}"
            ) from exc

        if response.status_code >= 400:
            detail = response.text[:500]
            self._log.error(
                "demucs-http daemon error: status=%s detail=%s",
                response.status_code,
                detail,
            )
            raise AudioConversionError(
                f"Demucs-MLX daemon returned {response.status_code}: {detail}"
            )

        return self._unzip_stems(response.content, stems)

    def _unzip_stems(
        self,
        payload: bytes,
        stems: list[str],
    ) -> dict[str, bytes]:
        try:
            zf = zipfile.ZipFile(io.BytesIO(payload))
        except zipfile.BadZipFile as exc:
            raise AudioConversionError(
                "Demucs-MLX daemon response was not a ZIP of stems"
            ) from exc

        out: dict[str, bytes] = {}
        with zf:
            by_stem: dict[str, str] = {}
            for name in zf.namelist():
                leaf = name.rsplit("/", 1)[-1]
                key, _dot, _ext = leaf.rpartition(".")
                by_stem[key or leaf] = name
            for stem in stems:
                path = by_stem.get(stem)
                if path is None:
                    raise AudioConversionError(
                        f"Demucs-MLX daemon ZIP missing stem {stem!r}; "
                        f"got {sorted(by_stem)}"
                    )
                out[stem] = zf.read(path)
        return out
