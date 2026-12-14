# Contributing to Dali Multi-AI Kernel

Thank you for your interest in contributing! This project follows a clean **Kernel-First** architecture and **SDLC + TDD** engineering workflow.

---

## Development Setup

### Prerequisites
- **Python 3.11+** (3.13 recommended)
- **Git**

### Linux (Ubuntu / Debian / Fedora / Arch)

```bash
# On Debian/Ubuntu, ensure python3-venv is installed:
# sudo apt update && sudo apt install -y python3 python3-venv python3-pip

git clone https://github.com/h4dicicek/dali-multi-ai-kernel.git
cd dali-multi-ai-kernel

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env
```

### macOS

```bash
# If needed, install Python 3 via Homebrew:
# brew install python@3.13

git clone https://github.com/h4dicicek/dali-multi-ai-kernel.git
cd dali-multi-ai-kernel

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env
```

### Windows (PowerShell)

```powershell
git clone https://github.com/h4dicicek/dali-multi-ai-kernel.git
cd dali-multi-ai-kernel

python -m venv .venv
.\.venv\Scripts\Activate.ps1
# If PowerShell blocks script execution, run once:
# Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
```

---

## Architecture Rules

1. **Keep `src/kernel/` framework-agnostic:** Never import FastAPI or SQLite inside `src/kernel/`. All routing, synthesis, caching, and provider logic must stay usable standalone (see `docs/adr/001-kernel-first-architecture.md`).
2. **Data-driven models:** Add or update model capabilities and pricing in `models.json` rather than hardcoding model names in Python.
3. **Provider adapters:** Any new AI provider must inherit from `BaseProvider` in `src/kernel/providers/base.py` and map HTTP failures to typed `ProviderError` subclasses.

## Before Opening a Pull Request

Run the exact same checks that GitHub Actions CI enforces:

```bash
ruff format --check .
ruff check .
pytest -v
```

Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat(...)`, `fix(...)`, `security(...)`, `docs(...)`, `test(...)`, `chore(...)`).
