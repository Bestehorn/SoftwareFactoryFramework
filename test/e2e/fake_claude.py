"""The fake client: a standard-library stand-in for ``claude`` (issue #103, design.md D1 to D7).

The fake takes a keeper leg's argument list (``test/client_contract/session_builder.py`` ``arguments``), runs the hooks
the project's ``.claude/settings.json`` and the ``--settings`` source register, writes stream-json and a transcript,
and follows the scenario's script, read from ``scripts/<session id>.json`` beside the fake's installed copy. It runs as
a script (``main(argv=sys.argv[1:])``) and is importable for ``install``, ``write_script`` and its constants, which
scenarios use when they write a script.

Built: the argument list (D1), the client directory and the script hand-over (D2), the script's validation and the
session loop of every action of D3's table (``say``, ``tool``, ``finish``, ``park``, ``ask``, ``hang`` and
``api_error``) with its success, max-turns and API-error ends and the hang, the ``park`` and ``ask`` lines appended to
the run's ``resume_state.md`` (D3), the registered hooks of SessionStart, PreToolUse, Stop and StopFailure (D4), their
payloads and the transcript (D5), the stream (D6), and the script's ``stop_hooks`` (D7). Each refusal is a
``FakeClientError``, on which ``main`` exits ``EXIT_USAGE`` with the message on standard error: the argument list, the
script and the settings sources are refused before any hook runs, and a ``park`` or an ``ask`` whose run has no
``resume_state.md`` is refused at its step, with no ``result``. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, NoReturn, Optional, Sequence

logger = logging.getLogger(name=__name__)

LOG_FORMAT = "fake_claude %(levelname)s: %(message)s"

#: The exit code of every refusal, a ``FakeClientError`` (design.md § Components).
EXIT_USAGE = 2
#: The client's default cap of consecutive Stop blocks: "after stop hooks have continued the turn eight times in a
#: row" (code.claude.com/docs/en/hooks "Stop"; AC-1.7).
CONTINUATION_CAP = 8
#: The shell-form program, resolved on ``PATH`` (D4): ``sh`` on macOS and Linux, Git Bash's ``sh`` on Windows.
SHELL_PROGRAM = "sh"
#: A hook's stdout and stderr are decoded with this handler, the value of ``session_builder.DECODE_ERRORS``.
DECODE_ERRORS = "replace"
#: Every file the fake reads or writes is UTF-8 (design.md § Components).
TEXT_ENCODING = "utf-8"

# --- The argument list (D1): a keeper leg's flags, as ``session_builder`` names them --------------------------------
#: The parser's program name; its overridden ``error`` never prints it.
PROGRAM = "fake_claude"
PRINT_FLAG = "-p"
OUTPUT_FORMAT_FLAG = "--output-format"
STREAM_JSON = "stream-json"
VERBOSE_FLAG = "--verbose"
SETTINGS_FLAG = "--settings"
MAX_TURNS_FLAG = "--max-turns"
SESSION_ID_FLAG = "--session-id"
RESUME_FLAG = "--resume"
HOOK_EVENTS_FLAG = "--include-hook-events"
#: ``--output-format``'s one choice (D1).
OUTPUT_FORMATS = (STREAM_JSON,)
#: The argparse action of the two flags that take no value.
STORE_TRUE = "store_true"
#: The tokens of ``-p <prompt>``, which open the list (``session_builder.arguments``' order, D1).
PRINT_TOKENS = 2
#: The smallest ``--max-turns`` (D1: a positive integer).
MIN_TURNS = 1
#: ``write_script``'s parameter, named when it refuses a session id (D1).
SESSION_ID_PARAMETER = "session_id"

# --- The client directory (D2) ---------------------------------------------------------------------------------------
SCRIPTS_DIRECTORY = "scripts"
SCRIPT_SUFFIX = ".json"
#: ``write_script``'s indentation, so the script of a failed scenario reads easily.
SCRIPT_INDENT = 2

# --- The script's keys (D3, D7) -------------------------------------------------------------------------------------
KEY_STEPS = "steps"
KEY_ACTION = "action"
KEY_TEXT = "text"
KEY_NAME = "name"
KEY_INPUT = "input"
KEY_RESULT = "result"
KEY_EVENT = "event"
KEY_QUESTION = "question"
KEY_CATEGORY = "category"
KEY_STOP_HOOKS = "stop_hooks"

# --- The script's actions (D3) --------------------------------------------------------------------------------------
ACTION_SAY = "say"
ACTION_TOOL = "tool"
ACTION_FINISH = "finish"
ACTION_PARK = "park"
ACTION_ASK = "ask"
ACTION_HANG = "hang"
ACTION_API_ERROR = "api_error"

# --- The script's structure (D3, D7) --------------------------------------------------------------------------------
#: The script's members: ``steps`` and the optional ``stop_hooks`` (D7).
SCRIPT_KEYS = frozenset({KEY_STEPS, KEY_STOP_HOOKS})
#: ``stop_hooks`` when the script leaves it out (D7).
DEFAULT_STOP_HOOKS = True
#: Each action's required fields (D3's table).
REQUIRED_FIELDS = {
    ACTION_SAY: (KEY_TEXT,),
    ACTION_TOOL: (KEY_NAME, KEY_INPUT),
    ACTION_FINISH: (KEY_TEXT,),
    ACTION_PARK: (KEY_EVENT, KEY_TEXT),
    ACTION_ASK: (KEY_QUESTION, KEY_TEXT),
    ACTION_HANG: (),
    ACTION_API_ERROR: (KEY_CATEGORY,),
}
#: Each action's optional fields (D3's table): ``tool``'s ``result`` only.
OPTIONAL_FIELDS = {ACTION_TOOL: (KEY_RESULT,)}
#: Each field's JSON type: ``input`` is an object, every other field is text (D3's table).
FIELD_TYPES = {
    KEY_TEXT: str,
    KEY_NAME: str,
    KEY_INPUT: dict,
    KEY_RESULT: str,
    KEY_EVENT: str,
    KEY_QUESTION: str,
    KEY_CATEGORY: str,
}
#: How a refusal names a field's JSON type.
TYPE_NAMES = {str: "string", dict: "object"}
#: The actions that end the session; the last step is one of them (D3).
ENDING_ACTIONS = frozenset({ACTION_FINISH, ACTION_PARK, ACTION_ASK, ACTION_HANG, ACTION_API_ERROR})
#: The actions that occur only as the last step (D3).
LAST_ONLY_ACTIONS = frozenset({ACTION_HANG, ACTION_API_ERROR})
#: The fields whose ``str.splitlines()`` has exactly one element, so they cannot add a field line (D3).
SINGLE_LINE_FIELDS = frozenset({KEY_EVENT, KEY_QUESTION})

# --- The run's state file (D3): the path ``InstalledClone.run_dir`` names, and the lines ``park`` and ``ask`` append --
AGENT_STATE_DIRECTORY = "agent-state"
ORCHESTRATOR_DIRECTORY = "issue-work-orchestrator"
RUNS_DIRECTORY = "runs"
#: A run's directory is named by its session id's first eight characters (``InstalledClone.run_dir``).
RUN_KEY_LENGTH = 8
RESUME_STATE_NAME = "resume_state.md"
#: A plain ``Name: value`` field line, the spelling the hooks read (``agent-state-convention.md`` §1b).
FIELD_SEPARATOR = ": "
FIELD_PHASE = "Phase"
FIELD_PARKED_ON = "PARKED_ON"
FIELD_AWAITING_USER = "AWAITING_USER"
PHASE_PARKED = "PARKED"
#: The event an ``ask`` parks on (AC-2.4).
PARKED_ON_ANSWER = "answer"

# --- The other endings (D3) ------------------------------------------------------------------------------------------
#: The API-error event's text is this prefix and the category (D3's ``api_error`` row).
API_ERROR_PREFIX = "API Error: "
#: ``hang`` blocks on an event no one sets, this many seconds at a time, so it never spins and a signal ends it.
HANG_STEP_SECONDS = 1.0

# --- A settings source's keys (D4); ``type`` is also every stream event's and content block's kind -----------------
KEY_HOOKS = "hooks"
KEY_MATCHER = "matcher"
KEY_TYPE = "type"
KEY_COMMAND = "command"
KEY_ARGS = "args"
KEY_TIMEOUT = "timeout"

# --- The settings sources (D4) ---------------------------------------------------------------------------------------
CLAUDE_DIRECTORY = ".claude"
SETTINGS_NAME = "settings.json"
#: A ``--settings`` value that starts with this, after white space, is inline JSON; any other is a file path.
INLINE_JSON_START = "{"
#: How a refusal names an inline ``--settings`` source.
INLINE_ORIGIN = "the inline --settings JSON"
#: The only handler type the fake runs (D4).
HANDLER_TYPE_COMMAND = "command"

# --- Running the hooks (D4) ------------------------------------------------------------------------------------------
EVENT_SESSION_START = "SessionStart"
EVENT_PRE_TOOL_USE = "PreToolUse"
EVENT_STOP = "Stop"
#: Runs in place of Stop when the turn ends on an API error; its exit is ignored (D4's table).
EVENT_STOP_FAILURE = "StopFailure"
#: The events whose hook events the stream carries with or without ``--include-hook-events`` (D6 item 1).
ALWAYS_ANNOUNCED_EVENTS = frozenset({EVENT_SESSION_START})
#: The matchers that match every tool, beside no matcher at all (D4 "Matching").
MATCH_EVERY_TOOL = frozenset({"", "*"})
#: A matcher made only of these characters is a list of exact tool names (D4 "Matching").
EXACT_NAMES_MATCHER = re.compile(pattern=r"[A-Za-z0-9_\- ,|]+")
#: The separators of a list of exact tool names (D4 "Matching").
NAME_SEPARATORS = re.compile(pattern=r"[|,]")
#: The shell form's flag before its command line: ``sh -c <command>`` (D4).
SHELL_COMMAND_FLAG = "-c"
#: The variable each hook's environment names the working directory in (D4); set for the child only.
PROJECT_DIR_VARIABLE = "CLAUDE_PROJECT_DIR"
#: A command hook's documented default timeout, in seconds (D4).
DEFAULT_HOOK_TIMEOUT_SECONDS = 600.0
#: How long the fake waits for a timed-out hook it killed to close its pipes, in seconds.
KILL_WAIT_SECONDS = 5.0
#: A hook's blocking exit (D4's table).
EXIT_BLOCK = 2
#: A hook's and the fake's success exit.
EXIT_SUCCESS = 0
#: The fake's exit after the max-turns and the API-error ends (D3 step 4).
EXIT_ERROR = 1

# --- SessionStart's ``source`` (D5) ----------------------------------------------------------------------------------
SOURCE_STARTUP = "startup"
SOURCE_RESUME = "resume"

# --- A hook payload's keys (D5) -------------------------------------------------------------------------------------
KEY_SESSION_ID = "session_id"
KEY_TRANSCRIPT_PATH = "transcript_path"
KEY_CWD = "cwd"
KEY_HOOK_EVENT_NAME = "hook_event_name"
KEY_SOURCE = "source"
KEY_TOOL_NAME = "tool_name"
KEY_TOOL_INPUT = "tool_input"
KEY_TOOL_USE_ID = "tool_use_id"
KEY_STOP_HOOK_ACTIVE = "stop_hook_active"
KEY_LAST_ASSISTANT_MESSAGE = "last_assistant_message"
KEY_BACKGROUND_TASKS = "background_tasks"
KEY_SESSION_CRONS = "session_crons"
#: StopFailure's payload key of the category (D5), also the API-error assistant event's (D6 item 3).
KEY_ERROR = "error"

# --- The stream's keys (D4, D6) and the transcript's (D5) -----------------------------------------------------------
KEY_SUBTYPE = "subtype"
KEY_UUID = "uuid"
KEY_HOOK_ID = "hook_id"
KEY_HOOK_NAME = "hook_name"
KEY_HOOK_EVENT = "hook_event"
KEY_STDOUT = "stdout"
KEY_STDERR = "stderr"
KEY_EXIT_CODE = "exit_code"
KEY_API_KEY_SOURCE = "apiKeySource"  # pragma: allowlist secret — the stream's field name, not a secret
KEY_CLAUDE_CODE_VERSION = "claude_code_version"
KEY_TOOLS = "tools"
KEY_MCP_SERVERS = "mcp_servers"
KEY_MODEL = "model"
KEY_PERMISSION_MODE = "permissionMode"
KEY_SLASH_COMMANDS = "slash_commands"
KEY_OUTPUT_STYLE = "output_style"
KEY_SKILLS = "skills"
KEY_PLUGINS = "plugins"
KEY_PARENT_TOOL_USE_ID = "parent_tool_use_id"
KEY_MESSAGE = "message"
KEY_ID = "id"
KEY_ROLE = "role"
KEY_CONTENT = "content"
KEY_STOP_REASON = "stop_reason"
KEY_USAGE = "usage"
KEY_INPUT_TOKENS = "input_tokens"
KEY_OUTPUT_TOKENS = "output_tokens"
KEY_CACHE_CREATION_INPUT_TOKENS = "cache_creation_input_tokens"
KEY_CACHE_READ_INPUT_TOKENS = "cache_read_input_tokens"
KEY_IS_ERROR = "is_error"
KEY_NUM_TURNS = "num_turns"
KEY_DURATION_MS = "duration_ms"
KEY_DURATION_API_MS = "duration_api_ms"
KEY_TOTAL_COST_USD = "total_cost_usd"
KEY_MODEL_USAGE = "modelUsage"
KEY_PERMISSION_DENIALS = "permission_denials"
KEY_ERRORS = "errors"

# --- The stream's values (D6) and the transcript's files (D2, D5) ---------------------------------------------------
TYPE_SYSTEM = "system"
TYPE_ASSISTANT = "assistant"
TYPE_USER = "user"
TYPE_RESULT = "result"
SUBTYPE_INIT = "init"
SUBTYPE_HOOK_STARTED = "hook_started"
SUBTYPE_HOOK_RESPONSE = "hook_response"
SUBTYPE_SUCCESS = "success"
SUBTYPE_ERROR_MAX_TURNS = "error_max_turns"
BLOCK_TEXT = "text"
BLOCK_TOOL_USE = "tool_use"
BLOCK_TOOL_RESULT = "tool_result"
#: An assistant event's ``message.type``.
MESSAGE_TYPE = "message"
ROLE_ASSISTANT = "assistant"
ROLE_USER = "user"
STOP_REASON_END_TURN = "end_turn"
STOP_REASON_TOOL_USE = "tool_use"
#: The fake's model and version (D6), never ``<synthetic>``, which ``hooklib`` ``_assistant_text_of`` skips (D5).
MODEL = "fake-claude"
CLAUDE_CODE_VERSION = "0.0.0-fake"
#: ``system/init``'s ``permissionMode``, ``output_style`` and ``apiKeySource`` (D6).
PERMISSION_MODE = "default"
OUTPUT_STYLE = "default"
NO_KEY_SOURCE = "none"
#: The prefixes of a fresh message id and a fresh ``tool_use`` block id.
MESSAGE_ID_PREFIX = "msg_"
TOOL_USE_ID_PREFIX = "toolu_"
#: An assistant message's and a result's ``usage``: these counters, all zero (D6).
USAGE_KEYS = (KEY_INPUT_TOKENS, KEY_OUTPUT_TOKENS, KEY_CACHE_CREATION_INPUT_TOKENS, KEY_CACHE_READ_INPUT_TOKENS)
#: ``json.dumps``' separators of a compact line (D6), its default ``ensure_ascii`` kept, so a line is ASCII.
COMPACT_SEPARATORS = (",", ":")
LINE_END = "\n"
MILLISECONDS_PER_SECOND = 1000
TRANSCRIPTS_DIRECTORY = "transcripts"
TRANSCRIPT_SUFFIX = ".jsonl"

# --- A refusal's ``details`` keys ------------------------------------------------------------------------------------
DETAIL_ARGUMENT = "argument"
DETAIL_PATH = "path"
DETAIL_STEP = "step"
DETAIL_SOURCE = "source"


class FakeClientError(Exception):
    """A refusal of the fake; ``main`` exits ``EXIT_USAGE`` on it, its message on standard error. ``details`` carries
    structured context, if any (as ``session_builder.ContractSuiteError``)."""

    def __init__(self, message: str, details: Optional[dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = details


class FakeArgumentError(FakeClientError):
    """The argument list holds an argument outside the leg's set, lacks a required option or holds a bad value (D1)."""


class FakeScriptError(FakeClientError):
    """The script is missing, unreadable or breaks D3's structure (D2, D3)."""


class FakeInputError(FakeClientError):
    """A settings source or the run's ``resume_state.md`` is missing or malformed (D3, D4)."""


class FakeArgumentParser(argparse.ArgumentParser):
    """D1's parser: its ``error`` raises ``FakeArgumentError`` with argparse's message and prints nothing. Overriding it
    is the one way: on Python 3.10, ``exit_on_error=False`` still exits on unrecognised and missing arguments (cpython
    gh-121018)."""

    def error(self, message: str) -> NoReturn:
        """Raises ``FakeArgumentError`` with ``message``; argparse calls it with the argument it refuses named."""
        raise FakeArgumentError(message=message)


@dataclass(frozen=True)
class Arguments:
    """The parsed argument list (D1): the prompt, the ``--settings`` value, the turn limit (``None``: unlimited), the
    session id, whether it was given as ``--resume`` (else ``--session-id``), and ``--include-hook-events``."""

    prompt: str
    settings: Optional[str]
    max_turns: Optional[int]
    session_id: str
    resume: bool
    include_hook_events: bool


@dataclass(frozen=True)
class Step:
    """One step of the script (D3): its ``action`` and that action's fields."""

    action: str
    fields: Mapping[str, Any]


@dataclass(frozen=True)
class Script:
    """The script (D3): its steps in order, and whether the Stop hooks run (D7, true when absent)."""

    steps: tuple[Step, ...]
    stop_hooks: bool


@dataclass(frozen=True)
class HookEntry:
    """One registered handler (D4): its event, its group's matcher, its command, its exec-form arguments (``None``:
    shell form) and its timeout in seconds (``None``: the documented default)."""

    event: str
    matcher: Optional[str]
    command: str
    args: Optional[tuple[str, ...]]
    timeout: Optional[float]


@dataclass(frozen=True)
class HookOutcome:
    """One entry's run (D4): the entry, its exit code (``None`` after a timeout or when no program resolves), its
    stdout and its stderr."""

    entry: HookEntry
    exit_code: Optional[int]
    stdout: str
    stderr: str


@dataclass(frozen=True)
class SettingsSource:
    """One settings source (D4): its origin, which a refusal names (a path or the inline ``--settings`` JSON), and its
    parsed JSON document."""

    origin: str
    document: Any


def _line(*, record: Mapping[str, Any]) -> str:
    """``record`` as one compact JSON line, ASCII through ``json.dumps``' default ``ensure_ascii`` (D6)."""
    return json.dumps(obj=dict(record), separators=COMPACT_SEPARATORS) + LINE_END


def _decoded(*, data: Optional[bytes]) -> str:
    """A hook's stdout or stderr as text: UTF-8, an undecodable byte replaced (``DECODE_ERRORS``); none is empty."""
    return "" if data is None else data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)


class EventStream:
    """The stream (D6): the program's output, one compact JSON object per line on standard output, flushed per line.
    Every event carries its ``type``, its ``subtype`` when it has one, a fresh ``uuid`` and the session's id."""

    def __init__(self, *, session_id: str) -> None:
        self.session_id = session_id

    def emit(self, *, event_type: str, fields: Mapping[str, Any], subtype: Optional[str] = None) -> dict[str, Any]:
        """Writes one event of ``event_type`` (and ``subtype``) holding ``fields`` and returns it."""
        event: dict[str, Any] = {KEY_TYPE: event_type}
        if subtype is not None:
            event[KEY_SUBTYPE] = subtype
        event[KEY_UUID] = str(uuid.uuid4())
        event[KEY_SESSION_ID] = self.session_id
        event.update(fields)
        sys.stdout.write(_line(record=event))
        sys.stdout.flush()
        return event


class Transcript:
    """The session's transcript (D2, D5): JSON Lines at ``transcripts/<session id>.jsonl`` beside the client, which
    every leg of the session appends to; each record is on disk before the hooks after it run."""

    def __init__(self, *, path: Path) -> None:
        self.path = path

    def append(self, *, record: Mapping[str, Any]) -> None:
        """Appends ``record`` as one compact JSON line, the file closed again before the call returns."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open(mode="a", encoding=TEXT_ENCODING, newline=LINE_END) as handle:
            handle.write(_line(record=record))


class RunState:
    """The run's ``resume_state.md`` (D3), which the project's SessionStart hooks seed for the session, in the run
    directory ``InstalledClone.run_dir`` names. ``park`` and ``ask`` append plain ``Name: value`` lines at its end, the
    last occurrence of a field being the one the hooks read (``agent-state-convention.md`` §1b)."""

    def __init__(self, *, path: Path) -> None:
        self.path = path

    def append(self, *, fields: Sequence[tuple[str, str]]) -> None:
        """Appends one ``Name: value`` line per field, in order, the first on a line of its own; a missing file, or one
        that cannot be read or written, is ``FakeInputError`` naming it (D3)."""
        if not self.path.is_file():
            raise self._error(problem="does not exist; the SessionStart hooks seed it for the session")
        lines = "".join(f"{name}{FIELD_SEPARATOR}{value}{LINE_END}" for name, value in fields)
        try:
            existing = self.path.read_bytes()
            opens_a_line = not existing or existing.endswith(LINE_END.encode(encoding=TEXT_ENCODING))
            with self.path.open(mode="a", encoding=TEXT_ENCODING, newline=LINE_END) as handle:
                handle.write(lines if opens_a_line else LINE_END + lines)
        except OSError as error:
            raise self._error(problem=f"cannot be appended to ({error})") from error

    def _error(self, *, problem: str) -> FakeInputError:
        """The refusal of the state file: its message names the file."""
        return FakeInputError(
            message=f"the run's state file {self.path} {problem}", details={DETAIL_PATH: str(self.path)}
        )


class HookRunner:
    """Runs hook entries one after another, in entry order, from the fake's working directory (D4). Before each
    SessionStart entry, and with ``--include-hook-events`` before each entry of another event, it writes a
    ``system/hook_started`` event, and a ``system/hook_response`` event after it."""

    def __init__(self, *, cwd: Path, stream: EventStream, include_hook_events: bool) -> None:
        self.cwd = cwd
        self.stream = stream
        self.include_hook_events = include_hook_events

    def run(self, *, entries: Sequence[HookEntry], payload: Mapping[str, Any]) -> list[HookOutcome]:
        """Each entry's ``HookOutcome``, the entries run one after another with ``payload`` as JSON on stdin."""
        data = json.dumps(obj=dict(payload)).encode(encoding=TEXT_ENCODING)
        return [self._announced(entry=entry, data=data) for entry in entries]

    def _announced(self, *, entry: HookEntry, data: bytes) -> HookOutcome:
        """``entry``'s run, between its two hook events where the stream carries them (D4, D6)."""
        announced = self.include_hook_events or entry.event in ALWAYS_ANNOUNCED_EVENTS
        hook_id = str(uuid.uuid4())
        names = {KEY_HOOK_ID: hook_id, KEY_HOOK_NAME: entry.event, KEY_HOOK_EVENT: entry.event}
        if announced:
            self.stream.emit(event_type=TYPE_SYSTEM, subtype=SUBTYPE_HOOK_STARTED, fields=names)
        outcome = self._outcome(entry=entry, data=data)
        if announced:
            response: dict[str, Any] = {**names, KEY_STDOUT: outcome.stdout, KEY_STDERR: outcome.stderr}
            if outcome.exit_code is not None:
                response[KEY_EXIT_CODE] = outcome.exit_code
            self.stream.emit(event_type=TYPE_SYSTEM, subtype=SUBTYPE_HOOK_RESPONSE, fields=response)
        return outcome

    @staticmethod
    def _argv(*, entry: HookEntry) -> Optional[list[str]]:
        """The exec form ``[<command on PATH>, *args]`` when ``args`` is present, else the shell form
        ``[<sh on PATH>, "-c", command]``; ``None`` when the program resolves to nothing (D4)."""
        if entry.args is not None:
            program = shutil.which(cmd=entry.command)
            return None if program is None else [program, *entry.args]
        shell = shutil.which(cmd=SHELL_PROGRAM)
        return None if shell is None else [shell, SHELL_COMMAND_FLAG, entry.command]

    def _environment(self) -> dict[str, str]:
        """A copy of the fake's environment naming the working directory in ``CLAUDE_PROJECT_DIR``, an inherited value
        included; it is given to the child only (D4)."""
        environment = dict(os.environ)
        environment[PROJECT_DIR_VARIABLE] = str(self.cwd)
        return environment

    def _outcome(self, *, entry: HookEntry, data: bytes) -> HookOutcome:
        """Runs ``entry`` with ``data`` on stdin within its timeout. A child still running then is killed and gives no
        exit code; so does a program that resolves to nothing or cannot start (D4)."""
        argv = self._argv(entry=entry)
        if argv is None:
            return HookOutcome(entry=entry, exit_code=None, stdout="", stderr="")
        try:
            process = subprocess.Popen(
                args=argv,
                cwd=self.cwd,
                env=self._environment(),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except OSError as error:
            logger.warning(msg=f"the {entry.event} hook {argv[0]!r} could not start: {error}")
            return HookOutcome(entry=entry, exit_code=None, stdout="", stderr="")
        timeout = DEFAULT_HOOK_TIMEOUT_SECONDS if entry.timeout is None else entry.timeout
        try:
            stdout, stderr = process.communicate(input=data, timeout=timeout)
        except subprocess.TimeoutExpired:
            return self._killed(entry=entry, process=process)
        return HookOutcome(
            entry=entry, exit_code=process.returncode, stdout=_decoded(data=stdout), stderr=_decoded(data=stderr)
        )

    @staticmethod
    def _killed(*, entry: HookEntry, process: subprocess.Popen[bytes]) -> HookOutcome:
        """Kills ``entry``'s timed-out ``process``: no exit code ("a timed-out hook renders no decision", D4), and what
        it wrote, waited for ``KILL_WAIT_SECONDS`` at most; a child of its own that keeps the pipes open leaves both
        empty."""
        process.kill()
        try:
            stdout, stderr = process.communicate(timeout=KILL_WAIT_SECONDS)
        except subprocess.TimeoutExpired:
            stdout, stderr = None, None
        return HookOutcome(entry=entry, exit_code=None, stdout=_decoded(data=stdout), stderr=_decoded(data=stderr))


def _blocking(*, outcomes: Sequence[HookOutcome]) -> list[HookOutcome]:
    """The outcomes that exited 2, the blocking exit of PreToolUse and Stop (D4's table)."""
    return [outcome for outcome in outcomes if outcome.exit_code == EXIT_BLOCK]


def _is_undecided_failure(*, outcome: HookOutcome) -> bool:
    """``outcome`` is another non-zero exit than 2, a timeout or a program that never ran (D4's table)."""
    return outcome.exit_code not in (EXIT_SUCCESS, EXIT_BLOCK)


@dataclass
class Session:
    """The session loop's counters (D3): assistant events written, consecutive Stop blocks since the last tool step,
    and ``stop_hook_active``."""

    turns: int = 0
    continuations: int = 0
    stop_hook_active: bool = False


# --- D1: the argument list -------------------------------------------------------------------------------------------


def _parser() -> FakeArgumentParser:
    """D1's parser of the list after ``-p <prompt>``: no help action, so ``-h`` and ``--help`` are refused like any
    other argument outside the set, and no abbreviations, so ``--verb`` is not ``--verbose``."""
    parser = FakeArgumentParser(prog=PROGRAM, add_help=False, allow_abbrev=False)
    # add_argument takes its option strings positionally (*name_or_flags).
    parser.add_argument(OUTPUT_FORMAT_FLAG, required=True, choices=OUTPUT_FORMATS)
    parser.add_argument(VERBOSE_FLAG, action=STORE_TRUE, required=True)
    parser.add_argument(SETTINGS_FLAG)
    parser.add_argument(MAX_TURNS_FLAG)
    session = parser.add_mutually_exclusive_group(required=True)
    session.add_argument(SESSION_ID_FLAG)
    session.add_argument(RESUME_FLAG)
    parser.add_argument(HOOK_EVENTS_FLAG, action=STORE_TRUE)
    return parser


def _turn_limit(*, value: Optional[str]) -> Optional[int]:
    """``--max-turns`` as a positive integer, ``None`` when it is absent (unlimited, D1); any other value is
    ``FakeArgumentError`` naming the option."""
    if value is None:
        return None
    try:
        limit = int(value)
    except ValueError as error:
        raise FakeArgumentError(
            message=f"{MAX_TURNS_FLAG}: {value!r} is not an integer", details={DETAIL_ARGUMENT: MAX_TURNS_FLAG}
        ) from error
    if limit < MIN_TURNS:
        raise FakeArgumentError(
            message=f"{MAX_TURNS_FLAG}: {value!r} is not a positive integer", details={DETAIL_ARGUMENT: MAX_TURNS_FLAG}
        )
    return limit


def _canonical_session_id(*, value: str, name: str) -> str:
    """``value`` when it equals its canonical form ``str(uuid.UUID(value))``, so it is a safe file name (D1); any other
    value is ``FakeArgumentError`` naming ``name``, the option or parameter that gave it."""
    try:
        canonical = str(uuid.UUID(hex=value))
    except ValueError as error:
        raise FakeArgumentError(message=f"{name}: {value!r} is not a UUID", details={DETAIL_ARGUMENT: name}) from error
    if value != canonical:
        raise FakeArgumentError(
            message=f"{name}: {value!r} is not a canonical session id; its canonical form is {canonical!r}",
            details={DETAIL_ARGUMENT: name},
        )
    return value


def parse_arguments(*, argv: Sequence[str]) -> Arguments:
    """The ``Arguments`` of ``argv`` (D1). The list opens with ``-p <prompt>``, as ``session_builder.arguments`` writes
    it, and the prompt is that token verbatim, whatever its first character; argparse parses the rest. Any other
    argument, a missing required option or a bad value is ``FakeArgumentError`` naming the argument."""
    tokens = list(argv)
    if len(tokens) < PRINT_TOKENS or tokens[0] != PRINT_FLAG:
        raise FakeArgumentError(
            message=f"the argument list opens with {PRINT_FLAG} <prompt> (session_builder.arguments' order); "
            f"it opens with {tokens[:PRINT_TOKENS]!r}",
            details={DETAIL_ARGUMENT: PRINT_FLAG},
        )
    namespace = _parser().parse_args(args=tokens[PRINT_TOKENS:])
    resumed = namespace.resume is not None
    session_id = namespace.resume if resumed else namespace.session_id
    return Arguments(
        prompt=tokens[1],
        settings=namespace.settings,
        max_turns=_turn_limit(value=namespace.max_turns),
        session_id=_canonical_session_id(value=session_id, name=RESUME_FLAG if resumed else SESSION_ID_FLAG),
        resume=resumed,
        include_hook_events=namespace.include_hook_events,
    )


# --- D2 and D3: the script --------------------------------------------------------------------------------------------


def _script_path(*, client: Path, session_id: str) -> Path:
    """D2: ``scripts/<session_id>.json`` beside the client."""
    return Path(client).resolve().parent / SCRIPTS_DIRECTORY / f"{session_id}{SCRIPT_SUFFIX}"


def _script_error(*, path: Path, problem: str, index: Optional[int] = None) -> FakeScriptError:
    """The refusal of the script at ``path``: its message names the path and, for a step, its zero-based index."""
    details: dict[str, Any] = {DETAIL_PATH: str(path)}
    where = f"the script {path}"
    if index is not None:
        details[DETAIL_STEP] = index
        where += f", step {index}"
    return FakeScriptError(message=f"{where}: {problem}", details=details)


def _read_script(*, path: Path) -> Any:
    """The JSON document at ``path``; a missing, unreadable or non-JSON file is ``FakeScriptError`` naming it (D2)."""
    if not path.is_file():
        raise _script_error(path=path, problem="does not exist; write_script writes it before the leg starts")
    try:
        text = path.read_text(encoding=TEXT_ENCODING)
    except (OSError, UnicodeDecodeError) as error:
        raise _script_error(path=path, problem=f"cannot be read ({error})") from error
    try:
        return json.loads(s=text)
    except ValueError as error:
        raise _script_error(path=path, problem=f"is not JSON ({error})") from error


def _script_members(*, document: Any, path: Path) -> tuple[list[Any], bool]:
    """The script's ``steps`` list and its ``stop_hooks`` flag (D3, D7): a JSON object holding a non-empty ``steps``
    list, an optional boolean ``stop_hooks`` and no other member."""
    if not isinstance(document, dict):
        raise _script_error(path=path, problem="is not a JSON object")
    unknown = sorted(set(document) - SCRIPT_KEYS)
    if unknown:
        raise _script_error(path=path, problem=f"holds members outside {sorted(SCRIPT_KEYS)}: {unknown}")
    steps = document.get(KEY_STEPS)
    if not isinstance(steps, list) or not steps:
        raise _script_error(path=path, problem=f"its `{KEY_STEPS}` member is not a non-empty list")
    stop_hooks = document.get(KEY_STOP_HOOKS, DEFAULT_STOP_HOOKS)
    if not isinstance(stop_hooks, bool):
        raise _script_error(path=path, problem=f"its `{KEY_STOP_HOOKS}` member is not a boolean")
    return steps, stop_hooks


def _encodable(*, text: str) -> bool:
    """``text`` encodes as ``TEXT_ENCODING``; a lone surrogate, which JSON's ``\\ud800`` escape carries, does not."""
    try:
        text.encode(encoding=TEXT_ENCODING)
    except UnicodeEncodeError:
        return False
    return True


def _check_field(*, key: str, value: Any, index: int, path: Path) -> None:
    """Step ``index``'s field ``key`` has its JSON type, and ``event`` and ``question``, which ``RunState`` writes to
    the state file, are exactly one line of text ``TEXT_ENCODING`` encodes (D3)."""
    expected = FIELD_TYPES[key]
    if not isinstance(value, expected):
        raise _script_error(path=path, index=index, problem=f"its `{key}` is not a JSON {TYPE_NAMES[expected]}")
    if key in SINGLE_LINE_FIELDS and len(value.splitlines()) != 1:
        raise _script_error(path=path, index=index, problem=f"its `{key}` is not exactly one line")
    if key in SINGLE_LINE_FIELDS and not _encodable(text=value):
        raise _script_error(path=path, index=index, problem=f"its `{key}` is not text {TEXT_ENCODING} can encode")


def _check_fields(*, action: str, fields: Mapping[str, Any], index: int, path: Path) -> None:
    """Step ``index`` holds every required field of ``action``, no field outside its required and optional ones, and
    each of its fields has its type (D3's table)."""
    required = REQUIRED_FIELDS[action]
    allowed = required + OPTIONAL_FIELDS.get(action, ())
    missing = [key for key in required if key not in fields]
    unknown = sorted(key for key in fields if key not in allowed)
    if missing or unknown:
        raise _script_error(
            path=path,
            index=index,
            problem=f"a `{action}` step takes the fields {list(allowed)}, {list(required)} required; "
            f"it lacks {missing} and holds {unknown} outside them",
        )
    for key, value in fields.items():
        _check_field(key=key, value=value, index=index, path=path)


def _check_place(*, action: str, last: bool, index: int, path: Path) -> None:
    """The last step is an ending, and ``hang`` and ``api_error`` occur only last (D3)."""
    if last and action not in ENDING_ACTIONS:
        raise _script_error(
            path=path, index=index, problem=f"the last step is `{action}`, not an ending of {sorted(ENDING_ACTIONS)}"
        )
    if not last and action in LAST_ONLY_ACTIONS:
        raise _script_error(path=path, index=index, problem=f"`{action}` occurs only as the last step")


def _step(*, raw: Any, index: int, last: bool, path: Path) -> Step:
    """Step ``index`` of the script, validated (D3): an object holding a known ``action`` and that action's fields."""
    if not isinstance(raw, dict):
        raise _script_error(path=path, index=index, problem="is not a JSON object")
    action = raw.get(KEY_ACTION)
    if not isinstance(action, str) or action not in REQUIRED_FIELDS:
        raise _script_error(
            path=path, index=index, problem=f"its action {action!r} is not one of D3's {sorted(REQUIRED_FIELDS)}"
        )
    fields = {key: value for key, value in raw.items() if key != KEY_ACTION}
    _check_fields(action=action, fields=fields, index=index, path=path)
    _check_place(action=action, last=last, index=index, path=path)
    return Step(action=action, fields=fields)


def load_script(*, path: Path) -> Script:
    """The validated script at ``path``, read once (D2, D3): a JSON object whose ``steps`` is a non-empty list of D3's
    steps, the last an ending and ``hang`` and ``api_error`` only last, and whose optional ``stop_hooks`` is a boolean.
    A missing or unreadable file, or a script outside that structure, is ``FakeScriptError`` naming the path and, for
    a step, its zero-based index."""
    document = _read_script(path=path)
    raw_steps, stop_hooks = _script_members(document=document, path=path)
    last = len(raw_steps) - 1
    steps = tuple(
        _step(raw=raw, index=index, last=index == last, path=path) for index, raw in enumerate(iterable=raw_steps)
    )
    return Script(steps=steps, stop_hooks=stop_hooks)


# --- D4: the registered hooks -----------------------------------------------------------------------------------------


def _input_error(*, origin: str, problem: str) -> FakeInputError:
    """The refusal of the settings source ``origin``: its message names the source."""
    return FakeInputError(message=f"the settings source {origin}: {problem}", details={DETAIL_SOURCE: origin})


def _parsed_source(*, text: str, origin: str) -> SettingsSource:
    """The source ``origin`` holding the JSON ``text``; text that is no JSON is ``FakeInputError`` naming it."""
    try:
        document = json.loads(s=text)
    except ValueError as error:
        raise _input_error(origin=origin, problem=f"is not JSON ({error})") from error
    return SettingsSource(origin=origin, document=document)


def _file_source(*, path: Path) -> SettingsSource:
    """The source in the file ``path``; a missing or unreadable file is ``FakeInputError`` naming it."""
    try:
        text = path.read_text(encoding=TEXT_ENCODING)
    except (OSError, UnicodeDecodeError) as error:
        raise _input_error(origin=str(path), problem=f"cannot be read ({error})") from error
    return _parsed_source(text=text, origin=str(path))


def settings_sources(*, cwd: Path, settings: Optional[str]) -> list[SettingsSource]:
    """D4's sources in order: ``<cwd>/.claude/settings.json`` when it exists, then the ``--settings`` value, inline
    JSON when it starts with ``{`` after white space and a file path otherwise."""
    sources = []
    project = cwd / CLAUDE_DIRECTORY / SETTINGS_NAME
    if project.exists():
        sources.append(_file_source(path=project))
    if settings is None:
        return sources
    if settings.lstrip().startswith(INLINE_JSON_START):
        sources.append(_parsed_source(text=settings, origin=INLINE_ORIGIN))
    else:
        sources.append(_file_source(path=Path(settings)))
    return sources


def _is_regex_matcher(*, matcher: Optional[str]) -> bool:
    """``matcher`` is neither absent, nor one of ``MATCH_EVERY_TOOL``, nor a list of exact names (D4 "Matching")."""
    if matcher is None or matcher in MATCH_EVERY_TOOL:
        return False
    return EXACT_NAMES_MATCHER.fullmatch(string=matcher) is None


def matches(*, matcher: Optional[str], tool_name: str) -> bool:
    """Whether a PreToolUse ``matcher`` matches ``tool_name`` (D4 "Matching", the hooks reference's table): ``*``, an
    empty string or no matcher match every tool; a matcher of letters, digits, ``_``, ``-``, spaces, ``,`` and ``|``
    only is a list of exact names split on ``|`` or ``,``, each stripped of white space; any other matcher is an
    unanchored regular expression, ``re.search`` standing in for JavaScript's."""
    if matcher is None or matcher in MATCH_EVERY_TOOL:
        return True
    if not _is_regex_matcher(matcher=matcher):
        return tool_name in [name.strip() for name in NAME_SEPARATORS.split(string=matcher)]
    return re.search(pattern=matcher, string=tool_name) is not None


def _command_of(*, handler: Mapping[str, Any], origin: str, where: str) -> str:
    """The handler's ``command``: its ``type`` is ``command``, the only type the fake runs, and its ``command`` is
    non-empty text."""
    handler_type = handler.get(KEY_TYPE)
    if handler_type != HANDLER_TYPE_COMMAND:
        raise _input_error(
            origin=origin,
            problem=f"{where}: its `{KEY_TYPE}` is {handler_type!r}; the fake runs `{HANDLER_TYPE_COMMAND}` only",
        )
    command = handler.get(KEY_COMMAND)
    if not isinstance(command, str) or not command:
        raise _input_error(origin=origin, problem=f"{where}: its `{KEY_COMMAND}` is not a non-empty string")
    return command


def _args_of(*, handler: Mapping[str, Any], origin: str, where: str) -> Optional[tuple[str, ...]]:
    """The handler's ``args`` as a tuple, ``None`` when it has none (the shell form); anything but a list of strings is
    ``FakeInputError``."""
    args = handler.get(KEY_ARGS)
    if args is None:
        return None
    if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
        raise _input_error(origin=origin, problem=f"{where}: its `{KEY_ARGS}` is not a list of strings")
    return tuple(args)


def _timeout_of(*, handler: Mapping[str, Any], origin: str, where: str) -> Optional[float]:
    """The handler's ``timeout`` in seconds, ``None`` when it has none; anything but a positive number is
    ``FakeInputError``."""
    timeout = handler.get(KEY_TIMEOUT)
    if timeout is None:
        return None
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise _input_error(origin=origin, problem=f"{where}: its `{KEY_TIMEOUT}` is not a positive number")
    return float(timeout)


def _check_matcher(*, event: str, matcher: Optional[str], origin: str, where: str) -> None:
    """A PreToolUse regular-expression ``matcher`` compiles, so matching never fails once hooks have run; the fake
    evaluates no other event's matcher (D4 "Matching")."""
    if event != EVENT_PRE_TOOL_USE or matcher is None or not _is_regex_matcher(matcher=matcher):
        return
    try:
        re.compile(pattern=matcher)
    except re.error as error:
        raise _input_error(
            origin=origin, problem=f"{where}: its matcher {matcher!r} is no regular expression"
        ) from error


def _entry(*, event: str, matcher: Optional[str], handler: Any, origin: str, where: str) -> HookEntry:
    """The ``HookEntry`` of one handler of ``event``'s group with ``matcher``."""
    if not isinstance(handler, dict):
        raise _input_error(origin=origin, problem=f"{where} is not a JSON object")
    return HookEntry(
        event=event,
        matcher=matcher,
        command=_command_of(handler=handler, origin=origin, where=where),
        args=_args_of(handler=handler, origin=origin, where=where),
        timeout=_timeout_of(handler=handler, origin=origin, where=where),
    )


def _group_entries(*, event: str, group: Any, origin: str, where: str) -> list[HookEntry]:
    """The entries of one group of ``event``: an object holding an optional text ``matcher`` and a ``hooks`` list of
    handlers."""
    if not isinstance(group, dict):
        raise _input_error(origin=origin, problem=f"{where} is not a JSON object")
    matcher = group.get(KEY_MATCHER)
    if matcher is not None and not isinstance(matcher, str):
        raise _input_error(origin=origin, problem=f"{where}: its `{KEY_MATCHER}` is not a string")
    _check_matcher(event=event, matcher=matcher, origin=origin, where=where)
    handlers = group.get(KEY_HOOKS)
    if not isinstance(handlers, list):
        raise _input_error(origin=origin, problem=f"{where}: its `{KEY_HOOKS}` is not a list")
    return [
        _entry(event=event, matcher=matcher, handler=handler, origin=origin, where=f"{where}.{KEY_HOOKS}[{position}]")
        for position, handler in enumerate(iterable=handlers)
    ]


def _source_entries(*, source: SettingsSource) -> list[HookEntry]:
    """The entries of one source, in order: its ``hooks`` member, absent or an object whose every event holds a list of
    groups."""
    if not isinstance(source.document, dict):
        raise _input_error(origin=source.origin, problem="is not a JSON object")
    events = source.document.get(KEY_HOOKS, {})
    if not isinstance(events, dict):
        raise _input_error(origin=source.origin, problem=f"its `{KEY_HOOKS}` member is not a JSON object")
    entries: list[HookEntry] = []
    for event, groups in events.items():
        if not isinstance(groups, list):
            raise _input_error(origin=source.origin, problem=f"`{KEY_HOOKS}.{event}` is not a list of groups")
        for index, group in enumerate(iterable=groups):
            where = f"{KEY_HOOKS}.{event}[{index}]"
            entries += _group_entries(event=event, group=group, origin=source.origin, where=where)
    return entries


def hook_entries(*, sources: Sequence[SettingsSource]) -> list[HookEntry]:
    """The entries of ``sources`` in order, added across sources, an entry equal to an earlier one of its event (an
    equal matcher and handler) dropped: "If you define the same handler in more than one settings file, it runs once"
    (D4 "Merge"). A source that is not a JSON object, whose ``hooks`` member is malformed or that holds a handler whose
    ``type`` is not ``command`` is ``FakeInputError`` naming it."""
    entries: list[HookEntry] = []
    for source in sources:
        for entry in _source_entries(source=source):
            if entry not in entries:
                entries.append(entry)
    return entries


# --- D2: the client directory ----------------------------------------------------------------------------------------


def install(*, directory: Path) -> Path:
    """Creates ``directory``, copies this file into it and returns the copy's path, the client (D2)."""
    source = Path(__file__).resolve()
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    client = target / source.name
    shutil.copyfile(src=source, dst=client)
    return client


def write_script(*, client: Path, session_id: str, script: Mapping[str, Any]) -> Path:
    """Writes ``script`` as ``scripts/<session_id>.json`` beside ``client`` and returns its path (D2). A
    ``session_id`` that is not a canonical UUID is ``FakeArgumentError`` (D1), so the path stays in the client
    directory."""
    _canonical_session_id(value=session_id, name=SESSION_ID_PARAMETER)
    path = _script_path(client=Path(client), session_id=session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=json.dumps(obj=dict(script), indent=SCRIPT_INDENT), encoding=TEXT_ENCODING)
    return path


def _transcript_path(*, client: Path, session_id: str) -> Path:
    """D2: ``transcripts/<session_id>.jsonl`` beside the client, an absolute path."""
    return Path(client).resolve().parent / TRANSCRIPTS_DIRECTORY / f"{session_id}{TRANSCRIPT_SUFFIX}"


def _state_path(*, cwd: Path, session_id: str) -> Path:
    """D3: ``<cwd>/.claude/agent-state/issue-work-orchestrator/runs/<session_id[:8]>/resume_state.md``, the run's state
    file in the directory ``InstalledClone.run_dir`` names."""
    runs = cwd / CLAUDE_DIRECTORY / AGENT_STATE_DIRECTORY / ORCHESTRATOR_DIRECTORY / RUNS_DIRECTORY
    return runs / session_id[:RUN_KEY_LENGTH] / RESUME_STATE_NAME


def _parked_fields(*, event: str) -> list[tuple[str, str]]:
    """The fields of a park on ``event``: ``Phase: PARKED``, then ``PARKED_ON: <event>`` (D3's ``park`` row)."""
    return [(FIELD_PHASE, PHASE_PARKED), (FIELD_PARKED_ON, event)]


# --- D3, D5 and D6: the session loop ----------------------------------------------------------------------------------


def _zero_usage() -> dict[str, int]:
    """An assistant message's and a result's ``usage``: every counter zero (D6)."""
    return {key: 0 for key in USAGE_KEYS}


def _prompt_record(*, prompt: str) -> dict[str, Any]:
    """The transcript's record of the ``-p`` prompt, a string content ``hooklib`` reads as a turn's start (D5)."""
    return {KEY_TYPE: TYPE_USER, KEY_MESSAGE: {KEY_ROLE: ROLE_USER, KEY_CONTENT: prompt}}


class SessionLeg:
    """One leg of a fake session (D3 to D7): SessionStart's hooks, ``system/init`` and the prompt's transcript record,
    then each step in order, each turn ending through the Stop hooks unless the script turns them off; the session ends
    with the success, the max-turns or the API-error end, whose exit code ``run`` gives, or hangs until a signal ends
    the process."""

    def __init__(
        self, *, arguments: Arguments, script: Script, entries: Sequence[HookEntry], cwd: Path, client: Path
    ) -> None:
        self.arguments = arguments
        self.script = script
        self.entries = list(entries)
        self.cwd = cwd
        self.stream = EventStream(session_id=arguments.session_id)
        self.transcript = Transcript(path=_transcript_path(client=client, session_id=arguments.session_id))
        self.state = RunState(path=_state_path(cwd=cwd, session_id=arguments.session_id))
        self.runner = HookRunner(cwd=cwd, stream=self.stream, include_hook_events=arguments.include_hook_events)
        self.session = Session()
        self.started = time.monotonic()
        #: The text of the step that last ended the turn, which a re-end repeats (D3 step 3).
        self.ending_text = ""
        self.last_stop_reason: Optional[str] = None
        self.handlers: dict[str, Callable[..., Optional[int]]] = {
            ACTION_SAY: self._say,
            ACTION_TOOL: self._tool,
            ACTION_FINISH: self._finish,
            ACTION_PARK: self._park,
            ACTION_ASK: self._ask,
            ACTION_HANG: self._hang,
            ACTION_API_ERROR: self._api_error,
        }

    def run(self) -> int:
        """The leg, start to end; its exit code (D3 step 4)."""
        self._start()
        for step in self.script.steps:
            exit_code = self.handlers[step.action](fields=step.fields)
            if exit_code is not None:
                return exit_code
        while True:
            exit_code = self._end_again()
            if exit_code is not None:
                return exit_code

    # --- D3 step 1, D5 and D6 items 1 and 2: the start ---------------------------------------------------------------

    def _start(self) -> None:
        """SessionStart's hooks, whatever they exit (AC-1.5), then ``system/init`` and the prompt's record."""
        source = SOURCE_RESUME if self.arguments.resume else SOURCE_STARTUP
        payload = self._payload(event=EVENT_SESSION_START, fields={KEY_SOURCE: source})
        for outcome in self.runner.run(entries=self._entries_of(event=EVENT_SESSION_START), payload=payload):
            if _is_undecided_failure(outcome=outcome):
                ended = "gave no exit code" if outcome.exit_code is None else f"exited {outcome.exit_code}"
                logger.warning(msg=f"a {EVENT_SESSION_START} hook {ended}; the session goes on")
        init = {
            KEY_API_KEY_SOURCE: NO_KEY_SOURCE,
            KEY_CLAUDE_CODE_VERSION: CLAUDE_CODE_VERSION,
            KEY_CWD: str(self.cwd),
            KEY_TOOLS: [],
            KEY_MCP_SERVERS: [],
            KEY_MODEL: MODEL,
            KEY_PERMISSION_MODE: PERMISSION_MODE,
            KEY_SLASH_COMMANDS: [],
            KEY_OUTPUT_STYLE: OUTPUT_STYLE,
            KEY_SKILLS: [],
            KEY_PLUGINS: [],
        }
        self.stream.emit(event_type=TYPE_SYSTEM, subtype=SUBTYPE_INIT, fields=init)
        self.transcript.append(record=_prompt_record(prompt=self.arguments.prompt))

    # --- D3 step 2: the steps -----------------------------------------------------------------------------------------

    def _say(self, *, fields: Mapping[str, Any]) -> Optional[int]:
        """``say``: one assistant text event."""
        if self._at_turn_limit():
            return self._end_max_turns()
        self._assistant_text(text=fields[KEY_TEXT])
        return None

    def _tool(self, *, fields: Mapping[str, Any]) -> Optional[int]:
        """``tool``: an assistant ``tool_use`` event, the PreToolUse entries whose matcher matches the tool, then a
        ``user`` ``tool_result`` event: the blocking entries' stderr with ``is_error`` true when one exited 2, else
        the step's ``result`` (empty when absent). The input is never executed (AC-1.6). It resets
        ``continuations``."""
        self.session.continuations = 0
        if self._at_turn_limit():
            return self._end_max_turns()
        name = fields[KEY_NAME]
        tool_input = fields[KEY_INPUT]
        tool_use_id = f"{TOOL_USE_ID_PREFIX}{uuid.uuid4().hex}"
        block = {KEY_TYPE: BLOCK_TOOL_USE, KEY_ID: tool_use_id, KEY_NAME: name, KEY_INPUT: tool_input}
        self._assistant(block=block, stop_reason=STOP_REASON_TOOL_USE)
        entries = [
            entry
            for entry in self._entries_of(event=EVENT_PRE_TOOL_USE)
            if matches(matcher=entry.matcher, tool_name=name)
        ]
        payload = self._payload(
            event=EVENT_PRE_TOOL_USE,
            fields={KEY_TOOL_NAME: name, KEY_TOOL_INPUT: tool_input, KEY_TOOL_USE_ID: tool_use_id},
        )
        blocked = _blocking(outcomes=self.runner.run(entries=entries, payload=payload))
        reason = LINE_END.join(outcome.stderr for outcome in blocked)
        content = reason if blocked else fields.get(KEY_RESULT, "")
        self._tool_result(tool_use_id=tool_use_id, content=content, is_error=bool(blocked))
        return None

    def _finish(self, *, fields: Mapping[str, Any]) -> Optional[int]:
        """``finish``: one assistant text event, then the turn ends (D3 step 3)."""
        self.ending_text = fields[KEY_TEXT]
        return self._end_again()

    def _park(self, *, fields: Mapping[str, Any]) -> Optional[int]:
        """``park``: ``Phase: PARKED`` and ``PARKED_ON: <event>`` appended once to the run's state file, then
        ``finish`` (AC-2.3); a re-end appends nothing."""
        self.state.append(fields=_parked_fields(event=fields[KEY_EVENT]))
        return self._finish(fields=fields)

    def _ask(self, *, fields: Mapping[str, Any]) -> Optional[int]:
        """``ask``: ``AWAITING_USER: <question>``, ``Phase: PARKED`` and ``PARKED_ON: answer`` appended once to the
        run's state file, then ``finish`` (AC-2.4)."""
        question = (FIELD_AWAITING_USER, fields[KEY_QUESTION])
        self.state.append(fields=[question, *_parked_fields(event=PARKED_ON_ANSWER)])
        return self._finish(fields=fields)

    def _hang(self, *, fields: Mapping[str, Any]) -> NoReturn:
        """``hang``, which has no field: standard output flushed, then the fake blocks on an event no one sets,
        ``HANG_STEP_SECONDS`` at a time, until a signal ends the process. It writes no ``result`` and runs no Stop
        entry (AC-2.5)."""
        sys.stdout.flush()
        never_set = threading.Event()
        while True:
            never_set.wait(timeout=HANG_STEP_SECONDS)

    def _api_error(self, *, fields: Mapping[str, Any]) -> int:
        """``api_error``: one assistant text event ``API Error: <category>`` whose ``error`` is the category, the
        StopFailure entries in place of Stop's, whatever they exit (D4's table), then the API-error end (AC-2.6)."""
        if self._at_turn_limit():
            return self._end_max_turns()
        category = fields[KEY_CATEGORY]
        self.ending_text = f"{API_ERROR_PREFIX}{category}"
        self._assistant_text(text=self.ending_text, error=category)
        payload = self._payload(
            event=EVENT_STOP_FAILURE, fields={KEY_ERROR: category, KEY_LAST_ASSISTANT_MESSAGE: self.ending_text}
        )
        self.runner.run(entries=self._entries_of(event=EVENT_STOP_FAILURE), payload=payload)
        return self._end_api_error()

    # --- D3 step 3: ending the turn -----------------------------------------------------------------------------------

    def _end_again(self) -> Optional[int]:
        """An assistant text event of the ending text, then the Stop hooks; also the re-end once no step is left."""
        if self._at_turn_limit():
            return self._end_max_turns()
        self._assistant_text(text=self.ending_text)
        return self._end_turn()

    def _end_turn(self) -> Optional[int]:
        """The Stop hooks with ``stop_hook_active`` and the ending text: the success end when no entry exits 2, or when
        Stop hooks have already continued the turn ``CONTINUATION_CAP`` times in a row; otherwise the session goes on,
        ``continuations`` one more and ``stop_hook_active`` true (AC-1.7). With the script's ``stop_hooks`` false no
        Stop entry runs, and the turn ends as if every one allowed it (D7, AC-2.7)."""
        if not self.script.stop_hooks:
            return self._end_success()
        payload = self._payload(
            event=EVENT_STOP,
            fields={
                KEY_STOP_HOOK_ACTIVE: self.session.stop_hook_active,
                KEY_LAST_ASSISTANT_MESSAGE: self.ending_text,
                KEY_BACKGROUND_TASKS: [],
                KEY_SESSION_CRONS: [],
            },
        )
        outcomes = self.runner.run(entries=self._entries_of(event=EVENT_STOP), payload=payload)
        if not _blocking(outcomes=outcomes) or self.session.continuations >= CONTINUATION_CAP:
            return self._end_success()
        self.session.continuations += 1
        self.session.stop_hook_active = True
        return None

    # --- D3 step 4: the ends ---------------------------------------------------------------------------------------

    def _end_success(self) -> int:
        """``result`` of subtype ``success``, ``is_error`` false, the last text as ``result``; exit 0 (AC-2.2)."""
        self._result(subtype=SUBTYPE_SUCCESS, is_error=False, ending={KEY_RESULT: self.ending_text})
        return EXIT_SUCCESS

    def _end_max_turns(self) -> int:
        """``result`` of subtype ``error_max_turns``, ``is_error`` true, ``errors`` naming the limit; exit 1
        (AC-1.7)."""
        limit = self.arguments.max_turns
        errors = [f"the session reached its {MAX_TURNS_FLAG} limit of {limit} assistant turns"]
        self._result(subtype=SUBTYPE_ERROR_MAX_TURNS, is_error=True, ending={KEY_ERRORS: errors})
        return EXIT_ERROR

    def _end_api_error(self) -> int:
        """``result`` of subtype ``success`` with ``is_error`` true (research "API errors") and the error text as
        ``result``; exit 1 (AC-2.6)."""
        self._result(subtype=SUBTYPE_SUCCESS, is_error=True, ending={KEY_RESULT: self.ending_text})
        return EXIT_ERROR

    def _result(self, *, subtype: str, is_error: bool, ending: Mapping[str, Any]) -> None:
        """The one ``result`` event, last (D6 item 4), holding ``ending``: its ``result`` or its ``errors``."""
        fields: dict[str, Any] = {
            KEY_IS_ERROR: is_error,
            KEY_NUM_TURNS: self.session.turns,
            KEY_DURATION_MS: int((time.monotonic() - self.started) * MILLISECONDS_PER_SECOND),
            KEY_DURATION_API_MS: 0,
            KEY_STOP_REASON: self.last_stop_reason,
            KEY_TOTAL_COST_USD: 0,
            KEY_USAGE: _zero_usage(),
            KEY_MODEL_USAGE: {},
            KEY_PERMISSION_DENIALS: [],
        }
        fields.update(ending)
        self.stream.emit(event_type=TYPE_RESULT, subtype=subtype, fields=fields)

    # --- The events, the payloads and the counters --------------------------------------------------------------------

    def _at_turn_limit(self) -> bool:
        """``--max-turns`` is given and ``turns`` has reached it, so no further assistant event may be written."""
        return self.arguments.max_turns is not None and self.session.turns >= self.arguments.max_turns

    def _assistant(self, *, block: Mapping[str, Any], stop_reason: str, error: Optional[str] = None) -> None:
        """One assistant event, a turn, holding ``block`` and, on the API-error event, ``error`` (D6 item 3), appended
        to the transcript before the hooks after it run (D5)."""
        message = {
            KEY_ID: f"{MESSAGE_ID_PREFIX}{uuid.uuid4().hex}",
            KEY_TYPE: MESSAGE_TYPE,
            KEY_ROLE: ROLE_ASSISTANT,
            KEY_MODEL: MODEL,
            KEY_CONTENT: [dict(block)],
            KEY_STOP_REASON: stop_reason,
            KEY_USAGE: _zero_usage(),
        }
        fields: dict[str, Any] = {KEY_PARENT_TOOL_USE_ID: None, KEY_MESSAGE: message}
        if error is not None:
            fields[KEY_ERROR] = error
        event = self.stream.emit(event_type=TYPE_ASSISTANT, fields=fields)
        self.transcript.append(record=event)
        self.session.turns += 1
        self.last_stop_reason = stop_reason

    def _assistant_text(self, *, text: str, error: Optional[str] = None) -> None:
        self._assistant(block={KEY_TYPE: BLOCK_TEXT, KEY_TEXT: text}, stop_reason=STOP_REASON_END_TURN, error=error)

    def _tool_result(self, *, tool_use_id: str, content: str, is_error: bool) -> None:
        """One ``user`` event holding the ``tool_result`` block answering ``tool_use_id`` (D6 item 3), appended to the
        transcript (D5)."""
        block = {
            KEY_TYPE: BLOCK_TOOL_RESULT,
            KEY_TOOL_USE_ID: tool_use_id,
            KEY_CONTENT: content,
            KEY_IS_ERROR: is_error,
        }
        message = {KEY_ROLE: ROLE_USER, KEY_CONTENT: [block]}
        event = self.stream.emit(event_type=TYPE_USER, fields={KEY_MESSAGE: message})
        self.transcript.append(record=event)

    def _payload(self, *, event: str, fields: Mapping[str, Any]) -> dict[str, Any]:
        """``event``'s payload: D5's common fields, then ``fields``."""
        payload: dict[str, Any] = {
            KEY_SESSION_ID: self.arguments.session_id,
            KEY_TRANSCRIPT_PATH: str(self.transcript.path),
            KEY_CWD: str(self.cwd),
            KEY_HOOK_EVENT_NAME: event,
        }
        payload.update(fields)
        return payload

    def _entries_of(self, *, event: str) -> list[HookEntry]:
        return [entry for entry in self.entries if entry.event == event]


def main(*, argv: Sequence[str]) -> int:
    """Runs one leg of a fake session (D1 to D7). It parses ``argv`` (D1), reads the script once (D2, D3) and the
    settings sources (D4), all before any hook runs, then runs the leg in the working directory and returns its exit
    code (D3 step 4). A ``FakeClientError`` exits ``EXIT_USAGE``, its message on standard error: one of the argument
    list, the script or a settings source before any hook runs, and the run's state file's at a ``park`` or an ``ask``
    step (D3)."""
    client = Path(__file__).resolve()
    try:
        arguments = parse_arguments(argv=argv)
        script = load_script(path=_script_path(client=client, session_id=arguments.session_id))
        cwd = Path.cwd().resolve()
        entries = hook_entries(sources=settings_sources(cwd=cwd, settings=arguments.settings))
        return SessionLeg(arguments=arguments, script=script, entries=entries, cwd=cwd, client=client).run()
    except FakeClientError as error:
        logger.error(msg=str(error))
        return EXIT_USAGE


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format=LOG_FORMAT, stream=sys.stderr)
    sys.exit(main(argv=sys.argv[1:]))
