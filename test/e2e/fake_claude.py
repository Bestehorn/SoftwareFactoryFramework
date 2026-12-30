"""The fake client: a standard-library stand-in for ``claude`` (issue #103, design.md D1 to D7).

The fake takes a keeper leg's argument list (``test/client_contract/session_builder.py`` ``arguments``), runs the hooks
the project's ``.claude/settings.json`` and the ``--settings`` source register, writes stream-json and a transcript,
and follows the scenario's script, read from ``scripts/<session id>.json`` beside the fake's installed copy. It runs as
a script (``main(argv=sys.argv[1:])``) and is importable for ``install``, ``write_script`` and its constants, which
scenarios use when they write a script.

Wave 0 stub: every name of design.md § Components exists with its design value or a placeholder body; ``main`` writes
nothing and returns 0. Standard library only.
"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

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


def parse_arguments(*, argv: Sequence[str]) -> Arguments:
    """The ``Arguments`` of ``argv`` (D1). Placeholder: parses nothing."""
    return Arguments(prompt="", settings=None, max_turns=None, session_id="", resume=False, include_hook_events=False)


def load_script(*, path: Path) -> Script:
    """The validated script at ``path`` (D2, D3). Placeholder: reads nothing."""
    return Script(steps=(), stop_hooks=True)


def hook_entries(*, sources: Sequence[Mapping[str, Any]]) -> list[HookEntry]:
    """The entries of ``sources``, in order, a repeated handler of an event dropped (D4). Placeholder: none."""
    return []


def matches(*, matcher: Optional[str], tool_name: str) -> bool:
    """Whether a PreToolUse ``matcher`` matches ``tool_name`` (D4). Placeholder: never."""
    return False


def install(*, directory: Path) -> Path:
    """Creates ``directory``, copies this file into it and returns the copy's path, the client (D2). Placeholder:
    copies nothing."""
    return directory


def write_script(*, client: Path, session_id: str, script: Mapping[str, Any]) -> Path:
    """Writes ``script`` as ``scripts/<session_id>.json`` beside ``client`` and returns its path (D2). Placeholder:
    writes nothing."""
    return client


def main(*, argv: Sequence[str]) -> int:
    """Runs one leg of a fake session (D1 to D7). Placeholder: writes nothing and returns 0."""
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format=LOG_FORMAT, stream=sys.stderr)
    sys.exit(main(argv=sys.argv[1:]))
