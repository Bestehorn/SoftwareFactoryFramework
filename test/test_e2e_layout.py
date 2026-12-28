"""L: the end-to-end check's separation from the default run, read from the repository (issue #99, design.md D9;
requirements AC-7.4; DL-007).

The end-to-end check (``test/e2e/``) reads the deployed AWS accounts and runs only through
``python scripts/run_checks.py --group e2e``, whose ``e2e_argv`` hands ``scripts/run_tests.py`` the arguments
``test/e2e -o addopts=``. These tests run in the default collection with no network and no AWS call, as
``test/test_forge_suite_layout.py`` does for ``test/forge``: they run ``pytest --collect-only`` on ``test/e2e`` under
the default configuration (``pyproject.toml`` sets no ``python_files``, so only ``test_*.py`` modules are collected),
which collects no test, and with the e2e group's arguments under the suite's own ``test/e2e/pytest.ini``, which
collects the one test of ``e2e_runner_deployed.py`` once per entry of ``config/aws_accounts.json``, its id the
entry's name; and they read that ini with ``configparser``: exactly ``[pytest]`` and its one key
``python_files = e2e_*.py``. A collection imports the e2e module and runs none of its tests. Every oracle is a literal
written here; the entry names are read from the accounts file with ``json``, never through ``cdk``.

Run: ``python scripts/run_tests.py test/test_e2e_layout.py``.
"""

from __future__ import annotations

import configparser
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Optional, Sequence

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ENCODING = "utf-8"
COLLECTION_TIMEOUT_SECONDS = 300
DEFAULT_CONFIGURATION = "pyproject.toml"

# The end-to-end check's layout (D9).
E2E_SUITE = "test/e2e"
E2E_DIRECTORY = ROOT / E2E_SUITE
E2E_CONFIGURATION_NAME = "test/e2e/pytest.ini"
E2E_CONFIGURATION = ROOT / E2E_CONFIGURATION_NAME
CONFTEST_NAME = "test/e2e/conftest.py"
CONFTEST = ROOT / CONFTEST_NAME
# The module's path from test/e2e, the rootdir the suite's own configfile makes.
E2E_MODULE = "e2e_runner_deployed.py"
E2E_MODULE_NAME = "test/e2e/e2e_runner_deployed.py"
E2E_MODULE_PATH = ROOT / E2E_MODULE_NAME
CONFIGURATION_SECTION = "pytest"
# D9: `[pytest]` with its one key.
EXPECTED_E2E_CONFIGURATION = {"python_files": "e2e_*.py"}
# The arguments `scripts/run_checks.py` `e2e_argv` hands `scripts/run_tests.py`, written here as read there.
E2E_GROUP_ARGUMENTS = (E2E_SUITE, "-o", "addopts=")

# The accounts file the e2e test is parametrized over (D9: one id per entry, the entry's name).
ACCOUNTS_FILE_NAME = "config/aws_accounts.json"
ACCOUNTS_FILE = ROOT / ACCOUNTS_FILE_NAME
ACCOUNTS_KEY = "accounts"

NO_TESTS_COLLECTED = "no tests collected"
COLLECTION_ERROR_MARKERS = ("ERROR collecting", "ImportError", "ModuleNotFoundError")
# One line of `--collect-only -q`: a node id `<module>::<test>`, a parametrized test's id with its `[...]` parameter.
COLLECTED_ITEM = re.compile(r"^(?P<module>[^\s:][^:]*\.py)::(?P<test>[^\s\[]+)(?:\[(?P<parameter>.*)\])?$")


class CaseKeepingParser(configparser.ConfigParser):
    """An INI reader that keeps each key as written, as pytest reads its ``pytest.ini``."""

    def optionxform(self, optionstr: str) -> str:
        return optionstr


def read_document(*, path: Path) -> str:
    return path.read_text(encoding=SOURCE_ENCODING)


def collect_only(*, arguments: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """``python -m pytest --collect-only -q -p no:cacheprovider`` with ``arguments``, from the repository root."""
    return subprocess.run(
        args=[sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *arguments],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=COLLECTION_TIMEOUT_SECONDS,
        check=False,
    )


def collection_errors(*, output: str) -> list[str]:
    return [marker for marker in COLLECTION_ERROR_MARKERS if marker in output]


def collected_items(*, output: str) -> list[tuple[str, str, Optional[str]]]:
    """Each test ``--collect-only -q`` lists: its module's path from the rootdir, its name, and its parameter id
    (``None`` for a test that is not parametrized)."""
    items = (COLLECTED_ITEM.match(line.strip()) for line in output.splitlines())
    return [(item.group("module"), item.group("test"), item.group("parameter")) for item in items if item]


def entry_names() -> list[str]:
    """The names of the accounts file's entries: the keys of its ``accounts`` object."""
    document = json.loads(s=read_document(path=ACCOUNTS_FILE))
    accounts = document.get(ACCOUNTS_KEY) if isinstance(document, dict) else None
    assert isinstance(accounts, dict) and accounts, f"{ACCOUNTS_FILE_NAME} holds no non-empty `{ACCOUNTS_KEY}` object"
    return list(accounts)


def configuration_problems() -> list[str]:
    """D9: ``test/e2e/pytest.ini`` holds the one section ``[pytest]`` with exactly its one key."""
    parser = CaseKeepingParser(interpolation=None)
    try:
        parser.read_string(string=read_document(path=E2E_CONFIGURATION), source=E2E_CONFIGURATION_NAME)
    except configparser.Error as exc:
        return [f"{E2E_CONFIGURATION_NAME} is not an INI file configparser reads: {exc}"]
    sections = parser.sections()
    if sections != [CONFIGURATION_SECTION]:
        return [f"{E2E_CONFIGURATION_NAME} holds the sections {sections}, not exactly [{CONFIGURATION_SECTION}]"]
    keys = dict(parser[CONFIGURATION_SECTION])
    if keys != EXPECTED_E2E_CONFIGURATION:
        return [f"{E2E_CONFIGURATION_NAME} holds {keys}, not exactly {EXPECTED_E2E_CONFIGURATION}"]
    return []


def test_the_default_configuration_collects_no_e2e_test() -> None:
    """AC-7.4: the default configuration collects no test under ``test/e2e/``, its module there to be left out."""
    assert E2E_DIRECTORY.is_dir(), f"the end-to-end check's directory {E2E_SUITE} does not exist"
    assert E2E_MODULE_PATH.is_file(), f"the end-to-end module {E2E_MODULE_NAME} does not exist"
    completed = collect_only(arguments=["-c", DEFAULT_CONFIGURATION, E2E_SUITE])
    output = completed.stdout + completed.stderr
    expected = int(pytest.ExitCode.NO_TESTS_COLLECTED)
    assert completed.returncode == expected, f"the collection exited {completed.returncode}, not {expected}:\n{output}"
    assert NO_TESTS_COLLECTED in output, f"the collection does not say `{NO_TESTS_COLLECTED}`:\n{output}"
    errors = collection_errors(output=output)
    assert not errors, f"the collection reports {errors}:\n{output}"


def test_the_e2e_group_collects_one_test_per_entry() -> None:
    """AC-7.4: with the e2e group's arguments, ``test/e2e/pytest.ini`` collects the one test of
    ``e2e_runner_deployed.py`` once per entry of the accounts file, each id the entry's name."""
    for path, name in (
        (E2E_CONFIGURATION, E2E_CONFIGURATION_NAME),
        (CONFTEST, CONFTEST_NAME),
        (E2E_MODULE_PATH, E2E_MODULE_NAME),
        (ACCOUNTS_FILE, ACCOUNTS_FILE_NAME),
    ):
        assert path.is_file(), f"{name} does not exist"
    names = entry_names()
    completed = collect_only(arguments=E2E_GROUP_ARGUMENTS)
    output = completed.stdout + completed.stderr
    succeeded = int(pytest.ExitCode.OK)
    assert completed.returncode == succeeded, (
        f"the collection exited {completed.returncode}, not {succeeded}:\n{output}"
    )
    errors = collection_errors(output=output)
    assert not errors, f"the collection reports {errors}:\n{output}"
    items = collected_items(output=completed.stdout)
    tests = sorted({(module, test) for module, test, _parameter in items})
    assert len(tests) == 1 and tests[0][0] == E2E_MODULE, (
        f"the collection of {E2E_SUITE} lists the tests {tests}, not one test of {E2E_MODULE}:\n{output}"
    )
    parameters = [parameter for _module, _test, parameter in items]
    assert sorted(parameters, key=str) == sorted(names), (
        f"the collection of {E2E_SUITE} lists the ids {parameters}, not one per entry of {ACCOUNTS_FILE_NAME} "
        f"{names}:\n{output}"
    )


def test_the_e2e_configuration_holds_only_its_python_files() -> None:
    """AC-7.4: ``test/e2e/pytest.ini`` is ``[pytest]`` with its one key ``python_files = e2e_*.py``."""
    assert E2E_CONFIGURATION.is_file(), f"{E2E_CONFIGURATION_NAME}, the end-to-end check's configfile, does not exist"
    problems = configuration_problems()
    assert not problems, "\n".join(problems)
