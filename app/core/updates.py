from __future__ import annotations

import logging
from dataclasses import dataclass
from packaging.version import Version

import httpx


logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class UpdateInfo:
    available: bool
    current_version: str
    latest_version: str
    download_url: str = ""
    notes: str = ""


class AutoUpdateService:
    """Safe updater scaffold that checks a signed/controlled manifest URL."""

    def __init__(self, current_version: str, manifest_url: str = "") -> None:
        self._current_version = current_version
        self._manifest_url = manifest_url

    async def check(self) -> UpdateInfo:
        if not self._manifest_url:
            return UpdateInfo(False, self._current_version, self._current_version)
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                response = await client.get(self._manifest_url)
                response.raise_for_status()
                manifest = response.json()
            latest = str(manifest.get("version", self._current_version))
            return UpdateInfo(
                available=Version(latest) > Version(self._current_version),
                current_version=self._current_version,
                latest_version=latest,
                download_url=str(manifest.get("download_url", "")),
                notes=str(manifest.get("notes", "")),
            )
        except Exception:
            logger.exception("Update check failed")
            return UpdateInfo(False, self._current_version, self._current_version)
