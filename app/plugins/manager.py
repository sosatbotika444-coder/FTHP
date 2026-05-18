from __future__ import annotations

import logging

from app.core.events import EventBus
from app.plugins.base import Plugin


logger = logging.getLogger(__name__)


class PluginManager:
    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus
        self._plugins: dict[str, Plugin] = {}

    def register(self, plugin: Plugin) -> None:
        self._plugins[plugin.name] = plugin
        plugin.activate(self._event_bus)
        logger.info("Plugin activated: %s", plugin.name)

    def names(self) -> list[str]:
        return sorted(self._plugins)

    def shutdown(self) -> None:
        for plugin in self._plugins.values():
            plugin.deactivate()
