# M0.2 manual checks

Run from the repository root. The first run needs the internet if the ruff hooks come from a remote repository.
pre-commit sees only files known to git: stage the new files first (`git add -A`).

## AC8: all hooks pass

```bash
uv run pre-commit run --all-files; echo "exit=$?"
```

Expected: the ruff lint, ruff format and mypy hooks each show `Passed` (not `Skipped`), then `exit=0`.
`git diff --stat` shows no changes made by the hooks.

## AC4: `.claude/` stays excluded when file names are explicit

Ruff ignores its `exclude` setting for explicitly named files unless `--force-exclude` is active.
This check uses a temporary file with an unused import and bad formatting.

```bash
printf 'import   ast\n' > .claude/hooks/lint_probe.py
uv run pre-commit run --files .claude/hooks/lint_probe.py; echo "exit=$?"
cat .claude/hooks/lint_probe.py
rm .claude/hooks/lint_probe.py
```

Expected: no hook reports a problem or modifies files, `exit=0`, and the file still contains `import   ast`.
