from __future__ import annotations

import logging
from pathlib import Path

from app import __version__
from app.ai.ocr import OCRPipeline
from app.ai.photo_solver import PhotoSolverService
from app.ai.providers import AIProviderRegistry
from app.ai.study import StudyAssistantService
from app.core.async_runtime import install_best_event_loop
from app.core.config import AppSettings, SettingsManager
from app.core.di import ServiceContainer
from app.core.events import EventBus
from app.core.paths import AppPaths
from app.core.permissions import PermissionManager
from app.core.security import AuthService, SecureVault
from app.core.secrets import SecretStore
from app.core.tasks import BackgroundTaskRunner
from app.core.updates import AutoUpdateService
from app.database.base import Database
from app.database.repositories import ChatRepository, NoteRepository, StudyRepository
from app.modules.education import EducationModule
from app.modules.system_control import SystemControlModule
from app.plugins.builtins import SystemHealthPlugin
from app.plugins.manager import PluginManager
from app.services.benchmark_service import BenchmarkService
from app.services.clipboard_service import ClipboardHistoryService
from app.services.export_service import ExportService
from app.services.hotkey_service import HotkeyService
from app.services.education_tools_service import EducationToolsService
from app.services.notification_service import NotificationService
from app.services.optimizer_service import OptimizerService
from app.services.screenshot_service import ScreenshotService
from app.services.system_service import SystemService


logger = logging.getLogger(__name__)


class AppBootstrapper:
    """Builds the application dependency graph."""

    def __init__(self, root: Path) -> None:
        self.paths = AppPaths.create(root)
        self.settings_manager = SettingsManager(self.paths.settings_file)
        self.settings: AppSettings = self.settings_manager.settings
        self.auth_service = AuthService(
            session_file=self.paths.session_file,
            security=self.settings.security,
            vault=SecureVault(),
        )
        self._container = ServiceContainer()
        self._api_server: object | None = None

    def build(self) -> ServiceContainer:
        install_best_event_loop()

        database = Database(self.paths.database_file)
        database.create_schema()

        event_bus = EventBus()
        permissions = PermissionManager(self.settings.security)
        task_runner = BackgroundTaskRunner()
        secret_store = SecretStore(self.paths.config_dir / "secrets.bin", SecureVault())
        provider_registry = AIProviderRegistry(self.settings.ai, secret_store)
        ocr_pipeline = OCRPipeline()

        self._container.register_instance(AppPaths, self.paths)
        self._container.register_instance(AppSettings, self.settings)
        self._container.register_instance(SettingsManager, self.settings_manager)
        self._container.register_instance(EventBus, event_bus)
        self._container.register_instance("event_bus", event_bus)
        self._container.register_instance(Database, database)
        self._container.register_instance(PermissionManager, permissions)
        self._container.register_instance(AuthService, self.auth_service)
        self._container.register_instance(SecretStore, secret_store)
        self._container.register_instance(BackgroundTaskRunner, task_runner)
        self._container.register_instance(AIProviderRegistry, provider_registry)
        self._container.register_instance(OCRPipeline, ocr_pipeline)

        self._container.register_factory(NoteRepository, lambda c: NoteRepository(database.session_factory))
        self._container.register_factory(ChatRepository, lambda c: ChatRepository(database.session_factory))
        self._container.register_factory(StudyRepository, lambda c: StudyRepository(database.session_factory))
        self._container.register_factory(SystemService, lambda c: SystemService(permissions))
        self._container.register_factory(OptimizerService, lambda c: OptimizerService(self.paths, permissions))
        self._container.register_factory(BenchmarkService, lambda c: BenchmarkService())
        self._container.register_factory(NotificationService, lambda c: NotificationService(event_bus))
        self._container.register_factory(EducationToolsService, lambda c: EducationToolsService(secret_store))
        self._container.register_factory(ClipboardHistoryService, lambda c: ClipboardHistoryService())
        self._container.register_factory(ScreenshotService, lambda c: ScreenshotService(self.paths))
        self._container.register_factory(ExportService, lambda c: ExportService(self.paths))
        self._container.register_factory(HotkeyService, lambda c: HotkeyService(event_bus))
        self._container.register_factory(
            StudyAssistantService,
            lambda c: StudyAssistantService(provider_registry, c.resolve(StudyRepository)),
        )
        self._container.register_factory(
            PhotoSolverService,
            lambda c: PhotoSolverService(
                provider_registry=provider_registry,
                ocr_pipeline=ocr_pipeline,
                study_service=c.resolve(StudyAssistantService),
            ),
        )
        self._container.register_factory(
            SystemControlModule,
            lambda c: SystemControlModule(
                system=c.resolve(SystemService),
                optimizer=c.resolve(OptimizerService),
                benchmark=c.resolve(BenchmarkService),
            ),
        )
        self._container.register_factory(
            EducationModule,
            lambda c: EducationModule(
                study=c.resolve(StudyAssistantService),
                photo_solver=c.resolve(PhotoSolverService),
            ),
        )
        self._container.register_factory(
            AutoUpdateService,
            lambda c: AutoUpdateService(current_version=__version__),
        )

        plugin_manager = PluginManager(event_bus)
        plugin_manager.register(SystemHealthPlugin())
        self._container.register_instance(PluginManager, plugin_manager)
        return self._container

    def start_background_services(self) -> None:
        if not self.settings.security.allow_api_server:
            return
        try:
            from app.backend.server import BackendServer

            self._api_server = BackendServer(self._container, self.settings)
            self._api_server.start()  # type: ignore[attr-defined]
        except Exception:
            logger.exception("Failed to start local API server")

    def shutdown(self) -> None:
        try:
            if self._api_server is not None:
                self._api_server.stop()  # type: ignore[attr-defined]
            self._container.resolve(PluginManager).shutdown()
            self._container.resolve(BackgroundTaskRunner).shutdown()
        except Exception:
            logger.exception("Shutdown failed")
