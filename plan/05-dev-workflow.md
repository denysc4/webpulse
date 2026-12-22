# 05. Development workflow with agents

Goal: every task goes through requirements review, tests, code, independent verification and code review,
and the result of each step stays in the repository as an artifact. In addition we measure how **Sonnet writes code**:
planning and checks are done by Opus, code by Sonnet.

## Agents

| Agent | Model | What it does | Artifact | May edit |
|---|---|---|---|---|
| `req-analyst` | Opus | Task from the plan → spec with criteria AC1..n | `docs/tasks/<ID>/spec.md` | `docs/tasks/` |
| `spec-critic` | Opus | Reviews the spec: coverage, testability, scope, architecture | `spec-critique.md` | `docs/tasks/` |
| `test-writer` | Opus | Acceptance tests before the code (red), fixtures, demo pages, manual checks | `tests/…`, `manual-checks.md` | `tests/`, `demo_site/`, `docs/tasks/` |
| `implementer` | **Sonnet** | Code until the tests are green; fixes for findings | `src/…` | `src/`, `dashboard/`, project configs |
| `verifier` | Opus | Runs all checks itself, matches every AC with a test, manual checks | `verification.md` | `docs/tasks/` |
| `code-reviewer` | Opus | Diff review: bugs, spec compliance, layers, security | `review.md` | `docs/tasks/` |
| `architect` | Opus | Architecture analysis: milestone plan, core tasks, milestone review | `docs/arch/*.md`, `arch-review.md` | `docs/arch/`, `docs/tasks/` |
| `doc-writer` | Sonnet | Task status, CHANGELOG, README, ADRs | `CHANGELOG.md`, `docs/adr/` | `docs/`, `plan/`, `README.md`, `CHANGELOG.md` |

**Why Opus writes the tests and not Sonnet:** the tests are the definition of "done". If the same model writes both
the tests and the code, it will fit the tests to its implementation, and the Sonnet evaluation will not be fair.

Agent definitions: `.claude/agents/*.md`. Write restrictions: the `guard_paths.py` hook in each agent's frontmatter.

## Orchestration

Agents in Claude Code cannot start other agents, so the main session is in charge, through skills:
- **`/task <ID>`** — one task from spec to merge (`.claude/skills/task/SKILL.md`);
- **`/milestone M<n> --open`** — architecture review of the milestone plan before the start;
- **`/milestone M<n>`** — closing a milestone: full test run, E2E demo, architecture review, Sonnet report.

### Full flow (`full`)
```
 1. req-analyst   → spec.md
 2. spec-critic   → ok | redo (≤ 2 rounds)
    [human gate — risky tasks only]
 3. test-writer   → tests fail (red)             → commit test(<ID>), SHA in state.json
 4. implementer   → tests green (green)          → commit feat(<ID>)
 5. verifier      → pass | fix (≤ 3 rounds → 4)
 6. code-reviewer → approve | changes (≤ 2 rounds → 4 → 5)
 6a. architect    — arch-core tasks only
 6b. /security-review — only tasks with login and tokens
 7. doc-writer    → status, CHANGELOG, ADR
 8. Sonnet metrics → docs/sonnet-eval/log.csv
    [human gate — merge task/<ID> into main]
    [reminder — /clear before the next task]
```

### Light flow (`light`)
For tasks ≤ 1 h that are neither risky nor arch-core: steps 1, 2 and 7 are skipped.
`test-writer` numbers the criteria from "Done when" itself in `acs.md`, then 3 → 4 → 5 → 6 → metrics → merge.

### `/clear` between tasks
After every task and every milestone, run `/clear` and only then start the next command. The skills remind you about it
in their final message and give the exact next command.
- **Why:** the previous task's conversation takes up context, costs tokens on every request and can leak
  outdated decisions into the next task.
- **Why it is safe:** all state is in files (`state.json`, `docs/tasks/<ID>/`, `log.csv`, git), nothing important
  lives only in the chat. An unfinished task is resumed after `/clear` with the same `/task <ID>`.
- **When not to:** in the middle of a step, or while a question from the orchestrator is waiting for your answer.

### Task board
Shows which agents have finished, which one is running and which are still to come for the current task:
- **in the chat** — `/task` prints a one-line board after each agent and the full table at the start and the end;
- **in the status line** of the Claude Code terminal, updated every 5 s while on a `task/<ID>` branch;
  above it, always: model, context usage (high → time for `/clear`) and the 5-hour limit with its reset time;
- **in a second terminal, live** — `python3 .claude/hooks/task_board.py watch`;
- **for any task, also a finished one** — `python3 .claude/hooks/task_board.py show M2.4`.

✅ done · 🔵 running · 🔜 next · ⚪ upcoming · 🔁 will run again (sent back) · 👤 waiting for you · ⚠️ needs attention.
`×2` is the number of runs. The data comes from the `SubagentStart` / `SubagentStop` hooks, not from what the
orchestrator says. An agent that was interrupted stays "running" until the next agent starts.

### Task classification
| Type | Tasks | What is added |
|---|---|---|
| Risky | M1.3, M2.6, M3.4, M7.2, M7.3, M8.2, M8.3, M10.2, M11.8, M12.3 | Human gate on the spec |
| Arch-core | M0.3, M0.5, M3.1, M4.1, M4.4, M10.1, M10.6, M11.1, M12.1 | `architect` reviews the task's code |
| Security | M2.6, M11.8 | `/security-review` |
| Documentation | M9.1–M9.4 | `doc-writer` instead of `implementer` |

Round limits keep the agents from looping forever: once a limit is reached, the orchestrator stops and asks you.

## How the checks are kept honest
1. **Whoever writes does not check.** Verifier, reviewer and architect cannot edit code (`guard_paths.py`).
2. **The verifier does not trust reports** — only the output of commands it ran itself.
3. **Tests cannot be "adjusted".** The implementer cannot write to `tests/`; the verifier checks
   `git diff <tests_commit> -- tests demo_site` — it must be empty. A test can only be changed through a
   "dispute" (`test_dispute`), which is resolved by test-writer and counted in the metrics.
4. **Traceability:** requirement R → criterion AC → test with `req("<ID>-ACn")` → row in `verification.md` with evidence.
5. **Flaky tests:** the verifier runs integration tests twice.
6. **Hooks:** after every `.py` edit — `ruff format` + `ruff check --fix`; remaining errors go back to the agent.

## Artifacts
```
docs/
├── tasks/<ID>/
│   ├── state.json          # step, rounds, tests SHA, status
│   ├── agents.jsonl        # agent starts/stops and verdicts (written by hooks, feeds the task board)
│   ├── spec.md             # requirements and criteria (full)
│   ├── acs.md              # criteria (light)
│   ├── spec-critique.md
│   ├── manual-checks.md
│   ├── verification.md     # AC → test → result → evidence
│   ├── review.md
│   └── arch-review.md      # arch-core
├── arch/
│   ├── plan-M<n>.md        # milestone plan review
│   ├── review-M<n>.md      # milestone code review
│   └── demo-M<n>.md        # milestone E2E demo
├── adr/NNNN-*.md           # architecture decisions
└── sonnet-eval/
    ├── log.csv             # one row per task
    └── summary.md          # per-milestone summaries
```

## Sonnet evaluation

For every task in `docs/sonnet-eval/log.csv`:

| Metric | What it shows |
|---|---|
| `verify_first_pass` | Whether the code passed verification on the first attempt |
| `impl_rounds`, `verify_rounds` | How many fix rounds were needed |
| `review_important`, `review_nit` | How many important and minor findings in the **first** review |
| `arch_violations` | Layer and architecture violations |
| `disputes` | How many times Sonnet disputed a test (and whether it was right — in notes) |
| `escalations` | How many times a human had to be called |
| `loc_added`, `files_changed` | Amount of code |
| `notes` | The main type of mistake in the task |

`/milestone` aggregates this into `summary.md`: share of tasks passed on the first attempt, average rounds, typical mistakes
with examples, comparison with the plan estimate. To keep the experiment clean, evaluate Sonnet after a milestone, not after every task.

**Comparison with Opus (optional):** one or two tasks of medium complexity can be done twice — `implementer`
on Sonnet and on Opus (temporarily change `model:` in `.claude/agents/implementer.md`, separate branches) — and
the same metrics compared on identical tests.

## Architecture analysis

Recommendation: **combine an architect agent, automated contracts and ADRs.**

1. **`import-linter` in CI (task M0.5).** The layer rules from `CLAUDE.md` are written as contracts
   (`forbidden`, `independence`, `layers`) in `pyproject.toml`. Violations are caught automatically on every commit,
   with no model involved. This is the cheapest and most reliable level.
2. **The `architect` agent (Opus)** — where judgement is needed:
   - `/milestone M<n> --open` — before a milestone: will the tasks force a rewrite later, are ADRs needed;
   - arch-core tasks — review of the public interfaces that later tasks will rely on;
   - `/milestone M<n>` — review of the whole codebase with the tools below.
3. **Tools for architect** (through `uvx`, not added to the project):
   - `pydeps` — module dependency graph;
   - `radon` — cyclomatic complexity and maintainability index;
   - `deptry` — unused and missing dependencies;
   - `vulture` — dead code;
   - `git log --stat` — where changes concentrate.
4. **ADRs (`docs/adr/`).** When the code legitimately departs from the plan, the decision is recorded, not made silently.
   ADRs take precedence over `02-architecture.md`.
5. **Before the project starts:** `/milestone M0 --open` — architect reviews all of `02-architecture.md` and the M0 plan.

## Getting started
```
cd ~/my_work/webpulse
claude
> /milestone M0 --open     # review of the architecture and the M0 plan
> /clear
> /task M0.1               # repository initialisation (creates git)
> /clear                   # after every task
> /task M0.2 …             # then in the order from 03-tasks.md
> /clear
> /milestone M0            # close the milestone
```

## Cost and pace
- The full flow is 6–8 agent calls per task, the light one 3–4. Most calls are Opus.
- The most expensive steps are the verifier (runs everything) and fix rounds. If the budget is limited:
  the light flow for all tasks ≤ 1.5 h and `architect` only when closing milestones.
- `/clear` between tasks keeps the orchestrator's context small, so every request costs less.
- Tasks are done sequentially on one branch; in parallel — only independent tasks, each in its own session.

## What to check on the first task
- That the `guard_paths.py` hook in the agents' frontmatter really blocks writes outside the allowed paths
  (for example, ask `verifier` to create a file in `src/` — it must be refused).
- That `ruff_on_edit.py` fires once `pyproject.toml` exists (task M0.1).
