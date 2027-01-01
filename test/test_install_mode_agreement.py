"""The hooks' mode reader agrees with ``install_mode`` on every record (issue #172, AC-2.2, UB-4; design C1, C2).

One file, ``framework-install-mode.json`` in a clone's git common directory, records the install mode (issue #177). The
scripts read it with ``install_mode._recorded_mode``; design C1 gives the hook runtime a reader of its own,
``hooklib.recorded_install_mode(project_dir)``, which finds the common directory without starting git
(``_git_common_dir_noexec``) and never raises. This module holds the two to the same answers:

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

The layout is built by hand in the form git writes it, so no git runs: a main checkout whose ``.git`` directory is the
common directory, a linked worktree whose ``.git`` file names ``<common>/worktrees/linked``, whose ``commondir`` names
``../..``, and a directory with no ``.git``. The property builds it once per module (``agreement_layout``,
module-scoped), because Hypothesis refuses a function-scoped fixture such as ``tmp_path`` in the signature of a
``@given`` test; each example rewrites the record.

Loading, once per process, each module under a ``sys.modules`` name of its own registered before it runs (their
dataclasses need the entry), ``sys.dont_write_bytecode`` set while it loads: ``src/hooks/hooklib.py`` and
``src/payload/scripts/setup_hooks.py`` by path, as ``test/test_framework_root_agreement.py`` ``load_hooklib`` loads the
library; ``src/payload/scripts/install_mode.py`` by path with ``sys.path`` and the ``sys.modules`` entries of its three
siblings restored after, as ``test/test_git_hooks.py`` ``load_install_mode`` loads it; ``templates/githooks/pre-push``
with ``importlib.machinery.SourceFileLoader`` (it has no ``.py`` suffix), as ``test/test_git_hooks.py``
``load_program`` loads the hook program. A name a row reads is asserted with ``hasattr`` first, so before design C1 is
built a row fails on an assertion, never on collection or an ``AttributeError``.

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

# --- Loading the readers --------------------------------------------------------------------------------------------

HOOKLIB_MODULE = "install_mode_agreement_hooklib"
INSTALL_MODE_MODULE = "install_mode_agreement_install_mode"
SETUP_HOOKS_MODULE = "install_mode_agreement_setup_hooks"
GIT_HOOK_MODULE = "install_mode_agreement_pre_push"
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
#: Each copy design C1 adds to `hooklib`, and the `install_mode` constant it copies.
COPIED_CONSTANTS = (
    (NAME_HOOKLIB_RECORD_FILENAME, NAME_RECORD_FILENAME),
    (NAME_HOOKLIB_FIELD, NAME_FIELD_MODE),
    (NAME_HOOKLIB_MODES, NAME_MODES),
    (NAME_HOOKLIB_NO_COMMIT, NAME_MODE_NO_COMMIT),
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
#: This module's own copies, which its rows write, by the `install_mode` constant each equals.
OWN_COPIES = (
    (NAME_RECORD_FILENAME, RECORD_FILE_NAME),
    (NAME_FIELD_MODE, FIELD_MODE),
    (NAME_MODES, MODES),
    (NAME_MODE_NO_COMMIT, MODE_NO_COMMIT),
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


@functools.lru_cache(maxsize=1)
def load_git_hook() -> ModuleType:
    """The hook program ``templates/githooks/pre-push``, loaded in process with ``SourceFileLoader`` (it has no
    ``.py`` suffix) once per process under a name of its own."""
    assert GIT_HOOK_PATH.is_file(), f"{GIT_HOOK_PATH} does not exist"
    loader = importlib.machinery.SourceFileLoader(fullname=GIT_HOOK_MODULE, path=str(GIT_HOOK_PATH))
    spec = importlib.util.spec_from_loader(name=GIT_HOOK_MODULE, loader=loader)
    return load_registered(name=GIT_HOOK_MODULE, spec=spec, path=GIT_HOOK_PATH)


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
    """AC-2.2, design C1: hooklib's copies of ``install_mode``'s ``RECORD_FILENAME``, ``FIELD_MODE``, ``MODES`` and
    ``MODE_NO_COMMIT`` equal their sources, and the sources equal this module's own copies, which its rows write."""
    lib = load_hooklib()
    install_mode = load_install_mode()
    require(module=lib, names=[copy for copy, _ in COPIED_CONSTANTS], what="hooklib (design C1)")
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
