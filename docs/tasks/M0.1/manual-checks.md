# M0.1: manual checks

Run from the repository root.

| AC | Command | Expected result |
|---|---|---|
| AC1 | `uv run python -c "import webpulse"` | Exit code 0, no traceback |
| AC9 | `git diff --exit-code main -- README.md` | Exit code 0, no output |
| AC10 | `git log --oneline main` | At least one commit |
