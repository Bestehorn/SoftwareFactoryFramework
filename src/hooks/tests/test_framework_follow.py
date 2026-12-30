"""Hook tests of issue #92: hooklib and both gates tell a machine's main checkout to follow a landed framework update.

The rows of design § Acceptance Criteria Mapping that tasks T1 (wave 1, hooklib) and T3 (wave 2, the gates) name,
each with the oracles of § Correctness Properties (`.claude/specs/issue-92-follow-landed-update/design.md`). Every
fixture is a scratch checkout whose `refs/remotes/<remote>/main` stands in for a fetched trunk, written with
`update-ref` as `test_stop_gates.Freshness` writes it, so nothing reaches a network or this repository. `GitRecorder`
takes the place of `subprocess` inside `hooklib` and sees every process the library starts; the gates run in-process
through their `run` entry points, as `test_stop_gates.py` runs them.

A name the change adds is read only inside a test, after an `assert hasattr(lib, ...)` naming it, so the module always
collects. Four rows pin today's behaviour and pass before the change: the UB-1 row, the UB-2 row, the fresh-checkout
case of `test_the_verdict_order_and_no_cache` and the UB-5 row, `test_no_hook_moves_the_checkout`.

The rows of proof-gate rework 1 (`evidence/verify/verifier-report.md`) exercise the paths the verification found
unexercised — git failing to start or to finish (R1), a short batch (R2), the cache's malformed entries (R3), the
unreadable signs of life (R4), the single-run spec log line and an unknown verdict (R5) — and pin design D3's path
limit (mutant W1-10). The SV1-1 row (security `review/security/verify-01.md`), a file named like a revision the
verdict's `diff` names, holds only while that `diff` ends its revisions with `--`.

The rows of issue #182 (`.claude/specs/issue-182-configurable-framework-root/design.md` D5, § Testing strategy) give
`framework_stale` a `marker_dir` and `live_unparked_runs` a `framework_root`. Each keyword is passed only after
`assert_gained_keyword` finds it keyword-only and defaulting to None in the reader's signature, so a red row fails on
that assertion, never on a TypeError.
"""

from __future__ import annotations

import ast
import errno
import inspect
import json
import os
import re
import shutil
import socket
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Protocol, Sequence, Tuple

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
    # No detached `git maintenance run --auto` after a commit, whose lock file can vanish while a case copies the
    # template (CI run 52786686214, `test_gate_framework_paths`).
    ("maintenance.auto", "false"),
    ("gc.auto", "0"),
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
PATH_LIMIT = 10  # design D3: BLOCKED_PATH_LIMIT, the most changed touched paths a BLOCKED verdict names
BEYOND_THE_LIMIT = 3
HEAD_NAME = "HEAD"  # the verdict's first revision, and a file name git can read as either (security SV1-1)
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
EXTRA_FIELD = "extra"  # a seventh member of a cached result
NOT_A_STRING = 7  # a cached text field that is a number
NOT_A_BOOLEAN = 1  # a cached `contract_change` that is a number: `bool` is an `int`, an `int` is no `bool`
NOT_A_BOOLEAN_TEXT = "true"  # a cached `contract_change` that is a string
NOT_JSON = "{ this cache entry is not json"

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
#: What another run's registry entry records as `last_heartbeat` in the R4 row (design D4).
HEARTBEAT_ABSENT = "absent"  # no `last_heartbeat` member at all
HEARTBEAT_FRESH = "fresh"  # the fresh moment in HEARTBEAT_FORMAT
HEARTBEAT_STALE = "stale"  # a moment outside the window in HEARTBEAT_FORMAT
HEARTBEAT_NOT_TEXT = "not-a-string"  # the fresh moment as seconds since the epoch: a number
HEARTBEAT_UNPARSEABLE = "unparseable"  # the fresh moment in UNPARSEABLE_HEARTBEAT_FORMAT
UNPARSEABLE_HEARTBEAT_FORMAT = "%Y-%m-%d %H:%M:%S"  # no `T` and no `Z`: not HEARTBEAT_FORMAT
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
FOLLOW_NAME = "FOLLOW"
HOLD_NAME = "HOLD"
BLOCKED_NAME = "BLOCKED"
DIVERGED_NAME = "DIVERGED"
UNCHECKED_NAME = "UNCHECKED"
EVERY_VERDICT = (FOLLOW_NAME, HOLD_NAME, BLOCKED_NAME, DIVERGED_NAME, UNCHECKED_NAME)

# --- the gates' texts (design D6) -------------------------------------------------------------------------------------
STALE_HEAD_LINE = "FRAMEWORK STALE: {ref} carries release {trunk}; this checkout runs {local}"
CONTRACT_LAG = "; CONTRACT_VERSION {local} -> {trunk}"
CONTRACT_LAG_START = "; CONTRACT_VERSION"
NO_RELEASE_TAG = "no release tag"
FOLLOW_SENTENCE = "strictly behind"
HOLD_SENTENCE = "Nothing to do"
UNCHECKED_SENTENCE = "could not be read"
VERDICT_SENTENCES = (FOLLOW_SENTENCE, HOLD_SENTENCE, BLOCKED_SENTENCE, DIVERGED_SENTENCE, UNCHECKED_SENTENCE)
NOTICE_FILENAME = "REVISION_NOTICE.md"
REVISION_REFUSAL = "FRAMEWORK REVISION {key}"
ACK_NAME = "framework-ack-{key}"
ACK_GLOB = "framework-ack-*"
AWAITING_INSTRUCTION = "AWAITING_USER: waiting for the checkout to be updated to framework {key}"
BRAKE_REFUSAL = "records itself as UNFINISHED"
STAND_DOWN = "no longer objects"
LINKED_BRANCH = "fix-issue-7-linked"
SINGLETON_RECORDED = "A single-run spec workflow IS recorded"
UNKNOWN_VERDICT = "PROCEED"  # none of the five verdicts of design D3

# --- the hook decision log (hooklib.decision_log) ---------------------------------------------------------------------
HOOK_DECISIONS = ".hook-decisions"
DECISION_LOG_GLOB = "*.log"
LOG_FIELDS = 4  # <stamp> TAB <hook> TAB <decision> TAB <detail>
LOG_SEPARATOR = "\t"
LOOP_HOOK = "issue-loop-gate"
REINJECT_HOOK = "continuous-work-reinject"
LOOP_COUNTER = "loop"
INJECTED = "INJECTED"
UNREGISTERED_SINGLETON = "UNREGISTERED_SINGLETON"
BLOCK_DECISION = "BLOCK"
FRAMEWORK_DECISION = "FRAMEWORK_{verdict}"
AUTO_ACK_DECISION = "FRAMEWORK_AUTO_ACK"
LOG_VERDICT = "framework={verdict} trunk={key}"
LOG_VERDICT_FIELD = "framework={verdict}"
LOG_TRUNK = "trunk={key}"
LOG_HELD_BY = "held_by={runs}"
HOLD_STOPS = 2

# --- what the recorder looks for --------------------------------------------------------------------------------------
REV_PARSE = "rev-parse"
CAT_FILE = "cat-file"
BATCH_OPTION = "--batch"
GIT_MERGE_BASE = "merge-base"
IS_ANCESTOR = "--is-ancestor"
GIT_DIFF = "diff"
GIT_STATUS = "status"
VERDICT_SUBCOMMANDS = frozenset({GIT_MERGE_BASE, GIT_DIFF})
VERDICT_CALLS = (GIT_MERGE_BASE, GIT_DIFF, GIT_STATUS)  # the three git calls of framework_follow_verdict (design D3)
#: An exit status git does not define for any verdict call: `git-merge-base` "Errors are signaled by a non-zero status
#: that is not 1"; `diff` and `status` must exit 0.
GIT_ERROR_STATUS = 128
NETWORK_SUBCOMMANDS = frozenset({"fetch", "pull", "ls-remote"})
#: The git subcommands that move a checkout, its branch, its index or a ref (UB-5).
MOVE_SUBCOMMANDS = frozenset(
    {"merge", "checkout", "reset", "update-ref", "switch", "restore", "pull", "rebase", "stash", "read-tree"}
)
REMOTE = "remote"
REMOTE_UPDATE = "update"
MAX_STALE_PROCESSES = 3
GIT_OPTIONS_WITH_VALUE = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace"})
PROCESS_STARTERS = frozenset({"run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput"})
RUN_STARTER = "run"  # the one starter whose answer the recorder can force: a CompletedProcess
#: A `cat-file --batch` header is `<oid> SP <type> SP <size>` (git-scm.com `git-cat-file`, BATCH OUTPUT).
BATCH_HEADER_FIELDS = 3
BATCH_SIZE_FIELD = 2
HEADER_KEPT = 8  # how much of a header a cut batch output keeps: the middle of the object name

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

# --- issue #182: the framework root (design D5) -----------------------------------------------------------------------
MARKER_DIR = "marker_dir"  # framework_stale's new keyword: the directory whose marker is the checkout's side
FRAMEWORK_ROOT = "framework_root"  # live_unparked_runs's new keyword: where Claude Code's agent state is read
ROOT_TRUNK_TAG = "v2026.12.23"  # what the root's own trunk names: newer than TAG_NEW, read only from the root's refs
ROOT_CLAUDE_SID = "a1a1a1a1-1111-2222-3333-444455556666"  # a Claude Code run in the root's agent state: held
PROJECT_CLAUDE_SID = "b2b2b2b2-1111-2222-3333-444455556666"  # a Claude Code run in the project's: not read
PROJECT_KIRO_SID = "c3c3c3c3-1111-2222-3333-444455556666"  # a Kiro run in the project's agent state: held
ROOT_KIRO_SID = "d4d4d4d4-1111-2222-3333-444455556666"  # a Kiro run in the root's agent state: not read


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
            args=[GIT, "-C", str(self.root), *IDENTITY, "-c", f"core.hooksPath={self.no_hooks.as_posix()}", *args],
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
        assert shutil.which(cmd=GIT) is not None, GIT_REQUIRED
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


def forced_completion(call: RecordedCall, status: int, text: bool) -> subprocess.CompletedProcess[Any]:
    """What a forced `run` answers: `status`, and empty output of the type the caller asked for."""
    empty: Any = "" if text else b""
    return subprocess.CompletedProcess(args=list(call.argv), returncode=status, stdout=empty, stderr=empty)


class StartFailure(Protocol):
    """How a recorded `run` fails before git answers: -> the exception it raises in place of starting git."""

    def __call__(self, argv: Sequence[str]) -> BaseException: ...


class OutputCut(Protocol):
    """What the real stdout of a recorded `run` is cut to: how a short `cat-file --batch` answer is made."""

    def __call__(self, stdout: bytes) -> bytes: ...


def git_not_found(argv: Sequence[str]) -> BaseException:
    """git is not on PATH: what `subprocess.run` raises when it cannot find the executable."""
    return FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), argv[0])


def git_cannot_execute(argv: Sequence[str]) -> BaseException:
    """git is found but cannot be executed: an OSError that is no FileNotFoundError."""
    return OSError(errno.ENOEXEC, os.strerror(errno.ENOEXEC), argv[0])


def git_times_out(argv: Sequence[str]) -> BaseException:
    """git does not finish within the library's timeout: what `subprocess.run(timeout=...)` raises."""
    return subprocess.TimeoutExpired(cmd=list(argv), timeout=lib.GIT_TIMEOUT_SECONDS)


START_FAILURES: Dict[str, StartFailure] = {
    "git-not-found": git_not_found,
    "git-cannot-execute": git_cannot_execute,
    "git-times-out": git_times_out,
}


def cut_inside_the_first_header(stdout: bytes) -> bytes:
    """The batch output cut inside its first header: it holds no answer at all."""
    return stdout[:HEADER_KEPT]


def cut_inside_the_second_header(stdout: bytes) -> bytes:
    """The batch output cut inside its second header, after the first object whole: it holds one answer."""
    header_end = stdout.index(b"\n")
    header = stdout[:header_end].split()
    assert len(header) == BATCH_HEADER_FIELDS, f"the first batch answer is an object: {header!r}"
    second = header_end + 1 + int(header[BATCH_SIZE_FIELD]) + 1
    assert len(stdout) > second + HEADER_KEPT, f"the batch output holds a second answer to cut: {stdout!r}"
    return stdout[: second + HEADER_KEPT]


class GitRecorder:
    """Takes the place of the `subprocess` module inside hooklib (design § Testing Strategy). Each function that
    starts a process is recorded and then called for real; every other name is the module's own, so hooklib's
    `except subprocess.SubprocessError` still matches. A `run` whose git subcommand `forced` names is recorded and
    answered with that exit status and empty output, git not started: how a verdict call is made to fail (design
    § Correctness Properties AC-4.3). One that `raised` names raises what its StartFailure builds, git not started:
    git failing to start or to finish. One that `cuts` names runs for real, and its stdout is cut by its OutputCut.
    All three start empty, so a row that sets nothing sees every call run."""

    def __init__(self) -> None:
        self.calls: List[RecordedCall] = []
        self.forced: Dict[str, int] = {}  # git subcommand -> the exit status its `run` answers
        self.raised: Dict[str, StartFailure] = {}  # git subcommand -> what its `run` raises
        self.cuts: Dict[str, OutputCut] = {}  # git subcommand -> what its real stdout is cut to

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
            call = self.calls[-1]
            if name != RUN_STARTER:
                return real(*args, **kwargs)
            failure = self.raised.get(call.subcommand)
            if failure is not None:
                raise failure(argv=call.argv)
            status = self.forced.get(call.subcommand)
            if status is not None:
                return forced_completion(call=call, status=status, text=bool(kwargs.get("text")))
            completed = real(*args, **kwargs)
            cut = self.cuts.get(call.subcommand)
            if cut is not None:
                completed.stdout = cut(stdout=completed.stdout)
            return completed

        return recording

    def subcommands(self) -> List[str]:
        return [call.subcommand for call in self.calls]


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> GitRecorder:
    recording = GitRecorder()
    monkeypatch.setattr(target=lib, name="subprocess", value=recording)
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
        entries = json.loads(s=registry.read_text(encoding="utf-8")) if registry.is_file() else {}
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


@pytest.mark.parametrize(argnames="case", argvalues=NEWER_TAG_CASES, ids=[case.name for case in NEWER_TAG_CASES])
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


@pytest.mark.parametrize(argnames="case", argvalues=TAGLESS_CASES, ids=[case.name for case in TAGLESS_CASES])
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


@pytest.mark.parametrize(argnames="case", argvalues=BATCH_CASES, ids=[case.name for case in BATCH_CASES])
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


@dataclass(frozen=True)
class ShortBatchCase:
    """A `cat-file --batch` call that answers short of its object names, for a checkout behind a contract change
    (design D1 step 3), and what the freshness check then answers."""

    name: str
    expected: Optional[Mapping[str, object]]  # the FrameworkStale fields that are checked; None: not stale
    failure: Optional[StartFailure] = None  # the batch call cannot run
    cut: Optional[OutputCut] = None  # the batch call's real output is cut short


SHORT_BATCH_CASES = (
    ShortBatchCase(name="cat-file-cannot-run", failure=git_not_found, expected=None),
    ShortBatchCase(name="cut-inside-the-first-header", cut=cut_inside_the_first_header, expected=None),
    ShortBatchCase(
        name="cut-inside-the-marker-header",
        cut=cut_inside_the_second_header,
        expected={TRUNK_CONTRACT: CONTRACT_NEW, TRUNK_TAG: "", CONTRACT_CHANGE: True},
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=SHORT_BATCH_CASES, ids=[case.name for case in SHORT_BATCH_CASES])
def test_an_object_the_batch_does_not_answer_reads_as_absent(
    case: ShortBatchCase, tmp_path: Path, recorder: GitRecorder
) -> None:
    """AC-1.4 (design D1, verifier R2): a `cat-file --batch` that cannot run gives no answers, and one whose output is
    cut short mid-object answers none of the objects it does not hold. An object without an answer reads as no
    contract and no tag, so the ref is judged on what the batch did answer: with nothing answered, the release goes
    unseen and the checkout is not stale; with the contract answered and the marker not, it is stale by its contract
    alone, with no trunk tag."""
    checkout = released_checkout(root=tmp_path / "machine", base=base_files(), releases={ORIGIN: contract_release()})
    whole = stale_of(checkout=checkout)
    assert isinstance(whole, lib.FrameworkStale) and whole.trunk_tag == TAG_NEW, "the whole batch reads the release"
    if case.failure is not None:
        recorder.raised[CAT_FILE] = case.failure
    if case.cut is not None:
        recorder.cuts[CAT_FILE] = case.cut
    made = len(recorder.calls)
    short = stale_of(checkout=checkout)
    assert CAT_FILE in recorder.subcommands()[made:], "the check made its batch call"
    assert_stale_fields(stale=short, expected=case.expected)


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
        args=[GIT, "-C", printed.group("checkout"), *printed.group("move").split()],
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


@pytest.mark.parametrize(
    argnames="case", argvalues=CONTRACT_CHANGE_CASES, ids=[case.name for case in CONTRACT_CHANGE_CASES]
)
def test_a_contract_change_is_a_differing_contract_version(case: StaleCase, tmp_path: Path) -> None:
    """AC-3.1: equal contracts are no change, a differing trunk contract is one, and a trunk without the file has no
    contract to change."""
    assert hasattr(lib, "FrameworkStale")
    assert_stale_fields(stale=judge(case=case, root=tmp_path / "machine"), expected=case.expected)


@pytest.mark.parametrize(argnames="case", argvalues=HOLD_CASES, ids=[case.name for case in HOLD_CASES])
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


@dataclass(frozen=True)
class SignCase:
    """A case of the R4 row: another session's run at work, its `last_heartbeat` of a HEARTBEAT_* kind, the state
    files whose modification time is inside the window, those whose modification time cannot be read, and the runs
    that then hold a contract change."""

    name: str
    heartbeat: str
    expected: Tuple[str, ...]
    fresh: Tuple[str, ...] = ()  # RESUME_SOURCE, WORKFLOW_SOURCE
    unreadable: Tuple[str, ...] = ()  # RESUME_SOURCE, WORKFLOW_SOURCE


SIGN_CASES = (
    SignCase(name="heartbeat-fresh", heartbeat=HEARTBEAT_FRESH, expected=(OTHER_RUN8,)),
    SignCase(name="heartbeat-absent", heartbeat=HEARTBEAT_ABSENT, expected=()),
    SignCase(name="heartbeat-not-a-string", heartbeat=HEARTBEAT_NOT_TEXT, expected=()),
    SignCase(name="heartbeat-unparseable", heartbeat=HEARTBEAT_UNPARSEABLE, expected=()),
    SignCase(
        name="heartbeat-unparseable-beside-a-fresh-resume-state",
        heartbeat=HEARTBEAT_UNPARSEABLE,
        fresh=(RESUME_SOURCE,),
        expected=(OTHER_RUN8,),
    ),
    SignCase(
        name="resume-state-mtime-unreadable",
        heartbeat=HEARTBEAT_STALE,
        fresh=(RESUME_SOURCE,),
        unreadable=(RESUME_SOURCE,),
        expected=(),
    ),
    SignCase(
        name="resume-state-mtime-unreadable-beside-a-fresh-heartbeat",
        heartbeat=HEARTBEAT_FRESH,
        fresh=(RESUME_SOURCE,),
        unreadable=(RESUME_SOURCE,),
        expected=(OTHER_RUN8,),
    ),
)


def heartbeat_value(kind: str, now: float) -> object:
    """What a registry entry records as `last_heartbeat` for a HEARTBEAT_* kind other than HEARTBEAT_ABSENT."""
    fresh = now - FRESH_AGE_SECONDS
    values: Dict[str, object] = {
        HEARTBEAT_FRESH: time.strftime(HEARTBEAT_FORMAT, time.gmtime(fresh)),
        HEARTBEAT_STALE: time.strftime(HEARTBEAT_FORMAT, time.gmtime(now - STALE_AGE_SECONDS)),
        HEARTBEAT_NOT_TEXT: fresh,
        HEARTBEAT_UNPARSEABLE: time.strftime(UNPARSEABLE_HEARTBEAT_FORMAT, time.gmtime(fresh)),
    }
    return values[kind]


def seed_signs(tree: StateTree, case: SignCase) -> Dict[str, Path]:
    """The current session's run, and another session's run registered as the seed registers it and at work, its
    `last_heartbeat` and its state files' modification times as `case` gives them; -> those state files by source."""
    seed_own_run(tree=tree)
    run_dir = tree.register(host=lib.CLAUDE, session=OTHER_SID, heartbeat_fresh=False)
    registry = tree.orchestrator(host=lib.CLAUDE) / REGISTRY_FILE
    entries = json.loads(s=registry.read_text(encoding="utf-8"))
    entry = {name: value for name, value in entries[OTHER_SID].items() if name != ENTRY_HEARTBEAT}
    if case.heartbeat != HEARTBEAT_ABSENT:
        entry[ENTRY_HEARTBEAT] = heartbeat_value(kind=case.heartbeat, now=tree.now)
    write_text(path=registry, text=json.dumps(obj={**entries, OTHER_SID: entry}, indent=2))
    files = {RESUME_SOURCE: run_dir / lib.RESUME_FILENAME, WORKFLOW_SOURCE: run_dir / lib.STATE_FILENAME}
    tree.state(path=files[RESUME_SOURCE], fields=resume_fields(session=OTHER_SID), fresh=RESUME_SOURCE in case.fresh)
    tree.state(
        path=files[WORKFLOW_SOURCE],
        fields=seeded_workflow_fields(session=OTHER_SID),
        fresh=WORKFLOW_SOURCE in case.fresh,
    )
    return files


def make_mtime_unreadable(monkeypatch: pytest.MonkeyPatch, paths: Sequence[Path]) -> None:
    """Each of `paths` stays a file whose text reads but whose modification time cannot be read: `Path.stat` raises
    PermissionError for it while `Path.is_file` still answers True, so `hooklib._mtime` meets the error on every
    Python (before 3.12 `is_file` itself calls `stat`). Every other path is stat'ed as `Path.stat` stats it."""
    unreadable = frozenset(paths)
    real_is_file = Path.is_file

    def stat(self: Path, **kwargs: Any) -> os.stat_result:
        if self in unreadable:
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(self))
        return os.stat(path=self, **kwargs)

    def is_file(self: Path, **kwargs: Any) -> bool:
        return True if self in unreadable else real_is_file(self=self, **kwargs)

    monkeypatch.setattr(target=Path, name="stat", value=stat)
    monkeypatch.setattr(target=Path, name="is_file", value=is_file)


@pytest.mark.parametrize(argnames="case", argvalues=SIGN_CASES, ids=[case.name for case in SIGN_CASES])
def test_a_sign_of_life_that_cannot_be_read_counts_as_absent(
    case: SignCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.3 (design D4: "an unparseable value counts as absent", verifier R4): a `last_heartbeat` that is absent,
    not a string or not in HEARTBEAT_FORMAT, and a state file whose modification time cannot be read, are no sign of
    life: the run holds a contract change only while another of its signs is inside the window."""
    now = time.time()
    tree = StateTree(root=tmp_path / "clone", now=now)
    files = seed_signs(tree=tree, case=case)
    if case.unreadable:
        make_mtime_unreadable(monkeypatch=monkeypatch, paths=[files[source] for source in case.unreadable])
    assert lib.live_unparked_runs(project_dir=tree.root, session=SID, now=now) == case.expected


@pytest.mark.parametrize(argnames="dirty_touched_path", argvalues=(False, True), ids=("clean", "dirty-touched-path"))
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
    """Design D3's limit, pinned (verifier mutant W1-10): the oracle is built from PATH_LIMIT, the value the design
    gives, never from the library's own BLOCKED_PATH_LIMIT."""
    assert lib.BLOCKED_PATH_LIMIT == PATH_LIMIT, f"design D3 caps a BLOCKED verdict at {PATH_LIMIT} paths"
    names = [BATCH_FILE.format(index=index) for index in range(PATH_LIMIT + BEYOND_THE_LIMIT)]
    release: Dict[str, Optional[str]] = {CLAUDE_MARKER: marker_text(tag=TAG_NEW)}
    release.update(dict.fromkeys(names, RELEASED_TEXT))
    checkout = released_checkout(root=root, base=base_files(), releases={ORIGIN: release})
    checkout.write(files=dict.fromkeys(names, LOCAL_EDIT))
    return checkout, tuple(sorted(names)[:PATH_LIMIT]), BEYOND_THE_LIMIT


BLOCKED_FIXTURES: Dict[str, BlockedFixture] = {
    "modified": blocked_by_a_modified_path,
    "staged": blocked_by_a_staged_path,
    "deleted": blocked_by_a_deleted_path,
    "untracked": blocked_by_an_untracked_path,
    "old-path-of-a-trunk-rename": blocked_by_the_old_path_of_a_rename,
    "beyond-the-path-limit": blocked_beyond_the_path_limit,
}


@pytest.mark.parametrize(argnames="case", argvalues=list(BLOCKED_FIXTURES))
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


@dataclass(frozen=True)
class RevisionNamedFile:
    """A file of the checkout, which the release does not touch, at a path git can also read as a revision the
    verdict's `diff` names."""

    name: str
    path: str
    committed: bool  # in the checkout's commit, and so in the release's; else untracked


REVISION_NAMED_FILES = (
    RevisionNamedFile(name="untracked-HEAD", path=HEAD_NAME, committed=False),
    RevisionNamedFile(name="committed-HEAD", path=HEAD_NAME, committed=True),
    RevisionNamedFile(name="untracked-at-the-trunk-ref-path", path=TRUNK_FULL_REF, committed=False),
)


@pytest.mark.parametrize(
    argnames="case", argvalues=REVISION_NAMED_FILES, ids=[case.name for case in REVISION_NAMED_FILES]
)
def test_a_file_named_like_a_revision_leaves_the_verdict_follow(case: RevisionNamedFile, tmp_path: Path) -> None:
    """Design D3, security verify-01 SV1-1: strictly behind a release that touches neither path, a root file named
    `HEAD`, committed or untracked, or an untracked file at `refs/remotes/origin/main`, leaves the verdict FOLLOW.
    The touched paths come from `diff --no-renames --name-only -z HEAD <ref> --`: without the `--`, git refuses the
    name as both a revision and a filename and exits 128, and the verdict reads UNCHECKED."""
    root = tmp_path / "machine"
    base = {**base_files(), case.path: LOCAL_EDIT} if case.committed else base_files()
    checkout = released_checkout(root=root, base=base, releases={ORIGIN: tag_release()})
    if not case.committed:
        checkout.write(files={case.path: LOCAL_EDIT})
    assert (root / case.path).is_file(), f"the checkout holds a file at {case.path}"
    stale = stale_of(checkout=checkout)
    assert stale is not None
    verdict = lib.framework_follow_verdict(project_dir=root, stale=stale, session=SID)
    assert (verdict.verdict, verdict.paths, verdict.more) == (lib.FOLLOW, (), 0), (
        f"a file at {case.path!r} the release does not touch leaves the verdict FOLLOW, not {verdict!r}"
    )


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
    monkeypatch.setattr(target=lib, name="subprocess", value=recording)
    started = gate_reinject.run(ctx=hook_context(root=root, event=SESSION_START))
    stopped = gate_issue_loop.run(ctx=hook_context(root=root, event=STOP))
    subcommands = set(recording.subcommands())
    assert REV_PARSE in subcommands, "the recorder sees the library's git processes"
    assert subcommands.isdisjoint(VERDICT_SUBCOMMANDS), f"no verdict call in a fresh checkout: {sorted(subcommands)}"
    assert STALE_HEAD not in started.stdout
    assert stopped.blocked and FRESHNESS_REFUSAL not in stopped.stderr, "the brake, not the freshness check, refuses"


@pytest.mark.parametrize(argnames="case", argvalues=(FRESH_CHECKOUT_CASE, *VERDICT_ORDER_CASES))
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


@pytest.mark.parametrize(argnames="failure_name", argvalues=list(START_FAILURES))
def test_git_failing_to_start_or_to_finish_is_unchecked(
    failure_name: str, tmp_path: Path, recorder: GitRecorder
) -> None:
    """AC-4.3 (design D3: "git failing to start gives UNCHECKED", verifier R1): when git cannot be found, cannot
    execute or does not finish within its timeout, `_git_bytes` raises GitCallError naming the argv, raised from the
    original error, and the verdict is UNCHECKED whichever of its three calls fails so."""
    failure = START_FAILURES[failure_name]
    checkout = released_checkout(root=tmp_path / "machine", base=base_files(), releases={ORIGIN: tag_release()})
    stale = stale_of(checkout=checkout)
    assert stale is not None
    assert lib.framework_follow_verdict(project_dir=checkout.root, stale=stale, session=SID).verdict == lib.FOLLOW
    argv = [GIT_MERGE_BASE, IS_ANCESTOR, HEAD_NAME, TRUNK_FULL_REF]
    recorder.raised = {GIT_MERGE_BASE: failure}
    with pytest.raises(expected_exception=lib.GitCallError) as raised:
        lib._git_bytes(args=argv, cwd=checkout.root)
    assert raised.value.details == {lib.GIT_ERROR_ARGV: " ".join(argv)}
    assert type(raised.value.__cause__) is type(failure(argv=(GIT, *argv))), "raised from the original error"
    verdicts: Dict[str, str] = {}
    for call in VERDICT_CALLS:
        recorder.raised = {call: failure}
        made = len(recorder.calls)
        verdicts[call] = lib.framework_follow_verdict(project_dir=checkout.root, stale=stale, session=SID).verdict
        assert call in recorder.subcommands()[made:], f"the verdict made the {call} call"
    assert verdicts == dict.fromkeys(VERDICT_CALLS, lib.UNCHECKED)


@pytest.mark.parametrize(argnames="verdict_name", argvalues=(BLOCKED_NAME, DIVERGED_NAME))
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


def test_an_unknown_verdict_has_no_words(tmp_path: Path) -> None:
    """Design D6 (verifier R5): `framework_follow_lines` words the five verdicts of design D3 and no other; any other
    verdict raises ValueError naming it."""
    stale = lib.FrameworkStale(
        ref=TRUNK_REF,
        trunk_contract=CONTRACT_OLD,
        local_contract=CONTRACT_OLD,
        trunk_tag=TAG_NEW,
        local_tag=TAG_OLD,
        contract_change=False,
    )
    unknown = lib.FollowVerdict(verdict=UNKNOWN_VERDICT, paths=(), more=0, runs=())
    with pytest.raises(expected_exception=ValueError, match=re.escape(pattern=repr(UNKNOWN_VERDICT))):
        lib.framework_follow_lines(project_dir=tmp_path, stale=stale, verdict=unknown, host=lib.CLAUDE, wrapper=WRAPPER)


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


@pytest.mark.parametrize(argnames="remote_count", argvalues=(2, 3))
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
    entry = json.loads(s=cache.read_text(encoding="utf-8"))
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
    rewritten = json.loads(s=cache.read_text(encoding="utf-8"))
    assert KEY_MARKER in rewritten[CACHE_KEY], "the entry is rewritten under the new key"
    assert rewritten[CACHE_RESULT] == dict(zip(STALE_FIELDS, answer))


@dataclass(frozen=True)
class CacheMissCase:
    """A cache file that answers nothing (design D8): the valid entry under the current key with its result's
    `drop` members removed and its `change` members set, or the raw `text` in its place."""

    name: str
    drop: Tuple[str, ...] = ()
    change: Mapping[str, object] = field(default_factory=dict)
    text: Optional[str] = None


CACHE_MISS_CASES = (
    CacheMissCase(name="five-fields", drop=(LOCAL_TAG,)),
    CacheMissCase(name="seven-fields", change={EXTRA_FIELD: TAG_NEW}),
    CacheMissCase(name="ref-not-a-string", change={REF: NOT_A_STRING}),
    CacheMissCase(name="contract-change-a-number", change={CONTRACT_CHANGE: NOT_A_BOOLEAN}),
    CacheMissCase(name="contract-change-a-string", change={CONTRACT_CHANGE: NOT_A_BOOLEAN_TEXT}),
    CacheMissCase(name="not-json", text=NOT_JSON),
)


def malformed_cache(entry: Mapping[str, Any], case: CacheMissCase) -> str:
    """The text of the cache file a CacheMissCase writes over the valid `entry`."""
    if case.text is not None:
        return case.text
    kept = {name: value for name, value in entry[CACHE_RESULT].items() if name not in case.drop}
    return json.dumps(obj={**entry, CACHE_RESULT: {**kept, **case.change}})


@pytest.mark.parametrize(argnames="case", argvalues=CACHE_MISS_CASES, ids=[case.name for case in CACHE_MISS_CASES])
def test_a_malformed_cache_entry_misses_and_is_rewritten(
    case: CacheMissCase, tmp_path: Path, recorder: GitRecorder
) -> None:
    """UB-3 (design D8: "Anything else is a miss", verifier R3): under the current key, a result without exactly the
    six fields, with a text field that is not a string or with a `contract_change` that is not a boolean, and a cache
    file that is not JSON, each miss: the check runs again, answers the checkout's FrameworkStale and rewrites the
    entry in the valid form."""
    root = tmp_path / "machine"
    released_checkout(root=root, base=base_files(), releases={ORIGIN: contract_release()})
    cache_dir = tmp_path / "cache"
    cache = cache_dir / lib.FRAMEWORK_STALE_CACHE
    version = lib.contract_version(project_dir=root, host=lib.CLAUDE)

    def cached() -> object:
        return lib.framework_stale_cached(project_dir=root, local_version=version, host=lib.CLAUDE, cache_dir=cache_dir)

    first = cached()
    assert isinstance(first, lib.FrameworkStale)
    entry = json.loads(s=cache.read_text(encoding="utf-8"))
    reached = len(recorder.calls)
    assert cached() == first and len(recorder.calls) == reached, "the valid entry is answered from the cache"
    write_text(path=cache, text=malformed_cache(entry=entry, case=case))
    answer = cached()
    assert len(recorder.calls) > reached, f"the {case.name} entry misses: the check runs again"
    assert type(answer) is lib.FrameworkStale and answer == first
    assert isinstance(answer.contract_change, bool)
    rewritten = json.loads(s=cache.read_text(encoding="utf-8"))
    assert rewritten[CACHE_KEY] == entry[CACHE_KEY], "the entry is rewritten under the same key"
    assert rewritten[CACHE_RESULT] == dict(zip(STALE_FIELDS, first)), "the entry is rewritten in the valid form"


# =====================================================================================================================
# AC-2.2, AC-2.3, AC-3.6, AC-4.3, AC-5.2, UB-4, UB-5, Glossary "Checkout" — the gates (design D5, D6, DL-008)
# =====================================================================================================================


def acknowledge_contract(root: Path, run_dir: Path) -> None:
    """The run has ingested the checkout's contract, so the loop gate's contract handshake lets it through."""
    version = lib.contract_version(project_dir=root, host=lib.CLAUDE)
    write_text(path=lib.contract_ack_file(run_dir=run_dir, version=version), text=ACK_TEXT)


def claimed_run(root: Path) -> Path:
    """The current session's run in `root`, working on a claimed issue with its contract acknowledged, so the loop
    gate holds it; -> its run directory."""
    run_dir = seed_own_run(tree=StateTree(root=root, now=time.time()))
    acknowledge_contract(root=root, run_dir=run_dir)
    return run_dir


class GateFixture(Protocol):
    """A checkout under `root` whose gates face one verdict: -> the checkout and the current session's run dir."""

    def __call__(self, root: Path) -> Tuple[Checkout, Path]: ...


def follow_fixture(root: Path) -> Tuple[Checkout, Path]:
    """Strictly behind a release that changes no contract, nothing changed here."""
    checkout = released_checkout(root=root, base=base_files(), releases={ORIGIN: tag_release()})
    return checkout, claimed_run(root=root)


def hold_fixture(root: Path) -> Tuple[Checkout, Path]:
    """Strictly behind a contract change while another registered run of the clone is live and not parked."""
    checkout = released_checkout(root=root, base=base_files(), releases={ORIGIN: contract_release()})
    tree = StateTree(root=root, now=time.time())
    seed_hold_case(tree=tree, case=LIVE_OTHER_RUN)
    run_dir = tree.orchestrator(host=lib.CLAUDE) / RUNS / SID[:8]
    acknowledge_contract(root=root, run_dir=run_dir)
    return checkout, run_dir


def blocked_fixture(root: Path) -> Tuple[Checkout, Path]:
    """The release adds a rule that this machine holds untracked."""
    checkout, run_dir = follow_fixture(root=root)
    checkout.write(files={FOLLOW_RULE: LOCAL_EDIT})
    return checkout, run_dir


def diverged_fixture(root: Path) -> Tuple[Checkout, Path]:
    """A checkout without a marker that committed locally on its base."""
    checkout = released_checkout(root=root, base=base_files(tag=None), releases={ORIGIN: tag_release()})
    checkout.write(files={LOCAL_WORK: LOCAL_EDIT})
    checkout.commit(message="local work")
    return checkout, claimed_run(root=root)


def untagged_follow_fixture(root: Path) -> Tuple[Checkout, Path]:
    """Strictly behind a trunk whose marker names no release tag and whose CONTRACT_VERSION is newer."""
    release = {
        CLAUDE_MARKER: BAD_TRUNK_MARKER,
        CLAUDE_CONTRACT: contract_text(contract=CONTRACT_NEW),
        FOLLOW_RULE: RELEASED_TEXT,
    }
    checkout = released_checkout(root=root, base=base_files(), releases={ORIGIN: release})
    return checkout, claimed_run(root=root)


@dataclass(frozen=True)
class GateCase:
    """What both gates face, and what their texts name for it (design D6)."""

    verdict: str  # the name of the hooklib verdict constant, which is also its value
    build: GateFixture
    sentence: str  # the verdict's D6 sentence
    named: Tuple[str, ...] = ()  # what else the verdict's lines name: the paths, the runs, the ref
    local_tag: str = TAG_OLD  # how the lag report names the checkout's release
    contracts: Optional[Tuple[str, str]] = None  # (local, trunk) when the contracts differ
    key: str = TAG_NEW  # the acknowledgement key: the trunk's release tag, else its CONTRACT_VERSION
    forced: Mapping[str, int] = field(default_factory=dict)  # the verdict calls the recorder fails


GATE_CASES: Dict[str, GateCase] = {
    FOLLOW_NAME: GateCase(verdict=FOLLOW_NAME, build=follow_fixture, sentence=FOLLOW_SENTENCE),
    HOLD_NAME: GateCase(
        verdict=HOLD_NAME,
        build=hold_fixture,
        sentence=HOLD_SENTENCE,
        named=(OTHER_RUN8,),
        contracts=(CONTRACT_OLD, CONTRACT_NEW),
    ),
    BLOCKED_NAME: GateCase(
        verdict=BLOCKED_NAME, build=blocked_fixture, sentence=BLOCKED_SENTENCE, named=(FOLLOW_RULE,)
    ),
    DIVERGED_NAME: GateCase(
        verdict=DIVERGED_NAME,
        build=diverged_fixture,
        sentence=DIVERGED_SENTENCE,
        named=(TRUNK_FULL_REF,),
        local_tag=NO_RELEASE_TAG,
    ),
    UNCHECKED_NAME: GateCase(
        verdict=UNCHECKED_NAME,
        build=follow_fixture,
        sentence=UNCHECKED_SENTENCE,
        forced={GIT_MERGE_BASE: GIT_ERROR_STATUS},
    ),
}
REFUSING_VERDICTS = (FOLLOW_NAME, BLOCKED_NAME, DIVERGED_NAME)
CANNOT_FOLLOW = frozenset({BLOCKED_NAME, DIVERGED_NAME})
UNTAGGED_TRUNK_CASE = "FOLLOW-untagged-trunk"
REFUSAL_CASES: Dict[str, GateCase] = {
    **{name: GATE_CASES[name] for name in REFUSING_VERDICTS},
    UNTAGGED_TRUNK_CASE: GateCase(
        verdict=FOLLOW_NAME,
        build=untagged_follow_fixture,
        sentence=FOLLOW_SENTENCE,
        contracts=(CONTRACT_OLD, CONTRACT_NEW),
        key=CONTRACT_NEW,
    ),
}


def flat(text: str) -> str:
    """`text` with every run of whitespace one space, so a phrase wrapped across lines still reads as one."""
    return " ".join(text.split())


def session_start(root: Path) -> lib.Decision:
    return gate_reinject.run(ctx=hook_context(root=root, event=SESSION_START))


def stop(root: Path) -> lib.Decision:
    return gate_issue_loop.run(ctx=hook_context(root=root, event=STOP))


def fixture_verdict(checkout: Checkout) -> lib.FollowVerdict:
    """The verdict hooklib gives the fixture: what the gates face."""
    stale = stale_of(checkout=checkout)
    assert stale is not None, "the fixture's checkout is stale"
    return lib.framework_follow_verdict(project_dir=checkout.root, stale=stale, session=SID)


def expected_head(case: GateCase) -> str:
    """The session-start lag report of a GATE_CASES case, whose trunk names TAG_NEW (design D6)."""
    head = STALE_HEAD_LINE.format(ref=TRUNK_FULL_REF, trunk=TAG_NEW, local=case.local_tag)
    if case.contracts is None:
        return head
    local, trunk = case.contracts
    return head + CONTRACT_LAG.format(local=local, trunk=trunk)


def printed_move(text: str, root: Path) -> re.Match[str]:
    """The one fast-forward `text` prints, in design D5's form and naming this checkout."""
    moves = list(FOLLOW_COMMAND_RE.finditer(text))
    assert len(moves) == 1, f"one printed move in design D5's form, not {[move.group(0) for move in moves]}: {text}"
    assert Path(moves[0].group("checkout")).resolve() == root.resolve(), "the move names this checkout"
    return moves[0]


def logged(root: Path, hook: str, decision: str) -> List[str]:
    """The details of the lines `hook` wrote with `decision` to the hook decision log of `root`
    (`hooklib.decision_log`: `<stamp> TAB <hook> TAB <decision> TAB <detail>`), every day's file read."""
    folder = root / lib.CLAUDE.config_dir / AGENT_STATE / lib.ORCHESTRATOR_DIRNAME / HOOK_DECISIONS
    details: List[str] = []
    for log in sorted(folder.glob(DECISION_LOG_GLOB)):
        for line in log.read_text(encoding="utf-8").splitlines():
            fields = line.split(LOG_SEPARATOR, LOG_FIELDS - 1)
            if len(fields) == LOG_FIELDS and (fields[1], fields[2]) == (hook, decision):
                details.append(fields[3])
    return details


def acknowledgements(run_dir: Path) -> List[str]:
    """The names of the run's `framework-ack-*` files."""
    return sorted(path.name for path in run_dir.glob(ACK_GLOB))


def checkout_state(checkout: Checkout) -> Tuple[str, str, str, str]:
    """HEAD, its branch, the trunk ref and `git status --porcelain`: what a move would change."""
    return (
        checkout.head(),
        checkout.git("symbolic-ref", "HEAD").strip(),
        checkout.trunk(),
        checkout.git("status", "--porcelain"),
    )


@pytest.mark.parametrize(argnames="verdict_name", argvalues=list(GATE_CASES))
def test_session_start_prints_the_lag_and_the_verdict(verdict_name: str, tmp_path: Path, recorder: GitRecorder) -> None:
    """AC-2.2, AC-5.2: for each verdict, session start prints the lag report — both release tags, `no release tag`
    for a missing one, and `CONTRACT_VERSION <local> -> <trunk>` only when the contracts differ — then the verdict's
    D6 sentence and what it names. FOLLOW alone prints the move, followed by the notice path. The gate's log line
    names the verdict and the key."""
    assert hasattr(lib, verdict_name)
    assert hasattr(lib, "framework_follow_verdict")
    case = GATE_CASES[verdict_name]
    root = tmp_path / "machine"
    checkout, _ = case.build(root=root)
    recorder.forced.update(case.forced)
    assert fixture_verdict(checkout=checkout).verdict == getattr(lib, verdict_name), "the fixture faces its verdict"
    started = session_start(root=root)
    assert started.exit_code == 0
    text = flat(text=started.stdout)
    head = expected_head(case=case)
    assert head in text, f"the lag report {head!r} is printed: {started.stdout}"
    if case.contracts is None:
        assert head + CONTRACT_LAG_START not in text, "equal contracts add no CONTRACT_VERSION lag"
    assert [phrase for phrase in (case.sentence, *case.named) if phrase not in text] == [], started.stdout
    if verdict_name == FOLLOW_NAME:
        move = printed_move(text=started.stdout, root=root)
        notice = f"{lib.CLAUDE.hooks_dir}/{NOTICE_FILENAME}"
        assert notice in started.stdout[move.end() :], "the notice path follows the move"
    else:
        assert MERGE_FF not in started.stdout, "only FOLLOW offers a move"
    injected = logged(root=root, hook=REINJECT_HOOK, decision=INJECTED)
    verdict_logged = LOG_VERDICT.format(verdict=verdict_name, key=case.key)
    assert [detail for detail in injected if verdict_logged in detail] != [], f"{verdict_logged!r} in {injected}"


@pytest.mark.parametrize(argnames="case_name", argvalues=list(REFUSAL_CASES))
def test_the_loop_gate_refuses_once_per_release(case_name: str, tmp_path: Path) -> None:
    """AC-2.3, UB-4: on FOLLOW, BLOCKED and DIVERGED the loop gate refuses the stop of a run that claimed work,
    naming the release and `framework-ack-<key>`, keyed on the trunk's tag, else on its contract. BLOCKED and DIVERGED
    give the AWAITING_USER instruction, FOLLOW the move; the BLOCK line names the verdict and the key. Once the run
    has acknowledged the release, the brake decides."""
    case = REFUSAL_CASES[case_name]
    assert hasattr(lib, case.verdict)
    root = tmp_path / "machine"
    _, run_dir = case.build(root=root)
    refused = stop(root=root)
    assert refused.blocked, f"the loop gate refuses the stop: {refused.stderr}"
    text = flat(text=refused.stderr)
    required = (REVISION_REFUSAL.format(key=case.key), ACK_NAME.format(key=case.key), case.sentence, *case.named)
    assert [phrase for phrase in required if phrase not in text] == [], refused.stderr
    instruction = AWAITING_INSTRUCTION.format(key=case.key)
    if case.verdict in CANNOT_FOLLOW:
        assert instruction in text, "nothing is forced: the run records the wait"
    else:
        assert instruction not in text, "a checkout that can follow waits on nobody"
        printed_move(text=refused.stderr, root=root)
    blocks = logged(root=root, hook=LOOP_HOOK, decision=BLOCK_DECISION)
    assert [detail for detail in blocks if case.verdict in detail and case.key in detail] != [], blocks
    assert acknowledgements(run_dir=run_dir) == [], "below the cap the run, not the gate, acknowledges"
    write_text(path=lib.framework_ack_file(run_dir=run_dir, version=case.key), text=ACK_TEXT)
    braked = stop(root=root)
    assert braked.blocked and BRAKE_REFUSAL in braked.stderr, braked.stderr
    assert FRESHNESS_REFUSAL not in braked.stderr, "a run already told is not told again"


def test_a_linked_worktree_gets_the_lag_line_only(tmp_path: Path, recorder: GitRecorder) -> None:
    """Glossary "Checkout" (DL-008): in a `git worktree add` checkout of a stale clone, with a run there that claimed
    work and acknowledged its contract, session start prints the lag report and no verdict; the loop gate's refusal
    is the brake's; neither gate starts a verdict call; the log line carries the key and no verdict."""
    assert hasattr(lib, "is_main_checkout")
    main = released_checkout(root=tmp_path / "machine", base=base_files(), releases={ORIGIN: tag_release()})
    linked = tmp_path / "linked"
    main.git("worktree", "add", "-q", "-b", LINKED_BRANCH, str(linked), "HEAD")
    assert not lib.is_main_checkout(project_dir=linked), "a linked worktree's .git is a file"
    run_dir = claimed_run(root=linked)
    started = session_start(root=linked)
    stopped = stop(root=linked)
    text = flat(text=started.stdout)
    head = STALE_HEAD_LINE.format(ref=TRUNK_FULL_REF, trunk=TAG_NEW, local=TAG_OLD)
    assert head in text, f"the lag report {head!r} is printed in a linked worktree too: {started.stdout}"
    assert [sentence for sentence in VERDICT_SENTENCES if sentence in text] == [], "no verdict in a linked worktree"
    assert MERGE_FF not in started.stdout, "no move is offered in a linked worktree"
    assert stopped.blocked and BRAKE_REFUSAL in stopped.stderr, stopped.stderr
    assert FRESHNESS_REFUSAL not in stopped.stderr, "a linked worktree never refuses on account of a release"
    assert acknowledgements(run_dir=run_dir) == []
    subcommands = set(recorder.subcommands())
    assert REV_PARSE in subcommands, "the recorder sees the gates' git processes"
    assert subcommands.isdisjoint(VERDICT_SUBCOMMANDS), f"no verdict call in a linked worktree: {sorted(subcommands)}"
    injected = logged(root=linked, hook=REINJECT_HOOK, decision=INJECTED)
    keyed = [detail for detail in injected if LOG_TRUNK.format(key=TAG_NEW) in detail]
    assert keyed != [], f"the log line carries the key: {injected}"
    verdicts = [LOG_VERDICT_FIELD.format(verdict=name) for name in EVERY_VERDICT]
    assert [detail for detail in keyed if any(named in detail for named in verdicts)] == [], "no verdict is logged"


def test_a_recorded_single_run_spec_logs_the_verdict_and_the_key(tmp_path: Path) -> None:
    """AC-5.2, design D6 (verifier R5): a session with no registered run beside a recorded single-run spec state,
    `<config_dir>/agent-state/spec-conductor/workflow_state.md`, gets that state at session start and logs
    UNREGISTERED_SINGLETON; in a stale main checkout that line carries the verdict and the key as well."""
    root = tmp_path / "machine"
    released_checkout(root=root, base=base_files(), releases={ORIGIN: tag_release()})
    spec_state = root / lib.CLAUDE.config_dir / AGENT_STATE / lib.SINGLETON_DIRNAME / lib.STATE_FILENAME
    StateTree(root=root, now=time.time()).state(path=spec_state, fields=spec_state_fields(session=SID), fresh=True)
    started = session_start(root=root)
    assert SINGLETON_RECORDED in started.stdout, f"session start restores the single-run spec state: {started.stdout}"
    singleton = logged(root=root, hook=REINJECT_HOOK, decision=UNREGISTERED_SINGLETON)
    verdict_logged = LOG_VERDICT.format(verdict=FOLLOW_NAME, key=TAG_NEW)
    assert [detail for detail in singleton if verdict_logged in detail] != [], f"{verdict_logged!r} in {singleton}"


def test_hold_only_logs_at_stop_and_names_the_runs(tmp_path: Path) -> None:
    """AC-3.6: on HOLD, session start says there is nothing to do and names the holding run. At every Stop the loop
    gate refuses nothing on account of the release, writes one FRAMEWORK_HOLD line naming the run and the key, and
    writes no acknowledgement, so the brake decides."""
    assert hasattr(lib, HOLD_NAME)
    root = tmp_path / "machine"
    _, run_dir = GATE_CASES[HOLD_NAME].build(root=root)
    started = session_start(root=root)
    text = flat(text=started.stdout)
    assert HOLD_SENTENCE in text and OTHER_RUN8 in text, started.stdout
    assert MERGE_FF not in started.stdout, "nothing to do: no move is offered"
    names = (LOG_HELD_BY.format(runs=OTHER_RUN8), LOG_TRUNK.format(key=TAG_NEW))
    for stops in range(1, HOLD_STOPS + 1):
        stopped = stop(root=root)
        assert stopped.blocked and BRAKE_REFUSAL in stopped.stderr, stopped.stderr
        assert FRESHNESS_REFUSAL not in stopped.stderr, "HOLD refuses nothing on account of the release"
        holds = logged(root=root, hook=LOOP_HOOK, decision=FRAMEWORK_DECISION.format(verdict=HOLD_NAME))
        assert len(holds) == stops, f"one FRAMEWORK_HOLD line per Stop: {holds}"
        assert [detail for detail in holds if not all(name in detail for name in names)] == [], holds
        assert acknowledgements(run_dir=run_dir) == [], "HOLD writes no acknowledgement"


@pytest.mark.parametrize(argnames="failed_call", argvalues=VERDICT_CALLS)
def test_a_failed_verdict_call_is_unchecked(failed_call: str, tmp_path: Path, recorder: GitRecorder) -> None:
    """AC-4.3: a verdict call that answers a status git does not define for it (the recorder answers 128 for a
    `merge-base`, a `diff` or a `status`) gives UNCHECKED; the loop gate then refuses nothing on account of the
    release, logs FRAMEWORK_UNCHECKED with the key and writes no `framework-ack-*` file, so the brake decides."""
    assert hasattr(lib, UNCHECKED_NAME)
    assert hasattr(lib, "framework_follow_verdict")
    root = tmp_path / "machine"
    checkout, run_dir = follow_fixture(root=root)
    recorder.forced[failed_call] = GIT_ERROR_STATUS
    verdict = fixture_verdict(checkout=checkout)
    assert failed_call in recorder.subcommands(), f"the verdict made the {failed_call} call"
    assert verdict.verdict == lib.UNCHECKED
    stopped = stop(root=root)
    assert stopped.blocked and BRAKE_REFUSAL in stopped.stderr, stopped.stderr
    assert FRESHNESS_REFUSAL not in stopped.stderr, "UNCHECKED refuses nothing on account of the release"
    assert acknowledgements(run_dir=run_dir) == [], "UNCHECKED writes no acknowledgement"
    unchecked = logged(root=root, hook=LOOP_HOOK, decision=FRAMEWORK_DECISION.format(verdict=UNCHECKED_NAME))
    assert [detail for detail in unchecked if LOG_TRUNK.format(key=TAG_NEW) in detail] != [], unchecked


@pytest.mark.parametrize(argnames="verdict_name", argvalues=REFUSING_VERDICTS)
def test_at_cap_the_notice_auto_acks_and_falls_through(verdict_name: str, tmp_path: Path) -> None:
    """UB-4: at the block cap the loop gate writes the run's acknowledgement of the release itself, keyed on the
    trunk's tag, logs FRAMEWORK_AUTO_ACK and falls through to the brake, which stands down at the cap."""
    assert hasattr(lib, verdict_name)
    case = GATE_CASES[verdict_name]
    root = tmp_path / "machine"
    _, run_dir = case.build(root=root)
    state_base = root / lib.CLAUDE.config_dir / AGENT_STATE
    counter = lib.counter_path(base=state_base, name=LOOP_COUNTER, session=SID)
    write_text(path=counter, text=str(lib.DEFAULT_BLOCK_CAP))
    stopped = stop(root=root)
    assert stopped.exit_code == 0 and STAND_DOWN in stopped.stderr, "at the cap the brake stands down"
    assert FRESHNESS_REFUSAL not in stopped.stderr
    assert acknowledgements(run_dir=run_dir) == [ACK_NAME.format(key=case.key)], "the gate acknowledges the release"
    assert logged(root=root, hook=LOOP_HOOK, decision=AUTO_ACK_DECISION) != []


@pytest.mark.parametrize(argnames="verdict_name", argvalues=list(GATE_CASES))
def test_no_hook_moves_the_checkout(verdict_name: str, tmp_path: Path, recorder: GitRecorder) -> None:
    """UB-5 (pins today's behaviour): whatever the verdict, neither gate starts a git process that moves the
    checkout, its index or a ref, and HEAD, its branch, the trunk ref and `git status` are as they were."""
    assert hasattr(lib, verdict_name)
    assert hasattr(lib, "framework_follow_verdict")
    case = GATE_CASES[verdict_name]
    root = tmp_path / "machine"
    checkout, _ = case.build(root=root)
    recorder.forced.update(case.forced)
    assert fixture_verdict(checkout=checkout).verdict == getattr(lib, verdict_name), "the fixture faces its verdict"
    before = checkout_state(checkout=checkout)
    recorder.calls.clear()
    session_start(root=root)
    stop(root=root)
    assert REV_PARSE in recorder.subcommands(), "the recorder sees the gates' git processes"
    assert [call.argv for call in recorder.calls if call.subcommand in MOVE_SUBCOMMANDS] == []
    assert checkout_state(checkout=checkout) == before, "the checkout is where it was"


# =====================================================================================================================
# Issue #182 AC-1.2, AC-1.4, AC-1.5 — the readers under a framework root (#182 design D5)
# =====================================================================================================================


def assert_gained_keyword(function: Callable[..., object], name: str) -> None:
    """#182 design D5: a parameter a reader gains is keyword-only and defaults to None, which means the
    `project_dir` it is given today. Asserted before the keyword is passed."""
    parameters = inspect.signature(function).parameters
    assert name in parameters, f"the reader takes {name} (#182 design D5), not only {list(parameters)}"
    parameter = parameters[name]
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY, f"{name} is keyword-only, not {parameter.kind}"
    assert parameter.default is None, f"{name} defaults to None, the project directory, not {parameter.default!r}"


def seed_live_run(tree: StateTree, host: lib.Host, session: str) -> None:
    """Another session's run, registered on `host` in `tree` as the seed registers it, working, every sign of life
    fresh: a run that holds a contract change wherever it is read."""
    run_dir = tree.register(host=host, session=session, heartbeat_fresh=True)
    tree.state(path=run_dir / lib.RESUME_FILENAME, fields=resume_fields(session=session), fresh=True)
    tree.state(path=run_dir / lib.STATE_FILENAME, fields=seeded_workflow_fields(session=session), fresh=True)


def test_the_release_marker_is_read_under_the_root_and_the_refs_in_the_project(tmp_path: Path) -> None:
    """Issue #182 AC-1.4, AC-1.5 (design D5): `framework_stale(marker_dir=<root>)` compares the root's marker with
    the project's trunk. The root runs TAG_OLD; the project's working tree and its trunk both name TAG_NEW; the root
    is a checkout whose own trunk names ROOT_TRUNK_TAG. So the answer is stale from TAG_OLD to TAG_NEW on the
    project's `origin/main`: the project's marker would give no answer, the root's refs ROOT_TRUNK_TAG. Without
    `marker_dir` the marker is the project's, as today."""
    assert_gained_keyword(function=lib.framework_stale, name=MARKER_DIR)
    project = released_checkout(
        root=tmp_path / "target", base=base_files(tag=TAG_NEW), releases={ORIGIN: tag_release(tag=TAG_NEW)}
    )
    root = released_checkout(
        root=tmp_path / "root", base=base_files(tag=TAG_OLD), releases={ORIGIN: tag_release(tag=ROOT_TRUNK_TAG)}
    )
    assert lib.local_marker(project_dir=root.root, host=lib.CLAUDE) == marker_line(tag=TAG_OLD)
    assert lib.local_marker(project_dir=project.root, host=lib.CLAUDE) == marker_line(tag=TAG_NEW)
    version = lib.contract_version(project_dir=root.root, host=lib.CLAUDE)
    today = lib.framework_stale(project_dir=project.root, local_version=version, host=lib.CLAUDE)
    assert today is None, (
        f"without marker_dir the project's own marker is read: it is at its trunk's release, {today!r}"
    )
    stale = lib.framework_stale(project_dir=project.root, local_version=version, host=lib.CLAUDE, marker_dir=root.root)
    assert stale == lib.FrameworkStale(
        ref=TRUNK_REF,
        trunk_contract=CONTRACT_OLD,
        local_contract=CONTRACT_OLD,
        trunk_tag=TAG_NEW,
        local_tag=TAG_OLD,
        contract_change=False,
    ), f"the root's marker against the project's trunk, not {stale!r}"


def test_live_runs_are_read_under_the_root_for_claude_code_and_in_the_project_for_kiro(tmp_path: Path) -> None:
    """Issue #182 AC-1.2, AC-1.5, UB-4 (design D5): `live_unparked_runs(framework_root=<root>)` reads Claude Code's
    registry and single-run spec state under the root and Kiro's under the project directory. A Claude Code run in
    the project's agent state and a Kiro run in the root's hold nothing then. Without `framework_root` every host is
    read under the project directory, as today."""
    assert_gained_keyword(function=lib.live_unparked_runs, name=FRAMEWORK_ROOT)
    now = time.time()
    project = StateTree(root=tmp_path / "target", now=now)
    root = StateTree(root=tmp_path / "root", now=now)
    seed_live_run(tree=root, host=lib.CLAUDE, session=ROOT_CLAUDE_SID)
    seed_live_run(tree=project, host=lib.CLAUDE, session=PROJECT_CLAUDE_SID)
    seed_live_run(tree=project, host=lib.KIRO, session=PROJECT_KIRO_SID)
    seed_live_run(tree=root, host=lib.KIRO, session=ROOT_KIRO_SID)
    spec_state = root.root / lib.CLAUDE.config_dir / AGENT_STATE / lib.SINGLETON_DIRNAME / lib.STATE_FILENAME
    root.state(path=spec_state, fields=spec_state_fields(session=OTHER_SID), fresh=True)
    today = lib.live_unparked_runs(project_dir=project.root, session=SID, now=now)
    assert today == (PROJECT_CLAUDE_SID[:8], PROJECT_KIRO_SID[:8]), "without framework_root the project is read"
    under_root = lib.live_unparked_runs(project_dir=project.root, session=SID, now=now, framework_root=root.root)
    assert under_root == (ROOT_CLAUDE_SID[:8], PROJECT_KIRO_SID[:8], SPEC_RUN), (
        "Claude Code's runs and spec state under the root, Kiro's in the project"
    )
