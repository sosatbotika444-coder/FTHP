# FTHP AI Desktop

FTHP AI Desktop is a Python 3.12+ desktop application that combines local PC analytics,
system control, notes, AI study assistance, OCR/photo solving, and a lightweight FastAPI
backend.

## Highlights

- PySide6/Qt6 commercial-style desktop UI with dark and light themes.
- Local login with encrypted session storage. Default access key: `vivi111`.
- System dashboard: CPU, RAM, disks, network, battery, uptime, processes, services,
  ports, startup apps, drivers, diagnostics, benchmark, cache/temp cleaning.
- AI provider abstraction for OpenRouter, Local, Ollama, OpenAI, and Gemini.
- OCR abstraction for Tesseract, EasyOCR, and pix2tex, with graceful fallback.
- SQLite persistence through SQLAlchemy repositories.
- Dependency injection, event bus, plugin manager, localization, crash handling, logging,
  updater scaffold, permissions, sandbox mode.
- Notes, clipboard history, screenshot capture, PDF/DOCX export, notifications, hotkey
  scaffolding, and optional FastAPI local API.
- Subject labs for every school subject: map studio, history timeline, molecule lookup,
  book search, economics indicators, NASA APOD, language coaches, formula labs, and AI
  generators.
- Dedicated expert prompts for every subject with accuracy rules, solution format,
  validation steps, assumptions, and subject-specific checks.

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

Use the login key:

```text
vivi111
```

Sandbox mode is enabled by default: destructive actions such as process killing,
service control, and real cleanup are permission-gated and can be enabled in Settings.

## AI/OCR Setup

OpenRouter is the default provider and uses `openai/gpt-4.1-mini` for text and image
requests through the official OpenAI-compatible SDK client. Store the key in Settings
or set:

```powershell
$env:OPENROUTER_API_KEY="..."
```

The app still works without cloud keys by falling back to local heuristics. For extra providers:

- Set OpenAI/Gemini keys in Settings.
- Optional: add a NASA API key in Settings for higher-rate astronomy requests. The app can
  use NASA `DEMO_KEY` for light testing.
- Run Ollama locally and keep the default endpoint `http://127.0.0.1:11434`.
- Install optional OCR packages from the `ai` extra and install the native Tesseract
  binary if you want Tesseract OCR.

## External Study Sources

- OpenRouter: required for high-quality AI text and vision answers.
- OpenStreetMap + Leaflet + Nominatim: geography maps and place search, no key for light use.
- Open-Meteo: weather/geography data, no key for non-commercial use.
- PubChem PUG-REST: chemistry compound lookup, no key.
- Wikipedia/Wikidata/Wikimedia APIs: history, biology, language, general knowledge, no key.
- Open Library: literature/book lookup, no key.
- World Bank Indicators API: economics data, no key.
- NASA Open APIs: astronomy APOD; `DEMO_KEY` works for light use, a NASA key is recommended.

```powershell
pip install -e ".[ai]"
```

## Development

```powershell
pip install -e ".[dev]"
ruff check app tests
black --check app tests
pytest
```

## Architecture

```text
app/
  ai/          AI providers, OCR pipeline, study assistant, photo solver
  api.py       FastAPI app factory
  core/        config, DI, events, auth/security, logging, permissions, runtime
  database/    SQLAlchemy models and repositories
  modules/     High-level feature modules
  plugins/     Plugin contracts and manager
  services/    System, optimizer, benchmark, export, clipboard, notifications
  themes/      Qt stylesheets
  ui/          PySide6 application shell and pages
tests/         Focused regression tests
```
