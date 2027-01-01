"""The framework-update stage: each project's framework update check and, on available, its ``file`` step, with no
model session (issue #167, ``change.md`` AC-1 to AC-5).

``STAGE`` is ``framework-update``, ``CLASS`` ``act`` and ``ORDER`` 100, above ``project_state.ORDER``: the stage runs
after the project-state stage, and ``stage.runnable`` holds it in safe mode and after an earlier stage of the tick
failed (DL-001). ``run(tick=...)`` serves, in the order of ``tick.projects``, each entry that is ``available`` and whose
framework root (``registry.Project.framework_root``) holds ``scripts/framework_update_check.py``; any other entry gets
no process and keeps ``update_check`` None (DL-007). It runs on every tick, forge pass or not, and keeps no stamp,
cadence or record of its own: the check throttles itself (``docs/framework-update-check.md`` "Cadence").

A served project's steps (DL-002), each one ``subprocess.run`` (looked up on the module when called) of
``[sys.executable, *interpreter.marker_options(), <framework root>/scripts/<script>, *arguments]`` in the project's
directory, with no standard input, both streams captured as bytes and decoded here as UTF-8 with replacement, as
``forges/github.py`` ``stream_text`` decodes them (DL-011), ``check=False``, no ``env`` and no shell:

1. the check step, ``framework_update_check.py`` with no argument;
2. when the check exits ``EXIT_AVAILABLE`` (10), the file step, ``framework_update_issue.py file``, in the same tick;
   after any other exit, none (AC-2, AC-4: the check exits 13 while ``update.mode`` is ``off``). ``EXIT_AVAILABLE``
   is the stage's own constant, which a unit test pins to the check's, since the keeper imports no script (DL-008).

The time limit (DL-003) is ``TIME_SHARE`` of ``tick.remaining()`` at the stage's start, read on ``tick.monotonic``; each
step's ``timeout`` is what is left of it. No step starts once it is spent or ``tick.expired`` is set, and a project left
without a step keeps ``update_check`` None (DL-012), so a step never runs into the tick's deadline.

A step that exits with any status, cannot be started (``OSError``) or outlives its timeout
(``subprocess.TimeoutExpired``, the child killed by ``subprocess.run``) is recorded and the next project served; the
stage raises nothing for it, so the step leaves the tick ``healthy`` (AC-3). The entry's ``update_check`` is a
``stage.UpdateCheckOutcome`` of the step that ran last (``check`` or ``file``), its exit status (None when it raised),
its line and the tick's ``started_at`` (AC-5). The line is the first line of the step's standard output that holds
more than white space, stripped; for a step that printed none it is the stage's own text, which names the exit status,
or the exception's class, and never the standard error. Such a step is logged at WARNING, naming the project's
directory, the step, its exit status or cause, and its standard error.

The stage starts no leg and no model session, admits, claims and takes nothing, and writes no file: the steps' files
are theirs (UB-2, UB-4). Standard library only.
"""

from __future__ import annotations

import logging
import subprocess  # nosec B404  # this interpreter running the project's two update scripts, a fixed argv list, no shell
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from fleet_keeper import interpreter
from fleet_keeper.stage import CLASS_ACT, ProjectEntry, TickContext, UpdateCheckOutcome

# --- D2's stage contract (DL-001) -----------------------------------------------------------------------------------
STAGE = "framework-update"
CLASS = CLASS_ACT
#: Above ``project_state.ORDER`` (0): the stage runs after the project-state stage.
ORDER = 100

# --- The time limit (DL-003) ----------------------------------------------------------------------------------------
#: The share of the tick's remaining time at the stage's start that the stage's steps may take together.
TIME_SHARE = 0.5
NO_TIME_LEFT = 0.0

# --- The steps (DL-002, DL-008; docs/framework-update-check.md) -----------------------------------------------------
#: The check's exit when a newer release may be installed: ``framework_update_check.py`` ``EXIT_AVAILABLE``.
EXIT_AVAILABLE = 10
SCRIPTS_DIRNAME = "scripts"
CHECK_SCRIPT = "framework_update_check.py"
FILE_SCRIPT = "framework_update_issue.py"
STEP_CHECK = "check"
STEP_FILE = "file"
CHECK_ARGUMENTS: Tuple[str, ...] = ()
FILE_ARGUMENTS: Tuple[str, ...] = ("file",)
#: The encoding of the steps' standard streams, and how a byte that is no UTF-8 is shown (DL-011).
STREAM_ENCODING = "utf-8"
DECODE_ERRORS = "replace"

# --- Messages -------------------------------------------------------------------------------------------------------
LINE_EXITED = "the {step} step exited {exit_status} and printed no line"
LINE_NOT_STARTED = "the {step} step could not be started: {cause}"
LINE_TIMED_OUT = "the {step} step did not end within {timeout:g} s: {kind}"
CAUSE_EXITED = "exit {exit_status}"
CAUSE_ERROR = "{kind}: {error}"
CAUSE_TIMED_OUT = "{kind} after {timeout:g} s"
LOG_NO_LINE = "the framework-update stage: the %s step of %s printed no line (%s); standard error: %s"

logger = logging.getLogger(name=__name__)


@dataclass(frozen=True)
class Step:
    """One of the stage's steps: its name, its script in ``scripts/`` of the framework root and its arguments."""

    name: str
    script: str
    arguments: Tuple[str, ...]

    def argv(self, *, framework_root: Path) -> List[str]:
        """``[sys.executable, *marker_options(), <framework_root>/scripts/<script>, *arguments]``, the marker options
        read now."""
        script = framework_root / SCRIPTS_DIRNAME / self.script
        return [sys.executable, *interpreter.marker_options(), str(script), *self.arguments]


CHECK_STEP = Step(name=STEP_CHECK, script=CHECK_SCRIPT, arguments=CHECK_ARGUMENTS)
FILE_STEP = Step(name=STEP_FILE, script=FILE_SCRIPT, arguments=FILE_ARGUMENTS)


class TimeLimit:
    """The stage's time limit in one tick (DL-003): ``TIME_SHARE`` of ``tick.remaining()`` at the stage's start, read
    on ``tick.monotonic``."""

    def __init__(self, *, tick: TickContext) -> None:
        self.tick = tick
        self.ends_at = tick.monotonic() + TIME_SHARE * tick.remaining()

    def left(self) -> float:
        """The seconds left of the limit now; none once the tick has expired."""
        if self.tick.expired.is_set():
            return NO_TIME_LEFT
        return max(NO_TIME_LEFT, self.ends_at - self.tick.monotonic())


def stream_text(*, stream: Optional[bytes]) -> str:
    """A captured stream as text, stripped: its bytes decoded as UTF-8 with replacement, as ``forges/github.py``
    ``stream_text`` decodes them (DL-011); empty when nothing was captured. The steps capture both streams as bytes,
    so a stream is bytes, or None for a step that raised."""
    if stream is None:
        return ""
    return stream.decode(encoding=STREAM_ENCODING, errors=DECODE_ERRORS).strip()


def first_line(*, stream: Optional[bytes]) -> str:
    """The first line of the captured standard output `stream` that holds more than white space, stripped; empty when
    it holds none (DL-013). ``stream_text`` strips the stream before it is split, so its first line is that line."""
    lines = stream_text(stream=stream).splitlines()
    return lines[0].strip() if lines else ""


def checkable(*, entry: ProjectEntry) -> bool:
    """`entry` is available and its framework root holds the check script (AC-1, DL-007); a script whose existence
    cannot be told counts as absent."""
    if not entry.available:
        return False
    try:
        return (entry.project.framework_root / SCRIPTS_DIRNAME / CHECK_SCRIPT).is_file()
    except OSError:
        return False


def no_line(
    *,
    tick: TickContext,
    entry: ProjectEntry,
    step: Step,
    exit_status: Optional[int],
    line: str,
    cause: str,
    stderr: Optional[bytes],
) -> UpdateCheckOutcome:
    """The outcome of a step that printed no line, its line the stage's own text `line`, logged at WARNING naming the
    project, the step, its `cause` and its standard error `stderr` (AC-3)."""
    logger.warning(LOG_NO_LINE, step.name, entry.directory, cause, stream_text(stream=stderr))
    return UpdateCheckOutcome(step=step.name, exit_status=exit_status, line=line, at=tick.started_at)


def run_step(*, tick: TickContext, entry: ProjectEntry, step: Step, limit: TimeLimit) -> Optional[UpdateCheckOutcome]:
    """`step` run for `entry`'s project within what is left of `limit`, and its outcome; None when nothing is left, so
    the step did not start (AC-3, DL-012). Raises nothing for an exit status, an ``OSError`` or a timeout."""
    timeout = limit.left()
    if timeout <= NO_TIME_LEFT:
        return None
    try:
        completed = subprocess.run(  # nosec B603  # this interpreter and the framework root's script, fixed argv, no shell
            args=step.argv(framework_root=entry.project.framework_root),
            cwd=entry.directory,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        kind = type(error).__name__
        cause = CAUSE_TIMED_OUT.format(kind=kind, timeout=timeout)
        line = LINE_TIMED_OUT.format(step=step.name, timeout=timeout, kind=kind)
        return no_line(tick=tick, entry=entry, step=step, exit_status=None, line=line, cause=cause, stderr=error.stderr)
    except OSError as error:
        cause = CAUSE_ERROR.format(kind=type(error).__name__, error=error)
        line = LINE_NOT_STARTED.format(step=step.name, cause=cause)
        return no_line(tick=tick, entry=entry, step=step, exit_status=None, line=line, cause=cause, stderr=None)
    printed = first_line(stream=completed.stdout)
    if printed:
        return UpdateCheckOutcome(step=step.name, exit_status=completed.returncode, line=printed, at=tick.started_at)
    exit_status = completed.returncode
    line = LINE_EXITED.format(step=step.name, exit_status=exit_status)
    cause = CAUSE_EXITED.format(exit_status=exit_status)
    return no_line(
        tick=tick, entry=entry, step=step, exit_status=exit_status, line=line, cause=cause, stderr=completed.stderr
    )


def serve(*, tick: TickContext, entry: ProjectEntry, limit: TimeLimit) -> bool:
    """`entry`'s check step and, when it exits ``EXIT_AVAILABLE``, its file step, the outcome of each step that ran
    recorded as ``entry.update_check`` (AC-2, AC-5); answers False when a step found nothing left of `limit`, so no
    later step starts."""
    checked = run_step(tick=tick, entry=entry, step=CHECK_STEP, limit=limit)
    if checked is None:
        return False
    entry.update_check = checked
    if checked.exit_status != EXIT_AVAILABLE:
        return True
    filed = run_step(tick=tick, entry=entry, step=FILE_STEP, limit=limit)
    if filed is None:
        return False
    entry.update_check = filed
    return True


def run(*, tick: TickContext) -> None:
    """Each checkable entry of ``tick.projects`` served in order within the stage's time limit, until a step finds
    nothing left of it (AC-1, AC-3)."""
    limit = TimeLimit(tick=tick)
    for entry in tick.projects.values():
        if checkable(entry=entry) and not serve(tick=tick, entry=entry, limit=limit):
            return
