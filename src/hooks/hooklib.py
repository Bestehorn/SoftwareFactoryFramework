"""hooklib.py — the ONE identity-and-state library every gate imports.

Standard library only, Python 3.9+. Installed as `.claude/hooks/hooklib.py` (Claude Code) and, through
`kiro_hooks.py`, as `.kiro/hooks-bin/hooklib.py` (Kiro CLI). The gates import it; nothing else does.

Two records of the clone's git common directory are read here for the gates, each without starting a process and
never raising: the root record (`framework_root`, issue #182) and the install-mode record (`recorded_install_mode`
and `no_commit_install`, issue #172 design C1; `recorded_claims_place`, the team's claims place, issue #191 design
C2). Together they tell companion mode (`companion_mode`, issue #186 design C2): a no-commit install whose root
record names a usable root, the companion checkout `install_mode.py companion bind` recorded. Each record has readers
outside the hook runtime that carry their own copy of its reading; the section of each names them and the test that
holds this copy to their answers. In a no-commit install the SESSION verdict also closes an issue row at
`NO_COMMIT_END_STATE` (`session_verdict_problems` with `no_commit`, design C4).

WHY PYTHON. The hooks were bash. Registered in exec form (`"command": "bash"`), the harness resolved `bash`
on the Windows PATH and found the WSL launcher alias, so on hosts without a WSL distribution every hook
exited 1 before its first line ran — a non-blocking error, invisible except in the transcript — and every
gate was inert (MEASURED: 399,278 of 400,015 recorded hook runs in one clone). A shell-form registration
would have fixed the resolution but would have made every gate depend on a Git Bash installation and pay
its start-up cost; `jq` was absent on every measured host, and the shell fallbacks could not read a command
containing a quote (99.5 percent of commands). Python is already a dependency of every project the
framework sets up, parses JSON correctly, and starts in a fraction of a second. Which interpreter name a
hook starts on a host is decided by `hook_interpreter`: `python`, then `python3` (`HOOK_INTERPRETERS`), the
first that resolves on PATH to an executable other than the Microsoft Store alias. Each event now runs ONE
interpreter for all of its gates (`hooks.py <event>`).

DESIGN RULES, each from a measured incident (the record is MIGRATION.md):
  1. IDENTITY IS SESSION-DERIVED, NEVER MTIME-DERIVED. No rung of `resolve_run_dir` looks at modification
     times; a hook must never borrow the most recently touched run's state.
  2. AN UNRESOLVABLE IDENTITY IS A VERDICT, NOT A SHRUG. `UNREGISTERED` (an ordinary session: gates are
     no-ops) is distinct from `BROKEN` (a registered run with no state: gates fail CLOSED).
  3. THE PAYLOAD IS PARSED ONCE, AS JSON. There is no pattern-matching fallback that stops at a quote.
  4. EVERY STATE FIELD IS THE LAST PLAIN `Name: value` LINE OUTSIDE A FENCE, trimmed, case-insensitive.
     A bold `**Name:**` spelling is invisible by design.
  5. A GATE THAT CANNOT COUNT ITS BLOCKS MUST NOT BLOCK: the counter is the bounded escape.

`selftest()` is deliberately the last definition in this file: a caller that can call it imported the whole
module, so a truncated copy fails closed in the gates that must fail closed.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess  # nosec B404  # fixed argv to git and the project's wrapper, never a shell (see _git)
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Callable, Dict, Iterable, List, NamedTuple, Optional, Set, Tuple

# ---------------------------------------------------------------------------------------------------------
# Constants. Callers may rely on these names and on the functions below; nothing else.
# ---------------------------------------------------------------------------------------------------------

ORCHESTRATOR_DIRNAME = "issue-work-orchestrator"
SINGLETON_DIRNAME = "spec-conductor"
STATE_FILENAME = "workflow_state.md"
RESUME_FILENAME = "resume_state.md"

OWNED = "OWNED"  # a session-keyed run directory with a resume_state.md
UNREGISTERED = "UNREGISTERED"  # not an orchestrator/spec run at all -> gates are no-ops
BROKEN = "BROKEN"  # registered as a run, but its state file is MISSING -> fail closed

# Wider than the four canonical words because the test is WHOLE-VALUE, and a whole-value test against a
# narrow vocabulary refuses an agent for its choice of synonym (measured: COMPLETE and FINISHED refused).
TERMINAL_PHASES = frozenset(
    {
        "DONE",
        "COMPLETE",
        "COMPLETED",
        "FINISHED",
        "CLOSED",
        "ABANDONED",
        "ESCALATED",
        "CANCELLED",
        "CANCELED",
    }
)
# Statuses that affirmatively mean "not begun". Anything outside this set and the terminal set is work in
# flight — inverted polarity on purpose: a novel status costs a visible refusal, not a silent fail-open.
IDLE_STATUSES = frozenset(
    {
        "NOT_STARTED",
        "NOT_YET_STARTED",
        "UNSTARTED",
        "NOT_IN_PROGRESS",
        "NOT_WORKING",
        "IDLE",
        "PENDING",
        "NEW",
        "NONE",
        "UNSET",
    }
)
PLACEHOLDERS = frozenset(
    {
        "none",
        "-",
        "--",
        "n/a",
        "na",
        "unset",
        "unknown",
        "empty",
        "null",
        "nil",
        "tbd",
        "todo",
        "pending",
        "placeholder",
        "xxx",
    }
)
NON_REASONS = frozenset(
    {
        "no",
        "false",
        "0",
        "1",
        "true",
        "yes",
        "y",
        "n",
        "?",
        "??",
        "waiting",
        "blocked",
        "ask",
        "question",
    }
)
MIN_ESCALATION_REASON = 12
DEFAULT_BLOCK_CAP = 8

IMPLEMENTATION_PHASE_RE = re.compile(r"^(IMPLEMENT(_.*)?|IMPLEMENTING|VERIFY(_.*)?|VERIFYING)$")
CLAIMING_MODE_RE = re.compile(r"^(ISSUE_LOOP|SINGLE_ISSUE|SPEC|BACKLOG|AUTO)", re.IGNORECASE)
# The modes that work MANY issues in one run. Handing one issue off is a checkpoint there, never a stop.
LOOP_MODE_RE = re.compile(r"^(ISSUE_LOOP|BACKLOG|AUTO)", re.IGNORECASE)
SINGLE_ISSUE_MODE_RE = re.compile(r"^SINGLE_ISSUE", re.IGNORECASE)
# HANDED_OFF: a single-issue run whose PR the merge steward now owns (enqueued, PR CI green) and whose issue the
# verdict watcher will close after the post-deploy check (.claude/docs/delivery.md). Terminal for a run whose MODE
# is SINGLE_ISSUE and for NOTHING else — a separate set, not TERMINAL_PHASES, so neither a loop run nor a run that
# lost its MODE (a resume that did not carry it forward) can release itself by handing one issue off.
HANDOFF_PHASES = frozenset({"HANDED_OFF", "HANDEDOFF", "HANDED-OFF"})
#: The mode of a leg the fleet keeper started (#104 design D3): one exact value, never a prefix, so
#: `SINGLE_ISSUE_574` and `SINGLE_ISSUE_FLEET_2` are not the fleet mode.
FLEET_MODE = "SINGLE_ISSUE_FLEET"
#: What a parked fleet leg waits on (#104 design D3), a closed grammar matched against the whole stripped value.
PARKED_ON_RE = re.compile(r"^(?:(?:ci|trunk)\s+[0-9]+|(?:landing|approval)\s+#[0-9]+|answer|drain)$", re.IGNORECASE)
#: The releases `release_kind` names (#104 design D4), in `gate_issue_loop.run`'s order, PARKED last.
RELEASE_IDLE = "IDLE"
RELEASE_ESCALATION = "ESCALATION"
RELEASE_TERMINAL = "TERMINAL"
RELEASE_HANDOFF = "HANDOFF"
RELEASE_PARKED = "PARKED"

# The in-session watchdog (continuous-work.md): a session-only recurring CronCreate job, which the harness fires
# only while the session is IDLE. A turn killed by an API error leaves exactly that state behind, and the next
# firing resumes the recorded work; a finished, handed-off or legitimately waiting run answers "idle". The Stop
# payload lists the session's crons (`session_crons`), which is how the issue-loop brake can tell an unarmed run.
WATCHDOG_MARK = "[run-watchdog]"
WATCHDOG_CRON = "13,43 * * * *"
WATCHDOG_PROMPT = (
    WATCHDOG_MARK
    + " Watchdog tick for this session's run. If your run's resume_state.md records claimed, unfinished work and"
    " nothing of yours is running, your last turn most likely ended on an API error: resume the work now exactly"
    " as .claude/commands/continue-work.md says. If the work is finished, handed off, or waiting on a recorded"
    " AWAITING_USER question, reply with the single word idle and end the turn."
)
#: Where the stop-failure gate leaves a resume request for the host supervisor (.claude/hooks/supervisor.py).
RESUME_REQUESTS_DIRNAME = ".resume-requests"
#: The resume request's session key, the one the stop-failure gate writes (#104 design D7).
RESUME_REQUEST_SESSION_ID = "session_id"
#: The delivery modes (.claude/docs/delivery.md) are the `delivery.*` settings, read through the project's settings
#: accessor: loaded by path from the project under a private name, never entered in `sys.modules` (a hook runs under
#: `python -I` with only the hooks directory on `sys.path`, so it cannot import from `scripts/`).
SETTINGS_SCRIPT = Path("scripts") / "framework_settings.py"
SETTINGS_MODULE_NAME = "_sff_framework_settings"
#: The built-in delivery values, equal to the schema's defaults: the answer whenever the accessor cannot give one,
#: which is today's direct-merge behaviour.
DELIVERY_DEFAULTS = {"merge": "direct", "verification": "session", "trunk": "main", "host": ""}  # host "" = not set

# Runner-summary predicates, anchored on a NON-ZERO COUNTER, never a bare word: a test NAMED
# `test_reports_skipped_reason` is not a skip, and `0 failed` is not a failure.
FAILURE_RE = re.compile(
    r"[1-9][0-9]* (failed|failure|failures|error|errors)\b|\bFAILED \((failures|errors)=[1-9]", re.IGNORECASE
)
# `deselected` is NOT a dodge: `-k` and `-m` deselect legitimately, and a capture of the paired tests of one
# task deselects every other test by design (measured over-block).
SKIP_RE = re.compile(r"[1-9][0-9]* (skipped|xfailed|xfail|xpassed)\b", re.IGNORECASE)
PASS_RE = re.compile(
    r"[1-9][0-9]* passed|passed in |^OK$|all tests passed|[1-9][0-9]* tests? ok",
    re.IGNORECASE | re.MULTILINE,
)
# A task id: `1`, `1.2`, `24a`, `T-01`, `T7`, `1.2a` — digits with an optional short letter prefix (with or
# without a hyphen), optional trailing letter per component, dotted components; ends at whitespace or
# `.`/`:`/`)`/`]`. Measured: the digits-only grammar read `24a` as `24` and dropped `T-01` entirely.
CHECKED_TASK_RE = re.compile(
    r"^\s*-\s*\[[xX]\]\s*\**\s*((?:[A-Za-z]{1,3}-?)?\d+[A-Za-z]?(?:\.\d+[A-Za-z]?)*)\**(?=[\s.:)\]]|$)"
)
CHECKED_LINE_RE = re.compile(r"^\s*-\s*\[[xX]\]")
COMMENT_LINE_RE = re.compile(r"^\s*#")
WAVE_HEADER_RE = re.compile(r"^\s*#\s*tasks\s*:(.*)$", re.IGNORECASE)
FENCE_RE = re.compile(r"^\s*(```|~~~)")
FIELD_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z_0-9]*$")
RUNS_RELATIVE_RE = re.compile(r"^runs/")
SESSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
# A test runner's SUMMARY line: pytest's `=== N passed, M failed in Ts ===` (or the `-q` form without the
# rules), unittest's `Ran N tests` / `OK` / `FAILED (failures=N)`. When a capture carries one, the LAST such
# line decides; prose elsewhere in the capture ("earlier 5 failed, now fixed") cannot (measured over-block).
SUMMARY_LINE_RE = re.compile(
    r"^\s*=+\s.*\b\d+\s+(passed|failed|error|errors|skipped|xfailed|xpassed|deselected|warnings?)\b.*=+\s*$"
    r"|^\s*\d+\s+(passed|failed)\b.*$"
    r"|^\s*(OK|FAILED)\b.*$"
    r"|^\s*Ran\s+\d+\s+tests?\b.*$",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------------------------------------
# Hosts. The same gates serve Claude Code and Kiro; only the paths and the block conventions differ.
# ---------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Host:
    name: str
    config_dir: str  # ".claude" | ".kiro"
    project_dir_env: str  # the env var the harness exports with the project root
    rules_dir: str  # where the always-loaded rules live, for messages
    hooks_dir: str  # where the hooks are installed, for messages
    block_cap_env: str


CLAUDE = Host(
    name="claude",
    config_dir=".claude",
    project_dir_env="CLAUDE_PROJECT_DIR",
    rules_dir=".claude/rules",
    hooks_dir=".claude/hooks",
    block_cap_env="CLAUDE_CODE_STOP_HOOK_BLOCK_CAP",
)
KIRO = Host(
    name="kiro",
    config_dir=".kiro",
    project_dir_env="KIRO_PROJECT_DIR",
    rules_dir=".kiro/steering",
    hooks_dir=".kiro/hooks-bin",
    block_cap_env="KIRO_STOP_BLOCK_CAP",
)


# ---------------------------------------------------------------------------------------------------------
# The payload. Parsed ONCE, as JSON. Never raises: an unparseable payload is an EMPTY payload.
# ---------------------------------------------------------------------------------------------------------


@dataclass
class Payload:
    raw: str = ""
    data: Dict[str, object] = field(default_factory=dict)

    @classmethod
    def parse(cls, text: str) -> "Payload":
        try:
            parsed = json.loads(text) if text and text.strip() else {}
        except Exception:  # noqa: BLE001 — any malformed payload reads as empty, by design
            parsed = {}
        if not isinstance(parsed, dict):
            parsed = {}
        return cls(raw=text or "", data=parsed)

    def string(self, key: str) -> str:
        value = self.data.get(key)
        if isinstance(value, str):
            return value.replace("\r", "")
        if isinstance(value, bool):
            return "true" if value else "false"
        return ""

    @property
    def session_id(self) -> str:
        """The session id, or "" when the payload carries none OR carries one that is not an identifier.

        The id is interpolated into paths (`runs/<session_run_id>/`, counter files, the registry key), so it is
        constrained to letters, digits, `_`, `-` and `.`: measured, `../../../x` as a session id made the
        re-inject gate print a file from outside the run directory. An invalid id reads as NO id."""
        value = self.string("session_id").strip()
        return value if SESSION_ID_RE.match(value) else ""

    @property
    def cwd(self) -> str:
        return self.string("cwd")

    @property
    def transcript_path(self) -> Optional[Path]:
        """The session transcript the harness names in Stop (and other) payloads; None when absent (Kiro)."""
        value = self.string("transcript_path").strip()
        return Path(value) if value else None

    @property
    def source(self) -> str:
        return self.string("source")

    @property
    def event(self) -> str:
        return self.string("hook_event_name")

    @property
    def tool_name(self) -> str:
        return self.string("tool_name")

    @property
    def command(self) -> str:
        """The Bash/shell command of a PreToolUse payload, read from `tool_input.command`.

        Carriage returns are stripped so a CR before a line break (a Windows artefact) cannot change a
        decision. A non-string value — a payload shape this gate family does not know — reads as EMPTY and is
        therefore ALLOWED by every command gate: fail open on an unknown shape, by design."""
        tool_input = self.data.get("tool_input")
        if isinstance(tool_input, dict):
            value = tool_input.get("command")
            if isinstance(value, str):
                return value.replace("\r", "")
        return ""


# ---------------------------------------------------------------------------------------------------------
# Small pure predicates.
# ---------------------------------------------------------------------------------------------------------


def is_placeholder(value: Optional[str]) -> bool:
    """True when the value means "nothing recorded here": empty, a `<token>` template, or a known filler."""
    text = (value or "").strip()
    if not text:
        return True
    if text.startswith("<") and text.endswith(">"):
        return True
    return text.lower() in PLACEHOLDERS


def is_substantive_escalation(value: Optional[str]) -> bool:
    """True when AWAITING_USER names a real reason. It is a self-issued permission slip, so a placeholder, a
    one-word token or anything shorter than MIN_ESCALATION_REASON characters does not count."""
    text = (value or "").strip()
    if is_placeholder(text):
        return False
    if text.lower() in NON_REASONS:
        return False
    return len(text) >= MIN_ESCALATION_REASON


def status_is_idle(status: Optional[str]) -> bool:
    text = (status or "").strip().upper()
    return not text or text in IDLE_STATUSES


def phase_is_terminal(value: Optional[str]) -> bool:
    return (value or "").strip().upper() in TERMINAL_PHASES


def phase_is_handoff(value: Optional[str]) -> bool:
    return (value or "").strip().upper() in HANDOFF_PHASES


def phase_is_parked(value: Optional[str]) -> bool:
    """True when the Phase is in PARKED_PHASES, whole value, any case (#104 design D3)."""
    return (value or "").strip().upper() in PARKED_PHASES


def mode_is_loop(mode: Optional[str]) -> bool:
    text = (mode or "").strip().replace("-", "_")
    return bool(text) and not is_placeholder(text) and bool(LOOP_MODE_RE.match(text))


def mode_is_single_issue(mode: Optional[str]) -> bool:
    text = (mode or "").strip().replace("-", "_")
    return bool(text) and not is_placeholder(text) and bool(SINGLE_ISSUE_MODE_RE.match(text))


def mode_is_fleet(mode: Optional[str]) -> bool:
    """True when MODE is exactly FLEET_MODE, any case, hyphens read as underscores (#104 design D3)."""
    return (mode or "").strip().replace("-", "_").upper() == FLEET_MODE


def parked_on_is_valid(value: Optional[str]) -> bool:
    """True when the stripped PARKED_ON value matches PARKED_ON_RE (#104 design D3)."""
    return PARKED_ON_RE.fullmatch(string=(value or "").strip()) is not None


def owned_parked_leg(
    *,
    phase: str,
    mode: str,
    parked_on: str,
    session: str,
    project_dir: Optional[Path],
    host_root: Optional[Path],
    now: Optional[float] = None,
) -> bool:
    """A parked fleet leg its live keeper owns (#104 design D3): the three field tests, then `fleet_ownership`, which
    runs only when all three hold."""
    if not (phase_is_parked(value=phase) and mode_is_fleet(mode=mode) and parked_on_is_valid(value=parked_on)):
        return False
    return fleet_ownership(host_root=host_root, session=session, project_dir=project_dir, now=now).owned


def release_kind(
    *,
    status: str,
    phase: str,
    awaiting: str,
    mode: str,
    parked_on: str = "",
    session: str = "",
    project_dir: Optional[Path] = None,
    host_root: Optional[Path] = None,
    now: Optional[float] = None,
) -> Optional[str]:
    """The first release that holds, in the order RELEASE_IDLE, RELEASE_ESCALATION, RELEASE_TERMINAL,
    RELEASE_HANDOFF, RELEASE_PARKED; None when none does (#104 design D4)."""
    if status_is_idle(status=status):
        return RELEASE_IDLE
    if is_substantive_escalation(value=awaiting):
        return RELEASE_ESCALATION
    if phase_is_terminal(value=phase) or phase_is_terminal(value=status):
        return RELEASE_TERMINAL
    if phase_is_handoff(value=phase) and mode_is_single_issue(mode=mode):
        return RELEASE_HANDOFF
    owned = owned_parked_leg(
        phase=phase,
        mode=mode,
        parked_on=parked_on,
        session=session,
        project_dir=project_dir,
        host_root=host_root,
        now=now,
    )
    return RELEASE_PARKED if owned else None


def run_is_released(
    status: str,
    phase: str,
    awaiting: str,
    mode: str,
    *,
    parked_on: str = "",
    session: str = "",
    project_dir: Optional[Path] = None,
    host_root: Optional[Path] = None,
    now: Optional[float] = None,
) -> bool:
    """The affirmative releases every Stop gate agrees on: idle, terminal, a single-issue hand-off, a real
    escalation, and a parked fleet leg its live keeper owns — `release_kind` names one (#104 design D4). Without the
    fleet arguments the parked release never holds. Anything else, on a run that claimed work, is unfinished work."""
    kind = release_kind(
        status=status,
        phase=phase,
        awaiting=awaiting,
        mode=mode,
        parked_on=parked_on,
        session=session,
        project_dir=project_dir,
        host_root=host_root,
        now=now,
    )
    return kind is not None


#: The settings accessors loaded so far, by resolved path, for the life of the process: loaded modules only, so a
#: load that failed is tried again by the next call.
_SETTINGS_MODULES: Dict[Path, ModuleType] = {}


def _settings_module(project_dir: Path) -> Optional[ModuleType]:
    """The project's settings accessor, `<project_dir>/scripts/framework_settings.py`, loaded by path under
    SETTINGS_MODULE_NAME and never entered in `sys.modules` (the accessor never imports itself); None when the file
    is absent. An exception the load raises propagates to the caller, and nothing is cached for it."""
    path = project_dir / SETTINGS_SCRIPT
    if not path.is_file():
        return None
    resolved = path.resolve()
    cached = _SETTINGS_MODULES.get(resolved)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(name=SETTINGS_MODULE_NAME, location=str(resolved))
    if spec is None or spec.loader is None:
        raise ImportError(f"{resolved} cannot be loaded as a module")
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    _SETTINGS_MODULES[resolved] = module
    return module


def delivery_settings(project_dir: Path) -> Dict[str, str]:
    """The settings `delivery.merge`, `delivery.verification`, `delivery.trunk` and `delivery.host` (host "" = not
    set), by their names after `delivery.`, read through the project's settings accessor: each value that is a
    non-blank string, stripped, and DELIVERY_DEFAULTS for every other. A gate that reads this FAILS OPEN: no accessor,
    one that cannot load, and any error of its read (a broken or refused settings file included) give
    DELIVERY_DEFAULTS, today's behaviour, and print nothing. The gates pass `Context.framework_root` as `project_dir`
    (issue #182, design D5), so the accessor is the framework root's, with that root as its root."""
    settings = dict(DELIVERY_DEFAULTS)
    try:
        module = _settings_module(project_dir=project_dir)
        if module is None:
            return settings
        resolved = module.read_settings(root=project_dir, namespaces=(module.NAMESPACE_DELIVERY,))
        values = {name: resolved.value(key=module.PREFIX_DELIVERY + name) for name in DELIVERY_DEFAULTS}
    except Exception:  # noqa: BLE001 — the accessor is project code: any failure reads as the defaults, by design
        return settings
    for name, value in values.items():
        if isinstance(value, str) and value.strip():
            settings[name] = value.strip()
    return settings


def project_wrapper(project_dir: Path) -> Optional[Path]:
    """The project's git wrapper: `scripts/<host>_wrapper.py` for the host the `delivery.host` setting names, else
    the first of `scripts/gitlab_wrapper.py`, `scripts/github_wrapper.py` that exists. A project kept on two hosts
    (the second a read-only archive) has both wrappers; the queue's host decides which one answers. The gates pass
    `Context.framework_root` as `project_dir` and run the wrapper in the project directory (issue #182, design D5)."""
    host = delivery_settings(project_dir=project_dir).get("host", "").strip().lower()
    names = ["gitlab_wrapper.py", "github_wrapper.py"]
    if host in ("github", "gitlab"):
        names.insert(0, f"{host}_wrapper.py")
    for name in names:
        candidate = project_dir / "scripts" / name
        if candidate.is_file():
            return candidate
    return None


def watchdog_armed(payload_crons: object) -> Optional[bool]:
    """True/False when the Stop payload lists the session's crons, None when the harness did not say."""
    if not isinstance(payload_crons, list):
        return None
    for cron in payload_crons:
        if isinstance(cron, dict) and WATCHDOG_MARK in str(cron.get("prompt", "")):
            return True
    return False


def is_implementation_phase(phase: Optional[str]) -> bool:
    """IMPLEMENT/VERIFY as WHOLE WORDS (with an underscore suffix allowed), case-insensitive. The substring
    form treated NOT_IMPLEMENTED and PRE_IMPLEMENT_REVIEW as implementation phases."""
    return bool(IMPLEMENTATION_PHASE_RE.match((phase or "").strip().upper()))


def normalize_verdict(verdict: Optional[str]) -> str:
    """Any unrecognised verdict becomes BROKEN (fail closed)."""
    return verdict if verdict in (OWNED, UNREGISTERED, BROKEN) else BROKEN


def resolve_block_cap(raw: Optional[str]) -> int:
    """A validated integer in [1, 64]; a typo or an empty value yields the default rather than disabling."""
    cap = DEFAULT_BLOCK_CAP
    if raw is not None and re.fullmatch(r"[0-9]+", raw.strip() or "x"):
        cap = int(raw.strip())
    return max(1, min(64, cap))


def utc_stamp() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime(HEARTBEAT_FORMAT)


def today_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------------------------------------
# State files: `Name: value` lines, LAST occurrence wins, fences ignored, bold invisible, trimmed.
# ---------------------------------------------------------------------------------------------------------


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def parse_state(text: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    fence = False
    for raw_line in text.splitlines():
        line = raw_line.rstrip("\r")
        if FENCE_RE.match(line):
            fence = not fence
            continue
        if fence:
            continue
        idx = line.find(":")
        if idx <= 0:
            continue
        key = line[:idx]
        # Strip at most ONE leading list/emphasis marker, so `**Name:**` stays unmatched.
        key = re.sub(r"^\s*[*-]?\s*", "", key, count=1).rstrip()
        if not FIELD_KEY_RE.match(key):
            continue
        fields[key.upper()] = line[idx + 1 :].strip()
    return fields


class StateCache:
    """Per-process, per-file cache of parsed state. A hook reads six to eight fields of one file."""

    def __init__(self) -> None:
        self._cache: Dict[str, Dict[str, str]] = {}

    def fields(self, path: Optional[Path]) -> Dict[str, str]:
        if path is None:
            return {}
        key = str(path)
        if key not in self._cache:
            self._cache[key] = parse_state(read_text(path)) if path.is_file() else {}
        return self._cache[key]

    def field(self, path: Optional[Path], name: str) -> str:
        return self.fields(path).get(name.upper(), "")


# ---------------------------------------------------------------------------------------------------------
# Registry and run resolution. Session-keyed rungs only. No mtime rung, ever.
# ---------------------------------------------------------------------------------------------------------


def registry_lookup(registry: Path, session: str) -> Tuple[Optional[str], str]:
    """-> ("HAS", state_dir) when the session has an entry, ("MISS", "") when it provably has none, and
    (None, "") when the registry cannot be read. The three answers are distinct on purpose: an unreadable
    registry must not read as "unregistered"."""
    if not session or not registry.is_file():
        return ("MISS", "") if registry.is_file() else (None, "")
    try:
        data = json.loads(read_text(registry) or "{}")
    except Exception:  # noqa: BLE001
        return (None, "")
    if not isinstance(data, dict):
        return (None, "")
    if session not in data:
        return ("MISS", "")
    entry = data.get(session)
    state_dir = entry.get("state_dir") if isinstance(entry, dict) else None
    return ("HAS", state_dir if isinstance(state_dir, str) else "")


def find_run_dir_by_session(base: Path, session: str) -> Optional[Path]:
    """The runs/*/ whose resume_state.md records this SESSION_ID — the repair rung for an agent that wrote its
    state under an invented directory name. Still session-derived, so it can only return this session's own."""
    runs = base / ORCHESTRATOR_DIRNAME / "runs"
    if not session or not runs.is_dir():
        return None
    pattern = re.compile(
        r"^\s*SESSION_ID\s*:\s*" + re.escape(session) + r"\s*$",
        re.IGNORECASE | re.MULTILINE,
    )
    try:
        candidates = sorted(runs.iterdir())
    except OSError:
        return None
    for run_dir in candidates:
        state = run_dir / RESUME_FILENAME
        if state.is_file() and pattern.search(read_text(state)):
            return run_dir
    return None


def declared_run_dir(*, state_dir: str) -> str:
    """A registry entry's declared `state_dir` as a run directory relative to the orchestrator subtree, its trailing
    `/` removed, or "" when it does not name a run INSIDE that subtree (it must start with `runs/` and hold no
    `..`). The one rule `resolve_run_dir` and `live_unparked_runs` both apply."""
    if not RUNS_RELATIVE_RE.match(state_dir) or ".." in state_dir:
        return ""
    return state_dir.rstrip("/")


def session_run_id(session: str) -> str:
    """The run id of a session: the one place a session id is sliced into a run id (#104 design D7). Today its
    first eight characters; a shorter id is its own run id."""
    return session[:8]


def agent_state_dir(directory: Path, host: Host = CLAUDE) -> Path:
    """`<directory>/<config dir>/agent-state` of `host` (#104 design D7)."""
    return directory / host.config_dir / AGENT_STATE_DIRNAME


def resume_requests_dir(base: Path) -> Path:
    """Where the stop-failure gate leaves resume requests under an agent-state directory (#104 design D7)."""
    return base / ORCHESTRATOR_DIRNAME / RESUME_REQUESTS_DIRNAME


def resolve_run_dir(base: Path, session: str) -> Tuple[str, Optional[Path]]:
    """-> (verdict, run_dir). Rungs, all session-keyed: the registry's declared state_dir;
    runs/<session_run_id>/; a runs/*/ recording this SESSION_ID. A registered session that resolves nothing is
    BROKEN, at its declared state_dir, else at runs/<session_run_id>."""
    orch = base / ORCHESTRATOR_DIRNAME
    answer, declared = registry_lookup(orch / "registry.json", session)
    registered = answer == "HAS"
    if answer is None and session:
        # The registry could not be parsed. An unreadable registry must not read as "no entry": if this
        # session's id appears as a KEY in the raw text, the session IS a registered run whose state cannot be
        # resolved — BROKEN, which fails closed — rather than an ordinary session the gates ignore.
        registered = bool(re.search(r'"' + re.escape(session) + r'"\s*:', read_text(orch / "registry.json")))
    declared = declared_run_dir(state_dir=declared)
    if declared and (orch / declared / RESUME_FILENAME).is_file():
        return OWNED, orch / declared
    conventional = orch / RUNS_DIRNAME / session_run_id(session=session)
    if session and (conventional / RESUME_FILENAME).is_file():
        return OWNED, conventional
    found = find_run_dir_by_session(base, session)
    if found is not None:
        return OWNED, found
    if registered:
        return BROKEN, (orch / declared if declared else conventional)
    return UNREGISTERED, None


def resolve_owned_state_file(base: Path, session: str, states: StateCache) -> Optional[Path]:
    """The workflow_state.md this session owns, or None. Keyed on whether the run's own state DECLARES a spec;
    the documented single-run `spec-conductor/workflow_state.md` is the only fallback, and it is a FIXED path."""
    verdict, run_dir = resolve_run_dir(base, session)
    singleton = base / SINGLETON_DIRNAME / STATE_FILENAME
    if verdict == OWNED and run_dir is not None:
        own = run_dir / STATE_FILENAME
        if own.is_file() and not is_placeholder(states.field(own, "CURRENT_SPEC")):
            return own
        if singleton.is_file() and not is_placeholder(states.field(singleton, "CURRENT_SPEC")):
            return singleton
        return own if own.is_file() else None
    if verdict == UNREGISTERED and singleton.is_file():
        return singleton
    return None


def owned_workflow_missing(base: Path, session: str) -> bool:
    verdict, run_dir = resolve_run_dir(base, session)
    return verdict == OWNED and run_dir is not None and not (run_dir / STATE_FILENAME).is_file()


# ---------------------------------------------------------------------------------------------------------
# The host root and the fleet paths (#104 design D1, D2): where the fleet keeper writes its heartbeat and each
# leg's ownership record, and the one check that a parked leg's keeper owns it. Nothing here writes.
# ---------------------------------------------------------------------------------------------------------

#: The host root `<home>/.sff` and the fleet layout under it (#104 design D1).
HOST_ROOT_DIRNAME = ".sff"
FLEET_DIRNAME = "fleet"
FLEET_HOST_DIRNAME = "host"
FLEET_LEGS_DIRNAME = "legs"
FLEET_STOP_DIRNAME = "stop"
FLEET_HEARTBEAT_FILENAME = "heartbeat.json"
FLEET_RECORD_SUFFIX = ".json"
#: The fields of the keeper heartbeat (`keeper_id`, `beat_at`) and of a session's ownership record (`session_id`,
#: `project`, `keeper_id`) (#104 design D2).
FLEET_FIELD_KEEPER_ID = "keeper_id"
FLEET_FIELD_BEAT_AT = "beat_at"
FLEET_FIELD_SESSION_ID = "session_id"
FLEET_FIELD_PROJECT = "project"
#: The keeper's tick deadline (docs/reports/fleet-keeper-design-2026-12-04.md §2, Tick: a 5-minute internal
#: deadline), defined here for the keeper to import; a heartbeat older than twice it, either way, is no beat.
FLEET_TICK_DEADLINE_SECONDS = 5 * 60
FLEET_HEARTBEAT_STALE_SECONDS = 2 * FLEET_TICK_DEADLINE_SECONDS
#: The reasons of `fleet_ownership`, one per check in order, then the answer when every check holds.
OWNERSHIP_NO_HOST_ROOT = "no host root"
OWNERSHIP_NO_PROJECT = "no project"
OWNERSHIP_NO_SESSION = "no session"
OWNERSHIP_NO_RECORD = "no record"
OWNERSHIP_MALFORMED = "malformed record"
OWNERSHIP_OTHER_SESSION = "other session"
OWNERSHIP_OTHER_PROJECT = "other project"
OWNERSHIP_NO_HEARTBEAT = "no heartbeat"
OWNERSHIP_STALE = "stale heartbeat"
OWNERSHIP_OTHER_KEEPER = "other keeper"
OWNERSHIP_OWNED = "owned"


class FleetError(Exception):
    """The base of the fleet errors (#104 design D1)."""

    def __init__(self, message: str, details: Optional[Dict[str, str]] = None) -> None:
        super().__init__(message)
        self.details = details


class HostRootUnavailableError(FleetError):
    """The home directory cannot be resolved, so the host root has no location."""


class FleetSessionIdError(FleetError):
    """An empty session id, or one `SESSION_ID_RE` refuses in full, cannot key a fleet path."""


class FleetOwnership(NamedTuple):
    """The answer of `fleet_ownership` (#104 design D2)."""

    owned: bool  # every check holds
    reason: str  # the reason of the first check that failed, else OWNERSHIP_OWNED


def default_host_root() -> Path:
    """`Path.home() / HOST_ROOT_DIRNAME`; HostRootUnavailableError when the home directory cannot be resolved.
    `Path.home` raises RuntimeError, or KeyError on POSIX, when it cannot resolve the home directory
    (docs.python.org/3.9/library/pathlib.html, `Path.home`). The OS home-directory lookup is the only source. An
    empty home answers a relative path, which would put the host root under the hook's working directory, so a
    home that is not absolute resolves nothing either."""
    try:
        home = Path.home()
    except (RuntimeError, KeyError) as error:
        raise HostRootUnavailableError(
            message=f"the home directory cannot be resolved, so there is no host root: {type(error).__name__}"
        ) from error
    if not home.is_absolute():
        raise HostRootUnavailableError(message=f"the home directory {str(home)!r} is not absolute: no host root")
    return home / HOST_ROOT_DIRNAME


def host_root_or_none() -> Optional[Path]:
    """`default_host_root()`, or None when it raises HostRootUnavailableError."""
    try:
        return default_host_root()
    except HostRootUnavailableError:
        return None


def _fleet_dir(*, host_root: Path) -> Path:
    """`<host root>/fleet`, the directory every fleet path lies under (#104 design D1)."""
    return host_root / FLEET_DIRNAME


def _fleet_session_key(*, session: str) -> str:
    """`session` when it can key a fleet path: non-empty and matched IN FULL by `SESSION_ID_RE`, so no separator,
    traversal or trailing newline reaches a path; FleetSessionIdError otherwise."""
    if not session or SESSION_ID_RE.fullmatch(string=session) is None:
        raise FleetSessionIdError(message=f"not a session id, so it keys no fleet path: {session!r}")
    return session


def fleet_heartbeat_path(*, host_root: Path) -> Path:
    """`<host root>/fleet/host/heartbeat.json`, the keeper heartbeat. Builds the path; never reads it."""
    return _fleet_dir(host_root=host_root) / FLEET_HOST_DIRNAME / FLEET_HEARTBEAT_FILENAME


def fleet_record_path(*, host_root: Path, session: str) -> Path:
    """`<host root>/fleet/legs/<session>.json`, a session's ownership record, keyed on the whole session id;
    FleetSessionIdError for an empty id or one `SESSION_ID_RE` refuses in full."""
    key = _fleet_session_key(session=session)
    return _fleet_dir(host_root=host_root) / FLEET_LEGS_DIRNAME / f"{key}{FLEET_RECORD_SUFFIX}"


def fleet_stop_path(*, host_root: Path, session: str) -> Path:
    """`<host root>/fleet/stop/<session>`, a session's stop file, keyed and refused as `fleet_record_path`."""
    return _fleet_dir(host_root=host_root) / FLEET_STOP_DIRNAME / _fleet_session_key(session=session)


#: The fields an ownership record and the keeper heartbeat must hold as non-empty strings (#104 design D2).
FLEET_RECORD_FIELDS = (FLEET_FIELD_SESSION_ID, FLEET_FIELD_PROJECT, FLEET_FIELD_KEEPER_ID)
FLEET_HEARTBEAT_FIELDS = (FLEET_FIELD_KEEPER_ID, FLEET_FIELD_BEAT_AT)


def _not_owned(*, reason: str) -> FleetOwnership:
    """The answer of `fleet_ownership` when the check of `reason` fails."""
    return FleetOwnership(owned=False, reason=reason)


def _fleet_file_exists(*, path: Path) -> bool:
    """`path.is_file()`, False when it raises: `Path.is_file` propagates a permission error
    (docs.python.org/3.9/library/pathlib.html, `Path.is_file`), caught as `_mtime` catches OSError."""
    try:
        return path.is_file()
    except OSError:
        return False


def _fleet_fields(*, path: Path, names: Tuple[str, ...]) -> Optional[Dict[str, str]]:
    """The `names` fields of the JSON object in `path`, each a non-empty string; other keys are ignored. None when the
    file does not parse as an object, or a named field is absent or not a non-empty string. Read and parsed as
    `_registry_entries` reads a registry."""
    try:
        data = json.loads(s=read_text(path=path))
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict):
        return None
    fields: Dict[str, str] = {}
    for name in names:
        value = data.get(name)
        if not isinstance(value, str) or not value:
            return None
        fields[name] = value
    return fields


def _fleet_project_matches(*, project: str, project_dir: Path) -> bool:
    """True when the recorded `project` is absolute and resolves, non-strictly, to `project_dir` resolved (#104 design
    D2 check 7); False when either resolve raises (a NUL character, a symlink loop)."""
    try:
        recorded = Path(project)
        return recorded.is_absolute() and recorded.resolve() == project_dir.resolve()
    except (OSError, ValueError, RuntimeError):
        return False


def _heartbeat_ownership(*, host_root: Path, keeper_id: str, now: Optional[float]) -> FleetOwnership:
    """Checks 8 to 10 of `fleet_ownership` (#104 design D2), for a record written by `keeper_id`: the heartbeat parses
    with a non-empty `keeper_id` and a parseable `beat_at`, the beat lies within FLEET_HEARTBEAT_STALE_SECONDS of
    `now` (else `time.time()`) either way, and its keeper is the record's. Never raises."""
    heartbeat_path = fleet_heartbeat_path(host_root=host_root)
    heartbeat = (
        _fleet_fields(path=heartbeat_path, names=FLEET_HEARTBEAT_FIELDS)
        if _fleet_file_exists(path=heartbeat_path)
        else None
    )
    beat = _heartbeat_time(value=heartbeat[FLEET_FIELD_BEAT_AT]) if heartbeat is not None else None
    if heartbeat is None or beat is None:
        return _not_owned(reason=OWNERSHIP_NO_HEARTBEAT)
    clock = time.time() if now is None else now
    if abs(clock - beat) > FLEET_HEARTBEAT_STALE_SECONDS:
        return _not_owned(reason=OWNERSHIP_STALE)
    if heartbeat[FLEET_FIELD_KEEPER_ID] != keeper_id:
        return _not_owned(reason=OWNERSHIP_OTHER_KEEPER)
    return FleetOwnership(owned=True, reason=OWNERSHIP_OWNED)


def fleet_ownership(
    *, host_root: Optional[Path], session: str, project_dir: Optional[Path], now: Optional[float] = None
) -> FleetOwnership:
    """Whether the live keeper's record names `session` for `project_dir` (#104 design D2): ten checks in order, the
    first that fails its reason. Never raises: a read, parse, resolve or compare that fails fails its check."""
    if host_root is None:
        return _not_owned(reason=OWNERSHIP_NO_HOST_ROOT)
    if project_dir is None:
        return _not_owned(reason=OWNERSHIP_NO_PROJECT)
    try:
        record_path = fleet_record_path(host_root=host_root, session=session)
    except FleetSessionIdError:
        return _not_owned(reason=OWNERSHIP_NO_SESSION)
    if not _fleet_file_exists(path=record_path):
        return _not_owned(reason=OWNERSHIP_NO_RECORD)
    record = _fleet_fields(path=record_path, names=FLEET_RECORD_FIELDS)
    if record is None:
        return _not_owned(reason=OWNERSHIP_MALFORMED)
    if record[FLEET_FIELD_SESSION_ID] != session:
        return _not_owned(reason=OWNERSHIP_OTHER_SESSION)
    if not _fleet_project_matches(project=record[FLEET_FIELD_PROJECT], project_dir=project_dir):
        return _not_owned(reason=OWNERSHIP_OTHER_PROJECT)
    return _heartbeat_ownership(host_root=host_root, keeper_id=record[FLEET_FIELD_KEEPER_ID], now=now)


# ---------------------------------------------------------------------------------------------------------
# Contract version, acknowledgements, revision notice, framework freshness.
# ---------------------------------------------------------------------------------------------------------


def _safe_token(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", value)


def contract_version(project_dir: Path, host: Host = CLAUDE) -> str:
    path = project_dir / host.hooks_dir / CONTRACT_FILENAME
    first = read_text(path).splitlines()[0] if path.is_file() and read_text(path).strip() else ""
    return re.sub(r"\s+", "", first) or UNVERSIONED


def contract_ack_file(run_dir: Path, version: str) -> Path:
    return run_dir / f"contract-ack-{_safe_token(version)}"


def contract_acknowledged(run_dir: Optional[Path], version: str) -> bool:
    if run_dir is None:
        return True  # nothing to migrate for a session with no run
    return contract_ack_file(run_dir, version).is_file()


def framework_ack_file(run_dir: Path, version: str) -> Path:
    return run_dir / f"framework-ack-{_safe_token(version)}"


def revision_notice(hooks_dir: Path, today: Optional[str] = None) -> Optional[str]:
    """The body of REVISION_NOTICE.md while its optional `Valid-until: YYYY-MM-DD` line has not passed."""
    path = hooks_dir / "REVISION_NOTICE.md"
    if not path.is_file():
        return None
    lines = read_text(path).replace("\r", "").split("\n")
    until = ""
    for line in lines[:3]:
        if line.lower().startswith("valid-until:"):
            until = line.split(":", 1)[1].strip()
            break
    if until and (today or today_iso()) > until:
        return None
    body = "\n".join(line for line in lines if not line.lower().startswith("valid-until:"))
    return body.strip("\n") + "\n"


def _git(args: List[str], cwd: Path, stdin: Optional[str] = None, timeout: float = 10.0) -> Optional[str]:
    try:
        completed = subprocess.run(  # nosec B603 B607  # git, fixed argv, no shell
            ["git", *args],
            cwd=str(cwd),
            input=stdin,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return completed.stdout if completed.returncode == 0 else None


#: The framework's release marker beside the hooks: one line `<sha> <YYYY-MM-DD> <release tag>`, written per project
#: by `prompts/update.txt`, read at `<host.config_dir>/FRAMEWORK_COMMIT` (issue #92, design D1).
MARKER_FILENAME = "FRAMEWORK_COMMIT"
#: A release tag, `vYYYY.MM.DD` or `vYYYY.MM.DD.N`; always used with `fullmatch`.
RELEASE_TAG_RE = re.compile(r"v([0-9]{4})\.([0-9]{2})\.([0-9]{2})(?:\.([0-9]+))?", re.ASCII)
CONTRACT_FILENAME = "CONTRACT_VERSION"
#: What `contract_version` answers for a checkout without the file; the freshness check reads it as "".
UNVERSIONED = "unversioned"
GIT_EXECUTABLE = "git"
GIT_TIMEOUT_SECONDS = 10.0
GIT_ERROR_ARGV = "argv"  # the GitCallError details key naming the failed call
REMOTE_REFS_ROOT = "refs/remotes"
REMOTE_REFS_PREFIX = REMOTE_REFS_ROOT + "/"
REMOTE_HEAD_SUFFIX = "/HEAD"
#: The trunk of a remote without a `HEAD` symref, in order of preference.
TRUNK_FALLBACK_BRANCHES = ("main", "master")
#: The marker line's field that holds the release tag (0-based).
MARKER_TAG_FIELD = 2
#: The framework update check's result file in the shared git directory, and the names session start reads from it
#: (issue #90, design D3 and D7); each equals the check's constant of the same meaning (`framework_update_check`).
UPDATE_RESULT_FILENAME = "framework-update.json"  # framework_update_check.RESULT_FILENAME
UPDATE_FIELD_STATE = "state"
UPDATE_FIELD_TAG = "tag"
UPDATE_FIELD_ISSUE = "issue"
UPDATE_FIELD_WAITING = "waiting_for_approval"
UPDATE_STATE_AVAILABLE = "available"
UPDATE_STATE_IN_PROGRESS = "in-progress"
WHITESPACE_RE = re.compile(r"\s+")


class GitCallError(Exception):
    """git could not be started, did not finish within its timeout, or exited with a status its caller cannot read
    (`_git_bytes`, `_git_output`). `details` names the argv."""

    def __init__(self, message: str, details: Optional[Dict[str, str]] = None) -> None:
        super().__init__(message)
        self.details = details


def _git_bytes(
    args: List[str], cwd: Path, stdin: Optional[bytes] = None, timeout: float = GIT_TIMEOUT_SECONDS
) -> Tuple[int, bytes]:
    """The sibling of `_git` for bytes: the same fixed argv and no shell, `stdin` given as bytes, -> (exit status,
    stdout bytes). Raises GitCallError when git cannot be started or does not finish within `timeout`."""
    try:
        completed = subprocess.run(  # nosec B603 B607  # git, fixed argv, no shell
            args=[GIT_EXECUTABLE, *args],
            cwd=str(cwd),
            input=stdin,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise GitCallError(
            message=f"git {' '.join(args)} could not run: {error}", details={GIT_ERROR_ARGV: " ".join(args)}
        ) from error
    return completed.returncode, completed.stdout


def _git_output(args: List[str], cwd: Path) -> bytes:
    """The stdout of a git call that must exit 0; GitCallError for any other status, or when git cannot run."""
    status, output = _git_bytes(args=args, cwd=cwd)
    if status != 0:
        raise GitCallError(message=f"git {' '.join(args)} exited {status}", details={GIT_ERROR_ARGV: " ".join(args)})
    return output


class FrameworkStale(NamedTuple):
    """A fetched trunk ref that carries a newer framework than this checkout (design D1). The first two fields sit
    where the 2-tuple this replaced held the ref and the trunk's version."""

    ref: str  # "<remote>/<branch>"
    trunk_contract: str  # the trunk's CONTRACT_VERSION; "" when the trunk has none
    local_contract: str  # the checkout's, as contract_version() reads it
    trunk_tag: str  # "" when the trunk's marker has no release tag
    local_tag: str  # "" when the checkout's marker is missing or has none
    contract_change: bool  # the trunk has a CONTRACT_VERSION and it differs from the checkout's (design D2)


def release_tag_key(tag: str) -> Optional[Tuple[int, int, int, int]]:
    """`(year, month, day, N)` as integers for a release tag, N = 0 when absent, so `v2026.12.21.10` orders after
    `v2026.12.21.2`; None when `tag` is not a release tag."""
    match = RELEASE_TAG_RE.fullmatch(string=tag)
    if match is None:
        return None
    year, month, day, counter = match.groups()
    return int(year), int(month), int(day), int(counter or 0)


def marker_tag(line: str) -> str:
    """The release tag of a marker line, its third whitespace-separated field; "" when that is no release tag."""
    fields = line.split()
    if len(fields) <= MARKER_TAG_FIELD or release_tag_key(tag=fields[MARKER_TAG_FIELD]) is None:
        return ""
    return fields[MARKER_TAG_FIELD]


def local_marker(project_dir: Path, host: Host = CLAUDE) -> str:
    """The first line of the checkout's marker, `<project_dir>/<host.config_dir>/FRAMEWORK_COMMIT`, stripped, read
    from the WORKING TREE (not HEAD); "" when the file is absent or empty. A file read: no process starts."""
    path = project_dir / host.config_dir / MARKER_FILENAME
    lines = read_text(path=path).splitlines() if path.is_file() else []
    return lines[0].strip() if lines else ""


def _trunk_refs(project_dir: Path) -> List[str]:
    """The trunk ref of every remote, in remote-name order, from ONE `for-each-ref`: what the remote's `HEAD` symref
    names (`refs/remotes/<remote>/HEAD`, written by clone and by `git remote set-head`), else `main`, else
    `master`. A remote with none of them has no trunk."""
    listing = _git(args=["for-each-ref", "--format=%(refname) %(symref)", REMOTE_REFS_ROOT], cwd=project_dir) or ""
    heads: Dict[str, str] = {}
    present: Set[str] = set()
    for line in listing.splitlines():
        parts = line.split()
        if not parts:
            continue
        present.add(parts[0])
        if parts[0].endswith(REMOTE_HEAD_SUFFIX) and len(parts) > 1:
            heads[parts[0][: -len(REMOTE_HEAD_SUFFIX)]] = parts[1]
    remotes = {name.split("/")[2] for name in present if name.count("/") >= 3}
    refs: List[str] = []
    for remote in sorted(remotes):
        prefix = REMOTE_REFS_PREFIX + remote
        if prefix in heads:
            refs.append(heads[prefix])
            continue
        for branch in TRUNK_FALLBACK_BRANCHES:
            if f"{prefix}/{branch}" in present:
                refs.append(f"{prefix}/{branch}")
                break
    return refs


def _batch_answers(output: bytes, count: int) -> List[bytes]:
    """The contents of each of the first `count` answers of `git cat-file --batch`, in input order: b"" for an
    object that is missing, ambiguous or no blob, and for an answer the output does not hold. Each header is read,
    then the contents by the size the header gives (`<oid> SP <type> SP <size> LF <contents> LF`, or
    `<object> SP missing LF`; git-scm.com `git-cat-file`, BATCH OUTPUT), so a CRLF or multi-line blob cannot shift
    the answers that follow it."""
    answers: List[bytes] = []
    position = 0
    while len(answers) < count:
        end = output.find(b"\n", position)
        if end < 0:
            break
        header = output[position:end].split()
        position = end + 1
        if len(header) == 3 and header[2].isdigit():
            size = int(header[2])
            answers.append(output[position : position + size] if header[1] == b"blob" else b"")
            position += size + 1
        else:
            answers.append(b"")
    return answers + [b""] * (count - len(answers))


def _first_line(blob: bytes) -> str:
    lines = blob.decode(encoding="utf-8", errors="replace").splitlines()
    return lines[0] if lines else ""


def _trunk_is_newer(
    trunk_key: Optional[Tuple[int, int, int, int]],
    trunk_contract: str,
    local_key: Optional[Tuple[int, int, int, int]],
    local_contract: str,
) -> bool:
    """A trunk is newer when its release tag is newer than the checkout's (a checkout without one is older than
    any tagged trunk), or its CONTRACT_VERSION is greater in string order (the rule before release tags, UB-2)."""
    newer_tag = trunk_key is not None and (local_key is None or trunk_key > local_key)
    return newer_tag or (bool(trunk_contract) and trunk_contract > local_contract)


def framework_stale(
    project_dir: Path, local_version: str, host: Host = CLAUDE, *, marker_dir: Optional[Path] = None
) -> Optional[FrameworkStale]:
    """A FrameworkStale for the fetched trunk that carries the newest framework newer than this checkout's — by
    the release tag of `<host.config_dir>/FRAMEWORK_COMMIT` or by `<host.hooks_dir>/CONTRACT_VERSION` — else None.
    The checkout's side is `local_version` and the marker as the working tree of `marker_dir` holds it — the framework
    root (issue #182, design D5); None means `project_dir`, today's reading. Every git call runs in `project_dir`.

    Reads local tracking refs only (no network); scans every remote, because a project may push to `gitlab` and
    keep `origin` as a frozen archive. Every trunk's two object names go to ONE `cat-file --batch` on STDIN, so no
    shell can rewrite a `ref:path` argument. THREE git calls, whatever the number of remotes: a Stop event pays
    this on every turn-end of a working run, and one git start costs about half a second on a measured Windows
    host. Among the stale trunks the greatest (tag, contract) wins; a tie goes to the first remote by name."""
    if _git(args=["rev-parse", "--git-dir"], cwd=project_dir) is None:
        return None
    refs = _trunk_refs(project_dir=project_dir)
    if not refs:
        return None
    local = "" if local_version == UNVERSIONED else local_version
    local_tag = marker_tag(line=local_marker(project_dir=project_dir if marker_dir is None else marker_dir, host=host))
    local_key = release_tag_key(tag=local_tag)
    paths = (f"{host.hooks_dir}/{CONTRACT_FILENAME}", f"{host.config_dir}/{MARKER_FILENAME}")
    names = [f"{ref}:{path}" for ref in refs for path in paths]
    try:
        status, output = _git_bytes(
            args=["cat-file", "--batch"],
            cwd=project_dir,
            stdin="".join(f"{name}\n" for name in names).encode(encoding="utf-8"),
        )
    except GitCallError:
        status, output = -1, b""
    answers = _batch_answers(output=output if status == 0 else b"", count=len(names))
    best: Optional[FrameworkStale] = None
    best_rank: Tuple[Tuple[int, ...], str] = ((), "")
    for index, ref in enumerate(refs):
        trunk_contract = WHITESPACE_RE.sub(repl="", string=_first_line(blob=answers[len(paths) * index]))
        trunk_tag = marker_tag(line=_first_line(blob=answers[len(paths) * index + 1]))
        trunk_key = release_tag_key(tag=trunk_tag)
        stale = _trunk_is_newer(
            trunk_key=trunk_key, trunk_contract=trunk_contract, local_key=local_key, local_contract=local
        )
        rank: Tuple[Tuple[int, ...], str] = (trunk_key or (), trunk_contract)
        if stale and (best is None or rank > best_rank):
            best_rank = rank
            best = FrameworkStale(
                ref=ref[len(REMOTE_REFS_PREFIX) :],
                trunk_contract=trunk_contract,
                local_contract=local_version,
                trunk_tag=trunk_tag,
                local_tag=local_tag,
                contract_change=bool(trunk_contract) and trunk_contract != local,
            )
    return best


def framework_ack_key(stale: FrameworkStale) -> str:
    """What a run's framework acknowledgement is keyed on: the trunk's release tag, so one refusal covers one
    release (UB-4); the trunk's CONTRACT_VERSION when the trunk has no tag, as before release tags."""
    return stale.trunk_tag or stale.trunk_contract


FRAMEWORK_STALE_CACHE = ".framework-stale.json"
GIT_DIRNAME = ".git"
GITDIR_PREFIX = "gitdir:"
COMMONDIR_FILENAME = "commondir"
LOCAL_SETTINGS_FILENAME = "settings.local.json"


def _git_dir_noexec(project_dir: Path) -> Optional[Path]:
    """The checkout's own git dir read from `.git` WITHOUT spawning git: the `.git` directory, or the target of
    the `gitdir: <path>` line of a `.git` file (a linked worktree, a `--separate-git-dir` checkout), resolved
    against project_dir when relative. None when project_dir holds no `.git`, or a `.git` file without that line."""
    dot = project_dir / GIT_DIRNAME
    if dot.is_dir():
        return dot
    if not dot.is_file():
        return None
    text = read_text(path=dot).strip()
    if not text.startswith(GITDIR_PREFIX):
        return None
    gitdir = Path(text[len(GITDIR_PREFIX) :].strip())
    return gitdir if gitdir.is_absolute() else project_dir / gitdir


def _git_common_dir_noexec(project_dir: Path) -> Optional[Path]:
    """The repository's common git dir resolved from `.git` WITHOUT spawning git: the git dir `_git_dir_noexec`
    names, or the shared repository its `commondir` file points back at (a linked worktree). None when
    project_dir is not itself the top of a checkout; the caller then takes the uncached path."""
    gitdir = _git_dir_noexec(project_dir=project_dir)
    if gitdir is None:
        return None
    common = gitdir
    pointer = gitdir / COMMONDIR_FILENAME
    if pointer.is_file():
        rel = read_text(path=pointer).strip()
        if rel:
            common = Path(rel) if Path(rel).is_absolute() else gitdir / rel
    return common if common.is_dir() else None


# ---------------------------------------------------------------------------------------------------------
# The framework root (issue #182, design D1 and D4). A target clone names the directory its framework files live
# in with ONE record in its git common directory. The launcher (`hooks.LAUNCHER`), the scripts'
# `framework_settings.framework_roots` and the git hooks each carry their own copy of this grammar, and
# `test/test_framework_root_agreement.py` holds the four to the same answers.
# ---------------------------------------------------------------------------------------------------------

#: The root record, in the git common directory: one per clone, read from the main checkout and every linked worktree.
ROOT_RECORD_FILENAME = "framework-root.json"  # framework_settings.ROOT_RECORD_FILE_NAME
#: The record's one member: its text is `json.dumps({"root": <absolute path>})`, optionally followed by a line end.
ROOT_RECORD_FIELD = "root"  # framework_settings.ROOT_MEMBER
#: Removed from the record's bytes before the grammar applies: every carriage return and every line feed.
ROOT_RECORD_LINE_ENDS = (b"\r", b"\n")
#: The only bytes a record holds after that: printable ASCII, space through tilde (the POSIX locale's `print` class).
ROOT_RECORD_FIRST_BYTE = 0x20
ROOT_RECORD_LAST_BYTE = 0x7E
ROOT_RECORD_ENCODING = "ascii"
ROOT_RECORD_BACKSLASH = "\\"
#: The double quotes split a record into exactly five parts: `{`, the member, `:`, the value, `}`.
ROOT_RECORD_QUOTE = '"'
ROOT_RECORD_PART_COUNT = 5
ROOT_RECORD_TOKENS = ("{", ROOT_RECORD_FIELD, ":", "}")
#: Stripped from the first, third and fifth parts before they are compared: spaces (U+0020) only.
ROOT_RECORD_PADDING = " "
#: The value's absolute form, as `Path.as_posix()` gives it: `/...` on POSIX, `<drive letter>:/...` on Windows.
ROOT_POSIX_PREFIX = "/"
ROOT_WINDOWS_PREFIX_RE = re.compile(r"[A-Za-z]:/")
ROOT_PART_SEPARATOR = "/"
#: A part ending in one of these is refused, a `.` or `..` part included: Windows path normalization trims a part's
#: final period and the last part's trailing spaces and periods, and Git Bash trims neither.
ROOT_PART_REFUSED_ENDINGS = (" ", ".")


def _root_record_value(data: bytes) -> Optional[str]:
    """The value design D1's grammar reads from a root record's bytes, None when they do not match it: with every
    carriage return and line feed removed, what remains is printable ASCII with no backslash, and its double quotes
    split it into exactly `{`, `root`, `:`, the value and `}`, the first, third and fifth compared with their spaces
    stripped. That is the text `json.dumps({"root": value})` writes for such a value; a JSON escape, a tab, a
    byte-order mark or any other byte outside printable ASCII does not match."""
    kept = data
    for line_end in ROOT_RECORD_LINE_ENDS:
        kept = kept.replace(line_end, b"")
    if any(byte < ROOT_RECORD_FIRST_BYTE or byte > ROOT_RECORD_LAST_BYTE for byte in kept):
        return None
    text = kept.decode(encoding=ROOT_RECORD_ENCODING)
    if ROOT_RECORD_BACKSLASH in text:
        return None
    parts = text.split(sep=ROOT_RECORD_QUOTE)
    if len(parts) != ROOT_RECORD_PART_COUNT:
        return None
    opening, member, colon, value, closing = parts
    tokens = (
        opening.strip(ROOT_RECORD_PADDING),
        member,
        colon.strip(ROOT_RECORD_PADDING),
        closing.strip(ROOT_RECORD_PADDING),
    )
    return value if tokens == ROOT_RECORD_TOKENS else None


def _is_usable_root(value: str) -> bool:
    """Design D1's "Usable": `value` is an absolute path in the form `Path.as_posix()` gives on this platform —
    starting with `/` on POSIX, with a drive letter, `:` and `/` on Windows — no `/`-separated part of which ends in
    a space or a period, and it names an existing directory. The form is tested before anything touches the path, so
    a value of another form (a `//host/share` path on Windows) is never opened."""
    if os.name == "nt":
        absolute = ROOT_WINDOWS_PREFIX_RE.match(string=value) is not None
    else:
        absolute = value.startswith(ROOT_POSIX_PREFIX)
    if not absolute:
        return False
    if any(part.endswith(ROOT_PART_REFUSED_ENDINGS) for part in value.split(sep=ROOT_PART_SEPARATOR)):
        return False
    return Path(value).is_dir()


def framework_root(project_dir: Path, host: Host = CLAUDE) -> Path:
    """The framework root of `project_dir` (design D4): the directory the root record names when the record is usable
    by design D1 (`_recorded_root`), else `project_dir`; for `KIRO`, `project_dir`, with nothing read (UB-4). The
    record is `ROOT_RECORD_FILENAME` in the common directory `_git_common_dir_noexec` finds, so a directory that is
    not the top of a checkout is not configured. Starts no process and never raises: a record that is absent,
    unreadable, a directory or not usable reads as no record (AC-3.3), so no gate blocks because of it."""
    if host == KIRO:
        return project_dir
    recorded = _recorded_root(project_dir=project_dir)
    return project_dir if recorded is None else recorded


def _recorded_root(project_dir: Path) -> Optional[Path]:
    """The root the root record of the clone of `project_dir` names, where the record is usable by design D1; None
    where it reads as no record (AC-3.3). The record is `ROOT_RECORD_FILENAME` in the common directory
    `_git_common_dir_noexec` finds, so a directory that is not the top of a checkout has none; a record that is absent,
    unreadable, a directory, outside `_root_record_value`'s grammar or naming no usable root (`_is_usable_root`) reads
    as none. It is the reading `framework_root` does, and `companion_mode` reads it too (issue #186 design C2). Starts
    no process and never raises."""
    try:
        common = _git_common_dir_noexec(project_dir=project_dir)
        record = common / ROOT_RECORD_FILENAME if common is not None else None
        if record is None or not record.is_file():
            return None
        value = _root_record_value(data=record.read_bytes())
        if value is None or not _is_usable_root(value=value):
            return None
        return Path(value)
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------------------------------------------------
# The install mode (issue #177 design D2, issue #172 design C1). A target clone records its install mode with ONE
# record in its git common directory, which `install_mode.py set` writes. Each reader carries its own copy of the
# reading: the scripts' `install_mode._recorded_mode`, `setup_hooks.recorded_mode`, the git hooks' `recorded_mode`,
# and `recorded_install_mode` here, which the gates read; the record's `claims` member (issue #191 design C2) is read
# by `install_mode.read_claims` and `recorded_claims_place` here. `test/test_install_mode_agreement.py` holds these
# copies to `install_mode`'s answers.
# ---------------------------------------------------------------------------------------------------------

#: The mode record, in the git common directory: one per clone, read from the main checkout and every linked worktree.
INSTALL_MODE_RECORD_FILENAME = "framework-install-mode.json"  # install_mode.RECORD_FILENAME
#: The record's member a reader takes; every other member is ignored.
INSTALL_MODE_FIELD = "mode"  # install_mode.FIELD_MODE
INSTALL_MODE_COMMITTED = "committed"  # install_mode.MODE_COMMITTED
INSTALL_MODE_NO_COMMIT = "no-commit"  # install_mode.MODE_NO_COMMIT
#: The modes a record may hold, in `install_mode`'s order.
INSTALL_MODES: Tuple[str, ...] = (INSTALL_MODE_COMMITTED, INSTALL_MODE_NO_COMMIT)  # install_mode.MODES
#: Strict: a byte-order mark stays in the decoded text, and `json.loads` refuses a text that starts with one.
INSTALL_MODE_ENCODING = "utf-8"  # install_mode.TEXT_ENCODING


def _install_mode_document(data: bytes) -> Optional[Dict[str, object]]:
    """The one JSON object the mode record's bytes hold, read as `install_mode._record_document` reads them: decoded
    as strict UTF-8, then parsed with `json.loads`. None where either raises (`UnicodeDecodeError`; `ValueError`,
    `json.JSONDecodeError` among them; `RecursionError` for a nesting deeper than the recursion limit) or the value
    is not an object."""
    try:
        text = data.decode(encoding=INSTALL_MODE_ENCODING)
    except UnicodeDecodeError:
        return None
    try:
        document = json.loads(s=text)
    except (ValueError, RecursionError):
        return None
    return document if isinstance(document, dict) else None


def _install_mode_record(project_dir: Path) -> Optional[Dict[str, object]]:
    """The object of the mode record of the clone of `project_dir`: `INSTALL_MODE_RECORD_FILENAME` in the common
    directory `_git_common_dir_noexec` finds, its bytes read by `_install_mode_document`. None where `project_dir` is
    not the top of a checkout, where the record is absent or cannot be read (a directory at its path included), or
    where `_install_mode_document` refuses its bytes. Starts no process and never raises."""
    try:
        common = _git_common_dir_noexec(project_dir=project_dir)
        if common is None:
            return None
        data = (common / INSTALL_MODE_RECORD_FILENAME).read_bytes()
    except (OSError, ValueError):
        return None
    return _install_mode_document(data=data)


def _recorded_mode_of(document: Optional[Dict[str, object]]) -> Optional[str]:
    """The `mode` member of a mode record's object where it is a string in `INSTALL_MODES`, else None."""
    mode = document.get(INSTALL_MODE_FIELD) if document is not None else None
    return mode if isinstance(mode, str) and mode in INSTALL_MODES else None


def recorded_install_mode(project_dir: Path) -> Optional[str]:
    """The install mode the clone of `project_dir` records (issue #172, design C1): the `mode` member of
    `INSTALL_MODE_RECORD_FILENAME` in the common directory `_git_common_dir_noexec` finds, where it is a string in
    `INSTALL_MODES`. It is `install_mode._recorded_mode`'s reading with every raise turned into None: None where
    `project_dir` is not the top of a checkout, where the record is absent or cannot be read (a directory at its
    path included), is not strict UTF-8 JSON, is not an object, or holds any other `mode`. Starts no process and
    never raises, so no gate blocks because of the record."""
    return _recorded_mode_of(document=_install_mode_record(project_dir=project_dir))


def no_commit_install(project_dir: Path) -> bool:
    """Whether the clone of `project_dir` is a no-commit install (issue #172, design C1): the mode
    `recorded_install_mode` reads is `INSTALL_MODE_NO_COMMIT`. False with no record or one it reads as None; starts
    no process and never raises."""
    return recorded_install_mode(project_dir=project_dir) == INSTALL_MODE_NO_COMMIT


#: The record's member naming the team's claims place (issue #191, design C1 and C2); only `recorded_claims_place`
#: reads it, and `recorded_install_mode` ignores it.
INSTALL_MODE_CLAIMS_FIELD = "claims"  # install_mode.FIELD_CLAIMS
#: A claims place, applied whole with `fullmatch`: two or more non-empty `/`-separated parts holding no whitespace, or
#: ASCII digits.
INSTALL_MODE_CLAIMS_RE = re.compile(r"[^\s/]+(?:/[^\s/]+)+|[0-9]+")  # install_mode.CLAIMS_PLACE_RE


def recorded_claims_place(project_dir: Path) -> Optional[str]:
    """The claims place the clone of `project_dir` records (issue #191, design C2): the `INSTALL_MODE_CLAIMS_FIELD`
    member of the mode record `_install_mode_record` reads, where the object's `mode` is a string in `INSTALL_MODES`
    and the member is a string `INSTALL_MODE_CLAIMS_RE` matches whole. It is `install_mode.read_claims`'s reading with
    every raise turned into None: None where `project_dir` is not the top of a checkout, where the record is absent or
    cannot be read, is not strict UTF-8 JSON, is not an object, holds any other `mode`, or holds no such member.
    Starts no process and never raises, so no gate blocks because of the record."""
    document = _install_mode_record(project_dir=project_dir)
    if document is None or _recorded_mode_of(document=document) is None:
        return None
    place = document.get(INSTALL_MODE_CLAIMS_FIELD)
    if not isinstance(place, str) or INSTALL_MODE_CLAIMS_RE.fullmatch(string=place) is None:
        return None
    return place


# ---------------------------------------------------------------------------------------------------------
# Companion mode (issue #186, design C2). A no-commit install whose root record names a usable root is bound to the
# companion checkout that record names (`install_mode.py companion bind`, issue #174), and its tracker verbs run on
# the companion. The twin of `companion_mode` is `install_mode.bound_companion` (design C1), which answers the
# companion's path where this answers True; `test/test_install_mode_agreement.py` holds the two equal.
# ---------------------------------------------------------------------------------------------------------


def companion_mode(project_dir: Path, host: Host = CLAUDE) -> bool:
    """Whether the clone of `project_dir` is in companion mode (issue #186, design C2): a no-commit install
    (`no_commit_install`) whose root record names a usable root (`_recorded_root`); False for `KIRO`, with nothing
    read, since the companion route is Claude Code's. It is `install_mode.bound_companion`'s answer with every raise
    turned into False: False where `project_dir` is not the top of a checkout, where either record is absent or cannot
    be read, where the mode record reads as no mode or `committed`, and where the root record names no usable root.
    Starts no process and never raises, so no gate blocks because of either record."""
    if host == KIRO:
        return False
    return no_commit_install(project_dir=project_dir) and _recorded_root(project_dir=project_dir) is not None


def _local_settings_root(project_dir: Path) -> Path:
    """The directory whose `.claude/settings.local.json` Claude Code reads for project_dir: the main checkout of a
    linked worktree on macOS and Linux (a `.git` file whose resolved common dir is named `.git` and is not the
    resolved git dir itself), project_dir on Windows and for every other layout or an unreadable one."""
    if os.name == "nt":
        return project_dir
    try:
        if not (project_dir / GIT_DIRNAME).is_file():
            return project_dir
        gitdir = _git_dir_noexec(project_dir=project_dir)
        common = _git_common_dir_noexec(project_dir=project_dir)
        if gitdir is None or common is None:
            return project_dir
        resolved_common = common.resolve()
        if resolved_common.name == GIT_DIRNAME and resolved_common != gitdir.resolve():
            return resolved_common.parent
    except OSError:
        return project_dir
    return project_dir


def local_settings_file(project_dir: Path) -> Path:
    """`<root>/.claude/settings.local.json`, the local settings file Claude Code reads for project_dir (design D1 of
    issue #96): `<root>` is the main checkout for a linked worktree on macOS and Linux, else project_dir. Computed
    without starting a process."""
    return _local_settings_root(project_dir=project_dir) / CLAUDE.config_dir / LOCAL_SETTINGS_FILENAME


def refs_fingerprint(project_dir: Path) -> Optional[str]:
    """A digest of everything the freshness check reads — `packed-refs` and the loose files under
    `refs/remotes/` — computed with NO process spawned. It changes exactly when a fetch (or an update-ref)
    changes what `framework_stale` would read, so an answer cached under it is never stale."""
    common = _git_common_dir_noexec(project_dir)
    if common is None:
        return None
    digest = hashlib.sha1(usedforsecurity=False)  # a change detector, not a security boundary
    try:
        packed = common / "packed-refs"
        if packed.is_file():
            digest.update(b"packed-refs\0")
            digest.update(packed.read_bytes())
        remotes = common / "refs" / "remotes"
        if remotes.is_dir():
            for root, dirs, files in os.walk(str(remotes)):
                dirs.sort()
                for name in sorted(files):
                    path = Path(root) / name
                    digest.update(path.relative_to(remotes).as_posix().encode("utf-8") + b"\0")
                    digest.update(path.read_bytes())
    except OSError:
        return None
    return digest.hexdigest()


#: The cache entry (design D8): `{"key": {...}, "result": {...} | null, "checked_at": ...}`.
CACHE_ENTRY_KEY = "key"
CACHE_ENTRY_RESULT = "result"
CACHE_ENTRY_CHECKED_AT = "checked_at"
CACHE_KEY_FINGERPRINT = "fingerprint"
CACHE_KEY_HOOKS_DIR = "hooks_dir"
CACHE_KEY_LOCAL = "local"
CACHE_KEY_MARKER = "marker"
#: The FrameworkStale fields as the cache stores them, one JSON member each.
STALE_REF = "ref"
STALE_TRUNK_CONTRACT = "trunk_contract"
STALE_LOCAL_CONTRACT = "local_contract"
STALE_TRUNK_TAG = "trunk_tag"
STALE_LOCAL_TAG = "local_tag"
STALE_CONTRACT_CHANGE = "contract_change"
STALE_TEXT_FIELDS = (STALE_REF, STALE_TRUNK_CONTRACT, STALE_LOCAL_CONTRACT, STALE_TRUNK_TAG, STALE_LOCAL_TAG)


def _stale_to_json(stale: FrameworkStale) -> Dict[str, object]:
    return {
        STALE_REF: stale.ref,
        STALE_TRUNK_CONTRACT: stale.trunk_contract,
        STALE_LOCAL_CONTRACT: stale.local_contract,
        STALE_TRUNK_TAG: stale.trunk_tag,
        STALE_LOCAL_TAG: stale.local_tag,
        STALE_CONTRACT_CHANGE: stale.contract_change,
    }


def _cached_answer(entry: object, key: Dict[str, str]) -> Tuple[bool, Optional[FrameworkStale]]:
    """(True, the answer) when the cache `entry` answers `key`: its key matches and its result is `null`, or an
    object holding exactly the six FrameworkStale fields with string values and a boolean `contract_change`.
    (False, None) for anything else — a miss, so the check runs and the entry is rewritten. An entry of the
    earlier form (no `marker` in its key, a two-element result) never matches."""
    if not isinstance(entry, dict) or entry.get(CACHE_ENTRY_KEY) != key or CACHE_ENTRY_RESULT not in entry:
        return False, None
    result = entry[CACHE_ENTRY_RESULT]
    if result is None:
        return True, None
    if not isinstance(result, dict) or set(result) != {*STALE_TEXT_FIELDS, STALE_CONTRACT_CHANGE}:
        return False, None
    if not all(isinstance(result[name], str) for name in STALE_TEXT_FIELDS):
        return False, None
    if not isinstance(result[STALE_CONTRACT_CHANGE], bool):
        return False, None
    return True, FrameworkStale(
        ref=result[STALE_REF],
        trunk_contract=result[STALE_TRUNK_CONTRACT],
        local_contract=result[STALE_LOCAL_CONTRACT],
        trunk_tag=result[STALE_TRUNK_TAG],
        local_tag=result[STALE_LOCAL_TAG],
        contract_change=result[STALE_CONTRACT_CHANGE],
    )


def framework_stale_cached(
    project_dir: Path,
    local_version: str,
    host: Host = CLAUDE,
    cache_dir: Optional[Path] = None,
    *,
    marker_dir: Optional[Path] = None,
) -> Optional[FrameworkStale]:
    """`framework_stale`, answered from `<cache_dir>/.framework-stale.json` while nothing it reads has changed.
    Measured: the three git calls cost about 1.5 s of a loaded Windows host per Stop event, 485 turn-ends a
    day across one machine's sessions, for an answer that changes only when a fetch moves a tracking ref.
    The key is the refs fingerprint, the checkout's own version, the hooks dir and the marker line of `marker_dir`
    (a file read, no process; None means `project_dir`, as for `framework_stale`), so a moved ref, a bumped
    CONTRACT_VERSION, a fast-forward or another host all miss.
    Without a fingerprint (not a checkout root) or a cache dir, this IS the uncached call."""
    fingerprint = refs_fingerprint(project_dir=project_dir)
    if fingerprint is None or cache_dir is None:
        return framework_stale(project_dir=project_dir, local_version=local_version, host=host, marker_dir=marker_dir)
    key = {
        CACHE_KEY_FINGERPRINT: fingerprint,
        CACHE_KEY_HOOKS_DIR: host.hooks_dir,
        CACHE_KEY_LOCAL: local_version,
        CACHE_KEY_MARKER: local_marker(project_dir=project_dir if marker_dir is None else marker_dir, host=host),
    }
    cache = cache_dir / FRAMEWORK_STALE_CACHE
    try:
        entry = json.loads(s=read_text(path=cache) or "{}")
    except (ValueError, RecursionError):
        entry = {}
    hit, answer = _cached_answer(entry=entry, key=key)
    if hit:
        return answer
    result = framework_stale(project_dir=project_dir, local_version=local_version, host=host, marker_dir=marker_dir)
    write_json_atomic(
        path=cache,
        data={
            CACHE_ENTRY_KEY: key,
            CACHE_ENTRY_RESULT: None if result is None else _stale_to_json(stale=result),
            CACHE_ENTRY_CHECKED_AT: utc_stamp(),
        },
    )
    return result


# ---------------------------------------------------------------------------------------------------------
# Following a landed framework update (issue #92): the verdict for a stale main checkout, the runs that hold a
# contract change, and the words both gates print. No hook moves the checkout; the agent runs the printed command.
# ---------------------------------------------------------------------------------------------------------

FOLLOW = "FOLLOW"  # strictly behind, no touched path changed, nothing holds the release: run the printed command
HOLD = "HOLD"  # a contract change while another run of this clone is live and not parked: nothing to do yet
BLOCKED = "BLOCKED"  # a path the fast-forward touches is modified, staged or untracked here
DIVERGED = "DIVERGED"  # HEAD is not an ancestor of the trunk ref
UNCHECKED = "UNCHECKED"  # a verdict git call failed: cannot tell, nothing forced, no refusal
BLOCKED_PATH_LIMIT = 10
#: `git merge-base --is-ancestor`: "exit with status 0 if true, or with status 1 if not. Errors are signaled by a
#: non-zero status that is not 1" (git-scm.com `git-merge-base`).
MERGE_BASE_IS_ANCESTOR = 0
MERGE_BASE_NOT_ANCESTOR = 1
#: A `status --porcelain -z` entry is `XY path`: the path starts after the two status letters and a space.
STATUS_PATH_OFFSET = 3
#: The fast-forward the hooks print (design D5); git 2.27 or later, the first with `merge --no-autostash`.
FOLLOW_MOVE = "merge --ff-only --no-overwrite-ignore --no-autostash"
#: What session start and the issue-loop gate print for a stale framework in a live fleet leg, in place of the
#: verdict's lines: the keeper, not the leg, moves the checkout (issue #106, design D1 and D6).
FLEET_FOLLOW_LINES: Tuple[str, ...] = (
    "This session is a fleet leg: the fleet keeper, not this leg, fast-forwards the checkout. The keeper drains the",
    "fleet and moves the checkout once no leg is active, so move nothing yourself: carry on to your next wait and park",
    "there; the keeper resumes this leg.",
)
REVISION_NOTICE_FILENAME = "REVISION_NOTICE.md"


class FollowVerdict(NamedTuple):
    """What a stale main checkout can do about the release (design D3)."""

    verdict: str  # FOLLOW | HOLD | BLOCKED | DIVERGED | UNCHECKED
    paths: Tuple[str, ...]  # BLOCKED: the changed touched paths, sorted, at most BLOCKED_PATH_LIMIT
    more: int  # BLOCKED: how many further changed touched paths exist
    runs: Tuple[str, ...]  # HOLD: the run ids that hold the release


def is_main_checkout(project_dir: Path) -> bool:
    """True for a main checkout, whose `.git` is a directory; a linked worktree's `.git` is a file (DL-008)."""
    return (project_dir / GIT_DIRNAME).is_dir()


def _changed_touched_paths(project_dir: Path, ref: str) -> List[bytes]:
    """The paths the fast-forward to `ref` touches that have any status entry here — modified, staged, deleted or
    untracked — sorted, compared as bytes. `-z` paths are neither quoted nor munged; `--no-renames` lists one path
    per entry, and on the diff also a renamed file's old path, which the fast-forward deletes. `status` runs with
    `--no-optional-locks`, so the hook takes no `index.lock`. Raises GitCallError when either call fails."""
    touched = _git_output(args=["diff", "--no-renames", "--name-only", "-z", "HEAD", ref, "--"], cwd=project_dir)
    entries = _git_output(
        args=["--no-optional-locks", "status", "--porcelain", "-z", "--untracked-files=all", "--no-renames"],
        cwd=project_dir,
    )
    changed = {entry[STATUS_PATH_OFFSET:] for entry in entries.split(b"\0") if len(entry) > STATUS_PATH_OFFSET}
    return sorted({path for path in touched.split(b"\0") if path} & changed)


def framework_follow_verdict(
    *, project_dir: Path, stale: FrameworkStale, session: str, framework_root: Optional[Path] = None
) -> FollowVerdict:
    """The verdict for a stale main checkout, decided in the order DIVERGED, BLOCKED, HOLD, FOLLOW (design D3),
    against `refs/remotes/<stale.ref>`. It reads the working tree, so it is never cached. A git call that cannot run
    or exits with a status it cannot read gives UNCHECKED. At most three git processes, none of them a move, each in
    `project_dir`; HOLD's runs are read as `live_unparked_runs` reads them under `framework_root` (issue #182)."""
    ref = REMOTE_REFS_PREFIX + stale.ref
    try:
        ancestor, _ = _git_bytes(args=["merge-base", "--is-ancestor", "HEAD", ref], cwd=project_dir)
        blocked = _changed_touched_paths(project_dir=project_dir, ref=ref) if ancestor == MERGE_BASE_IS_ANCESTOR else []
    except GitCallError:
        return FollowVerdict(verdict=UNCHECKED, paths=(), more=0, runs=())
    if ancestor == MERGE_BASE_NOT_ANCESTOR:
        return FollowVerdict(verdict=DIVERGED, paths=(), more=0, runs=())
    if ancestor != MERGE_BASE_IS_ANCESTOR:
        return FollowVerdict(verdict=UNCHECKED, paths=(), more=0, runs=())
    if blocked:
        shown = tuple(path.decode(encoding="utf-8", errors="replace") for path in blocked[:BLOCKED_PATH_LIMIT])
        return FollowVerdict(verdict=BLOCKED, paths=shown, more=len(blocked) - len(shown), runs=())
    if stale.contract_change:
        runs = live_unparked_runs(project_dir=project_dir, session=session, framework_root=framework_root)
        if runs:
            return FollowVerdict(verdict=HOLD, paths=(), more=0, runs=runs)
    return FollowVerdict(verdict=FOLLOW, paths=(), more=0, runs=())


#: The registries and run state a contract change consults (design D4), one tree per host.
AGENT_STATE_DIRNAME = "agent-state"
RUNS_DIRNAME = "runs"
REGISTRY_FILENAME = "registry.json"
REGISTRY_HEARTBEAT = "last_heartbeat"
REGISTRY_STATE_DIR = "state_dir"
REGISTRY_RUN_ID = "run_id"
HEARTBEAT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"  # utc_stamp's format, read as UTC
#: `Phase: PARKED`, whole value, any case, as `phase_is_parked` reads it (#104 design D3): a run recording it holds
#: no follow here (`_phase_is_parked`), while a Stop gate releases it only as a parked fleet leg its live keeper owns
#: (`owned_parked_leg`).
PARKED_PHASES = frozenset({"PARKED"})
#: The longest a working run goes without writing is a queued PR's `wait-landed`, which the loop gate's brake
#: bounds with "Not landed after 3 hours".
LIVE_WINDOW_SECONDS = 3 * 60 * 60
HOSTS = (CLAUDE, KIRO)
#: The state fields the parked test reads, as `parse_state` keys them (upper-cased).
STATE_STATUS = "STATUS"
STATE_PHASE = "PHASE"
STATE_AWAITING = "AWAITING_USER"
STATE_MODE = "MODE"
STATE_SESSION_ID = "SESSION_ID"
#: What a parked fleet leg waits on, read only with `Phase: PARKED` (#104 design D3).
STATE_PARKED_ON = "PARKED_ON"


def _mtime(path: Path) -> Optional[float]:
    """The modification time of `path`; None when it does not exist."""
    try:
        return path.stat().st_mtime if path.is_file() else None
    except OSError:
        return None


def _heartbeat_time(value: object) -> Optional[float]:
    """A `HEARTBEAT_FORMAT` stamp — a registry `last_heartbeat`, a fleet heartbeat's `beat_at` — as seconds since
    the epoch, read as UTC; None when absent or unparseable."""
    if not isinstance(value, str):
        return None
    try:
        stamp = dt.datetime.strptime(value.strip(), HEARTBEAT_FORMAT)
    except ValueError:
        return None
    return stamp.replace(tzinfo=dt.timezone.utc).timestamp()


def _newest_within_window(signs: Iterable[Optional[float]], now: float) -> bool:
    present = [sign for sign in signs if sign is not None]
    return bool(present) and abs(now - max(present)) <= LIVE_WINDOW_SECONDS


def _phase_is_parked(fields: Dict[str, str]) -> bool:
    return phase_is_parked(value=fields.get(STATE_PHASE, ""))


def _fields_released(fields: Dict[str, str]) -> bool:
    return run_is_released(
        status=fields.get(STATE_STATUS, ""),
        phase=fields.get(STATE_PHASE, ""),
        awaiting=fields.get(STATE_AWAITING, ""),
        mode=fields.get(STATE_MODE, ""),
    )


def _run_is_parked(resume: Path, workflow: Path) -> bool:
    """Parked (DL-012): `run_is_released` holds for each state file that exists — the workflow state judged on its
    own Status and Phase, with AWAITING_USER and MODE from resume_state.md, else its own — or either file records a
    Phase in PARKED_PHASES."""
    own = parse_state(text=read_text(path=resume))
    judged = [own]
    if workflow.is_file():
        flow = parse_state(text=read_text(path=workflow))
        judged.append(
            {
                **flow,
                STATE_AWAITING: own.get(STATE_AWAITING, "") or flow.get(STATE_AWAITING, ""),
                STATE_MODE: own.get(STATE_MODE, "") or flow.get(STATE_MODE, ""),
            }
        )
    if any(_phase_is_parked(fields=fields) for fields in judged):
        return True
    return all(_fields_released(fields=fields) for fields in judged)


def _registry_entries(registry: Path) -> Dict[str, object]:
    """The entries of a registry; none when it is absent, cannot be read, or is not a JSON object (design D4)."""
    if not registry.is_file():
        return {}
    try:
        data = json.loads(s=read_text(path=registry))
    except (ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def _registered_runs_holding(orch: Path, session: str, now: float) -> List[str]:
    """The run ids of the live, unparked runs of one registry, the entry of `session` and non-object entries
    skipped. A run's state is in its declared `state_dir`, else `runs/<session_run_id>`; a run without
    resume_state.md holds nothing. Live: the newest of `last_heartbeat` and both state files' mtimes is within the
    window. A run is reported by its entry's `run_id`, else by `session_run_id` of its key."""
    held: List[str] = []
    for key, entry in _registry_entries(registry=orch / REGISTRY_FILENAME).items():
        if key == session or not isinstance(entry, dict):
            continue
        state_dir = entry.get(REGISTRY_STATE_DIR)
        declared = declared_run_dir(state_dir=state_dir) if isinstance(state_dir, str) else ""
        key_run_id = session_run_id(session=key)
        run_dir = orch / declared if declared else orch / RUNS_DIRNAME / key_run_id
        resume = run_dir / RESUME_FILENAME
        workflow = run_dir / STATE_FILENAME
        if not resume.is_file():
            continue
        signs = (_heartbeat_time(value=entry.get(REGISTRY_HEARTBEAT)), _mtime(path=resume), _mtime(path=workflow))
        if _newest_within_window(signs=signs, now=now) and not _run_is_parked(resume=resume, workflow=workflow):
            run_id = entry.get(REGISTRY_RUN_ID)
            held.append(run_id.strip() if isinstance(run_id, str) and run_id.strip() else key_run_id)
    return held


def _spec_state_holds(state: Path, session: str, now: float) -> bool:
    """A single-run spec state holds (DL-013) while it is not released, not parked, modified within the window,
    and its SESSION_ID does not name `session`; a file without a SESSION_ID line is judged on the rest."""
    if not state.is_file():
        return False
    fields = parse_state(text=read_text(path=state))
    if session and fields.get(STATE_SESSION_ID, "") == session:
        return False
    if _phase_is_parked(fields=fields) or _fields_released(fields=fields):
        return False
    return _newest_within_window(signs=(_mtime(path=state),), now=now)


def live_unparked_runs(
    *, project_dir: Path, session: str, now: Optional[float] = None, framework_root: Optional[Path] = None
) -> Tuple[str, ...]:
    """The runs of this clone that hold a contract change (design D4): for each host, the live, unparked entries of
    `<config_dir>/agent-state/issue-work-orchestrator/registry.json` other than `session`'s, and `spec-conductor`
    when that host's single-run spec state holds. Sorted, without repeats. The registry `status` is not read:
    every session is seeded `starting` and nothing writes `active` (DL-007). Claude Code's agent state is read
    under `framework_root` and Kiro's under `project_dir` (issue #182, design D5, UB-4); None means `project_dir`
    for both, today's reading."""
    moment = time.time() if now is None else now
    held: Set[str] = set()
    for host in HOSTS:
        base = project_dir if framework_root is None or host == KIRO else framework_root
        state_root = base / host.config_dir / AGENT_STATE_DIRNAME
        held.update(_registered_runs_holding(orch=state_root / ORCHESTRATOR_DIRNAME, session=session, now=moment))
        if _spec_state_holds(state=state_root / SINGLETON_DIRNAME / STATE_FILENAME, session=session, now=moment):
            held.add(SINGLETON_DIRNAME)
    return tuple(sorted(held))


#: The title of a release's update issue, exactly (design D7).
UPDATE_ISSUE_TITLE = "Framework update to {tag}"
#: What the messages name when the project has no git wrapper under scripts/.
WRAPPER_PLACEHOLDER = "scripts/<wrapper>.py"


def wrapper_text(project_dir: Path, *, framework_root: Optional[Path] = None) -> str:
    """The git wrapper under `framework_root` (None means `project_dir`, today's reading) as the messages name it,
    with `/` separators: relative to `project_dir` when it lies under it (today's text), else its absolute path
    (issue #182, design D5); WRAPPER_PLACEHOLDER when there is none."""
    wrapper = project_wrapper(project_dir=project_dir if framework_root is None else framework_root)
    if wrapper is None:
        return WRAPPER_PLACEHOLDER
    if wrapper.is_relative_to(project_dir):
        return wrapper.relative_to(project_dir).as_posix()
    return wrapper.as_posix()


def _cannot_follow_lines(stale: FrameworkStale, verdict: str, wrapper: str) -> List[str]:
    """What BLOCKED and DIVERGED add: nothing is forced, ask the operator; with a trunk tag, report once on the
    update issue. The comment names the host and the verdict, never a path (DL-010)."""
    lines = ["Nothing is forced. Ask the operator in the five-line shape to bring the checkout forward."]
    tag = stale.trunk_tag
    if not tag:
        return lines
    hostname = socket.gethostname()
    title = UPDATE_ISSUE_TITLE.format(tag=tag)
    return [
        *lines,
        f'Then report it once on the update issue: run `python {wrapper} issue search "{title}" --kind issue`.',
        f"On an issue whose title is exactly that, open or closed, add one comment `{hostname}: cannot follow {tag}: "
        f"{verdict}`, unless a comment naming `{hostname}` and `{tag}` is already there. With no such issue, do "
        "nothing.",
    ]


def framework_follow_lines(
    *, project_dir: Path, stale: FrameworkStale, verdict: FollowVerdict, host: Host, wrapper: str
) -> List[str]:
    """The words of each verdict, one list element per line, shared by session start and the loop gate (design
    D6). `wrapper` is `wrapper_text(project_dir, framework_root=...)`. Raises ValueError for a verdict that is none of
    the five."""
    ref = REMOTE_REFS_PREFIX + stale.ref
    if verdict.verdict == FOLLOW:
        held = ", and no other registered run of this clone is live and not parked" if stale.contract_change else ""
        return [
            f"The checkout is strictly behind `{ref}` and no path the fast-forward touches is modified, staged or "
            f"untracked{held}. Run:",
            f'    git -C "{project_dir}" {FOLLOW_MOVE} {ref}',
            "It is the one sanctioned move of local main (keep-git-clean.md); it refuses and changes nothing if that "
            "stopped being true.",
            f"Then read `{host.hooks_dir}/{REVISION_NOTICE_FILENAME}`.",
        ]
    if verdict.verdict == HOLD:
        return [
            f"This release changes CONTRACT_VERSION, and runs `{', '.join(verdict.runs)}` of this clone are live and "
            "not parked.",
            "Nothing to do: the checkout follows once they finish, park or fall silent.",
        ]
    if verdict.verdict == UNCHECKED:
        return ["The checkout's state could not be read, so no move is offered. Nothing is forced."]
    if verdict.verdict == BLOCKED:
        more = f" and {verdict.more} more" if verdict.more else ""
        head = (
            "The fast-forward touches paths that are modified, staged or untracked here: "
            f"`{', '.join(verdict.paths)}`{more}."
        )
    elif verdict.verdict == DIVERGED:
        head = f"HEAD is not an ancestor of `{ref}`: this checkout holds commits the trunk does not."
    else:
        raise ValueError(f"unknown follow verdict {verdict.verdict!r}")
    return [head, *_cannot_follow_lines(stale=stale, verdict=verdict.verdict, wrapper=wrapper)]


def counter_path(base: Path, name: str, session: str) -> Path:
    """`<name>-<session_run_id>.count` in the orchestrator's stop-gate counter directory."""
    return base / ORCHESTRATOR_DIRNAME / ".stop-gate-counters" / f"{name}-{session_run_id(session=session)}.count"


def counter_read(counter: Path) -> int:
    """An integer, 0 when absent or unreadable, clamped to four digits so a corrupted file reads as 'cap
    reached' (stand down, saying the work is not done) rather than wedging the session."""
    digits = re.sub(r"[^0-9]", "", read_text(counter)) if counter.is_file() else ""
    if not digits:
        return 0
    return 9999 if len(digits) > 4 else int(digits)


def counter_bump(counter: Path) -> bool:
    """True when the increment LANDED. A caller that cannot count its blocks must not block."""
    current = counter_read(counter)
    try:
        counter.parent.mkdir(parents=True, exist_ok=True)
        counter.write_text(str(current + 1), encoding="utf-8")
    except OSError:
        return False
    return counter_read(counter) == current + 1


def counter_reset(counter: Path) -> None:
    for suffix in ("", ".capped", ".fingerprint"):
        try:
            Path(str(counter) + suffix).unlink()
        except OSError:
            pass


def counter_mark_capped(counter: Path) -> bool:
    try:
        counter.parent.mkdir(parents=True, exist_ok=True)
        Path(str(counter) + ".capped").write_text("capped\n", encoding="utf-8")
    except OSError:
        return False
    return True


def counter_is_capped(counter: Path) -> bool:
    return Path(str(counter) + ".capped").is_file()


def counter_note_progress(counter: Path, fingerprint: str) -> bool:
    """True when the fingerprint CHANGED since the last observation (a first observation is not progress)."""
    marker = Path(str(counter) + ".fingerprint")
    previous = read_text(marker) if marker.is_file() else ""
    if previous == fingerprint:
        return False
    try:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(fingerprint, encoding="utf-8")
    except OSError:
        return False
    return bool(previous)


#: Assistant tool calls appended to the transcript since the last Stop event that count as PROGRESS: a working
#: run makes dozens between stop attempts; a stop -> refusal -> stop loop makes none or one. Measured
#: 2026-10-10 (chess, issue 553): the issue-loop gate's cap of 8 was reached by a run doing real VERIFY work whose
#: recorded state fields never changed, the gate stood down, and the turn ended to wait in the background.
TRANSCRIPT_PROGRESS_TOOL_CALLS = 3
TRANSCRIPT_TAIL_BYTES = 262_144
TRANSCRIPT_DELTA_CAP_BYTES = 4_000_000
# The harness writes compact JSON (`"type":"assistant"`); a hand-written or pretty-printed line may carry spaces.
_ASSISTANT_TOOL_USE_RE = re.compile(rb'"type"\s*:\s*"tool_use"')
_ASSISTANT_KIND_RE = re.compile(rb'"type"\s*:\s*"assistant"')


def transcript_tool_calls_since(counter: Path, transcript: Optional[Path]) -> Optional[int]:
    """Assistant tool calls appended to the transcript since this counter last looked; None when unknowable
    (no transcript, unreadable, first observation, or a new file). Records the current size beside the counter
    as `<counter>.offset` on every call, so the next call measures "since the last Stop event"."""
    if transcript is None:
        return None
    try:
        size = transcript.stat().st_size
    except OSError:
        return None
    marker = Path(str(counter) + ".offset")
    previous_text = read_text(marker) if marker.is_file() else ""
    try:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(str(size), encoding="utf-8")
    except OSError:
        return None
    previous = int(previous_text) if previous_text.strip().isdigit() else -1
    if previous < 0 or size < previous:
        return None
    if size - previous > TRANSCRIPT_DELTA_CAP_BYTES:
        return TRANSCRIPT_PROGRESS_TOOL_CALLS  # that much transcript is work, whatever it holds
    try:
        with transcript.open("rb") as handle:
            handle.seek(previous)
            delta = handle.read(size - previous)
    except OSError:
        return None
    return sum(
        1 for line in delta.splitlines() if _ASSISTANT_KIND_RE.search(line) and _ASSISTANT_TOOL_USE_RE.search(line)
    )


def _assistant_text_of(raw: bytes) -> str:
    """The text blocks of one transcript line when it is the MODEL's assistant message, else "". A sidechain
    (subagent) record and a harness-made `<synthetic>` message ("No response requested.") are not the model's."""
    try:
        record = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError:
        return ""
    if not isinstance(record, dict) or record.get("type") != "assistant" or record.get("isSidechain"):
        return ""
    message = record.get("message")
    if not isinstance(message, dict) or message.get("model") == "<synthetic>":
        return ""
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            block.get("text", "") for block in content if isinstance(block, dict) and block.get("type") == "text"
        )
    return ""


def transcript_last_assistant_text(transcript: Optional[Path]) -> str:
    """The text of the LAST assistant message in the transcript's tail (TRANSCRIPT_TAIL_BYTES), "" when there is
    none."""
    if transcript is None:
        return ""
    try:
        with transcript.open("rb") as handle:
            handle.seek(0, 2)
            size = handle.tell()
            handle.seek(max(0, size - TRANSCRIPT_TAIL_BYTES))
            tail = handle.read()
    except OSError:
        return ""
    for raw in reversed(tail.splitlines()):
        if not _ASSISTANT_KIND_RE.search(raw):
            continue
        text = _assistant_text_of(raw)
        if text.strip():
            return text
    return ""


#: How far back the current-turn reader looks. A turn longer than this (a long /work-issue turn) is read from its tail
#: only; its prompt is then unknown (None), and no gate reads an unknown prompt as a watchdog tick.
TURN_TAIL_BYTES = 2_000_000
_NOT_A_PROMPT = ("<system-reminder>", "<task-notification>", "<local-command")


@dataclass
class TurnView:
    """The CURRENT turn of a transcript: everything the model did since the last real user prompt or watchdog tick."""

    prompt: Optional[str]  # the text that started the turn; None when it lies before the window read
    events: List[Tuple[str, str]]  # ("text", text) or ("tool", tool name), in order

    @property
    def texts(self) -> List[str]:
        return [value for kind, value in self.events if kind == "text"]

    @property
    def is_watchdog_tick(self) -> bool:
        return bool(self.prompt) and str(self.prompt).lstrip().startswith(WATCHDOG_MARK)


def _turn_start_text(record: dict) -> Optional[str]:
    """The prompt text when this USER record starts a turn, else None. A turn starts at a real prompt — not a tool
    result, a compact summary, a system reminder, a task notification, a local-command echo or a hook's feedback (the
    harness records those as isMeta) — or at a watchdog tick, which the harness records as an isMeta user record."""
    if record.get("type") != "user" or record.get("isSidechain") or record.get("isCompactSummary"):
        return None
    message = record.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, list) and content and isinstance(content[0], dict):
        if content[0].get("type") == "tool_result":
            return None
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        text = "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
        if not text.strip() and any(isinstance(b, dict) and b.get("type") == "image" for b in content):
            text = "(an image)"
    else:
        return None
    stripped = text.lstrip()
    if record.get("isMeta"):
        return text if stripped.startswith(WATCHDOG_MARK) else None
    if not stripped or stripped.startswith(_NOT_A_PROMPT):
        return None
    return text


def transcript_current_turn(transcript: Optional[Path], tail_bytes: int = TURN_TAIL_BYTES) -> Optional[TurnView]:
    """The current turn read backwards from the transcript's tail; None when there is no readable transcript. The
    model's own records only: a sidechain (subagent) record and a harness-made `<synthetic>` message are skipped."""
    if transcript is None:
        return None
    try:
        with transcript.open("rb") as handle:
            handle.seek(0, 2)
            size = handle.tell()
            start = max(0, size - tail_bytes)
            handle.seek(start)
            tail = handle.read()
    except OSError:
        return None
    lines = tail.splitlines()
    if start > 0 and lines:
        lines = lines[1:]  # the first line of a window is usually cut
    backwards: List[Tuple[str, str]] = []
    prompt: Optional[str] = None
    for raw in reversed(lines):
        if b'"assistant"' not in raw and b'"user"' not in raw:
            continue
        try:
            record = json.loads(raw.decode("utf-8", errors="replace"))
        except ValueError:
            continue
        if not isinstance(record, dict):
            continue
        if record.get("type") == "user":
            prompt = _turn_start_text(record)
            if prompt is not None:
                break
            continue
        backwards.extend(reversed(_assistant_events(record)))
    return TurnView(prompt=prompt, events=list(reversed(backwards)))


def _assistant_events(record: dict) -> List[Tuple[str, str]]:
    """("text", text) / ("tool", name) of one MODEL assistant record, in order; [] for anything else."""
    if record.get("type") != "assistant" or record.get("isSidechain"):
        return []
    message = record.get("message")
    if not isinstance(message, dict) or message.get("model") == "<synthetic>":
        return []
    content = message.get("content")
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content
    events: List[Tuple[str, str]] = []
    for block in blocks if isinstance(blocks, list) else []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and str(block.get("text", "")).strip():
            events.append(("text", str(block["text"])))
        elif block.get("type") == "tool_use":
            events.append(("tool", str(block.get("name", ""))))
    return events


# ---------------------------------------------------------------------------------------------------------
# The SESSION verdict: the last thing a registered work run says (.claude/docs/delivery.md).
# ---------------------------------------------------------------------------------------------------------

#: Matched on a line with its Markdown dressing removed (`_session_line`): `**SESSION: CAN CLOSE — …**`, `## SESSION:
#: …` and `> SESSION: …` are the same head; the separator may be an em or en dash, a hyphen or a colon.
SESSION_HEAD_RE = re.compile(r"^SESSION:\s*(CAN CLOSE|NEEDS YOU|NOT DONE)\s*[\u2014\u2013:-]\s*\S")
SESSION_SUMMARY_RE = re.compile(r"^SESSION:\s*(?:CAN CLOSE|NEEDS YOU|NOT DONE)\s*[\u2014\u2013:-]\s*(.*)$")
_FENCE_RE = re.compile(r"^(?:```|~~~)[\w+.-]*$")
_TABLE_SEPARATOR_CELL_RE = re.compile(r"^:?-+:?$")


def _session_line(line: str) -> str:
    """A line without its Markdown dressing: leading `#`, `>`, `*`, `_` and spaces; trailing `*`, `_` and spaces."""
    return line.strip().lstrip("#>*_ \t").rstrip("*_ \t")


SESSION_SUMMARY_MAX = 160
#: The run modes whose ending carries the SESSION verdict (prefix, hyphens normalised).
WORK_RUN_MODE_RE = re.compile(r"^(SINGLE_ISSUE|ISSUE_LOOP|BACKLOG|AUTO)", re.IGNORECASE)
SESSION_TEMPLATE = (
    "SESSION: CAN CLOSE \u2014 2/2 issues delivered \u00b7 tasks 8/8 (1 post-deploy) \u00b7 1 filed\n"
    "\n"
    "| Issue | Now | Tasks | PR | Next |\n"
    "|---|---|---|---|---|\n"
    "| #1486 | landed \u2014 deploy check pending | 4/4 | #1519 landed | watcher |\n"
    "| #1488 | closed | 4/4 | #1519 landed | \u2014 |\n"
    "| #1517 | filed | \u2014 | \u2014 | backlog |\n"
)
#: The Now prefixes of an issue row that closes under `SESSION: CAN CLOSE` (`_can_close_problems`).
CAN_CLOSE_NOW_PREFIXES = ("closed", "landed", "filed")
#: The end state of a work session in a no-commit install (issue #172, design C4): the target's maintainers merge, so
#: the session ends at its open pull request with the target's CI green. A row whose Now cell starts with the prefix
#: closes only where `session_verdict_problems` is given `no_commit`; `SESSION_TEMPLATE` does not carry it (UB-6).
NO_COMMIT_NOW_PREFIX = "pull request open"
NO_COMMIT_END_STATE = "pull request open \u2014 target CI green"


def _after_session_head(lines: List[str], allow_issues_block: bool) -> Tuple[List[str], List[str]]:
    """(what is wrong, the table's lines) below a SESSION line: anything but the table (header row present), blank
    lines, a lone code-fence line, and — for the /close-session form — its `Issues` block of `- #<n> …` / `- none`
    lines."""
    problems: List[str] = []
    table: List[str] = []
    in_issues = False
    for line in lines:
        stripped = line.strip()
        if not stripped or _FENCE_RE.match(stripped):
            continue
        if not in_issues and stripped.startswith("|"):
            table.append(stripped)
        elif allow_issues_block and not in_issues and _session_line(stripped).rstrip(":") == "Issues":
            in_issues = True
        elif not (in_issues and (stripped.startswith("- #") or stripped == "- none")):
            problems.append(f"text after the table: {stripped[:80]!r}")
            break
    if len(table) < 2:
        problems.append("no table under the SESSION line (its header row is always present)")
    return problems, table


def mode_is_work_run(mode: Optional[str]) -> bool:
    text = (mode or "").strip().replace("-", "_")
    return bool(text) and not is_placeholder(text) and bool(WORK_RUN_MODE_RE.match(text))


def session_head(text: str) -> Optional[str]:
    """CAN CLOSE / NEEDS YOU / NOT DONE of the LAST SESSION line in `text`, None when there is none."""
    head = None
    for line in (text or "").replace("\r", "").split("\n"):
        match = SESSION_HEAD_RE.match(_session_line(line))
        if match:
            head = match.group(1)
    return head


def session_verdict_problems(
    text: str,
    awaiting_substantive: bool,
    allow_issues_block: bool,
    phase: str = "",
    status: str = "",
    no_commit: bool = False,
) -> Tuple[Optional[str], List[str]]:
    """(the head, what is wrong) for a text that must END with the SESSION block: the head line (the LAST one in the
    text), a table with its header row, then nothing but blank lines — and an `Issues` block when allowed (the
    /close-session form). The head agrees with the state: NEEDS YOU exactly when an AWAITING_USER is recorded.
    `no_commit` (a no-commit install, issue #172 design C4) is passed on to `_can_close_problems`, where an issue row at
    `NO_COMMIT_END_STATE` also closes; without it the verdict and its messages are as before."""
    lines = (text or "").replace("\r", "").split("\n")
    at = None
    for index, line in enumerate(lines):
        if SESSION_HEAD_RE.match(_session_line(line)):
            at = index
    if at is None:
        return None, ["the last message has no `SESSION: CAN CLOSE|NEEDS YOU|NOT DONE \u2014 \u2026` line"]
    head_line = _session_line(lines[at])
    head = SESSION_HEAD_RE.match(head_line).group(1)  # type: ignore[union-attr]
    problems: List[str] = []
    summary = SESSION_SUMMARY_RE.match(head_line)
    if summary and len(summary.group(1)) > SESSION_SUMMARY_MAX:
        problems.append(
            f"the SESSION line runs {len(summary.group(1))} characters after the dash (at most {SESSION_SUMMARY_MAX})"
        )
    below, table = _after_session_head(lines[at + 1 :], allow_issues_block)
    problems += below
    if head == "NEEDS YOU" and not awaiting_substantive:
        problems.append("the head says NEEDS YOU, but this run records no AWAITING_USER reason")
    if awaiting_substantive and head != "NEEDS YOU":
        problems.append(
            f"this run records an AWAITING_USER reason, so the head is NEEDS YOU, not {head} — if that question has "
            "been answered, append `AWAITING_USER: none` at the END of resume_state.md"
        )
    if head == "CAN CLOSE":
        problems += _can_close_problems(table=table, phase=phase, status=status, no_commit=no_commit)
    return head, problems


def _cells(row: str) -> List[str]:
    return [cell.strip() for cell in row.strip().strip("|").split("|")]


def _can_close_problems(table: List[str], phase: str, status: str, no_commit: bool = False) -> List[str]:
    """CAN CLOSE must be TRUE: no ESCALATED run, every row of the issue table closed / landed / filed — or, with
    `no_commit`, at `NO_COMMIT_END_STATE` (a Now cell starting with `NO_COMMIT_NOW_PREFIX`), which the row refusal
    then names — and no ❌ in the /close-session table. Any other table gets no row check."""
    problems: List[str] = []
    closing = CAN_CLOSE_NOW_PREFIXES + ((NO_COMMIT_NOW_PREFIX,) if no_commit else ())
    end_state = f"{NO_COMMIT_END_STATE}, " if no_commit else ""
    if "ESCALATED" in ((phase or "").strip().upper(), (status or "").strip().upper()):
        problems.append("the head says CAN CLOSE, but this run recorded ESCALATED — the head is NOT DONE or NEEDS YOU")
    if not table:
        return problems
    header = [cell.lstrip("*_").rstrip("*_").strip().lower() for cell in _cells(table[0])]
    rows = [r for r in table[1:] if not all(_TABLE_SEPARATOR_CELL_RE.match(c) or not c for c in _cells(r))]
    if len(header) >= 2 and header[0] == "issue" and header[1] == "now":
        for row in rows:
            cells = _cells(row)
            now = cells[1].lstrip("*_").strip().lower() if len(cells) > 1 else ""
            if not now.startswith(closing):
                problems.append(
                    f"the head says CAN CLOSE, but row {cells[0]} is {cells[1] if len(cells) > 1 else '(empty)'!r} — "
                    f"only closed, landed — deploy check pending, {end_state}and filed rows can close"
                )
    elif len(header) >= 3 and header[0] == "#" and header[1] == "check" and header[2] == "\u2713":
        for row in rows:
            cells = _cells(row)
            if len(cells) > 2 and cells[2] == "\u274c":
                problems.append(f"the head says CAN CLOSE, but check {cells[0]} ({cells[1]}) is \u274c")
    return problems


def decision_log(base: Path, name: str, decision: str, detail: str) -> None:
    """One line per invocation, to a FILE: observability without touching the stderr contract."""
    log_dir = base / ORCHESTRATOR_DIRNAME / ".hook-decisions"
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        stamp = utc_stamp()
        with (log_dir / f"{stamp[:10]}.log").open("a", encoding="utf-8") as handle:
            handle.write(f"{stamp}\t{name}\t{decision}\t{detail}\n")
    except OSError:
        pass


# ---------------------------------------------------------------------------------------------------------
# Evidence: captures, task ids, runner summaries.
# ---------------------------------------------------------------------------------------------------------


def capture_for_task(spec_dir: Path, kind: str, task_id: str) -> Optional[Path]:
    """The capture covering a task: `evidence/<kind>/<id>.txt`, or a WAVE capture whose first five lines
    carry `# tasks: <id> <id> ...` naming it (whole tokens: `1.1` never covers `1.10`; commas separate)."""
    own = spec_dir / "evidence" / kind / f"{task_id}.txt"
    if own.is_file():
        return own
    folder = spec_dir / "evidence" / kind
    if not folder.is_dir():
        return None
    for path in sorted(folder.glob("*.txt")):
        head = read_text(path).replace("\r", "").split("\n")[:5]
        for line in head:
            match = WAVE_HEADER_RE.match(line)
            if match:
                tokens = match.group(1).replace(",", " ").split()
                if task_id in tokens:
                    return path
                break
    return None


def capture_body(path: Path) -> str:
    """The text the capture predicates judge: the LAST runner summary line when the capture carries one, else
    the whole capture with COMMENT lines removed (an agent's own `# earlier this run: 3 failed` annotation is
    not a runner summary). Prose around a summary line can neither block nor release."""
    lines = [line for line in read_text(path).splitlines() if not COMMENT_LINE_RE.match(line)]
    summaries = [line for line in lines if SUMMARY_LINE_RE.match(line)]
    return summaries[-1] if summaries else "\n".join(lines)


def has_failures(text: str) -> bool:
    return bool(FAILURE_RE.search(text))


def has_skips(text: str) -> bool:
    return bool(SKIP_RE.search(text))


def has_pass_marker(text: str) -> bool:
    return bool(PASS_RE.search(text))


def latest_capture(spec_dir: Path, kind: str) -> Optional[Path]:
    folder = spec_dir / "evidence" / kind
    if not folder.is_dir():
        return None
    captures = [p for p in folder.glob("*.txt") if p.is_file()]
    if not captures:
        return None
    return max(captures, key=lambda p: p.stat().st_mtime)


def evidence_fingerprint(spec_dir: Path) -> str:
    """Name and size of every capture: new evidence changes it, re-running the same turn does not."""
    parts: List[str] = []
    evidence = spec_dir / "evidence"
    if evidence.is_dir():
        for path in sorted(evidence.glob("*/*.txt")):
            try:
                parts.append(f"{path.stat().st_size} {path.as_posix()}")
            except OSError:
                continue
    return ";".join(parts)


def checked_task_ids(tasks_md: Path) -> Tuple[List[str], List[str]]:
    """-> (ids of checked tasks, checked lines whose id cannot be parsed). Bold markers are stripped first.
    An unparseable checked line is a PROBLEM for the caller, never a free pass."""
    ids: List[str] = []
    unparseable: List[str] = []
    for line in read_text(tasks_md).splitlines():
        if not CHECKED_LINE_RE.match(line):
            continue
        stripped = line.replace("**", "")
        match = CHECKED_TASK_RE.match(stripped)
        if match:
            ids.append(match.group(1))
        else:
            unparseable.append(line.rstrip("\r"))
    return ids, unparseable


def is_heading_id(task_id: str, all_ids: Iterable[str]) -> bool:
    """A parent heading: some other checked id extends it with a further dotted component."""
    prefix = task_id + "."
    return any(other.startswith(prefix) for other in all_ids)


# ---------------------------------------------------------------------------------------------------------
# Commands: classification helpers shared by the PreToolUse gates.
# ---------------------------------------------------------------------------------------------------------


def strip_quoted(command: str) -> str:
    """The command with quoted strings REMOVED, so `git commit -m "prepare for push"` is not a push.

    The fallback the TDD gate uses when shlex cannot split a command. Since 2026-10-05 `gate_no_env_vars` reads
    quotes with its own `_strip_quoted` (adjacent strings, `$'…'`, a placeholder word), so a project test that
    exercised the env-var gate's quoting THROUGH this function tests the wrong thing now (MIGRATION.md §8)."""
    return re.sub(r"'[^']*'", "", re.sub(r'"[^"]*"', "", command))


# `\s`, not a space, in the separator class: a newline separates commands too (measured: a bypass on the
# second line of a two-line command slipped past a space-only class).
GIT_COMMIT_RE = re.compile(r"(^|[;&|\s])git\s+([^;&|\n]*\s)?commit(\s|$)")
GIT_PUSH_RE = re.compile(r"(^|[;&|\s])git\s+([^;&|\n]*\s)?push(\s|$)")
STASH_PUSH_RE = re.compile(r"stash\s+push")
COMMAND_SEPARATOR_RE = re.compile(r"\|\||&&|[;&|\n]")


def command_segments(stripped: str) -> List[str]:
    """The quote-stripped command split into simple commands: `;`, `&`, `|`, `&&`, `||` AND a newline separate."""
    return [segment for segment in COMMAND_SEPARATOR_RE.split(stripped) if segment.strip()]


def is_git_commit(stripped: str) -> bool:
    return any(GIT_COMMIT_RE.search(segment) for segment in command_segments(stripped))


def is_git_push(stripped: str) -> bool:
    return any(
        GIT_PUSH_RE.search(segment) and not STASH_PUSH_RE.search(segment) for segment in command_segments(stripped)
    )


def python_interpreter(project_dir: Path) -> Optional[str]:
    """A venv interpreter under `project_dir` when present, else the running interpreter. The gates pass
    `Context.framework_root` as `project_dir` (issue #182, design D5)."""
    for candidate in (
        project_dir / "venv" / "Scripts" / "python.exe",
        project_dir / "venv" / "bin" / "python",
    ):
        if candidate.is_file():
            return str(candidate)
    return sys.executable or None


# ---------------------------------------------------------------------------------------------------------
# The hook interpreter: the name a hook registration starts on THIS host (exec form, looked up on PATH).
# Copied as `setup_hooks.HOOK_COMMANDS` and `STORE_ALIAS_MARK`, held equal by `test_the_hook_commands_agree`.
# ---------------------------------------------------------------------------------------------------------

#: The order is the preference; [0] is the interpreter the shared registration names.
HOOK_INTERPRETERS = ("python", "python3")
#: The directory of the Microsoft Store alias: it resolves and spawns, then exits without running anything.
STORE_ALIAS_MARK = "WindowsApps"
#: Exec form starts only a real executable on Windows, and a bare-name lookup also matches a `.bat`/`.cmd` shim.
WINDOWS_EXECUTABLE_SUFFIX = ".exe"


@dataclass(frozen=True)
class HookInterpreter:
    name: str  # what a registration names as `command`
    path: str  # the executable that name resolved to on this PATH


class HookInterpreterError(Exception):
    """The base of the hook-interpreter errors."""

    def __init__(self, message: str, details: Optional[Dict[str, Optional[str]]] = None) -> None:
        super().__init__(message)
        self.details = details


class HookInterpreterNotFoundError(HookInterpreterError):
    """No name asked for (HOOK_INTERPRETERS unless `hook_interpreter` is given `names`) resolves to an executable other
    than the Store alias; `details` maps each name asked for to what it resolved to (None when nothing)."""


def is_store_alias(path: str) -> bool:
    """True for the Microsoft Store alias (`...\\WindowsApps\\python.exe`)."""
    return STORE_ALIAS_MARK in path


def _interpreter_lookup_name(name: str) -> str:
    return name + WINDOWS_EXECUTABLE_SUFFIX if os.name == "nt" else name


def _describe_resolution(path: Optional[str]) -> str:
    if path is None:
        return "not found"
    return f"{path} (the Microsoft Store alias)" if is_store_alias(path=path) else path


def hook_interpreter(
    which: Callable[[str], Optional[str]] = shutil.which, names: Tuple[str, ...] = HOOK_INTERPRETERS
) -> HookInterpreter:
    """The first of `names` (default HOOK_INTERPRETERS), tried first to last, that resolves (`<name>.exe` on Windows)
    to a path that is not the Store alias; a name not given is never looked up. Looks names up only and never starts a
    process, so it is cheap at every hook start. Raises HookInterpreterNotFoundError naming each name given and what it
    resolved to, with `details` keyed by those names."""
    resolved: Dict[str, Optional[str]] = {}
    for name in names:
        path = which(_interpreter_lookup_name(name=name))
        resolved[name] = path
        if path is not None and not is_store_alias(path=path):
            return HookInterpreter(name=name, path=path)
    found = ", ".join(f"`{name}` -> {_describe_resolution(path=path)}" for name, path in resolved.items())
    wanted = " or ".join(f"`{name}`" for name in names)
    raise HookInterpreterNotFoundError(
        message=(
            f"no hook interpreter on this PATH ({found}): install Python 3.9 or later so that {wanted} "
            "resolves to a real executable ahead of any Microsoft Store alias"
        ),
        details=resolved,
    )


def _remove_quietly(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def write_json_atomic(path: Path, data: object, sort_keys: bool = True) -> bool:
    """Write `data` as indented JSON through a temp file beside `path` and an atomic replace; False on OSError. A
    failed write removes its temp file (measured on Windows: a refused replace left it behind in the project)."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=str(path.parent), delete=False)
        try:
            try:
                json.dump(obj=data, fp=handle, indent=2, sort_keys=sort_keys)
                handle.write("\n")
            finally:
                handle.close()
            os.replace(src=handle.name, dst=str(path))
        except BaseException:
            _remove_quietly(path=Path(handle.name))
            raise
    except OSError:
        return False
    return True


# ---------------------------------------------------------------------------------------------------------
# The per-invocation context: where the project is, where state lives, the parsed payload, the caches.
# ---------------------------------------------------------------------------------------------------------


class Context:
    def __init__(
        self,
        payload: Payload,
        host: Host = CLAUDE,
        environ: Optional[Dict[str, str]] = None,
        hooks_dir: Optional[Path] = None,
        cwd: Optional[Path] = None,
        *,
        host_root: Optional[Path] = None,
    ) -> None:
        self.payload = payload
        self.host = host
        self.environ = dict(os.environ if environ is None else environ)
        self.hooks_dir = hooks_dir or Path(__file__).resolve().parent
        self.process_cwd = cwd or Path.cwd()
        self.states = StateCache()
        #: the gates of this dispatch that have BLOCKED so far, in order (a later gate need not pile on)
        self.blocked_by: List[str] = []
        self._project_dir: Optional[Path] = None
        self._framework_root: Optional[Path] = None
        self._state_base: Optional[Path] = None
        self._resolved: Dict[str, Tuple[str, Optional[Path]]] = {}
        #: the injected host root (#104 design D1); without one, `host_root` computes the default once
        self._host_root: Optional[Path] = host_root
        self._host_root_known = host_root is not None
        #: whether this session is a live fleet leg, computed on the first `live_fleet_leg` call (#106 design D1)
        self._live_fleet_leg: Optional[bool] = None

    @property
    def session_id(self) -> str:
        return self.payload.session_id

    def _candidates(self, with_git: bool) -> Iterable[Path]:
        env_dir = self.environ.get(self.host.project_dir_env, "")
        if env_dir and Path(env_dir).is_dir():
            yield Path(env_dir)
        if self.payload.cwd and Path(self.payload.cwd).is_dir():
            yield Path(self.payload.cwd)
        if with_git:
            top = (_git(["rev-parse", "--show-toplevel"], self.process_cwd) or "").strip()
            if top and Path(top).is_dir():
                yield Path(top)
        yield self.process_cwd

    @property
    def project_dir(self) -> Path:
        """The project root: the harness's project-dir variable, then the payload cwd, then the process cwd."""
        if self._project_dir is None:
            self._project_dir = next(iter(self._candidates(with_git=False)))
        return self._project_dir

    @property
    def framework_root(self) -> Path:
        """The framework root of the project directory (issue #182, design D4 and D5): the module-level
        `framework_root`, called once per dispatch — so a reader that takes its root from here and a replaced
        `hooklib.framework_root` agree (AC-4.1). The project directory itself when nothing is configured, and always
        under Kiro (UB-4)."""
        if self._framework_root is None:
            # The module's function, not this property: a method body does not see the class's names.
            self._framework_root = framework_root(project_dir=self.project_dir, host=self.host)
        return self._framework_root

    def _framework_root_of(self, directory: Path) -> Path:
        """The framework root of `directory`: `framework_root` above when it is the project directory, else the
        module-level function's answer for it."""
        if directory == self.project_dir:
            return self.framework_root
        return framework_root(project_dir=directory, host=self.host)

    @property
    def state_base(self) -> Path:
        """<config>/agent-state under the framework root of the DECLARED project: the harness's project-dir
        variable, else the payload's cwd. Only when neither is present does the ladder consult the git top level
        and the process cwd. The declared root wins even when its state tree does not exist yet — a previous rung
        skipped any candidate without an orchestrator tree and so resolved a fresh project (or a test
        fixture) to the ENCLOSING repository's real agent state (measured). With no root record, the framework
        root is that directory itself, today's answer (issue #182, design D5, AC-1.2)."""
        if self._state_base is None:
            declared = list(self._candidates(with_git=False))[:-1]  # env and payload cwd only
            roots = declared or list(self._candidates(with_git=True))
            root = self._framework_root_of(directory=roots[0])
            self._state_base = agent_state_dir(directory=root, host=self.host)
        return self._state_base

    @property
    def block_cap(self) -> int:
        return resolve_block_cap(self.environ.get(self.host.block_cap_env))

    @property
    def contract_version(self) -> str:
        """The contract under the framework root (issue #182, design D5, AC-1.4)."""
        return contract_version(project_dir=self.framework_root, host=self.host)

    def resolve(self, session: Optional[str] = None) -> Tuple[str, Optional[Path]]:
        sid = self.session_id if session is None else session
        if sid not in self._resolved:
            verdict, run_dir = resolve_run_dir(self.state_base, sid)
            self._resolved[sid] = (normalize_verdict(verdict), run_dir)
        return self._resolved[sid]

    def owned_state_file(self) -> Optional[Path]:
        return resolve_owned_state_file(self.state_base, self.session_id, self.states)

    def field(self, path: Optional[Path], name: str) -> str:
        return self.states.field(path, name)

    @property
    def host_root(self) -> Optional[Path]:
        """The host root this context was given, else `host_root_or_none()`, computed once (#104 design D1)."""
        if not self._host_root_known:
            self._host_root = host_root_or_none()
            self._host_root_known = True
        return self._host_root

    def release_of(self, state: Path) -> Optional[str]:
        """`release_kind` of `state`'s Status, Phase, AWAITING_USER, MODE and PARKED_ON, with this session, this
        project directory and this host root (#104 design D4)."""
        return release_kind(
            status=self.field(path=state, name=STATE_STATUS),
            phase=self.field(path=state, name=STATE_PHASE),
            awaiting=self.field(path=state, name=STATE_AWAITING),
            mode=self.field(path=state, name=STATE_MODE),
            parked_on=self.field(path=state, name=STATE_PARKED_ON),
            session=self.session_id,
            project_dir=self.project_dir,
            host_root=self.host_root,
        )

    def owned_parked_leg(self, state: Path) -> bool:
        """`owned_parked_leg` of `state`'s Phase, MODE and PARKED_ON, with the identity `release_of` passes (#104
        design D4)."""
        return owned_parked_leg(
            phase=self.field(path=state, name=STATE_PHASE),
            mode=self.field(path=state, name=STATE_MODE),
            parked_on=self.field(path=state, name=STATE_PARKED_ON),
            session=self.session_id,
            project_dir=self.project_dir,
            host_root=self.host_root,
        )

    def live_fleet_leg(self) -> bool:
        """Whether the live keeper's valid record names this session for this project: `fleet_ownership(...).owned`
        for this host root, session and project directory, computed on the first call (#106 design D1). Never
        raises."""
        if self._live_fleet_leg is None:
            self._live_fleet_leg = fleet_ownership(
                host_root=self.host_root, session=self.session_id, project_dir=self.project_dir
            ).owned
        return self._live_fleet_leg

    def log(self, hook: str, decision: str, detail: str) -> None:
        decision_log(self.state_base, hook, decision, detail)


# ---------------------------------------------------------------------------------------------------------
# A gate's answer.
# ---------------------------------------------------------------------------------------------------------


@dataclass
class Decision:
    exit_code: int = 0  # 0 = allow, 2 = block
    stdout: str = ""  # SessionStart context, or a Kiro block document
    stderr: str = ""  # the reason, shown to the agent on a block

    @property
    def blocked(self) -> bool:
        return self.exit_code == 2


def allow(stdout: str = "", stderr: str = "") -> Decision:
    return Decision(0, stdout, stderr)


def block(reason: str) -> Decision:
    return Decision(2, "", reason if reason.endswith("\n") else reason + "\n")


# ---------------------------------------------------------------------------------------------------------
# THE SELF-TEST MUST REMAIN THE LAST DEFINITION IN THIS FILE. See the header.
# ---------------------------------------------------------------------------------------------------------


def selftest() -> bool:
    return True
