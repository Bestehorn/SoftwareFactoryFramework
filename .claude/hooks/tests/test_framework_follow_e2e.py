"""End-to-end check of issue #92 (AC-6.1): a machine follows a landed framework update through the real hooks.

design § End-to-end check (`.claude/specs/issue-92-follow-landed-update/design.md`). A bare remote, a publisher clone
that pushes a release, and a machine clone that fetches it. The machine's own copy of the hooks runs as a child
process, as the harness spawns it: `hooks.py session-start | stop` (`kiro_hooks.py agentSpawn | stop` for Kiro), the
payload on stdin, the machine clone as the working directory, and no project-dir, PYTHONPATH or block-cap variable in
its environment. Every event of a scenario carries the session id of its first session start. Only local git and
child processes are used, so the check runs offline.

The baseline is taken after the first session start, so the files that start writes (the local settings file, the
hooks' bytecode) do not count: "unchanged" compares HEAD and `git status --porcelain` with it. Phrases are matched on
whitespace-normalized output, so a wrapped message line does not decide a row; the printed command is matched as one
exact line.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence

import hooklib as lib

HOOKS_SOURCE = Path(__file__).resolve().parent.parent
#: What `test_reinject.copy_hooks` leaves out of the copy; the revision notice is copied back on its own.
COPY_IGNORED = ("tests", "__pycache__", "*.sh", "*.md")
NOTICE_FILENAME = "REVISION_NOTICE.md"
CONTRACT_FILENAME = "CONTRACT_VERSION"
MARKER_FILENAME = "FRAMEWORK_COMMIT"

# --- git --------------------------------------------------------------------------------------------------------------
GIT = "git"
GIT_TIMEOUT_SECONDS = 60
GIT_REQUIRED = "git must be on PATH: the hooks read tracking refs and the test runs the printed fast-forward"
GIT_VERSION_RE = re.compile(r"git version (?P<major>[0-9]+)\.(?P<minor>[0-9]+)")
GIT_MINIMUM = (2, 27)  # the first git with `merge --no-autostash` (design § Operability)
IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false")
#: Each fixture repository's own config, so the hooks' git calls and the printed command see it too: a host-wide
#: `core.autocrlf=true` must not rewrite a blob, a machine-wide git hook must not run against a fixture, and a host's
#: global ignore file (`~/.config/git/ignore`) must not hide an untracked path from the verdict.
REPOSITORY_CONFIG = (
    ("core.autocrlf", "false"),
    ("user.name", "t"),
    ("user.email", "t@t"),
    ("commit.gpgsign", "false"),
)
HOOKS_PATH_KEY = "core.hooksPath"
EXCLUDES_FILE_KEY = "core.excludesFile"
TRUNK = "main"
TRUNK_HEAD = "refs/heads/main"
ORIGIN = "origin"
TRUNK_FULL_REF = "refs/remotes/origin/main"
STATUS_ARGS = ("status", "--porcelain", "--untracked-files=normal")

# --- the framework files of the fixture -------------------------------------------------------------------------------
MARKER_SHA = "0123456789abcdef0123456789abcdef01234567"  # pragma: allowlist secret
MARKER_DATE = "2026-12-21"
TAG_OLD = "v2026.12.21.2"
TAG_NEW = "v2026.12.21.10"
CONTRACT_OLD = "C-1"
CONTRACT_NEW = "C-2"
GITIGNORE = ".gitignore"
AGENT_STATE = "agent-state"
RULE_FILENAME = "follow.md"  # the file the release adds, under the host's rules directory
RELEASED_RULE = "released with the framework\n"
LOCAL_RULE = "this machine's own rule\n"
LOCAL_WORK = "docs/local.md"
LOCAL_WORK_TEXT = "committed on this machine only\n"

# --- the runs ---------------------------------------------------------------------------------------------------------
SID = "e2e92000-1111-2222-3333-444455556666"
OTHER_SID = "feed5678-aaaa-bbbb-cccc-ddddeeeeffff"
OTHER_RUN = "feed5678"
RUNS = "runs"
REGISTRY_FILE = "registry.json"
ENTRY_SESSION_ID = "session_id"
ENTRY_RUN_ID = "run_id"
ENTRY_CWD = "cwd"
ENTRY_STATE_DIR = "state_dir"
ENTRY_STATUS = "status"
ENTRY_STARTED_AT = "started_at"
ENTRY_HEARTBEAT = "last_heartbeat"
SEEDED_STATUS = "starting"  # what gate_session_register seeds every session with
HEARTBEAT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
#: Appended to this session's seeded resume_state.md, so the loop gate holds the run (design § End-to-end check).
CLAIMED_WORK = "\nStatus: IN_PROGRESS\nCURRENT_ISSUE: 1\n"
PARKED = "\nPhase: PARKED\n"
OTHER_RESUME = (
    "# Resume state\n"
    f"SESSION_ID: {OTHER_SID}\n"
    f"RUN_ID: {OTHER_RUN}\n"
    "MODE: ISSUE_LOOP\n"
    "Status: IN_PROGRESS\n"
    "Phase: FIX\n"
    "CURRENT_ISSUE: 2\n"
    "AWAITING_USER: none\n"
)
OTHER_SEEDED_WORKFLOW = (
    "# Workflow state\n"
    f"SESSION_ID: {OTHER_SID}\n"
    f"RUN_ID: {OTHER_RUN}\n"
    "CURRENT_SPEC:\n"
    "Phase: NOT_STARTED\n"
    "Status: NOT_STARTED\n"
    "CURRENT_TASK: none\n"
)
DECISIONS_DIRNAME = ".hook-decisions"  # hooklib.decision_log: one `<UTC date>.log` per day
DECISION_LOG_GLOB = "*.log"
DECISION_SEPARATOR = "\t"
DECISION_GATE_FIELD = 1
DECISION_FIELD = 2
LOOP_GATE = "issue-loop-gate"
FRAMEWORK_ACK_GLOB = "framework-ack-*"

# --- the child processes and their payloads ---------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
CHILD_ENVIRONMENT_REMOVED = frozenset(
    {
        lib.CLAUDE.project_dir_env,
        lib.KIRO.project_dir_env,
        "PYTHONPATH",
        lib.CLAUDE.block_cap_env,
        lib.KIRO.block_cap_env,
    }
)
OUTPUT_ENCODING = "utf-8"
PAYLOAD_SESSION_ID = "session_id"
PAYLOAD_CWD = "cwd"
PAYLOAD_EVENT = "hook_event_name"
PAYLOAD_SOURCE = "source"
EXIT_ALLOW = 0
EXIT_BLOCK = 2
SESSION_START_CAP_BYTES = 10000  # the context cap `test_reinject.py` case 6c asserts
KIRO_DECISION = "decision"
KIRO_BLOCK = "block"
KIRO_REASON = "reason"

# --- what the hooks print (design D5, D6) -----------------------------------------------------------------------------
STALE_HEAD = "FRAMEWORK STALE"
CARRIES_RELEASE = "carries release {tag}"
CHECKOUT_RUNS = "this checkout runs {tag}"
CONTRACT_LAG = "CONTRACT_VERSION {local} -> {trunk}"
MERGE_FF = "merge --ff-only"
FOLLOW_MOVE = "merge --ff-only --no-overwrite-ignore --no-autostash " + TRUNK_FULL_REF
FOLLOW_LINE = 'git -C "{checkout}" ' + FOLLOW_MOVE
FOLLOW_COMMAND_RE = re.compile(r'git -C "(?P<checkout>[^"]+)" (?P<move>' + re.escape(FOLLOW_MOVE) + r")")
NOTICE_PATH = "{hooks_dir}/" + NOTICE_FILENAME
CONTRACT_IN_FORCE = "Continuous work is in force"
INTERNAL_ERROR = "skipped after an internal error"
ACK_FILE = "framework-ack-{key}"
FRESHNESS_REFUSAL = "FRAMEWORK REVISION"
NOTHING_TO_DO = "Nothing to do"
HOLD_DECISION = "FRAMEWORK_HOLD"
BRAKE_REFUSAL = "records itself as UNFINISHED"
BLOCKED_SENTENCE = "modified, staged or untracked here"
UPDATE_ISSUE = "Framework update to {tag}"
AWAITING_INSTRUCTION = "AWAITING_USER: waiting for the checkout to be updated to framework {key}"
DIVERGED_SENTENCE = "HEAD is not an ancestor of"


@dataclass(frozen=True)
class Client:
    """How one client spawns the hooks: its host, its dispatcher, and the argv event and payload name of each event."""

    host: lib.Host
    dispatcher: str
    start_event: str
    start_name: str
    stop_event: str
    stop_name: str
    source: Optional[str]  # the session start's `source`; Kiro's agentSpawn sends none


CLAUDE_CLIENT = Client(
    host=lib.CLAUDE,
    dispatcher="hooks.py",
    start_event="session-start",
    start_name="SessionStart",
    stop_event="stop",
    stop_name="Stop",
    source="startup",
)
KIRO_CLIENT = Client(
    host=lib.KIRO,
    dispatcher="kiro_hooks.py",
    start_event="agentSpawn",
    start_name="agentSpawn",
    stop_event="stop",
    stop_name="stop",
    source=None,
)


@dataclass(frozen=True)
class HookRun:
    """One child process of the dispatcher, its output decoded as UTF-8."""

    exit_code: int
    stdout: str
    stderr: str
    stdout_bytes: int


@dataclass(frozen=True)
class Snapshot:
    """The checkout's state that no hook may change (UB-5)."""

    head: str
    status: str


def write_text(path: Path, text: str) -> None:
    """Write `text` byte for byte, LF line endings, creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding=OUTPUT_ENCODING))


def marker_text(tag: str) -> str:
    """The marker's one line, `<sha> <YYYY-MM-DD> <release tag>` (requirements Glossary "Marker")."""
    return f"{MARKER_SHA} {MARKER_DATE} {tag}\n"


def copy_hooks(destination: Path) -> None:
    """A copy of the hooks directory, made as `test_reinject.copy_hooks` makes it."""
    shutil.copytree(src=str(HOOKS_SOURCE), dst=str(destination), ignore=shutil.ignore_patterns(*COPY_IGNORED))
    shutil.copy2(src=str(HOOKS_SOURCE / NOTICE_FILENAME), dst=str(destination / NOTICE_FILENAME))


def flat(text: str) -> str:
    return " ".join(text.split())


def assert_holds(text: str, phrases: Sequence[str], what: str) -> None:
    missing = [phrase for phrase in phrases if flat(text=phrase) not in flat(text=text)]
    assert not missing, f"{what} lacks {missing}:\n{text}"


def assert_lacks(text: str, phrases: Sequence[str], what: str) -> None:
    present = [phrase for phrase in phrases if flat(text=phrase) in flat(text=text)]
    assert not present, f"{what} holds {present}:\n{text}"


def assert_stale_head(text: str, what: str, contract_change: bool = False) -> None:
    """The lag report of design D6 (AC-5.2): both release tags, and both contracts when they differ."""
    phrases = [STALE_HEAD, CARRIES_RELEASE.format(tag=TAG_NEW), CHECKOUT_RUNS.format(tag=TAG_OLD)]
    if contract_change:
        phrases.append(CONTRACT_LAG.format(local=CONTRACT_OLD, trunk=CONTRACT_NEW))
    assert_holds(text=text, phrases=phrases, what=what)


class Machine:
    """The bare remote, the publisher and the machine clone of design § End-to-end check, for one client."""

    def __init__(self, root: Path, client: Client) -> None:
        self.root = root
        self.client = client
        self.host = client.host
        self.remote = root / "remote.git"
        self.publisher = root / "publisher"
        self.checkout = root / "machine"
        self.no_hooks = root / "no-hooks"
        self.no_excludes = root / "no-excludes"

    # --- git ----------------------------------------------------------------------------------------------------------

    def git(self, repository: Path, args: Sequence[str]) -> str:
        """A git call with the fixture's identity options and an empty hooks directory; it must exit 0."""
        completed = subprocess.run(
            args=[GIT, "-C", str(repository), *IDENTITY, "-c", f"{HOOKS_PATH_KEY}={self.no_hooks.as_posix()}", *args],
            capture_output=True,
            encoding=OUTPUT_ENCODING,
            errors="replace",
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
        assert completed.returncode == 0, (
            f"git {' '.join(args)} exited {completed.returncode}: {completed.stdout}{completed.stderr}"
        )
        return completed.stdout

    def configure(self, repository: Path) -> None:
        own = ((HOOKS_PATH_KEY, self.no_hooks.as_posix()), (EXCLUDES_FILE_KEY, self.no_excludes.as_posix()))
        for name, value in (*REPOSITORY_CONFIG, *own):
            self.git(repository=repository, args=("config", name, value))

    def commit(self, repository: Path, message: str) -> None:
        self.git(repository=repository, args=("add", "-A"))
        self.git(repository=repository, args=("commit", "-q", "-m", message))

    def head(self) -> str:
        return self.git(repository=self.checkout, args=("rev-parse", "HEAD")).strip()

    def trunk(self) -> str:
        return self.git(repository=self.checkout, args=("rev-parse", TRUNK_FULL_REF)).strip()

    def snapshot(self) -> Snapshot:
        return Snapshot(head=self.head(), status=self.git(repository=self.checkout, args=STATUS_ARGS))

    def assert_git_ready(self) -> None:
        """git on PATH, and new enough for the printed fast-forward (design § Operability). Never a skip."""
        assert shutil.which(cmd=GIT) is not None, GIT_REQUIRED
        said = self.git(repository=self.root, args=("--version",))
        version = GIT_VERSION_RE.search(said)
        assert version is not None, f"`git --version` printed no version: {said!r}"
        found = (int(version.group("major")), int(version.group("minor")))
        assert found >= GIT_MINIMUM, f"git {found} is older than {GIT_MINIMUM}, the first with merge --no-autostash"

    # --- the fixture --------------------------------------------------------------------------------------------------

    @property
    def marker(self) -> str:
        return f"{self.host.config_dir}/{MARKER_FILENAME}"

    @property
    def contract(self) -> str:
        return f"{self.host.hooks_dir}/{CONTRACT_FILENAME}"

    @property
    def rule(self) -> str:
        return f"{self.host.rules_dir}/{RULE_FILENAME}"

    def write(self, repository: Path, files: Mapping[str, str]) -> None:
        for relative, text in files.items():
            write_text(path=repository / relative, text=text)

    def new_repository(self, path: Path, bare: bool) -> None:
        """`git init`, then HEAD on `main` (a symbolic ref, so no `init -b`, which needs git 2.28)."""
        self.git(repository=self.root, args=("init", "-q", *(("--bare",) if bare else ()), str(path)))
        self.git(repository=path, args=("symbolic-ref", "HEAD", TRUNK_HEAD))
        self.configure(repository=path)

    def build(self, release_contract: str = CONTRACT_OLD) -> Machine:
        """The remote, the publisher's first commit, the machine's clone of it, then the release, pushed and fetched.
        A release whose contract is not CONTRACT_OLD is a contract change (design D2)."""
        self.root.mkdir(parents=True)
        self.no_hooks.mkdir()
        write_text(path=self.no_excludes, text="")
        self.assert_git_ready()
        self.new_repository(path=self.remote, bare=True)
        self.new_repository(path=self.publisher, bare=False)
        self.git(repository=self.publisher, args=("remote", "add", ORIGIN, str(self.remote)))
        copy_hooks(destination=self.publisher / self.host.hooks_dir)
        self.write(
            repository=self.publisher,
            files={
                GITIGNORE: f"{self.host.config_dir}/{AGENT_STATE}/\n",
                self.contract: CONTRACT_OLD + "\n",
                self.marker: marker_text(tag=TAG_OLD),
            },
        )
        self.commit(repository=self.publisher, message="framework at the old release")
        self.git(repository=self.publisher, args=("push", "-q", ORIGIN, TRUNK))
        self.git(repository=self.root, args=("clone", "-q", str(self.remote), str(self.checkout)))
        self.configure(repository=self.checkout)
        release = {self.marker: marker_text(tag=TAG_NEW), self.rule: RELEASED_RULE}
        if release_contract != CONTRACT_OLD:
            release[self.contract] = release_contract + "\n"
        self.write(repository=self.publisher, files=release)
        self.commit(repository=self.publisher, message="release")
        self.git(repository=self.publisher, args=("push", "-q", ORIGIN, TRUNK))
        self.git(repository=self.checkout, args=("fetch", "-q", ORIGIN))
        assert self.head() != self.trunk(), "the machine is behind the fetched release"
        return self

    # --- agent state --------------------------------------------------------------------------------------------------

    @property
    def orchestrator(self) -> Path:
        return self.checkout / self.host.config_dir / AGENT_STATE / lib.ORCHESTRATOR_DIRNAME

    def run_dir(self, session: str) -> Path:
        return self.orchestrator / RUNS / session[:8]

    def claim_work(self) -> None:
        """This session's seeded run claims an issue and works it, so the loop gate holds the run."""
        resume = self.run_dir(session=SID) / lib.RESUME_FILENAME
        assert resume.is_file(), f"the first session start seeds {resume}"
        with resume.open(mode="a", encoding=OUTPUT_ENCODING) as handle:
            handle.write(CLAIMED_WORK)

    def seed_other_run(self) -> Path:
        """Another session's run, registered as the seed registers one (`status: starting`, a fresh heartbeat), at
        work under a loop MODE beside its seeded workflow_state.md; -> its resume_state.md."""
        stamp = time.strftime(HEARTBEAT_FORMAT, time.gmtime())
        entry = {
            ENTRY_SESSION_ID: OTHER_SID,
            ENTRY_RUN_ID: OTHER_RUN,
            ENTRY_CWD: str(self.checkout),
            ENTRY_STATE_DIR: f"{RUNS}/{OTHER_RUN}/",
            ENTRY_STATUS: SEEDED_STATUS,
            ENTRY_STARTED_AT: stamp,
            ENTRY_HEARTBEAT: stamp,
        }
        write_text(path=self.orchestrator / REGISTRY_FILE, text=json.dumps(obj={OTHER_SID: entry}, indent=2))
        run_dir = self.run_dir(session=OTHER_SID)
        write_text(path=run_dir / lib.STATE_FILENAME, text=OTHER_SEEDED_WORKFLOW)
        write_text(path=run_dir / lib.RESUME_FILENAME, text=OTHER_RESUME)
        return run_dir / lib.RESUME_FILENAME

    def decisions(self, gate: str, decision: str) -> List[str]:
        """The hook decision-log lines of `gate` recording `decision`, across every day's log."""
        found: List[str] = []
        for log in sorted((self.orchestrator / DECISIONS_DIRNAME).glob(DECISION_LOG_GLOB)):
            for line in log.read_text(encoding=OUTPUT_ENCODING).splitlines():
                fields = line.split(DECISION_SEPARATOR)[: DECISION_FIELD + 1]
                if fields[DECISION_GATE_FIELD:] == [gate, decision]:
                    found.append(line)
        return found

    # --- the hooks ----------------------------------------------------------------------------------------------------

    def hook(self, event: str, name: str, source: Optional[str]) -> HookRun:
        """The machine's own dispatcher as a child process, as the harness spawns it."""
        payload: Dict[str, str] = {PAYLOAD_SESSION_ID: SID, PAYLOAD_CWD: str(self.checkout), PAYLOAD_EVENT: name}
        if source is not None:
            payload[PAYLOAD_SOURCE] = source
        environment = {key: value for key, value in os.environ.items() if key not in CHILD_ENVIRONMENT_REMOVED}
        completed = subprocess.run(
            args=[sys.executable, str(self.checkout / self.host.hooks_dir / self.client.dispatcher), event],
            input=json.dumps(obj=payload).encode(encoding=OUTPUT_ENCODING),
            capture_output=True,
            cwd=str(self.checkout),
            env=environment,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )
        return HookRun(
            exit_code=completed.returncode,
            stdout=completed.stdout.decode(encoding=OUTPUT_ENCODING, errors="replace"),
            stderr=completed.stderr.decode(encoding=OUTPUT_ENCODING, errors="replace"),
            stdout_bytes=len(completed.stdout),
        )

    def session_start(self) -> HookRun:
        started = self.hook(event=self.client.start_event, name=self.client.start_name, source=self.client.source)
        assert started.exit_code == EXIT_ALLOW, f"a session start exits 0, not {started.exit_code}:\n{started.stderr}"
        return started

    def stop(self) -> HookRun:
        return self.hook(event=self.client.stop_event, name=self.client.stop_name, source=None)


def assert_follow_command(machine: Machine, text: str, what: str) -> List[str]:
    """The FOLLOW command of design D5 is printed as one exact line, followed by the instruction to read the revision
    notice (AC-2.2); -> that command as an argv."""
    expected = FOLLOW_LINE.format(checkout=machine.checkout)
    moves = [line.strip() for line in text.splitlines() if MERGE_FF in line]
    assert expected in moves, f"{what} prints the exact line {expected!r}; its move lines are {moves}:\n{text}"
    notice = NOTICE_PATH.format(hooks_dir=machine.host.hooks_dir)
    assert text.rfind(notice) > text.find(expected), f"{what} names {notice} after the command:\n{text}"
    printed = FOLLOW_COMMAND_RE.fullmatch(expected)
    assert printed is not None, f"the expected line has design D5's form: {expected!r}"
    return [GIT, "-C", printed.group("checkout"), *printed.group("move").split()]


def assert_refused(stopped: HookRun, why: str) -> None:
    assert stopped.exit_code == EXIT_BLOCK, f"{why}: the stop exits {stopped.exit_code}, not 2:\n{stopped.stderr}"


def assert_under_the_cap(started: HookRun, what: str) -> None:
    assert started.stdout_bytes < SESSION_START_CAP_BYTES, (
        f"{what} prints {started.stdout_bytes} bytes, at or over the {SESSION_START_CAP_BYTES}-byte context cap"
    )


def assert_unchanged(machine: Machine, baseline: Snapshot, what: str) -> None:
    after = machine.snapshot()
    assert after.head == baseline.head, f"{what} moved HEAD from {baseline.head} to {after.head}"
    assert after.status == baseline.status, f"{what} changed the working tree:\n{baseline.status}\n->\n{after.status}"


def test_follow_then_the_printed_command_brings_the_checkout_current(tmp_path: Path) -> None:
    """Scenario 1 (AC-2.1, AC-2.2, AC-2.3, AC-5.2): a strictly-behind machine is told the fast-forward, the loop
    gate refuses once naming the release's acknowledgement, and the printed command brings the checkout current."""
    machine = Machine(root=tmp_path / "e2e", client=CLAUDE_CLIENT).build()
    started = machine.session_start()
    assert_stale_head(text=started.stdout, what="the session start")
    move = assert_follow_command(machine=machine, text=started.stdout, what="the session start")
    assert_under_the_cap(started=started, what="the session start")
    machine.claim_work()

    stopped = machine.stop()
    assert_refused(stopped=stopped, why="the loop gate refuses once for the release")
    assert_holds(text=stopped.stderr, phrases=(ACK_FILE.format(key=TAG_NEW),), what="the Stop refusal")

    moved = subprocess.run(
        args=move,
        capture_output=True,
        encoding=OUTPUT_ENCODING,
        errors="replace",
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert moved.returncode == 0, f"the printed command exited {moved.returncode}: {moved.stdout}{moved.stderr}"
    assert machine.head() == machine.trunk(), "the checkout is at the fetched release"

    current = machine.session_start()
    assert_holds(text=current.stdout, phrases=(CONTRACT_IN_FORCE,), what="the next session start")
    assert_lacks(text=current.stdout, phrases=(STALE_HEAD,), what="the next session start")
    assert_lacks(text=current.stderr, phrases=(INTERNAL_ERROR,), what="the next session start's stderr")


def test_hold_waits_for_a_live_run_and_follows_once_it_parks(tmp_path: Path) -> None:
    """Scenario 2 (AC-3.2 to AC-3.6, UB-5): a contract change waits while another registered run is live and not
    parked; the loop gate only logs it; once that run parks, the session start prints the fast-forward."""
    machine = Machine(root=tmp_path / "e2e", client=CLAUDE_CLIENT).build(release_contract=CONTRACT_NEW)
    other = machine.seed_other_run()
    started = machine.session_start()
    assert_stale_head(text=started.stdout, what="the session start", contract_change=True)
    assert_holds(text=started.stdout, phrases=(NOTHING_TO_DO, OTHER_RUN), what="the session start")
    assert_lacks(text=started.stdout, phrases=(MERGE_FF,), what="the session start")
    machine.claim_work()
    baseline = machine.snapshot()

    stopped = machine.stop()
    assert_lacks(text=stopped.stderr, phrases=(FRESHNESS_REFUSAL,), what="the Stop")
    assert_refused(stopped=stopped, why="the brake decides the stop of a run that claimed work")
    assert_holds(text=stopped.stderr, phrases=(BRAKE_REFUSAL,), what="the Stop")
    held = machine.decisions(gate=LOOP_GATE, decision=HOLD_DECISION)
    assert len(held) == 1, f"one {HOLD_DECISION} line for one Stop, not {held}"
    assert OTHER_RUN in held[0], f"the {HOLD_DECISION} line names the run that holds the release: {held[0]}"
    acknowledged = sorted(machine.run_dir(session=SID).glob(FRAMEWORK_ACK_GLOB))
    assert not acknowledged, f"HOLD writes no acknowledgement: {acknowledged}"
    assert_unchanged(machine=machine, baseline=baseline, what="the HOLD")

    with other.open(mode="a", encoding=OUTPUT_ENCODING) as handle:
        handle.write(PARKED)
    followed = machine.session_start()
    assert_follow_command(machine=machine, text=followed.stdout, what="the session start after the run parks")


def test_blocked_names_the_path_the_host_and_the_update_issue(tmp_path: Path) -> None:
    """Scenario 3 (AC-4.2, AC-4.4, AC-2.3, UB-5): an untracked file of the machine's own at a path the release adds
    blocks the move; the report names the path, this host and the update issue, and nothing is moved."""
    machine = Machine(root=tmp_path / "e2e", client=CLAUDE_CLIENT).build()
    write_text(path=machine.checkout / machine.rule, text=LOCAL_RULE)
    started = machine.session_start()
    assert_stale_head(text=started.stdout, what="the session start")
    assert_holds(
        text=started.stdout,
        phrases=(BLOCKED_SENTENCE, machine.rule, socket.gethostname(), UPDATE_ISSUE.format(tag=TAG_NEW)),
        what="the session start",
    )
    assert_under_the_cap(started=started, what="the session start")
    machine.claim_work()
    baseline = machine.snapshot()

    stopped = machine.stop()
    assert_refused(stopped=stopped, why="the loop gate refuses once for the release")
    assert_holds(
        text=stopped.stderr,
        phrases=(ACK_FILE.format(key=TAG_NEW), AWAITING_INSTRUCTION.format(key=TAG_NEW)),
        what="the Stop refusal",
    )
    assert_unchanged(machine=machine, baseline=baseline, what="the BLOCKED report")


def test_diverged_reports_and_forces_nothing(tmp_path: Path) -> None:
    """Scenario 4 (AC-4.1, UB-5): a machine that committed locally is told it diverged, and neither gate moves it."""
    machine = Machine(root=tmp_path / "e2e", client=CLAUDE_CLIENT).build()
    write_text(path=machine.checkout / LOCAL_WORK, text=LOCAL_WORK_TEXT)
    machine.commit(repository=machine.checkout, message="local work")
    started = machine.session_start()
    assert_stale_head(text=started.stdout, what="the session start")
    assert_holds(text=started.stdout, phrases=(DIVERGED_SENTENCE,), what="the session start")
    machine.claim_work()
    baseline = machine.snapshot()

    stopped = machine.stop()
    assert_refused(stopped=stopped, why="the loop gate refuses once for the release")
    assert_holds(text=stopped.stderr, phrases=(ACK_FILE.format(key=TAG_NEW),), what="the Stop refusal")
    assert_unchanged(machine=machine, baseline=baseline, what="the DIVERGED report")


def test_kiro_host_follows_through_kiro_hooks(tmp_path: Path) -> None:
    """Scenario 5 (AC-5.1): the same release under `.kiro/hooks-bin` and `.kiro/FRAMEWORK_COMMIT`; agentSpawn prints
    the fast-forward and the Kiro notice path, and stop refuses in Kiro's block form."""
    machine = Machine(root=tmp_path / "e2e", client=KIRO_CLIENT).build()
    spawned = machine.session_start()
    assert_stale_head(text=spawned.stdout, what="agentSpawn")
    assert_follow_command(machine=machine, text=spawned.stdout, what="agentSpawn")
    machine.claim_work()

    stopped = machine.stop()
    assert stopped.exit_code == EXIT_ALLOW, f"Kiro's stop exits 0 and blocks on stdout, not {stopped.exit_code}"
    assert stopped.stdout.strip().startswith("{"), f"Kiro's stop prints its block document:\n{stopped.stdout}"
    document = json.loads(s=stopped.stdout)
    assert isinstance(document, dict) and document.get(KIRO_DECISION) == KIRO_BLOCK, f"a block: {document}"
    reason = document.get(KIRO_REASON)
    assert isinstance(reason, str), f"the block carries a reason: {document}"
    assert_holds(text=reason, phrases=(ACK_FILE.format(key=TAG_NEW),), what="the Kiro stop's reason")
