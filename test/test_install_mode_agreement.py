"""The hooks' mode, claims and companion-mode readers agree with ``install_mode`` on every record (issue #172, AC-2.2,
UB-4; design C1, C2; issue #191, AC-4.2, UB-5; design C1, C2; issue #186, AC-4.2, AC-5.1; design C1, C2).

One file, ``framework-install-mode.json`` in a clone's git common directory, records the install mode (issue #177). The
scripts read it with ``install_mode._recorded_mode``; design C1 gives the hook runtime a reader of its own,
``hooklib.recorded_install_mode(project_dir)``, which finds the common directory without starting git
(``_git_common_dir_noexec``) and never raises. Issue #191 adds the record's ``claims`` member, the team's claims place:
the scripts read it with ``install_mode.read_claims(clone=...)`` (its design C1), the hooks with
``hooklib.recorded_claims_place(project_dir)`` (its design C2). This module holds each pair to the same answers:

* ``test_the_hook_reader_agrees_with_install_mode`` (AC-2.2), a Hypothesis property over drawn records: JSON objects
  with a drawn ``mode`` (either mode, a near miss, any text, any JSON value, or none) among drawn other members, written
  with a drawn indent, ASCII escaping, line end and encoding; other JSON documents; arbitrary bytes; a record
  ``record_mode`` writes with a drawn span replaced by drawn bytes; byte-order marks before a record; nesting at the
  top, as the mode and beside it, deeper than the recursion limit included; no record; and a directory where the record
  belongs. Where ``_recorded_mode`` returns a mode, the hooklib reader returns it, from the main checkout and from a
  linked worktree; where ``_recorded_mode`` finds no record or raises ``ModeRecordError``, the hooklib reader returns
  None.
* ``test_the_reader_copies_are_equal`` (AC-2.2): hooklib's ``INSTALL_MODE_RECORD_FILENAME``, ``INSTALL_MODE_FIELD``,
  ``INSTALL_MODES`` and ``INSTALL_MODE_NO_COMMIT`` equal ``install_mode``'s ``RECORD_FILENAME``, ``FIELD_MODE``,
  ``MODES`` and ``MODE_NO_COMMIT``, and those equal this module's own copies, which its rows write.
* ``test_the_reader_starts_no_process`` (AC-2.2): with every process start of ``subprocess``, and ``os.system`` and
  ``os.popen``, replaced by a recorder, the reader answers for a main checkout, a linked worktree and a directory with
  no ``.git``, and nothing was started.
* ``test_a_disclosure_member_changes_no_mode`` (UB-4): a record holding ``{"mode": X, "disclosure": D}`` reads X in
  ``install_mode.read_mode``, ``setup_hooks.recorded_mode`` and the git hook's ``recorded_mode``. It passes before the
  change as well: today's readers read ``mode`` alone.
* ``test_the_claims_reader_agrees_with_install_mode`` (#191 AC-4.2), a Hypothesis property over drawn records: JSON
  objects with a drawn ``mode`` and a drawn ``claims`` member (claims places, texts with whitespace, empty parts,
  digits, non-ASCII, JSON null, numbers, lists, or none), each at a drawn position among drawn other members, written
  with a drawn indent, ASCII escaping, line end and encoding; records as ``record_mode`` writes them with a drawn
  ``claims`` member, one with a drawn span replaced, one after byte-order marks; nestings as the ``claims`` member and
  beside it, deeper than the recursion limit included; and every record the first property draws (arbitrary bytes, no
  record, a directory where the record belongs among them). Where ``install_mode.read_claims`` returns a place, the
  hooklib reader returns it, from the main checkout and from a linked worktree; where ``read_claims`` returns None or
  raises ``ModeRecordError``, the hooklib reader returns None.
* ``test_the_reader_copies_are_equal`` (#191 AC-4.2) holds, beside the four above, hooklib's
  ``INSTALL_MODE_CLAIMS_FIELD`` and ``INSTALL_MODE_CLAIMS_RE`` equal to ``install_mode``'s ``FIELD_CLAIMS`` and
  ``CLAIMS_PLACE_RE``, and ``FIELD_CLAIMS`` to this module's own copy.
* ``test_the_claims_reader_starts_no_process`` (#191 AC-4.2): with every process starter replaced by a recorder, the
  claims reader answers the place for a team record from the main checkout and a linked worktree, and None for a
  directory with no ``.git``, for no record, for a record with no ``claims`` member or one that is no claims place, and
  for a record that is not UTF-8; nothing was started.
* ``test_a_claims_member_changes_no_mode`` (#191 UB-5): for records with and without a ``claims`` member (a place, a
  text that is none, JSON null, a number, a list), ``install_mode.read_mode``, ``install_mode.read_disclosure``,
  ``setup_hooks.recorded_mode``, the ``recorded_mode`` of both git hooks (``pre-commit`` and ``pre-push``, one program
  in two files) and ``hooklib.recorded_install_mode`` give the same answers, the record's mode and its disclosure
  answer. It passes before the change as well: none of them reads ``claims``.
* ``test_the_companion_mode_reader_agrees_with_install_mode`` (#186 AC-4.2, AC-5.1), a Hypothesis property over every
  mode record the claims property draws, no record among them, beside no-commit records with and without a claims
  place, times a root record (``framework-root.json``, issue #182 design D1) that is absent, a directory, the record
  ``companion bind`` writes naming the companion checkout, a record naming it, a missing directory or a file under it,
  a path with a part ending in a period or a space, a ``.`` or ``..`` part, a trailing ``/``, a relative path or an
  empty one, each with drawn padding around its tokens, that record with a drawn span replaced by drawn bytes, or
  arbitrary bytes. Design C2's ``hooklib.companion_mode`` is True exactly where design C1's
  ``install_mode.bound_companion`` answers a path, and False where that answers None or raises ``ModeRecordError`` or
  ``CompanionRecordError``, from the main checkout and from a linked worktree.
* ``test_the_companion_mode_reader_starts_no_process`` (#186 AC-5.1): with every process starter replaced by a
  recorder, ``hooklib.companion_mode`` answers True for a no-commit record, with and without a claims place, beside a
  root record naming the companion checkout, from the main checkout and a linked worktree, with the default host and
  with ``CLAUDE``; and False for a directory with no ``.git``, a committed record, no mode record, one that is not
  UTF-8 or a directory, no root record, one naming a missing directory or a directory at its path, and for the
  ``KIRO`` host (design C2); nothing was started.

The layout is built by hand in the form git writes it, so no git runs: a main checkout whose ``.git`` directory is the
common directory, a linked worktree whose ``.git`` file names ``<common>/worktrees/linked``, whose ``commondir`` names
``../..``, and a directory with no ``.git``; the companion rows add, beside them, the companion checkout a root record
names, a directory holding one file. The property builds it once per module (``agreement_layout``, and
``companion_layout`` for the companion rows, module-scoped), because Hypothesis refuses a function-scoped fixture such
as ``tmp_path`` in the signature of a ``@given`` test; each example rewrites the records.

Loading, once per process, each module under a ``sys.modules`` name of its own registered before it runs (their
dataclasses need the entry), ``sys.dont_write_bytecode`` set while it loads: ``src/hooks/hooklib.py`` and
``src/payload/scripts/setup_hooks.py`` by path, as ``test/test_framework_root_agreement.py`` ``load_hooklib`` loads the
library; ``src/payload/scripts/install_mode.py`` by path with ``sys.path`` and the ``sys.modules`` entries of its three
siblings restored after, as ``test/test_git_hooks.py`` ``load_install_mode`` loads it; ``templates/githooks/pre-push``
and ``templates/githooks/pre-commit`` with ``importlib.machinery.SourceFileLoader`` (they have no ``.py`` suffix), as
``test/test_git_hooks.py`` ``load_program`` loads the hook program. A name a row reads is asserted with ``hasattr``
first (``require``), so before a design's reader or copy is built a row fails on an assertion, never on collection or
an ``AttributeError``.

Run: ``python scripts/run_tests.py test/test_install_mode_agreement.py``
"""

from __future__ import annotations

import codecs
import functools
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Callable, Dict, Iterator, List, NoReturn, Optional, Sequence, Tuple

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

REPOSITORY = Path(__file__).resolve().parents[1]
HOOKLIB_PATH = REPOSITORY / "src" / "hooks" / "hooklib.py"
PAYLOAD_SCRIPTS = REPOSITORY / "src" / "payload" / "scripts"
INSTALL_MODE_PATH = PAYLOAD_SCRIPTS / "install_mode.py"
SETUP_HOOKS_PATH = PAYLOAD_SCRIPTS / "setup_hooks.py"
GIT_HOOK_PATH = REPOSITORY / "templates" / "githooks" / "pre-push"
PRE_COMMIT_HOOK_PATH = REPOSITORY / "templates" / "githooks" / "pre-commit"

# --- Loading the readers --------------------------------------------------------------------------------------------

HOOKLIB_MODULE = "install_mode_agreement_hooklib"
INSTALL_MODE_MODULE = "install_mode_agreement_install_mode"
SETUP_HOOKS_MODULE = "install_mode_agreement_setup_hooks"
GIT_HOOK_MODULE = "install_mode_agreement_pre_push"
PRE_COMMIT_HOOK_MODULE = "install_mode_agreement_pre_commit"
#: The modules `install_mode.py` imports from its own directory (`test/test_git_hooks.py` `INSTALL_MODE_SIBLINGS`).
INSTALL_MODE_SIBLINGS = ("framework_settings", "framework_update_check", "suite_semaphore")

#: Design C1's reader and copies in `hooklib`.
NAME_RECORDED_INSTALL_MODE = "recorded_install_mode"
NAME_HOOKLIB_RECORD_FILENAME = "INSTALL_MODE_RECORD_FILENAME"
NAME_HOOKLIB_FIELD = "INSTALL_MODE_FIELD"
NAME_HOOKLIB_MODES = "INSTALL_MODES"
NAME_HOOKLIB_NO_COMMIT = "INSTALL_MODE_NO_COMMIT"
#: The names of `install_mode.py`, `setup_hooks.py` and the git hook program the rows read.
NAME_PRIVATE_RECORDED_MODE = "_recorded_mode"
NAME_MODE_RECORD_ERROR = "ModeRecordError"
NAME_READ_MODE = "read_mode"
NAME_CLONE = "Clone"
NAME_RECORD_FILENAME = "RECORD_FILENAME"
NAME_FIELD_MODE = "FIELD_MODE"
NAME_MODES = "MODES"
NAME_MODE_NO_COMMIT = "MODE_NO_COMMIT"
NAME_RECORDED_MODE = "recorded_mode"
#: Issue #191 design C2's claims reader and copies in `hooklib`, and design C1's reader and constants in
#: `install_mode.py` they copy.
NAME_RECORDED_CLAIMS_PLACE = "recorded_claims_place"
NAME_HOOKLIB_CLAIMS_FIELD = "INSTALL_MODE_CLAIMS_FIELD"
NAME_HOOKLIB_CLAIMS_RE = "INSTALL_MODE_CLAIMS_RE"
NAME_READ_CLAIMS = "read_claims"
NAME_READ_DISCLOSURE = "read_disclosure"
NAME_FIELD_CLAIMS = "FIELD_CLAIMS"
NAME_CLAIMS_PLACE_RE = "CLAIMS_PLACE_RE"
#: Issue #186 design C2's companion-mode reader in `hooklib` and the hosts it is given, and design C1's twin in
#: `install_mode.py` with the refusals it raises.
NAME_COMPANION_MODE = "companion_mode"
NAME_CLAUDE_HOST = "CLAUDE"
NAME_KIRO_HOST = "KIRO"
NAME_BOUND_COMPANION = "bound_companion"
NAME_COMPANION_RECORD_ERROR = "CompanionRecordError"
#: Each copy design C1 (issue #172) and design C2 (issue #191) add to `hooklib`, and the `install_mode` constant it
#: copies.
COPIED_CONSTANTS = (
    (NAME_HOOKLIB_RECORD_FILENAME, NAME_RECORD_FILENAME),
    (NAME_HOOKLIB_FIELD, NAME_FIELD_MODE),
    (NAME_HOOKLIB_MODES, NAME_MODES),
    (NAME_HOOKLIB_NO_COMMIT, NAME_MODE_NO_COMMIT),
    (NAME_HOOKLIB_CLAIMS_FIELD, NAME_FIELD_CLAIMS),
    (NAME_HOOKLIB_CLAIMS_RE, NAME_CLAIMS_PLACE_RE),
)

# --- The record (issue #177 design D2; this change's design C2) -----------------------------------------------------

RECORD_FILE_NAME = "framework-install-mode.json"
FIELD_MODE = "mode"
FIELD_DISCLOSURE = "disclosure"
FIELD_NESTED = "nested"
FIELD_NUMBER = "n"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
MODES: Tuple[str, ...] = (MODE_COMMITTED, MODE_NO_COMMIT)
DISCLOSURE_REQUIRED = "required"
DISCLOSURE_NOT_REQUIRED = "not-required"
DISCLOSURES: Tuple[str, ...] = (DISCLOSURE_REQUIRED, DISCLOSURE_NOT_REQUIRED)
#: What `install_mode.read_disclosure` answers for a record with no `disclosure` member (`STATE_UNASKED`).
STATE_UNASKED = "unasked"
#: Issue #191 design C1: the member naming the team's claims place.
FIELD_CLAIMS = "claims"
#: This module's own copies, which its rows write, by the `install_mode` constant each equals.
OWN_COPIES = (
    (NAME_RECORD_FILENAME, RECORD_FILE_NAME),
    (NAME_FIELD_MODE, FIELD_MODE),
    (NAME_MODES, MODES),
    (NAME_MODE_NO_COMMIT, MODE_NO_COMMIT),
    (NAME_FIELD_CLAIMS, FIELD_CLAIMS),
)
TEXT_ENCODING = "utf-8"
#: A drawn text may hold a lone surrogate: it is written as the bytes `surrogatepass` gives, which are not UTF-8.
ENCODE_ERRORS = "surrogatepass"
#: `install_mode.record_mode`'s form: indent 2 and a line feed.
JSON_INDENT = 2
LINE_FEED = "\n"
NOT_UTF8_BYTE = b"\xff"
#: More digits than the interpreter's default limit of 4300: `json.loads` raises ValueError converting them.
HUGE_DIGITS = 5000
#: Nesting deeper than the interpreter's recursion limit: `json.loads` raises RecursionError, not a decode error
#: (`src/payload/test/test_framework_update_check.py` `DEEP_NESTING`).
DEEP_NESTING = 200_000

# --- The layout, as git writes it (git-scm.com/docs/gitrepository-layout, `worktrees/<id>/commondir`) ---------------

AGREEMENT_DIR_NAME = "agreement"
MAIN_DIR_NAME = "main"
LINKED_DIR_NAME = "linked"
PLAIN_DIR_NAME = "plain"
GIT_DIR_NAME = ".git"
WORKTREES_DIR_NAME = "worktrees"
COMMONDIR_FILE_NAME = "commondir"
COMMONDIR_TEXT = "../..\n"
WORKTREE_GITDIR_FILE_NAME = "gitdir"
GITDIR_PREFIX = "gitdir:"

PLACE_MAIN = "the main checkout"
PLACE_LINKED = "a linked worktree"
PLACE_PLAIN = "a directory with no .git"

KIND_BYTES = "bytes"
KIND_ABSENT = "no record"
KIND_DIRECTORY = "a directory at the record's path"

# --- The readers named in the rows ----------------------------------------------------------------------------------

READER_READ_MODE = "install_mode.read_mode"
READER_SETUP_HOOKS = "setup_hooks.recorded_mode"
READER_GIT_HOOK = "templates/githooks/pre-push recorded_mode"
READER_READ_DISCLOSURE = "install_mode.read_disclosure"
READER_PRE_COMMIT_HOOK = "templates/githooks/pre-commit recorded_mode"
READER_HOOKLIB_MODE = "hooklib.recorded_install_mode"

# --- The process starters (AC-2.2: the reader starts no process) ----------------------------------------------------

SUBPROCESS_STARTERS = ("Popen", "run", "call", "check_call", "check_output", "getoutput", "getstatusoutput")
OS_STARTERS = ("system", "popen")


@dataclass(frozen=True, repr=False)
class RecordCase:
    """One record: its kind (bytes written at the record's path, no record, or a directory there), its bytes, and for
    a record built by a recipe whose bytes are too many to show (a nesting), the recipe, which names them exactly."""

    kind: str
    data: bytes = b""
    recipe: str = ""

    def __repr__(self) -> str:
        if self.kind != KIND_BYTES:
            return f"RecordCase({self.kind})"
        if self.recipe:
            return f"RecordCase({self.recipe}: {len(self.data)} bytes)"
        return f"RecordCase({self.data!r})"


@dataclass(frozen=True)
class Layout:
    """A main checkout whose ``.git`` directory is the clone's common directory, a linked worktree of it laid out as
    ``git worktree add`` lays one out, and a directory with no ``.git``."""

    main: Path
    linked: Path
    plain: Path

    @property
    def common(self) -> Path:
        return self.main / GIT_DIR_NAME

    @property
    def record(self) -> Path:
        return self.common / RECORD_FILE_NAME

    def places(self) -> Dict[str, Path]:
        return {PLACE_MAIN: self.main, PLACE_LINKED: self.linked, PLACE_PLAIN: self.plain}

    def checkouts(self) -> Tuple[Tuple[str, Path], ...]:
        """The two directories that share the common directory, and so the record."""
        return ((PLACE_MAIN, self.main), (PLACE_LINKED, self.linked))


@dataclass(frozen=True)
class Readers:
    """The hook runtime's library, checked for design C1's reader, and ``install_mode``, checked for its own."""

    hook_runtime: ModuleType
    install_mode: ModuleType


@dataclass(frozen=True)
class Nesting:
    """A nesting ``opening * depth + innermost + closing * depth``: arrays, or objects of one member."""

    opening: str
    innermost: str
    closing: str


class ProcessStartedError(Exception):
    """The reader asked to start a process while every starter was replaced by a recorder."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: Tuple[str, ...] = tuple(details) if details else (message,)


@dataclass
class StartRecorder:
    """Every process start asked for while the starters are replaced, as the starter's name and its arguments."""

    started: List[str] = field(default_factory=list)

    def starter(self, *, name: str) -> Callable[..., NoReturn]:
        """A replacement for the starter ``name``: it records the call and raises, so no process starts."""

        def start(*args: object, **kwargs: object) -> NoReturn:
            self.started.append(f"{name}{args!r} {kwargs!r}")
            raise ProcessStartedError(message=f"{name} was called while no process may start")

        return start


# --- Loading --------------------------------------------------------------------------------------------------------


@contextmanager
def no_bytecode() -> Iterator[None]:
    """``sys.dont_write_bytecode`` set for the block, so nothing is written beside a loaded file."""
    saved = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        yield
    finally:
        sys.dont_write_bytecode = saved


def load_registered(*, name: str, spec: Optional[importlib.machinery.ModuleSpec], path: Path) -> ModuleType:
    """The module ``spec`` describes, registered in ``sys.modules`` as ``name`` before it runs."""
    assert spec is not None and spec.loader is not None, f"{path} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    with no_bytecode():
        spec.loader.exec_module(module=module)
    return module


def load_by_path(*, path: Path, name: str) -> ModuleType:
    """The ``.py`` file ``path`` loaded afresh as ``name``."""
    assert path.is_file(), f"{path} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    return load_registered(name=name, spec=spec, path=path)


@functools.lru_cache(maxsize=1)
def load_hooklib() -> ModuleType:
    """``src/hooks/hooklib.py``, loaded by path once per process under a name of its own."""
    return load_by_path(path=HOOKLIB_PATH, name=HOOKLIB_MODULE)


@functools.lru_cache(maxsize=1)
def load_setup_hooks() -> ModuleType:
    """``src/payload/scripts/setup_hooks.py``, loaded by path once per process under a name of its own."""
    return load_by_path(path=SETUP_HOOKS_PATH, name=SETUP_HOOKS_MODULE)


@functools.lru_cache(maxsize=1)
def load_install_mode() -> ModuleType:
    """``src/payload/scripts/install_mode.py``, loaded by path once per process under a name of its own. Loading it
    puts its own directory first on ``sys.path`` and imports its three siblings from there; ``sys.path`` and each
    sibling's ``sys.modules`` entry are restored after, so a module another test imported is neither used nor
    replaced."""
    saved_path = list(sys.path)
    saved_siblings = {sibling: sys.modules.pop(sibling, None) for sibling in INSTALL_MODE_SIBLINGS}
    try:
        return load_by_path(path=INSTALL_MODE_PATH, name=INSTALL_MODE_MODULE)
    finally:
        for sibling, saved in saved_siblings.items():
            sys.modules.pop(sibling, None)
            if saved is not None:
                sys.modules[sibling] = saved
        sys.path[:] = saved_path


def load_hook_program(*, path: Path, name: str) -> ModuleType:
    """The hook program at ``path``, loaded afresh as ``name`` with ``SourceFileLoader`` (it has no ``.py`` suffix)."""
    assert path.is_file(), f"{path} does not exist"
    loader = importlib.machinery.SourceFileLoader(fullname=name, path=str(path))
    spec = importlib.util.spec_from_loader(name=name, loader=loader)
    return load_registered(name=name, spec=spec, path=path)


@functools.lru_cache(maxsize=1)
def load_git_hook() -> ModuleType:
    """The hook program ``templates/githooks/pre-push``, loaded in process once per process under a name of its own."""
    return load_hook_program(path=GIT_HOOK_PATH, name=GIT_HOOK_MODULE)


@functools.lru_cache(maxsize=1)
def load_pre_commit_hook() -> ModuleType:
    """The hook program ``templates/githooks/pre-commit``, loaded in process once per process under a name of its
    own."""
    return load_hook_program(path=PRE_COMMIT_HOOK_PATH, name=PRE_COMMIT_HOOK_MODULE)


def require(*, module: ModuleType, names: Sequence[str], what: str) -> None:
    """Each of ``names`` is defined by ``module``, which ``what`` names: an assertion, never an ``AttributeError``."""
    missing = [name for name in names if not hasattr(module, name)]
    assert not missing, f"{what} defines no {missing}"


def hook_reader() -> Callable[..., Optional[str]]:
    """Design C1's ``hooklib.recorded_install_mode``, asserted to be there first."""
    lib = load_hooklib()
    require(module=lib, names=(NAME_RECORDED_INSTALL_MODE,), what="hooklib (design C1)")
    reader: Callable[..., Optional[str]] = getattr(lib, NAME_RECORDED_INSTALL_MODE)
    return reader


def agreement_readers() -> Readers:
    """The two readers the property compares, each checked for the names it is read by."""
    lib = load_hooklib()
    require(module=lib, names=(NAME_RECORDED_INSTALL_MODE,), what="hooklib (design C1)")
    install_mode = load_install_mode()
    require(module=install_mode, names=(NAME_PRIVATE_RECORDED_MODE, NAME_MODE_RECORD_ERROR), what="install_mode.py")
    return Readers(hook_runtime=lib, install_mode=install_mode)


def claims_hook_reader() -> Callable[..., Optional[str]]:
    """Issue #191 design C2's ``hooklib.recorded_claims_place``, asserted to be there first."""
    lib = load_hooklib()
    require(module=lib, names=(NAME_RECORDED_CLAIMS_PLACE,), what="hooklib (issue #191 design C2)")
    reader: Callable[..., Optional[str]] = getattr(lib, NAME_RECORDED_CLAIMS_PLACE)
    return reader


def claims_readers() -> Readers:
    """The two claims readers the claims property compares, each checked for the names it is read by."""
    lib = load_hooklib()
    require(module=lib, names=(NAME_RECORDED_CLAIMS_PLACE,), what="hooklib (issue #191 design C2)")
    install_mode = load_install_mode()
    require(
        module=install_mode,
        names=(NAME_READ_CLAIMS, NAME_CLONE, NAME_MODE_RECORD_ERROR),
        what="install_mode.py (issue #191 design C1)",
    )
    return Readers(hook_runtime=lib, install_mode=install_mode)


def companion_hook_runtime() -> ModuleType:
    """The hook runtime's library, asserted first to define issue #186 design C2's ``hooklib.companion_mode`` and the
    two hosts it is given."""
    lib = load_hooklib()
    require(
        module=lib, names=(NAME_COMPANION_MODE, NAME_CLAUDE_HOST, NAME_KIRO_HOST), what="hooklib (issue #186 design C2)"
    )
    return lib


def companion_readers() -> Readers:
    """The two companion-mode readers the companion property compares, each checked for the names it is read by:
    ``install_mode.bound_companion`` and ``hooklib.companion_mode`` (issue #186 design C1 and C2). ``install_mode`` is
    checked first, so before either is built this row names the scripts' reader and the no-process row the hooks'."""
    install_mode = load_install_mode()
    require(
        module=install_mode,
        names=(NAME_BOUND_COMPANION, NAME_CLONE, NAME_MODE_RECORD_ERROR, NAME_COMPANION_RECORD_ERROR),
        what="install_mode.py (issue #186 design C1)",
    )
    return Readers(hook_runtime=companion_hook_runtime(), install_mode=install_mode)


# --- The layout -----------------------------------------------------------------------------------------------------


def write_text(*, path: Path, text: str) -> None:
    path.write_bytes(data=text.encode(encoding=TEXT_ENCODING))


def build_layout(*, base: Path) -> Layout:
    """The main checkout, its linked worktree and a plain directory under ``base``, in the files git writes: the
    worktree's ``.git`` names its git directory ``<common>/worktrees/linked``, whose ``commondir`` names ``../..``."""
    main = base / MAIN_DIR_NAME
    linked = base / LINKED_DIR_NAME
    plain = base / PLAIN_DIR_NAME
    worktree_git = main / GIT_DIR_NAME / WORKTREES_DIR_NAME / LINKED_DIR_NAME
    worktree_git.mkdir(parents=True)
    write_text(path=worktree_git / COMMONDIR_FILE_NAME, text=COMMONDIR_TEXT)
    write_text(path=worktree_git / WORKTREE_GITDIR_FILE_NAME, text=f"{(linked / GIT_DIR_NAME).as_posix()}{LINE_FEED}")
    linked.mkdir()
    write_text(path=linked / GIT_DIR_NAME, text=f"{GITDIR_PREFIX} {worktree_git.as_posix()}{LINE_FEED}")
    plain.mkdir()
    return Layout(main=main, linked=linked, plain=plain)


def write_case(*, case: RecordCase, record: Path) -> None:
    """The record's path made to hold ``case``, whatever was there removed first."""
    if record.is_dir():
        record.rmdir()
    elif record.exists():
        record.unlink()
    if case.kind == KIND_DIRECTORY:
        record.mkdir()
    elif case.kind == KIND_BYTES:
        record.write_bytes(data=case.data)


@pytest.fixture(scope="module")
def agreement_layout(tmp_path_factory: pytest.TempPathFactory) -> Layout:
    """One layout, built once per module: each example rewrites the record."""
    return build_layout(base=tmp_path_factory.mktemp(basename=AGREEMENT_DIR_NAME))


# --- The records ----------------------------------------------------------------------------------------------------


def bytes_case(*, data: bytes) -> RecordCase:
    return RecordCase(kind=KIND_BYTES, data=data)


def record_bytes(*, document: object) -> bytes:
    """``document`` as ``install_mode.record_mode`` writes a record: indent 2 and a line feed, UTF-8."""
    return (json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED).encode(encoding=TEXT_ENCODING)


def object_text(*, members: Sequence[Tuple[str, str]]) -> str:
    """A JSON object of ``members``, each a name and the JSON text of its value, in the order given (a name given
    twice is written twice)."""
    inner = ", ".join(f"{json.dumps(obj=name)}: {value}" for name, value in members)
    return f"{{{inner}}}"


def object_case(*, members: Sequence[Tuple[str, str]], recipe: str = "") -> RecordCase:
    return RecordCase(kind=KIND_BYTES, data=object_text(members=members).encode(encoding=TEXT_ENCODING), recipe=recipe)


ARRAY_NESTING = Nesting(opening="[", innermost="", closing="]")
OBJECT_NESTING = Nesting(opening=f"{{{json.dumps(obj=FIELD_NESTED)}: ", innermost="null", closing="}")
NESTINGS = (ARRAY_NESTING, OBJECT_NESTING)
NESTING_DEPTHS = (1, 2, 32, DEEP_NESTING)
PLACEMENT_TOP = "at the top"
PLACEMENT_AS_MODE = "as the mode"
PLACEMENT_BESIDE_MODE = "beside the mode"
PLACEMENTS = (PLACEMENT_TOP, PLACEMENT_AS_MODE, PLACEMENT_BESIDE_MODE)


def nested_case(*, nesting: Nesting, depth: int, placement: str, mode: str) -> RecordCase:
    """A record holding a nesting of ``depth`` at ``placement``: the whole document, the ``mode`` member's value, or a
    member beside ``"mode": <mode>``."""
    nested = f"{nesting.opening * depth}{nesting.innermost}{nesting.closing * depth}"
    if placement == PLACEMENT_TOP:
        text = nested
    elif placement == PLACEMENT_AS_MODE:
        text = object_text(members=((FIELD_MODE, nested),))
    else:
        text = object_text(members=((FIELD_MODE, json.dumps(obj=mode)), (FIELD_NESTED, nested)))
    beside = f" {mode!r}" if placement == PLACEMENT_BESIDE_MODE else ""
    recipe = f"{nesting.opening!r} x{depth}, {nesting.innermost!r}, {nesting.closing!r} x{depth} {placement}{beside}"
    return RecordCase(kind=KIND_BYTES, data=text.encode(encoding=TEXT_ENCODING), recipe=recipe)


TEXT_MAX_SIZE = 12
COLLECTION_MAX_SIZE = 3
MAX_LEAVES = 8
INTEGER_BOUND = 2**70
BINARY_MAX_SIZE = 48
PIECE_MAX_SIZE = 4
MARKS_MAX = 2
INDENTS = (None, 0, JSON_INDENT)
LINE_ENDS = ("", LINE_FEED, "\r\n", " \n", "\n\n", "\t")
#: The encodings an object record is written in: UTF-8, then forms whose first bytes are a byte-order mark.
ENCODINGS = (TEXT_ENCODING, TEXT_ENCODING, "utf-8-sig", "utf-16", "utf-32")
NEAR_MEMBER_NAMES = ("Mode", "MODE", " mode", "mode ", "modes", "mod", FIELD_DISCLOSURE, "root")
NEAR_MODES = (
    "Committed",
    "NO-COMMIT",
    "no-commit ",
    " no-commit",
    "no_commit",
    "nocommit",
    "no-commit\n",
    "\ufeffno-commit",
    "",
    "not-installed",
    "companion",
)
JSON_LEAVES = st.one_of(
    st.none(),
    st.booleans(),
    st.integers(min_value=-INTEGER_BOUND, max_value=INTEGER_BOUND),
    st.floats(allow_nan=True, allow_infinity=True),
    st.text(max_size=TEXT_MAX_SIZE),
)
JSON_VALUES = st.recursive(
    base=JSON_LEAVES,
    extend=lambda children: st.one_of(
        st.lists(elements=children, max_size=COLLECTION_MAX_SIZE),
        st.dictionaries(keys=st.text(max_size=TEXT_MAX_SIZE), values=children, max_size=COLLECTION_MAX_SIZE),
    ),
    max_leaves=MAX_LEAVES,
)
MEMBER_NAMES = st.one_of(st.sampled_from(elements=NEAR_MEMBER_NAMES), st.text(max_size=TEXT_MAX_SIZE))
MODE_VALUES = st.one_of(
    st.sampled_from(elements=MODES),
    st.sampled_from(elements=NEAR_MODES),
    st.text(max_size=TEXT_MAX_SIZE),
    JSON_VALUES,
)


@st.composite
def object_records(draw: st.DrawFn) -> RecordCase:
    """A JSON object with a drawn ``mode`` first, last or absent among drawn other members, written with a drawn
    indent, ASCII escaping, line end and encoding."""
    others = draw(st.dictionaries(keys=MEMBER_NAMES, values=JSON_VALUES, max_size=COLLECTION_MAX_SIZE))
    document: Dict[str, object] = dict(others)
    if draw(st.booleans()):
        mode = draw(MODE_VALUES)
        document = {FIELD_MODE: mode, **others} if draw(st.booleans()) else {**others, FIELD_MODE: mode}
    text = json.dumps(obj=document, indent=draw(st.sampled_from(elements=INDENTS)), ensure_ascii=draw(st.booleans()))
    text = text + draw(st.sampled_from(elements=LINE_ENDS))
    encoding = draw(st.sampled_from(elements=ENCODINGS))
    return bytes_case(data=text.encode(encoding=encoding, errors=ENCODE_ERRORS))


@st.composite
def other_documents(draw: st.DrawFn) -> RecordCase:
    """A JSON document of any kind, a bare mode string among them, written as UTF-8."""
    document = draw(st.one_of(st.sampled_from(elements=MODES), JSON_VALUES))
    return bytes_case(data=json.dumps(obj=document).encode(encoding=TEXT_ENCODING, errors=ENCODE_ERRORS))


@st.composite
def mutated_records(draw: st.DrawFn) -> RecordCase:
    """A record ``record_mode`` writes, a drawn span of it replaced by drawn bytes (an insertion, a deletion or a
    replacement)."""
    base = record_bytes(document={FIELD_MODE: draw(st.sampled_from(elements=MODES))})
    start = draw(st.integers(min_value=0, max_value=len(base)))
    end = draw(st.integers(min_value=start, max_value=len(base)))
    piece = draw(st.binary(max_size=PIECE_MAX_SIZE))
    return bytes_case(data=base[:start] + piece + base[end:])


@st.composite
def marked_records(draw: st.DrawFn) -> RecordCase:
    """One or more UTF-8 byte-order marks before a record ``record_mode`` writes."""
    marks = codecs.BOM_UTF8 * draw(st.integers(min_value=1, max_value=MARKS_MAX))
    return bytes_case(data=marks + record_bytes(document={FIELD_MODE: draw(st.sampled_from(elements=MODES))}))


NESTED_RECORDS = st.builds(
    nested_case,
    nesting=st.sampled_from(elements=NESTINGS),
    depth=st.sampled_from(elements=NESTING_DEPTHS),
    placement=st.sampled_from(elements=PLACEMENTS),
    mode=st.sampled_from(elements=MODES),
)
NO_RECORD = RecordCase(kind=KIND_ABSENT)
RECORD_DIRECTORY = RecordCase(kind=KIND_DIRECTORY)
RECORD_CASES = st.one_of(
    object_records(),
    other_documents(),
    mutated_records(),
    marked_records(),
    NESTED_RECORDS,
    st.builds(bytes_case, data=st.binary(max_size=BINARY_MAX_SIZE)),
    st.sampled_from(elements=(NO_RECORD, RECORD_DIRECTORY)),
)

VALID_COMMITTED = bytes_case(data=record_bytes(document={FIELD_MODE: MODE_COMMITTED}))
VALID_NO_COMMIT = bytes_case(data=record_bytes(document={FIELD_MODE: MODE_NO_COMMIT}))
WITH_DISCLOSURE = bytes_case(
    data=record_bytes(document={FIELD_MODE: MODE_NO_COMMIT, FIELD_DISCLOSURE: DISCLOSURE_REQUIRED})
)
MARKED_NO_COMMIT = bytes_case(data=codecs.BOM_UTF8 + VALID_NO_COMMIT.data)
WRONG_CASE_MODE = bytes_case(data=record_bytes(document={FIELD_MODE: "No-Commit"}))
NO_MODE_MEMBER = bytes_case(data=record_bytes(document={FIELD_DISCLOSURE: DISCLOSURE_REQUIRED}))
NULL_MODE = bytes_case(data=record_bytes(document={FIELD_MODE: None}))
NOT_AN_OBJECT = bytes_case(data=record_bytes(document=[MODE_NO_COMMIT]))
BARE_MODE_STRING = bytes_case(data=record_bytes(document=MODE_NO_COMMIT))
NOT_UTF8 = bytes_case(data=VALID_NO_COMMIT.data + NOT_UTF8_BYTE)
UTF16_RECORD = bytes_case(data=json.dumps(obj={FIELD_MODE: MODE_NO_COMMIT}).encode(encoding="utf-16"))
EMPTY_RECORD = bytes_case(data=b"")
TRAILING_TEXT = bytes_case(data=VALID_NO_COMMIT.data + b"x")
DUPLICATE_MODE = object_case(
    members=((FIELD_MODE, json.dumps(obj=MODE_COMMITTED)), (FIELD_MODE, json.dumps(obj=MODE_NO_COMMIT)))
)
NOT_A_NUMBER = object_case(members=((FIELD_MODE, json.dumps(obj=MODE_NO_COMMIT)), (FIELD_NUMBER, "NaN")))
HUGE_NUMBER = object_case(
    members=((FIELD_MODE, json.dumps(obj=MODE_NO_COMMIT)), (FIELD_NUMBER, "9" * HUGE_DIGITS)),
    recipe=f"{FIELD_MODE} {MODE_NO_COMMIT!r} beside {FIELD_NUMBER} of {HUGE_DIGITS} nines",
)
DEEP_BESIDE_NO_COMMIT = nested_case(
    nesting=ARRAY_NESTING, depth=DEEP_NESTING, placement=PLACEMENT_BESIDE_MODE, mode=MODE_NO_COMMIT
)
DEEP_AT_THE_TOP = nested_case(nesting=OBJECT_NESTING, depth=DEEP_NESTING, placement=PLACEMENT_TOP, mode=MODE_COMMITTED)
SHALLOW_BESIDE_COMMITTED = nested_case(
    nesting=OBJECT_NESTING, depth=2, placement=PLACEMENT_BESIDE_MODE, mode=MODE_COMMITTED
)


# --- AC-2.2: the hooks' reader agrees with install_mode -------------------------------------------------------------


def install_mode_says(*, install_mode: ModuleType, record: Path) -> Tuple[Optional[str], str]:
    """What ``install_mode._recorded_mode`` answers for ``record``: the mode it returns, None where it finds no record
    or raises ``ModeRecordError``; and how it answered, for the failure message."""
    recorded_mode = getattr(install_mode, NAME_PRIVATE_RECORDED_MODE)
    refusal = getattr(install_mode, NAME_MODE_RECORD_ERROR)
    try:
        mode = recorded_mode(path=record)
    except refusal as error:
        return None, f"raised {NAME_MODE_RECORD_ERROR}: {error}"
    return mode, f"returned {mode!r}"


@settings(deadline=None)
@given(case=RECORD_CASES)
@example(case=VALID_NO_COMMIT)
@example(case=VALID_COMMITTED)
@example(case=NO_RECORD)
@example(case=RECORD_DIRECTORY)
@example(case=WITH_DISCLOSURE)
@example(case=MARKED_NO_COMMIT)
@example(case=WRONG_CASE_MODE)
@example(case=NO_MODE_MEMBER)
@example(case=NULL_MODE)
@example(case=NOT_AN_OBJECT)
@example(case=BARE_MODE_STRING)
@example(case=NOT_UTF8)
@example(case=UTF16_RECORD)
@example(case=EMPTY_RECORD)
@example(case=TRAILING_TEXT)
@example(case=DUPLICATE_MODE)
@example(case=NOT_A_NUMBER)
@example(case=HUGE_NUMBER)
@example(case=DEEP_BESIDE_NO_COMMIT)
@example(case=DEEP_AT_THE_TOP)
@example(case=SHALLOW_BESIDE_COMMITTED)
def test_the_hook_reader_agrees_with_install_mode(agreement_layout: Layout, case: RecordCase) -> None:
    """AC-2.2: for any bytes of the mode record, and for no record, ``hooklib.recorded_install_mode`` returns the mode
    ``install_mode._recorded_mode`` returns, and None where that raises or finds no record, from the main checkout and
    from a linked worktree that shares its common directory."""
    found = agreement_readers()
    reader = getattr(found.hook_runtime, NAME_RECORDED_INSTALL_MODE)
    write_case(case=case, record=agreement_layout.record)

    expected, how = install_mode_says(install_mode=found.install_mode, record=agreement_layout.record)

    for place, project in agreement_layout.checkouts():
        answer = reader(project_dir=project)
        assert answer == expected, (
            f"the record {case!r}, read from {place}: install_mode._recorded_mode {how}, but "
            f"hooklib.{NAME_RECORDED_INSTALL_MODE} returned {answer!r}"
        )


def test_the_reader_copies_are_equal() -> None:
    """AC-2.2, design C1, and issue #191 AC-4.2, design C2: hooklib's copies of ``install_mode``'s
    ``RECORD_FILENAME``, ``FIELD_MODE``, ``MODES``, ``MODE_NO_COMMIT``, ``FIELD_CLAIMS`` and ``CLAIMS_PLACE_RE``
    (``INSTALL_MODE_CLAIMS_FIELD``, ``INSTALL_MODE_CLAIMS_RE``) equal their sources, and the sources equal this
    module's own copies, which its rows write."""
    lib = load_hooklib()
    install_mode = load_install_mode()
    require(module=lib, names=[copy for copy, _ in COPIED_CONSTANTS], what="hooklib (design C1, issue #191 design C2)")
    require(module=install_mode, names=[source for _, source in COPIED_CONSTANTS], what="install_mode.py")

    unequal = {
        copy: (getattr(lib, copy), getattr(install_mode, source))
        for copy, source in COPIED_CONSTANTS
        if getattr(lib, copy) != getattr(install_mode, source)
    }
    own = {
        source: (getattr(install_mode, source), value)
        for source, value in OWN_COPIES
        if getattr(install_mode, source) != value
    }

    assert not unequal, f"hooklib's copies differ from install_mode's (copy: (hooklib's, install_mode's)): {unequal}"
    assert not own, f"install_mode's constants differ from this module's copies (install_mode's, this module's): {own}"


#: Each row: the record, the place the reader is given, and the mode it returns there.
NO_PROCESS_ROWS: Tuple[Tuple[RecordCase, str, Optional[str]], ...] = (
    (VALID_NO_COMMIT, PLACE_MAIN, MODE_NO_COMMIT),
    (VALID_NO_COMMIT, PLACE_LINKED, MODE_NO_COMMIT),
    (VALID_COMMITTED, PLACE_MAIN, MODE_COMMITTED),
    (VALID_NO_COMMIT, PLACE_PLAIN, None),
    (NO_RECORD, PLACE_MAIN, None),
    (NOT_UTF8, PLACE_MAIN, None),
    (RECORD_DIRECTORY, PLACE_MAIN, None),
)


def test_the_reader_starts_no_process(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.2: with every process starter of ``subprocess``, and ``os.system`` and ``os.popen``, replaced by a
    recorder, the reader answers for a no-commit and a committed record from the main checkout and a linked worktree,
    for a directory with no ``.git``, for no record, for a record that is not UTF-8 and for a directory at the record's
    path, and nothing asked to start a process."""
    reader = hook_reader()
    layout = build_layout(base=tmp_path)
    places = layout.places()
    recorder = StartRecorder()
    for name in SUBPROCESS_STARTERS:
        monkeypatch.setattr(target=subprocess, name=name, value=recorder.starter(name=f"subprocess.{name}"))
    for name in OS_STARTERS:
        monkeypatch.setattr(target=os, name=name, value=recorder.starter(name=f"os.{name}"))

    answers: List[Optional[str]] = []
    for case, place, _ in NO_PROCESS_ROWS:
        write_case(case=case, record=layout.record)
        answers.append(reader(project_dir=places[place]))
    monkeypatch.undo()

    assert not recorder.started, f"hooklib.{NAME_RECORDED_INSTALL_MODE} asked to start a process: {recorder.started}"
    expected = [mode for _, _, mode in NO_PROCESS_ROWS]
    shown = [(repr(case), place) for case, place, _ in NO_PROCESS_ROWS]
    assert answers == expected, f"for {shown} the reader returned {answers}, not {expected}"


# --- UB-4: a disclosure member changes no mode today's readers read -------------------------------------------------


@pytest.mark.parametrize(argnames="disclosure", argvalues=DISCLOSURES)
@pytest.mark.parametrize(argnames="mode", argvalues=MODES)
def test_a_disclosure_member_changes_no_mode(mode: str, disclosure: str, tmp_path: Path) -> None:
    """UB-4: a record holding ``{"mode": X, "disclosure": D}`` reads X in ``install_mode.read_mode``,
    ``setup_hooks.recorded_mode`` and the git hook's ``recorded_mode``: each reads ``mode`` and ignores every other
    member."""
    install_mode = load_install_mode()
    setup_hooks = load_setup_hooks()
    git_hook = load_git_hook()
    require(module=install_mode, names=(NAME_READ_MODE, NAME_CLONE), what="install_mode.py")
    require(module=setup_hooks, names=(NAME_RECORDED_MODE,), what="setup_hooks.py")
    require(module=git_hook, names=(NAME_RECORDED_MODE,), what="the git hook program")
    layout = build_layout(base=tmp_path)
    document = {FIELD_MODE: mode, FIELD_DISCLOSURE: disclosure}
    write_case(case=bytes_case(data=record_bytes(document=document)), record=layout.record)
    clone = getattr(install_mode, NAME_CLONE)(root=layout.main, common=layout.common)

    answers = {
        READER_READ_MODE: getattr(install_mode, NAME_READ_MODE)(clone=clone),
        READER_SETUP_HOOKS: getattr(setup_hooks, NAME_RECORDED_MODE)(common=layout.common),
        READER_GIT_HOOK: getattr(git_hook, NAME_RECORDED_MODE)(common=layout.common),
    }

    expected = {reader: mode for reader in answers}
    assert answers == expected, f"the record {document} reads {answers}, not {mode!r} in each"


# --- Issue #191: the claims member (design C1) and the records that hold one ----------------------------------------

#: Claims places by AC-1.2's words: two or more non-empty `/`-separated parts holding no whitespace, or ASCII digits.
CLAIMS_PLACE = "owner/claims"
NUMERIC_PLACE = "12345"
NESTED_GROUP_PLACE = "group/sub/claims"
#: Non-ASCII parts, written here with escapes.
NON_ASCII_PLACE = "\u00f3wner/\u540d\u524d"
CLAIMS_PLACES: Tuple[str, ...] = (
    CLAIMS_PLACE,
    NUMERIC_PLACE,
    NESTED_GROUP_PLACE,
    NON_ASCII_PLACE,
    "sff-test-a1/sff-test-a1-claims",
    "Owner.Name/claims_repo-1",
    "a/b",
    "0",
)
#: A text that is no claims place by AC-1.2's words: a whitespace, and an empty part.
SPACED_PLACE = "owner/cl aims"
#: Texts near a claims place, on either side of AC-1.2's words: no `/`, an empty part, whitespace (ASCII, and
#: characters only a Unicode `\s` reads as whitespace), a backslash, a byte-order mark, a sign, a decimal point, an
#: exponent and non-ASCII digits.
NEAR_PLACES: Tuple[str, ...] = (
    "",
    "claims",
    "/",
    "//",
    "/claims",
    "owner/",
    "owner//claims",
    "owner/claims/",
    " owner/claims",
    "owner/claims ",
    SPACED_PLACE,
    "owner/claims\n",
    "owner/claims\r\n",
    "owner\t/claims",
    "owner/cl\u00a0aims",
    "owner/cl\u2028aims",
    "owner/cl\u3000aims",
    "owner/cl\x1caims",
    "owner/cl\x85aims",
    "owner\\claims",
    "\ufeffowner/claims",
    "12 345",
    "12345\n",
    " 12345",
    "-12345",
    "+12345",
    "1.5",
    "1e3",
    "\u0661\u0662\u0663",
    "\uff11\uff12\uff13",
    "\u0661\u0662/\u0663",
)
#: Whitespace by `str.isspace`: the ASCII six, and characters only a Unicode `\s` reads as whitespace.
WHITESPACE_CHARACTERS: Tuple[str, ...] = (
    " ",
    "\t",
    "\n",
    "\r",
    "\x0b",
    "\x0c",
    "\x1c",
    "\x1f",
    "\x85",
    "\xa0",
    "\u1680",
    "\u2000",
    "\u2028",
    "\u2029",
    "\u202f",
    "\u205f",
    "\u3000",
)
#: Characters none of which is whitespace or `/`, ASCII and not, digits of other scripts among them.
PLACE_CHARACTERS = "abz09-_.AZ\u00e4\u00e9\u03a9\u0416\u540d\u0661\uff11"
DIGIT_CHARACTERS = "0123456789"
PLACE_SEPARATOR = "/"
PART_MAX_SIZE = 6
PARTS_MAX = 4
NEAR_CLAIMS_MEMBER_NAMES = ("Claims", "CLAIMS", " claims", "claims ", "claim", "claimsPlace", "place", FIELD_DISCLOSURE)
#: A part of a drawn place: from `PLACE_CHARACTERS` or any text, empty or not.
PLACE_PARTS = st.one_of(
    st.text(alphabet=PLACE_CHARACTERS, max_size=PART_MAX_SIZE),
    st.text(max_size=PART_MAX_SIZE),
)


@st.composite
def joined_places(draw: st.DrawFn) -> str:
    """Drawn parts joined with ``/``: one part or several, any of them empty or holding whitespace, a ``/`` or
    non-ASCII text."""
    return PLACE_SEPARATOR.join(draw(st.lists(elements=PLACE_PARTS, min_size=1, max_size=PARTS_MAX)))


@st.composite
def whitespaced_places(draw: st.DrawFn) -> str:
    """A claims place with a drawn whitespace character inserted at a drawn position, either end included."""
    place = draw(st.sampled_from(elements=CLAIMS_PLACES))
    at = draw(st.integers(min_value=0, max_value=len(place)))
    return place[:at] + draw(st.sampled_from(elements=WHITESPACE_CHARACTERS)) + place[at:]


#: A drawn `claims` member: claims places, texts near one, drawn parts, digits, numbers, lists, and any JSON value
#: (null, a boolean, a number, a text, a list, an object).
CLAIMS_VALUES = st.one_of(
    st.sampled_from(elements=CLAIMS_PLACES),
    st.sampled_from(elements=NEAR_PLACES),
    joined_places(),
    whitespaced_places(),
    st.text(alphabet=DIGIT_CHARACTERS, max_size=TEXT_MAX_SIZE),
    st.integers(min_value=-INTEGER_BOUND, max_value=INTEGER_BOUND),
    st.lists(elements=st.sampled_from(elements=CLAIMS_PLACES), max_size=COLLECTION_MAX_SIZE),
    JSON_VALUES,
)
#: A drawn `mode` of a record holding a `claims` member: either mode, or any `MODE_VALUES` value.
CLAIMS_RECORD_MODES = st.one_of(st.sampled_from(elements=MODES), MODE_VALUES)
CLAIMS_MEMBER_NAMES = st.one_of(st.sampled_from(elements=NEAR_CLAIMS_MEMBER_NAMES), MEMBER_NAMES)


def team_document(
    *, claims: object, mode: str = MODE_NO_COMMIT, disclosure: Optional[str] = DISCLOSURE_NOT_REQUIRED
) -> Dict[str, object]:
    """A record's document in the order ``install_mode.record_mode`` writes it (issue #191 design C1): ``mode``, then
    ``disclosure`` where one is given, then ``claims``."""
    document: Dict[str, object] = {FIELD_MODE: mode}
    if disclosure is not None:
        document[FIELD_DISCLOSURE] = disclosure
    document[FIELD_CLAIMS] = claims
    return document


def team_case(
    *, claims: object, mode: str = MODE_NO_COMMIT, disclosure: Optional[str] = DISCLOSURE_NOT_REQUIRED
) -> RecordCase:
    """``team_document`` written as ``install_mode.record_mode`` writes a record: indent 2 and a line feed."""
    return bytes_case(data=record_bytes(document=team_document(claims=claims, mode=mode, disclosure=disclosure)))


@st.composite
def team_records(draw: st.DrawFn) -> RecordCase:
    """A record as ``install_mode.record_mode`` writes one: either mode, a disclosure answer or none, and a drawn
    ``claims`` member."""
    mode = draw(st.sampled_from(elements=MODES))
    disclosure = draw(st.one_of(st.none(), st.sampled_from(elements=DISCLOSURES)))
    return team_case(claims=draw(CLAIMS_VALUES), mode=mode, disclosure=disclosure)


@st.composite
def claims_records(draw: st.DrawFn) -> RecordCase:
    """A JSON object with a drawn ``mode`` and a drawn ``claims`` member, each present or absent and each at a drawn
    position among drawn other members, written with a drawn indent, ASCII escaping, line end and encoding."""
    others = draw(st.dictionaries(keys=CLAIMS_MEMBER_NAMES, values=JSON_VALUES, max_size=COLLECTION_MAX_SIZE))
    members: List[Tuple[str, object]] = list(others.items())
    for name, values in ((FIELD_MODE, CLAIMS_RECORD_MODES), (FIELD_CLAIMS, CLAIMS_VALUES)):
        if draw(st.booleans()):
            at = draw(st.integers(min_value=0, max_value=len(members)))
            members.insert(at, (name, draw(values)))
    document = dict(members)
    text = json.dumps(obj=document, indent=draw(st.sampled_from(elements=INDENTS)), ensure_ascii=draw(st.booleans()))
    text = text + draw(st.sampled_from(elements=LINE_ENDS))
    encoding = draw(st.sampled_from(elements=ENCODINGS))
    return bytes_case(data=text.encode(encoding=encoding, errors=ENCODE_ERRORS))


@st.composite
def mutated_team_records(draw: st.DrawFn) -> RecordCase:
    """A record ``record_mode`` writes with a claims place, a drawn span of it replaced by drawn bytes (an insertion, a
    deletion or a replacement)."""
    base = team_case(claims=draw(st.sampled_from(elements=CLAIMS_PLACES))).data
    start = draw(st.integers(min_value=0, max_value=len(base)))
    end = draw(st.integers(min_value=start, max_value=len(base)))
    piece = draw(st.binary(max_size=PIECE_MAX_SIZE))
    return bytes_case(data=base[:start] + piece + base[end:])


@st.composite
def marked_team_records(draw: st.DrawFn) -> RecordCase:
    """One or more UTF-8 byte-order marks before a record ``record_mode`` writes with a claims place."""
    marks = codecs.BOM_UTF8 * draw(st.integers(min_value=1, max_value=MARKS_MAX))
    return bytes_case(data=marks + team_case(claims=draw(st.sampled_from(elements=CLAIMS_PLACES))).data)


PLACEMENT_AS_CLAIMS = "as the claims member"
PLACEMENT_BESIDE_CLAIMS = "beside a claims place"
CLAIMS_PLACEMENTS = (PLACEMENT_AS_CLAIMS, PLACEMENT_BESIDE_CLAIMS)


def nested_claims_case(*, nesting: Nesting, depth: int, placement: str) -> RecordCase:
    """A no-commit record holding a nesting of ``depth`` as its ``claims`` member, or as a member beside
    ``"claims": "owner/claims"``."""
    nested = f"{nesting.opening * depth}{nesting.innermost}{nesting.closing * depth}"
    mode = (FIELD_MODE, json.dumps(obj=MODE_NO_COMMIT))
    if placement == PLACEMENT_AS_CLAIMS:
        members: Tuple[Tuple[str, str], ...] = (mode, (FIELD_CLAIMS, nested))
    else:
        members = (mode, (FIELD_CLAIMS, json.dumps(obj=CLAIMS_PLACE)), (FIELD_NESTED, nested))
    shape = f"{nesting.opening!r} x{depth}, {nesting.innermost!r}, {nesting.closing!r} x{depth}"
    return object_case(members=members, recipe=f"{FIELD_MODE} {MODE_NO_COMMIT!r}, {shape} {placement}")


NESTED_CLAIMS_RECORDS = st.builds(
    nested_claims_case,
    nesting=st.sampled_from(elements=NESTINGS),
    depth=st.sampled_from(elements=NESTING_DEPTHS),
    placement=st.sampled_from(elements=CLAIMS_PLACEMENTS),
)
#: Every record the claims property draws: those above, and every record the mode property draws.
CLAIMS_RECORD_CASES = st.one_of(
    team_records(),
    claims_records(),
    mutated_team_records(),
    marked_team_records(),
    NESTED_CLAIMS_RECORDS,
    RECORD_CASES,
)

TEAM_DOCUMENT = team_document(claims=CLAIMS_PLACE)
TEAM_RECORD = team_case(claims=CLAIMS_PLACE)
NUMERIC_TEAM_RECORD = team_case(claims=NUMERIC_PLACE)
NESTED_GROUP_TEAM_RECORD = team_case(claims=NESTED_GROUP_PLACE)
TEAM_WITHOUT_DISCLOSURE = team_case(claims=CLAIMS_PLACE, disclosure=None)
COMMITTED_WITH_CLAIMS = team_case(claims=CLAIMS_PLACE, mode=MODE_COMMITTED, disclosure=None)
NULL_CLAIMS = team_case(claims=None)
NUMBER_CLAIMS = team_case(claims=int(NUMERIC_PLACE))
LIST_CLAIMS = team_case(claims=[CLAIMS_PLACE])
EMPTY_CLAIMS = team_case(claims="")
ONE_PART_CLAIMS = team_case(claims="claims")
EMPTY_PART_CLAIMS = team_case(claims="owner//claims")
TRAILING_SEPARATOR_CLAIMS = team_case(claims="owner/claims/")
SPACED_CLAIMS = team_case(claims=SPACED_PLACE)
LINE_FEED_CLAIMS = team_case(claims="owner/claims\n")
NO_BREAK_SPACE_CLAIMS = team_case(claims="owner/cl\u00a0aims")
NON_ASCII_DIGIT_CLAIMS = team_case(claims="\u0661\u0662\u0663")
ESCAPED_NON_ASCII_CLAIMS = team_case(claims=NON_ASCII_PLACE)
UNESCAPED_NON_ASCII_CLAIMS = bytes_case(
    data=json.dumps(obj=team_document(claims=NON_ASCII_PLACE), ensure_ascii=False).encode(encoding=TEXT_ENCODING)
)
CLAIMS_WITHOUT_MODE = bytes_case(data=record_bytes(document={FIELD_CLAIMS: CLAIMS_PLACE}))
WRONG_MODE_WITH_CLAIMS = team_case(claims=CLAIMS_PLACE, mode="No-Commit")
DUPLICATE_CLAIMS = object_case(
    members=(
        (FIELD_MODE, json.dumps(obj=MODE_NO_COMMIT)),
        (FIELD_CLAIMS, json.dumps(obj=SPACED_PLACE)),
        (FIELD_CLAIMS, json.dumps(obj=CLAIMS_PLACE)),
    )
)
MARKED_TEAM_RECORD = bytes_case(data=codecs.BOM_UTF8 + TEAM_RECORD.data)
NOT_UTF8_TEAM_RECORD = bytes_case(data=TEAM_RECORD.data + NOT_UTF8_BYTE)
UTF16_TEAM_RECORD = bytes_case(data=json.dumps(obj=TEAM_DOCUMENT).encode(encoding="utf-16"))
DEEP_AS_CLAIMS = nested_claims_case(nesting=ARRAY_NESTING, depth=DEEP_NESTING, placement=PLACEMENT_AS_CLAIMS)
DEEP_BESIDE_CLAIMS = nested_claims_case(nesting=OBJECT_NESTING, depth=DEEP_NESTING, placement=PLACEMENT_BESIDE_CLAIMS)
SHALLOW_BESIDE_CLAIMS = nested_claims_case(nesting=ARRAY_NESTING, depth=2, placement=PLACEMENT_BESIDE_CLAIMS)


# --- Issue #191 AC-4.2: the hooks' claims reader agrees with install_mode -------------------------------------------


def install_mode_claims_say(*, install_mode: ModuleType, layout: Layout) -> Tuple[Optional[str], str]:
    """What ``install_mode.read_claims`` answers for the record in ``layout``, read through the main checkout's
    ``Clone``: the place it returns, None where it returns None or raises ``ModeRecordError``; and how it answered, for
    the failure message."""
    read_claims = getattr(install_mode, NAME_READ_CLAIMS)
    refusal = getattr(install_mode, NAME_MODE_RECORD_ERROR)
    clone = getattr(install_mode, NAME_CLONE)(root=layout.main, common=layout.common)
    try:
        place = read_claims(clone=clone)
    except refusal as error:
        return None, f"raised {NAME_MODE_RECORD_ERROR}: {error}"
    return place, f"returned {place!r}"


@settings(deadline=None)
@given(case=CLAIMS_RECORD_CASES)
@example(case=TEAM_RECORD)
@example(case=NUMERIC_TEAM_RECORD)
@example(case=NESTED_GROUP_TEAM_RECORD)
@example(case=TEAM_WITHOUT_DISCLOSURE)
@example(case=COMMITTED_WITH_CLAIMS)
@example(case=VALID_NO_COMMIT)
@example(case=NO_RECORD)
@example(case=RECORD_DIRECTORY)
@example(case=NULL_CLAIMS)
@example(case=NUMBER_CLAIMS)
@example(case=LIST_CLAIMS)
@example(case=EMPTY_CLAIMS)
@example(case=ONE_PART_CLAIMS)
@example(case=EMPTY_PART_CLAIMS)
@example(case=TRAILING_SEPARATOR_CLAIMS)
@example(case=SPACED_CLAIMS)
@example(case=LINE_FEED_CLAIMS)
@example(case=NO_BREAK_SPACE_CLAIMS)
@example(case=NON_ASCII_DIGIT_CLAIMS)
@example(case=ESCAPED_NON_ASCII_CLAIMS)
@example(case=UNESCAPED_NON_ASCII_CLAIMS)
@example(case=CLAIMS_WITHOUT_MODE)
@example(case=WRONG_MODE_WITH_CLAIMS)
@example(case=DUPLICATE_CLAIMS)
@example(case=MARKED_TEAM_RECORD)
@example(case=NOT_UTF8_TEAM_RECORD)
@example(case=UTF16_TEAM_RECORD)
@example(case=DEEP_AS_CLAIMS)
@example(case=DEEP_BESIDE_CLAIMS)
@example(case=SHALLOW_BESIDE_CLAIMS)
def test_the_claims_reader_agrees_with_install_mode(agreement_layout: Layout, case: RecordCase) -> None:
    """Issue #191 AC-4.2, design C2: for any bytes of the mode record, and for no record, the hooks' claims reader
    ``hooklib.recorded_claims_place`` returns the place ``install_mode.read_claims`` returns, and None where that
    returns None or raises ``ModeRecordError``, from the main checkout and from a linked worktree that shares its
    common directory."""
    found = claims_readers()
    reader = getattr(found.hook_runtime, NAME_RECORDED_CLAIMS_PLACE)
    write_case(case=case, record=agreement_layout.record)

    expected, how = install_mode_claims_say(install_mode=found.install_mode, layout=agreement_layout)

    for place, project in agreement_layout.checkouts():
        answer = reader(project_dir=project)
        assert answer == expected, (
            f"the record {case!r}, read from {place}: install_mode.{NAME_READ_CLAIMS} {how}, but "
            f"hooklib.{NAME_RECORDED_CLAIMS_PLACE} returned {answer!r}"
        )


#: Each row: the record, the place the claims reader is given, and the claims place it returns there (design C2: the
#: `claims` member where the object's `mode` is either mode and the member is a claims place, else None).
CLAIMS_NO_PROCESS_ROWS: Tuple[Tuple[RecordCase, str, Optional[str]], ...] = (
    (TEAM_RECORD, PLACE_MAIN, CLAIMS_PLACE),
    (TEAM_RECORD, PLACE_LINKED, CLAIMS_PLACE),
    (NUMERIC_TEAM_RECORD, PLACE_MAIN, NUMERIC_PLACE),
    (NESTED_GROUP_TEAM_RECORD, PLACE_LINKED, NESTED_GROUP_PLACE),
    (COMMITTED_WITH_CLAIMS, PLACE_MAIN, CLAIMS_PLACE),
    (TEAM_RECORD, PLACE_PLAIN, None),
    (VALID_NO_COMMIT, PLACE_MAIN, None),
    (NULL_CLAIMS, PLACE_MAIN, None),
    (SPACED_CLAIMS, PLACE_LINKED, None),
    (CLAIMS_WITHOUT_MODE, PLACE_MAIN, None),
    (NO_RECORD, PLACE_MAIN, None),
    (NOT_UTF8_TEAM_RECORD, PLACE_MAIN, None),
    (RECORD_DIRECTORY, PLACE_MAIN, None),
)


def test_the_claims_reader_starts_no_process(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #191 AC-4.2: with every process starter of ``subprocess``, and ``os.system`` and ``os.popen``, replaced by
    a recorder, ``hooklib.recorded_claims_place`` answers the place of a team record (a path, a nested group path and a
    numeric id) from the main checkout and a linked worktree, and of a committed record holding one; and None for a
    directory with no ``.git``, a record with no ``claims`` member, a ``claims`` member that is null or holds a space,
    a record with no ``mode``, no record, a record that is not UTF-8 and a directory at the record's path; and nothing
    asked to start a process."""
    reader = claims_hook_reader()
    layout = build_layout(base=tmp_path)
    places = layout.places()
    recorder = StartRecorder()
    for name in SUBPROCESS_STARTERS:
        monkeypatch.setattr(target=subprocess, name=name, value=recorder.starter(name=f"subprocess.{name}"))
    for name in OS_STARTERS:
        monkeypatch.setattr(target=os, name=name, value=recorder.starter(name=f"os.{name}"))

    answers: List[Optional[str]] = []
    for case, place, _ in CLAIMS_NO_PROCESS_ROWS:
        write_case(case=case, record=layout.record)
        answers.append(reader(project_dir=places[place]))
    monkeypatch.undo()

    assert not recorder.started, f"hooklib.{NAME_RECORDED_CLAIMS_PLACE} asked to start a process: {recorder.started}"
    expected = [claims for _, _, claims in CLAIMS_NO_PROCESS_ROWS]
    shown = [(repr(case), place) for case, place, _ in CLAIMS_NO_PROCESS_ROWS]
    assert answers == expected, f"for {shown} the claims reader returned {answers}, not {expected}"


# --- Issue #191 UB-5: a claims member changes no mode or disclosure a reader reads ----------------------------------

#: UB-5: records as `install_mode.py set` writes them without `--claims`.
UNCHANGED_BASES: Tuple[Dict[str, str], ...] = (
    {FIELD_MODE: MODE_COMMITTED},
    {FIELD_MODE: MODE_NO_COMMIT},
    {FIELD_MODE: MODE_NO_COMMIT, FIELD_DISCLOSURE: DISCLOSURE_REQUIRED},
    {FIELD_MODE: MODE_NO_COMMIT, FIELD_DISCLOSURE: DISCLOSURE_NOT_REQUIRED},
)
#: UB-5: a `claims` member of every kind: claims places, texts that are none, JSON null, a number and a list.
UNCHANGED_CLAIMS: Tuple[object, ...] = (
    CLAIMS_PLACE,
    NUMERIC_PLACE,
    NESTED_GROUP_PLACE,
    SPACED_PLACE,
    "",
    None,
    int(NUMERIC_PLACE),
    [CLAIMS_PLACE],
)


def mode_answers(*, layout: Layout) -> Dict[str, object]:
    """What each reader UB-5 names answers for the record in ``layout``: ``install_mode.read_mode`` and
    ``read_disclosure`` through the main checkout's ``Clone``, ``setup_hooks.recorded_mode`` and both git hooks'
    ``recorded_mode`` with the common directory, and ``hooklib.recorded_install_mode`` with the main checkout. Each
    module is checked for the names it is read by first."""
    install_mode = load_install_mode()
    setup_hooks = load_setup_hooks()
    pre_commit = load_pre_commit_hook()
    pre_push = load_git_hook()
    lib = load_hooklib()
    require(module=install_mode, names=(NAME_READ_MODE, NAME_READ_DISCLOSURE, NAME_CLONE), what="install_mode.py")
    require(module=setup_hooks, names=(NAME_RECORDED_MODE,), what="setup_hooks.py")
    require(module=pre_commit, names=(NAME_RECORDED_MODE,), what="the pre-commit hook program")
    require(module=pre_push, names=(NAME_RECORDED_MODE,), what="the pre-push hook program")
    require(module=lib, names=(NAME_RECORDED_INSTALL_MODE,), what="hooklib (design C1)")
    clone = getattr(install_mode, NAME_CLONE)(root=layout.main, common=layout.common)
    return {
        READER_READ_MODE: getattr(install_mode, NAME_READ_MODE)(clone=clone),
        READER_READ_DISCLOSURE: getattr(install_mode, NAME_READ_DISCLOSURE)(clone=clone),
        READER_SETUP_HOOKS: getattr(setup_hooks, NAME_RECORDED_MODE)(common=layout.common),
        READER_PRE_COMMIT_HOOK: getattr(pre_commit, NAME_RECORDED_MODE)(common=layout.common),
        READER_GIT_HOOK: getattr(pre_push, NAME_RECORDED_MODE)(common=layout.common),
        READER_HOOKLIB_MODE: getattr(lib, NAME_RECORDED_INSTALL_MODE)(project_dir=layout.main),
    }


@pytest.mark.parametrize(argnames="claims", argvalues=UNCHANGED_CLAIMS)
@pytest.mark.parametrize(argnames="base", argvalues=UNCHANGED_BASES)
def test_a_claims_member_changes_no_mode(base: Dict[str, str], claims: object, tmp_path: Path) -> None:
    """Issue #191 UB-5: a record read without a ``claims`` member and then with one (after its other members, as
    ``set --claims`` writes it) gives the same answers in ``install_mode.read_mode``, ``install_mode.read_disclosure``,
    ``setup_hooks.recorded_mode``, the git hooks' ``recorded_mode`` and ``hooklib.recorded_install_mode``: the
    record's mode, and its disclosure answer or ``unasked``. Each reads its own member and ignores ``claims``."""
    layout = build_layout(base=tmp_path)
    mode = base[FIELD_MODE]
    expected: Dict[str, object] = {
        READER_READ_MODE: mode,
        READER_READ_DISCLOSURE: base.get(FIELD_DISCLOSURE, STATE_UNASKED),
        READER_SETUP_HOOKS: mode,
        READER_PRE_COMMIT_HOOK: mode,
        READER_GIT_HOOK: mode,
        READER_HOOKLIB_MODE: mode,
    }
    write_case(case=bytes_case(data=record_bytes(document=base)), record=layout.record)
    without = mode_answers(layout=layout)
    document = {**base, FIELD_CLAIMS: claims}
    write_case(case=bytes_case(data=record_bytes(document=document)), record=layout.record)

    answers = mode_answers(layout=layout)

    assert without == expected, f"the record {base} reads {without}, not {expected}"
    assert answers == without, f"the record {document} reads {answers}, not {without} as {base} reads"


# --- Issue #186: the root record (issue #182 design D1) and the companion checkout it names ---------------------------

#: Issue #182 design D1: the root record, beside the mode record in the git common directory, and its one member.
ROOT_RECORD_FILE_NAME = "framework-root.json"
FIELD_ROOT = "root"
ROOT_OPENING = "{"
ROOT_COLON = ":"
ROOT_CLOSING = "}"
COMPANION_AGREEMENT_DIR_NAME = "companion-agreement"
COMPANION_DIR_NAME = "companion"
COMPANION_FILE_NAME = "a-file"
MISSING_DIR_NAME = "missing"
#: Stands for the companion checkout's POSIX path in a root record's bytes: each is replaced when the record is written.
COMPANION_PLACEHOLDER = "<companion>"
ROOT_VALUE_COMPANION = COMPANION_PLACEHOLDER
ROOT_VALUE_MISSING = f"{COMPANION_PLACEHOLDER}/{MISSING_DIR_NAME}"
ROOT_VALUE_FILE = f"{COMPANION_PLACEHOLDER}/{COMPANION_FILE_NAME}"
ROOT_VALUE_PERIOD_ENDED = f"{COMPANION_PLACEHOLDER}."
ROOT_VALUE_PARENT_PART = f"{COMPANION_PLACEHOLDER}/.."
ROOT_VALUE_RELATIVE = COMPANION_DIR_NAME
#: The values a drawn root record names: the companion checkout, it with a trailing `/`, a missing directory and a file
#: under it, a part ending in a period or a space, a `.` and a `..` part, a relative path and an empty one.
ROOT_VALUES: Tuple[str, ...] = (
    ROOT_VALUE_COMPANION,
    f"{COMPANION_PLACEHOLDER}/",
    ROOT_VALUE_MISSING,
    ROOT_VALUE_FILE,
    ROOT_VALUE_PERIOD_ENDED,
    f"{COMPANION_PLACEHOLDER} ",
    f"{COMPANION_PLACEHOLDER}/.",
    ROOT_VALUE_PARENT_PART,
    ROOT_VALUE_RELATIVE,
    "",
)
#: Drawn before and after each token of a drawn root record: nothing, spaces (which the grammar strips), line ends
#: (which it removes), and a tab, a vertical tab and a byte-order mark (none of them printable ASCII).
ROOT_PADDINGS: Tuple[str, ...] = ("", " ", "  ", LINE_FEED, "\r\n", "\t", "\x0b", "\ufeff")
#: Before `{`, the member, `:`, the value and `}`, and after `}`.
ROOT_PADDING_SLOTS = 6
NO_ROOT_PADDING: Tuple[str, ...] = ("",) * ROOT_PADDING_SLOTS


@dataclass(frozen=True)
class CompanionLayout:
    """A layout (``build_layout``) and, beside its directories, the companion checkout a root record names: a
    directory holding one file."""

    layout: Layout
    companion: Path

    @property
    def root_record(self) -> Path:
        return self.layout.common / ROOT_RECORD_FILE_NAME


@dataclass(frozen=True)
class CompanionRow:
    """One row of the companion-mode reader's table: the mode record, the root record, the place and the host the
    reader is given (None: the default host), and what it answers there."""

    mode_record: RecordCase
    root_record: RecordCase
    place: str
    answer: bool
    host: Optional[str] = None

    def shown(self) -> str:
        host = "the default host" if self.host is None else self.host
        return f"{self.mode_record!r} and {self.root_record!r} from {self.place} with {host}"


def build_companion_layout(*, base: Path) -> CompanionLayout:
    """``build_layout`` under ``base``, and the companion checkout beside its directories."""
    layout = build_layout(base=base)
    companion = base / COMPANION_DIR_NAME
    companion.mkdir()
    write_text(path=companion / COMPANION_FILE_NAME, text=LINE_FEED)
    return CompanionLayout(layout=layout, companion=companion)


@pytest.fixture(scope="module")
def companion_layout(tmp_path_factory: pytest.TempPathFactory) -> CompanionLayout:
    """One companion layout, built once per module: each example rewrites both records."""
    return build_companion_layout(base=tmp_path_factory.mktemp(basename=COMPANION_AGREEMENT_DIR_NAME))


def write_root_case(*, case: RecordCase, site: CompanionLayout) -> None:
    """The root record's path made to hold ``case``, each ``COMPANION_PLACEHOLDER`` in its bytes replaced by the
    companion checkout's POSIX path."""
    companion = site.companion.as_posix().encode(encoding=TEXT_ENCODING)
    data = case.data.replace(COMPANION_PLACEHOLDER.encode(encoding=TEXT_ENCODING), companion)
    write_case(case=RecordCase(kind=case.kind, data=data, recipe=case.recipe), record=site.root_record)


def bind_record_case(*, value: str) -> RecordCase:
    """The root record ``companion bind`` writes naming ``value`` (``framework_settings._root_record_data``):
    ``json.dumps({"root": value})`` and a line feed."""
    return bytes_case(data=(json.dumps(obj={FIELD_ROOT: value}) + LINE_FEED).encode(encoding=TEXT_ENCODING))


def root_record_bytes(*, value: str, paddings: Sequence[str]) -> bytes:
    """A root record naming ``value``, as UTF-8: the tokens ``{``, the member, ``:``, the value as JSON and ``}``, each
    after its padding of ``paddings``, and the last padding after ``}``."""
    tokens = (ROOT_OPENING, json.dumps(obj=FIELD_ROOT), ROOT_COLON, json.dumps(obj=value), ROOT_CLOSING)
    text = "".join(f"{padding}{token}" for padding, token in zip(paddings, tokens)) + paddings[len(tokens)]
    return text.encode(encoding=TEXT_ENCODING)


BOUND_ROOT = bind_record_case(value=ROOT_VALUE_COMPANION)
MISSING_ROOT = bind_record_case(value=ROOT_VALUE_MISSING)
FILE_ROOT = bind_record_case(value=ROOT_VALUE_FILE)
PERIOD_ENDED_ROOT = bind_record_case(value=ROOT_VALUE_PERIOD_ENDED)
PARENT_PART_ROOT = bind_record_case(value=ROOT_VALUE_PARENT_PART)
RELATIVE_ROOT = bind_record_case(value=ROOT_VALUE_RELATIVE)
UNPADDED_BOUND_ROOT = bytes_case(data=root_record_bytes(value=ROOT_VALUE_COMPANION, paddings=NO_ROOT_PADDING))
SPACED_BOUND_ROOT = bytes_case(
    data=root_record_bytes(value=ROOT_VALUE_COMPANION, paddings=(" ", " ", " ", " ", " ", "\r\n"))
)
TAB_BEFORE_BOUND_ROOT = bytes_case(
    data=root_record_bytes(value=ROOT_VALUE_COMPANION, paddings=("\t", "", "", "", "", ""))
)
MARKED_BOUND_ROOT = bytes_case(data=codecs.BOM_UTF8 + BOUND_ROOT.data)
EXTRA_MEMBER_ROOT = bytes_case(
    data=json.dumps(obj={FIELD_ROOT: ROOT_VALUE_COMPANION, FIELD_MODE: MODE_NO_COMMIT}).encode(encoding=TEXT_ENCODING)
)


@st.composite
def root_records(draw: st.DrawFn) -> RecordCase:
    """A root record naming a drawn ``ROOT_VALUES`` value, a drawn ``ROOT_PADDINGS`` padding before each token and
    after the last."""
    value = draw(st.sampled_from(elements=ROOT_VALUES))
    paddings = draw(st.tuples(*(st.sampled_from(elements=ROOT_PADDINGS) for _ in range(ROOT_PADDING_SLOTS))))
    return bytes_case(data=root_record_bytes(value=value, paddings=paddings))


@st.composite
def mutated_root_records(draw: st.DrawFn) -> RecordCase:
    """The root record ``companion bind`` writes naming the companion checkout, a drawn span of it (the placeholder
    among its bytes) replaced by drawn bytes: an insertion, a deletion or a replacement."""
    base = BOUND_ROOT.data
    start = draw(st.integers(min_value=0, max_value=len(base)))
    end = draw(st.integers(min_value=start, max_value=len(base)))
    piece = draw(st.binary(max_size=PIECE_MAX_SIZE))
    return bytes_case(data=base[:start] + piece + base[end:])


#: Every root record the companion property draws: absent, a directory at its path, the bound record, drawn records,
#: the bound record mutated, and arbitrary bytes.
ROOT_RECORD_CASES = st.one_of(
    root_records(),
    mutated_root_records(),
    st.builds(bytes_case, data=st.binary(max_size=BINARY_MAX_SIZE)),
    st.sampled_from(elements=(BOUND_ROOT, NO_RECORD, RECORD_DIRECTORY)),
)
#: No-commit records, with and without a disclosure answer and a claims place (AC-5.1: whatever claims place the mode
#: record holds).
NO_COMMIT_MODE_RECORDS: Tuple[RecordCase, ...] = (
    VALID_NO_COMMIT,
    WITH_DISCLOSURE,
    TEAM_RECORD,
    TEAM_WITHOUT_DISCLOSURE,
    NUMERIC_TEAM_RECORD,
)
#: Every mode record the companion property draws: those, and every record the claims property draws (and so every
#: record the mode property draws, no record among them).
COMPANION_MODE_RECORD_CASES = st.one_of(st.sampled_from(elements=NO_COMMIT_MODE_RECORDS), CLAIMS_RECORD_CASES)


# --- Issue #186 AC-4.2, AC-5.1: the hooks' companion-mode reader agrees with install_mode ----------------------------


def install_mode_binds(*, install_mode: ModuleType, checkout: Path, common: Path) -> Tuple[bool, str]:
    """Whether ``install_mode.bound_companion`` answers a path for the ``Clone`` of ``checkout`` and ``common``: True
    where it returns a path, False where it returns None or raises ``ModeRecordError`` or ``CompanionRecordError``;
    and how it answered, for the failure message. An answer that is neither a path nor None fails here."""
    bound_companion = getattr(install_mode, NAME_BOUND_COMPANION)
    refusals = (getattr(install_mode, NAME_MODE_RECORD_ERROR), getattr(install_mode, NAME_COMPANION_RECORD_ERROR))
    clone = getattr(install_mode, NAME_CLONE)(root=checkout, common=common)
    try:
        companion = bound_companion(clone=clone)
    except refusals as error:
        return False, f"raised {type(error).__name__}: {error}"
    assert companion is None or isinstance(companion, Path), (
        f"install_mode.{NAME_BOUND_COMPANION} returned {companion!r}, neither a path nor None"
    )
    return companion is not None, f"returned {companion!r}"


@settings(deadline=None)
@given(mode_case=COMPANION_MODE_RECORD_CASES, root_case=ROOT_RECORD_CASES)
@example(mode_case=VALID_NO_COMMIT, root_case=BOUND_ROOT)
@example(mode_case=WITH_DISCLOSURE, root_case=BOUND_ROOT)
@example(mode_case=TEAM_RECORD, root_case=BOUND_ROOT)
@example(mode_case=NUMERIC_TEAM_RECORD, root_case=BOUND_ROOT)
@example(mode_case=VALID_NO_COMMIT, root_case=UNPADDED_BOUND_ROOT)
@example(mode_case=VALID_NO_COMMIT, root_case=SPACED_BOUND_ROOT)
@example(mode_case=VALID_COMMITTED, root_case=BOUND_ROOT)
@example(mode_case=COMMITTED_WITH_CLAIMS, root_case=BOUND_ROOT)
@example(mode_case=NO_RECORD, root_case=BOUND_ROOT)
@example(mode_case=RECORD_DIRECTORY, root_case=BOUND_ROOT)
@example(mode_case=NOT_UTF8, root_case=BOUND_ROOT)
@example(mode_case=WRONG_CASE_MODE, root_case=BOUND_ROOT)
@example(mode_case=MARKED_NO_COMMIT, root_case=BOUND_ROOT)
@example(mode_case=DEEP_BESIDE_NO_COMMIT, root_case=BOUND_ROOT)
@example(mode_case=NULL_CLAIMS, root_case=BOUND_ROOT)
@example(mode_case=VALID_NO_COMMIT, root_case=NO_RECORD)
@example(mode_case=VALID_NO_COMMIT, root_case=RECORD_DIRECTORY)
@example(mode_case=VALID_NO_COMMIT, root_case=MISSING_ROOT)
@example(mode_case=VALID_NO_COMMIT, root_case=FILE_ROOT)
@example(mode_case=VALID_NO_COMMIT, root_case=PERIOD_ENDED_ROOT)
@example(mode_case=VALID_NO_COMMIT, root_case=PARENT_PART_ROOT)
@example(mode_case=VALID_NO_COMMIT, root_case=RELATIVE_ROOT)
@example(mode_case=VALID_NO_COMMIT, root_case=TAB_BEFORE_BOUND_ROOT)
@example(mode_case=VALID_NO_COMMIT, root_case=MARKED_BOUND_ROOT)
@example(mode_case=VALID_NO_COMMIT, root_case=EXTRA_MEMBER_ROOT)
@example(mode_case=VALID_COMMITTED, root_case=RECORD_DIRECTORY)
@example(mode_case=NOT_UTF8, root_case=MISSING_ROOT)
def test_the_companion_mode_reader_agrees_with_install_mode(
    companion_layout: CompanionLayout, mode_case: RecordCase, root_case: RecordCase
) -> None:
    """Issue #186 AC-4.2, AC-5.1, design C1 and C2: for any bytes of the mode record and of the root record, and for
    either absent or a directory at its path, ``hooklib.companion_mode`` is True exactly where
    ``install_mode.bound_companion`` answers a path, and False where that answers None or raises ``ModeRecordError``
    or ``CompanionRecordError``, from the main checkout and from a linked worktree that shares its common directory."""
    found = companion_readers()
    reader = getattr(found.hook_runtime, NAME_COMPANION_MODE)
    layout = companion_layout.layout
    write_case(case=mode_case, record=layout.record)
    write_root_case(case=root_case, site=companion_layout)

    for place, project in layout.checkouts():
        expected, how = install_mode_binds(install_mode=found.install_mode, checkout=project, common=layout.common)
        answer = reader(project_dir=project)
        assert answer is expected, (
            f"the mode record {mode_case!r} beside the root record {root_case!r}, read from {place}: "
            f"install_mode.{NAME_BOUND_COMPANION} {how}, but hooklib.{NAME_COMPANION_MODE} returned {answer!r}"
        )


#: Each row, by design C2: True for a no-commit record beside a root record naming the companion checkout, read from a
#: checkout of the clone with the Claude host; False for every other row.
COMPANION_NO_PROCESS_ROWS: Tuple[CompanionRow, ...] = (
    CompanionRow(mode_record=VALID_NO_COMMIT, root_record=BOUND_ROOT, place=PLACE_MAIN, answer=True),
    CompanionRow(mode_record=VALID_NO_COMMIT, root_record=BOUND_ROOT, place=PLACE_LINKED, answer=True),
    CompanionRow(mode_record=TEAM_RECORD, root_record=BOUND_ROOT, place=PLACE_LINKED, answer=True),
    CompanionRow(
        mode_record=VALID_NO_COMMIT, root_record=BOUND_ROOT, place=PLACE_MAIN, answer=True, host=NAME_CLAUDE_HOST
    ),
    CompanionRow(
        mode_record=VALID_NO_COMMIT, root_record=BOUND_ROOT, place=PLACE_MAIN, answer=False, host=NAME_KIRO_HOST
    ),
    CompanionRow(mode_record=VALID_NO_COMMIT, root_record=BOUND_ROOT, place=PLACE_PLAIN, answer=False),
    CompanionRow(mode_record=VALID_COMMITTED, root_record=BOUND_ROOT, place=PLACE_MAIN, answer=False),
    CompanionRow(mode_record=NO_RECORD, root_record=BOUND_ROOT, place=PLACE_MAIN, answer=False),
    CompanionRow(mode_record=NOT_UTF8, root_record=BOUND_ROOT, place=PLACE_MAIN, answer=False),
    CompanionRow(mode_record=RECORD_DIRECTORY, root_record=BOUND_ROOT, place=PLACE_MAIN, answer=False),
    CompanionRow(mode_record=VALID_NO_COMMIT, root_record=NO_RECORD, place=PLACE_MAIN, answer=False),
    CompanionRow(mode_record=TEAM_RECORD, root_record=MISSING_ROOT, place=PLACE_LINKED, answer=False),
    CompanionRow(mode_record=VALID_NO_COMMIT, root_record=RECORD_DIRECTORY, place=PLACE_MAIN, answer=False),
)


def test_the_companion_mode_reader_starts_no_process(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #186 AC-5.1, design C2: with every process starter of ``subprocess``, and ``os.system`` and ``os.popen``,
    replaced by a recorder, ``hooklib.companion_mode`` answers True for a no-commit record, with and without a claims
    place, beside a root record naming the companion checkout, from the main checkout and a linked worktree, with the
    default host and with ``CLAUDE``; and False with ``KIRO``, for a directory with no ``.git``, a committed record, no
    mode record, one that is not UTF-8 or a directory, no root record, one naming a missing directory and a directory
    at its path; and nothing asked to start a process."""
    lib = companion_hook_runtime()
    reader = getattr(lib, NAME_COMPANION_MODE)
    site = build_companion_layout(base=tmp_path)
    places = site.layout.places()
    recorder = StartRecorder()
    for name in SUBPROCESS_STARTERS:
        monkeypatch.setattr(target=subprocess, name=name, value=recorder.starter(name=f"subprocess.{name}"))
    for name in OS_STARTERS:
        monkeypatch.setattr(target=os, name=name, value=recorder.starter(name=f"os.{name}"))

    answers: List[object] = []
    for row in COMPANION_NO_PROCESS_ROWS:
        write_case(case=row.mode_record, record=site.layout.record)
        write_root_case(case=row.root_record, site=site)
        project = places[row.place]
        if row.host is None:
            answers.append(reader(project_dir=project))
        else:
            answers.append(reader(project_dir=project, host=getattr(lib, row.host)))
    monkeypatch.undo()

    assert not recorder.started, f"hooklib.{NAME_COMPANION_MODE} asked to start a process: {recorder.started}"
    expected = [row.answer for row in COMPANION_NO_PROCESS_ROWS]
    shown = [row.shown() for row in COMPANION_NO_PROCESS_ROWS]
    assert answers == expected, f"for {shown} the companion-mode reader returned {answers}, not {expected}"
