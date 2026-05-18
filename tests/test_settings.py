from __future__ import annotations

from app.core.config import AppSettings, SettingsManager


def test_default_ai_provider_is_openrouter() -> None:
    assert AppSettings().ai.provider == "openrouter"
    assert AppSettings().ai.openrouter_model == "openai/gpt-4.1-mini"
    assert AppSettings().ai.openrouter_max_tokens == 700


def test_settings_manager_creates_and_persists_file(tmp_path) -> None:
    path = tmp_path / "settings.json"
    manager = SettingsManager(path)
    settings = manager.settings
    settings.theme = "light"
    settings.ai.provider = "ollama"
    manager.update(settings)

    loaded = SettingsManager(path).settings

    assert loaded.theme == "light"
    assert loaded.ai.provider == "ollama"
