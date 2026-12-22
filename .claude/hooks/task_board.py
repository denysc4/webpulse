#!/usr/bin/env python3
"""Task-level board: which pipeline agents have finished, are running, or are still to come.

Usage:
    task_board.py event            hook mode (SubagentStart / SubagentStop), reads JSON from stdin
    task_board.py statusline       status line mode, reads JSON from stdin
    task_board.py line [ID]        one-line board
    task_board.py show [ID]        full table
    task_board.py watch [ID]       full table, redrawn every 2 seconds

Without ID the task is taken from the current git branch `task/<ID>`.
Agent events are stored in `docs/tasks/<ID>/agents.jsonl`; flow and flags come from `state.json`.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
ID_RE = re.compile(r"M\d+\.\w+")
JSON_BLOCK_RE = re.compile(r"```json\s*(\{.*?\})\s*```", re.DOTALL)

# A negative verdict sends the pipeline back to this agent.
SEND_BACK = {
    "redo": "req-analyst",
    "not red": "test-writer",
    "test_dispute": "test-writer",
    "fix": "implementer",
    "changes": "implementer",
    "violations": "implementer",
}
ICONS = {
    "done": "✅",
    "running": "🔵",
    "waiting": "👤",
    "next": "🔜",
    "again": "🔁",
    "problem": "⚠️ ",
    "pending": "⚪",
}
TEXT = {
    "done": "done",
    "running": "running",
    "waiting": "waiting for you",
    "next": "next",
    "again": "will run again",
    "problem": "needs attention",
    "pending": "upcoming",
}


@dataclass
class Stage:
    """One step of the pipeline and its current state."""

    key: str  # agent name, or "gate:*" / "skill:*" for steps without an agent
    label: str
    state: str = "pending"
    runs: int = 0
    verdict: str = ""
    agent_id: str = ""
    started: float = 0.0
    spent: float = 0.0


def read_state(task: str) -> dict[str, Any]:
    try:
        data = json.loads((ROOT / "docs/tasks" / task / "state.json").read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def read_events(task: str) -> list[dict[str, Any]]:
    try:
        lines = (ROOT / "docs/tasks" / task / "agents.jsonl").read_text().splitlines()
    except OSError:
        return []
    events = []
    for line in lines:
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def plan_stages(task: str, state: dict[str, Any]) -> list[Stage]:
    """List the steps this particular task goes through."""
    full = state.get("flow", "full") == "full"
    docs_only = task.startswith("M9.")
    stages: list[Stage] = []
    if full:
        stages += [Stage("req-analyst", "spec"), Stage("spec-critic", "spec review")]
        if state.get("risky"):
            stages.append(Stage("gate:spec", "approve spec"))
    stages.append(Stage("test-writer", "tests"))
    stages.append(Stage("doc-writer" if docs_only else "implementer", "docs" if docs_only else "code"))
    stages += [Stage("verifier", "verify"), Stage("code-reviewer", "review")]
    if state.get("arch_core"):
        stages.append(Stage("architect", "architecture"))
    if state.get("security"):
        stages.append(Stage("skill:security", "security"))
    if not docs_only:
        stages.append(Stage("doc-writer", "docs"))
    stages.append(Stage("gate:merge", "merge"))
    return stages


def replay(stages: list[Stage], events: list[dict[str, Any]]) -> None:
    """Apply agent start/stop events to the stages."""
    index = {stage.key: i for i, stage in enumerate(stages)}
    for event in events:
        pos = index.get(event.get("agent", ""))
        if pos is None:
            continue
        stage = stages[pos]
        if event.get("event") == "start":
            for other in stages:  # agents run one at a time: a leftover "running" was interrupted
                if other.state == "running":
                    other.state = "again"
            for later in stages[pos + 1 :]:
                if later.state in {"done", "problem"}:
                    later.state = "again"
            stage.state, stage.verdict = "running", ""
            stage.runs += 1
            stage.agent_id, stage.started = event.get("id", ""), event.get("ts", 0.0)
            continue
        if stage.agent_id and event.get("id") != stage.agent_id:
            continue  # late stop of an older, interrupted run
        if stage.state == "running":
            stage.spent += max(0.0, event.get("ts", 0.0) - stage.started)
        stage.runs = max(stage.runs, 1)
        stage.verdict = event.get("verdict", "")
        stage.state = "problem" if stage.verdict in {"blocked", "no verdict"} else "done"
        back = SEND_BACK.get(stage.verdict)
        if back == "implementer" and back not in index:
            back = "doc-writer"
        if back in index:
            for redo in stages[index[back] : pos + 1]:
                redo.state = "again"


def resolve_other_steps(stages: list[Stage], state: dict[str, Any]) -> None:
    """Fill in human gates and skills, then mark what comes next."""
    for i, stage in enumerate(stages):
        before_done = all(s.state == "done" for s in stages[:i])
        if stage.key == "gate:spec":
            if any(s.state != "pending" for s in stages[i + 1 :]):
                stage.state = "done"
            elif before_done:
                stage.state = "waiting"
        elif stage.key == "skill:security" and state.get("security_review"):
            stage.verdict = str(state["security_review"])
            stage.state = "done" if stage.verdict == "ok" else "again"
        elif stage.key == "gate:merge" and state.get("status") == "done":
            stage.state = "waiting"
    if any(s.state in {"running", "waiting", "problem"} for s in stages):
        return
    for stage in stages:
        if stage.state in {"pending", "again"}:
            if stage.key != "gate:merge":
                stage.state = "next"
            return


def build(task: str) -> tuple[list[Stage], dict[str, Any]]:
    state = read_state(task)
    stages = plan_stages(task, state)
    replay(stages, read_events(task))
    resolve_other_steps(stages, state)
    return stages, state


def duration(seconds: float) -> str:
    total = int(seconds)
    if total < 60:
        return f"{total}s"
    if total < 3600:
        return f"{total // 60}m{total % 60:02d}s"
    return f"{total // 3600}h{total % 3600 // 60:02d}m"


def spent(stage: Stage) -> float:
    return stage.spent + (time.time() - stage.started if stage.state == "running" else 0.0)


def render_line(task: str) -> str:
    stages, _ = build(task)
    parts = []
    for stage in stages:
        part = f"{ICONS[stage.state]} {stage.label}"
        if stage.runs > 1:
            part += f" ×{stage.runs}"
        if stage.state == "running":
            part += f" {duration(spent(stage))}"
        parts.append(part)
    return f"{task}: " + " → ".join(parts)


def render_table(task: str) -> str:
    stages, state = build(task)
    flags = [k for k in ("risky", "arch_core", "security") if state.get(k)]
    head = " · ".join([f"Task {task}", f"{state.get('flow', 'full')} flow", *flags])
    rows = [head, "─" * 74]
    for stage in stages:
        who = {"gate": "you", "skill": "/security-review"}.get(stage.key.split(":")[0], stage.key)
        row = f"{ICONS[stage.state]} {stage.label:<13} {who:<17} {TEXT[stage.state]:<16}"
        row += f" {duration(spent(stage)) if stage.runs else '':>7}"
        row += f"  ×{stage.runs}" if stage.runs > 1 else "    "
        rows.append(f"{row}  {stage.verdict}".rstrip())
    rows.append("─" * 74)
    finished = sum(s.state == "done" for s in stages)
    rows.append(f"{finished}/{len(stages)} steps done · agents worked {duration(sum(map(spent, stages)))}")
    return "\n".join(rows)


def current_task() -> str | None:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "branch", "--show-current"],
        capture_output=True,
        text=True,
        check=False,
    )
    branch = result.stdout.strip()
    task = branch.removeprefix("task/")
    return task if branch.startswith("task/") and ID_RE.fullmatch(task) else None


def parse_verdict(message: str) -> str:
    """Extract the verdict from the JSON block that ends every agent reply."""
    blocks = JSON_BLOCK_RE.findall(message)
    if not blocks:
        return "no verdict"
    try:
        reply = json.loads(blocks[-1])
    except json.JSONDecodeError:
        return "no verdict"
    if reply.get("red") is False:
        return "not red"
    return str(reply.get("verdict") or reply.get("status") or "ok")


def record_event() -> None:
    payload = json.load(sys.stdin)
    task, agent = current_task(), payload.get("agent_type")
    if not task or not agent:
        return
    event = {"ts": round(time.time(), 1), "agent": agent, "id": payload.get("agent_id", "")}
    if payload.get("hook_event_name") == "SubagentStart":
        event["event"] = "start"
    else:
        event["event"] = "stop"
        event["verdict"] = parse_verdict(payload.get("last_assistant_message") or "")
    path = ROOT / "docs/tasks" / task / "agents.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as log:
        log.write(json.dumps(event) + "\n")


def user_statusline(raw: str) -> str:
    """Run the user's own status line, which the project one would otherwise replace."""
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    try:
        command = json.loads((config / "settings.json").read_text())["statusLine"]["command"]
        result = subprocess.run(
            command, shell=True, input=raw, capture_output=True, text=True, timeout=3, check=False
        )
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.rstrip()


def session_info(raw: str) -> str:
    """Model, context usage and the 5-hour limit; values Claude Code did not send are left out."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return ""
    if not isinstance(data, dict):
        return ""
    parts = []
    if model := (data.get("model") or {}).get("display_name"):
        parts.append(str(model))
    context = (data.get("context_window") or {}).get("used_percentage")
    if context is not None:
        parts.append(f"context {colored_percent(context)}")
    limit = (data.get("rate_limits") or {}).get("five_hour") or {}
    if limit.get("used_percentage") is not None:
        part = f"5h limit {colored_percent(limit['used_percentage'])}"
        if limit.get("resets_at"):
            part += time.strftime(" (resets %H:%M)", time.localtime(limit["resets_at"]))
        parts.append(part)
    return " · ".join(parts)


def colored_percent(value: float) -> str:
    """Green below 50%, yellow below 80%, red from 80%."""
    color = 32 if value < 50 else 33 if value < 80 else 31
    return f"\033[{color}m{value:.0f}%\033[0m"


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "show"
    if mode == "event":
        try:
            record_event()
        except (OSError, ValueError) as error:  # the board must never break the pipeline
            print(f"task_board: {error}", file=sys.stderr)
        return 0
    if mode == "statusline":
        raw = sys.stdin.read()
        task = current_task()
        parts = (user_statusline(raw), session_info(raw), render_line(task) if task else "")
        print("\n".join(part for part in parts if part))
        return 0

    given = sys.argv[2] if len(sys.argv) > 2 else None
    if mode not in {"line", "show", "watch"} or (given and not ID_RE.fullmatch(given)):
        print(__doc__, file=sys.stderr)
        return 1
    while True:
        task = given or current_task()
        if mode == "watch":
            print("\033[2J\033[H", end="")
        if task:
            print(render_line(task) if mode == "line" else render_table(task), flush=True)
        else:
            print("No active task: the current branch is not task/<ID>.", flush=True)
        if mode != "watch":
            return 0
        time.sleep(2)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
