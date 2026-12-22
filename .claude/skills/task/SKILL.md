---
name: task
description: >-
  Runs one WebPulse plan task (e.g. M2.4) through the agent pipeline: requirements → spec review →
  acceptance tests (red) → implementation on Sonnet (green) → independent verification → code review →
  architecture review for core tasks → docs, with commits on branch task/<ID>, loop limits, a human gate for
  risky tasks and Sonnet metrics. Use whenever the user says "/task M2.4", "do task M3.1",
  "next task", "continue the task", "redo M2.4" (in any language) or asks to implement anything from plan/03-tasks.md.
---

# /task `<ID>` [`--full` | `--light`] [`--from <step>`]

You are the orchestrator. You do NOT write specs, tests, code or reviews yourself — agents do.
You keep state, pass short prompts, read agents' JSON replies, commit, enforce limits and talk to the user.
Keep your context small: read artifacts only when you need a decision, never dump them into chat.

## 0. Preflight
0. If this conversation already contains another finished task or milestone, remind the user to run `/clear` and repeat
   the command; continue here only if they say so.
1. No git repo yet (task M0.1) → `git init -b main`, commit the existing `plan/`, `.claude/`, `docs/`, `CLAUDE.md`, `README.md`.
2. Working tree must be clean (`git status --porcelain`); otherwise ask the user.
3. Find the task in `plan/03-tasks.md`: title, estimate, dependencies. If the task is marked "cancelled" (M6.6, M7.4) → stop and name the task that replaces it.
4. Dependencies: each must have `docs/tasks/<dep>/state.json` with `"status": "done"`. If not → tell the user
   which are missing and ask whether to continue anyway.
5. Classify:
   - **risky** (human gate on spec): M1.3, M2.6, M3.4, M7.2, M7.3, M8.2, M8.3, M10.2, M11.8, M12.3;
   - **arch-core** (architect reviews the code): M0.3, M0.5, M3.1, M4.1, M4.4, M10.1, M10.6, M11.1, M12.1;
   - **security** (run `/security-review` after code review): M2.6, M11.8;
   - **docs-only** (doc-writer instead of implementer): M9.1–M9.4;
   - **flow**: `light` if estimate ≤ 1 h and not risky and not arch-core; else `full`. `--full` / `--light` override.
6. Create or resume `docs/tasks/<ID>/state.json`:
   ```json
   {"id": "M2.4", "flow": "full", "risky": false, "arch_core": false, "security": false,
    "status": "in_progress", "step": "spec", "tests_commit": null,
    "rounds": {"spec": 0, "verify": 0, "review": 0, "disputes": 0}, "verify_first_pass": null,
    "review_important": 0, "review_nit": 0, "arch_violations": 0, "escalations": 0, "security_review": null, "started": "<ISO date>"}
   ```
   Resume from `step` (or `--from`).
7. Branch: `git switch task/<ID>` if it exists, else `git switch -c task/<ID> main`.

Commit after every step: `git add -A && git commit -m "<type>(<ID>): <what>"` (types: `docs`, `test`, `feat`,
`fix`, `refactor`). End each message with the Co-Authored-By trailer Claude Code asks for in this session.
Update `state.json` before each commit.

**Board:** hooks record every agent start/stop in `docs/tasks/<ID>/agents.jsonl` (never edit it; commit it with the step).
Show the user where the task is, copying the script output into your message in a code block:
- after preflight and in the final report — `python3 .claude/hooks/task_board.py show`;
- after each agent finishes — `python3 .claude/hooks/task_board.py line`.

## 1. Spec — `req-analyst` (full flow only)
Prompt: task ID, flow, risky / arch-core flags, (on redo) path to `spec-critique.md`.
Commit `docs(<ID>): spec`.

## 2. Spec review — `spec-critic` (full flow only)
`redo` → back to step 1 with the critique. Max **2** redo rounds; then show the open issues to the user and ask.
**Gate (risky tasks only):** show the user the spec summary (requirements, ACs, out of scope, open questions)
with AskUserQuestion: approve / change (with notes) / stop. Non-risky tasks continue automatically,
but if the spec has open questions that need a human decision, ask anyway.
Commit `docs(<ID>): spec review`.

## 3. Acceptance tests — `test-writer`
Must reply `"red": true` with a sensible `red_reason`. A test that errors because of its own bug → send back once.
Commit `test(<ID>): acceptance tests` and store the commit SHA in `state.json.tests_commit`.

## 4. Implementation — `implementer` (Sonnet)
Prompt: task ID, flow, paths to spec / `acs.md`, list of tagged tests; on fix rounds — the paths of
`verification.md`, `review.md`, `arch-review.md` and the concrete failed items.
- `test_dispute` → call `test-writer` with the dispute. If it changes tests, commit
  `test(<ID>): fix test after dispute`, update `tests_commit`, `rounds.disputes += 1`, then re-run step 4.
- `blocked` → show the reason to the user.
- docs-only tasks: call `doc-writer` here instead of `implementer`.
Commit `feat(<ID>): …` (first round) or `fix(<ID>): …` (later rounds).

## 5. Verification — `verifier`
`fix` → step 4 with the failed items. Max **3** verify rounds (`rounds.verify`). Record
`verify_first_pass` (true if the first verification passed). After the limit → escalate to the user
(`escalations += 1`) with the failing items and options: one more round / take over manually / stop.
Commit `docs(<ID>): verification`.

## 6. Code review — `code-reviewer`
`changes` → step 4 with the important findings, then step 5 again, then step 6 again. Max **2** review rounds.
Nits are not fixed in the loop — they stay in `review.md` for later. Count `review_important` / `review_nit`
from the FIRST review (that is the measure of Sonnet's code quality).
- arch-core tasks: then call `architect` in mode `task <ID>`; `violations` → step 4 → 5 → 6a once more.
- security tasks: then run the `/security-review` skill; real findings → step 4.
  Set `state.json.security_review` to `"ok"` or `"findings"` (back to `null` when the code changes again).
Commit `docs(<ID>): review`.

## 7. Docs — `doc-writer` (full flow; in light flow only the status line in plan/03-tasks.md)
Commit `docs(<ID>): changelog and status`.

## 8. Finish
1. Append one row to `docs/sonnet-eval/log.csv` (create with header if missing):
   `date,task,flow,risky,est_h,impl_rounds,disputes,verify_first_pass,verify_rounds,review_important,review_nit,arch_violations,escalations,files_changed,loc_added,loc_removed,notes`
   (`loc_*` from `git diff --shortstat <tests_commit> HEAD -- src dashboard`). `notes`: the main kind of
   mistake Sonnet made, in a few words, or empty.
2. `state.json.status = "done"`, commit `docs(<ID>): metrics`.
3. Report to the user (short): what was built, AC table summary, rounds, open nits, ADRs created.
4. Ask with AskUserQuestion: merge `task/<ID>` into `main` (`git merge --no-ff`) / leave the branch for review /
   more changes. Merge only after approval. Never push to a remote unless the user asks.
5. **`/clear` reminder** — always the last thing in the final message, after the merge answer has been handled
   (also when the task stops early or is left on its branch). Find the next command in `plan/03-tasks.md`,
   "Execution order" (next task, or `/milestone M<n>` after the last task of a milestone), and write, in the user's language:
   > 🧹 Task `<ID>` is finished. Run `/clear`, then `/task <next ID>`. All state is saved in files.

   For an unfinished task the next command is `/task <ID>` (it resumes from `state.json`).
   You cannot run `/clear` yourself. Do not start the next task in the same session unless the user insists.

## Rules
- Never edit `src/`, `tests/` or artifacts yourself, even "just one line" — send it to the right agent.
  Exception: `state.json`, `log.csv`, git commands.
- Agents run one after another on the same branch; do not run implementer and verifier in parallel.
- If an agent reply has no JSON or contradicts its artifact, re-ask it once, then escalate.
- After the last task of a milestone, the next command in the `/clear` reminder is `/milestone M<n>`.
