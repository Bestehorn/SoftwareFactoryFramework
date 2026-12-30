"""The fake client: a standard-library stand-in for ``claude`` (issue #103, design.md D1 to D7).

The fake takes a keeper leg's argument list (``test/client_contract/session_builder.py`` ``arguments``), runs the hooks
the project's ``.claude/settings.json`` and the ``--settings`` source register, writes stream-json and a transcript,
and follows the scenario's script, read from ``scripts/<session id>.json`` beside the fake's installed copy. It runs as
a script (``main(argv=sys.argv[1:])``) and is importable for ``install``, ``write_script`` and its constants, which
scenarios use when they write a script.

Built so far: the argument list (D1), the client directory and the script hand-over (D2), and the script's validation
(D3). Each refusal is a ``FakeClientError``, on which ``main`` exits ``EXIT_USAGE`` with the message on standard error,
before any hook runs. The session loop, the hooks, the stream and the transcript (D3 to D7) are still placeholders:
after its checks ``main`` writes nothing and returns 0. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, NoReturn, Optional, Sequence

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

# --- A settings source's keys (D4) ----------------------------------------------------------------------------------
KEY_HOOKS = "hooks"
KEY_MATCHER = "matcher"
KEY_TYPE = "type"
KEY_COMMAND = "command"
KEY_ARGS = "args"
KEY_TIMEOUT = "timeout"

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

# --- A refusal's ``details`` keys ------------------------------------------------------------------------------------
DETAIL_ARGUMENT = "argument"
DETAIL_PATH = "path"
DETAIL_STEP = "step"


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


class HookRunner:
    """Runs hook entries one after another, in entry order, from the fake's working directory (D4)."""

    def __init__(self, *, cwd: Path) -> None:
        self.cwd = cwd

    def run(self, *, entries: Sequence[HookEntry], payload: Mapping[str, Any]) -> list[HookOutcome]:
        """Each entry's ``HookOutcome``. Placeholder: runs nothing."""
        return []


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


def _check_field(*, key: str, value: Any, index: int, path: Path) -> None:
    """Step ``index``'s field ``key`` has its JSON type, and ``event`` and ``question`` are exactly one line (D3)."""
    expected = FIELD_TYPES[key]
    if not isinstance(value, expected):
        raise _script_error(path=path, index=index, problem=f"its `{key}` is not a JSON {TYPE_NAMES[expected]}")
    if key in SINGLE_LINE_FIELDS and len(value.splitlines()) != 1:
        raise _script_error(path=path, index=index, problem=f"its `{key}` is not exactly one line")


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
    steps = tuple(_step(raw=raw, index=index, last=index == last, path=path) for index, raw in enumerate(raw_steps))
    return Script(steps=steps, stop_hooks=stop_hooks)


# --- D4: the registered hooks -----------------------------------------------------------------------------------------


def hook_entries(*, sources: Sequence[Mapping[str, Any]]) -> list[HookEntry]:
    """The entries of ``sources``, in order, a repeated handler of an event dropped (D4). Placeholder: none."""
    return []


def matches(*, matcher: Optional[str], tool_name: str) -> bool:
    """Whether a PreToolUse ``matcher`` matches ``tool_name`` (D4). Placeholder: never."""
    return False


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


def main(*, argv: Sequence[str]) -> int:
    """Runs one leg of a fake session (D1 to D7). It parses ``argv`` (D1) and reads the script once (D2, D3); a
    ``FakeClientError`` exits ``EXIT_USAGE``, its message on standard error, before any hook runs. The session itself
    (D3 to D6) is a placeholder: after the checks the fake writes nothing and returns 0."""
    try:
        arguments = parse_arguments(argv=argv)
        load_script(path=_script_path(client=Path(__file__), session_id=arguments.session_id))
    except FakeClientError as error:
        logger.error(msg=str(error))
        return EXIT_USAGE
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format=LOG_FORMAT, stream=sys.stderr)
    sys.exit(main(argv=sys.argv[1:]))
