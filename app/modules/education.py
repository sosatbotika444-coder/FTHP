from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.ai.photo_solver import PhotoSolverService
from app.ai.schemas import PhotoSolution
from app.ai.study import SUBJECTS, StudyAssistantService


@dataclass(slots=True)
class EducationModule:
    study: StudyAssistantService
    photo_solver: PhotoSolverService

    def subjects(self) -> list[str]:
        return SUBJECTS

    async def ask(self, subject: str, mode: str, prompt: str) -> str:
        return await self.study.run(subject, mode, prompt)

    async def solve_photo(self, image_path: str | Path, subject: str) -> PhotoSolution:
        return await self.photo_solver.solve_image(image_path, subject)
