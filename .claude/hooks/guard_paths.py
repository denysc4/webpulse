#!/usr/bin/env python3
"""PreToolUse hook: allow Edit/Write/NotebookEdit only inside the given path prefixes.

Usage in agent frontmatter:
    command: python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/guard_paths.py" src dashboard pyproject.toml

Prefixes are relative to the project root. A prefix ending with "/" or naming a directory
matches everything inside it; otherwise it must match the file exactly.
Exit code 2 blocks the tool call and shows stderr to the agent.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main() -> int:
    allowed = [a.rstrip("/") for a in sys.argv[1:]]
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    tool_input = payload.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw:
        return 0

    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or ".").resolve()
    target = Path(raw)
    if not target.is_absolute():
        target = root / target
    target = target.resolve()

    try:
        rel = target.relative_to(root).as_posix()
    except ValueError:
        print(f"Blocked: {raw} is outside the project.", file=sys.stderr)
        return 2

    for prefix in allowed:
        if rel == prefix or rel.startswith(prefix + "/"):
            return 0

    print(
        f"Blocked: this agent may not edit '{rel}'. Allowed: {', '.join(allowed) or 'nothing'}. "
        "If the change is really needed, say so in your report instead of editing.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
