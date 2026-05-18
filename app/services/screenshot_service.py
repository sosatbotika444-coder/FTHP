from __future__ import annotations

from datetime import datetime
from pathlib import Path

from app.core.paths import AppPaths


class ScreenshotService:
    def __init__(self, paths: AppPaths) -> None:
        self._paths = paths

    def next_path(self) -> Path:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return self._paths.screenshots_dir / f"screenshot_{stamp}.png"
