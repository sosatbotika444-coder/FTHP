from __future__ import annotations

import base64
import getpass
import hashlib
import hmac
import json
import logging
import platform
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import SecuritySettings


logger = logging.getLogger(__name__)

_AUTH_SALT = bytes.fromhex("9d7a6f2358b41e0c5aa36f38421c17d2")
_EXPECTED_KEY_DIGEST = "4b0dffc87d029f596a2db9203b4bfa3d6cc9837c5916d552e923bd21c2664402"
_VAULT_SALT = bytes.fromhex("ecfd7062fb2b4b8196c6d4ddac72fc49")


def _pbkdf2_hex(value: str, salt: bytes = _AUTH_SALT, iterations: int = 210_000) -> str:
    return hashlib.pbkdf2_hmac("sha256", value.encode("utf-8"), salt, iterations).hex()


class SecureVault:
    """Machine-bound encrypted storage for small local secrets."""

    def __init__(self) -> None:
        machine_material = "|".join(
            [
                getpass.getuser(),
                platform.node(),
                platform.system(),
                platform.machine(),
            ]
        ).encode("utf-8")
        key = hashlib.pbkdf2_hmac("sha256", machine_material, _VAULT_SALT, 240_000, dklen=32)
        self._fernet = Fernet(base64.urlsafe_b64encode(key))

    def encrypt_json(self, payload: dict[str, Any]) -> bytes:
        return self._fernet.encrypt(json.dumps(payload, separators=(",", ":")).encode("utf-8"))

    def decrypt_json(self, token: bytes) -> dict[str, Any]:
        decrypted = self._fernet.decrypt(token)
        data = json.loads(decrypted.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Vault payload is not an object")
        return data


@dataclass(slots=True)
class AuthService:
    """Local authentication with encrypted session persistence."""

    session_file: Path
    security: SecuritySettings
    vault: SecureVault

    def validate_key(self, key: str) -> bool:
        digest = _pbkdf2_hex(key.strip())
        return hmac.compare_digest(digest, _EXPECTED_KEY_DIGEST)

    def login(self, key: str) -> bool:
        if not self.validate_key(key):
            return False
        payload = {
            "authenticated": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.session_file.parent.mkdir(parents=True, exist_ok=True)
        self.session_file.write_bytes(self.vault.encrypt_json(payload))
        return True

    def has_valid_session(self) -> bool:
        if not self.session_file.exists():
            return False
        try:
            payload = self.vault.decrypt_json(self.session_file.read_bytes())
            created_at = datetime.fromisoformat(str(payload["created_at"]))
            max_age = timedelta(days=self.security.remember_session_days)
            return bool(payload.get("authenticated")) and datetime.now(timezone.utc) - created_at <= max_age
        except (OSError, InvalidToken, KeyError, TypeError, ValueError):
            logger.info("Invalid local auth session; deleting it")
            self.logout()
            return False

    def logout(self) -> None:
        try:
            self.session_file.unlink(missing_ok=True)
        except OSError:
            logger.exception("Failed to delete session file")
