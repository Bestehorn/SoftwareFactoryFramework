"""The shape fixtures and the shape comparison of the client-contract suite, offline (issue #99, design "The capture
hook and the shapes", "Sessions", "Collection", Testing Strategy, Correctness Properties AC-6.2, AC-6.3, AC-6.4, UB-3).

The subjects, ``test/client_contract/payload_shapes.py`` (``json_type``, ``shape_of``, ``compare``) and
``test/client_contract/stream_reader.py`` (``kind_of``), are loaded by path inside each test body under the module names
``payload_shapes`` and ``stream_reader``, after an assertion that the file exists, so while a subject is not written its
tests fail on that assertion and the collection never does. A ``sys.modules`` entry is reused only while its
``__file__`` resolves to the same file, as ``test/forge/conftest.py`` ``_load_ephemeral`` does. Every subject call runs
inside ``offline_guard()`` of ``test/test_client_contract_layout.py``, loaded by path in the body under
``client_contract_layout`` (UB-3: no connection, no ``claude`` process, no open under ``credentials/``). The property
enters the guard inside its body, never through a fixture: Hypothesis's ``function_scoped_fixture`` health check refuses
a function-scoped fixture of a ``@given`` test.

- AC-6.2, AC-6.4 (the content rule): both fixture files, ``schemas/stream_events.json`` and
  ``schemas/hook_payloads.json``, exist, and every ``schemas/*.json`` is ``{kind: {key: {"type": ..., "required":
  ...}}}``: each ``type`` a name of ``json_type``'s vocabulary or a non-empty list of them, each ``required`` a boolean,
  no other member, no member twice in one object; each kind ``type`` or ``type/subtype`` (lower-case words joined by
  ``_``) or a hook event name (capitalised words), each key a dotted identifier, so no id, timestamp or free text fits.
  The rule is first shown to catch a timestamp kind, a free-text key, an id key and a malformed record in a synthetic
  sample.
- AC-6.4 (examples on synthetic events): ``json_type`` names each JSON value, a boolean before a number; ``shape_of``
  flattens ``message`` of ``assistant`` and ``usage`` of ``result`` one level into dotted keys and keeps every other
  object, ``modelUsage`` and a hook payload's ``tool_input`` included, as ``object``; ``kind_of`` is ``type``, or
  ``type/subtype`` when the event has a ``subtype``; ``compare`` gives one problem per required key missing and per
  recorded key of a type not recorded, one problem for an unrecorded kind that prints the observed shape, and for an
  unrecorded key of a recorded kind no problem, only the log line ``CONTRACT-SHAPE unrecorded <kind> <key> <type>``.
- AC-6.3 (property): for any kind of the committed fixtures and any generated observed shape (each recorded key absent,
  of a recorded type or of any type; up to three unrecorded keys), ``compare``'s problems are exactly the required keys
  missing plus the recorded keys whose type is not recorded: as many problems as such keys, each key named by a problem
  of its own.

Every name and expected value is this module's own literal or oracle, never read from the modules under test.

Run: ``python scripts/run_tests.py test/test_payload_shapes.py`` (no network).
"""

from __future__ import annotations

import importlib.util
import json
import logging
import re
import string
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, ContextManager, Dict, List, Mapping, Sequence, Set, Tuple

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
TEXT_ENCODING = "utf-8"
ATTRIBUTE_FILE = "__file__"

# --- The modules loaded by path (design "Collection") ---------------------------------------------------------------
SUITE_DIRECTORY = ROOT / "test" / "client_contract"
SHAPES_PATH = SUITE_DIRECTORY / "payload_shapes.py"
SHAPES_MODULE = "payload_shapes"
SHAPES_DESCRIPTION = "the shape helper"
READER_PATH = SUITE_DIRECTORY / "stream_reader.py"
READER_MODULE = "stream_reader"
READER_DESCRIPTION = "the stream reader"
GUARD_PATH = ROOT / "test" / "test_client_contract_layout.py"
GUARD_MODULE = "client_contract_layout"
GUARD_DESCRIPTION = "the client-contract layout test, which holds the UB-3 guard,"
GUARD_NAME = "offline_guard"
NAME_JSON_TYPE = "json_type"
NAME_SHAPE_OF = "shape_of"
NAME_COMPARE = "compare"
NAME_KIND_OF = "kind_of"

# --- The fixtures and their content rule (AC-6.2, AC-6.4) -----------------------------------------------------------
SCHEMAS_DIRECTORY = SUITE_DIRECTORY / "schemas"
STREAM_FIXTURE = SCHEMAS_DIRECTORY / "stream_events.json"
HOOK_FIXTURE = SCHEMAS_DIRECTORY / "hook_payloads.json"
FIXTURE_FILES = (STREAM_FIXTURE, HOOK_FIXTURE)
FIXTURE_PATTERN = "*.json"
FIELD_TYPE = "type"
FIELD_REQUIRED = "required"
FIXTURE_MEMBERS = frozenset({FIELD_TYPE, FIELD_REQUIRED})
#: ``json_type``'s vocabulary (design "The capture hook and the shapes").
TYPE_STRING = "string"
TYPE_NUMBER = "number"
TYPE_BOOLEAN = "boolean"
TYPE_NULL = "null"
TYPE_OBJECT = "object"
TYPE_ARRAY = "array"
JSON_TYPES = (TYPE_STRING, TYPE_NUMBER, TYPE_BOOLEAN, TYPE_NULL, TYPE_OBJECT, TYPE_ARRAY)
#: A stream kind: ``type`` or ``type/subtype``, each lower-case words joined by ``_`` (``system/hook_started``).
STREAM_KIND = re.compile(pattern=r"[a-z]+(?:_[a-z]+)*(?:/[a-z]+(?:_[a-z]+)*)?")
#: A hook event name: capitalised words (``SessionStart``, ``PreToolUse``, ``StopFailure``).
HOOK_EVENT = re.compile(pattern=r"(?:[A-Z][a-z]+)+")
#: A key: a dotted identifier (``session_id``, ``usage.input_tokens``, ``modelUsage``).
DOTTED_IDENTIFIER = re.compile(pattern=r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*")
#: The content rule's own sample: one conforming kind, then a timestamp kind, a free-text key, an id key, and a record
#: whose type is outside the vocabulary, whose ``required`` is no boolean and which holds a third member.
CONFORMING_RECORD: Dict[str, Any] = {FIELD_TYPE: TYPE_STRING, FIELD_REQUIRED: True}
CONTENT_SAMPLE: Dict[str, Any] = {
    "system/init": {"session_id": CONFORMING_RECORD, "usage.input_tokens": CONFORMING_RECORD},
    "2026-12-29T10:00:00Z": {"session_id": CONFORMING_RECORD},
    "result/success": {
        "the model said hello": CONFORMING_RECORD,
        "0b6f2c1e-7a1d-4a8e-9a55-3c2f1d0e9b7a": CONFORMING_RECORD,
        "num_turns": {FIELD_TYPE: "integer", FIELD_REQUIRED: "yes", "example": 3},
    },
}
CONTENT_SAMPLE_NAME = "sample.json"
CONTENT_SAMPLE_PROBLEMS = 6

# --- Synthetic events (AC-6.4) --------------------------------------------------------------------------------------
DOT = "."
EVENT_TYPE = "type"
EVENT_SUBTYPE = "subtype"
EVENT_MESSAGE = "message"
KEY_SESSION_ID = "session_id"
KEY_PARENT_TOOL_USE_ID = "parent_tool_use_id"
MESSAGE_ID = "id"
MESSAGE_USAGE = "usage"
MESSAGE_CONTENT = "content"
MESSAGE_STOP_REASON = "stop_reason"
RESULT_IS_ERROR = "is_error"
RESULT_TOTAL_COST = "total_cost_usd"
RESULT_NUM_TURNS = "num_turns"
RESULT_STOP_REASON = "stop_reason"
RESULT_USAGE = "usage"
RESULT_MODEL_USAGE = "modelUsage"
USAGE_INPUT_TOKENS = "input_tokens"
USAGE_OUTPUT_TOKENS = "output_tokens"
USAGE_CACHE_CREATION = "cache_creation"
CACHE_EPHEMERAL_TOKENS = "ephemeral_5m_input_tokens"
MODEL_INPUT_TOKENS = "inputTokens"
HOOK_EVENT_NAME = "hook_event_name"
HOOK_TOOL_NAME = "tool_name"
HOOK_TOOL_INPUT = "tool_input"
TOOL_COMMAND = "command"
TYPE_SYSTEM = "system"
TYPE_ASSISTANT = "assistant"
TYPE_USER = "user"
TYPE_RESULT = "result"
SUBTYPE_INIT = "init"
SUBTYPE_SUCCESS = "success"
SUBTYPE_MAX_TURNS = "error_max_turns"
SYNTHETIC_SESSION_ID = "00000000-0000-4000-8000-000000000000"
SYNTHETIC_MESSAGE_ID = "msg_synthetic"
SYNTHETIC_MODEL_ID = "synthetic-model-id"
SYNTHETIC_TEXT = "synthetic"
MESSAGE_USAGE_KEY = f"{EVENT_MESSAGE}{DOT}{MESSAGE_USAGE}"
RESULT_INPUT_TOKENS_KEY = f"{RESULT_USAGE}{DOT}{USAGE_INPUT_TOKENS}"

#: ``json_type``: each JSON value and the name the design gives its type; ``True`` and ``False`` are no numbers.
JSON_TYPE_CASES: Tuple[Tuple[Any, str], ...] = (
    (SYNTHETIC_TEXT, TYPE_STRING),
    ("", TYPE_STRING),
    (0, TYPE_NUMBER),
    (-7, TYPE_NUMBER),
    (1.5, TYPE_NUMBER),
    (True, TYPE_BOOLEAN),
    (False, TYPE_BOOLEAN),
    (None, TYPE_NULL),
    ({}, TYPE_OBJECT),
    ({SYNTHETIC_TEXT: 1}, TYPE_OBJECT),
    ([], TYPE_ARRAY),
    ([1, SYNTHETIC_TEXT], TYPE_ARRAY),
)


@dataclass(frozen=True)
class ShapeCase:
    """One ``shape_of`` example: the document, the keys it flattens, and the shape this module expects."""

    document: Dict[str, Any]
    nested: Tuple[str, ...]
    expected: Dict[str, str]


SHAPE_CASES = {
    "assistant-message-flattened": ShapeCase(
        document={
            EVENT_TYPE: TYPE_ASSISTANT,
            EVENT_MESSAGE: {
                MESSAGE_ID: SYNTHETIC_MESSAGE_ID,
                MESSAGE_USAGE: {USAGE_INPUT_TOKENS: 3, USAGE_OUTPUT_TOKENS: 5},
                MESSAGE_CONTENT: [SYNTHETIC_TEXT],
                MESSAGE_STOP_REASON: None,
            },
            KEY_SESSION_ID: SYNTHETIC_SESSION_ID,
            KEY_PARENT_TOOL_USE_ID: None,
        },
        nested=(EVENT_MESSAGE,),
        expected={
            EVENT_TYPE: TYPE_STRING,
            f"{EVENT_MESSAGE}{DOT}{MESSAGE_ID}": TYPE_STRING,
            MESSAGE_USAGE_KEY: TYPE_OBJECT,
            f"{EVENT_MESSAGE}{DOT}{MESSAGE_CONTENT}": TYPE_ARRAY,
            f"{EVENT_MESSAGE}{DOT}{MESSAGE_STOP_REASON}": TYPE_NULL,
            KEY_SESSION_ID: TYPE_STRING,
            KEY_PARENT_TOOL_USE_ID: TYPE_NULL,
        },
    ),
    "result-usage-flattened-model-usage-kept": ShapeCase(
        document={
            EVENT_TYPE: TYPE_RESULT,
            EVENT_SUBTYPE: SUBTYPE_SUCCESS,
            RESULT_IS_ERROR: False,
            RESULT_TOTAL_COST: 0.25,
            RESULT_NUM_TURNS: 2,
            RESULT_USAGE: {
                USAGE_INPUT_TOKENS: 3,
                USAGE_OUTPUT_TOKENS: 5,
                USAGE_CACHE_CREATION: {CACHE_EPHEMERAL_TOKENS: 0},
            },
            RESULT_MODEL_USAGE: {SYNTHETIC_MODEL_ID: {MODEL_INPUT_TOKENS: 3}},
        },
        nested=(RESULT_USAGE,),
        expected={
            EVENT_TYPE: TYPE_STRING,
            EVENT_SUBTYPE: TYPE_STRING,
            RESULT_IS_ERROR: TYPE_BOOLEAN,
            RESULT_TOTAL_COST: TYPE_NUMBER,
            RESULT_NUM_TURNS: TYPE_NUMBER,
            RESULT_INPUT_TOKENS_KEY: TYPE_NUMBER,
            f"{RESULT_USAGE}{DOT}{USAGE_OUTPUT_TOKENS}": TYPE_NUMBER,
            f"{RESULT_USAGE}{DOT}{USAGE_CACHE_CREATION}": TYPE_OBJECT,
            RESULT_MODEL_USAGE: TYPE_OBJECT,
        },
    ),
    "hook-payload-nothing-flattened": ShapeCase(
        document={
            HOOK_EVENT_NAME: "PreToolUse",
            KEY_SESSION_ID: SYNTHETIC_SESSION_ID,
            HOOK_TOOL_NAME: "Bash",
            HOOK_TOOL_INPUT: {TOOL_COMMAND: SYNTHETIC_TEXT},
        },
        nested=(),
        expected={
            HOOK_EVENT_NAME: TYPE_STRING,
            KEY_SESSION_ID: TYPE_STRING,
            HOOK_TOOL_NAME: TYPE_STRING,
            HOOK_TOOL_INPUT: TYPE_OBJECT,
        },
    ),
}

#: ``kind_of``: each event and the kind the design gives it.
KIND_CASES: Tuple[Tuple[Dict[str, Any], str], ...] = (
    ({EVENT_TYPE: TYPE_SYSTEM, EVENT_SUBTYPE: SUBTYPE_INIT, KEY_SESSION_ID: SYNTHETIC_SESSION_ID}, "system/init"),
    ({EVENT_TYPE: TYPE_ASSISTANT, EVENT_MESSAGE: {MESSAGE_ID: SYNTHETIC_MESSAGE_ID}}, TYPE_ASSISTANT),
    ({EVENT_TYPE: TYPE_USER, EVENT_MESSAGE: {MESSAGE_CONTENT: [SYNTHETIC_TEXT]}}, TYPE_USER),
    ({EVENT_TYPE: TYPE_RESULT, EVENT_SUBTYPE: SUBTYPE_SUCCESS, RESULT_IS_ERROR: False}, "result/success"),
    ({EVENT_TYPE: TYPE_RESULT, EVENT_SUBTYPE: SUBTYPE_MAX_TURNS, RESULT_IS_ERROR: True}, "result/error_max_turns"),
)

# --- `compare` on a synthetic fixture (AC-6.3, AC-6.4) --------------------------------------------------------------
SHAPE_PREFIX = "CONTRACT-SHAPE"
SYNTHETIC_KIND = "result/success"
SYNTHETIC_FIXTURE: Dict[str, Any] = {
    SYNTHETIC_KIND: {
        RESULT_IS_ERROR: {FIELD_TYPE: TYPE_BOOLEAN, FIELD_REQUIRED: True},
        KEY_SESSION_ID: {FIELD_TYPE: TYPE_STRING, FIELD_REQUIRED: True},
        RESULT_INPUT_TOKENS_KEY: {FIELD_TYPE: TYPE_NUMBER, FIELD_REQUIRED: True},
        RESULT_TOTAL_COST: {FIELD_TYPE: TYPE_NUMBER, FIELD_REQUIRED: True},
        RESULT_STOP_REASON: {FIELD_TYPE: [TYPE_STRING, TYPE_NULL], FIELD_REQUIRED: False},
        RESULT_NUM_TURNS: {FIELD_TYPE: TYPE_NUMBER, FIELD_REQUIRED: False},
    },
}
#: Every required key, each of a recorded type (``null`` of the two ``stop_reason`` records), ``num_turns`` absent.
CONFORMING_SHAPE: Dict[str, str] = {
    RESULT_IS_ERROR: TYPE_BOOLEAN,
    KEY_SESSION_ID: TYPE_STRING,
    RESULT_INPUT_TOKENS_KEY: TYPE_NUMBER,
    RESULT_TOTAL_COST: TYPE_NUMBER,
    RESULT_STOP_REASON: TYPE_NULL,
}
EXTRA_KEY = "client_added_field"
EXTRA_LINE = f"{SHAPE_PREFIX} unrecorded {SYNTHETIC_KIND} {EXTRA_KEY} {TYPE_STRING}"
#: ``is_error`` and ``usage.input_tokens``, both required, are missing; ``session_id`` and ``stop_reason`` carry a type
#: their records lack; ``total_cost_usd`` and ``num_turns`` are as recorded.
MISMATCHED_SHAPE: Dict[str, str] = {
    KEY_SESSION_ID: TYPE_NUMBER,
    RESULT_TOTAL_COST: TYPE_NUMBER,
    RESULT_STOP_REASON: TYPE_BOOLEAN,
    RESULT_NUM_TURNS: TYPE_NUMBER,
}
MISMATCHED_KEYS = (RESULT_IS_ERROR, RESULT_INPUT_TOKENS_KEY, KEY_SESSION_ID, RESULT_STOP_REASON)
UNRECORDED_KIND = "system/synthetic_unrecorded"
UNRECORDED_KIND_SHAPE: Dict[str, str] = {
    EVENT_TYPE: TYPE_STRING,
    EVENT_SUBTYPE: TYPE_STRING,
    "synthetic_count": TYPE_NUMBER,
    "synthetic_flags": TYPE_ARRAY,
}
#: A problem names a key when the key stands alone in it: not inside a longer identifier or dotted key.
KEY_BEFORE = r"(?<![A-Za-z0-9_])(?<![A-Za-z0-9_]\.)"
KEY_AFTER = r"(?![A-Za-z0-9_])(?!\.[A-Za-z0-9_])"

# --- The property's strategies (AC-6.3) -----------------------------------------------------------------------------
TYPE_NAMES = st.sampled_from(elements=JSON_TYPES)
UNRECORDED_PARENTS = ("", f"{EVENT_MESSAGE}{DOT}", f"{RESULT_USAGE}{DOT}")
UNRECORDED_STEM = "unrecorded_"
UNRECORDED_KEYS = st.tuples(  # positional: st.tuples takes *args
    st.sampled_from(elements=UNRECORDED_PARENTS),
    st.text(alphabet=string.ascii_lowercase, min_size=1, max_size=6),
).map(pack=lambda parts: f"{parts[0]}{UNRECORDED_STEM}{parts[1]}")
MAX_UNRECORDED_KEYS = 3


# --- Loading by path ------------------------------------------------------------------------------------------------


def _relative(*, path: Path) -> str:
    """``path`` relative to the repository root, with forward slashes."""
    return path.relative_to(ROOT).as_posix()


def _require_file(*, path: Path, description: str) -> None:
    """An assertion that ``path`` is a file, so a missing one fails the test on it."""
    assert path.is_file(), f"{description} {_relative(path=path)} does not exist"


def _is_loaded_from(*, module: ModuleType, path: Path) -> bool:
    """``module``'s ``__file__`` resolves to ``path``."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    return location is not None and Path(str(location)).resolve() == path.resolve()


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, after an assertion that it exists, loaded by path as the module ``name`` and reused while
    ``sys.modules`` holds an entry whose ``__file__`` resolves to it; it is registered there before it runs, so its
    dataclasses resolve their module, and taken off again when it raises."""
    _require_file(path=path, description=description)
    loaded = sys.modules.get(name)
    if loaded is not None and _is_loaded_from(module=loaded, path=path):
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


def _shapes_member(*, name: str) -> Callable[..., Any]:
    """The member ``name`` of ``test/client_contract/payload_shapes.py``, loaded by path under ``payload_shapes``."""
    module = _load_by_path(path=SHAPES_PATH, name=SHAPES_MODULE, description=SHAPES_DESCRIPTION)
    return _named(module=module, name=name, path=SHAPES_PATH)


def _reader_member(*, name: str) -> Callable[..., Any]:
    """The member ``name`` of ``test/client_contract/stream_reader.py``, loaded by path under ``stream_reader``."""
    module = _load_by_path(path=READER_PATH, name=READER_MODULE, description=READER_DESCRIPTION)
    return _named(module=module, name=name, path=READER_PATH)


# --- The fixtures and their content rule (AC-6.2, AC-6.4) -----------------------------------------------------------


@dataclass(frozen=True)
class FixtureFile:
    """One fixture file as read: its name, its JSON document (``None`` when it is no JSON), and what reading found
    wrong with it."""

    name: str
    document: Any
    problems: Tuple[str, ...]


def _read_fixture(*, path: Path) -> FixtureFile:
    """``path`` read as JSON, noting every member name that occurs twice in one object (JSON would keep the last)."""
    name = _relative(path=path)
    repeated: List[str] = []

    def unique_members(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
        names = [member for member, _ in pairs]
        repeated.extend(sorted({member for member in names if names.count(member) > 1}))
        return dict(pairs)

    try:
        document = json.loads(s=path.read_text(encoding=TEXT_ENCODING), object_pairs_hook=unique_members)
    except json.JSONDecodeError as error:
        return FixtureFile(name=name, document=None, problems=(f"{name}: not JSON ({error})",))
    problems = tuple(f"{name}: the member {member!r} occurs more than once in one object" for member in repeated)
    return FixtureFile(name=name, document=document, problems=problems)


def _fixture_files() -> List[FixtureFile]:
    """Every ``schemas/*.json``, read, after an assertion that both fixture files of the design exist."""
    missing = [_relative(path=path) for path in FIXTURE_FILES if not path.is_file()]
    assert not missing, f"the shape fixtures {missing} do not exist"
    return [_read_fixture(path=path) for path in sorted(SCHEMAS_DIRECTORY.glob(pattern=FIXTURE_PATTERN))]


def _is_kind(*, kind: str) -> bool:
    """``kind`` is ``type`` or ``type/subtype`` of a stream event, or a hook event name."""
    return STREAM_KIND.fullmatch(string=kind) is not None or HOOK_EVENT.fullmatch(string=kind) is not None


def _is_type_spec(*, value: Any) -> bool:
    """``value`` is a name of ``json_type``'s vocabulary, or a non-empty list of such names."""
    if isinstance(value, str):
        return value in JSON_TYPES
    return (
        isinstance(value, list) and bool(value) and all(isinstance(item, str) and item in JSON_TYPES for item in value)
    )


def _record_problems(*, where: str, key: str, record: Any) -> List[str]:
    """What is wrong with one key of a kind and its record, against the content rule."""
    problems = []
    if DOTTED_IDENTIFIER.fullmatch(string=key) is None:
        problems.append(f"{where}: the key {key!r} is not a dotted identifier")
    if not isinstance(record, dict):
        return problems + [f"{where} {key!r}: {record!r} is not an object of `type` and `required`"]
    if set(record) != FIXTURE_MEMBERS:
        problems.append(f"{where} {key!r}: its members are {sorted(record)}, not exactly {sorted(FIXTURE_MEMBERS)}")
    if FIELD_TYPE in record and not _is_type_spec(value=record[FIELD_TYPE]):
        problems.append(f"{where} {key!r}: `type` {record[FIELD_TYPE]!r} is not a type of {list(JSON_TYPES)} or a list")
    if FIELD_REQUIRED in record and not isinstance(record[FIELD_REQUIRED], bool):
        problems.append(f"{where} {key!r}: `required` {record[FIELD_REQUIRED]!r} is not a boolean")
    return problems


def _content_problems(*, fixture: FixtureFile) -> List[str]:
    """What is wrong with one fixture file against AC-6.4's content rule: ``{kind: {key: {"type", "required"}}}``."""
    document = fixture.document
    problems = list(fixture.problems)
    if not isinstance(document, dict) or not document:
        return problems + [f"{fixture.name}: not a non-empty JSON object of kinds"]
    for kind, entry in document.items():
        where = f"{fixture.name} {kind!r}"
        if not _is_kind(kind=kind):
            problems.append(f"{where}: the kind is neither `type`, `type/subtype` nor a hook event name")
        if not isinstance(entry, dict):
            problems.append(f"{where}: {entry!r} is not an object of keys")
            continue
        for key, record in entry.items():
            problems += _record_problems(where=where, key=key, record=record)
    return problems


# --- Problems and the keys they name (AC-6.3) -----------------------------------------------------------------------


def _names(*, problem: str, key: str) -> bool:
    """``problem`` names ``key`` on its own, not as part of a longer identifier or dotted key."""
    return re.search(pattern=f"{KEY_BEFORE}{re.escape(pattern=key)}{KEY_AFTER}", string=problem) is not None


def _unmatched(*, keys: Sequence[str], problems: Sequence[str]) -> List[str]:
    """The ``keys`` left without a problem of their own when each key is matched to a distinct problem naming it: a
    maximum bipartite matching by augmenting paths, so a problem that names two keys serves only one."""
    candidates = [[index for index, problem in enumerate(problems) if _names(problem=problem, key=key)] for key in keys]
    owners: Dict[int, int] = {}

    def assign(*, key_index: int, visited: Set[int]) -> bool:
        for problem_index in candidates[key_index]:
            if problem_index in visited:
                continue
            visited.add(problem_index)
            owner = owners.get(problem_index)
            if owner is None or assign(key_index=owner, visited=visited):
                owners[problem_index] = key_index
                return True
        return False

    return [key for key_index, key in enumerate(keys) if not assign(key_index=key_index, visited=set())]


def _assert_problems_name(*, keys: Sequence[str], problems: Sequence[str], case: str) -> None:
    """``problems`` are one per key of ``keys``, each key named by a problem of its own."""
    unmatched = _unmatched(keys=keys, problems=problems)
    assert len(problems) == len(keys) and not unmatched, (
        f"{case}: compare gave {len(problems)} problems for the {len(keys)} keys {list(keys)}; keys without a problem "
        f"of their own: {unmatched}; problems: {list(problems)}"
    )


def _recorded_types(*, record: Mapping[str, Any]) -> Tuple[str, ...]:
    """The type names a fixture record allows: its one name, or its list."""
    spec = record[FIELD_TYPE]
    return (spec,) if isinstance(spec, str) else tuple(spec)


def _expected_keys(*, entry: Mapping[str, Any], shape: Mapping[str, str]) -> List[str]:
    """AC-6.3's oracle: the required keys of ``entry`` that ``shape`` lacks, then the recorded keys ``shape`` carries
    with a type their record does not allow."""
    missing = [key for key, record in entry.items() if record[FIELD_REQUIRED] and key not in shape]
    mistyped = [
        key for key, record in entry.items() if key in shape and shape[key] not in _recorded_types(record=record)
    ]
    return missing + mistyped


def _observed_shapes(*, entry: Mapping[str, Any]) -> st.SearchStrategy[Dict[str, str]]:
    """Observed shapes of a kind whose fixture entry is ``entry``: each recorded key absent, or present with one of its
    recorded types or any type of the vocabulary; and up to three keys the entry lacks, of any type."""
    recorded = {
        key: st.one_of(st.sampled_from(elements=_recorded_types(record=record)), TYPE_NAMES)  # positional: *args
        for key, record in entry.items()
    }
    unrecorded = st.dictionaries(
        keys=UNRECORDED_KEYS.filter(condition=lambda key: key not in entry),
        values=TYPE_NAMES,
        max_size=MAX_UNRECORDED_KEYS,
    )
    return st.tuples(st.fixed_dictionaries(mapping={}, optional=recorded), unrecorded).map(  # positional: *args
        pack=lambda parts: {**parts[1], **parts[0]}
    )


def _shape_lines(*, records: Sequence[logging.LogRecord]) -> List[str]:
    """The messages of ``records`` that start with ``CONTRACT-SHAPE``."""
    return [record.getMessage() for record in records if record.getMessage().startswith(SHAPE_PREFIX)]


# --- The tests ------------------------------------------------------------------------------------------------------


def test_every_shape_fixture_records_only_kinds_keys_and_json_types() -> None:
    """AC-6.2, AC-6.4, UB-3: both fixture files exist; the content rule finds each offender of its synthetic sample;
    and every ``schemas/*.json`` is ``{kind: {key: {"type", "required"}}}`` with kinds, keys and types as the rule
    states, so it holds no id, timestamp or free text."""
    with _offline_guard():
        fixtures = _fixture_files()
    sample = FixtureFile(name=CONTENT_SAMPLE_NAME, document=CONTENT_SAMPLE, problems=())
    sample_problems = _content_problems(fixture=sample)
    assert len(sample_problems) == CONTENT_SAMPLE_PROBLEMS, (
        f"the content rule finds {sample_problems} in its sample, not {CONTENT_SAMPLE_PROBLEMS} problems"
    )
    names = [fixture.name for fixture in fixtures]
    problems = [problem for fixture in fixtures for problem in _content_problems(fixture=fixture)]
    assert not problems, f"the shape fixtures {names} break AC-6.4's content rule:\n" + "\n".join(problems)


def test_json_type_names_each_json_value_testing_booleans_before_numbers() -> None:
    """AC-6.4, UB-3: ``json_type`` gives ``string``, ``number``, ``boolean``, ``null``, ``object`` or ``array``, and
    ``True`` and ``False`` are booleans, not numbers."""
    with _offline_guard():
        json_type = _shapes_member(name=NAME_JSON_TYPE)
        observed = [json_type(value=value) for value, _ in JSON_TYPE_CASES]
    wrong = [
        f"{value!r}: {got!r}, not {expected!r}"
        for (value, expected), got in zip(JSON_TYPE_CASES, observed)
        if got != expected
    ]
    assert not wrong, "json_type names these values wrongly:\n" + "\n".join(wrong)


@pytest.mark.parametrize(argnames="case", argvalues=list(SHAPE_CASES.values()), ids=list(SHAPE_CASES))
def test_shape_of_flattens_only_the_nested_keys_one_level(case: ShapeCase) -> None:
    """AC-6.4, UB-3: ``shape_of`` maps each key to its type; a key named in ``nested`` becomes its children's dotted
    keys, one level deep, and every other object, ``modelUsage`` and ``tool_input`` included, stays ``object``."""
    with _offline_guard():
        shape_of = _shapes_member(name=NAME_SHAPE_OF)
        shape = dict(shape_of(document=case.document, nested=case.nested))
    differing = {key: shape.get(key) for key in case.expected if shape.get(key) != case.expected[key]}
    extra = sorted(set(shape) - set(case.expected))
    assert shape == case.expected, (
        f"shape_of(nested={case.nested}) gave {shape}; missing or of another type: {differing}; extra: {extra}"
    )


def test_kind_of_is_the_type_or_the_type_and_subtype() -> None:
    """AC-6.4, UB-3: ``kind_of`` gives ``type``, or ``type/subtype`` when the event has a ``subtype``."""
    with _offline_guard():
        kind_of = _reader_member(name=NAME_KIND_OF)
        observed = [kind_of(event=event) for event, _ in KIND_CASES]
    wrong = [
        f"{event!r}: {got!r}, not {expected!r}"
        for (event, expected), got in zip(KIND_CASES, observed)
        if got != expected
    ]
    assert not wrong, "kind_of gives these events the wrong kind:\n" + "\n".join(wrong)


def test_compare_accepts_a_conforming_shape_and_only_logs_an_unrecorded_key(caplog: pytest.LogCaptureFixture) -> None:
    """AC-6.3, AC-6.4, UB-3: a shape with every required key, each recorded key of a recorded type and an optional key
    absent gives no problem and no ``CONTRACT-SHAPE`` line; one unrecorded key more still gives no problem, only the
    line ``CONTRACT-SHAPE unrecorded <kind> <key> <type>``."""
    extended_shape = {**CONFORMING_SHAPE, EXTRA_KEY: TYPE_STRING}
    with _offline_guard(), caplog.at_level(level=logging.DEBUG):
        compare = _shapes_member(name=NAME_COMPARE)
        conforming = list(compare(kind=SYNTHETIC_KIND, shape=CONFORMING_SHAPE, fixture=SYNTHETIC_FIXTURE))
        conforming_lines = _shape_lines(records=caplog.records)
        caplog.clear()
        extended = list(compare(kind=SYNTHETIC_KIND, shape=extended_shape, fixture=SYNTHETIC_FIXTURE))
        extended_lines = _shape_lines(records=caplog.records)
    assert conforming == [], f"compare found problems in a conforming shape: {conforming}"
    assert conforming_lines == [], f"compare logged {SHAPE_PREFIX} lines for a conforming shape: {conforming_lines}"
    assert extended == [], f"compare made the unrecorded key {EXTRA_KEY!r} a problem: {extended}"
    assert extended_lines == [EXTRA_LINE], (
        f"compare logged {extended_lines} for the unrecorded key {EXTRA_KEY!r}, not exactly [{EXTRA_LINE!r}]"
    )


def test_compare_names_each_missing_required_key_and_each_mistyped_recorded_key() -> None:
    """AC-6.3, AC-6.4, UB-3: two required keys missing and two recorded keys of an unrecorded type (one against a list
    of types) give four problems, each naming its key; a recorded key of a recorded type and an absent optional key
    give none."""
    with _offline_guard():
        compare = _shapes_member(name=NAME_COMPARE)
        problems = [
            str(item) for item in compare(kind=SYNTHETIC_KIND, shape=MISMATCHED_SHAPE, fixture=SYNTHETIC_FIXTURE)
        ]
    _assert_problems_name(keys=MISMATCHED_KEYS, problems=problems, case=f"{SYNTHETIC_KIND} {MISMATCHED_SHAPE}")


def test_compare_reports_an_unrecorded_kind_once_with_its_observed_shape() -> None:
    """AC-6.2, AC-6.4, UB-3: a kind the fixture lacks gives exactly one problem, which names the kind and prints the
    observed shape, each key and each type, so the kind can be added."""
    with _offline_guard():
        compare = _shapes_member(name=NAME_COMPARE)
        problems = [
            str(item) for item in compare(kind=UNRECORDED_KIND, shape=UNRECORDED_KIND_SHAPE, fixture=SYNTHETIC_FIXTURE)
        ]
    assert len(problems) == 1, f"compare gave {len(problems)} problems for the unrecorded kind, not one: {problems}"
    unnamed = [key for key in (UNRECORDED_KIND, *UNRECORDED_KIND_SHAPE) if not _names(problem=problems[0], key=key)]
    untyped = sorted({name for name in UNRECORDED_KIND_SHAPE.values() if name not in problems[0]})
    assert not unnamed and not untyped, (
        f"the unrecorded-kind problem lacks {unnamed} and the types {untyped} of the observed shape: {problems[0]!r}"
    )


# The first example loads the subject and the guard by path; a deadline would time that one-time cost against the later
# examples and report it as unreliable timing (`test/test_github_api_ci_properties.py`).
@settings(deadline=None)
@given(data=st.data())
def test_compare_problems_are_the_missing_required_and_the_mistyped_recorded_keys(data: st.DataObject) -> None:
    """AC-6.3 property, UB-3: for any kind of the committed fixtures and any observed shape of it
    (``_observed_shapes``), ``compare``'s problems are exactly the required keys missing plus the recorded keys whose
    type is not recorded (``_expected_keys``): one problem per such key, each key named by a problem of its own; an
    unrecorded key is none. The guard is entered in the body, never through a fixture."""
    with _offline_guard():
        compare = _shapes_member(name=NAME_COMPARE)
        fixtures = _fixture_files()
        malformed = [problem for fixture in fixtures for problem in _content_problems(fixture=fixture)]
        assert not malformed, "the shape fixtures break AC-6.4's content rule:\n" + "\n".join(malformed)
        documents = {fixture.name: fixture.document for fixture in fixtures}
        kinds = [(name, kind) for name, document in sorted(documents.items()) for kind in sorted(document)]
        name, kind = data.draw(strategy=st.sampled_from(elements=kinds), label="fixture and kind")
        entry = documents[name][kind]
        shape = data.draw(strategy=_observed_shapes(entry=entry), label="observed shape")
        problems = [str(item) for item in compare(kind=kind, shape=shape, fixture=documents[name])]
    expected = _expected_keys(entry=entry, shape=shape)
    _assert_problems_name(keys=expected, problems=problems, case=f"{name} {kind} {shape}")
