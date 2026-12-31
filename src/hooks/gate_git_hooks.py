"""git-hooks-path — SessionStart. Points this clone's local ``core.hooksPath`` at the tracked hooks in ``.githooks``,
or in a no-commit install at the framework hook directory ``<git common dir>/framework-hooks``, when its effective value
does not resolve there, and says so once when the interpreter the git hooks start on is not usable on this host (issue
#209, design C4; issue #179, design C5).

The judgement and the one write belong to the setup step, ``<framework root>/scripts/setup_hooks.py`` (design C2): the
gate runs its ``--session-start`` form as a child under ``python -I -X utf8``, with a fixed argument list, no shell,
from the project directory, bounded by SETUP_TIMEOUT_SECONDS. Only the top level of a work tree is judged (UB-11). The
child's exit 3 (not judged: not the top level) allows silently; 0 and 1 hand on the child's one line, followed by the
interpreter line when `hooklib.hook_interpreter` finds no usable GIT_HOOK_INTERPRETER (AC-3.5, AC-3.6); anything else
is the gate's own failure line. The exit is always 0: session start never blocks.
"""

from __future__ import annotations

import shutil
import subprocess  # nosec B404  # the framework root's setup step with a fixed argv, no shell
import sys
from pathlib import Path
from typing import Callable, Optional

import hooklib as lib

HOOK = "git-hooks-path"
EVENT = "session-start"  # the dispatcher runs this gate on this event
ORDER = 40  # framework gates 10..90: after continuous-work-reinject (30)
#: The interpreter the git hooks name on their first line (`#!/usr/bin/env python`): AC-3.4's one definition.
GIT_HOOK_INTERPRETER = "python"
#: The bound on the setup child, below the session-start registration's timeout (`hooks.REGISTRATION_TIMEOUTS`).
SETUP_TIMEOUT_SECONDS = 15
#: The lookup handed to `hooklib.hook_interpreter` and never called here: the tests' seam.
which: Callable[[str], Optional[str]] = shutil.which

# --- The top level (design C4 step 1) -------------------------------------------------------------------------------
REV_PARSE_TOP_LEVEL = ("rev-parse", "--show-toplevel")

# --- The setup child (design C4 steps 2 to 6) -----------------------------------------------------------------------
SETUP_DIR_NAME = "scripts"
SETUP_FILENAME = "setup_hooks.py"
#: `-I` ignores the PYTHON* variables and keeps the script's directory off `sys.path`; `-X utf8` fixes the encoding.
CHILD_FLAGS = ("-I", "-X", "utf8")
SESSION_START_OPTION = "--session-start"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
#: The setup step's `--session-start` statuses: judged (silent or its line), its failure line, not judged.
EXIT_JUDGED = 0
EXIT_FAILED = 1
EXIT_NOT_JUDGED = 3
JUDGED_STATUSES = (EXIT_JUDGED, EXIT_FAILED)

# --- The lines ------------------------------------------------------------------------------------------------------
LINE_END = "\n"
WHITESPACE = (" ", "\t")
SESSION_FAILED = "GIT HOOKS NOT ENABLED: {reason}. Run: {command}"
SETUP_COMMAND_IN_TOP = f"python {SETUP_DIR_NAME}/{SETUP_FILENAME}"
SETUP_COMMAND_ELSEWHERE = "python {path}"
QUOTED = '"{text}"'
REASON_MISSING = "{path} is not a file"
REASON_EXITED = "{program} {option} exited {status}"
REASON_NOT_STARTED = "{program} {option} could not start ({kind}: {error})"
REASON_TIMED_OUT = "{program} {option} did not finish within {seconds} seconds"
REASON_SAID = ": {said}"
INTERPRETER_LINE = (
    'GIT HOOKS CANNOT RUN: the git hooks start with "{name}", which resolves to {resolution}; every commit and '
    "push fails until a Python 3.9 or later answers to that name."
)


def run(ctx: lib.Context) -> lib.Decision:
    project = ctx.project_dir
    if not _is_top_level(project_dir=project):
        return lib.allow()
    script = ctx.framework_root / SETUP_DIR_NAME / SETUP_FILENAME
    command = _setup_command(script=script, project_dir=project)
    if not script.is_file():
        return _failure(reason=REASON_MISSING.format(path=script), command=command)
    try:
        completed = subprocess.run(  # nosec B603  # the framework root's setup step, fixed argv, no shell
            args=[sys.executable, *CHILD_FLAGS, str(script), SESSION_START_OPTION],
            cwd=str(project),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            timeout=SETUP_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        timed_out = REASON_TIMED_OUT.format(program=script, option=SESSION_START_OPTION, seconds=SETUP_TIMEOUT_SECONDS)
        return _failure(reason=f"{timed_out}{_said(data=error.stderr)}", command=command)
    except (OSError, subprocess.SubprocessError) as error:
        reason = REASON_NOT_STARTED.format(
            program=script, option=SESSION_START_OPTION, kind=type(error).__name__, error=error
        )
        return _failure(reason=reason, command=command)
    if completed.returncode == EXIT_NOT_JUDGED:
        return lib.allow()
    if completed.returncode not in JUDGED_STATUSES:
        exited = REASON_EXITED.format(program=script, option=SESSION_START_OPTION, status=completed.returncode)
        return _failure(reason=f"{exited}{_said(data=completed.stderr)}", command=command)
    return lib.allow(stdout=_with_interpreter_line(text=completed.stdout))


def _is_top_level(*, project_dir: Path) -> bool:
    """True where git names `project_dir` as the top level of its work tree, compared as resolved paths (step 1)."""
    top = lib._git(args=list(REV_PARSE_TOP_LEVEL), cwd=project_dir)  # noqa: SLF001 — library helper
    answer = (top or "").strip()
    if not answer:
        return False
    return Path(answer).resolve() == project_dir.resolve()


def _setup_command(*, script: Path, project_dir: Path) -> str:
    """The command the failure line names, as the setup step names it: `python scripts/setup_hooks.py` when the script
    is the project's own, else `python <its path>`, quoted where the path holds whitespace."""
    if script.resolve() == (project_dir / SETUP_DIR_NAME / SETUP_FILENAME).resolve():
        return SETUP_COMMAND_IN_TOP
    path = str(script)
    shown = QUOTED.format(text=path) if any(space in path for space in WHITESPACE) else path
    return SETUP_COMMAND_ELSEWHERE.format(path=shown)


def _failure(*, reason: str, command: str) -> lib.Decision:
    """The gate's own failure line, in the setup step's form (design C2, the `--session-start` row)."""
    return lib.allow(stdout=f"{SESSION_FAILED.format(reason=reason, command=command)}{LINE_END}")


def _as_text(*, data: object) -> str:
    if isinstance(data, bytes):
        return data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    return data if isinstance(data, str) else ""


def _said(*, data: object) -> str:
    """The child's standard error folded to one line, as the tail of a reason; "" when it wrote nothing."""
    folded = " ".join(_as_text(data=data).split())
    return REASON_SAID.format(said=folded) if folded else ""


def _interpreter_line() -> Optional[str]:
    """Design C4's line when GIT_HOOK_INTERPRETER is not usable on this PATH (AC-3.5), else None (AC-3.6)."""
    try:
        lib.hook_interpreter(which=which, names=(GIT_HOOK_INTERPRETER,))
    except lib.HookInterpreterNotFoundError as error:
        resolved = (error.details or {}).get(GIT_HOOK_INTERPRETER)
        resolution = lib._describe_resolution(path=resolved)  # noqa: SLF001 — library helper
        return INTERPRETER_LINE.format(name=GIT_HOOK_INTERPRETER, resolution=resolution)
    return None


def _with_interpreter_line(*, text: str) -> str:
    """The child's output, followed by the interpreter line when there is one (design C4 step 5)."""
    line = _interpreter_line()
    if line is None:
        return text
    if text and not text.endswith(LINE_END):
        text = f"{text}{LINE_END}"
    return f"{text}{line}{LINE_END}"
