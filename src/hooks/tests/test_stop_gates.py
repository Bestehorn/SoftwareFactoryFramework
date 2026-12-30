"""pytest port of test_stop_gates.sh — the Stop gates against synthetic payloads.

Every case asserts an EXIT CODE, because that is the whole contract: 0 = allow the turn to end, 2 = block.
A case that "looks right" but returns 0 where it must return 2 is the exact class of defect these gates were
found to have, so the assertions are the point and the prose is not.

The bash suite is the SPECIFICATION: each test carries its bash label in the docstring. Where the bash ran one
gate SCRIPT and asserted its exit code, this port calls that gate's `run(ctx)` directly and asserts
`Decision.exit_code`. All state lives in a per-test `tmp_path` arena; the real checkout is never touched, and
`environ={}` keeps the real CLAUDE_PROJECT_DIR out of every gate.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import pytest

import gate_issue_loop
import gate_spec_stop
import hooklib as lib

HOOKS_DIR = Path(__file__).resolve().parent.parent
SID = "abcd1234-1111-2222-3333-444455556666"
RUN8 = "abcd1234"
NO_SID_PAYLOAD = '{"cwd":"/x","hook_event_name":"Stop"}'


def contract_version_text() -> str:
    """First line of the real CONTRACT_VERSION with all whitespace removed — what the bash `ack` computed with
    `head -1 | tr -d` of CR, LF and spaces, so the ack file name the test writes is the one the gate computes."""
    first = (HOOKS_DIR / "CONTRACT_VERSION").read_text(encoding="utf-8").splitlines()[0]
    return "".join(first.split())


class Arena:
    """A scratch project tree: `.claude/agent-state/issue-work-orchestrator/registry.json` plus a copy of the
    real CONTRACT_VERSION under `.claude/hooks/`, exactly as the bash `reset_arena` built it."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.orch = root / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME
        self.reset()

    def reset(self) -> None:
        shutil.rmtree(self.root / ".claude", ignore_errors=True)
        self.orch.mkdir(parents=True)
        (self.root / ".claude" / "hooks").mkdir(parents=True)
        (self.orch / "registry.json").write_text("{}", encoding="utf-8")
        shutil.copy(
            HOOKS_DIR / "CONTRACT_VERSION",
            self.root / ".claude" / "hooks" / "CONTRACT_VERSION",
        )

    def register(self, state_dir: str) -> None:
        entry = {SID: {"session_id": SID, "run_id": RUN8, "state_dir": state_dir}}
        (self.orch / "registry.json").write_text(json.dumps(entry), encoding="utf-8")

    def seed_state(self, run: str, status: str, phase: str, awaiting: str, remain: str) -> None:
        run_dir = self.orch / "runs" / run
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / lib.RESUME_FILENAME).write_text(
            "# Resume state\n"
            f"SESSION_ID: {SID}\n"
            f"RUN_ID: {RUN8}\n"
            f"Status: {status}\n"
            f"Phase: {phase}\n"
            "CURRENT_ISSUE: 999\n"
            f"AWAITING_USER: {awaiting}\n"
            f"WORKABLE_ISSUES_REMAIN: {remain}\n",
            encoding="utf-8",
        )

    def seed_workflow(self, run: str, phase: str, spec: str) -> None:
        run_dir = self.orch / "runs" / run
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / lib.STATE_FILENAME).write_text(
            f"# Workflow state\nSESSION_ID: {SID}\nCURRENT_SPEC: {spec}\nPhase: {phase}\nStatus: IN_PROGRESS\n",
            encoding="utf-8",
        )

    def ack(self, run: str) -> None:
        ack = self.orch / "runs" / run / f"contract-ack-{contract_version_text()}"
        ack.write_text("test ack\n", encoding="utf-8")

    def set_counter(self, name: str, value: str) -> None:
        counters = self.orch / ".stop-gate-counters"
        counters.mkdir(parents=True, exist_ok=True)
        (counters / f"{name}-{RUN8}.count").write_text(value, encoding="utf-8")

    def spec_dir(self, name: str = "demo") -> Path:
        return self.root / ".claude" / "specs" / name

    def payload(self) -> str:
        return json.dumps({"session_id": SID, "cwd": self.root.as_posix(), "hook_event_name": "Stop"})

    def ctx(
        self,
        payload: Optional[str] = None,
        environ: Optional[Dict[str, str]] = None,
        *,
        host_root: Optional[Path] = None,
    ) -> lib.Context:
        return lib.Context(
            payload=lib.Payload.parse(text=self.payload() if payload is None else payload),
            environ={} if environ is None else environ,
            hooks_dir=HOOKS_DIR,
            cwd=self.root,
            host_root=host_root,
        )

    def loop(self, payload: Optional[str] = None) -> lib.Decision:
        return gate_issue_loop.run(self.ctx(payload))

    def spec(self, payload: Optional[str] = None) -> lib.Decision:
        return gate_spec_stop.run(self.ctx(payload))


@pytest.fixture
def arena(tmp_path: Path) -> Arena:
    return Arena(tmp_path / "arena")


# =========================================================================================================
# issue-loop-gate — the PRIMARY brake
# =========================================================================================================


def test_loop_no_session_id_allows(arena: Arena) -> None:
    """no session_id in payload -> allow (cannot attribute)"""
    assert arena.loop(NO_SID_PAYLOAD).exit_code == 0


def test_loop_unregistered_session_allows(arena: Arena) -> None:
    """unregistered session (plain chat) -> allow"""
    assert arena.loop().exit_code == 0


def test_loop_registered_but_state_missing_blocks(arena: Arena) -> None:
    """REGISTERED but state file MISSING -> BLOCK (was the 189-session hole)"""
    arena.register(f"runs/{RUN8}/")
    assert arena.loop().exit_code == 2


def test_loop_contract_not_acknowledged_blocks(arena: Arena) -> None:
    """contract NOT acknowledged -> BLOCK (live-session migration)"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    assert arena.loop().exit_code == 2


def test_loop_acked_not_started_allows(arena: Arena) -> None:
    """acked + Status NOT_STARTED -> allow"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "NOT_STARTED", "NOT_STARTED", "none", "unknown")
    arena.ack(RUN8)
    assert arena.loop().exit_code == 0


def test_loop_acked_terminal_phase_done_allows(arena: Arena) -> None:
    """acked + IN_PROGRESS + terminal Phase DONE -> allow"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "DONE", "none", "no")
    arena.ack(RUN8)
    assert arena.loop().exit_code == 0


def test_loop_acked_awaiting_user_recorded_allows(arena: Arena) -> None:
    """acked + IN_PROGRESS + AWAITING_USER recorded -> allow"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "need a credential", "no")
    arena.ack(RUN8)
    assert arena.loop().exit_code == 0


def test_loop_acked_in_progress_remain_no_blocks(arena: Arena) -> None:
    """acked + IN_PROGRESS + non-terminal + remain=no -> BLOCK (the /work-issue hole)"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.ack(RUN8)
    assert arena.loop().exit_code == 2


def test_loop_acked_in_progress_remain_yes_blocks(arena: Arena) -> None:
    """acked + IN_PROGRESS + non-terminal + remain=yes -> BLOCK"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "yes")
    arena.ack(RUN8)
    assert arena.loop().exit_code == 2


def test_loop_at_block_cap_allows(arena: Arena) -> None:
    """at BLOCK_CAP -> allow (bounded, says work is not done)

    The counter is bumped per block; at the cap the gate allows so a session cannot wedge."""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.ack(RUN8)
    arena.set_counter("loop", "8")
    assert arena.loop().exit_code == 0


def test_loop_state_under_invented_dir_found_by_session_id_blocks(arena: Arena) -> None:
    """state under an invented dir, found by SESSION_ID -> BLOCK not shrug

    Identity recovery: state under an AGENT-INVENTED directory name, discoverable only via SESSION_ID."""
    invented = "run-issue574-20260828T194800Z"
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(invented, "IN_PROGRESS", "FIX", "none", "no")
    arena.ack(invented)
    assert arena.loop().exit_code == 2


# =========================================================================================================
# spec-stop-gate — the evidence gate
# =========================================================================================================


def test_spec_no_state_owned_allows(arena: Arena) -> None:
    """no state owned -> allow"""
    assert arena.spec().exit_code == 0


def test_spec_registered_but_no_state_at_all_blocks(arena: Arena) -> None:
    """REGISTERED but NO state at all -> BLOCK

    This case must create NO state files. Seeding resume_state.md would make identity OWNED; the BROKEN verdict
    is specifically "the registry declares a run and NOTHING exists"."""
    arena.register(f"runs/{RUN8}/")
    assert arena.spec().exit_code == 2


def test_spec_owns_resume_state_but_no_workflow_state_blocks(arena: Arena) -> None:
    """owns resume_state but NO workflow_state -> BLOCK

    An OWNED run with no workflow_state.md is the BROKEN condition one file down, not "no spec workflow here":
    session-register seeds BOTH files, so its absence means it was deleted or the seeding failed."""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    assert arena.spec().exit_code == 2


def test_spec_phase_design_allows(arena: Arena) -> None:
    """phase DESIGN (outside IMPLEMENT/VERIFY) -> allow"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.seed_workflow(RUN8, "DESIGN", ".claude/specs/demo")
    assert arena.spec().exit_code == 0


def test_spec_implement_with_tasks_absent_blocks(arena: Arena) -> None:
    """phase IMPLEMENT + tasks.md ABSENT -> BLOCK (was allow)"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.seed_workflow(RUN8, "IMPLEMENT", ".claude/specs/demo")
    arena.spec_dir().mkdir(parents=True)
    assert arena.spec().exit_code == 2


def test_spec_checked_task_without_capture_blocks(arena: Arena) -> None:
    """checked task with NO evidence capture -> BLOCK"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.seed_workflow(RUN8, "IMPLEMENT", ".claude/specs/demo")
    arena.spec_dir().mkdir(parents=True)
    (arena.spec_dir() / "tasks.md").write_text("- [x] 1 do the thing\n", encoding="utf-8")
    assert arena.spec().exit_code == 2


def test_spec_checked_task_with_green_capture_allows(arena: Arena) -> None:
    """checked task WITH a green capture -> allow"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.seed_workflow(RUN8, "IMPLEMENT", ".claude/specs/demo")
    green = arena.spec_dir() / "evidence" / "green"
    green.mkdir(parents=True)
    (arena.spec_dir() / "tasks.md").write_text("- [x] 1 do the thing\n", encoding="utf-8")
    (green / "1.txt").write_text("5 passed in 1.0s\n", encoding="utf-8")
    assert arena.spec().exit_code == 0


def test_spec_green_capture_containing_skip_blocks(arena: Arena) -> None:
    """green capture containing a SKIP -> BLOCK (vacuous green)"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.seed_workflow(RUN8, "IMPLEMENT", ".claude/specs/demo")
    green = arena.spec_dir() / "evidence" / "green"
    green.mkdir(parents=True)
    (arena.spec_dir() / "tasks.md").write_text("- [x] 1 do the thing\n", encoding="utf-8")
    (green / "1.txt").write_text("4 passed, 1 skipped in 1.0s\n", encoding="utf-8")
    assert arena.spec().exit_code == 2


def test_spec_parent_heading_needs_no_capture_allows(arena: Arena) -> None:
    """parent heading needs no capture of its own -> allow"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.seed_workflow(RUN8, "IMPLEMENT", ".claude/specs/demo")
    green = arena.spec_dir() / "evidence" / "green"
    green.mkdir(parents=True)
    (arena.spec_dir() / "tasks.md").write_text("- [x] 0 parent heading\n- [x] 0.1 subtask\n", encoding="utf-8")
    (green / "0.1.txt").write_text("5 passed\n", encoding="utf-8")
    assert arena.spec().exit_code == 0


def test_spec_wave_capture_naming_both_tasks_allows(arena: Arena) -> None:
    """wave capture naming both checked tasks -> allow

    WAVE captures: concurrently implemented tasks share ONE test run, so one capture proves several tasks.
    The `# tasks:` header names them."""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.seed_workflow(RUN8, "IMPLEMENT", ".claude/specs/demo")
    green = arena.spec_dir() / "evidence" / "green"
    green.mkdir(parents=True)
    (arena.spec_dir() / "tasks.md").write_text("- [x] 1.1 TEST: parser\n- [x] 1.2 IMPL: parser\n", encoding="utf-8")
    (green / "wave-1.txt").write_text("# tasks: 1.1 1.2\n7 passed in 1.3s\n", encoding="utf-8")
    assert arena.spec().exit_code == 0


def test_spec_checked_task_no_wave_capture_names_blocks(arena: Arena) -> None:
    """checked task no wave capture names -> BLOCK"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.seed_workflow(RUN8, "IMPLEMENT", ".claude/specs/demo")
    green = arena.spec_dir() / "evidence" / "green"
    green.mkdir(parents=True)
    (arena.spec_dir() / "tasks.md").write_text(
        "- [x] 1.1 TEST: parser\n- [x] 1.2 IMPL: parser\n- [x] 2.1 IMPL: writer\n",
        encoding="utf-8",
    )
    (green / "wave-1.txt").write_text("# tasks: 1.1 1.2\n7 passed in 1.3s\n", encoding="utf-8")
    assert arena.spec().exit_code == 2


def test_spec_wave_header_1_1_does_not_cover_task_1_10_blocks(arena: Arena) -> None:
    """wave header '1.1' does NOT cover task '1.10' -> BLOCK"""
    arena.register(f"runs/{RUN8}/")
    arena.seed_state(RUN8, "IN_PROGRESS", "FIX", "none", "no")
    arena.seed_workflow(RUN8, "IMPLEMENT", ".claude/specs/demo")
    green = arena.spec_dir() / "evidence" / "green"
    green.mkdir(parents=True)
    (arena.spec_dir() / "tasks.md").write_text("- [x] 1.10 IMPL: tenth\n", encoding="utf-8")
    (green / "wave-1.txt").write_text("# tasks: 1.1\n7 passed in 1.3s\n", encoding="utf-8")
    assert arena.spec().exit_code == 2


# =========================================================================================================
# A PARKED FLEET LEG its live keeper owns (#104 design D4, D5) — both gates, called directly
# =========================================================================================================
# The fleet arena of design § Testing Strategy: a registered run whose resume_state.md records a parked fleet leg,
# its contract acknowledgement, and a host root under `tmp_path` holding a live keeper heartbeat and this session's
# ownership record for this project. Every row passes that host root to the context, except the unresolvable-root
# rows, which pass none and make `Path.home` raise, so no row reads or writes the real home directory. Each row first
# pins, through `hooklib.fleet_ownership`, that its arena is owned or fails for exactly the cause it names.

FLEET_ISSUE = "104"
FLEET_MODE_VALUE = "SINGLE_ISSUE_FLEET"
PHASE_PARKED = "PARKED"
PHASE_QUEUED = "QUEUED"
PHASE_IMPLEMENT = "IMPLEMENT"
PARKED_ON_CI = "ci 123"
#: AC-2.1's field causes: two MODE values that are not the fleet mode, and two PARKED_ON values that are placeholders.
SINGLE_ISSUE_MODE_VALUE = "SINGLE_ISSUE"
SINGLE_ISSUE_574_MODE_VALUE = "SINGLE_ISSUE_574"
PARKED_ON_NONE = "none"
PARKED_ON_CI_PLACEHOLDER = "ci <run>"
SPEC_VALUE = ".claude/specs/demo"
KEEPER_ID = "keeper-7f3a"
OTHER_KEEPER_ID = "keeper-0c41"
OTHER_SID = "ffff9999-1111-2222-3333-444455556666"
HOST_ROOT_DIRNAME = "host-root"
OTHER_PROJECT_DIRNAME = "other-project"
NOT_JSON = "{not json"
#: A minute past the staleness bound, so the beat is stale however long the row takes.
STALE_AGE_SECONDS = lib.FLEET_HEARTBEAT_STALE_SECONDS + 60
#: The brake's refusal of an unfinished run (`gate_issue_loop._brake_message`).
BRAKE_REFUSAL = "records itself as UNFINISHED"
#: The issue-loop gate's entry for a release it could not verify through the wrapper (`checked_release`,
#: `checked_landing`): the arena has no wrapper, so any `check-handoff` or `check-landed` attempt logs it.
NO_VERDICT = "NO_VERDICT"
#: The decision log (`hooklib.decision_log`): one file per day under the orchestrator state, tab-separated columns.
DECISION_LOG_DIRNAME = ".hook-decisions"
DECISION_LOG_GLOB = "*.log"
DECISION_LOG_SEPARATOR = "\t"
DECISION_LOG_HOOK_COLUMN = 1
DECISION_LOG_DECISION_COLUMN = 2
#: The spec-stop shapes of AC-1.3: the workflow state at IMPLEMENT with no tasks.md, and no workflow state at all.
SPEC_IMPLEMENT_WITHOUT_TASKS = "implement-without-tasks"
SPEC_WITHOUT_WORKFLOW_STATE = "without-workflow-state"
SPEC_SHAPES = (SPEC_IMPLEMENT_WITHOUT_TASKS, SPEC_WITHOUT_WORKFLOW_STATE)


def _write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=text, encoding="utf-8")


def _stale_beat_at() -> str:
    """A beat STALE_AGE_SECONDS before now, in `HEARTBEAT_FORMAT`."""
    beat = dt.datetime.now(tz=dt.timezone.utc) - dt.timedelta(seconds=STALE_AGE_SECONDS)
    return beat.strftime(lib.HEARTBEAT_FORMAT)


def _home_unresolvable() -> Path:
    """A replacement of `Path.home` raising RuntimeError, as `Path.home` does when no home can be resolved."""
    raise RuntimeError("no home directory under test")


class FleetArena(Arena):
    """Arena's project tree, plus the fleet arena of design § Testing Strategy: a registered run whose
    resume_state.md records `Status: IN_PROGRESS`, `AWAITING_USER: none`, `CURRENT_ISSUE: 104`, and the MODE, Phase
    and PARKED_ON given (`SINGLE_ISSUE_FLEET`, PARKED and `ci 123` by default), its contract acknowledgement, and
    under `host_root` a live heartbeat of KEEPER_ID and SID's ownership record for the project directory as
    `Context.project_dir` reads it. The fleet files are seeded through the hooklib path functions."""

    def __init__(self, root: Path, host_root: Path) -> None:
        super().__init__(root=root)
        self.host_root = host_root
        #: the payload's cwd, `environ` being empty: the directory the gates compare the record's `project` with
        self.project = self.ctx().project_dir
        self.other_project = root.parent / OTHER_PROJECT_DIRNAME
        self.other_project.mkdir(parents=True, exist_ok=True)
        self.record = lib.fleet_record_path(host_root=host_root, session=SID)
        self.heartbeat = lib.fleet_heartbeat_path(host_root=host_root)

    def seed_leg(self, phase: str = PHASE_PARKED, mode: str = FLEET_MODE_VALUE, parked_on: str = PARKED_ON_CI) -> None:
        """The registered run at `phase`, in `mode`, parked on `parked_on`, its contract acknowledged."""
        self.register(state_dir=f"runs/{RUN8}/")
        _write_file(
            path=self.orch / "runs" / RUN8 / lib.RESUME_FILENAME,
            text=(
                "# Resume state\n"
                f"SESSION_ID: {SID}\n"
                f"RUN_ID: {RUN8}\n"
                "Status: IN_PROGRESS\n"
                "AWAITING_USER: none\n"
                f"CURRENT_ISSUE: {FLEET_ISSUE}\n"
                f"MODE: {mode}\n"
                f"Phase: {phase}\n"
                f"PARKED_ON: {parked_on}\n"
            ),
        )
        self.ack(run=RUN8)

    def seed_spec(self, shape: str) -> None:
        """The spec-stop shape: a workflow state at IMPLEMENT naming a spec directory with no tasks.md, or none."""
        if shape == SPEC_IMPLEMENT_WITHOUT_TASKS:
            self.seed_workflow(run=RUN8, phase=PHASE_IMPLEMENT, spec=SPEC_VALUE)
            self.spec_dir().mkdir(parents=True)

    def record_fields(self, session: str = SID) -> Dict[str, str]:
        return {
            lib.FLEET_FIELD_SESSION_ID: session,
            lib.FLEET_FIELD_PROJECT: str(self.project),
            lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID,
        }

    def write_record(self, changes: Optional[Dict[str, str]] = None) -> None:
        fields = self.record_fields()
        fields.update(changes or {})
        _write_file(path=self.record, text=json.dumps(obj=fields))

    def write_record_text(self, text: str) -> None:
        _write_file(path=self.record, text=text)

    def remove_record(self) -> None:
        self.record.unlink()

    def move_record_to(self, session: str) -> None:
        """No record for SID while `session`'s valid record exists (design D2: a foreign session is check 4)."""
        self.remove_record()
        _write_file(
            path=lib.fleet_record_path(host_root=self.host_root, session=session),
            text=json.dumps(obj=self.record_fields(session=session)),
        )

    def write_heartbeat(self, changes: Optional[Dict[str, str]] = None) -> None:
        fields = {lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID, lib.FLEET_FIELD_BEAT_AT: lib.utc_stamp()}
        fields.update(changes or {})
        _write_file(path=self.heartbeat, text=json.dumps(obj=fields))

    def remove_heartbeat(self) -> None:
        self.heartbeat.unlink()

    def seed_host(self) -> None:
        """A live heartbeat and SID's valid ownership record."""
        self.write_heartbeat()
        self.write_record()

    def ownership_reason(self) -> str:
        """`fleet_ownership`'s reason for this arena's host root, session and project."""
        return lib.fleet_ownership(host_root=self.host_root, session=SID, project_dir=self.project).reason

    def loop_on_host(self) -> lib.Decision:
        """The issue-loop gate with this arena's host root injected."""
        return gate_issue_loop.run(ctx=self.ctx(host_root=self.host_root))

    def spec_on_host(self) -> lib.Decision:
        """The spec-stop gate with this arena's host root injected."""
        return gate_spec_stop.run(ctx=self.ctx(host_root=self.host_root))

    def loop_decisions(self) -> List[str]:
        """The decision column of every decision-log line the issue-loop gate wrote."""
        decisions: List[str] = []
        for log in sorted((self.orch / DECISION_LOG_DIRNAME).glob(pattern=DECISION_LOG_GLOB)):
            for line in log.read_text(encoding="utf-8").splitlines():
                cells = line.split(sep=DECISION_LOG_SEPARATOR)
                if (
                    len(cells) > DECISION_LOG_DECISION_COLUMN
                    and cells[DECISION_LOG_HOOK_COLUMN] == gate_issue_loop.HOOK
                ):
                    decisions.append(cells[DECISION_LOG_DECISION_COLUMN])
        return decisions


#: The not-owned causes of design D2, each keyed by the reason `fleet_ownership` answers for it: one edit of the
#: fleet arena's host root. `no record` is SID's record absent while another session's valid record exists.
NOT_OWNED_CAUSES: Dict[str, Callable[[FleetArena], None]] = {
    lib.OWNERSHIP_MALFORMED: lambda fleet: fleet.write_record_text(text=NOT_JSON),
    lib.OWNERSHIP_OTHER_SESSION: lambda fleet: fleet.write_record(changes={lib.FLEET_FIELD_SESSION_ID: OTHER_SID}),
    lib.OWNERSHIP_OTHER_PROJECT: lambda fleet: fleet.write_record(
        changes={lib.FLEET_FIELD_PROJECT: str(fleet.other_project)}
    ),
    lib.OWNERSHIP_NO_HEARTBEAT: lambda fleet: fleet.remove_heartbeat(),
    lib.OWNERSHIP_STALE: lambda fleet: fleet.write_heartbeat(changes={lib.FLEET_FIELD_BEAT_AT: _stale_beat_at()}),
    lib.OWNERSHIP_OTHER_KEEPER: lambda fleet: fleet.write_heartbeat(
        changes={lib.FLEET_FIELD_KEEPER_ID: OTHER_KEEPER_ID}
    ),
    lib.OWNERSHIP_NO_RECORD: lambda fleet: fleet.move_record_to(session=OTHER_SID),
}
#: AC-2.1's field causes, keyed by row id: the leg's MODE and PARKED_ON, one of them replaced by a MODE that is not the
#: fleet mode or a PARKED_ON that is a placeholder. The host root stays valid, so `fleet_ownership` answers owned.
FIELD_CAUSES: Dict[str, Tuple[str, str]] = {
    "single-issue-mode": (SINGLE_ISSUE_MODE_VALUE, PARKED_ON_CI),
    "single-issue-574-mode": (SINGLE_ISSUE_574_MODE_VALUE, PARKED_ON_CI),
    "parked-on-none": (FLEET_MODE_VALUE, PARKED_ON_NONE),
    "parked-on-ci-placeholder": (FLEET_MODE_VALUE, PARKED_ON_CI_PLACEHOLDER),
}


@pytest.fixture
def fleet(tmp_path: Path) -> FleetArena:
    return FleetArena(root=tmp_path / "arena", host_root=tmp_path / HOST_ROOT_DIRNAME)


def _seed_not_owned(fleet: FleetArena, cause: str) -> None:
    """The fleet arena with its host root edited for `cause`, pinned to fail ownership for exactly that reason."""
    fleet.seed_host()
    NOT_OWNED_CAUSES[cause](fleet)
    assert fleet.ownership_reason() == cause, "the arena fails ownership for the cause the row names"


def test_loop_fleet_owned_parked_leg_allows(fleet: FleetArena) -> None:
    """AC-1.1: a parked fleet leg its live keeper owns -> allow, with no stderr and no NO_VERDICT line in the
    decision log (the PARKED release calls no wrapper verb)"""
    fleet.seed_leg()
    fleet.seed_host()
    assert fleet.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's leg is owned"
    decision = fleet.loop_on_host()
    assert decision.exit_code == 0, decision.stderr
    assert decision.stderr == ""
    decisions = fleet.loop_decisions()
    assert decisions, "the gate logged its decision"
    assert NO_VERDICT not in decisions, decisions


def test_loop_fleet_parked_leg_without_record_blocks(fleet: FleetArena) -> None:
    """AC-1.1: the owned parked leg's record-less twin -> BLOCK with the brake's refusal"""
    fleet.seed_leg()
    fleet.seed_host()
    fleet.remove_record()
    assert fleet.ownership_reason() == lib.OWNERSHIP_NO_RECORD
    decision = fleet.loop_on_host()
    assert decision.exit_code == 2
    assert BRAKE_REFUSAL in decision.stderr, decision.stderr


@pytest.mark.parametrize(argnames="cause", argvalues=list(NOT_OWNED_CAUSES))
def test_loop_fleet_not_owned_parked_leg_blocks(fleet: FleetArena, cause: str) -> None:
    """AC-2.1: a parked fleet leg no live keeper owns, one cause per row -> BLOCK with the brake's refusal"""
    fleet.seed_leg()
    _seed_not_owned(fleet=fleet, cause=cause)
    decision = fleet.loop_on_host()
    assert decision.exit_code == 2
    assert BRAKE_REFUSAL in decision.stderr, decision.stderr


@pytest.mark.parametrize(argnames=("mode", "parked_on"), argvalues=list(FIELD_CAUSES.values()), ids=list(FIELD_CAUSES))
def test_loop_fleet_parked_leg_outside_the_fleet_rule_blocks(fleet: FleetArena, mode: str, parked_on: str) -> None:
    """AC-2.1: a parked leg whose MODE is not the fleet mode or whose PARKED_ON is a placeholder, one cause per row,
    under a valid record and a live keeper -> BLOCK with the brake's refusal (the owned leg's row is the control)"""
    fleet.seed_leg(mode=mode, parked_on=parked_on)
    fleet.seed_host()
    assert fleet.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's record is valid"
    decision = fleet.loop_on_host()
    assert decision.exit_code == 2
    assert BRAKE_REFUSAL in decision.stderr, decision.stderr


def test_loop_fleet_queued_with_valid_record_blocks(fleet: FleetArena) -> None:
    """UB-4: `Phase: QUEUED` in the fleet mode, under a valid record and a live keeper -> BLOCK (QUEUED stays a
    non-release)"""
    fleet.seed_leg(phase=PHASE_QUEUED)
    fleet.seed_host()
    assert fleet.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's record is valid"
    decision = fleet.loop_on_host()
    assert decision.exit_code == 2
    assert BRAKE_REFUSAL in decision.stderr, decision.stderr


def test_loop_fleet_unresolvable_host_root_blocks(fleet: FleetArena, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.1: no host root given and `Path.home` raising -> the context has no host root, and the parked leg the
    seeded root would own -> BLOCK with the brake's refusal"""
    fleet.seed_leg()
    fleet.seed_host()
    assert fleet.ownership_reason() == lib.OWNERSHIP_OWNED, "the seeded root would own the leg"
    monkeypatch.setattr(target=Path, name="home", value=staticmethod(_home_unresolvable))
    ctx = fleet.ctx()
    decision = gate_issue_loop.run(ctx=ctx)
    assert ctx.host_root is None
    assert decision.exit_code == 2
    assert BRAKE_REFUSAL in decision.stderr, decision.stderr


@pytest.mark.parametrize(argnames="shape", argvalues=SPEC_SHAPES)
def test_spec_fleet_owned_parked_leg_allows(fleet: FleetArena, shape: str) -> None:
    """AC-1.3: a parked fleet leg its live keeper owns, at `Phase: IMPLEMENT` with no tasks.md and with no
    workflow state at all -> allow"""
    fleet.seed_leg()
    fleet.seed_spec(shape=shape)
    fleet.seed_host()
    assert fleet.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's leg is owned"
    decision = fleet.spec_on_host()
    assert decision.exit_code == 0, decision.stderr


@pytest.mark.parametrize(argnames="shape", argvalues=SPEC_SHAPES)
def test_spec_fleet_parked_leg_without_record_blocks(fleet: FleetArena, shape: str) -> None:
    """AC-1.3: the owned parked leg's record-less twin, in each shape -> BLOCK"""
    fleet.seed_leg()
    fleet.seed_spec(shape=shape)
    fleet.seed_host()
    fleet.remove_record()
    assert fleet.ownership_reason() == lib.OWNERSHIP_NO_RECORD
    assert fleet.spec_on_host().exit_code == 2


@pytest.mark.parametrize(argnames="cause", argvalues=list(NOT_OWNED_CAUSES))
@pytest.mark.parametrize(argnames="shape", argvalues=SPEC_SHAPES)
def test_spec_fleet_not_owned_parked_leg_blocks(fleet: FleetArena, shape: str, cause: str) -> None:
    """AC-2.1: a parked fleet leg no live keeper owns, one cause per row, in each shape -> BLOCK"""
    fleet.seed_leg()
    fleet.seed_spec(shape=shape)
    _seed_not_owned(fleet=fleet, cause=cause)
    assert fleet.spec_on_host().exit_code == 2


@pytest.mark.parametrize(argnames=("mode", "parked_on"), argvalues=list(FIELD_CAUSES.values()), ids=list(FIELD_CAUSES))
@pytest.mark.parametrize(argnames="shape", argvalues=SPEC_SHAPES)
def test_spec_fleet_parked_leg_outside_the_fleet_rule_blocks(
    fleet: FleetArena, shape: str, mode: str, parked_on: str
) -> None:
    """AC-2.1: a parked leg whose MODE is not the fleet mode or whose PARKED_ON is a placeholder, one cause per row,
    in each shape, under a valid record and a live keeper -> BLOCK (the owned leg's row is the control)"""
    fleet.seed_leg(mode=mode, parked_on=parked_on)
    fleet.seed_spec(shape=shape)
    fleet.seed_host()
    assert fleet.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's record is valid"
    assert fleet.spec_on_host().exit_code == 2


@pytest.mark.parametrize(argnames="shape", argvalues=SPEC_SHAPES)
def test_spec_fleet_unresolvable_host_root_blocks(
    fleet: FleetArena, shape: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.1: no host root given and `Path.home` raising -> the context has no host root, and the parked leg the
    seeded root would own, in each shape -> BLOCK"""
    fleet.seed_leg()
    fleet.seed_spec(shape=shape)
    fleet.seed_host()
    assert fleet.ownership_reason() == lib.OWNERSHIP_OWNED, "the seeded root would own the leg"
    monkeypatch.setattr(target=Path, name="home", value=staticmethod(_home_unresolvable))
    ctx = fleet.ctx()
    decision = gate_spec_stop.run(ctx=ctx)
    assert ctx.host_root is None
    assert decision.exit_code == 2


# =========================================================================================================
# issue-loop-gate — FRAMEWORK FRESHNESS handshake (a fetched trunk carries a newer framework)
# =========================================================================================================
# A git fixture: the checkout's CONTRACT_VERSION is OLD while refs/remotes/origin/main carries a NEWER one —
# the state of every clone on a machine nobody has pulled on after the framework revision merged.

OLD_FRAMEWORK = "2000.01.01-contract-1"
NEW_FRAMEWORK = "9999.12.31-contract-9"


class Freshness:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.orch = root / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME
        self.run_dir = self.orch / "runs" / RUN8

    def git(self, *args: str) -> None:
        # `core.hooksPath` points at an EMPTY directory: a machine-wide hook (measured: a corporate commit
        # scanner installed through the system git config) must not run against this throwaway fixture — it
        # stalled the `commit` for the full 60 s timeout, and nothing under test depends on git hooks.
        subprocess.run(
            [
                "git",
                "-C",
                str(self.root),
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@t",
                "-c",
                "commit.gpgsign=false",
                "-c",
                f"core.hooksPath={self.no_hooks.as_posix()}",
                *args,
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        )

    def build(self) -> None:
        self.root.mkdir(parents=True)
        self.no_hooks = self.root.parent / "no-hooks"
        self.no_hooks.mkdir()
        try:
            self.git("init", "-q", "-b", "main", ".")
        except subprocess.CalledProcessError:
            self.git("init", "-q", ".")
            self.git("checkout", "-q", "-b", "main")
        hooks = self.root / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        (hooks / "CONTRACT_VERSION").write_text(OLD_FRAMEWORK + "\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "checkout")
        (hooks / "CONTRACT_VERSION").write_text(NEW_FRAMEWORK + "\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "trunk")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")  # stands in for a fetch: the tracking ref is read
        self.git("reset", "-q", "--hard", "HEAD~1")  # the checkout stays on the OLD framework
        self.git("remote", "add", "origin", str(self.root))  # the scan walks `git remote`; a name is all it needs
        self.run_dir.mkdir(parents=True)
        (self.orch / "registry.json").write_text(
            json.dumps({SID: {"session_id": SID, "run_id": RUN8, "state_dir": f"runs/{RUN8}/"}}),
            encoding="utf-8",
        )
        (self.run_dir / lib.RESUME_FILENAME).write_text(
            f"SESSION_ID: {SID}\nRUN_ID: {RUN8}\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 999\n"
            "AWAITING_USER: none\nWORKABLE_ISSUES_REMAIN: yes\n",
            encoding="utf-8",
        )
        # the contract handshake is done
        (self.run_dir / f"contract-ack-{OLD_FRAMEWORK}").write_text("test ack\n", encoding="utf-8")

    def run(self) -> lib.Decision:
        payload = json.dumps({"session_id": SID, "cwd": self.root.as_posix(), "hook_event_name": "Stop"})
        ctx = lib.Context(lib.Payload.parse(payload), environ={}, hooks_dir=HOOKS_DIR, cwd=self.root)
        return gate_issue_loop.run(ctx)


@pytest.fixture
def fw(tmp_path: Path) -> Freshness:
    # git is a prerequisite of the framework, so its absence is a FAILURE of this suite, never a skip (projects
    # forbid skips as a dodge, and a skipped freshness suite would hide an unarmed handshake).
    assert shutil.which("git") is not None, "git must be on PATH: the freshness handshake reads tracking refs"
    fixture = Freshness(tmp_path / "fw")
    fixture.build()
    return fixture


def test_freshness_stale_framework_not_yet_told_blocks(fw: Freshness) -> None:
    """stale framework, not yet told -> BLOCK; the refusal names the trunk's framework version, gives the
    sanctioned fast-forward, and names the ack file to create"""
    decision = fw.run()
    assert decision.exit_code == 2
    assert f"FRAMEWORK REVISION {NEW_FRAMEWORK}" in decision.stderr, "the refusal names the trunk's framework version"
    assert "merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/origin/main" in decision.stderr, (
        "the refusal gives the sanctioned fast-forward"
    )
    assert f"framework-ack-{NEW_FRAMEWORK}" in decision.stderr, "the refusal names the ack file to create"


def test_freshness_told_once_falls_through_to_the_brake(fw: Freshness) -> None:
    """told once -> falls through to the brake on unfinished work -> BLOCK; a run already told is NOT told
    again; the brake, not the handshake, refuses the acked run"""
    fw.run()  # the first refusal delivers the notice
    (fw.run_dir / f"framework-ack-{NEW_FRAMEWORK}").write_text("ack\n", encoding="utf-8")
    decision = fw.run()
    assert decision.exit_code == 2
    assert "FRAMEWORK REVISION" not in decision.stderr, "a run already told is NOT told again"
    assert "records itself as UNFINISHED" in decision.stderr, "the brake, not the handshake, refuses the acked run"


def test_freshness_trunk_at_checkout_version_is_not_stale(fw: Freshness) -> None:
    """trunk at the checkout's own version -> no freshness refusal"""
    fw.git("update-ref", "refs/remotes/origin/main", "HEAD")  # trunk == checkout: nothing is stale
    for ack in fw.run_dir.glob("framework-ack-*"):
        ack.unlink()
    decision = fw.run()
    assert "FRAMEWORK REVISION" not in decision.stderr


def test_freshness_cache_spares_git_while_the_refs_are_unchanged(fw: Freshness, monkeypatch) -> None:
    """the cached check spawns git once per change of the tracking refs, not once per turn-end: a second
    call with the same refs makes NO git call and returns the same answer; a moved ref misses the cache"""
    calls: list = []
    real_git = lib._git  # noqa: SLF001 — counting the library's own helper

    def counting(args, cwd, stdin=None, timeout=10.0):
        calls.append(args[0])
        return real_git(args, cwd, stdin=stdin, timeout=timeout)

    monkeypatch.setattr(lib, "_git", counting)
    first = lib.framework_stale_cached(fw.root, OLD_FRAMEWORK, lib.CLAUDE, cache_dir=fw.orch)
    assert first is not None and first[1] == NEW_FRAMEWORK, "the uncached answer is the stale trunk"
    assert calls, "the first call reaches git"
    seen = len(calls)
    second = lib.framework_stale_cached(fw.root, OLD_FRAMEWORK, lib.CLAUDE, cache_dir=fw.orch)
    assert second == first, "the cached answer equals the fresh one"
    assert len(calls) == seen, "a second call with unchanged refs spawns no git at all"
    assert (fw.orch / lib.FRAMEWORK_STALE_CACHE).is_file(), "the cache lives beside the decision log"
    fw.git("update-ref", "refs/remotes/origin/main", "HEAD")  # a fetch moved the trunk to the checkout's version
    third = lib.framework_stale_cached(fw.root, OLD_FRAMEWORK, lib.CLAUDE, cache_dir=fw.orch)
    assert third is None, "a moved ref is seen immediately"
    assert len(calls) > seen, "the miss reached git again"
    other_version = lib.framework_stale_cached(fw.root, NEW_FRAMEWORK, lib.CLAUDE, cache_dir=fw.orch)
    assert other_version is None, "a different local version is a different key, not a stale hit"


def test_freshness_cache_is_bypassed_outside_a_checkout_root(tmp_path: Path) -> None:
    """no `.git` at the project dir -> no fingerprint -> the plain check runs and no cache file is written"""
    plain = tmp_path / "plain"
    plain.mkdir()
    assert lib.refs_fingerprint(plain) is None
    assert lib.framework_stale_cached(plain, OLD_FRAMEWORK, lib.CLAUDE, cache_dir=tmp_path / "cache") is None
    assert not (tmp_path / "cache" / lib.FRAMEWORK_STALE_CACHE).exists()


# =========================================================================================================
# FAIL-CLOSED on a broken library (both gates)
# =========================================================================================================
# The bash ran each gate script with a PARTIAL library (truncated before its last function) and with NO library,
# and required exit 2 from each. In Python one interpreter (`hooks.py stop`) runs both Stop gates, so one spawn
# covers both: a copy of the hooks directory whose hooklib.py is truncated before `def selftest` (or missing)
# must make `python hooks.py stop` exit 2 — spawned exactly as the harness spawns it, with the payload on stdin.


def _hooks_copy(tmp_path: Path) -> Path:
    copy = tmp_path / "hooks-copy"
    copy.mkdir()
    for source in HOOKS_DIR.glob("*.py"):
        shutil.copy(source, copy / source.name)
    shutil.copy(HOOKS_DIR / "CONTRACT_VERSION", copy / "CONTRACT_VERSION")
    return copy


def _spawn_stop(copy: Path, arena: Arena) -> subprocess.CompletedProcess:
    # The spawned interpreter reads os.environ: keep the real project dir, cap and any PYTHONPATH out of it.
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("PYTHONPATH", lib.CLAUDE.project_dir_env, lib.CLAUDE.block_cap_env)
    }
    return subprocess.run(
        [sys.executable, str(copy / "hooks.py"), "stop"],
        input=arena.payload(),
        capture_output=True,
        text=True,
        cwd=str(arena.root),
        env=env,
        timeout=120,
        check=False,
    )


def test_fail_closed_control_healthy_copy_allows(arena: Arena, tmp_path: Path) -> None:
    """control (not in the bash suite): with an INTACT library the same spawn against an unregistered arena
    allows, so the two refusals below can only come from the broken library"""
    completed = _spawn_stop(_hooks_copy(tmp_path), arena)
    assert completed.returncode == 0, completed.stderr


def test_fail_closed_partial_library_blocks(arena: Arena, tmp_path: Path) -> None:
    """issue-loop-gate / spec-stop-gate with a PARTIAL library -> BLOCK (fail closed)"""
    copy = _hooks_copy(tmp_path)
    library = copy / "hooklib.py"
    text = library.read_text(encoding="utf-8")
    library.write_text(text[: text.index("def selftest")], encoding="utf-8")  # deliberately truncated: no selftest
    completed = _spawn_stop(copy, arena)
    assert completed.returncode == 2, f"exit {completed.returncode}; stderr: {completed.stderr[-400:]}"
    # Not in the bash suite: the exit 2 must be the gate's refusal naming the broken library, not the
    # interpreter's own exit 2 for a script it could not open.
    assert "hooklib" in completed.stderr, completed.stderr[-400:]


def test_fail_closed_missing_library_blocks(arena: Arena, tmp_path: Path) -> None:
    """issue-loop-gate / spec-stop-gate with NO library at all -> BLOCK (fail closed)"""
    copy = _hooks_copy(tmp_path)
    (copy / "hooklib.py").unlink()
    completed = _spawn_stop(copy, arena)
    assert completed.returncode == 2, f"exit {completed.returncode}; stderr: {completed.stderr[-400:]}"
    assert "hooklib" in completed.stderr, completed.stderr[-400:]
