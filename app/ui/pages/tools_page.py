from __future__ import annotations

from PySide6.QtWidgets import QApplication, QListWidget, QTextEdit, QVBoxLayout, QWidget

from app.core.di import ServiceContainer
from app.services.clipboard_service import ClipboardHistoryService
from app.services.export_service import ExportService
from app.services.screenshot_service import ScreenshotService
from app.ui.widgets import PageHeader, Toolbar, square_button


class ToolsPage(QWidget):
    def __init__(self, container: ServiceContainer) -> None:
        super().__init__()
        self._screenshots = container.resolve(ScreenshotService)
        self._clipboard = container.resolve(ClipboardHistoryService)
        self._export = container.resolve(ExportService)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)
        layout.addWidget(PageHeader("Инструменты", "Скриншоты, clipboard manager и быстрый экспорт."))

        toolbar = Toolbar()
        screenshot = square_button("Screenshot")
        screenshot.clicked.connect(self._capture)
        refresh_clipboard = square_button("Clipboard refresh", "SecondaryButton")
        refresh_clipboard.clicked.connect(self._refresh_clipboard)
        export_pdf = square_button("Export PDF", "SecondaryButton")
        export_pdf.clicked.connect(lambda: self._export.export_pdf("tools-export", self._text.toPlainText()))
        toolbar.layout.addWidget(screenshot)
        toolbar.layout.addWidget(refresh_clipboard)
        toolbar.layout.addWidget(export_pdf)
        layout.addWidget(toolbar)

        self._text = QTextEdit()
        self._text.setPlaceholderText("Текст для быстрого экспорта...")
        self._clipboard_list = QListWidget()
        layout.addWidget(self._text)
        layout.addWidget(self._clipboard_list, 1)

        clipboard = QApplication.clipboard()
        clipboard.dataChanged.connect(self._refresh_clipboard)
        self._refresh_clipboard()

    def _capture(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        path = self._screenshots.next_path()
        pixmap = screen.grabWindow(0)
        pixmap.save(str(path), "PNG")
        self._text.setPlainText(f"Screenshot saved:\n{path}")

    def _refresh_clipboard(self) -> None:
        text = QApplication.clipboard().text()
        self._clipboard.add(text)
        self._clipboard_list.clear()
        for item in self._clipboard.items():
            self._clipboard_list.addItem(item.text[:160])
