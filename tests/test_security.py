from __future__ import annotations

from app.core.config import SecuritySettings
from app.core.security import AuthService, SecureVault


def test_auth_accepts_only_configured_key(tmp_path) -> None:
    service = AuthService(
        session_file=tmp_path / "session.bin",
        security=SecuritySettings(),
        vault=SecureVault(),
    )

    assert service.validate_key("vivi111")
    assert not service.validate_key("wrong")


def test_auth_session_is_encrypted_and_round_trips(tmp_path) -> None:
    session_file = tmp_path / "session.bin"
    service = AuthService(session_file=session_file, security=SecuritySettings(), vault=SecureVault())

    assert service.login("vivi111")
    assert service.has_valid_session()
    assert b"vivi111" not in session_file.read_bytes()
