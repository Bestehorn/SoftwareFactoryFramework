"""pytest port of tests/test_reinject.sh — the SessionStart re-inject never borrows another run's state.

The bash suite (continuous-work-reinject.sh) is the specification; every one of its 26 assertions is mirrored
here, one pytest test per bash assertion, with the bash label kept in the test id. Extra tests, marked
"(extra)" in their docstring, pin behaviour the Python API makes directly observable.

Conventions of the port:
  * bash `run` captured stdout AND stderr (`2>&1`); `run_gate` returns both concatenated.
  * bash ran under Git Bash, where paths print with `/`; the Python gate prints native paths, so the haystack
    is separator-normalized (backslash -> `/`) before a substring test. No needle contains a backslash.
  * `environ={}` always, so the real CLAUDE_PROJECT_DIR of the host session can never leak into an arena.
  * The clock is pinned to the suite's authoring date for the "notice delivered while valid" case, so the test
    checks the MECHANISM (a notice inside its Valid-until window is delivered) and does not become a time bomb
    when the real notice legitimately retires on 2026-11-15.
  * Section 8 (issue #182, design D5) extends the arena into a target clone whose root record names a framework
    root: both are real repositories, because the suite's temporary directory can lie inside a repository whose
    status a stray git call would read.
  * Section 9 (issue #106, design D2) gives the arena a host root under `tmp_path`, seeded as
    `test_stop_gates.FleetArena` seeds one; every test there asserts afterwards that the root holds only the files it
    seeded (UB-5).
  * Section 10 (issue #172, AC-4.1, UB-2) makes the arena a real repository whose clone's exclude file covers its
    untracked paths, and checks with `git check-ignore` that the exclude file, not a global one, is what covers them.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

import pytest

import gate_reinject
import hooklib as lib
import hooks

HOOKS = Path(__file__).resolve().parent.parent
MINE = "5db650ab-0e97-41fe-a5e8-45e52e41386e"
MY_RUN = "5db650ab"
SIBLING_RUN = "54a2387f"
AUTHORING_DATE = "2026-10-01"  # inside the real REVISION_NOTICE.md window (Valid-until: 2026-11-15)

MY_STATE = f"""# Resume state
SESSION_ID: {MINE}
Status: IN_PROGRESS
Phase: FIX
CURRENT_ISSUE: 574
BRANCH: fix-issue-574-logging-floor
AWAITING_USER: none
"""
MY_STATE_SHORT = f"""SESSION_ID: {MINE}
Status: IN_PROGRESS
Phase: FIX
CURRENT_ISSUE: 574
"""

Case = Tuple[str, str, bool]  # (bash label, needle, wanted)


# ---------------------------------------------------------------------------------------------------------
# Arena helpers — each mirrors a bash function of the suite.
# ---------------------------------------------------------------------------------------------------------


def orch(arena: Path) -> Path:
    return arena / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME


def reset(arena: Path) -> None:
    """bash `reset`: a fresh orchestrator tree with an empty registry."""
    shutil.rmtree(str(arena / ".claude"), ignore_errors=True)
    orch(arena).mkdir(parents=True)
    (orch(arena) / "registry.json").write_text("{}", encoding="utf-8")


def sibling(arena: Path) -> Path:
    """bash `sibling`: a SIBLING run, freshly touched, carrying a DIFFERENT issue. This is the trap. Its mtime
    is pushed into the future so that any mtime-derived rung would have to pick it."""
    run_dir = orch(arena) / "runs" / SIBLING_RUN
    run_dir.mkdir(parents=True, exist_ok=True)
    state = run_dir / lib.RESUME_FILENAME
    state.write_text(
        "# Resume state\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 565\nBRANCH: fix-issue-565\n",
        encoding="utf-8",
    )
    future = time.time() + 600
    os.utime(str(state), (future, future))
    return state


def register(arena: Path, sid: str = MINE, run_id: str = MY_RUN) -> None:
    """The registry declares a run for `sid` at runs/<run_id>/ — exactly the bash printf."""
    (orch(arena) / "registry.json").write_text(
        json.dumps({sid: {"session_id": sid, "run_id": run_id, "state_dir": f"runs/{run_id}/"}}),
        encoding="utf-8",
    )


def write_state(arena: Path, run_id: str, text: str) -> Path:
    run_dir = orch(arena) / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    state = run_dir / lib.RESUME_FILENAME
    state.write_text(text, encoding="utf-8")
    return state


def payload(arena: Path, sid: Optional[str] = MINE, source: str = "compact") -> str:
    data: Dict[str, str] = {
        "source": source,
        "cwd": arena.as_posix(),
        "hook_event_name": "SessionStart",
    }
    if sid is not None:
        data["session_id"] = sid
    return json.dumps(data)


def run_gate(arena: Path, payload_text: str, hooks_dir: Path = HOOKS) -> str:
    """bash `run`: the re-inject gate ALONE, cwd = arena, stdout and stderr merged, no environment leak."""
    ctx = lib.Context(lib.Payload.parse(payload_text), environ={}, hooks_dir=hooks_dir, cwd=arena)
    decision = gate_reinject.run(ctx)
    return decision.stdout + decision.stderr


def dispatch(arena: Path, payload_text: str, *, host_root: Optional[Path] = None) -> lib.Decision:
    """What the harness runs: every SessionStart gate through the one dispatcher, with `host_root` injected when
    given (#104 design D1; None leaves the context its default host root)."""
    return hooks.dispatch(
        event="session-start",
        payload_text=payload_text,
        host=lib.CLAUDE,
        environ={},
        cwd=arena,
        hooks_dir=HOOKS,
        host_root=host_root,
    )


def check(label: str, needle: str, wanted: bool, out: str) -> None:
    """bash `chk` (wanted=True) / `nchk` (wanted=False) on a separator-normalized haystack."""
    haystack = out.replace("\\", "/")
    if wanted:
        assert needle in haystack, f"{label}: wanted substring {needle!r} in:\n{out}"
    else:
        assert needle not in haystack, f"{label}: FORBIDDEN substring {needle!r} present in:\n{out}"


def ids(cases: Sequence[Case]) -> List[str]:
    return [case[0] for case in cases]


def spawn_session_start(hooks_copy: Path, arena: Path, payload_text: str) -> "subprocess.CompletedProcess[str]":
    """`python <copy>/hooks.py session-start` exactly as the harness spawns it: payload on stdin, cwd = arena.
    CLAUDE_PROJECT_DIR and PYTHONPATH are stripped so the child can neither write into the real project nor
    import the real library behind the copy's back."""
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "PYTHONPATH")}
    return subprocess.run(
        [sys.executable, str(hooks_copy / "hooks.py"), "session-start"],
        input=payload_text,
        capture_output=True,
        text=True,
        errors="replace",
        cwd=str(arena),
        env=env,
        timeout=120,
        check=False,
    )


def copy_hooks(dst: Path) -> Path:
    """A copy of the hooks directory (Python files + CONTRACT_VERSION + REVISION_NOTICE.md), like the bash
    suite's `cp` of the scripts into a scratch `hooks/`."""
    shutil.copytree(
        str(HOOKS),
        str(dst),
        ignore=shutil.ignore_patterns("tests", "__pycache__", "*.sh", "*.md"),
    )
    shutil.copy2(str(HOOKS / "REVISION_NOTICE.md"), str(dst / "REVISION_NOTICE.md"))
    return dst


@pytest.fixture
def arena(tmp_path: Path) -> Path:
    arena = tmp_path / "arena"
    arena.mkdir()
    reset(arena)
    return arena


@pytest.fixture
def pinned_clock(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setattr(lib, "today_iso", lambda: AUTHORING_DATE)
    return AUTHORING_DATE


# ---------------------------------------------------------------------------------------------------------
# 1. UNREGISTERED, with a juicy sibling sitting right there. The old hook served 565 here.
# ---------------------------------------------------------------------------------------------------------

CASE1: List[Case] = [
    ("contract is always injected", "Continuous work is in force", True),
    ("revision notice delivered while valid", "FRAMEWORK REVISION", True),
    ("unregistered says so plainly", "No orchestrator/spec run is registered", True),
    ("does NOT leak the sibling's issue number", "565", False),
    ("does NOT leak the sibling's branch", "fix-issue-565", False),
    ("does NOT leak the sibling's run dir", "54a2387f", False),
]


@pytest.mark.parametrize("label, needle, wanted", CASE1, ids=ids(CASE1))
def test_case1_unregistered_with_sibling(arena: Path, pinned_clock: str, label: str, needle: str, wanted: bool) -> None:
    sibling(arena)
    check(label, needle, wanted, run_gate(arena, payload(arena)))


# ---------------------------------------------------------------------------------------------------------
# 2. BROKEN: registry declares a run, nothing on disk. Sibling still present.
# ---------------------------------------------------------------------------------------------------------

CASE2: List[Case] = [
    ("broken identity is reported as unreadable", "CANNOT BE READ", True),
    ("broken names the exact path to create", "runs/5db650ab", True),
    ("broken warns the next gate will refuse", "REFUSE", True),
    ("broken forbids inventing a label", "do NOT invent a readable run-id label", True),
    ("broken does NOT leak the sibling's issue", "565", False),
]


@pytest.mark.parametrize("label, needle, wanted", CASE2, ids=ids(CASE2))
def test_case2_broken_registered_without_state(arena: Path, label: str, needle: str, wanted: bool) -> None:
    sibling(arena)
    register(arena)
    check(label, needle, wanted, run_gate(arena, payload(arena)))


def test_case2_broken_names_the_exact_native_path(arena: Path) -> None:
    """(extra) "names the exact path to create" taken literally: the registry-declared resume_state.md path,
    in the form the agent must pass to its own tools."""
    sibling(arena)
    register(arena)
    expected = orch(arena) / "runs" / MY_RUN / lib.RESUME_FILENAME
    assert str(expected) in run_gate(arena, payload(arena))


# ---------------------------------------------------------------------------------------------------------
# 3. OWNED: my own state exists at the registry-declared path. The SIBLING is touched LAST on purpose —
#    resolution is session-keyed, so an mtime rung would pick the sibling and this would fail.
# ---------------------------------------------------------------------------------------------------------

CASE3: List[Case] = [
    ("owned reports MY issue", "574", True),
    ("owned reports MY branch", "fix-issue-574-logging-floor", True),
    ("owned ignores the NEWER sibling entirely", "565", False),
    ("owned tells the agent to reconcile with reality", "reality wins", True),
    ("owned explains the append-at-end rule", "LAST occurrence", True),
]


@pytest.mark.parametrize("label, needle, wanted", CASE3, ids=ids(CASE3))
def test_case3_owned_ignores_newer_sibling(arena: Path, label: str, needle: str, wanted: bool) -> None:
    mine = write_state(arena, MY_RUN, MY_STATE)
    register(arena)
    newer = sibling(arena)  # touched AFTER mine, so an mtime rung would pick the sibling
    assert newer.stat().st_mtime > mine.stat().st_mtime, "test setup: the sibling must be the newer file"
    check(label, needle, wanted, run_gate(arena, payload(arena)))


# ---------------------------------------------------------------------------------------------------------
# 4. Identity recovery: state under an AGENT-INVENTED dir, findable only by SESSION_ID.
# ---------------------------------------------------------------------------------------------------------

CASE4: List[Case] = [
    ("invented dir recovered via SESSION_ID", "574", True),
    ("recovery still ignores the sibling", "565", False),
]


@pytest.mark.parametrize("label, needle, wanted", CASE4, ids=ids(CASE4))
def test_case4_invented_dir_recovered_by_session_id(arena: Path, label: str, needle: str, wanted: bool) -> None:
    write_state(arena, "run-issue574-20260828T194800Z", MY_STATE_SHORT)
    register(arena)  # declares runs/5db650ab/, which does not exist
    sibling(arena)
    check(label, needle, wanted, run_gate(arena, payload(arena)))


# ---------------------------------------------------------------------------------------------------------
# 5. No session id at all.
# ---------------------------------------------------------------------------------------------------------

CASE5: List[Case] = [
    ("no session id -> says it cannot identify the run", "cannot be identified", True),
    ("no session id -> still no sibling leak", "565", False),
]


@pytest.mark.parametrize("label, needle, wanted", CASE5, ids=ids(CASE5))
def test_case5_no_session_id(arena: Path, label: str, needle: str, wanted: bool) -> None:
    sibling(arena)
    check(
        label,
        needle,
        wanted,
        run_gate(arena, payload(arena, sid=None, source="startup")),
    )


# ---------------------------------------------------------------------------------------------------------
# 6. THE THREE DELIVERY INVARIANTS. Each is a documented way for a SessionStart hook's text to be silently
#    DISCARDED — no error the agent can see — so each is pinned rather than trusted. Checked on the dispatcher,
#    which is what the harness runs.
# ---------------------------------------------------------------------------------------------------------


@pytest.fixture
def owned_arena(arena: Path) -> Path:
    write_state(arena, MY_RUN, MY_STATE_SHORT)
    register(arena)
    return arena


def test_case6a_invariant_exits_0(owned_arena: Path) -> None:
    """invariant: exits 0 (SessionStart stderr never reaches the agent). For SessionStart, exit 2 shows stderr
    TO THE USER ONLY — Claude never sees it — so a non-zero exit would deliver nothing to the agent."""
    decision = dispatch(owned_arena, payload(owned_arena))
    assert decision.exit_code == 0, f"expected exit 0, got {decision.exit_code}: {decision.stderr}"


def test_case6b_invariant_stdout_is_plain_text_not_json_shaped(
    owned_arena: Path,
) -> None:
    """invariant: stdout is plain text, not JSON-shaped. Stdout that starts with '{' AND ends with '}' is
    PARSED as JSON, and on a parse failure the text is not added at all."""
    decision = dispatch(owned_arena, payload(owned_arena))
    assert decision.stdout.strip(), "nothing was delivered at all"
    assert not decision.stdout.startswith("{"), "stdout begins with { and may be parsed as JSON"


def test_case6c_invariant_stdout_under_the_10000_char_cap(owned_arena: Path) -> None:
    """invariant: stdout under the 10000-char cap; past it the text is replaced by a path + preview, which
    reads as delivered but is not. Counted in bytes like `wc -c`, which is the stricter reading."""
    decision = dispatch(owned_arena, payload(owned_arena))
    size = len(decision.stdout.encode("utf-8"))
    assert size < 10000, f"stdout is {size} bytes, at/over the 10000 cap"


def test_case6_dispatch_delivers_contract_and_my_state(owned_arena: Path) -> None:
    """(extra) The dispatcher's concatenated context carries the contract and THIS session's place — the shape
    invariants above are not satisfied vacuously by some other gate's output."""
    decision = dispatch(owned_arena, payload(owned_arena))
    assert "Continuous work is in force" in decision.stdout
    assert "574" in decision.stdout
    assert decision.exit_code == 0


# ---------------------------------------------------------------------------------------------------------
# 6b. An EXPIRED revision notice is not delivered: the `Valid-until:` line retires it, so a rollout notice
#     cannot outlive its rollout and load into every session forever.
# ---------------------------------------------------------------------------------------------------------

CASE6B: List[Case] = [
    ("expired revision notice is NOT delivered", "FRAMEWORK REVISION", False),
    ("contract still delivered without a notice", "Continuous work is in force", True),
]


@pytest.mark.parametrize("label, needle, wanted", CASE6B, ids=ids(CASE6B))
def test_case6b_expired_revision_notice(arena: Path, tmp_path: Path, label: str, needle: str, wanted: bool) -> None:
    expired = tmp_path / "expired" / "hooks"
    expired.mkdir(parents=True)
    (expired / "REVISION_NOTICE.md").write_text(
        "Valid-until: 2000-01-01\n## FRAMEWORK REVISION long gone\n", encoding="utf-8"
    )
    check(
        label,
        needle,
        wanted,
        run_gate(arena, payload(arena, sid="x", source="startup"), hooks_dir=expired),
    )


def test_revision_notice_valid_until_boundary(tmp_path: Path) -> None:
    """(extra) `revision_notice(hooks_dir, today=...)`: delivered ON the Valid-until day, retired the day after,
    and the `Valid-until:` line itself is never part of the delivered body."""
    (tmp_path / "REVISION_NOTICE.md").write_text(
        "Valid-until: 2000-01-01\n## FRAMEWORK REVISION long gone\n", encoding="utf-8"
    )
    on_the_day = lib.revision_notice(tmp_path, today="2000-01-01")
    assert on_the_day is not None and "FRAMEWORK REVISION long gone" in on_the_day
    assert "Valid-until" not in on_the_day
    assert lib.revision_notice(tmp_path, today="2000-01-02") is None


def test_real_revision_notice_delivered_inside_its_window() -> None:
    """(extra) The notice shipped in the hooks directory is delivered on the suite's authoring date and is
    retired after its own Valid-until line, read from the file rather than hard-coded."""
    first = lib.read_text(HOOKS / "REVISION_NOTICE.md").splitlines()[0]
    assert first.lower().startswith("valid-until:"), "REVISION_NOTICE.md must open with a Valid-until line"
    until = first.split(":", 1)[1].strip()
    delivered = lib.revision_notice(HOOKS, today=AUTHORING_DATE)
    assert delivered is not None and "FRAMEWORK REVISION" in delivered
    assert lib.revision_notice(HOOKS, today=until) is not None
    assert lib.revision_notice(HOOKS, today="2999-12-31") is None


# ---------------------------------------------------------------------------------------------------------
# 7. A missing library must never break startup (SessionStart cannot block).
# ---------------------------------------------------------------------------------------------------------


def test_case7_no_library_exits_0(arena: Path, tmp_path: Path) -> None:
    """no library -> exit 0 (never breaks startup). A hooks copy WITHOUT hooklib.py, spawned exactly as the
    harness spawns it."""
    broke = copy_hooks(tmp_path / "broke" / "hooks")
    (broke / "hooklib.py").unlink()
    completed = spawn_session_start(broke, arena, '{"session_id":"x","cwd":"."}')
    assert completed.returncode == 0, (
        f"no library -> expected exit 0, got {completed.returncode}\nstderr:\n{completed.stderr[-600:]}"
    )


def test_case7_truncated_library_exits_0_without_a_crash(arena: Path, tmp_path: Path) -> None:
    """(extra) A hooks copy whose hooklib.py is truncated before `def selftest` (the deliberate last definition,
    so a copy that lacks it is treated as a broken library) must still never break startup: exit 0 and no
    uncaught traceback. The dispatcher's documented degraded path delivers nothing here; the spec requires only
    that SessionStart cannot fail."""
    broke = copy_hooks(tmp_path / "truncated" / "hooks")
    source = (HOOKS / "hooklib.py").read_text(encoding="utf-8")
    marker = source.index("\ndef selftest")
    (broke / "hooklib.py").write_text(source[: marker + 1], encoding="utf-8")
    assert "def selftest" not in (broke / "hooklib.py").read_text(encoding="utf-8")
    completed = spawn_session_start(broke, arena, '{"session_id":"x","cwd":"."}')
    assert completed.returncode == 0, (
        f"truncated library -> expected exit 0, got {completed.returncode}\n{completed.stderr}"
    )
    assert "Traceback" not in completed.stderr, f"uncaught exception on startup:\n{completed.stderr}"


# ---------------------------------------------------------------------------------------------------------
# 8. A framework root (issue #182, design D5): the session starts in a target clone whose root record names a
#    framework root. The update check's record, the marker and the contract come from the root; the trunk refs,
#    the follow command and `git status --porcelain` from the target.
# ---------------------------------------------------------------------------------------------------------

#: The root record in the target clone's git common directory, and its one member: `json.dumps({"root": <path>})`.
ROOT_RECORD_NAME = "framework-root.json"
ROOT_MEMBER = "root"
ROOT_DIRNAME = "root"
FRAMEWORK_ROOT_FUNCTION = "framework_root"
STARTUP = "startup"
# --- the update check's result record (`framework_update_check.RESULT_FILENAME`, issue #90 design D3)
UPDATE_RESULT_NAME = "framework-update.json"
FIELD_STATE = "state"
FIELD_TAG = "tag"
FIELD_INSTALLED = "installed"
STATE_AVAILABLE = "available"
JSON_INDENT = 2
# --- the framework files: the marker `<sha> <YYYY-MM-DD> <release tag>` and CONTRACT_VERSION
CLAUDE_MARKER = Path(".claude") / "FRAMEWORK_COMMIT"
CLAUDE_CONTRACT = Path(".claude") / "hooks" / "CONTRACT_VERSION"
MARKER_SHA = "0123456789abcdef0123456789abcdef01234567"  # pragma: allowlist secret
MARKER_DATE = "2026-01-05"
INSTALLED_TAG = "v2026.01.05"  # the root's marker
AVAILABLE_TAG = "v2026.01.06"  # the root's update record
TRUNK_TAG = "v2026.01.07"  # the marker on the target's fetched trunk
ROOT_CONTRACT = "C-2"
TRUNK_CONTRACT = "C-9"
LINE_END = "\n"
# --- git: hooks off, a fixed user and no signing, as `UpdateProject.identity` gives them
GIT = "git"
GIT_TIMEOUT_SECONDS = 60
GIT_REQUIRED = "git must be on PATH: the rooted arena and its framework root are git repositories"
GIT_IDENTITY = (
    "-c",
    "user.name=test",
    "-c",
    "user.email=test@example.invalid",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "tag.gpgsign=false",
    "-c",
    "core.autocrlf=false",
)
NO_HOOKS_SUFFIX = "-no-hooks"
TRUNK = "main"
ROOT_BRANCH = "framework"
TRUNK_FULL_REF = "refs/remotes/origin/main"
#: Each repository's own config, so the gate's `git status --porcelain` lists an untracked directory as one entry and
#: no global ignore list hides a file, whatever the host's global config says.
UNTRACKED_CONFIG = ("status.showUntrackedFiles", "normal")
EXCLUDES_KEY = "core.excludesFile"
EMPTY_EXCLUDES_NAME = "empty-excludes"
TARGET_FILE = Path("README.md")
TARGET_TEXT = "the target's own code\n"
WORK_FILES = ("work-1.txt", "work-2.txt")
WORK_TEXT = "uncommitted work\n"
#: The target's `git status --porcelain`: the arena's untracked `.claude/` tree is one entry, each work file one more.
#: The root's is one entry, its untracked `.claude/`.
TARGET_CHANGES = 1 + len(WORK_FILES)
# --- what session start prints, as this module's own literals
UPDATE_LINE = (
    "FRAMEWORK UPDATE: release v2026.01.06 is available; this checkout runs v2026.01.05. "
    "Information only: nothing to do in this session."
)
STALE_LINE = (
    "FRAMEWORK STALE: refs/remotes/origin/main carries release v2026.01.07; this checkout runs v2026.01.05; "
    "CONTRACT_VERSION C-2 -> C-9"
)
FOLLOW_COMMAND = 'git -C "{target}" merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/origin/main'
DIRTY_NOTE = "Note: the working tree has {count} uncommitted change(s)"


class RootedArena(NamedTuple):
    """The arena as a target clone whose root record names a framework root beside it (issue #182, design D1)."""

    target: Path  # the arena: a main checkout on `main`, behind a fetched trunk that carries a framework release
    root: Path  # the framework root: a repository of its own with the marker, the contract and the update record


def git(*, repository: Path, args: Sequence[str]) -> str:
    """One git call in `repository`, with GIT_IDENTITY and an empty hooks directory beside it; an assertion names the
    call and its output when it does not exit 0."""
    no_hooks = repository.parent / f"{repository.name}{NO_HOOKS_SUFFIX}"
    no_hooks.mkdir(exist_ok=True)
    completed = subprocess.run(
        args=[GIT, "-C", str(repository), *GIT_IDENTITY, "-c", f"core.hooksPath={no_hooks.as_posix()}", *args],
        capture_output=True,
        text=True,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert completed.returncode == 0, (
        f"git {' '.join(args)} in {repository} exited {completed.returncode}: {completed.stdout}{completed.stderr}"
    )
    return completed.stdout


def write_file(*, path: Path, text: str) -> None:
    """Write `text` byte for byte, creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding="utf-8"))


def marker_text(*, tag: str) -> str:
    return f"{MARKER_SHA} {MARKER_DATE} {tag}{LINE_END}"


def init_repository(*, repository: Path, branch: str, excludes: Path) -> None:
    """`git init` on `branch`, with UNTRACKED_CONFIG and an empty excludes file in the repository's own config."""
    git(repository=repository, args=("init", "-q", "-b", branch))
    git(repository=repository, args=("config", *UNTRACKED_CONFIG))
    git(repository=repository, args=("config", EXCLUDES_KEY, excludes.as_posix()))


def commit_files(*, repository: Path, files: Dict[Path, str], message: str) -> str:
    """Write and commit exactly `files` (nothing else of the working tree is staged); the new HEAD."""
    for relative, text in files.items():
        write_file(path=repository / relative, text=text)
    git(repository=repository, args=("add", "--", *(relative.as_posix() for relative in files)))
    git(repository=repository, args=("commit", "-q", "-m", message))
    return git(repository=repository, args=("rev-parse", "HEAD")).strip()


@pytest.fixture
def rooted_arena(arena: Path, tmp_path: Path) -> RootedArena:
    """The arena made a target clone: one commit of its own code on `main`, and a fetched `origin/main` one commit
    ahead that carries a framework release (TRUNK_TAG, TRUNK_CONTRACT), with the working tree at the first commit
    and two uncommitted files. Its root record names a framework root beside it, with the arena's orchestrator tree,
    the marker INSTALLED_TAG, the contract ROOT_CONTRACT and, in its git directory, an update record naming
    AVAILABLE_TAG. The target holds no marker, no contract and no update record of its own."""
    assert shutil.which(cmd=GIT) is not None, GIT_REQUIRED
    excludes = tmp_path / EMPTY_EXCLUDES_NAME
    excludes.write_text("", encoding="utf-8")
    init_repository(repository=arena, branch=TRUNK, excludes=excludes)
    base = commit_files(repository=arena, files={TARGET_FILE: TARGET_TEXT}, message="the target's own code")
    release = {CLAUDE_CONTRACT: TRUNK_CONTRACT + LINE_END, CLAUDE_MARKER: marker_text(tag=TRUNK_TAG)}
    commit_files(repository=arena, files=release, message="a framework release on the target's trunk")
    git(repository=arena, args=("update-ref", TRUNK_FULL_REF, "HEAD"))
    git(repository=arena, args=("reset", "-q", "--hard", base))
    for name in WORK_FILES:
        write_file(path=arena / name, text=WORK_TEXT)
    root = tmp_path / ROOT_DIRNAME
    root.mkdir()
    reset(arena=root)
    init_repository(repository=root, branch=ROOT_BRANCH, excludes=excludes)
    write_file(path=root / CLAUDE_CONTRACT, text=ROOT_CONTRACT + LINE_END)
    write_file(path=root / CLAUDE_MARKER, text=marker_text(tag=INSTALLED_TAG))
    update = {FIELD_STATE: STATE_AVAILABLE, FIELD_TAG: AVAILABLE_TAG, FIELD_INSTALLED: INSTALLED_TAG}
    write_file(path=root / ".git" / UPDATE_RESULT_NAME, text=json.dumps(obj=update, indent=JSON_INDENT) + LINE_END)
    write_file(path=arena / ".git" / ROOT_RECORD_NAME, text=json.dumps(obj={ROOT_MEMBER: root.as_posix()}) + LINE_END)
    return RootedArena(target=arena, root=root)


def assert_configured(*, rooted: RootedArena) -> None:
    """The layout is in force: `hooklib.framework_root` of the target is the root its record names (design D4)."""
    assert hasattr(lib, FRAMEWORK_ROOT_FUNCTION), "hooklib defines framework_root (issue #182, design D4)"
    found = lib.framework_root(project_dir=rooted.target)
    assert found == rooted.root, f"the target's root record names {rooted.root}; framework_root found {found}"


def rooted_session_start(*, rooted: RootedArena) -> str:
    """The re-inject gate's output for a session that starts in the target."""
    return run_gate(arena=rooted.target, payload_text=payload(arena=rooted.target, source=STARTUP))


def test_rooted_session_start_reads_the_update_record_and_marker_under_the_root(rooted_arena: RootedArena) -> None:
    """(extra) AC-1.4, design D5 and D9: the FRAMEWORK UPDATE line comes from the result record in the root's git
    directory, compared with the root's marker; the target holds neither."""
    assert_configured(rooted=rooted_arena)
    out = rooted_session_start(rooted=rooted_arena)
    check(label="the update line from the root's record and marker", needle=UPDATE_LINE, wanted=True, out=out)


def test_rooted_session_start_judges_the_roots_contract_by_the_targets_trunk(rooted_arena: RootedArena) -> None:
    """(extra) AC-1.4, AC-1.5: the lag report compares the root's marker and CONTRACT_VERSION with the copies on the
    target's fetched trunk, which the gate reads with git in the target."""
    assert_configured(rooted=rooted_arena)
    out = rooted_session_start(rooted=rooted_arena)
    check(label="the root's marker and contract against the target's trunk", needle=STALE_LINE, wanted=True, out=out)


def test_rooted_session_start_runs_git_in_the_target(rooted_arena: RootedArena) -> None:
    """(extra) AC-1.5: the follow command names the target, and the uncommitted-change note counts the target's
    `git status --porcelain`, not the root's."""
    assert_configured(rooted=rooted_arena)
    out = rooted_session_start(rooted=rooted_arena)
    follow = FOLLOW_COMMAND.format(target=rooted_arena.target.as_posix())
    check(label="the follow command runs in the target", needle=follow, wanted=True, out=out)
    dirty = DIRTY_NOTE.format(count=TARGET_CHANGES)
    check(label="the target's uncommitted changes", needle=dirty, wanted=True, out=out)


# ---------------------------------------------------------------------------------------------------------
# 9. A live fleet leg (issue #106, design D2): the live keeper's valid ownership record names this session for this
#    project, so session start tells the leg to park, withholds the revision notice, asks for no watchdog and says
#    that the keeper, not the leg, moves a stale checkout. Every other session gets today's text.
# ---------------------------------------------------------------------------------------------------------

#: The desktop instructions (requirements Glossary): none may reach a live fleet leg (AC-1.1).
WAIT_LANDED = "wait-landed"
CRON_CREATE = "CronCreate"
FF_ONLY = "merge --ff-only"
DESKTOP_INSTRUCTIONS = (WAIT_LANDED, CRON_CREATE, FF_ONLY)
#: What the leg's contract tells it at a wait it does not hold (AC-1.3), compared in any case.
PARK_LITERALS = ("Phase: PARKED", "PARKED_ON:", "no run watchdog")
#: What a live leg's stale framework report says in place of the follow verdict's lines (AC-4.1).
KEEPER_MOVES_IT = "the fleet keeper, not this leg, fast-forwards the checkout"
PARK_AT_NEXT_WAIT = "next wait and park"
#: What a live leg's session start adds to its decision-log line (design D2): the leg's mark, then the trunk's release
#: alone; the follow verdict's word, which only a session that is no live leg logs, never.
FLEET_LOG = " fleet=leg"
TRUNK_LOG = " trunk={key}"
VERDICT_LOG = " framework="
#: A single-run spec state at the shared location (`hooklib.resolve_owned_state_file`'s fixed fallback), what session
#: start prints for it, and the decision its log line records.
SINGLE_RUN_SPEC_STATE = "CURRENT_SPEC: issue-106-fleet-gate-branches\nPhase: IMPLEMENT\nStatus: IN_PROGRESS\n"
SINGLETON_RECORDED = "A single-run spec workflow IS recorded at the shared location:"
SINGLETON_DECISION = "UNREGISTERED_SINGLETON"
#: The sources the dispatcher re-injects on (`hooks.REINJECT_SOURCES`) and the verdicts session start tells apart.
SOURCES = (STARTUP, "resume", "compact", "")
SOURCE_IDS = ("startup", "resume", "compact", "no-source")
VERDICTS = (lib.OWNED, lib.BROKEN, lib.UNREGISTERED)
#: The fleet arena (#104 design D2), as `test_stop_gates.FleetArena` writes it.
LEG_HOST_DIRNAME = "host-root"
EMPTY_HOST_DIRNAME = "empty-host-root"
OTHER_PROJECT_DIRNAME = "other-project"
KEEPER_ID = "keeper-7f3a"
OTHER_KEEPER_ID = "keeper-0c41"
OTHER_SID = "ffff9999-1111-2222-3333-444455556666"
NOT_JSON = "{not json"
#: A minute past the staleness bound, so the beat is stale however long the row takes.
STALE_AGE_SECONDS = lib.FLEET_HEARTBEAT_STALE_SECONDS + 60
#: The not-owned cause #104's seven do not cover: no host root given and `Path.home` raising.
UNRESOLVABLE_ROOT = "unresolvable root"
#: The decision log (`hooklib.decision_log`): one file per day under the orchestrator state, tab-separated columns
#: (stamp, hook, decision, detail).
DECISION_LOG_DIRNAME = ".hook-decisions"
DECISION_LOG_GLOB = "*.log"
DECISION_LOG_SEPARATOR = "\t"
DECISION_LOG_HOOK_COLUMN = 1
#: The stale framework the replaced `framework_stale_cached` answers: a contract change from the root's marker and
#: contract to the trunk's, so the head is STALE_LINE; and the verdict the replaced `framework_follow_verdict` answers.
STALE_TRUNK_REF = "origin/main"
STALE = lib.FrameworkStale(
    ref=STALE_TRUNK_REF,
    trunk_contract=TRUNK_CONTRACT,
    local_contract=ROOT_CONTRACT,
    trunk_tag=TRUNK_TAG,
    local_tag=INSTALLED_TAG,
    contract_change=True,
)
FOLLOW_VERDICT = lib.FollowVerdict(verdict=lib.FOLLOW, paths=(), more=0, runs=())


def stale_beat_at() -> str:
    """A beat STALE_AGE_SECONDS before now, in `HEARTBEAT_FORMAT`."""
    beat = dt.datetime.now(tz=dt.timezone.utc) - dt.timedelta(seconds=STALE_AGE_SECONDS)
    return beat.strftime(lib.HEARTBEAT_FORMAT)  # positional-only in typeshed, as `test_stop_gates` calls it


def home_unresolvable() -> Path:
    """A replacement of `Path.home` raising RuntimeError, as `Path.home` does when no home can be resolved."""
    raise RuntimeError("no home directory under test")


def stale_framework(*args: object, **kwargs: object) -> lib.FrameworkStale:
    """A replacement of `lib.framework_stale_cached`: the fetched trunk carries STALE."""
    return STALE


def main_checkout(*args: object, **kwargs: object) -> bool:
    """A replacement of `lib.is_main_checkout`: the project directory is a main checkout."""
    return True


def follow_verdict(*args: object, **kwargs: object) -> lib.FollowVerdict:
    """A replacement of `lib.framework_follow_verdict`: FOLLOW, so today's lines print the sanctioned move."""
    return FOLLOW_VERDICT


def follow_verdict_fails(*args: object, **kwargs: object) -> lib.FollowVerdict:
    """A replacement of `lib.framework_follow_verdict` for a live leg, which computes no follow verdict (AC-4.1)."""
    # Raised rather than `pytest.fail(...)`, so that the pre-push mypy, which runs without pytest's types, sees no
    # missing return; `Failed` derives from BaseException, so no `except Exception` of the gate swallows it.
    raise pytest.fail.Exception(msg="session start computed a follow verdict for a live fleet leg (AC-4.1)")


def tree_files(*, root: Path) -> Dict[str, bytes]:
    """Every file under `root`, keyed by its `/`-separated path relative to `root`, with its bytes."""
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob(pattern="*"))
        if path.is_file()
    }


class LegHost:
    """A host root under `tmp_path`, seeded as `test_stop_gates.FleetArena` seeds one through the hooklib path
    functions: a live heartbeat of KEEPER_ID and MINE's ownership record for `project` (#104 design D2)."""

    def __init__(self, *, root: Path, project: Path, other_project: Path) -> None:
        self.root = root
        #: the payload's cwd, `environ` being empty: the directory the gates compare the record's `project` with
        self.project = project
        self.other_project = other_project
        self.record = lib.fleet_record_path(host_root=root, session=MINE)
        self.heartbeat = lib.fleet_heartbeat_path(host_root=root)

    def record_fields(self, *, session: str = MINE) -> Dict[str, str]:
        return {
            lib.FLEET_FIELD_SESSION_ID: session,
            lib.FLEET_FIELD_PROJECT: str(self.project),
            lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID,
        }

    def write_record(self, *, changes: Optional[Dict[str, str]] = None) -> None:
        fields = self.record_fields()
        fields.update(changes or {})
        write_file(path=self.record, text=json.dumps(obj=fields))

    def write_record_text(self, *, text: str) -> None:
        write_file(path=self.record, text=text)

    def move_record_to(self, *, session: str) -> None:
        """No record for MINE while `session`'s valid record exists (#104 design D2: a foreign session is check 4)."""
        self.record.unlink()
        write_file(
            path=lib.fleet_record_path(host_root=self.root, session=session),
            text=json.dumps(obj=self.record_fields(session=session)),
        )

    def write_heartbeat(self, *, changes: Optional[Dict[str, str]] = None) -> None:
        fields = {lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID, lib.FLEET_FIELD_BEAT_AT: lib.utc_stamp()}
        fields.update(changes or {})
        write_file(path=self.heartbeat, text=json.dumps(obj=fields))

    def remove_heartbeat(self) -> None:
        self.heartbeat.unlink()

    def seed(self) -> None:
        """A live heartbeat and MINE's valid ownership record."""
        self.write_heartbeat()
        self.write_record()

    def ownership_reason(self) -> str:
        """`fleet_ownership`'s reason for this host root, MINE and the project."""
        return lib.fleet_ownership(host_root=self.root, session=MINE, project_dir=self.project).reason

    def files(self) -> Dict[str, bytes]:
        """What the host root holds now (UB-5)."""
        return tree_files(root=self.root)


#: #104's seven not-owned causes, each keyed by the reason `fleet_ownership` answers for it: one edit of the seeded
#: host root. `no record` is MINE's record absent while another session's valid record exists.
HOST_ROOT_CAUSES: Dict[str, Callable[[LegHost], None]] = {
    lib.OWNERSHIP_MALFORMED: lambda host: host.write_record_text(text=NOT_JSON),
    lib.OWNERSHIP_OTHER_SESSION: lambda host: host.write_record(changes={lib.FLEET_FIELD_SESSION_ID: OTHER_SID}),
    lib.OWNERSHIP_OTHER_PROJECT: lambda host: host.write_record(
        changes={lib.FLEET_FIELD_PROJECT: str(host.other_project)}
    ),
    lib.OWNERSHIP_NO_HEARTBEAT: lambda host: host.remove_heartbeat(),
    lib.OWNERSHIP_STALE: lambda host: host.write_heartbeat(changes={lib.FLEET_FIELD_BEAT_AT: stale_beat_at()}),
    lib.OWNERSHIP_OTHER_KEEPER: lambda host: host.write_heartbeat(changes={lib.FLEET_FIELD_KEEPER_ID: OTHER_KEEPER_ID}),
    lib.OWNERSHIP_NO_RECORD: lambda host: host.move_record_to(session=OTHER_SID),
}
#: The eight not-owned causes of design § Testing Strategy.
NOT_OWNED_CAUSES = (*HOST_ROOT_CAUSES, UNRESOLVABLE_ROOT)


def leg_context(*, arena: Path, payload_text: str, host_root: Optional[Path]) -> lib.Context:
    """The re-inject gate's context for the arena, `environ={}`, with `host_root` injected (None: the default)."""
    return lib.Context(
        payload=lib.Payload.parse(text=payload_text), environ={}, hooks_dir=HOOKS, cwd=arena, host_root=host_root
    )


def leg_session_start(*, arena: Path, payload_text: str, host_root: Optional[Path]) -> lib.Decision:
    """The re-inject gate ALONE for the arena, with `host_root` injected."""
    return gate_reinject.run(ctx=leg_context(arena=arena, payload_text=payload_text, host_root=host_root))


def seed_verdict(*, arena: Path, verdict: str) -> None:
    """OWNED: MY_STATE, an unfinished run, at the registry-declared path; BROKEN: the declaration alone;
    UNREGISTERED: neither."""
    if verdict == lib.OWNED:
        write_state(arena=arena, run_id=MY_RUN, text=MY_STATE)
    if verdict in (lib.OWNED, lib.BROKEN):
        register(arena=arena)


def reinject_log(*, arena: Path) -> List[Tuple[str, ...]]:
    """The hook, decision and detail of every decision-log line the re-inject gate wrote in the arena, in order."""
    entries: List[Tuple[str, ...]] = []
    for log in sorted((orch(arena=arena) / DECISION_LOG_DIRNAME).glob(pattern=DECISION_LOG_GLOB)):
        for line in log.read_text(encoding="utf-8").splitlines():
            cells = line.split(sep=DECISION_LOG_SEPARATOR)
            if len(cells) > DECISION_LOG_HOOK_COLUMN and cells[DECISION_LOG_HOOK_COLUMN] == gate_reinject.HOOK:
                entries.append(tuple(cells[DECISION_LOG_HOOK_COLUMN:]))
    return entries


@pytest.fixture
def project(arena: Path) -> Path:
    """The project directory the gates read for the arena: the payload's cwd, `environ` being empty."""
    return leg_context(arena=arena, payload_text=payload(arena=arena), host_root=None).project_dir


@pytest.fixture
def leg_host(tmp_path: Path, project: Path) -> LegHost:
    """An unseeded host root beside the arena, and the other project directory a record may name."""
    other_project = tmp_path / OTHER_PROJECT_DIRNAME
    other_project.mkdir()
    return LegHost(root=tmp_path / LEG_HOST_DIRNAME, project=project, other_project=other_project)


@pytest.fixture
def stale_main_checkout(monkeypatch: pytest.MonkeyPatch) -> None:
    """The first test's three replacements: the trunk carries STALE, the project is a main checkout, and the verdict
    is FOLLOW, so today's report prints the sanctioned `merge --ff-only`."""
    monkeypatch.setattr(target=lib, name="framework_stale_cached", value=stale_framework)
    monkeypatch.setattr(target=lib, name="is_main_checkout", value=main_checkout)
    monkeypatch.setattr(target=lib, name="framework_follow_verdict", value=follow_verdict)


@pytest.mark.parametrize(argnames="verdict", argvalues=VERDICTS)
@pytest.mark.parametrize(argnames="source", argvalues=SOURCES, ids=SOURCE_IDS)
def test_a_live_leg_is_given_no_desktop_instruction(
    arena: Path, leg_host: LegHost, pinned_clock: str, stale_main_checkout: None, source: str, verdict: str
) -> None:
    """AC-1.1: for each source and verdict, with a stale framework the verdict would FOLLOW and the revision notice
    inside its window, a live fleet leg's session start holds no desktop instruction and not the revision notice's
    text. Its record-less control, the same row with the heartbeat alone, holds `wait-landed`, `merge --ff-only` and
    the notice, and `CronCreate` when the run is OWNED at startup. Nothing is written under the host root (UB-5)."""
    seed_verdict(arena=arena, verdict=verdict)
    text = payload(arena=arena, source=source)
    assert leg_context(arena=arena, payload_text=text, host_root=leg_host.root).resolve()[0] == verdict, (
        "the arena resolves to the verdict the row names"
    )
    notice = lib.revision_notice(hooks_dir=HOOKS, today=pinned_clock)
    assert notice is not None, "the revision notice is inside its window on the pinned date"
    leg_host.write_heartbeat()
    assert leg_host.ownership_reason() == lib.OWNERSHIP_NO_RECORD, "the control has no record"
    seeded = leg_host.files()
    control = leg_session_start(arena=arena, payload_text=text, host_root=leg_host.root).stdout
    wanted = [WAIT_LANDED, FF_ONLY] + ([CRON_CREATE] if (verdict, source) == (lib.OWNED, STARTUP) else [])
    missing = [instruction for instruction in wanted if instruction not in control]
    assert missing == [], f"the record-less control lacks {missing}:\n{control}"
    assert notice in control, f"the record-less control lacks the revision notice:\n{control}"
    assert leg_host.files() == seeded, "the control wrote under the host root (UB-5)"

    leg_host.write_record()
    assert leg_host.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's leg is owned"
    seeded = leg_host.files()
    out = leg_session_start(arena=arena, payload_text=text, host_root=leg_host.root).stdout
    found = [instruction for instruction in DESKTOP_INSTRUCTIONS if instruction in out]
    assert found == [], f"a live fleet leg was given the desktop instructions {found}:\n{out}"
    assert notice not in out, f"a live fleet leg was given the revision notice (AC-1.1):\n{out}"
    heading = notice.splitlines()[0]
    assert heading not in out, f"a live fleet leg was given the revision notice's heading {heading!r} (AC-1.1):\n{out}"
    assert leg_host.files() == seeded, "session start wrote under the host root (UB-5)"


@pytest.mark.parametrize(argnames="source", argvalues=SOURCES, ids=SOURCE_IDS)
def test_a_live_leg_is_told_to_park(arena: Path, leg_host: LegHost, pinned_clock: str, source: str) -> None:
    """AC-1.3 (the SessionStart end-to-end check): through the dispatcher, with the host root injected, a live fleet
    leg's context tells it to park (`Phase: PARKED`, `PARKED_ON:`) and to arm no run watchdog, and carries no
    watchdog prompt; FLEET_CONTRACT starts with CONTRACT's text before its wait paragraph. Nothing is written under
    the host root (UB-5)."""
    leg_host.seed()
    assert leg_host.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's leg is owned"
    seeded = leg_host.files()
    decision = dispatch(arena=arena, payload_text=payload(arena=arena, source=source), host_root=leg_host.root)
    assert decision.exit_code == 0, decision.stderr
    told = decision.stdout.casefold()
    missing = [literal for literal in PARK_LITERALS if literal.casefold() not in told]
    assert missing == [], f"a live fleet leg was not told {missing}:\n{decision.stdout}"
    assert lib.WATCHDOG_PROMPT not in decision.stdout, (
        f"a live fleet leg was asked to arm a watchdog:\n{decision.stdout}"
    )
    assert leg_host.files() == seeded, "the dispatcher wrote under the host root (UB-5)"
    assert gate_reinject.CONTRACT_WAITS_START in gate_reinject.CONTRACT, "CONTRACT holds its wait paragraph"
    head = gate_reinject.CONTRACT[: gate_reinject.CONTRACT.index(gate_reinject.CONTRACT_WAITS_START)]
    assert gate_reinject.FLEET_CONTRACT.startswith(head), "FLEET_CONTRACT keeps CONTRACT's text before the waits"


@pytest.mark.parametrize(argnames="verdict", argvalues=VERDICTS)
@pytest.mark.parametrize(argnames="source", argvalues=SOURCES, ids=SOURCE_IDS)
def test_a_live_leg_with_a_stale_framework_is_told_the_keeper_moves_it(
    arena: Path,
    leg_host: LegHost,
    pinned_clock: str,
    stale_main_checkout: None,
    monkeypatch: pytest.MonkeyPatch,
    source: str,
    verdict: str,
) -> None:
    """AC-4.1: the first test's rows, with `framework_follow_verdict` replaced by a function that fails the test: a
    live fleet leg's session start prints the lag line and that the keeper, not the leg, fast-forwards the checkout
    and the leg parks at its next wait, computes no follow verdict, and logs ` fleet=leg` followed by the trunk's
    release alone, naming no follow verdict (design D2). Nothing is written under the host root (UB-5)."""
    monkeypatch.setattr(target=lib, name="framework_follow_verdict", value=follow_verdict_fails)
    seed_verdict(arena=arena, verdict=verdict)
    leg_host.seed()
    assert leg_host.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's leg is owned"
    seeded = leg_host.files()
    out = leg_session_start(arena=arena, payload_text=payload(arena=arena, source=source), host_root=leg_host.root)
    missing = [literal for literal in (STALE_LINE, KEEPER_MOVES_IT, PARK_AT_NEXT_WAIT) if literal not in out.stdout]
    assert missing == [], f"a live fleet leg's stale framework report lacks {missing}:\n{out.stdout}"
    logged = reinject_log(arena=arena)
    assert len(logged) == 1, f"one decision-log line per session start: {logged}"
    assert FLEET_LOG in logged[0][-1], f"the decision-log line does not mark the leg: {logged}"
    assert logged[0][-1].endswith(FLEET_LOG + TRUNK_LOG.format(key=TRUNK_TAG)), (
        f"the leg's decision-log line does not end with ` fleet=leg` and the trunk's release: {logged}"
    )
    assert VERDICT_LOG not in logged[0][-1], f"the leg's decision-log line names a follow verdict: {logged}"
    assert leg_host.files() == seeded, "session start wrote under the host root (UB-5)"


def test_a_live_leg_beside_a_recorded_single_run_spec_logs_the_fleet_mark(
    arena: Path, leg_host: LegHost, stale_main_checkout: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design D2 (verifier probe P11): a live fleet leg with no registered run, beside a recorded single-run spec
    state, gets that state at session start and logs UNREGISTERED_SINGLETON, and that line, like every other line of a
    leg, carries ` fleet=leg` before the trunk's release and names no follow verdict. Nothing is written under the host
    root (UB-5)."""
    monkeypatch.setattr(target=lib, name="framework_follow_verdict", value=follow_verdict_fails)
    write_file(path=orch(arena=arena).parent / lib.SINGLETON_DIRNAME / lib.STATE_FILENAME, text=SINGLE_RUN_SPEC_STATE)
    leg_host.seed()
    assert leg_host.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's leg is owned"
    text = payload(arena=arena)
    assert leg_context(arena=arena, payload_text=text, host_root=leg_host.root).resolve()[0] == lib.UNREGISTERED, (
        "the arena's leg has no registered run"
    )
    seeded = leg_host.files()
    out = leg_session_start(arena=arena, payload_text=text, host_root=leg_host.root).stdout
    assert SINGLETON_RECORDED in out, f"session start does not restore the single-run spec state:\n{out}"
    logged = reinject_log(arena=arena)
    assert [entry[-2] for entry in logged] == [SINGLETON_DECISION], f"one {SINGLETON_DECISION} line: {logged}"
    assert logged[0][-1].endswith(FLEET_LOG + TRUNK_LOG.format(key=TRUNK_TAG)), (
        f"the leg's {SINGLETON_DECISION} line does not end with ` fleet=leg` and the trunk's release: {logged}"
    )
    assert VERDICT_LOG not in logged[0][-1], f"the leg's decision-log line names a follow verdict: {logged}"
    assert leg_host.files() == seeded, "session start wrote under the host root (UB-5)"


@pytest.mark.parametrize(argnames="cause", argvalues=NOT_OWNED_CAUSES)
def test_session_start_without_a_live_leg_is_today_s(
    arena: Path,
    leg_host: LegHost,
    tmp_path: Path,
    pinned_clock: str,
    stale_main_checkout: None,
    monkeypatch: pytest.MonkeyPatch,
    cause: str,
) -> None:
    """AC-5.1, UB-1, UB-2: for each not-owned cause, an OWNED unfinished run's session start at startup equals, in
    stdout and decision-log decisions, the same arena's under an empty host root, and holds CONTRACT, the revision
    notice and the FOLLOW lines of `framework_follow_lines`. Neither host root is written (UB-5)."""
    seed_verdict(arena=arena, verdict=lib.OWNED)
    leg_host.seed()
    injected: Optional[Path] = leg_host.root
    if cause == UNRESOLVABLE_ROOT:
        assert leg_host.ownership_reason() == lib.OWNERSHIP_OWNED, "the seeded root would own the leg"
        monkeypatch.setattr(target=Path, name="home", value=staticmethod(home_unresolvable))
        injected = None
    else:
        HOST_ROOT_CAUSES[cause](leg_host)
        assert leg_host.ownership_reason() == cause, "the arena fails ownership for the cause the row names"
    seeded = leg_host.files()
    empty = tmp_path / EMPTY_HOST_DIRNAME
    empty.mkdir()
    text = payload(arena=arena, source=STARTUP)

    ctx = leg_context(arena=arena, payload_text=text, host_root=injected)
    not_owned = gate_reinject.run(ctx=ctx).stdout
    assert ctx.host_root == injected, "the row's context has the host root the row names"
    not_owned_log = reinject_log(arena=arena)
    empty_root = leg_session_start(arena=arena, payload_text=text, host_root=empty).stdout
    empty_root_log = reinject_log(arena=arena)[len(not_owned_log) :]

    assert not_owned == empty_root, f"the stdout differs from the empty host root's:\n{not_owned}\n---\n{empty_root}"
    assert not_owned_log == empty_root_log, "the decision-log decisions differ from the empty host root's"
    notice = lib.revision_notice(hooks_dir=HOOKS, today=pinned_clock)
    assert notice is not None, "the revision notice is inside its window on the pinned date"
    follow = lib.framework_follow_lines(
        project_dir=leg_host.project,
        stale=STALE,
        verdict=FOLLOW_VERDICT,
        host=lib.CLAUDE,
        wrapper=lib.wrapper_text(project_dir=leg_host.project),
    )
    missing = [part for part in (gate_reinject.CONTRACT, notice, *follow) if part not in not_owned]
    assert missing == [], f"today's session start lacks {missing}:\n{not_owned}"
    assert leg_host.files() == seeded, "session start wrote under the row's host root (UB-5)"
    assert tree_files(root=empty) == {}, "session start wrote under the empty host root (UB-5)"


# ---------------------------------------------------------------------------------------------------------
# 10. The clone's exclude file (issue #172, AC-4.1, UB-2): the gate is unchanged. `git status --porcelain` omits what
#     the exclude file covers, so a tree whose untracked paths it covers gets no uncommitted-change note, and an
#     untracked file that neither the exclude file nor a `.gitignore` covers is still reported.
# ---------------------------------------------------------------------------------------------------------

#: The clone's exclude file in a main checkout's git directory, as `git check-ignore --verbose` names its source.
INFO_EXCLUDE = Path(".git") / "info" / "exclude"
#: What a no-commit session leaves untracked in the target: the arena's orchestrator tree and a local notes file.
EXCLUDED_PATTERNS = ("/.claude/", "/local-notes.md")
EXCLUDED_FILE = Path("local-notes.md")
#: The control's `git status --porcelain` before the exclude file is written: `.claude/` one entry, the notes one more.
EXCLUDED_CHANGES = 2
#: A file a committed `.gitignore` covers, and the one untracked file nothing covers (UB-2).
GITIGNORE = Path(".gitignore")
IGNORED_FILE = Path("build.log")
UNEXCLUDED_FILE = Path("stray.txt")
UNEXCLUDED_CHANGES = 1
#: `git check-ignore --verbose`: `<source>:<line>:<pattern>` and a tab before the path.
CHECK_IGNORE_SOURCE_END = ":"
CHECK_IGNORE_PATH_START = "\t"
#: The note's text before its count: present in every uncommitted-change note, whatever the count.
NOTE_HEAD = DIRTY_NOTE.partition("{count}")[0]


@pytest.fixture
def excluded_tree(arena: Path, tmp_path: Path) -> Path:
    """The arena as a `git init` tree: one committed file, unchanged, beside the arena's untracked orchestrator tree and
    EXCLUDED_FILE. Its own config names an empty excludes file, so only the clone's exclude file and a `.gitignore`
    decide what is ignored, whatever the host's global config says. No exclude entry is written yet."""
    assert shutil.which(cmd=GIT) is not None, GIT_REQUIRED
    excludes = tmp_path / EMPTY_EXCLUDES_NAME
    excludes.write_text("", encoding="utf-8")
    init_repository(repository=arena, branch=TRUNK, excludes=excludes)
    commit_files(repository=arena, files={TARGET_FILE: TARGET_TEXT}, message="the target's own code")
    write_file(path=arena / EXCLUDED_FILE, text=WORK_TEXT)
    return arena


def write_exclude(*, tree: Path) -> None:
    """EXCLUDED_PATTERNS, one per line, as the clone's exclude file of `tree`."""
    write_file(path=tree / INFO_EXCLUDE, text="".join(pattern + LINE_END for pattern in EXCLUDED_PATTERNS))


def exclude_sources(*, tree: Path) -> Dict[str, str]:
    """Every untracked file of `tree`, ignored or not, keyed to the source of the pattern that ignores it."""
    untracked = git(repository=tree, args=("ls-files", "--others")).splitlines()
    assert untracked, f"test setup: {tree} has no untracked file"
    covering = git(repository=tree, args=("check-ignore", "--verbose", "--", *untracked)).splitlines()
    sources = {
        line.partition(CHECK_IGNORE_PATH_START)[2]: line.partition(CHECK_IGNORE_SOURCE_END)[0] for line in covering
    }
    return {path: sources.get(path, "") for path in untracked}


def test_a_tree_whose_untracked_files_are_excluded_gets_no_note(excluded_tree: Path) -> None:
    """AC-4.1: with no tracked path changed and every untracked path covered by an entry of the clone's exclude file,
    the gate prints no uncommitted-change note. Its control, the same tree before the exclude file is written, gets the
    note for both untracked paths."""
    text = payload(arena=excluded_tree)
    control = run_gate(arena=excluded_tree, payload_text=text)
    wanted = DIRTY_NOTE.format(count=EXCLUDED_CHANGES)
    check(label="the control reports both untracked paths", needle=wanted, wanted=True, out=control)

    write_exclude(tree=excluded_tree)
    changed = git(repository=excluded_tree, args=("status", "--porcelain", "--untracked-files=no"))
    assert changed == "", f"test setup: a tracked path is changed:\n{changed}"
    sources = exclude_sources(tree=excluded_tree)
    uncovered = {path: source for path, source in sources.items() if source != INFO_EXCLUDE.as_posix()}
    assert uncovered == {}, f"test setup: untracked paths the clone's exclude file does not cover: {uncovered}"

    out = run_gate(arena=excluded_tree, payload_text=text)
    check(label="an excluded tree gets no uncommitted-change note", needle=NOTE_HEAD, wanted=False, out=out)


def test_an_unexcluded_untracked_file_gets_the_note(excluded_tree: Path) -> None:
    """UB-2: beside the paths the clone's exclude file covers and a file a committed `.gitignore` covers, one untracked
    file that neither covers is still reported: the note counts it alone."""
    write_exclude(tree=excluded_tree)
    ignore = {GITIGNORE: IGNORED_FILE.as_posix() + LINE_END}
    commit_files(repository=excluded_tree, files=ignore, message="ignore the build log")
    write_file(path=excluded_tree / IGNORED_FILE, text=WORK_TEXT)
    write_file(path=excluded_tree / UNEXCLUDED_FILE, text=WORK_TEXT)
    sources = exclude_sources(tree=excluded_tree)
    assert sources[IGNORED_FILE.as_posix()] == GITIGNORE.as_posix(), f"test setup: `.gitignore` covers: {sources}"
    assert sources[UNEXCLUDED_FILE.as_posix()] == "", f"test setup: {UNEXCLUDED_FILE} is covered: {sources}"

    out = run_gate(arena=excluded_tree, payload_text=payload(arena=excluded_tree))
    wanted = DIRTY_NOTE.format(count=UNEXCLUDED_CHANGES)
    check(label="the unexcluded untracked file is reported", needle=wanted, wanted=True, out=out)
