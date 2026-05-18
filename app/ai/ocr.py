from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from pathlib import Path

from app.ai.schemas import OCRResult


logger = logging.getLogger(__name__)


class OCREngine(ABC):
    name: str

    @abstractmethod
    async def read(self, image_path: Path) -> OCRResult:
        """Read text/formulas from an image."""


class TesseractEngine(OCREngine):
    name = "tesseract"

    async def read(self, image_path: Path) -> OCRResult:
        def _read() -> str:
            import pytesseract
            from PIL import Image

            return pytesseract.image_to_string(Image.open(image_path), lang="rus+eng")

        text = await asyncio.to_thread(_read)
        return OCRResult(text=text.strip(), engines=[self.name], confidence=0.72 if text.strip() else 0.0)


class EasyOCREngine(OCREngine):
    name = "easyocr"

    def __init__(self) -> None:
        self._reader: object | None = None

    async def read(self, image_path: Path) -> OCRResult:
        def _read() -> tuple[str, float]:
            import easyocr

            if self._reader is None:
                self._reader = easyocr.Reader(["ru", "en"], gpu=False)
            rows = self._reader.readtext(str(image_path))  # type: ignore[attr-defined]
            text = "\n".join(str(row[1]) for row in rows)
            confidence = float(sum(float(row[2]) for row in rows) / len(rows)) if rows else 0.0
            return text, confidence

        text, confidence = await asyncio.to_thread(_read)
        return OCRResult(text=text.strip(), engines=[self.name], confidence=confidence)


class Pix2TexEngine(OCREngine):
    name = "pix2tex"

    def __init__(self) -> None:
        self._model: object | None = None

    async def read(self, image_path: Path) -> OCRResult:
        def _read() -> str:
            from PIL import Image
            from pix2tex.cli import LatexOCR

            if self._model is None:
                self._model = LatexOCR()
            return str(self._model(Image.open(image_path)))  # type: ignore[misc,operator]

        formula = await asyncio.to_thread(_read)
        return OCRResult(formulas=[formula.strip()] if formula.strip() else [], engines=[self.name], confidence=0.7)


class OCRPipeline:
    """Runs optional OCR engines lazily and merges their results."""

    def __init__(self) -> None:
        self._engine_types: list[type[OCREngine]] = [TesseractEngine, EasyOCREngine, Pix2TexEngine]
        self._engines: list[OCREngine] | None = None

    def _load_engines(self) -> list[OCREngine]:
        if self._engines is not None:
            return self._engines
        engines: list[OCREngine] = []
        for engine_type in self._engine_types:
            try:
                engines.append(engine_type())
            except Exception:
                logger.exception("Failed to initialize OCR engine %s", engine_type.__name__)
        self._engines = engines
        return engines

    async def read(self, image_path: str | Path) -> OCRResult:
        path = Path(image_path)
        text_parts: list[str] = []
        formulas: list[str] = []
        engines: list[str] = []
        confidences: list[float] = []

        for engine in self._load_engines():
            try:
                result = await engine.read(path)
            except Exception as exc:
                logger.info("OCR engine %s unavailable: %s", engine.name, exc)
                continue
            if result.text:
                text_parts.append(result.text)
            formulas.extend(result.formulas)
            engines.extend(result.engines)
            confidences.append(result.confidence)

        confidence = sum(confidences) / len(confidences) if confidences else 0.0
        return OCRResult(
            text="\n".join(dict.fromkeys(text_parts)),
            formulas=list(dict.fromkeys(formulas)),
            engines=list(dict.fromkeys(engines)),
            confidence=round(confidence, 2),
        )
