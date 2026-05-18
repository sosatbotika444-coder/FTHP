from __future__ import annotations

import asyncio
import logging
import platform


logger = logging.getLogger(__name__)


def install_best_event_loop() -> None:
    """Install uvloop where supported, falling back cleanly on Windows."""

    if platform.system().lower() == "windows":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        return
    try:
        import uvloop

        uvloop.install()
    except Exception:
        logger.info("uvloop is not available; using default asyncio loop")
