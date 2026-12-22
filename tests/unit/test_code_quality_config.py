"""Acceptance tests for M0.2: ruff, mypy and pre-commit configuration.

Criteria: ``docs/tasks/M0.2/acs.md``. Ruff and mypy are tested by what they report for
small probes, not by the exact layout of their settings. Nothing here downloads hooks.
"""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from itertools import pairwise
from pathlib import Path
from typing import Any

import pytest
from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[2]
HOOKS_FILE = ROOT / ".pre-commit-config.yaml"
RUFF_REPO = re.compile(r"github\.com/(astral-sh|charliermarsh)/ruff-pre-commit(\.git)?/?$")

SRC_PROBE = "src/webpulse/browser/probe.py"
TEST_PROBE = "tests/unit/test_probe.py"

RULE_PROBES = [
    pytest.param("E711", SRC_PROBE, "x = 1\ny = x == None\n", id="E"),
    pytest.param("F401", SRC_PROBE, "import os\n", id="F"),
    pytest.param("I001", SRC_PROBE, "import os\nimport ast\n\nx = (os, ast)\n", id="I"),
    pytest.param("B006", SRC_PROBE, "def f(x=[]):\n    return x\n", id="B"),
    pytest.param("UP006", SRC_PROBE, "from typing import List\n\nx: List[int] = []\n", id="UP"),
    pytest.param("SIM118", SRC_PROBE, "d = {}\nx = 1 in d.keys()\n", id="SIM"),
    pytest.param("TID252", SRC_PROBE, "from ..domain import urls\n\nx = urls\n", id="TID"),
    pytest.param(
        "PT006",
        TEST_PROBE,
        'import pytest\n\n\n@pytest.mark.parametrize("a,b", [(1, 2)])\n'
        "def test_f(a, b):\n    assert a < b\n",
        id="PT",
    ),
]

SLEEP_PROBES = [
    pytest.param("import time\n\ntime.sleep(1)\n", id="module"),
    pytest.param("import time as t\n\nt.sleep(1)\n", id="module-alias"),
    pytest.param("from time import sleep\n\nsleep(1)\n", id="name"),
    pytest.param("from time import sleep as nap\n\nnap(1)\n", id="name-alias"),
]

STRICT_PROBES = [
    pytest.param("no-untyped-def", "def f(x):\n    return x\n", id="untyped-def"),
    pytest.param("type-arg", "def f(x: list) -> None:\n    x.clear()\n", id="bare-generic"),
    pytest.param(
        "no-any-return",
        "import json\n\n\ndef f(x: str) -> int:\n    return json.loads(x)\n",
        id="any-return",
    ),
    pytest.param("unused-ignore", "x: int = 1  # type: ignore\n", id="unused-ignore"),
]


def read_pyproject() -> dict[str, Any]:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def run_module(
    *args: str, cwd: Path = ROOT, stdin: str = "", **extra_env: str
) -> subprocess.CompletedProcess[str]:
    """Run ``python -m <args>`` without the GIT_* variables that git hooks export."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(
        [sys.executable, "-m", *args],
        cwd=cwd,
        env=env | extra_env,
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )


def ruff_codes(source: str, path: str) -> set[str]:
    """Lint source as if it were the file at path; return the reported rule codes."""
    options = ["--no-cache", "--no-fix", "--output-format", "json"]
    result = run_module("ruff", "check", *options, "--stdin-filename", path, "-", stdin=source)
    assert result.returncode in (0, 1), f"ruff failed:\n{result.stderr}"
    return {violation["code"] for violation in json.loads(result.stdout)}


def mypy_on_probe(tmp_path: Path, source: str) -> subprocess.CompletedProcess[str]:
    """Run ``mypy src`` with the project settings on a scratch package with one probe."""
    shutil.copy(ROOT / "pyproject.toml", tmp_path)
    package = tmp_path / "src" / "webpulse"
    package.mkdir(parents=True)
    (package / "__init__.py").touch()
    (package / "probe.py").write_text(source, encoding="utf-8")
    return run_module("mypy", "src", "--show-error-codes", cwd=tmp_path)


def load_hooks_config() -> dict[str, Any]:
    assert HOOKS_FILE.is_file(), ".pre-commit-config.yaml is missing in the repository root"
    # PyYAML arrives with pre-commit; a local import keeps the other tests independent of it.
    import yaml

    config = yaml.safe_load(HOOKS_FILE.read_text(encoding="utf-8"))
    assert isinstance(config, dict), ".pre-commit-config.yaml must be a mapping"
    return config


def local_command(hook: dict[str, Any]) -> list[str]:
    """Return the command line of a local hook, wherever it is split into args."""
    return [*shlex.split(hook.get("entry", "")), *hook.get("args", [])]


def runs_ruff(repo: dict[str, Any], hook: dict[str, Any], command: str) -> bool:
    if RUFF_REPO.search(repo["repo"]):
        ids = {"check": {"ruff", "ruff-check"}, "format": {"ruff-format"}}
        return hook["id"] in ids[command]
    words = local_command(hook)
    return repo["repo"] == "local" and ("ruff", command) in pairwise(words)


def local_mypy_hook(config: dict[str, Any]) -> dict[str, Any]:
    local = [hook for repo in config["repos"] if repo["repo"] == "local" for hook in repo["hooks"]]
    found = [hook for hook in local if "mypy" in local_command(hook)]
    assert len(found) == 1, f"expected one local mypy hook, found {len(found)}"
    return found[0]


@pytest.mark.req("M0.2-AC1")
def test_pre_commit_is_a_dev_dependency_only() -> None:
    pyproject = read_pyproject()
    group = pyproject.get("dependency-groups", {}).get("dev", [])
    dev = {Requirement(entry).name for entry in group if isinstance(entry, str)}
    runtime = {Requirement(entry).name for entry in pyproject["project"]["dependencies"]}

    assert "pre-commit" in dev, "pre-commit is not in the dev dependency group"
    assert "pre-commit" not in runtime, "pre-commit must not be a runtime dependency"


@pytest.mark.req("M0.2-AC2")
@pytest.mark.parametrize(("code", "path", "source"), RULE_PROBES)
def test_ruff_rule_family_is_enabled(code: str, path: str, source: str) -> None:
    codes = ruff_codes(source, path)

    assert code in codes, f"ruff must report {code} in {path}, got {sorted(codes)}"


@pytest.mark.req("M0.2-AC3")
@pytest.mark.parametrize("path", ["src/webpulse/cli.py", "src/webpulse/browser/waits.py"])
@pytest.mark.parametrize("source", SLEEP_PROBES)
def test_time_sleep_is_banned_in_src(source: str, path: str) -> None:
    codes = ruff_codes(source, path)

    assert "TID251" in codes, f"time.sleep is not banned in {path}, got {sorted(codes)}"


@pytest.mark.req("M0.2-AC3")
def test_other_time_functions_are_allowed_in_src() -> None:
    codes = ruff_codes("import time\n\nstart = time.monotonic()\n", SRC_PROBE)

    assert "TID251" not in codes, "only time.sleep is banned, not the whole time module"


@pytest.mark.req("M0.2-AC4")
def test_explicit_line_length_is_enforced() -> None:
    width = read_pyproject()["tool"]["ruff"].get("line-length")
    assert isinstance(width, int), "set tool.ruff.line-length explicitly"

    fits, too_long = (f'x = "{"a" * (size - 6)}"\n' for size in (width, width + 1))
    assert "E501" not in ruff_codes(fits, SRC_PROBE), f"{width} characters must be allowed"
    assert "E501" in ruff_codes(too_long, SRC_PROBE), f"{width + 1} characters must be reported"


@pytest.mark.req("M0.2-AC4")
def test_ruff_excludes_claude_directory() -> None:
    result = run_module("ruff", "check", "--show-files", ".")
    assert result.returncode == 0, f"ruff failed:\n{result.stderr}"

    files = [Path(line).relative_to(ROOT) for line in result.stdout.splitlines() if line]
    roots = {path.parts[0] for path in files}
    assert {"src", "tests"} <= roots, f"ruff must check src/ and tests/, checks {roots}"
    assert ".claude" not in roots, "ruff must exclude .claude/"


@pytest.mark.req("M0.2-AC5")
@pytest.mark.parametrize(("code", "source"), STRICT_PROBES)
def test_mypy_is_strict_for_src(tmp_path: Path, code: str, source: str) -> None:
    result = mypy_on_probe(tmp_path, source)

    assert result.returncode == 1, f"mypy src must fail:\n{result.stdout}{result.stderr}"
    assert f"[{code}]" in result.stdout, f"mypy must report {code}:\n{result.stdout}"


@pytest.mark.req("M0.2-AC5")
def test_mypy_accepts_typed_code(tmp_path: Path) -> None:
    result = mypy_on_probe(tmp_path, "def f(x: list[int]) -> int:\n    return len(x)\n")

    assert result.returncode == 0, f"mypy src must pass:\n{result.stdout}{result.stderr}"


@pytest.mark.req("M0.2-AC6")
def test_pre_commit_config_is_valid() -> None:
    assert HOOKS_FILE.is_file(), ".pre-commit-config.yaml is missing in the repository root"
    result = run_module("pre_commit", "validate-config", str(HOOKS_FILE))

    assert result.returncode == 0, f"invalid config:\n{result.stdout}{result.stderr}"


@pytest.mark.req("M0.2-AC6")
@pytest.mark.parametrize("command", ["check", "format"])
def test_pre_commit_runs_ruff(command: str) -> None:
    repos = load_hooks_config()["repos"]

    found = any(runs_ruff(repo, hook, command) for repo in repos for hook in repo.get("hooks", []))
    assert found, f"no pre-commit hook runs 'ruff {command}'"


@pytest.mark.req("M0.2-AC7")
def test_mypy_hook_is_local_and_uses_the_project_environment() -> None:
    hook = local_mypy_hook(load_hooks_config())

    assert local_command(hook) == ["uv", "run", "mypy", "src"]
    # "unsupported" is the newer pre-commit name of "system".
    assert hook.get("language") in {"system", "unsupported"}, "the hook must not be isolated"
    assert hook.get("pass_filenames") is False, "file names would widen the scope beyond src/"


@pytest.mark.req("M0.2-AC7")
def test_mypy_hook_runs_and_passes_when_src_changes(tmp_path: Path) -> None:
    config = load_hooks_config()
    hook = local_mypy_hook(config)
    # Only the mypy hook is kept: pre-commit would download the remote repositories.
    offline = config | {"repos": [{"repo": "local", "hooks": [hook]}]}
    path = tmp_path / "offline.yaml"
    path.write_text(json.dumps(offline), encoding="utf-8")

    result = run_module(
        *("pre_commit", "run", "--config", str(path), "--color", "never"),
        *("--files", "src/webpulse/cli.py"),
        PRE_COMMIT_HOME=str(tmp_path / "home"),
        UV_OFFLINE="1",
        UV_NO_SYNC="1",
    )

    output = result.stdout + result.stderr
    assert result.returncode == 0, f"the mypy hook failed:\n{output}"
    assert "Passed" in output, f"the mypy hook did not run for a file in src/:\n{output}"


@pytest.mark.req("M0.2-AC8")
@pytest.mark.parametrize(
    "command",
    [("ruff", "check", "--no-fix", "."), ("ruff", "format", "--check", "."), ("mypy", "src")],
    ids=["ruff-check", "ruff-format", "mypy"],
)
def test_repository_is_clean(command: tuple[str, ...]) -> None:
    result = run_module(*command)

    problems = result.stdout + result.stderr
    assert result.returncode == 0, f"{' '.join(command)} reports problems:\n{problems}"
