"""The delivery redesign's hook layer (2026-10-26, docs/reports/delivery-redesign-2026-10-26.md):

* merge-steward: where the delivery settings say `delivery.merge` = steward, no agent writes the trunk directly.
  The hooks read them through the settings accessor, `scripts/framework_settings.py`, loaded by path and never
  registered: from config/framework.json, or for one release from config/delivery.json. Each steward-gate row runs
  on both forms, and the hooks fail open whenever the accessor cannot answer;
* HANDED_OFF releases a SINGLE-issue run and never a loop run (the issue-loop brake);
* the run watchdog: the brake names it when the Stop payload shows none armed; the re-inject arms it;
* stop-failure-recorder + supervisor.py: an API-error turn end is recorded and judged for a resume;
* wait_for.py: the sanctioned bounded wait for something local;
* a framework root (issue #182, design D5): where the target clone's root record names a framework root, the gates
  load the accessor and read the settings, the wrapper and its interpreter under that root, and run git and the
  wrapper in the target. The rooted arena is a real checkout and the root its own repository, because the suite's
  temporary directory can lie inside a repository whose branch a stray git call would read;
* a no-commit install (issue #172, design C4): where the clone's git common directory holds the mode record naming
  `no-commit`, the claim gate allows an issue's worktree without running the wrapper, and the loop gate releases a
  single-issue run at a completion value without asking `check-handoff`. A malformed or `committed` record keeps
  today's behaviour (UB-1). That arena is a real checkout too, for the same reason;
* team mode (issue #191, design C5): where that no-commit record also holds a claims place, the claim gate runs the
  wrapper's one `issue claim-check` as a committed install does; a no-commit record with no claims place keeps the
  allow without the wrapper (UB-2);
* companion mode (issue #186, design C5): where the clone of that no-commit record also holds a root record naming
  the companion checkout (`install_mode.py companion bind`, issue #174), the claim gate starts one process, the
  companion's wrapper's `issue claim-check` in the target, whatever claims place the mode record holds (AC-5.1).
"""

from __future__ import annotations

import importlib.util
import inspect
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, NamedTuple, Sequence, Tuple

import pytest

import gate_claim
import gate_issue_loop
import gate_merge_steward
import gate_reinject
import gate_stop_failure
import hooklib as lib
import hooks
import supervisor
import wait_for

HOOKS_DIR = Path(__file__).resolve().parent.parent
SID = "feed1234-1111-2222-3333-444455556666"

# The settings accessor the hooks load by path from `<framework root>/scripts/`: the project directory's own when no
# root record names another (issue #182, design D5). Its source is this repository's product file, else (the suite
# installed as `.claude/hooks/tests/`) the installed copy beside it; `install_accessor` copies it into either directory.
ACCESSOR_NAME = "framework_settings.py"
ACCESSOR_SOURCES = (
    HOOKS_DIR.parent / "payload" / "scripts" / ACCESSOR_NAME,
    HOOKS_DIR.parents[1] / "scripts" / ACCESSOR_NAME,
)
LOADED_ACCESSOR_NAME = "_test_delivery_gates_framework_settings"
PROJECT_FILE = Path("config") / "framework.json"
LEGACY_FILE = Path("config") / "delivery.json"
# The two forms of the delivery settings: nested under `delivery` in the project file, or flat in the old file.
FRAMEWORK_FORM = "framework"
LEGACY_FORM = "legacy"
DELIVERY = "delivery"
KEY_PREFIX = DELIVERY + "."
MERGE = "merge"
VERIFICATION = "verification"
TRUNK = "trunk"
HOST = "host"
STEWARD = "steward"
DIRECT = "direct"
WATCHER = "watcher"
MAIN = "main"
DEVELOP = "develop"
BROKEN_JSON = "{not json"
STEWARD_PROJECT_TEXT = json.dumps({DELIVERY: {MERGE: STEWARD}})
# UB-2: today's delivery defaults, the literal both the hooks' fallback and the schema must equal.
TODAYS_DELIVERY_DEFAULTS = {MERGE: DIRECT, VERIFICATION: "session", TRUNK: MAIN, HOST: ""}
# UB-3: the ways an installed accessor cannot answer, each appended to a copy of the real accessor.
SYNTAX_ERROR_TAIL = "\n\ndef read_settings(*, root:\n"
IMPORT_ERROR_TAIL = '\n\nraise RuntimeError("the settings accessor fails at import")\n'
READ_SETTINGS_RAISES_TAIL = '\n\ndef read_settings(**kwargs):\n    raise RuntimeError("read_settings fails")\n'

# --- a framework root (issue #182, design D1 and D5) ------------------------------------------------------------------
#: The root record in the target clone's git common directory, and its one member: `json.dumps({"root": <path>})`.
ROOT_RECORD_NAME = "framework-root.json"
ROOT_MEMBER = "root"
ROOT_DIRNAME = "root"
#: The framework root's directory inside the target, for the one row that names a wrapper under the project.
INNER_ROOT_DIRNAME = "framework"
#: The root repository's branch: not the trunk, so a bare push judged in the root would not find `main`.
ROOT_BRANCH = "framework"
FRAMEWORK_ROOT_FUNCTION = "framework_root"
FRAMEWORK_ROOT_KEYWORD = "framework_root"
SCRIPTS_DIRNAME = "scripts"
GITHUB = "github"
GITHUB_WRAPPER = "github_wrapper.py"
GITLAB_WRAPPER = "gitlab_wrapper.py"
#: `wrapper_text`'s answers for a wrapper under the project directory: today's text, relative with `/` separators.
TARGET_GITLAB_WRAPPER_TEXT = "scripts/gitlab_wrapper.py"
INNER_GITHUB_WRAPPER_TEXT = "framework/scripts/github_wrapper.py"
#: The venv interpreters `python_interpreter` looks for, and what a decoy holds instead of an interpreter.
VENV_INTERPRETERS = (Path("venv") / "Scripts" / "python.exe", Path("venv") / "bin" / "python")
NOT_AN_INTERPRETER = "this file is not an interpreter\n"
# --- the recording wrapper stub: each call is one JSON line in the calls file, outside the root and the target
CALLS_NAME = "wrapper-calls.jsonl"
CALL_WRAPPER = "wrapper"
CALL_ARGV = "argv"
CALL_CWD = "cwd"
ROOT_LABEL = "root"
TARGET_LABEL = "target"
WRAPPER_STUB = (
    "import json\n"
    "import os\n"
    "import sys\n"
    "from pathlib import Path\n"
    "\n"
    "call = {{{wrapper_field!r}: {label!r}, {argv_field!r}: sys.argv[1:], {cwd_field!r}: os.getcwd()}}\n"
    "with Path({calls!r}).open(mode='a', encoding='utf-8') as handle:\n"
    "    handle.write(json.dumps(call) + '\\n')\n"
    "sys.exit({code})\n"
)
# --- the claim gate's call and the exits
WORKTREE_COMMAND = "git worktree add ../x -b issue-7-x"
CLAIM_CHECK_ARGV = ["issue", "claim-check", "7"]
UNCLAIMED_EXIT = 3  # the wrapper's `issue claim-check` for an open issue nobody has claimed
ALLOWED_EXIT = 0
BLOCKED_EXIT = 2
# --- git: hooks off, a fixed user and no signing, as `UpdateProject.identity` gives them
GIT = "git"
GIT_TIMEOUT_SECONDS = 60
GIT_REQUIRED = "git must be on PATH: the rooted arena is a git checkout"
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
# --- the resume-request directory (issue #104, design D6 and D7)
#: Today's resume-request directory under a project, spelled out rather than built from hooklib's constants (UB-11).
TODAYS_REQUESTS_DIR = Path(".claude") / "agent-state" / "issue-work-orchestrator" / ".resume-requests"
#: The resume request of SID: today's run id, the session id's first eight characters, then `.json` (UB-5).
REQUEST_NAME = f"{SID[:8]}.json"
REQUEST_ISSUE = "issue"
#: The hooklib function the marker replaces (AC-3.5), and the marker directory it answers, outside the arena.
RESUME_REQUESTS_FUNCTION = "resume_requests_dir"
MARKER_REQUESTS_DIRNAME = "marker-resume-requests"
#: A run that claimed an issue and has not released: the stop-failure gate queues a resume request for it.
CLAIMED_ISSUE = "4"
UNRELEASED_CLAIMED_RUN = f"MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: {CLAIMED_ISSUE}\n"
# --- a parked fleet leg (issue #104, design D3, D4 and D6; § Testing Strategy's fleet arena)
#: The fleet arena's run: a claimed leg the keeper started, parked on a CI run, waiting on no person.
FLEET_ISSUE = "104"
PARKED_FLEET_LEG = (
    f"Status: IN_PROGRESS\nAWAITING_USER: none\nCURRENT_ISSUE: {FLEET_ISSUE}\nMODE: SINGLE_ISSUE_FLEET\n"
    "Phase: PARKED\nPARKED_ON: ci 123\n"
)
#: The host roots a fleet row seeds under `tmp_path`: no row reads or writes the real home directory.
FLEET_HOST_ROOT_DIRNAME = "host-root"
RECORDLESS_HOST_ROOT_DIRNAME = "host-root-without-record"
#: The keeper's id in its heartbeat and in the leg's ownership record.
KEEPER_ID = "keeper-under-test"
#: A beat far older than FLEET_HEARTBEAT_STALE_SECONDS, in HEARTBEAT_FORMAT.
STALE_BEAT_AT = "2000-01-01T00:00:00Z"
#: The stop-failure gate's failure record in the run directory.
FAILURE_RECORD_NAME = "stop_failure.json"
#: `supervisor.judge`'s verdict key, and the verdicts these rows expect: `finished` for a released run, `waiting` for a
#: fresh request of an unreleased one with no model reply and no attempt.
JUDGED_VERDICT = "verdict"
FINISHED_VERDICT = "finished"
WAITING_VERDICT = "waiting"
#: The pathlib function the unresolvable-root row replaces, and the message its replacement raises.
HOME_FUNCTION = "home"
HOME_UNRESOLVABLE = "no home directory under test"
#: A session other than SID: the scan control row's record at SID's path names it (`OWNERSHIP_OTHER_SESSION`).
OTHER_SID = "ffff9999-1111-2222-3333-444455556666"
#: The home directory `Path.home` answers in the scan rows, under `tmp_path`; the host root is its HOST_ROOT_DIRNAME.
SCAN_HOME_DIRNAME = "home"
#: The name `supervisor._archive` gives SID's request once `scan` clears it, and the field that says why.
CLEARED_REQUEST_NAME = f"{SID[:8]}.cleared.json"
CLEARED_FIELD = "cleared"
# --- a no-commit install (issue #172, design C4) ----------------------------------------------------------------------
#: The mode record in the clone's git common directory, spelled out rather than taken from hooklib (install_mode.py's
#: RECORD_FILENAME, FIELD_MODE, MODE_NO_COMMIT and MODE_COMMITTED), and the text `install_mode.py set` writes.
INSTALL_MODE_RECORD_NAME = "framework-install-mode.json"
INSTALL_MODE_MEMBER = "mode"
NO_COMMIT_MODE = "no-commit"
COMMITTED_MODE = "committed"
INSTALL_MODE_JSON_INDENT = 2
INSTALL_MODE_GIT_REQUIRED = "git must be on PATH: the install-mode arena is a git checkout"
#: Records the hooks read as no record (design C1): each names `no-commit`, so a reader that matched the text would
#: take it for a no-commit install.
MALFORMED_RECORDS = (
    pytest.param(b'{"mode": "no-commit"', id="not-json"),
    pytest.param(b'\xef\xbb\xbf{"mode": "no-commit"}', id="byte-order-mark"),
    pytest.param(b'{"mode": "no-commit\xff"}', id="not-utf-8"),
    pytest.param(b'["no-commit"]', id="not-an-object"),
    pytest.param(b'{"mode": ["no-commit"]}', id="mode-not-a-string"),
    pytest.param(b'{"mode": "No-Commit"}', id="another-mode"),
)
#: The hook decision log under the arena's agent state (`hooklib.decision_log`): one `<UTC date>.log` per day, one
#: tab-separated line per entry: the stamp, the hook, the decision and the detail.
DECISION_LOG_DIRNAME = ".hook-decisions"
DECISION_LOG_GLOB = "*.log"
DECISION_LOG_SEPARATOR = "\t"
DECISION_LOG_FIELD_COUNT = 4
ALLOW_DECISION = "ALLOW"
#: What the claim gate's allow names in a no-commit install (design C4: `no-commit install: no tracker claim`).
NO_COMMIT_INSTALL_TEXT = "no-commit install"
#: The loop gate's run: single-issue, at a completion value, on the claim gate's issue.
DONE_SINGLE_ISSUE_RUN = "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: DONE\nCURRENT_ISSUE: 7\n"
CHECK_HANDOFF_ARGV = ["check-handoff", "7"]
HANDOFF_NOT_YET_EXIT = 4  # the wrapper's check-handoff: not yet (gate_issue_loop.HANDOFF_REFUSED)
# --- team mode (issue #191, design C1, C2 and C5) ---------------------------------------------------------------------
#: The record's member naming the team's claims place, spelled out rather than taken from hooklib (install_mode.py's
#: FIELD_CLAIMS), and a place `install_mode.py set --claims` accepts: two non-empty `/`-separated parts.
INSTALL_MODE_CLAIMS_MEMBER = "claims"
TEAM_CLAIMS_PLACE = "team-owner/team-claims"
#: The hooklib reader of the claims place (design C2), read after an assertion that it exists.
CLAIMS_READER_FUNCTION = "recorded_claims_place"
#: The wrapper's usage error: no verdict, so the gate allows with its note (`gate_claim._no_verdict`).
WRAPPER_USAGE_EXIT = 2
#: How the claim gate's no-verdict note opens for the issue of WORKTREE_COMMAND.
NO_VERDICT_NOTE = "claim-before-worktree: no verdict for issue #7"
# --- companion mode (issue #186, design C2 and C5) --------------------------------------------------------------------
#: The companion checkout the arena's root record names, beside the arena, and the label its recording wrapper writes.
COMPANION_DIRNAME = "companion"
COMPANION_LABEL = "companion"
#: The hooklib reader of companion mode (design C2), read after an assertion that it exists.
COMPANION_MODE_FUNCTION = "companion_mode"
#: The `subprocess` class every process the gate starts goes through (`subprocess.run` starts its process with it),
#: and the keyword its argument list takes when it is not given first.
POPEN_NAME = "Popen"
POPEN_ARGS_KEYWORD = "args"
#: The mode record's claims place in companion mode: a place recorded, and no `claims` member, the only two shapes
#: `install_mode.py set` writes (`get --claims` prints `none` for the second).
COMPANION_CLAIMS_PLACES = (
    pytest.param(TEAM_CLAIMS_PLACE, id="a-claims-place"),
    pytest.param(None, id="no-claims-place"),
)


@pytest.fixture
def arena(tmp_path: Path) -> Path:
    root = tmp_path / "arena"
    (root / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME).mkdir(parents=True)
    return root


@pytest.fixture(params=[FRAMEWORK_FORM, LEGACY_FORM])
def source(request: pytest.FixtureRequest) -> str:
    """The form a steward-gate row runs on: config/framework.json, or the one-release config/delivery.json."""
    return str(request.param)


def accessor_source() -> Path:
    """The accessor to install: the first of ACCESSOR_SOURCES that exists; an assertion names both otherwise."""
    for candidate in ACCESSOR_SOURCES:
        if candidate.is_file():
            return candidate
    raise AssertionError(f"no settings accessor at {ACCESSOR_SOURCES[0]} or at {ACCESSOR_SOURCES[1]}")


def install_accessor(arena: Path) -> Path:
    """Copy the accessor into the arena's `scripts/`, where a project installs it; the installed path."""
    target = arena / "scripts" / ACCESSOR_NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src=accessor_source(), dst=target)
    return target


def load_accessor(path: Path) -> ModuleType:
    """The accessor loaded by path under a private name, with no `sys.modules` entry, as the hooks load it."""
    spec = importlib.util.spec_from_file_location(name=LOADED_ACCESSOR_NAME, location=path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"{path} cannot be loaded as a module")
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    return module


def settings_file(arena: Path, source: str) -> Path:
    """The file the form `source` keeps the delivery settings in."""
    return arena / (PROJECT_FILE if source == FRAMEWORK_FORM else LEGACY_FILE)


def write_delivery(arena: Path, source: str, delivery: Dict[str, object]) -> Path:
    """Write the delivery object in the form `source` names: nested under `delivery` in config/framework.json, or
    flat in config/delivery.json."""
    path = settings_file(arena=arena, source=source)
    document: object = {DELIVERY: delivery} if source == FRAMEWORK_FORM else delivery
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def steward_project(arena: Path, trunk: str = MAIN, *, source: str) -> Path:
    """A steward project in the form `source` names, with the accessor installed (both forms read through it)."""
    install_accessor(arena=arena)
    write_delivery(arena=arena, source=source, delivery={MERGE: STEWARD, VERIFICATION: WATCHER, TRUNK: trunk})
    return arena


def modules_loaded_from(path: Path) -> List[str]:
    """The `sys.modules` names whose module was loaded from `path`."""
    target = path.resolve()
    found: List[str] = []
    for name, module in list(sys.modules.items()):
        location = getattr(module, "__file__", None)
        if isinstance(location, str) and Path(location).name == target.name and Path(location).resolve() == target:
            found.append(name)
    return found


def bash(arena: Path, command: str) -> lib.Decision:
    payload = {"session_id": SID, "cwd": arena.as_posix(), "tool_name": "Bash", "tool_input": {"command": command}}
    ctx = lib.Context(lib.Payload.parse(json.dumps(payload)), environ={}, hooks_dir=HOOKS_DIR, cwd=arena)
    return gate_merge_steward.run(ctx)


def seed_run(arena: Path, body: str) -> Path:
    run_dir = arena / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME / "runs" / SID[:8]
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / lib.RESUME_FILENAME).write_text(f"SESSION_ID: {SID}\n{body}", encoding="utf-8")
    lib.contract_ack_file(run_dir, lib.contract_version(arena)).write_text("ack\n", encoding="utf-8")
    return run_dir


def stop(arena: Path, *, host_root: Path | None = None, **extra: object) -> lib.Decision:
    """`gate_issue_loop` on a Stop payload; `host_root` is the host root the context is given (#104 design D1)."""
    payload = {"session_id": SID, "cwd": arena.as_posix(), "hook_event_name": "Stop", **extra}
    ctx = lib.Context(
        payload=lib.Payload.parse(text=json.dumps(obj=payload)),
        environ={},
        hooks_dir=HOOKS_DIR,
        cwd=arena,
        host_root=host_root,
    )
    return gate_issue_loop.run(ctx)


# ------------------------------------------------------------------------------------------- merge-steward


@pytest.mark.parametrize(
    "command",
    [
        "python scripts/github_wrapper.py merge-pr 77 --method merge",
        'cd "D:/Code Workspace/x" && venv/Scripts/python.exe scripts/gitlab_wrapper.py mr merge 12',
        "gh pr merge 77 --squash",
        "glab mr merge 12",
        "git push origin main",
        'git -C "D:/Code Workspace/x/.claude/worktrees/issue-7" push origin HEAD:main',
        "git push origin +main",
        "git push origin issue-7:refs/heads/main",
        "git push --all origin",
        "git push origin --delete main",
        "python scripts/merge_steward.py --token-stdin tick",
        "python scripts/merge_steward.py --token-file credentials/x.txt verdict --sha abc --conclusion success",
        "python scripts/merge_steward.py tick --dry-run",
        "curl -X PUT https://api.github.com/repos/o/r/pulls/7/merge",
        # the three bypasses a project measured: a global option, a quoted script path, `--signed` + refspec
        "python scripts/merge_steward.py --config config/delivery.json tick",
        'python "scripts/merge_steward.py" tick',
        "python 'scripts/github_wrapper.py' merge-pr 7",
        'python "D:/Code Workspace/x/scripts/merge_steward.py" verdict --sha abc --conclusion success',
        "python scripts/gitlab_wrapper.py --verbose mr merge 3",
        "git push --signed origin main",
        "git push --signed=if-asked origin main",
    ],
)
def test_the_trunk_is_written_only_by_the_steward(arena: Path, source: str, command: str) -> None:
    decision = bash(arena=steward_project(arena=arena, source=source), command=command)
    assert decision.exit_code == 2, command
    assert "enqueue-pr" in decision.stderr


@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin issue-7-fix-timeout",
        'git -C "D:/w/issue-7" push origin issue-7-fix-timeout:issue-7-fix-timeout',
        "python scripts/github_wrapper.py enqueue-pr 77",
        "python scripts/merge_steward.py status",
        'git commit -m "after review: git push origin main; gh pr merge 7"',
        "git push origin maintenance",
        "python scripts/run_tests.py test/test_merge_steward.py -k verdict",
        "python -m pytest test/test_github_wrapper.py -k merge-pr",
        "python scripts/merge_steward.py status --json",
        'git commit -m "touch scripts/merge_steward.py" -m tick',
        'git commit -m "python scripts/github_wrapper.py merge-pr 7"',
        "python scripts/merge_steward.py deploy-guard --event-file event.json",
        "python scripts/merge_steward.py enqueue 7",
        "python scripts/merge_steward.py check-pr 7",
        "python scripts/merge_steward.py dequeue 7 --reason x",
        "python scripts/merge_steward.py record-landing 7",
        "git push --signed origin issue-7-fix-timeout",
    ],
)
def test_everything_else_passes(arena: Path, source: str, command: str) -> None:
    assert bash(arena=steward_project(arena=arena, source=source), command=command).exit_code == 0, command


def test_a_project_without_the_steward_is_not_judged(arena: Path, source: str) -> None:
    """UB-1: no settings file at all is direct merge; so is a file of the form that names `direct`."""
    install_accessor(arena=arena)
    assert bash(arena=arena, command="python scripts/github_wrapper.py merge-pr 77").exit_code == 0
    assert bash(arena=arena, command="git push origin main").exit_code == 0
    write_delivery(arena=arena, source=source, delivery={MERGE: DIRECT, VERIFICATION: WATCHER, TRUNK: MAIN})
    assert bash(arena=arena, command="python scripts/github_wrapper.py merge-pr 77").exit_code == 0
    assert bash(arena=arena, command="git push origin main").exit_code == 0


def test_the_configured_trunk_name_is_the_one_protected(arena: Path, source: str) -> None:
    steward_project(arena=arena, trunk=DEVELOP, source=source)
    assert bash(arena=arena, command="git push origin develop").exit_code == 2
    assert bash(arena=arena, command="git push origin main").exit_code == 0


def test_a_broken_delivery_config_fails_open(arena: Path, source: str) -> None:
    install_accessor(arena=arena)
    path = settings_file(arena=arena, source=source)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(BROKEN_JSON, encoding="utf-8")
    assert bash(arena=arena, command="git push origin main").exit_code == 0


def test_delivery_settings_reads_through_the_accessor(arena: Path, tmp_path: Path) -> None:
    """AC-7.1: the hooks answer from the accessor's read of config/framework.json, the accessor loaded by path and
    never registered in `sys.modules`; a legacy value comes back stripped, as today."""
    installed = install_accessor(arena=arena)
    write_delivery(arena=arena, source=FRAMEWORK_FORM, delivery={MERGE: STEWARD, TRUNK: DEVELOP})
    settings = lib.delivery_settings(project_dir=arena)
    assert settings == {**TODAYS_DELIVERY_DEFAULTS, MERGE: STEWARD, TRUNK: DEVELOP}, settings
    registered = modules_loaded_from(path=installed)
    assert registered == [], f"the accessor is loaded by path without a sys.modules entry, found {registered}"
    legacy = tmp_path / "legacy"
    install_accessor(arena=legacy)
    write_delivery(arena=legacy, source=LEGACY_FORM, delivery={MERGE: "  steward ", TRUNK: " develop "})
    stripped = lib.delivery_settings(project_dir=legacy)
    assert stripped == {**TODAYS_DELIVERY_DEFAULTS, MERGE: STEWARD, TRUNK: DEVELOP}, stripped
    # A legacy value reaches the reader unchecked (AC-5.2): one that is not a string, or blank, gives the default.
    unchecked = tmp_path / "unchecked"
    install_accessor(arena=unchecked)
    write_delivery(arena=unchecked, source=LEGACY_FORM, delivery={MERGE: 5, TRUNK: "  "})
    defaults = lib.delivery_settings(project_dir=unchecked)
    assert defaults == TODAYS_DELIVERY_DEFAULTS, defaults


@pytest.mark.parametrize(
    ("installed", "tail", "project_text"),
    [
        pytest.param(False, "", STEWARD_PROJECT_TEXT, id="accessor-absent"),
        pytest.param(True, SYNTAX_ERROR_TAIL, STEWARD_PROJECT_TEXT, id="accessor-syntax-error"),
        pytest.param(True, IMPORT_ERROR_TAIL, STEWARD_PROJECT_TEXT, id="accessor-raises-at-import"),
        pytest.param(True, READ_SETTINGS_RAISES_TAIL, STEWARD_PROJECT_TEXT, id="read-settings-raises"),
        pytest.param(True, "", BROKEN_JSON, id="project-file-broken"),
    ],
)
def test_the_hooks_fail_open_without_a_working_accessor(
    arena: Path, installed: bool, tail: str, project_text: str
) -> None:
    """UB-3: an accessor that is absent, does not compile, raises at import or raises in `read_settings`, and a
    broken project file, each give the built-in defaults and an open gate. Every case but the broken file sits beside
    a valid steward config/framework.json, so a reader that bypasses the accessor answers `steward` and fails."""
    if installed:
        target = install_accessor(arena=arena)
        if tail:
            target.write_bytes(target.read_bytes() + tail.encode("utf-8"))
    project_file = arena / PROJECT_FILE
    project_file.parent.mkdir(parents=True, exist_ok=True)
    project_file.write_text(project_text, encoding="utf-8")
    assert lib.delivery_settings(project_dir=arena) == lib.DELIVERY_DEFAULTS
    assert bash(arena=arena, command="git push origin main").exit_code == 0


def test_the_built_in_defaults_equal_the_schema() -> None:
    """UB-2: the hooks' built-in fallback equals the schema's delivery defaults, and both are today's."""
    accessor = load_accessor(path=accessor_source())
    assert hasattr(accessor, "SCHEMA"), "the accessor holds its schema as SCHEMA"
    schema = {key.name: key.default for key in accessor.SCHEMA}
    assert lib.DELIVERY_DEFAULTS == TODAYS_DELIVERY_DEFAULTS
    assert {name: schema.get(KEY_PREFIX + name) for name in TODAYS_DELIVERY_DEFAULTS} == TODAYS_DELIVERY_DEFAULTS


# ------------------------------------------------------------------------------------ a framework root (#182)


class RootedArena(NamedTuple):
    """The arena as a target clone whose root record names a framework root beside it (issue #182, design D1)."""

    target: Path  # the arena: the session's project directory, a main checkout on `main` with one commit
    root: Path  # the framework root: a repository of its own on ROOT_BRANCH, with no commit
    calls: Path  # where every recording wrapper stub appends its call, outside the root and the target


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


@pytest.fixture
def rooted(arena: Path, tmp_path: Path) -> RootedArena:
    """The arena, made a main checkout on `main` with one empty commit, and a framework root beside it that its root
    record names. Neither holds an accessor, a settings file or a wrapper: each row installs what it judges."""
    assert shutil.which(cmd=GIT) is not None, GIT_REQUIRED
    git(repository=arena, args=("init", "-q", "-b", MAIN))
    git(repository=arena, args=("commit", "-q", "--allow-empty", "-m", "target"))
    root = tmp_path / ROOT_DIRNAME
    (root / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME).mkdir(parents=True)
    git(repository=root, args=("init", "-q", "-b", ROOT_BRANCH))
    record = arena / ".git" / ROOT_RECORD_NAME
    record.write_text(json.dumps(obj={ROOT_MEMBER: root.as_posix()}) + "\n", encoding="utf-8")
    return RootedArena(target=arena, root=root, calls=tmp_path / CALLS_NAME)


def assert_configured(rooted: RootedArena) -> None:
    """The layout is in force: `hooklib.framework_root` of the target is the root its record names (design D4)."""
    assert hasattr(lib, FRAMEWORK_ROOT_FUNCTION), "hooklib defines framework_root (issue #182, design D4)"
    found = lib.framework_root(project_dir=rooted.target)
    assert found == rooted.root, f"the target's root record names {rooted.root}; framework_root found {found}"


def install_wrapper(*, directory: Path, name: str, label: str, calls: Path, code: int) -> Path:
    """A recording wrapper stub at `<directory>/scripts/<name>`: it appends `label`, its arguments and its working
    directory to `calls` as one JSON line, then exits `code`. The installed path."""
    path = directory / SCRIPTS_DIRNAME / name
    path.parent.mkdir(parents=True, exist_ok=True)
    stub = WRAPPER_STUB.format(
        wrapper_field=CALL_WRAPPER,
        label=label,
        argv_field=CALL_ARGV,
        cwd_field=CALL_CWD,
        calls=calls.as_posix(),
        code=code,
    )
    path.write_text(stub, encoding="utf-8")
    return path


def install_decoy_interpreters(*, directory: Path) -> None:
    """A file at each venv interpreter path of `directory` that no process can start."""
    for relative in VENV_INTERPRETERS:
        path = directory / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(NOT_AN_INTERPRETER, encoding="utf-8")


def recorded_calls(*, calls: Path) -> List[Tuple[object, object, Path]]:
    """Each recorded call as (label, arguments, resolved working directory), in order; [] when none was recorded."""
    if not calls.is_file():
        return []
    found: List[Tuple[object, object, Path]] = []
    for line in calls.read_text(encoding="utf-8").splitlines():
        if line.strip():
            call = json.loads(s=line)
            found.append((call[CALL_WRAPPER], call[CALL_ARGV], Path(str(call[CALL_CWD])).resolve()))
    return found


def claim(*, arena: Path, command: str) -> lib.Decision:
    """`gate_claim` on a Bash command, the session's project directory `arena`, as `bash` runs the steward gate."""
    payload = {"session_id": SID, "cwd": arena.as_posix(), "tool_name": "Bash", "tool_input": {"command": command}}
    text = json.dumps(obj=payload)
    ctx = lib.Context(payload=lib.Payload.parse(text=text), environ={}, hooks_dir=HOOKS_DIR, cwd=arena)
    return gate_claim.run(ctx=ctx)


def test_the_claim_gate_runs_the_wrapper_under_the_root_in_the_target(rooted: RootedArena) -> None:
    """AC-1.3, AC-1.5: the claim gate takes the wrapper the root's settings name from the root's `scripts/`, runs it
    with the running interpreter (the root has no venv) and the target as its working directory. The target holds a
    recording wrapper of each name and a venv whose interpreters cannot start: neither may be used."""
    assert_configured(rooted=rooted)
    install_accessor(arena=rooted.root)
    write_delivery(arena=rooted.root, source=FRAMEWORK_FORM, delivery={HOST: GITHUB})
    root_wrapper = install_wrapper(
        directory=rooted.root, name=GITHUB_WRAPPER, label=ROOT_LABEL, calls=rooted.calls, code=UNCLAIMED_EXIT
    )
    for name in (GITLAB_WRAPPER, GITHUB_WRAPPER):
        install_wrapper(directory=rooted.target, name=name, label=TARGET_LABEL, calls=rooted.calls, code=UNCLAIMED_EXIT)
    install_decoy_interpreters(directory=rooted.target)
    decision = claim(arena=rooted.target, command=WORKTREE_COMMAND)
    calls = recorded_calls(calls=rooted.calls)
    assert calls == [(ROOT_LABEL, CLAIM_CHECK_ARGV, rooted.target.resolve())], (
        f"one claim-check by the root's wrapper in the target; recorded {calls}, the gate said {decision.stderr!r}"
    )
    assert decision.exit_code == BLOCKED_EXIT, decision.stderr
    assert root_wrapper.as_posix() in decision.stderr.replace("\\", "/"), decision.stderr


def test_the_steward_gate_reads_the_settings_under_the_root(rooted: RootedArena, source: str) -> None:
    """AC-1.3: the steward gate loads the root's accessor with the root as its root. The root names the steward; the
    target's own settings file, of the same form, names direct merge and is not read."""
    assert_configured(rooted=rooted)
    steward_project(arena=rooted.root, source=source)
    write_delivery(arena=rooted.target, source=source, delivery={MERGE: DIRECT, VERIFICATION: WATCHER, TRUNK: MAIN})
    decision = bash(arena=rooted.target, command="git push origin main")
    assert decision.exit_code == BLOCKED_EXIT, f"the root's settings name the steward; the gate said {decision!r}"
    assert "enqueue-pr" in decision.stderr


def test_the_steward_gate_reads_the_branch_in_the_target(rooted: RootedArena) -> None:
    """AC-1.5: a bare `git push` is judged by the current branch of the target, where the gate runs git; the root's
    repository is on another branch."""
    assert_configured(rooted=rooted)
    steward_project(arena=rooted.root, source=FRAMEWORK_FORM)
    decision = bash(arena=rooted.target, command="git push")
    assert decision.exit_code == BLOCKED_EXIT, f"the target is on {MAIN}; the gate said {decision!r}"
    assert f"(the current branch is {MAIN})" in decision.stderr


def test_wrapper_text_names_the_wrapper_under_the_root(rooted: RootedArena) -> None:
    """AC-1.3 (design D5): `wrapper_text(framework_root=...)` names the wrapper under the root, relative to the project
    directory when the root is under it (today's text), else by its absolute `/` path; with no root, today's text."""
    parameters = inspect.signature(obj=lib.wrapper_text).parameters
    assert FRAMEWORK_ROOT_KEYWORD in parameters, f"wrapper_text takes framework_root (design D5): {list(parameters)}"
    install_accessor(arena=rooted.root)
    write_delivery(arena=rooted.root, source=FRAMEWORK_FORM, delivery={HOST: GITHUB})
    root_wrapper = install_wrapper(
        directory=rooted.root, name=GITHUB_WRAPPER, label=ROOT_LABEL, calls=rooted.calls, code=UNCLAIMED_EXIT
    )
    install_wrapper(
        directory=rooted.target, name=GITLAB_WRAPPER, label=TARGET_LABEL, calls=rooted.calls, code=UNCLAIMED_EXIT
    )
    inner = rooted.target / INNER_ROOT_DIRNAME
    install_wrapper(directory=inner, name=GITHUB_WRAPPER, label=ROOT_LABEL, calls=rooted.calls, code=UNCLAIMED_EXIT)
    named = {
        "a root beside the target": lib.wrapper_text(project_dir=rooted.target, framework_root=rooted.root),
        "the target as its own root": lib.wrapper_text(project_dir=rooted.target, framework_root=rooted.target),
        "no root given": lib.wrapper_text(project_dir=rooted.target),
        "a root inside the target": lib.wrapper_text(project_dir=rooted.target, framework_root=inner),
    }
    assert named == {
        "a root beside the target": root_wrapper.as_posix(),
        "the target as its own root": TARGET_GITLAB_WRAPPER_TEXT,
        "no root given": TARGET_GITLAB_WRAPPER_TEXT,
        "a root inside the target": INNER_GITHUB_WRAPPER_TEXT,
    }


def test_without_an_accessor_under_the_root_the_gate_takes_the_defaults(rooted: RootedArena, source: str) -> None:
    """UB-2: the root holds a steward settings file but no accessor, so the gate reads the defaults and allows; the
    accessor the target holds is not the one the hooks load."""
    assert_configured(rooted=rooted)
    write_delivery(arena=rooted.root, source=source, delivery={MERGE: STEWARD, VERIFICATION: WATCHER, TRUNK: MAIN})
    install_accessor(arena=rooted.target)
    decision = bash(arena=rooted.target, command="git push origin main")
    assert decision.exit_code == ALLOWED_EXIT, f"no accessor under the root reads as direct merge; {decision!r}"


def test_without_a_wrapper_under_the_root_the_claim_gate_allows_silently(rooted: RootedArena) -> None:
    """UB-2: the root's settings name a host, but the root holds no wrapper: the claim gate allows and says nothing."""
    assert_configured(rooted=rooted)
    install_accessor(arena=rooted.root)
    write_delivery(arena=rooted.root, source=FRAMEWORK_FORM, delivery={HOST: GITHUB})
    decision = claim(arena=rooted.target, command=WORKTREE_COMMAND)
    assert (decision.exit_code, decision.stderr) == (ALLOWED_EXIT, ""), f"no wrapper reads as allow; {decision!r}"


# ------------------------------------------------------------------------------------------------ hand-off


def test_handed_off_releases_a_single_issue_run(arena: Path) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: HANDED_OFF\nCURRENT_ISSUE: 412\n")
    assert stop(arena).exit_code == 0


@pytest.mark.parametrize("mode", ["unset", "SPEC", "none"])
def test_handed_off_releases_nothing_but_a_single_issue_run(arena: Path, mode: str) -> None:
    """A run whose MODE was lost (a resume that did not carry it) or is not single-issue keeps its brake."""
    seed_run(arena, f"MODE: {mode}\nStatus: IN_PROGRESS\nPhase: HANDED_OFF\nCURRENT_ISSUE: 412\n")
    assert stop(arena).exit_code == 2


@pytest.mark.parametrize("mode", ["AUTO", "ISSUE_LOOP", "issue-loop"])
def test_handed_off_never_releases_a_loop_run(arena: Path, mode: str) -> None:
    seed_run(arena, f"MODE: {mode}\nStatus: IN_PROGRESS\nPhase: HANDED_OFF\nCURRENT_ISSUE: 412\n")
    decision = stop(arena)
    assert decision.exit_code == 2
    assert "SELECT the next workable issue" in decision.stderr


def test_handed_off_must_be_the_whole_value(arena: Path) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: HANDED_OFF (PR queued)\nCURRENT_ISSUE: 4\n")
    assert stop(arena).exit_code == 2


# ------------------------------------------------------------------------------------------------ watchdog


def test_the_brake_names_an_unarmed_watchdog(arena: Path) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n")
    decision = stop(arena, session_crons=[])
    assert decision.exit_code == 2 and lib.WATCHDOG_MARK in decision.stderr and "CronCreate" in decision.stderr


def test_an_armed_or_unknown_watchdog_is_not_mentioned(arena: Path) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n")
    armed = [{"id": "c1", "schedule": lib.WATCHDOG_CRON, "recurring": True, "prompt": lib.WATCHDOG_PROMPT}]
    assert "CronCreate" not in stop(arena, session_crons=armed).stderr
    assert "CronCreate" not in stop(arena).stderr, "an older harness that sends no session_crons is not nagged"


def test_the_reinject_arms_the_watchdog_of_a_registered_run(arena: Path) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n")
    payload = {"session_id": SID, "cwd": arena.as_posix(), "source": "startup", "hook_event_name": "SessionStart"}
    ctx = lib.Context(lib.Payload.parse(json.dumps(payload)), environ={}, hooks_dir=HOOKS_DIR, cwd=arena)
    out = gate_reinject.run(ctx).stdout
    assert lib.WATCHDOG_PROMPT in out and lib.WATCHDOG_CRON in out
    payload["source"] = "compact"
    ctx = lib.Context(lib.Payload.parse(json.dumps(payload)), environ={}, hooks_dir=HOOKS_DIR, cwd=arena)
    assert lib.WATCHDOG_PROMPT not in gate_reinject.run(ctx).stdout, "a compaction keeps the process and its cron"


def test_kiro_is_never_told_to_arm_a_cron(arena: Path) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n")
    payload = {"session_id": SID, "cwd": arena.as_posix(), "hook_event_name": "agentSpawn"}
    ctx = lib.Context(lib.Payload.parse(json.dumps(payload)), host=lib.KIRO, environ={}, hooks_dir=HOOKS_DIR, cwd=arena)
    out = gate_reinject.run(ctx).stdout
    assert "Arm this process's run watchdog" not in out and lib.WATCHDOG_PROMPT not in out


# ------------------------------------------------------------------------------------ stop-failure + supervisor


def failure_context(
    arena: Path, error: str = "authentication_failed", transcript: Path | None = None, *, host_root: Path | None = None
) -> lib.Context:
    """The StopFailure context `fail` runs the gate in; `host_root` is the host root it is given (#104 design D1)."""
    payload = {
        "session_id": SID,
        "cwd": arena.as_posix(),
        "hook_event_name": "StopFailure",
        "error": error,
        "error_details": "401 Unauthorized",
        "last_assistant_message": "API Error: 401 Unauthorized",
    }
    if transcript is not None:
        payload["transcript_path"] = str(transcript)
    return lib.Context(
        payload=lib.Payload.parse(text=json.dumps(obj=payload)),
        environ={},
        hooks_dir=HOOKS_DIR,
        cwd=arena,
        host_root=host_root,
    )


def fail(
    arena: Path, error: str = "authentication_failed", transcript: Path | None = None, *, host_root: Path | None = None
) -> lib.Decision:
    ctx = failure_context(arena=arena, error=error, transcript=transcript, host_root=host_root)
    return gate_stop_failure.run(ctx)


def request_of(arena: Path) -> Path:
    return supervisor.requests_dir(arena) / f"{SID[:8]}.json"


def test_an_api_error_on_unfinished_work_queues_a_resume(arena: Path) -> None:
    run_dir = seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n")
    assert fail(arena).exit_code == 0
    record = json.loads((run_dir / "stop_failure.json").read_text(encoding="utf-8"))
    assert record["failures"][-1]["error"] == "authentication_failed"
    request = json.loads(request_of(arena).read_text(encoding="utf-8"))
    assert request["issue"] == "4" and request["attempts"] == 0


@pytest.mark.parametrize(
    ("body", "error"),
    [
        ("MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: HANDED_OFF\nCURRENT_ISSUE: 4\n", "server_error"),
        ("MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n", "billing_error"),
        ("MODE: unset\nStatus: NOT_STARTED\nPhase: NOT_STARTED\nCURRENT_ISSUE: none\n", "server_error"),
        (
            "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n"
            "AWAITING_USER: waiting on the production credential for the smoke test\n",
            "server_error",
        ),
    ],
)
def test_no_resume_is_queued_for_released_unclaimed_or_incurable(arena: Path, body: str, error: str) -> None:
    run_dir = seed_run(arena, body)
    assert fail(arena, error).exit_code == 0
    assert (run_dir / "stop_failure.json").is_file(), "the failure is recorded either way"
    assert not request_of(arena).exists()


def test_the_dispatcher_never_blocks_a_stop_failure(arena: Path) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n")
    payload = json.dumps({"session_id": SID, "cwd": arena.as_posix(), "hook_event_name": "StopFailure"})
    decision = hooks.dispatch("stop-failure", payload, environ={}, cwd=arena, hooks_dir=HOOKS_DIR)
    assert decision.exit_code == 0


def test_the_registration_carries_the_stop_failure_event() -> None:
    block = json.loads(hooks.registration_block())
    entry = block["hooks"]["StopFailure"][0]["hooks"][0]
    assert entry["args"][-1] == "stop-failure"


def _rewrite(path: Path, **fields: object) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(fields)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_the_supervisor_judges_due_waiting_and_exhausted(arena: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n")
    fail(arena)
    now = supervisor._now()
    request = json.loads(request_of(arena).read_text(encoding="utf-8"))
    assert supervisor.judge(request, now)["verdict"] == "waiting", "the run's own watchdog gets the first minutes"
    request["failed_at"] = "2026-01-01T00:00:00Z"
    assert supervisor.judge(request, now)["verdict"] == "due"
    request["attempts"] = supervisor.MAX_ATTEMPTS
    assert supervisor.judge(request, now)["verdict"] == "exhausted"


def test_the_supervisor_clears_a_run_that_finished_or_recovered(arena: Path, tmp_path: Path) -> None:
    run_dir = seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n")
    transcript = tmp_path / "t.jsonl"
    transcript.write_text("", encoding="utf-8")
    fail(arena, transcript=transcript)
    request = json.loads(request_of(arena).read_text(encoding="utf-8"))
    reply = {"type": "assistant", "timestamp": "2099-01-01T00:00:00Z", "message": {"model": "claude", "content": []}}
    transcript.write_text(json.dumps(reply) + "\n", encoding="utf-8")
    assert supervisor.judge(request, supervisor._now())["verdict"] == "recovered"
    with (run_dir / lib.RESUME_FILENAME).open("a", encoding="utf-8") as handle:
        handle.write("Phase: DONE\n")
    assert supervisor.judge(request, supervisor._now())["verdict"] == "finished"


def test_note_counts_attempts_and_the_message_carries_the_mark(
    arena: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 4\n")
    fail(arena)
    monkeypatch.setenv(lib.CLAUDE.project_dir_env, str(arena))
    assert supervisor.main(["note", SID[:8], "resumed"]) == 0
    assert json.loads(request_of(arena).read_text(encoding="utf-8"))["attempts"] == 1
    assert supervisor.main(["message", SID[:8]]) == 0
    text = capsys.readouterr().out
    assert lib.WATCHDOG_MARK in text and "continue-work.md" in text and "approves nothing" in text
    assert supervisor.main(["note", SID[:8], "cleared"]) == 0
    assert not request_of(arena).exists()


# ------------------------------------------------------------- the resume-request directory (#104 D6, D7)


def answering_directory(*, directory: Path) -> Callable[[Path], Path]:
    """A stand-in for `hooklib.resume_requests_dir` that answers `directory` whatever base it is given."""

    def resume_requests_dir(base: Path) -> Path:
        return directory

    return resume_requests_dir


def test_the_supervisor_reads_requests_from_todays_directory(arena: Path) -> None:
    """UB-11: the supervisor's resume-request directory is still
    `<project>/.claude/agent-state/issue-work-orchestrator/.resume-requests`."""
    assert supervisor.requests_dir(project=arena) == arena / TODAYS_REQUESTS_DIR


def test_the_stop_failure_gate_writes_requests_in_todays_directory(arena: Path) -> None:
    """UB-11: with no root record, `Context.state_base` is the arena's `.claude/agent-state`, and the gate writes an
    unreleased claimed run's request there as `issue-work-orchestrator/.resume-requests/<run id>.json`."""
    seed_run(arena=arena, body=UNRELEASED_CLAIMED_RUN)
    assert fail(arena=arena).exit_code == ALLOWED_EXIT
    today = arena / TODAYS_REQUESTS_DIR
    written = sorted(path.name for path in today.iterdir()) if today.is_dir() else []
    assert written == [REQUEST_NAME], f"one request in today's directory {today}; found {written}"


def test_the_resume_request_directory_comes_from_hooklib(
    arena: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.5: with `hooklib.resume_requests_dir` answering a marker directory outside the arena, the stop-failure
    gate writes an unreleased claimed run's request under the marker and none under today's directory, and
    `supervisor.requests_dir` answers the marker: both sites take the directory from that one function."""
    marker = tmp_path / MARKER_REQUESTS_DIRNAME
    monkeypatch.setattr(target=lib, name=RESUME_REQUESTS_FUNCTION, value=answering_directory(directory=marker))
    seed_run(arena=arena, body=UNRELEASED_CLAIMED_RUN)
    assert fail(arena=arena).exit_code == ALLOWED_EXIT
    under_marker = marker / REQUEST_NAME
    found = (
        under_marker.is_file(),
        (arena / TODAYS_REQUESTS_DIR / REQUEST_NAME).exists(),
        supervisor.requests_dir(project=arena),
    )
    assert found == (True, False, marker), (
        "(a request under the marker, a request under today's directory, supervisor.requests_dir) "
        f"should be (True, False, {marker}); found {found}"
    )
    request = json.loads(s=under_marker.read_text(encoding="utf-8"))
    assert (request[lib.RESUME_REQUEST_SESSION_ID], request[REQUEST_ISSUE]) == (SID, CLAIMED_ISSUE), request


# ------------------------------------------------------------ a parked fleet leg: stop failure, supervisor (#104 D6)


def seed_keeper(*, host_root: Path, project: Path, record: bool, beat_at: str, named_session: str = SID) -> None:
    """The keeper's files under `host_root` (#104 design D1, D2): its heartbeat as KEEPER_ID stamped `beat_at`, and,
    when `record`, the ownership record at SID's path naming `named_session`, `project` and KEEPER_ID."""
    heartbeat = lib.fleet_heartbeat_path(host_root=host_root)
    heartbeat.parent.mkdir(parents=True, exist_ok=True)
    beat = {lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID, lib.FLEET_FIELD_BEAT_AT: beat_at}
    heartbeat.write_text(data=json.dumps(obj=beat), encoding="utf-8")
    if not record:
        return
    path = lib.fleet_record_path(host_root=host_root, session=SID)
    path.parent.mkdir(parents=True, exist_ok=True)
    owner = {
        lib.FLEET_FIELD_SESSION_ID: named_session,
        lib.FLEET_FIELD_PROJECT: str(project),
        lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID,
    }
    path.write_text(data=json.dumps(obj=owner), encoding="utf-8")


def leg_project(*, arena: Path) -> Path:
    """The leg's project directory as `Context.project_dir` reads it from `fail`'s payload: with no project-dir
    variable (`environ={}`), the payload's `cwd`, the arena (#104 design D2)."""
    return failure_context(arena=arena).project_dir


def ownership_of(*, host_root: Path, project: Path) -> lib.FleetOwnership:
    """SID's ownership for `project` under `host_root`, now: what the arena seeds, as the gates read it."""
    return lib.fleet_ownership(host_root=host_root, session=SID, project_dir=project)


def queued_request(*, arena: Path) -> Dict[str, Any]:
    """The resume request the stop-failure gate queued for SID's run, as JSON."""
    loaded: Dict[str, Any] = json.loads(s=request_of(arena=arena).read_text(encoding="utf-8"))
    return loaded


def queue_parked_leg_request(*, arena: Path, host_root: Path) -> Dict[str, Any]:
    """The fleet arena's run, failed while `host_root` holds no keeper, so the stop-failure gate queues its resume
    request; that request, which carries the session under RESUME_REQUEST_SESSION_ID."""
    seed_run(arena=arena, body=PARKED_FLEET_LEG)
    assert fail(arena=arena, host_root=host_root).exit_code == ALLOWED_EXIT
    request = queued_request(arena=arena)
    assert request[lib.RESUME_REQUEST_SESSION_ID] == SID, request
    return request


def unresolvable_home() -> Path:
    """A replacement of `Path.home` raising RuntimeError, as `Path.home` does when no home can be resolved."""
    raise RuntimeError(HOME_UNRESOLVABLE)


def test_an_api_error_on_an_owned_parked_leg_queues_no_resume(arena: Path, tmp_path: Path) -> None:
    """AC-1.6: a parked fleet leg whose live keeper's record names its session and its project is released, so the
    stop-failure gate records the failure and queues no resume request: the keeper resumes its own legs."""
    host = tmp_path / FLEET_HOST_ROOT_DIRNAME
    run_dir = seed_run(arena=arena, body=PARKED_FLEET_LEG)
    project = leg_project(arena=arena)
    seed_keeper(host_root=host, project=project, record=True, beat_at=lib.utc_stamp())
    ownership = ownership_of(host_root=host, project=project)
    assert ownership == lib.FleetOwnership(owned=True, reason=lib.OWNERSHIP_OWNED), ownership
    assert fail(arena=arena, host_root=host).exit_code == ALLOWED_EXIT
    found = ((run_dir / FAILURE_RECORD_NAME).is_file(), request_of(arena=arena).exists())
    assert found == (True, False), (
        f"(the failure recorded, a resume request queued) should be (True, False) for the owned leg; found {found}"
    )


@pytest.mark.parametrize(
    argnames=("record", "beat_at", "reason"),
    argvalues=[
        (False, None, lib.OWNERSHIP_NO_RECORD),
        (True, STALE_BEAT_AT, lib.OWNERSHIP_STALE),
    ],
    ids=["no-record", "stale-heartbeat"],
)
def test_an_api_error_on_a_parked_leg_no_live_keeper_owns_queues_a_resume(
    arena: Path, tmp_path: Path, record: bool, beat_at: str | None, reason: str
) -> None:
    """AC-2.1: the owned leg's twin without its record, and with its record under a stale heartbeat, is not released,
    so the stop-failure gate queues its resume request with the session under RESUME_REQUEST_SESSION_ID. A `beat_at`
    of None is a beat stamped now."""
    host = tmp_path / FLEET_HOST_ROOT_DIRNAME
    run_dir = seed_run(arena=arena, body=PARKED_FLEET_LEG)
    project = leg_project(arena=arena)
    seed_keeper(host_root=host, project=project, record=record, beat_at=beat_at or lib.utc_stamp())
    ownership = ownership_of(host_root=host, project=project)
    assert ownership == lib.FleetOwnership(owned=False, reason=reason), ownership
    assert fail(arena=arena, host_root=host).exit_code == ALLOWED_EXIT
    assert (run_dir / FAILURE_RECORD_NAME).is_file(), "the failure is recorded either way"
    request = queued_request(arena=arena)
    assert (request[lib.RESUME_REQUEST_SESSION_ID], request[REQUEST_ISSUE]) == (SID, FLEET_ISSUE), request


def test_an_unresolvable_home_leaves_a_parked_leg_unreleased(arena: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.1: given no host root while the home directory cannot be resolved (`Path.home` raising RuntimeError), the
    context has no host root, so no keeper owns the parked leg and the stop-failure gate queues its resume request."""
    seed_run(arena=arena, body=PARKED_FLEET_LEG)
    monkeypatch.setattr(target=Path, name=HOME_FUNCTION, value=staticmethod(unresolvable_home))
    ctx = failure_context(arena=arena)
    assert gate_stop_failure.run(ctx=ctx).exit_code == ALLOWED_EXIT
    found = (ctx.host_root, request_of(arena=arena).is_file())
    assert found == (None, True), (
        f"(the context's host root, a resume request queued) should be (None, True); found {found}"
    )


def test_the_supervisor_finishes_a_parked_leg_its_live_keeper_owns(arena: Path, tmp_path: Path) -> None:
    """AC-1.6: once the live keeper's record names the leg's session and project, `judge` given the project directory
    and the host root by name answers `finished` for the leg's resume request."""
    host = tmp_path / FLEET_HOST_ROOT_DIRNAME
    request = queue_parked_leg_request(arena=arena, host_root=host)
    project = leg_project(arena=arena)
    seed_keeper(host_root=host, project=project, record=True, beat_at=lib.utc_stamp())
    judged = supervisor.judge(request=request, now=supervisor._now(), project_dir=project, host_root=host)
    assert judged[JUDGED_VERDICT] == FINISHED_VERDICT, judged


def test_without_the_fleet_arguments_the_supervisor_judges_as_before(arena: Path, tmp_path: Path) -> None:
    """AC-2.3, UB-1: for the same request beside the same live keeper, `judge` without the new arguments gives its
    pre-change verdict: the run is not released, and a fresh request with no model reply and no attempt is `waiting`.
    So does `judge` with them over a host root holding the live heartbeat but no record."""
    host = tmp_path / FLEET_HOST_ROOT_DIRNAME
    request = queue_parked_leg_request(arena=arena, host_root=host)
    project = leg_project(arena=arena)
    seed_keeper(host_root=host, project=project, record=True, beat_at=lib.utc_stamp())
    recordless = tmp_path / RECORDLESS_HOST_ROOT_DIRNAME
    seed_keeper(host_root=recordless, project=project, record=False, beat_at=lib.utc_stamp())
    now = supervisor._now()
    verdicts = (
        supervisor.judge(request=request, now=now)[JUDGED_VERDICT],
        supervisor.judge(request=request, now=now, project_dir=project, host_root=recordless)[JUDGED_VERDICT],
    )
    assert verdicts == (WAITING_VERDICT, WAITING_VERDICT), verdicts


def answering_home(*, home: Path) -> Callable[[], Path]:
    """A stand-in for `Path.home` that answers `home`."""

    def fake_home() -> Path:
        return home

    return fake_home


def seed_scanned_leg(
    *, arena: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, named_session: str
) -> Tuple[Path, Path]:
    """The fleet arena's resume request queued, then `Path.home` answering a home under `tmp_path` whose host root
    holds a live heartbeat and the record at SID's path naming `named_session` and the leg's project: the host root
    `supervisor.scan` derives itself (#104 task 3.10). (the leg's project directory, the host root)."""
    host = tmp_path / SCAN_HOME_DIRNAME / lib.HOST_ROOT_DIRNAME
    queue_parked_leg_request(arena=arena, host_root=host)
    project = leg_project(arena=arena)
    seed_keeper(host_root=host, project=project, record=True, beat_at=lib.utc_stamp(), named_session=named_session)
    monkeypatch.setattr(target=Path, name=HOME_FUNCTION, value=staticmethod(answering_home(home=host.parent)))
    found = lib.host_root_or_none()
    assert found == host, f"the host root under the replaced home is {host}; host_root_or_none answered {found}"
    return project, host


def scanned_verdicts(*, project: Path, capsys: pytest.CaptureFixture[str]) -> List[object]:
    """`supervisor.scan` of `project` with JSON output: the verdict of each printed row, in order."""
    capsys.readouterr()
    assert supervisor.scan(project=project, as_json=True) == 0
    rows = json.loads(s=capsys.readouterr().out)
    return [row[JUDGED_VERDICT] for row in rows]


def cleared_reason(*, arena: Path) -> object:
    """The `cleared` field of SID's archived resume request; None when `scan` archived none."""
    archived = request_of(arena=arena).with_name(CLEARED_REQUEST_NAME)
    if not archived.is_file():
        return None
    return json.loads(s=archived.read_text(encoding="utf-8"))[CLEARED_FIELD]


def test_the_supervisor_scan_finishes_and_archives_a_parked_leg_its_live_keeper_owns(
    arena: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.6: `supervisor.scan`, the production caller of `judge`, judges a parked leg's resume request with the
    project it scans and the host root under the home directory, so a leg whose live keeper's record names its session
    and its project is `finished` and its request archived. A scan that calls `judge` without them judges the leg
    unreleased: `waiting`, the request still queued."""
    project, host = seed_scanned_leg(arena=arena, tmp_path=tmp_path, monkeypatch=monkeypatch, named_session=SID)
    ownership = ownership_of(host_root=host, project=project)
    assert ownership == lib.FleetOwnership(owned=True, reason=lib.OWNERSHIP_OWNED), ownership
    found = (
        scanned_verdicts(project=project, capsys=capsys),
        request_of(arena=arena).exists(),
        cleared_reason(arena=arena),
    )
    assert found == ([FINISHED_VERDICT], False, FINISHED_VERDICT), (
        "(the scanned verdicts, the request still queued, why the archived request was cleared) should be "
        f"([{FINISHED_VERDICT!r}], False, {FINISHED_VERDICT!r}) for the owned leg; found {found}"
    )


def test_the_supervisor_scan_keeps_a_parked_leg_whose_record_names_another_session(
    arena: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.3: the same scan beside the same live keeper, the record at SID's path naming another session: the leg is
    not released, so its fresh request with no model reply and no attempt is `waiting` and stays queued, unarchived."""
    project, host = seed_scanned_leg(arena=arena, tmp_path=tmp_path, monkeypatch=monkeypatch, named_session=OTHER_SID)
    ownership = ownership_of(host_root=host, project=project)
    assert ownership == lib.FleetOwnership(owned=False, reason=lib.OWNERSHIP_OTHER_SESSION), ownership
    found = (
        scanned_verdicts(project=project, capsys=capsys),
        request_of(arena=arena).exists(),
        cleared_reason(arena=arena),
    )
    assert found == ([WAITING_VERDICT], True, None), (
        "(the scanned verdicts, the request still queued, why the archived request was cleared) should be "
        f"([{WAITING_VERDICT!r}], True, None) for a record naming another session; found {found}"
    )


# ------------------------------------------------------------------------------- a no-commit install (#172 C4)


def mode_record(*, mode: str) -> bytes:
    """The bytes `install_mode.py set --mode <mode>` writes: the JSON object, indented, and a line end."""
    text = json.dumps(obj={INSTALL_MODE_MEMBER: mode}, indent=INSTALL_MODE_JSON_INDENT) + "\n"
    return text.encode(encoding="utf-8")


def record_install_mode(*, arena: Path, data: bytes) -> Path:
    """The arena made a main checkout on `main`, its `.git` (the git common directory) holding the mode record `data`;
    the record's path."""
    assert shutil.which(cmd=GIT) is not None, INSTALL_MODE_GIT_REQUIRED
    git(repository=arena, args=("init", "-q", "-b", MAIN))
    record = arena / lib.GIT_DIRNAME / INSTALL_MODE_RECORD_NAME
    record.write_bytes(data=data)
    return record


def logged_decisions(*, arena: Path, hook: str) -> List[Tuple[str, str]]:
    """(decision, detail) of every line the hook decision log under the arena's agent state holds for `hook`, in
    order; [] when there is no log."""
    folder = arena / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME / DECISION_LOG_DIRNAME
    logs = sorted(folder.glob(DECISION_LOG_GLOB)) if folder.is_dir() else []
    found: List[Tuple[str, str]] = []
    for log in logs:
        for line in log.read_text(encoding="utf-8").splitlines():
            fields = line.split(sep=DECISION_LOG_SEPARATOR, maxsplit=DECISION_LOG_FIELD_COUNT - 1)
            if len(fields) == DECISION_LOG_FIELD_COUNT and fields[1] == hook:
                found.append((fields[2], fields[3]))
    return found


def judge_the_worktree(*, arena: Path, calls: Path) -> lib.Decision:
    """The claim gate on WORKTREE_COMMAND, the arena holding a recording wrapper that answers `claim-check` with the
    exit of an open issue nobody has claimed, so that a gate which runs it blocks."""
    install_wrapper(directory=arena, name=GITHUB_WRAPPER, label=TARGET_LABEL, calls=calls, code=UNCLAIMED_EXIT)
    return claim(arena=arena, command=WORKTREE_COMMAND)


def judge_done_under_the_steward(*, arena: Path, calls: Path) -> lib.Decision:
    """The loop gate on a single-issue run at `Phase: DONE`, the arena's config/delivery.json naming the steward (read
    through the installed accessor) and a recording wrapper that answers `check-handoff` with "not yet", so that a
    gate which asks it refuses the stop."""
    install_accessor(arena=arena)
    write_delivery(arena=arena, source=LEGACY_FORM, delivery={MERGE: STEWARD})
    install_wrapper(directory=arena, name=GITHUB_WRAPPER, label=TARGET_LABEL, calls=calls, code=HANDOFF_NOT_YET_EXIT)
    seed_run(arena=arena, body=DONE_SINGLE_ISSUE_RUN)
    return stop(arena=arena)


def test_no_commit_allows_the_worktree_without_running_the_wrapper(arena: Path, tmp_path: Path) -> None:
    """AC-2.1: with the mode record naming `no-commit`, the claim gate allows an issue's `git worktree add` without
    running the wrapper, whose `claim-check` would block it, and logs one `claim-before-worktree` ALLOW line naming
    the no-commit install."""
    calls = tmp_path / CALLS_NAME
    record_install_mode(arena=arena, data=mode_record(mode=NO_COMMIT_MODE))
    decision = judge_the_worktree(arena=arena, calls=calls)
    found = (decision.exit_code, recorded_calls(calls=calls))
    assert found == (ALLOWED_EXIT, []), (
        f"(the claim gate's exit, the wrapper calls) should be ({ALLOWED_EXIT}, []) in a no-commit install; found "
        f"{found}, the gate said {decision.stderr!r}"
    )
    logged = logged_decisions(arena=arena, hook=gate_claim.HOOK)
    allows = [detail for verdict, detail in logged if verdict == ALLOW_DECISION]
    assert len(allows) == 1 and NO_COMMIT_INSTALL_TEXT in allows[0], (
        f"one {gate_claim.HOOK} {ALLOW_DECISION} line naming the {NO_COMMIT_INSTALL_TEXT}; the log holds {logged}"
    )


@pytest.mark.parametrize(argnames="data", argvalues=MALFORMED_RECORDS)
def test_a_malformed_record_runs_claim_check_as_before(arena: Path, tmp_path: Path, data: bytes) -> None:
    """AC-2.1, design § Security Considerations: a mode record the hooks cannot read as `no-commit` reads as no record,
    so the claim gate runs the wrapper's `claim-check` in the arena and blocks the unclaimed issue, as today."""
    calls = tmp_path / CALLS_NAME
    record_install_mode(arena=arena, data=data)
    decision = judge_the_worktree(arena=arena, calls=calls)
    found = (decision.exit_code, recorded_calls(calls=calls))
    assert found == (BLOCKED_EXIT, [(TARGET_LABEL, CLAIM_CHECK_ARGV, arena.resolve())]), (
        f"(the claim gate's exit, the wrapper calls) for a malformed record; found {found}, the gate said "
        f"{decision.stderr!r}"
    )


def test_no_commit_done_is_released_without_check_handoff_under_the_steward(arena: Path, tmp_path: Path) -> None:
    """AC-5.7: with the mode record naming `no-commit`, a single-issue run at `Phase: DONE` is released although the
    delivery settings name the steward, and the wrapper, whose `check-handoff` would refuse it, is never run."""
    calls = tmp_path / CALLS_NAME
    record_install_mode(arena=arena, data=mode_record(mode=NO_COMMIT_MODE))
    decision = judge_done_under_the_steward(arena=arena, calls=calls)
    found = (decision.exit_code, recorded_calls(calls=calls))
    assert found == (ALLOWED_EXIT, []), (
        f"(the loop gate's exit, the wrapper calls) should be ({ALLOWED_EXIT}, []) in a no-commit install; found "
        f"{found}, the gate said {decision.stderr!r}"
    )


class CommittedCase(NamedTuple):
    """A gate that runs the wrapper today, and the one call it makes in the arena (UB-1)."""

    name: str
    judge: Callable[..., lib.Decision]
    argv: List[str]


COMMITTED_CASES = (
    CommittedCase(name="claim-gate", judge=judge_the_worktree, argv=CLAIM_CHECK_ARGV),
    CommittedCase(name="loop-gate", judge=judge_done_under_the_steward, argv=CHECK_HANDOFF_ARGV),
)


@pytest.mark.parametrize(argnames="case", argvalues=COMMITTED_CASES, ids=[case.name for case in COMMITTED_CASES])
def test_a_committed_record_keeps_claim_check_and_check_handoff(
    arena: Path, tmp_path: Path, case: CommittedCase
) -> None:
    """UB-1: with the mode record naming `committed`, the claim gate still runs `claim-check` and blocks the unclaimed
    issue, and the loop gate still asks `check-handoff` of a DONE single-issue run under the steward and refuses the
    stop on its "not yet"."""
    calls = tmp_path / CALLS_NAME
    record_install_mode(arena=arena, data=mode_record(mode=COMMITTED_MODE))
    decision = case.judge(arena=arena, calls=calls)
    found = (decision.exit_code, recorded_calls(calls=calls))
    assert found == (BLOCKED_EXIT, [(TARGET_LABEL, case.argv, arena.resolve())]), (
        f"{case.name}: (the gate's exit, the wrapper calls) with a committed record; found {found}, the gate said "
        f"{decision.stderr!r}"
    )


# ------------------------------------------------------------------------------------- team mode (#191 C5)


def team_mode_record(*, place: str) -> bytes:
    """The bytes `install_mode.py set --mode no-commit --claims=<place>` writes: the JSON object, indented, and a line
    end."""
    document = {INSTALL_MODE_MEMBER: NO_COMMIT_MODE, INSTALL_MODE_CLAIMS_MEMBER: place}
    text = json.dumps(obj=document, indent=INSTALL_MODE_JSON_INDENT) + "\n"
    return text.encode(encoding="utf-8")


class TeamClaimCase(NamedTuple):
    """The exit of the wrapper's `claim-check` in team mode, and the gate's verdict on it as in a committed install
    (AC-4.1): the gate's exit and whether its stderr carries the no-verdict note."""

    name: str
    code: int
    exit_code: int
    note: bool


TEAM_CLAIM_CASES = (
    TeamClaimCase(name="unclaimed-blocks", code=UNCLAIMED_EXIT, exit_code=BLOCKED_EXIT, note=False),
    TeamClaimCase(name="claimed-allows", code=ALLOWED_EXIT, exit_code=ALLOWED_EXIT, note=False),
    TeamClaimCase(name="usage-error-allows-with-the-note", code=WRAPPER_USAGE_EXIT, exit_code=ALLOWED_EXIT, note=True),
)


@pytest.mark.parametrize(argnames="case", argvalues=TEAM_CLAIM_CASES, ids=[case.name for case in TEAM_CLAIM_CASES])
def test_team_mode_runs_one_claim_check(arena: Path, tmp_path: Path, case: TeamClaimCase) -> None:
    """AC-4.1, UB-2: with a no-commit mode record that holds a claims place, the claim gate runs the wrapper's one
    `issue claim-check <N>` in the arena, as in a committed install, and its verdict follows that check's exit: 3
    blocks, 0 allows, and any other exit allows with the no-verdict note."""
    calls = tmp_path / CALLS_NAME
    record_install_mode(arena=arena, data=team_mode_record(place=TEAM_CLAIMS_PLACE))
    reader = getattr(lib, CLAIMS_READER_FUNCTION, None)
    assert reader is not None, f"hooklib defines {CLAIMS_READER_FUNCTION} (issue #191, design C2)"
    read = (lib.no_commit_install(project_dir=arena), reader(project_dir=arena))
    assert read == (True, TEAM_CLAIMS_PLACE), (
        f"(a no-commit install, the claims place) the arena's record reads as should be (True, {TEAM_CLAIMS_PLACE!r}); "
        f"found {read}"
    )
    install_wrapper(directory=arena, name=GITHUB_WRAPPER, label=TARGET_LABEL, calls=calls, code=case.code)
    decision = claim(arena=arena, command=WORKTREE_COMMAND)
    found = recorded_calls(calls=calls)
    assert found == [(TARGET_LABEL, CLAIM_CHECK_ARGV, arena.resolve())], (
        f"{case.name}: one claim-check by the arena's wrapper in the arena in team mode; recorded {found}, the gate "
        f"said {decision.stderr!r}"
    )
    verdict = (decision.exit_code, NO_VERDICT_NOTE in decision.stderr)
    assert verdict == (case.exit_code, case.note), (
        f"{case.name}: (the gate's exit, the no-verdict note) after a claim-check exit of {case.code} should be "
        f"({case.exit_code}, {case.note}); found {verdict}, the gate said {decision.stderr!r}"
    )


# -------------------------------------------------------------------------------- companion mode (#186 C5)


def bind_companion(*, arena: Path, companion: Path) -> None:
    """`companion` made a directory and named by a root record in the arena's git common directory, the record
    `install_mode.py companion bind` leaves (issue #174): `json.dumps({"root": <path>})` and a line end, as the
    rooted arena's record. The arena must already be a checkout (`record_install_mode`)."""
    companion.mkdir(parents=True, exist_ok=True)
    record = arena / lib.GIT_DIRNAME / ROOT_RECORD_NAME
    record.write_text(json.dumps(obj={ROOT_MEMBER: companion.as_posix()}) + "\n", encoding="utf-8")


def claim_recording_processes(
    *, arena: Path, command: str, monkeypatch: pytest.MonkeyPatch
) -> Tuple[lib.Decision, List[List[str]]]:
    """`claim` on `command`, with every process the `subprocess` module starts during the call recorded: for the call
    only, `subprocess.Popen`, through which each `subprocess.run` of `gate_claim` and `hooklib` starts its process, is
    a recorder that notes the argument list and starts the real process. The decision, and each argument list in
    order."""
    started: List[List[str]] = []
    real_popen: Callable[..., Any] = subprocess.Popen

    def recording_popen(*args: Any, **kwargs: Any) -> Any:
        argv = args[0] if args else kwargs.get(POPEN_ARGS_KEYWORD)
        started.append([str(part) for part in argv] if isinstance(argv, (list, tuple)) else [str(argv)])
        return real_popen(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(target=subprocess, name=POPEN_NAME, value=recording_popen)
        decision = claim(arena=arena, command=command)
    return decision, started


@pytest.mark.parametrize(argnames="case", argvalues=TEAM_CLAIM_CASES, ids=[case.name for case in TEAM_CLAIM_CASES])
@pytest.mark.parametrize(argnames="place", argvalues=COMPANION_CLAIMS_PLACES)
def test_companion_mode_runs_one_claim_check(
    arena: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, place: str | None, case: TeamClaimCase
) -> None:
    """AC-5.1, UB-2: with a no-commit mode record and a root record naming the companion checkout, the claim gate
    starts one process, the companion's wrapper's `issue claim-check <N>` in the arena, whatever claims place the mode
    record holds, and its verdict follows that check's exit as in a committed install (`TEAM_CLAIM_CASES`): 3 blocks,
    0 allows, and any other exit allows with the no-verdict note. The arena holds a recording wrapper of its own, which
    the gate must not run: in companion mode the wrapper is the framework root's, the companion's copy (design C5)."""
    calls = tmp_path / CALLS_NAME
    data = mode_record(mode=NO_COMMIT_MODE) if place is None else team_mode_record(place=place)
    record_install_mode(arena=arena, data=data)
    companion = tmp_path / COMPANION_DIRNAME
    bind_companion(arena=arena, companion=companion)
    reader = getattr(lib, COMPANION_MODE_FUNCTION, None)
    assert reader is not None, f"hooklib defines {COMPANION_MODE_FUNCTION} (issue #186, design C2)"
    read = (
        lib.no_commit_install(project_dir=arena),
        lib.recorded_claims_place(project_dir=arena),
        reader(project_dir=arena),
        lib.framework_root(project_dir=arena),
    )
    assert read == (True, place, True, companion), (
        "(a no-commit install, the claims place, companion mode, the framework root) the arena's records read as "
        f"should be (True, {place!r}, True, {companion}); found {read}"
    )
    install_wrapper(directory=companion, name=GITHUB_WRAPPER, label=COMPANION_LABEL, calls=calls, code=case.code)
    install_wrapper(directory=arena, name=GITHUB_WRAPPER, label=TARGET_LABEL, calls=calls, code=case.code)
    decision, started = claim_recording_processes(arena=arena, command=WORKTREE_COMMAND, monkeypatch=monkeypatch)
    found = ([argv[-len(CLAIM_CHECK_ARGV) :] for argv in started], recorded_calls(calls=calls))
    assert found == ([CLAIM_CHECK_ARGV], [(COMPANION_LABEL, CLAIM_CHECK_ARGV, arena.resolve())]), (
        f"{case.name}: (the processes the gate started, the wrapper calls) should be one claim-check, by the "
        f"companion's wrapper in the arena, in companion mode; started {started}, found {found}, the gate said "
        f"{decision.stderr!r}"
    )
    verdict = (decision.exit_code, NO_VERDICT_NOTE in decision.stderr)
    assert verdict == (case.exit_code, case.note), (
        f"{case.name}: (the gate's exit, the no-verdict note) after a claim-check exit of {case.code} should be "
        f"({case.exit_code}, {case.note}); found {verdict}, the gate said {decision.stderr!r}"
    )


# ------------------------------------------------------------------------------------------------ wait_for


def test_wait_for_finds_a_file_and_a_line(tmp_path: Path) -> None:
    target = tmp_path / "out.txt"
    target.write_text("collecting\n=== 12 passed in 3.1s ===\n", encoding="utf-8")
    assert wait_for.main(["--file", str(target), "--timeout-seconds", "1"]) == wait_for.EXIT_FOUND
    assert wait_for.main(["--file", str(target), "--line", r"\d+ passed", "--timeout-seconds", "1"]) == 0


def test_wait_for_times_out_with_exit_11(tmp_path: Path) -> None:
    assert wait_for.main(["--file", str(tmp_path / "never"), "--timeout-seconds", "0.2"]) == wait_for.EXIT_TIMEOUT


def test_wait_for_gives_up_when_the_writer_ended(tmp_path: Path) -> None:
    done = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
    pid = int(done.stdout.strip())
    code = wait_for.main(["--file", str(tmp_path / "never"), "--pid", str(pid), "--timeout-seconds", "5"])
    assert code == wait_for.EXIT_GONE


def test_wait_for_refuses_a_timeout_over_the_tool_ceiling(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        wait_for.main(["--file", str(tmp_path / "x"), "--timeout-seconds", "900"])
