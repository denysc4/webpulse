---
name: milestone
description: >-
  Closes or opens a WebPulse milestone (M0…M12): checks that all its tasks are done, runs the full test suite
  and an end-to-end demo on demo_site, gets a whole-codebase architecture review, files ADRs, summarises how
  Sonnet did on the milestone, reviews the next milestone's plan and asks the user to approve moving on.
  Use for "/milestone M2", "close the milestone", "check the milestone", "what is next after M3",
  "architecture review", "how is Sonnet doing" (in any language).
---

# /milestone `M<n>` [`--open`]

You orchestrate; agents do the analysis. Keep the chat short; details go to files.

## `--open` (before the first task of a milestone, and once for M0 before any code)
1. Call `architect` in mode `plan M<n>` → `docs/arch/plan-M<n>.md`.
2. If it reports `adr_needed` or `violations` in the plan → show them to the user, then `doc-writer` files ADRs
   and notes in the plan after the user agrees.
3. Suggest the next task: the first not-done task of this milestone in the order from `plan/03-tasks.md`,
   section "Execution order" (the order is not always numeric, e.g. M8.1 is done right after M1).

## Close (default)
1. **Tasks:** list all the milestone's tasks (skip ones marked "cancelled", e.g. M6.6, M7.4) and their
   `docs/tasks/<ID>/state.json` status. Not done → show the list and ask whether to close anyway.
2. **Full suite:** `uv run ruff check .`, `uv run mypy src`, `uv run lint-imports`,
   `uv run pytest -q --cov=webpulse` (unit + integration). Record results.
3. **E2E demo:** run what the milestone delivers against `demo_site` (e.g. M2 — crawl, M5 — `webpulse audit`
   + HTML report, M6 — dashboard via AppTest / headless Streamlit, M10 — `webpulse scrape`, M11 — each preset with
   `--dry-run` and one real run). Save commands and trimmed output to `docs/arch/demo-M<n>.md`.
4. **Architecture:** `architect` in mode `milestone M<n>` → `docs/arch/review-M<n>.md`.
   `violations` → create fix tasks: add them to `plan/03-tasks.md` as `M<n>.F1`, `M<n>.F2` … (via `doc-writer`)
   and run them with `/task` before closing.
5. **ADRs:** `doc-writer` files the `adr_needed` items.
6. **Sonnet report:** aggregate the milestone rows of `docs/sonnet-eval/log.csv` and the `review.md` /
   `verification.md` files of its tasks into a section of `docs/sonnet-eval/summary.md`:
   tasks, share of first-pass verifications, mean implementer rounds, important findings per task,
   disputes, escalations, the 3–5 most frequent kinds of mistakes with examples (file:line), and how the
   actual effort compared with the plan estimate. Be factual; no praise.
7. **Next milestone:** `architect` in mode `plan M<n+1>`.
8. **Gate:** show the user a short summary (suite, demo, architecture verdict, Sonnet numbers, risks for the
   next milestone) and ask with AskUserQuestion: close and tag `m<n>` / fix first / stop.
   On approval: `git tag m<n>` on `main`. There is no MVP and no interim releases: after the last milestone in the order (M9) also tag `v1.0.0`.

## `/clear` reminder (both modes)
End the final message, after the gate has been answered, with a reminder in the user's language:
> 🧹 Milestone `M<n>` is opened / closed. Run `/clear`, then `<next command>`. All state is saved in files.

The next command follows "Execution order" in `plan/03-tasks.md`: after `--open` — the milestone's first not-done task;
after closing — `/milestone M<next> --open`; if the user chose to fix first — the `/task <ID>` to fix.
You cannot run `/clear` yourself.
