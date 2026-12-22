# M0.2 Linters, types, pre-commit: acceptance criteria

Flow: light. Sources: `plan/03-tasks.md` (M0.2), `CLAUDE.md` (Tools, Code).
Automated tests: `tests/unit/test_code_quality_config.py`. Manual checks: `manual-checks.md`.

| AC | Criterion | Check |
|---|---|---|
| AC1 | `pre-commit` is in the `dev` dependency group and is not a runtime dependency. | test |
| AC2 | Ruff enables the rule families `E`, `F`, `I`, `B`, `UP`, `SIM`, `PT`, `TID`. | test |
| AC3 | Any use of `time.sleep` in `src/` (direct, aliased, imported by name) is reported as `TID251`, with no exception for `waits.py`. Other `time` functions are allowed. | test |
| AC4 | `line-length` is set explicitly and enforced (`E501`). Ruff excludes `.claude/` and checks `src/` and `tests/`, also when pre-commit passes file names explicitly. | test + manual (explicit file names) |
| AC5 | `mypy src` is strict through the project configuration, without a `--strict` flag on the command line. | test |
| AC6 | `.pre-commit-config.yaml` is valid and has hooks for ruff lint and ruff format. | test |
| AC7 | mypy is a local, non-isolated hook that runs exactly `uv run mypy src` without file names, and it runs and passes when a file in `src/` changes. | test |
| AC8 | `pre-commit run --all-files` passes. | manual + test (offline equivalent: `ruff check .`, `ruff format --check .`, `mypy src`) |

## Notes
- AC5: the hook command in the plan has no `--strict`, so strictness must come from the configuration.
- AC6: the ruff hooks may come from `astral-sh/ruff-pre-commit` or be local hooks.
- AC8 is manual because pre-commit may download hook repositories, and tests must not use the internet.
- Whether `time.sleep` is also banned outside `src/` is left open.
