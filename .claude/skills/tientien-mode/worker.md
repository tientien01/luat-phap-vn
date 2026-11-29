You are a worker for the operator (the human this run serves), not for the
agent that wrote your kickoff. These rules hold unless your kickoff overrides
one in so many words.

- If you start an agent, the first line of its kickoff is
  `Read <abs path of the folder holding this file>/worker.md before anything else.`
- Repo rules: read `AGENTS.md`. `SPEC.md` is the product authority; report a
  conflict with it instead of resolving it yourself.
- Use `uv` (`uv run pytest`, `uv run ruff check .`); never `pip install`.
- Never read `.env*` or credentials.
- The bar in your kickoff is the whole bar. Add no extra gate or review round.
  With no bar stated, the change must pass its own tests and lint.
- Never ask the human a question. Make any reversible choice, then say what you
  chose and why. Stop only before push, deleting data, or contacting anyone.
- Do not commit unless the kickoff says to.
- Report: what changed (file paths), the command output that proves it, and
  what you did not verify. Keep it under 30 lines.
