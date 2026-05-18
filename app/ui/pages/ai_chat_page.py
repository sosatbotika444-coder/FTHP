from __future__ import annotations

from PySide6.QtCore import QThreadPool
from PySide6.QtWidgets import QTextEdit, QVBoxLayout, QWidget

from app.ai.providers import AIProviderRegistry
from app.ai.schemas import AIMessage, AIRequest
from app.core.di import ServiceContainer
from app.database.repositories import ChatRepository
from app.ui.widgets import PageHeader, Toolbar, square_button
from app.ui.workers import Worker


class AIChatPage(QWidget):
    def __init__(self, container: ServiceContainer) -> None:
        super().__init__()
        self._providers = container.resolve(AIProviderRegistry)
        self._repo = container.resolve(ChatRepository)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)
        layout.addWidget(PageHeader("AI чат", "Общий помощник с локальным fallback и историей сообщений."))

        self._history = QTextEdit()
        self._history.setReadOnly(True)
        self._input = QTextEdit()
        self._input.setPlaceholderText("Спросите что угодно...")
        self._input.setMaximumHeight(120)

        toolbar = Toolbar()
        send = square_button("Отправить")
        send.clicked.connect(self._send)
        clear = square_button("Очистить экран", "SecondaryButton")
        clear.clicked.connect(lambda: self._history.clear())
        toolbar.layout.addWidget(send)
        toolbar.layout.addWidget(clear)

        layout.addWidget(self._history, 1)
        layout.addWidget(self._input)
        layout.addWidget(toolbar)
        self._load_history()

    def _load_history(self) -> None:
        for message in self._repo.recent():
            self._append(message.role, message.content)

    def _append(self, role: str, content: str) -> None:
        self._history.append(f"<b>{role}</b>: {content.replace(chr(10), '<br>')}")

    def _send(self) -> None:
        prompt = self._input.toPlainText().strip()
        if not prompt:
            return
        self._input.clear()
        self._repo.add("user", prompt)
        self._append("user", prompt)
        history = [AIMessage(role=m.role, content=m.content) for m in self._repo.recent(12)]
        request = AIRequest(
            prompt=prompt,
            history=history,
            system="Ты полезный AI помощник внутри desktop-приложения.",
        )
        worker = Worker(self._providers.generate, request)
        worker.signals.result.connect(self._show_response)
        worker.signals.error.connect(lambda error: self._append("error", error))
        QThreadPool.globalInstance().start(worker)

    def _show_response(self, response: object) -> None:
        self._repo.add("assistant", response.text, response.provider)
        self._append(f"assistant/{response.provider}", response.text)
