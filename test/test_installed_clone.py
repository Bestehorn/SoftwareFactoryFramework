"""The installed clone of the client-contract suite, offline (issue #99, design "The installed clone"; AC-2.2 to AC-2.4,
UB-3).

The subject, ``test/fleet_support/installed_clone.py``, is loaded by path inside each test body under the module name
``fleet_installed_clone``, after an assertion that the file exists, so while it is not written each test fails on that
assertion and the collection never does. Every subject runs inside ``offline_guard()`` of
``test/test_client_contract_layout.py``, loaded by path in the body under ``client_contract_layout`` (UB-3: no
connection, no ``claude`` process, no open under ``credentials/``). A ``sys.modules`` entry is reused only while its
``__file__`` resolves to the same file, as ``test/forge/conftest.py`` ``_load_ephemeral`` does.

- AC-2.2 and AC-2.4: ``install_framework`` into ``tmp_path``, over a seeded ``.claude/settings.json`` holding one key
  besides ``hooks``. The expected ``.claude/hooks/`` file set is derived here from ``git ls-files -z -- src/hooks/`` and
  the ``.claude/hooks/`` row of ``layout.json``, never from the subject's ``hook_files``; the installed files outside
  ``__pycache__/`` must equal it byte for byte. ``settings.json["hooks"]`` must equal the ``hooks`` a fresh run of the
  clone's ``hooks.py registration`` prints, and the seeded key must be unchanged. Every process the subject starts,
  recorded through ``subprocess.Popen.__init__`` inside the guard, runs ``git ls-files`` or the clone's ``hooks.py
  registration``: no wrapper and no forge call.
- AC-2.3: ``installed_clone`` with ``forge_ephemeral.provision`` replaced by a stub context manager that records its
  exit: a body that raises reaches the stub's exit with that exception.

Run: ``python scripts/run_tests.py test/test_installed_clone.py`` (needs git on PATH).
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType, TracebackType
from typing import Any, Callable, ContextManager, Dict, FrozenSet, List, Optional, Sequence, Type

import pytest

ROOT = Path(__file__).resolve().parents[1]

# --- The modules loaded by path (design "Collection") ---------------------------------------------------------------
SUBJECT_PATH = ROOT / "test" / "fleet_support" / "installed_clone.py"
SUBJECT_MODULE = "fleet_installed_clone"
SUBJECT_DESCRIPTION = "the installed-clone helper"
GUARD_PATH = ROOT / "test" / "test_client_contract_layout.py"
GUARD_MODULE = "client_contract_layout"
GUARD_DESCRIPTION = "the client-contract layout test, which holds the UB-3 guard,"
GUARD_NAME = "offline_guard"
EPHEMERAL_PATH = ROOT / "test" / "forge" / "ephemeral.py"
EPHEMERAL_MODULE = "forge_ephemeral"
ATTRIBUTE_FILE = "__file__"
NAME_INSTALL_FRAMEWORK = "install_framework"
NAME_INSTALLED_CLONE = "installed_clone"
NAME_PROVISION = "provision"

# --- The layout row and the tracked files (AC-2.2) ------------------------------------------------------------------
LAYOUT_FILE = ROOT / "src" / "payload" / "scripts" / "framework_installer" / "layout.json"
FIELD_ROWS = "rows"
FIELD_SOURCE = "source"
FIELD_TARGET = "target"
FIELD_EXCLUDE = "exclude"
HOOKS_SOURCE = "src/hooks/"
HOOKS_TARGET = ".claude/hooks/"
SOURCE_DIRECTORY = ROOT / "src" / "hooks"
HOOKS_DIRECTORY = Path(".claude") / "hooks"
SETTINGS_FILE = Path(".claude") / "settings.json"
CACHE_DIRECTORY = "__pycache__"
#: The derived set must hold these and lack `EXCLUDED_HOOK_FILE`, or the derivation itself is wrong (AC-2.2).
REQUIRED_HOOK_FILES = ("hooks.py", "tests/conftest.py")
EXCLUDED_HOOK_FILE = "ruff.toml"

# --- The processes (AC-2.4) -----------------------------------------------------------------------------------------
GIT = "git"
LS_FILES = "ls-files"
GIT_LS_FILES_ARGUMENTS = (LS_FILES, "-z", "--", HOOKS_SOURCE)
HOOKS_SCRIPT = "hooks.py"
REGISTRATION = "registration"
ISOLATED_OPTION = "-I"
POPEN_ARGS = "args"
POPEN_INIT = "__init__"
NUL = "\0"
TEXT_ENCODING = "utf-8"
EXIT_OK = 0
PROCESS_TIMEOUT_SECONDS = 120

# --- The settings file (AC-2.2) -------------------------------------------------------------------------------------
KEY_HOOKS = "hooks"
KEY_PERMISSIONS = "permissions"
KEY_ALLOW = "allow"
#: The one key besides `hooks` the seeded `settings.json` holds; `install_framework` must keep it unchanged.
SEEDED_PERMISSIONS: Dict[str, Any] = {KEY_ALLOW: ["Bash(git status)"]}
JSON_INDENT = 2

# --- The stub provision (AC-2.3) ------------------------------------------------------------------------------------
WORKSPACE_DIRECTORY = "workspace"
STUB_RUN_ID = "20261229000000-installed-clone-stub"
STUB_NAME = "sff-test-installed-clone-stub"
STUB_BRANCH = "main"
SHA_LENGTH = 40
STUB_SHA = "0" * SHA_LENGTH
BODY_MESSAGE = "the scenario body raised inside installed_clone(...)"


class InstalledCloneTestError(Exception):
    """The base of this module's own exceptions; ``details`` carries structured context, if any."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = details


class ScenarioBodyError(InstalledCloneTestError):
    """The failure the AC-2.3 body raises inside ``installed_clone(...)``."""


# --- Loading by path ------------------------------------------------------------------------------------------------


def _relative(*, path: Path) -> str:
    """``path`` relative to the repository root, with forward slashes."""
    return path.relative_to(ROOT).as_posix()


def _require_file(*, path: Path, description: str) -> None:
    """An assertion that ``path`` is a file, so a missing one fails the test on it."""
    assert path.is_file(), f"{description} {_relative(path=path)} does not exist"


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, after an assertion that it exists, loaded by path as the module ``name`` and reused while
    ``sys.modules`` holds an entry whose ``__file__`` resolves to it; it is registered there before it runs, so its
    dataclasses resolve their module, and taken off again when it raises."""
    _require_file(path=path, description=description)
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(getattr(loaded, ATTRIBUTE_FILE, None))).resolve() == path:
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {_relative(path=path)}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _named(*, module: ModuleType, name: str, path: Path) -> Callable[..., Any]:
    """The callable ``name`` of ``module``, loaded from ``path``; a missing one fails the test on an assertion."""
    value = getattr(module, name, None)
    assert callable(value), f"{_relative(path=path)} defines no {name}"
    return value


def _offline_guard() -> ContextManager[Any]:
    """A fresh ``offline_guard()`` of ``test/test_client_contract_layout.py`` (UB-3), loaded by path."""
    module = _load_by_path(path=GUARD_PATH, name=GUARD_MODULE, description=GUARD_DESCRIPTION)
    guard = _named(module=module, name=GUARD_NAME, path=GUARD_PATH)
    return guard()


def _subject() -> ModuleType:
    """``test/fleet_support/installed_clone.py``, loaded by path under ``fleet_installed_clone``."""
    return _load_by_path(path=SUBJECT_PATH, name=SUBJECT_MODULE, description=SUBJECT_DESCRIPTION)


# --- The expected file set, derived without the subject (AC-2.2) ----------------------------------------------------


def _tracked_hook_sources() -> List[str]:
    """The paths ``git ls-files -z -- src/hooks/`` lists in this checkout."""
    completed = subprocess.run(
        args=[GIT, *GIT_LS_FILES_ARGUMENTS],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding=TEXT_ENCODING,
        timeout=PROCESS_TIMEOUT_SECONDS,
        check=False,
    )
    assert completed.returncode == EXIT_OK, f"git ls-files failed in {ROOT}: {completed.stderr}"
    paths = [path for path in completed.stdout.split(sep=NUL) if path]
    assert paths, f"git ls-files lists no file under {HOOKS_SOURCE} in {ROOT}"
    return paths


def _hooks_row() -> Dict[str, Any]:
    """The one row of ``layout.json`` whose ``target`` is ``.claude/hooks/``, read as plain JSON."""
    _require_file(path=LAYOUT_FILE, description="the install layout")
    document = json.loads(s=LAYOUT_FILE.read_text(encoding=TEXT_ENCODING))
    rows = [row for row in document[FIELD_ROWS] if isinstance(row, dict) and row.get(FIELD_TARGET) == HOOKS_TARGET]
    assert len(rows) == 1, f"{_relative(path=LAYOUT_FILE)} holds {len(rows)} rows whose target is {HOOKS_TARGET}"
    row: Dict[str, Any] = rows[0]
    assert row.get(FIELD_SOURCE) == HOOKS_SOURCE, f"the {HOOKS_TARGET} row's source is not {HOOKS_SOURCE}: {row}"
    return row


def _expected_hook_files() -> FrozenSet[str]:
    """The install paths under ``.claude/hooks/``, relative to it, that the row gives the tracked ``src/hooks/`` files:
    each path under the row's ``source`` but its ``exclude`` names. The set must hold ``REQUIRED_HOOK_FILES`` and lack
    ``EXCLUDED_HOOK_FILE``."""
    row = _hooks_row()
    excluded = frozenset(row.get(FIELD_EXCLUDE, []))
    relatives = [path[len(HOOKS_SOURCE) :] for path in _tracked_hook_sources() if path.startswith(HOOKS_SOURCE)]
    expected = frozenset(relative for relative in relatives if relative and relative not in excluded)
    missing = [name for name in REQUIRED_HOOK_FILES if name not in expected]
    assert missing == [], f"the derived {HOOKS_TARGET} set lacks {missing}"
    assert EXCLUDED_HOOK_FILE not in expected, f"the derived {HOOKS_TARGET} set holds {EXCLUDED_HOOK_FILE}"
    return expected


def _installed_hook_files(*, clone: Path) -> FrozenSet[str]:
    """The files under ``<clone>/.claude/hooks/`` outside ``__pycache__/`` directories, relative to it."""
    directory = clone / HOOKS_DIRECTORY
    assert directory.is_dir(), f"install_framework wrote no {HOOKS_DIRECTORY.as_posix()}/ under {clone}"
    return frozenset(
        path.relative_to(directory).as_posix()
        for path in directory.rglob(pattern="*")
        if path.is_file() and CACHE_DIRECTORY not in path.relative_to(directory).parts
    )


# --- The settings file (AC-2.2) -------------------------------------------------------------------------------------


def _seed_settings(*, clone: Path) -> None:
    """``<clone>/.claude/settings.json`` holding ``SEEDED_PERMISSIONS`` under ``permissions``, its one key."""
    settings = clone / SETTINGS_FILE
    settings.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(obj={KEY_PERMISSIONS: SEEDED_PERMISSIONS}, indent=JSON_INDENT)
    settings.write_text(data=content, encoding=TEXT_ENCODING)


def _fresh_registration(*, clone: Path) -> Any:
    """The ``hooks`` value a fresh run of ``<clone>/.claude/hooks/hooks.py registration`` prints."""
    script = clone / HOOKS_DIRECTORY / HOOKS_SCRIPT
    assert script.is_file(), f"the clone holds no {HOOKS_DIRECTORY.as_posix()}/{HOOKS_SCRIPT}"
    completed = subprocess.run(
        args=[sys.executable, ISOLATED_OPTION, str(script), REGISTRATION],
        cwd=clone,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding=TEXT_ENCODING,
        timeout=PROCESS_TIMEOUT_SECONDS,
        check=False,
    )
    assert completed.returncode == EXIT_OK, f"{script} {REGISTRATION} failed: {completed.stderr}"
    printed = json.loads(s=completed.stdout)
    assert isinstance(printed, dict) and KEY_HOOKS in printed, f"{script} {REGISTRATION} printed no {KEY_HOOKS}"
    return printed[KEY_HOOKS]


# --- The process starts (AC-2.4) ------------------------------------------------------------------------------------


def _argv_of(*, arguments: Any) -> List[str]:
    """The argv ``subprocess.Popen`` was given, as strings; a single string or path is one element."""
    if arguments is None:
        return []
    if isinstance(arguments, (str, bytes, os.PathLike)):
        return [os.fsdecode(filename=arguments)]
    return [os.fsdecode(filename=item) if isinstance(item, (bytes, os.PathLike)) else str(item) for item in arguments]


def _recording_init(*, original: Callable[..., None], starts: List[List[str]]) -> Callable[..., None]:
    """``original``, a ``Popen.__init__``, that first notes the argv of the process in ``starts``."""

    def recording_init(self: Any, *positional: Any, **keywords: Any) -> None:
        arguments = positional[0] if positional else keywords.get(POPEN_ARGS)
        starts.append(_argv_of(arguments=arguments))
        original(self, *positional, **keywords)

    return recording_init


def _record_process_starts(*, patch: pytest.MonkeyPatch) -> List[List[str]]:
    """Replaces ``subprocess.Popen.__init__`` through ``patch`` with one that notes each argv, then starts the process
    with the ``__init__`` in force (the guard's, inside the guard); returns the list the argvs are noted in."""
    starts: List[List[str]] = []
    original = subprocess.Popen.__init__
    patch.setattr(target=subprocess.Popen, name=POPEN_INIT, value=_recording_init(original=original, starts=starts))
    return starts


def _runs_git_ls_files(*, argv: Sequence[str]) -> bool:
    """``argv`` starts git and runs ``ls-files``."""
    return bool(argv) and Path(argv[0]).stem.casefold() == GIT and LS_FILES in argv[1:]


def _runs_registration(*, argv: Sequence[str], script: Path) -> bool:
    """``argv`` runs ``script``, the clone's ``hooks.py``, with the one argument ``registration``."""
    for index, item in enumerate(argv):
        if Path(item).name == HOOKS_SCRIPT and Path(item).resolve() == script:
            return list(argv[index + 1 :]) == [REGISTRATION]
    return False


def _install(*, clone: Path) -> List[List[str]]:
    """Seeds ``clone``'s settings file, then, inside the UB-3 guard and with every process start noted, loads the
    subject and runs its ``install_framework`` from this checkout into ``clone``; returns the noted argvs."""
    _seed_settings(clone=clone)
    with _offline_guard(), pytest.MonkeyPatch.context() as patch:
        starts = _record_process_starts(patch=patch)
        install = _named(module=_subject(), name=NAME_INSTALL_FRAMEWORK, path=SUBJECT_PATH)
        install(checkout=ROOT, clone=clone)
    return starts


# --- The stub provision (AC-2.3) ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ProvisionCall:
    """The keyword arguments one call of the stub provision was given."""

    checkout: Path
    workspace: Path
    wrapper: Any
    git: Any


class RecordingProvision:
    """A stand-in for ``forge_ephemeral.provision``: called as it is, it notes the call; entered, it makes
    ``<workspace>/clone`` and yields an ``EphemeralRepository`` of it with no forge call; on exit it notes the
    exception the ``with`` body raised (``None`` when none) and never suppresses it."""

    def __init__(self, *, ephemeral: ModuleType) -> None:
        self.ephemeral = ephemeral
        self.calls: List[ProvisionCall] = []
        self.exits: List[Optional[BaseException]] = []

    def __call__(self, *, checkout: Path, workspace: Path, wrapper: Any, git: Any) -> RecordingProvision:
        self.calls.append(ProvisionCall(checkout=checkout, workspace=workspace, wrapper=wrapper, git=git))
        return self

    def __enter__(self) -> Any:
        call = self.calls[-1]
        clone = Path(call.workspace) / self.ephemeral.CLONE_DIRECTORY
        clone.mkdir(parents=True, exist_ok=True)
        return self.ephemeral.EphemeralRepository(
            run_id=STUB_RUN_ID,
            owner=self.ephemeral.TEST_ORGANIZATION,
            name=STUB_NAME,
            default_branch=STUB_BRANCH,
            seed_sha=STUB_SHA,
            seed_tree_sha=STUB_SHA,
            swept_at=datetime.now(tz=timezone.utc),
            clone=clone,
            wrapper=call.wrapper,
            git=call.git,
        )

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_value: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> bool:
        self.exits.append(exc_value)
        return False


def _loaded_ephemeral() -> ModuleType:
    """The ``forge_ephemeral`` entry of ``sys.modules``, which the subject must have loaded from
    ``test/forge/ephemeral.py``."""
    ephemeral = sys.modules.get(EPHEMERAL_MODULE)
    loaded_from = getattr(ephemeral, ATTRIBUTE_FILE, None)
    assert ephemeral is not None and loaded_from is not None and Path(str(loaded_from)).resolve() == EPHEMERAL_PATH, (
        f"{_relative(path=SUBJECT_PATH)} did not load {_relative(path=EPHEMERAL_PATH)} under {EPHEMERAL_MODULE}"
    )
    return ephemeral


def _replace_provision(
    *, subject: ModuleType, ephemeral: ModuleType, stub: RecordingProvision, patch: pytest.MonkeyPatch
) -> None:
    """Replaces ``provision`` through ``patch`` with ``stub`` on ``ephemeral`` and on every name of ``subject`` that
    binds the original."""
    original = getattr(ephemeral, NAME_PROVISION)
    patch.setattr(target=ephemeral, name=NAME_PROVISION, value=stub)
    for name, value in list(vars(subject).items()):
        if value is original:
            patch.setattr(target=subject, name=name, value=stub)


# --- The tests ------------------------------------------------------------------------------------------------------


def test_install_framework_copies_the_mapped_hook_files_byte_for_byte(tmp_path: Path) -> None:
    """AC-2.2, AC-2.4: the files under the clone's ``.claude/hooks/`` outside ``__pycache__/`` are exactly the set the
    ``.claude/hooks/`` row gives ``git ls-files -z -- src/hooks/``, each byte for byte its source."""
    _require_file(path=SUBJECT_PATH, description=SUBJECT_DESCRIPTION)
    expected = _expected_hook_files()
    _install(clone=tmp_path)
    installed = _installed_hook_files(clone=tmp_path)
    assert installed == expected, (
        f"{HOOKS_TARGET} differs from the layout's mapping: missing {sorted(expected - installed)}, "
        f"extra {sorted(installed - expected)}"
    )
    differing = [
        name
        for name in sorted(expected)
        if (tmp_path / HOOKS_DIRECTORY / name).read_bytes() != (SOURCE_DIRECTORY / name).read_bytes()
    ]
    assert differing == [], f"these installed hook files differ from their {HOOKS_SOURCE} source: {differing}"


def test_install_framework_registers_the_hooks_and_keeps_the_other_settings(tmp_path: Path) -> None:
    """AC-2.2, AC-2.4: ``settings.json["hooks"]`` equals the ``hooks`` a fresh run of the clone's ``hooks.py
    registration`` prints, and the seeded ``permissions`` key is unchanged."""
    _require_file(path=SUBJECT_PATH, description=SUBJECT_DESCRIPTION)
    _install(clone=tmp_path)
    settings = json.loads(s=(tmp_path / SETTINGS_FILE).read_text(encoding=TEXT_ENCODING))
    assert isinstance(settings, dict), f"{SETTINGS_FILE.as_posix()} is not a JSON object after the install"
    expected_hooks = _fresh_registration(clone=tmp_path)
    assert settings.get(KEY_HOOKS) == expected_hooks, (
        f"{SETTINGS_FILE.as_posix()} {KEY_HOOKS} differs from what the clone's {HOOKS_SCRIPT} {REGISTRATION} prints"
    )
    assert settings.get(KEY_PERMISSIONS) == SEEDED_PERMISSIONS, (
        f"{SETTINGS_FILE.as_posix()} {KEY_PERMISSIONS} changed: {settings.get(KEY_PERMISSIONS)!r}"
    )


def test_install_framework_starts_only_git_ls_files_and_the_clone_registration(tmp_path: Path) -> None:
    """AC-2.4, UB-3: under the guard, every process the subject starts runs ``git ls-files`` or the clone's
    ``hooks.py registration``; no wrapper and no forge call."""
    _require_file(path=SUBJECT_PATH, description=SUBJECT_DESCRIPTION)
    starts = _install(clone=tmp_path)
    script = (tmp_path / HOOKS_DIRECTORY / HOOKS_SCRIPT).resolve()
    assert starts, "install_framework started no process, yet it runs git ls-files and hooks.py registration"
    unexpected = [
        argv for argv in starts if not (_runs_git_ls_files(argv=argv) or _runs_registration(argv=argv, script=script))
    ]
    assert unexpected == [], (
        f"install_framework started processes other than git ls-files and the clone's {HOOKS_SCRIPT} "
        f"{REGISTRATION}: {unexpected}"
    )


def test_installed_clone_reaches_the_provision_exit_when_the_body_raises(tmp_path: Path) -> None:
    """AC-2.3, UB-3: with ``provision`` replaced by a stub that records its exit, a body that raises inside
    ``installed_clone(...)`` reaches the stub's exit with that exception, which still propagates."""
    _require_file(path=SUBJECT_PATH, description=SUBJECT_DESCRIPTION)
    workspace = tmp_path / WORKSPACE_DIRECTORY
    workspace.mkdir()
    raised = ScenarioBodyError(message=BODY_MESSAGE)
    with _offline_guard(), pytest.MonkeyPatch.context() as patch:
        subject = _subject()
        installed_clone = _named(module=subject, name=NAME_INSTALLED_CLONE, path=SUBJECT_PATH)
        ephemeral = _loaded_ephemeral()
        stub = RecordingProvision(ephemeral=ephemeral)
        _replace_provision(subject=subject, ephemeral=ephemeral, stub=stub, patch=patch)
        with pytest.raises(expected_exception=ScenarioBodyError) as caught:
            with installed_clone(checkout=ROOT, workspace=workspace):
                raise raised
    assert caught.value is raised, f"installed_clone(...) raised {caught.value!r}, not the body's exception"
    assert len(stub.calls) == 1, f"installed_clone(...) called provision {len(stub.calls)} times, not once"
    call = stub.calls[0]
    assert Path(call.checkout).resolve() == ROOT, f"provision was given the checkout {call.checkout}, not {ROOT}"
    assert Path(call.workspace) == workspace, f"provision was given the workspace {call.workspace}, not {workspace}"
    assert len(stub.exits) == 1, f"the stub provision was exited {len(stub.exits)} times, not once"
    assert stub.exits[0] is raised, f"the stub provision was exited with {stub.exits[0]!r}, not the body's exception"
