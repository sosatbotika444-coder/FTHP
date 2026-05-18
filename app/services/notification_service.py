from __future__ import annotations

from dataclasses import dataclass

from app.core.events import EventBus


@dataclass(frozen=True, slots=True)
class Notification:
    title: str
    message: str
    level: str = "info"


class NotificationService:
    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus

    def notify(self, title: str, message: str, level: str = "info") -> None:
        self._event_bus.publish("notification", notification=Notification(title, message, level))
