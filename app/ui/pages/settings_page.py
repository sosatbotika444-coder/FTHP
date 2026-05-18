from __future__ import annotations

from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.core.config import AppSettings, SettingsManager
from app.core.di import ServiceContainer
from app.core.secrets import SecretStore
from app.ui.theme import ThemeManager
from app.ui.widgets import PageHeader, Toolbar, square_button


class SettingsPage(QWidget):
    def __init__(self, container: ServiceContainer, settings: AppSettings) -> None:
        super().__init__()
        self._settings = settings
        self._manager = container.resolve(SettingsManager)
        self._secrets = container.resolve(SecretStore)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        layout.addWidget(PageHeader("Настройки", "Темы, безопасность, локальный API и AI провайдеры."))

        form = QFormLayout()
        form.setSpacing(12)
        self._theme = QComboBox()
        self._theme.addItems(["dark", "light"])
        self._theme.setCurrentText(settings.theme)
        self._provider = QComboBox()
        self._provider.addItems(["openrouter", "local", "ollama", "openai", "gemini"])
        self._provider.setCurrentText(settings.ai.provider)
        self._openrouter_key = QLineEdit(self._secrets.get("openrouter_api_key"))
        self._openrouter_key.setEchoMode(QLineEdit.EchoMode.Password)
        self._openrouter_model = QLineEdit(settings.ai.openrouter_model)
        self._openrouter_max_tokens = QSpinBox()
        self._openrouter_max_tokens.setRange(16, 16_384)
        self._openrouter_max_tokens.setValue(settings.ai.openrouter_max_tokens)
        self._openrouter_referer = QLineEdit(settings.ai.openrouter_http_referer)
        self._openrouter_title = QLineEdit(settings.ai.openrouter_app_title)
        self._nasa_key = QLineEdit(self._secrets.get("nasa_api_key"))
        self._nasa_key.setEchoMode(QLineEdit.EchoMode.Password)
        self._openai_key = QLineEdit(settings.ai.openai_api_key)
        self._openai_key.setEchoMode(QLineEdit.EchoMode.Password)
        self._gemini_key = QLineEdit(settings.ai.gemini_api_key)
        self._gemini_key.setEchoMode(QLineEdit.EchoMode.Password)
        self._ollama_url = QLineEdit(settings.ai.ollama_base_url)
        self._api_port = QSpinBox()
        self._api_port.setRange(1024, 65535)
        self._api_port.setValue(settings.api_port)
        self._sandbox = QCheckBox()
        self._sandbox.setChecked(settings.security.sandbox_mode)
        self._api_enabled = QCheckBox()
        self._api_enabled.setChecked(settings.security.allow_api_server)

        form.addRow("Theme", self._theme)
        form.addRow("AI provider", self._provider)
        form.addRow("OpenRouter key", self._openrouter_key)
        form.addRow("OpenRouter model", self._openrouter_model)
        form.addRow("OpenRouter max tokens", self._openrouter_max_tokens)
        form.addRow("OpenRouter referer", self._openrouter_referer)
        form.addRow("OpenRouter title", self._openrouter_title)
        form.addRow("NASA key", self._nasa_key)
        form.addRow("OpenAI key", self._openai_key)
        form.addRow("Gemini key", self._gemini_key)
        form.addRow("Ollama URL", self._ollama_url)
        form.addRow("API port", self._api_port)
        form.addRow("Sandbox mode", self._sandbox)
        form.addRow("Local API", self._api_enabled)
        layout.addLayout(form)

        toolbar = Toolbar()
        save = square_button("Сохранить")
        save.clicked.connect(self._save)
        toolbar.layout.addWidget(save)
        layout.addWidget(toolbar)
        layout.addStretch(1)

    def _save(self) -> None:
        self._settings.theme = self._theme.currentText()  # type: ignore[assignment]
        self._settings.ai.provider = self._provider.currentText()  # type: ignore[assignment]
        self._settings.ai.openrouter_model = self._openrouter_model.text().strip() or "openai/gpt-4.1-mini"
        self._settings.ai.openrouter_max_tokens = self._openrouter_max_tokens.value()
        self._settings.ai.openrouter_http_referer = (
            self._openrouter_referer.text().strip() or "https://local.fthp.desktop"
        )
        self._settings.ai.openrouter_app_title = self._openrouter_title.text().strip() or "FTHP AI Desktop"
        self._settings.ai.openai_api_key = self._openai_key.text().strip()
        self._settings.ai.gemini_api_key = self._gemini_key.text().strip()
        self._settings.ai.ollama_base_url = self._ollama_url.text().strip()
        self._settings.api_port = self._api_port.value()
        self._settings.security.sandbox_mode = self._sandbox.isChecked()
        self._settings.security.allow_api_server = self._api_enabled.isChecked()
        self._secrets.set("openrouter_api_key", self._openrouter_key.text().strip())
        self._secrets.set("nasa_api_key", self._nasa_key.text().strip())
        self._manager.update(self._settings)
        app = QApplication.instance()
        if app is not None:
            ThemeManager(app, self._settings).apply(self._settings.theme)
