from __future__ import annotations

from pydantic import BaseModel, Field


class AIMessage(BaseModel):
    role: str
    content: str


class AIRequest(BaseModel):
    prompt: str
    system: str = ""
    history: list[AIMessage] = Field(default_factory=list)
    image_paths: list[str] = Field(default_factory=list)
    temperature: float = 0.2


class AIResponse(BaseModel):
    text: str
    provider: str
    model: str = ""
    tokens: int | None = None


class OCRResult(BaseModel):
    text: str = ""
    formulas: list[str] = Field(default_factory=list)
    engines: list[str] = Field(default_factory=list)
    confidence: float = 0.0


class PhotoSolution(BaseModel):
    extracted_text: str
    formulas: list[str] = Field(default_factory=list)
    answer: str
    steps: list[str] = Field(default_factory=list)
    explanation: str
    provider: str
    confidence: float = 0.0
