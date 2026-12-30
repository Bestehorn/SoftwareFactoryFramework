"""The stream file of a client-contract session (issue #99, design "Sessions", "The capture hook and the shapes").

A session started with ``--output-format stream-json --verbose`` writes one JSON object per line to its standard output,
which ``session_builder.start`` sends to a file. ``read_events`` reads that file back in order; ``kind_of`` names an
event's kind as the shape fixtures key it; ``init_event``, ``final_result`` and ``index_of`` find the events a scenario
judges. Every key of a stream event or a result that more than one module reads is a constant here, defined once and
imported by the modules that share it (design Components).

Standard library only, and no import of another helper: ``test/test_payload_shapes.py`` loads this file alone, and
``session_builder.py`` imports it by module name (design "Collection"). An event the stream does not hold is answered
``None``, never raised: its absence is what a scenario judges, and the scenario raises its own precondition error
(``session_builder.ContractSessionError``) naming what was missing.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

TEXT_ENCODING = "utf-8"

# --- Every event's keys (code.claude.com/docs/en/headless; design "The capture hook and the shapes") ----------------
KEY_TYPE = "type"
KEY_SUBTYPE = "subtype"
KEY_SESSION_ID = "session_id"
#: A hook payload's key: its kind (design "The capture hook and the shapes").
KEY_HOOK_EVENT_NAME = "hook_event_name"
#: ``kind_of``'s join of ``type`` and ``subtype`` (``system/init``).
KIND_SEPARATOR = "/"

# --- The event types and subtypes the scenarios judge ---------------------------------------------------------------
TYPE_SYSTEM = "system"
TYPE_ASSISTANT = "assistant"
TYPE_USER = "user"
TYPE_RESULT = "result"
SUBTYPE_INIT = "init"
SUBTYPE_HOOK_STARTED = "hook_started"
SUBTYPE_HOOK_RESPONSE = "hook_response"
SUBTYPE_API_RETRY = "api_retry"
SUBTYPE_SUCCESS = "success"
KIND_INIT = TYPE_SYSTEM + KIND_SEPARATOR + SUBTYPE_INIT
KIND_HOOK_STARTED = TYPE_SYSTEM + KIND_SEPARATOR + SUBTYPE_HOOK_STARTED
KIND_HOOK_RESPONSE = TYPE_SYSTEM + KIND_SEPARATOR + SUBTYPE_HOOK_RESPONSE
KIND_API_RETRY = TYPE_SYSTEM + KIND_SEPARATOR + SUBTYPE_API_RETRY

# --- ``system/init`` ------------------------------------------------------------------------------------------------
KEY_CLAUDE_CODE_VERSION = "claude_code_version"
KEY_MODEL = "model"

# --- ``system/hook_started`` and ``system/hook_response`` -----------------------------------------------------------
KEY_HOOK_ID = "hook_id"
KEY_HOOK_EVENT = "hook_event"

# --- ``assistant`` and ``user`` events, and the error of an ``assistant`` event or a ``system/api_retry`` -------------
KEY_MESSAGE = "message"
#: ``message.id``: the events of one step share it (code.claude.com/docs/en/agent-sdk/cost-tracking).
KEY_MESSAGE_ID = "id"
KEY_CONTENT = "content"
#: Absent from main-loop events (design "Scenario: `contract_cold_resume.py`").
KEY_PARENT_TOOL_USE_ID = "parent_tool_use_id"
KEY_ERROR = "error"

# --- ``result`` events ----------------------------------------------------------------------------------------------
KEY_IS_ERROR = "is_error"
KEY_TERMINAL_REASON = "terminal_reason"
#: The result text.
KEY_RESULT = "result"
KEY_TOTAL_COST_USD = "total_cost_usd"
#: ``usage``, of a result and of an ``assistant`` event's ``message``.
KEY_USAGE = "usage"
KEY_INPUT_TOKENS = "input_tokens"
KEY_CACHE_CREATION_INPUT_TOKENS = "cache_creation_input_tokens"
KEY_OUTPUT_TOKENS = "output_tokens"
#: Per-model totals, keyed by model id; each entry holds ``outputTokens``.
KEY_MODEL_USAGE = "modelUsage"
KEY_MODEL_OUTPUT_TOKENS = "outputTokens"
KEY_PERMISSION_DENIALS = "permission_denials"

#: The keys ``shape_of`` flattens one level, by event ``type`` (design "The capture hook and the shapes").
NESTED_BY_TYPE: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {
        TYPE_RESULT: (KEY_USAGE,),
        TYPE_ASSISTANT: (KEY_MESSAGE,),
        TYPE_USER: (KEY_MESSAGE,),
    }
)

#: The ``details`` keys of a ``StreamFormatError``.
DETAIL_PATH = "path"
DETAIL_LINE = "line"
DETAIL_KEYS = "keys"


class StreamFormatError(ValueError):
    """A stream line or an event that is not what the stream format gives: a line that is no JSON object, an event
    with neither ``type`` nor ``hook_event_name``; ``details`` carries structured context, if any."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = details


def _parsed_line(*, path: Path, number: int, line: str) -> Dict[str, Any]:
    """The JSON object on line ``number`` of ``path``; anything else raises ``StreamFormatError``."""
    location = {DETAIL_PATH: str(path), DETAIL_LINE: number}
    try:
        event = json.loads(s=line)
    except ValueError as exc:
        raise StreamFormatError(message=f"{path} line {number} is not JSON: {exc}", details=location) from exc
    if not isinstance(event, dict):
        raise StreamFormatError(
            message=f"{path} line {number} holds a {type(event).__name__}, not a JSON object", details=location
        )
    return event


def read_events(*, path: Path) -> List[Dict[str, Any]]:
    """The events of the stream file ``path``, one JSON object per non-blank line, in the order written. A line that
    is not a JSON object raises ``StreamFormatError`` naming the file and the line."""
    lines = path.read_text(encoding=TEXT_ENCODING).splitlines()
    return [
        _parsed_line(path=path, number=number, line=line)
        for number, line in enumerate(iterable=lines, start=1)
        if line.strip()
    ]


def kind_of(*, event: Mapping[str, Any]) -> str:
    """``event``'s kind, as the shape fixtures key it: its ``type``, or ``type/subtype`` when it has a ``subtype``. A
    hook payload, which has no ``type``, is of the kind its ``hook_event_name`` names. An event with neither raises
    ``StreamFormatError``."""
    if KEY_TYPE in event:
        kind = str(event[KEY_TYPE])
        subtype = event.get(KEY_SUBTYPE)
        return kind if subtype is None else f"{kind}{KIND_SEPARATOR}{subtype}"
    if KEY_HOOK_EVENT_NAME in event:
        return str(event[KEY_HOOK_EVENT_NAME])
    keys = sorted(event)
    raise StreamFormatError(
        message=f"An event with neither `{KEY_TYPE}` nor `{KEY_HOOK_EVENT_NAME}` has no kind; its keys: {keys}",
        details={DETAIL_KEYS: keys},
    )


def _matches(*, event: Mapping[str, Any], kind: str, fields: Mapping[str, Any]) -> bool:
    """``event`` is of ``kind`` and holds each of ``fields``' keys with its value."""
    if (KEY_TYPE not in event and KEY_HOOK_EVENT_NAME not in event) or kind_of(event=event) != kind:
        return False
    return all(key in event and event[key] == value for key, value in fields.items())


def index_of(
    *,
    events: Sequence[Mapping[str, Any]],
    kind: str,
    fields: Optional[Mapping[str, Any]] = None,
    start: int = 0,
) -> Optional[int]:
    """The position in ``events`` of the first event, at ``start`` or after it, of ``kind`` that holds each of
    ``fields``' keys with its value (``index_of(events=..., kind=KIND_HOOK_STARTED, fields={KEY_HOOK_EVENT: "Stop"})``);
    ``None`` when there is none."""
    wanted = fields or {}
    return next(
        (
            position
            for position in range(start, len(events))
            if _matches(event=events[position], kind=kind, fields=wanted)
        ),
        None,
    )


def init_event(*, events: Sequence[Mapping[str, Any]]) -> Optional[Mapping[str, Any]]:
    """The first ``system/init`` event of ``events``; ``None`` when there is none."""
    position = index_of(events=events, kind=KIND_INIT)
    return None if position is None else events[position]


def final_result(*, events: Sequence[Mapping[str, Any]]) -> Optional[Mapping[str, Any]]:
    """The last ``result`` event of ``events``, since a task notification can follow a result (design "Sessions");
    ``None`` when there is none."""
    results = [event for event in events if event.get(KEY_TYPE) == TYPE_RESULT]
    return results[-1] if results else None
