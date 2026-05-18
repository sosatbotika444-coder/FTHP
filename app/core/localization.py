from __future__ import annotations

from dataclasses import dataclass


_MESSAGES: dict[str, dict[str, str]] = {
    "ru": {
        "dashboard": "Панель",
        "system": "Система",
        "study": "Учеба",
        "photo_solver": "Фото-решатель",
        "chat": "AI чат",
        "notes": "Заметки",
        "tools": "Инструменты",
        "settings": "Настройки",
    },
    "en": {
        "dashboard": "Dashboard",
        "system": "System",
        "study": "Study",
        "photo_solver": "Photo Solver",
        "chat": "AI Chat",
        "notes": "Notes",
        "tools": "Tools",
        "settings": "Settings",
    },
}


@dataclass(slots=True)
class Translator:
    locale: str = "ru"

    def tr(self, key: str) -> str:
        return _MESSAGES.get(self.locale, _MESSAGES["ru"]).get(key, key)
