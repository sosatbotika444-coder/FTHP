from __future__ import annotations

import logging
from pathlib import Path

from cryptography.fernet import InvalidToken

from app.core.security import SecureVault


logger = logging.getLogger(__name__)


class SecretStore:
    """Encrypted key-value store for local API keys and other small secrets."""

    def __init__(self, path: Path, vault: SecureVault) -> None:
        self._path = path
        self._vault = vault

    def get(self, key: str, default: str = "") -> str:
        return str(self._load().get(key, default))

    def set(self, key: str, value: str) -> None:
        data = self._load()
        if value:
            data[key] = value
        else:
            data.pop(key, None)
        self._save(data)

    def all(self) -> dict[str, str]:
        return self._load()

    def _load(self) -> dict[str, str]:
        if not self._path.exists():
            return {}
        try:
            raw = self._vault.decrypt_json(self._path.read_bytes())
        except (OSError, InvalidToken, ValueError):
            logger.warning("Encrypted secret store is unreadable; ignoring it")
            return {}
        return {str(key): str(value) for key, value in raw.items()}

    def _save(self, data: dict[str, str]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_bytes(self._vault.encrypt_json(data))
