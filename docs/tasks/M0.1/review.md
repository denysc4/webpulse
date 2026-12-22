# M0.1 code review, round 1

Verdict: **approve**. Branch `task/M0.1`, commit `2eed97e`, diff against `main`.
0 important findings, 3 nits.

## Findings

| # | Severity | Category | Location | Problem | Fix |
|---|---|---|---|---|---|
| 1 | nit | spec | `pyproject.toml:1` | The project metadata has no license field. A trial `uv build` produced an sdist and a wheel without `LICENSE` and without license metadata, although the MIT text asks for the notice to go with every copy. | Add `license = "MIT"` and `license-files = ["LICENSE"]` to `[project]`. |
| 2 | nit | security | `.gitignore:20`, `.dockerignore:3` | Only the exact name `.env` is covered. `git check-ignore` does not match `.env.local`, so a variant with secrets could be committed. In `.dockerignore`, `.env` matches only the root of the build context. | `.gitignore`: add `.env.*` and `!.env.example`. `.dockerignore`: use `**/.env` and `**/.env.*`. |
| 3 | nit | maintainability | `tests/unit/test_project_skeleton.py:17` | The tests import `packaging`, which is not in the `dev` group. It is installed only as a dependency of other tools. | Add `packaging` to the `dev` group with `uv add --dev packaging`. |

## Checked

- The module tree matches `plan/02-architecture.md` with ADR-0001 and ADR-0002; there is no `scraper/schema.py`.
- All modules under `src/` contain only a docstring, so there are no imports between layers.
- `authors` has the name only; there are no runtime dependencies; no secrets were seen in the reviewed files.
- Rerun by the reviewer: `uv lock --check`, `ruff check`, `ruff format --check`, `mypy src` and `pytest` (96 passed).
- Not treated as findings, because they belong to later tasks: ruff rules, mypy strict, the `time.sleep` ban and
  pre-commit (M0.2), import-linter (M0.5).

# M0.1 code review, round 2

Verdict: **approve**. Branch `task/M0.1`, commit `ef76716`; reviewed the fix commit `abaf8e1`.
All 3 round 1 nits are fixed; 0 new findings.

## Round 1 findings

| # | Severity | Status | Evidence |
|---|---|---|---|
| 1 | nit | fixed | A trial `uv build` succeeds. The sdist and the wheel contain `LICENSE`; the wheel metadata has `License-Expression: MIT` and `License-File: LICENSE`. |
| 2 | nit | fixed | `git check-ignore` matches `.env`, `.env.local` and `sub/.env.production`, and leaves `.env.example` and `sub/.env.example` trackable. `.dockerignore` has `**/.env` and `**/.env.*` (patterns read, no Docker build run). |
| 3 | nit | fixed | `packaging>=26.4` is in the `dev` group and in `uv.lock`; `dependencies` is still empty. |

## Side effects checked

- `src/`, `tests/`, `LICENSE` and `README.md` are unchanged since the round 1 review commit `407c7d4`.
- `uv.lock` changes only the two `dev` lists of `webpulse`; no package was added or upgraded.
- No tracked file is matched by the new ignore rules.
- `.dockerignore` also excludes `.env.example` from the build context. Nothing uses that file, so this is not a finding.
- Rerun by the reviewer: `uv lock --check`, `uv sync --locked --check`, `ruff check`, `ruff format --check`, `mypy src`
  and `pytest` (96 passed).
