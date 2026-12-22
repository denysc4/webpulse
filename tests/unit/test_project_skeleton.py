"""Acceptance tests for M0.1: repository initialisation.

Criteria: ``docs/tasks/M0.1/acs.md``. The tests check that required things are present,
never that nothing else exists, so they stay valid while the project grows.
"""

import ast
import os
import re
import subprocess
import sys
import tomllib
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

import pytest
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "src" / "webpulse"

PACKAGES = [
    "",
    "domain",
    "config",
    "pipeline",
    "scraper",
    "notify",
    "browser",
    "crawler",
    "checks",
    "storage",
    "reports",
    "analytics",
    "orchestration",
]

MODULES = [
    "cli",
    "scoring",
    "sitemap",
    "domain/snapshot",
    "domain/results",
    "domain/items",
    "domain/urls",
    "config/browser",
    "config/crawl",
    "config/datasets",
    "config/jobs",
    "config/loader",
    "pipeline/stages",
    "pipeline/presets",
    "pipeline/runner",
    "pipeline/diff",
    "scraper/extractor",
    "scraper/transforms",
    "scraper/actions",
    "scraper/export",
    "notify/rules",
    "notify/telegram",
    "notify/webhook",
    "browser/factory",
    "browser/pool",
    "browser/waits",
    "browser/cdp",
    "crawler/frontier",
    "crawler/robots",
    "crawler/loader",
    "crawler/auth",
    "checks/base",
    "checks/registry",
    "checks/links",
    "checks/console",
    "checks/performance",
    "checks/accessibility",
    "checks/seo",
    "checks/screenshot",
    "storage/models",
    "storage/repository",
    "reports/html",
    "reports/json_export",
    "analytics/compare",
    "orchestration/prefect_flows",
]

DEV_TOOLS = ["ruff", "mypy", "pytest", "pytest-cov"]


def read_file(name: str) -> str:
    """Return the text of a file in the repository root; fail if it is missing."""
    path = ROOT / name
    assert path.is_file(), f"{name} is missing in the repository root"
    return path.read_text(encoding="utf-8")


def read_pyproject() -> dict[str, Any]:
    return tomllib.loads(read_file("pyproject.toml"))


def run(*command: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run a command without the GIT_* variables that git hooks export."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


def assert_has_docstring(path: Path) -> None:
    name = path.relative_to(ROOT)
    assert path.is_file(), f"{name} is missing"
    docstring = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8")))
    assert docstring, f"{name} has no module docstring"


@pytest.mark.req("M0.1-AC1")
def test_webpulse_is_importable_from_the_src_layout(tmp_path: Path) -> None:
    # -I ignores PYTHONPATH and the current directory: only an installation can pass.
    code = "import webpulse; print(webpulse.__file__)"
    result = run(sys.executable, "-I", "-c", code, cwd=tmp_path)

    assert result.returncode == 0, f"import webpulse failed:\n{result.stderr}"
    expected = PACKAGE / "__init__.py"
    actual = Path(result.stdout.strip()).resolve()
    assert actual == expected, "webpulse is not installed from src/webpulse"


@pytest.mark.req("M0.1-AC2")
def test_project_name_readme_and_build_system() -> None:
    pyproject = read_pyproject()

    assert pyproject["project"]["name"] == "webpulse"
    assert pyproject["project"].get("readme") == "README.md"
    assert "build-system" in pyproject, "the project must be an installable package"


@pytest.mark.req("M0.1-AC2")
def test_authors_have_a_name_and_no_email() -> None:
    assert read_pyproject()["project"].get("authors") == [{"name": "denisc"}]


@pytest.mark.req("M0.1-AC2")
def test_python_version_is_3_12() -> None:
    supported = SpecifierSet(read_pyproject()["project"]["requires-python"])

    assert supported.contains("3.12.0"), f"Python 3.12 is not allowed by {supported}"
    assert not supported.contains("3.11.9"), f"Python 3.11 is allowed by {supported}"
    pinned = read_file(".python-version").strip()
    assert re.fullmatch(r"3\.12(\.\d+)?", pinned), f".python-version pins {pinned!r}"


@pytest.mark.req("M0.1-AC3")
@pytest.mark.parametrize(
    ("path", "ignored"),
    [
        (".venv/pyvenv.cfg", True),
        ("src/webpulse/__pycache__/cli.cpython-312.pyc", True),
        ("dist/webpulse-0.1.0.tar.gz", True),
        (".pytest_cache/README.md", True),
        (".mypy_cache/CACHEDIR.TAG", True),
        (".ruff_cache/CACHEDIR.TAG", True),
        (".coverage", True),
        (".env", True),
        ("pyproject.toml", False),
        ("uv.lock", False),
        (".python-version", False),
        ("README.md", False),
        ("src/webpulse/cli.py", False),
        ("tests/unit/test_project_skeleton.py", False),
        ("docs/tasks/M0.1/state.json", False),
        (".claude/settings.json", False),
    ],
)
def test_gitignore(tmp_path: Path, path: str, ignored: bool) -> None:
    # A scratch repository isolates the result from nested and local ignore files.
    (tmp_path / ".gitignore").write_text(read_file(".gitignore"), encoding="utf-8")
    init = run("git", "init", "--quiet", cwd=tmp_path)
    assert init.returncode == 0, init.stderr

    no_global = f"core.excludesFile={os.devnull}"
    result = run("git", "-c", no_global, "check-ignore", "--quiet", path, cwd=tmp_path)

    assert result.returncode in (0, 1), result.stderr
    expected = "ignored" if ignored else "tracked"
    assert (result.returncode == 0) is ignored, f"{path} must be {expected}"


@pytest.mark.req("M0.1-AC3")
@pytest.mark.parametrize("name", [".git", ".venv", ".env"])
def test_dockerignore_excludes(name: str) -> None:
    lines = [line.strip() for line in read_file(".dockerignore").splitlines()]
    rules = [line for line in lines if line and not line.startswith(("#", "!"))]
    patterns = [rule.removeprefix("**/").strip("/") for rule in rules]

    excluded = any(fnmatch(name, pattern) for pattern in patterns)
    assert excluded, f".dockerignore does not exclude {name}"


@pytest.mark.req("M0.1-AC4")
@pytest.mark.parametrize(
    "phrase",
    [
        "MIT License",
        "Permission is hereby granted, free of charge, to any person obtaining a copy",
        "The above copyright notice and this permission notice shall be included in",
        'THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND',
    ],
)
def test_license_is_mit(phrase: str) -> None:
    text = " ".join(read_file("LICENSE").split())

    assert phrase in text, f"LICENSE does not contain {phrase!r}"


@pytest.mark.req("M0.1-AC4")
def test_license_names_year_and_holder() -> None:
    text = read_file("LICENSE")
    notice = re.search(r"^Copyright \(c\) \d{4}\S* +\w+", text, re.MULTILINE)

    assert notice, "LICENSE needs a filled in 'Copyright (c) <year> <holder>' line"


@pytest.mark.req("M0.1-AC5")
@pytest.mark.parametrize("package", PACKAGES, ids=lambda name: name or "webpulse")
def test_package_exists_with_docstring(package: str) -> None:
    assert_has_docstring(PACKAGE / package / "__init__.py")


@pytest.mark.req("M0.1-AC5")
@pytest.mark.parametrize("module", MODULES)
def test_module_exists_with_docstring(module: str) -> None:
    assert_has_docstring(PACKAGE / f"{module}.py")


@pytest.mark.req("M0.1-AC5")
def test_dataset_schema_is_not_in_scraper() -> None:
    assert (PACKAGE / "scraper").is_dir(), "src/webpulse/scraper is missing"
    assert not (PACKAGE / "scraper" / "schema.py").exists(), "dropped by ADR-0002"


@pytest.mark.req("M0.1-AC6")
@pytest.mark.parametrize("tool", DEV_TOOLS)
def test_dev_dependency(tool: str) -> None:
    pyproject = read_pyproject()
    group = pyproject.get("dependency-groups", {}).get("dev", [])
    dev = {Requirement(entry).name for entry in group if isinstance(entry, str)}
    dependencies = pyproject["project"].get("dependencies", [])
    runtime = {Requirement(entry).name for entry in dependencies}

    assert tool in dev, f"{tool} is not in the dev dependency group"
    assert tool not in runtime, f"{tool} must not be a runtime dependency"


@pytest.mark.req("M0.1-AC7")
@pytest.mark.parametrize("marker", ["req", "integration"])
def test_marker_is_registered_in_pyproject(marker: str) -> None:
    pytest_config = read_pyproject().get("tool", {}).get("pytest", {})
    entries = pytest_config.get("ini_options", {}).get("markers", [])
    names = {re.split(r"[(:]", entry)[0].strip() for entry in entries}

    assert marker in names, f"{marker!r} is not registered, found {sorted(names)}"


@pytest.mark.req("M0.1-AC8")
def test_ruff_line_length_is_explicit() -> None:
    settings = read_pyproject().get("tool", {}).get("ruff", {})

    assert isinstance(settings.get("line-length"), int), "set tool.ruff.line-length"


@pytest.mark.req("M0.1-AC8")
def test_ruff_skips_claude_directory() -> None:
    result = run(sys.executable, "-m", "ruff", "check", "--show-files", ".", cwd=ROOT)
    assert result.returncode == 0, f"ruff failed:\n{result.stderr}"

    lines = result.stdout.splitlines()
    files = [Path(line).relative_to(ROOT) for line in lines if line]
    assert Path("src/webpulse/__init__.py") in files, "ruff does not check src/"
    linted = [str(path) for path in files if path.parts[0] == ".claude"]
    assert not linted, f"ruff must exclude .claude/, but checks {linted}"


@pytest.mark.req("M0.1-AC9")
def test_readme_is_kept() -> None:
    readme = read_file("README.md")

    assert readme.startswith("# WebPulse"), "README.md lost its title"
    assert "\n## " in readme, "README.md lost its content"
