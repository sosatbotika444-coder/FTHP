from __future__ import annotations

import sys
from pathlib import Path

from app.core.bootstrap import AppBootstrapper
from app.core.crash_handler import install_crash_handler
from app.core.logging import configure_logging


def main() -> int:
    """Start the Qt desktop application."""

    configure_logging()
    install_crash_handler()

    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QFont

    from app.ui.login_window import LoginWindow
    from app.ui.main_window import MainWindow
    from app.ui.theme import ThemeManager

    app = QApplication(sys.argv)
    app.setApplicationName("FTHP AI Desktop")
    app.setOrganizationName("FTHP")
    app.setFont(QFont("Segoe UI", 10))

    bootstrapper = AppBootstrapper(Path.cwd())
    container = bootstrapper.build()
    settings = bootstrapper.settings
    ThemeManager(app, settings).apply(settings.theme)

    auth_service = bootstrapper.auth_service

    def open_main_window() -> None:
        main_window = MainWindow(container=container, settings=settings)
        app.main_window = main_window  # type: ignore[attr-defined]
        main_window.show()
        bootstrapper.start_background_services()

    if auth_service.has_valid_session():
        open_main_window()
    else:
        login = LoginWindow(auth_service=auth_service)
        app.login_window = login  # type: ignore[attr-defined]
        login.accepted.connect(open_main_window)
        login.show()

    exit_code = app.exec()
    bootstrapper.shutdown()
    return exit_code
