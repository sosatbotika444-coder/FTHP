from __future__ import annotations

from PySide6.QtCore import QPropertyAnimation, Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app.core.config import AppSettings
from app.core.di import ServiceContainer
from app.core.events import Event
from app.ui.pages.ai_chat_page import AIChatPage
from app.ui.pages.dashboard_page import DashboardPage
from app.ui.pages.notes_page import NotesPage
from app.ui.pages.photo_solver_page import PhotoSolverPage
from app.ui.pages.settings_page import SettingsPage
from app.ui.pages.study_page import StudyPage
from app.ui.pages.subject_tools_page import SubjectToolsPage
from app.ui.pages.system_page import SystemPage
from app.ui.pages.tools_page import ToolsPage


class MainWindow(QMainWindow):
    def __init__(self, container: ServiceContainer, settings: AppSettings) -> None:
        super().__init__()
        self._container = container
        self._settings = settings
        self._buttons: list[QPushButton] = []
        self._page_titles: list[str] = []
        self.setWindowTitle("FTHP AI Desktop")
        self.resize(1280, 820)
        self.setMinimumSize(980, 640)

        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = self._build_sidebar()
        content_shell = QFrame()
        content_shell.setObjectName("ContentShell")
        shell_layout = QVBoxLayout(content_shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)

        topbar = self._build_topbar()
        self._stack = QStackedWidget()
        self._stack.setObjectName("ContentStack")

        pages = [
            ("Панель", DashboardPage(container)),
            ("Система", SystemPage(container)),
            ("Учеба", StudyPage(container)),
            ("Лаборатории", SubjectToolsPage(container)),
            ("Фото", PhotoSolverPage(container)),
            ("AI чат", AIChatPage(container)),
            ("Заметки", NotesPage(container)),
            ("Инструменты", ToolsPage(container)),
            ("Настройки", SettingsPage(container, settings)),
        ]
        for index, (title, page) in enumerate(pages):
            self._page_titles.append(title)
            self._stack.addWidget(page)
            button = self._nav_button(title, index)
            sidebar.layout().addWidget(button)  # type: ignore[union-attr]
        sidebar.layout().addStretch(1)  # type: ignore[union-attr]
        footer = QLabel("v0.1  |  local-first")
        footer.setObjectName("SidebarFooter")
        sidebar.layout().addWidget(footer)  # type: ignore[union-attr]

        root_layout.addWidget(sidebar)
        shell_layout.addWidget(topbar)
        shell_layout.addWidget(self._stack, 1)
        root_layout.addWidget(content_shell, 1)
        self.setCentralWidget(root)
        self.setStatusBar(QStatusBar())
        self._activate(0)
        self._wire_notifications()

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(212 if not self._settings.ui.compact_sidebar else 72)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(8)
        brand = QLabel("FTHP")
        brand.setObjectName("Brand")
        tagline = QLabel("AI Study OS")
        tagline.setObjectName("SidebarTagline")
        section = QLabel("Рабочее пространство")
        section.setObjectName("SidebarSection")
        layout.addWidget(brand)
        layout.addWidget(tagline)
        layout.addSpacing(14)
        layout.addWidget(section)
        return sidebar

    def _build_topbar(self) -> QFrame:
        topbar = QFrame()
        topbar.setObjectName("Topbar")
        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(24, 12, 24, 12)
        layout.setSpacing(12)
        self._top_title = QLabel("Панель")
        self._top_title.setObjectName("TopbarTitle")
        status = QLabel("OpenRouter | active")
        status.setObjectName("StatusPill")
        sandbox = QLabel("Sandbox mode")
        sandbox.setObjectName("StatusPillMuted")
        layout.addWidget(self._top_title)
        layout.addStretch(1)
        layout.addWidget(status)
        layout.addWidget(sandbox)
        return topbar

    def _nav_button(self, title: str, index: int) -> QPushButton:
        button = QPushButton(title)
        button.setObjectName("NavButton")
        button.setCheckable(True)
        button.setMinimumHeight(38)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda: self._activate(index))
        self._buttons.append(button)
        return button

    def _activate(self, index: int) -> None:
        self._stack.setCurrentIndex(index)
        if 0 <= index < len(self._page_titles):
            self._top_title.setText(self._page_titles[index])
        for button_index, button in enumerate(self._buttons):
            button.setChecked(button_index == index)
        if self._settings.ui.animations_enabled:
            animation = QPropertyAnimation(self._stack.currentWidget(), b"windowOpacity", self)
            animation.setDuration(120)
            animation.setStartValue(0.92)
            animation.setEndValue(1.0)
            animation.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

    def _wire_notifications(self) -> None:
        try:
            event_bus = self._container.resolve("event_bus")
        except KeyError:
            from app.core.events import EventBus

            event_bus = self._container.resolve(EventBus)

        def on_notification(event: Event) -> None:
            notification = event.payload.get("notification")
            if notification is not None:
                self.statusBar().showMessage(f"{notification.title}: {notification.message}", 6000)

        event_bus.subscribe("notification", on_notification)
