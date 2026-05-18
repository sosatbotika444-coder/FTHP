from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.core.config import AppSettings, ThemeName


class ThemeManager:
    def __init__(self, app: QApplication, settings: AppSettings) -> None:
        self._app = app
        self._settings = settings

    def apply(self, theme: ThemeName) -> None:
        theme_file = Path(__file__).resolve().parents[1] / "themes" / f"{theme}.qss"
        if theme_file.exists():
            self._app.setStyleSheet(theme_file.read_text(encoding="utf-8"))
        self._settings.theme = theme
