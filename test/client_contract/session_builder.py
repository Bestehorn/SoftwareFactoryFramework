"""The only starter of ``claude`` in the client-contract suite (issue #99, design "Sessions"; AC-3.1, AC-3.2, AC-3.4).

Every session of the suite is a keeper leg (DL-002; design note §2, row "Leg"): ``arguments`` builds its argument list
from a ``SessionPlan``, and ``start`` starts it, the module's one process start, with that list as its argv. The
session's stream goes to a file, its standard error to a sibling file, its standard input is empty and the job's
environment is inherited unchanged (DL-003). The handle's ``wait()`` gives a ``SessionRun``, which a scenario judges
through ``require`` by its last ``result`` event (``SessionRun.result``), never by its exit code (AC-3.4): the exit code
is recorded but never judged.

Imports ``stream_reader`` by module name (design "Collection"): the suite's ``prepend`` mode, the probe's own directory
and the default tests' by-path loads all put it there first. Standard library otherwise.
"""

from __future__ import annotations

import logging
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import stream_reader

logger = logging.getLogger(__name__)

#: The program every session runs (AC-3.2: the only string ``claude`` of the suite).
CLAUDE = "claude"

# --- A keeper leg's flags (design "Sessions"); no other flag exists in this module (AC-3.1) -------------------------
PRINT_FLAG = "-p"
OUTPUT_FORMAT_FLAG = "--output-format"
STREAM_JSON = "stream-json"
VERBOSE_FLAG = "--verbose"
SETTINGS_FLAG = "--settings"
MAX_TURNS_FLAG = "--max-turns"
SESSION_ID_FLAG = "--session-id"
RESUME_FLAG = "--resume"
HOOK_EVENTS_FLAG = "--include-hook-events"

# --- Design values (design "Sessions", the table) -------------------------------------------------------------------
#: Every session's process bound.
SESSION_TIMEOUT_SECONDS = 600
#: The turn limit of a one-reply session: room for a tool call the SessionStart context prompts.
MAX_TURNS_REPLY = 4

#: The suffix of the stream file's sibling that receives the session's standard error.
STDERR_SUFFIX = ".stderr"
#: Standard error is read for a message, so an undecodable byte is replaced, never raised.
DECODE_ERRORS = "replace"

#: The ``details`` keys of a ``ContractSessionError``.
DETAIL_PLAN = "plan"
DETAIL_STREAM = "stream"
DETAIL_EXIT_CODE = "exit_code"
DETAIL_IS_ERROR = "is_error"
DETAIL_SUBTYPE = "subtype"
DETAIL_TERMINAL_REASON = "terminal_reason"
DETAIL_ACCEPT = "accept"


class ContractSuiteError(Exception):
    """A refusal or failure of the client-contract suite's support logic; ``details`` carries structured context, if
    any (as ``test/forge/ephemeral.py`` ``ForgeSuiteError``)."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = details


class ContractSessionError(ContractSuiteError):
    """A session that could not start, outlived its bound, wrote an unreadable stream or no ``result`` event, ended
    outside its accepted results, or lacked a signal a scenario's precondition needs; the message names the plan."""


@dataclass(frozen=True)
class SessionPlan:
    """One session a scenario runs: its name, its prompt, its turn limit, whether it resumes the session id it is
    given (``--resume``) or starts it (``--session-id``), and whether its stream carries hook events."""

    name: str
    prompt: str
    max_turns: int
    resume: bool
    include_hook_events: bool


def arguments(*, plan: SessionPlan, session_id: str, settings_file: Path) -> List[str]:
    """The keeper leg's argument list for ``plan`` (AC-3.1): ``claude -p <prompt> --output-format stream-json
    --verbose --settings <settings_file> --max-turns <max_turns>``, then ``--resume <session_id>`` when the plan
    resumes, otherwise ``--session-id <session_id>``, and ``--include-hook-events`` when the plan asks for hook
    events."""
    argv = [
        CLAUDE,
        PRINT_FLAG,
        plan.prompt,
        OUTPUT_FORMAT_FLAG,
        STREAM_JSON,
        VERBOSE_FLAG,
        SETTINGS_FLAG,
        str(settings_file),
        MAX_TURNS_FLAG,
        str(plan.max_turns),
    ]
    argv += [RESUME_FLAG, session_id] if plan.resume else [SESSION_ID_FLAG, session_id]
    if plan.include_hook_events:
        argv.append(HOOK_EVENTS_FLAG)
    return argv


@dataclass(frozen=True)
class SessionRun:
    """A finished session: its plan, its stream's events in order, its exit code (recorded, never judged) and its
    standard error."""

    plan: SessionPlan
    events: List[Dict[str, Any]]
    exit_code: int
    stderr_text: str

    @property
    def result(self) -> Mapping[str, Any]:
        """The last ``result`` event of the stream (``stream_reader.final_result``); a stream with none raises
        ``ContractSessionError`` naming the plan."""
        found = stream_reader.final_result(events=self.events)
        if found is None:
            raise ContractSessionError(
                message=(
                    f"The session of plan {self.plan.name} wrote no `{stream_reader.TYPE_RESULT}` event "
                    f"(exit code {self.exit_code}); its stderr: {self.stderr_text}"
                ),
                details={DETAIL_PLAN: self.plan.name, DETAIL_EXIT_CODE: self.exit_code},
            )
        return found


def _is_accepted(*, result: Mapping[str, Any], accept: Sequence[Tuple[bool, str]]) -> bool:
    """``result``'s ``is_error``, a boolean, and ``subtype`` are one of the ``accept`` pairs."""
    is_error = result.get(stream_reader.KEY_IS_ERROR)
    subtype = result.get(stream_reader.KEY_SUBTYPE)
    return isinstance(is_error, bool) and any(
        is_error is accepted_error and subtype == accepted_subtype for accepted_error, accepted_subtype in accept
    )


def require(*, run: SessionRun, accept: Sequence[Tuple[bool, str]]) -> Mapping[str, Any]:
    """``run``'s last ``result`` event, when its (``is_error``, ``subtype``) is one of the ``accept`` pairs (AC-3.4);
    otherwise ``ContractSessionError`` naming the plan, the result's ``subtype``, ``is_error`` and ``terminal_reason``,
    and the stderr text. A run with no ``result`` event raises it too (``SessionRun.result``); the exit code is not
    judged. A session that must complete accepts only ``(False, "success")``."""
    result = run.result
    if _is_accepted(result=result, accept=accept):
        return result
    is_error = result.get(stream_reader.KEY_IS_ERROR)
    subtype = result.get(stream_reader.KEY_SUBTYPE)
    terminal_reason = result.get(stream_reader.KEY_TERMINAL_REASON)
    raise ContractSessionError(
        message=(
            f"The session of plan {run.plan.name} ended with subtype {subtype!r}, is_error {is_error!r} and "
            f"terminal_reason {terminal_reason!r}, outside the accepted {list(accept)!r} (exit code {run.exit_code}); "
            f"its stderr: {run.stderr_text}"
        ),
        details={
            DETAIL_PLAN: run.plan.name,
            DETAIL_SUBTYPE: subtype,
            DETAIL_IS_ERROR: is_error,
            DETAIL_TERMINAL_REASON: terminal_reason,
            DETAIL_ACCEPT: list(accept),
            DETAIL_EXIT_CODE: run.exit_code,
        },
    )


class SessionHandle:
    """A started session, ``start``'s answer: ``wait()`` gives its ``SessionRun``, or kills a process still running
    at its deadline, ``timeout_seconds`` after its start, and raises ``ContractSessionError`` naming the plan."""

    def __init__(
        self,
        *,
        plan: SessionPlan,
        process: subprocess.Popen[bytes],
        stream_path: Path,
        stderr_path: Path,
        deadline: float,
    ) -> None:
        self.plan = plan
        self.process = process
        self.stream_path = stream_path
        self.stderr_path = stderr_path
        self.deadline = deadline

    def _exit_code(self) -> int:
        """The process's exit code, waiting at most until the deadline; a process still running then is killed and
        raises ``ContractSessionError``."""
        remaining = max(0.0, self.deadline - time.monotonic())
        try:
            return self.process.wait(timeout=remaining)
        except subprocess.TimeoutExpired as exc:
            self.process.kill()
            self.process.wait()
            raise ContractSessionError(
                message=f"The session of plan {self.plan.name} was still running at its deadline and was killed",
                details={DETAIL_PLAN: self.plan.name, DETAIL_STREAM: str(self.stream_path)},
            ) from exc

    def wait(self) -> SessionRun:
        """The finished session's ``SessionRun``: its stream's events, its exit code and its standard error. A stream
        that is not one JSON object per line raises ``ContractSessionError`` naming the plan."""
        exit_code = self._exit_code()
        stderr_text = self.stderr_path.read_text(encoding=stream_reader.TEXT_ENCODING, errors=DECODE_ERRORS)
        try:
            events = stream_reader.read_events(path=self.stream_path)
        except (OSError, stream_reader.StreamFormatError) as exc:
            raise ContractSessionError(
                message=(
                    f"The stream of the session of plan {self.plan.name} cannot be read: {exc} (exit code "
                    f"{exit_code}); its stderr: {stderr_text}"
                ),
                details={
                    DETAIL_PLAN: self.plan.name,
                    DETAIL_STREAM: str(self.stream_path),
                    DETAIL_EXIT_CODE: exit_code,
                },
            ) from exc
        logger.debug("The session of plan %s exited %d with %d stream events", self.plan.name, exit_code, len(events))
        return SessionRun(plan=self.plan, events=events, exit_code=exit_code, stderr_text=stderr_text)


def start(
    *,
    plan: SessionPlan,
    session_id: str,
    settings_file: Path,
    cwd: Path,
    stream_path: Path,
    timeout_seconds: float,
) -> SessionHandle:
    """Starts ``plan``'s session in ``cwd`` from ``arguments(...)``, the module's one process start: standard output
    to ``stream_path``, standard error to its sibling ``<stream_path>.stderr``, standard input empty, the environment
    inherited unchanged (DL-003). A program that cannot start raises ``ContractSessionError`` naming the plan."""
    stderr_path = stream_path.with_name(stream_path.name + STDERR_SUFFIX)
    deadline = time.monotonic() + timeout_seconds
    with stream_path.open(mode="wb") as stdout, stderr_path.open(mode="wb") as stderr:
        try:
            process = subprocess.Popen(
                args=arguments(plan=plan, session_id=session_id, settings_file=settings_file),
                cwd=cwd,
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=stderr,
            )
        except OSError as exc:
            raise ContractSessionError(
                message=f"The session of plan {plan.name} could not start in {cwd}: {exc}",
                details={DETAIL_PLAN: plan.name},
            ) from exc
    return SessionHandle(
        plan=plan, process=process, stream_path=stream_path, stderr_path=stderr_path, deadline=deadline
    )
