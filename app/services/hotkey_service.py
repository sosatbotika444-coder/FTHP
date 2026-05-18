from __future__ import annotations

from app.core.events import EventBus


class HotkeyService:
    """Hotkey registry scaffold; Qt shortcuts are attached in UI widgets."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus
        self._registered: dict[str, str] = {}

    def register(self, sequence: str, action: str) -> None:
        self._registered[sequence] = action

    def trigger(self, sequence: str) -> None:
        action = self._registered.get(sequence)
        if action:
            self._event_bus.publish("hotkey", sequence=sequence, action=action)

    def registered(self) -> dict[str, str]:
        return dict(self._registered)
