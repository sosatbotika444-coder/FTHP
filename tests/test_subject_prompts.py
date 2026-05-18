from __future__ import annotations

from app.ai.study import SUBJECTS
from app.ai.subject_prompts import SUBJECT_PROFILES, build_subject_system_prompt


def test_every_subject_has_dedicated_prompt_profile() -> None:
    assert set(SUBJECTS).issubset(set(SUBJECT_PROFILES))


def test_subject_prompt_contains_accuracy_contract() -> None:
    prompt = build_subject_system_prompt("Физика", "Решение задачи")

    assert "Правила точности" in prompt
    assert "Проверка" in prompt
    assert "единицы" in prompt or "СИ" in prompt


def test_humanities_prompt_separates_fact_and_interpretation() -> None:
    prompt = build_subject_system_prompt("История", "Объяснение темы")

    assert "факт" in prompt.lower()
    assert "причины" in prompt.lower()
    assert "последствия" in prompt.lower()
