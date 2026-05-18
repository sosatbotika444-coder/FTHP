from __future__ import annotations

import os
from pathlib import Path

from openai import OpenAI

from app.core.config import SettingsManager
from app.core.paths import AppPaths
from app.core.secrets import SecretStore
from app.core.security import SecureVault


def main() -> None:
    paths = AppPaths.create(Path.cwd())
    settings = SettingsManager(paths.settings_file).settings
    secrets = SecretStore(paths.config_dir / "secrets.bin", SecureVault())
    api_key = secrets.get("openrouter_api_key") or os.environ.get("OPENROUTER_API_KEY", "")

    if not api_key:
        raise RuntimeError("OpenRouter API key is not configured")

    client = OpenAI(
        base_url=settings.ai.openrouter_base_url,
        api_key=api_key,
        timeout=settings.ai.request_timeout_seconds,
    )
    response = client.chat.completions.create(
        model=settings.ai.openrouter_model,
        messages=[
            {"role": "system", "content": "You are a helpful safety assistant."},
            {"role": "user", "content": "Reply with exactly: OK"},
        ],
        max_tokens=settings.ai.openrouter_max_tokens,
        temperature=0.2,
        extra_headers={
            "HTTP-Referer": settings.ai.openrouter_http_referer,
            "X-Title": settings.ai.openrouter_app_title,
        },
    )
    print(response.choices[0].message.content)


if __name__ == "__main__":
    main()
