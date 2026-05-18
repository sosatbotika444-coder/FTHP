from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError


ThemeName = Literal["dark", "light"]


class AISettings(BaseModel):
    provider: Literal["openrouter", "local", "ollama", "openai", "gemini"] = "openrouter"
    openrouter_model: str = "openai/gpt-4.1-mini"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_max_tokens: int = Field(default=700, ge=16, le=16_384)
    openrouter_http_referer: str = "https://local.fthp.desktop"
    openrouter_app_title: str = "FTHP AI Desktop"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.1"
    request_timeout_seconds: float = 45.0


class SecuritySettings(BaseModel):
    sandbox_mode: bool = True
    remember_session_days: int = Field(default=30, ge=1, le=365)
    allow_process_kill: bool = True
    allow_service_control: bool = False
    allow_cleaners: bool = True
    allow_api_server: bool = True


class UISettings(BaseModel):
    compact_sidebar: bool = False
    animations_enabled: bool = True
    refresh_interval_ms: int = Field(default=2_000, ge=500, le=60_000)


class AppSettings(BaseModel):
    app_name: str = "FTHP AI Desktop"
    locale: str = "ru"
    theme: ThemeName = "dark"
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8787, ge=1024, le=65535)
    ai: AISettings = Field(default_factory=AISettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    ui: UISettings = Field(default_factory=UISettings)


class SettingsManager:
    """Load and persist validated application settings."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._settings = self._load()

    @property
    def settings(self) -> AppSettings:
        return self._settings

    def update(self, settings: AppSettings) -> None:
        self._settings = settings
        self.save()

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(self._settings.model_dump_json(indent=2), encoding="utf-8")

    def _load(self) -> AppSettings:
        if not self._path.exists():
            settings = AppSettings()
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(settings.model_dump_json(indent=2), encoding="utf-8")
            return settings
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            return AppSettings.model_validate(raw)
        except (OSError, json.JSONDecodeError, ValidationError):
            backup = self._path.with_suffix(".broken.json")
            try:
                self._path.replace(backup)
            except OSError:
                pass
            settings = AppSettings()
            self._path.write_text(settings.model_dump_json(indent=2), encoding="utf-8")
            return settings
