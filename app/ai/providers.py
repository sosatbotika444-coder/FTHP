from __future__ import annotations

import asyncio
import ast
import base64
import logging
import mimetypes
import operator
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import httpx

from app.ai.schemas import AIRequest, AIResponse
from app.core.config import AISettings
from app.core.secrets import SecretStore


logger = logging.getLogger(__name__)


class AIProvider(ABC):
    name: str

    @abstractmethod
    async def generate(self, request: AIRequest) -> AIResponse:
        """Generate a response."""


class LocalHeuristicProvider(AIProvider):
    name = "local"

    async def generate(self, request: AIRequest) -> AIResponse:
        await asyncio.sleep(0)
        prompt = request.prompt.strip()
        return AIResponse(
            text=self._answer(prompt),
            provider=self.name,
            model="local-heuristic",
        )

    def _answer(self, prompt: str) -> str:
        maybe_math = self._try_math(prompt)
        if maybe_math:
            return maybe_math
        return (
            "Локальный AI режим активен.\n\n"
            "Я разберу задачу по шагам:\n"
            "1. Выделим известные данные и вопрос.\n"
            "2. Подберем правило, формулу или исторический/языковой контекст.\n"
            "3. Проверим ответ на смысл и единицы измерения.\n\n"
            f"Запрос: {prompt}\n\n"
            "Для максимально точного ответа подключите OpenAI, Gemini или Ollama в настройках."
        )

    def _try_math(self, prompt: str) -> str:
        arithmetic = self._try_safe_arithmetic(prompt)
        if arithmetic:
            return arithmetic
        try:
            import re

            import sympy as sp

            expression = prompt
            expression = expression.replace("^", "**")
            expression = re.sub(r"[^0-9a-zA-Zа-яА-Я+\-*/().= **]", " ", expression)
            if "=" in expression:
                left, right = expression.split("=", 1)
                x = sp.symbols("x")
                solution = sp.solve(sp.Eq(sp.sympify(left), sp.sympify(right)), x)
                return (
                    "Решение уравнения:\n"
                    f"1. Переносим выражения в символьную форму: {left.strip()} = {right.strip()}.\n"
                    f"2. Решаем относительно x.\n"
                    f"Ответ: x = {solution}"
                )
            tokens = re.findall(r"[0-9+\-*/(). **]+", expression)
            candidate = max(tokens, key=len).strip() if tokens else ""
            if len(candidate) >= 3 and any(operator in candidate for operator in "+-*/"):
                value = sp.simplify(candidate)
                return (
                    "Вычисление:\n"
                    f"1. Упрощаем выражение: {candidate}.\n"
                    f"2. Получаем результат: {value}.\n"
                    f"Ответ: {value}"
                )
        except Exception:
            return ""
        return ""

    def _try_safe_arithmetic(self, prompt: str) -> str:
        import re

        matches = re.findall(r"[0-9+\-*/().\s]+", prompt)
        candidate = max(matches, key=len).strip() if matches else ""
        if len(candidate) < 3 or not any(symbol in candidate for symbol in "+-*/"):
            return ""
        try:
            value = self._eval_arithmetic(ast.parse(candidate, mode="eval").body)
        except Exception:
            return ""
        return (
            "Вычисление:\n"
            f"1. Берем выражение: {candidate}.\n"
            "2. Выполняем действия по порядку: сначала скобки, затем умножение/деление, затем сложение/вычитание.\n"
            f"Ответ: {value:g}"
        )

    def _eval_arithmetic(self, node: ast.AST) -> float:
        binary_ops = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
        }
        unary_ops = {ast.UAdd: operator.pos, ast.USub: operator.neg}
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in binary_ops:
            left = self._eval_arithmetic(node.left)
            right = self._eval_arithmetic(node.right)
            return float(binary_ops[type(node.op)](left, right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in unary_ops:
            return float(unary_ops[type(node.op)](self._eval_arithmetic(node.operand)))
        raise ValueError("Unsupported arithmetic expression")


class OllamaProvider(AIProvider):
    name = "ollama"

    def __init__(self, settings: AISettings) -> None:
        self._settings = settings

    async def generate(self, request: AIRequest) -> AIResponse:
        payload = {
            "model": self._settings.ollama_model,
            "prompt": self._compose_prompt(request),
            "stream": False,
            "options": {"temperature": request.temperature},
        }
        async with httpx.AsyncClient(timeout=self._settings.request_timeout_seconds) as client:
            response = await client.post(f"{self._settings.ollama_base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
        return AIResponse(
            text=str(data.get("response", "")),
            provider=self.name,
            model=self._settings.ollama_model,
        )

    def _compose_prompt(self, request: AIRequest) -> str:
        parts = [request.system, *[f"{m.role}: {m.content}" for m in request.history], f"user: {request.prompt}"]
        return "\n".join(part for part in parts if part)


class OpenRouterProvider(AIProvider):
    name = "openrouter"

    def __init__(self, settings: AISettings, api_key: str) -> None:
        self._settings = settings
        self._api_key = api_key

    async def generate(self, request: AIRequest) -> AIResponse:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(
            base_url=self._settings.openrouter_base_url,
            api_key=self._api_key,
            timeout=self._settings.request_timeout_seconds,
        )
        response = await client.chat.completions.create(
            model=self._settings.openrouter_model,
            messages=self._messages(request),  # type: ignore[arg-type]
            max_tokens=self._settings.openrouter_max_tokens,
            temperature=request.temperature,
            extra_headers=self._extra_headers(),
        )
        text = response.choices[0].message.content or ""
        tokens = response.usage.total_tokens if response.usage else None
        return AIResponse(
            text=str(text),
            provider=self.name,
            model=self._settings.openrouter_model,
            tokens=tokens,
        )

    def _extra_headers(self) -> dict[str, str]:
        return {
            "HTTP-Referer": self._settings.openrouter_http_referer,
            "X-Title": self._settings.openrouter_app_title,
        }

    def _messages(self, request: AIRequest) -> list[dict[str, object]]:
        messages: list[dict[str, object]] = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        for message in request.history:
            role = message.role if message.role in {"user", "assistant", "system"} else "user"
            messages.append({"role": role, "content": message.content})
        messages.append({"role": "user", "content": self._user_content(request)})
        return messages

    def _user_content(self, request: AIRequest) -> str | list[dict[str, object]]:
        if not request.image_paths:
            return request.prompt
        content: list[dict[str, object]] = [{"type": "text", "text": request.prompt}]
        for image in request.image_paths:
            path = Path(image)
            if not path.exists() or not path.is_file():
                continue
            mime = mimetypes.guess_type(path.name)[0] or "image/png"
            encoded = base64.b64encode(path.read_bytes()).decode("ascii")
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime};base64,{encoded}"},
                }
            )
        return content


class OpenAIProvider(AIProvider):
    name = "openai"

    def __init__(self, settings: AISettings) -> None:
        self._settings = settings

    async def generate(self, request: AIRequest) -> AIResponse:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self._settings.openai_api_key, timeout=self._settings.request_timeout_seconds)
        messages = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        messages.extend(message.model_dump() for message in request.history)
        messages.append({"role": "user", "content": request.prompt})
        response = await client.chat.completions.create(
            model=self._settings.openai_model,
            messages=messages,
            temperature=request.temperature,
        )
        text = response.choices[0].message.content or ""
        tokens = response.usage.total_tokens if response.usage else None
        return AIResponse(text=text, provider=self.name, model=self._settings.openai_model, tokens=tokens)


class GeminiProvider(AIProvider):
    name = "gemini"

    def __init__(self, settings: AISettings) -> None:
        self._settings = settings

    async def generate(self, request: AIRequest) -> AIResponse:
        from google import genai

        client = genai.Client(api_key=self._settings.gemini_api_key)
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=self._settings.gemini_model,
            contents=self._compose_prompt(request),
        )
        return AIResponse(text=response.text or "", provider=self.name, model=self._settings.gemini_model)

    def _compose_prompt(self, request: AIRequest) -> str:
        parts = [request.system, *[f"{m.role}: {m.content}" for m in request.history], request.prompt]
        return "\n\n".join(part for part in parts if part)


@dataclass(slots=True)
class AIProviderRegistry:
    settings: AISettings
    secret_store: SecretStore | None = None

    def resolve(self, preferred: str | None = None) -> AIProvider:
        provider_name = preferred or self.settings.provider
        try:
            if provider_name == "openrouter":
                api_key = self._secret("openrouter_api_key") or os.environ.get("OPENROUTER_API_KEY", "")
                if api_key:
                    return OpenRouterProvider(self.settings, api_key)
            if provider_name == "openai" and self.settings.openai_api_key:
                return OpenAIProvider(self.settings)
            if provider_name == "gemini" and self.settings.gemini_api_key:
                return GeminiProvider(self.settings)
            if provider_name == "ollama":
                return OllamaProvider(self.settings)
        except Exception:
            logger.exception("Failed to initialize AI provider %s", provider_name)
        return LocalHeuristicProvider()

    async def generate(self, request: AIRequest, preferred: str | None = None) -> AIResponse:
        provider = self.resolve(preferred)
        try:
            return await provider.generate(request)
        except Exception as exc:
            logger.exception("Provider %s failed; falling back to local", provider.name)
            fallback_prompt = (
                f"{request.prompt}\n\n"
                f"Внешний провайдер {provider.name} недоступен: {exc}. Дай локальный безопасный ответ."
            )
            return await LocalHeuristicProvider().generate(request.model_copy(update={"prompt": fallback_prompt}))

    def _secret(self, key: str) -> str:
        if self.secret_store is None:
            return ""
        return self.secret_store.get(key)
