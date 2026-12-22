# M0.2 code review, round 1

Verdict: **approve**. Branch `task/M0.2`, commit `4dd7a50`, diff against `main`.
0 important findings, 2 nits.

## Findings

| # | Severity | Category | Location | Problem | Fix |
|---|---|---|---|---|---|
| 1 | nit | robustness | `.pre-commit-config.yaml:21` | The mypy hook starts only when a Python file in `src/` is added or changed. `pre-commit run --files pyproject.toml uv.lock` skips it, so a commit that changes only the mypy settings or a dependency version is not type-checked. pre-commit also leaves deleted files out of the file list, so a commit that only deletes a module is not checked either. | Replace `types_or` and `files` of the mypy hook with `always_run: true`; keep `pass_filenames: false`. |
| 2 | nit | maintainability | `tests/unit/test_code_quality_config.py:106` | The test imports `yaml`, but PyYAML is installed only as a dependency of `pre-commit`. M0.1 fixed the same problem for `packaging`. | Run `uv add --dev pyyaml`, or leave it until M0.3 if PyYAML becomes a runtime dependency there. No test change is needed. |

## Checked

- The ruff rule families, the `time.sleep` ban, strict mypy and the hooks match M0.2 in `plan/03-tasks.md` and `acs.md`.
- `line-length` and the `.claude` exclusion are already on `main` from M0.1; `--force-exclude` covers explicit file names.
- `src/` is not changed, and `dependencies` is still empty.
- Rerun by the reviewer: `uv lock --check`, `pre-commit run --all-files` (3 hooks passed, exit 0) and `pytest` (129 passed).
- Not treated as findings: `time.sleep` is also banned outside `src/` (left open in `acs.md`); import-linter belongs to M0.5.

# M0.2 code review, round 2

Verdict: **approve**. Commit `0aa5f94` (fixes for the round 1 nits).
0 important findings, 0 nits.

## Round 1 findings

| # | Status | Evidence |
|---|---|---|
| 1 | fixed | The mypy hook has `always_run: true` and no file filter. In a temporary clone, `pre-commit run` with only a deleted module staged (`src/webpulse/analytics/compare.py`) ran mypy: `Passed`, exit 0. Round 2 of `verification.md` covers a change to `pyproject.toml` only. |
| 2 | fixed | `pyyaml>=6.0.5` is in the `dev` group and in `uv.lock`; `dependencies` is still empty. |

## Side effects

- mypy now also runs on commits without Python changes, such as documentation. This is the expected cost of the fix.
- The hook still runs exactly `uv run mypy src` without file names, as AC7 requires. The ruff hooks are unchanged.
- The `uv.lock` change only adds the direct `pyyaml` entries; no locked version changed.
- Rerun by the reviewer: `uv lock --check`, `pre-commit run --all-files` (3 hooks passed) and `pytest` (129 passed).
