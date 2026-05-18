from __future__ import annotations

from PySide6.QtCore import QThreadPool
from PySide6.QtWidgets import QComboBox, QTextEdit, QVBoxLayout, QWidget

from app.ai.study import MODES, SUBJECTS, StudyAssistantService
from app.core.di import ServiceContainer
from app.ui.widgets import PageHeader, Toolbar, square_button
from app.ui.workers import Worker


class StudyPage(QWidget):
    def __init__(self, container: ServiceContainer) -> None:
        super().__init__()
        self._study = container.resolve(StudyAssistantService)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)
        layout.addWidget(PageHeader("AI Study Assistant", "Все школьные предметы: объяснения, задачи, тесты, конспекты."))

        toolbar = Toolbar()
        self._subject = QComboBox()
        self._subject.addItems(SUBJECTS)
        self._mode = QComboBox()
        self._mode.addItems(MODES)
        run = square_button("Сгенерировать")
        run.clicked.connect(self._run)
        toolbar.layout.addWidget(self._subject)
        toolbar.layout.addWidget(self._mode)
        toolbar.layout.addWidget(run)
        layout.addWidget(toolbar)

        self._prompt = QTextEdit()
        self._prompt.setPlaceholderText("Введите тему, задачу, текст для проверки или запрос на тест...")
        self._prompt.setMinimumHeight(150)
        self._result = QTextEdit()
        self._result.setReadOnly(True)
        self._result.setPlaceholderText("Ответ появится здесь")
        layout.addWidget(self._prompt)
        layout.addWidget(self._result, 1)

    def _run(self) -> None:
        prompt = self._prompt.toPlainText().strip()
        if not prompt:
            return
        self._result.setPlainText("Думаю...")
        worker = Worker(self._study.run, self._subject.currentText(), self._mode.currentText(), prompt)
        worker.signals.result.connect(lambda text: self._result.setPlainText(str(text)))
        worker.signals.error.connect(lambda error: self._result.setPlainText(error))
        QThreadPool.globalInstance().start(worker)
