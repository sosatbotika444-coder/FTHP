from __future__ import annotations

from app.ai.providers import OpenRouterProvider
from app.ai.schemas import AIRequest
from app.core.config import AISettings


def test_openrouter_provider_builds_multimodal_content(tmp_path) -> None:
    image = tmp_path / "sample.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n")
    provider = OpenRouterProvider(AISettings(), "dummy")

    content = provider._user_content(AIRequest(prompt="solve", image_paths=[str(image)]))

    assert isinstance(content, list)
    assert content[0]["type"] == "text"
    assert content[1]["type"] == "image_url"
    assert str(content[1]["image_url"]["url"]).startswith("data:image/png;base64,")


def test_openrouter_provider_uses_openrouter_headers() -> None:
    provider = OpenRouterProvider(AISettings(), "dummy")

    assert provider._extra_headers() == {
        "HTTP-Referer": "https://local.fthp.desktop",
        "X-Title": "FTHP AI Desktop",
    }
