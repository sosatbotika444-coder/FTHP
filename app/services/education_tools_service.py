from __future__ import annotations

import html
import json
import logging
from dataclasses import dataclass
from urllib.parse import quote

import httpx

from app.core.secrets import SecretStore


logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class SubjectToolSpec:
    subject: str
    title: str
    description: str
    actions: tuple[str, ...]
    sources: tuple[str, ...]
    api_keys: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class GeoPoint:
    name: str
    latitude: float
    longitude: float
    details: str


class EducationToolsService:
    """Subject-specific learning tools backed by free/public APIs where possible."""

    def __init__(self, secrets: SecretStore | None = None) -> None:
        self._secrets = secrets
        self._headers = {
            "User-Agent": "FTHP-AI-Desktop/0.1 education app (local desktop)",
            "Accept-Language": "ru,en;q=0.8",
        }

    def catalog(self) -> list[SubjectToolSpec]:
        return [
            SubjectToolSpec(
                "Математика",
                "Math Lab",
                "Калькулятор идей, пошаговые решения, проверка ответа, генератор упражнений.",
                ("Решить задачу", "Построить план решения", "Сгенерировать тренажер", "Проверить ошибки"),
                ("OpenRouter", "SymPy локально"),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "Алгебра",
                "Algebra Solver",
                "Уравнения, системы, функции, преобразования выражений и объяснение каждого шага.",
                ("Решить уравнение", "Разложить выражение", "Объяснить функцию", "Сделать quiz"),
                ("OpenRouter", "SymPy локально"),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "Геометрия",
                "Geometry Studio",
                "Чертежи по условию, свойства фигур, доказательства, площади, углы и теоремы.",
                ("Разобрать чертеж", "Доказать утверждение", "Найти площадь/угол", "Сделать шпаргалку"),
                ("OpenRouter",),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "Физика",
                "Physics Formula Lab",
                "Формулы, единицы измерения, перевод величин, лабораторные объяснения.",
                ("Решить задачу", "Подобрать формулу", "Проверить единицы", "Симуляция идеи"),
                ("OpenRouter", "Wikimedia"),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "Химия",
                "Chemistry Molecule Lab",
                "Поиск веществ, формула, молекулярная масса, IUPAC и объяснение реакций.",
                ("Найти вещество PubChem", "Разобрать реакцию", "Баланс уравнения", "Quiz по теме"),
                ("PubChem PUG-REST", "OpenRouter"),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "Биология",
                "Bio Explorer",
                "Термины, процессы, клетки, органы, классификация и карточки для запоминания.",
                ("Найти объяснение", "Сделать карточки", "Сравнить процессы", "Проверить ошибки"),
                ("Wikipedia/Wikimedia", "OpenRouter"),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "История",
                "History Timeline",
                "Линия времени, причины и последствия событий, личности, даты и контекст.",
                ("Собрать timeline", "Найти событие", "Причины и последствия", "Quiz по датам"),
                ("Wikipedia/Wikidata", "OpenRouter"),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "География",
                "Geo Map Studio",
                "Интерактивная карта, поиск мест, координаты, погода и географический контекст.",
                ("Открыть карту", "Найти место", "Погода/климат", "Сравнить страны"),
                ("Leaflet", "OpenStreetMap", "Nominatim", "Open-Meteo"),
            ),
            SubjectToolSpec(
                "Литература",
                "Literature Library",
                "Поиск книг, авторы, анализ персонажей, темы, краткие конспекты.",
                ("Найти книгу", "Анализ произведения", "План сочинения", "Карточки персонажей"),
                ("Open Library", "Wikipedia/Wikimedia", "OpenRouter"),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "Информатика",
                "Code & Algorithm Lab",
                "Алгоритмы, псевдокод, разбор ошибок, объяснение сложности и мини-тренажеры.",
                ("Объяснить код", "Найти ошибку", "Разобрать алгоритм", "Сгенерировать задачу"),
                ("OpenRouter",),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "Английский",
                "English Coach",
                "Перевод, грамматика, словарь, карточки, диалоги и проверка текста.",
                ("Проверить текст", "Сделать vocabulary", "Диалог", "Grammar quiz"),
                ("OpenRouter", "Wiktionary/Wikimedia"),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "Русский",
                "Russian Language Lab",
                "Орфография, пунктуация, разбор предложения, сочинения и диктанты.",
                ("Проверить ошибки", "Разбор предложения", "План сочинения", "Диктант"),
                ("OpenRouter", "Wiktionary/Wikimedia"),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "Экономика",
                "Economics Data Lab",
                "Индикаторы стран, графики идей, ВВП, инфляция, население и объяснение данных.",
                ("World Bank indicator", "Объяснить термин", "Сравнить страны", "Задача по экономике"),
                ("World Bank Indicators API", "OpenRouter"),
                ("OpenRouter API key",),
            ),
            SubjectToolSpec(
                "Астрономия",
                "Space Explorer",
                "NASA APOD, планеты, звезды, орбиты, космические явления и объяснения.",
                ("NASA APOD", "Объяснить объект", "Сравнить планеты", "Quiz по космосу"),
                ("NASA Open APIs", "OpenRouter"),
                ("OpenRouter API key", "NASA API key optional"),
            ),
        ]

    def spec_for(self, subject: str) -> SubjectToolSpec:
        return next((spec for spec in self.catalog() if spec.subject == subject), self.catalog()[0])

    def build_ai_prompt(self, subject: str, action: str, user_text: str) -> str:
        spec = self.spec_for(subject)
        return (
            f"Предмет: {subject}\n"
            f"Инструмент: {spec.title}\n"
            f"Действие: {action}\n\n"
            "Сделай результат как мини-приложение для учебы: дай структуру, шаги, проверку, "
            "упражнения и короткий итог. Если нужны данные из внешнего API, объясни что именно нужно.\n\n"
            f"Запрос пользователя:\n{user_text}"
        )

    async def run_external_lookup(self, subject: str, query: str) -> str:
        subject = subject.strip()
        query = query.strip()
        if not query:
            return "Введите запрос для поиска."
        try:
            if subject == "География":
                return await self.geography_report(query)
            if subject == "Химия":
                return await self.pubchem_lookup(query)
            if subject == "Литература":
                return await self.open_library_search(query)
            if subject == "Экономика":
                return await self.world_bank_lookup(query)
            if subject == "Астрономия":
                return await self.nasa_apod()
            return await self.wikipedia_search(query)
        except Exception as exc:
            logger.exception("External subject lookup failed")
            return f"Внешний источник временно недоступен: {exc}"

    async def geocode(self, place: str) -> GeoPoint | None:
        async with httpx.AsyncClient(timeout=15, headers=self._headers) as client:
            response = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": place, "format": "jsonv2", "limit": 1, "addressdetails": 1},
            )
            response.raise_for_status()
            rows = response.json()
        if not rows:
            return None
        row = rows[0]
        return GeoPoint(
            name=str(row.get("display_name", place)),
            latitude=float(row["lat"]),
            longitude=float(row["lon"]),
            details=json.dumps(row.get("address", {}), ensure_ascii=False, indent=2),
        )

    async def geography_report(self, place: str) -> str:
        point = await self.geocode(place)
        if point is None:
            return "Место не найдено."
        weather = await self.open_meteo_weather(point.latitude, point.longitude)
        return (
            f"{point.name}\n"
            f"Координаты: {point.latitude:.5f}, {point.longitude:.5f}\n\n"
            f"Адресные данные:\n{point.details}\n\n"
            f"Погода/климат сейчас:\n{weather}"
        )

    async def open_meteo_weather(self, latitude: float, longitude: float) -> str:
        async with httpx.AsyncClient(timeout=15, headers=self._headers) as client:
            response = await client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
                },
            )
            response.raise_for_status()
            data = response.json().get("current", {})
        if not data:
            return "Данные погоды не найдены."
        return (
            f"Температура: {data.get('temperature_2m')} °C\n"
            f"Влажность: {data.get('relative_humidity_2m')}%\n"
            f"Ветер: {data.get('wind_speed_10m')} км/ч"
        )

    async def pubchem_lookup(self, compound: str) -> str:
        url = (
            "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
            f"{quote(compound)}/property/MolecularFormula,MolecularWeight,IUPACName/JSON"
        )
        async with httpx.AsyncClient(timeout=15, headers=self._headers) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
        props = data["PropertyTable"]["Properties"][0]
        return (
            f"Вещество: {compound}\n"
            f"Формула: {props.get('MolecularFormula')}\n"
            f"Молекулярная масса: {props.get('MolecularWeight')}\n"
            f"IUPAC: {props.get('IUPACName')}"
        )

    async def open_library_search(self, query: str) -> str:
        async with httpx.AsyncClient(timeout=15, headers=self._headers) as client:
            response = await client.get(
                "https://openlibrary.org/search.json",
                params={"q": query, "limit": 5},
            )
            response.raise_for_status()
            docs = response.json().get("docs", [])
        if not docs:
            return "Книги не найдены."
        lines = ["Найденные книги:"]
        for item in docs[:5]:
            title = item.get("title", "Без названия")
            author = ", ".join(item.get("author_name", [])[:3]) or "автор неизвестен"
            year = item.get("first_publish_year", "год неизвестен")
            lines.append(f"- {title} — {author}, {year}")
        return "\n".join(lines)

    async def world_bank_lookup(self, query: str) -> str:
        parts = query.split()
        country = parts[0].upper() if parts else "USA"
        indicator = parts[1] if len(parts) > 1 else "NY.GDP.MKTP.CD"
        async with httpx.AsyncClient(timeout=15, headers=self._headers) as client:
            response = await client.get(
                f"https://api.worldbank.org/v2/country/{country}/indicator/{indicator}",
                params={"format": "json", "per_page": 8},
            )
            response.raise_for_status()
            data = response.json()
        rows = data[1] if isinstance(data, list) and len(data) > 1 else []
        if not rows:
            return "Данные World Bank не найдены. Пример запроса: USA NY.GDP.MKTP.CD"
        lines = [f"World Bank: {country} / {indicator}"]
        for row in rows:
            value = row.get("value")
            if value is not None:
                lines.append(f"- {row.get('date')}: {value}")
        return "\n".join(lines)

    async def nasa_apod(self) -> str:
        api_key = self._secrets.get("nasa_api_key") if self._secrets else ""
        async with httpx.AsyncClient(timeout=15, headers=self._headers) as client:
            response = await client.get(
                "https://api.nasa.gov/planetary/apod",
                params={"api_key": api_key or "DEMO_KEY"},
            )
            response.raise_for_status()
            data = response.json()
        return (
            f"NASA APOD: {data.get('title')}\n"
            f"Дата: {data.get('date')}\n"
            f"URL: {data.get('url')}\n\n"
            f"{data.get('explanation', '')}"
        )

    async def wikipedia_search(self, query: str) -> str:
        async with httpx.AsyncClient(timeout=15, headers=self._headers) as client:
            search_response = await client.get(
                "https://ru.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": query,
                    "format": "json",
                    "srlimit": 3,
                },
            )
            search_response.raise_for_status()
            rows = search_response.json().get("query", {}).get("search", [])
        if not rows:
            return "В Wikipedia ничего не найдено."
        lines = ["Wikipedia:"]
        for row in rows:
            title = row.get("title", "")
            snippet = str(row.get("snippet", ""))
            snippet = snippet.replace('<span class="searchmatch">', "").replace("</span>", "")
            snippet = html.unescape(snippet)
            lines.append(f"- {title}: {snippet}")
        return "\n".join(lines)

    def leaflet_html(self, point: GeoPoint) -> str:
        escaped_name = html.escape(point.name)
        return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <style>
    html, body, #map {{ height: 100%; margin: 0; background: #101215; }}
    .panel {{
      position: absolute; z-index: 900; top: 12px; left: 12px; max-width: 360px;
      background: rgba(16,18,21,.92); color: #e7e9ee; padding: 12px 14px;
      border: 1px solid #313844; font-family: Segoe UI, sans-serif; font-size: 13px;
    }}
  </style>
</head>
<body>
  <div id="map"></div>
  <div class="panel"><b>{escaped_name}</b><br>{point.latitude:.5f}, {point.longitude:.5f}</div>
  <script>
    const map = L.map('map').setView([{point.latitude}, {point.longitude}], 8);
    L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors'
    }}).addTo(map);
    L.marker([{point.latitude}, {point.longitude}]).addTo(map).bindPopup({json.dumps(point.name)}).openPopup();
  </script>
</body>
</html>"""
