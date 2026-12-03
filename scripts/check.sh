#!/usr/bin/env sh
# Done gate (AGENTS.md): format first so the checks CI runs cannot fail on
# formatting alone, then lint, tests and types. Stops at the first failure.
set -e
uv run ruff format .
uv run ruff check .
uv run pytest -q
uv run mypy src eval
uv run python .claude/skills/tientien-mode/scripts/doctor.py
