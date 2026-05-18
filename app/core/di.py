from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar, cast


T = TypeVar("T")


class ServiceContainer:
    """Minimal dependency injection container for app services."""

    def __init__(self) -> None:
        self._singletons: dict[type[Any] | str, Any] = {}
        self._factories: dict[type[Any] | str, Callable[["ServiceContainer"], Any]] = {}

    def register_instance(self, key: type[T] | str, instance: T) -> None:
        self._singletons[key] = instance

    def register_factory(self, key: type[T] | str, factory: Callable[["ServiceContainer"], T]) -> None:
        self._factories[key] = factory

    def resolve(self, key: type[T] | str) -> T:
        if key in self._singletons:
            return cast(T, self._singletons[key])
        if key in self._factories:
            instance = self._factories[key](self)
            self._singletons[key] = instance
            return cast(T, instance)
        raise KeyError(f"Service is not registered: {key!r}")
