from __future__ import annotations

from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import ChatMessage, Note, StudyArtifact


SessionFactory = Callable[[], Session]


class NoteRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def list_notes(self) -> list[Note]:
        with self._session_factory() as session:
            return list(session.scalars(select(Note).order_by(Note.updated_at.desc())).all())

    def get(self, note_id: int) -> Note | None:
        with self._session_factory() as session:
            return session.get(Note, note_id)

    def save(self, title: str, body: str, note_id: int | None = None) -> Note:
        with self._session_factory() as session:
            note = session.get(Note, note_id) if note_id is not None else None
            if note is None:
                note = Note(title=title.strip() or "Untitled", body=body)
                session.add(note)
            else:
                note.title = title.strip() or "Untitled"
                note.body = body
            session.commit()
            session.refresh(note)
            return note

    def delete(self, note_id: int) -> None:
        with self._session_factory() as session:
            note = session.get(Note, note_id)
            if note is not None:
                session.delete(note)
                session.commit()


class ChatRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def add(self, role: str, content: str, provider: str = "local") -> ChatMessage:
        with self._session_factory() as session:
            message = ChatMessage(role=role, content=content, provider=provider)
            session.add(message)
            session.commit()
            session.refresh(message)
            return message

    def recent(self, limit: int = 50) -> list[ChatMessage]:
        with self._session_factory() as session:
            query = select(ChatMessage).order_by(ChatMessage.created_at.desc()).limit(limit)
            return list(reversed(session.scalars(query).all()))


class StudyRepository:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def add(self, subject: str, mode: str, prompt: str, result: str) -> StudyArtifact:
        with self._session_factory() as session:
            artifact = StudyArtifact(subject=subject, mode=mode, prompt=prompt, result=result)
            session.add(artifact)
            session.commit()
            session.refresh(artifact)
            return artifact

    def recent(self, subject: str | None = None, limit: int = 30) -> list[StudyArtifact]:
        with self._session_factory() as session:
            query = select(StudyArtifact).order_by(StudyArtifact.created_at.desc()).limit(limit)
            if subject:
                query = select(StudyArtifact).where(StudyArtifact.subject == subject).order_by(
                    StudyArtifact.created_at.desc()
                ).limit(limit)
            return list(session.scalars(query).all())
