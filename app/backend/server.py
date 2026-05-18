from __future__ import annotations

import logging
import threading

import uvicorn

from app.api import create_api
from app.core.config import AppSettings
from app.core.di import ServiceContainer


logger = logging.getLogger(__name__)


class BackendServer:
    """Run FastAPI in a low-priority background thread."""

    def __init__(self, container: ServiceContainer, settings: AppSettings) -> None:
        self._app = create_api(container)
        self._config = uvicorn.Config(
            self._app,
            host=settings.api_host,
            port=settings.api_port,
            log_level="warning",
            loop="asyncio",
        )
        self._server = uvicorn.Server(self._config)
        self._thread = threading.Thread(target=self._run, name="fthp-api", daemon=True)

    def start(self) -> None:
        if not self._thread.is_alive():
            self._thread.start()

    def stop(self) -> None:
        self._server.should_exit = True

    def _run(self) -> None:
        try:
            self._server.run()
        except Exception:
            logger.exception("API server stopped unexpectedly")
