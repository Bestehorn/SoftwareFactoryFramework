"""Unit tests of hooklib.py — the pytest port of tests/test_hook_state_lib.sh (64 assertions).

The bash suite is the SPECIFICATION. Every bash assertion is mirrored here under the bash label. Where a bash
case tested a bash-only construct (`local` word-expansion, `set -u`, awk flags) the INTENT is ported: the
behaviour the construct protected.

Nothing here goes through a gate: the library is called DIRECTLY, exactly as the bash suite did, so a function
that resolves correctly only when a caller happens to hold some global cannot pass by accident.
"""

from __future__ import annotations

import ast
import datetime as dt
import errno
import itertools
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, NamedTuple, Optional, Sequence, Set, Tuple, Type, Union

import pytest

import gate_issue_loop
import gate_session_register
import hooklib as lib
import hooks

HOOKS_DIR = Path(__file__).resolve().parent.parent
SID = "deadbeef-1111-2222-3333-444455556666"


class Arena:
    """The scratch project the bash suite built: `<arena>/.claude/agent-state/issue-work-orchestrator/`."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.state_root = root / ".claude" / "agent-state"
        self.orch = self.state_root / lib.ORCHESTRATOR_DIRNAME
        self.registry = self.orch / "registry.json"
        self.runs = self.orch / "runs"
        self.orch.mkdir(parents=True)
        self.registry.write_text("{}", encoding="utf-8")
        hooks_dir = root / ".claude" / "hooks"
        hooks_dir.mkdir(parents=True)
        shutil.copy(HOOKS_DIR / "CONTRACT_VERSION", hooks_dir / "CONTRACT_VERSION")

    def write_registry(self, text: str) -> None:
        self.registry.write_text(text, encoding="utf-8")

    def write_state(self, run_name: str, text: str) -> Path:
        run_dir = self.runs / run_name
        run_dir.mkdir(parents=True, exist_ok=True)
        state = run_dir / lib.RESUME_FILENAME
        state.write_text(text, encoding="utf-8", newline="")
        return state

    # hook_identity_verdict / hook_identity_run_dir
    def verdict(self, session: str = SID) -> str:
        return lib.normalize_verdict(lib.resolve_run_dir(self.state_root, session)[0])

    def run_dir(self, session: str = SID):
        return lib.resolve_run_dir(self.state_root, session)[1]


@pytest.fixture()
def arena(tmp_path: Path) -> Arena:
    return Arena(tmp_path)


# ==========================================================================================================
# identity verdicts — called with NO global named 'base' in scope
# ==========================================================================================================


def test_no_registry_entry_is_unregistered(arena: Arena) -> None:
    """no registry entry -> UNREGISTERED"""
    assert arena.verdict() == lib.UNREGISTERED


def test_entry_with_no_state_dir_key_is_broken_and_names_conventional_path(
    arena: Arena,
) -> None:
    """entry with NO state_dir key -> BROKEN; BROKEN names the conventional path"""
    arena.write_registry('{"%s":{"session_id":"%s","run_id":"deadbeef"}}' % (SID, SID))
    assert arena.verdict() == lib.BROKEN
    assert arena.run_dir() == arena.runs / "deadbeef"


def test_entry_with_empty_state_dir_is_broken(arena: Arena) -> None:
    """entry with EMPTY state_dir -> BROKEN"""
    arena.write_registry('{"%s":{"state_dir":""}}' % SID)
    assert arena.verdict() == lib.BROKEN


def test_entry_with_absolute_state_dir_is_broken(arena: Arena) -> None:
    """entry with ABSOLUTE state_dir -> BROKEN"""
    arena.write_registry('{"%s":{"state_dir":"/abs/elsewhere"}}' % SID)
    assert arena.verdict() == lib.BROKEN


def test_traversing_state_dir_is_broken_never_owned(arena: Arena) -> None:
    """TRAVERSING state_dir -> BROKEN, never OWNED (rejected as a LOCATION, still a registered run)"""
    arena.runs.mkdir()
    arena.write_registry('{"%s":{"state_dir":"runs/../../../etc/"}}' % SID)
    assert arena.verdict() == lib.BROKEN


def test_malformed_registry_with_key_present_is_broken(arena: Arena) -> None:
    """MALFORMED registry, key present -> BROKEN

    A malformed registry must not be read as "no entry": that would be a fail-open on a corrupted file. The
    bash library's last rung greps for the session id as a KEY and answers HAS, so the verdict is BROKEN.
    """
    arena.write_registry('{"%s":{"state_dir": ' % SID)
    assert arena.verdict() == lib.BROKEN


def test_declared_and_present_state_is_owned_and_names_declared_dir(
    arena: Arena,
) -> None:
    """declared + state present -> OWNED; OWNED names the declared dir"""
    arena.write_registry('{"%s":{"state_dir":"runs/deadbeef/"}}' % SID)
    arena.write_state("deadbeef", f"SESSION_ID: {SID}\nStatus: IN_PROGRESS\n")
    assert arena.verdict() == lib.OWNED
    assert arena.run_dir() == arena.runs / "deadbeef"


def test_invented_dir_recovered_by_session_id(arena: Arena) -> None:
    """invented dir recovered by SESSION_ID -> OWNED; and names the invented dir (rung 3)"""
    arena.write_registry('{"%s":{"state_dir":"runs/deadbeef/"}}' % SID)
    invented = "run-issue574-20260828T194800Z"
    arena.write_state(invented, f"SESSION_ID: {SID}\nStatus: IN_PROGRESS\n")
    assert arena.verdict() == lib.OWNED
    assert arena.run_dir() == arena.runs / invented


def test_newest_sibling_run_is_not_adopted(arena: Arena) -> None:
    """newest SIBLING run is NOT adopted -> BROKEN; and the sibling dir is never named (the mtime borrow)"""
    arena.write_registry('{"%s":{"state_dir":"runs/deadbeef/"}}' % SID)
    sibling = arena.write_state(
        "99999999",
        "SESSION_ID: someone-else\nStatus: IN_PROGRESS\nCURRENT_ISSUE: 565\n",
    )
    sibling.touch()
    assert arena.verdict() == lib.BROKEN
    assert arena.run_dir() == arena.runs / "deadbeef"


# ==========================================================================================================
# hook_counter_read — clamping and the octal trap
# ==========================================================================================================


@pytest.mark.parametrize(
    "label, content, expected",
    [
        ("plain integer", "7", 7),
        ("leading zero is NOT read octal", "08", 8),
        ("double leading zero", "009", 9),
        ("zero", "0", 0),
        ("non-numeric -> 0", "abc", 0),
        (
            "absurd width -> clamped, not an overflow",
            "99999999999999999999999999",
            9999,
        ),
    ],
)
def test_counter_read(tmp_path: Path, label: str, content: str, expected: int) -> None:
    counter = tmp_path / "probe.count"
    counter.write_text(content, encoding="utf-8")
    assert lib.counter_read(counter) == expected, label


def test_clamped_counter_value_compares_cleanly(tmp_path: Path) -> None:
    """clamped value compares cleanly — usable in the caller's `blocks >= cap` without aborting the gate"""
    counter = tmp_path / "probe.count"
    counter.write_text("99999999999999999999999999", encoding="utf-8")
    value = lib.counter_read(counter)
    assert isinstance(value, int)
    assert value >= lib.resolve_block_cap(None)


def test_absent_counter_reads_zero(tmp_path: Path) -> None:
    """absent counter -> 0"""
    assert lib.counter_read(tmp_path / "probe.count") == 0


# ==========================================================================================================
# hook_state_field — the parsing contract the state templates rely on
# ==========================================================================================================


def _field(tmp_path: Path, content: str, name: str) -> str:
    fields = tmp_path / "fields.md"
    fields.write_text(content, encoding="utf-8", newline="")
    return lib.StateCache().field(fields, name)


def test_state_field_last_occurrence_wins(tmp_path: Path) -> None:
    """LAST occurrence wins (append-to-correct)"""
    assert _field(tmp_path, "Status: FIRST\nStatus: LAST\n", "Status") == "LAST"


def test_state_field_value_may_contain_a_colon(tmp_path: Path) -> None:
    """value may contain a colon"""
    assert (
        _field(tmp_path, "AWAITING_USER: need a credential: for prod\n", "AWAITING_USER")
        == "need a credential: for prod"
    )


def test_state_field_longer_name_is_not_matched(tmp_path: Path) -> None:
    """a longer field name is not matched"""
    assert _field(tmp_path, "Status_Detail: nope\n", "Status") == ""


def test_state_field_bold_spelling_is_invisible(tmp_path: Path) -> None:
    """bold spelling is INVISIBLE (documented)"""
    assert _field(tmp_path, "**Status:** BOLD\n", "Status") == ""


def test_state_field_crlf_is_stripped(tmp_path: Path) -> None:
    """CRLF is stripped"""
    assert _field(tmp_path, "Status: CRLF\r\n", "Status") == "CRLF"


def test_state_field_list_item_spelling_is_matched(tmp_path: Path) -> None:
    """list-item spelling is matched"""
    assert _field(tmp_path, "- Status: dashed\n", "Status") == "dashed"


def test_state_field_absent_field_is_empty(tmp_path: Path) -> None:
    """absent field -> empty, not an error"""
    assert _field(tmp_path, "Phase: FIX\n", "NO_SUCH_FIELD") == ""


def test_state_field_missing_file_is_empty(tmp_path: Path) -> None:
    """missing file -> empty, not an error"""
    assert lib.StateCache().field(tmp_path / "nope.md", "Status") == ""


# ==========================================================================================================
# the self-test symbol is the LAST definition (partial-source detection)
# ==========================================================================================================


def test_selftest_is_the_last_definition() -> None:
    """hook_task_selftest is the last definition -> `selftest` is the last top-level def of hooklib.py"""
    tree = ast.parse((HOOKS_DIR / "hooklib.py").read_text(encoding="utf-8"))
    definitions = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))]
    assert definitions[-1].name == "selftest"


def _stage_hooks_copy(target: Path, truncate: bool) -> None:
    """A copy of the shipped hooks; with `truncate`, hooklib.py is cut just before `def selftest`."""
    for path in HOOKS_DIR.iterdir():
        if path.suffix == ".py" or path.name in (
            "CONTRACT_VERSION",
            "REVISION_NOTICE.md",
        ):
            shutil.copy(path, target / path.name)
    if truncate:
        source = (target / "hooklib.py").read_text(encoding="utf-8")
        cut = source.index("def selftest(")
        (target / "hooklib.py").write_text(source[:cut], encoding="utf-8")
        assert "def selftest" not in (target / "hooklib.py").read_text(encoding="utf-8")


def _stop(hooks_copy: Path, arena: Arena) -> subprocess.CompletedProcess:
    payload = '{"session_id":"%s","cwd":"%s","hook_event_name":"Stop"}' % (
        SID,
        arena.root.as_posix(),
    )
    return subprocess.run(
        [sys.executable, str(hooks_copy / "hooks.py"), "stop"],
        input=payload,
        capture_output=True,
        text=True,
        cwd=str(arena.root),
        timeout=60,
        check=False,
    )


def test_truncated_library_lacking_selftest_makes_stop_refuse(tmp_path: Path, arena: Arena) -> None:
    """The INTENT of the last-definition case: a truncated library could define every function the gates
    use while omitting the self-test symbol — and the gates' fail-closed check must then REFUSE the stop
    rather than pass on a broken library. Baseline first: the intact copy allows an unregistered session."""
    intact = tmp_path / "intact"
    intact.mkdir()
    _stage_hooks_copy(intact, truncate=False)
    baseline = _stop(intact, arena)
    assert baseline.returncode == 0, baseline.stderr

    truncated = tmp_path / "truncated"
    truncated.mkdir()
    _stage_hooks_copy(truncated, truncate=True)
    refused = _stop(truncated, arena)
    assert refused.returncode == 2, (
        f"a hooklib.py copy lacking `selftest` must make the stop event refuse (fail closed); "
        f"exit {refused.returncode}, stderr: {refused.stderr!r}"
    )


# ==========================================================================================================
# hook_resolve_block_cap - a bad override must not disable OR wedge the gate
# ==========================================================================================================


@pytest.mark.parametrize(
    "label, raw, expected",
    [
        ("default when unset", "", 8),
        ("a valid override is honoured", "3", 3),
        ("non-numeric falls back to the default", "abc", 8),
        ("partly-numeric falls back", "1abc", 8),
        ("whitespace falls back", " ", 8),
        ("zero clamps up (not an off-switch)", "0", 1),
        ("absurd value clamps down", "100000", 64),
    ],
)
def test_resolve_block_cap(label: str, raw: str, expected: int) -> None:
    assert lib.resolve_block_cap(raw) == expected, label


def test_resolve_block_cap_result_is_always_valid_arithmetic() -> None:
    """result is always valid arithmetic"""
    value = lib.resolve_block_cap("abc")
    assert isinstance(value, int)
    assert value >= 1
    assert lib.resolve_block_cap(None) == lib.DEFAULT_BLOCK_CAP  # an absent variable, not a typo


def test_live_block_cap_constant_is_in_range(arena: Arena) -> None:
    """the live constant is in range"""
    assert 1 <= lib.DEFAULT_BLOCK_CAP <= 64
    ctx = lib.Context(lib.Payload.parse("{}"), environ={}, hooks_dir=HOOKS_DIR, cwd=arena.root)
    assert 1 <= ctx.block_cap <= 64


# ==========================================================================================================
# counter contract - a block must be COUNTABLE and a cap must be DURABLE
# ==========================================================================================================


def test_counter_bump_reports_success_and_advances(tmp_path: Path) -> None:
    """bump reports success when it lands; and the value advanced; second bump advances again"""
    counter = tmp_path / "counters" / "ok.count"
    assert lib.counter_bump(counter) is True
    assert lib.counter_read(counter) == 1
    assert lib.counter_bump(counter) is True
    assert lib.counter_read(counter) == 2


def test_counter_bump_on_unwritable_path_reports_failure(tmp_path: Path) -> None:
    """bump on an unwritable path reports failure — a DIRECTORY occupying the counter's own path"""
    blocked = tmp_path / "counters" / "blocked.count"
    blocked.mkdir(parents=True)
    assert lib.counter_bump(blocked) is False


def test_capped_marker_is_durable_until_a_genuine_reset(tmp_path: Path) -> None:
    """not capped initially; capped after marking; and the marker persists; a genuine reset clears the
    marker; and clears the count"""
    counter = tmp_path / "counters" / "ok.count"
    lib.counter_bump(counter)
    lib.counter_bump(counter)
    assert lib.counter_is_capped(counter) is False
    assert lib.counter_mark_capped(counter) is True
    assert lib.counter_is_capped(counter) is True
    assert lib.counter_is_capped(counter) is True  # a second look: the marker is a FILE, not process state
    lib.counter_reset(counter)
    assert lib.counter_is_capped(counter) is False
    assert lib.counter_read(counter) == 0


# ==========================================================================================================
# hook_field_is_placeholder - every spelling of nothing-recorded
# ==========================================================================================================


@pytest.mark.parametrize("value", ["", "none", "NONE", "-", "n/a", "unset", "empty", "null", "tbd"])
def test_placeholder_spellings(value: str) -> None:
    assert lib.is_placeholder(value) is True, f"placeholder: [{value}]"


@pytest.mark.parametrize("value", ["574", ".claude/specs/x", "design fork on retry policy", "0"])
def test_real_values_are_not_placeholders(value: str) -> None:
    assert lib.is_placeholder(value) is False, f"real value: [{value}]"


# ==========================================================================================================
# trailing whitespace is stripped - it broke BOTH directions
# ==========================================================================================================


def test_trailing_spaces_stripped_so_value_reads_as_placeholder(tmp_path: Path) -> None:
    """trailing spaces stripped; so it reads as a placeholder (`none ` had DISABLED the primary brake)"""
    value = _field(tmp_path, "AWAITING_USER: none   \n", "AWAITING_USER")
    assert value == "none"
    assert lib.is_placeholder(value) is True


def test_trailing_tab_stripped(tmp_path: Path) -> None:
    """trailing tab stripped (`x \\t` had produced the unopenable path `x /tasks.md`)"""
    assert _field(tmp_path, "CURRENT_SPEC: .claude/specs/x \t\n", "CURRENT_SPEC") == ".claude/specs/x"


# ==========================================================================================================
# #104 — the host root, the fleet paths and the one run-id function (design D1, D7)
# ==========================================================================================================

#: SID's first eight characters: today's run id (UB-5).
RUN8 = "deadbeef"
SHORT_SID = "abc12"
OTHER_SID = "cafef00d-7777-8888-9999-000011112222"
#: What the replaced `hooklib.session_run_id` answers for every session (design § Testing Strategy, Routing).
RUN_ID_MARKER = "marker42"
RUN_ID_LENGTH = 8
#: The D1 layout written as literals, so the oracle is not hooklib's own constants.
HOST_ROOT_LITERAL = ".sff"
FLEET_LITERAL = "fleet"
FLEET_HOST_LITERAL = "host"
FLEET_LEGS_LITERAL = "legs"
FLEET_STOP_LITERAL = "stop"
HEARTBEAT_LITERAL = "heartbeat.json"
RECORD_SUFFIX_LITERAL = ".json"
#: Today's agent-state layout, written as literals.
CONFIG_DIR_LITERAL = ".claude"
AGENT_STATE_LITERAL = "agent-state"
RUNS_LITERAL = "runs"
COUNTERS_LITERAL = ".stop-gate-counters"
RESUME_REQUESTS_LITERAL = ".resume-requests"
#: The string constants the self-tests and the supervisor take from hooklib instead (AC-3.5).
PINNED_LITERALS = frozenset({AGENT_STATE_LITERAL, RESUME_REQUESTS_LITERAL})
#: The names by which code reads or sets an environment variable (AC-3.1).
ENVIRONMENT_NAMES = frozenset({"environ", "getenv", "putenv"})
HOST_ROOT_UNDER_TEST = "host-root"
HOME_UNDER_TEST = "home"
COUNTER_NAME = "issue-loop"
#: Registry entry, payload and seeded-line keys.
ENTRY_SESSION_ID = "session_id"
ENTRY_RUN_ID = "run_id"
ENTRY_STATE_DIR = "state_dir"
PAYLOAD_SESSION_ID = "session_id"
PAYLOAD_SOURCE = "source"
PAYLOAD_CWD = "cwd"
SEEDED_RUN_ID = "RUN_ID"
SEEDED_STATE_DIR = "STATE_DIR"
STOP_EVENT = "stop"
UNFINISHED_STATE = "Status: IN_PROGRESS\nPhase: FIX\nAWAITING_USER: none\n"
SESSION_KEYED_PATHS = ("fleet_record_path", "fleet_stop_path")
INVALID_SESSION_IDS = [
    pytest.param("", id="empty"),
    pytest.param("../x", id="traversal"),
    pytest.param("a/b", id="separator"),
    pytest.param(SID + "\n", id="trailing-newline"),
]
RUN_ID_FUNCTION = "session_run_id"
HOOKLIB_FILE = "hooklib.py"
HOOKS_FILE = "hooks.py"
SUPERVISOR_FILE = "supervisor.py"
#: The sites of AC-3.4 that derive a run id: (module file, top-level definition or None for the whole module, the
#: top-level definitions left out of the scan).
SLICE_SITES = [
    pytest.param(HOOKLIB_FILE, None, (RUN_ID_FUNCTION,), id="hooklib.py-outside-session_run_id"),
    pytest.param("gate_session_register.py", "run", (), id="gate_session_register.run"),
    pytest.param("gate_issue_loop.py", "_broken_message", (), id="gate_issue_loop._broken_message"),
    pytest.param(HOOKS_FILE, "_selftest_checks", (), id="hooks._selftest_checks"),
    pytest.param(HOOKS_FILE, "_selftest_session_verdict", (), id="hooks._selftest_session_verdict"),
    pytest.param(SUPERVISOR_FILE, None, (), id="supervisor.py"),
]
#: The sites of AC-3.5 that take the agent-state and resume-request directories from hooklib.
LITERAL_SITES = [
    pytest.param(HOOKS_FILE, "_selftest_checks", id="hooks._selftest_checks"),
    pytest.param(HOOKS_FILE, "_selftest_session_verdict", id="hooks._selftest_session_verdict"),
    pytest.param(SUPERVISOR_FILE, None, id="supervisor.py"),
]
#: The sites UB-10 keeps out of the run-id function: they go on slicing the session id themselves.
KEPT_SLICE_SITES = [
    pytest.param(HOOKS_FILE, "_degraded_stop", id="hooks._degraded_stop"),
    pytest.param("gate_issue_loop.py", "_brake_message", id="gate_issue_loop._brake_message"),
]


def _bare_context(project: Path, host_root: Optional[Path] = None) -> lib.Context:
    """A context of an empty payload in `project`, given `host_root` (None: the default host root)."""
    return lib.Context(
        payload=lib.Payload.parse(text="{}"),
        environ={},
        hooks_dir=HOOKS_DIR,
        cwd=project,
        host_root=host_root,
    )


def _home_at(home: Path) -> Callable[[], Path]:
    """A replacement of `Path.home` answering `home`."""

    def home_directory() -> Path:
        return home

    return home_directory


def _home_raising(error_type: Type[Exception]) -> Callable[[], Path]:
    """A replacement of `Path.home` raising `error_type`, as `Path.home` does when no home can be resolved."""

    def home_directory() -> Path:
        raise error_type(HOME_UNDER_TEST)

    return home_directory


def _replace_home(monkeypatch: pytest.MonkeyPatch, home: Callable[[], Path]) -> None:
    monkeypatch.setattr(target=Path, name="home", value=staticmethod(home))


def _marker_run_id(session: str) -> str:
    """The replaced `hooklib.session_run_id`: every session's run id is the marker."""
    return RUN_ID_MARKER


@pytest.fixture()
def marked(monkeypatch: pytest.MonkeyPatch) -> str:
    """`hooklib.session_run_id` replaced by `_marker_run_id`; -> the marker."""
    monkeypatch.setattr(target=lib, name=RUN_ID_FUNCTION, value=_marker_run_id)
    return RUN_ID_MARKER


def _lines_named(lines: Iterable[str], name: str) -> List[str]:
    """The lines that record the field `name`, each whole."""
    return [line for line in lines if line.startswith(f"{name}:")]


def _register_session(arena: Arena) -> None:
    """session-register on a SessionStart payload of SID in the arena."""
    payload = json.dumps(obj={PAYLOAD_SESSION_ID: SID, PAYLOAD_SOURCE: "startup", PAYLOAD_CWD: arena.root.as_posix()})
    ctx = lib.Context(payload=lib.Payload.parse(text=payload), environ={}, hooks_dir=HOOKS_DIR, cwd=arena.root)
    assert gate_session_register.run(ctx=ctx).exit_code == 0


def _assert_seeded_identity(arena: Arena, run_id: str) -> None:
    """The run directory, the seeded `RUN_ID` and `STATE_DIR` lines and the registry entry session-register wrote,
    each compared whole with `run_id`."""
    assert sorted(path.name for path in arena.runs.iterdir()) == [run_id], "the run directory"
    run_dir = arena.runs / run_id
    resume = (run_dir / lib.RESUME_FILENAME).read_text(encoding="utf-8").splitlines()
    assert _lines_named(lines=resume, name=SEEDED_RUN_ID) == [f"{SEEDED_RUN_ID}: {run_id}"]
    assert _lines_named(lines=resume, name=SEEDED_STATE_DIR) == [f"{SEEDED_STATE_DIR}: {RUNS_LITERAL}/{run_id}"]
    workflow = (run_dir / lib.STATE_FILENAME).read_text(encoding="utf-8").splitlines()
    assert _lines_named(lines=workflow, name=SEEDED_RUN_ID) == [f"{SEEDED_RUN_ID}: {run_id}"]
    entry = json.loads(s=arena.registry.read_text(encoding="utf-8"))[SID]
    assert entry[ENTRY_RUN_ID] == run_id
    # The trailing slash `gate_session_register._upsert_registry` writes today is kept.
    assert entry[ENTRY_STATE_DIR] == f"{RUNS_LITERAL}/{run_id}/"


def _broken_run_id_lines(run_dir: Path) -> List[str]:
    text = gate_issue_loop._broken_message(sid=SID, run_dir=run_dir)
    return _lines_named(lines=[line.strip() for line in text.splitlines()], name=SEEDED_RUN_ID)


class RecordingSpawn:
    """A self-test `spawn` that starts nothing: it records each event and answers exit 0."""

    def __init__(self) -> None:
        self.events: List[str] = []

    def __call__(self, event: str, payload: str, project_dir: Path) -> subprocess.CompletedProcess:
        self.events.append(event)
        return subprocess.CompletedProcess(args=[event], returncode=0, stdout="", stderr="")


def test_session_run_id_is_the_first_eight_characters() -> None:
    """AC-3.3, UB-5: the run id of a session id is its first eight characters; a shorter id is its own run id."""
    assert lib.session_run_id(session=SID) == RUN8
    assert lib.session_run_id(session=SHORT_SID) == SHORT_SID


def test_the_fleet_paths_follow_the_layout(tmp_path: Path) -> None:
    """AC-3.2: under an injected host root, the heartbeat, a session's ownership record and its stop file are the D1
    layout, the session-keyed two on the WHOLE session id."""
    host_root = tmp_path / HOST_ROOT_UNDER_TEST
    fleet = host_root / FLEET_LITERAL
    assert lib.fleet_heartbeat_path(host_root=host_root) == fleet / FLEET_HOST_LITERAL / HEARTBEAT_LITERAL
    assert lib.fleet_record_path(host_root=host_root, session=SID) == (
        fleet / FLEET_LEGS_LITERAL / f"{SID}{RECORD_SUFFIX_LITERAL}"
    )
    assert lib.fleet_stop_path(host_root=host_root, session=SID) == fleet / FLEET_STOP_LITERAL / SID


@pytest.mark.parametrize(argnames="function_name", argvalues=SESSION_KEYED_PATHS)
@pytest.mark.parametrize(argnames="session", argvalues=INVALID_SESSION_IDS)
def test_a_session_keyed_path_refuses_an_invalid_session_id(tmp_path: Path, function_name: str, session: str) -> None:
    """AC-3.2: an empty session id, or one `SESSION_ID_RE` refuses in full, raises FleetSessionIdError, a FleetError."""
    path_of = getattr(lib, function_name)
    with pytest.raises(expected_exception=lib.FleetSessionIdError) as raised:
        path_of(host_root=tmp_path / HOST_ROOT_UNDER_TEST, session=session)
    assert isinstance(raised.value, lib.FleetError)


def test_the_host_root_is_sff_under_the_home_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.1: with `Path.home` answering `tmp_path`, `default_host_root()`, `host_root_or_none()` and the host root
    of a context given none are all `tmp_path / ".sff"`; the context computes it once."""
    _replace_home(monkeypatch=monkeypatch, home=_home_at(home=tmp_path))
    expected = tmp_path / HOST_ROOT_LITERAL
    assert lib.default_host_root() == Path.home() / HOST_ROOT_LITERAL
    assert lib.default_host_root() == expected
    assert lib.host_root_or_none() == expected
    ctx = _bare_context(project=tmp_path)
    assert ctx.host_root == expected
    _replace_home(monkeypatch=monkeypatch, home=_home_raising(error_type=RuntimeError))
    assert ctx.host_root == expected, "the context's host root is computed once"


@pytest.mark.parametrize(argnames="error_type", argvalues=[RuntimeError, KeyError], ids=["RuntimeError", "KeyError"])
def test_an_unresolvable_home_leaves_no_host_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error_type: Type[Exception]
) -> None:
    """AC-3.1: with `Path.home` raising RuntimeError, and again KeyError, `default_host_root()` raises
    HostRootUnavailableError, `host_root_or_none()` and a context given none have no host root, and an injected one
    is still used."""
    _replace_home(monkeypatch=monkeypatch, home=_home_raising(error_type=error_type))
    with pytest.raises(expected_exception=lib.HostRootUnavailableError) as raised:
        lib.default_host_root()
    assert isinstance(raised.value, lib.FleetError)
    assert lib.host_root_or_none() is None
    assert _bare_context(project=tmp_path).host_root is None
    injected = tmp_path / HOST_ROOT_UNDER_TEST
    assert _bare_context(project=tmp_path, host_root=injected).host_root == injected


@pytest.mark.parametrize(argnames="relative_home", argvalues=["", ".", "home"], ids=["empty", "dot", "bare-name"])
def test_a_relative_home_leaves_no_host_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, relative_home: str
) -> None:
    """AC-3.1: an empty home variable makes `Path.home` answer a relative path; `default_host_root()` then raises
    HostRootUnavailableError and `host_root_or_none()` is None, so no fleet file is read relative to the hook's
    working directory (#104 VERIFY security C1)."""
    _replace_home(monkeypatch=monkeypatch, home=_home_at(home=Path(relative_home)))
    with pytest.raises(expected_exception=lib.HostRootUnavailableError):
        lib.default_host_root()
    assert lib.host_root_or_none() is None
    assert _bare_context(project=tmp_path).host_root is None


def test_an_injected_host_root_replaces_the_home_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.1: `Context(host_root=X).host_root` is X while the home directory resolves elsewhere."""
    _replace_home(monkeypatch=monkeypatch, home=_home_at(home=tmp_path / HOME_UNDER_TEST))
    injected = tmp_path / HOST_ROOT_UNDER_TEST
    assert _bare_context(project=tmp_path, host_root=injected).host_root == injected


def test_the_runs_rung_follows_the_run_id_function(arena: Arena, marked: str) -> None:
    """AC-3.4: the `runs/` rung of `resolve_run_dir` reads `runs/<session_run_id>/`; the state there has no
    `SESSION_ID:` line and the registry no entry, so no other rung can answer."""
    arena.write_state(run_name=marked, text=UNFINISHED_STATE)
    assert lib.resolve_run_dir(base=arena.state_root, session=SID) == (lib.OWNED, arena.runs / marked)


def test_the_broken_fallback_follows_the_run_id_function(arena: Arena, marked: str) -> None:
    """AC-3.4: a registered session without a `state_dir` and without state is BROKEN at `runs/<session_run_id>`."""
    arena.write_registry(text=json.dumps(obj={SID: {ENTRY_SESSION_ID: SID, ENTRY_RUN_ID: RUN8}}))
    assert lib.resolve_run_dir(base=arena.state_root, session=SID) == (lib.BROKEN, arena.runs / marked)


def test_the_counter_file_follows_the_run_id_function(arena: Arena, marked: str) -> None:
    """AC-3.4: `counter_path` names `<name>-<session_run_id>.count`."""
    expected = arena.orch / COUNTERS_LITERAL / f"{COUNTER_NAME}-{marked}.count"
    assert lib.counter_path(base=arena.state_root, name=COUNTER_NAME, session=SID) == expected


def test_a_registered_run_without_a_state_dir_follows_the_run_id_function(arena: Arena, marked: str) -> None:
    """AC-3.4: `live_unparked_runs` finds another session's run without a `state_dir` under
    `runs/<session_run_id>/` and, with no `run_id` in its entry, reports it as `session_run_id`'s answer."""
    arena.write_registry(text=json.dumps(obj={OTHER_SID: {ENTRY_SESSION_ID: OTHER_SID}}))
    arena.write_state(run_name=marked, text=UNFINISHED_STATE)
    assert lib.live_unparked_runs(project_dir=arena.root, session=SID) == (marked,)


def test_session_register_seeds_the_run_id_function_s_answer(arena: Arena, marked: str) -> None:
    """AC-3.4: session-register's run directory, its seeded `RUN_ID: <marker>` and `STATE_DIR: runs/<marker>`, and
    the registry's `run_id` `<marker>` and `state_dir` `runs/<marker>/`."""
    _register_session(arena=arena)
    _assert_seeded_identity(arena=arena, run_id=marked)


def test_the_broken_identity_text_follows_the_run_id_function(arena: Arena, marked: str) -> None:
    """AC-3.4: the `RUN_ID:` line of the issue-loop gate's broken-identity repair text is `RUN_ID: <marker>`."""
    assert _broken_run_id_lines(run_dir=arena.runs / marked) == [f"{SEEDED_RUN_ID}: {marked}"]


def test_the_session_verdict_self_test_follows_the_run_id_function(tmp_path: Path, marked: str) -> None:
    """AC-3.4: `hooks._selftest_session_verdict`, driven with a recording `spawn`, writes its run under
    `runs/<session_run_id>/`."""
    project = tmp_path / "project"
    spawn = RecordingSpawn()
    results: List[Tuple[str, bool, str]] = []
    hooks._selftest_session_verdict(results=results, project=project, tmp=str(tmp_path), spawn=spawn)
    runs = project / CONFIG_DIR_LITERAL / AGENT_STATE_LITERAL / lib.ORCHESTRATOR_DIRNAME / RUNS_LITERAL
    assert sorted(path.name for path in runs.iterdir()) == [marked]
    assert (runs / marked / lib.RESUME_FILENAME).is_file()
    assert spawn.events == [STOP_EVENT, STOP_EVENT]


def test_the_run_id_and_the_seeded_identity_are_today_s(arena: Arena) -> None:
    """UB-5: unreplaced, the run directory, the counter file, the registry entry, the seeded lines and the
    broken-identity text carry the session id's first eight characters, as today."""
    _register_session(arena=arena)
    _assert_seeded_identity(arena=arena, run_id=RUN8)
    assert lib.resolve_run_dir(base=arena.state_root, session=SID) == (lib.OWNED, arena.runs / RUN8)
    expected_counter = arena.orch / COUNTERS_LITERAL / f"{COUNTER_NAME}-{RUN8}.count"
    assert lib.counter_path(base=arena.state_root, name=COUNTER_NAME, session=SID) == expected_counter
    assert _broken_run_id_lines(run_dir=arena.runs / RUN8) == [f"{SEEDED_RUN_ID}: {RUN8}"]


def _module_tree(filename: str) -> ast.Module:
    return ast.parse(source=(HOOKS_DIR / filename).read_text(encoding="utf-8"), filename=filename)


def _top_level(tree: ast.Module, name: str) -> Union[ast.FunctionDef, ast.ClassDef]:
    """The one top-level function or class of `tree` named `name`."""
    found = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == name]
    assert len(found) == 1, f"one top-level definition named {name}: {len(found)}"
    return found[0]


def _bound_is_run_id_length(node: ast.Subscript) -> bool:
    bound = node.slice.upper if isinstance(node.slice, ast.Slice) else None
    return isinstance(bound, ast.Constant) and bound.value == RUN_ID_LENGTH


def _run_id_slices(scope: ast.AST, excluded: Iterable[ast.AST]) -> List[str]:
    """Each slice in `scope` whose upper bound is the run id's length, outside the `excluded` subtrees."""
    skipped = {id(node) for root in excluded for node in ast.walk(node=root)}
    return [
        f"line {node.lineno}: {ast.unparse(ast_obj=node)}"
        for node in ast.walk(node=scope)
        if isinstance(node, ast.Subscript) and _bound_is_run_id_length(node=node) and id(node) not in skipped
    ]


def _docstring_ids(tree: ast.AST) -> Set[int]:
    """The docstring constants of `tree`, as `test_framework_follow.claude_literals` finds them, the module's too."""
    docstrings: Set[int] = set()
    for node in ast.walk(node=tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                docstrings.add(id(first.value))
    return docstrings


def _pinned_literals(tree: ast.Module, scope: ast.AST) -> List[str]:
    """Each string constant in `scope` whose value equals a pinned literal, docstrings aside."""
    docstrings = _docstring_ids(tree=tree)
    return [
        f"line {node.lineno}: {node.value!r}"
        for node in ast.walk(node=scope)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value in PINNED_LITERALS
        and id(node) not in docstrings
    ]


@pytest.mark.parametrize(argnames="filename, definition, excluded", argvalues=SLICE_SITES)
def test_no_site_slices_a_session_id_itself(
    filename: str, definition: Optional[str], excluded: Tuple[str, ...]
) -> None:
    """AC-3.4 (source pin): no slice with upper bound 8 in hooklib.py outside `session_run_id`, in
    `gate_session_register.run`, `gate_issue_loop._broken_message`, the two self-tests or supervisor.py."""
    tree = _module_tree(filename=filename)
    scope: ast.AST = tree if definition is None else _top_level(tree=tree, name=definition)
    skipped = [_top_level(tree=tree, name=name) for name in excluded]
    found = _run_id_slices(scope=scope, excluded=skipped)
    assert found == [], f"{filename} {definition or ''} slices a session id itself: {found}"


@pytest.mark.parametrize(argnames="filename, definition", argvalues=LITERAL_SITES)
def test_no_agent_state_literal_in_the_self_tests_or_the_supervisor(filename: str, definition: Optional[str]) -> None:
    """AC-3.5 (source pin): no string constant equal to "agent-state" or ".resume-requests" in the two self-tests or
    supervisor.py; they take both directories from hooklib."""
    tree = _module_tree(filename=filename)
    scope: ast.AST = tree if definition is None else _top_level(tree=tree, name=definition)
    found = _pinned_literals(tree=tree, scope=scope)
    assert found == [], f"{filename} {definition or ''} spells an agent-state directory itself: {found}"


@pytest.mark.parametrize(argnames="filename, definition", argvalues=KEPT_SLICE_SITES)
def test_the_sites_kept_out_still_slice_the_session_id(filename: str, definition: str) -> None:
    """UB-10: `hooks._degraded_stop` and the run the issue-loop brake's text names go on slicing the session id."""
    tree = _module_tree(filename=filename)
    found = _run_id_slices(scope=_top_level(tree=tree, name=definition), excluded=())
    assert found != [], f"{filename} {definition} no longer slices the session id itself"


def test_the_host_root_reads_no_environment_variable() -> None:
    """AC-3.1 (environment pin): `default_host_root`, `host_root_or_none` and `Context.host_root` exist, and none of
    them names `environ`, `getenv` or `putenv`."""
    tree = _module_tree(filename=HOOKLIB_FILE)
    context = _top_level(tree=tree, name="Context")
    properties: List[ast.AST] = [
        node for node in context.body if isinstance(node, ast.FunctionDef) and node.name == "host_root"
    ]
    assert properties != [], "Context defines host_root"
    scopes: Dict[str, List[ast.AST]] = {
        "default_host_root": [_top_level(tree=tree, name="default_host_root")],
        "host_root_or_none": [_top_level(tree=tree, name="host_root_or_none")],
        "Context.host_root": properties,
    }
    for label, roots in scopes.items():
        nodes = [node for root in roots for node in ast.walk(node=root)]
        names = {node.id for node in nodes if isinstance(node, ast.Name)}
        attributes = {node.attr for node in nodes if isinstance(node, ast.Attribute)}
        used = sorted((names | attributes) & ENVIRONMENT_NAMES)
        assert used == [], f"{label} names {used}"


# ==========================================================================================================
# #104 — the ownership check, the PARKED rule and release_kind (design D2, D3, D4)
# ==========================================================================================================

KEEPER_ID = "keeper-7f3a"
OTHER_KEEPER_ID = "keeper-0c41"
FLEET_PROJECT_DIRNAME = "project"
ELSEWHERE_DIRNAME = "elsewhere"
EMPTY_HOST_ROOT_DIRNAME = "empty-host-root"
#: A field neither fleet file defines: ignored, so it changes no decision (design D2).
EXTRA_FIELD = "started_at"
EXTRA_VALUE = "2026-12-30T11:00:00Z"
#: The beat, in whole seconds so its `HEARTBEAT_FORMAT` stamp reads back as the same instant.
BEAT = dt.datetime(year=2026, month=12, day=30, hour=12, minute=0, second=0, tzinfo=dt.timezone.utc)
BEAT_AT = BEAT.strftime(lib.HEARTBEAT_FORMAT)
BEAT_SECONDS = BEAT.timestamp()
STALE_SECONDS = lib.FLEET_HEARTBEAT_STALE_SECONDS
#: Beats so far from any clock that the default `now` finds them stale, one either way.
ANCIENT_BEAT_AT = "2000-01-01T00:00:00Z"
FUTURE_BEAT_AT = "2100-01-01T00:00:00Z"
NUL = "\x00"
NOT_JSON = "{not json"
NESTED_PAST_THE_RECURSION_LIMIT = "[" * 100_000
NOT_UTF8 = b"\xff\xfe{\x00"
NON_STRING_FIELD = 7
#: The run fields of the P-UB2 pools and the release rows, written as literals.
STATUS_NOT_STARTED = "NOT_STARTED"
STATUS_IN_PROGRESS = "IN_PROGRESS"
STATUS_COMPLETED = "COMPLETED"
PHASE_DONE = "DONE"
PHASE_HANDED_OFF = "HANDED_OFF"
PHASE_QUEUED = "QUEUED"
PHASE_PARKED = "PARKED"
PHASE_FIX = "FIX"
AWAITING_NONE = "none"
AWAITING_TOKEN = "waiting"
AWAITING_REASON = "waiting on the production credential for the smoke test"
MODE_SINGLE_ISSUE = "SINGLE_ISSUE"
MODE_FLEET_LITERAL = "SINGLE_ISSUE_FLEET"
MODE_NUMBERED = "SINGLE_ISSUE_574"
MODE_LOOP = "ISSUE_LOOP"
MODE_UNSET_WORD = "unset"
PARKED_ON_CI = "ci 1"
PARKED_ON_NONE = "none"
PARITY_STATUSES = (STATUS_NOT_STARTED, STATUS_IN_PROGRESS, STATUS_COMPLETED, "")
PARITY_PHASES = (PHASE_DONE, PHASE_HANDED_OFF, PHASE_QUEUED, PHASE_PARKED, PHASE_FIX, "")
PARITY_AWAITING = (AWAITING_NONE, AWAITING_TOKEN, AWAITING_REASON)
#: MODE unset: the empty value (no MODE line) and the placeholder word `unset`, both.
PARITY_MODES = (MODE_SINGLE_ISSUE, MODE_FLEET_LITERAL, MODE_NUMBERED, MODE_LOOP, "", MODE_UNSET_WORD)
PARITY_PARKED_ON = (PARKED_ON_CI, PARKED_ON_NONE)
#: The AC-2.2 product: the words of the fleet mode, each separator, each padding (left, right).
FLEET_MODE_WORDS = ("single", "issue", "fleet")
MODE_SEPARATORS = ("_", "-")
MODE_PADDINGS = (("", ""), ("  ", ""), ("", "\t"), (" \t", "  "))
NEAR_MISS_SUFFIXES = ("", "_574", "_FLEET_2", "FLEET", "_FLEE")


def _alternating_case(text: str) -> str:
    """`text` with its characters upper, lower, upper, ... by position."""
    return "".join(char.upper() if index % 2 == 0 else char.lower() for index, char in enumerate(text))


MODE_CASES: Tuple[Callable[[str], str], ...] = (str.lower, str.upper, _alternating_case)


def _write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=text, encoding="utf-8")


def _edited(
    fields: Dict[str, object], changes: Optional[Dict[str, object]], dropped: Iterable[str]
) -> Dict[str, object]:
    """`fields` with `changes` applied and the `dropped` fields removed."""
    edited = dict(fields)
    edited.update(changes or {})
    for name in dropped:
        del edited[name]
    return edited


class FleetHost:
    """The fleet arena of design § Testing Strategy under `root`: a host root holding a keeper heartbeat of KEEPER_ID
    stamped `beat_at` and SID's ownership record for `root / "project"`, and the arguments `ownership()` passes
    `fleet_ownership`, each the valid one until an edit replaces it. Seeded through the hooklib path functions."""

    def __init__(self, root: Path, beat_at: str = BEAT_AT, now: Optional[float] = BEAT_SECONDS) -> None:
        self.root = root
        self.host_root = root / HOST_ROOT_UNDER_TEST
        self.project = root / FLEET_PROJECT_DIRNAME
        self.project.mkdir(parents=True)
        self.record = lib.fleet_record_path(host_root=self.host_root, session=SID)
        self.heartbeat = lib.fleet_heartbeat_path(host_root=self.host_root)
        self.beat_at = beat_at
        self.call_host_root: Optional[Path] = self.host_root
        self.call_project: Optional[Path] = self.project
        self.call_session = SID
        self.now = now
        self.write_record()
        self.write_heartbeat()

    def record_fields(self, session: str = SID) -> Dict[str, object]:
        return {
            lib.FLEET_FIELD_SESSION_ID: session,
            lib.FLEET_FIELD_PROJECT: str(self.project),
            lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID,
        }

    def heartbeat_fields(self) -> Dict[str, object]:
        return {lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID, lib.FLEET_FIELD_BEAT_AT: self.beat_at}

    def write_record(self, changes: Optional[Dict[str, object]] = None, dropped: Iterable[str] = ()) -> None:
        record = _edited(fields=self.record_fields(), changes=changes, dropped=dropped)
        _write_file(path=self.record, text=json.dumps(obj=record))

    def write_record_text(self, text: str) -> None:
        _write_file(path=self.record, text=text)

    def write_record_bytes(self, data: bytes) -> None:
        self.record.write_bytes(data=data)

    def write_record_as_array(self) -> None:
        _write_file(path=self.record, text=json.dumps(obj=list(self.record_fields().values())))

    def remove_record(self) -> None:
        self.record.unlink()

    def make_record_a_directory(self) -> None:
        self.record.unlink()
        self.record.mkdir()

    def write_record_of(self, session: str) -> None:
        """A valid ownership record of `session`, at `session`'s path."""
        path = lib.fleet_record_path(host_root=self.host_root, session=session)
        _write_file(path=path, text=json.dumps(obj=self.record_fields(session=session)))

    def write_heartbeat(self, changes: Optional[Dict[str, object]] = None, dropped: Iterable[str] = ()) -> None:
        heartbeat = _edited(fields=self.heartbeat_fields(), changes=changes, dropped=dropped)
        _write_file(path=self.heartbeat, text=json.dumps(obj=heartbeat))

    def write_heartbeat_text(self, text: str) -> None:
        _write_file(path=self.heartbeat, text=text)

    def write_heartbeat_as_array(self) -> None:
        _write_file(path=self.heartbeat, text=json.dumps(obj=list(self.heartbeat_fields().values())))

    def remove_heartbeat(self) -> None:
        self.heartbeat.unlink()

    def make_heartbeat_a_directory(self) -> None:
        self.heartbeat.unlink()
        self.heartbeat.mkdir()

    def drop_host_root(self) -> None:
        self.call_host_root = None

    def use_host_root(self, host_root: Path) -> None:
        self.call_host_root = host_root

    def drop_project(self) -> None:
        self.call_project = None

    def use_session(self, session: str) -> None:
        self.call_session = session

    def use_now(self, now: float) -> None:
        self.now = now

    def ownership(self) -> lib.FleetOwnership:
        return lib.fleet_ownership(
            host_root=self.call_host_root, session=self.call_session, project_dir=self.call_project, now=self.now
        )


def _owned() -> lib.FleetOwnership:
    return lib.FleetOwnership(owned=True, reason=lib.OWNERSHIP_OWNED)


def _refused(reason: str) -> lib.FleetOwnership:
    return lib.FleetOwnership(owned=False, reason=reason)


def _fleet_mode_spellings() -> List[str]:
    """SINGLE_ISSUE_FLEET in each case, with each separator at each of its two places, under each padding."""
    first, second, third = FLEET_MODE_WORDS
    return [
        f"{left}{case(first + one + second + two + third)}{right}"
        for case, one, two, (left, right) in itertools.product(
            MODE_CASES, MODE_SEPARATORS, MODE_SEPARATORS, MODE_PADDINGS
        )
    ]


def test_mode_is_fleet_reads_every_spelling_of_the_fleet_mode() -> None:
    """AC-2.2: SINGLE_ISSUE_FLEET in lower, upper and alternating case x `_` or `-` at each separator x unpadded or
    padded with whitespace on either or both sides is the fleet mode — the exhaustive product."""
    spellings = _fleet_mode_spellings()
    assert len(set(spellings)) == len(MODE_CASES) * len(MODE_SEPARATORS) ** 2 * len(MODE_PADDINGS)
    refused = [spelling for spelling in spellings if lib.mode_is_fleet(mode=spelling) is not True]
    assert refused == [], f"spellings of the fleet mode that mode_is_fleet refuses: {refused}"


@pytest.mark.parametrize(
    argnames="mode",
    argvalues=[pytest.param(None, id="None")]
    + [pytest.param(MODE_SINGLE_ISSUE + suffix, id=MODE_SINGLE_ISSUE + suffix) for suffix in NEAR_MISS_SUFFIXES],
)
def test_mode_is_fleet_refuses_a_value_that_only_starts_with_single_issue(mode: Optional[str]) -> None:
    """AC-2.2: SINGLE_ISSUE followed by "", `_574`, `_FLEET_2`, `FLEET` or `_FLEE`, and no MODE at all, is not the
    fleet mode: one exact value, never a prefix."""
    assert lib.mode_is_fleet(mode=mode) is False


@pytest.mark.parametrize(
    argnames="value",
    argvalues=[
        pytest.param("ci 12", id="ci"),
        pytest.param("CI 12", id="ci-upper"),
        pytest.param("ci   12", id="ci-wide"),
        pytest.param("Ci\t12", id="ci-tab"),
        pytest.param("ci 123456", id="ci-long-number"),
        pytest.param("  ci 12  ", id="ci-padded"),
        pytest.param("trunk 7", id="trunk"),
        pytest.param("TRUNK  7", id="trunk-upper-wide"),
        pytest.param("landing #7", id="landing"),
        pytest.param("Landing #7", id="landing-title"),
        pytest.param("LANDING \t #7", id="landing-upper-mixed-space"),
        pytest.param("approval #3", id="approval"),
        pytest.param("APPROVAL   #30", id="approval-upper-wide"),
        pytest.param("answer", id="answer"),
        pytest.param("Answer", id="answer-title"),
        pytest.param(" drain ", id="drain-padded"),
        pytest.param("DRAIN", id="drain-upper"),
    ],
)
def test_parked_on_is_valid_accepts_the_six_forms(value: str) -> None:
    """AC-5.4 (design D3): `ci <n>`, `trunk <n>`, `landing #<n>`, `approval #<n>`, `answer` and `drain`, the word in
    any case, any run of whitespace after it, the whole stripped value."""
    assert lib.parked_on_is_valid(value=value) is True


@pytest.mark.parametrize(
    argnames="value",
    argvalues=[
        pytest.param(None, id="None"),
        pytest.param("", id="empty"),
        pytest.param("none", id="none"),
        pytest.param("<run>", id="template"),
        pytest.param("ci <run>", id="ci-template"),
        pytest.param("ci", id="ci-without-number"),
        pytest.param("landing #", id="landing-without-number"),
        pytest.param("landing 12", id="landing-without-hash"),
        pytest.param("waiting for CI", id="prose"),
        pytest.param("ci12", id="ci-without-space"),
        pytest.param("trunk #12", id="trunk-with-hash"),
        pytest.param("ci 12 again", id="ci-trailing-words"),
    ],
)
def test_parked_on_is_valid_refuses_a_placeholder(value: Optional[str]) -> None:
    """AC-5.4 (design D3): every other value is a placeholder PARKED_ON."""
    assert lib.parked_on_is_valid(value=value) is False


@pytest.mark.parametrize(
    argnames="phase, expected",
    argvalues=[
        pytest.param("PARKED", True, id="PARKED"),
        pytest.param(" parked ", True, id="padded-lower"),
        pytest.param("Parked", True, id="Parked"),
        pytest.param("DONE", False, id="DONE"),
        pytest.param("QUEUED", False, id="QUEUED"),
        pytest.param("", False, id="empty"),
        pytest.param(None, False, id="None"),
    ],
)
def test_phase_is_parked_and_the_parked_test_of_live_unparked_runs_agree(phase: Optional[str], expected: bool) -> None:
    """Design D3, UB-6: `phase_is_parked` is PARKED whole value, any case; `_phase_is_parked(fields)` gives the same
    answer as `phase_is_parked(value=fields.get(STATE_PHASE, ""))` for each (None: no Phase field)."""
    fields: Dict[str, str] = {} if phase is None else {lib.STATE_PHASE: phase}
    assert lib.phase_is_parked(value=phase) is expected
    assert lib._phase_is_parked(fields=fields) is expected
    assert lib._phase_is_parked(fields=fields) is lib.phase_is_parked(value=fields.get(lib.STATE_PHASE, ""))


def test_the_staleness_bound_is_twice_the_tick_deadline() -> None:
    """Design D2 (pin): FLEET_HEARTBEAT_STALE_SECONDS is 2 * FLEET_TICK_DEADLINE_SECONDS."""
    assert lib.FLEET_HEARTBEAT_STALE_SECONDS == 2 * lib.FLEET_TICK_DEADLINE_SECONDS


#: One row per check of the D2 table, each a list of edits to the valid arena and the reason expected; a row naming
#: several defects answers the earliest check's reason (the checks run in order).
OWNERSHIP_CASES = [
    pytest.param([lambda fleet: fleet.drop_host_root()], lib.OWNERSHIP_NO_HOST_ROOT, id="1-host-root-none"),
    pytest.param(
        [
            lambda fleet: fleet.drop_host_root(),
            lambda fleet: fleet.drop_project(),
            lambda fleet: fleet.use_session(session=""),
        ],
        lib.OWNERSHIP_NO_HOST_ROOT,
        id="1-before-every-later-check",
    ),
    pytest.param([lambda fleet: fleet.drop_project()], lib.OWNERSHIP_NO_PROJECT, id="2-project-none"),
    pytest.param(
        [lambda fleet: fleet.drop_project(), lambda fleet: fleet.use_session(session="../x")],
        lib.OWNERSHIP_NO_PROJECT,
        id="2-before-the-session",
    ),
    pytest.param([lambda fleet: fleet.use_session(session="")], lib.OWNERSHIP_NO_SESSION, id="3-session-empty"),
    pytest.param([lambda fleet: fleet.use_session(session="../x")], lib.OWNERSHIP_NO_SESSION, id="3-traversal"),
    pytest.param([lambda fleet: fleet.use_session(session="a/b")], lib.OWNERSHIP_NO_SESSION, id="3-separator"),
    pytest.param([lambda fleet: fleet.use_session(session=".x")], lib.OWNERSHIP_NO_SESSION, id="3-leading-dot"),
    pytest.param([lambda fleet: fleet.use_session(session="abc\n")], lib.OWNERSHIP_NO_SESSION, id="3-abc-newline"),
    pytest.param(
        [lambda fleet: fleet.use_session(session=SID + "\n")], lib.OWNERSHIP_NO_SESSION, id="3-own-id-newline"
    ),
    pytest.param(
        [lambda fleet: fleet.use_session(session=""), lambda fleet: fleet.remove_record()],
        lib.OWNERSHIP_NO_SESSION,
        id="3-before-the-record",
    ),
    pytest.param([lambda fleet: fleet.remove_record()], lib.OWNERSHIP_NO_RECORD, id="4-record-absent"),
    pytest.param(
        [lambda fleet: fleet.remove_record(), lambda fleet: fleet.write_record_of(session=OTHER_SID)],
        lib.OWNERSHIP_NO_RECORD,
        id="4-only-another-session-s-record",
    ),
    pytest.param(
        [lambda fleet: fleet.use_host_root(host_root=fleet.root / EMPTY_HOST_ROOT_DIRNAME)],
        lib.OWNERSHIP_NO_RECORD,
        id="4-host-root-absent",
    ),
    pytest.param([lambda fleet: fleet.make_record_a_directory()], lib.OWNERSHIP_NO_RECORD, id="4-record-a-directory"),
    pytest.param(
        [lambda fleet: fleet.remove_record(), lambda fleet: fleet.remove_heartbeat()],
        lib.OWNERSHIP_NO_RECORD,
        id="4-before-the-heartbeat",
    ),
    pytest.param([lambda fleet: fleet.write_record_text(text=NOT_JSON)], lib.OWNERSHIP_MALFORMED, id="5-not-json"),
    pytest.param([lambda fleet: fleet.write_record_text(text="")], lib.OWNERSHIP_MALFORMED, id="5-empty-file"),
    pytest.param([lambda fleet: fleet.write_record_as_array()], lib.OWNERSHIP_MALFORMED, id="5-json-array"),
    pytest.param(
        [lambda fleet: fleet.write_record_text(text=json.dumps(obj=SID))], lib.OWNERSHIP_MALFORMED, id="5-json-string"
    ),
    pytest.param([lambda fleet: fleet.write_record_text(text="null")], lib.OWNERSHIP_MALFORMED, id="5-json-null"),
    pytest.param(
        [lambda fleet: fleet.write_record_text(text=NESTED_PAST_THE_RECURSION_LIMIT)],
        lib.OWNERSHIP_MALFORMED,
        id="5-nested-past-the-recursion-limit",
    ),
    pytest.param([lambda fleet: fleet.write_record_bytes(data=NOT_UTF8)], lib.OWNERSHIP_MALFORMED, id="5-not-utf-8"),
    pytest.param(
        [lambda fleet: fleet.write_record(dropped=(lib.FLEET_FIELD_SESSION_ID,))],
        lib.OWNERSHIP_MALFORMED,
        id="5-session-id-missing",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(dropped=(lib.FLEET_FIELD_PROJECT,))],
        lib.OWNERSHIP_MALFORMED,
        id="5-project-missing",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(dropped=(lib.FLEET_FIELD_KEEPER_ID,))],
        lib.OWNERSHIP_MALFORMED,
        id="5-keeper-id-missing",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_SESSION_ID: ""})],
        lib.OWNERSHIP_MALFORMED,
        id="5-session-id-empty",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_PROJECT: ""})],
        lib.OWNERSHIP_MALFORMED,
        id="5-project-empty",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_KEEPER_ID: ""})],
        lib.OWNERSHIP_MALFORMED,
        id="5-keeper-id-empty",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_SESSION_ID: NON_STRING_FIELD})],
        lib.OWNERSHIP_MALFORMED,
        id="5-session-id-not-a-string",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_PROJECT: [str(fleet.project)]})],
        lib.OWNERSHIP_MALFORMED,
        id="5-project-not-a-string",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_KEEPER_ID: NON_STRING_FIELD})],
        lib.OWNERSHIP_MALFORMED,
        id="5-keeper-id-not-a-string",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record_text(text=NOT_JSON), lambda fleet: fleet.use_now(now=BEAT_SECONDS * 2)],
        lib.OWNERSHIP_MALFORMED,
        id="5-before-the-heartbeat",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_SESSION_ID: OTHER_SID})],
        lib.OWNERSHIP_OTHER_SESSION,
        id="6-another-session",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_SESSION_ID: SID.upper()})],
        lib.OWNERSHIP_OTHER_SESSION,
        id="6-own-id-in-another-case",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_SESSION_ID: SID + " "})],
        lib.OWNERSHIP_OTHER_SESSION,
        id="6-own-id-padded",
    ),
    pytest.param(
        [
            lambda fleet: fleet.write_record(
                changes={lib.FLEET_FIELD_SESSION_ID: OTHER_SID, lib.FLEET_FIELD_PROJECT: FLEET_PROJECT_DIRNAME}
            )
        ],
        lib.OWNERSHIP_OTHER_SESSION,
        id="6-before-the-project",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_PROJECT: FLEET_PROJECT_DIRNAME})],
        lib.OWNERSHIP_OTHER_PROJECT,
        id="7-relative-project",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_PROJECT: str(fleet.root / ELSEWHERE_DIRNAME)})],
        lib.OWNERSHIP_OTHER_PROJECT,
        id="7-another-directory",
    ),
    pytest.param(
        [lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_PROJECT: str(fleet.project) + NUL})],
        lib.OWNERSHIP_OTHER_PROJECT,
        id="7-absolute-project-holding-a-nul",
    ),
    pytest.param(
        [
            lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_PROJECT: FLEET_PROJECT_DIRNAME}),
            lambda fleet: fleet.remove_heartbeat(),
        ],
        lib.OWNERSHIP_OTHER_PROJECT,
        id="7-before-the-heartbeat",
    ),
    pytest.param([lambda fleet: fleet.remove_heartbeat()], lib.OWNERSHIP_NO_HEARTBEAT, id="8-heartbeat-absent"),
    pytest.param(
        [lambda fleet: fleet.write_heartbeat_text(text=NOT_JSON)], lib.OWNERSHIP_NO_HEARTBEAT, id="8-not-json"
    ),
    pytest.param([lambda fleet: fleet.write_heartbeat_as_array()], lib.OWNERSHIP_NO_HEARTBEAT, id="8-json-array"),
    pytest.param(
        [lambda fleet: fleet.make_heartbeat_a_directory()], lib.OWNERSHIP_NO_HEARTBEAT, id="8-heartbeat-a-directory"
    ),
    pytest.param(
        [lambda fleet: fleet.write_heartbeat(dropped=(lib.FLEET_FIELD_KEEPER_ID,))],
        lib.OWNERSHIP_NO_HEARTBEAT,
        id="8-keeper-id-missing",
    ),
    pytest.param(
        [lambda fleet: fleet.write_heartbeat(changes={lib.FLEET_FIELD_KEEPER_ID: ""})],
        lib.OWNERSHIP_NO_HEARTBEAT,
        id="8-keeper-id-empty",
    ),
    pytest.param(
        [lambda fleet: fleet.write_heartbeat(changes={lib.FLEET_FIELD_KEEPER_ID: NON_STRING_FIELD})],
        lib.OWNERSHIP_NO_HEARTBEAT,
        id="8-keeper-id-not-a-string",
    ),
    pytest.param(
        [lambda fleet: fleet.write_heartbeat(dropped=(lib.FLEET_FIELD_BEAT_AT,))],
        lib.OWNERSHIP_NO_HEARTBEAT,
        id="8-beat-at-missing",
    ),
    pytest.param(
        [lambda fleet: fleet.write_heartbeat(changes={lib.FLEET_FIELD_BEAT_AT: "yesterday"})],
        lib.OWNERSHIP_NO_HEARTBEAT,
        id="8-beat-at-unparseable",
    ),
    pytest.param(
        [lambda fleet: fleet.write_heartbeat(changes={lib.FLEET_FIELD_BEAT_AT: "2026-12-30 12:00:00"})],
        lib.OWNERSHIP_NO_HEARTBEAT,
        id="8-beat-at-another-format",
    ),
    pytest.param(
        [lambda fleet: fleet.write_heartbeat(changes={lib.FLEET_FIELD_BEAT_AT: int(BEAT_SECONDS)})],
        lib.OWNERSHIP_NO_HEARTBEAT,
        id="8-beat-at-not-a-string",
    ),
    pytest.param(
        [lambda fleet: fleet.use_now(now=BEAT_SECONDS - (STALE_SECONDS + 1))],
        lib.OWNERSHIP_STALE,
        id="9-past-the-bound-before-the-beat",
    ),
    pytest.param(
        [lambda fleet: fleet.use_now(now=BEAT_SECONDS + (STALE_SECONDS + 1))],
        lib.OWNERSHIP_STALE,
        id="9-past-the-bound-after-the-beat",
    ),
    pytest.param(
        [
            lambda fleet: fleet.use_now(now=BEAT_SECONDS + (STALE_SECONDS + 1)),
            lambda fleet: fleet.write_heartbeat(changes={lib.FLEET_FIELD_KEEPER_ID: OTHER_KEEPER_ID}),
        ],
        lib.OWNERSHIP_STALE,
        id="9-before-the-keeper",
    ),
    pytest.param(
        [lambda fleet: fleet.write_heartbeat(changes={lib.FLEET_FIELD_KEEPER_ID: OTHER_KEEPER_ID})],
        lib.OWNERSHIP_OTHER_KEEPER,
        id="10-another-keeper",
    ),
    pytest.param(
        [lambda fleet: fleet.write_heartbeat(changes={lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID.upper()})],
        lib.OWNERSHIP_OTHER_KEEPER,
        id="10-own-keeper-in-another-case",
    ),
    pytest.param([], lib.OWNERSHIP_OWNED, id="owned"),
    pytest.param(
        [lambda fleet: fleet.use_now(now=BEAT_SECONDS - STALE_SECONDS)],
        lib.OWNERSHIP_OWNED,
        id="owned-at-the-bound-before-the-beat",
    ),
    pytest.param(
        [lambda fleet: fleet.use_now(now=BEAT_SECONDS + STALE_SECONDS)],
        lib.OWNERSHIP_OWNED,
        id="owned-at-the-bound-after-the-beat",
    ),
    pytest.param(
        [
            lambda fleet: fleet.write_record(
                changes={lib.FLEET_FIELD_PROJECT: str(fleet.project / ".." / FLEET_PROJECT_DIRNAME)}
            )
        ],
        lib.OWNERSHIP_OWNED,
        id="owned-project-spelled-through-its-parent",
    ),
    pytest.param(
        [
            lambda fleet: fleet.write_record(changes={EXTRA_FIELD: EXTRA_VALUE}),
            lambda fleet: fleet.write_heartbeat(changes={EXTRA_FIELD: EXTRA_VALUE}),
        ],
        lib.OWNERSHIP_OWNED,
        id="owned-other-fields-ignored",
    ),
]


@pytest.mark.parametrize(argnames="edits, reason", argvalues=OWNERSHIP_CASES)
def test_fleet_ownership_answers_the_first_check_that_fails(
    tmp_path: Path, edits: Sequence[Callable[[FleetHost], None]], reason: str
) -> None:
    """AC-5.1 to AC-5.3 (design D2): one seeded host root per row of the D2 table; the reason is the hooklib constant
    of the first check that fails, `owned` true only when every check holds; `fleet_ownership` never raises."""
    fleet = FleetHost(root=tmp_path)
    for edit in edits:
        edit(fleet)
    answer = fleet.ownership()
    assert answer == lib.FleetOwnership(owned=reason == lib.OWNERSHIP_OWNED, reason=reason)


def test_a_relative_project_is_another_project_where_it_resolves_to_the_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5.1 (design D2 check 7): a relative `project` is refused for being relative, even run from the directory
    against which it resolves to the gates' project directory."""
    fleet = FleetHost(root=tmp_path)
    fleet.write_record(changes={lib.FLEET_FIELD_PROJECT: FLEET_PROJECT_DIRNAME})
    monkeypatch.chdir(path=tmp_path)
    assert Path(FLEET_PROJECT_DIRNAME).resolve() == fleet.project.resolve(), "the relative project names the project"
    assert fleet.ownership() == _refused(reason=lib.OWNERSHIP_OTHER_PROJECT)


def _resolve_refusing(self: Path, strict: bool = False) -> Path:
    """A replacement of `Path.resolve` refusing every path, as `resolve` refuses a NUL character on some
    interpreters."""
    raise ValueError(f"embedded null character in path, refused for the test: {self!r}")


def test_a_project_resolve_refuses_is_another_project(tmp_path: Path) -> None:
    """AC-5.1 (design D2 check 7): with `pathlib.Path.resolve` raising ValueError, the valid arena's reason is
    `other project`; `fleet_ownership` does not raise."""
    fleet = FleetHost(root=tmp_path)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=Path, name="resolve", value=_resolve_refusing)
        answer = fleet.ownership()
    assert answer == _refused(reason=lib.OWNERSHIP_OTHER_PROJECT)


def _is_file_refusing(refused: Callable[[Path], bool]) -> Callable[..., bool]:
    """A replacement of `Path.is_file` raising PermissionError for each path `refused` names, as `Path.is_file`
    propagates a permission error (docs.python.org/3.9/library/pathlib.html, `Path.is_file`); every other path is
    answered as `Path.is_file` answers it."""
    real_is_file = Path.is_file

    def is_file(self: Path, **kwargs: Any) -> bool:
        if refused(self):
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(self))
        return real_is_file(self=self, **kwargs)

    return is_file


def test_a_host_root_is_file_refuses_has_no_record(tmp_path: Path) -> None:
    """AC-2.1 (design D2 check 4): with `Path.is_file` raising PermissionError for every path under the host root,
    the reason is `no record`; `fleet_ownership` does not raise."""
    fleet = FleetHost(root=tmp_path)

    def under_the_host_root(path: Path) -> bool:
        return path == fleet.host_root or fleet.host_root in path.parents

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=Path, name="is_file", value=_is_file_refusing(refused=under_the_host_root))
        answer = fleet.ownership()
    assert answer == _refused(reason=lib.OWNERSHIP_NO_RECORD)


def test_a_heartbeat_is_file_refuses_is_no_heartbeat(tmp_path: Path) -> None:
    """AC-2.1 (design D2 check 8): with `Path.is_file` raising PermissionError only for the heartbeat's path, the
    reason is `no heartbeat`; `fleet_ownership` does not raise."""
    fleet = FleetHost(root=tmp_path)

    def the_heartbeat(path: Path) -> bool:
        return path == fleet.heartbeat

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=Path, name="is_file", value=_is_file_refusing(refused=the_heartbeat))
        answer = fleet.ownership()
    assert answer == _refused(reason=lib.OWNERSHIP_NO_HEARTBEAT)


def test_fleet_ownership_reads_the_clock_when_no_now_is_given(tmp_path: Path) -> None:
    """Design D2: `now` defaults to `time.time()`, so a heartbeat stamped by `utc_stamp` just now is live."""
    fleet = FleetHost(root=tmp_path, beat_at=lib.utc_stamp(), now=None)
    assert fleet.ownership() == _owned()


@pytest.mark.parametrize(
    argnames="beat_at",
    argvalues=[pytest.param(ANCIENT_BEAT_AT, id="ancient"), pytest.param(FUTURE_BEAT_AT, id="future")],
)
def test_a_beat_far_from_the_clock_is_stale_when_no_now_is_given(tmp_path: Path, beat_at: str) -> None:
    """Design D2 check 9 against the default `now`: a beat far before or far after the clock is stale."""
    fleet = FleetHost(root=tmp_path, beat_at=beat_at, now=None)
    assert fleet.ownership() == _refused(reason=lib.OWNERSHIP_STALE)


class OwnershipCall(NamedTuple):
    host_root: Optional[Path]
    session: str
    project_dir: Optional[Path]
    now: Optional[float]


class OwnershipRecorder:
    """A replacement of `hooklib.fleet_ownership` that records each call and answers owned."""

    def __init__(self) -> None:
        self.calls: List[OwnershipCall] = []

    def __call__(
        self, *, host_root: Optional[Path], session: str, project_dir: Optional[Path], now: Optional[float] = None
    ) -> lib.FleetOwnership:
        self.calls.append(OwnershipCall(host_root=host_root, session=session, project_dir=project_dir, now=now))
        return _owned()


def _owned_parked_leg(fleet: FleetHost, phase: str, mode: str, parked_on: str) -> bool:
    return lib.owned_parked_leg(
        phase=phase,
        mode=mode,
        parked_on=parked_on,
        session=fleet.call_session,
        project_dir=fleet.call_project,
        host_root=fleet.call_host_root,
        now=fleet.now,
    )


#: A run whose one failing field test is named in its id.
LEG_FIELD_FAILURES = [
    pytest.param(PHASE_FIX, MODE_FLEET_LITERAL, PARKED_ON_CI, id="phase-not-parked"),
    pytest.param(PHASE_PARKED, MODE_SINGLE_ISSUE, PARKED_ON_CI, id="mode-not-fleet"),
    pytest.param(PHASE_PARKED, MODE_FLEET_LITERAL, PARKED_ON_NONE, id="parked-on-a-placeholder"),
]


def test_owned_parked_leg_holds_for_a_parked_fleet_leg_its_keeper_owns(tmp_path: Path) -> None:
    """Design D3: PARKED, the fleet mode and `ci 1` under a valid seeded host root is an owned parked leg, in any
    spelling the three field tests accept; the same run without its record is not."""
    fleet = FleetHost(root=tmp_path)
    assert _owned_parked_leg(fleet=fleet, phase=PHASE_PARKED, mode=MODE_FLEET_LITERAL, parked_on=PARKED_ON_CI) is True
    assert _owned_parked_leg(fleet=fleet, phase=" parked ", mode="single-issue-fleet", parked_on="CI  1") is True
    fleet.remove_record()
    assert _owned_parked_leg(fleet=fleet, phase=PHASE_PARKED, mode=MODE_FLEET_LITERAL, parked_on=PARKED_ON_CI) is False


@pytest.mark.parametrize(argnames="phase, mode, parked_on", argvalues=LEG_FIELD_FAILURES)
def test_owned_parked_leg_fails_when_one_field_test_fails(
    tmp_path: Path, phase: str, mode: str, parked_on: str
) -> None:
    """Design D3: the valid seeded host root does not make a run an owned parked leg when one field test fails."""
    fleet = FleetHost(root=tmp_path)
    assert _owned_parked_leg(fleet=fleet, phase=phase, mode=mode, parked_on=parked_on) is False


def test_owned_parked_leg_asks_the_ownership_check_once_the_field_tests_hold(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design D3: with the three field tests holding, `owned_parked_leg` asks `fleet_ownership` once, with the run's
    identity, and answers what it says."""
    fleet = FleetHost(root=tmp_path)
    recorder = OwnershipRecorder()
    monkeypatch.setattr(target=lib, name="fleet_ownership", value=recorder)
    assert _owned_parked_leg(fleet=fleet, phase=PHASE_PARKED, mode=MODE_FLEET_LITERAL, parked_on=PARKED_ON_CI) is True
    assert recorder.calls == [
        OwnershipCall(host_root=fleet.host_root, session=SID, project_dir=fleet.project, now=BEAT_SECONDS)
    ]


@pytest.mark.parametrize(argnames="phase, mode, parked_on", argvalues=LEG_FIELD_FAILURES)
def test_a_failing_field_test_never_asks_the_ownership_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, phase: str, mode: str, parked_on: str
) -> None:
    """UB-9 (unit level): with `hooklib.fleet_ownership` replaced by a recorder, a run failing one field test leaves
    the recorder empty, so nothing under the host root is read."""
    fleet = FleetHost(root=tmp_path)
    recorder = OwnershipRecorder()
    monkeypatch.setattr(target=lib, name="fleet_ownership", value=recorder)
    assert _owned_parked_leg(fleet=fleet, phase=phase, mode=mode, parked_on=parked_on) is False
    assert recorder.calls == []


class RunFields(NamedTuple):
    """The run fields `release_kind` and `run_is_released` read."""

    status: str
    phase: str
    awaiting: str = AWAITING_NONE
    mode: str = MODE_SINGLE_ISSUE
    parked_on: str = PARKED_ON_NONE


PARKED_LEG = RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_PARKED, mode=MODE_FLEET_LITERAL, parked_on=PARKED_ON_CI)


def _kind_without_fleet(fields: RunFields) -> Optional[str]:
    return lib.release_kind(status=fields.status, phase=fields.phase, awaiting=fields.awaiting, mode=fields.mode)


def _kind_with_fleet(fields: RunFields, fleet: FleetHost) -> Optional[str]:
    return lib.release_kind(
        status=fields.status,
        phase=fields.phase,
        awaiting=fields.awaiting,
        mode=fields.mode,
        parked_on=fields.parked_on,
        session=fleet.call_session,
        project_dir=fleet.call_project,
        host_root=fleet.call_host_root,
        now=fleet.now,
    )


def _released_without_fleet(fields: RunFields) -> bool:
    return lib.run_is_released(status=fields.status, phase=fields.phase, awaiting=fields.awaiting, mode=fields.mode)


def _released_with_fleet(fields: RunFields, fleet: FleetHost) -> bool:
    return lib.run_is_released(
        status=fields.status,
        phase=fields.phase,
        awaiting=fields.awaiting,
        mode=fields.mode,
        parked_on=fields.parked_on,
        session=fleet.call_session,
        project_dir=fleet.call_project,
        host_root=fleet.call_host_root,
        now=fleet.now,
    )


#: One row per kind, each run holding that kind alone (or none), with the valid arena's fleet arguments.
SINGLE_KINDS = [
    pytest.param(RunFields(status=STATUS_NOT_STARTED, phase=PHASE_FIX), lib.RELEASE_IDLE, id="idle"),
    pytest.param(RunFields(status="", phase=PHASE_FIX), lib.RELEASE_IDLE, id="idle-no-status"),
    pytest.param(
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_FIX, awaiting=AWAITING_REASON),
        lib.RELEASE_ESCALATION,
        id="escalation",
    ),
    pytest.param(RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_DONE), lib.RELEASE_TERMINAL, id="terminal-phase"),
    pytest.param(RunFields(status=STATUS_COMPLETED, phase=PHASE_FIX), lib.RELEASE_TERMINAL, id="terminal-status"),
    pytest.param(RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_HANDED_OFF), lib.RELEASE_HANDOFF, id="handoff"),
    pytest.param(
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_HANDED_OFF, mode=MODE_FLEET_LITERAL),
        lib.RELEASE_HANDOFF,
        id="handoff-in-the-fleet-mode",
    ),
    pytest.param(PARKED_LEG, lib.RELEASE_PARKED, id="parked"),
    pytest.param(RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_FIX), None, id="nothing"),
    pytest.param(
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_HANDED_OFF, mode=MODE_LOOP), None, id="handoff-of-a-loop"
    ),
    pytest.param(
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_QUEUED, mode=MODE_FLEET_LITERAL, parked_on=PARKED_ON_CI),
        None,
        id="queued-in-the-fleet-mode",
    ),
    pytest.param(
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_PARKED, mode=MODE_SINGLE_ISSUE, parked_on=PARKED_ON_CI),
        None,
        id="parked-outside-the-fleet-mode",
    ),
]

#: Each pair of kinds that can hold together: the run holding both, the earlier kind, the same run with the earlier
#: kind removed, and the later kind it then answers. HANDOFF and PARKED never hold together (two Phase values);
#: TERMINAL holds beside HANDOFF or PARKED only through Status (rung 3's `phase_is_terminal(value=status)`).
RELEASE_PAIRS = [
    pytest.param(
        RunFields(status=STATUS_NOT_STARTED, phase=PHASE_FIX, awaiting=AWAITING_REASON),
        lib.RELEASE_IDLE,
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_FIX, awaiting=AWAITING_REASON),
        lib.RELEASE_ESCALATION,
        id="idle-over-escalation",
    ),
    pytest.param(
        RunFields(status=STATUS_NOT_STARTED, phase=PHASE_DONE),
        lib.RELEASE_IDLE,
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_DONE),
        lib.RELEASE_TERMINAL,
        id="idle-over-terminal",
    ),
    pytest.param(
        RunFields(status=STATUS_NOT_STARTED, phase=PHASE_HANDED_OFF),
        lib.RELEASE_IDLE,
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_HANDED_OFF),
        lib.RELEASE_HANDOFF,
        id="idle-over-handoff",
    ),
    pytest.param(
        RunFields(status=STATUS_NOT_STARTED, phase=PHASE_PARKED, mode=MODE_FLEET_LITERAL, parked_on=PARKED_ON_CI),
        lib.RELEASE_IDLE,
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_PARKED, mode=MODE_FLEET_LITERAL, parked_on=PARKED_ON_CI),
        lib.RELEASE_PARKED,
        id="idle-over-parked",
    ),
    pytest.param(
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_DONE, awaiting=AWAITING_REASON),
        lib.RELEASE_ESCALATION,
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_DONE, awaiting=AWAITING_NONE),
        lib.RELEASE_TERMINAL,
        id="escalation-over-terminal",
    ),
    pytest.param(
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_HANDED_OFF, awaiting=AWAITING_REASON),
        lib.RELEASE_ESCALATION,
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_HANDED_OFF, awaiting=AWAITING_NONE),
        lib.RELEASE_HANDOFF,
        id="escalation-over-handoff",
    ),
    pytest.param(
        RunFields(
            status=STATUS_IN_PROGRESS,
            phase=PHASE_PARKED,
            awaiting=AWAITING_REASON,
            mode=MODE_FLEET_LITERAL,
            parked_on=PARKED_ON_CI,
        ),
        lib.RELEASE_ESCALATION,
        RunFields(
            status=STATUS_IN_PROGRESS,
            phase=PHASE_PARKED,
            awaiting=AWAITING_NONE,
            mode=MODE_FLEET_LITERAL,
            parked_on=PARKED_ON_CI,
        ),
        lib.RELEASE_PARKED,
        id="escalation-over-parked",
    ),
    pytest.param(
        RunFields(status=STATUS_COMPLETED, phase=PHASE_HANDED_OFF),
        lib.RELEASE_TERMINAL,
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_HANDED_OFF),
        lib.RELEASE_HANDOFF,
        id="terminal-over-handoff",
    ),
    pytest.param(
        RunFields(status=STATUS_COMPLETED, phase=PHASE_PARKED, mode=MODE_FLEET_LITERAL, parked_on=PARKED_ON_CI),
        lib.RELEASE_TERMINAL,
        RunFields(status=STATUS_IN_PROGRESS, phase=PHASE_PARKED, mode=MODE_FLEET_LITERAL, parked_on=PARKED_ON_CI),
        lib.RELEASE_PARKED,
        id="terminal-over-parked",
    ),
]


@pytest.mark.parametrize(argnames="fields, kind", argvalues=SINGLE_KINDS)
def test_release_kind_names_the_one_release_that_holds(tmp_path: Path, fields: RunFields, kind: Optional[str]) -> None:
    """Design D4: a run holding one release is answered with its RELEASE_* constant, a run holding none with None."""
    assert _kind_with_fleet(fields=fields, fleet=FleetHost(root=tmp_path)) == kind


@pytest.mark.parametrize(argnames="both, earlier, without_earlier, later", argvalues=RELEASE_PAIRS)
def test_release_kind_answers_the_earlier_of_two_kinds_that_hold(
    tmp_path: Path, both: RunFields, earlier: str, without_earlier: RunFields, later: str
) -> None:
    """UB-3 (design D4): where two kinds hold, the earlier in IDLE, ESCALATION, TERMINAL, HANDOFF, PARKED answers;
    the same run without the earlier kind answers the later one, so both did hold."""
    fleet = FleetHost(root=tmp_path)
    assert _kind_with_fleet(fields=both, fleet=fleet) == earlier
    assert _kind_with_fleet(fields=without_earlier, fleet=fleet) == later


def test_release_kind_names_no_parked_release_without_a_record_or_the_fleet_arguments(tmp_path: Path) -> None:
    """Design D4 rung 5: the owned parked leg is RELEASE_PARKED; called without the fleet arguments, and again after
    its record is removed, nothing holds."""
    fleet = FleetHost(root=tmp_path)
    assert _kind_with_fleet(fields=PARKED_LEG, fleet=fleet) == lib.RELEASE_PARKED
    assert _kind_without_fleet(fields=PARKED_LEG) is None
    fleet.remove_record()
    assert _kind_with_fleet(fields=PARKED_LEG, fleet=fleet) is None


def _parity_inputs() -> List[RunFields]:
    """The P-UB2 product of the pools."""
    return [
        RunFields(status=status, phase=phase, awaiting=awaiting, mode=mode, parked_on=parked_on)
        for status, phase, awaiting, mode, parked_on in itertools.product(
            PARITY_STATUSES, PARITY_PHASES, PARITY_AWAITING, PARITY_MODES, PARITY_PARKED_ON
        )
    ]


def _pre_change_released(fields: RunFields) -> bool:
    """The P-UB2 oracle: `run_is_released` before #104 (`git show HEAD:src/hooks/hooklib.py`), written out."""
    return (
        lib.status_is_idle(status=fields.status)
        or lib.is_substantive_escalation(value=fields.awaiting)
        or lib.phase_is_terminal(value=fields.phase)
        or lib.phase_is_terminal(value=fields.status)
        or (lib.phase_is_handoff(value=fields.phase) and lib.mode_is_single_issue(mode=fields.mode))
    )


def _is_owned_parked_input(fields: RunFields) -> bool:
    return fields.phase == PHASE_PARKED and fields.mode == MODE_FLEET_LITERAL and fields.parked_on == PARKED_ON_CI


def _live_fleet(root: Path) -> FleetHost:
    """The valid arena with a heartbeat stamped now, asked with no `now`."""
    return FleetHost(root=root, beat_at=lib.utc_stamp(), now=None)


def test_p_ub2_run_is_released_without_the_fleet_arguments_is_the_pre_change_formula() -> None:
    """UB-2, AC-2.3 (P-UB2, pass 1): over the whole product, `run_is_released(status, phase, awaiting, mode)` is the
    pre-change formula."""
    differing = [
        fields
        for fields in _parity_inputs()
        if _released_without_fleet(fields=fields) != _pre_change_released(fields=fields)
    ]
    assert differing == [], f"run_is_released differs from the pre-change formula for {differing}"


def test_p_ub2_an_owned_record_adds_only_the_owned_parked_leg(tmp_path: Path) -> None:
    """AC-2.3 (P-UB2, pass 2): with the fleet arguments, a valid seeded record and a live heartbeat for every input,
    `run_is_released` is the pre-change formula, or true for Phase PARKED, MODE SINGLE_ISSUE_FLEET and `ci 1`."""
    fleet = _live_fleet(root=tmp_path)
    differing = [
        fields
        for fields in _parity_inputs()
        if _released_with_fleet(fields=fields, fleet=fleet)
        != (_pre_change_released(fields=fields) or _is_owned_parked_input(fields=fields))
    ]
    assert differing == [], f"run_is_released with an owned record differs from the oracle for {differing}"


def test_p_ub2_release_kind_names_a_release_exactly_when_run_is_released(tmp_path: Path) -> None:
    """Design D4 (P-UB2, both passes): `release_kind(...) is not None` equals `run_is_released(...)` for every input,
    without the fleet arguments and with them."""
    fleet = _live_fleet(root=tmp_path)
    without = [
        fields
        for fields in _parity_inputs()
        if (_kind_without_fleet(fields=fields) is not None) != _released_without_fleet(fields=fields)
    ]
    with_fleet = [
        fields
        for fields in _parity_inputs()
        if (_kind_with_fleet(fields=fields, fleet=fleet) is not None)
        != _released_with_fleet(fields=fields, fleet=fleet)
    ]
    assert without == [], f"release_kind and run_is_released disagree without the fleet arguments for {without}"
    assert with_fleet == [], f"release_kind and run_is_released disagree with the fleet arguments for {with_fleet}"


def test_the_fleet_mode_stays_a_single_issue_work_run_and_claiming_mode() -> None:
    """UB-7 (pin): the prefix predicates read SINGLE_ISSUE_FLEET as a single-issue MODE, a work run and a claiming
    MODE."""
    assert lib.FLEET_MODE == MODE_FLEET_LITERAL
    assert lib.mode_is_single_issue(mode=MODE_FLEET_LITERAL) is True
    assert lib.mode_is_work_run(mode=MODE_FLEET_LITERAL) is True
    assert lib.CLAIMING_MODE_RE.match(string=MODE_FLEET_LITERAL) is not None
