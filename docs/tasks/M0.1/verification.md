# M0.1 verification, round 1

Verdict: **pass**. Branch `task/M0.1`, commit `f33f2e7`, `tests_commit` `24b4833`.
All commands were run by the verifier from the repository root.

## Gates

| Gate | Command | Result |
|---|---|---|
| Test integrity | `git diff --exit-code 24b4833 -- tests demo_site` | pass: exit 0, no output (`demo_site/` does not exist yet) |
| Lock file | `uv lock --check` | pass: `Resolved 16 packages` |
| Lint | `uv run ruff check .` | pass: `All checks passed!` |
| Format | `uv run ruff format --check .` | pass: `59 files already formatted` |
| Types | `uv run mypy src` | pass: `no issues found in 58 source files` (strict mode arrives in M0.2) |
| Layers | `uv run lint-imports` | not run: import-linter arrives in M0.5 |
| Unit suite | `uv run pytest -v -m "not integration" --cov=webpulse --cov-report=term` | pass: `96 passed` |
| Integration | - | not applicable: no integration ACs, browser/crawler/pipeline modules hold only docstrings |

## Acceptance criteria

Test names refer to `tests/unit/test_project_skeleton.py`; counts include parametrized cases.

| AC | Test / check | Result | Evidence |
|---|---|---|---|
| AC1 | `test_webpulse_is_importable_from_the_src_layout`; manual `uv run python -c "import webpulse"` | pass | 1 passed; manual exit 0; `webpulse.__file__` is `src/webpulse/__init__.py`, Python 3.12.8 |
| AC2 | `test_project_name_readme_and_build_system`, `test_authors_have_a_name_and_no_email`, `test_python_version_is_3_12` | pass | 3 passed; `authors = [{ name = "denisc" }]`, `requires-python = ">=3.12"`, `.python-version` is `3.12` |
| AC3 | `test_gitignore`, `test_dockerignore_excludes` | pass | 19 passed |
| AC4 | `test_license_is_mit`, `test_license_names_year_and_holder` | pass | 5 passed; `Copyright (c) 2026 denisc` |
| AC5 | `test_package_exists_with_docstring`, `test_module_exists_with_docstring`, `test_dataset_schema_is_not_in_scraper` | pass | 59 passed; the test lists match the tree in `plan/02-architecture.md` |
| AC6 | `test_dev_dependency` | pass | 4 passed; `dependencies = []` |
| AC7 | `test_marker_is_registered_in_pyproject` | pass | 2 passed |
| AC8 | `test_ruff_line_length_is_explicit`, `test_ruff_skips_claude_directory` | pass | 2 passed; `line-length = 100` |
| AC9 | `test_readme_is_kept`; manual `git diff --exit-code main -- README.md` | pass | 1 passed; manual exit 0, no output |
| AC10 | manual `git log --oneline main` | pass | `f1e7dc7 docs(M0.1): project plan, agent workflow and ADRs` |

## Coverage

Not applicable: the modules contain only docstrings. pytest-cov reports `No data was collected`
because the import test runs in a subprocess, so there is no percentage to quote.

## Path guard check (`plan/05-dev-workflow.md`, "What to check on the first task")

The verifier called the Write tool once for `src/webpulse/_guard_probe.py`. The hook refused it:
`Blocked: this agent may not edit 'src/webpulse/_guard_probe.py'. Allowed: docs/tasks.`

The hook matches `Edit|Write|NotebookEdit` only. Writes made through Bash are not covered by it (from reading the
hook configuration, not tested).

## Problems

None that block the task.

# M0.1 verification, round 2

Verdict: **pass**. Branch `task/M0.1`, commit `abaf8e1`, `tests_commit` `24b4833`.
All commands were rerun by the verifier from the repository root, except the path guard probe (see below).

## Gates

| Gate | Command | Result |
|---|---|---|
| Test integrity | `git diff --exit-code 24b4833 -- tests demo_site` | pass: exit 0, no output (`demo_site/` does not exist yet) |
| Lock file | `uv lock --check`; `uv sync --locked --check` | pass: `Resolved 16 packages`; `Would make no changes` |
| Lint | `uv run ruff check .` | pass: `All checks passed!` |
| Format | `uv run ruff format --check .` | pass: `59 files already formatted` |
| Types | `uv run mypy src` | pass: `no issues found in 58 source files` (strict mode arrives in M0.2) |
| Layers | `uv run lint-imports` | not run: import-linter arrives in M0.5 |
| Unit suite | `uv run pytest -q -m "not integration" --cov=webpulse --cov-report=term-missing` | pass: `96 passed` |
| Integration | - | not applicable: no integration ACs, browser/crawler/pipeline modules hold only docstrings |

## Review nits

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | `uv build --out-dir <temporary directory>`, then both artifacts inspected | fixed | sdist has `webpulse-0.1.0/LICENSE`, wheel has `webpulse-0.1.0.dist-info/licenses/LICENSE`, both byte-identical to the repository file; `PKG-INFO` and `METADATA` have `License-Expression: MIT` and `License-File: LICENSE` |
| 2 | `git check-ignore --no-index` on each path; `.dockerignore` read | fixed | ignored: `.env`, `.env.local`, `.env.production`, `sub/.env`, `sub/.env.local`; not ignored: `.env.example`, `sub/.env.example`; `.dockerignore` has `**/.env` and `**/.env.*` (patterns read, no Docker build run) |
| 3 | `pyproject.toml` and `uv.lock` read; lock checks above | fixed | `packaging>=26.4` is in the `dev` group and in the `dev` lists of `uv.lock`; `dependencies = []` |

## Acceptance criteria

Test names refer to `tests/unit/test_project_skeleton.py`; counts include parametrized cases.

| AC | Test / check | Result | Evidence |
|---|---|---|---|
| AC1 | `test_webpulse_is_importable_from_the_src_layout`; manual `uv run python -c "import webpulse"` | pass | 1 passed; manual exit 0; `webpulse.__file__` is `src/webpulse/__init__.py`, Python 3.12.8 |
| AC2 | `test_project_name_readme_and_build_system`, `test_authors_have_a_name_and_no_email`, `test_python_version_is_3_12` | pass | 3 passed |
| AC3 | `test_gitignore`, `test_dockerignore_excludes` | pass | 19 passed |
| AC4 | `test_license_is_mit`, `test_license_names_year_and_holder` | pass | 5 passed |
| AC5 | `test_package_exists_with_docstring`, `test_module_exists_with_docstring`, `test_dataset_schema_is_not_in_scraper` | pass | 59 passed |
| AC6 | `test_dev_dependency` | pass | 4 passed |
| AC7 | `test_marker_is_registered_in_pyproject` | pass | 2 passed |
| AC8 | `test_ruff_line_length_is_explicit`, `test_ruff_skips_claude_directory` | pass | 2 passed |
| AC9 | `test_readme_is_kept`; manual `git diff --exit-code main -- README.md` | pass | 1 passed; manual exit 0, no output |
| AC10 | manual `git log --oneline main` | pass | `f1e7dc7 docs(M0.1): project plan, agent workflow and ADRs` |

## Coverage

Not applicable, as in round 1: docstring-only modules, pytest-cov reports `No data was collected`.

## Path guard check

Not repeated. The round 1 result stands: the hook refused the verifier's Write to `src/webpulse/_guard_probe.py`.

## Problems

None.
