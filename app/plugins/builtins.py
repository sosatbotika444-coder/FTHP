from __future__ import annotations

import logging

from app.core.events import Event, EventBus
from app.plugins.base import Plugin


logger = logging.getLogger(__name__)


class SystemHealthPlugin(Plugin):
    name = "system-health"
    version = "0.1.0"

    def activate(self, event_bus: EventBus) -> None:
        event_bus.subscribe("system.snapshot", self._on_snapshot)

    def _on_snapshot(self, event: Event) -> None:
        score = event.payload.get("health_score")
        if isinstance(score, int) and score < 60:
            logger.warning("PC health score is low: %s", score)
