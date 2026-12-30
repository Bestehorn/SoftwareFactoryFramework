"""The shapes of stream events and hook payloads, judged against the committed fixtures (issue #99, design "The capture
hook and the shapes", AC-6.2 to AC-6.4).

A shape maps each key of a JSON document to the name of its JSON type (``json_type``). ``shape_of`` flattens the keys
its caller names one level into dotted keys (``usage.input_tokens``), so model ids and tool inputs never become keys.
``compare`` judges an observed shape against a fixture, ``schemas/stream_events.json`` or ``schemas/hook_payloads.json``
(``load_fixture``), each of the form ``{kind: {key: {"type": <type name or list of them>, "required": <bool>}}}`` and
holding no value.

Standalone: standard library and ``logging`` only, no import of another helper (design "The capture hook and the
shapes", "Collection"). ``capture_hook.py`` runs under ``-I`` and loads this file by path from its own directory, and
``test/test_payload_shapes.py`` loads it alone, so the capture record's keys and the marker variable are defined here.
``RECORD_HOOK_EVENT_NAME`` and ``RECORD_SESSION_ID`` are the hook payload keys the capture hook copies into its record;
``stream_reader`` names the same payload keys ``KEY_HOOK_EVENT_NAME`` and ``KEY_SESSION_ID``.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

LOGGER = logging.getLogger(__name__)

#: The prefix of the line ``compare`` logs for a key its kind's entry lacks: ``CONTRACT-SHAPE unrecorded <kind> <key>
#: <type>``.
SHAPE_PREFIX = "CONTRACT-SHAPE"

# --- ``json_type``'s vocabulary -------------------------------------------------------------------------------------
JSON_STRING = "string"
JSON_NUMBER = "number"
JSON_BOOLEAN = "boolean"
JSON_NULL = "null"
JSON_OBJECT = "object"
JSON_ARRAY = "array"
JSON_TYPES = (JSON_STRING, JSON_NUMBER, JSON_BOOLEAN, JSON_NULL, JSON_OBJECT, JSON_ARRAY)
#: The Python types of a parsed JSON value and their names, ``bool`` before the numbers it subclasses.
PYTHON_TYPES: Tuple[Tuple[Tuple[type, ...], str], ...] = (
    ((bool,), JSON_BOOLEAN),
    ((int, float), JSON_NUMBER),
    ((str,), JSON_STRING),
    ((type(None),), JSON_NULL),
    ((dict,), JSON_OBJECT),
    ((list,), JSON_ARRAY),
)

# --- A fixture record's keys ----------------------------------------------------------------------------------------
FIXTURE_TYPE = "type"
FIXTURE_REQUIRED = "required"
#: The join of a flattened key and its child (``message.id``).
KEY_SEPARATOR = "."

# --- The capture record: one JSON line per hook payload (design "The capture hook and the shapes") -----------------
RECORD_HOOK_EVENT_NAME = "hook_event_name"
RECORD_SESSION_ID = "session_id"
#: The payload's shape, ``shape_of`` with nothing flattened.
RECORD_SHAPE = "shape"
#: The value of ``MARKER_VARIABLE`` in the hook's environment, or null.
RECORD_MARKER = "marker"
MARKER_VARIABLE = "SFF_CONTRACT_MARKER"

# --- The fixtures ---------------------------------------------------------------------------------------------------
SCHEMAS_DIRECTORY = Path(__file__).resolve().parent / "schemas"
STREAM_FIXTURE = SCHEMAS_DIRECTORY / "stream_events.json"
HOOK_FIXTURE = SCHEMAS_DIRECTORY / "hook_payloads.json"

#: The ``details`` keys of a ``ShapeError``.
DETAIL_VALUE_TYPE = "value_type"
DETAIL_PATH = "path"
DETAIL_KIND = "kind"
DETAIL_KEY = "key"


class ShapeError(ValueError):
    """A value or a fixture this module cannot judge: a value that is no parsed JSON value, a fixture that is no object
    of kinds, a record whose ``type`` is neither a type name nor a list of them; ``details`` carries structured context,
    if any."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = details


def json_type(*, value: Any) -> str:
    """The name of ``value``'s JSON type: ``string``, ``number``, ``boolean``, ``null``, ``object`` or ``array``;
    ``True`` and ``False`` are booleans, not numbers. A value no JSON parse gives raises ``ShapeError``."""
    for python_types, name in PYTHON_TYPES:
        if isinstance(value, python_types):
            return name
    value_type = type(value).__name__
    raise ShapeError(message=f"A {value_type} is no JSON value", details={DETAIL_VALUE_TYPE: value_type})


def shape_of(*, document: Mapping[str, Any], nested: Sequence[str]) -> Dict[str, str]:
    """``document``'s shape: each key and the name of its value's type. A key named in ``nested`` whose value is an
    object is replaced by its children's dotted keys, one level deep (``usage`` becomes ``usage.input_tokens`` and
    the like); every other object stays ``object``."""
    shape: Dict[str, str] = {}
    for key, value in document.items():
        if key in nested and isinstance(value, dict):
            for child, child_value in value.items():
                shape[f"{key}{KEY_SEPARATOR}{child}"] = json_type(value=child_value)
        else:
            shape[key] = json_type(value=value)
    return shape


def load_fixture(*, path: Path) -> Dict[str, Any]:
    """The fixture file ``path``, parsed (the JSON parser detects its UTF-8). A file that holds no JSON object raises
    ``ShapeError``; one that holds no JSON raises ``json.JSONDecodeError``."""
    document = json.loads(s=path.read_bytes())
    if not isinstance(document, dict):
        raise ShapeError(
            message=f"The shape fixture {path} holds a {type(document).__name__}, not an object of kinds",
            details={DETAIL_PATH: str(path)},
        )
    return document


def _recorded_types(*, kind: str, key: str, record: Mapping[str, Any]) -> Tuple[str, ...]:
    """The type names the record of ``key`` in ``kind``'s entry allows: its one name, or its list of names."""
    spec = record[FIXTURE_TYPE]
    if isinstance(spec, str):
        return (spec,)
    if isinstance(spec, list) and spec and all(isinstance(name, str) for name in spec):
        return tuple(spec)
    raise ShapeError(
        message=f"{kind}: the record of {key} has the type {spec!r}, neither a type name nor a list of them",
        details={DETAIL_KIND: kind, DETAIL_KEY: key},
    )


def _key_problem(*, kind: str, key: str, record: Mapping[str, Any], shape: Mapping[str, str]) -> Optional[str]:
    """The problem of one recorded key: a required key ``shape`` lacks, or a key ``shape`` carries with a type its
    record does not allow; ``None`` when there is none."""
    if key not in shape:
        return f"{kind}: the required key {key} is missing" if record[FIXTURE_REQUIRED] else None
    allowed = _recorded_types(kind=kind, key=key, record=record)
    if shape[key] in allowed:
        return None
    return f"{kind}: the key {key} is {shape[key]}, not {' or '.join(allowed)}"


def _unrecorded_kind_problem(*, kind: str, shape: Mapping[str, str]) -> str:
    """The one problem of a kind the fixture lacks, printing the observed shape so the kind can be added."""
    observed = json.dumps(obj=dict(shape), sort_keys=True)
    return f"{kind}: the kind is not recorded in the fixture; its observed shape: {observed}"


def compare(*, kind: str, shape: Mapping[str, str], fixture: Mapping[str, Any]) -> List[str]:
    """The problems of ``shape``, observed for ``kind``, against ``fixture`` (a parsed fixture file): one per required
    key the shape lacks and one per recorded key whose type the record does not allow, each naming its key; one for a
    kind the fixture lacks, printing the shape. A key the kind's entry lacks is no problem: it is logged as
    ``CONTRACT-SHAPE unrecorded <kind> <key> <type>``."""
    entry = fixture.get(kind)
    if entry is None:
        return [_unrecorded_kind_problem(kind=kind, shape=shape)]
    found = (_key_problem(kind=kind, key=key, record=record, shape=shape) for key, record in entry.items())
    problems = [problem for problem in found if problem is not None]
    for key in sorted(set(shape) - set(entry)):
        LOGGER.info("%s unrecorded %s %s %s", SHAPE_PREFIX, kind, key, shape[key])
    return problems
