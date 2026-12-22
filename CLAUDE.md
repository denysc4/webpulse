# WebPulse — project rules

Python 3.12 + Selenium 4: site quality audit and a configurable scraper with a dashboard.
Plan: `plan/` (01 overview, 02 architecture, 03 tasks, 05 development workflow). Decisions that change the plan: `docs/adr/`.

## How development works
- Every task from `plan/03-tasks.md` goes through `/task <ID>`; a milestone is closed with `/milestone M<n>`.
- Specs, tests and checks — Opus; code — Sonnet (`implementer`). Details: `plan/05-dev-workflow.md`.
- One branch per task: `task/<ID>`; commits `type(<ID>): description` (feat, fix, test, docs, refactor).
- Task artifacts: `docs/tasks/<ID>/` (spec, critique, verification, review, state.json).
- **`/clear` between tasks:** when a task or milestone is finished (or stopped), end the message with a reminder to the user
  to run `/clear` before the next `/task` or `/milestone`, and give the exact next command. Agents cannot run `/clear` themselves.

## Languages
- Everything in the repository is in English: code, identifiers, docstrings, comments, commit messages, plan, specs,
  agent reports, ADRs, CHANGELOG. The only exception is locale-specific test data (e.g. prices in other languages).
- In chat, reply in the language the user writes in.

## Tools
- `uv` for dependencies and running (`uv run …`, `uv add …`). No pip.
- `ruff` (lint + format), `mypy --strict` for `src/`, `import-linter` for layers, `pytest`.
- Tests: `tests/unit/` (no browser, fast), `tests/integration/` (`@pytest.mark.integration`, headless Chrome).
- Every acceptance test has the marker `@pytest.mark.req("<ID>-AC<n>")`; `pytest --req M2.4` selects the task's tests.
- No access to the real internet in tests: `pytest-httpserver`, HTML fixtures, `demo_site/`.

## Code
- src layout: `src/webpulse/…`; the dashboard is in `dashboard/`.
- Full typing, docstrings on the public API, functions up to ~40 lines.
- **`time.sleep` is forbidden in `src/`** (ruff `TID251`). Explicit waits only: `WebDriverWait`, `waits.py`.
- The driver always goes through `browser.factory` and a context manager — no dangling sessions.
- Secrets only from env; never in code, YAML examples, logs or reports.
- YAML — only `yaml.safe_load`.
- Config — pydantic models in the `config/` package (the whole `jobs.yaml` schema); a new key → an example in `jobs.example.yaml`.

## Layers (checked by `lint-imports`)
| Package | May import | Must not import |
|---|---|---|
| `domain` | only stdlib | any other webpulse packages, third-party libraries |
| `config` | `domain`, stdlib, pydantic, pydantic-settings, PyYAML | any other webpulse packages |
| `browser` | `config`, `domain` | `crawler`, `checks`, `scraper`, `storage`, `pipeline` |
| `crawler` | `browser`, `config`, `domain` | `checks`, `scraper`, `storage`, `pipeline` |
| `checks`, `scraper` | `domain`, `browser` (only for `needs_driver`), `config` | `crawler`, `storage`, `pipeline`, `reports`, `cli`; each other |
| `scoring`, `sitemap` | `config`, `domain` | `selenium`, `browser`, `crawler`, `checks`, `scraper`, `storage`, `pipeline`, `reports`, `cli` |
| `storage` | `config`, `domain` | `selenium`, `browser`, `crawler` |
| `analytics`, `reports`, `notify` | `storage`, `analytics`, `config`, `domain` | `selenium`, `browser`, `crawler` |
| `pipeline` | everything above | `cli`, `orchestration` |
| `orchestration` (M12, Prefect) | `pipeline`, `config`, `domain` | `cli`; no business logic here, only `@flow`/`@task` wrappers |
| `cli` | everything | — |
| `dashboard/` | `storage`, `analytics`, `config`, `domain`; the `prefect` library for the run button (M12.5) | `selenium`, `browser`, `crawler`, `pipeline`, `orchestration` |

New capabilities are added through extension points: `Check` (checks), `Stage` (pipeline stages),
datasets in YAML (scraper). Not through `if` branches in the crawler or the pipeline.

## Crawling ethics
Respect `robots.txt`, rate limit ≥ 1 s by default, User-Agent `WebPulse/<version>`, no captcha bypassing.
Manual checks only on `demo_site/` and training sites (*.toscrape.com, the-internet.herokuapp.com).
