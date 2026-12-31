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
from typing import Dict, List, Optional, Tuple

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
#: The first path component Kiro expands to the home directory (`sanitize_path_tool_arg`): a target that starts with
#: it is never the state file, which the gate joins to the project directory.
HOME_COMPONENT = "~"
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
QUOTES = frozenset({SINGLE_QUOTE, DOUBLE_QUOTE})
#: The key of a NotDrainCommandError's `details`: the character the scanner refused, or the quote left open.
DETAIL_CHARACTER = "character"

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
    keys no fleet path and for a stat that raises. `Path.is_file` propagates a permission error
    (docs.python.org/3.9/library/pathlib.html, `Path.is_file`), caught as `hooklib._fleet_file_exists` catches it. A
    directory is no stop file."""
    try:
        return lib.fleet_stop_path(host_root=host_root, session=session).is_file()
    except (lib.FleetSessionIdError, OSError):
        return False


def _write_targets(*, tool_input: Dict[str, object]) -> List[str]:
    """Every non-empty string of `tool_input`'s TARGET_FIELDS, in their order: a tool writes the field it reads and
    ignores the other, so each is a target."""
    values = [tool_input.get(field_name) for field_name in TARGET_FIELDS]
    return [value for value in values if isinstance(value, str) and value]


def _is_state_target(*, project_dir: Path, target: str, state: Path) -> bool:
    """Whether `target`, joined to `project_dir` when relative, resolves to `state` (non-strict resolution; `Path`
    equality is case-insensitive on Windows); False when its first component is HOME_COMPONENT."""
    path = Path(target)
    if path.parts[:1] == (HOME_COMPONENT,):
        return False
    absolute = path if path.is_absolute() else project_dir / path
    return absolute.resolve() == state.resolve()


def is_state_write(*, ctx: lib.Context, state: Optional[Path]) -> bool:
    """Whether the call names at least one target and every target is `state` (`_is_state_target`). False when
    `state` is None, when `tool_input` is no object or names no target, and when a resolution raises OSError,
    ValueError or RuntimeError."""
    if state is None:
        return False
    tool_input = ctx.payload.data.get(FIELD_TOOL_INPUT)
    if not isinstance(tool_input, dict):
        return False
    targets = _write_targets(tool_input=tool_input)
    if not targets:
        return False
    try:
        return all(_is_state_target(project_dir=ctx.project_dir, target=target, state=state) for target in targets)
    except (OSError, ValueError, RuntimeError):
        return False


class _CommandScanner:
    """The three-state reader `simple_commands` runs over a command, one character at a time (design D5).

    Plain: a blank ends a word; a separator ends the word and the simple command; a FORBIDDEN_UNQUOTED character
    raises NotDrainCommandError; a quote enters its state; any other character extends the word. Single-quoted and
    double-quoted: every character up to the quote that opened the state extends the word. A quoted run joins the word
    it touches (`a"b c"d` is the one word `ab cd`; `""` is an empty word). Empty simple commands are dropped."""

    def __init__(self) -> None:
        self.commands: List[List[str]] = []
        self.words: List[str] = []
        self.word: List[str] = []
        #: whether a word is open: a quoted run opens one even when it adds no character
        self.in_word = False
        #: the quote whose state the scanner is in; "" in the plain state
        self.quote = ""

    def read(self, *, character: str) -> None:
        """One character, in the state the scanner is in."""
        if self.quote:
            self._quoted(character=character)
        else:
            self._plain(character=character)

    def _quoted(self, *, character: str) -> None:
        if character == self.quote:
            self.quote = ""
        else:
            self.word.append(character)

    def _plain(self, *, character: str) -> None:
        if character in BLANKS or character in SEPARATORS:
            self._end_word()
            if character in SEPARATORS:
                self._end_command()
            return
        if character in FORBIDDEN_UNQUOTED:
            raise NotDrainCommandError(
                message=f"an unquoted {character!r} redirects, opens a subshell, starts a comment or expands",
                details={DETAIL_CHARACTER: character},
            )
        if character in QUOTES:
            self.quote = character
        else:
            self.word.append(character)
        self.in_word = True

    def _end_word(self) -> None:
        if self.in_word:
            self.words.append("".join(self.word))
            self.word = []
            self.in_word = False

    def _end_command(self) -> None:
        if self.words:
            self.commands.append(self.words)
            self.words = []

    def finish(self) -> List[List[str]]:
        """The simple commands read; NotDrainCommandError when a quote is still open."""
        if self.quote:
            raise NotDrainCommandError(
                message=f"the command leaves a {self.quote} quote open", details={DETAIL_CHARACTER: self.quote}
            )
        self._end_word()
        self._end_command()
        return self.commands


def simple_commands(*, command: str) -> List[List[str]]:
    """The words of each simple command of `command`, read left to right in three states (plain, single-quoted,
    double-quoted); NotDrainCommandError first for any FORBIDDEN_ANYWHERE character, then for an unquoted
    FORBIDDEN_UNQUOTED character, and at the end for an open quote.

    A backslash is refused because it is the one character that changes how a quote ends; a backtick and `$` because
    every expansion that runs inside double quotes starts with one of them (the GNU Bash Reference Manual, "Double
    Quotes"); unquoted braces and glob characters because brace and pathname expansion make new words after the scan
    ("Shell Expansions")."""
    for character in FORBIDDEN_ANYWHERE:
        if character in command:
            raise NotDrainCommandError(
                message=f"{character!r} is refused anywhere in a drain command", details={DETAIL_CHARACTER: character}
            )
    scanner = _CommandScanner()
    for character in command:
        scanner.read(character=character)
    return scanner.finish()


def _is_branch_push(*, arguments: List[str], branch: str) -> bool:
    """Whether the words after `push` are options of PUSH_OPTIONS only and exactly two other words, the second of
    them `branch` or `HEAD:<branch>`, for a `branch` that is no placeholder."""
    options = [word for word in arguments if word.startswith("-")]
    if any(option not in PUSH_OPTIONS for option in options):
        return False
    refs = [word for word in arguments if not word.startswith("-")]
    if len(refs) != 2 or lib.is_placeholder(value=branch):
        return False
    return refs[1] in (branch, HEAD_REFSPEC_PREFIX + branch)


def is_drain_invocation(*, words: List[str], branch: str) -> bool:
    """Whether `words` are `git [-C <dir>]... add|commit ...`, or a push of `branch` (or `HEAD:<branch>`). Every `-C`
    after `git` is consumed with the word after it (none left is False); the next word is the subcommand. A subcommand
    in DRAIN_SUBCOMMANDS holds whatever follows it."""
    if not words or words[0] != GIT:
        return False
    index = 1
    while index < len(words) and words[index] == GIT_DIR_OPTION:
        if index + 1 >= len(words):
            return False
        index += 2
    if index >= len(words):
        return False
    subcommand = words[index]
    if subcommand in DRAIN_SUBCOMMANDS:
        return True
    return subcommand == PUSH and _is_branch_push(arguments=words[index + 1 :], branch=branch)


def is_drain_command(*, command: str, branch: str) -> bool:
    """Whether `command` holds at least one simple command and every one is a drain invocation; a command the scanner
    refuses (NotDrainCommandError) is none."""
    try:
        commands = simple_commands(command=command)
    except NotDrainCommandError:
        return False
    return bool(commands) and all(is_drain_invocation(words=words, branch=branch) for words in commands)


def stop_message(*, stop: Path, state: Optional[Path], branch: str) -> str:
    """The refusal of design D6: the head naming `stop`; the state-file bullet naming `state`, or the no-state bullet;
    the commit-and-push bullet, or the commit-only bullet when `branch` is a placeholder; the tail, or the no-state
    tail. The git bullets are printed as written: their braces are no placeholders."""
    state_lines = (
        [line.format(state=state) for line in STOP_STATE_LINES] if state is not None else list(STOP_NO_STATE_LINES)
    )
    git_lines = STOP_NO_BRANCH_LINES if lib.is_placeholder(value=branch) else STOP_GIT_LINES
    tail = STOP_TAIL if state is not None else STOP_NO_STATE_TAIL
    return "\n".join([STOP_HEAD.format(stop=stop), *state_lines, *git_lines, tail]) + "\n"


def run(ctx: lib.Context) -> lib.Decision:
    """Design D5's steps in order; the first step that answers decides. Steps 1 to 5 fail open and log nothing."""
    tool = ctx.payload.tool_name
    if tool not in TOOLS:
        return lib.allow()
    sid = ctx.session_id
    if not sid:
        return lib.allow()
    host_root = ctx.host_root
    if host_root is None:
        return lib.allow()
    if not stop_requested(host_root=host_root, session=sid):
        return lib.allow()
    if not ctx.live_fleet_leg():
        return lib.allow()
    _verdict, run_dir = ctx.resolve()
    state = run_dir / lib.RESUME_FILENAME if run_dir is not None else None
    branch = ctx.field(path=state, name=STATE_BRANCH) if state is not None else ""
    run_name = run_dir.name if run_dir is not None else lib.session_run_id(session=sid)
    who = f"run={run_name} tool={tool}"  # never the command text
    if tool in STATE_WRITE_TOOLS and is_state_write(ctx=ctx, state=state):
        ctx.log(hook=HOOK, decision=DECISION_ALLOW_DRAIN, detail=f"{who} state file")
        return lib.allow()
    if tool in SHELL_TOOLS and is_drain_command(command=ctx.payload.command, branch=branch):
        ctx.log(hook=HOOK, decision=DECISION_ALLOW_DRAIN, detail=f"{who} drain command")
        return lib.allow()
    ctx.log(hook=HOOK, decision=DECISION_BLOCK, detail=who)
    stop = lib.fleet_stop_path(host_root=host_root, session=sid)
    return lib.block(reason=stop_message(stop=stop, state=state, branch=branch))
