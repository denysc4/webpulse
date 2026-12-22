# M0.2 verification, round 1

Verdict: **pass**. Branch `task/M0.2`, commit `f01fbfb`, `tests_commit` `3c4bea8`.
All commands were run by the verifier from the repository root.

## Gates

| Gate | Command | Result |
|---|---|---|
| Test integrity | `git diff --exit-code 3c4bea8 -- tests demo_site`; `git status --short tests` | pass: exit 0, no output (`demo_site/` does not exist yet) |
| Lock file | `uv lock --check`; `uv sync --locked --check` | pass: `Resolved 26 packages`; `Would make no changes` |
| Lint | `uv run ruff check .` | pass: `All checks passed!` |
| Format | `uv run ruff format --check .` | pass: `60 files already formatted` |
| Types | `uv run mypy src` | pass: `no issues found in 58 source files` (strict from the configuration) |
| Layers | `uv run lint-imports` | not applicable: contracts arrive in M0.5 |
| Unit suite | `uv run pytest -q -m "not integration" --cov=webpulse --cov-report=term-missing` | pass: `129 passed` (33 for M0.2, 96 for M0.1) |
| Integration | - | not applicable: no integration ACs, `src/` is not changed |

## Acceptance criteria

Test names refer to `tests/unit/test_code_quality_config.py`; counts include parametrized cases.

| AC | Test / check | Result | Evidence |
|---|---|---|---|
| AC1 | `test_pre_commit_is_a_dev_dependency_only` | pass | 1 passed; `pre-commit>=4.7.0` in `dev`, `dependencies = []` |
| AC2 | `test_ruff_rule_family_is_enabled` | pass | 8 passed, one per rule family |
| AC3 | `test_time_sleep_is_banned_in_src`, `test_other_time_functions_are_allowed_in_src` | pass | 9 passed, `waits.py` included |
| AC4 | `test_explicit_line_length_is_enforced`, `test_ruff_excludes_claude_directory`; manual probe below | pass | 2 passed; manual exit 0, probe unchanged |
| AC5 | `test_mypy_is_strict_for_src`, `test_mypy_accepts_typed_code` | pass | 5 passed |
| AC6 | `test_pre_commit_config_is_valid`, `test_pre_commit_runs_ruff` | pass | 3 passed |
| AC7 | `test_mypy_hook_is_local_and_uses_the_project_environment`, `test_mypy_hook_runs_and_passes_when_src_changes` | pass | 2 passed |
| AC8 | `test_repository_is_clean`; manual run below | pass | 3 passed; manual exit 0 |

## Manual checks

AC8, `uv run pre-commit run --all-files`. `git diff --stat` was the same before and after the run:

```
ruff check...............................................................Passed
ruff format..............................................................Passed
mypy.....................................................................Passed
exit=0
```

AC4, `uv run pre-commit run --files .claude/hooks/lint_probe.py`, with the probe containing `import   ast`:

```
ruff check...............................................................Passed
ruff format..............................................................Passed
mypy.................................................(no files to check)Skipped
exit=0
```

- The probe still contained `import   ast` afterwards. mypy is skipped because its hook covers `src/` only.
- Control: `uv run ruff check --no-cache` on the same file, without `--force-exclude`, reported `Found 2 errors`.
  So the probe does detect a missing `--force-exclude`.
- The probe file was removed; `git status` shows no leftovers.

## Coverage

Not applicable: no file in `src/` changed, and the modules contain only docstrings
(pytest-cov reports `No data was collected`).

## Problems

None that block the task.
