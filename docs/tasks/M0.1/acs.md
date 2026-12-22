# M0.1 Repository initialisation: acceptance criteria

Flow: light. Sources: `plan/03-tasks.md` (M0.1), `plan/02-architecture.md`, ADR-0001, ADR-0002, user decision on `authors`.
Automated tests: `tests/unit/test_project_skeleton.py`. Manual checks: `manual-checks.md`.

| AC | Criterion | Check |
|---|---|---|
| AC1 | `import webpulse` works in the project environment and resolves to the installed `src/webpulse`. | test + manual (literal `uv run` command) |
| AC2 | `pyproject.toml`: name `webpulse`, `readme = "README.md"`, a build system, `requires-python` allows 3.12 and not 3.11, `authors = [{ name = "denisc" }]` with no email. `.python-version` pins 3.12. | test |
| AC3 | `.gitignore` ignores `.venv`, bytecode, `dist`, pytest/mypy/ruff caches, `.coverage` and `.env`, but not `uv.lock`, `.python-version`, sources, tests, `docs/` or `.claude/`. `.dockerignore` excludes `.git`, `.venv` and `.env`. | test |
| AC4 | `LICENSE` is the MIT license with the year and holder filled in. | test |
| AC5 | Every package and Python module of `src/webpulse/` in the `02-architecture.md` tree exists and has a docstring, including `domain/` (ADR-0001) and the `config/` package (ADR-0002); there is no `scraper/schema.py`. | test |
| AC6 | `ruff`, `mypy`, `pytest`, `pytest-cov` are in the `dev` dependency group and are not runtime dependencies. | test |
| AC7 | The `req` and `integration` markers are registered in `[tool.pytest.ini_options]` in `pyproject.toml`. | test |
| AC8 | `[tool.ruff]` in `pyproject.toml` sets `line-length` explicitly, and ruff skips `.claude/` while still checking `src/`. | test |
| AC9 | The existing `README.md` is kept. | test + manual (diff against `main`) |
| AC10 | The first commit is made. | manual |

## Notes
- The contents of AC3 are not itemised in the plan: they follow from the tools of this task and the rule
  "secrets only from env".
- AC5 covers Python modules only. `vendor/axe.min.js`, `templates/report.html.j2`, `storage/migrations/` and
  `dashboard/` are outside `src/webpulse/` modules and belong to later tasks.
- The value of `line-length` is free. The test file is formatted identically by ruff at any width from 88 to 120.
