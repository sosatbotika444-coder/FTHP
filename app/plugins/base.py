from __future__ import annotations

from abc import ABC, abstractmethod

from app.core.events import EventBus


class Plugin(ABC):
    name: str
    version: str = "0.1.0"

    @abstractmethod
    def activate(self, event_bus: EventBus) -> None:
        """Register plugin hooks."""

    def deactivate(self) -> None:
        """Release plugin resources."""
