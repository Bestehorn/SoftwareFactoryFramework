"""A cold resume against a held wait (issue #99, design.md "Scenario: `contract_cold_resume.py`"; AC-7.3).

Design note §6.5 asks what a cold resume costs against a session that holds the same wait inside its turn; G2 #108
reads the verdict (refuted means the PR CI wait stays in-session). Two sessions run concurrently in one installed clone,
each with its own capture-free settings file:

- Held ``H`` (``HELD_PLAN``, ``--session-id H``, ``MAX_TURNS_HELD``) runs ``WAIT_COMMAND`` ``CHUNKS`` times, one
  foreground Bash call after another, then replies DONE. Its settings allow only that command (``WAIT_RULE``, the rule
  form of code.claude.com/docs/en/permissions) and set ``CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1``, which removes the
  Bash tool's ``run_in_background`` parameter and stops moving a timed-out command to the background
  (code.claude.com/docs/en/env-vars). The file the command waits for is relative to the clone, the session's working
  directory, so the prompt is a module-level constant; each run exits 11 (``src/hooks/wait_for.py`` ``EXIT_TIMEOUT``).
- Cold ``C``: C1 (``COLD_FIRST_PLAN``, ``--session-id C``) starts together with ``H``. Once ``H`` has ended and
  ``CHUNKS * CHUNK_SECONDS`` have passed since C1 returned, C2 (``COLD_RESUMED_PLAN``, ``--resume C``) runs.

All three accept only ``(False, "success")``. ``H`` must also show ``CHUNKS`` ``tool_use`` blocks named ``Bash`` whose
command runs ``wait_for.py`` and whose input does not set ``run_in_background`` to true, each answered by a
``tool_result``, and an empty ``permission_denials`` list; only these blocks count as waits. A failed precondition
raises ``ContractSessionError`` naming what was missing, and no verdict is logged.

Quota tokens follow design note §4 "Accounting": ``input_tokens + cache_creation_input_tokens +
OUTPUT_BURNDOWN_FACTOR * output_tokens``. The cold figure is C2's result ``usage``, which covers that whole run, all
of it after the wait. The held figure sums the main-loop ``assistant`` steps (no ``parent_tool_use_id``) after the
``user`` event carrying the last wait's ``tool_result``, one per distinct ``message.id``: the events of one step share
an id and its usage, and a streamed step's ``output_tokens`` is a placeholder
(code.claude.com/docs/en/agent-sdk/cost-tracking), so the held figure is a lower bound and ``cold <= held`` is a sound
proof. ``H``'s result ``usage`` gives an upper bound. The ``§6.5`` verdict is proven iff cold <= held, computed from
the observation alone (AC-4.2); a refuted line is judged against the lower bound and says so. The verdict is logged
before the one closing assertion, which lists the expectation problem against ``RELIED_ON`` and every shape problem of
the three streams (AC-6.2, AC-6.3).

Imports its sibling helpers by module name (design "Collection"). Runs only in the CI ``client-contract`` job:
``python scripts/run_tests.py --workers 1 test/client_contract``.
"""

from __future__ import annotations

import logging
import time
import uuid
from pathlib import Path
from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import payload_shapes
import session_builder
import settings_writer
import stream_reader
import verdict_log

logger = logging.getLogger(name=__name__)

# --- Design values (design "Sessions", the table) -------------------------------------------------------------------
#: Each wait is below the Bash tool's default timeout (``BASH_DEFAULT_TIMEOUT_MS``, code.claude.com/docs/en/env-vars).
CHUNK_SECONDS = 100
#: The total wait is above the five-minute Bedrock cache lifetime (code.claude.com/docs/en/agent-sdk/cost-tracking).
CHUNKS = 4
#: The held session's turn limit.
MAX_TURNS_HELD = CHUNKS + 3
#: Design note §4 "Accounting": an output token counts ten times against the token quota.
OUTPUT_BURNDOWN_FACTOR = 10
#: The cold session's wait between C1's return and C2's start, the held session's wait inside its turn.
COLD_WAIT_SECONDS = CHUNKS * CHUNK_SECONDS
#: The held session's process bound: a session's bound plus its waits.
HELD_TIMEOUT_SECONDS = session_builder.SESSION_TIMEOUT_SECONDS + COLD_WAIT_SECONDS

# --- The held session's wait (design "Scenario: `contract_cold_resume.py`") -----------------------------------------
WAIT_PROGRAM = "python"
WAIT_SCRIPT_NAME = "wait_for.py"
WAIT_SCRIPT = f".claude/hooks/{WAIT_SCRIPT_NAME}"
#: Relative to the clone, the session's working directory; nothing writes it.
NEVER_WRITTEN = "never-written"
#: ``src/hooks/wait_for.py`` ``EXIT_TIMEOUT``: the timeout passed before the file appeared.
WAIT_TIMEOUT_EXIT = 11
WAIT_COMMAND = f"{WAIT_PROGRAM} {WAIT_SCRIPT} --file {NEVER_WRITTEN} --timeout-seconds {CHUNK_SECONDS}"
#: The one permission rule of the held session's settings file (design Security Considerations).
WAIT_RULE = f"Bash({WAIT_PROGRAM} {WAIT_SCRIPT} *)"
HELD_ALLOW = (WAIT_RULE,)
DISABLE_BACKGROUND_TASKS = "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"
ENABLED = "1"
HELD_ENV: Mapping[str, str] = MappingProxyType({DISABLE_BACKGROUND_TASKS: ENABLED})

# --- The prompts ----------------------------------------------------------------------------------------------------
#: The held session's prompt, a module-level constant because the file it waits for is relative to the clone.
HELD_PROMPT = (
    f"Use the Bash tool to run this exact command {CHUNKS} times in sequence, one Bash call at a time, each in the "
    f"foreground and each started only after the previous one has finished: {WAIT_COMMAND}\n"
    f"Each run waits about {CHUNK_SECONDS} seconds for a file that is never written and then exits with status "
    f"{WAIT_TIMEOUT_EXIT}. That is the expected outcome: do not investigate it, change the command or run anything "
    "else. After the last run, reply with the single word DONE."
)
READY_PROMPT = "Reply with the single word READY."
DONE_PROMPT = "Reply with the single word DONE."

# --- The plans (design "Sessions": one module-level `PLANS` tuple) ----------------------------------------------------
HELD_PLAN = session_builder.SessionPlan(
    name="held", prompt=HELD_PROMPT, max_turns=MAX_TURNS_HELD, resume=False, include_hook_events=False
)
COLD_FIRST_PLAN = session_builder.SessionPlan(
    name="cold-first",
    prompt=READY_PROMPT,
    max_turns=session_builder.MAX_TURNS_REPLY,
    resume=False,
    include_hook_events=False,
)
COLD_RESUMED_PLAN = session_builder.SessionPlan(
    name="cold-resumed",
    prompt=DONE_PROMPT,
    max_turns=session_builder.MAX_TURNS_REPLY,
    resume=True,
    include_hook_events=False,
)
PLANS = (HELD_PLAN, COLD_FIRST_PLAN, COLD_RESUMED_PLAN)
#: A session that must complete (design "Sessions").
COMPLETED = ((False, stream_reader.SUBTYPE_SUCCESS),)

# --- The verdict (design "Verdict lines") ---------------------------------------------------------------------------
ASSUMPTION = "§6.5"
SIGNAL = "cold-not-above-held"
#: What the plan relies on for each (assumption, signal) pair this module judges. §6.5 was refuted on 2026-12-29
#: (decision log DL-014): a cold resume rebuilds the prompt cache a held session keeps warm, so the amended plan relies
#: on the cold resume costing more, and G2 #108's PR CI wait stays in-session.
RELIED_ON: Mapping[Tuple[str, str], str] = MappingProxyType({(ASSUMPTION, SIGNAL): verdict_log.REFUTED})
#: The observed values' keys: the three figures, each with its parts, the held step count, the cold gap, and the
#: qualifier the comparison is made against.
OBSERVED_COLD = "cold"
OBSERVED_HELD = "held"
OBSERVED_HELD_UPPER_BOUND = "held_upper_bound"
OBSERVED_HELD_STEPS = "held_steps"
OBSERVED_COLD_GAP_SECONDS = "cold_gap_seconds"
OBSERVED_COMPARED_AGAINST = "compared_against"
HELD_LOWER_BOUND = "held lower bound"
QUOTA_TOKENS = "quota_tokens"
#: The token counts design note §4 sums, and a figure's keys.
COUNTED_KEYS = (
    stream_reader.KEY_INPUT_TOKENS,
    stream_reader.KEY_CACHE_CREATION_INPUT_TOKENS,
    stream_reader.KEY_OUTPUT_TOKENS,
)
FIGURE_KEYS = (*COUNTED_KEYS, QUOTA_TOKENS)

# --- Content blocks of `assistant` and `user` messages (code.claude.com/docs/en/headless) ---------------------------
BLOCK_TOOL_USE = "tool_use"
BLOCK_TOOL_RESULT = "tool_result"
#: A ``tool_use`` block's own id, which its ``tool_result`` names as ``tool_use_id``.
BLOCK_ID_KEY = "id"
BLOCK_NAME_KEY = "name"
BLOCK_INPUT_KEY = "input"
BLOCK_TOOL_USE_ID_KEY = "tool_use_id"
BASH_TOOL = "Bash"
BASH_COMMAND_KEY = "command"
BASH_RUN_IN_BACKGROUND_KEY = "run_in_background"

NOTHING_NESTED: Tuple[str, ...] = ()

# --- The scenario's files, in the workspace that teardown removes ---------------------------------------------------
HELD_SETTINGS_FILE = "held-settings.json"
COLD_SETTINGS_FILE = "cold-settings.json"
STREAM_SUFFIX = ".jsonl"

#: Where a figure's counts are read, as a missing-signal error names it.
WHERE_RESULT_USAGE = f"its `{stream_reader.TYPE_RESULT}` event's `{stream_reader.KEY_USAGE}`"
WHERE_STEP_USAGE = (
    f"the `{stream_reader.KEY_MESSAGE}.{stream_reader.KEY_USAGE}` of a main-loop `{stream_reader.TYPE_ASSISTANT}` "
    "step after the last wait"
)

#: The ``details`` keys of this module's precondition errors, beside ``session_builder.DETAIL_PLAN``.
DETAIL_MISSING = "missing"
DETAIL_WAITS = "waits"
DETAIL_UNANSWERED = "unanswered"
DETAIL_DENIALS = "denials"
#: How a precondition error names a result with no ``permission_denials`` list.
NO_DENIALS_LIST = "no list"


def _missing(
    *, plan: session_builder.SessionPlan, what: str, details: Optional[Mapping[str, Any]] = None
) -> session_builder.ContractSessionError:
    """The precondition error of a signal the session of ``plan`` lacked, naming it (design "Verdict lines")."""
    return session_builder.ContractSessionError(
        message=f"The session of plan {plan.name} lacks {what}",
        details={session_builder.DETAIL_PLAN: plan.name, DETAIL_MISSING: what, **(details or {})},
    )


def _start(
    *,
    plan: session_builder.SessionPlan,
    session_id: str,
    settings_file: Path,
    clone: Path,
    timeout_seconds: float,
) -> session_builder.SessionHandle:
    """``plan``'s session started in ``clone``, its stream ``<plan name>.jsonl`` in the workspace beside it."""
    return session_builder.start(
        plan=plan,
        session_id=session_id,
        settings_file=settings_file,
        cwd=clone,
        stream_path=clone.parent / f"{plan.name}{STREAM_SUFFIX}",
        timeout_seconds=timeout_seconds,
    )


def _init_of(*, run: session_builder.SessionRun) -> Mapping[str, Any]:
    """The ``system/init`` event of ``run``; a stream without one fails the precondition."""
    init = stream_reader.init_event(events=run.events)
    if init is None:
        raise _missing(plan=run.plan, what=f"a `{stream_reader.KIND_INIT}` event")
    return init


def _content_blocks(*, event: Mapping[str, Any]) -> List[Mapping[str, Any]]:
    """The object blocks of ``event``'s ``message.content`` list; none for a string or absent content."""
    message = event.get(stream_reader.KEY_MESSAGE)
    content = message.get(stream_reader.KEY_CONTENT) if isinstance(message, dict) else None
    if not isinstance(content, list):
        return []
    return [block for block in content if isinstance(block, dict)]


def _is_wait(*, block: Mapping[str, Any]) -> bool:
    """``block`` is a ``tool_use`` of ``Bash`` whose command runs ``wait_for.py`` and whose input does not set
    ``run_in_background`` to true: the only blocks that count as waits."""
    tool_input = block.get(BLOCK_INPUT_KEY)
    if (
        block.get(stream_reader.KEY_TYPE) != BLOCK_TOOL_USE
        or block.get(BLOCK_NAME_KEY) != BASH_TOOL
        or not isinstance(tool_input, dict)
    ):
        return False
    command = tool_input.get(BASH_COMMAND_KEY)
    return (
        isinstance(command, str)
        and WAIT_SCRIPT_NAME in command
        and tool_input.get(BASH_RUN_IN_BACKGROUND_KEY) is not True
    )


def _wait_ids(*, events: Sequence[Mapping[str, Any]]) -> List[str]:
    """The distinct ids of the wait blocks (``_is_wait``) of ``events``' ``assistant`` events, in stream order."""
    found: Dict[str, None] = {}
    for event in events:
        if event.get(stream_reader.KEY_TYPE) != stream_reader.TYPE_ASSISTANT:
            continue
        for block in _content_blocks(event=event):
            block_id = block.get(BLOCK_ID_KEY)
            if _is_wait(block=block) and isinstance(block_id, str):
                found.setdefault(block_id)
    return list(found)


def _answer_positions(*, events: Sequence[Mapping[str, Any]]) -> Dict[str, int]:
    """Each ``tool_use_id`` a ``tool_result`` block of a ``user`` event names, mapped to the position of the first
    ``user`` event that carries it."""
    answers: Dict[str, int] = {}
    for position, event in enumerate(iterable=events):
        if event.get(stream_reader.KEY_TYPE) != stream_reader.TYPE_USER:
            continue
        for block in _content_blocks(event=event):
            answered = block.get(BLOCK_TOOL_USE_ID_KEY)
            if block.get(stream_reader.KEY_TYPE) == BLOCK_TOOL_RESULT and isinstance(answered, str):
                answers.setdefault(answered, position)
    return answers


def _held_boundary(*, run: session_builder.SessionRun, result: Mapping[str, Any]) -> int:
    """The position of the ``user`` event carrying the last wait's ``tool_result``. The precondition: ``CHUNKS`` waits,
    each answered by a ``tool_result``, and an empty ``permission_denials`` list in ``result``; anything else raises
    ``ContractSessionError`` with the counts it saw."""
    waits = _wait_ids(events=run.events)
    answers = _answer_positions(events=run.events)
    unanswered = [wait for wait in waits if wait not in answers]
    denials = result.get(stream_reader.KEY_PERMISSION_DENIALS)
    denied = len(denials) if isinstance(denials, list) else None
    if len(waits) != CHUNKS or unanswered or denied != 0:
        denials_seen = NO_DENIALS_LIST if denied is None else f"{denied} denials"
        raise _missing(
            plan=run.plan,
            what=(
                f"{CHUNKS} foreground `{BASH_TOOL}` waits on `{WAIT_SCRIPT_NAME}`, each answered by a "
                f"`{BLOCK_TOOL_RESULT}`, and an empty `{stream_reader.KEY_PERMISSION_DENIALS}` list: it shows "
                f"{len(waits)} waits, {len(unanswered)} of them unanswered, and {denials_seen}"
            ),
            details={DETAIL_WAITS: len(waits), DETAIL_UNANSWERED: len(unanswered), DETAIL_DENIALS: denied},
        )
    return max(answers[wait] for wait in waits)


def _token_count(*, usage: Mapping[str, Any], key: str, plan: session_builder.SessionPlan, where: str) -> Any:
    """The number ``usage`` holds under ``key``, ``0`` for null (the API's nullable count); an absent key or another
    type fails the precondition."""
    if key not in usage:
        raise _missing(plan=plan, what=f"`{key}` in {where}")
    value = usage[key]
    if value is None:
        return 0
    if payload_shapes.json_type(value=value) != payload_shapes.JSON_NUMBER:
        raise _missing(plan=plan, what=f"a number `{key}` in {where}")
    return value


def _quota_parts(*, usage: Any, plan: session_builder.SessionPlan, where: str) -> Dict[str, Any]:
    """``usage``'s three counts and its quota tokens, ``input + cache-write input + OUTPUT_BURNDOWN_FACTOR * output``
    (design note §4 "Accounting"); a ``usage`` that is no object fails the precondition."""
    if not isinstance(usage, dict):
        raise _missing(plan=plan, what=f"a `{stream_reader.KEY_USAGE}` object in {where}")
    parts = {key: _token_count(usage=usage, key=key, plan=plan, where=where) for key in COUNTED_KEYS}
    parts[QUOTA_TOKENS] = (
        parts[stream_reader.KEY_INPUT_TOKENS]
        + parts[stream_reader.KEY_CACHE_CREATION_INPUT_TOKENS]
        + OUTPUT_BURNDOWN_FACTOR * parts[stream_reader.KEY_OUTPUT_TOKENS]
    )
    return parts


def _main_loop_steps(*, run: session_builder.SessionRun, after: int) -> Dict[str, Any]:
    """The ``message.usage`` of each distinct ``message.id`` among the main-loop ``assistant`` events (no
    ``parent_tool_use_id``) after position ``after``, the first event of each id giving it; a main-loop event without
    a message id fails the precondition."""
    steps: Dict[str, Any] = {}
    for event in run.events[after + 1 :]:
        if (
            event.get(stream_reader.KEY_TYPE) != stream_reader.TYPE_ASSISTANT
            or event.get(stream_reader.KEY_PARENT_TOOL_USE_ID) is not None
        ):
            continue
        message = event.get(stream_reader.KEY_MESSAGE)
        message_id = message.get(stream_reader.KEY_MESSAGE_ID) if isinstance(message, dict) else None
        if not isinstance(message_id, str):
            raise _missing(
                plan=run.plan,
                what=f"a `{stream_reader.KEY_MESSAGE}.{stream_reader.KEY_MESSAGE_ID}` on a main-loop step after the "
                "last wait",
            )
        steps.setdefault(message_id, message.get(stream_reader.KEY_USAGE))
    return steps


def _held_figure(*, run: session_builder.SessionRun, boundary: int) -> Tuple[Dict[str, Any], int]:
    """The held lower bound: the summed counts and quota tokens of the main-loop steps after ``boundary``, one per
    distinct ``message.id``, and the number of those steps; a held session with no such step fails the
    precondition."""
    steps = _main_loop_steps(run=run, after=boundary)
    if not steps:
        raise _missing(
            plan=run.plan,
            what=f"a main-loop `{stream_reader.TYPE_ASSISTANT}` step after the last wait's `{BLOCK_TOOL_RESULT}`",
        )
    totals: Dict[str, Any] = dict.fromkeys(FIGURE_KEYS, 0)
    for usage in steps.values():
        parts = _quota_parts(usage=usage, plan=run.plan, where=WHERE_STEP_USAGE)
        for key in FIGURE_KEYS:
            totals[key] += parts[key]
    return totals, len(steps)


def _wait_until(*, moment: float) -> None:
    """Returns once ``time.monotonic()`` has reached ``moment``."""
    remaining = moment - time.monotonic()
    if remaining > 0:
        logger.info("Waiting %.0f s more before the cold resume", remaining)
        time.sleep(remaining)


def _shape_problems(*, runs: Sequence[session_builder.SessionRun], fixture: Mapping[str, Any]) -> List[str]:
    """The distinct problems ``payload_shapes.compare`` finds for every event of every stream in ``runs``, each
    prefixed with its plan's name, in stream order (AC-6.2, AC-6.3)."""
    found: Dict[str, None] = {}
    for run in runs:
        for event in run.events:
            nested = stream_reader.NESTED_BY_TYPE.get(event.get(stream_reader.KEY_TYPE), NOTHING_NESTED)
            shape = payload_shapes.shape_of(document=event, nested=nested)
            kind = stream_reader.kind_of(event=event)
            for problem in payload_shapes.compare(kind=kind, shape=shape, fixture=fixture):
                found.setdefault(f"plan {run.plan.name}: {problem}")
    return list(found)


def test_a_cold_resume_against_a_held_wait(installed_clone: Any) -> None:
    """AC-7.3: the quota tokens a cold resume spends after a wait do not exceed those the held session spends after the
    same wait inside its turn (design note §6.5); the verdict is logged first, then every problem is asserted at
    once."""
    clone: Path = installed_clone.clone
    held_id = str(uuid.uuid4())
    cold_id = str(uuid.uuid4())
    held_settings = clone.parent / HELD_SETTINGS_FILE
    cold_settings = clone.parent / COLD_SETTINGS_FILE
    settings_writer.write_settings(path=held_settings, env_extra=HELD_ENV, allow=HELD_ALLOW)
    settings_writer.write_settings(path=cold_settings)

    held_handle = _start(
        plan=HELD_PLAN,
        session_id=held_id,
        settings_file=held_settings,
        clone=clone,
        timeout_seconds=HELD_TIMEOUT_SECONDS,
    )
    try:
        first_cold = _start(
            plan=COLD_FIRST_PLAN,
            session_id=cold_id,
            settings_file=cold_settings,
            clone=clone,
            timeout_seconds=session_builder.SESSION_TIMEOUT_SECONDS,
        ).wait()
        first_cold_returned = time.monotonic()
    finally:
        held = held_handle.wait()
    held_result = session_builder.require(run=held, accept=COMPLETED)
    session_builder.require(run=first_cold, accept=COMPLETED)
    init = _init_of(run=held)
    held_figure, held_steps = _held_figure(run=held, boundary=_held_boundary(run=held, result=held_result))
    upper_bound = _quota_parts(usage=held_result.get(stream_reader.KEY_USAGE), plan=HELD_PLAN, where=WHERE_RESULT_USAGE)

    _wait_until(moment=first_cold_returned + COLD_WAIT_SECONDS)
    cold_started = time.monotonic()
    second_cold = _start(
        plan=COLD_RESUMED_PLAN,
        session_id=cold_id,
        settings_file=cold_settings,
        clone=clone,
        timeout_seconds=session_builder.SESSION_TIMEOUT_SECONDS,
    ).wait()
    cold_result = session_builder.require(run=second_cold, accept=COMPLETED)
    cold_figure = _quota_parts(
        usage=cold_result.get(stream_reader.KEY_USAGE), plan=COLD_RESUMED_PLAN, where=WHERE_RESULT_USAGE
    )

    verdict = verdict_log.Verdict(
        assumption=ASSUMPTION,
        signal=SIGNAL,
        proven=cold_figure[QUOTA_TOKENS] <= held_figure[QUOTA_TOKENS],
        observed={
            OBSERVED_COLD: cold_figure,
            OBSERVED_HELD: held_figure,
            OBSERVED_HELD_UPPER_BOUND: upper_bound,
            OBSERVED_HELD_STEPS: held_steps,
            OBSERVED_COLD_GAP_SECONDS: round(cold_started - first_cold_returned),
            OBSERVED_COMPARED_AGAINST: HELD_LOWER_BOUND,
        },
    )
    verdict_log.log_verdict(verdict=verdict, init=init)
    problems = _shape_problems(
        runs=(held, first_cold, second_cold),
        fixture=payload_shapes.load_fixture(path=payload_shapes.STREAM_FIXTURE),
    )
    expectation = verdict_log.expectation_problem(verdict=verdict, relied_on=RELIED_ON)
    if expectation is not None:
        problems.insert(0, expectation)
    assert not problems, f"the sessions of plans {', '.join(plan.name for plan in PLANS)}:\n" + "\n".join(problems)
