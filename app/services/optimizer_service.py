from __future__ import annotations

import logging
import os
import shutil
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from app.core.paths import AppPaths
from app.core.permissions import Permission, PermissionManager


logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class CleanupResult:
    scanned_files: int
    deleted_files: int
    reclaimed_bytes: int
    sandboxed: bool
    errors: list[str]


class OptimizerService:
    """Safe cache/temp cleanup and lightweight diagnostics helpers."""

    def __init__(self, paths: AppPaths, permissions: PermissionManager) -> None:
        self._paths = paths
        self._permissions = permissions

    def temp_locations(self) -> list[Path]:
        candidates = [
            Path(tempfile.gettempdir()),
            Path(os.environ.get("TEMP", tempfile.gettempdir())),
            Path(os.environ.get("TMP", tempfile.gettempdir())),
            self._paths.cache_dir,
        ]
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            candidates.append(Path(local_app_data) / "Temp")
        unique: list[Path] = []
        for path in candidates:
            try:
                resolved = path.resolve()
            except OSError:
                continue
            if resolved.exists() and resolved not in unique:
                unique.append(resolved)
        return unique

    def clean_temp(self, max_age_hours: int = 24) -> CleanupResult:
        sandboxed = not self._permissions.allowed(Permission.CLEAN_SYSTEM)
        cutoff = time.time() - max_age_hours * 3600
        scanned = 0
        deleted = 0
        reclaimed = 0
        errors: list[str] = []

        allowed_roots = self.temp_locations()
        for root in allowed_roots:
            for item in root.rglob("*"):
                scanned += 1
                try:
                    if item.stat().st_mtime > cutoff:
                        continue
                    if item.is_file() or item.is_symlink():
                        size = item.stat().st_size
                        if not sandboxed:
                            item.unlink(missing_ok=True)
                            deleted += 1
                        reclaimed += size
                    elif item.is_dir() and not any(item.iterdir()):
                        if not sandboxed:
                            shutil.rmtree(item, ignore_errors=True)
                except (OSError, PermissionError) as exc:
                    errors.append(f"{item}: {exc}")
                    if len(errors) > 20:
                        break
        return CleanupResult(scanned, deleted, reclaimed, sandboxed, errors)
