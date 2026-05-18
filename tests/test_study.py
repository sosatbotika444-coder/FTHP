from __future__ import annotations

import pytest

from app.ai.providers import LocalHeuristicProvider
from app.ai.schemas import AIRequest
from app.ai.study import MODES, SUBJECTS


def test_subject_catalog_covers_required_subjects() -> None:
    required = {
        "Математика",
        "Алгебра",
        "Геометрия",
        "Физика",
        "Химия",
        "Биология",
        "История",
        "География",
        "Литература",
        "Информатика",
        "Английский",
        "Русский",
        "Экономика",
        "Астрономия",
    }

    assert required.issubset(set(SUBJECTS))
    assert "Решение задачи" in MODES


@pytest.mark.asyncio
async def test_local_provider_solves_simple_expression() -> None:
    response = await LocalHeuristicProvider().generate(AIRequest(prompt="2 + 2 * 2"))

    assert "6" in response.text
    assert response.provider == "local"
