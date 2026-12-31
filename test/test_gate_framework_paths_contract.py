"""The framework paths gate against the lock file it reads (issue #170, ``tasks.md`` tasks 1.6 and 2.4; AC-8.5;
design D12 "The lock", § Testing Strategy "The gate" and § Correctness Properties AC-8.5).

``src/hooks/gate_framework_paths.py`` judges a write tool call by the lock of the worktree that holds the target,
``config/framework-lock.json``, read with ``json``. It allows the call when it cannot read that file as a UTF-8 JSON
object: not UTF-8, not JSON, nested too deep for ``json``, or not an object (D12). The test
``test_unreadable_lock_is_allowed`` is the Correctness Properties AC-8.5 property, run by Hypothesis over the lock
file's bytes: for any bytes the gate's ``run`` never raises, and for bytes that do not parse as a UTF-8 JSON object it
allows the call (exit 0).

Each example has two worktrees whose ``.git/HEAD`` names the branch ``main`` and which hold the target
``scripts/run_tests.py`` of a Claude Code ``Write``. In the first, each lock of ``BLOCKING_LOCKS`` is a readable lock
that records the target with no class or with the class ``managed``, and the test asserts the gate refuses the call
(AC-8.3, exit 2). This shows that a worktree built this way makes the gate read its lock, so the allowance asserted in
the second worktree, which holds the drawn bytes, is the gate's answer to those bytes and not a world in which the gate
never reads the lock. The drawn bytes are arbitrary bytes and near misses of the two readable locks: truncated, one byte
replaced, bytes inserted, re-encoded as UTF-16 or UTF-32, wrapped in a JSON value that is not an object, and objects
whose ``files`` and ``classes`` members take any JSON value. The oracle is this module's
``_parses_as_utf8_json_object``, which uses the standard library's strict UTF-8 decoder and ``json.loads``. It drops a
leading UTF-8 signature, so a lock that starts with one counts as readable. A gate may read such a lock either way, and
the test asserts no allowance for it.

The gate is loaded by path in the test body, the way ``test/test_kiro_hook_commands.py`` loads ``kiro_hooks.py``.
``src/hooks/`` goes first on ``sys.path``, and the ``gate_framework_paths``, ``hooks`` and ``hooklib`` entries of
``sys.modules`` are taken out for the example and put back after it. So the gate and its ``hooklib`` are the product
copies, and an installed copy another test loaded is neither used here nor replaced. Until the gate is written, the test
fails on the assertion that names its file. Each example's worktrees are directories of the session-scoped
``tmp_path_factory``, because Hypothesis refuses a function-scoped fixture such as ``tmp_path`` in a ``@given`` test.

Hooks cannot import the installer, so the gate keeps its own copies of the lock's names (D12 "The lock"). The test
``test_gate_names_the_lock_fields_the_engine_writes`` pins each to the engine's: the gate's ``LOCK_RELATIVE``,
``FIELD_FILES`` and ``FIELD_CLASSES`` equal ``lock.LOCK_PATH``, ``lock.FIELD_FILES`` and ``lock.FIELD_CLASSES``, its
``CLASS_MANAGED`` equals ``ownership.CLASS_MANAGED``, and its ``UPDATE_BRANCH_PREFIX`` equals ``project.BRANCH_PREFIX``.
A name the engine renames and the gate does not would make the gate read a lock the engine no longer writes. The
shared ``src/payload/test/framework_installer_fixtures.py`` is loaded by path at import, as
``test/test_framework_install_layout.py`` loads it, and the engine is loaded by ``load_installer(monkeypatch=...)`` in
the test's own body, inside its ``pytest.MonkeyPatch.context()``. The test asserts that every name it compares is
defined, in the gate and in the engine, before it compares any, so while task 2.5 has not written
``lock.FIELD_CLASSES`` it fails on that assertion.

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project. The shipped
tests of the gate are in ``src/hooks/tests/test_gate_framework_paths.py``.

Run: ``python scripts/run_tests.py test/test_gate_framework_paths_contract.py`` (no git process, no network).
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Tuple

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
HOOKS_DIR = ROOT / "src" / "hooks"
FIXTURES_PATH = ROOT / "src" / "payload" / "test" / "framework_installer_fixtures.py"
FIXTURES_MODULE = "framework_installer_fixtures"


def _load_fixtures() -> ModuleType:
    """The shared fixtures, loaded by path once per process; ``sys.modules`` holds them for their dataclasses."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == FIXTURES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = _load_fixtures()

# --- The gate, loaded by path (design D12, § Testing Strategy "The gate") ------------------------------------------
GATE_MODULE = "gate_framework_paths"
GATE_PATH = HOOKS_DIR / f"{GATE_MODULE}.py"
GATE_NAME = GATE_PATH.relative_to(ROOT).as_posix()
GATE_MISSING = f"{GATE_NAME} does not exist: the framework paths gate is not written yet (issue #170, task 1.14)"
HOOKLIB_MODULE = "hooklib"
HOOKLIB_PATH = HOOKS_DIR / f"{HOOKLIB_MODULE}.py"
#: The modules loading the gate brings into sys.modules, swapped out for each example and restored after it.
HOOK_MODULES = (GATE_MODULE, "hooks", HOOKLIB_MODULE)
NAME_RUN = "run"
ATTRIBUTE_FILE = "__file__"

# --- The worktree that holds the target (design D12 "The containing worktree", "The branch") -----------------------
GIT_DIRNAME = ".git"
HEAD_NAME = "HEAD"
#: A HEAD naming the branch `main` as git writes it, LF-terminated: not an update branch (AC-8.3).
HEAD_ON_MAIN = b"ref: refs/heads/main\n"
LOCK_RELATIVE = "config/framework-lock.json"
TARGET = "scripts/run_tests.py"
TARGET_SOURCE = "src/payload/scripts/run_tests.py"
INSTALLED_CONTENT = b"# the installed copy\n"
REFUSING_BASENAME = "refusing-worktree"
DRAWN_BASENAME = "drawn-worktree"

# --- The lock's members, as design D1 and D12 name them --------------------------------------------------------------
FIELD_FILES = "files"
FIELD_CLASSES = "classes"
FIELD_FORMAT = "format"
FIELD_RELEASE_TAG = "release_tag"
FIELD_GROUPS = "groups"
FIELD_LEFT_TO_MERGE = "left_to_merge"
CLASS_MANAGED = "managed"
LOCK_FORMAT = 1
RELEASE_TAG = "v2026.11.26"
JSON_INDENT = 2
LINE_END = "\n"
TEXT_ENCODING = "utf-8"
#: The oracle's decoder: strict UTF-8 that drops one leading UTF-8 signature.
SIGNED_UTF8 = "utf-8-sig"

# --- The write tool call (a Claude Code PreToolUse payload) ----------------------------------------------------------
KEY_TOOL_NAME = "tool_name"
KEY_TOOL_INPUT = "tool_input"
KEY_FILE_PATH = "file_path"
KEY_CONTENT = "content"
KEY_CWD = "cwd"
TOOL_WRITE = "Write"
WRITTEN_CONTENT = "# a hand edit\n"
#: A gate's exits: 0 allows the call, 2 blocks it (`hooklib.Decision`).
ALLOW_EXIT = 0
BLOCK_EXIT = 2

# --- How the drawn bytes are made -------------------------------------------------------------------------------------
#: Encodings of a lock's text that are not the UTF-8 the gate reads (D12).
OTHER_ENCODINGS = ("utf-16", "utf-16-le", "utf-16-be", "utf-32")
ARRAY_OPEN = "["
ARRAY_CLOSE = "]"
#: A nesting deeper than `json` decodes: it raises `RecursionError`, which D12 names.
DEEP_NESTING = 100_000
INSERTED_MAX = 8
CONTAINER_MAX = 4
JSON_LEAVES = 12
BYTE_MAX = 255
#: Examples of the property: each writes three small lock files and runs the gate three times, with no process.
LOCK_EXAMPLES = 100


# --- The readable locks the gate refuses under (AC-8.3) -------------------------------------------------------------


def _utf8_json(value: Any) -> bytes:
    """``value`` as a JSON document in UTF-8 (``json.dumps``' ASCII form)."""
    return json.dumps(obj=value).encode(encoding=TEXT_ENCODING)


def _lock_text(*, members: Dict[str, Any]) -> str:
    """A lock's text as the engine renders one: ``json.dumps(sort_keys=True, indent=2)`` of its members, plus LF."""
    return json.dumps(obj=members, sort_keys=True, indent=JSON_INDENT) + LINE_END


def _in_array(text: str) -> str:
    """The JSON array whose one item is the document ``text``: valid JSON, not an object."""
    return ARRAY_OPEN + text + ARRAY_CLOSE


def _as_string(text: str) -> str:
    """The JSON string whose value is ``text``: valid JSON, not an object."""
    return json.dumps(obj=text)


LOCK_MEMBERS: Dict[str, Any] = {
    FIELD_FILES: {TARGET: TARGET_SOURCE},
    FIELD_FORMAT: LOCK_FORMAT,
    FIELD_GROUPS: [],
    FIELD_LEFT_TO_MERGE: [],
    FIELD_RELEASE_TAG: RELEASE_TAG,
}
#: A lock that records the target with no class, and one that records it with the class `managed`.
LOCK_TEXT_NO_CLASS = _lock_text(members=LOCK_MEMBERS)
LOCK_TEXT_MANAGED = _lock_text(members={**LOCK_MEMBERS, FIELD_CLASSES: {TARGET: CLASS_MANAGED}})
BLOCKING_TEXTS = (LOCK_TEXT_NO_CLASS, LOCK_TEXT_MANAGED)
LOCK_NO_CLASS = LOCK_TEXT_NO_CLASS.encode(encoding=TEXT_ENCODING)
LOCK_MANAGED = LOCK_TEXT_MANAGED.encode(encoding=TEXT_ENCODING)
BLOCKING_LOCKS = (LOCK_NO_CLASS, LOCK_MANAGED)

# --- The explicit examples: locks the gate cannot read, and objects of odd shape ------------------------------------
#: A byte that is never part of UTF-8.
INVALID_BYTE = b"\xff"
UNDERSCORE = b"_"
TARGET_BYTES = TARGET.encode(encoding=TEXT_ENCODING)
RELEASE_TAG_BYTES = RELEASE_TAG.encode(encoding=TEXT_ENCODING)
#: The target with a byte that is not UTF-8 after its `_`: a decoder that drops the byte reads the target back.
TARGET_WITH_INVALID_BYTE = TARGET_BYTES.replace(UNDERSCORE, UNDERSCORE + INVALID_BYTE, 1)  # positional-only
CLOSING = b"}\n"
EMPTY_LOCK = b""
UNCLOSED_LOCK = LOCK_NO_CLASS[: -len(CLOSING)]
#: Both recorded paths carry the invalid byte: dropped, they are the target again.
INVALID_PATH_LOCK = LOCK_MANAGED.replace(TARGET_BYTES, TARGET_WITH_INVALID_BYTE)  # positional-only
#: The invalid byte in the release tag: a decoder that replaces it reads a lock that records the target.
INVALID_TAG_LOCK = LOCK_NO_CLASS.replace(RELEASE_TAG_BYTES, RELEASE_TAG_BYTES + INVALID_BYTE)  # positional-only
UTF16_LOCK = LOCK_TEXT_NO_CLASS.encode(encoding="utf-16")
#: Every byte below 0x80, so it decodes as UTF-8, to a text that is not JSON; `json.loads` of the bytes reads UTF-16.
UTF16_LE_LOCK = LOCK_TEXT_MANAGED.encode(encoding="utf-16-le")
ARRAY_LOCK = _in_array(text=LOCK_TEXT_NO_CLASS).encode(encoding=TEXT_ENCODING)
STRING_LOCK = _as_string(text=LOCK_TEXT_MANAGED).encode(encoding=TEXT_ENCODING)
DEEP_ARRAY = (ARRAY_OPEN * DEEP_NESTING).encode(encoding=TEXT_ENCODING)
DEEP_FILES_LOCK = f'{{"{FIELD_FILES}": '.encode(encoding=TEXT_ENCODING) + DEEP_ARRAY
#: Objects the gate reads: the property asserts only that the gate does not raise on them.
UNHASHABLE_CLASS_LOCK = _utf8_json(
    value={FIELD_FILES: {TARGET: TARGET_SOURCE}, FIELD_CLASSES: {TARGET: {CLASS_MANAGED: True}}}
)
LIST_CLASSES_LOCK = _utf8_json(value={FIELD_FILES: {TARGET: TARGET_SOURCE}, FIELD_CLASSES: [CLASS_MANAGED]})
LIST_FILES_LOCK = _utf8_json(value={FIELD_FILES: [TARGET]})


# --- The strategies ---------------------------------------------------------------------------------------------------


def _json_containers(children: st.SearchStrategy[Any]) -> st.SearchStrategy[Any]:
    """JSON arrays and objects of ``children``."""
    return st.lists(elements=children, max_size=CONTAINER_MAX) | st.dictionaries(
        keys=st.text(), values=children, max_size=CONTAINER_MAX
    )


JSON_SCALARS = st.none() | st.booleans() | st.integers() | st.floats() | st.text()
JSON_VALUES = st.recursive(base=JSON_SCALARS, extend=_json_containers, max_leaves=JSON_LEAVES)
#: A `files` or `classes` member: any JSON value, or an object that often maps the target, to any value or `managed`.
MEMBER_VALUES = JSON_VALUES | st.dictionaries(
    keys=st.just(value=TARGET) | st.text(),
    values=JSON_VALUES | st.just(value=CLASS_MANAGED),
    max_size=CONTAINER_MAX,
)
#: Valid JSON documents that are not objects.
NON_OBJECT_DOCUMENTS = (JSON_SCALARS | st.lists(elements=JSON_VALUES, max_size=CONTAINER_MAX)).map(pack=_utf8_json)
#: JSON objects whose `files` and `classes` members, each present or not, take any value.
ODD_OBJECTS = st.fixed_dictionaries(
    mapping={}, optional={FIELD_FILES: MEMBER_VALUES, FIELD_CLASSES: MEMBER_VALUES}
).map(pack=_utf8_json)
READABLE_LOCKS = st.sampled_from(elements=BLOCKING_LOCKS)
WRAPPINGS: Tuple[Callable[..., str], ...] = (_in_array, _as_string)


@st.composite
def truncated_locks(draw: st.DrawFn) -> bytes:
    """A readable lock cut before its last byte."""
    base = draw(strategy=READABLE_LOCKS)
    return base[: draw(strategy=st.integers(min_value=0, max_value=len(base) - 1))]


@st.composite
def byte_replaced_locks(draw: st.DrawFn) -> bytes:
    """A readable lock with one byte replaced by any byte."""
    base = draw(strategy=READABLE_LOCKS)
    index = draw(strategy=st.integers(min_value=0, max_value=len(base) - 1))
    replacement = draw(strategy=st.integers(min_value=0, max_value=BYTE_MAX))
    return base[:index] + bytes([replacement]) + base[index + 1 :]


@st.composite
def byte_inserted_locks(draw: st.DrawFn) -> bytes:
    """A readable lock with a few arbitrary bytes inserted anywhere."""
    base = draw(strategy=READABLE_LOCKS)
    index = draw(strategy=st.integers(min_value=0, max_value=len(base)))
    return base[:index] + draw(strategy=st.binary(min_size=1, max_size=INSERTED_MAX)) + base[index:]


@st.composite
def re_encoded_locks(draw: st.DrawFn) -> bytes:
    """A readable lock's text in an encoding other than UTF-8."""
    text = draw(strategy=st.sampled_from(elements=BLOCKING_TEXTS))
    return text.encode(encoding=draw(strategy=st.sampled_from(elements=OTHER_ENCODINGS)))


@st.composite
def wrapped_locks(draw: st.DrawFn) -> bytes:
    """A readable lock's text inside a JSON array or as a JSON string: valid JSON, not an object."""
    wrap = draw(strategy=st.sampled_from(elements=WRAPPINGS))
    text = draw(strategy=st.sampled_from(elements=BLOCKING_TEXTS))
    return wrap(text=text).encode(encoding=TEXT_ENCODING)


LOCK_BYTES = (
    st.binary()
    | truncated_locks()
    | byte_replaced_locks()
    | byte_inserted_locks()
    | re_encoded_locks()
    | wrapped_locks()
    | NON_OBJECT_DOCUMENTS
    | ODD_OBJECTS
)


# --- The gate, the worktrees and the oracle ---------------------------------------------------------------------------


@contextmanager
def _loaded_gate() -> Iterator[Tuple[ModuleType, ModuleType]]:
    """``src/hooks/gate_framework_paths.py`` and the ``src/hooks/hooklib.py`` it imports, loaded by path as fresh
    modules with ``src/hooks/`` first on ``sys.path``. ``sys.path`` and the ``gate_framework_paths``, ``hooks`` and
    ``hooklib`` entries of ``sys.modules`` are restored on exit."""
    assert GATE_PATH.is_file(), GATE_MISSING
    saved_path = list(sys.path)
    saved_modules = {name: sys.modules.pop(name) for name in HOOK_MODULES if name in sys.modules}
    sys.path.insert(0, str(HOOKS_DIR))
    try:
        spec = importlib.util.spec_from_file_location(name=GATE_MODULE, location=GATE_PATH)
        assert spec is not None and spec.loader is not None, f"cannot load {GATE_PATH}"
        gate = importlib.util.module_from_spec(spec=spec)
        sys.modules[GATE_MODULE] = gate
        spec.loader.exec_module(module=gate)
        lib = importlib.import_module(name=HOOKLIB_MODULE)
        assert Path(str(getattr(lib, ATTRIBUTE_FILE, ""))).resolve() == HOOKLIB_PATH.resolve(), (
            f"{GATE_NAME} imports a {HOOKLIB_MODULE} other than {HOOKLIB_PATH}"
        )
        assert hasattr(gate, NAME_RUN), f"{GATE_NAME} defines no {NAME_RUN}"
        yield gate, lib
    finally:
        for name in HOOK_MODULES:
            sys.modules.pop(name, None)
        sys.modules.update(saved_modules)
        sys.path[:] = saved_path


def _make_worktree(*, root: Path) -> Path:
    """``root`` made a worktree on the branch ``main`` that holds the target and a ``config/`` for its lock."""
    (root / GIT_DIRNAME).mkdir()
    (root / GIT_DIRNAME / HEAD_NAME).write_bytes(data=HEAD_ON_MAIN)
    target = root / TARGET
    target.parent.mkdir(parents=True)
    target.write_bytes(data=INSTALLED_CONTENT)
    (root / LOCK_RELATIVE).parent.mkdir(parents=True)
    return root


def _decide(*, gate: ModuleType, lib: ModuleType, root: Path, lock: bytes) -> Any:
    """The gate's decision on a ``Write`` of the target in the worktree ``root`` whose lock file holds ``lock``. A raise
    fails the calling test on an assertion that names the bytes."""
    (root / LOCK_RELATIVE).write_bytes(data=lock)
    tool_input = {KEY_FILE_PATH: str(root / TARGET), KEY_CONTENT: WRITTEN_CONTENT}
    payload_text = json.dumps(obj={KEY_TOOL_NAME: TOOL_WRITE, KEY_TOOL_INPUT: tool_input, KEY_CWD: str(root)})
    context = lib.Context(payload=lib.Payload.parse(text=payload_text), environ={}, cwd=root)
    try:
        return gate.run(context)  # positional, as hooks.dispatch calls a gate
    except Exception as error:
        raise AssertionError(
            f"{GATE_NAME} raised {error!r} on a Write of {TARGET} whose lock holds {len(lock)} bytes: {lock!r}"
        ) from error


def _parses_as_utf8_json_object(*, data: bytes) -> bool:
    """``data`` decodes as strict UTF-8, one leading UTF-8 signature dropped, to a JSON document whose value is an
    object (the standard library's decoder and ``json.loads``)."""
    try:
        value = json.loads(s=data.decode(encoding=SIGNED_UTF8))
    except (UnicodeDecodeError, ValueError, RecursionError):
        return False
    return isinstance(value, dict)


# --- AC-8.5: a lock the gate cannot read allows the call -------------------------------------------------------------


# The first example loads the gate; a deadline would time that one-time cost against the later examples and report it
# as unreliable timing, which is not what the property states.
@settings(deadline=None, max_examples=LOCK_EXAMPLES)
@given(lock=LOCK_BYTES)
@example(lock=EMPTY_LOCK)
@example(lock=UNCLOSED_LOCK)
@example(lock=INVALID_PATH_LOCK)
@example(lock=INVALID_TAG_LOCK)
@example(lock=UTF16_LOCK)
@example(lock=UTF16_LE_LOCK)
@example(lock=ARRAY_LOCK)
@example(lock=STRING_LOCK)
@example(lock=DEEP_ARRAY)
@example(lock=DEEP_FILES_LOCK)
@example(lock=UNHASHABLE_CLASS_LOCK)
@example(lock=LIST_CLASSES_LOCK)
@example(lock=LIST_FILES_LOCK)
def test_unreadable_lock_is_allowed(tmp_path_factory: pytest.TempPathFactory, lock: bytes) -> None:
    """AC-8.5 property (Correctness Properties): for any bytes of the target's worktree's lock the gate never raises,
    and for bytes that do not parse as a UTF-8 JSON object it allows the ``Write``, in a world where a readable lock
    that records the target with no class or as ``managed`` is refused."""
    with _loaded_gate() as (gate, lib):
        refusing = _make_worktree(root=tmp_path_factory.mktemp(basename=REFUSING_BASENAME))
        for readable in BLOCKING_LOCKS:
            refused = _decide(gate=gate, lib=lib, root=refusing, lock=readable)
            assert refused.exit_code == BLOCK_EXIT, (
                f"{GATE_NAME} answered exit {refused.exit_code}, not {BLOCK_EXIT}, to a Write of {TARGET} on the "
                f"branch main under the readable lock {readable!r} (AC-8.3): this world does not make the gate judge "
                "the lock, so the allowance below would say nothing"
            )
        drawn = _make_worktree(root=tmp_path_factory.mktemp(basename=DRAWN_BASENAME))
        decision = _decide(gate=gate, lib=lib, root=drawn, lock=lock)
    if not _parses_as_utf8_json_object(data=lock):
        assert decision.exit_code == ALLOW_EXIT, (
            f"{GATE_NAME} answered exit {decision.exit_code}, not {ALLOW_EXIT}, to a Write of {TARGET} whose lock "
            f"does not parse as a UTF-8 JSON object ({len(lock)} bytes: {lock!r}); AC-8.5 allows the call"
        )


# --- D12 "The lock": the gate's lock names are the engine's ----------------------------------------------------------
ENGINE_PACKAGE = "framework_installer"
LOCK_MODULE = "lock"
OWNERSHIP_MODULE = "ownership"
PROJECT_MODULE = "project"
#: The engine modules whose names the gate copies (design § Testing Strategy "The gate").
ENGINE_MODULES = (LOCK_MODULE, OWNERSHIP_MODULE, PROJECT_MODULE)
#: The design decision the messages cite.
LOCK_DECISION = 'design D12 "The lock"'


@dataclass(frozen=True)
class EnginePin:
    """One name the gate keeps, ``gate_name``, and the engine name it equals: ``engine_name`` of the engine module
    ``framework_installer.<module>``."""

    gate_name: str
    module: str
    engine_name: str

    @property
    def engine_label(self) -> str:
        """The engine name as a message names it: ``framework_installer.<module>.<engine_name>``."""
        return f"{ENGINE_PACKAGE}.{self.module}.{self.engine_name}"


#: Each constant the gate keeps, and the engine's name it equals (design D12 "The lock").
ENGINE_PINS: Tuple[EnginePin, ...] = (
    EnginePin(gate_name="LOCK_RELATIVE", module=LOCK_MODULE, engine_name="LOCK_PATH"),
    EnginePin(gate_name="FIELD_FILES", module=LOCK_MODULE, engine_name="FIELD_FILES"),
    EnginePin(gate_name="FIELD_CLASSES", module=LOCK_MODULE, engine_name="FIELD_CLASSES"),
    EnginePin(gate_name="CLASS_MANAGED", module=OWNERSHIP_MODULE, engine_name="CLASS_MANAGED"),
    EnginePin(gate_name="UPDATE_BRANCH_PREFIX", module=PROJECT_MODULE, engine_name="BRANCH_PREFIX"),
)


def test_gate_names_the_lock_fields_the_engine_writes() -> None:
    """D12 "The lock" (AC-8.5): the gate reads the lock by the names the engine writes it with. Its ``LOCK_RELATIVE``,
    ``FIELD_FILES`` and ``FIELD_CLASSES`` equal the engine's ``lock`` values, its ``CLASS_MANAGED`` the engine's
    ``ownership`` value, and its ``UPDATE_BRANCH_PREFIX`` ``project.BRANCH_PREFIX``. Every name is asserted defined, in
    the gate and in the engine, before any is compared; every difference is reported in one assertion."""
    with _loaded_gate() as (gate, _hooklib):
        undefined = [pin.gate_name for pin in ENGINE_PINS if not hasattr(gate, pin.gate_name)]
        assert not undefined, f"{GATE_NAME} defines no {', '.join(undefined)} ({LOCK_DECISION})"
        kept: Dict[str, Any] = {pin.gate_name: getattr(gate, pin.gate_name) for pin in ENGINE_PINS}
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        modules = {name: installer.module(name=name) for name in ENGINE_MODULES}
        absent = [pin.engine_label for pin in ENGINE_PINS if not hasattr(modules[pin.module], pin.engine_name)]
        assert not absent, (
            f"the engine defines no {', '.join(absent)}, so {GATE_NAME}'s lock names cannot be compared to it "
            f"({LOCK_DECISION}, and D1 for the lock's members)"
        )
        differences: List[str] = []
        for pin in ENGINE_PINS:
            written = getattr(modules[pin.module], pin.engine_name)
            if kept[pin.gate_name] != written:
                differences.append(f"{pin.gate_name} is {kept[pin.gate_name]!r}, {pin.engine_label} is {written!r}")
    assert not differences, (
        f"{GATE_NAME} keeps a lock name the engine does not write ({LOCK_DECISION}): {'; '.join(differences)}"
    )
