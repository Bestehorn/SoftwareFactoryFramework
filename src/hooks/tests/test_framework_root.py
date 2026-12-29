"""Hook rows of issue #182: the hook runtime reads the framework from the root a target clone's record names.

The row `src/hooks/tests/test_framework_root.py` of design § Testing strategy (`.claude/specs/` directory
`issue-182-configurable-framework-root`, D4 and D5). Each row builds, in `tmp_path`, a target clone whose `.git`
directory holds the root record in D1's `json.dumps` form, the framework root it names, and a third directory. Each of
the three holds its own copy of the framework files — the contract of each host, the release marker, a wrapper, a venv
interpreter, the settings accessor and its settings, the update check's result record and a live run — so every read
shows which directory it came from. The accessor comes from either layout, as `test_delivery_gates.ACCESSOR_SOURCES`.
No row runs git itself: D1 reads `.git` as files.

`Context.framework_root` and the `framework_root` keyword of `live_unparked_runs` are names the change adds (T18): a
row reads the first only after an `assert hasattr(...)` that names it and passes the second only after asserting that
`inspect.signature(...).parameters` holds it, so the module always collects and each row is red on an assertion. The
patched rows replace `hooklib.framework_root` with a stand-in that answers the third directory while the record names
the root (AC-4.1). The `KIRO` row (UB-4) and the local-settings row (AC-1.5) pin behaviour that holds before the change.
The expected texts are this module's own literals.

The rows for the verifier's findings F1, F2 and F4 pin the freshness cache keyed on the root's release marker, the
loop gate's hand-off check and freshness check under a configured root, and a record that cannot be read. Their
stand-ins replace `hooklib.framework_stale` (no git starts; it reads the marker of the directory it is given),
`hooklib.framework_follow_verdict`, the `subprocess` module inside `gate_issue_loop` (each process is recorded, none
starts) and `Path.read_bytes` for the record alone.

The rows for the verifier's findings F8 and F9 pin that the follow verdict looks for the live runs under the root, and
that every message of the loop gate and the reinject gate that names the wrapper names the root's. They run the real
`framework_follow_verdict` and replace only `hooklib._git_bytes`, the one way it runs git (no process starts), and, at
session start, `hooklib._git`, which the reinject gate's working-tree status runs through.

The rows of the last section answer the verifier's findings F10 and F11 at the loop gate's Stop in a configured
target: its freshness check is asked about the target, every git call of its follow verdict runs in the target, its
FOLLOW refusal prints the move as `git -C "<target>"`, and a live run registered under the root holds a contract
change. They use the same two stand-ins, the first recording the directory each freshness check is asked about, and
assert every directory the stand-ins record.
"""

from __future__ import annotations

import inspect
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Protocol, Sequence, Tuple

import pytest

import gate_issue_loop
import gate_merge_steward
import gate_reinject
import gate_scoped_temp
import hooklib as lib

HOOKS_DIR = Path(__file__).resolve().parent.parent

# --- the session ------------------------------------------------------------------------------------------------------
SID = "182a0000-1111-2222-3333-444455556666"
#: Another session's run, registered and at work in each of the three directories.
LIVE_SID = "182b0000-1111-2222-3333-444455556666"
PAYLOAD_SESSION_ID = "session_id"
PAYLOAD_CWD = "cwd"
PAYLOAD_EVENT = "hook_event_name"
PAYLOAD_TOOL_NAME = "tool_name"
PAYLOAD_TOOL_INPUT = "tool_input"
PAYLOAD_COMMAND = "command"
PRE_TOOL_USE = "PreToolUse"
BASH = "Bash"
#: A command the merge-steward gate refuses where the delivery settings say `steward`, and allows where they say
#: `direct`.
TRUNK_MERGE_COMMAND = "gh pr merge 77 --squash"
EXIT_ALLOW = 0
EXIT_BLOCK = 2

# --- the three directories, each named by its label -------------------------------------------------------------------
TARGET = "target"
ROOT = "root"
THIRD = "third"

# --- the layout of a directory ----------------------------------------------------------------------------------------
GIT_DIR = ".git"
ROOT_RECORD_FILE = "framework-root.json"
ROOT_MEMBER = "root"
CLAUDE_CONFIG = Path(".claude")
KIRO_CONFIG = Path(".kiro")
CONTRACT_FILE = "CONTRACT_VERSION"
#: Each host's contract and agent state under a directory, by `Host.name`.
CONTRACT_FILES: Dict[str, Path] = {
    lib.CLAUDE.name: CLAUDE_CONFIG / "hooks" / CONTRACT_FILE,
    lib.KIRO.name: KIRO_CONFIG / "hooks-bin" / CONTRACT_FILE,
}
STATE_BASES: Dict[str, Path] = {
    lib.CLAUDE.name: CLAUDE_CONFIG / "agent-state",
    lib.KIRO.name: KIRO_CONFIG / "agent-state",
}
MARKER_FILE = CLAUDE_CONFIG / "FRAMEWORK_COMMIT"
SCRIPTS_DIR = Path("scripts")
WRAPPER_FILE = SCRIPTS_DIR / "github_wrapper.py"
VENV_PYTHON = Path("venv") / "Scripts" / "python.exe"
ACCESSOR_NAME = "framework_settings.py"
ACCESSOR_FILE = SCRIPTS_DIR / ACCESSOR_NAME
#: The accessor's source: this repository's product file, else (the suite installed as `.claude/hooks/tests/`) the
#: project's installed copy.
ACCESSOR_SOURCES = (
    HOOKS_DIR.parent / "payload" / "scripts" / ACCESSOR_NAME,
    HOOKS_DIR.parents[1] / "scripts" / ACCESSOR_NAME,
)
SETTINGS_FILE = Path("config") / "framework.json"
UPDATE_RECORD_FILE = Path(GIT_DIR) / "framework-update.json"
ORCHESTRATOR_DIR = "issue-work-orchestrator"
REGISTRY_FILE = "registry.json"
RUNS_DIR = "runs"
RESUME_FILE = "resume_state.md"
HOOK_DECISIONS_DIR = ".hook-decisions"
HOOK_DECISIONS_GLOB = "*.log"
LOCAL_SETTINGS_FILE = CLAUDE_CONFIG / "settings.local.json"
TMP_DIR = Path("tmp")
SCOPED_TEMP_DIR = TMP_DIR / "os-temp"

# --- the JSON members -------------------------------------------------------------------------------------------------
FIELD_DELIVERY = "delivery"
FIELD_MERGE = "merge"
FIELD_TRUNK = "trunk"
MERGE_DIRECT = "direct"
MERGE_STEWARD = "steward"
FIELD_STATE = "state"
FIELD_TAG = "tag"
FIELD_INSTALLED = "installed"
STATE_AVAILABLE = "available"
FIELD_RUN_ID = "run_id"
FIELD_HEARTBEAT = "last_heartbeat"
HEARTBEAT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
FIELD_ENV = "env"
FIELD_TMPDIR = "TMPDIR"

# --- the texts --------------------------------------------------------------------------------------------------------
ENCODING = "utf-8"
LINE_END = "\n"
JSON_INDENT = 2
MARKER_SHA = "0" * 40
MARKER_DATE = "2026-01-05"
#: The release tag of each directory's marker, and the newer tag of each directory's update record.
MARKER_TAGS = {TARGET: "v2026.01.01", ROOT: "v2026.01.02", THIRD: "v2026.01.03"}
UPDATE_TAGS = {TARGET: "v2026.02.01", ROOT: "v2026.02.02", THIRD: "v2026.02.03"}
#: The two parts of the FRAMEWORK UPDATE line that name the record's tag and the marker's tag.
UPDATE_RELEASE = "release {tag} is available"
UPDATE_LOCAL = "this checkout runs {tag}."
#: A run at work: neither released nor parked.
RUNNING_STATE = "SESSION_ID: {session}\nStatus: IN_PROGRESS\nPhase: IMPLEMENT\n"
LOGGED_HOOK = "framework-root-row"
LOGGED_DECISION = "LOGGED"
LOGGED_DETAIL = "where the hook decision log lands"

# --- the names the change adds ----------------------------------------------------------------------------------------
CONTEXT_FRAMEWORK_ROOT = "framework_root"
MISSING_CONTEXT_FRAMEWORK_ROOT = "hooklib.Context has no framework_root (design D5)"
HOOKLIB_FRAMEWORK_ROOT = "framework_root"
MISSING_HOOKLIB_FRAMEWORK_ROOT = "hooklib has no framework_root (design D4)"
FRAMEWORK_ROOT_KEYWORD = "framework_root"
MISSING_LIVE_RUNS_KEYWORD = "hooklib.live_unparked_runs takes no framework_root keyword (design D5)"


# =====================================================================================================================
# The three directories
# =====================================================================================================================


class World(NamedTuple):
    """A configured target clone, the framework root its record names, a third directory, and the moment the runs
    were seeded at."""

    target: Path
    root: Path
    third: Path
    now: float


def contract_of(*, label: str, host: lib.Host) -> str:
    return f"{label}-{host.name}-contract"


def trunk_of(*, label: str) -> str:
    return f"{label}-trunk"


def run_id_of(*, label: str) -> str:
    return f"{label}-run"


def write(*, path: Path, text: str) -> Path:
    """`text` as the exact UTF-8 bytes of `path`, its parent directories created."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding=ENCODING))
    return path


def accessor_source() -> Path:
    """The accessor to install: the first of ACCESSOR_SOURCES that exists; an assertion names both otherwise."""
    for candidate in ACCESSOR_SOURCES:
        if candidate.is_file():
            return candidate
    raise AssertionError(f"no settings accessor at {ACCESSOR_SOURCES[0]} or at {ACCESSOR_SOURCES[1]}")


def seed_run(*, directory: Path, session: str, run_id: str, now: float) -> Path:
    """A run of `session` at work, registered under the Claude Code agent state of `directory` with a heartbeat at
    `now`; -> its run directory, `runs/<session[:8]>`."""
    orchestrator = directory / STATE_BASES[lib.CLAUDE.name] / ORCHESTRATOR_DIR
    registry = orchestrator / REGISTRY_FILE
    entries: Dict[str, object] = json.loads(s=registry.read_text(encoding=ENCODING)) if registry.is_file() else {}
    entries[session] = {FIELD_RUN_ID: run_id, FIELD_HEARTBEAT: time.strftime(HEARTBEAT_FORMAT, time.gmtime(now))}
    write(path=registry, text=json.dumps(obj=entries) + LINE_END)
    run_dir = orchestrator / RUNS_DIR / session[:8]
    write(path=run_dir / RESUME_FILE, text=RUNNING_STATE.format(session=session))
    return run_dir


def write_delivery(*, directory: Path, label: str, merge: str) -> Path:
    """`directory`'s settings file: delivery through `merge`, on the trunk named by `label`."""
    settings = {FIELD_DELIVERY: {FIELD_MERGE: merge, FIELD_TRUNK: trunk_of(label=label)}}
    return write(path=directory / SETTINGS_FILE, text=json.dumps(obj=settings) + LINE_END)


def write_marker(*, directory: Path, tag: str) -> Path:
    """`directory`'s release marker, naming the release `tag`."""
    return write(path=directory / MARKER_FILE, text=f"{MARKER_SHA} {MARKER_DATE} {tag}{LINE_END}")


def furnish(*, directory: Path, label: str, merge: str, now: float) -> Path:
    """Give `directory` its own copy of every framework file a hook reads, each naming `label`."""
    for host in (lib.CLAUDE, lib.KIRO):
        write(path=directory / CONTRACT_FILES[host.name], text=contract_of(label=label, host=host) + LINE_END)
    write_marker(directory=directory, tag=MARKER_TAGS[label])
    write(path=directory / WRAPPER_FILE, text=f"# the {label} wrapper{LINE_END}")
    write(path=directory / VENV_PYTHON, text="")
    shutil.copyfile(src=accessor_source(), dst=directory / ACCESSOR_FILE)
    write_delivery(directory=directory, label=label, merge=merge)
    record = {FIELD_STATE: STATE_AVAILABLE, FIELD_TAG: UPDATE_TAGS[label], FIELD_INSTALLED: MARKER_TAGS[label]}
    write(path=directory / UPDATE_RECORD_FILE, text=json.dumps(obj=record, indent=JSON_INDENT) + LINE_END)
    seed_run(directory=directory, session=LIVE_SID, run_id=run_id_of(label=label), now=now)
    return directory


def write_root_record(*, target: Path, root: Path) -> Path:
    """The root record in the target's git common directory, its `.git` directory, naming `root` (design D1)."""
    text = json.dumps(obj={ROOT_MEMBER: root.as_posix()}) + LINE_END
    return write(path=target / GIT_DIR / ROOT_RECORD_FILE, text=text)


@pytest.fixture
def world(tmp_path: Path) -> World:
    """The target and the root hold `direct` delivery settings, the third directory `steward`."""
    now = time.time()
    target = furnish(directory=tmp_path / TARGET, label=TARGET, merge=MERGE_DIRECT, now=now)
    root = furnish(directory=tmp_path / ROOT, label=ROOT, merge=MERGE_DIRECT, now=now)
    third = furnish(directory=tmp_path / THIRD, label=THIRD, merge=MERGE_STEWARD, now=now)
    write_root_record(target=target, root=root)
    return World(target=target, root=root, third=third, now=now)


# =====================================================================================================================
# The session, the paths and the new names
# =====================================================================================================================


def context(*, project: Path, host: lib.Host = lib.CLAUDE) -> lib.Context:
    """A PreToolUse of TRUNK_MERGE_COMMAND in `project`, with an empty environment, as the gate suites build one."""
    payload = {
        PAYLOAD_SESSION_ID: SID,
        PAYLOAD_CWD: project.as_posix(),
        PAYLOAD_EVENT: PRE_TOOL_USE,
        PAYLOAD_TOOL_NAME: BASH,
        PAYLOAD_TOOL_INPUT: {PAYLOAD_COMMAND: TRUNK_MERGE_COMMAND},
    }
    return lib.Context(
        payload=lib.Payload.parse(text=json.dumps(obj=payload)),
        host=host,
        environ={},
        hooks_dir=HOOKS_DIR,
        cwd=project,
    )


def same_path(*, found: object, expected: Path) -> bool:
    """True when `found` is a path or a path text naming the same file as `expected`."""
    return isinstance(found, (str, Path)) and Path(found).resolve() == expected.resolve()


def assert_configured(*, world: World) -> None:
    """The world is configured: `hooklib.framework_root` (design D4) reads the target's record as the root."""
    found = lib.framework_root(project_dir=world.target)
    assert same_path(found=found, expected=world.root), f"the record names {world.root}; framework_root gives {found}"


def framework_root_of(*, ctx: lib.Context) -> Path:
    """`ctx.framework_root`, read after an assertion that names it."""
    assert hasattr(ctx, CONTEXT_FRAMEWORK_ROOT), MISSING_CONTEXT_FRAMEWORK_ROOT
    root: Path = ctx.framework_root
    return root


def logged_lines(*, directory: Path) -> List[str]:
    """Every line of the hook decision log under the Claude Code agent state of `directory`."""
    folder = directory / STATE_BASES[lib.CLAUDE.name] / ORCHESTRATOR_DIR / HOOK_DECISIONS_DIR
    logs = sorted(folder.glob(HOOK_DECISIONS_GLOB)) if folder.is_dir() else []
    return [line for log in logs for line in log.read_text(encoding=ENCODING).splitlines()]


# =====================================================================================================================
# AC-1.2 to AC-1.4, UB-4 — a configured target: the Context reads the root
# =====================================================================================================================


class HostCase(NamedTuple):
    name: str
    host: lib.Host
    reads_the_record: bool  # True: the root the record names; False: the project directory (UB-4)


HOST_CASES = (
    HostCase(name="claude-code-takes-the-root", host=lib.CLAUDE, reads_the_record=True),
    HostCase(name="kiro-takes-the-project", host=lib.KIRO, reads_the_record=False),
)


@pytest.mark.parametrize(argnames="case", argvalues=HOST_CASES, ids=[case.name for case in HOST_CASES])
def test_context_framework_root_is_the_root_the_record_names(case: HostCase, world: World) -> None:
    """AC-1.2 to AC-1.4, UB-4: `Context.framework_root` of a configured target is the root its record names under
    Claude Code, and the project directory under Kiro."""
    assert_configured(world=world)
    found = framework_root_of(ctx=context(project=world.target, host=case.host))
    expected = world.root if case.reads_the_record else world.target
    assert same_path(found=found, expected=expected), f"{case.name}: Context.framework_root is {found}, not {expected}"


def test_state_base_and_the_session_s_run_are_under_the_root(world: World) -> None:
    """AC-1.2: `Context.state_base` of a configured target is `<root>/.claude/agent-state`, and the session's run
    resolves through the root's registry to its directory there, while the target holds a run registry of its own."""
    assert_configured(world=world)
    own_run = seed_run(directory=world.root, session=SID, run_id=run_id_of(label=ROOT), now=world.now)
    ctx = context(project=world.target)
    expected = world.root / STATE_BASES[lib.CLAUDE.name]
    assert same_path(found=ctx.state_base, expected=expected), (
        f"Context.state_base is {ctx.state_base}, not the framework root's {expected}"
    )
    verdict, run_dir = ctx.resolve()
    assert verdict == lib.OWNED and same_path(found=run_dir, expected=own_run), (
        f"the session's run resolves to {verdict} {run_dir}, not {lib.OWNED} {own_run}"
    )


def test_the_hook_decision_log_lands_under_the_root(world: World) -> None:
    """AC-1.2: `Context.log` of a configured target writes the hook decision log under the root's agent state, and
    nothing under the target's."""
    assert_configured(world=world)
    context(project=world.target).log(hook=LOGGED_HOOK, decision=LOGGED_DECISION, detail=LOGGED_DETAIL)
    under_root = logged_lines(directory=world.root)
    under_target = logged_lines(directory=world.target)
    logged = f"\t{LOGGED_HOOK}\t{LOGGED_DECISION}\t{LOGGED_DETAIL}"
    assert any(line.endswith(logged) for line in under_root), (
        f"no hook decision log line under {world.root}: the root's log holds {under_root}, the target's {under_target}"
    )
    assert under_target == [], f"the target's agent state receives no hook decision log: {under_target}"


def test_contract_version_is_the_root_s(world: World) -> None:
    """AC-1.4: `Context.contract_version` of a configured target reads `<root>/.claude/hooks/CONTRACT_VERSION`, while
    the target holds a contract of its own."""
    assert_configured(world=world)
    found = context(project=world.target).contract_version
    expected = contract_of(label=ROOT, host=lib.CLAUDE)
    assert found == expected, f"Context.contract_version is {found!r}, not the framework root's {expected!r}"


def test_the_accessor_is_loaded_from_the_root(world: World) -> None:
    """AC-1.3: read through `Context.framework_root`, `delivery_settings` loads `<root>/scripts/framework_settings.py`
    with the root as its root and reads `<root>/config/framework.json`, while the target holds both of its own."""
    assert_configured(world=world)
    root = framework_root_of(ctx=context(project=world.target))
    found = lib.delivery_settings(project_dir=root)[FIELD_TRUNK]
    expected = trunk_of(label=ROOT)
    assert found == expected, f"the delivery trunk read through {root} is {found!r}, not the root's {expected!r}"


def test_the_wrapper_and_the_interpreter_come_from_the_root(world: World) -> None:
    """AC-1.3: given `Context.framework_root`, `project_wrapper` names `<root>/scripts/github_wrapper.py` and
    `python_interpreter` the root's venv interpreter, while the target holds a wrapper and a venv of its own."""
    assert_configured(world=world)
    root = framework_root_of(ctx=context(project=world.target))
    wrapper = lib.project_wrapper(project_dir=root)
    expected_wrapper = world.root / WRAPPER_FILE
    assert same_path(found=wrapper, expected=expected_wrapper), f"project_wrapper is {wrapper}, not {expected_wrapper}"
    interpreter = lib.python_interpreter(project_dir=root)
    expected_interpreter = world.root / VENV_PYTHON
    assert same_path(found=interpreter, expected=expected_interpreter), (
        f"python_interpreter is {interpreter}, not {expected_interpreter}"
    )


def test_the_interpreter_is_the_running_one_when_the_root_has_no_venv(world: World) -> None:
    """AC-1.3: with no venv under the root, `python_interpreter` of `Context.framework_root` is the running
    interpreter, while the target holds a venv."""
    assert_configured(world=world)
    (world.root / VENV_PYTHON).unlink()
    root = framework_root_of(ctx=context(project=world.target))
    found = lib.python_interpreter(project_dir=root)
    assert found == sys.executable, f"python_interpreter is {found}, not the running interpreter {sys.executable}"


# =====================================================================================================================
# AC-4.1 — every reader takes its root from `hooklib.framework_root`
# =====================================================================================================================


class ReaderCheck(Protocol):
    def __call__(self, *, ctx: lib.Context, world: World) -> None: ...


class PatchedReader(NamedTuple):
    name: str
    check: ReaderCheck


def state_base_follows(*, ctx: lib.Context, world: World) -> None:
    expected = world.third / STATE_BASES[lib.CLAUDE.name]
    assert same_path(found=ctx.state_base, expected=expected), f"Context.state_base is {ctx.state_base}, not {expected}"


def contract_version_follows(*, ctx: lib.Context, world: World) -> None:
    expected = contract_of(label=THIRD, host=lib.CLAUDE)
    assert ctx.contract_version == expected, f"Context.contract_version is {ctx.contract_version!r}, not {expected!r}"


def accessor_follows(*, ctx: lib.Context, world: World) -> None:
    """The merge-steward gate reads the delivery settings through the accessor of the third directory: `steward`."""
    decision = gate_merge_steward.run(ctx=ctx)
    trunk = trunk_of(label=THIRD)
    assert decision.exit_code == EXIT_BLOCK and trunk in decision.stderr, (
        f"merge-steward did not read the third directory's `steward` and `{trunk}`: exit {decision.exit_code}, "
        f"standard error {decision.stderr!r}"
    )


def project_wrapper_follows(*, ctx: lib.Context, world: World) -> None:
    wrapper = lib.project_wrapper(project_dir=framework_root_of(ctx=ctx))
    expected = world.third / WRAPPER_FILE
    assert same_path(found=wrapper, expected=expected), f"project_wrapper is {wrapper}, not {expected}"


def python_interpreter_follows(*, ctx: lib.Context, world: World) -> None:
    interpreter = lib.python_interpreter(project_dir=framework_root_of(ctx=ctx))
    expected = world.third / VENV_PYTHON
    assert same_path(found=interpreter, expected=expected), f"python_interpreter is {interpreter}, not {expected}"


def release_marker_follows(*, ctx: lib.Context, world: World) -> None:
    """The session start's FRAMEWORK UPDATE line compares the third directory's release marker."""
    report = gate_reinject.update_report(ctx=ctx)
    expected = UPDATE_LOCAL.format(tag=MARKER_TAGS[THIRD])
    assert expected in report, f"the update line does not hold {expected!r}: {report!r}"


def update_record_follows(*, ctx: lib.Context, world: World) -> None:
    """The session start's FRAMEWORK UPDATE line comes from the third directory's update record."""
    report = gate_reinject.update_report(ctx=ctx)
    expected = UPDATE_RELEASE.format(tag=UPDATE_TAGS[THIRD])
    assert expected in report, f"the update line does not hold {expected!r}: {report!r}"


def live_runs_follow(*, ctx: lib.Context, world: World) -> None:
    """The clone's live runs are the Claude Code runs registered under the third directory."""
    root = framework_root_of(ctx=ctx)
    assert FRAMEWORK_ROOT_KEYWORD in inspect.signature(obj=lib.live_unparked_runs).parameters, MISSING_LIVE_RUNS_KEYWORD
    runs = lib.live_unparked_runs(project_dir=world.target, session=SID, now=world.now, framework_root=root)
    expected = (run_id_of(label=THIRD),)
    assert runs == expected, f"live_unparked_runs read {runs}, not the third directory's {expected}"


PATCHED_READERS = (
    PatchedReader(name="state-base", check=state_base_follows),
    PatchedReader(name="contract-version", check=contract_version_follows),
    PatchedReader(name="settings-accessor", check=accessor_follows),
    PatchedReader(name="project-wrapper", check=project_wrapper_follows),
    PatchedReader(name="python-interpreter", check=python_interpreter_follows),
    PatchedReader(name="release-marker", check=release_marker_follows),
    PatchedReader(name="update-record", check=update_record_follows),
    PatchedReader(name="live-runs", check=live_runs_follow),
)


def stand_in_framework_root(*, monkeypatch: pytest.MonkeyPatch, answer: Path) -> None:
    """Replace `hooklib.framework_root` with a stand-in that answers `answer` for every directory and host."""
    assert hasattr(lib, HOOKLIB_FRAMEWORK_ROOT), MISSING_HOOKLIB_FRAMEWORK_ROOT

    def stand_in(project_dir: Path, host: lib.Host = lib.CLAUDE) -> Path:
        return answer

    monkeypatch.setattr(target=lib, name=HOOKLIB_FRAMEWORK_ROOT, value=stand_in)


@pytest.mark.parametrize(argnames="reader", argvalues=PATCHED_READERS, ids=[reader.name for reader in PATCHED_READERS])
def test_every_reader_takes_its_root_from_hooklib_framework_root(
    reader: PatchedReader, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.1: with `hooklib.framework_root` replaced by a stand-in that answers the third directory, while the
    target's record names the root, `state_base`, `contract_version`, the accessor, `project_wrapper`,
    `python_interpreter`, the release marker, the update record and the live-run read each take the third directory's
    copy: no reader resolves the root by a copy of design D1 of its own."""
    stand_in_framework_root(monkeypatch=monkeypatch, answer=world.third)
    found = lib.framework_root(project_dir=world.target)
    assert same_path(found=found, expected=world.third), f"the stand-in answers {found}, not {world.third}"
    reader.check(ctx=context(project=world.target), world=world)


# =====================================================================================================================
# UB-4, AC-1.5 — what stays in the project directory
# =====================================================================================================================


def test_kiro_resolves_every_path_under_the_project(world: World) -> None:
    """UB-4: under Kiro, `hooklib.framework_root` of a configured target is the target, and `Context.state_base` and
    `Context.contract_version` read the target's `.kiro`, while the root holds a Kiro contract of its own."""
    assert_configured(world=world)
    found = lib.framework_root(project_dir=world.target, host=lib.KIRO)
    assert same_path(found=found, expected=world.target), f"framework_root under Kiro is {found}, not {world.target}"
    ctx = context(project=world.target, host=lib.KIRO)
    expected_base = world.target / STATE_BASES[lib.KIRO.name]
    assert same_path(found=ctx.state_base, expected=expected_base), (
        f"Context.state_base under Kiro is {ctx.state_base}, not {expected_base}"
    )
    expected_contract = contract_of(label=TARGET, host=lib.KIRO)
    assert ctx.contract_version == expected_contract, (
        f"Context.contract_version under Kiro is {ctx.contract_version!r}, not {expected_contract!r}"
    )


def test_scoped_temp_still_writes_the_target_s_local_settings(world: World) -> None:
    """AC-1.5: the scoped-temp gate of a configured target writes the harness file `.claude/settings.local.json` and
    the scoped temp directory in the target, and neither in the root."""
    assert_configured(world=world)
    decision = gate_scoped_temp.run(ctx=context(project=world.target))
    assert decision.exit_code == EXIT_ALLOW, f"the scoped-temp gate exits {decision.exit_code}: {decision.stdout!r}"
    written = world.target / LOCAL_SETTINGS_FILE
    assert written.is_file(), f"no local settings file at {written}: {decision.stdout!r}"
    scoped = json.loads(s=written.read_text(encoding=ENCODING))[FIELD_ENV][FIELD_TMPDIR]
    expected = world.target / SCOPED_TEMP_DIR
    assert same_path(found=scoped, expected=expected), f"TMPDIR names {scoped}, not {expected}"
    assert not (world.root / LOCAL_SETTINGS_FILE).exists(), "the root receives no local settings file"
    assert not (world.root / TMP_DIR).exists(), "the root receives no scoped temp directory"


# =====================================================================================================================
# AC-1.3, AC-1.4, AC-3.3 — the freshness cache, the loop gate and an unreadable record (verifier F1, F2, F4)
# =====================================================================================================================

STOP = "Stop"
#: The session's own single-issue run, claiming ISSUE_NUMBER, at a phase.
SINGLE_ISSUE_STATE = (
    "SESSION_ID: {session}\nStatus: IN_PROGRESS\nPhase: {phase}\nMODE: SINGLE_ISSUE\nCURRENT_ISSUE: #{issue}\n"
)
PHASE_DONE = "DONE"
PHASE_IMPLEMENT = "IMPLEMENT"
ISSUE_NUMBER = "182"
ACK_TEXT = "acknowledged" + LINE_END
#: The wrapper verb the loop gate releases a delivered single-issue run through, and the exit that lets it go.
CHECK_HANDOFF = "check-handoff"
CHECK_PASSED = 0
CWD_KEYWORD = "cwd"
#: The names the stand-ins replace.
SUBPROCESS_NAME = "subprocess"
FRAMEWORK_STALE_NAME = "framework_stale"
FOLLOW_VERDICT_NAME = "framework_follow_verdict"
#: What the stand-in freshness check answers: a trunk on a release newer than every marker of this module.
TRUNK_REF = "origin/main"
TRUNK_TAG = "v2026.12.31"
#: The trunk's contract when the stand-in answers a contract change.
TRUNK_CONTRACT = "the-trunk-s-contract"
LOCAL_VERSION = "the-checkout-s-contract"
#: The release each directory's marker moves to between two cached reads.
MOVED_TAGS = {TARGET: "v2026.03.01", ROOT: "v2026.03.02"}
UNREADABLE_RECORD = "the root record cannot be read"


def stop_context(*, project: Path) -> lib.Context:
    """A Stop of the session in `project`, with an empty environment, as the loop-gate suites build one."""
    payload = {PAYLOAD_SESSION_ID: SID, PAYLOAD_CWD: project.as_posix(), PAYLOAD_EVENT: STOP}
    return lib.Context(
        payload=lib.Payload.parse(text=json.dumps(obj=payload)),
        host=lib.CLAUDE,
        environ={},
        hooks_dir=HOOKS_DIR,
        cwd=project,
    )


def seed_single_issue_run(*, world: World, phase: str) -> Path:
    """The session's own single-issue run of ISSUE_NUMBER at `phase`, registered under the root, with the root's
    contract acknowledged; -> its run directory."""
    run_dir = seed_run(directory=world.root, session=SID, run_id=run_id_of(label=ROOT), now=world.now)
    write(path=run_dir / RESUME_FILE, text=SINGLE_ISSUE_STATE.format(session=SID, phase=phase, issue=ISSUE_NUMBER))
    version = contract_of(label=ROOT, host=lib.CLAUDE)
    write(path=lib.contract_ack_file(run_dir=run_dir, version=version), text=ACK_TEXT)
    return run_dir


class StartedProcess(NamedTuple):
    """A process the loop gate started: the interpreter, the script, the script's arguments and the working
    directory, each path resolved."""

    interpreter: Path
    script: Path
    arguments: Tuple[str, ...]
    cwd: Path


class ProcessRecorder:
    """Takes the place of the `subprocess` module inside `gate_issue_loop`: each `run` is recorded as a StartedProcess
    and answered with `returncode` (CHECK_PASSED unless given) and no output, no process started; every other name is
    the module's own, so the gate's `except subprocess.SubprocessError` still matches."""

    def __init__(self, returncode: int = CHECK_PASSED) -> None:
        self.started: List[StartedProcess] = []
        self.returncode = returncode

    def run(self, args: Sequence[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        interpreter, script, *arguments = [str(word) for word in args]
        self.started.append(
            StartedProcess(
                interpreter=Path(interpreter).resolve(),
                script=Path(script).resolve(),
                arguments=tuple(arguments),
                cwd=Path(str(kwargs[CWD_KEYWORD])).resolve(),
            )
        )
        return subprocess.CompletedProcess(args=list(args), returncode=self.returncode, stdout="", stderr="")

    def __getattr__(self, name: str) -> Any:
        return getattr(subprocess, name)


def record_processes(*, monkeypatch: pytest.MonkeyPatch, returncode: int = CHECK_PASSED) -> ProcessRecorder:
    recorder = ProcessRecorder(returncode=returncode)
    monkeypatch.setattr(target=gate_issue_loop, name=SUBPROCESS_NAME, value=recorder)
    return recorder


def stand_in_framework_stale(*, monkeypatch: pytest.MonkeyPatch, contract_change: bool = False) -> List[str]:
    """Replace `hooklib.framework_stale` with a stand-in that starts no git: it reads the release marker of the
    `marker_dir` it is given (None means `project_dir`, as the real check reads it) and answers a trunk on TRUNK_TAG,
    with that marker's tag as the checkout's; with `contract_change`, a trunk whose contract is TRUNK_CONTRACT, a
    contract change. -> the tag each call read, in order."""
    read: List[str] = []

    def stand_in(
        project_dir: Path, local_version: str, host: lib.Host = lib.CLAUDE, *, marker_dir: Optional[Path] = None
    ) -> lib.FrameworkStale:
        tag = lib.marker_tag(line=lib.local_marker(project_dir=marker_dir or project_dir, host=host))
        read.append(tag)
        return lib.FrameworkStale(
            ref=TRUNK_REF,
            trunk_contract=TRUNK_CONTRACT if contract_change else "",
            local_contract=local_version,
            trunk_tag=TRUNK_TAG,
            local_tag=tag,
            contract_change=contract_change,
        )

    monkeypatch.setattr(target=lib, name=FRAMEWORK_STALE_NAME, value=stand_in)
    return read


class CacheCase(NamedTuple):
    name: str
    moved: str  # the label of the directory whose release marker moves to MOVED_TAGS between the two reads
    rechecked: bool  # True: the second read runs the check and answers the moved marker; False: the cached answer


CACHE_CASES = (
    CacheCase(name="the-root-moves-to-a-new-release", moved=ROOT, rechecked=True),
    CacheCase(name="only-the-target-s-marker-moves", moved=TARGET, rechecked=False),
)


@pytest.mark.parametrize(argnames="case", argvalues=CACHE_CASES, ids=[case.name for case in CACHE_CASES])
def test_the_freshness_cache_is_keyed_on_the_root_s_release_marker(
    case: CacheCase, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.4 (design D5, verifier F1): `framework_stale_cached` of a configured target, given its framework root as
    `marker_dir`, keys the cached answer on the root's release marker: after the root moves to a new release the
    check runs again and answers it, and after only the target's own marker moves the cached answer stands, the check
    not run."""
    assert_configured(world=world)
    root = framework_root_of(ctx=context(project=world.target))
    checks = stand_in_framework_stale(monkeypatch=monkeypatch)
    cache_dir = world.root / STATE_BASES[lib.CLAUDE.name] / ORCHESTRATOR_DIR

    def cached_tag() -> str:
        answer = lib.framework_stale_cached(
            project_dir=world.target, local_version=LOCAL_VERSION, host=lib.CLAUDE, cache_dir=cache_dir, marker_dir=root
        )
        assert answer is not None, "the stand-in check answers a stale trunk"
        return answer.local_tag

    first = cached_tag()
    assert (first, checks) == (MARKER_TAGS[ROOT], [MARKER_TAGS[ROOT]]), (
        f"the first read answers {first} after the checks {checks}, not the root's {MARKER_TAGS[ROOT]} after one check"
    )
    write_marker(directory=world.root if case.moved == ROOT else world.target, tag=MOVED_TAGS[case.moved])
    second = cached_tag()
    expected_tag = MOVED_TAGS[ROOT] if case.rechecked else MARKER_TAGS[ROOT]
    expected_checks = [MARKER_TAGS[ROOT], MOVED_TAGS[ROOT]] if case.rechecked else [MARKER_TAGS[ROOT]]
    assert (second, checks) == (expected_tag, expected_checks), (
        f"{case.name}: the second read answers {second} after the checks {checks}, not {expected_tag} after "
        f"{expected_checks}"
    )


class HandoffCase(NamedTuple):
    name: str
    root_merge: str
    target_merge: str
    checked: bool  # True: check-handoff runs, by the root's wrapper and interpreter in the target; False: none runs


HANDOFF_CASES = (
    HandoffCase(name="the-root-names-the-steward", root_merge=MERGE_STEWARD, target_merge=MERGE_DIRECT, checked=True),
    HandoffCase(
        name="only-the-target-names-the-steward", root_merge=MERGE_DIRECT, target_merge=MERGE_STEWARD, checked=False
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=HANDOFF_CASES, ids=[case.name for case in HANDOFF_CASES])
def test_the_loop_gate_checks_a_hand_off_by_the_root_s_settings_wrapper_and_interpreter(
    case: HandoffCase, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.3, AC-1.5 (design D5, verifier F2): a single-issue run of a configured target that records `Phase: DONE`
    is released through `check-handoff` exactly when the ROOT's delivery settings name the steward, and the loop gate
    then starts the root's wrapper with the root's venv interpreter, in the target. The target holds settings of the
    other kind, a wrapper and a venv of its own; none of them decides or runs."""
    assert_configured(world=world)
    write_delivery(directory=world.root, label=ROOT, merge=case.root_merge)
    write_delivery(directory=world.target, label=TARGET, merge=case.target_merge)
    seed_single_issue_run(world=world, phase=PHASE_DONE)
    recorder = record_processes(monkeypatch=monkeypatch)
    decision = gate_issue_loop.run(ctx=stop_context(project=world.target))
    root_check = StartedProcess(
        interpreter=(world.root / VENV_PYTHON).resolve(),
        script=(world.root / WRAPPER_FILE).resolve(),
        arguments=(CHECK_HANDOFF, ISSUE_NUMBER),
        cwd=world.target.resolve(),
    )
    expected = [root_check] if case.checked else []
    assert recorder.started == expected, (
        f"{case.name}: the loop gate started {recorder.started}, not {expected}; it said {decision.stderr!r}"
    )
    assert decision.exit_code == EXIT_ALLOW, (
        f"{case.name}: the loop gate exits {decision.exit_code}: {decision.stderr!r}"
    )


def test_the_loop_gate_s_freshness_check_reads_the_root_s_release_marker(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.4 (design D5, verifier F2): the loop gate of a configured target's working run compares the ROOT's release
    marker with the trunk: its freshness refusal names the root's release as the one this checkout runs, while the
    target holds a marker of another release."""
    assert_configured(world=world)
    seed_single_issue_run(world=world, phase=PHASE_IMPLEMENT)
    checks = stand_in_framework_stale(monkeypatch=monkeypatch)

    def follow_stand_in(**kwargs: Any) -> lib.FollowVerdict:
        return lib.FollowVerdict(verdict=lib.FOLLOW, paths=(), more=0, runs=())

    monkeypatch.setattr(target=lib, name=FOLLOW_VERDICT_NAME, value=follow_stand_in)
    decision = gate_issue_loop.run(ctx=stop_context(project=world.target))
    expected = UPDATE_LOCAL.format(tag=MARKER_TAGS[ROOT])
    assert decision.exit_code == EXIT_BLOCK and expected in decision.stderr, (
        f"the freshness refusal does not hold {expected!r} after the checks read {checks}: exit {decision.exit_code}, "
        f"standard error {decision.stderr!r}"
    )


def refuse_reading(*, monkeypatch: pytest.MonkeyPatch, path: Path) -> List[Path]:
    """Make `Path.read_bytes` raise PermissionError, an OSError, for `path` alone; -> each refused read, in order."""
    refused: List[Path] = []
    real_read_bytes = Path.read_bytes

    def read_bytes(self: Path) -> bytes:
        if same_path(found=self, expected=path):
            refused.append(self)
            raise PermissionError(f"{UNREADABLE_RECORD}: {self}")
        return real_read_bytes(self=self)

    monkeypatch.setattr(target=Path, name="read_bytes", value=read_bytes)
    return refused


def test_an_unreadable_record_reads_as_no_record(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.3 (design D4, verifier F4): `hooklib.framework_root` of a target whose root record raises an OSError when
    it is read answers the target, as for a directory that is not configured, and raises nothing."""
    assert_configured(world=world)
    record = world.target / GIT_DIR / ROOT_RECORD_FILE
    refused = refuse_reading(monkeypatch=monkeypatch, path=record)
    found: object
    try:
        found = lib.framework_root(project_dir=world.target)
    except (OSError, ValueError) as error:
        found = error
    assert refused, f"framework_root never read {record}, so no read was refused"
    assert same_path(found=found, expected=world.target), (
        f"framework_root of a target whose record cannot be read gives {found!r}, not {world.target}"
    )


# =====================================================================================================================
# AC-1.2, AC-1.3 — the follow verdict's live runs and the wrapper the gates' messages name (verifier F8, F9)
# =====================================================================================================================

SESSION_START = "SessionStart"
PAYLOAD_SOURCE = "source"
STARTUP = "startup"
#: The wrapper's "not yet" exit for check-handoff and check-landed.
CHECK_REFUSED = 4
#: The git call whose exit decides DIVERGED, what `git merge-base --is-ancestor` exits with, and every other call's.
MERGE_BASE = "merge-base"
IS_ANCESTOR = 0
NOT_ANCESTOR = 1
GIT_SUCCESS = 0
GIT_BYTES_NAME = "_git_bytes"
GIT_TEXT_NAME = "_git"
PHASE_QUEUED = "QUEUED"
PR_NUMBER = "77"
#: Appended to the session's single-issue run: its PR, or the fields that make it a loop run with one queued PR.
PR_FIELD = "PR: #{pr}\n"
LOOP_FIELDS = "MODE: ISSUE_LOOP\nQUEUED_PRS: #{pr}\n"
#: What session start prints for HOLD, and for FOLLOW under a contract change.
HOLD_TEXT = "and runs `{runs}` of this clone are live and not parked."
FOLLOW_TEXT = "and no other registered run of this clone is live and not parked. Run:"
#: The two wrapper commands the messages print, and the pattern that reads the wrapper a command names.
WAIT_LANDED = "wait-landed"
ISSUE_SEARCH = "issue search"
NAMED_WRAPPER = "python (.+?) {verb} "
#: How a message names the target's own wrapper: relative to the target, today's text.
TARGET_WRAPPER_TEXT = WRAPPER_FILE.as_posix()
#: A phrase of each message, which shows the gate printed that message.
FRESHNESS_HEAD = "carries FRAMEWORK REVISION"
HANDOFF_HEAD = "may not be handed off yet"
LANDED_HEAD = "this loop's queued PRs have not all landed"
BRAKE_HEAD = "(the ISSUE-LOOP brake)"
STALE_HEAD = "FRAMEWORK STALE:"


def stand_in_verdict_git(*, monkeypatch: pytest.MonkeyPatch, ancestor: int) -> List[Path]:
    """Replace `hooklib._git_bytes`, through which `framework_follow_verdict` runs each of its git calls, with a
    stand-in that starts no process: `merge-base --is-ancestor` exits `ancestor`, and the diff and the status of the
    touched paths exit 0 with no output, so no touched path is changed. -> the directory of each call, in order."""
    directories: List[Path] = []

    def stand_in(
        args: List[str], cwd: Path, stdin: Optional[bytes] = None, timeout: float = lib.GIT_TIMEOUT_SECONDS
    ) -> Tuple[int, bytes]:
        directories.append(Path(cwd))
        return (ancestor if args[0] == MERGE_BASE else GIT_SUCCESS), b""

    monkeypatch.setattr(target=lib, name=GIT_BYTES_NAME, value=stand_in)
    return directories


def keep_the_live_run_only_in(*, world: World, label: str) -> None:
    """Remove the run registry under the Claude Code agent state of the target or of the root, whichever `label` does
    not name, so LIVE_SID's live run stays registered only in the one `label` names."""
    for directory, own_label in ((world.target, TARGET), (world.root, ROOT)):
        if own_label != label:
            (directory / STATE_BASES[lib.CLAUDE.name] / ORCHESTRATOR_DIR / REGISTRY_FILE).unlink()


def a_contract_change() -> lib.FrameworkStale:
    """A trunk on TRUNK_TAG whose contract differs from the root's: a contract change."""
    return lib.FrameworkStale(
        ref=TRUNK_REF,
        trunk_contract=TRUNK_CONTRACT,
        local_contract=contract_of(label=ROOT, host=lib.CLAUDE),
        trunk_tag=TRUNK_TAG,
        local_tag=MARKER_TAGS[ROOT],
        contract_change=True,
    )


def session_start(*, world: World, monkeypatch: pytest.MonkeyPatch) -> str:
    """What the reinject gate prints at a session start in the target. Its own git call, the working tree's status,
    is answered clean by a stand-in for `hooklib._git`, so no process starts."""

    def clean_tree(
        args: List[str], cwd: Path, stdin: Optional[str] = None, timeout: float = lib.GIT_TIMEOUT_SECONDS
    ) -> Optional[str]:
        return ""

    monkeypatch.setattr(target=lib, name=GIT_TEXT_NAME, value=clean_tree)
    payload = {
        PAYLOAD_SESSION_ID: SID,
        PAYLOAD_CWD: world.target.as_posix(),
        PAYLOAD_EVENT: SESSION_START,
        PAYLOAD_SOURCE: STARTUP,
    }
    ctx = lib.Context(
        payload=lib.Payload.parse(text=json.dumps(obj=payload)),
        host=lib.CLAUDE,
        environ={},
        hooks_dir=HOOKS_DIR,
        cwd=world.target,
    )
    decision = gate_reinject.run(ctx=ctx)
    assert decision.exit_code == EXIT_ALLOW, f"the reinject gate exits {decision.exit_code}: {decision.stderr!r}"
    return decision.stdout


class LiveRunCase(NamedTuple):
    name: str
    holder: str  # the label of the one directory, target or root, whose Claude Code agent state keeps LIVE_SID's run
    verdict: lib.FollowVerdict
    printed: str  # what session start prints for that verdict


LIVE_RUN_CASES = (
    LiveRunCase(
        name="a-live-run-under-the-root-holds",
        holder=ROOT,
        verdict=lib.FollowVerdict(verdict=lib.HOLD, paths=(), more=0, runs=(run_id_of(label=ROOT),)),
        printed=HOLD_TEXT.format(runs=run_id_of(label=ROOT)),
    ),
    LiveRunCase(
        name="a-live-run-only-in-the-target-holds-nothing",
        holder=TARGET,
        verdict=lib.FollowVerdict(verdict=lib.FOLLOW, paths=(), more=0, runs=()),
        printed=FOLLOW_TEXT,
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=LIVE_RUN_CASES, ids=[case.name for case in LIVE_RUN_CASES])
def test_the_follow_verdict_looks_for_the_live_runs_under_the_root(
    case: LiveRunCase, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.2, AC-1.5 (design D5, verifier F8): called as the gates call it, with the session's `framework_root`, the
    follow verdict of a configured target behind a contract change is HOLD, naming the run, when a live, unparked run
    is registered under the root's agent state, and FOLLOW when one is registered only under the target's; its git
    calls run in the target."""
    assert_configured(world=world)
    keep_the_live_run_only_in(world=world, label=case.holder)
    git_directories = stand_in_verdict_git(monkeypatch=monkeypatch, ancestor=IS_ANCESTOR)
    ctx = stop_context(project=world.target)
    verdict = lib.framework_follow_verdict(
        project_dir=ctx.project_dir,
        stale=a_contract_change(),
        session=ctx.session_id,
        framework_root=framework_root_of(ctx=ctx),
    )
    assert verdict == case.verdict, f"{case.name}: the follow verdict is {verdict}, not {case.verdict}"
    assert git_directories and all(
        same_path(found=directory, expected=world.target) for directory in git_directories
    ), f"the follow verdict ran git in {git_directories}, not only in the target {world.target}"


@pytest.mark.parametrize(argnames="case", argvalues=LIVE_RUN_CASES, ids=[case.name for case in LIVE_RUN_CASES])
def test_session_start_holds_for_the_live_runs_under_the_root(
    case: LiveRunCase, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.2 (design D5, verifier F8): at a session start in a configured target behind a contract change, the
    reinject gate's follow lines say HOLD, naming the run, when a live, unparked run is registered under the root's
    agent state, and offer the move when one is registered only under the target's."""
    assert_configured(world=world)
    keep_the_live_run_only_in(world=world, label=case.holder)
    stand_in_framework_stale(monkeypatch=monkeypatch, contract_change=True)
    stand_in_verdict_git(monkeypatch=monkeypatch, ancestor=IS_ANCESTOR)
    printed = session_start(world=world, monkeypatch=monkeypatch)
    assert case.printed in printed, f"{case.name}: session start does not print {case.printed!r}: {printed!r}"


class SiteDriver(Protocol):
    def __call__(self, *, world: World, monkeypatch: pytest.MonkeyPatch) -> str: ...


def append_state(*, run_dir: Path, text: str) -> None:
    """`text` appended to the run's resume_state.md: the hooks read the last occurrence of each field."""
    state = run_dir / RESUME_FILE
    write(path=state, text=state.read_text(encoding=ENCODING) + text)


def loop_gate_refusal(*, world: World) -> str:
    """The loop gate's refusal at a Stop of the session in the target."""
    decision = gate_issue_loop.run(ctx=stop_context(project=world.target))
    assert decision.exit_code == EXIT_BLOCK, (
        f"the loop gate exits {decision.exit_code}, not a refusal: {decision.stderr!r}"
    )
    return decision.stderr


def freshness_refusal(*, world: World, monkeypatch: pytest.MonkeyPatch) -> str:
    """The loop gate's freshness refusal: the session's working run is in a checkout that holds commits the trunk on
    a newer release does not (DIVERGED), so the refusal adds the search for the update issue."""
    seed_single_issue_run(world=world, phase=PHASE_IMPLEMENT)
    stand_in_framework_stale(monkeypatch=monkeypatch)
    stand_in_verdict_git(monkeypatch=monkeypatch, ancestor=NOT_ANCESTOR)
    return loop_gate_refusal(world=world)


def handoff_refusal(*, world: World, monkeypatch: pytest.MonkeyPatch) -> str:
    """The loop gate's hand-off refusal: the root's settings name the steward, the session's single-issue run records
    DONE with its PR, and check-handoff answers 'not yet'."""
    write_delivery(directory=world.root, label=ROOT, merge=MERGE_STEWARD)
    run_dir = seed_single_issue_run(world=world, phase=PHASE_DONE)
    append_state(run_dir=run_dir, text=PR_FIELD.format(pr=PR_NUMBER))
    record_processes(monkeypatch=monkeypatch, returncode=CHECK_REFUSED)
    return loop_gate_refusal(world=world)


def landed_refusal(*, world: World, monkeypatch: pytest.MonkeyPatch) -> str:
    """The loop gate's landing refusal: the session's loop run records DONE with one queued PR, and check-landed
    answers 'not yet'."""
    run_dir = seed_single_issue_run(world=world, phase=PHASE_DONE)
    append_state(run_dir=run_dir, text=LOOP_FIELDS.format(pr=PR_NUMBER))
    record_processes(monkeypatch=monkeypatch, returncode=CHECK_REFUSED)
    return loop_gate_refusal(world=world)


def brake_refusal(*, world: World, monkeypatch: pytest.MonkeyPatch) -> str:
    """The loop gate's brake: the session's single-issue run waits at Phase QUEUED for its PR to land and has
    acknowledged the trunk's newer release. The follow verdict's git is stood in, so no process starts even if the
    acknowledgement were not read."""
    run_dir = seed_single_issue_run(world=world, phase=PHASE_QUEUED)
    append_state(run_dir=run_dir, text=PR_FIELD.format(pr=PR_NUMBER))
    stand_in_framework_stale(monkeypatch=monkeypatch)
    stand_in_verdict_git(monkeypatch=monkeypatch, ancestor=IS_ANCESTOR)
    write(path=lib.framework_ack_file(run_dir=run_dir, version=TRUNK_TAG), text=ACK_TEXT)
    return loop_gate_refusal(world=world)


def session_start_follow_lines(*, world: World, monkeypatch: pytest.MonkeyPatch) -> str:
    """The reinject gate's follow lines: the target holds commits the trunk on a newer release does not (DIVERGED), so
    they add the search for the update issue."""
    stand_in_framework_stale(monkeypatch=monkeypatch)
    stand_in_verdict_git(monkeypatch=monkeypatch, ancestor=NOT_ANCESTOR)
    return session_start(world=world, monkeypatch=monkeypatch)


class WrapperSite(NamedTuple):
    name: str
    drive: SiteDriver  # -> what the gate printed
    head: str  # a phrase of the message, which shows the gate printed it
    verb: str  # the wrapper command in which the message names the wrapper


WRAPPER_SITES = (
    WrapperSite(name="loop-gate-freshness", drive=freshness_refusal, head=FRESHNESS_HEAD, verb=ISSUE_SEARCH),
    WrapperSite(name="loop-gate-hand-off", drive=handoff_refusal, head=HANDOFF_HEAD, verb=WAIT_LANDED),
    WrapperSite(name="loop-gate-landed", drive=landed_refusal, head=LANDED_HEAD, verb=WAIT_LANDED),
    WrapperSite(name="loop-gate-brake", drive=brake_refusal, head=BRAKE_HEAD, verb=WAIT_LANDED),
    WrapperSite(name="reinject-follow-lines", drive=session_start_follow_lines, head=STALE_HEAD, verb=ISSUE_SEARCH),
)


class TargetWrapper(NamedTuple):
    name: str
    has_its_own: bool  # True: the target keeps the wrapper `furnish` gave it; False: it has none


TARGET_WRAPPERS = (
    TargetWrapper(name="the-target-has-no-wrapper", has_its_own=False),
    TargetWrapper(name="the-target-has-its-own-wrapper", has_its_own=True),
)


@pytest.mark.parametrize(
    argnames="target", argvalues=TARGET_WRAPPERS, ids=[wrapper.name for wrapper in TARGET_WRAPPERS]
)
@pytest.mark.parametrize(argnames="site", argvalues=WRAPPER_SITES, ids=[site.name for site in WRAPPER_SITES])
def test_every_gate_message_names_the_root_s_wrapper(
    site: WrapperSite, target: TargetWrapper, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.3 (design D5, verifier F9): the loop gate's freshness, hand-off, landed and brake refusals and the reinject
    gate's follow lines in a configured target name, in the wrapper command each prints, the root's wrapper
    `<root>/scripts/github_wrapper.py` by its absolute `/` path, the root lying beside the target; neither the target's
    own `scripts/github_wrapper.py` nor the placeholder `scripts/<wrapper>.py`, whether the target has a wrapper or
    not."""
    assert_configured(world=world)
    if not target.has_its_own:
        (world.target / WRAPPER_FILE).unlink()
    printed = site.drive(world=world, monkeypatch=monkeypatch)
    assert site.head in printed, f"{site.name}: the gate did not print its message: {printed!r}"
    named = re.findall(pattern=NAMED_WRAPPER.format(verb=re.escape(site.verb)), string=printed)
    expected = (world.root / WRAPPER_FILE).as_posix()
    assert named == [expected], (
        f"{site.name}, {target.name}: `python <wrapper> {site.verb}` names {named}, not the root's wrapper {expected} "
        f"(the target's would read {TARGET_WRAPPER_TEXT!r}, none {lib.WRAPPER_PLACEHOLDER!r}): {printed!r}"
    )


# =====================================================================================================================
# AC-1.2, AC-1.5 — the loop gate's freshness check, follow verdict and move stay in the target (verifier F10, F11)
# =====================================================================================================================

#: The loop gate's name in the hook decision log, the name of its block counter, and what it logs for HOLD.
LOOP_GATE = "issue-loop-gate"
LOOP_COUNTER = "loop"
HOLD_DECISION = "FRAMEWORK_HOLD"
HOLD_DETAIL = "run={run} trunk={trunk} held_by={runs}"
#: What the loop gate prints when it stands down at its block cap.
AT_CAP_HEAD = "this gate no longer objects"
#: The fast-forward a FOLLOW refusal prints; the group is the directory it moves.
MOVED_DIRECTORY = 'git -C "([^"]+)" merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/origin/main'


def record_the_stale_check(*, monkeypatch: pytest.MonkeyPatch, contract_change: bool = False) -> List[Path]:
    """`stand_in_framework_stale`, each call's `project_dir` recorded before the stand-in answers: the directory whose
    fetched trunk the freshness check is asked to judge, and in which the real check runs every git call. -> those
    directories, in order."""
    stand_in_framework_stale(monkeypatch=monkeypatch, contract_change=contract_change)
    answer = lib.framework_stale
    asked: List[Path] = []

    def recording(
        project_dir: Path, local_version: str, host: lib.Host = lib.CLAUDE, *, marker_dir: Optional[Path] = None
    ) -> Optional[lib.FrameworkStale]:
        asked.append(Path(project_dir))
        return answer(project_dir=project_dir, local_version=local_version, host=host, marker_dir=marker_dir)

    monkeypatch.setattr(target=lib, name=FRAMEWORK_STALE_NAME, value=recording)
    return asked


class RootedStop(NamedTuple):
    """The loop gate's answer at a Stop of the session's working run in a configured target, and the directories its
    freshness path went to."""

    decision: lib.Decision
    asked: List[Path]  # the directory each freshness check was asked about
    git_directories: List[Path]  # the directory of each git call of the follow verdict
    run_dir: Path  # the session's own run, under the root


def rooted_stop(
    *,
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    contract_change: bool = False,
    holder: Optional[str] = None,
    capped: bool = False,
) -> RootedStop:
    """The loop gate at a Stop of the session's single-issue run of ISSUE_NUMBER at work in the target. The recorded
    stand-in freshness check answers a trunk on TRUNK_TAG, a contract change with `contract_change`; the real follow
    verdict runs on stand-in git that finds HEAD an ancestor of the trunk and no touched path changed. With `holder`,
    LIVE_SID's live run stays registered only under the directory that label names, before the session's own run is
    seeded under the root; with `capped`, the session's loop counter under the root has reached its cap."""
    if holder is not None:
        keep_the_live_run_only_in(world=world, label=holder)
    run_dir = seed_single_issue_run(world=world, phase=PHASE_IMPLEMENT)
    asked = record_the_stale_check(monkeypatch=monkeypatch, contract_change=contract_change)
    git_directories = stand_in_verdict_git(monkeypatch=monkeypatch, ancestor=IS_ANCESTOR)
    if capped:
        counter = lib.counter_path(base=world.root / STATE_BASES[lib.CLAUDE.name], name=LOOP_COUNTER, session=SID)
        assert lib.counter_mark_capped(counter=counter), f"the loop counter's cap cannot be marked at {counter}"
    decision = gate_issue_loop.run(ctx=stop_context(project=world.target))
    return RootedStop(decision=decision, asked=asked, git_directories=git_directories, run_dir=run_dir)


def the_freshness_refusal(*, stop: RootedStop) -> str:
    """What the loop gate printed, after an assertion that it is the freshness refusal."""
    assert stop.decision.exit_code == EXIT_BLOCK and FRESHNESS_HEAD in stop.decision.stderr, (
        f"the loop gate gave no freshness refusal: exit {stop.decision.exit_code}, standard error "
        f"{stop.decision.stderr!r}"
    )
    return stop.decision.stderr


def test_the_loop_gate_asks_the_freshness_check_about_the_target(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.5 (design D5, verifier F10): at a Stop of a configured target's working run, the loop gate asks its
    freshness check about the target, once: the release is judged by the target's fetched trunk, and the check runs
    its git in the directory it is asked about. The root's own trunk is #185's."""
    assert_configured(world=world)
    stop = rooted_stop(world=world, monkeypatch=monkeypatch)
    the_freshness_refusal(stop=stop)
    asked = [directory.resolve() for directory in stop.asked]
    assert asked == [world.target.resolve()], (
        f"the loop gate asked its freshness check about {stop.asked}, not once about the target {world.target} "
        f"(the root is {world.root})"
    )


def test_the_loop_gate_s_follow_verdict_runs_git_in_the_target(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.5 (design D5, verifier F10): every git call of the loop gate's follow verdict at a Stop of a configured
    target's working run — `merge-base --is-ancestor`, the diff and the status of the touched paths — runs in the
    target, whose HEAD and working tree the fast-forward moves, and none in the root."""
    assert_configured(world=world)
    stop = rooted_stop(world=world, monkeypatch=monkeypatch)
    the_freshness_refusal(stop=stop)
    assert stop.git_directories and all(
        same_path(found=directory, expected=world.target) for directory in stop.git_directories
    ), (
        f"the loop gate's follow verdict ran git in {stop.git_directories}, not only in the target {world.target} "
        f"(the root is {world.root})"
    )


def test_the_loop_gate_s_follow_refusal_moves_the_target(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.5 (design D5, verifier F10): the loop gate's FOLLOW refusal at a Stop of a configured target's working run
    prints the fast-forward once, as `git -C "<target>" merge --ff-only ...`: it moves the target, never the root."""
    assert_configured(world=world)
    stop = rooted_stop(world=world, monkeypatch=monkeypatch)
    refusal = the_freshness_refusal(stop=stop)
    moved = re.findall(pattern=MOVED_DIRECTORY, string=refusal)
    assert [Path(directory).resolve() for directory in moved] == [world.target.resolve()], (
        f"the FOLLOW refusal moves {moved}, not once the target {world.target} (the root is {world.root}): {refusal!r}"
    )


class LoopHoldCase(NamedTuple):
    name: str
    holder: str  # the label of the one directory, target or root, whose Claude Code agent state keeps LIVE_SID's run
    capped: bool  # True: the session's loop counter has reached its cap
    exit_code: int  # what the loop gate exits with
    head: str  # a phrase of what the loop gate prints
    held: bool  # True: HOLD is logged naming the root's run, and no freshness refusal is printed


LOOP_HOLD_CASES = (
    LoopHoldCase(
        name="a-live-run-under-the-root-holds-and-the-brake-refuses-the-working-run",
        holder=ROOT,
        capped=False,
        exit_code=EXIT_BLOCK,
        head=BRAKE_HEAD,
        held=True,
    ),
    LoopHoldCase(
        name="a-live-run-under-the-root-holds-and-the-capped-run-may-stop",
        holder=ROOT,
        capped=True,
        exit_code=EXIT_ALLOW,
        head=AT_CAP_HEAD,
        held=True,
    ),
    LoopHoldCase(
        name="a-live-run-only-in-the-target-holds-nothing",
        holder=TARGET,
        capped=False,
        exit_code=EXIT_BLOCK,
        head=FOLLOW_TEXT,
        held=False,
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=LOOP_HOLD_CASES, ids=[case.name for case in LOOP_HOLD_CASES])
def test_the_loop_gate_holds_for_a_live_run_under_the_root(
    case: LoopHoldCase, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.2 (design D5, verifier F11): at a Stop of a configured target's working run behind a contract change, the
    loop gate's follow verdict looks for the live runs under the root. With a live, unparked run registered under the
    root's agent state, the gate logs HOLD naming that run, prints no freshness refusal and writes no acknowledgement,
    and falls through to the brake: a working run is refused by the brake, and a run at its block cap may stop. With
    that run registered only under the target's, the gate refuses the stop with the FOLLOW move."""
    assert_configured(world=world)
    stop = rooted_stop(
        world=world, monkeypatch=monkeypatch, contract_change=True, holder=case.holder, capped=case.capped
    )
    printed = stop.decision.stderr
    assert stop.decision.exit_code == case.exit_code and case.head in printed, (
        f"{case.name}: the loop gate exits {stop.decision.exit_code} without {case.head!r}, not {case.exit_code} with "
        f"it: {printed!r}"
    )
    assert (FRESHNESS_HEAD in printed) != case.held, (
        f"{case.name}: the freshness refusal is {'' if FRESHNESS_HEAD in printed else 'not '}printed: {printed!r}"
    )
    detail = HOLD_DETAIL.format(run=SID[:8], trunk=TRUNK_TAG, runs=run_id_of(label=ROOT))
    expected_holds = [f"{LOOP_GATE}\t{HOLD_DECISION}\t{detail}"] if case.held else []
    logged = logged_lines(directory=world.root)
    holds = [line.split("\t", 1)[1] for line in logged if f"\t{LOOP_GATE}\t{HOLD_DECISION}\t" in line]
    assert holds == expected_holds, (
        f"{case.name}: the loop gate logged the holds {holds}, not {expected_holds}; the root's log holds {logged}"
    )
    ack = lib.framework_ack_file(run_dir=stop.run_dir, version=TRUNK_TAG)
    assert not ack.exists(), (
        f"{case.name}: the loop gate wrote the acknowledgement {ack}: {ack.read_text(encoding=ENCODING)!r}"
    )
