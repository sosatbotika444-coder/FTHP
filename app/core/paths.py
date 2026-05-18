from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

try:
    from platformdirs import user_cache_dir, user_config_dir, user_data_dir, user_log_dir
except ModuleNotFoundError:
    user_cache_dir = user_config_dir = user_data_dir = user_log_dir = None  # type: ignore[assignment]


@dataclass(frozen=True, slots=True)
class AppPaths:
    """Centralized, platform-aware filesystem locations."""

    root: Path
    data_dir: Path
    config_dir: Path
    cache_dir: Path
    log_dir: Path
    exports_dir: Path
    screenshots_dir: Path

    @classmethod
    def create(cls, root: Path) -> "AppPaths":
        app_name = "FTHP AI Desktop"
        if user_data_dir is None:
            base = Path.home() / "AppData" / "Local" / "FTHP" / app_name
            data = base / "data"
            config = base / "config"
            cache = base / "cache"
            logs = base / "logs"
        else:
            data = Path(user_data_dir(app_name, "FTHP"))
            config = Path(user_config_dir(app_name, "FTHP"))
            cache = Path(user_cache_dir(app_name, "FTHP"))
            logs = Path(user_log_dir(app_name, "FTHP"))
        exports = data / "exports"
        screenshots = data / "screenshots"
        paths = cls(
            root=root,
            data_dir=data,
            config_dir=config,
            cache_dir=cache,
            log_dir=logs,
            exports_dir=exports,
            screenshots_dir=screenshots,
        )
        paths.ensure()
        return paths

    @property
    def settings_file(self) -> Path:
        return self.config_dir / "settings.json"

    @property
    def database_file(self) -> Path:
        return self.data_dir / "fthp.sqlite3"

    @property
    def session_file(self) -> Path:
        return self.config_dir / "session.bin"

    def ensure(self) -> None:
        for path in (
            self.data_dir,
            self.config_dir,
            self.cache_dir,
            self.log_dir,
            self.exports_dir,
            self.screenshots_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)
