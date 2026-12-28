"""UB-1 and UB-2 of issue #99 (design.md Correctness Properties): the CDK app leaves the shipped code and CI alone.

UB-1: the shipped trees ``src/hooks/`` and ``src/payload/`` import nothing from ``cdk``, ``aws_cdk``, ``constructs``
or ``boto3``. Every ``.py`` file under them is parsed with ``ast``; an absolute import statement, ``__import__("m")``
or ``importlib.import_module("m")`` whose top-level package is one of the four is a finding. UB-2: every job of
``.github/workflows/ci.yml`` runs on ``ubuntu-latest``, its ``runs-on:`` lines read from the ``jobs:`` block, but for
issue #168's ``installer-e2e``, which runs on its matrix's ``ubuntu-latest`` and ``windows-latest``. UB-5 is
``test/test_toolchain_integrity.py``, unchanged. These guard unchanged behaviour, so they pass as written; the two
reader tests show each guard fails on what it guards against.

Run: ``python scripts/run_tests.py test/cdk/test_boundaries.py``.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Optional, Union

import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ENCODING = "utf-8"
PYTHON_FILES = "*.py"
MODULE_SEPARATOR = "."

# UB-1 (requirements.md): the shipped trees and the four packages they import nothing from.
SHIPPED_TREES = ("src/hooks", "src/payload")
FORBIDDEN_PACKAGES = frozenset({"cdk", "aws_cdk", "constructs", "boto3"})
# `__import__("m")` and `importlib.import_module("m")`, the module given first or as `name=`.
DYNAMIC_IMPORTS = frozenset({"__import__", "import_module"})
MODULE_KEYWORD = "name"
PROBE_NAME = "probe.py"

# UB-2 (requirements.md): the workflow and the one runner every job of it runs on.
WORKFLOW_NAME = ".github/workflows/ci.yml"
WORKFLOW = ROOT / WORKFLOW_NAME
EXPECTED_RUNNER = "ubuntu-latest"
# The one job issue #168 added off that runner: AC-11.4 of `.claude/specs/issue-168-installer-engine/` runs the
# installer's end-to-end check on an Ubuntu and a Windows runner through a matrix (DL-012 of that spec), and
# `test/test_framework_install_ci_job.py` pins the matrix to `[ubuntu-latest, windows-latest]`.
MATRIX_RUNNER_JOBS = {"installer-e2e": "${{ matrix.os }}"}
JOBS_KEY = re.compile(r"^jobs:\s*(?:#.*)?$")
TOP_LEVEL_LINE = re.compile(r"^[^\s#]")
# A job is a key of the `jobs:` mapping (two spaces in); `runs-on:` is a key of a job (four spaces in). Another
# indentation finds no job or no runner, so the guard fails rather than passes on a reformatted file.
JOB_KEY = re.compile(r"^  (?P<job>[A-Za-z0-9_-]+):\s*(?:#.*)?$")
RUNS_ON = re.compile(r"^    runs-on:\s*(?P<value>.*?)\s*(?:#.*)?$")
QUOTES = "'\""


def shipped_python_files() -> list[Path]:
    return sorted(path for tree in SHIPPED_TREES for path in (ROOT / tree).rglob(PYTHON_FILES))


def line_of(*, node: ast.AST) -> int:
    return int(getattr(node, "lineno", 0))


def called_name(*, call: ast.Call) -> Optional[str]:
    """The name a call spells its function with: ``f`` for ``f(...)`` and for ``obj.f(...)``."""
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return None


def dynamic_modules(*, call: ast.Call) -> list[str]:
    """The string constants a call of ``__import__`` or ``import_module`` names its module with."""
    if called_name(call=call) not in DYNAMIC_IMPORTS:
        return []
    given = [*call.args[:1], *(keyword.value for keyword in call.keywords if keyword.arg == MODULE_KEYWORD)]
    return [node.value for node in given if isinstance(node, ast.Constant) and isinstance(node.value, str)]


def imported_modules(*, node: ast.AST) -> list[str]:
    """The absolute modules ``node`` loads; a relative import (``from . import cdk``) loads none of the packages."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom):
        return [node.module] if node.level == 0 and node.module else []
    if isinstance(node, ast.Call):
        return dynamic_modules(call=node)
    return []


def forbidden_imports(*, source: Union[str, bytes], name: str) -> list[str]:
    """``<name>:<line>: imports <module>`` for every module ``source`` loads whose top-level package is forbidden."""
    tree = ast.parse(source=source, filename=name)
    return [
        f"{name}:{line_of(node=node)}: imports {module}"
        for node in ast.walk(tree)
        for module in imported_modules(node=node)
        if module.split(MODULE_SEPARATOR)[0] in FORBIDDEN_PACKAGES
    ]


def jobs_block(*, text: str) -> list[str]:
    """The lines of the workflow's one top-level ``jobs:`` mapping, up to the next top-level key."""
    lines = text.splitlines()
    starts = [index for index, line in enumerate(lines) if JOBS_KEY.match(line)]
    assert len(starts) == 1, f"the workflow has {len(starts)} top-level `jobs:` keys, not one"
    block = []
    for line in lines[starts[0] + 1 :]:
        if TOP_LEVEL_LINE.match(line):
            break
        block.append(line)
    return block


def job_runners(*, text: str) -> dict[str, list[str]]:
    """Each job of the workflow ``text`` and the values of its ``runs-on:`` lines, comments and quotes removed."""
    runners: dict[str, list[str]] = {}
    job: Optional[str] = None
    for line in jobs_block(text=text):
        key = JOB_KEY.match(line)
        if key:
            job = key.group("job")
            runners[job] = []
            continue
        runs_on = RUNS_ON.match(line)
        if runs_on and job is not None:
            runners[job].append(runs_on.group("value").strip(QUOTES))
    return runners


def test_the_shipped_code_imports_no_cdk_or_aws_package() -> None:
    missing = [tree for tree in SHIPPED_TREES if not (ROOT / tree).is_dir()]
    assert not missing, f"the shipped trees {missing} do not exist"
    empty = [tree for tree in SHIPPED_TREES if not any((ROOT / tree).rglob(PYTHON_FILES))]
    assert not empty, f"the shipped trees {empty} hold no {PYTHON_FILES} file"
    found = [
        finding
        for path in shipped_python_files()
        for finding in forbidden_imports(source=path.read_bytes(), name=path.relative_to(ROOT).as_posix())
    ]
    assert not found, "shipped code imports a package outside the standard library (UB-1):\n" + "\n".join(found)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("import boto3", ["probe.py:1: imports boto3"]),
        ("import os\nimport aws_cdk.aws_iam as iam", ["probe.py:2: imports aws_cdk.aws_iam"]),
        ("from constructs import Construct", ["probe.py:1: imports constructs"]),
        ("from cdk.accounts import load_accounts", ["probe.py:1: imports cdk.accounts"]),
        ("import importlib\nimportlib.import_module(name='boto3.session')", ["probe.py:2: imports boto3.session"]),
        ("__import__('aws_cdk')", ["probe.py:1: imports aws_cdk"]),
        ("import cdkx, boto3x\nfrom . import cdk\nfrom .constructs import Construct\nimport json", []),
    ],
    ids=["import", "dotted-import", "from-import", "cdk-package", "import-module", "dunder-import", "none"],
)
def test_the_import_walk_finds_each_import_form(source: str, expected: list[str]) -> None:
    assert forbidden_imports(source=source, name=PROBE_NAME) == expected


def test_every_ci_job_runs_on_ubuntu_latest() -> None:
    assert WORKFLOW.is_file(), f"{WORKFLOW_NAME} does not exist"
    runners = job_runners(text=WORKFLOW.read_text(encoding=SOURCE_ENCODING))
    assert runners, f"{WORKFLOW_NAME} has no job under `jobs:`"
    expected = {job: [MATRIX_RUNNER_JOBS.get(job, EXPECTED_RUNNER)] for job in runners}
    assert runners == expected, f"the `runs-on:` of each job of {WORKFLOW_NAME} is {runners}, expected {expected}"


def test_the_runner_reader_sees_a_changed_or_missing_runner() -> None:
    text = "\n".join(
        (
            "on: push",
            "jobs:",
            "  plain:",
            "    runs-on: ubuntu-latest  # GitHub-hosted",
            "  quoted:",
            "    runs-on: 'ubuntu-latest'",
            "  moved:",
            "    runs-on: codebuild-sff-runner-${{ github.run_id }}-${{ github.run_attempt }}",
            "  unset:",
            "    steps:",
            "      - run: echo runs-on: ubuntu-latest",
            "env:",
            "  late:",
            "    runs-on: ubuntu-latest",
        )
    )
    assert job_runners(text=text) == {
        "plain": ["ubuntu-latest"],
        "quoted": ["ubuntu-latest"],
        "moved": ["codebuild-sff-runner-${{ github.run_id }}-${{ github.run_attempt }}"],
        "unset": [],
    }
