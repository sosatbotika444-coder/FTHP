from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from app.core.security import AuthService


class LoginWindow(QWidget):
    accepted = Signal()

    def __init__(self, auth_service: AuthService) -> None:
        super().__init__()
        self._auth_service = auth_service
        self.setWindowTitle("FTHP AI Desktop")
        self.setFixedSize(420, 320)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 32, 36, 32)
        layout.setSpacing(14)

        title = QLabel("FTHP AI Desktop")
        title.setObjectName("LoginTitle")
        subtitle = QLabel("Локальный AI помощник для системы и учебы")
        subtitle.setObjectName("MutedLabel")
        subtitle.setWordWrap(True)

        self._key_input = QLineEdit()
        self._key_input.setPlaceholderText("Ключ доступа")
        self._key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._key_input.returnPressed.connect(self._login)

        self._error = QLabel("")
        self._error.setObjectName("ErrorLabel")
        self._error.setMinimumHeight(20)

        button = QPushButton("Войти")
        button.setObjectName("PrimaryButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(self._login)

        layout.addStretch(1)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(8)
        layout.addWidget(self._key_input)
        layout.addWidget(button)
        layout.addWidget(self._error)
        layout.addStretch(1)

    def _login(self) -> None:
        if self._auth_service.login(self._key_input.text()):
            self.close()
            self.accepted.emit()
            return
        self._error.setText("Неверный ключ доступа")
