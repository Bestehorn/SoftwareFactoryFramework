"""A session whose settings file removes every AWS credential source names the error category (issue #99, design.md
"Scenario: `contract_broken_credentials.py`"; AC-7.4, with AC-2.2, AC-2.3, AC-4.1, AC-4.2, AC-6.2 and AC-6.3).

The one session runs in the scenario's installed clone (the ``installed_clone`` fixture, its own ephemeral repository)
with a settings file whose ``env`` block carries ``settings_writer.broken_credentials_env``: every ``AWS_CONTAINER_``
variable empty, ``AWS_EC2_METADATA_DISABLED=true``, ``AWS_CONFIG_FILE`` and ``AWS_SHARED_CREDENTIALS_FILE`` naming two
empty files in the scenario's workspace, the static credential and profile names empty, and
``CLAUDE_CODE_MAX_RETRIES=1``. Only this session's settings file carries them; the job's environment is untouched
(DL-003). No capture hook is registered.

The scenario compares every event of the stream against ``schemas/stream_events.json`` (AC-6.2, AC-6.3). Its
preconditions, each a ``session_builder.ContractSessionError`` naming what was missing: a ``result`` event, that
result's ``is_error`` true (checked first, AC-7.4), and a ``system/init`` event, whose ``claude_code_version`` the
verdict line carries. The error category is then read in this order: the last ``assistant`` event's ``error``, the last
``system/api_retry`` event's ``error``, the result's ``terminal_reason`` (code.claude.com/docs/en/headless "handle API
retries"). All three and the result text are logged. The ``§6.7`` verdict, signal ``broken-profile``, is proven iff the
first category found is ``authentication_failed`` or ``cloud_credential_error``; it is computed from the observation
alone, and a mismatch with ``RELIED_ON`` is a collected problem, never a changed verdict (AC-4.2). The test ends with
one ``assert not problems`` listing every shape and expectation problem.

The helpers are imported by module name under the suite's ``prepend`` mode (design "Collection"). This module runs only
in the CI ``client-contract`` job: ``python scripts/run_tests.py --workers 1 test/client_contract``.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import payload_shapes
import session_builder
import settings_writer
import stream_reader
import verdict_log

logger = logging.getLogger(name=__name__)

#: The broken-credentials session's turn limit (design "Sessions", the table).
MAX_TURNS_BROKEN = 1

#: The one plan: ``--session-id S``, no hook events in the stream.
PLANS: Tuple[session_builder.SessionPlan, ...] = (
    session_builder.SessionPlan(
        name="broken-credentials",
        prompt="Reply with the single word READY.",
        max_turns=MAX_TURNS_BROKEN,
        resume=False,
        include_hook_events=False,
    ),
)

#: The judged assumption (design note §6.7) and its signal.
ASSUMPTION_CREDENTIALS = "§6.7"
SIGNAL_BROKEN_PROFILE = "broken-profile"
#: The verdict the plan relies on for each judged (assumption, signal) pair (design "Verdict lines"); AC-9.1 rewrites
#: it.
RELIED_ON: Mapping[Tuple[str, str], str] = MappingProxyType(
    {(ASSUMPTION_CREDENTIALS, SIGNAL_BROKEN_PROFILE): verdict_log.PROVEN}
)
#: The categories that prove the signal (design note §3 "API errors and outages"; AC-7.4).
BROKEN_PROFILE_CATEGORIES = ("authentication_failed", "cloud_credential_error")

#: The session's files in the scenario's workspace, the clone's parent, which teardown removes.
SETTINGS_NAME = "settings-broken-credentials.json"
STREAM_NAME = "stream-broken-credentials.jsonl"

NOT_NESTED: Tuple[str, ...] = ()

#: The verdict's observed keys: the three categories in the order they are read, and the first one found.
OBSERVED_ASSISTANT_ERROR = "assistant_error"
OBSERVED_API_RETRY_ERROR = "api_retry_error"
OBSERVED_TERMINAL_REASON = "terminal_reason"
OBSERVED_CATEGORY = "category"

#: How a precondition message names an ``is_error`` the result lacks.
ABSENT = "absent"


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


def _failed_result(*, run: session_builder.SessionRun) -> Mapping[str, Any]:
    """The run's last ``result`` event when it carries ``is_error`` true (AC-7.4's first check); a run with no
    ``result`` event, or whose result lacks ``is_error`` or holds another value, raises ``ContractSessionError`` naming
    the plan, the result's ``is_error``, ``subtype`` and ``terminal_reason``, and the stderr text."""
    result = run.result
    is_error = result.get(stream_reader.KEY_IS_ERROR)
    if is_error is True:
        return result
    shown = repr(is_error) if stream_reader.KEY_IS_ERROR in result else ABSENT
    subtype = result.get(stream_reader.KEY_SUBTYPE)
    terminal_reason = result.get(stream_reader.KEY_TERMINAL_REASON)
    raise session_builder.ContractSessionError(
        message=(
            f"The session of plan {run.plan.name} did not fail without credentials: its result's "
            f"`{stream_reader.KEY_IS_ERROR}` is {shown}, subtype {subtype!r}, terminal_reason {terminal_reason!r} "
            f"(exit code {run.exit_code}); its stderr: {run.stderr_text}"
        ),
        details={
            session_builder.DETAIL_PLAN: run.plan.name,
            session_builder.DETAIL_IS_ERROR: is_error,
            session_builder.DETAIL_SUBTYPE: subtype,
            session_builder.DETAIL_TERMINAL_REASON: terminal_reason,
            session_builder.DETAIL_EXIT_CODE: run.exit_code,
        },
    )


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


def _last_of(*, events: Sequence[Mapping[str, Any]], kind: str) -> Optional[Mapping[str, Any]]:
    """The last event of ``kind`` in ``events``; ``None`` when there is none."""
    return next((event for event in reversed(events) if stream_reader.kind_of(event=event) == kind), None)


def _category(*, document: Optional[Mapping[str, Any]], key: str) -> Optional[str]:
    """The category ``document`` holds under ``key``: its value when it is a string; ``None`` when ``document`` is
    absent or holds no string there (a value of another type is a shape problem, never a logged category)."""
    if document is None:
        return None
    value = document.get(key)
    return value if isinstance(value, str) else None


def _categories(*, events: Sequence[Mapping[str, Any]], result: Mapping[str, Any]) -> Dict[str, Optional[str]]:
    """The three categories in the order they are read: the last ``assistant`` event's ``error``, the last
    ``system/api_retry`` event's ``error``, the result's ``terminal_reason``."""
    return {
        OBSERVED_ASSISTANT_ERROR: _category(
            document=_last_of(events=events, kind=stream_reader.TYPE_ASSISTANT), key=stream_reader.KEY_ERROR
        ),
        OBSERVED_API_RETRY_ERROR: _category(
            document=_last_of(events=events, kind=stream_reader.KIND_API_RETRY), key=stream_reader.KEY_ERROR
        ),
        OBSERVED_TERMINAL_REASON: _category(document=result, key=stream_reader.KEY_TERMINAL_REASON),
    }


def _broken_profile_verdict(*, categories: Mapping[str, Optional[str]]) -> verdict_log.Verdict:
    """The ``§6.7`` verdict, signal ``broken-profile``, from the observation alone: proven iff the first category found
    is one of ``BROKEN_PROFILE_CATEGORIES``. Observed: the three categories and the first one found."""
    first = next((category for category in categories.values() if category is not None), None)
    return verdict_log.Verdict(
        assumption=ASSUMPTION_CREDENTIALS,
        signal=SIGNAL_BROKEN_PROFILE,
        proven=first in BROKEN_PROFILE_CATEGORIES,
        observed={**categories, OBSERVED_CATEGORY: first},
    )


def test_a_session_without_credentials_names_the_category(installed_clone: Any) -> None:
    """AC-7.4: a session whose settings file removes every AWS credential source fails (``is_error`` true, the first
    check), and the first category its stream reports is ``authentication_failed`` or ``cloud_credential_error``; the
    ``§6.7`` ``broken-profile`` verdict is logged before the one assertion, which lists every shape and expectation
    problem (AC-4.1, AC-4.2, AC-6.2, AC-6.3)."""
    (plan,) = PLANS
    workspace = installed_clone.clone.parent
    settings_file = workspace / SETTINGS_NAME
    settings_writer.write_settings(
        path=settings_file,
        env_extra=settings_writer.broken_credentials_env(environ=os.environ, scenario_dir=workspace),
    )
    run = session_builder.start(
        plan=plan,
        session_id=str(uuid.uuid4()),
        settings_file=settings_file,
        cwd=installed_clone.clone,
        stream_path=workspace / STREAM_NAME,
        timeout_seconds=session_builder.SESSION_TIMEOUT_SECONDS,
    ).wait()
    problems = _stream_shape_problems(events=run.events)
    result = _failed_result(run=run)
    categories = _categories(events=run.events, result=result)
    logger.info(
        "The session of plan %s reported the categories %s and the result text: %s",
        plan.name,
        json.dumps(obj=categories, sort_keys=True),
        result.get(stream_reader.KEY_RESULT),
    )
    init = _init_of(run=run)
    verdict = _broken_profile_verdict(categories=categories)
    verdict_log.log_verdict(verdict=verdict, init=init)
    expectation = verdict_log.expectation_problem(verdict=verdict, relied_on=RELIED_ON)
    if expectation is not None:
        problems.append(expectation)
    assert not problems, f"the session of plan {plan.name}:\n" + "\n".join(problems)
