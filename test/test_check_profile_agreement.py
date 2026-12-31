"""AC-3.2 of issue #180: the framework profile ``run_checks.py`` passes by flag equals the files it copies.

The no-commit mode lints the framework's hidden files with ``ruff --isolated`` and one ``--config <pair>`` per entry
of ``FRAMEWORK_RUFF_SETTINGS``, and scans them with bandit's ``-s`` list of ``FRAMEWORK_BANDIT_SKIPS`` (design D4).
The constants copy ``src/hooks/ruff.toml`` and the ``skips`` of this repository's ``[tool.bandit]`` in
``pyproject.toml``; these tests fail when a copy drifts from its source.

The oracles read each source as plain text, split into TOML tables at each header line (a line starting in column 1
with ``[``) as ``test/test_mypy_baseline.py`` ``split_tables`` does: the framework's floor, Python 3.9, has no
``tomllib``. A setting is a ``KEY = VALUE`` line of a table, its key prefixed with the table's name (``lint.``,
``lint.mccabe.``, ``lint.isort.``; none in the root table), whole-line comments and blank lines dropped.
``FRAMEWORK_RUFF_SETTINGS`` holds the same ``KEY = VALUE`` strings in any order, with the ``lint.ignore`` pair before
the ``lint.select`` pair: with the pairs in the file's order ruff reports the rules the profile ignores (DL-012).
``FRAMEWORK_BANDIT_SKIPS`` holds the ``skips`` array's entries in the file's order.

``run_checks.py`` is loaded by path under a name of this module's own, registered in ``sys.modules`` before it runs
(its dataclasses resolve their module there), so the ``run_checks`` entry another suite registers is left alone.

Run: ``python scripts/run_tests.py test/test_check_profile_agreement.py``.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
RUN_CHECKS_SCRIPT = ROOT / "src" / "payload" / "scripts" / "run_checks.py"
RUN_CHECKS_MODULE = "run_checks_profile_agreement"
HOOKS_RUFF_TOML = ROOT / "src" / "hooks" / "ruff.toml"
PYPROJECT = ROOT / "pyproject.toml"

ROOT_TABLE = ""
TABLE_HEADER_START = "["
TABLE_BRACKETS = "[]"
COMMENT_START = "#"
KEY_SEPARATOR = "="
SETTING_JOIN = " = "
TABLE_KEY_JOIN = "."
BANDIT_HEADER = "[tool.bandit]"
SKIPS_KEY = "skips"
BANDIT_SKIPS_KEY = f"{BANDIT_HEADER.strip(TABLE_BRACKETS)}{TABLE_KEY_JOIN}{SKIPS_KEY}"
LINT_IGNORE_KEY = "lint.ignore"
LINT_SELECT_KEY = "lint.select"


def load_run_checks() -> ModuleType:
    """``src/payload/scripts/run_checks.py``, loaded by path as ``RUN_CHECKS_MODULE``."""
    spec = importlib.util.spec_from_file_location(name=RUN_CHECKS_MODULE, location=RUN_CHECKS_SCRIPT)
    assert spec is not None and spec.loader is not None, f"{RUN_CHECKS_SCRIPT} is missing"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[spec.name] = module  # dataclasses resolve postponed annotations through sys.modules
    spec.loader.exec_module(module=module)
    return module


run_checks = load_run_checks()


def normalised_header(line: str) -> str:
    """The header of a table-header line with its trailing comment and all whitespace removed."""
    return "".join(line.split(sep=COMMENT_START, maxsplit=1)[0].split())


def split_tables(text: str) -> list[tuple[str, list[str]]]:
    """``(header, body lines)`` for every TOML table in ``text``; the lines before the first header are the root
    table."""
    tables: list[tuple[str, list[str]]] = [(ROOT_TABLE, [])]
    for line in text.splitlines():
        if line.startswith(TABLE_HEADER_START):
            tables.append((normalised_header(line=line), []))
        else:
            tables[-1][1].append(line)
    return tables


def table_body(text: str, header: str) -> list[str]:
    """The body lines of the one table of ``text`` whose header is ``header``."""
    bodies = [body for found, body in split_tables(text=text) if found == header]
    assert len(bodies) == 1, f"expected one {header} table, found {len(bodies)}"
    return bodies[0]


def table_pairs(header: str, body: list[str]) -> list[tuple[str, str]]:
    """``(key, value)`` for every ``KEY = VALUE`` line of one table's ``body``, in the file's order, the key prefixed
    with the table's name; whole-line comments and blank lines are not settings."""
    table = header.strip(TABLE_BRACKETS)
    pairs: list[tuple[str, str]] = []
    for line in body:
        setting = line.strip()
        if not setting or setting.startswith(COMMENT_START):
            continue
        key, separator, value = setting.partition(KEY_SEPARATOR)
        assert separator, f"{line!r} is not a one-line KEY = VALUE setting, which this plain-text reading needs"
        bare_key = key.strip()
        pairs.append((f"{table}{TABLE_KEY_JOIN}{bare_key}" if table else bare_key, value.strip()))
    return pairs


def setting_key(setting: str) -> str:
    """The key of a ``KEY = VALUE`` string."""
    return setting.partition(KEY_SEPARATOR)[0].strip()


def hooks_profile_settings() -> list[str]:
    """Every setting of ``src/hooks/ruff.toml`` as a ``KEY = VALUE`` string, in the file's order."""
    text = HOOKS_RUFF_TOML.read_text(encoding="utf-8")
    return [
        f"{key}{SETTING_JOIN}{value}"
        for header, body in split_tables(text=text)
        for key, value in table_pairs(header=header, body=body)
    ]


def framework_bandit_skips() -> tuple[str, ...]:
    """The entries of the ``skips`` array of the root ``pyproject.toml``'s ``[tool.bandit]``, in the file's order."""
    body = table_body(text=PYPROJECT.read_text(encoding="utf-8"), header=BANDIT_HEADER)
    values = [value for key, value in table_pairs(header=BANDIT_HEADER, body=body) if key == BANDIT_SKIPS_KEY]
    assert len(values) == 1, f"expected one {SKIPS_KEY} line in {BANDIT_HEADER} of {PYPROJECT}, found {values}"
    skips = json.loads(s=values[0])
    assert isinstance(skips, list), f"the {SKIPS_KEY} of {BANDIT_HEADER} is not an array: {values[0]}"
    return tuple(str(skip) for skip in skips)


def test_the_framework_ruff_settings_are_the_hooks_profile() -> None:
    expected = hooks_profile_settings()
    actual = list(run_checks.FRAMEWORK_RUFF_SETTINGS)
    assert sorted(actual) == sorted(expected), (
        f"FRAMEWORK_RUFF_SETTINGS {actual} does not hold, in any order, the settings of {HOOKS_RUFF_TOML}: {expected}"
    )
    keys = [setting_key(setting=setting) for setting in actual]
    assert LINT_IGNORE_KEY in keys and LINT_SELECT_KEY in keys, (
        f"{HOOKS_RUFF_TOML} no longer sets both {LINT_IGNORE_KEY} and {LINT_SELECT_KEY}: {expected}"
    )
    assert keys.index(LINT_IGNORE_KEY) < keys.index(LINT_SELECT_KEY), (
        f"FRAMEWORK_RUFF_SETTINGS passes {LINT_SELECT_KEY} before {LINT_IGNORE_KEY}, so ruff reports the rules the "
        f"profile ignores: {actual}"
    )


def test_the_framework_bandit_skips_are_the_framework_skips() -> None:
    expected = framework_bandit_skips()
    actual = tuple(run_checks.FRAMEWORK_BANDIT_SKIPS)
    assert actual == expected, (
        f"FRAMEWORK_BANDIT_SKIPS {actual} is not the {SKIPS_KEY} of {BANDIT_HEADER} in {PYPROJECT}: {expected}"
    )
