from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from app.ai.providers import AIProviderRegistry
from app.ai.schemas import AIRequest
from app.ai.subject_prompts import build_subject_system_prompt
from app.database.repositories import StudyRepository


class Subject(StrEnum):
    MATH = "Математика"
    ALGEBRA = "Алгебра"
    GEOMETRY = "Геометрия"
    PHYSICS = "Физика"
    CHEMISTRY = "Химия"
    BIOLOGY = "Биология"
    HISTORY = "История"
    GEOGRAPHY = "География"
    LITERATURE = "Литература"
    COMPUTER_SCIENCE = "Информатика"
    ENGLISH = "Английский"
    RUSSIAN = "Русский"
    ECONOMICS = "Экономика"
    ASTRONOMY = "Астрономия"


class StudyMode(StrEnum):
    EXPLAIN = "Объяснение темы"
    SOLVE = "Решение задачи"
    TEST = "Генерация теста"
    NOTES = "Конспект"
    CHEATSHEET = "Шпаргалка"
    QUIZ = "Quiz"
    ERROR_CHECK = "Проверка ошибок"


SUBJECTS: list[str] = [subject.value for subject in Subject]
MODES: list[str] = [mode.value for mode in StudyMode]


@dataclass(slots=True)
class StudyAssistantService:
    provider_registry: AIProviderRegistry
    repository: StudyRepository

    async def run(self, subject: str, mode: str, prompt: str) -> str:
        system = build_subject_system_prompt(subject, mode)
        formatted_prompt = self._format_prompt(subject, mode, prompt)
        response = await self.provider_registry.generate(
            AIRequest(prompt=formatted_prompt, system=system, temperature=0.08)
        )
        self.repository.add(subject=subject, mode=mode, prompt=prompt, result=response.text)
        return response.text

    def subject_catalog(self) -> dict[str, list[str]]:
        return {
            subject: [
                "объяснение тем",
                "решение задач",
                "генерация тестов",
                "конспекты",
                "шпаргалки",
                "quizzes",
                "проверка ошибок",
            ]
            for subject in SUBJECTS
        }

    def _format_prompt(self, subject: str, mode: str, prompt: str) -> str:
        templates = {
            StudyMode.EXPLAIN.value: "Объясни тему понятным языком, с примерами и мини-проверкой.",
            StudyMode.SOLVE.value: "Реши задачу строго пошагово и выдели финальный ответ.",
            StudyMode.TEST.value: "Сгенерируй тест с вариантами ответов и ключом.",
            StudyMode.NOTES.value: "Сделай краткий, но полезный конспект.",
            StudyMode.CHEATSHEET.value: "Сделай компактную шпаргалку с формулами/правилами.",
            StudyMode.QUIZ.value: "Сделай интерактивный quiz из 7 вопросов с ответами.",
            StudyMode.ERROR_CHECK.value: "Найди ошибки, объясни их и предложи исправленную версию.",
        }
        instruction = templates.get(mode, "Помоги с учебной задачей.")
        return f"Предмет: {subject}\nРежим: {mode}\nИнструкция: {instruction}\n\nМатериал пользователя:\n{prompt}"
