# M0.1 architecture review

Date: 2026-12-22. Mode: `task M0.1`. Branch `task/M0.1`, commit `714ed44`, diff against `main`.

**Verdict: concerns.** No layer violations. M0.1 can merge as it is: both concerns are about later tasks (M0.5, M11.4).

## Tree and docstrings
- `src/webpulse/` matches the tree in `plan/02-architecture.md` with ADR-0001 and ADR-0002: 58 modules, including
  `domain/` and the `config/` package; there is no `scraper/schema.py`.
- `dashboard/`, `storage/migrations/`, `templates/` and `vendor/` do not exist yet; `acs.md` defers them to later tasks.
- Module docstrings agree with the layer table in `CLAUDE.md`, apart from the overlap in finding 3.

## Findings

### 1. concern: the planned import-linter roots fail without `dashboard/`
- **Where:** `plan/03-tasks.md:62-63` (M0.5).
- **Problem:** M0.5 prescribes `root_packages = ["webpulse", "dashboard"]`, but `dashboard/` first appears in M6.1.
- **Evidence** (trial on a temporary copy):

  | Setup | Result |
  |---|---|
  | `dashboard/` missing | `Could not find package 'dashboard' in your Python path.`; no contract is checked |
  | no `__init__.py` in `dashboard/` or `dashboard/pages/` | `selenium` import in `pages/1_Runs.py` is reported |
  | `__init__.py` in `dashboard/` only | the same import is **not** reported |
  | `__init__.py` in both | the import is reported |

- **Why it matters later:** M0.5 cannot pass as written, and CI (M0.4) runs `lint-imports`. In M6 one added
  `__init__.py` could switch off the dashboard contract for the pages unnoticed.
- **Proposal:** amend the M0.5 text before `/task M0.5`. Preferred: create a minimal `dashboard/app.py` with a docstring
  in M0.5. Alternative: start with `webpulse` only and move the dashboard root and contract to M6.1. In both cases put
  the dashboard violation test in a file under `dashboard/pages/`.

### 2. concern: `RunDiff` has no home that its consumers may import
- **Where:** `src/webpulse/pipeline/diff.py`; `plan/03-tasks.md:487-491` (M11.4), M11.8; the `analytics`, `reports`,
  `notify` row in `CLAUDE.md`.
- **Problem:** M11.4 introduces `RunDiff`, and the tree puts run comparison in `pipeline/diff.py`. Its result goes to
  `reports` and `notify`, which may not import `pipeline`.
- **Evidence:** a search of `plan/`, `docs/` and `CLAUDE.md` finds `RunDiff` only in M11.4, with no location given.
- **Why it matters later:** M11.4 and M11.8 would need an upward import, a duplicate type or untyped dicts. ADR-0001
  solved the same kind of problem for `Issue` and `CheckResult`.
- **Proposal:** accept the ADR below before M11.4. `pipeline/diff.py` can stay as the diff stage.

### 3. note: two modules claim nearly the same responsibility
- **Where:** `src/webpulse/analytics/compare.py:1`, `src/webpulse/pipeline/diff.py:1`.
- **Evidence:** the docstrings are "Run comparison and trends." and "Comparison with the previous run."; the first also
  repeats the `analytics` package docstring word for word.
- **Why it matters later:** M6.5 and M11.4 may put comparison logic in both places.
- **Proposal:** when they are implemented, word them by role: `analytics/compare.py` computes differences between two
  given runs; `pipeline/diff.py` selects the previous successful run and delegates to `analytics`.

## ADR proposal: `RunDiff` belongs to `domain` and is computed in `analytics`
- **Context:** the `diff` stage (M11.4) produces `RunDiff`; `reports` and `notify` consume it but may not import
  `pipeline`.
- **Decision:** `RunDiff` and its parts are stdlib dataclasses in `webpulse/domain/`. `analytics` (`compare.py`,
  `data_diff.py`) computes the differences. `pipeline/diff.py` only selects the previous successful run of the job and
  delegates.
- **Consequences:** the layer table and contracts need no exceptions. The type list of ADR-0001 is extended; the
  `domain/` tree in `02-architecture.md` and the M11.4 text are updated.
- **Needed before:** M11.4. It does not block M0.1.

## What was run
- Read: the branch diff stat, `pyproject.toml`, all modules in `src/`, the architecture plan, both ADRs, the relevant
  tasks, `acs.md`, `verification.md`, `review.md`, `docs/arch/plan-M0.md`.
- `lint-imports` through `uvx` on a temporary copy (since deleted), with a subset of the M0.5 contracts: `domain`,
  `checks`/`scraper` independence, `cli` > `orchestration` > `pipeline`, and `storage`/`scoring`/`sitemap`.
  - With `webpulse` as the only root: 4 kept, 0 broken, although `selenium` and `pydantic` are not installed.
  - With a `selenium` import added to `storage/models.py`: the storage contract broke, as it should.
  - With a trial dashboard contract: the results in finding 1.

## What was not run
- `uv run lint-imports` in the project: import-linter arrives in M0.5.
- Contracts for the other rows of the layer table: not tried.
- `pydeps`, `radon`, `deptry`, `vulture`: the modules hold only docstrings.
- Tests, `ruff` and `mypy`: not rerun; see `verification.md` and `review.md`.
