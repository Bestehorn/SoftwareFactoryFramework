"""fleet-stop — PreToolUse gate: the fleet keeper's cooperative stop channel for a live fleet leg (issue #106, D5).

While the keeper's stop file for this session, `<host root>/fleet/stop/<session>`, exists and the session is a live
fleet leg (`hooklib.Context.live_fleet_leg`: the live keeper's valid record names this session for this project), every
shell and file-write call is refused with "park now" except two: a write of the run's state file with the Edit or
Write tool, and one shell command made only of `git add`, `git commit` and a `git push` of the run's recorded BRANCH.
The leg commits and pushes the work worth keeping, appends `Phase: PARKED` and `PARKED_ON: drain`, and ends the turn;
the keeper, not the leg, resumes it.

COOPERATIVE, NOT ACCESS CONTROL. The stop file belongs to the OS user, as the keeper's record and heartbeat do, so any
process of that user can write or remove it; the keeper's job kill after the stop bound is the hard stop. A command is
scanned, never run: the scanner reads bash quoting and refuses a backslash, a backtick and `$` anywhere, and an
unquoted `<`, `>`, `(`, `)`, `#`, `{`, `}`, `*`, `?` or `[`, the characters that redirect, open a subshell, start a
comment, expand, or change how a quote ends.

Fails OPEN on every read before it knows the session is a stopped live fleet leg: a tool it does not judge, no session
id, no host root, no stop file (or one it cannot stat), no live leg. Those paths log nothing, so a session that is not
a stopped live leg leaves no trace of this gate. After that it fails CLOSED: a payload it cannot read is no state-file
write and no drain command. An allowed call still runs every later PreToolUse gate, so `spec-tdd-gate` still refuses
`--no-verify` and `merge-steward` a trunk push. Its TOOLS lie inside the union the other PreToolUse gates declare, so
the derived matcher and every installed `settings.json` stay as they are. Switched off by
`"disabled_gates": ["fleet-stop"]` in `hooks.config.json`.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import hooklib as lib

HOOK = "fleet-stop"
EVENT = "pre-tool-use"  # the dispatcher runs this gate on this event
ORDER = 12  # framework gates 10..90: after no-env-vars (10), before no-foreground-sleep (15) and every later gate
SHELL_TOOLS = {"Bash", "shell", "execute_bash", "execute_cmd", "executeBash"}
#: The write tools of both hosts, the set `gate_framework_paths.TOOLS` declares.
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit", "fs_write", "write"}
#: The tools a stopped leg may write its state file with.
STATE_WRITE_TOOLS = WRITE_TOOLS - {"NotebookEdit"}
TOOLS = SHELL_TOOLS | WRITE_TOOLS  # PreToolUse only: the tool names this gate judges

# --- the payload and the run's state ------------------------------------------------------------------------------
FIELD_TOOL_INPUT = "tool_input"
#: The target fields, in the order read: Claude Code's `file_path`, Kiro's `path`.
TARGET_FIELDS = ("file_path", "path")
STATE_BRANCH = "BRANCH"

# --- the drain command's grammar ----------------------------------------------------------------------------------
GIT = "git"
GIT_DIR_OPTION = "-C"
DRAIN_SUBCOMMANDS = frozenset({"add", "commit"})
PUSH = "push"
PUSH_OPTIONS = frozenset({"-u", "--set-upstream"})
HEAD_REFSPEC_PREFIX = "HEAD:"
#: Refused anywhere, quoted or not: a backslash changes how a quote ends; a backtick and `$` start every expansion
#: that runs inside double quotes.
FORBIDDEN_ANYWHERE = ("\\", "`", "$")
#: Refused outside quotes: redirection, a subshell, a comment, and brace and pathname expansion.
FORBIDDEN_UNQUOTED = frozenset("<>()#{}*?[")
SEPARATORS = frozenset(";&|\n")
BLANKS = frozenset(" \t")
SINGLE_QUOTE = "'"
DOUBLE_QUOTE = '"'

# --- the decision log ---------------------------------------------------------------------------------------------
DECISION_BLOCK = "BLOCK"
DECISION_ALLOW_DRAIN = "ALLOW_DRAIN"

# --- the refusal (design D6) --------------------------------------------------------------------------------------
PARK_NOW = "park now"
#: The refusal's head: `{stop}` is the stop file.
STOP_HEAD = (
    HOOK + ": " + PARK_NOW + " — the fleet keeper asked this leg to stop: its stop file {stop} exists.\n"
    "Every shell and file-write call is refused except these two:"
)
#: The first exception when the gates name a state file: `{state}` is that file.
STOP_STATE_LINES: Tuple[str, ...] = (
    "  * a write of this run's state file with the Edit or Write tool:",
    "        {state}",
)
STOP_NO_STATE_LINES: Tuple[str, ...] = ("  * no write: the gates name no run state file for this session",)
#: The second exception when the run records a BRANCH; printed as written (its braces are no placeholders).
STOP_GIT_LINES: Tuple[str, ...] = (
    "  * the commit and push of your issue branch: one shell command made only of `git add …`, `git commit …` and",
    "    `git push <remote> <BRANCH>` (or `HEAD:<BRANCH>`, with `-u` when needed), each as `git` or `git -C <dir>`;",
    '    give the message with `-m "…"`. A backslash, a backtick or `$` anywhere, or an unquoted `<`, `>`, `(`, `)`, '
    "`#`,",
    "    `{`, `}`, `*`, `?` or `[`, refuses the whole call, as does any other command.",
)
#: The second exception when the run records no BRANCH: the commit only, printed as written.
STOP_NO_BRANCH_LINES: Tuple[str, ...] = (
    "  * the commit of your issue branch: one shell command made only of `git add …` and `git commit …`, each as",
    "    `git` or `git -C <dir>`; this run records no BRANCH, so no push is allowed. Give the message with",
    '    `-m "…"`. A backslash, a backtick or `$` anywhere, or an unquoted `<`, `>`, `(`, `)`, `#`, `{`, `}`, `*`, `?`',
    "    or `[`, refuses the whole call, as does any other command.",
)
STOP_TAIL = (
    "Commit and push the work worth keeping, then APPEND at the END of the state file:\n"
    "    Phase: PARKED\n"
    "    PARKED_ON: drain\n"
    "and end the turn with the SESSION verdict. The keeper, not you, resumes this leg."
)
STOP_NO_STATE_TAIL = "End the turn with the SESSION verdict. The keeper, not you, resumes this leg."


class FleetStopError(lib.FleetError):
    """The base of this gate's errors (#106 design D5); `details` names what was read."""


class NotDrainCommandError(FleetStopError):
    """A shell command this gate cannot read as drain commands: a forbidden character, or a quote left open."""


def stop_requested(*, host_root: Path, session: str) -> bool:
    """Whether the keeper's stop file for `session` exists as a file under `host_root`; False for a session id that
    keys no fleet path and for a stat that raises."""
    raise NotImplementedError("gate_fleet_stop.stop_requested: issue #106 design D5, not built yet")


def is_state_write(*, ctx: lib.Context, state: Optional[Path]) -> bool:
    """Whether the call's target, joined to the project directory when relative, resolves to `state`."""
    raise NotImplementedError("gate_fleet_stop.is_state_write: issue #106 design D5, not built yet")


def simple_commands(*, command: str) -> List[List[str]]:
    """The words of each simple command of `command`, read left to right in three states (plain, single-quoted,
    double-quoted); NotDrainCommandError for a forbidden character or an open quote."""
    raise NotImplementedError("gate_fleet_stop.simple_commands: issue #106 design D5, not built yet")


def is_drain_invocation(*, words: List[str], branch: str) -> bool:
    """Whether `words` are `git [-C <dir>]... add|commit ...`, or a push of `branch` (or `HEAD:<branch>`)."""
    raise NotImplementedError("gate_fleet_stop.is_drain_invocation: issue #106 design D5, not built yet")


def is_drain_command(*, command: str, branch: str) -> bool:
    """Whether `command` holds at least one simple command and every one is a drain invocation."""
    return False


def stop_message(*, stop: Path, state: Optional[Path], branch: str) -> str:
    """The refusal of design D6, with its no-state and no-branch variants."""
    raise NotImplementedError("gate_fleet_stop.stop_message: issue #106 design D6, not built yet")


def run(ctx: lib.Context) -> lib.Decision:
    return lib.allow()
