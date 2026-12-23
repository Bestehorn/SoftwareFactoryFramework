"""Hook tests of issue #92, wave 1: hooklib tells a machine's main checkout to follow a landed framework update.

The rows of design § Acceptance Criteria Mapping that task T1 names, each with the oracles of § Correctness
Properties (`.claude/specs/issue-92-follow-landed-update/design.md`). Every fixture is a scratch main checkout whose
`refs/remotes/<remote>/main` stands in for a fetched trunk, written with `update-ref` as `test_stop_gates.Freshness`
writes it, so nothing reaches a network or this repository. `GitRecorder` takes the place of `subprocess` inside
`hooklib` and sees every process the library starts.

A name the change adds is read only inside a test, after an `assert hasattr(lib, ...)` naming it, so the module always
collects. Three rows pin today's behaviour and pass before the change: the UB-1 row, the UB-2 row and the
fresh-checkout case of `test_the_verdict_order_and_no_cache`.
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import socket
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Protocol, Sequence, Tuple

import pytest

import gate_issue_loop
import gate_reinject
import hooklib as lib

HOOKS_DIR = Path(__file__).resolve().parent.parent
HOOKLIB_SOURCE = HOOKS_DIR / "hooklib.py"

# --- sessions and runs ------------------------------------------------------------------------------------------------
SID = "abcd1234-1111-2222-3333-444455556666"
OTHER_SID = "feed5678-aaaa-bbbb-cccc-ddddeeeeffff"
OTHER_RUN8 = "feed5678"
SPEC_RUN = "spec-conductor"  # the name a single-run spec state holds under (design D4, DL-013)

# --- git --------------------------------------------------------------------------------------------------------------
GIT = "git"
GIT_TIMEOUT_SECONDS = 60
GIT_REQUIRED = "git must be on PATH: the freshness check reads tracking refs"
IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false")
REPOSITORY_CONFIG = (
    ("core.autocrlf", "false"),  # the host's global core.autocrlf would rewrite the CRLF blob AC-1.4 needs
    ("user.name", "t"),
    ("user.email", "t@t"),
    ("commit.gpgsign", "false"),
)
TRUNK = "main"
ORIGIN = "origin"
TRUNK_REF = "origin/main"
TRUNK_FULL_REF = "refs/remotes/origin/main"
REMOTES = ("origin", "upstream", "archive")
ALPHA = "alpha"
BETA = "beta"

# --- the files of a checkout ------------------------------------------------------------------------------------------
GITIGNORE = ".gitignore"
IGNORED_STATE = ".claude/agent-state/\n.kiro/agent-state/\n"
CLAUDE_MARKER = ".claude/FRAMEWORK_COMMIT"
CLAUDE_CONTRACT = ".claude/hooks/CONTRACT_VERSION"
KIRO_MARKER = ".kiro/FRAMEWORK_COMMIT"
KIRO_CONTRACT = ".kiro/hooks-bin/CONTRACT_VERSION"
FOLLOW_RULE = ".claude/rules/follow.md"
README = "README.md"
GUIDE = "docs/guide.md"
NOTES = "docs/notes.md"
OLD_NAME = "docs/old-name.md"
NEW_NAME = "docs/new-name.md"
LOCAL_WORK = "docs/local.md"
BATCH_FILE = "docs/batch/f{index:02d}.md"
BEYOND_THE_LIMIT = 3
FILE_TEXT = "as committed\n"
RELEASED_TEXT = "as released\n"
LOCAL_EDIT = "edited on this machine\n"
STAGED_EDIT = "staged on this machine\n"
CRLF = "\r\n"

# --- markers, tags and contracts --------------------------------------------------------------------------------------
MARKER_SHA = "0123456789abcdef0123456789abcdef01234567"  # pragma: allowlist secret
MARKER_DATE = "2026-12-21"
BAD_TRUNK_MARKER = "sha 2026-12-21 latest\n"
TAGLESS_MARKER = "sha 2026-12-21\n"
TAG_OLD = "v2026.12.21.2"
TAG_NEW = "v2026.12.21.10"
TAG_UNNUMBERED = "v2026.12.21"
TAG_ZERO = "v2026.12.21.0"
TAG_CRLF_LOW = "v2026.12.21.3"
TAG_CRLF_HIGH = "v2026.12.21.30"
NOT_RELEASE_TAGS = (
    "latest",
    "2026.12.21",
    "v2026.12.21.",
    "v2026.1.21",
    "V2026.12.21",
    "v2026.12.21.2-rc",
    "v2026.12.21.x",
)
CONTRACT_OLD = "C-1"
CONTRACT_NEW = "C-2"
CONTRACT_LATER = "C-3"  # newer than CONTRACT_NEW in string order
CONTRACT_TWO_LINES = "C-5\nC-9 is the second line, not the contract\n"
CONTRACT_TWO_LINES_FIRST = "C-5"
CLAUDE_LOCAL_TAG = "v2026.12.20"
CLAUDE_TRUNK_TAG = "v2026.12.22.5"
CLAUDE_TRUNK_CONTRACT = "C-7"
GRID_YEARS = (2025, 2026)
GRID_MONTHS = (2, 12)
GRID_DAYS = (3, 21)
GRID_COUNTERS: Tuple[Optional[int], ...] = (None, 0, 2, 10)

# --- the FrameworkStale fields (design D1) ----------------------------------------------------------------------------
REF = "ref"
TRUNK_CONTRACT = "trunk_contract"
LOCAL_CONTRACT = "local_contract"
TRUNK_TAG = "trunk_tag"
LOCAL_TAG = "local_tag"
CONTRACT_CHANGE = "contract_change"
STALE_FIELDS = (REF, TRUNK_CONTRACT, LOCAL_CONTRACT, TRUNK_TAG, LOCAL_TAG, CONTRACT_CHANGE)

# --- the cache entry (design D8) --------------------------------------------------------------------------------------
CACHE_KEY = "key"
CACHE_RESULT = "result"
CACHE_CHECKED_AT = "checked_at"
KEY_FINGERPRINT = "fingerprint"
KEY_HOOKS_DIR = "hooks_dir"
KEY_LOCAL = "local"
KEY_MARKER = "marker"
OLD_CHECKED_AT = "2026-12-21T00:00:00Z"

# --- the registries and the state files (design D4) -------------------------------------------------------------------
AGENT_STATE = "agent-state"
RUNS = "runs"
REGISTRY_FILE = "registry.json"
ENTRY_SESSION_ID = "session_id"
ENTRY_RUN_ID = "run_id"
ENTRY_CWD = "cwd"
ENTRY_STATE_DIR = "state_dir"
ENTRY_STATUS = "status"
ENTRY_STARTED_AT = "started_at"
ENTRY_HEARTBEAT = "last_heartbeat"
SEEDED_STATUS = "starting"  # gate_session_register seeds every session so; nothing writes "active"
HEARTBEAT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
UNPARSEABLE_REGISTRY = "{ this is not json"
WINDOW_SECONDS = 3 * 60 * 60
FRESH_AGE_SECONDS = 60
STALE_AGE_SECONDS = 2 * WINDOW_SECONDS
HEARTBEAT_SOURCE = "last_heartbeat"
RESUME_SOURCE = "resume_state.md"
WORKFLOW_SOURCE = "workflow_state.md"
EVERY_SOURCE = (HEARTBEAT_SOURCE, RESUME_SOURCE, WORKFLOW_SOURCE)
FIELD_SESSION_ID = "SESSION_ID"
FIELD_RUN_ID = "RUN_ID"
FIELD_MODE = "MODE"
FIELD_STATUS = "Status"
FIELD_PHASE = "Phase"
FIELD_ISSUE = "CURRENT_ISSUE"
FIELD_AWAITING = "AWAITING_USER"
FIELD_SPEC = "CURRENT_SPEC"
FIELD_TASK = "CURRENT_TASK"
IN_PROGRESS = "IN_PROGRESS"
NOT_STARTED = "NOT_STARTED"
COMPLETED = "COMPLETED"
DONE = "DONE"
PARKED = "PARKED"
HANDED_OFF = "HANDED_OFF"
IMPLEMENT = "IMPLEMENT"
FIX = "FIX"
MODE_LOOP = "ISSUE_LOOP"
MODE_SINGLE_ISSUE = "SINGLE_ISSUE"
CLAIMED_ISSUE = "7"
NONE = "none"
REAL_ESCALATION = "waiting on the operator to choose the release channel"
SPEC_NAME = "demo"
STATE_HEADER = "# State\n"
ACK_TEXT = "acknowledged\n"

# --- the hook payloads ------------------------------------------------------------------------------------------------
PAYLOAD_SESSION_ID = "session_id"
PAYLOAD_CWD = "cwd"
PAYLOAD_EVENT = "hook_event_name"
PAYLOAD_SOURCE = "source"
SESSION_START = "SessionStart"
STOP = "Stop"
STARTUP = "startup"

# --- the messages (design D5, D6) -------------------------------------------------------------------------------------
WRAPPER = "scripts/github_wrapper.py"
MERGE_FF = "merge --ff-only"
FOLLOW_COMMAND_RE = re.compile(
    r'git -C "(?P<checkout>[^"]+)" '
    r"(?P<move>merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/origin/main)"
)
UPDATE_SEARCH = 'python {wrapper} issue search "Framework update to {tag}" --kind issue'
ISSUE_SEARCH = "issue search"
REPORT_COMMENT = "{host}: cannot follow {tag}: {verdict}"
NOTHING_FORCED = "Nothing is forced"
FIVE_LINE = "five-line"
ALREADY_THERE = "already there"
DO_NOTHING = "do nothing"
BLOCKED_SENTENCE = "modified, staged or untracked here"
DIVERGED_SENTENCE = "HEAD is not an ancestor of"
STALE_HEAD = "FRAMEWORK STALE"
FRESHNESS_REFUSAL = "FRAMEWORK REVISION"
BLOCKED_NAME = "BLOCKED"
DIVERGED_NAME = "DIVERGED"

# --- what the recorder looks for --------------------------------------------------------------------------------------
REV_PARSE = "rev-parse"
CAT_FILE = "cat-file"
BATCH_OPTION = "--batch"
VERDICT_SUBCOMMANDS = frozenset({"merge-base", "diff"})
NETWORK_SUBCOMMANDS = frozenset({"fetch", "pull", "ls-remote"})
REMOTE = "remote"
REMOTE_UPDATE = "update"
MAX_STALE_PROCESSES = 3
GIT_OPTIONS_WITH_VALUE = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace"})
PROCESS_STARTERS = frozenset({"run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput"})

# --- the AST scan (design D9) -----------------------------------------------------------------------------------------
CLAUDE_DIR_LITERAL = ".claude"
NEW_HOOKLIB_NAMES = (
    "MARKER_FILENAME",
    "RELEASE_TAG_RE",
    "FrameworkStale",
    "release_tag_key",
    "marker_tag",
    "local_marker",
    "_git_bytes",
    "framework_stale",
    "framework_ack_key",
    "FOLLOW",
    "HOLD",
    "BLOCKED",
    "DIVERGED",
    "UNCHECKED",
    "BLOCKED_PATH_LIMIT",
    "FollowVerdict",
    "is_main_checkout",
    "framework_follow_verdict",
    "REGISTRY_FILENAME",
    "REGISTRY_HEARTBEAT",
    "REGISTRY_STATE_DIR",
    "REGISTRY_RUN_ID",
    "HEARTBEAT_FORMAT",
    "PARKED_PHASES",
    "LIVE_WINDOW_SECONDS",
    "declared_run_dir",
    "live_unparked_runs",
    "UPDATE_ISSUE_TITLE",
    "framework_follow_lines",
    "wrapper_text",
    "framework_stale_cached",
)


# =====================================================================================================================
# Files, markers and checkouts
# =====================================================================================================================


def write_text(path: Path, text: str) -> None:
    """Write `text` byte for byte: no newline translation, so a test decides every line ending itself."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding="utf-8"))


def marker_line(tag: str) -> str:
    """The marker's one line, `<sha> <YYYY-MM-DD> <release tag>` (requirements Glossary "Marker")."""
    return f"{MARKER_SHA} {MARKER_DATE} {tag}"


def marker_text(tag: str) -> str:
    return marker_line(tag=tag) + "\n"


def contract_text(contract: str) -> str:
    return contract + "\n"


def base_files(contract: str = CONTRACT_OLD, tag: Optional[str] = TAG_OLD) -> Dict[str, Optional[str]]:
    """The checkout's first commit: its contract, its marker naming `tag` (no marker for None), three plain files and
    a `.gitignore` for the agent state the tests write beside the work."""
    files: Dict[str, Optional[str]] = {
        GITIGNORE: IGNORED_STATE,
        CLAUDE_CONTRACT: contract_text(contract=contract),
        README: FILE_TEXT,
        GUIDE: FILE_TEXT,
        NOTES: FILE_TEXT,
    }
    if tag is not None:
        files[CLAUDE_MARKER] = marker_text(tag=tag)
    return files


def tag_release(tag: str = TAG_NEW) -> Dict[str, Optional[str]]:
    """A release that names a newer tag and adds a rule; its contract is the checkout's."""
    return {CLAUDE_MARKER: marker_text(tag=tag), FOLLOW_RULE: RELEASED_TEXT}


def contract_release() -> Dict[str, Optional[str]]:
    """A release that also changes CONTRACT_VERSION: a contract change (design D2)."""
    return {**tag_release(), CLAUDE_CONTRACT: contract_text(contract=CONTRACT_NEW)}


class Checkout:
    """A main checkout (`.git` is a directory). Every git call carries the identity options and an empty hooks
    directory, as `test_stop_gates.Freshness` does: a machine-wide hook must not run against a throwaway fixture."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.no_hooks = root.parent / f"{root.name}-no-hooks"

    def git(self, *args: str) -> str:
        completed = subprocess.run(
            [GIT, "-C", str(self.root), *IDENTITY, "-c", f"core.hooksPath={self.no_hooks.as_posix()}", *args],
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
        assert completed.returncode == 0, (
            f"git {' '.join(args)} exited {completed.returncode}: {completed.stdout}{completed.stderr}"
        )
        return completed.stdout

    def init(self) -> Checkout:
        assert shutil.which(GIT) is not None, GIT_REQUIRED
        self.root.mkdir(parents=True)
        self.no_hooks.mkdir(exist_ok=True)
        self.git("init", "-q", "-b", TRUNK)
        # The repository's own config, so hooklib's git calls and the printed move see it too.
        for name, value in (*REPOSITORY_CONFIG, ("core.hooksPath", self.no_hooks.as_posix())):
            self.git("config", name, value)
        return self

    def write(self, files: Mapping[str, Optional[str]]) -> None:
        """Write each file of `files` in the working tree; None deletes it."""
        for relative, text in files.items():
            path = self.root / relative
            if text is None:
                path.unlink()
            else:
                write_text(path=path, text=text)

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.head()

    def head(self) -> str:
        return self.git("rev-parse", "HEAD").strip()

    def trunk(self) -> str:
        return self.git("rev-parse", TRUNK_FULL_REF).strip()

    def publish(self, remote: str = ORIGIN) -> None:
        """Stand in for a fetch: the tracking ref is what the freshness check reads."""
        self.git("update-ref", f"refs/remotes/{remote}/{TRUNK}", "HEAD")

    def reset(self, sha: str) -> None:
        self.git("reset", "-q", "--hard", sha)


def released_checkout(
    root: Path, base: Mapping[str, Optional[str]], releases: Mapping[str, Mapping[str, Optional[str]]]
) -> Checkout:
    """A checkout at a commit holding `base` and, per remote, a trunk one commit ahead of it holding that remote's
    release. The checkout itself stays at the base commit, strictly behind every trunk."""
    checkout = Checkout(root=root).init()
    checkout.write(files=base)
    base_sha = checkout.commit(message="checkout")
    for remote, files in releases.items():
        checkout.reset(sha=base_sha)
        checkout.write(files=files)
        checkout.commit(message=f"release on {remote}")
        checkout.publish(remote=remote)
    checkout.reset(sha=base_sha)
    return checkout


def stale_of(checkout: Checkout, host: lib.Host = lib.CLAUDE) -> Optional[lib.FrameworkStale]:
    """`framework_stale` of the checkout, its CONTRACT_VERSION read as the gates read it."""
    return lib.framework_stale(
        project_dir=checkout.root,
        local_version=lib.contract_version(project_dir=checkout.root, host=host),
        host=host,
    )


@dataclass(frozen=True)
class StaleCase:
    """A checkout behind one release, and what the freshness check answers for it."""

    name: str
    base: Mapping[str, Optional[str]]
    release: Mapping[str, Optional[str]]
    expected: Optional[Mapping[str, object]]  # the FrameworkStale fields that are checked; None: not stale
    edit: Mapping[str, Optional[str]] = field(default_factory=dict)  # the working tree, edited after the checkout


def judge(case: StaleCase, root: Path) -> object:
    checkout = released_checkout(root=root, base=case.base, releases={ORIGIN: case.release})
    checkout.write(files=case.edit)
    return stale_of(checkout=checkout)


def assert_stale_fields(stale: object, expected: Optional[Mapping[str, object]]) -> None:
    if expected is None:
        assert stale is None, f"the checkout is not stale, yet the check answered {stale!r}"
        return
    assert isinstance(stale, lib.FrameworkStale), f"the checkout is stale, yet the check answered {stale!r}"
    assert {name: getattr(stale, name) for name in expected} == dict(expected)


# =====================================================================================================================
# The recorder: every process hooklib starts
# =====================================================================================================================


def as_text(value: object) -> str:
    if isinstance(value, bytes):
        return value.decode(encoding="utf-8", errors="replace")
    return value if isinstance(value, str) else ""


def git_subcommand(argv: Sequence[str]) -> str:
    """The git subcommand of an argv: the first word after `git` that is neither an option nor an option's value."""
    words = iter(argv[1:])
    for word in words:
        if word in GIT_OPTIONS_WITH_VALUE:
            next(words, "")
        elif not word.startswith("-"):
            return word
    return ""


@dataclass(frozen=True)
class RecordedCall:
    argv: Tuple[str, ...]
    stdin: str

    @property
    def subcommand(self) -> str:
        return git_subcommand(argv=self.argv)

    @property
    def reaches_the_network(self) -> bool:
        return self.subcommand in NETWORK_SUBCOMMANDS or (self.subcommand == REMOTE and REMOTE_UPDATE in self.argv)


class GitRecorder:
    """Takes the place of the `subprocess` module inside hooklib (design § Testing Strategy). Each function that
    starts a process is recorded and then called for real; every other name is the module's own, so hooklib's
    `except subprocess.SubprocessError` still matches."""

    def __init__(self) -> None:
        self.calls: List[RecordedCall] = []

    def record(self, args: Tuple[Any, ...], kwargs: Mapping[str, Any]) -> None:
        command = args[0] if args else kwargs.get("args", ())
        words = command.split() if isinstance(command, str) else [str(word) for word in command]
        self.calls.append(RecordedCall(argv=tuple(words), stdin=as_text(value=kwargs.get("input"))))

    def __getattr__(self, name: str) -> Any:
        real = getattr(subprocess, name)
        if name not in PROCESS_STARTERS:
            return real

        def recording(*args: Any, **kwargs: Any) -> Any:
            self.record(args=args, kwargs=kwargs)
            return real(*args, **kwargs)

        return recording

    def subcommands(self) -> List[str]:
        return [call.subcommand for call in self.calls]


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> GitRecorder:
    recording = GitRecorder()
    monkeypatch.setattr(lib, "subprocess", recording)
    return recording


# =====================================================================================================================
# Agent state: the registries, the run directories and the single-run spec state (design D4)
# =====================================================================================================================


def resume_fields(session: str) -> Dict[str, str]:
    """A run that claimed work: `Status: IN_PROGRESS` under a loop MODE."""
    return {
        FIELD_SESSION_ID: session,
        FIELD_RUN_ID: session[:8],
        FIELD_MODE: MODE_LOOP,
        FIELD_STATUS: IN_PROGRESS,
        FIELD_PHASE: FIX,
        FIELD_ISSUE: CLAIMED_ISSUE,
        FIELD_AWAITING: NONE,
    }


def seeded_workflow_fields(session: str) -> Dict[str, str]:
    """The workflow_state.md `gate_session_register` seeds for every session."""
    return {
        FIELD_SESSION_ID: session,
        FIELD_RUN_ID: session[:8],
        FIELD_SPEC: "",
        FIELD_PHASE: NOT_STARTED,
        FIELD_STATUS: NOT_STARTED,
        FIELD_TASK: NONE,
    }


def spec_state_fields(session: Optional[str]) -> Dict[str, str]:
    """A single-run spec state at work; with no SESSION_ID line for None."""
    named = {FIELD_SESSION_ID: session} if session is not None else {}
    return {**named, FIELD_SPEC: SPEC_NAME, FIELD_PHASE: IMPLEMENT, FIELD_STATUS: IN_PROGRESS}


class StateTree:
    """The agent state of one clone, every modification time and heartbeat set relative to `now`."""

    def __init__(self, root: Path, now: float) -> None:
        self.root = root
        self.now = now

    def stamp(self, fresh: bool) -> float:
        return self.now - (FRESH_AGE_SECONDS if fresh else STALE_AGE_SECONDS)

    def orchestrator(self, host: lib.Host) -> Path:
        return self.root / host.config_dir / AGENT_STATE / lib.ORCHESTRATOR_DIRNAME

    def register(self, host: lib.Host, session: str, heartbeat_fresh: bool) -> Path:
        """An entry as `gate_session_register._upsert_registry` writes it; -> the run directory it declares."""
        registry = self.orchestrator(host=host) / REGISTRY_FILE
        entries = json.loads(registry.read_text(encoding="utf-8")) if registry.is_file() else {}
        heartbeat = time.strftime(HEARTBEAT_FORMAT, time.gmtime(self.stamp(fresh=heartbeat_fresh)))
        run8 = session[:8]
        entries[session] = {
            ENTRY_SESSION_ID: session,
            ENTRY_RUN_ID: run8,
            ENTRY_CWD: self.root.as_posix(),
            ENTRY_STATE_DIR: f"{RUNS}/{run8}/",
            ENTRY_STATUS: SEEDED_STATUS,
            ENTRY_STARTED_AT: heartbeat,
            ENTRY_HEARTBEAT: heartbeat,
        }
        write_text(path=registry, text=json.dumps(obj=entries, indent=2))
        return self.orchestrator(host=host) / RUNS / run8

    def state(self, path: Path, fields: Mapping[str, str], fresh: bool) -> None:
        write_text(path=path, text=STATE_HEADER + "".join(f"{name}: {value}\n" for name, value in fields.items()))
        stamp = self.stamp(fresh=fresh)
        os.utime(path=path, times=(stamp, stamp))


def seed_own_run(tree: StateTree) -> Path:
    """The current session's own run: registered on the Claude host, working, every sign of life fresh."""
    run_dir = tree.register(host=lib.CLAUDE, session=SID, heartbeat_fresh=True)
    tree.state(path=run_dir / lib.RESUME_FILENAME, fields=resume_fields(session=SID), fresh=True)
    tree.state(path=run_dir / lib.STATE_FILENAME, fields=seeded_workflow_fields(session=SID), fresh=True)
    return run_dir


@dataclass(frozen=True)
class HoldCase:
    """A case of § Correctness Properties AC-3.2 to AC-3.5. The other run's registry entry is the one the seed writes
    (`status: starting`), its resume_state.md is working and its workflow_state.md is the seeded one, unless a field
    names otherwise; a field the case names is written to resume_state.md."""

    name: str
    expected: Tuple[str, ...]
    other: bool = True  # another session's run is registered
    other_host: lib.Host = lib.CLAUDE  # whose registry holds it
    resume: Optional[Mapping[str, str]] = field(default_factory=dict)  # None: no resume_state.md
    workflow: Mapping[str, str] = field(default_factory=dict)
    fresh: Tuple[str, ...] = EVERY_SOURCE  # its signs of life inside the window
    registry_text: Optional[str] = None  # the raw text of the Claude registry, written last
    spec_state: Optional[Mapping[str, str]] = None  # the single-run spec state's fields; None: no file
    spec_host: lib.Host = lib.CLAUDE
    spec_fresh: bool = True


LIVE_OTHER_RUN = HoldCase(name="working-resume-beside-the-seeded-workflow", expected=(OTHER_RUN8,))
HOLD_CASES = (
    HoldCase(name="fresh-heartbeat-only", expected=(OTHER_RUN8,), fresh=(HEARTBEAT_SOURCE,)),
    HoldCase(name="fresh-resume-state-only", expected=(OTHER_RUN8,), fresh=(RESUME_SOURCE,)),
    HoldCase(name="fresh-workflow-state-only", expected=(OTHER_RUN8,), fresh=(WORKFLOW_SOURCE,)),
    LIVE_OTHER_RUN,
    HoldCase(
        name="loop-mode-handed-off", expected=(OTHER_RUN8,), resume={FIELD_MODE: MODE_LOOP, FIELD_PHASE: HANDED_OFF}
    ),
    HoldCase(name="in-the-other-hosts-registry", expected=(OTHER_RUN8,), other_host=lib.KIRO),
    HoldCase(
        name="spec-run-working-in-its-workflow-state",
        expected=(OTHER_RUN8,),
        resume={FIELD_STATUS: NOT_STARTED, FIELD_PHASE: NOT_STARTED},
        workflow={FIELD_STATUS: IN_PROGRESS, FIELD_PHASE: IMPLEMENT},
    ),
    HoldCase(name="every-sign-outside-the-window", expected=(), fresh=()),
    HoldCase(name="status-not-started", expected=(), resume={FIELD_STATUS: NOT_STARTED}),
    HoldCase(name="phase-done", expected=(), resume={FIELD_PHASE: DONE}),
    HoldCase(name="status-completed", expected=(), resume={FIELD_STATUS: COMPLETED}),
    HoldCase(
        name="single-issue-handed-off", expected=(), resume={FIELD_MODE: MODE_SINGLE_ISSUE, FIELD_PHASE: HANDED_OFF}
    ),
    HoldCase(name="substantive-awaiting-user", expected=(), resume={FIELD_AWAITING: REAL_ESCALATION}),
    HoldCase(name="parked-in-resume-state", expected=(), resume={FIELD_PHASE: PARKED}),
    HoldCase(name="parked-in-workflow-state", expected=(), workflow={FIELD_PHASE: PARKED}),
    HoldCase(
        name="spec-run-completed-in-its-workflow-state",
        expected=(),
        resume={FIELD_STATUS: NOT_STARTED, FIELD_PHASE: NOT_STARTED},
        workflow={FIELD_STATUS: COMPLETED, FIELD_PHASE: IMPLEMENT},
    ),
    HoldCase(
        name="no-resume-state-beside-a-working-workflow",
        expected=(),
        resume=None,
        workflow={FIELD_STATUS: IN_PROGRESS, FIELD_PHASE: IMPLEMENT},
    ),
    HoldCase(name="the-current-sessions-own-entry-only", expected=(), other=False),
    HoldCase(name="unparseable-registry", expected=(), registry_text=UNPARSEABLE_REGISTRY),
    HoldCase(
        name="spec-state-of-another-session",
        expected=(SPEC_RUN,),
        other=False,
        spec_state=spec_state_fields(session=OTHER_SID),
    ),
    HoldCase(
        name="spec-state-without-session-id",
        expected=(SPEC_RUN,),
        other=False,
        spec_state=spec_state_fields(session=None),
    ),
    HoldCase(
        name="spec-state-on-the-other-host",
        expected=(SPEC_RUN,),
        other=False,
        spec_state=spec_state_fields(session=OTHER_SID),
        spec_host=lib.KIRO,
    ),
    HoldCase(name="spec-state-of-this-session", expected=(), other=False, spec_state=spec_state_fields(session=SID)),
    HoldCase(
        name="spec-state-completed",
        expected=(),
        other=False,
        spec_state={**spec_state_fields(session=OTHER_SID), FIELD_STATUS: COMPLETED},
    ),
    HoldCase(
        name="spec-state-parked",
        expected=(),
        other=False,
        spec_state={**spec_state_fields(session=OTHER_SID), FIELD_PHASE: PARKED},
    ),
    HoldCase(
        name="spec-state-outside-the-window",
        expected=(),
        other=False,
        spec_state=spec_state_fields(session=OTHER_SID),
        spec_fresh=False,
    ),
)


def seed_hold_case(tree: StateTree, case: HoldCase) -> None:
    seed_own_run(tree=tree)
    if case.other:
        run_dir = tree.register(host=case.other_host, session=OTHER_SID, heartbeat_fresh=HEARTBEAT_SOURCE in case.fresh)
        if case.resume is not None:
            tree.state(
                path=run_dir / lib.RESUME_FILENAME,
                fields={**resume_fields(session=OTHER_SID), **case.resume},
                fresh=RESUME_SOURCE in case.fresh,
            )
        tree.state(
            path=run_dir / lib.STATE_FILENAME,
            fields={**seeded_workflow_fields(session=OTHER_SID), **case.workflow},
            fresh=WORKFLOW_SOURCE in case.fresh,
        )
    if case.registry_text is not None:
        write_text(path=tree.orchestrator(host=lib.CLAUDE) / REGISTRY_FILE, text=case.registry_text)
    if case.spec_state is not None:
        spec_state = tree.root / case.spec_host.config_dir / AGENT_STATE / lib.SINGLETON_DIRNAME / lib.STATE_FILENAME
        tree.state(path=spec_state, fields=case.spec_state, fresh=case.spec_fresh)


def hook_context(root: Path, event: str) -> lib.Context:
    payload: Dict[str, str] = {PAYLOAD_SESSION_ID: SID, PAYLOAD_CWD: root.as_posix(), PAYLOAD_EVENT: event}
    if event == SESSION_START:
        payload[PAYLOAD_SOURCE] = STARTUP
    return lib.Context(
        payload=lib.Payload.parse(text=json.dumps(obj=payload)),
        host=lib.CLAUDE,
        environ={},
        hooks_dir=HOOKS_DIR,
        cwd=root,
    )


@pytest.fixture(scope="module")
def contract_change_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """One checkout behind a contract-change release; each case of the HOLD row works on a copy of it."""
    root = tmp_path_factory.mktemp(basename="hold") / "template"
    return released_checkout(root=root, base=base_files(), releases={ORIGIN: contract_release()}).root


# =====================================================================================================================
# AC-1.1 to AC-1.5 — the stale signal (design D1)
# =====================================================================================================================

NEWER_TAG_CASES = (
    StaleCase(
        name="equal-contracts",
        base=base_files(),
        release=tag_release(),
        expected={TRUNK_TAG: TAG_NEW, LOCAL_TAG: TAG_OLD, TRUNK_CONTRACT: CONTRACT_OLD, LOCAL_CONTRACT: CONTRACT_OLD},
    ),
    StaleCase(
        name="older-trunk-contract",
        base=base_files(contract=CONTRACT_LATER),
        release={**tag_release(), CLAUDE_CONTRACT: contract_text(contract=CONTRACT_NEW)},
        expected={TRUNK_TAG: TAG_NEW, LOCAL_TAG: TAG_OLD, TRUNK_CONTRACT: CONTRACT_NEW, LOCAL_CONTRACT: CONTRACT_LATER},
    ),
    StaleCase(
        name="working-tree-marker-older-than-head",
        base=base_files(tag=TAG_NEW),
        release={README: RELEASED_TEXT},
        edit={CLAUDE_MARKER: marker_text(tag=TAG_OLD)},
        expected={TRUNK_TAG: TAG_NEW, LOCAL_TAG: TAG_OLD},
    ),
    StaleCase(
        name="working-tree-marker-at-the-trunk-tag",
        base=base_files(),
        release=tag_release(),
        edit={CLAUDE_MARKER: marker_text(tag=TAG_NEW)},
        expected=None,
    ),
)


@pytest.mark.parametrize("case", NEWER_TAG_CASES, ids=[case.name for case in NEWER_TAG_CASES])
def test_a_newer_trunk_tag_is_stale_whatever_the_contract(case: StaleCase, tmp_path: Path) -> None:
    """AC-1.1: a newer trunk tag is stale with equal contracts and with an older trunk contract; the checkout's
    marker as edited on disk, not as committed, is what is compared."""
    assert hasattr(lib, "FrameworkStale")
    assert hasattr(lib, "local_marker")
    root = tmp_path / "machine"
    stale = judge(case=case, root=root)
    edited = case.edit.get(CLAUDE_MARKER)
    if edited is not None:
        assert lib.local_marker(project_dir=root, host=lib.CLAUDE) == edited.strip(), "the working tree is read"
    assert_stale_fields(stale=stale, expected=case.expected)


def grid_tag(year: int, month: int, day: int, counter: Optional[int]) -> str:
    day_tag = f"v{year:04d}.{month:02d}.{day:02d}"
    return day_tag if counter is None else f"{day_tag}.{counter}"


def key_of(tag: str) -> Tuple[int, int, int, int]:
    key = lib.release_tag_key(tag=tag)
    assert key is not None, f"{tag} is a release tag"
    return key


def test_release_tags_order_as_integer_tuples(tmp_path: Path) -> None:
    """AC-1.2: over a grid of tags, `release_tag_key` is the (year, month, day, N) integer tuple, N = 0 when absent,
    and orders every pair as those tuples do — the grid holds a pair whose string order is the reverse. A
    `v2026.12.21` checkout and a `v2026.12.21.0` trunk are not stale."""
    assert hasattr(lib, "release_tag_key")
    grid = {
        grid_tag(year=year, month=month, day=day, counter=counter): (year, month, day, counter or 0)
        for year in GRID_YEARS
        for month in GRID_MONTHS
        for day in GRID_DAYS
        for counter in GRID_COUNTERS
    }
    assert TAG_NEW in grid and TAG_OLD in grid and TAG_NEW < TAG_OLD, "string order reverses this pair"
    assert {tag: lib.release_tag_key(tag=tag) for tag in grid} == grid
    misordered = [(a, b) for a in grid for b in grid if (key_of(tag=a) < key_of(tag=b)) != (grid[a] < grid[b])]
    assert misordered == []
    assert key_of(tag=TAG_NEW) > key_of(tag=TAG_OLD)
    unnumbered = StaleCase(
        name="unnumbered-checkout-zero-trunk",
        base=base_files(tag=TAG_UNNUMBERED),
        release=tag_release(tag=TAG_ZERO),
        expected=None,
    )
    assert_stale_fields(stale=judge(case=unnumbered, root=tmp_path / "machine"), expected=unnumbered.expected)


TAGLESS_CASES = (
    StaleCase(
        name="missing-checkout-marker",
        base=base_files(tag=None),
        release=tag_release(),
        expected={TRUNK_TAG: TAG_NEW, LOCAL_TAG: ""},
    ),
    StaleCase(
        name="tagless-checkout-marker",
        base={**base_files(tag=None), CLAUDE_MARKER: TAGLESS_MARKER},
        release=tag_release(),
        expected={TRUNK_TAG: TAG_NEW, LOCAL_TAG: ""},
    ),
    StaleCase(
        name="bad-trunk-tag-with-an-equal-contract",
        base=base_files(),
        release={CLAUDE_MARKER: BAD_TRUNK_MARKER, FOLLOW_RULE: RELEASED_TEXT},
        expected=None,
    ),
    StaleCase(
        name="bad-trunk-tag-with-a-newer-contract",
        base=base_files(),
        release={CLAUDE_MARKER: BAD_TRUNK_MARKER, CLAUDE_CONTRACT: contract_text(contract=CONTRACT_NEW)},
        expected={TRUNK_TAG: "", LOCAL_TAG: TAG_OLD, TRUNK_CONTRACT: CONTRACT_NEW},
    ),
)


@pytest.mark.parametrize("case", TAGLESS_CASES, ids=[case.name for case in TAGLESS_CASES])
def test_a_missing_or_tagless_marker_is_older_and_a_bad_trunk_tag_is_ignored(case: StaleCase, tmp_path: Path) -> None:
    """AC-1.3: a missing and a tagless checkout marker are older than a tagged trunk; a trunk marker reading
    `sha 2026-12-21 latest` is ignored, so that trunk is judged by its contract only."""
    assert hasattr(lib, "marker_tag")
    assert hasattr(lib, "FrameworkStale")
    assert lib.marker_tag(line=marker_line(tag=TAG_OLD)) == TAG_OLD
    misread = {line: lib.marker_tag(line=line) for line in (TAGLESS_MARKER.strip(), "")}
    misread.update({bad: lib.marker_tag(line=marker_line(tag=bad)) for bad in NOT_RELEASE_TAGS})
    assert {line: tag for line, tag in misread.items() if tag} == {}, "a third field that is no release tag reads as ''"
    assert_stale_fields(stale=judge(case=case, root=tmp_path / "machine"), expected=case.expected)


@dataclass(frozen=True)
class BatchCase:
    name: str
    alpha_tag: str  # the tag of the CRLF marker on the first remote, whose CONTRACT_VERSION has two lines
    ref: str
    tag: str
    contract: str


BATCH_CASES = (
    BatchCase(
        name="greatest-tag-on-the-second-remote",
        alpha_tag=TAG_CRLF_LOW,
        ref=f"{BETA}/{TRUNK}",
        tag=TAG_NEW,
        contract=CONTRACT_NEW,
    ),
    BatchCase(
        name="greatest-tag-in-the-crlf-blob",
        alpha_tag=TAG_CRLF_HIGH,
        ref=f"{ALPHA}/{TRUNK}",
        tag=TAG_CRLF_HIGH,
        contract=CONTRACT_TWO_LINES_FIRST,
    ),
)


@pytest.mark.parametrize("case", BATCH_CASES, ids=[case.name for case in BATCH_CASES])
def test_one_batch_reads_marker_and_contract_by_size(case: BatchCase, tmp_path: Path, recorder: GitRecorder) -> None:
    """AC-1.4: one `cat-file --batch` whose input names both objects of every trunk ref. A CRLF marker blob and a
    two-line CONTRACT_VERSION blob on the first of two remotes shift no answer: the result is the ref, tag and
    contract of the remote with the greatest tag."""
    assert hasattr(lib, "FrameworkStale")
    releases = {
        ALPHA: {
            CLAUDE_MARKER: marker_line(tag=case.alpha_tag) + CRLF,
            CLAUDE_CONTRACT: CONTRACT_TWO_LINES,
        },
        BETA: {CLAUDE_MARKER: marker_text(tag=TAG_NEW), CLAUDE_CONTRACT: contract_text(contract=CONTRACT_NEW)},
    }
    checkout = released_checkout(root=tmp_path / "machine", base=base_files(), releases=releases)
    stale = stale_of(checkout=checkout)
    batches = [
        call
        for call in recorder.calls
        if call.subcommand == CAT_FILE
        and any(word == BATCH_OPTION or word.startswith(BATCH_OPTION + "=") for word in call.argv)
    ]
    assert len(batches) == 1, f"one batch call, not {[call.argv for call in batches]}"
    names = {
        f"refs/remotes/{remote}/{TRUNK}:{path}" for remote in (ALPHA, BETA) for path in (CLAUDE_CONTRACT, CLAUDE_MARKER)
    }
    assert names - set(batches[0].stdin.splitlines()) == set(), "both object names of every ref go to the one batch"
    assert isinstance(stale, lib.FrameworkStale)
    assert (stale.ref, stale.trunk_tag, stale.trunk_contract) == (case.ref, case.tag, case.contract)


def test_the_stale_value_names_ref_tags_contracts_and_the_change(tmp_path: Path) -> None:
    """AC-1.5: `FrameworkStale` is a tuple subclass with `_fields`, the ref and the trunk's contract in today's two
    positions, and every field of a stale answer holds what the checkout and the trunk carry."""
    assert hasattr(lib, "FrameworkStale")
    assert issubclass(lib.FrameworkStale, tuple)
    assert lib.FrameworkStale._fields == STALE_FIELDS
    checkout = released_checkout(root=tmp_path / "machine", base=base_files(), releases={ORIGIN: contract_release()})
    stale = stale_of(checkout=checkout)
    assert isinstance(stale, lib.FrameworkStale)
    assert type(stale) is lib.FrameworkStale
    assert stale == lib.FrameworkStale(
        ref=TRUNK_REF,
        trunk_contract=CONTRACT_NEW,
        local_contract=CONTRACT_OLD,
        trunk_tag=TAG_NEW,
        local_tag=TAG_OLD,
        contract_change=True,
    )
    assert (stale[0], stale[1]) == (TRUNK_REF, CONTRACT_NEW)


# =====================================================================================================================
# AC-2.1, AC-3.1 to AC-3.5, AC-4.1 to AC-4.4 — the verdict and its report (design D2 to D7)
# =====================================================================================================================


def test_follow_when_strictly_behind_and_touched_paths_clean(tmp_path: Path) -> None:
    """AC-2.1: strictly behind, with a modified and a staged path the release does not touch, the verdict is FOLLOW;
    the printed command, run as an argv, exits 0 and both changes remain (design D5)."""
    assert hasattr(lib, "framework_follow_verdict")
    assert hasattr(lib, "framework_follow_lines")
    assert hasattr(lib, "FOLLOW")
    root = tmp_path / "machine"
    checkout = released_checkout(root=root, base=base_files(), releases={ORIGIN: tag_release()})
    checkout.write(files={README: LOCAL_EDIT, NOTES: STAGED_EDIT})
    checkout.git("add", "--", NOTES)
    stale = stale_of(checkout=checkout)
    assert stale is not None
    verdict = lib.framework_follow_verdict(project_dir=root, stale=stale, session=SID)
    assert verdict.verdict == lib.FOLLOW
    lines = lib.framework_follow_lines(project_dir=root, stale=stale, verdict=verdict, host=lib.CLAUDE, wrapper=WRAPPER)
    commands = [line.strip() for line in "\n".join(lines).splitlines() if MERGE_FF in line]
    assert len(commands) == 1, f"one printed move, not {commands}"
    printed = FOLLOW_COMMAND_RE.fullmatch(commands[0])
    assert printed is not None, f"the printed move has design D5's form: {commands[0]!r}"
    assert Path(printed.group("checkout")).resolve() == root.resolve()
    moved = subprocess.run(
        [GIT, "-C", printed.group("checkout"), *printed.group("move").split()],
        capture_output=True,
        text=True,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert moved.returncode == 0, f"the printed move refused: {moved.stdout}{moved.stderr}"
    assert checkout.head() == checkout.trunk(), "the checkout is at the trunk"
    assert (root / README).read_bytes() == LOCAL_EDIT.encode(encoding="utf-8"), "the modified path remains"
    assert checkout.git("diff", "--cached", "--name-only").split() == [NOTES], "the staged path remains staged"
    assert (root / FOLLOW_RULE).read_bytes() == RELEASED_TEXT.encode(encoding="utf-8")


CONTRACT_CHANGE_CASES = (
    StaleCase(
        name="equal-contracts",
        base=base_files(),
        release=tag_release(),
        expected={CONTRACT_CHANGE: False, TRUNK_CONTRACT: CONTRACT_OLD},
    ),
    StaleCase(
        name="trunk-contract-newer",
        base=base_files(),
        release=contract_release(),
        expected={CONTRACT_CHANGE: True, TRUNK_CONTRACT: CONTRACT_NEW},
    ),
    StaleCase(
        name="trunk-contract-older",
        base=base_files(contract=CONTRACT_LATER),
        release={**tag_release(), CLAUDE_CONTRACT: contract_text(contract=CONTRACT_NEW)},
        expected={CONTRACT_CHANGE: True, TRUNK_CONTRACT: CONTRACT_NEW},
    ),
    StaleCase(
        name="trunk-without-the-file",
        base=base_files(),
        release={**tag_release(), CLAUDE_CONTRACT: None},
        expected={CONTRACT_CHANGE: False, TRUNK_CONTRACT: ""},
    ),
)


@pytest.mark.parametrize("case", CONTRACT_CHANGE_CASES, ids=[case.name for case in CONTRACT_CHANGE_CASES])
def test_a_contract_change_is_a_differing_contract_version(case: StaleCase, tmp_path: Path) -> None:
    """AC-3.1: equal contracts are no change, a differing trunk contract is one, and a trunk without the file has no
    contract to change."""
    assert hasattr(lib, "FrameworkStale")
    assert_stale_fields(stale=judge(case=case, root=tmp_path / "machine"), expected=case.expected)


@pytest.mark.parametrize("case", HOLD_CASES, ids=[case.name for case in HOLD_CASES])
def test_hold_while_another_run_is_live_and_unparked(
    case: HoldCase, contract_change_template: Path, tmp_path: Path
) -> None:
    """AC-3.2 to AC-3.5: `live_unparked_runs` names exactly the case's runs; under a contract change the verdict is
    HOLD naming them, else FOLLOW; a release that is no contract change follows beside a live run."""
    assert hasattr(lib, "live_unparked_runs")
    assert hasattr(lib, "LIVE_WINDOW_SECONDS")
    assert hasattr(lib, "framework_follow_verdict")
    assert hasattr(lib, "FrameworkStale")
    assert hasattr(lib, "HOLD")
    assert hasattr(lib, "FOLLOW")
    assert lib.LIVE_WINDOW_SECONDS == WINDOW_SECONDS
    root = tmp_path / "clone"
    shutil.copytree(src=contract_change_template, dst=root)
    now = time.time()
    seed_hold_case(tree=StateTree(root=root, now=now), case=case)
    assert lib.live_unparked_runs(project_dir=root, session=SID, now=now) == case.expected
    change = lib.FrameworkStale(
        ref=TRUNK_REF,
        trunk_contract=CONTRACT_NEW,
        local_contract=CONTRACT_OLD,
        trunk_tag=TAG_NEW,
        local_tag=TAG_OLD,
        contract_change=True,
    )
    verdict = lib.framework_follow_verdict(project_dir=root, stale=change, session=SID)
    if not case.expected:
        assert verdict.verdict == lib.FOLLOW
        return
    assert (verdict.verdict, verdict.runs) == (lib.HOLD, case.expected)
    plain = lib.framework_follow_verdict(project_dir=root, stale=change._replace(contract_change=False), session=SID)
    assert plain.verdict == lib.FOLLOW, "a release that is no contract change follows beside a live run"


@pytest.mark.parametrize("dirty_touched_path", (False, True), ids=("clean", "dirty-touched-path"))
def test_diverged_when_head_is_not_an_ancestor(dirty_touched_path: bool, tmp_path: Path) -> None:
    """AC-4.1: a local commit gives DIVERGED, even with a dirty touched path."""
    assert hasattr(lib, "framework_follow_verdict")
    assert hasattr(lib, "DIVERGED")
    checkout = released_checkout(root=tmp_path / "machine", base=base_files(), releases={ORIGIN: tag_release()})
    checkout.write(files={LOCAL_WORK: LOCAL_EDIT})
    checkout.commit(message="local work")
    if dirty_touched_path:
        checkout.write(files={FOLLOW_RULE: LOCAL_EDIT})
    stale = stale_of(checkout=checkout)
    assert stale is not None
    assert lib.framework_follow_verdict(project_dir=checkout.root, stale=stale, session=SID).verdict == lib.DIVERGED


class BlockedFixture(Protocol):
    """A case of the AC-4.2 row: -> the checkout, the paths the verdict must name, and how many more exist."""

    def __call__(self, root: Path) -> Tuple[Checkout, Tuple[str, ...], int]: ...


def guide_released(root: Path) -> Checkout:
    release = {CLAUDE_MARKER: marker_text(tag=TAG_NEW), GUIDE: RELEASED_TEXT}
    return released_checkout(root=root, base=base_files(), releases={ORIGIN: release})


def blocked_by_a_modified_path(root: Path) -> Tuple[Checkout, Tuple[str, ...], int]:
    checkout = guide_released(root=root)
    checkout.write(files={GUIDE: LOCAL_EDIT})
    return checkout, (GUIDE,), 0


def blocked_by_a_staged_path(root: Path) -> Tuple[Checkout, Tuple[str, ...], int]:
    checkout = guide_released(root=root)
    checkout.write(files={GUIDE: STAGED_EDIT})
    checkout.git("add", "--", GUIDE)
    return checkout, (GUIDE,), 0


def blocked_by_a_deleted_path(root: Path) -> Tuple[Checkout, Tuple[str, ...], int]:
    checkout = guide_released(root=root)
    checkout.write(files={GUIDE: None})
    return checkout, (GUIDE,), 0


def blocked_by_an_untracked_path(root: Path) -> Tuple[Checkout, Tuple[str, ...], int]:
    checkout = released_checkout(root=root, base=base_files(), releases={ORIGIN: tag_release()})
    checkout.write(files={FOLLOW_RULE: LOCAL_EDIT})
    return checkout, (FOLLOW_RULE,), 0


def blocked_by_the_old_path_of_a_rename(root: Path) -> Tuple[Checkout, Tuple[str, ...], int]:
    release = {CLAUDE_MARKER: marker_text(tag=TAG_NEW), OLD_NAME: None, NEW_NAME: FILE_TEXT}
    checkout = released_checkout(root=root, base={**base_files(), OLD_NAME: FILE_TEXT}, releases={ORIGIN: release})
    checkout.write(files={OLD_NAME: LOCAL_EDIT})
    return checkout, (OLD_NAME,), 0


def blocked_beyond_the_path_limit(root: Path) -> Tuple[Checkout, Tuple[str, ...], int]:
    limit = lib.BLOCKED_PATH_LIMIT
    names = [BATCH_FILE.format(index=index) for index in range(limit + BEYOND_THE_LIMIT)]
    release: Dict[str, Optional[str]] = {CLAUDE_MARKER: marker_text(tag=TAG_NEW)}
    release.update(dict.fromkeys(names, RELEASED_TEXT))
    checkout = released_checkout(root=root, base=base_files(), releases={ORIGIN: release})
    checkout.write(files=dict.fromkeys(names, LOCAL_EDIT))
    return checkout, tuple(sorted(names)[:limit]), BEYOND_THE_LIMIT


BLOCKED_FIXTURES: Dict[str, BlockedFixture] = {
    "modified": blocked_by_a_modified_path,
    "staged": blocked_by_a_staged_path,
    "deleted": blocked_by_a_deleted_path,
    "untracked": blocked_by_an_untracked_path,
    "old-path-of-a-trunk-rename": blocked_by_the_old_path_of_a_rename,
    "beyond-the-path-limit": blocked_beyond_the_path_limit,
}


@pytest.mark.parametrize("case", list(BLOCKED_FIXTURES))
def test_blocked_names_each_changed_touched_path(case: str, tmp_path: Path) -> None:
    """AC-4.2: a modified, a staged, a deleted and an untracked touched path each give BLOCKED naming it, as does
    the modified old path of a trunk rename; more than BLOCKED_PATH_LIMIT give that many and `more`. A changed path
    the fast-forward does not touch is never named."""
    assert hasattr(lib, "framework_follow_verdict")
    assert hasattr(lib, "BLOCKED")
    assert hasattr(lib, "BLOCKED_PATH_LIMIT")
    checkout, paths, more = BLOCKED_FIXTURES[case](root=tmp_path / "machine")
    checkout.write(files={README: LOCAL_EDIT})
    stale = stale_of(checkout=checkout)
    assert stale is not None
    verdict = lib.framework_follow_verdict(project_dir=checkout.root, stale=stale, session=SID)
    assert (verdict.verdict, verdict.paths, verdict.more) == (lib.BLOCKED, paths, more)


class OrderCase(Protocol):
    """A case of the AC-4.3 row: builds its checkout under `root` and asserts its verdicts in turn."""

    def __call__(self, root: Path) -> None: ...


def held_contract_change(root: Path) -> Tuple[Checkout, lib.FrameworkStale]:
    """A clean checkout behind a contract change, held by another live, unparked run."""
    checkout = released_checkout(root=root, base=base_files(), releases={ORIGIN: contract_release()})
    seed_hold_case(tree=StateTree(root=root, now=time.time()), case=LIVE_OTHER_RUN)
    stale = stale_of(checkout=checkout)
    assert stale is not None and stale.contract_change
    held = lib.framework_follow_verdict(project_dir=root, stale=stale, session=SID)
    assert (held.verdict, held.runs) == (lib.HOLD, (OTHER_RUN8,)), "the live run holds the clean checkout"
    return checkout, stale


def diverged_before_hold(root: Path) -> None:
    checkout, stale = held_contract_change(root=root)
    checkout.write(files={LOCAL_WORK: LOCAL_EDIT})
    checkout.commit(message="local work")
    assert lib.framework_follow_verdict(project_dir=root, stale=stale, session=SID).verdict == lib.DIVERGED


def blocked_before_hold(root: Path) -> None:
    checkout, stale = held_contract_change(root=root)
    checkout.write(files={FOLLOW_RULE: LOCAL_EDIT})
    blocked = lib.framework_follow_verdict(project_dir=root, stale=stale, session=SID)
    assert (blocked.verdict, blocked.paths) == (lib.BLOCKED, (FOLLOW_RULE,))


def recomputed_after_the_tree_changes(root: Path) -> None:
    checkout = released_checkout(root=root, base=base_files(), releases={ORIGIN: tag_release()})
    stale = stale_of(checkout=checkout)
    assert stale is not None
    seen = [lib.framework_follow_verdict(project_dir=root, stale=stale, session=SID).verdict]
    checkout.write(files={FOLLOW_RULE: LOCAL_EDIT})
    seen.append(lib.framework_follow_verdict(project_dir=root, stale=stale, session=SID).verdict)
    checkout.write(files={FOLLOW_RULE: None})
    seen.append(lib.framework_follow_verdict(project_dir=root, stale=stale, session=SID).verdict)
    assert seen == [lib.FOLLOW, lib.BLOCKED, lib.FOLLOW], "with the same refs, each call reads the working tree anew"


FRESH_CHECKOUT_CASE = "fresh-checkout"
VERDICT_ORDER_CASES: Dict[str, OrderCase] = {
    "diverged-before-hold": diverged_before_hold,
    "blocked-before-hold": blocked_before_hold,
    "recomputed-after-the-tree-changes": recomputed_after_the_tree_changes,
}


def no_verdict_call_in_a_fresh_checkout(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Pins today's behaviour: in a checkout that is not stale, neither gate starts `merge-base` or `diff`."""
    checkout = released_checkout(root=root, base=base_files(), releases={})
    checkout.publish()  # the trunk is the checkout's own commit
    run_dir = seed_own_run(tree=StateTree(root=root, now=time.time()))
    version = lib.contract_version(project_dir=root, host=lib.CLAUDE)
    write_text(path=lib.contract_ack_file(run_dir=run_dir, version=version), text=ACK_TEXT)
    recording = GitRecorder()
    monkeypatch.setattr(lib, "subprocess", recording)
    started = gate_reinject.run(ctx=hook_context(root=root, event=SESSION_START))
    stopped = gate_issue_loop.run(ctx=hook_context(root=root, event=STOP))
    subcommands = set(recording.subcommands())
    assert REV_PARSE in subcommands, "the recorder sees the library's git processes"
    assert subcommands.isdisjoint(VERDICT_SUBCOMMANDS), f"no verdict call in a fresh checkout: {sorted(subcommands)}"
    assert STALE_HEAD not in started.stdout
    assert stopped.blocked and FRESHNESS_REFUSAL not in stopped.stderr, "the brake, not the freshness check, refuses"


@pytest.mark.parametrize("case", (FRESH_CHECKOUT_CASE, *VERDICT_ORDER_CASES))
def test_the_verdict_order_and_no_cache(case: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-4.3: under a contract change held by a live run, a local commit gives DIVERGED and a changed touched path
    BLOCKED; with the same refs, a call after the working tree changes gives the new verdict; a checkout that is not
    stale starts no verdict call from either gate."""
    root = tmp_path / "machine"
    if case == FRESH_CHECKOUT_CASE:
        no_verdict_call_in_a_fresh_checkout(root=root, monkeypatch=monkeypatch)
        return
    assert hasattr(lib, "framework_follow_verdict")
    assert hasattr(lib, "FrameworkStale")
    assert hasattr(lib, "HOLD")
    assert hasattr(lib, "BLOCKED")
    assert hasattr(lib, "DIVERGED")
    assert hasattr(lib, "FOLLOW")
    VERDICT_ORDER_CASES[case](root=root)


@pytest.mark.parametrize("verdict_name", (BLOCKED_NAME, DIVERGED_NAME))
def test_blocked_and_diverged_name_the_host_and_the_update_issue(verdict_name: str, tmp_path: Path) -> None:
    """AC-4.4: the BLOCKED and DIVERGED lines say what blocks the move, that nothing is forced, to ask in five lines,
    and how to report once on the update issue, naming this host; the comment names the host and the verdict and no
    path. With no trunk tag there is no update issue to search."""
    assert hasattr(lib, "framework_follow_lines")
    assert hasattr(lib, "FollowVerdict")
    assert hasattr(lib, "FrameworkStale")
    assert hasattr(lib, verdict_name)
    named = getattr(lib, verdict_name)
    blocked = verdict_name == BLOCKED_NAME
    verdict = lib.FollowVerdict(verdict=named, paths=(FOLLOW_RULE,) if blocked else (), more=0, runs=())
    stale = lib.FrameworkStale(
        ref=TRUNK_REF,
        trunk_contract=CONTRACT_OLD,
        local_contract=CONTRACT_OLD,
        trunk_tag=TAG_NEW,
        local_tag=TAG_OLD,
        contract_change=False,
    )
    hostname = socket.gethostname()
    text = "\n".join(
        lib.framework_follow_lines(project_dir=tmp_path, stale=stale, verdict=verdict, host=lib.CLAUDE, wrapper=WRAPPER)
    )
    what_blocks = (BLOCKED_SENTENCE, FOLLOW_RULE) if blocked else (DIVERGED_SENTENCE, TRUNK_FULL_REF)
    required = (
        *what_blocks,
        NOTHING_FORCED,
        FIVE_LINE,
        hostname,
        UPDATE_SEARCH.format(wrapper=WRAPPER, tag=TAG_NEW),
        ALREADY_THERE,
        DO_NOTHING,
    )
    assert [phrase for phrase in required if phrase not in text] == []
    comment = REPORT_COMMENT.format(host=hostname, tag=TAG_NEW, verdict=named)
    prescribed = re.search(pattern=re.escape(comment) + r"(?P<tail>[^`\n]*)", string=text)
    assert prescribed is not None, f"the report prescribes the comment {comment!r}"
    assert FOLLOW_RULE not in prescribed.group("tail"), "the comment names no path (DL-010)"
    untagged = "\n".join(
        lib.framework_follow_lines(
            project_dir=tmp_path,
            stale=stale._replace(trunk_tag=""),
            verdict=verdict,
            host=lib.CLAUDE,
            wrapper=WRAPPER,
        )
    )
    assert ISSUE_SEARCH not in untagged, "with no trunk tag there is no update issue to search"
    assert NOTHING_FORCED in untagged and FIVE_LINE in untagged


# =====================================================================================================================
# AC-5.1, UB-1 to UB-3 — the Kiro host, the cost of the check and the cache (design D1, D8, D9)
# =====================================================================================================================


def claude_literals(source: str, names: Sequence[str]) -> Dict[str, List[str]]:
    """For each top-level definition of `source` named in `names`, the string constants in it that hold `.claude`,
    docstrings aside: a docstring documents, it locates nothing."""
    tree = ast.parse(source=source)
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                docstrings.add(id(first.value))
    definitions: Dict[str, ast.AST] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            definitions[node.name] = node
        elif isinstance(node, ast.Assign):
            definitions.update({target.id: node for target in node.targets if isinstance(target, ast.Name)})
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            definitions[node.target.id] = node
    missing = [name for name in names if name not in definitions]
    assert missing == [], f"hooklib defines these at module level: {missing}"
    found = {
        name: [
            str(constant.value)
            for constant in ast.walk(definitions[name])
            if isinstance(constant, ast.Constant)
            and isinstance(constant.value, str)
            and CLAUDE_DIR_LITERAL in constant.value
            and id(constant) not in docstrings
        ]
        for name in names
    }
    return {name: hits for name, hits in found.items() if hits}


def test_kiro_paths_come_from_the_host(tmp_path: Path) -> None:
    """AC-5.1: under the Kiro host the check reads `.kiro/FRAMEWORK_COMMIT` and `.kiro/hooks-bin/CONTRACT_VERSION`,
    on the checkout's side and the trunk's, beside a Claude pair that answers differently; an AST scan of the new
    hooklib code finds no `.claude` string."""
    for name in NEW_HOOKLIB_NAMES:
        assert hasattr(lib, name), name
    base = {
        **base_files(),
        CLAUDE_MARKER: marker_text(tag=CLAUDE_LOCAL_TAG),
        KIRO_MARKER: marker_text(tag=TAG_OLD),
        KIRO_CONTRACT: contract_text(contract=CONTRACT_OLD),
    }
    release = {
        KIRO_MARKER: marker_text(tag=TAG_NEW),
        KIRO_CONTRACT: contract_text(contract=CONTRACT_NEW),
        CLAUDE_MARKER: marker_text(tag=CLAUDE_TRUNK_TAG),
        CLAUDE_CONTRACT: contract_text(contract=CLAUDE_TRUNK_CONTRACT),
    }
    checkout = released_checkout(root=tmp_path / "machine", base=base, releases={ORIGIN: release})
    assert lib.local_marker(project_dir=checkout.root, host=lib.KIRO) == marker_line(tag=TAG_OLD)
    assert lib.local_marker(project_dir=checkout.root, host=lib.CLAUDE) == marker_line(tag=CLAUDE_LOCAL_TAG)
    assert stale_of(checkout=checkout, host=lib.KIRO) == lib.FrameworkStale(
        ref=TRUNK_REF,
        trunk_contract=CONTRACT_NEW,
        local_contract=CONTRACT_OLD,
        trunk_tag=TAG_NEW,
        local_tag=TAG_OLD,
        contract_change=True,
    )
    assert stale_of(checkout=checkout, host=lib.CLAUDE) == lib.FrameworkStale(
        ref=TRUNK_REF,
        trunk_contract=CLAUDE_TRUNK_CONTRACT,
        local_contract=CONTRACT_OLD,
        trunk_tag=CLAUDE_TRUNK_TAG,
        local_tag=CLAUDE_LOCAL_TAG,
        contract_change=True,
    )
    source = HOOKLIB_SOURCE.read_text(encoding="utf-8")
    assert claude_literals(source=source, names=NEW_HOOKLIB_NAMES) == {}, "every path of the new code is a Host's"


@pytest.mark.parametrize("remote_count", (2, 3))
def test_the_check_starts_at_most_three_git_processes_and_no_fetch(
    remote_count: int, tmp_path: Path, recorder: GitRecorder
) -> None:
    """UB-1 (pins today's behaviour): with two remotes and with three, one `framework_stale` call starts at most three
    git processes, and none of them is `fetch`, `pull`, `ls-remote` or `remote update`."""
    releases = {remote: contract_release() for remote in REMOTES[:remote_count]}
    root = tmp_path / "machine"
    released_checkout(root=root, base=base_files(), releases=releases)
    stale = lib.framework_stale(
        project_dir=root, local_version=lib.contract_version(project_dir=root, host=lib.CLAUDE), host=lib.CLAUDE
    )
    assert stale is not None, "every trunk carries a newer contract"
    assert 0 < len(recorder.calls) <= MAX_STALE_PROCESSES, [call.argv for call in recorder.calls]
    assert [call.argv for call in recorder.calls if call.argv[:1] != (GIT,)] == [], "every process is git"
    assert [call.argv for call in recorder.calls if call.reaches_the_network] == []


def test_a_newer_contract_alone_is_still_stale(tmp_path: Path) -> None:
    """UB-2 (pins today's behaviour): with equal tags, a trunk whose CONTRACT_VERSION is newer makes the checkout
    stale, answered in today's two positions: the ref, then the trunk's contract."""
    root = tmp_path / "machine"
    release = {CLAUDE_CONTRACT: contract_text(contract=CONTRACT_NEW)}
    released_checkout(root=root, base=base_files(), releases={ORIGIN: release})
    stale = lib.framework_stale(
        project_dir=root, local_version=lib.contract_version(project_dir=root, host=lib.CLAUDE), host=lib.CLAUDE
    )
    assert stale is not None
    assert (stale[0], stale[1]) == (TRUNK_REF, CONTRACT_NEW)


def test_a_moved_marker_or_an_old_cache_entry_misses(tmp_path: Path, recorder: GitRecorder) -> None:
    """UB-3: a `FrameworkStale` round-trips through the cache with no git process; a changed marker misses; an entry
    in today's form (`result` a two-element list, a key without `marker`) misses and is rewritten in the new form."""
    assert hasattr(lib, "FrameworkStale")
    root = tmp_path / "machine"
    checkout = released_checkout(root=root, base=base_files(), releases={ORIGIN: contract_release()})
    cache_dir = tmp_path / "cache"
    cache = cache_dir / lib.FRAMEWORK_STALE_CACHE
    version = lib.contract_version(project_dir=root, host=lib.CLAUDE)

    def cached() -> object:
        return lib.framework_stale_cached(project_dir=root, local_version=version, host=lib.CLAUDE, cache_dir=cache_dir)

    first = cached()
    assert isinstance(first, lib.FrameworkStale)
    reached = len(recorder.calls)
    assert reached > 0, "the first call reaches git"
    second = cached()
    assert len(recorder.calls) == reached, "an unchanged marker is answered from the cache"
    assert isinstance(second, lib.FrameworkStale)
    assert type(second) is lib.FrameworkStale and second == first, "a FrameworkStale round-trips"
    assert isinstance(second.contract_change, bool)
    entry = json.loads(cache.read_text(encoding="utf-8"))
    assert entry[CACHE_KEY][KEY_MARKER] == marker_line(tag=TAG_OLD)
    assert entry[CACHE_RESULT] == dict(zip(STALE_FIELDS, first))

    checkout.write(files={CLAUDE_MARKER: marker_text(tag=TAG_NEW)})
    moved = cached()
    assert len(recorder.calls) > reached, "a changed marker misses the cache"
    assert isinstance(moved, lib.FrameworkStale) and moved.local_tag == TAG_NEW

    old_form = {
        CACHE_KEY: {
            KEY_FINGERPRINT: lib.refs_fingerprint(project_dir=root),
            KEY_HOOKS_DIR: lib.CLAUDE.hooks_dir,
            KEY_LOCAL: version,
        },
        CACHE_RESULT: [TRUNK_REF, CONTRACT_NEW],
        CACHE_CHECKED_AT: OLD_CHECKED_AT,
    }
    write_text(path=cache, text=json.dumps(obj=old_form))
    before = len(recorder.calls)
    answer = cached()
    assert len(recorder.calls) > before, "an entry in today's form misses"
    assert isinstance(answer, lib.FrameworkStale)
    rewritten = json.loads(cache.read_text(encoding="utf-8"))
    assert KEY_MARKER in rewritten[CACHE_KEY], "the entry is rewritten under the new key"
    assert rewritten[CACHE_RESULT] == dict(zip(STALE_FIELDS, answer))
