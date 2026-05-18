from __future__ import annotations

from PySide6.QtWidgets import QListWidget, QSplitter, QTextEdit, QLineEdit, QVBoxLayout, QWidget

from app.core.di import ServiceContainer
from app.database.models import Note
from app.database.repositories import NoteRepository
from app.services.export_service import ExportService
from app.ui.widgets import PageHeader, Toolbar, square_button


class NotesPage(QWidget):
    def __init__(self, container: ServiceContainer) -> None:
        super().__init__()
        self._repo = container.resolve(NoteRepository)
        self._export = container.resolve(ExportService)
        self._current_id: int | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)
        layout.addWidget(PageHeader("Заметки", "Локальные конспекты, решения, экспорт PDF/DOCX."))

        toolbar = Toolbar()
        new_button = square_button("Новая")
        save_button = square_button("Сохранить")
        delete_button = square_button("Удалить", "DangerButton")
        pdf_button = square_button("PDF", "SecondaryButton")
        docx_button = square_button("DOCX", "SecondaryButton")
        new_button.clicked.connect(self._new)
        save_button.clicked.connect(self._save)
        delete_button.clicked.connect(self._delete)
        pdf_button.clicked.connect(lambda: self._export.export_pdf(self._title.text(), self._body.toPlainText()))
        docx_button.clicked.connect(lambda: self._export.export_docx(self._title.text(), self._body.toPlainText()))
        for button in [new_button, save_button, delete_button, pdf_button, docx_button]:
            toolbar.layout.addWidget(button)
        layout.addWidget(toolbar)

        splitter = QSplitter()
        self._list = QListWidget()
        self._list.currentRowChanged.connect(self._select_note)
        editor = QWidget()
        editor_layout = QVBoxLayout(editor)
        self._title = QLineEdit()
        self._title.setPlaceholderText("Название")
        self._body = QTextEdit()
        self._body.setPlaceholderText("Текст заметки...")
        editor_layout.addWidget(self._title)
        editor_layout.addWidget(self._body, 1)
        splitter.addWidget(self._list)
        splitter.addWidget(editor)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)
        self._notes: list[Note] = []
        self._load()

    def _load(self) -> None:
        self._notes = self._repo.list_notes()
        self._list.clear()
        for note in self._notes:
            self._list.addItem(note.title)

    def _new(self) -> None:
        self._current_id = None
        self._title.clear()
        self._body.clear()

    def _save(self) -> None:
        note = self._repo.save(self._title.text(), self._body.toPlainText(), self._current_id)
        self._current_id = note.id
        self._load()

    def _delete(self) -> None:
        if self._current_id is not None:
            self._repo.delete(self._current_id)
        self._new()
        self._load()

    def _select_note(self, row: int) -> None:
        if row < 0 or row >= len(self._notes):
            return
        note = self._notes[row]
        self._current_id = note.id
        self._title.setText(note.title)
        self._body.setPlainText(note.body)
