# 06. Open questions

Decisions discussed during planning but not yet made. When closing a question, move the decision
to the plan or an ADR (`docs/adr/`) and move the item to "Decisions made".

## Open

### 1. Check on the first task (M0.1)
- Whether `ruff_on_edit.py` fires once `pyproject.toml` exists.

### 2. Comparing Sonnet with Opus — optional
Pick 1–2 tasks of medium complexity (candidates: M2.4, M10.3) and run `implementer` on both models
against the same tests (see `05-dev-workflow.md`, "Sonnet evaluation").

### 3. Undecided items of the M0 plan review
ADR-C (viewports and page identity), ADR-D (check lifecycle and context) and L4–L7 are listed in
[plan review M0](../docs/arch/plan-M0.md). Each affected task in `03-tasks.md` has a "Decide before" note.

### 4. Location of `RunDiff`
`reports` and `notify` consume `RunDiff` but may not import `pipeline`. Needs an ADR before M11.4, see the second
finding in the [M0.1 architecture review](../docs/tasks/M0.1/arch-review.md).

## Decisions made (2026-12-22)

| Decision | Where it is recorded |
|---|---|
| Merge: agents commit to the `task/<ID>` branch, a human approves the merge into `main` (`--no-ff`); push only on request | `.claude/skills/task/SKILL.md`, step 8 |
| Run orchestrator — **Prefect 3**, a separate milestone **M12** (~10 h); APScheduler (M7.4) and the `run_requests` queue (M6.6) are cancelled | `03-tasks.md` (M12), `02-architecture.md` (decision 11), `CLAUDE.md` (the `orchestration` layer) |
| **No MVP**: all tasks one after another, each milestone closed through `/milestone`, the `v1.0.0` release at the end | `03-tasks.md`, "Execution order"; `01-overview.md`, "Scope and order" |
| Models: plan, tests and checks — Opus; code and documentation — Sonnet | `05-dev-workflow.md` |
| Human gate on the spec — only for risky tasks | `05-dev-workflow.md`, task classification |
| Architecture analysis: import-linter contracts in CI + the `architect` agent + ADRs | `05-dev-workflow.md`, `CLAUDE.md` |
| Everything in the repository is in English (except locale-specific test data) | `CLAUDE.md`, "Languages" |
| `/clear` between tasks: the skills remind the user after every task and milestone | `.claude/skills/task/SKILL.md`, step 8; `.claude/skills/milestone/SKILL.md`; `CLAUDE.md` |
| Path guard: frontmatter hooks do block writes in real Claude Code (checked 2026-12-22 with `spec-critic`), but **only in a trusted folder** — accept the trust prompt in every new clone or worktree | `.claude/hooks/guard_paths.py`, agents' frontmatter |
| Task board: agent status comes from `SubagentStart` / `SubagentStop` hooks | `.claude/hooks/task_board.py`; `05-dev-workflow.md`, "Task board" |
| Shared types, `normalize_url` and `fingerprint` live in `webpulse/domain` | [ADR-0001](../docs/adr/0001-shared-domain-layer.md) |
| `config` owns the whole `jobs.yaml` schema; priority CLI > env > job > YAML defaults > built-in | [ADR-0002](../docs/adr/0002-config-owns-jobs-schema.md) |
| "CI is green" (M0.4) is verified on a real GitHub remote; the user provides it and approves the one push | `03-tasks.md`, M0.4 |
| M0.5 creates a docstring-only `dashboard/app.py`, so the dashboard import contract is enforced from the start; its violation test uses a file under `dashboard/pages/` | `03-tasks.md`, M0.5 and M6.1 |
