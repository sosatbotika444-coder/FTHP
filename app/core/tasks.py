from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar


T = TypeVar("T")


class BackgroundTaskRunner:
    """Tiny async/sync bridge for background work outside the UI thread."""

    def __init__(self, max_workers: int = 4) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="fthp-bg")

    async def run_sync(self, func: Callable[..., T], *args: object) -> T:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._executor, func, *args)

    async def run_async(self, coro: Awaitable[T]) -> T:
        return await coro

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
