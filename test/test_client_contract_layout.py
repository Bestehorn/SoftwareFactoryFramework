"""The client-contract suite's offline guards and helpers, read and loaded from the repository (issue #99, design.md
"Collection", "The installed clone", "Sessions", "Verdict lines", "Scenario: `contract_broken_credentials.py`", Testing
Strategy, Correctness Properties; AC-1.3, AC-2.1, AC-3.1, AC-3.3, AC-3.4, AC-4.1, AC-4.2, AC-7.4, UB-1, UB-3).

``test/client_contract/`` is a live tree with its own ``pytest.ini``: the default collection collects none of its
scenarios but imports its ``conftest.py``. These tests run in the default collection with no network, no credential
and no ``claude``:

- UB-3: ``offline_guard()``, and the fixture ``offline`` over it, make ``socket.socket.connect`` raise, refuse a
  process start that names ``claude``, and make ``builtins.open``, ``io.open``, ``os.open`` and ``pathlib.Path.open``
  refuse any path under a directory named ``credentials``, wherever it is (in a linked worktree the real token is in
  the main checkout's ``credentials/``). The other default tests of the suite load this file by path
  under ``client_contract_layout`` and call ``offline_guard()``, so this file imports with no side effect.
- AC-1.3: with ``fleet_installed_clone``, ``forge_ephemeral`` and every ``framework_installer`` entry first taken off
  ``sys.modules``, the conftest loads by path inside the guard with every process start refused, and loads
  ``test/fleet_support/installed_clone.py`` under ``fleet_installed_clone``; and ``skipping_outcomes`` and
  ``collection_hooks`` of L find nothing in any module of ``test/client_contract/`` or ``test/fleet_support/``.
- AC-2.1 (AST): the conftest's ``installed_clone`` is a ``pytest.fixture`` with no ``scope`` that calls
  ``refuse_distributed_run`` before its one ``with`` block, whose item calls ``installed_clone`` on the module the
  conftest loaded under ``fleet_installed_clone``, whatever name binds it, and yields once inside it; and
  ``installed_clone.py`` enters ``provision`` once, as a ``with`` item.
- UB-1 (AST): no module of ``src/hooks/`` or ``src/payload/`` imports a module of the ``test`` package, or imports, or
  names in a string other than a docstring, ``fleet_support``, ``client_contract`` or ``forge_ephemeral``.
- AC-3.1: ``session_builder.arguments`` of a synthetic ``SessionPlan``, for each value of ``resume`` and of
  ``include_hook_events``, starts ``[claude, -p]``, holds the leg's flag pairs and ``--verbose``, ``--resume S`` or
  ``--session-id S`` and never both, ``--include-hook-events`` only when the plan asks for hook events, and none of
  ``--bare``, ``--permission-mode`` or ``--dangerously-skip-permissions`` (``_argument_problems``, which wave 4's
  test applies to every ``PLANS`` entry and ``PROBE_PLAN``).
- AC-3.3: the ``env`` that ``settings_writer.write_settings`` writes holds AC-3.3's pairs exactly, ``AWS_REGION`` read
  here from ``config/aws_accounts.json`` with ``json``, never through ``cdk``.
- AC-7.4: ``settings_writer.broken_credentials_env`` of a synthetic environment and ``tmp_path`` empties every
  ``AWS_CONTAINER_`` name it holds and the four documented ones, disables the metadata service, and names two empty
  files it created in ``tmp_path`` for the AWS config and shared-credentials files.
- AC-3.4: ``session_builder.require`` judges a synthetic ``SessionRun`` by its last ``result`` event, never by its exit
  code.
- AC-4.1, AC-4.2: ``verdict_log.log_verdict`` emits one INFO record, ``CONTRACT-VERDICT `` and a sorted-key JSON object
  of the five fields; ``verdict_log.expectation_problem`` gives a problem naming the pair exactly when a verdict
  differs from what ``relied_on`` holds for it.

Every subject, and L (``test/test_forge_suite_layout.py``, whose AST helpers these tests reuse), is loaded by path
inside a test body (``_load_by_path``) after asserting that its file exists, so a missing subject fails its test on an
assertion, never on an import or a collection error. The helpers ``stream_reader.py``, ``session_builder.py``,
``settings_writer.py`` and ``verdict_log.py`` load in that order (``_helper``), each under its own module name, the
name the scenarios import it by, with the repository root first on ``sys.path`` for the test so that
``settings_writer.py`` imports ``cdk.accounts``. Every helper test runs inside ``offline_guard()`` (fixture
``offline``).

Run: ``python scripts/run_tests.py test/test_client_contract_layout.py``.
"""

from __future__ import annotations

import ast
import builtins
import contextlib
import importlib.util
import io
import json
import logging
import os
import pathlib
import socket
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePath
from types import ModuleType
from typing import Any, Callable, Iterator, Mapping, Optional, Sequence

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ENCODING = "utf-8"
PYTHON_FILES = "*.py"
MODULE_SEPARATOR = "."

# L, the forge suite's layout test, loaded by path under its fixed key (`test/test_framework_install_ci_job.py`).
LAYOUT_PATH = ROOT / "test" / "test_forge_suite_layout.py"
LAYOUT_MODULE = "forge_suite_layout"
LAYOUT_DESCRIPTION = "the forge suite's layout test"

# design Components: the suite's conftest and the shared fixture, and the keys design "Collection" loads them under.
SUITE_DIRECTORY = ROOT / "test" / "client_contract"
FLEET_SUPPORT_DIRECTORY = ROOT / "test" / "fleet_support"
CONTRACT_TREES = (SUITE_DIRECTORY, FLEET_SUPPORT_DIRECTORY)
CONFTEST_PATH = SUITE_DIRECTORY / "conftest.py"
CONFTEST_NAME = "test/client_contract/conftest.py"
CONFTEST_DESCRIPTION = "the client-contract suite's conftest"
#: The key these tests load the conftest under; taken off ``sys.modules`` before each guarded load.
CONFTEST_MODULE = "client_contract_conftest"
INSTALLED_CLONE_PATH = FLEET_SUPPORT_DIRECTORY / "installed_clone.py"
INSTALLED_CLONE_NAME = "test/fleet_support/installed_clone.py"
INSTALLED_CLONE_DESCRIPTION = "the installed-clone fixture"
INSTALLED_CLONE_MODULE = "fleet_installed_clone"
EPHEMERAL_MODULE = "forge_ephemeral"
INSTALLER_PACKAGE = "framework_installer"
#: The ``sys.modules`` entries a guarded conftest load makes afresh, beside every ``framework_installer`` entry.
RELOADED_MODULES = frozenset({CONFTEST_MODULE, INSTALLED_CLONE_MODULE, EPHEMERAL_MODULE})
SYS_PATH = "path"

# AC-2.1: the conftest's fixture, and the function of `installed_clone.py` its one `with` item calls.
FIXTURE_NAME = "installed_clone"
CONTEXT_FUNCTION = "installed_clone"

# UB-3: what the guard refuses.
#: The directory name the guard refuses every path under, wherever it is.
CREDENTIALS_SEGMENT = "credentials"
CONNECTS = ("connect", "connect_ex")
#: The calls a read or a write of a file goes through (`test/test_forge_support.py` `OPEN_TARGETS`); the guard also
#: replaces ``pathlib.Path.open``.
OPEN_TARGETS = ((builtins, "open"), (io, "open"), (os, "open"))
PATH_OPEN = "open"
PATH_OPENER = "pathlib.Path.open"
#: The parameter that names the file: ``file`` of ``open`` and ``io.open``, ``path`` of ``os.open``.
OPENED_FILE_KEYWORDS = ("file", "path")
POPEN_INIT = "__init__"
POPEN_STARTER = "subprocess.Popen"
#: ``Popen(args, bufsize, executable, ...)``: the parameters that name the program, and their positions after ``self``.
POPEN_PROGRAM_KEYWORDS = ("args", "executable")
POPEN_PROGRAM_POSITIONS = (0, 2)
#: The ``os`` functions that start a program, where the platform has them.
OS_PROCESS_STARTS = ("system", "execv", "execve", "spawnv", "spawnve", "posix_spawn", "posix_spawnp", "startfile")
CLAUDE_PROGRAM = "claude"
#: A file name that runs Claude Code: the program, and the forms Windows starts it under.
CLAUDE_PROGRAMS = frozenset({CLAUDE_PROGRAM, "claude.exe", "claude.cmd", "claude.bat", "claude.ps1"})
QUOTES = "'\""

# UB-1: the shipped trees, the package the repository's `test/` imports as, and the suites' support names.
SHIPPED_TREES = (ROOT / "src" / "hooks", ROOT / "src" / "payload")
TEST_PACKAGE = "test"
TEST_SUPPORT_NAMES = ("fleet_support", "client_contract", "forge_ephemeral")
#: The nodes that can load a module: the two import statements, and a call of ``__import__`` or ``import_module``.
IMPORTING_NODES = (ast.Import, ast.ImportFrom, ast.Call)
#: A module that reaches the test tree on lines 2, 3 and 4 and names a support module in its docstring only, so UB-1's
#: scan is shown to find each kind of reach before it scans the shipped trees.
UB1_SAMPLE_NAME = "sample.py"
UB1_SAMPLE = (
    '"""Names client_contract in its docstring only."""\n'
    "import test.forge.ephemeral\n"
    "from . import fleet_support\n"
    'LOADED = "forge_ephemeral"\n'
)
UB1_SAMPLE_LINES = [2, 3, 4]
PROBLEM_SEPARATOR = ":"
PROBLEM_LINE_FIELD = 1

# The guard's own test: a name no file under a `credentials/` directory has, so an unguarded open reads nothing, and a
# file under `tmp_path` whose name starts with the segment but is no `credentials/` directory, which the guard allows.
GUARD_PROBE_NAME = "offline-guard-probe.txt"
GUARD_NOTE_NAME = "credentialsfile.txt"
GUARD_NOTE = "offline"
LOOPBACK = ("127.0.0.1", 9)

# design "Collection": the helpers, loaded by path in this order, each under the module name the scenarios import it by.
STREAM_READER = "stream_reader"
SESSION_BUILDER = "session_builder"
SETTINGS_WRITER = "settings_writer"
VERDICT_LOG = "verdict_log"
HELPERS = (STREAM_READER, SESSION_BUILDER, SETTINGS_WRITER, VERDICT_LOG)
HELPER_DESCRIPTION = "the client-contract helper"
PYTHON_SUFFIX = ".py"

# AC-3.1: a keeper leg's argument list (design "Sessions"; design note §2, row "Leg"; DL-002).
PRINT_FLAG = "-p"
OUTPUT_FORMAT_FLAG = "--output-format"
STREAM_JSON = "stream-json"
VERBOSE_FLAG = "--verbose"
SETTINGS_FLAG = "--settings"
MAX_TURNS_FLAG = "--max-turns"
SESSION_ID_FLAG = "--session-id"
RESUME_FLAG = "--resume"
HOOK_EVENTS_FLAG = "--include-hook-events"
#: The flags no leg passes.
FORBIDDEN_FLAGS = ("--bare", "--permission-mode", "--dangerously-skip-permissions")
#: Every flag a leg may pass ("No other flag exists in the module").
LEG_FLAGS = frozenset(
    {
        PRINT_FLAG,
        OUTPUT_FORMAT_FLAG,
        VERBOSE_FLAG,
        SETTINGS_FLAG,
        MAX_TURNS_FLAG,
        SESSION_ID_FLAG,
        RESUME_FLAG,
        HOOK_EVENTS_FLAG,
    }
)
FLAG_MARK = "-"
#: The synthetic plans' fields and the session id and settings file their argument lists are built for.
PLAN_NAME = "layout-plan"
PLAN_PROMPT = "Reply with the single word READY."
PLAN_MAX_TURNS = 3
SESSION_ID = "6f1c0d2a-4b7e-4c39-9a85-2e0f3b1d7c64"
SETTINGS_FILE = Path("contract-settings.json")

# AC-3.3: the settings file's `env` block (requirements AC-3.3), and the accounts file its region comes from.
SETTINGS_NAME = "settings.json"
ENV_KEY = "env"
ACCOUNTS_NAME = "config/aws_accounts.json"
ACCOUNTS_PATH = ROOT / ACCOUNTS_NAME
ACCOUNTS_KEY = "accounts"
DEV_ENTRY = "dev"
REGION_KEY = "region"
REGION_NAME = "AWS_REGION"
#: AC-3.3's pairs beside ``AWS_REGION``, as requirements AC-3.3 spells them.
BEDROCK_PAIRS = {
    "CLAUDE_CODE_USE_BEDROCK": "1",
    "DISABLE_AUTOUPDATER": "1",
    "DISABLE_UPDATES": "1",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "eu.anthropic.claude-opus-5-5",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "eu.anthropic.claude-sonnet-5-5",
}
#: An ``env_extra`` pair, as ``contract_resume.py``'s second settings file adds one.
MARKER_NAME = "SFF_CONTRACT_MARKER"
MARKER_VALUE = "layout-marker"

# AC-7.4: the broken-credentials recipe (design "Scenario: `contract_broken_credentials.py`").
CONTAINER_PREFIX = "AWS_CONTAINER_"
#: The four documented container names, emptied whether or not the environment holds them.
DOCUMENTED_CONTAINER_NAMES = (
    "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI",
    "AWS_CONTAINER_CREDENTIALS_FULL_URI",
    "AWS_CONTAINER_AUTHORIZATION_TOKEN",
    "AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE",
)
METADATA_DISABLED_NAME = "AWS_EC2_METADATA_DISABLED"
METADATA_DISABLED = "true"
#: The two file variables, each naming an empty file the recipe creates in the scenario's directory.
AWS_FILE_NAMES = ("AWS_CONFIG_FILE", "AWS_SHARED_CREDENTIALS_FILE")
#: The static credential and profile names the recipe empties.
STATIC_SOURCE_NAMES = (
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_PROFILE",
    "AWS_WEB_IDENTITY_TOKEN_FILE",
    "AWS_ROLE_ARN",
    "AWS_BEARER_TOKEN_BEDROCK",
)
MAX_RETRIES_NAME = "CLAUDE_CODE_MAX_RETRIES"
MAX_RETRIES = "1"
EMPTY = ""
#: A job environment: one documented container name, one undocumented one, a look-alike that does not start with the
#: prefix, and two names the recipe leaves alone.
SYNTHETIC_ENVIRON = {
    "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI": "/v2/credentials/layout-probe",
    "AWS_CONTAINER_LAYOUT_PROBE": "probe",
    "AWS_CONTAINERISH": "not-a-container-name",
    "AWS_REGION": "eu-central-1",
    "PATH": "/usr/local/bin:/usr/bin",
}

# AC-3.4: the stream events a synthetic run holds (design "Sessions"), and what `require` accepts.
TYPE_KEY = "type"
SUBTYPE_KEY = "subtype"
IS_ERROR_KEY = "is_error"
TERMINAL_REASON_KEY = "terminal_reason"
SESSION_ID_KEY = "session_id"
VERSION_KEY = "claude_code_version"
MODEL_KEY = "model"
MESSAGE_KEY = "message"
MESSAGE_ID_KEY = "id"
SYSTEM_TYPE = "system"
INIT_SUBTYPE = "init"
ASSISTANT_TYPE = "assistant"
RESULT_TYPE = "result"
SUCCESS = "success"
DURING_EXECUTION = "error_during_execution"
MAX_TURNS_SUBTYPE = "error_max_turns"
TERMINAL_REASON = "layout-terminal-reason"
CLIENT_VERSION = "0.0.0-layout"
MODEL = "layout-model"
MESSAGE_ID = "layout-message"
STDERR_TEXT = "layout stderr: the session ended"
#: A session that must complete accepts only ``(False, "success")``; the Stop-gate session also accepts its turn limit.
ACCEPT_SUCCESS = ((False, SUCCESS),)
ACCEPT_SUCCESS_OR_MAX_TURNS = ((False, SUCCESS), (True, MAX_TURNS_SUBTYPE))
ERROR_EXIT = 1

# AC-4.1, AC-4.2: the verdict line (design "Verdict lines").
VERDICT_PREFIX = "CONTRACT-VERDICT "
ASSUMPTION_KEY = "assumption"
SIGNAL_KEY = "signal"
VERDICT_KEY = "verdict"
OBSERVED_KEY = "observed"
PROVEN = "proven"
REFUTED = "refuted"
LINE_BREAK = "\n"
LOGGED_ASSUMPTION = "§6.2"
LOGGED_SIGNAL = "session-id"
#: Observed values in an order that is not sorted, so the line's sorted keys are the writer's.
LOGGED_OBSERVED = {"records": 4, "every_session_id_matches": True}
#: Two (assumption, signal) pairs and the verdict the plan relies on for each.
RELIED_ON_FIRST = ("§6.1", "turn-continues")
RELIED_ON_SECOND = ("§6.5", "cold-not-above-held")
RELIED_ON_SAMPLE = {RELIED_ON_FIRST: PROVEN, RELIED_ON_SECOND: REFUTED}
JUDGED_OBSERVED = {"count": 1}


def _is_loaded_from(*, module: ModuleType, path: Path) -> bool:
    """``module``'s ``__file__`` resolves to ``path``."""
    location = getattr(module, "__file__", None)
    return location is not None and Path(str(location)).resolve() == path.resolve()


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name``.

    It first asserts that the file exists, so a missing subject fails the calling test on this assertion. A
    ``sys.modules`` entry is reused only while its ``__file__`` resolves to ``path``; a new module is registered there
    before it runs, so its dataclasses resolve their module, and taken off again when it raises
    (``test/forge/conftest.py`` ``_load_ephemeral``, ``test/test_framework_install_ci_job.py`` ``_load_by_path``).
    """
    assert path.is_file(), f"{description} {path.relative_to(ROOT).as_posix()} does not exist"
    loaded = sys.modules.get(name)
    if loaded is not None and _is_loaded_from(module=loaded, path=path):
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"{description} {path} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _layout() -> ModuleType:
    """L, ``test/test_forge_suite_layout.py``, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=LAYOUT_PATH, name=LAYOUT_MODULE, description=LAYOUT_DESCRIPTION)


def _refuse_connection(self: socket.socket, *arguments: Any) -> None:
    pytest.fail(reason=f"a default test opened a connection to {arguments!r}; UB-3 allows none")


def _is_credential_path(*, target: Any) -> bool:
    """``target`` is a path name, not a descriptor, whose resolved path lies under a directory named exactly
    ``credentials``, wherever it is: this checkout's, the main checkout's of a linked worktree, or any other."""
    if not isinstance(target, (str, bytes, os.PathLike)):
        return False
    resolved = Path(os.fsdecode(filename=target)).resolve()
    return CREDENTIALS_SEGMENT in resolved.parent.parts


def _opened_file(*, positional: Sequence[Any], keywords: dict[str, Any]) -> Any:
    """The file an ``open`` call names: its first argument (``self`` of ``Path.open``), or its ``file`` or ``path``."""
    if positional:
        return positional[0]
    return next((keywords[name] for name in OPENED_FILE_KEYWORDS if name in keywords), None)


def _refusing_credentials(*, original: Callable[..., Any], opener: str) -> Callable[..., Any]:
    """``original``, an ``open``, that first fails the test when it is given a path under a ``credentials``
    directory."""

    def refusing(*positional: Any, **keywords: Any) -> Any:
        target = _opened_file(positional=positional, keywords=keywords)
        if _is_credential_path(target=target):
            pytest.fail(reason=f"`{opener}` was given {target!r}, under a credentials/ directory; UB-3 allows none")
        return original(*positional, **keywords)

    return refusing


def _program_names(*, value: Any) -> list[str]:
    """The case-folded file names ``value`` holds as a command: each whitespace-separated token, without quotes, of a
    command line or of each element of an argument list."""
    if isinstance(value, (str, bytes, os.PathLike)):
        return [PurePath(token.strip(QUOTES)).name.casefold() for token in os.fsdecode(filename=value).split()]
    if isinstance(value, (list, tuple)):
        return [name for part in value for name in _program_names(value=part)]
    return []


def _names_claude(*, values: Sequence[Any]) -> bool:
    """One of ``values`` names a program in ``CLAUDE_PROGRAMS``."""
    return any(name in CLAUDE_PROGRAMS for value in values for name in _program_names(value=value))


def _popen_program(*, positional: Sequence[Any], keywords: dict[str, Any]) -> list[Any]:
    """What a ``Popen(...)`` call runs: its ``args`` and its ``executable``, given by position or by name."""
    named = [keywords.get(name) for name in POPEN_PROGRAM_KEYWORDS]
    return named + [positional[index] for index in POPEN_PROGRAM_POSITIONS if len(positional) > index]


def _refusing_claude_popen(*, original: Callable[..., Any]) -> Callable[..., Any]:
    """``original``, ``Popen.__init__``, that first fails the test when the program it runs is ``claude``."""

    def guarded(self: subprocess.Popen[Any], *positional: Any, **keywords: Any) -> None:
        program = _popen_program(positional=positional, keywords=keywords)
        if _names_claude(values=program):
            pytest.fail(reason=f"a default test started `{CLAUDE_PROGRAM}`: {program!r}; UB-3 allows none")
        original(self, *positional, **keywords)

    return guarded


def _refusing_claude_start(*, original: Callable[..., Any], starter: str) -> Callable[..., Any]:
    """``original``, an ``os`` process start, that first fails the test when its command names ``claude``."""

    def guarded(*positional: Any, **keywords: Any) -> Any:
        if _names_claude(values=[*positional, *keywords.values()]):
            pytest.fail(reason=f"a default test started `{CLAUDE_PROGRAM}` through `os.{starter}`; UB-3 allows none")
        return original(*positional, **keywords)

    return guarded


def _os_process_starts() -> list[str]:
    """The names of ``OS_PROCESS_STARTS`` this platform's ``os`` has."""
    return [name for name in OS_PROCESS_STARTS if hasattr(os, name)]


@contextlib.contextmanager
def offline_guard() -> Iterator[None]:
    """UB-3: inside, ``socket.socket.connect`` and ``connect_ex`` fail the test; a ``subprocess.Popen`` or ``os``
    process start whose program or command line names ``claude`` (``CLAUDE_PROGRAMS``) fails it before the process
    exists; and ``builtins.open``, ``io.open``, ``os.open`` and ``pathlib.Path.open`` fail it, before anything is
    opened, for any path whose resolved parents include a directory named exactly ``credentials``, wherever it is (this
    checkout's, the main checkout's when this is a linked worktree, one under ``tmp_path``). A refusal is
    ``pytest.fail``, which no ``except Exception`` in a subject absorbs; every other call reaches the original, and
    every original is back on exit."""
    with pytest.MonkeyPatch.context() as patch:
        for name in CONNECTS:
            patch.setattr(target=socket.socket, name=name, value=_refuse_connection)
        for target, name in OPEN_TARGETS:
            refusing = _refusing_credentials(original=getattr(target, name), opener=f"{target.__name__}.{name}")
            patch.setattr(target=target, name=name, value=refusing)
        path_open = _refusing_credentials(original=pathlib.Path.open, opener=PATH_OPENER)
        patch.setattr(target=pathlib.Path, name=PATH_OPEN, value=path_open)
        popen = _refusing_claude_popen(original=subprocess.Popen.__init__)
        patch.setattr(target=subprocess.Popen, name=POPEN_INIT, value=popen)
        for name in _os_process_starts():
            patch.setattr(target=os, name=name, value=_refusing_claude_start(original=getattr(os, name), starter=name))
        yield


@pytest.fixture
def offline() -> Iterator[None]:
    """UB-3: the test runs inside ``offline_guard()``."""
    with offline_guard():
        yield


def _refusing_any_start(*, starter: str) -> Callable[..., None]:
    """A process start that fails the test, naming ``starter`` and the command it was given."""

    def refuse(*positional: Any, **keywords: Any) -> None:
        command = [value for value in positional if isinstance(value, (str, bytes, os.PathLike, list, tuple))]
        pytest.fail(reason=f"`{starter}` started a process while {CONFTEST_NAME} was imported: {command!r}")

    return refuse


@contextlib.contextmanager
def _no_process_start() -> Iterator[None]:
    """AC-1.3: inside, ``subprocess.Popen.__init__`` and every ``os`` process start fail the test before any process
    exists."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=subprocess.Popen, name=POPEN_INIT, value=_refusing_any_start(starter=POPEN_STARTER))
        for name in _os_process_starts():
            patch.setattr(target=os, name=name, value=_refusing_any_start(starter=f"os.{name}"))
        yield


@dataclass(frozen=True)
class GuardedLoad:
    """The conftest as loaded under the AC-1.3 guard, and the module it registered under ``fleet_installed_clone``."""

    conftest: ModuleType
    installed_clone: Optional[ModuleType]


def _is_reloaded(*, key: str) -> bool:
    """``key`` is a ``sys.modules`` entry a guarded conftest load makes afresh."""
    return key in RELOADED_MODULES or key == INSTALLER_PACKAGE or key.startswith(INSTALLER_PACKAGE + MODULE_SEPARATOR)


def _reloaded_keys() -> list[str]:
    return [key for key in sys.modules if _is_reloaded(key=key)]


def _load_conftest_offline(*, patch: pytest.MonkeyPatch) -> GuardedLoad:
    """AC-1.3: the conftest, loaded by path inside ``offline_guard()`` and ``_no_process_start()``.

    Through ``patch`` (undone after the test), the conftest's key, ``fleet_installed_clone``, ``forge_ephemeral`` and
    every ``framework_installer`` entry are first taken off ``sys.modules``, so the whole chain the conftest imports
    runs under the guard, and ``sys.path`` is a copy, so the root the conftest puts first is gone after the test. The
    entries the load made are taken off again before this returns.
    """
    for key in _reloaded_keys():
        patch.delitem(dic=sys.modules, name=key)
    patch.setattr(target=sys, name=SYS_PATH, value=list(sys.path))
    try:
        with offline_guard(), _no_process_start():
            conftest = _load_by_path(path=CONFTEST_PATH, name=CONFTEST_MODULE, description=CONFTEST_DESCRIPTION)
        return GuardedLoad(conftest=conftest, installed_clone=sys.modules.get(INSTALLED_CLONE_MODULE))
    finally:
        for key in _reloaded_keys():
            sys.modules.pop(key, None)


def _relative(*, path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _parsed(*, path: Path) -> ast.Module:
    return ast.parse(source=path.read_text(encoding=SOURCE_ENCODING), filename=str(path))


def _contract_modules() -> list[Path]:
    """Every ``.py`` file under ``test/client_contract/`` and ``test/fleet_support/``."""
    return sorted(path for tree in CONTRACT_TREES if tree.is_dir() for path in tree.rglob(PYTHON_FILES))


def _is_function_fixture(*, decorator: ast.expr, bindings: Any, layout: ModuleType) -> bool:
    """``decorator`` is ``pytest.fixture``, or ``fixture`` imported from pytest, bare or called with no ``scope`` (and
    no ``**`` that could carry one)."""
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    if isinstance(target, ast.Attribute):
        is_rooted = layout.is_rooted_in(node=target.value, roots=bindings.modules)
        names_fixture = target.attr == layout.FIXTURE_FUNCTION and is_rooted
    else:
        names_fixture = isinstance(target, ast.Name) and bindings.imported.get(target.id) == layout.FIXTURE_FUNCTION
    keywords = decorator.keywords if isinstance(decorator, ast.Call) else []
    scoped = any(keyword.arg in (layout.SCOPE_KEYWORD, None) for keyword in keywords)
    return bool(names_fixture) and not scoped


def _clone_bindings(*, loaded: GuardedLoad) -> frozenset[str]:
    """The conftest's module-level names bound to the module it loaded under ``fleet_installed_clone``."""
    clone = loaded.installed_clone
    if clone is None:
        return frozenset()
    return frozenset(name for name, value in vars(loaded.conftest).items() if value is clone)


def _calls_installed_clone(*, expression: ast.expr, bindings: frozenset[str]) -> bool:
    """``expression`` is ``<name>.installed_clone(...)``, ``<name>`` one of ``bindings``."""
    function = expression.func if isinstance(expression, ast.Call) else None
    return (
        isinstance(function, ast.Attribute)
        and function.attr == CONTEXT_FUNCTION
        and isinstance(function.value, ast.Name)
        and function.value.id in bindings
    )


def _with_item_problems(*, block: Any, bindings: frozenset[str]) -> list[str]:
    """The one ``with`` block's one item calls ``installed_clone`` on the module loaded under
    ``fleet_installed_clone``."""
    items = [item.context_expr for item in block.items]
    if len(items) == 1 and _calls_installed_clone(expression=items[0], bindings=bindings):
        return []
    entered = [ast.unparse(ast_obj=item) for item in items]
    return [
        f"its `with` block enters {entered}, not one call of `{CONTEXT_FUNCTION}` on the module loaded under "
        f"`{INSTALLED_CLONE_MODULE}` (bound to {sorted(bindings)})"
    ]


def _refusal_problems(*, function: Any, nodes: Sequence[ast.AST], block: Any, layout: ModuleType) -> list[str]:
    """The fixture calls ``refuse_distributed_run`` once, as a statement of its own body, before its ``with`` block."""
    refusal = layout.the_refusal(function=function, nodes=nodes)
    if refusal is None:
        return [f"it does not call `{layout.DISTRIBUTED_RUN_REFUSAL}` exactly once, as a statement of its own body"]
    if block is None:
        return []
    refused_at = layout.holding_statement(function=function, node=refusal)
    if refused_at >= layout.holding_statement(function=function, node=block):
        return [f"it calls `{layout.DISTRIBUTED_RUN_REFUSAL}` after, not before, its `with` block"]
    return []


def _yield_problems(*, nodes: Sequence[ast.AST], block: Any) -> list[str]:
    """The fixture's body holds one ``yield``, and it lies inside its ``with`` block."""
    yields = [node for node in nodes if isinstance(node, (ast.Yield, ast.YieldFrom))]
    if len(yields) != 1 or not isinstance(yields[0], ast.Yield):
        return [f"its body holds {len(yields)} `yield` or `yield from` expressions, not one `yield`"]
    inside = block is not None and any(
        node is yields[0] for statement in block.body for node in ast.walk(node=statement)
    )
    return [] if inside else ["its `yield` is not inside its `with` block"]


def _fixture_problems(*, function: Any, tree: ast.Module, bindings: frozenset[str], layout: ModuleType) -> list[str]:
    """AC-2.1: the conftest's ``installed_clone`` fixture, against design Correctness Properties AC-2.1."""
    problems = []
    names = layout.pytest_bindings(tree=tree)
    decorators = function.decorator_list
    if not any(_is_function_fixture(decorator=item, bindings=names, layout=layout) for item in decorators):
        problems.append("it is not decorated `pytest.fixture` with no `scope`")
    nodes = layout.body_nodes(function=function)
    blocks = [node for node in nodes if isinstance(node, layout.WITH_NODES)]
    block = blocks[0] if len(blocks) == 1 else None
    if block is None:
        problems.append(f"its body holds {len(blocks)} `with` blocks, not one")
    else:
        problems += _with_item_problems(block=block, bindings=bindings)
    problems += _refusal_problems(function=function, nodes=nodes, block=block, layout=layout)
    return problems + _yield_problems(nodes=nodes, block=block)


def _shipped_modules() -> list[Path]:
    """Every ``.py`` file under ``src/hooks/`` and ``src/payload/``."""
    return sorted(path for tree in SHIPPED_TREES for path in tree.rglob(PYTHON_FILES))


def _absolute_imports(*, node: ast.AST, layout: ModuleType) -> list[str]:
    """The modules an absolute import statement, or ``__import__`` or ``import_module`` of a constant, loads."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom) and node.level == 0:
        return list(layout.imported_modules(node=node))
    return list(layout.dynamic_imports(node=node))


def _names_test_support(*, module: str) -> bool:
    return any(part in TEST_SUPPORT_NAMES for part in module.split(sep=MODULE_SEPARATOR))


def _test_tree_imports(*, tree: ast.Module, layout: ModuleType) -> list[tuple[int, str]]:
    """Each import of a module of the ``test`` package, and each import, relative ones included, of a module one of
    whose dotted parts is in ``TEST_SUPPORT_NAMES``: its line and the module."""
    found: set[tuple[int, str]] = set()
    for node in ast.walk(node=tree):
        if not isinstance(node, IMPORTING_NODES):
            continue
        line = layout.line_of(node=node)
        absolute = _absolute_imports(node=node, layout=layout)
        found.update((line, module) for module in absolute if module.split(sep=MODULE_SEPARATOR)[0] == TEST_PACKAGE)
        loaded = [*layout.imported_modules(node=node), *layout.dynamic_imports(node=node)]
        found.update((line, module) for module in loaded if _names_test_support(module=module))
    return sorted(found)


def _tree_problems(*, tree: ast.Module, name: str, layout: ModuleType) -> list[str]:
    """UB-1 for one parsed module, ``name`` its path: each line ``<name>:<line>: <what it reaches>``."""
    problems = [f"{name}:{line}: imports `{module}`" for line, module in _test_tree_imports(tree=tree, layout=layout)]
    for line, text in layout.string_constants(tree=tree):
        named = [support for support in TEST_SUPPORT_NAMES if support in text]
        problems += [f"{name}:{line}: names {named} in a string"] if named else []
    return problems


def _test_tree_problems(*, path: Path, layout: ModuleType) -> list[str]:
    """UB-1 for one shipped module."""
    return _tree_problems(tree=_parsed(path=path), name=_relative(path=path), layout=layout)


def _connect_to_loopback() -> None:
    with socket.socket() as probe:
        probe.connect(LOOPBACK)


def _unrefused(*, probes: dict[str, Callable[[], Any]]) -> list[str]:
    """The labels of ``probes`` that ran without the guard's refusal, each with what happened instead."""
    unrefused = []
    for label, probe in probes.items():
        try:
            probe()
        except pytest.fail.Exception:
            continue
        except OSError as error:
            unrefused.append(f"{label}: {type(error).__name__}")
            continue
        unrefused.append(f"{label}: ran")
    return unrefused


def _guarded_callables() -> list[Any]:
    """The callables ``offline_guard()`` replaces, as they are now."""
    replaced = [getattr(socket.socket, name) for name in CONNECTS]
    replaced += [getattr(target, name) for target, name in OPEN_TARGETS]
    replaced += [pathlib.Path.open, subprocess.Popen.__init__]
    return replaced + [getattr(os, name) for name in _os_process_starts()]


def _open_probes(*, path: Path) -> dict[str, Callable[[], Any]]:
    """An open of ``path`` through each of the four open targets, labelled with the target and the path."""
    return {
        f"builtins.open of {path}": lambda: open(file=path, encoding=SOURCE_ENCODING),
        f"io.open of {path}": lambda: io.open(file=path, encoding=SOURCE_ENCODING),
        f"os.open of {path}": lambda: os.open(path=path, flags=os.O_RDONLY),
        f"{PATH_OPENER} of {path}": lambda: path.open(encoding=SOURCE_ENCODING),
    }


def test_the_offline_guard_refuses_a_connection_claude_and_a_credential_read(tmp_path: Path) -> None:
    """UB-3: inside ``offline_guard()`` a connection, a start of a program named ``claude``, and each of the four opens
    of a path under this checkout's, its parent directory's and ``tmp_path``'s ``credentials/`` fail with the guard's
    refusal, while ``<tmp_path>/credentialsfile.txt`` and another program still work; on exit every replaced callable
    is the original again. No probed path under a ``credentials/`` directory exists, so an unguarded open reads
    nothing."""
    probes = [directory / CREDENTIALS_SEGMENT / GUARD_PROBE_NAME for directory in (ROOT, ROOT.parent, tmp_path)]
    existing = [str(probe) for probe in probes if probe.exists()]
    assert not existing, f"the guard's probes must name no file, but these exist: {existing}"
    program = tmp_path / CLAUDE_PROGRAM
    note = tmp_path / GUARD_NOTE_NAME
    originals = _guarded_callables()
    with offline_guard():
        refused: dict[str, Callable[[], Any]] = {
            "socket.socket.connect": _connect_to_loopback,
            f"subprocess.Popen of {program.name}": lambda: subprocess.Popen(args=[str(program)]),
        }
        for probe in probes:
            refused.update(_open_probes(path=probe))
        unrefused = _unrefused(probes=refused)
        note.write_text(data=GUARD_NOTE, encoding=SOURCE_ENCODING)
        read_back = note.read_text(encoding=SOURCE_ENCODING)
        completed = subprocess.run(args=[sys.executable, "-c", ""], check=False)
    assert not unrefused, f"offline_guard() let these through: {unrefused}"
    assert read_back == GUARD_NOTE, f"offline_guard() changed a read of {note}: {read_back!r}"
    assert completed.returncode == 0, f"offline_guard() broke a process that is not claude: {completed}"
    restored = [before is after for before, after in zip(originals, _guarded_callables())]
    assert all(restored), f"offline_guard() left replaced callables behind: {restored}"


def test_the_conftest_imports_with_no_network_credential_or_process(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.3, UB-3: the conftest, with what it loads first taken off ``sys.modules``, loads by path with no connection,
    no credential open and no process start, and loads ``installed_clone.py`` under ``fleet_installed_clone``."""
    loaded = _load_conftest_offline(patch=monkeypatch)
    clone = loaded.installed_clone
    assert clone is not None and _is_loaded_from(module=clone, path=INSTALLED_CLONE_PATH), (
        f"{CONFTEST_NAME} did not load {INSTALLED_CLONE_NAME} under `{INSTALLED_CLONE_MODULE}` as it was imported: "
        f"{clone!r}"
    )


def test_nothing_keeps_a_contract_test_from_running(offline: None) -> None:
    """AC-1.3: no module of ``test/client_contract/`` or ``test/fleet_support/`` skips, xfails or ends a test or the
    run, defines a pytest hook, or names ``collect_ignore``; the scanned modules include both trees' first files."""
    modules = _contract_modules()
    missing = [_relative(path=path) for path in (CONFTEST_PATH, INSTALLED_CLONE_PATH) if path not in modules]
    assert not missing, f"the scanned trees lack {missing}; they hold {[_relative(path=path) for path in modules]}"
    layout = _layout()
    problems = []
    for path in modules:
        tree = _parsed(path=path)
        name = _relative(path=path)
        outcomes = layout.skipping_outcomes(tree=tree)
        problems += [f"{name}:{line}: skips, xfails or ends a test or the run" for line in outcomes]
        hooks = layout.collection_hooks(tree=tree)
        problems += [f"{name}:{line}: defines a pytest hook or names `collect_ignore`" for line in hooks]
    assert not problems, "something keeps a client-contract test from running:\n" + "\n".join(problems)


def test_the_conftest_fixture_gives_each_scenario_its_own_clone(monkeypatch: pytest.MonkeyPatch, offline: None) -> None:
    """AC-2.1: the conftest's ``installed_clone`` is a ``pytest.fixture`` with no ``scope``; it calls
    ``refuse_distributed_run`` before its one ``with`` block, whose item calls ``installed_clone`` on the module the
    conftest loaded under ``fleet_installed_clone``, whatever name binds it, and it yields once inside that block."""
    loaded = _load_conftest_offline(patch=monkeypatch)
    bindings = _clone_bindings(loaded=loaded)
    assert bindings, f"no module-level name of {CONFTEST_NAME} is bound to its `{INSTALLED_CLONE_MODULE}` module"
    layout = _layout()
    tree = _parsed(path=CONFTEST_PATH)
    fixtures = [node for node in tree.body if isinstance(node, layout.FUNCTION_NODES) and node.name == FIXTURE_NAME]
    assert len(fixtures) == 1, f"{CONFTEST_NAME} defines `{FIXTURE_NAME}` at module level {len(fixtures)} times"
    problems = _fixture_problems(function=fixtures[0], tree=tree, bindings=bindings, layout=layout)
    assert not problems, f"{CONFTEST_NAME} `{FIXTURE_NAME}`:\n" + "\n".join(problems)


def test_the_installed_clone_enters_provision_once(offline: None) -> None:
    """AC-2.1: ``installed_clone.py`` calls ``provision`` exactly once, as the item of a ``with`` statement."""
    assert INSTALLED_CLONE_PATH.is_file(), f"{INSTALLED_CLONE_DESCRIPTION} {INSTALLED_CLONE_NAME} does not exist"
    layout = _layout()
    nodes = list(ast.walk(node=_parsed(path=INSTALLED_CLONE_PATH)))
    provisions = layout.calls_named(nodes=nodes, name=layout.PROVISION)
    assert layout.the_provision_block(nodes=nodes) is not None, (
        f"{INSTALLED_CLONE_NAME} calls `{layout.PROVISION}` {len(provisions)} times, not once as the item of a `with`"
    )


def test_shipped_code_imports_nothing_from_the_test_tree(offline: None) -> None:
    """UB-1: no module of ``src/hooks/`` or ``src/payload/`` imports a module of the ``test`` package, or imports, or
    names in a string other than a docstring, ``fleet_support``, ``client_contract`` or ``forge_ephemeral``. The scan
    first finds each kind of reach in a synthetic module."""
    layout = _layout()
    sample = _tree_problems(tree=ast.parse(source=UB1_SAMPLE), name=UB1_SAMPLE_NAME, layout=layout)
    lines = sorted(int(problem.split(sep=PROBLEM_SEPARATOR)[PROBLEM_LINE_FIELD]) for problem in sample)
    assert lines == UB1_SAMPLE_LINES, f"the UB-1 scan finds {sample} in its sample, not lines {UB1_SAMPLE_LINES}"
    modules = _shipped_modules()
    assert modules, "src/hooks/ and src/payload/ hold no .py file to scan"
    problems = [problem for path in modules for problem in _test_tree_problems(path=path, layout=layout)]
    assert not problems, "shipped code reaches the test tree (UB-1):\n" + "\n".join(problems)


def _helper(*, name: str, patch: pytest.MonkeyPatch) -> ModuleType:
    """The helper ``name`` of ``HELPERS``, loaded by path (``_load_by_path``) under its module name after each helper
    before it in ``HELPERS``, so a by-name import of an earlier helper resolves from ``sys.modules`` (design
    "Collection"). Through ``patch`` (undone after the test) the repository root is first on ``sys.path``, so
    ``settings_writer.py`` imports ``cdk.accounts`` by absolute name. A missing helper fails the test on
    ``_load_by_path``'s assertion."""
    patch.syspath_prepend(path=str(ROOT))
    names = HELPERS[: HELPERS.index(name) + 1]
    loaded = [
        _load_by_path(path=SUITE_DIRECTORY / f"{helper}{PYTHON_SUFFIX}", name=helper, description=HELPER_DESCRIPTION)
        for helper in names
    ]
    return loaded[-1]


def _plan(*, builder: ModuleType, resume: bool, include_hook_events: bool) -> Any:
    """A synthetic ``SessionPlan`` of ``builder``, every field named."""
    return builder.SessionPlan(
        name=PLAN_NAME,
        prompt=PLAN_PROMPT,
        max_turns=PLAN_MAX_TURNS,
        resume=resume,
        include_hook_events=include_hook_events,
    )


def _flag_value_problems(*, argv: list[str], flag: str, value: str) -> list[str]:
    """``flag`` occurs once in ``argv`` and the next element is ``value``."""
    count = argv.count(flag)
    if count != 1:
        return [f"`{flag}` occurs {count} times, not once"]
    position = argv.index(flag)
    following = argv[position + 1] if position + 1 < len(argv) else None
    return [] if following == value else [f"`{flag}` is followed by {following!r}, not {value!r}"]


def _argument_problems(*, argv: Any, plan: Any, session_id: str, settings_file: Path) -> list[str]:
    """AC-3.1 for one argument list (design Correctness Properties AC-3.1, "Sessions"): a list of strings that starts
    ``[claude, -p]``; ``-p`` followed by the plan's prompt, and ``--output-format stream-json``, ``--settings
    <settings_file>`` and ``--max-turns <max_turns>``, each once; ``--verbose`` once; ``--resume <session_id>`` when the
    plan resumes, otherwise ``--session-id <session_id>``, and never the other; ``--include-hook-events`` once exactly
    when the plan asks for hook events; none of ``FORBIDDEN_FLAGS``, and no flag outside ``LEG_FLAGS``."""
    if not isinstance(argv, list) or not all(isinstance(part, str) for part in argv):
        return [f"`arguments` returned {argv!r}, not a list of strings"]
    problems = []
    start = [CLAUDE_PROGRAM, PRINT_FLAG]
    if argv[: len(start)] != start:
        problems.append(f"it starts {argv[: len(start)]!r}, not {start!r}")
    session_flag, other_flag = (RESUME_FLAG, SESSION_ID_FLAG) if plan.resume else (SESSION_ID_FLAG, RESUME_FLAG)
    pairs = (
        (PRINT_FLAG, plan.prompt),
        (OUTPUT_FORMAT_FLAG, STREAM_JSON),
        (SETTINGS_FLAG, str(settings_file)),
        (MAX_TURNS_FLAG, str(plan.max_turns)),
        (session_flag, session_id),
    )
    for flag, value in pairs:
        problems += _flag_value_problems(argv=argv, flag=flag, value=value)
    counts = {VERBOSE_FLAG: 1, other_flag: 0, HOOK_EVENTS_FLAG: 1 if plan.include_hook_events else 0}
    for flag, expected in counts.items():
        found = argv.count(flag)
        problems += [f"`{flag}` occurs {found} times, not {expected}"] if found != expected else []
    forbidden = [flag for flag in FORBIDDEN_FLAGS if flag in argv]
    problems += [f"it passes {forbidden}, which no leg passes"] if forbidden else []
    flags = [part for part in argv if part.startswith(FLAG_MARK)]
    unknown = [flag for flag in flags if flag not in LEG_FLAGS and flag not in FORBIDDEN_FLAGS]
    return problems + ([f"it passes {unknown}, flags outside a leg's {sorted(LEG_FLAGS)}"] if unknown else [])


@pytest.mark.parametrize(
    argnames=("resume", "include_hook_events"),
    argvalues=[(False, False), (False, True), (True, False), (True, True)],
    ids=["session-id", "session-id-with-hook-events", "resume", "resume-with-hook-events"],
)
def test_the_argument_list_starts_every_session_as_a_keeper_leg(
    resume: bool, include_hook_events: bool, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-3.1: ``arguments`` of a ``SessionPlan`` with this ``resume`` and ``include_hook_events`` starts
    ``[claude, -p]``, holds the leg's flag pairs, ``--resume S`` when the plan resumes and ``--session-id S`` otherwise
    (``S`` the given id), ``--include-hook-events`` only when the plan asks for hook events, and none of ``--bare``,
    ``--permission-mode`` or ``--dangerously-skip-permissions`` (``_argument_problems``)."""
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    plan = _plan(builder=builder, resume=resume, include_hook_events=include_hook_events)
    argv = builder.arguments(plan=plan, session_id=SESSION_ID, settings_file=SETTINGS_FILE)
    problems = _argument_problems(argv=argv, plan=plan, session_id=SESSION_ID, settings_file=SETTINGS_FILE)
    assert not problems, f"`arguments` returned {argv!r}:\n" + "\n".join(problems)


def _dev_region() -> str:
    """``accounts.dev.region`` of ``config/aws_accounts.json``, read here with ``json``, never through ``cdk``."""
    document = json.loads(s=ACCOUNTS_PATH.read_text(encoding=SOURCE_ENCODING))
    accounts = document.get(ACCOUNTS_KEY) if isinstance(document, dict) else None
    entry = accounts.get(DEV_ENTRY) if isinstance(accounts, dict) else None
    region = entry.get(REGION_KEY) if isinstance(entry, dict) else None
    assert isinstance(region, str) and region, (
        f"{ACCOUNTS_NAME} holds no `{ACCOUNTS_KEY}.{DEV_ENTRY}.{REGION_KEY}` string: {document!r}"
    )
    return region


@pytest.mark.parametrize(
    argnames="env_extra", argvalues=[None, {MARKER_NAME: MARKER_VALUE}], ids=["no-extra", "one-extra-pair"]
)
def test_the_settings_env_holds_the_bedrock_pairs_and_the_dev_region(
    env_extra: Optional[dict[str, str]], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-3.3: the ``env`` that ``write_settings`` writes holds exactly ``CLAUDE_CODE_USE_BEDROCK=1``, ``AWS_REGION``
    equal to ``config/aws_accounts.json`` ``accounts.dev.region`` (read here), ``DISABLE_AUTOUPDATER=1``,
    ``DISABLE_UPDATES=1`` and the two pinned model names, plus the ``env_extra`` pairs when they are given."""
    writer = _helper(name=SETTINGS_WRITER, patch=monkeypatch)
    expected = {**BEDROCK_PAIRS, REGION_NAME: _dev_region(), **(env_extra or {})}
    settings = tmp_path / SETTINGS_NAME
    writer.write_settings(path=settings, env_extra=env_extra)
    assert settings.is_file(), f"`write_settings` wrote no file at {settings}"
    document = json.loads(s=settings.read_text(encoding=SOURCE_ENCODING))
    env = document.get(ENV_KEY) if isinstance(document, dict) else None
    assert env == expected, f"the settings file's `{ENV_KEY}` is {env!r}, not {expected!r}"


def _expected_recipe(*, environ: Mapping[str, str]) -> dict[str, str]:
    """The AC-7.4 recipe for ``environ`` but for the two file variables (design "Scenario:
    `contract_broken_credentials.py`"): each ``AWS_CONTAINER_`` name of ``environ`` and the four documented container
    names empty, ``AWS_EC2_METADATA_DISABLED=true``, the static credential and profile names empty and
    ``CLAUDE_CODE_MAX_RETRIES=1``; no other name of ``environ``."""
    container = {*(name for name in environ if name.startswith(CONTAINER_PREFIX)), *DOCUMENTED_CONTAINER_NAMES}
    expected = {name: EMPTY for name in sorted(container)}
    expected.update({name: EMPTY for name in STATIC_SOURCE_NAMES})
    expected[METADATA_DISABLED_NAME] = METADATA_DISABLED
    expected[MAX_RETRIES_NAME] = MAX_RETRIES
    return expected


def _empty_file_problems(*, name: str, value: Any, directory: Path) -> list[str]:
    """``value``, the recipe's ``name``, is the path of an empty file directly in ``directory``."""
    if not isinstance(value, str) or not value:
        return [f"`{name}` is {value!r}, not a path"]
    path = Path(value)
    if path.parent.resolve() != directory.resolve():
        return [f"`{name}` names {value}, which is not a file in {directory}"]
    if not path.is_file():
        return [f"`{name}` names {value}, which is not a file"]
    size = path.stat().st_size
    return [] if size == 0 else [f"`{name}` names {value}, which holds {size} bytes, not none"]


def test_the_broken_credentials_recipe_empties_every_aws_credential_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-7.4 (the recipe): ``broken_credentials_env`` of a synthetic environment and ``tmp_path`` holds every
    ``AWS_CONTAINER_`` name of the environment and the four documented ones, empty; ``AWS_EC2_METADATA_DISABLED`` is
    ``true``; ``AWS_CONFIG_FILE`` and ``AWS_SHARED_CREDENTIALS_FILE`` name two empty files it created in ``tmp_path``;
    the rest is design "Scenario: `contract_broken_credentials.py`"'s list, and the environment it was given is
    unchanged."""
    writer = _helper(name=SETTINGS_WRITER, patch=monkeypatch)
    environ = dict(SYNTHETIC_ENVIRON)
    recipe = writer.broken_credentials_env(environ=environ, scenario_dir=tmp_path)
    assert environ == SYNTHETIC_ENVIRON, f"`broken_credentials_env` changed the environment it was given: {environ!r}"
    assert isinstance(recipe, Mapping), f"`broken_credentials_env` returned {recipe!r}, not a mapping"
    values = {name: value for name, value in recipe.items() if name not in AWS_FILE_NAMES}
    expected = _expected_recipe(environ=SYNTHETIC_ENVIRON)
    assert values == expected, f"the recipe holds {values!r} beside the two files, not {expected!r}"
    files = [recipe.get(name) for name in AWS_FILE_NAMES]
    problems = [
        problem
        for name, value in zip(AWS_FILE_NAMES, files)
        for problem in _empty_file_problems(name=name, value=value, directory=tmp_path)
    ]
    assert not problems, "the recipe's AWS files:\n" + "\n".join(problems)
    assert len(set(files)) == len(AWS_FILE_NAMES), f"{AWS_FILE_NAMES} name one file, not two: {files!r}"


def _init_event() -> dict[str, Any]:
    """A synthetic ``system/init`` event."""
    return {
        TYPE_KEY: SYSTEM_TYPE,
        SUBTYPE_KEY: INIT_SUBTYPE,
        SESSION_ID_KEY: SESSION_ID,
        VERSION_KEY: CLIENT_VERSION,
        MODEL_KEY: MODEL,
    }


def _assistant_event() -> dict[str, Any]:
    """A synthetic ``assistant`` event."""
    return {TYPE_KEY: ASSISTANT_TYPE, MESSAGE_KEY: {MESSAGE_ID_KEY: MESSAGE_ID}, SESSION_ID_KEY: SESSION_ID}


def _result(*, is_error: bool, subtype: str) -> dict[str, Any]:
    """A synthetic ``result`` event of this ``is_error`` and ``subtype``."""
    return {
        TYPE_KEY: RESULT_TYPE,
        SUBTYPE_KEY: subtype,
        IS_ERROR_KEY: is_error,
        TERMINAL_REASON_KEY: TERMINAL_REASON,
        SESSION_ID_KEY: SESSION_ID,
    }


def _run(*, builder: ModuleType, events: Sequence[dict[str, Any]], exit_code: int) -> Any:
    """A synthetic ``SessionRun`` of ``builder``: a fresh copy of ``events``, ``exit_code`` and ``STDERR_TEXT``."""
    plan = _plan(builder=builder, resume=False, include_hook_events=False)
    copied = [dict(event) for event in events]
    return builder.SessionRun(plan=plan, events=copied, exit_code=exit_code, stderr_text=STDERR_TEXT)


#: Runs ``require`` refuses with ``ACCEPT_SUCCESS``, each with the texts its refusal names beside the plan's name.
REFUSED_RUNS = [
    pytest.param(
        [_init_event(), _result(is_error=True, subtype=SUCCESS)],
        0,
        (SUCCESS, STDERR_TEXT),
        id="is-error-with-exit-0",
    ),
    pytest.param([_init_event(), _assistant_event()], 0, (), id="no-result-event-with-exit-0"),
    pytest.param(
        [_init_event(), _result(is_error=False, subtype=SUCCESS), _result(is_error=True, subtype=DURING_EXECUTION)],
        0,
        (DURING_EXECUTION, STDERR_TEXT),
        id="the-last-of-two-results-is-an-error",
    ),
]
#: Runs ``require`` accepts with the given pairs, whatever their exit code.
ACCEPTED_RUNS = [
    pytest.param(
        [_init_event(), _result(is_error=False, subtype=SUCCESS)],
        ERROR_EXIT,
        ACCEPT_SUCCESS,
        id="success-with-a-non-zero-exit",
    ),
    pytest.param(
        [_init_event(), _result(is_error=True, subtype=DURING_EXECUTION), _result(is_error=False, subtype=SUCCESS)],
        ERROR_EXIT,
        ACCEPT_SUCCESS,
        id="the-last-of-two-results-succeeds",
    ),
    pytest.param(
        [_init_event(), _result(is_error=True, subtype=MAX_TURNS_SUBTYPE)],
        ERROR_EXIT,
        ACCEPT_SUCCESS_OR_MAX_TURNS,
        id="an-accepted-error-pair",
    ),
]


@pytest.mark.parametrize(argnames=("events", "exit_code", "named"), argvalues=REFUSED_RUNS)
def test_require_refuses_a_session_whose_last_result_it_does_not_accept(
    events: list[dict[str, Any]],
    exit_code: int,
    named: Sequence[str],
    monkeypatch: pytest.MonkeyPatch,
    offline: None,
) -> None:
    """AC-3.4: ``require`` accepting only ``(False, "success")`` raises ``ContractSessionError`` naming the plan for a
    run whose last ``result`` event has ``is_error`` true, or that has no ``result`` event, though it exited 0; a
    refusal of a result also names its ``subtype`` and the stderr text."""
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    run = _run(builder=builder, events=events, exit_code=exit_code)
    with pytest.raises(expected_exception=builder.ContractSessionError) as refused:
        builder.require(run=run, accept=ACCEPT_SUCCESS)
    message = str(refused.value)
    missing = [text for text in (PLAN_NAME, *named) if text not in message]
    assert not missing, f"`require`'s refusal does not name {missing}: {message!r}"


@pytest.mark.parametrize(argnames=("events", "exit_code", "accept"), argvalues=ACCEPTED_RUNS)
def test_require_accepts_a_session_by_its_last_result_whatever_its_exit_code(
    events: list[dict[str, Any]],
    exit_code: int,
    accept: Sequence[tuple[bool, str]],
    monkeypatch: pytest.MonkeyPatch,
    offline: None,
) -> None:
    """AC-3.4: ``require`` raises nothing for a run whose last ``result`` event matches an accepted (``is_error``,
    ``subtype``) pair, though the run exited non-zero and an earlier ``result`` did not match."""
    builder = _helper(name=SESSION_BUILDER, patch=monkeypatch)
    run = _run(builder=builder, events=events, exit_code=exit_code)
    try:
        builder.require(run=run, accept=accept)
    except builder.ContractSessionError as error:
        pytest.fail(reason=f"`require` refused a run whose last result it accepts ({accept!r}): {error}")


def _verdict(*, verdicts: ModuleType, pair: tuple[str, str], proven: bool, observed: Mapping[str, Any]) -> Any:
    """A ``Verdict`` of ``verdicts`` for the (assumption, signal) ``pair``, every field named."""
    assumption, signal = pair
    return verdicts.Verdict(assumption=assumption, signal=signal, proven=proven, observed=dict(observed))


@pytest.mark.parametrize(
    argnames=("proven", "word"), argvalues=[(True, PROVEN), (False, REFUTED)], ids=[PROVEN, REFUTED]
)
def test_a_verdict_is_logged_as_one_prefixed_json_info_record(
    proven: bool, word: str, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-4.1: ``log_verdict`` emits one INFO record, ``CONTRACT-VERDICT `` followed by one line of sorted-key JSON
    holding exactly ``assumption``, ``signal``, ``verdict`` (``proven`` or ``refuted``), ``observed`` and
    ``claude_code_version``, the version taken from the given ``init``."""
    verdicts = _helper(name=VERDICT_LOG, patch=monkeypatch)
    pair = (LOGGED_ASSUMPTION, LOGGED_SIGNAL)
    verdict = _verdict(verdicts=verdicts, pair=pair, proven=proven, observed=LOGGED_OBSERVED)
    caplog.set_level(level=logging.INFO)
    caplog.clear()
    verdicts.log_verdict(verdict=verdict, init=_init_event())
    records = list(caplog.records)
    assert len(records) == 1, f"`log_verdict` emitted {len(records)} records, not one: {records!r}"
    record = records[0]
    message = record.getMessage()
    assert record.levelno == logging.INFO, f"`log_verdict` logged at {record.levelname}, not INFO: {message!r}"
    assert message.startswith(VERDICT_PREFIX), f"the verdict line does not start {VERDICT_PREFIX!r}: {message!r}"
    assert LINE_BREAK not in message, f"the verdict line spans more than one line: {message!r}"
    payload = json.loads(s=message[len(VERDICT_PREFIX) :])
    expected = {
        ASSUMPTION_KEY: LOGGED_ASSUMPTION,
        SIGNAL_KEY: LOGGED_SIGNAL,
        VERDICT_KEY: word,
        OBSERVED_KEY: LOGGED_OBSERVED,
        VERSION_KEY: CLIENT_VERSION,
    }
    assert payload == expected, f"the verdict line holds {payload!r}, not {expected!r}"
    assert list(payload) == sorted(payload), f"the verdict line's keys are not sorted: {list(payload)}"


def test_a_verdict_that_matches_what_the_plan_relies_on_gives_no_problem(
    monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-4.2: with ``relied_on`` = {p1: ``proven``, p2: ``refuted``}, a ``proven`` verdict for p1 and a ``refuted``
    one for p2 each give no problem."""
    verdicts = _helper(name=VERDICT_LOG, patch=monkeypatch)
    agreeing = {RELIED_ON_FIRST: True, RELIED_ON_SECOND: False}
    given: dict[tuple[str, str], Any] = {}
    for pair, proven in agreeing.items():
        verdict = _verdict(verdicts=verdicts, pair=pair, proven=proven, observed=JUDGED_OBSERVED)
        problem = verdicts.expectation_problem(verdict=verdict, relied_on=RELIED_ON_SAMPLE)
        if problem:
            given[pair] = problem
    assert not given, f"`expectation_problem` gave problems for verdicts that match {RELIED_ON_SAMPLE!r}: {given!r}"


@pytest.mark.parametrize(
    argnames=("pair", "proven"),
    argvalues=[(RELIED_ON_FIRST, False), (RELIED_ON_SECOND, True)],
    ids=["refuted-where-proven-is-relied-on", "proven-where-refuted-is-relied-on"],
)
def test_a_verdict_that_differs_from_what_the_plan_relies_on_gives_one_problem_naming_its_pair(
    pair: tuple[str, str], proven: bool, monkeypatch: pytest.MonkeyPatch, offline: None
) -> None:
    """AC-4.2: with ``relied_on`` = {p1: ``proven``, p2: ``refuted``}, a ``refuted`` verdict for p1 and a ``proven``
    one for p2 each give one problem, a string naming the verdict's assumption and signal."""
    verdicts = _helper(name=VERDICT_LOG, patch=monkeypatch)
    verdict = _verdict(verdicts=verdicts, pair=pair, proven=proven, observed=JUDGED_OBSERVED)
    problem = verdicts.expectation_problem(verdict=verdict, relied_on=RELIED_ON_SAMPLE)
    assert isinstance(problem, str) and problem, (
        f"`expectation_problem` gave {problem!r}, not one problem, for {pair} judged {proven} against "
        f"{RELIED_ON_SAMPLE!r}"
    )
    unnamed = [part for part in pair if part not in problem]
    assert not unnamed, f"the problem does not name {unnamed}: {problem!r}"
