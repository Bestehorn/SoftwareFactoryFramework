"""The resumed-session scenario of the client-contract suite (issue #99, design "Scenario: `contract_resume.py`"; AC-5.2
to AC-5.4, AC-6.1, AC-7.1, AC-7.2, and AC-2.2, AC-2.3, AC-4.1, AC-4.2, AC-6.2, AC-6.3 as every scenario does).

One session id ``S`` runs twice in the installed clone, each run a keeper leg (``session_builder.arguments``). Run 1
starts it with ``--session-id S`` and a settings file whose capture hook writes ``capture-1.jsonl``. Run 2 resumes it
with ``--resume S`` and a second settings file whose capture hook writes ``capture-2.jsonl`` and whose ``env`` block
adds ``SFF_CONTRACT_MARKER`` with a fresh value ``M`` that the first file lacks. Both runs must complete as
``(False, "success")``.

The scenario judges eight design-note signals from what the runs showed and logs each as a verdict line before it
asserts:

- ``§2 Hook check``, after run 1: ``session-start-events``, ``run-directory`` and ``seeded-line`` (AC-6.1);
- ``§6.2``, after run 2: ``settings-again`` (AC-5.4), judged and logged before the ``session-id`` precondition, then
  ``session-id`` (AC-5.2) and ``single-seed`` (AC-5.3);
- ``§6.7``, after run 2: ``cost-and-usage`` (AC-7.1) and ``resume-total`` (AC-7.2).

It also compares every event of both streams and every capture record with the committed shape fixtures (AC-6.2,
AC-6.3). A verdict is computed from the observation alone. ``RELIED_ON`` holds what the plan relies on, and a verdict
that differs from it is a collected problem, never a changed verdict (AC-4.2). A failed precondition raises
``session_builder.ContractSessionError`` naming what was missing, and the signal it guards gets no verdict; verdicts
judged before it stay logged. Each shape problem is also logged when it is found, so a later precondition failure still
leaves it in the job log. The scenario ends with one ``assert not problems`` that lists every problem.

``capture_hook.py`` is named by path only, never imported. The helpers are imported by module name (design
"Collection").

Run: only in the CI ``client-contract`` job, as ``python scripts/run_tests.py --workers 1 test/client_contract``.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Sequence, Tuple

import payload_shapes
import session_builder
import settings_writer
import stream_reader
import verdict_log

logger = logging.getLogger(name=__name__)

SUITE_DIRECTORY = Path(__file__).resolve().parent
#: The hook-payload recorder the settings files register, named by path only (design "The capture hook and the shapes").
CAPTURE_HOOK = SUITE_DIRECTORY / "capture_hook.py"

# --- The scenario's files, all in the workspace that teardown removes ----------------------------------------------
FIRST_SETTINGS_NAME = "settings-1.json"
SECOND_SETTINGS_NAME = "settings-2.json"
FIRST_CAPTURE_NAME = "capture-1.jsonl"
SECOND_CAPTURE_NAME = "capture-2.jsonl"
FIRST_STREAM_NAME = "stream-1.jsonl"
SECOND_STREAM_NAME = "stream-2.jsonl"

# --- The run's state, as `src/hooks/gate_session_register.py` and `hooklib.decision_log` write it ------------------
RESUME_STATE_NAME = "resume_state.md"
SESSION_REGISTER = "session-register"
SEEDED = "SEEDED"
#: The start of the header line the gate writes once into a new ``resume_state.md``.
SEED_HEADER_PREFIX = f"Seeded by `{SESSION_REGISTER}` at"
#: The gate's run id is the session id's first eight characters; its ``SEEDED`` detail starts ``run=<run id> ``.
RUN_KEY_LENGTH = 8
SEEDED_RUN_FIELD = "run="
SEEDED_FIELD_END = " "
#: One ``<stamp>\t<name>\t<decision>\t<detail>`` line per gate invocation.
DECISION_SEPARATOR = "\t"
DECISION_FIELD_COUNT = 4
DECISION_DETAIL_FIELD = 3

#: The hook event whose stream events and capture records the scenario looks for.
HOOK_EVENT_SESSION_START = "SessionStart"

# --- The plans (design "Scenario: `contract_resume.py`") -------------------------------------------------------------
READY_PROMPT = "Reply with the single word READY."
DONE_PROMPT = "Reply with the single word DONE."
FIRST_PLAN = session_builder.SessionPlan(
    name="resume-run-1",
    prompt=READY_PROMPT,
    max_turns=session_builder.MAX_TURNS_REPLY,
    resume=False,
    include_hook_events=False,
)
RESUMED_PLAN = session_builder.SessionPlan(
    name="resume-run-2",
    prompt=DONE_PROMPT,
    max_turns=session_builder.MAX_TURNS_REPLY,
    resume=True,
    include_hook_events=False,
)
PLANS = (FIRST_PLAN, RESUMED_PLAN)
#: Both runs must complete.
ACCEPT_COMPLETED: Tuple[Tuple[bool, str], ...] = ((False, stream_reader.SUBTYPE_SUCCESS),)

# --- The judged assumptions and their signals ------------------------------------------------------------------------
ASSUMPTION_HOOK_CHECK = "§2 Hook check"
ASSUMPTION_RESUME = "§6.2"
ASSUMPTION_SIGNALS = "§6.7"
SIGNAL_SESSION_START_EVENTS = "session-start-events"
SIGNAL_RUN_DIRECTORY = "run-directory"
SIGNAL_SEEDED_LINE = "seeded-line"
SIGNAL_SETTINGS_AGAIN = "settings-again"
SIGNAL_SESSION_ID = "session-id"
SIGNAL_SINGLE_SEED = "single-seed"
SIGNAL_COST_AND_USAGE = "cost-and-usage"
SIGNAL_RESUME_TOTAL = "resume-total"

#: The verdict the plan relies on for each (assumption, signal) pair this scenario judges (design "Verdict lines").
RELIED_ON: Mapping[Tuple[str, str], str] = MappingProxyType(
    {
        (ASSUMPTION_HOOK_CHECK, SIGNAL_SESSION_START_EVENTS): verdict_log.PROVEN,
        (ASSUMPTION_HOOK_CHECK, SIGNAL_RUN_DIRECTORY): verdict_log.PROVEN,
        (ASSUMPTION_HOOK_CHECK, SIGNAL_SEEDED_LINE): verdict_log.PROVEN,
        (ASSUMPTION_RESUME, SIGNAL_SETTINGS_AGAIN): verdict_log.PROVEN,
        (ASSUMPTION_RESUME, SIGNAL_SESSION_ID): verdict_log.PROVEN,
        (ASSUMPTION_RESUME, SIGNAL_SINGLE_SEED): verdict_log.PROVEN,
        (ASSUMPTION_SIGNALS, SIGNAL_COST_AND_USAGE): verdict_log.PROVEN,
        (ASSUMPTION_SIGNALS, SIGNAL_RESUME_TOTAL): verdict_log.PROVEN,
    }
)

# --- The usage sums and the type of an absent key ---------------------------------------------------------------------
#: The three token counts of a result's ``usage`` that design note §4 "Accounting" sums.
USAGE_TOKEN_KEYS = (
    stream_reader.KEY_INPUT_TOKENS,
    stream_reader.KEY_CACHE_CREATION_INPUT_TOKENS,
    stream_reader.KEY_OUTPUT_TOKENS,
)
#: The type category of a key a document does not hold.
ABSENT = "absent"

# --- The observed values of the verdict lines (counts, booleans, categories, costs, token sums) ---------------------
OBSERVED_STARTED = "session_start_started_before_init"
OBSERVED_ANSWERED = "session_start_answered_before_init"
OBSERVED_RESUME_STATE = "resume_state_is_file"
OBSERVED_SEEDED_LINES = "seeded_lines"
OBSERVED_SEEDED_FOR_RUN = "seeded_lines_for_run"
OBSERVED_SECOND_CAPTURE_FILE = "second_capture_file"
OBSERVED_FIRST_RECORDS = "first_records"
OBSERVED_FIRST_UNMARKED = "first_records_without_marker"
OBSERVED_SECOND_RECORDS = "second_records"
OBSERVED_SECOND_MARKED = "second_records_with_marker"
OBSERVED_FIRST_WITH_SESSION = "first_records_with_session"
OBSERVED_SECOND_WITH_SESSION = "second_records_with_session"
OBSERVED_SEEDS_AFTER_FIRST = "seed_lines_after_first"
OBSERVED_SEEDS_AFTER_SECOND = "seed_lines_after_second"
OBSERVED_SEED_UNCHANGED = "seed_line_unchanged"
OBSERVED_FIRST_RESULT = "first_result"
OBSERVED_SECOND_RESULT = "second_result"
OBSERVED_COST_TYPE = "total_cost_usd_type"
OBSERVED_USAGE_TYPE = "usage_type"
OBSERVED_TOKEN_TYPES = "token_types"
OBSERVED_FIRST_COST = "first_total_cost_usd"
OBSERVED_SECOND_COST = "second_total_cost_usd"
OBSERVED_FIRST_MODEL_OUTPUT = "first_model_output_tokens"
OBSERVED_SECOND_MODEL_OUTPUT = "second_model_output_tokens"
OBSERVED_SECOND_OUTPUT = "second_output_tokens"
OBSERVED_COST_INCLUDES_FIRST = "cost_includes_first"
OBSERVED_OUTPUT_INCLUDES_FIRST = "model_output_includes_first"

#: The ``details`` keys of the scenario's own precondition errors.
DETAIL_SIGNAL = "signal"
DETAIL_MISSING = "missing"
DETAIL_KEYS = "keys"
DETAIL_COUNT = "count"
DETAIL_PATH = "path"


@dataclass(frozen=True)
class Observation:
    """What one signal showed: whether it proves its assumption, and the observed values its verdict line logs."""

    proven: bool
    observed: Dict[str, Any]


# --- Running a session -----------------------------------------------------------------------------------------------


def _require_capture_hook() -> None:
    """Refuses to start a session while ``capture_hook.py`` is missing: absent capture files would otherwise read as
    a refuted ``§6.2`` verdict."""
    if not CAPTURE_HOOK.is_file():
        raise session_builder.ContractSuiteError(
            message=f"The capture hook {CAPTURE_HOOK} does not exist, so no hook payload can be recorded",
            details={DETAIL_PATH: str(CAPTURE_HOOK)},
        )


def _require_new_run(*, run_directory: Path) -> None:
    """The precondition before run 1: the session's run directory does not exist yet."""
    if run_directory.exists():
        raise session_builder.ContractSessionError(
            message=f"The run directory {run_directory} exists before the first run, so the run is not new",
            details={DETAIL_PATH: str(run_directory)},
        )


def _run_session(
    *, plan: session_builder.SessionPlan, session_id: str, settings_file: Path, cwd: Path, stream_path: Path
) -> session_builder.SessionRun:
    """``plan``'s session, started through ``session_builder.start`` under the session bound and waited for."""
    handle = session_builder.start(
        plan=plan,
        session_id=session_id,
        settings_file=settings_file,
        cwd=cwd,
        stream_path=stream_path,
        timeout_seconds=session_builder.SESSION_TIMEOUT_SECONDS,
    )
    return handle.wait()


def _init_of(*, run: session_builder.SessionRun) -> Mapping[str, Any]:
    """``run``'s first ``system/init`` event, which must carry the client version a verdict line logs; otherwise
    ``ContractSessionError`` naming the plan."""
    init = stream_reader.init_event(events=run.events)
    if init is None or stream_reader.KEY_CLAUDE_CODE_VERSION not in init:
        raise session_builder.ContractSessionError(
            message=(
                f"The session of plan {run.plan.name} wrote no `{stream_reader.KIND_INIT}` event carrying "
                f"`{stream_reader.KEY_CLAUDE_CODE_VERSION}`"
            ),
            details={session_builder.DETAIL_PLAN: run.plan.name},
        )
    return init


# --- The shapes ------------------------------------------------------------------------------------------------------


def _distinct_logged(*, source: str, problems: Sequence[str]) -> List[str]:
    """``problems``, each prefixed with ``source`` and kept once, in order; each is logged as it is found."""
    found = list(dict.fromkeys(f"{source}: {problem}" for problem in problems))
    for problem in found:
        logger.warning("%s problem %s", payload_shapes.SHAPE_PREFIX, problem)
    return found


def _stream_shape_problems(*, run: session_builder.SessionRun, fixture: Mapping[str, Any]) -> List[str]:
    """The shape problems of every event of ``run``'s stream against the stream fixture."""
    problems: List[str] = []
    for event in run.events:
        nested = stream_reader.NESTED_BY_TYPE.get(str(event.get(stream_reader.KEY_TYPE)), ())
        shape = payload_shapes.shape_of(document=event, nested=nested)
        problems += payload_shapes.compare(kind=stream_reader.kind_of(event=event), shape=shape, fixture=fixture)
    return _distinct_logged(source=run.plan.name, problems=problems)


def _capture_records(*, path: Path) -> List[Dict[str, Any]]:
    """The capture records of ``path``, one JSON object per line; none when the file does not exist."""
    if not path.is_file():
        return []
    return stream_reader.read_events(path=path)


def _record_shape_problems(
    *, records: Sequence[Mapping[str, Any]], source: str, fixture: Mapping[str, Any]
) -> List[str]:
    """The shape problems of every capture record against the hook fixture, each record of the kind its
    ``hook_event_name`` names."""
    problems: List[str] = []
    for record in records:
        kind = stream_reader.kind_of(event=record)
        shape = record.get(payload_shapes.RECORD_SHAPE)
        if isinstance(shape, dict):
            problems += payload_shapes.compare(kind=kind, shape=shape, fixture=fixture)
        else:
            problems.append(f"{kind}: the capture record holds no `{payload_shapes.RECORD_SHAPE}` object")
    return _distinct_logged(source=source, problems=problems)


# --- §2 Hook check (AC-6.1) ------------------------------------------------------------------------------------------


def _session_start_events(*, events: Sequence[Mapping[str, Any]]) -> Observation:
    """Proven iff a ``system/hook_started`` of ``SessionStart`` and a ``system/hook_response`` with the same
    ``hook_id`` both come before the first ``system/init``."""
    position = stream_reader.index_of(events=events, kind=stream_reader.KIND_INIT)
    before_init = events[: len(events) if position is None else position]
    started = [
        event.get(stream_reader.KEY_HOOK_ID)
        for event in before_init
        if stream_reader.kind_of(event=event) == stream_reader.KIND_HOOK_STARTED
        and event.get(stream_reader.KEY_HOOK_EVENT) == HOOK_EVENT_SESSION_START
    ]
    answered = {
        event.get(stream_reader.KEY_HOOK_ID)
        for event in before_init
        if stream_reader.kind_of(event=event) == stream_reader.KIND_HOOK_RESPONSE
        and isinstance(event.get(stream_reader.KEY_HOOK_ID), str)
    }
    paired = [hook_id for hook_id in started if isinstance(hook_id, str) and hook_id in answered]
    return Observation(
        proven=bool(paired),
        observed={OBSERVED_STARTED: len(started), OBSERVED_ANSWERED: len(paired)},
    )


def _run_directory(*, resume_state: Path) -> Observation:
    """Proven iff the run directory's ``resume_state.md`` is a file."""
    is_file = resume_state.is_file()
    return Observation(proven=is_file, observed={OBSERVED_RESUME_STATE: is_file})


def _decision_detail(*, line: str) -> str:
    """The detail field of one ``hooklib.decision_log`` line; empty when the line has no such field."""
    fields = line.split(sep=DECISION_SEPARATOR, maxsplit=DECISION_FIELD_COUNT - 1)
    return fields[DECISION_DETAIL_FIELD] if len(fields) == DECISION_FIELD_COUNT else ""


def _seeded_line(*, lines: Sequence[str], session_id: str) -> Observation:
    """Proven iff a ``session-register`` ``SEEDED`` line's detail starts with ``run=<S[:8]> ``."""
    expected = f"{SEEDED_RUN_FIELD}{session_id[:RUN_KEY_LENGTH]}{SEEDED_FIELD_END}"
    matching = [line for line in lines if _decision_detail(line=line).startswith(expected)]
    return Observation(
        proven=bool(matching),
        observed={OBSERVED_SEEDED_LINES: len(lines), OBSERVED_SEEDED_FOR_RUN: len(matching)},
    )


# --- §6.2 (AC-5.2 to AC-5.4) -----------------------------------------------------------------------------------------


def _seed_headers(*, path: Path) -> List[str]:
    """The lines of ``resume_state.md`` that start with the ``session-register`` header; none when there is no file."""
    if not path.is_file():
        return []
    lines = path.read_text(encoding=stream_reader.TEXT_ENCODING).splitlines()
    return [line for line in lines if line.startswith(SEED_HEADER_PREFIX)]


def _settings_again(
    *,
    first_records: Sequence[Mapping[str, Any]],
    second_records: Sequence[Mapping[str, Any]],
    second_capture: Path,
    marker: str,
) -> Observation:
    """Proven iff the second capture file holds at least one record, every one with ``marker``, and every record of
    the first has a null marker; an absent or empty second file refutes it."""
    marked = [record for record in second_records if record.get(payload_shapes.RECORD_MARKER) == marker]
    unmarked = [record for record in first_records if record.get(payload_shapes.RECORD_MARKER) is None]
    proven = bool(second_records) and len(marked) == len(second_records) and len(unmarked) == len(first_records)
    return Observation(
        proven=proven,
        observed={
            OBSERVED_SECOND_CAPTURE_FILE: second_capture.is_file(),
            OBSERVED_FIRST_RECORDS: len(first_records),
            OBSERVED_FIRST_UNMARKED: len(unmarked),
            OBSERVED_SECOND_RECORDS: len(second_records),
            OBSERVED_SECOND_MARKED: len(marked),
        },
    )


def _without_session_start(*, captures: Mapping[str, Sequence[Mapping[str, Any]]]) -> List[str]:
    """The names of the capture files that hold no ``SessionStart`` record."""
    return [
        name
        for name, records in captures.items()
        if not any(record.get(payload_shapes.RECORD_HOOK_EVENT_NAME) == HOOK_EVENT_SESSION_START for record in records)
    ]


def _session_id(
    *, first_records: Sequence[Mapping[str, Any]], second_records: Sequence[Mapping[str, Any]], session_id: str
) -> Observation:
    """Proven iff every record of both capture files carries ``session_id``."""
    first_with = [record for record in first_records if record.get(payload_shapes.RECORD_SESSION_ID) == session_id]
    second_with = [record for record in second_records if record.get(payload_shapes.RECORD_SESSION_ID) == session_id]
    return Observation(
        proven=len(first_with) == len(first_records) and len(second_with) == len(second_records),
        observed={
            OBSERVED_FIRST_RECORDS: len(first_records),
            OBSERVED_FIRST_WITH_SESSION: len(first_with),
            OBSERVED_SECOND_RECORDS: len(second_records),
            OBSERVED_SECOND_WITH_SESSION: len(second_with),
        },
    )


def _single_seed(*, after_first: Sequence[str], after_second: Sequence[str]) -> Observation:
    """Proven iff, after run 2, ``resume_state.md`` holds exactly one header and it is run 1's. The precondition,
    exactly one header after run 1, raises ``ContractSessionError`` when it fails."""
    if len(after_first) != 1:
        raise session_builder.ContractSessionError(
            message=(
                f"§6.2 single-seed precondition: {RESUME_STATE_NAME} held {len(after_first)} lines starting "
                f"{SEED_HEADER_PREFIX!r} after the first run, not one"
            ),
            details={DETAIL_SIGNAL: SIGNAL_SINGLE_SEED, DETAIL_COUNT: len(after_first)},
        )
    unchanged = list(after_second) == list(after_first)
    return Observation(
        proven=len(after_second) == 1 and unchanged,
        observed={
            OBSERVED_SEEDS_AFTER_FIRST: len(after_first),
            OBSERVED_SEEDS_AFTER_SECOND: len(after_second),
            OBSERVED_SEED_UNCHANGED: unchanged,
        },
    )


# --- §6.7 (AC-7.1, AC-7.2) -------------------------------------------------------------------------------------------


def _type_of(*, document: Mapping[str, Any], key: str) -> str:
    """The JSON type name of ``document``'s ``key``, ``absent`` when it has none."""
    return payload_shapes.json_type(value=document[key]) if key in document else ABSENT


def _result_types(*, result: Mapping[str, Any]) -> Dict[str, Any]:
    """The type names of a result's ``total_cost_usd``, ``usage`` and the three token counts of ``usage``."""
    usage = result.get(stream_reader.KEY_USAGE)
    counts: Mapping[str, Any] = usage if isinstance(usage, dict) else {}
    return {
        OBSERVED_COST_TYPE: _type_of(document=result, key=stream_reader.KEY_TOTAL_COST_USD),
        OBSERVED_USAGE_TYPE: _type_of(document=result, key=stream_reader.KEY_USAGE),
        OBSERVED_TOKEN_TYPES: {key: _type_of(document=counts, key=key) for key in USAGE_TOKEN_KEYS},
    }


def _is_numeric(*, types: Mapping[str, Any]) -> bool:
    """``_result_types`` shows a number ``total_cost_usd`` and a ``usage`` object whose token counts are numbers."""
    return (
        types[OBSERVED_COST_TYPE] == payload_shapes.JSON_NUMBER
        and types[OBSERVED_USAGE_TYPE] == payload_shapes.JSON_OBJECT
        and all(name == payload_shapes.JSON_NUMBER for name in types[OBSERVED_TOKEN_TYPES].values())
    )


def _cost_and_usage(*, first: Mapping[str, Any], second: Mapping[str, Any]) -> Observation:
    """Proven iff both results carry a number ``total_cost_usd`` and a ``usage`` object whose ``input_tokens``,
    ``cache_creation_input_tokens`` and ``output_tokens`` are numbers."""
    first_types = _result_types(result=first)
    second_types = _result_types(result=second)
    return Observation(
        proven=_is_numeric(types=first_types) and _is_numeric(types=second_types),
        observed={OBSERVED_FIRST_RESULT: first_types, OBSERVED_SECOND_RESULT: second_types},
    )


def _model_entry(*, run: session_builder.SessionRun, model: Any) -> Mapping[str, Any]:
    """The ``modelUsage`` entry of ``run``'s result keyed by ``model``; an absent entry raises
    ``ContractSessionError`` naming the plan and the keys the result holds."""
    usage = run.result.get(stream_reader.KEY_MODEL_USAGE)
    keys = sorted(str(key) for key in usage) if isinstance(usage, dict) else []
    entry = usage.get(model) if isinstance(usage, dict) and isinstance(model, str) else None
    if not isinstance(entry, dict):
        raise session_builder.ContractSessionError(
            message=(
                f"§6.7 resume-total precondition: the `{stream_reader.KEY_MODEL_USAGE}` of plan {run.plan.name}'s "
                f"result has no entry for the first run's `{stream_reader.KIND_INIT}` model {model!r}; its keys: "
                f"{keys}"
            ),
            details={DETAIL_SIGNAL: SIGNAL_RESUME_TOTAL, session_builder.DETAIL_PLAN: run.plan.name, DETAIL_KEYS: keys},
        )
    return entry


def _resume_total(
    *, first_init: Mapping[str, Any], first: session_builder.SessionRun, second: session_builder.SessionRun
) -> Observation:
    """Proven iff ``total_cost_usd`` of run 2 is at least run 1's, and run 2's ``outputTokens`` for run 1's model is
    at least run 1's plus run 2's own ``usage.output_tokens``. A missing ``modelUsage`` entry or a compared value that
    is not a number raises ``ContractSessionError`` naming it."""
    model = first_init.get(stream_reader.KEY_MODEL)
    first_entry = _model_entry(run=first, model=model)
    second_entry = _model_entry(run=second, model=model)
    second_usage = second.result.get(stream_reader.KEY_USAGE)
    values = {
        OBSERVED_FIRST_COST: first.result.get(stream_reader.KEY_TOTAL_COST_USD),
        OBSERVED_SECOND_COST: second.result.get(stream_reader.KEY_TOTAL_COST_USD),
        OBSERVED_FIRST_MODEL_OUTPUT: first_entry.get(stream_reader.KEY_MODEL_OUTPUT_TOKENS),
        OBSERVED_SECOND_MODEL_OUTPUT: second_entry.get(stream_reader.KEY_MODEL_OUTPUT_TOKENS),
        OBSERVED_SECOND_OUTPUT: (
            second_usage.get(stream_reader.KEY_OUTPUT_TOKENS) if isinstance(second_usage, dict) else None
        ),
    }
    missing = sorted(
        name for name, value in values.items() if payload_shapes.json_type(value=value) != payload_shapes.JSON_NUMBER
    )
    if missing:
        raise session_builder.ContractSessionError(
            message=f"§6.7 resume-total precondition: these compared values are not numbers: {missing}",
            details={DETAIL_SIGNAL: SIGNAL_RESUME_TOTAL, DETAIL_MISSING: missing},
        )
    cost_includes = values[OBSERVED_SECOND_COST] >= values[OBSERVED_FIRST_COST]
    output_includes = (
        values[OBSERVED_SECOND_MODEL_OUTPUT] >= values[OBSERVED_FIRST_MODEL_OUTPUT] + values[OBSERVED_SECOND_OUTPUT]
    )
    return Observation(
        proven=cost_includes and output_includes,
        observed={
            **values,
            OBSERVED_COST_INCLUDES_FIRST: cost_includes,
            OBSERVED_OUTPUT_INCLUDES_FIRST: output_includes,
        },
    )


# --- The scenario ----------------------------------------------------------------------------------------------------


def test_a_resumed_session_keeps_its_run(installed_clone: Any) -> None:
    """AC-5.2 to AC-5.4, AC-6.1, AC-7.1, AC-7.2: a session started with ``--session-id S`` and resumed with
    ``--resume S`` and a second settings file keeps its run, its hooks see S, the second file is in effect, the run is
    seeded once, and the resumed result's totals include the first run's. Every verdict is logged before the one
    assertion, which lists every expectation and shape problem."""
    session_id = str(uuid.uuid4())
    marker = uuid.uuid4().hex
    clone = installed_clone.clone
    workspace = clone.parent
    first_settings = workspace / FIRST_SETTINGS_NAME
    second_settings = workspace / SECOND_SETTINGS_NAME
    first_capture = workspace / FIRST_CAPTURE_NAME
    second_capture = workspace / SECOND_CAPTURE_NAME
    _require_capture_hook()
    settings_writer.write_settings(path=first_settings, capture=(CAPTURE_HOOK, first_capture))
    settings_writer.write_settings(
        path=second_settings,
        env_extra={payload_shapes.MARKER_VARIABLE: marker},
        capture=(CAPTURE_HOOK, second_capture),
    )
    run_directory = installed_clone.run_dir(session_id=session_id)
    resume_state = run_directory / RESUME_STATE_NAME
    _require_new_run(run_directory=run_directory)
    stream_fixture = payload_shapes.load_fixture(path=payload_shapes.STREAM_FIXTURE)
    hook_fixture = payload_shapes.load_fixture(path=payload_shapes.HOOK_FIXTURE)
    verdicts: List[verdict_log.Verdict] = []

    first = _run_session(
        plan=FIRST_PLAN,
        session_id=session_id,
        settings_file=first_settings,
        cwd=clone,
        stream_path=workspace / FIRST_STREAM_NAME,
    )
    first_result = session_builder.require(run=first, accept=ACCEPT_COMPLETED)
    first_init = _init_of(run=first)
    problems = _stream_shape_problems(run=first, fixture=stream_fixture)
    seeds_after_first = _seed_headers(path=resume_state)

    observation = _session_start_events(events=first.events)
    session_start_events = verdict_log.Verdict(
        assumption=ASSUMPTION_HOOK_CHECK,
        signal=SIGNAL_SESSION_START_EVENTS,
        proven=observation.proven,
        observed=observation.observed,
    )
    verdict_log.log_verdict(verdict=session_start_events, init=first_init)
    verdicts.append(session_start_events)

    observation = _run_directory(resume_state=resume_state)
    run_directory_verdict = verdict_log.Verdict(
        assumption=ASSUMPTION_HOOK_CHECK,
        signal=SIGNAL_RUN_DIRECTORY,
        proven=observation.proven,
        observed=observation.observed,
    )
    verdict_log.log_verdict(verdict=run_directory_verdict, init=first_init)
    verdicts.append(run_directory_verdict)

    observation = _seeded_line(
        lines=installed_clone.decision_lines(name=SESSION_REGISTER, decision=SEEDED), session_id=session_id
    )
    seeded_line = verdict_log.Verdict(
        assumption=ASSUMPTION_HOOK_CHECK,
        signal=SIGNAL_SEEDED_LINE,
        proven=observation.proven,
        observed=observation.observed,
    )
    verdict_log.log_verdict(verdict=seeded_line, init=first_init)
    verdicts.append(seeded_line)

    second = _run_session(
        plan=RESUMED_PLAN,
        session_id=session_id,
        settings_file=second_settings,
        cwd=clone,
        stream_path=workspace / SECOND_STREAM_NAME,
    )
    second_result = session_builder.require(run=second, accept=ACCEPT_COMPLETED)
    second_init = _init_of(run=second)
    problems += _stream_shape_problems(run=second, fixture=stream_fixture)
    seeds_after_second = _seed_headers(path=resume_state)
    first_records = _capture_records(path=first_capture)
    second_records = _capture_records(path=second_capture)
    problems += _record_shape_problems(records=first_records, source=FIRST_CAPTURE_NAME, fixture=hook_fixture)
    problems += _record_shape_problems(records=second_records, source=SECOND_CAPTURE_NAME, fixture=hook_fixture)

    observation = _settings_again(
        first_records=first_records, second_records=second_records, second_capture=second_capture, marker=marker
    )
    settings_again = verdict_log.Verdict(
        assumption=ASSUMPTION_RESUME,
        signal=SIGNAL_SETTINGS_AGAIN,
        proven=observation.proven,
        observed=observation.observed,
    )
    verdict_log.log_verdict(verdict=settings_again, init=second_init)
    verdicts.append(settings_again)

    observation = _cost_and_usage(first=first_result, second=second_result)
    cost_and_usage = verdict_log.Verdict(
        assumption=ASSUMPTION_SIGNALS,
        signal=SIGNAL_COST_AND_USAGE,
        proven=observation.proven,
        observed=observation.observed,
    )
    verdict_log.log_verdict(verdict=cost_and_usage, init=second_init)
    verdicts.append(cost_and_usage)

    unstarted = _without_session_start(
        captures={FIRST_CAPTURE_NAME: first_records, SECOND_CAPTURE_NAME: second_records}
    )
    if unstarted:
        raise session_builder.ContractSessionError(
            message=(
                f"§6.2 session-id precondition: no `{HOOK_EVENT_SESSION_START}` capture record in {unstarted}, so "
                "the `--settings` hooks did not run"
            ),
            details={DETAIL_SIGNAL: SIGNAL_SESSION_ID, DETAIL_MISSING: unstarted},
        )
    observation = _session_id(first_records=first_records, second_records=second_records, session_id=session_id)
    session_id_verdict = verdict_log.Verdict(
        assumption=ASSUMPTION_RESUME,
        signal=SIGNAL_SESSION_ID,
        proven=observation.proven,
        observed=observation.observed,
    )
    verdict_log.log_verdict(verdict=session_id_verdict, init=second_init)
    verdicts.append(session_id_verdict)

    observation = _single_seed(after_first=seeds_after_first, after_second=seeds_after_second)
    single_seed = verdict_log.Verdict(
        assumption=ASSUMPTION_RESUME,
        signal=SIGNAL_SINGLE_SEED,
        proven=observation.proven,
        observed=observation.observed,
    )
    verdict_log.log_verdict(verdict=single_seed, init=second_init)
    verdicts.append(single_seed)

    observation = _resume_total(first_init=first_init, first=first, second=second)
    resume_total = verdict_log.Verdict(
        assumption=ASSUMPTION_SIGNALS,
        signal=SIGNAL_RESUME_TOTAL,
        proven=observation.proven,
        observed=observation.observed,
    )
    verdict_log.log_verdict(verdict=resume_total, init=second_init)
    verdicts.append(resume_total)

    expected = (verdict_log.expectation_problem(verdict=verdict, relied_on=RELIED_ON) for verdict in verdicts)
    problems += [problem for problem in expected if problem is not None]
    assert not problems, f"the sessions of plans {FIRST_PLAN.name} and {RESUMED_PLAN.name}:\n" + "\n".join(problems)
