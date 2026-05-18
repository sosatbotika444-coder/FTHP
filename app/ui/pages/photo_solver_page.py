from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThreadPool, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFileDialog, QLabel, QComboBox, QTextEdit, QVBoxLayout, QWidget

from app.ai.photo_solver import PhotoSolverService
from app.ai.study import SUBJECTS
from app.core.di import ServiceContainer
from app.services.screenshot_service import ScreenshotService
from app.ui.screen_crop import ScreenCropOverlay
from app.ui.widgets import PageHeader, Toolbar, square_button
from app.ui.workers import Worker


class PhotoSolverPage(QWidget):
    def __init__(self, container: ServiceContainer) -> None:
        super().__init__()
        self._solver = container.resolve(PhotoSolverService)
        self._screenshots = container.resolve(ScreenshotService)
        self._image_path: Path | None = None
        self._crop_overlay: ScreenCropOverlay | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)
        layout.addWidget(PageHeader("Photo Solver", "OCR, формулы и пошаговое решение задач по изображению."))

        toolbar = Toolbar()
        self._subject = QComboBox()
        self._subject.addItems(SUBJECTS)
        open_button = square_button("Открыть фото")
        open_button.clicked.connect(self._open_image)
        crop_button = square_button("Обрезать с экрана", "SecondaryButton")
        crop_button.clicked.connect(self._crop_from_screen)
        solve_button = square_button("Решить")
        solve_button.clicked.connect(self._solve)
        toolbar.layout.addWidget(self._subject)
        toolbar.layout.addWidget(open_button)
        toolbar.layout.addWidget(crop_button)
        toolbar.layout.addWidget(solve_button)
        layout.addWidget(toolbar)

        self._preview = QLabel("Изображение не выбрано")
        self._preview.setObjectName("ImagePreview")
        self._preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview.setMinimumHeight(230)
        self._result = QTextEdit()
        self._result.setReadOnly(True)
        layout.addWidget(self._preview)
        layout.addWidget(self._result, 1)

    def _open_image(self) -> None:
        file_name, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите изображение",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)",
        )
        if not file_name:
            return
        self._set_image(Path(file_name))

    def _crop_from_screen(self) -> None:
        self._crop_overlay = ScreenCropOverlay(self._screenshots)
        self._crop_overlay.captured.connect(self._set_image)
        self._crop_overlay.cancelled.connect(lambda: self._result.setPlainText("Обрезка отменена."))
        self._crop_overlay.showFullScreen()

    def _set_image(self, path: Path) -> None:
        self._image_path = path
        pixmap = QPixmap(str(path))
        self._preview.setPixmap(
            pixmap.scaled(
                self._preview.width(),
                self._preview.height(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        self._result.setPlainText(f"Изображение загружено:\n{path}")

    def _solve(self) -> None:
        if self._image_path is None:
            self._result.setPlainText("Сначала выберите изображение.")
            return
        self._result.setPlainText("Распознаю и решаю...")
        worker = Worker(self._solver.solve_image, self._image_path, self._subject.currentText())
        worker.signals.result.connect(self._show_solution)
        worker.signals.error.connect(lambda error: self._result.setPlainText(error))
        QThreadPool.globalInstance().start(worker)

    def _show_solution(self, solution: object) -> None:
        text = (
            f"Provider: {solution.provider}\n"
            f"Confidence: {solution.confidence}\n\n"
            f"Extracted text:\n{solution.extracted_text}\n\n"
            f"Formulas:\n{chr(10).join(solution.formulas)}\n\n"
            f"Answer:\n{solution.answer}\n\n"
            f"Explanation:\n{solution.explanation}"
        )
        self._result.setPlainText(text)
