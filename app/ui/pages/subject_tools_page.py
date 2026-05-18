from __future__ import annotations

from PySide6.QtCore import QThreadPool, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QSplitter,
    QTextBrowser,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.ai.study import StudyAssistantService
from app.core.di import ServiceContainer
from app.core.paths import AppPaths
from app.services.education_tools_service import EducationToolsService, GeoPoint
from app.ui.widgets import PageHeader, Toolbar, square_button
from app.ui.workers import Worker


class SubjectToolsPage(QWidget):
    def __init__(self, container: ServiceContainer) -> None:
        super().__init__()
        self._tools = container.resolve(EducationToolsService)
        self._study = container.resolve(StudyAssistantService)
        self._paths = container.resolve(AppPaths)
        self._catalog = self._tools.catalog()
        self._current_point: GeoPoint | None = None
        self._has_webengine = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)
        layout.addWidget(
            PageHeader(
                "Предметные лаборатории",
                "Для каждого предмета отдельный рабочий инструмент: карты, timeline, молекулы, книги, данные и AI.",
            )
        )

        splitter = QSplitter()
        self._subjects = QListWidget()
        self._subjects.setMinimumWidth(190)
        self._subjects.setMaximumWidth(260)
        for spec in self._catalog:
            self._subjects.addItem(spec.subject)
        self._subjects.currentRowChanged.connect(self._select_subject)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(12, 0, 0, 0)
        right_layout.setSpacing(12)

        self._card_grid = QGridLayout()
        self._card_grid.setSpacing(10)
        right_layout.addLayout(self._card_grid)

        toolbar = Toolbar()
        self._action = QComboBox()
        self._ai_button = square_button("AI выполнить")
        self._external_button = square_button("Внешний источник", "SecondaryButton")
        self._map_button = square_button("Карта", "SecondaryButton")
        self._ai_button.clicked.connect(self._run_ai)
        self._external_button.clicked.connect(self._run_external)
        self._map_button.clicked.connect(self._open_map)
        toolbar.layout.addWidget(self._action)
        toolbar.layout.addWidget(self._ai_button)
        toolbar.layout.addWidget(self._external_button)
        toolbar.layout.addWidget(self._map_button)
        right_layout.addWidget(toolbar)

        self._prompt = QTextEdit()
        self._prompt.setPlaceholderText("Введите тему, место, вещество, книгу, страну+индикатор или задачу...")
        self._prompt.setMaximumHeight(120)
        self._output = QTextEdit()
        self._output.setReadOnly(True)
        self._map_host = self._create_map_host()

        right_layout.addWidget(self._prompt)
        right_layout.addWidget(self._output, 1)
        right_layout.addWidget(self._map_host, 1)

        splitter.addWidget(self._subjects)
        splitter.addWidget(right)
        splitter.setSizes([220, 900])
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)
        self._subjects.setCurrentRow(0)

    def _create_map_host(self) -> QWidget:
        try:
            from PySide6.QtWebEngineWidgets import QWebEngineView

            view = QWebEngineView()
            view.setMinimumHeight(260)
            self._has_webengine = True
            return view
        except Exception:
            browser = QTextBrowser()
            browser.setOpenExternalLinks(True)
            browser.setMinimumHeight(180)
            self._has_webengine = False
            browser.setHtml("WebEngine недоступен. Карта откроется внешней ссылкой после поиска места.")
            return browser

    def _select_subject(self, row: int) -> None:
        if row < 0:
            return
        spec = self._catalog[row]
        self._action.clear()
        self._action.addItems(spec.actions)
        self._render_cards(spec)
        self._map_button.setVisible(spec.subject == "География")
        self._output.setPlainText(
            f"{spec.title}\n\n{spec.description}\n\n"
            f"Источники: {', '.join(spec.sources)}\n"
            f"API ключи: {', '.join(spec.api_keys) if spec.api_keys else 'не нужны'}"
        )

    def _render_cards(self, selected) -> None:
        while self._card_grid.count():
            item = self._card_grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        cards = [
            ("Инструмент", f"{selected.title}\n{selected.description}"),
            ("Действия", "\n".join(f"- {action}" for action in selected.actions)),
            ("Источники", "\n".join(selected.sources)),
            ("API ключи", "\n".join(selected.api_keys) if selected.api_keys else "Для этого источника ключ не нужен"),
        ]
        for index, (title_text, body_text) in enumerate(cards):
            card = QFrame()
            card.setObjectName("MetricCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(16, 14, 16, 14)
            card_layout.setSpacing(8)
            title = QLabel(title_text)
            title.setObjectName("CardTitle")
            title.setWordWrap(True)
            body = QLabel(body_text)
            body.setObjectName("CardMeta")
            body.setWordWrap(True)
            card_layout.addWidget(title)
            card_layout.addWidget(body)
            self._card_grid.addWidget(card, index // 2, index % 2)

    def _current_subject(self) -> str:
        row = max(0, self._subjects.currentRow())
        return self._catalog[row].subject

    def _run_ai(self) -> None:
        subject = self._current_subject()
        action = self._action.currentText()
        prompt = self._tools.build_ai_prompt(subject, action, self._prompt.toPlainText())
        self._output.setPlainText("AI готовит результат...")
        worker = Worker(self._study.run, subject, action, prompt)
        worker.signals.result.connect(lambda text: self._output.setPlainText(str(text)))
        worker.signals.error.connect(lambda error: self._output.setPlainText(error))
        QThreadPool.globalInstance().start(worker)

    def _run_external(self) -> None:
        subject = self._current_subject()
        query = self._prompt.toPlainText().strip()
        self._output.setPlainText("Запрашиваю внешний источник...")
        worker = Worker(self._tools.run_external_lookup, subject, query)
        worker.signals.result.connect(lambda text: self._output.setPlainText(str(text)))
        worker.signals.error.connect(lambda error: self._output.setPlainText(error))
        QThreadPool.globalInstance().start(worker)

    def _open_map(self) -> None:
        place = self._prompt.toPlainText().strip()
        if not place:
            self._output.setPlainText("Введите место, например: Москва, Байкал, Tokyo, Andes.")
            return
        self._output.setPlainText("Ищу место и строю карту...")
        worker = Worker(self._tools.geocode, place)
        worker.signals.result.connect(self._render_map)
        worker.signals.error.connect(lambda error: self._output.setPlainText(error))
        QThreadPool.globalInstance().start(worker)

    def _render_map(self, point: object) -> None:
        if point is None:
            self._output.setPlainText("Место не найдено.")
            return
        self._current_point = point
        html = self._tools.leaflet_html(point)
        if self._has_webengine:
            self._map_host.setHtml(html)  # type: ignore[attr-defined]
        else:
            self._map_host.setHtml(self._fallback_map_html(point))  # type: ignore[attr-defined]
        self._output.setPlainText(
            f"{point.name}\nКоординаты: {point.latitude:.5f}, {point.longitude:.5f}\n\n{point.details}"
        )

    def _fallback_map_html(self, point: GeoPoint) -> str:
        url = f"https://www.openstreetmap.org/?mlat={point.latitude}&mlon={point.longitude}#map=8/{point.latitude}/{point.longitude}"
        path = self._paths.cache_dir / "fthp_subject_map.html"
        path.write_text(self._tools.leaflet_html(point), encoding="utf-8")
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        return f'<a href="{url}">Открыть место на OpenStreetMap</a>'
