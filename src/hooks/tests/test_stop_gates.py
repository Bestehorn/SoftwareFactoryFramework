"""pytest port of test_stop_gates.sh — the Stop gates against synthetic payloads.

Every case asserts an EXIT CODE, because that is the whole contract: 0 = allow the turn to end, 2 = block.
A case that "looks right" but returns 0 where it must return 2 is the exact class of defect these gates were
found to have, so the assertions are the point and the prose is not.

The bash suite is the SPECIFICATION: each test carries its bash label in the docstring. Where the bash ran one
gate SCRIPT and asserted its exit code, this port calls that gate's `run(ctx)` directly and asserts
`Decision.exit_code`. All state lives in a per-test `tmp_path` arena; the real checkout is never touched, and
`environ={}` keeps the real CLAUDE_PROJECT_DIR out of every gate.

The framework-root rows (issue #174, design D11) are not in the bash suite: under a root record a relative
CURRENT_SPEC is judged under the framework root first, and under Kiro, as without a record, under the project.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import itertools
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterator, List, Optional, Tuple

import pytest

import gate_issue_loop
import gate_spec_stop
import hooklib as lib
import hooks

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
DECISION_LOG_DETAIL_COLUMN = 3
#: The spec-stop shapes of AC-1.3: the workflow state at IMPLEMENT with no tasks.md, and no workflow state at all.
SPEC_IMPLEMENT_WITHOUT_TASKS = "implement-without-tasks"
SPEC_WITHOUT_WORKFLOW_STATE = "without-workflow-state"
SPEC_SHAPES = (SPEC_IMPLEMENT_WITHOUT_TASKS, SPEC_WITHOUT_WORKFLOW_STATE)
#: The branch and the PR the fleet arena's run records (#106 design § Testing Strategy).
FLEET_BRANCH = "issue-104-fleet-parked-release"
FLEET_PR = "1540"


def _write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=text, encoding="utf-8")


def _loop_decisions(orch: Path) -> List[str]:
    """The decision column of every decision-log line the issue-loop gate wrote under the orchestrator state `orch`."""
    decisions: List[str] = []
    for log in sorted((orch / DECISION_LOG_DIRNAME).glob(pattern=DECISION_LOG_GLOB)):
        for line in log.read_text(encoding="utf-8").splitlines():
            cells = line.split(sep=DECISION_LOG_SEPARATOR)
            if len(cells) > DECISION_LOG_DECISION_COLUMN and cells[DECISION_LOG_HOOK_COLUMN] == gate_issue_loop.HOOK:
                decisions.append(cells[DECISION_LOG_DECISION_COLUMN])
    return decisions


def _loop_details(orch: Path, decision: str) -> List[str]:
    """The detail column of every decision-log line the issue-loop gate wrote under `orch` with `decision`."""
    details: List[str] = []
    for log in sorted((orch / DECISION_LOG_DIRNAME).glob(pattern=DECISION_LOG_GLOB)):
        for line in log.read_text(encoding="utf-8").splitlines():
            cells = line.split(sep=DECISION_LOG_SEPARATOR, maxsplit=DECISION_LOG_DETAIL_COLUMN)
            if (
                len(cells) > DECISION_LOG_DETAIL_COLUMN
                and cells[DECISION_LOG_HOOK_COLUMN] == gate_issue_loop.HOOK
                and cells[DECISION_LOG_DECISION_COLUMN] == decision
            ):
                details.append(cells[DECISION_LOG_DETAIL_COLUMN])
    return details


def _stale_beat_at() -> str:
    """A beat STALE_AGE_SECONDS before now, in `HEARTBEAT_FORMAT`."""
    beat = dt.datetime.now(tz=dt.timezone.utc) - dt.timedelta(seconds=STALE_AGE_SECONDS)
    return beat.strftime(lib.HEARTBEAT_FORMAT)


def _home_unresolvable() -> Path:
    """A replacement of `Path.home` raising RuntimeError, as `Path.home` does when no home can be resolved."""
    raise RuntimeError("no home directory under test")


class FleetArena(Arena):
    """Arena's project tree, plus the fleet arena of design § Testing Strategy: a registered run whose
    resume_state.md records `Status: IN_PROGRESS`, `AWAITING_USER: none`, `CURRENT_ISSUE: 104`, the MODE, Phase
    and PARKED_ON given (`SINGLE_ISSUE_FLEET`, PARKED and `ci 123` by default), `BRANCH: <FLEET_BRANCH>` and
    `PR: 1540` (#106 design § Testing Strategy), its contract acknowledgement, and under `host_root` a live heartbeat
    of KEEPER_ID and SID's ownership record for the project directory as `Context.project_dir` reads it. The fleet
    files are seeded through the hooklib path functions."""

    def __init__(self, root: Path, host_root: Path) -> None:
        super().__init__(root=root)
        self.host_root = host_root
        #: the payload's cwd, `environ` being empty: the directory the gates compare the record's `project` with
        self.project = self.ctx().project_dir
        self.other_project = root.parent / OTHER_PROJECT_DIRNAME
        self.other_project.mkdir(parents=True, exist_ok=True)
        self.record = lib.fleet_record_path(host_root=host_root, session=SID)
        self.heartbeat = lib.fleet_heartbeat_path(host_root=host_root)

    def seed_leg(
        self,
        phase: str = PHASE_PARKED,
        mode: str = FLEET_MODE_VALUE,
        parked_on: str = PARKED_ON_CI,
        *,
        remain: str = "",
        pr: str = FLEET_PR,
        acknowledged: bool = True,
    ) -> None:
        """The registered run at `phase`, in `mode`, parked on `parked_on`, on FLEET_BRANCH with the PR `pr` ("" records
        no PR line) and WORKABLE_ISSUES_REMAIN `remain` ("" records no such line), its contract acknowledged unless
        `acknowledged` is false."""
        self.register(state_dir=f"runs/{RUN8}/")
        text = (
            "# Resume state\n"
            f"SESSION_ID: {SID}\n"
            f"RUN_ID: {RUN8}\n"
            "Status: IN_PROGRESS\n"
            "AWAITING_USER: none\n"
            f"CURRENT_ISSUE: {FLEET_ISSUE}\n"
            f"MODE: {mode}\n"
            f"Phase: {phase}\n"
            f"PARKED_ON: {parked_on}\n"
            f"BRANCH: {FLEET_BRANCH}\n"
        )
        if pr:
            text += f"PR: {pr}\n"
        if remain:
            text += f"WORKABLE_ISSUES_REMAIN: {remain}\n"
        _write_file(path=self.orch / "runs" / RUN8 / lib.RESUME_FILENAME, text=text)
        if acknowledged:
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
        return _loop_decisions(orch=self.orch)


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
# spec-stop-gate under a FRAMEWORK ROOT (issue #174, design D11) — a relative CURRENT_SPEC is judged under the root
# =========================================================================================================
# Not in the bash suite. The rooted arena: Arena's project tree as a target clone whose `.git` directory holds the root
# record in issue #182 design D1's text, naming a framework root beside it (D1 reads `.git` as files; the stop gate
# runs no git). SID's registered run is seeded where the context reads agent state — under the root for Claude Code,
# under the project for Kiro, which never reads the record (#182 design D5, UB-4) — at FIX, its workflow state at
# IMPLEMENT with a RELATIVE CURRENT_SPEC. A spec is one checked task with one capture: passing, or reporting failures
# (red evidence). The process works in an empty directory, so the resolver's last candidate, the value as given, names
# nothing. Without a record every spec-stop row above is today's verdict (UB-3).

ROOT_RECORD_NAME = "framework-root.json"
ROOT_MEMBER = "root"
ROOTED_TARGET_DIRNAME = "target"
FRAMEWORK_ROOT_DIRNAME = "root"
ELSEWHERE_DIRNAME = "elsewhere"
ROOTED_SPEC_SLUG = "s"
ROOTED_TASK_ID = "1.1"
ROOTED_TASKS = f"- [x] {ROOTED_TASK_ID} TEST: the rooted row\n"
PASSING_CAPTURE = "5 passed in 1.0s\n"
FAILING_CAPTURE = "3 failed, 5 passed in 2.1s\n"


class RootedArena(Arena):
    """Arena's project tree as a target clone whose root record names `framework`, and SID's registered run at FIX,
    its workflow state at IMPLEMENT recording the relative spec, where the context reads agent state under `host`."""

    def __init__(self, root: Path, framework: Path, host: lib.Host) -> None:
        super().__init__(root=root)
        self.framework = framework
        self.host = host
        framework.mkdir(parents=True)
        _write_file(
            path=root / ".git" / ROOT_RECORD_NAME, text=json.dumps(obj={ROOT_MEMBER: framework.as_posix()}) + "\n"
        )
        self.state_base = lib.agent_state_dir(directory=root if host == lib.KIRO else framework, host=host)
        self.orch = self.state_base / lib.ORCHESTRATOR_DIRNAME
        self.orch.mkdir(parents=True, exist_ok=True)
        self.spec_value = f"{host.config_dir}/specs/{ROOTED_SPEC_SLUG}"
        self.register(state_dir=f"runs/{RUN8}/")
        self.seed_state(run=RUN8, status="IN_PROGRESS", phase="FIX", awaiting="none", remain="no")
        self.seed_workflow(run=RUN8, phase=PHASE_IMPLEMENT, spec=self.spec_value)

    def seed_rooted_spec(self, *, home: Path, passing: bool) -> Path:
        """The relative spec under `home`: one checked task and its capture, passing or reporting failures."""
        spec_dir = home / self.spec_value
        _write_file(path=spec_dir / "tasks.md", text=ROOTED_TASKS)
        capture = PASSING_CAPTURE if passing else FAILING_CAPTURE
        _write_file(path=spec_dir / "evidence" / "green" / f"{ROOTED_TASK_ID}.txt", text=capture)
        return spec_dir

    def ctx(
        self,
        payload: Optional[str] = None,
        environ: Optional[Dict[str, str]] = None,
        *,
        host_root: Optional[Path] = None,
    ) -> lib.Context:
        return lib.Context(
            payload=lib.Payload.parse(text=self.payload() if payload is None else payload),
            host=self.host,
            environ={} if environ is None else environ,
            hooks_dir=HOOKS_DIR,
            cwd=self.root,
            host_root=host_root,
        )


@pytest.fixture
def elsewhere(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The process's working directory an empty directory: the value as given resolves to nothing there."""
    directory = tmp_path / ELSEWHERE_DIRNAME
    directory.mkdir()
    monkeypatch.chdir(path=directory)
    return directory


def _rooted_arena(*, tmp_path: Path, host: lib.Host) -> RootedArena:
    return RootedArena(root=tmp_path / ROOTED_TARGET_DIRNAME, framework=tmp_path / FRAMEWORK_ROOT_DIRNAME, host=host)


def _same_path(*, found: Path, expected: Path) -> bool:
    return found.resolve() == expected.resolve()


def _assert_rooted(*, rooted: RootedArena) -> None:
    """The arena is as its row needs it: `hooklib.framework_root` reads the record as the framework root, the context
    takes its framework root from it except under Kiro, and resolves SID's run where the arena seeded it."""
    found = lib.framework_root(project_dir=rooted.root)
    assert _same_path(found=found, expected=rooted.framework), f"the record names {rooted.framework}; read: {found}"
    ctx = rooted.ctx()
    reader = rooted.root if rooted.host == lib.KIRO else rooted.framework
    assert _same_path(found=ctx.framework_root, expected=reader), f"framework root {ctx.framework_root}, not {reader}"
    verdict, run_dir = ctx.resolve()
    assert verdict == lib.OWNED, verdict
    assert run_dir is not None and _same_path(found=run_dir, expected=rooted.orch / "runs" / RUN8), run_dir


@pytest.mark.usefixtures("elsewhere")
def test_spec_rooted_relative_spec_is_judged_under_the_root(tmp_path: Path) -> None:
    """AC-2.2, D11: a root record naming a root whose `.claude/specs/s/` holds red evidence, the spec nowhere else,
    and a relative CURRENT_SPEC -> the stop is judged on the root's spec and REFUSED, naming it"""
    rooted = _rooted_arena(tmp_path=tmp_path, host=lib.CLAUDE)
    spec_dir = rooted.seed_rooted_spec(home=rooted.framework, passing=False)
    _assert_rooted(rooted=rooted)
    decision = rooted.spec()
    assert decision.exit_code == 2, decision.stderr
    assert str(spec_dir) in decision.stderr, decision.stderr


@pytest.mark.usefixtures("elsewhere")
@pytest.mark.parametrize(argnames="root_passing", argvalues=(False, True), ids=("root-red", "root-green"))
def test_spec_rooted_spec_in_both_roots_judges_the_roots(tmp_path: Path, root_passing: bool) -> None:
    """AC-2.2, D11: the spec under the root and under the project directory, one red and the other green -> the
    stop gate's verdict is the root's spec's"""
    rooted = _rooted_arena(tmp_path=tmp_path, host=lib.CLAUDE)
    rooted.seed_rooted_spec(home=rooted.framework, passing=root_passing)
    rooted.seed_rooted_spec(home=rooted.root, passing=not root_passing)
    _assert_rooted(rooted=rooted)
    decision = rooted.spec()
    assert decision.exit_code == (0 if root_passing else 2), decision.stderr


@pytest.mark.usefixtures("elsewhere")
@pytest.mark.parametrize(argnames="project_passing", argvalues=(False, True), ids=("project-red", "project-green"))
def test_spec_rooted_spec_under_kiro_judges_the_project_directory(tmp_path: Path, project_passing: bool) -> None:
    """UB-5 (pins): the same record under the Kiro host, the spec under the project directory and under the root,
    one red and the other green -> the stop gate's verdict is the project directory's spec's: Kiro's framework root
    is the project directory, so today's resolver and D11's give this answer alike"""
    rooted = _rooted_arena(tmp_path=tmp_path, host=lib.KIRO)
    rooted.seed_rooted_spec(home=rooted.root, passing=project_passing)
    rooted.seed_rooted_spec(home=rooted.framework, passing=not project_passing)
    _assert_rooted(rooted=rooted)
    decision = rooted.spec()
    assert decision.exit_code == (0 if project_passing else 2), decision.stderr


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

    def ctx(self, host_root: Optional[Path] = None) -> lib.Context:
        """The context of a Stop of SID in this checkout, given `host_root` when one is injected (#106 design
        § Testing Strategy); without one the context computes its own, as before."""
        payload = json.dumps(
            obj={PAYLOAD_SESSION_ID: SID, PAYLOAD_CWD: self.root.as_posix(), PAYLOAD_EVENT: STOP_EVENT_NAME}
        )
        return lib.Context(
            payload=lib.Payload.parse(text=payload), environ={}, hooks_dir=HOOKS_DIR, cwd=self.root, host_root=host_root
        )

    def run(self, host_root: Optional[Path] = None) -> lib.Decision:
        return gate_issue_loop.run(ctx=self.ctx(host_root=host_root))

    def append_state(self, text: str) -> None:
        """`text` appended at the END of the run's resume_state.md, as a run corrects a field (the last one wins)."""
        with (self.run_dir / lib.RESUME_FILENAME).open(mode="a", encoding="utf-8") as handle:
            handle.write(text)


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
# A LIVE FLEET LEG at the issue-loop gate (#106 design D3, D6): it is told to park, never to wait in the desktop way;
# without a live leg, or outside the fleet mode, every refusal is today's
# =========================================================================================================
# Each row seeds the fleet arena's run at one stop, injects a host root under `tmp_path` and passes `environ={}`;
# afterwards the host root holds only the files the row seeded (UB-5). A comparison of two runs builds both at the
# same project path, so every path their texts print is the same.

#: The desktop instructions (#106 requirements Glossary): no text a live fleet leg is given may hold one.
WAIT_LANDED = "wait-landed"
CRON_CREATE = "CronCreate"
MERGE_FF_ONLY = "merge --ff-only"
DESKTOP_INSTRUCTIONS = (WAIT_LANDED, CRON_CREATE, MERGE_FF_ONLY)
#: The test's own literals of a leg's park instructions (AC-1.3 to AC-1.5) and of the keeper sentences (AC-4.2).
PARK_PHASE = "Phase: PARKED"
PARK_PARKED_ON = "PARKED_ON:"
NO_RUN_WATCHDOG = "no run watchdog"
PARK_ON_LANDING = "PARKED_ON: landing #{pr}"
PR_PLACEHOLDER = "<PR>"
WAYS_OUT = "THE WAYS OUT"
QUOTED_PARK_PHASE = "'Phase: PARKED'"
QUOTED_PARK_PARKED_ON = "'PARKED_ON:'"
KEEPER_FAST_FORWARDS = "the fleet keeper, not this leg, fast-forwards the checkout"
KEEPER_NEXT_WAIT = "next wait and park"
FRAMEWORK_REVISION = "FRAMEWORK REVISION"
#: The gate's answers (`Decision.exit_code`) and the decision-log words of its two allows.
ALLOW_EXIT = 0
BLOCK_EXIT = 2
ALLOW_AT_CAP = "ALLOW_AT_CAP"
#: The decision-log words of a refusal and of the acknowledgement the freshness block writes itself at the cap, and the
#: name of the counter the issue-loop gate counts its blocks in.
BLOCK_DECISION = "BLOCK"
FRAMEWORK_AUTO_ACK_DECISION = "FRAMEWORK_AUTO_ACK"
LOOP_COUNTER_NAME = "loop"
#: The verdict a live leg's freshness refusal logs (#106 design D3), and the follow verdict it never logs.
LOGGED_FLEET_VERDICT = "framework=FLEET"
LOGGED_FOLLOW_VERDICT = "framework=FOLLOW"
#: The Stop payload's fields (Claude Code's hook input) and the stop event of the dispatcher.
PAYLOAD_SESSION_ID = "session_id"
PAYLOAD_CWD = "cwd"
PAYLOAD_EVENT = "hook_event_name"
PAYLOAD_SESSION_CRONS = "session_crons"
STOP_EVENT_NAME = "Stop"
STOP_EVENT = "stop"
#: The fields a working leg records.
PHASE_FIX = "FIX"
PHASE_HANDED_OFF = "HANDED_OFF"
STATUS_IN_PROGRESS = "IN_PROGRESS"
REMAIN_YES = "yes"
REMAIN_NO = "no"
ISSUE_NONE = "none"
#: The workflow state session-register seeds for a run with no spec workflow; the spec-stop gate stands aside.
WORKFLOW_PHASE_NOT_STARTED = "NOT_STARTED"
SPEC_NONE = "none"
#: A wrapper stub at `scripts/github_wrapper.py`, as `test_delivery_gates.install_wrapper` writes one: it prints a
#: reason and exits `{code}`, which the gate's `check-handoff` call reads as "not yet".
WRAPPER_PATH = Path("scripts") / "github_wrapper.py"
WRAPPER_TEXT = WRAPPER_PATH.as_posix()
WRAPPER_REFUSAL = "PR #1540 has not landed"
WRAPPER_STUB = "import sys\n\nprint({reason!r})\nsys.exit({code})\n"
#: The paths the comparisons build their arenas at: the `fleet` fixture's arena, an empty host root, the `fw` checkout.
ARENA_DIRNAME = "arena"
EMPTY_HOST_ROOT_DIRNAME = "empty-host-root"
FRESHNESS_DIRNAME = "fw"
#: The revision notice's own window line, among the first lines `hooklib.revision_notice` reads.
VALID_UNTIL_PREFIX = "valid-until:"
NOTICE_HEADER_LINES = 3


@dataclass(frozen=True)
class LoopRow:
    """One stop of the fleet arena's run: the Phase and WORKABLE_ISSUES_REMAIN it records, the PR it records ("" =
    none), whether its contract is acknowledged, whether the payload says no watchdog is armed (`session_crons: []`),
    whether a wrapper stub refuses its hand-off, whether its block counter stands at the cap, the exit the gate gives
    it, and the decision-log word an allow logs ("" = not checked)."""

    phase: str
    remain: str = ""
    pr: str = FLEET_PR
    acknowledged: bool = True
    no_watchdog: bool = False
    refusing_wrapper: bool = False
    capped: bool = False
    exit_code: int = BLOCK_EXIT
    logged: str = ""


ROW_CONTRACT = "unacknowledged-contract"
ROW_FIX_REMAIN_NO = "fix-remain-no"
ROW_FIX_REMAIN_YES = "fix-remain-yes"
ROW_QUEUED = "queued"
ROW_NO_WATCHDOG = "no-watchdog"
ROW_HANDOFF_REFUSED = "handoff-refused"
#: The refusals of AC-1.2, by row id: the contract handshake, the brake at FIX with both WORKABLE_ISSUES_REMAIN values,
#: at QUEUED and with no watchdog armed, and the hand-off `check-handoff` refuses.
LOOP_REFUSALS: Dict[str, LoopRow] = {
    ROW_CONTRACT: LoopRow(phase=PHASE_FIX, remain=REMAIN_NO, acknowledged=False),
    ROW_FIX_REMAIN_NO: LoopRow(phase=PHASE_FIX, remain=REMAIN_NO),
    ROW_FIX_REMAIN_YES: LoopRow(phase=PHASE_FIX, remain=REMAIN_YES),
    ROW_QUEUED: LoopRow(phase=PHASE_QUEUED),
    ROW_NO_WATCHDOG: LoopRow(phase=PHASE_FIX, remain=REMAIN_YES, no_watchdog=True),
    ROW_HANDOFF_REFUSED: LoopRow(phase=PHASE_HANDED_OFF, refusing_wrapper=True),
}
#: The allows of AC-1.2: at the block cap, and a hand-off no wrapper can verify (NO_VERDICT).
LOOP_ALLOWS: Dict[str, LoopRow] = {
    "at-the-cap": LoopRow(phase=PHASE_FIX, remain=REMAIN_NO, capped=True, exit_code=ALLOW_EXIT, logged=ALLOW_AT_CAP),
    "handoff-no-verdict": LoopRow(phase=PHASE_HANDED_OFF, exit_code=ALLOW_EXIT, logged=NO_VERDICT),
}
LOOP_ROWS: Dict[str, LoopRow] = {**LOOP_REFUSALS, **LOOP_ALLOWS}
#: Today's desktop instruction the refusal of a session that is no live leg still holds (AC-5.1, AC-5.2).
TODAY_S_DESKTOP_TEXT: Dict[str, str] = {ROW_QUEUED: WAIT_LANDED, ROW_NO_WATCHDOG: CRON_CREATE}
#: The not-owned causes of #106 design § Testing Strategy: #104's seven, and a host root that cannot be resolved.
UNRESOLVABLE_ROOT = "unresolvable root"
LEG_NOT_OWNED_CAUSES: Tuple[str, ...] = (*NOT_OWNED_CAUSES, UNRESOLVABLE_ROOT)
#: AC-5.2's text sites: each refusal of AC-1.2, and the freshness block of a stale main checkout.
FRESHNESS_SITE = "stale-framework"
OUTSIDE_FLEET_SITES: Tuple[str, ...] = (*LOOP_REFUSALS, FRESHNESS_SITE)
#: The product `_brake_message` is judged over (AC-1.2), and the PRs of `_handoff_message`.
BRAKE_PHASES = (PHASE_QUEUED, PHASE_FIX, PHASE_HANDED_OFF, PHASE_PARKED)
BRAKE_REMAINS = (REMAIN_YES, REMAIN_NO)
BRAKE_ISSUES = (FLEET_ISSUE, ISSUE_NONE)
BRAKE_WATCHDOGS = (True, False, None)
BRAKE_PRS = ("", "#1540 (queued)")
HANDOFF_PRS = ("", FLEET_PR)
#: The stale releases `_fleet_freshness_message` words: a contract change with no tags, and a tagged release.
STALE_RELEASES = (
    lib.FrameworkStale(
        ref="origin/main",
        trunk_contract=NEW_FRAMEWORK,
        local_contract=OLD_FRAMEWORK,
        trunk_tag="",
        local_tag="",
        contract_change=True,
    ),
    lib.FrameworkStale(
        ref="origin/main",
        trunk_contract=OLD_FRAMEWORK,
        local_contract=OLD_FRAMEWORK,
        trunk_tag="v9999.12.31",
        local_tag="v2000.01.01",
        contract_change=False,
    ),
)


@dataclass(frozen=True)
class LoopOutcome:
    """What the issue-loop gate decided for one arena, as AC-5.1 compares it: the exit, the stderr, the decision-log
    decisions and the relative paths of the files under the project tree (() where not compared)."""

    exit_code: int
    stderr: str
    decisions: Tuple[str, ...]
    files: Tuple[str, ...]


@dataclass(frozen=True)
class ParkCheck:
    """A dispatcher stop of a live leg in the fleet mode (AC-1.3 to AC-1.5): the row, the literals its refusal must
    hold, the text they must follow ("" = anywhere in the stderr), and whether they are compared in any case."""

    row: LoopRow
    literals: Tuple[str, ...]
    after: str = ""
    any_case: bool = False


PARK_CHECKS: Dict[str, ParkCheck] = {
    "contract": ParkCheck(
        row=LOOP_REFUSALS[ROW_CONTRACT], literals=(PARK_PHASE, PARK_PARKED_ON, NO_RUN_WATCHDOG), any_case=True
    ),
    "queued": ParkCheck(row=LOOP_REFUSALS[ROW_QUEUED], literals=(PARK_ON_LANDING.format(pr=FLEET_PR),)),
    "queued-without-pr": ParkCheck(
        row=LoopRow(phase=PHASE_QUEUED, pr=""), literals=(PARK_ON_LANDING.format(pr=PR_PLACEHOLDER),)
    ),
    "handoff-refused": ParkCheck(
        row=LOOP_REFUSALS[ROW_HANDOFF_REFUSED], literals=(PARK_ON_LANDING.format(pr=FLEET_PR),)
    ),
    "handoff-refused-without-pr": ParkCheck(
        row=LoopRow(phase=PHASE_HANDED_OFF, pr="", refusing_wrapper=True),
        literals=(PARK_ON_LANDING.format(pr=PR_PLACEHOLDER),),
    ),
    "fix": ParkCheck(
        row=LOOP_REFUSALS[ROW_FIX_REMAIN_NO], literals=(QUOTED_PARK_PHASE, QUOTED_PARK_PARKED_ON), after=WAYS_OUT
    ),
}


class OwnershipRecorder:
    """A replacement of `hooklib.fleet_ownership` that records the session and project of each call and answers as
    the real check answers."""

    def __init__(self) -> None:
        self.real = lib.fleet_ownership
        self.calls: List[Tuple[str, Optional[Path]]] = []

    def __call__(
        self, *, host_root: Optional[Path], session: str, project_dir: Optional[Path], now: Optional[float] = None
    ) -> lib.FleetOwnership:
        self.calls.append((session, project_dir))
        return self.real(host_root=host_root, session=session, project_dir=project_dir, now=now)


@contextlib.contextmanager
def _ownership_recorded() -> Iterator[OwnershipRecorder]:
    """`hooklib.fleet_ownership` replaced by an OwnershipRecorder inside the block; -> the recorder."""
    recorder = OwnershipRecorder()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=lib, name="fleet_ownership", value=recorder)
        yield recorder


def _follow_verdict_forbidden(
    *, project_dir: Path, stale: lib.FrameworkStale, session: str, framework_root: Optional[Path] = None
) -> lib.FollowVerdict:
    """A replacement of `hooklib.framework_follow_verdict` that fails the test: a live fleet leg's freshness block
    computes no follow verdict (AC-4.2)."""
    raise AssertionError(f"framework_follow_verdict was called for {session[:8]}: a live leg computes no verdict")


def _revision_notice_last_day() -> str:
    """The real REVISION_NOTICE.md's `Valid-until:` day, the last on which `hooklib.revision_notice` delivers it;
    today when the notice names no window, since it is then always delivered."""
    lines = lib.read_text(path=HOOKS_DIR / lib.REVISION_NOTICE_FILENAME).splitlines()
    for line in lines[:NOTICE_HEADER_LINES]:
        if line.lower().startswith(VALID_UNTIL_PREFIX):
            return line.split(sep=":", maxsplit=1)[1].strip()
    return lib.today_iso()


@pytest.fixture
def notice_day(monkeypatch: pytest.MonkeyPatch) -> str:
    """`hooklib.today_iso` pinned inside the real revision notice's window, as test_reinject's `pinned_clock` pins it,
    so a contract refusal of today's path carries the notice whatever the date."""
    day = _revision_notice_last_day()
    monkeypatch.setattr(target=lib, name="today_iso", value=lambda: day)
    assert lib.revision_notice(hooks_dir=HOOKS_DIR) is not None, "the pinned day lies inside the notice's window"
    return day


def _desktop_instructions_in(text: str) -> List[str]:
    """The desktop instructions `text` holds, in DESKTOP_INSTRUCTIONS' order."""
    return [instruction for instruction in DESKTOP_INSTRUCTIONS if instruction in text]


def _tree_files(root: Path) -> Tuple[str, ...]:
    """The relative paths of the files under `root`, sorted; () when `root` is no directory."""
    if not root.is_dir():
        return ()
    # `Path.relative_to` takes its argument positionally only.
    return tuple(sorted(path.relative_to(root).as_posix() for path in root.rglob(pattern="*") if path.is_file()))


def _stop_payload(*, root: Path, no_watchdog: bool = False) -> str:
    """A Stop payload of SID in `root`; with `no_watchdog`, `session_crons: []` (the harness lists no watchdog)."""
    data: Dict[str, object] = {PAYLOAD_SESSION_ID: SID, PAYLOAD_CWD: root.as_posix(), PAYLOAD_EVENT: STOP_EVENT_NAME}
    if no_watchdog:
        data[PAYLOAD_SESSION_CRONS] = []
    return json.dumps(obj=data)


def _seed_row(*, fleet: FleetArena, row: LoopRow, mode: str) -> None:
    """The fleet arena's run at `row`'s stop in `mode`, parked on nothing, with its wrapper stub and its counter."""
    fleet.seed_leg(
        phase=row.phase,
        mode=mode,
        parked_on=PARKED_ON_NONE,
        remain=row.remain,
        pr=row.pr,
        acknowledged=row.acknowledged,
    )
    if row.refusing_wrapper:
        _write_file(
            path=fleet.root / WRAPPER_PATH,
            text=WRAPPER_STUB.format(reason=WRAPPER_REFUSAL, code=gate_issue_loop.HANDOFF_REFUSED),
        )
    if row.capped:
        fleet.set_counter(name="loop", value=str(lib.DEFAULT_BLOCK_CAP))


def _live_leg(*, fleet: FleetArena, row: LoopRow) -> Tuple[str, ...]:
    """The fleet arena seeded at `row`'s stop as a live leg in the fleet mode, pinned to be owned; -> the files the
    host root holds."""
    _seed_row(fleet=fleet, row=row, mode=FLEET_MODE_VALUE)
    fleet.seed_host()
    assert fleet.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's leg is owned"
    return _tree_files(root=fleet.host_root)


def _stop_ctx(*, fleet: FleetArena, row: LoopRow, host_root: Optional[Path]) -> lib.Context:
    """The context of `row`'s Stop, given `host_root` (None: the context computes its own)."""
    return fleet.ctx(payload=_stop_payload(root=fleet.root, no_watchdog=row.no_watchdog), host_root=host_root)


def _stop(*, fleet: FleetArena, row: LoopRow, host_root: Optional[Path]) -> lib.Decision:
    """The issue-loop gate on `row`'s Stop, given `host_root`."""
    return gate_issue_loop.run(ctx=_stop_ctx(fleet=fleet, row=row, host_root=host_root))


def _fresh_fleet(*, tmp_path: Path, host_root: Path) -> FleetArena:
    """A fleet arena at the `fleet` fixture's path, built anew over whatever an earlier run left there."""
    root = tmp_path / ARENA_DIRNAME
    shutil.rmtree(path=root, ignore_errors=True)
    return FleetArena(root=root, host_root=host_root)


def _outcome(*, decision: lib.Decision, fleet: FleetArena) -> LoopOutcome:
    return LoopOutcome(
        exit_code=decision.exit_code,
        stderr=decision.stderr,
        decisions=tuple(fleet.loop_decisions()),
        files=_tree_files(root=fleet.root),
    )


def _not_owned_outcome(*, tmp_path: Path, row: LoopRow, cause: str) -> LoopOutcome:
    """`row`'s Stop of a fleet-mode run whose host root fails ownership for `cause`."""
    fleet = _fresh_fleet(tmp_path=tmp_path, host_root=tmp_path / HOST_ROOT_DIRNAME)
    _seed_row(fleet=fleet, row=row, mode=FLEET_MODE_VALUE)
    if cause == UNRESOLVABLE_ROOT:
        fleet.seed_host()
        assert fleet.ownership_reason() == lib.OWNERSHIP_OWNED, "the seeded root would own the leg"
        seeded = _tree_files(root=fleet.host_root)
        ctx = _stop_ctx(fleet=fleet, row=row, host_root=None)
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(target=Path, name="home", value=staticmethod(_home_unresolvable))
            decision = gate_issue_loop.run(ctx=ctx)
            assert ctx.host_root is None, "the context resolves no host root"
    else:
        _seed_not_owned(fleet=fleet, cause=cause)
        seeded = _tree_files(root=fleet.host_root)
        decision = _stop(fleet=fleet, row=row, host_root=fleet.host_root)
    assert _tree_files(root=fleet.host_root) == seeded, "the gate wrote nothing under the host root (UB-5)"
    return _outcome(decision=decision, fleet=fleet)


def _empty_root_outcome(*, tmp_path: Path, row: LoopRow) -> LoopOutcome:
    """`row`'s Stop of the same fleet-mode run under an empty host root."""
    empty = tmp_path / EMPTY_HOST_ROOT_DIRNAME
    empty.mkdir(parents=True, exist_ok=True)
    fleet = _fresh_fleet(tmp_path=tmp_path, host_root=empty)
    _seed_row(fleet=fleet, row=row, mode=FLEET_MODE_VALUE)
    decision = _stop(fleet=fleet, row=row, host_root=empty)
    assert _tree_files(root=empty) == (), "the gate wrote nothing under the host root (UB-5)"
    return _outcome(decision=decision, fleet=fleet)


def _recorded_outcome(*, run: Callable[[], lib.Decision], orch: Path, host_root: Path) -> LoopOutcome:
    """`run()` under an OwnershipRecorder, pinned to read no ownership record and to write nothing under `host_root`;
    -> its exit, stderr and the decisions it logged under `orch` (the files are not compared)."""
    seeded = _tree_files(root=host_root)
    logged = len(_loop_decisions(orch=orch))
    with _ownership_recorded() as recorder:
        decision = run()
    assert recorder.calls == [], "the gate read no ownership record for a run outside the fleet mode (UB-4)"
    assert _tree_files(root=host_root) == seeded, "the gate wrote nothing under the host root (UB-5)"
    return LoopOutcome(
        exit_code=decision.exit_code,
        stderr=decision.stderr,
        decisions=tuple(_loop_decisions(orch=orch)[logged:]),
        files=(),
    )


def _refusal_outside_the_fleet_mode(*, tmp_path: Path, row: LoopRow) -> Tuple[LoopOutcome, LoopOutcome]:
    """`row`'s Stop of a `SINGLE_ISSUE` run under a live keeper, with SID's valid record and then without it."""
    outcomes: List[LoopOutcome] = []
    for reason in (lib.OWNERSHIP_OWNED, lib.OWNERSHIP_NO_RECORD):
        fleet = _fresh_fleet(tmp_path=tmp_path, host_root=tmp_path / HOST_ROOT_DIRNAME)
        _seed_row(fleet=fleet, row=row, mode=SINGLE_ISSUE_MODE_VALUE)
        fleet.seed_host()
        if reason == lib.OWNERSHIP_NO_RECORD:
            fleet.remove_record()
        assert fleet.ownership_reason() == reason, "the arena's record is as the row names it"
        ctx = _stop_ctx(fleet=fleet, row=row, host_root=fleet.host_root)
        outcomes.append(
            _recorded_outcome(run=lambda: gate_issue_loop.run(ctx=ctx), orch=fleet.orch, host_root=fleet.host_root)
        )
    return outcomes[0], outcomes[1]


def _stale_checkout(*, root: Path) -> Freshness:
    """The `fw` fixture's stale main checkout, at `root` (real git)."""
    assert shutil.which("git") is not None, "git must be on PATH: the freshness handshake reads tracking refs"
    checkout = Freshness(root=root)
    checkout.build()
    return checkout


def _seed_live_keeper(*, host_root: Path, project: Path) -> None:
    """Under `host_root`, a live heartbeat of KEEPER_ID and SID's valid ownership record for `project`, as
    `FleetArena.seed_host` writes them."""
    _write_file(
        path=lib.fleet_heartbeat_path(host_root=host_root),
        text=json.dumps(obj={lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID, lib.FLEET_FIELD_BEAT_AT: lib.utc_stamp()}),
    )
    _write_file(
        path=lib.fleet_record_path(host_root=host_root, session=SID),
        text=json.dumps(
            obj={
                lib.FLEET_FIELD_SESSION_ID: SID,
                lib.FLEET_FIELD_PROJECT: str(project),
                lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID,
            }
        ),
    )


def _freshness_outside_the_fleet_mode(*, tmp_path: Path) -> Tuple[LoopOutcome, LoopOutcome]:
    """The freshness refusal of a `SINGLE_ISSUE` run in a stale main checkout under a live keeper, with SID's valid
    record and then, in the same checkout, without it."""
    checkout = _stale_checkout(root=tmp_path / FRESHNESS_DIRNAME)
    checkout.append_state(text=f"MODE: {SINGLE_ISSUE_MODE_VALUE}\n")
    host = tmp_path / HOST_ROOT_DIRNAME
    project = checkout.ctx().project_dir
    _seed_live_keeper(host_root=host, project=project)
    assert lib.fleet_ownership(host_root=host, session=SID, project_dir=project).reason == lib.OWNERSHIP_OWNED
    with_record = _recorded_outcome(run=lambda: checkout.run(host_root=host), orch=checkout.orch, host_root=host)
    lib.fleet_record_path(host_root=host, session=SID).unlink()
    without_record = _recorded_outcome(run=lambda: checkout.run(host_root=host), orch=checkout.orch, host_root=host)
    return with_record, without_record


@pytest.mark.parametrize(argnames="row_id", argvalues=list(LOOP_ROWS))
def test_loop_live_leg_texts_name_no_desktop_instruction(fleet: FleetArena, notice_day: str, row_id: str) -> None:
    """AC-1.2: a live leg in the fleet mode, refused at an unacknowledged contract, at FIX with WORKABLE_ISSUES_REMAIN
    `no` and `yes`, at QUEUED, with no watchdog armed and at a hand-off check-handoff refuses, and allowed at the cap
    and at a hand-off no wrapper verifies -> no stderr holds a desktop instruction (the revision notice in its
    window)"""
    row = LOOP_ROWS[row_id]
    seeded = _live_leg(fleet=fleet, row=row)
    decision = _stop(fleet=fleet, row=row, host_root=fleet.host_root)
    assert decision.exit_code == row.exit_code, decision.stderr
    assert _desktop_instructions_in(text=decision.stderr) == [], decision.stderr
    if row.logged:
        assert row.logged in fleet.loop_decisions(), fleet.loop_decisions()
    assert _tree_files(root=fleet.host_root) == seeded, "the gate wrote nothing under the host root (UB-5)"


def test_loop_live_leg_message_functions_name_no_desktop_instruction(fleet: FleetArena, notice_day: str) -> None:
    """AC-1.2: `_brake_message(fleet=True)` over the product of Phase, WORKABLE_ISSUES_REMAIN, issue, watchdog and PR,
    `_handoff_message(fleet=True)` with and without a PR, `_contract_message(fleet=True)` (the revision notice in its
    window) and `_fleet_freshness_message` -> none holds a desktop instruction"""
    run_dir = fleet.orch / "runs" / RUN8
    state = run_dir / lib.RESUME_FILENAME
    ctx = fleet.ctx(host_root=fleet.host_root)
    texts: Dict[str, str] = {}
    for phase, remain, issue, watchdog, pr in itertools.product(
        BRAKE_PHASES, BRAKE_REMAINS, BRAKE_ISSUES, BRAKE_WATCHDOGS, BRAKE_PRS
    ):
        texts[f"_brake_message({phase}, {remain}, {issue}, {watchdog}, {pr!r})"] = gate_issue_loop._brake_message(
            sid=SID,
            state=state,
            status=STATUS_IN_PROGRESS,
            phase=phase,
            claim=f"mode={FLEET_MODE_VALUE}" if issue == ISSUE_NONE else f"issue={issue}",
            remain=remain,
            issue=issue,
            watchdog=watchdog,
            pr=pr,
            wrapper=WRAPPER_TEXT,
            mode=FLEET_MODE_VALUE,
            fleet=True,
        )
    for pr in HANDOFF_PRS:
        texts[f"_handoff_message({pr!r})"] = gate_issue_loop._handoff_message(
            state=state, issue=FLEET_ISSUE, pr=pr, reasons=WRAPPER_REFUSAL, wrapper=WRAPPER_TEXT, fleet=True
        )
    texts["_contract_message"] = gate_issue_loop._contract_message(
        ctx=ctx, run_dir=run_dir, version=ctx.contract_version, fleet=True
    )
    offenders = {name: _desktop_instructions_in(text=text) for name, text in texts.items()}
    assert {name: found for name, found in offenders.items() if found} == {}
    for stale in STALE_RELEASES:
        text = gate_issue_loop._fleet_freshness_message(run_dir=run_dir, stale=stale)
        assert _desktop_instructions_in(text=text) == [], text
    assert _tree_files(root=fleet.host_root) == (), "nothing was written under the host root (UB-5)"


@pytest.mark.parametrize(argnames="check_id", argvalues=list(PARK_CHECKS))
def test_loop_live_leg_is_told_to_park(fleet: FleetArena, check_id: str) -> None:
    """AC-1.3, AC-1.4, AC-1.5, through the dispatcher: the contract refusal of a live leg in the fleet mode tells it
    to park and to arm no watchdog; the QUEUED and the hand-off refusals tell it to park on the PR's landing, by number
    or `#<PR>` with none recorded; the brake at FIX lists the park among THE WAYS OUT (the run's workflow state is
    the one session-register seeds without a spec workflow, so the spec-stop gate stands aside)"""
    check = PARK_CHECKS[check_id]
    seeded = _live_leg(fleet=fleet, row=check.row)
    fleet.seed_workflow(run=RUN8, phase=WORKFLOW_PHASE_NOT_STARTED, spec=SPEC_NONE)
    decision = hooks.dispatch(
        event=STOP_EVENT,
        payload_text=_stop_payload(root=fleet.root, no_watchdog=check.row.no_watchdog),
        environ={},
        cwd=fleet.root,
        hooks_dir=HOOKS_DIR,
        host_root=fleet.host_root,
    )
    assert decision.exit_code == BLOCK_EXIT, decision.stderr
    told = decision.stderr
    if check.after:
        assert check.after in told, told
        told = told[told.index(check.after) + len(check.after) :]
    if check.any_case:
        told = told.casefold()
    wanted = [literal.casefold() if check.any_case else literal for literal in check.literals]
    assert [literal for literal in wanted if literal not in told] == [], decision.stderr
    assert _tree_files(root=fleet.host_root) == seeded, "the gates wrote nothing under the host root (UB-5)"


def test_loop_live_leg_stale_framework_names_the_keeper(
    fw: Freshness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.2: a live leg in the fleet mode in a stale main checkout (real git), the follow verdict replaced by a
    function that fails the test -> BLOCK with the lag, the keeper sentences and the acknowledgement path, and no
    `merge --ff-only`; once that file exists, the next stop falls through to the brake"""
    host = tmp_path / HOST_ROOT_DIRNAME
    ack = _stale_live_leg(fw=fw, host_root=host, monkeypatch=monkeypatch)
    seeded = _tree_files(root=host)
    decision = fw.run(host_root=host)
    assert decision.exit_code == BLOCK_EXIT, decision.stderr
    assert f"{FRAMEWORK_REVISION} {NEW_FRAMEWORK}" in decision.stderr, "the refusal names the trunk's framework"
    assert KEEPER_FAST_FORWARDS in decision.stderr, decision.stderr
    assert KEEPER_NEXT_WAIT in decision.stderr, decision.stderr
    assert str(ack) in decision.stderr, "the refusal names the acknowledgement file"
    assert MERGE_FF_ONLY not in decision.stderr, decision.stderr
    _write_file(path=ack, text="ack\n")
    told = fw.run(host_root=host)
    assert told.exit_code == BLOCK_EXIT, told.stderr
    assert FRAMEWORK_REVISION not in told.stderr, "a run already told is not told again"
    assert BRAKE_REFUSAL in told.stderr, "the brake, not the handshake, refuses the acknowledged run"
    assert _tree_files(root=host) == seeded, "the gate wrote nothing under the host root (UB-5)"


def test_loop_live_leg_stale_framework_at_the_cap_falls_through_to_the_brake(
    fw: Freshness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.2 at the cap (#106 design D3): a live leg in the fleet mode in a stale main checkout whose block counter
    stands at the cap, the follow verdict replaced by a function that fails the test -> no freshness refusal: the gate
    writes the acknowledgement itself, logs FRAMEWORK_AUTO_ACK and falls through to the brake, which stands down
    (exit 0, ALLOW_AT_CAP)"""
    host = tmp_path / HOST_ROOT_DIRNAME
    ack = _stale_live_leg(fw=fw, host_root=host, monkeypatch=monkeypatch)
    seeded = _tree_files(root=host)
    _write_file(
        path=lib.counter_path(base=fw.ctx().state_base, name=LOOP_COUNTER_NAME, session=SID),
        text=str(lib.DEFAULT_BLOCK_CAP),
    )
    decision = fw.run(host_root=host)
    assert decision.exit_code == ALLOW_EXIT, decision.stderr
    assert FRAMEWORK_REVISION not in decision.stderr, decision.stderr
    assert ack.is_file(), "the gate acknowledged the release itself at the cap"
    decisions = _loop_decisions(orch=fw.orch)
    capped = [word for word in decisions if word in (FRAMEWORK_AUTO_ACK_DECISION, ALLOW_AT_CAP, BLOCK_DECISION)]
    assert capped == [FRAMEWORK_AUTO_ACK_DECISION, ALLOW_AT_CAP], decisions
    assert _tree_files(root=host) == seeded, "the gate wrote nothing under the host root (UB-5)"


def test_loop_live_leg_stale_framework_logs_the_fleet_verdict(
    fw: Freshness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#106 design D3: the freshness refusal of a live leg in the fleet mode in a stale main checkout, the follow
    verdict replaced by a function that fails the test -> its one BLOCK line in the decision log names
    `framework=FLEET` as its verdict, and no `framework=FOLLOW`"""
    host = tmp_path / HOST_ROOT_DIRNAME
    _stale_live_leg(fw=fw, host_root=host, monkeypatch=monkeypatch)
    seeded = _tree_files(root=host)
    decision = fw.run(host_root=host)
    assert decision.exit_code == BLOCK_EXIT, decision.stderr
    blocks = _loop_details(orch=fw.orch, decision=BLOCK_DECISION)
    assert len(blocks) == 1, blocks
    assert blocks[0].split()[0] == LOGGED_FLEET_VERDICT, blocks
    assert LOGGED_FOLLOW_VERDICT not in blocks[0], blocks
    assert _tree_files(root=host) == seeded, "the gate wrote nothing under the host root (UB-5)"


def _stale_live_leg(*, fw: Freshness, host_root: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The `fw` checkout's run in the fleet mode, which a live keeper under `host_root` owns, with the follow verdict
    replaced by a function that fails the test (AC-4.2); -> the acknowledgement file of the trunk's release."""
    fw.append_state(text=f"MODE: {FLEET_MODE_VALUE}\n")
    project = fw.ctx().project_dir
    _seed_live_keeper(host_root=host_root, project=project)
    assert lib.fleet_ownership(host_root=host_root, session=SID, project_dir=project).reason == lib.OWNERSHIP_OWNED
    _, run_dir = fw.ctx().resolve()
    assert run_dir is not None, "the checkout's run is registered"
    monkeypatch.setattr(target=lib, name="framework_follow_verdict", value=_follow_verdict_forbidden)
    return lib.framework_ack_file(run_dir=run_dir, version=NEW_FRAMEWORK)


@pytest.mark.parametrize(argnames="row_id", argvalues=list(LOOP_REFUSALS))
@pytest.mark.parametrize(argnames="cause", argvalues=list(LEG_NOT_OWNED_CAUSES))
def test_loop_without_a_live_leg_is_today_s(tmp_path: Path, notice_day: str, cause: str, row_id: str) -> None:
    """AC-5.1: a fleet-mode run no live keeper owns, one cause per row, at each refusal of AC-1.2 -> the exit, the
    stderr, the decision-log decisions and the files under the project tree equal those under an empty host root;
    the QUEUED refusal holds `wait-landed` and the one with no watchdog armed `CronCreate`"""
    row = LOOP_REFUSALS[row_id]
    not_owned = _not_owned_outcome(tmp_path=tmp_path, row=row, cause=cause)
    empty_root = _empty_root_outcome(tmp_path=tmp_path, row=row)
    assert not_owned == empty_root
    assert not_owned.exit_code == BLOCK_EXIT, not_owned.stderr
    if row_id in TODAY_S_DESKTOP_TEXT:
        assert TODAY_S_DESKTOP_TEXT[row_id] in not_owned.stderr, not_owned.stderr


@pytest.mark.parametrize(argnames="site", argvalues=list(OUTSIDE_FLEET_SITES))
def test_loop_outside_the_fleet_mode_reads_no_host_root(tmp_path: Path, notice_day: str, site: str) -> None:
    """AC-5.2, UB-4: a `SINGLE_ISSUE` run with a valid record and a live keeper, `hooklib.fleet_ownership` replaced by
    a recorder, at each refusal of AC-1.2 and at a stale main checkout's freshness block -> the exit, the stderr and
    the decision-log decisions equal those of the same arena without the record, the QUEUED refusal holds
    `wait-landed`, and the recorder holds no call"""
    if site == FRESHNESS_SITE:
        with_record, without_record = _freshness_outside_the_fleet_mode(tmp_path=tmp_path)
    else:
        with_record, without_record = _refusal_outside_the_fleet_mode(tmp_path=tmp_path, row=LOOP_REFUSALS[site])
    assert with_record == without_record
    assert with_record.exit_code == BLOCK_EXIT, with_record.stderr
    if site == ROW_QUEUED:
        assert WAIT_LANDED in with_record.stderr, with_record.stderr


@pytest.mark.parametrize(argnames="mode", argvalues=(SINGLE_ISSUE_MODE_VALUE, FLEET_MODE_VALUE))
def test_desktop_texts_are_today_s(tmp_path: Path, mode: str) -> None:
    """UB-1: without `fleet`, `_brake_message` at QUEUED holds `wait-landed` and with no watchdog armed `CronCreate`,
    `_handoff_message` holds `wait-landed`, and `CONTRACT_TEXT` holds `wait-landed`; `FLEET_CONTRACT_TEXT` starts with
    `CONTRACT_TEXT` before `CONTRACT_WAITS_START` and ends with it from `CONTRACT_END_START` on"""
    state = tmp_path / lib.RESUME_FILENAME
    queued = _desktop_brake_message(state=state, phase=PHASE_QUEUED, watchdog=None, mode=mode)
    assert WAIT_LANDED in queued, queued
    unwatched = _desktop_brake_message(state=state, phase=PHASE_FIX, watchdog=False, mode=mode)
    assert CRON_CREATE in unwatched, unwatched
    handoff = gate_issue_loop._handoff_message(
        state=state, issue=FLEET_ISSUE, pr=FLEET_PR, reasons=WRAPPER_REFUSAL, wrapper=WRAPPER_TEXT
    )
    assert WAIT_LANDED in handoff, handoff
    contract = gate_issue_loop.CONTRACT_TEXT
    assert WAIT_LANDED in contract
    assert gate_issue_loop.CONTRACT_WAITS_START in contract, "the wait bullet's anchor is in today's contract"
    assert gate_issue_loop.CONTRACT_END_START in contract, "the last bullet's anchor is in today's contract"
    head = contract.partition(gate_issue_loop.CONTRACT_WAITS_START)[0]
    end = gate_issue_loop.CONTRACT_END_START + contract.partition(gate_issue_loop.CONTRACT_END_START)[2]
    assert gate_issue_loop.FLEET_CONTRACT_TEXT.startswith(head)
    assert gate_issue_loop.FLEET_CONTRACT_TEXT.endswith(end)


def _desktop_brake_message(*, state: Path, phase: str, watchdog: Optional[bool], mode: str) -> str:
    """`_brake_message` of a single-issue run of issue 104 at `phase`, called without its `fleet` argument."""
    return gate_issue_loop._brake_message(
        sid=SID,
        state=state,
        status=STATUS_IN_PROGRESS,
        phase=phase,
        claim=f"issue={FLEET_ISSUE}",
        remain=REMAIN_NO,
        issue=FLEET_ISSUE,
        watchdog=watchdog,
        pr=FLEET_PR,
        wrapper=WRAPPER_TEXT,
        mode=mode,
    )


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
