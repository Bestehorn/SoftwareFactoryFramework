"""E2E: the fake client runs the installed clone's real SessionStart and Stop hooks (issue #103, design.md D9; AC-1.3,
AC-1.4, AC-2.2, AC-3.1, AC-3.2).

The one scenario finishes one fake session in its installed clone and reads what the real gates wrote there. The clone
is the ``installed_clone`` fixture's: its own ephemeral ``sff-test-*`` repository, deleted with its workspace however
the test ends (AC-3.1, AC-3.2). The fake is the ``fake_client`` fixture's copy in ``<workspace>/client/``. Its script,
built from the fake's constants, is one ``finish`` step whose text is ``FINISH_TEXT``. The fake runs as a keeper leg
runs ``claude``: ``-p``, stream-json, ``--verbose``, a turn limit, ``--session-id S`` and hook events, from the clone,
with the inherited environment, empty standard input and a bound. Its output is captured as bytes and decoded as UTF-8
with replacement, on the normal path and from a ``TimeoutExpired`` alike: without ``text=True`` both are bytes or
``None`` on every platform (CPython ``Lib/subprocess.py`` ``run``).

The signals: the fake ends within the bound, exits 0 and writes a last stream event that is a ``result`` whose
``is_error`` is false (AC-2.2). ``session-register`` seeded ``SESSION_ID: S`` in the run's ``resume_state.md`` and
logged ``SEEDED`` with ``run=<S[:8]> source=startup``, so SessionStart ran with this session's payload (AC-1.3,
AC-1.4). ``issue-loop-gate`` logged an ``ALLOW`` for ``run=<S[:8]>``, so the Stop brake resolved this run and
released it. ``no-idle-wait`` logged the ``ALLOW`` of a final text it read through the payload's transcript, so Stop
ran with this session's payload and the fake's transcript. The test collects every missing signal and ends with one
``assert not problems``, whose message carries the stream, the fake's standard error and the decision-log lines read.

``test/e2e/pytest.ini`` (``python_files = e2e_*.py``) collects this module; the default configuration never does
(``test/test_e2e_layout.py``). ``fake_claude`` is imported by module name: the suite's conftest loads it under that
name, and pytest's ``prepend`` import mode puts ``test/e2e``, which holds no ``__init__.py``, on ``sys.path``. Only
CI's ``e2e`` job runs this module.

Run: ``python scripts/run_checks.py --group e2e``.
"""

from __future__ import annotations

import json
import subprocess
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Sequence

import fake_claude

# --- The session (D9) -----------------------------------------------------------------------------------------------
#: The leg's ``-p`` prompt.
PROMPT = "Finish the session with the single word DONE."
#: The ``finish`` step's text; it matches no ``gate_no_idle_wait.py`` ``WAIT_RE`` phrase.
FINISH_TEXT = "DONE"
#: The leg's ``--max-turns``: the one ``finish`` step takes one turn, the rest is room for a Stop block's re-end.
MAX_TURNS = 4
#: The fake's process bound: above this session's worst case under the registration's timeouts (``hooks.py``
#: ``REGISTRATION_TIMEOUTS``), one SessionStart entry and one Stop entry per turn of ``MAX_TURNS``.
SESSION_TIMEOUT_SECONDS = 300
#: The interpreter option the fake runs under (D9).
ISOLATED_OPTION = "-I"
EXIT_OK = 0
#: The ``type`` of the stream's last event (D6).
TYPE_RESULT = "result"

# --- The run's seeded state (``gate_session_register.py``; ``InstalledClone.run_dir``) --------------------------------
RESUME_STATE_NAME = "resume_state.md"
SESSION_ID_LINE = "SESSION_ID: {session_id}"
#: A run directory is named by its session id's first eight characters (``hooklib``, ``InstalledClone.run_dir``).
RUN_KEY_LENGTH = 8

# --- The decision-log signals (``hooklib.decision_log``: ``<stamp>\t<name>\t<decision>\t<detail>``) -----------------
DECISION_SEPARATOR = "\t"
#: Splitting a line this many times leaves its detail, which may hold tabs of its own, as the last field.
DECISION_SPLITS = 3
REGISTER_GATE = "session-register"
SEEDED_DECISION = "SEEDED"
#: ``gate_session_register.py``: ``run=<run id> source=<payload source>``; ``--session-id`` makes the source
#: ``startup`` (D5).
SEEDED_DETAIL = "run={key} source=startup"
LOOP_GATE = "issue-loop-gate"
ALLOW_DECISION = "ALLOW"
#: The start of every ``gate_issue_loop.py`` detail that names a resolved run.
LOOP_DETAIL_PREFIX = "run={key} "
IDLE_WAIT_GATE = "no-idle-wait"
#: ``gate_no_idle_wait.py``'s detail when it read a final text that does not wait; an unreadable transcript logs
#: ``no transcript text to judge`` instead.
IDLE_WAIT_DETAIL = "the final text does not end the turn to wait"

# --- The failure message ----------------------------------------------------------------------------------------------
LINE_END = "\n"
PROBLEM_BULLET = "- "


@dataclass(frozen=True)
class FakeRun:
    """One run of the fake: whether it outlived ``SESSION_TIMEOUT_SECONDS`` and was killed, its exit code (``None``
    then), and its standard output and standard error, decoded."""

    timed_out: bool
    exit_code: Optional[int]
    stdout: str
    stderr: str


@dataclass(frozen=True)
class DecisionSignal:
    """A decision-log line the scenario needs: the gate that writes it, its decision, and the detail it carries
    exactly."""

    gate: str
    decision: str
    detail: str

    def accepts(self, *, detail: str) -> bool:
        """Whether a line's ``detail`` is this signal's."""
        return detail == self.detail

    def describe(self) -> str:
        """How the failure message names the detail this signal needs."""
        return f"is `{self.detail}`"


class DecisionPrefixSignal(DecisionSignal):
    """A ``DecisionSignal`` whose line's detail starts with ``detail``."""

    def accepts(self, *, detail: str) -> bool:
        """Whether a line's ``detail`` starts with this signal's."""
        return detail.startswith(self.detail)

    def describe(self) -> str:
        """How the failure message names the detail start this signal needs."""
        return f"starts with `{self.detail}`"


def _finish_script() -> dict[str, Any]:
    """D9's script: one ``finish`` step whose text is ``FINISH_TEXT``, every key and the action the fake's constant."""
    return {
        fake_claude.KEY_STEPS: [{fake_claude.KEY_ACTION: fake_claude.ACTION_FINISH, fake_claude.KEY_TEXT: FINISH_TEXT}]
    }


def _leg_arguments(*, client: Path, session_id: str) -> list[str]:
    """D9's command line: the fake under the running interpreter, isolated, with a keeper leg's flags."""
    return [
        sys.executable,
        ISOLATED_OPTION,
        str(client),
        fake_claude.PRINT_FLAG,
        PROMPT,
        fake_claude.OUTPUT_FORMAT_FLAG,
        fake_claude.STREAM_JSON,
        fake_claude.VERBOSE_FLAG,
        fake_claude.MAX_TURNS_FLAG,
        str(MAX_TURNS),
        fake_claude.SESSION_ID_FLAG,
        session_id,
        fake_claude.HOOK_EVENTS_FLAG,
    ]


def _decoded(*, data: Optional[bytes]) -> str:
    """Captured output as UTF-8 with replacement, the fake's own handling; ``None``, no output, as empty."""
    if data is None:
        return ""
    return data.decode(encoding=fake_claude.TEXT_ENCODING, errors=fake_claude.DECODE_ERRORS)


def _run_fake(*, argv: Sequence[str], cwd: Path) -> FakeRun:
    """Runs ``argv`` as a list, no shell, in ``cwd`` with the inherited environment, empty standard input, both
    outputs captured as bytes and ``SESSION_TIMEOUT_SECONDS`` as bound. A run that outlives the bound is killed by
    ``subprocess.run``; its ``TimeoutExpired`` is caught and the output it carries is kept."""
    try:
        completed = subprocess.run(
            args=list(argv),
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=SESSION_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        return FakeRun(
            timed_out=True,
            exit_code=None,
            stdout=_decoded(data=expired.stdout),
            stderr=_decoded(data=expired.stderr),
        )
    return FakeRun(
        timed_out=False,
        exit_code=completed.returncode,
        stdout=_decoded(data=completed.stdout),
        stderr=_decoded(data=completed.stderr),
    )


def _precondition_problems(*, run_dir: Path) -> list[str]:
    """D9 step 1: before the session starts, its run directory does not exist, so whatever the scenario finds there
    the session's hooks wrote."""
    if run_dir.exists():
        return [f"the run directory {run_dir} exists before the session starts"]
    return []


def _result_problems(*, run: FakeRun) -> list[str]:
    """The fake ended within the bound, exited ``EXIT_OK`` and wrote, last, a ``result`` event whose ``is_error`` is
    false (AC-2.2)."""
    problems: list[str] = []
    if run.timed_out:
        problems.append(
            f"the fake outlived its bound of {SESSION_TIMEOUT_SECONDS} s and was killed; the stream and standard "
            "error below are what it wrote before"
        )
    elif run.exit_code != EXIT_OK:
        problems.append(f"the fake exited {run.exit_code}, not {EXIT_OK}")
    lines = [line for line in run.stdout.splitlines() if line.strip()]
    if not lines:
        problems.append("the fake's stream holds no event")
        return problems
    try:
        last = json.loads(s=lines[-1])
    except ValueError as error:
        problems.append(f"the stream's last line is not JSON ({error})")
        return problems
    if (
        not isinstance(last, dict)
        or last.get(fake_claude.KEY_TYPE) != TYPE_RESULT
        or last.get(fake_claude.KEY_IS_ERROR) is not False
    ):
        problems.append(
            f"the stream's last event is not a `{TYPE_RESULT}` whose `{fake_claude.KEY_IS_ERROR}` is false: {lines[-1]}"
        )
    return problems


def _seeded_state_problems(*, run_dir: Path, session_id: str) -> list[str]:
    """``resume_state.md`` of the run directory holds the line ``SESSION_ID: <session_id>``, which
    ``gate_session_register.py`` seeds."""
    path = run_dir / RESUME_STATE_NAME
    expected = SESSION_ID_LINE.format(session_id=session_id)
    if not path.is_file():
        return [f"{path} does not exist: `{REGISTER_GATE}` seeded no state for the session"]
    text = path.read_text(encoding=fake_claude.TEXT_ENCODING, errors=fake_claude.DECODE_ERRORS)
    if expected not in text.splitlines():
        return [f"{path} holds no line `{expected}`"]
    return []


def _signals(*, run_key: str) -> tuple[DecisionSignal, ...]:
    """D9's decision-log signals for the run ``run_key``: SessionStart's seeding, the Stop brake's release and the
    no-idle-wait gate's judgement of the transcript's final text."""
    return (
        DecisionSignal(gate=REGISTER_GATE, decision=SEEDED_DECISION, detail=SEEDED_DETAIL.format(key=run_key)),
        DecisionPrefixSignal(gate=LOOP_GATE, decision=ALLOW_DECISION, detail=LOOP_DETAIL_PREFIX.format(key=run_key)),
        DecisionSignal(gate=IDLE_WAIT_GATE, decision=ALLOW_DECISION, detail=IDLE_WAIT_DETAIL),
    )


def _signal_problems(*, installed: Any, signals: Sequence[DecisionSignal]) -> tuple[list[str], list[str]]:
    """A problem for each of ``signals`` that no line of the clone's hook decision log carries
    (``InstalledClone.decision_lines``), and every line read."""
    problems: list[str] = []
    read: list[str] = []
    for signal in signals:
        lines = installed.decision_lines(name=signal.gate, decision=signal.decision)
        read.extend(lines)
        details = [line.split(sep=DECISION_SEPARATOR, maxsplit=DECISION_SPLITS)[-1] for line in lines]
        if not any(signal.accepts(detail=detail) for detail in details):
            problems.append(
                f"no `{signal.gate}` `{signal.decision}` line whose detail {signal.describe()} in the hook decision "
                f"log; its {signal.decision} details: {details}"
            )
    return problems, read


def _failure_message(*, problems: Sequence[str], run: FakeRun, lines_read: Sequence[str]) -> str:
    """The one assertion's message: each problem, then the fake's stream, its standard error and the decision-log
    lines read."""
    return LINE_END.join(
        [
            "the fake session's hooks left these signals missing:",
            *(PROBLEM_BULLET + problem for problem in problems),
            f"--- the fake's stream (exit code {run.exit_code}) ---",
            run.stdout,
            "--- the fake's standard error ---",
            run.stderr,
            "--- the decision-log lines read ---",
            *lines_read,
        ]
    )


def test_the_fake_client_runs_the_real_session_start_and_stop_hooks(installed_clone: Any, fake_client: Path) -> None:
    """D9 (AC-1.3, AC-1.4, AC-2.2): one fake session that finishes, run in this scenario's installed clone, reaches
    the clone's real SessionStart and Stop gates with its own payload and transcript, and ends with a success result;
    one assertion lists every missing signal."""
    session_id = str(uuid.uuid4())
    run_dir = installed_clone.run_dir(session_id=session_id)
    problems = _precondition_problems(run_dir=run_dir)
    fake_claude.write_script(client=fake_client, session_id=session_id, script=_finish_script())
    run = _run_fake(argv=_leg_arguments(client=fake_client, session_id=session_id), cwd=installed_clone.clone)
    problems.extend(_result_problems(run=run))
    problems.extend(_seeded_state_problems(run_dir=run_dir, session_id=session_id))
    signal_problems, lines_read = _signal_problems(
        installed=installed_clone, signals=_signals(run_key=session_id[:RUN_KEY_LENGTH])
    )
    problems.extend(signal_problems)
    assert not problems, _failure_message(problems=problems, run=run, lines_read=lines_read)
