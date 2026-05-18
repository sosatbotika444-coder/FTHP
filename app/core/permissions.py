from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from app.core.config import SecuritySettings


class Permission(StrEnum):
    READ_SYSTEM = "read_system"
    KILL_PROCESS = "kill_process"
    CONTROL_SERVICE = "control_service"
    CLEAN_SYSTEM = "clean_system"
    USE_AI = "use_ai"
    EXPORT_FILES = "export_files"
    API_SERVER = "api_server"


@dataclass(slots=True)
class PermissionManager:
    """Runtime permissions backed by security settings."""

    security: SecuritySettings

    def allowed(self, permission: Permission) -> bool:
        if permission is Permission.KILL_PROCESS:
            return self.security.allow_process_kill and not self.security.sandbox_mode
        if permission is Permission.CONTROL_SERVICE:
            return self.security.allow_service_control and not self.security.sandbox_mode
        if permission is Permission.CLEAN_SYSTEM:
            return self.security.allow_cleaners and not self.security.sandbox_mode
        if permission is Permission.API_SERVER:
            return self.security.allow_api_server
        return True
