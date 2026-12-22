#!/usr/bin/env python3
"""PostToolUse hook: run ruff format + ruff check --fix on an edited .py file.

Remaining lint errors are returned with exit code 2 so the agent sees and fixes them.
Does nothing until the project has a pyproject.toml (before task M0.1) or when uv is missing.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    raw = (payload.get("tool_input") or {}).get("file_path")
    if not raw or not raw.endswith(".py"):
        return 0

    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or ".")
    if not (root / "pyproject.toml").exists() or shutil.which("uv") is None:
        return 0

    path = Path(raw)
    if not path.exists():
        return 0

    run = ["uv", "run", "--quiet", "ruff"]
    subprocess.run([*run, "format", "--quiet", str(path)], cwd=root, check=False)
    result = subprocess.run(
        [*run, "check", "--fix", "--quiet", str(path)],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        out = (result.stdout + result.stderr).strip()
        print(f"ruff found problems in {path}:\n{out}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
