# Architecture review: plan for M0

Date: 2026-12-22. Mode: `plan M0`. No code exists yet, so `lint-imports`, `pydeps`, `radon`, `deptry` and `vulture`
were not run on the project. Items marked *(tested)* were reproduced in a scratch directory with uv 0.13.5.

**Verdict: violations.** The core design (one crawl, many consumers of `PageSnapshot`) is sound. The layer table,
however, forbids imports that planned tasks need, and M0.1/M0.5 would freeze that table into the package tree and the
contracts. Accept ADR-A and ADR-B before `/task M0.1`; fix V4 and V5 in the M0 task texts.

## Violations

### V1. Shared types live in packages their users may not import
- **Where:** `CLAUDE.md:40-42`, `plan/02-architecture.md:142`, `plan/03-tasks.md:114`, `:197`, `:369`
- **Problem:** `Issue`, `Severity`, `CheckResult` are planned in `checks/base.py`, but:
  - M2.5: the crawler emits an `Issue` (`page_load_failed`); `crawler` must not import `checks`. `Issue` is also only
    created in M3.1, after M2.5.
  - M10.4: the scraper creates issues and metrics; `checks` and `scraper` must not import each other. *(tested: the
    `independence` contract breaks)*
  - M4.3, M10.5: `storage` saves check results and scraped items, but may import only `config`.
- **Why later:** M2.5 is the first task to hit this; the way out would be duplicate types or weakened contracts.
- **Proposal:** ADR-A.

### V2. `storage` needs URL normalisation that lives in `crawler`
- **Where:** `plan/02-architecture.md:280`, `plan/03-tasks.md:88`, `:198`; `CLAUDE.md:42`
- **Problem:** the issue fingerprint is computed on save from the normalised URL, while `normalize_url` is in
  `crawler/frontier.py`, which `storage` must not import.
- **Why later:** a second normaliser would drift, and run comparison would show false new/fixed issues.
- **Proposal:** ADR-A: `normalize_url` and `fingerprint` go to the shared layer.

### V3. The config root cannot reference the dataset models
- **Where:** `CLAUDE.md:33`, `:38`; `plan/02-architecture.md:113`, `:120`; `plan/03-tasks.md:32`, `:345`, `:381`, `:438-440`
- **Problem:** `jobs.yaml` has one root (`defaults` / `datasets` / `jobs`), but `Dataset` is planned in
  `scraper/schema.py` and `config` may not import any webpulse package. Also:
  - M10.6: `PageLoader` (`crawler`) needs the dataset's scroll settings and must not import `scraper`.
  - M12.5: the dashboard needs jobs and datasets and may import only `storage`, `analytics`, `config`.
  - The plan is inconsistent: line 113 puts datasets in `config.py`, line 120 in `scraper/schema.py`.
- **Why later:** M0.3 fixes the loader's public interface, on which M10.1 and M11.1 build.
- **Proposal:** ADR-B.

### V4. M0.5 cannot be done under the agents' write rules
- **Where:** `plan/03-tasks.md:42-43`; `.claude/agents/implementer.md:11`, `:22`; `plan/05-dev-workflow.md:87-88`
- **Problem:** the main deliverable is `tests/conftest.py`. The implementer may not write to `tests/`, and the verifier
  rejects any change there after `tests_commit`.
- **Proposal:** state in M0.5 that `test-writer` owns `tests/conftest.py` and commits it in step 3. The implementer does
  the import-linter part, which provides the red step.

### V5. The first two tasks need tools that arrive later
- **Where:** `plan/03-tasks.md:20`, `:23`, `:42`, `:551`; `.claude/hooks/ruff_on_edit.py:29`, `:45-48`;
  `.claude/agents/verifier.md` (steps 2-4)
- **Problem:**
  - M0.1 goes through test-writer and verifier, but `pytest`, `ruff` and `mypy` are only added in M0.2.
  - The `req` marker used by the M0.1 and M0.2 tests is only registered in M0.5.
  - Between M0.1 and M0.2 the ruff hook returns exit 2 on every `.py` edit, because `pyproject.toml` exists and ruff
    does not. *(tested: "Failed to spawn: ruff")* This also answers `plan/06-open-questions.md:9`: it fires, wrongly.
- **Proposal:** in M0.1 add the dev dependencies (`ruff`, `mypy`, `pytest`, `pytest-cov`) and register the `req` and
  `integration` markers in `pyproject.toml`. M0.2 keeps their configuration and pre-commit; M0.5 keeps `--req` and the
  summary. The order of tasks can stay.

## Concerns: settle within M0

### C1. The `uv init` command in M0.1 gives the wrong result
- **Where:** `plan/03-tasks.md:17-18`
- **Problem:** *(tested)* `uv init --package webpulse` creates a nested `webpulse/webpulse/` project. On this machine
  the default is also `requires-python >=3.14`. Separately, "empty `README.md`" would erase the existing README.
- **Proposal:** `uv init --package --python 3.12 --name webpulse .`, and drop README from the list. An existing README
  is kept *(tested)*. uv also copies the git name and email into `authors`: decide whether to publish them.

### C2. `LICENSE` and `.python-version` are outside every agent's allowlist
- **Where:** `plan/03-tasks.md:18`; `.claude/agents/implementer.md:11`
- **Problem:** Edit/Write to them is blocked; only Bash gets through, which bypasses the guard.
- **Proposal:** the user adds both to the implementer's allowlist.

### C3. Settings priority is defined in two ways
- **Where:** `plan/02-architecture.md:407` vs `plan/03-tasks.md:31`
- **Problem:** one chain omits env, the other omits job. The word `defaults` means a YAML section in one and built-in
  values in the other. Key names differ too: `rate_limit_s` (`02:325`) vs `rate_limit` (`03:30`).
- **Proposal:** in ADR-B: `CLI > env > job > YAML defaults > built-in`; key name `rate_limit_s`.

### C4. M0.3 must accept sections whose models do not exist yet
- **Where:** `plan/03-tasks.md:32-33`
- **Problem:** `jobs.example.yaml` contains `datasets` and `jobs`, modelled only in M10.1 and M11.1. Strict models would
  reject the example; lenient ones would hide typos.
- **Proposal:** `extra="forbid"` everywhere, with `datasets` and `jobs` as raw mappings on the root until those tasks.

### C5. Secrets can reach the database through the config snapshot
- **Where:** `plan/02-architecture.md:87`, `:218`; `plan/03-tasks.md:30-31`, `:120`
- **Problem:** the run stores its config as JSON. With env overrides, a Postgres URL or a Grid URL with credentials ends
  up in it, against `CLAUDE.md:31`. The login step also allows a literal `value` for a password.
- **Proposal:** in M0.3 use `SecretStr` or masked URLs, and one `redacted_dump()` method as the only way to serialise
  config. Add an acceptance criterion for it.

### C6. Lint scope is not defined
- **Where:** `plan/03-tasks.md:24-27`
- **Problem:** *(tested)* with the planned rules and default line length, `ruff check .` reports 23 errors in
  `.claude/hooks/`: 22 × E501 and one TID251 (`task_board.py:340`). Two files also fail the format check. No agent may
  edit that folder. Separately, mypy in an isolated pre-commit environment will not see pydantic.
- **Proposal:** exclude `.claude/`, set `line-length` explicitly, and run mypy in pre-commit as a local hook through
  `uv run mypy src`.

### C7. Contract details for M0.5
- **Where:** `plan/03-tasks.md:44-47`; `CLAUDE.md:36-47`
- **Problem:** the acceptance criterion covers only one contract, and some modules have no layer at all: `scoring.py`,
  `sitemap.py` (`02:125`, `:150`).
- **Proposal:**
  - set `include_external_packages = true`; without it, contracts that forbid `selenium` are an error *(tested)*;
  - set `root_packages = ["webpulse", "dashboard"]`; it works without `__init__.py`, including `1_Runs.py` *(tested)*;
  - assign `scoring` and `sitemap` a row in the layer table;
  - require one deliberate-violation test per contract.

### C8. "CI is green" needs a remote
- **Where:** `plan/03-tasks.md:38`; `.claude/skills/task/SKILL.md:100`
- **Problem:** there is no GitHub remote and agents push only on request, so the verifier cannot confirm M0.4.
- **Proposal:** the user decides before M0.4: create the repository and approve one push, or accept a local run of the
  same commands plus a later manual check.

## Concerns: settle before later milestones

| # | Where | Problem | Decide before |
|---|---|---|---|
| L1 | `02:79`, `:229`, `:252`; `03:58` | "Each page is opened once" conflicts with several viewports: the mobile viewport needs its own driver options, so a page opens once per viewport. It is unclear whether `Page` is one row per URL or per URL and viewport. | M1.1 (ADR-C) |
| L2 | `02:287-292`; `03:137` | `Check` has only `run()`, but the console check must inject JS before the page loads. Without a hook, the crawler would need a special case. | M2.3 (ADR-D) |
| L3 | `02:288-290`; `03:145`, `:164` | `Check.run` receives no run context, yet screenshots need `run_id`. `links` works on the whole run, not on a page. Screenshots exist both as a check and as the `snapshot` stage. | M3.1 (ADR-D) |
| L4 | `02:234`, `:244`; `03:368-369` | `Issue` and `Metric` require `page_id`, but fill rate is a per-run result. | M4.1: add `run_id`, make `page_id` nullable |
| L5 | `02:124`; `03:394` | `scraper/export.py` must not read `storage`, but the export command starts from stored runs. | M10.8: pass records in, or move it to `reports` |
| L6 | `03:383`, `:445` | M10.6 is accepted through `webpulse run --stages`, which appears in M11.2. | M10.6: accept through the pipeline API |
| L7 | `02:109`, `:154`, `:164`; `03:217` | `dashboard/` and `alembic.ini` are outside the package, so `webpulse dashboard` and `db upgrade` work only from a repository checkout. | M4.2, M5.1 |

## Notes
- `CLAUDE.md:38` allows `config` only stdlib and pydantic; it also needs `pydantic-settings` and PyYAML
  (plus `types-PyYAML` for `mypy --strict`).
- M0.1 is classified as light, so nobody reviews the package tree. After ADR-A and ADR-B, treat it as arch-core.
- `.claude/skills/milestone/SKILL.md:4` says "M0…M11"; the plan has M12.
- `CLAUDE.md` is outside every agent's allowlist, so **the user must apply the layer table changes**.

## ADRs to accept before M0.1

### ADR-A. Shared `domain` layer
- **Context:** V1, V2.
- **Decision:** add `webpulse/domain/`, importing only the standard library: `PageSnapshot`, `Issue`, `Severity`,
  `MetricValue`, `CheckResult`, `LinkCheck` result, `Item`, `normalize_url`, `fingerprint`. Every package may import it.
  `checks` and `scraper` use `domain` instead of `crawler.snapshot`, so they need no access to `crawler`.
  The `Check` protocol stays in `checks/base.py`, because it depends on `WebDriver`.
- **Consequences:** the contracts become simpler and need no exceptions. Edit the layer table, the tree in
  `02-architecture.md`, and tasks M2.1, M2.3, M3.1. Rule against a dumping ground: data types and pure functions only.
- **Rejected:** letting `storage`, `crawler` and `scraper` import `checks.base`, which couples them to checks.

### ADR-B. `config` owns the whole `jobs.yaml` schema
- **Context:** V3, C3, C4.
- **Decision:** `config` becomes a package: `browser.py`, `crawl.py`, `datasets.py`, `jobs.py`, `loader.py`.
  `Dataset`, `Field`, `ScrollConfig` and `Job` live there; `scraper/schema.py` is dropped. `config` may import
  `domain`, for `Severity`. Merge order: `CLI > env > job > YAML defaults > built-in`, applied to raw mappings
  before validation. Checks that need the preset registry stay in `pipeline`.
- **Consequences:** the crawler and the dashboard can read dataset settings legally. M10.1 changes files in `config/`.
  Update `CLAUDE.md:33` and `:38`.

ADR-C (viewports and page identity) and ADR-D (check lifecycle and context) can wait for the openings of M1 and M2.

## Target packages (after ADR-A and ADR-B)

```mermaid
flowchart BT
    config --> domain
    browser --> config
    crawler --> browser
    checks --> browser
    scraper --> config
    storage --> config
    analytics --> storage
    reports --> analytics
    notify --> analytics
    pipeline --> crawler & checks & scraper & reports & notify
    orchestration --> pipeline
    cli --> orchestration
    cli --> pipeline
    dashboard --> analytics
```

An arrow means "imports". Every package may also import `domain`; other transitive arrows are omitted.

## M0 order
`M0.1 → M0.2 → M0.5 → M0.3 → M0.4` is right once V5 is fixed: contracts exist before the first real module, and CI comes
last, when every command it runs exists. Add the missing "Depends on" lines: M0.2 on M0.1; M0.3 on M0.5; M0.4 on M0.3.
