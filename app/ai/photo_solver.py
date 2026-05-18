from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.ai.ocr import OCRPipeline
from app.ai.providers import AIProviderRegistry
from app.ai.schemas import AIRequest, PhotoSolution
from app.ai.study import StudyAssistantService
from app.ai.subject_prompts import build_subject_system_prompt


@dataclass(slots=True)
class PhotoSolverService:
    provider_registry: AIProviderRegistry
    ocr_pipeline: OCRPipeline
    study_service: StudyAssistantService

    async def solve_image(self, image_path: str | Path, subject: str = "Математика") -> PhotoSolution:
        ocr = await self.ocr_pipeline.read(image_path)
        material = ocr.text
        if ocr.formulas:
            material = f"{material}\n\nФормулы:\n" + "\n".join(ocr.formulas)
        if not material.strip():
            material = (
                "OCR не смог надежно извлечь текст. "
                "Опиши видимую задачу по изображению и дай универсальный алгоритм решения."
            )

        prompt = (
            "Реши учебную задачу с изображения как Photomath/Gemini Vision.\n"
            f"Предмет: {subject}\n"
            "Нужно: распознать условие, дать финальный ответ, пошаговое решение, "
            "проверку и простое объяснение.\n\n"
            f"Извлеченный материал:\n{material}"
        )
        response = await self.provider_registry.generate(
            AIRequest(
                prompt=prompt,
                system=build_subject_system_prompt(
                    subject,
                    "Решение задачи",
                    (
                        "Это vision/photo solver. Сначала внимательно прочитай изображение, "
                        "сравни его с OCR-текстом, исправь ошибки распознавания и только потом решай."
                    ),
                ),
                image_paths=[str(image_path)],
                temperature=0.05,
            )
        )
        steps = self._extract_steps(response.text)
        answer = self._extract_answer(response.text)
        return PhotoSolution(
            extracted_text=ocr.text,
            formulas=ocr.formulas,
            answer=answer,
            steps=steps,
            explanation=response.text,
            provider=response.provider,
            confidence=ocr.confidence,
        )

    def _extract_steps(self, text: str) -> list[str]:
        lines = [line.strip(" -\t") for line in text.splitlines() if line.strip()]
        numbered = [line for line in lines if line[:2].rstrip(".").isdigit()]
        return numbered[:12] if numbered else lines[:8]

    def _extract_answer(self, text: str) -> str:
        for line in reversed(text.splitlines()):
            lowered = line.lower()
            if "ответ" in lowered or "answer" in lowered:
                return line.strip()
        return text.strip().splitlines()[-1] if text.strip() else "Ответ не найден"
