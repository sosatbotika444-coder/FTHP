from __future__ import annotations

import logging
import sys
import threading
import traceback


logger = logging.getLogger(__name__)


def install_crash_handler() -> None:
    """Install global exception hooks for defensive crash logging."""

    def handle_exception(exc_type: type[BaseException], exc: BaseException, tb: object) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc, tb)
            return
        logger.critical("Unhandled exception", exc_info=(exc_type, exc, tb))

    def handle_thread_exception(args: threading.ExceptHookArgs) -> None:
        logger.critical(
            "Unhandled thread exception in %s\n%s",
            args.thread.name if args.thread else "unknown",
            "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)),
        )

    sys.excepthook = handle_exception
    threading.excepthook = handle_thread_exception
