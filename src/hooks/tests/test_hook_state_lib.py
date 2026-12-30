"""Unit tests of hooklib.py — the pytest port of tests/test_hook_state_lib.sh (64 assertions).

The bash suite is the SPECIFICATION. Every bash assertion is mirrored here under the bash label. Where a bash
case tested a bash-only construct (`local` word-expansion, `set -u`, awk flags) the INTENT is ported: the
behaviour the construct protected.

Nothing here goes through a gate: the library is called DIRECTLY, exactly as the bash suite did, so a function
that resolves correctly only when a caller happens to hold some global cannot pass by accident.
"""

from __future__ import annotations

import ast
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple, Type, Union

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
    payload = json.dumps({PAYLOAD_SESSION_ID: SID, PAYLOAD_SOURCE: "startup", PAYLOAD_CWD: arena.root.as_posix()})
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
    entry = json.loads(arena.registry.read_text(encoding="utf-8"))[SID]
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


@pytest.mark.parametrize("function_name", SESSION_KEYED_PATHS)
@pytest.mark.parametrize("session", INVALID_SESSION_IDS)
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


@pytest.mark.parametrize("error_type", [RuntimeError, KeyError], ids=["RuntimeError", "KeyError"])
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
    arena.write_registry(text=json.dumps({SID: {ENTRY_SESSION_ID: SID, ENTRY_RUN_ID: RUN8}}))
    assert lib.resolve_run_dir(base=arena.state_root, session=SID) == (lib.BROKEN, arena.runs / marked)


def test_the_counter_file_follows_the_run_id_function(arena: Arena, marked: str) -> None:
    """AC-3.4: `counter_path` names `<name>-<session_run_id>.count`."""
    expected = arena.orch / COUNTERS_LITERAL / f"{COUNTER_NAME}-{marked}.count"
    assert lib.counter_path(base=arena.state_root, name=COUNTER_NAME, session=SID) == expected


def test_a_registered_run_without_a_state_dir_follows_the_run_id_function(arena: Arena, marked: str) -> None:
    """AC-3.4: `live_unparked_runs` finds another session's run without a `state_dir` under
    `runs/<session_run_id>/` and, with no `run_id` in its entry, reports it as `session_run_id`'s answer."""
    arena.write_registry(text=json.dumps({OTHER_SID: {ENTRY_SESSION_ID: OTHER_SID}}))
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
    skipped = {id(node) for root in excluded for node in ast.walk(root)}
    return [
        f"line {node.lineno}: {ast.unparse(node)}"
        for node in ast.walk(scope)
        if isinstance(node, ast.Subscript) and _bound_is_run_id_length(node=node) and id(node) not in skipped
    ]


def _docstring_ids(tree: ast.AST) -> Set[int]:
    """The docstring constants of `tree`, as `test_framework_follow.claude_literals` finds them, the module's too."""
    docstrings: Set[int] = set()
    for node in ast.walk(tree):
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
        for node in ast.walk(scope)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value in PINNED_LITERALS
        and id(node) not in docstrings
    ]


@pytest.mark.parametrize("filename, definition, excluded", SLICE_SITES)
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


@pytest.mark.parametrize("filename, definition", LITERAL_SITES)
def test_no_agent_state_literal_in_the_self_tests_or_the_supervisor(filename: str, definition: Optional[str]) -> None:
    """AC-3.5 (source pin): no string constant equal to "agent-state" or ".resume-requests" in the two self-tests or
    supervisor.py; they take both directories from hooklib."""
    tree = _module_tree(filename=filename)
    scope: ast.AST = tree if definition is None else _top_level(tree=tree, name=definition)
    found = _pinned_literals(tree=tree, scope=scope)
    assert found == [], f"{filename} {definition or ''} spells an agent-state directory itself: {found}"


@pytest.mark.parametrize("filename, definition", KEPT_SLICE_SITES)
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
        nodes = [node for root in roots for node in ast.walk(root)]
        names = {node.id for node in nodes if isinstance(node, ast.Name)}
        attributes = {node.attr for node in nodes if isinstance(node, ast.Attribute)}
        used = sorted((names | attributes) & ENVIRONMENT_NAMES)
        assert used == [], f"{label} names {used}"
