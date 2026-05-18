from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QWidget

from app.services.screenshot_service import ScreenshotService


class ScreenCropOverlay(QWidget):
    captured = Signal(object)
    cancelled = Signal()

    def __init__(self, screenshot_service: ScreenshotService) -> None:
        super().__init__()
        self._service = screenshot_service
        self._screen = QApplication.primaryScreen()
        self._pixmap = self._screen.grabWindow(0) if self._screen is not None else QPixmap()
        self._origin = QPoint()
        self._selection = QRect()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setCursor(Qt.CursorShape.CrossCursor)
        if self._screen is not None:
            self.setGeometry(self._screen.geometry())

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self._pixmap)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 120))
        if not self._selection.isNull():
            painter.drawPixmap(self._selection, self._pixmap, self._selection)
            painter.setPen(QPen(QColor("#7dd3fc"), 2))
            painter.drawRect(self._selection)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self._origin = event.position().toPoint()
            self._selection = QRect(self._origin, self._origin)
            self.update()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        self._selection = QRect(self._origin, event.position().toPoint()).normalized()
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        if event.button() != Qt.MouseButton.LeftButton:
            return
        rect = self._selection.normalized()
        if rect.width() < 8 or rect.height() < 8:
            self.cancelled.emit()
            self.close()
            return
        path = self._service.next_path()
        self._pixmap.copy(rect).save(str(path), "PNG")
        self.captured.emit(path)
        self.close()

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() == Qt.Key.Key_Escape:
            self.cancelled.emit()
            self.close()
