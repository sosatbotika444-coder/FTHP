from __future__ import annotations

from app.core.secrets import SecretStore
from app.core.security import SecureVault


def test_secret_store_encrypts_values(tmp_path) -> None:
    path = tmp_path / "secrets.bin"
    store = SecretStore(path, SecureVault())

    store.set("openrouter_api_key", "secret-value")

    assert store.get("openrouter_api_key") == "secret-value"
    assert b"secret-value" not in path.read_bytes()
