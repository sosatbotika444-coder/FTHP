from __future__ import annotations

from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ClipboardItem:
    text: str


class ClipboardHistoryService:
    """In-memory clipboard history; UI can feed it from QApplication.clipboard."""

    def __init__(self, max_items: int = 50) -> None:
        self._items: deque[ClipboardItem] = deque(maxlen=max_items)

    def add(self, text: str) -> None:
        text = text.strip()
        if not text:
            return
        if self._items and self._items[0].text == text:
            return
        self._items.appendleft(ClipboardItem(text=text))

    def items(self) -> list[ClipboardItem]:
        return list(self._items)

    def clear(self) -> None:
        self._items.clear()
