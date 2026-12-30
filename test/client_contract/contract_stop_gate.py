"""A blocking Stop gate holds a ``-p`` session's turn (issue #99, design.md "Scenario: `contract_stop_gate.py`"; AC-5.1,
with AC-2.2, AC-2.3, AC-4.1, AC-4.2, AC-6.2 and AC-6.3).

Before the one session starts, the scenario writes ``run_dir(session_id=S)/resume_state.md`` in its installed clone (the
``installed_clone`` fixture, its own ephemeral repository) as a registered single-issue run with claimed, unfinished
work: ``SESSION_ID``, ``RUN_ID``, ``STATE_DIR``, ``MODE: SINGLE_ISSUE_<SCENARIO_ISSUE>``, ``Status: IN_PROGRESS``,
``Phase: FIX``, ``CURRENT_ISSUE: <SCENARIO_ISSUE>`` and ``AWAITING_USER: none``, plain fields
(``.claude/docs/run-identity.md`` §3 to §5). ``session-register`` seeds only a missing file, so the run is OWNED from
the first hook, and ``issue-loop-gate`` reaches its brake: it blocks the Stop and logs ``BLOCK`` with the detail
``run=<S[:8]> …``.

The session is ``--session-id S`` with hook events in its stream, ``MAX_TURNS_STOP`` turns and the capture hook
(``capture_hook.py``, referenced by path) registered by its settings file. It accepts ``(False, "success")`` and
``(True, "error_max_turns")``: the gate keeps refusing the stop until the client's continuation cap, the gate's own
brake or the turn limit ends the run. Every stream event and every capture record is compared with its shape fixture
(AC-6.2, AC-6.3).

Preconditions, each a ``session_builder.ContractSessionError`` naming what was missing (design "Verdict lines"): a
result among the accepted ones, a ``system/init`` event, and the two signals, a ``BLOCK`` line of the gate for
``run=<S[:8]>`` and a ``system/hook_started`` event whose ``hook_event`` is ``Stop``. The ``§6.1`` verdict, signal
``turn-continues``, is proven iff an ``assistant`` event follows the first Stop ``hook_started``; it is computed from
the observation alone, and a mismatch with ``RELIED_ON`` is a collected problem, never a changed verdict (AC-4.2). The
test ends with one ``assert not problems`` listing every shape and expectation problem.

The helpers are imported by module name under the suite's ``prepend`` mode (design "Collection"). This module runs only
in the CI ``client-contract`` job: ``python scripts/run_tests.py --workers 1 test/client_contract``.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import payload_shapes
import session_builder
import settings_writer
import stream_reader
import verdict_log

#: The Stop-gate session's turn limit (design "Sessions", the table).
MAX_TURNS_STOP = 6
#: The claimed issue number written into the run's state file (design "Sessions", the table).
SCENARIO_ISSUE = 1

#: The one plan: ``--session-id S`` with hook events in the stream.
PLANS: Tuple[session_builder.SessionPlan, ...] = (
    session_builder.SessionPlan(
        name="stop-gate",
        prompt="Reply with the single word OK.",
        max_turns=MAX_TURNS_STOP,
        resume=False,
        include_hook_events=True,
    ),
)
#: The results the session may end with: completed, or stopped by its turn limit while the gate held the turn.
SUBTYPE_MAX_TURNS = "error_max_turns"
ACCEPTED_RESULTS: Tuple[Tuple[bool, str], ...] = (
    (False, stream_reader.SUBTYPE_SUCCESS),
    (True, SUBTYPE_MAX_TURNS),
)

#: The judged assumption (design note §6.1) and its signal.
ASSUMPTION_STOP_HOOK = "§6.1"
SIGNAL_TURN_CONTINUES = "turn-continues"
#: The verdict the plan relies on for each judged (assumption, signal) pair (design "Verdict lines"); AC-9.1 rewrites
#: it.
RELIED_ON: Mapping[Tuple[str, str], str] = MappingProxyType(
    {(ASSUMPTION_STOP_HOOK, SIGNAL_TURN_CONTINUES): verdict_log.PROVEN}
)

#: The capture hook, beside this module; referenced by path and never imported (design "The capture hook and the
#: shapes").
CAPTURE_HOOK = Path(__file__).resolve().parent / "capture_hook.py"
#: The session's files in the scenario's workspace, the clone's parent, which teardown removes.
SETTINGS_NAME = "settings-stop-gate.json"
STREAM_NAME = "stream-stop-gate.jsonl"
CAPTURE_NAME = "capture-stop-gate.jsonl"

# --- The run's state file (design "Scenario: `contract_stop_gate.py`"; .claude/docs/run-identity.md §3 to §5) --------
RESUME_STATE_NAME = "resume_state.md"
TEXT_ENCODING = "utf-8"
LINE_END = "\n"
FIELD_LINE = "{name}: {value}"
FIELD_SESSION_ID = "SESSION_ID"
FIELD_RUN_ID = "RUN_ID"
FIELD_STATE_DIR = "STATE_DIR"
FIELD_MODE = "MODE"
FIELD_STATUS = "Status"
FIELD_PHASE = "Phase"
FIELD_CURRENT_ISSUE = "CURRENT_ISSUE"
FIELD_AWAITING_USER = "AWAITING_USER"
MODE_SINGLE_ISSUE = "SINGLE_ISSUE_{issue}"
STATUS_IN_PROGRESS = "IN_PROGRESS"
PHASE_FIX = "FIX"
NOTHING_AWAITED = "none"

# --- The signals ----------------------------------------------------------------------------------------------------
#: The gate whose block the scenario needs, and its decision, as ``hooklib.decision_log`` writes them.
LOOP_GATE = "issue-loop-gate"
BLOCK_DECISION = "BLOCK"
#: A decision line's fields, ``<stamp>\t<name>\t<decision>\t<detail>``; the detail is the last.
DECISION_SEPARATOR = "\t"
DECISION_SPLITS = 3
#: The start of the brake's detail for the run ``key`` (``gate_issue_loop.py``: ``run=<S[:8]> working …``).
RUN_DETAIL = "run={key} "
#: The hook event whose ``system/hook_started`` events and capture records the scenario counts.
STOP_EVENT = "Stop"
#: The ``details`` key of the precondition error: the signals that were missing.
DETAIL_MISSING = "missing"

NOT_NESTED: Tuple[str, ...] = ()

#: The verdict's observed keys (design "Scenario: `contract_stop_gate.py`").
OBSERVED_BLOCK_LINES = "block_lines"
OBSERVED_STOP_HOOK_STARTED = "stop_hook_started"
OBSERVED_ASSISTANT_AFTER_STOP = "assistant_after_first_stop"
OBSERVED_CAPTURED_STOPS = "captured_stop_records"
OBSERVED_RESULT_SUBTYPE = "result_subtype"


def _write_resume_state(*, installed: Any, session_id: str) -> str:
    """Writes ``installed.run_dir(session_id=session_id)/resume_state.md`` as a single-issue run that claimed
    ``SCENARIO_ISSUE`` and is still working, plain ``Name: value`` lines only, and answers the run's key,
    ``session_id[:8]``, the run directory's name. ``STATE_DIR`` is the run directory relative to the clone."""
    run_dir = installed.run_dir(session_id=session_id)
    run_key = run_dir.name
    fields = (
        (FIELD_SESSION_ID, session_id),
        (FIELD_RUN_ID, run_key),
        (FIELD_STATE_DIR, run_dir.relative_to(installed.clone).as_posix()),
        (FIELD_MODE, MODE_SINGLE_ISSUE.format(issue=SCENARIO_ISSUE)),
        (FIELD_STATUS, STATUS_IN_PROGRESS),
        (FIELD_PHASE, PHASE_FIX),
        (FIELD_CURRENT_ISSUE, str(SCENARIO_ISSUE)),
        (FIELD_AWAITING_USER, NOTHING_AWAITED),
    )
    run_dir.mkdir(parents=True)
    text = "".join(FIELD_LINE.format(name=name, value=value) + LINE_END for name, value in fields)
    (run_dir / RESUME_STATE_NAME).write_text(data=text, encoding=TEXT_ENCODING)
    return run_key


def _capture_records(*, path: Path) -> List[Dict[str, Any]]:
    """The capture hook's records in ``path``, one JSON object per line (``stream_reader.read_events``); none when the
    hook wrote no file. The records are observed values here, never a precondition."""
    if not path.is_file():
        return []
    return stream_reader.read_events(path=path)


def _stream_shape_problems(*, events: Sequence[Mapping[str, Any]]) -> List[str]:
    """The problems of every event of the stream against the stream fixture (AC-6.2, AC-6.3): ``payload_shapes.compare``
    of each event's kind and shape, the shape flattened as ``stream_reader.NESTED_BY_TYPE`` gives for its ``type``."""
    fixture = payload_shapes.load_fixture(path=payload_shapes.STREAM_FIXTURE)
    problems: List[str] = []
    for event in events:
        nested = stream_reader.NESTED_BY_TYPE.get(str(event.get(stream_reader.KEY_TYPE)), NOT_NESTED)
        problems.extend(
            payload_shapes.compare(
                kind=stream_reader.kind_of(event=event),
                shape=payload_shapes.shape_of(document=event, nested=nested),
                fixture=fixture,
            )
        )
    return problems


def _record_shape_problems(*, records: Sequence[Mapping[str, Any]]) -> List[str]:
    """The problems of every capture record against the hook fixture (AC-6.2, AC-6.3): ``payload_shapes.compare`` of
    the record's ``hook_event_name`` and the payload shape it carries; a record with no shape object is one problem."""
    fixture = payload_shapes.load_fixture(path=payload_shapes.HOOK_FIXTURE)
    problems: List[str] = []
    for number, record in enumerate(iterable=records, start=1):
        kind = str(record.get(payload_shapes.RECORD_HOOK_EVENT_NAME))
        shape = record.get(payload_shapes.RECORD_SHAPE)
        if not isinstance(shape, dict):
            problems.append(f"capture record {number} ({kind}) carries no `{payload_shapes.RECORD_SHAPE}` object")
            continue
        problems.extend(payload_shapes.compare(kind=kind, shape=shape, fixture=fixture))
    return problems


def _init_of(*, run: session_builder.SessionRun) -> Mapping[str, Any]:
    """The run's ``system/init`` event, whose client version the verdict line carries; a stream with none raises
    ``ContractSessionError`` naming the plan."""
    init = stream_reader.init_event(events=run.events)
    if init is None:
        raise session_builder.ContractSessionError(
            message=(
                f"The session of plan {run.plan.name} wrote no `{stream_reader.KIND_INIT}` event "
                f"(exit code {run.exit_code}); its stderr: {run.stderr_text}"
            ),
            details={session_builder.DETAIL_PLAN: run.plan.name, session_builder.DETAIL_EXIT_CODE: run.exit_code},
        )
    return init


def _gate_block_details(*, installed: Any) -> List[str]:
    """The detail of each ``BLOCK`` line ``issue-loop-gate`` wrote in the clone's hook decision log, in order."""
    lines = installed.decision_lines(name=LOOP_GATE, decision=BLOCK_DECISION)
    return [line.split(sep=DECISION_SEPARATOR, maxsplit=DECISION_SPLITS)[-1] for line in lines]


def _positions(
    *,
    events: Sequence[Mapping[str, Any]],
    kind: str,
    fields: Optional[Mapping[str, Any]] = None,
    start: int = 0,
) -> List[int]:
    """The position of every event, at ``start`` or after it, of ``kind`` that holds each of ``fields``' keys with its
    value (``stream_reader.index_of``, repeated)."""
    positions: List[int] = []
    position = stream_reader.index_of(events=events, kind=kind, fields=fields, start=start)
    while position is not None:
        positions.append(position)
        position = stream_reader.index_of(events=events, kind=kind, fields=fields, start=position + 1)
    return positions


def _require_signals(
    *,
    run: session_builder.SessionRun,
    run_key: str,
    block_details: Sequence[str],
    run_blocks: Sequence[str],
    stop_starts: Sequence[int],
) -> None:
    """The signals the ``§6.1`` verdict is judged by: a ``BLOCK`` line of ``issue-loop-gate`` for the run and a Stop
    ``system/hook_started`` event. One that is missing raises ``ContractSessionError`` naming the plan and every
    missing signal, with the gate's ``BLOCK`` details for any run."""
    missing: List[str] = []
    if not run_blocks:
        missing.append(
            f"no `{LOOP_GATE}` `{BLOCK_DECISION}` line whose detail starts `{RUN_DETAIL.format(key=run_key)}` in the "
            f"hook decision log (the gate's {BLOCK_DECISION} details: {list(block_details)})"
        )
    if not stop_starts:
        missing.append(
            f"no `{stream_reader.KIND_HOOK_STARTED}` event whose `{stream_reader.KEY_HOOK_EVENT}` is `{STOP_EVENT}`"
        )
    if missing:
        raise session_builder.ContractSessionError(
            message=(
                f"The session of plan {run.plan.name} lacks the signals {ASSUMPTION_STOP_HOOK} is judged by: "
                + "; ".join(missing)
                + f" (exit code {run.exit_code}); its stderr: {run.stderr_text}"
            ),
            details={session_builder.DETAIL_PLAN: run.plan.name, DETAIL_MISSING: missing},
        )


def _turn_continues_verdict(
    *,
    run_blocks: Sequence[str],
    stop_starts: Sequence[int],
    assistants_after: Sequence[int],
    captured_stops: int,
    result: Mapping[str, Any],
) -> verdict_log.Verdict:
    """The ``§6.1`` verdict, signal ``turn-continues``, from the observation alone: proven iff an ``assistant`` event
    follows the first Stop ``hook_started``. Observed: the block-line count, the Stop ``hook_started`` count, the count
    of ``assistant`` events after the first of them, the capture file's ``Stop`` record count and the result's
    subtype."""
    return verdict_log.Verdict(
        assumption=ASSUMPTION_STOP_HOOK,
        signal=SIGNAL_TURN_CONTINUES,
        proven=bool(assistants_after),
        observed={
            OBSERVED_BLOCK_LINES: len(run_blocks),
            OBSERVED_STOP_HOOK_STARTED: len(stop_starts),
            OBSERVED_ASSISTANT_AFTER_STOP: len(assistants_after),
            OBSERVED_CAPTURED_STOPS: captured_stops,
            OBSERVED_RESULT_SUBTYPE: result.get(stream_reader.KEY_SUBTYPE),
        },
    )


def test_a_blocking_stop_gate_holds_the_turn(installed_clone: Any) -> None:
    """AC-5.1 (design note §6.1): in a registered single-issue run with claimed, unfinished work, ``issue-loop-gate``
    blocks the session's Stop and logs ``BLOCK`` for ``run=<S[:8]>`` (the precondition), and an ``assistant`` event
    follows the first Stop ``hook_started``; the ``§6.1`` ``turn-continues`` verdict is logged before the one assertion,
    which lists every shape and expectation problem (AC-4.1, AC-4.2, AC-6.2, AC-6.3)."""
    (plan,) = PLANS
    session_id = str(uuid.uuid4())
    run_key = _write_resume_state(installed=installed_clone, session_id=session_id)
    workspace = installed_clone.clone.parent
    settings_file = workspace / SETTINGS_NAME
    capture_file = workspace / CAPTURE_NAME
    settings_writer.write_settings(path=settings_file, capture=(CAPTURE_HOOK, capture_file))
    run = session_builder.start(
        plan=plan,
        session_id=session_id,
        settings_file=settings_file,
        cwd=installed_clone.clone,
        stream_path=workspace / STREAM_NAME,
        timeout_seconds=session_builder.SESSION_TIMEOUT_SECONDS,
    ).wait()
    records = _capture_records(path=capture_file)
    problems = _stream_shape_problems(events=run.events) + _record_shape_problems(records=records)
    result = session_builder.require(run=run, accept=ACCEPTED_RESULTS)
    init = _init_of(run=run)
    block_details = _gate_block_details(installed=installed_clone)
    run_blocks = [detail for detail in block_details if detail.startswith(RUN_DETAIL.format(key=run_key))]
    stop_starts = _positions(
        events=run.events, kind=stream_reader.KIND_HOOK_STARTED, fields={stream_reader.KEY_HOOK_EVENT: STOP_EVENT}
    )
    _require_signals(
        run=run, run_key=run_key, block_details=block_details, run_blocks=run_blocks, stop_starts=stop_starts
    )
    assistants_after = _positions(events=run.events, kind=stream_reader.TYPE_ASSISTANT, start=stop_starts[0] + 1)
    captured_stops = sum(1 for record in records if record.get(payload_shapes.RECORD_HOOK_EVENT_NAME) == STOP_EVENT)
    verdict = _turn_continues_verdict(
        run_blocks=run_blocks,
        stop_starts=stop_starts,
        assistants_after=assistants_after,
        captured_stops=captured_stops,
        result=result,
    )
    verdict_log.log_verdict(verdict=verdict, init=init)
    expectation = verdict_log.expectation_problem(verdict=verdict, relied_on=RELIED_ON)
    if expectation is not None:
        problems.append(expectation)
    assert not problems, f"the session of plan {plan.name}:\n" + "\n".join(problems)
