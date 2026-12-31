"""no-idle-wait: a turn may not end in order to wait. The gate reads the LAST assistant text of the transcript
the Stop payload names; the fixtures write that transcript line by line, as the harness does."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Callable

import pytest

import gate_no_idle_wait
import hooklib as lib

HOOKS_DIR = Path(__file__).resolve().parent.parent
SID = "abcd1234-1111-2222-3333-444455556666"
#: The fleet arena (#104 design § Testing Strategy): its host root under `tmp_path`, the keeper ids, a foreign session.
HOST_ROOT_DIRNAME = "host-root"
ELSEWHERE_DIRNAME = "elsewhere"
KEEPER_ID = "keeper-0001"
OTHER_KEEPER_ID = "keeper-0002"
OTHER_SID = "ffff9999-1111-2222-3333-444455556666"
#: A registry entry's session key, as `gate_session_register` writes it.
REGISTRY_SESSION_ID = "session_id"
#: An ownership record that does not parse as JSON (D2 check 5).
RECORD_NOT_JSON = "{not json"
#: How far past the staleness bound the stale heartbeat's beat lies.
STALE_MARGIN_SECONDS = 60
#: The parked fleet leg's resume_state.md (design § Testing Strategy, the fleet arena).
PARKED_LEG_STATE = (
    "# Resume state\n"
    "SESSION_ID: {session}\n"
    "RUN_ID: {run_id}\n"
    "Status: IN_PROGRESS\n"
    "AWAITING_USER: none\n"
    "CURRENT_ISSUE: 104\n"
    "MODE: SINGLE_ISSUE_FLEET\n"
    "Phase: PARKED\n"
    "PARKED_ON: ci 123\n"
)
#: PARKED_LEG_STATE's fleet MODE line and its PARKED_ON line, each of which an AC-2.1 field cause replaces.
FLEET_MODE_LINE = "MODE: SINGLE_ISSUE_FLEET\n"
PARKED_ON_LINE = "PARKED_ON: ci 123\n"
#: AC-2.1's field causes, keyed by row id: a line of PARKED_LEG_STATE and the line that replaces it, a MODE that is
#: not the fleet mode or a PARKED_ON that is a placeholder. The record and the heartbeat stay valid.
FIELD_CAUSES: dict[str, tuple[str, str]] = {
    "single-issue-mode": (FLEET_MODE_LINE, "MODE: SINGLE_ISSUE\n"),
    "single-issue-574-mode": (FLEET_MODE_LINE, "MODE: SINGLE_ISSUE_574\n"),
    "parked-on-none": (PARKED_ON_LINE, "PARKED_ON: none\n"),
    "parked-on-ci-placeholder": (PARKED_ON_LINE, "PARKED_ON: ci <run>\n"),
}


def record(kind: str, text: str, *, model: str = "claude", tool_use: bool = False) -> str:
    content: list[dict[str, object]] = [{"type": "text", "text": text}] if text else []
    if tool_use:
        content.append({"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "echo"}})
    return json.dumps({"type": kind, "message": {"role": kind, "model": model, "content": content}})


def write_transcript(path: Path, *lines: str) -> Path:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def context(
    arena: Path, transcript: Path | None, environ: dict | None = None, *, host_root: Path | None = None
) -> lib.Context:
    payload = {"session_id": SID, "cwd": arena.as_posix(), "hook_event_name": "Stop"}
    if transcript is not None:
        payload["transcript_path"] = str(transcript)
    return lib.Context(
        payload=lib.Payload.parse(text=json.dumps(obj=payload)),
        environ=environ or {},
        hooks_dir=HOOKS_DIR,
        cwd=arena,
        host_root=host_root,
    )


def decide(
    arena: Path, transcript: Path | None, environ: dict | None = None, *, host_root: Path | None = None
) -> lib.Decision:
    return gate_no_idle_wait.run(ctx=context(arena=arena, transcript=transcript, environ=environ, host_root=host_root))


@pytest.fixture
def arena(tmp_path: Path) -> Path:
    root = tmp_path / "arena"
    (root / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME).mkdir(parents=True)
    return root


WAITING = (
    "Trunk's CI on the merge commit is running, and I'm waiting on it in the background. "
    "The dev deploy follows it and gives task 6.2's verdict."
)
NOTIFY = "The patch is ready. I'm waiting for the gated red run to finish; its exit line will notify me."
WORKING = "Wave 7 is green: 14 passed. Next I'll open the PR and write the issue note."
VERDICT = "CLOSE: NO — 1 blocker\n| Step | State | Detail |\n|---|---|---|\n| 3 | CI | waiting for run 123 |"


def test_a_turn_that_ends_to_wait_in_the_background_is_refused(arena: Path, tmp_path: Path) -> None:
    transcript = write_transcript(tmp_path / "t.jsonl", record("user", "go"), record("assistant", WAITING))
    decision = decide(arena, transcript)
    assert decision.exit_code == 2
    assert "FOREGROUND" in decision.stderr and "--timeout-seconds 540" in decision.stderr
    assert "background task dies with the session's process" in decision.stderr


@pytest.mark.parametrize(
    "text",
    [
        "Waiting on CI run 8821.",
        "Pushed once. I'll pick this up when the pipeline finishes.",
        "Everything unblocked is done, so I'll wait for the deploy.",
    ],
)
def test_a_session_announcing_its_own_wait_is_refused(arena: Path, tmp_path: Path, text: str) -> None:
    transcript = write_transcript(tmp_path / "t.jsonl", record("assistant", text))
    assert decide(arena, transcript).exit_code == 2, text


@pytest.mark.parametrize(
    "text",
    [
        "Nothing to change on your side; you only need to wait for the deploy if you want to watch it.",
        "PR #77 is queued. The watcher closes issue #412 when the deploy completes; there is nothing to wait for.",
        "The steward lands it: a session never waits on the trunk run.",
    ],
)
def test_explaining_a_wait_is_not_ending_the_turn_to_wait(arena: Path, tmp_path: Path, text: str) -> None:
    transcript = write_transcript(tmp_path / "t.jsonl", record("assistant", text))
    assert decide(arena, transcript).exit_code == 0, text


def test_its_exit_line_will_notify_me_is_refused(arena: Path, tmp_path: Path) -> None:
    transcript = write_transcript(tmp_path / "t.jsonl", record("assistant", NOTIFY))
    assert decide(arena, transcript).exit_code == 2


def test_a_working_final_text_is_allowed_and_resets_the_counter(arena: Path, tmp_path: Path) -> None:
    transcript = write_transcript(tmp_path / "t.jsonl", record("assistant", WAITING))
    assert decide(arena, transcript).exit_code == 2
    counter = lib.counter_path(arena / ".claude" / "agent-state", "wait", SID)
    assert lib.counter_read(counter) == 1
    write_transcript(transcript, record("assistant", WORKING))
    assert decide(arena, transcript).exit_code == 0
    assert lib.counter_read(counter) == 0, "a final text that does not wait resets the consecutive count"


def test_a_completion_block_verdict_is_the_other_gates_business(arena: Path, tmp_path: Path) -> None:
    transcript = write_transcript(tmp_path / "t.jsonl", record("assistant", VERDICT))
    assert decide(arena, transcript).exit_code == 0


def test_no_transcript_path_allows(arena: Path) -> None:
    assert decide(arena, None).exit_code == 0


def test_a_missing_transcript_allows(arena: Path, tmp_path: Path) -> None:
    assert decide(arena, tmp_path / "absent.jsonl").exit_code == 0


def test_the_synthetic_no_response_is_skipped(arena: Path, tmp_path: Path) -> None:
    """The harness's own `<synthetic>` message is not the model's final text; the one before it is."""
    transcript = write_transcript(
        tmp_path / "t.jsonl",
        record("assistant", WAITING),
        record("user", "<task-notification><status>stopped</status></task-notification>"),
        record("assistant", "No response requested.", model="<synthetic>"),
    )
    assert decide(arena, transcript).exit_code == 2


def test_the_last_text_decides_not_an_earlier_one(arena: Path, tmp_path: Path) -> None:
    transcript = write_transcript(
        tmp_path / "t.jsonl",
        record("assistant", WAITING),
        record("assistant", "", tool_use=True),
        record("user", "result"),
        record("assistant", WORKING),
    )
    assert decide(arena, transcript).exit_code == 0


def test_the_cap_is_half_the_familys_and_stands_the_gate_down(arena: Path, tmp_path: Path) -> None:
    transcript = write_transcript(tmp_path / "t.jsonl", record("assistant", NOTIFY))
    environ = {"CLAUDE_CODE_STOP_HOOK_BLOCK_CAP": "4"}
    codes = [decide(arena, transcript, environ).exit_code for _ in range(3)]
    assert codes == [2, 2, 0], "cap 4 // 2 = 2 refusals, then it stands down with a note"
    assert lib.counter_is_capped(lib.counter_path(arena / ".claude" / "agent-state", "wait", SID))


def test_transcript_tool_calls_since_counts_only_assistant_tool_calls(tmp_path: Path) -> None:
    transcript = write_transcript(tmp_path / "t.jsonl", record("assistant", WORKING))
    counter = tmp_path / "counters" / "loop-abcd1234.count"
    assert lib.transcript_tool_calls_since(counter, transcript) is None, "the first observation is not progress"
    tool_result = json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}})
    quoted = json.dumps({"type": "user", "message": {"content": '"type":"tool_use" quoted in a prompt'}})
    with transcript.open("a", encoding="utf-8") as handle:
        for _ in range(3):
            handle.write(record("assistant", "", tool_use=True) + "\n")
            handle.write(tool_result + "\n")
        handle.write(quoted + "\n")
    assert lib.transcript_tool_calls_since(counter, transcript) == 3
    assert lib.transcript_tool_calls_since(counter, transcript) == 0, "nothing appended since the last look"
    assert lib.transcript_tool_calls_since(counter, None) is None


# ---------------------------------------------------------------------------------------------------------
# A parked fleet leg (#104 design D5): on the path that would block, the gate releases a parked fleet leg its
# live keeper owns, and only that leg.
# ---------------------------------------------------------------------------------------------------------


def _write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=text, encoding="utf-8")


def _beat_stamp(seconds_ago: float) -> str:
    """A `HEARTBEAT_FORMAT` stamp of the UTC time `seconds_ago` before now."""
    beat = dt.datetime.now(tz=dt.timezone.utc) - dt.timedelta(seconds=seconds_ago)
    return beat.strftime(lib.HEARTBEAT_FORMAT)  # positional-only in typeshed, as `lib.utc_stamp` calls it


def _home_unresolvable() -> Path:
    """A replacement of `Path.home` raising RuntimeError, as `Path.home` does when no home can be resolved."""
    raise RuntimeError("no home directory")


class FleetLeg:
    """The fleet arena of design § Testing Strategy in `arena`: a registered run whose `resume_state.md` is `state`
    (by default PARKED_LEG_STATE, which parks it as a fleet leg on `ci 123`), and under `host_root` a live heartbeat
    of KEEPER_ID and SID's ownership record for the project directory `Context.project_dir` reads (the payload's cwd,
    `environ` being empty). Seeded through the hooklib path functions and field constants; each edit changes one
    thing the record or the heartbeat names."""

    def __init__(self, arena: Path, host_root: Path, state: str = PARKED_LEG_STATE) -> None:
        self.arena = arena
        self.host_root = host_root
        self.record = lib.fleet_record_path(host_root=host_root, session=SID)
        self.heartbeat = lib.fleet_heartbeat_path(host_root=host_root)
        self.register_run(state=state)
        self.write_record()
        self.write_heartbeat()

    def register_run(self, state: str = PARKED_LEG_STATE) -> None:
        """SID's registry entry and its run's `resume_state.md`, the template `state` filled with SID and its run id,
        so the run resolves as OWNED."""
        run_id = lib.session_run_id(session=SID)
        state_dir = f"{lib.RUNS_DIRNAME}/{run_id}"
        orch = lib.agent_state_dir(directory=self.arena) / lib.ORCHESTRATOR_DIRNAME
        entry = {SID: {REGISTRY_SESSION_ID: SID, lib.REGISTRY_RUN_ID: run_id, lib.REGISTRY_STATE_DIR: state_dir}}
        _write_file(path=orch / lib.REGISTRY_FILENAME, text=json.dumps(obj=entry))
        _write_file(path=orch / state_dir / lib.RESUME_FILENAME, text=state.format(session=SID, run_id=run_id))

    def record_fields(self, session: str = SID) -> dict[str, str]:
        return {
            lib.FLEET_FIELD_SESSION_ID: session,
            lib.FLEET_FIELD_PROJECT: self.arena.as_posix(),
            lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID,
        }

    def write_record(self, changes: dict[str, str] | None = None) -> None:
        record = self.record_fields()
        record.update(changes or {})
        _write_file(path=self.record, text=json.dumps(obj=record))

    def write_record_text(self, text: str) -> None:
        _write_file(path=self.record, text=text)

    def remove_record(self) -> None:
        self.record.unlink()

    def leave_only_a_foreign_record(self) -> None:
        """SID's record removed while OTHER_SID's valid record exists at its own path: a foreign session."""
        self.remove_record()
        foreign = lib.fleet_record_path(host_root=self.host_root, session=OTHER_SID)
        _write_file(path=foreign, text=json.dumps(obj=self.record_fields(session=OTHER_SID)))

    def elsewhere(self) -> str:
        """An absolute project directory that is not the arena."""
        return (self.arena.parent / ELSEWHERE_DIRNAME).as_posix()

    def write_heartbeat(self, changes: dict[str, str] | None = None) -> None:
        heartbeat = {lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID, lib.FLEET_FIELD_BEAT_AT: lib.utc_stamp()}
        heartbeat.update(changes or {})
        _write_file(path=self.heartbeat, text=json.dumps(obj=heartbeat))

    def remove_heartbeat(self) -> None:
        self.heartbeat.unlink()


def _ownership(ctx: lib.Context) -> lib.FleetOwnership:
    """`fleet_ownership` of the identity the gate's context carries."""
    return lib.fleet_ownership(host_root=ctx.host_root, session=ctx.session_id, project_dir=ctx.project_dir)


#: Each not-owned cause (design D2's checks 4 to 10 the arena can fail) and the reason `fleet_ownership` gives it.
NOT_OWNED_CAUSES = [
    pytest.param(
        lambda leg: leg.write_record_text(text=RECORD_NOT_JSON), lib.OWNERSHIP_MALFORMED, id="malformed-record"
    ),
    pytest.param(
        lambda leg: leg.write_record(changes={lib.FLEET_FIELD_SESSION_ID: OTHER_SID}),
        lib.OWNERSHIP_OTHER_SESSION,
        id="other-session",
    ),
    pytest.param(
        lambda leg: leg.write_record(changes={lib.FLEET_FIELD_PROJECT: leg.elsewhere()}),
        lib.OWNERSHIP_OTHER_PROJECT,
        id="other-project",
    ),
    pytest.param(lambda leg: leg.remove_heartbeat(), lib.OWNERSHIP_NO_HEARTBEAT, id="no-heartbeat"),
    pytest.param(
        lambda leg: leg.write_heartbeat(
            changes={
                lib.FLEET_FIELD_BEAT_AT: _beat_stamp(
                    seconds_ago=lib.FLEET_HEARTBEAT_STALE_SECONDS + STALE_MARGIN_SECONDS
                )
            }
        ),
        lib.OWNERSHIP_STALE,
        id="stale-heartbeat",
    ),
    pytest.param(
        lambda leg: leg.write_heartbeat(changes={lib.FLEET_FIELD_KEEPER_ID: OTHER_KEEPER_ID}),
        lib.OWNERSHIP_OTHER_KEEPER,
        id="other-keeper",
    ),
    pytest.param(lambda leg: leg.leave_only_a_foreign_record(), lib.OWNERSHIP_NO_RECORD, id="no-record"),
]


def test_a_parked_fleet_leg_its_live_keeper_owns_may_end_its_turn_on_a_wait(arena: Path, tmp_path: Path) -> None:
    """AC-1.4: a waiting text today's gate refuses is allowed for a parked fleet leg its live keeper owns — the keeper
    resumes it; the same arena without its record is refused (design § Testing Strategy, the record-less twin)."""
    leg = FleetLeg(arena=arena, host_root=tmp_path / HOST_ROOT_DIRNAME)
    transcript = write_transcript(tmp_path / "t.jsonl", record(kind="assistant", text=WAITING))
    ctx = context(arena=arena, transcript=transcript, host_root=leg.host_root)
    assert _ownership(ctx=ctx).reason == lib.OWNERSHIP_OWNED, "the arena is a leg its live keeper owns"
    assert gate_no_idle_wait.run(ctx=ctx).exit_code == 0, "an owned parked leg's wait is released (design D5)"
    leg.remove_record()
    twin = decide(arena=arena, transcript=transcript, host_root=leg.host_root)
    assert twin.exit_code == 2, "the record-less twin is refused as today"


@pytest.mark.parametrize(argnames=("edit", "reason"), argvalues=NOT_OWNED_CAUSES)
def test_a_parked_leg_its_live_keeper_does_not_own_is_refused_its_wait(
    arena: Path, tmp_path: Path, edit: Callable[[FleetLeg], None], reason: str
) -> None:
    """AC-2.1: the arena with one thing its record or heartbeat names changed is no owned leg, so its waiting text is
    refused as today; `fleet_ownership` names the cause."""
    leg = FleetLeg(arena=arena, host_root=tmp_path / HOST_ROOT_DIRNAME)
    edit(leg)
    transcript = write_transcript(tmp_path / "t.jsonl", record(kind="assistant", text=WAITING))
    ctx = context(arena=arena, transcript=transcript, host_root=leg.host_root)
    assert gate_no_idle_wait.run(ctx=ctx).exit_code == 2, reason
    assert _ownership(ctx=ctx).reason == reason


@pytest.mark.parametrize(
    argnames=("fleet_line", "replacement"), argvalues=list(FIELD_CAUSES.values()), ids=list(FIELD_CAUSES)
)
def test_a_parked_run_outside_the_fleet_rule_is_refused_its_wait(
    arena: Path, tmp_path: Path, fleet_line: str, replacement: str
) -> None:
    """AC-2.1: the owned leg's arena with its MODE not the fleet mode, or its PARKED_ON a placeholder, keeps a valid
    record and a live heartbeat, so `fleet_ownership` answers owned and only the field test can refuse the waiting
    text; it is refused as today. The owned leg's row is this row's exit-0 control."""
    state = PARKED_LEG_STATE.replace(fleet_line, replacement)
    assert state != PARKED_LEG_STATE, "the row replaces one line of the parked leg's state"
    leg = FleetLeg(arena=arena, host_root=tmp_path / HOST_ROOT_DIRNAME, state=state)
    transcript = write_transcript(tmp_path / "t.jsonl", record(kind="assistant", text=WAITING))
    ctx = context(arena=arena, transcript=transcript, host_root=leg.host_root)
    assert _ownership(ctx=ctx).reason == lib.OWNERSHIP_OWNED, "the record and the heartbeat still own the leg"
    assert gate_no_idle_wait.run(ctx=ctx).exit_code == 2, replacement


def test_a_parked_leg_with_no_resolvable_host_root_is_refused_its_wait(
    arena: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.1: given no host root, with `Path.home` raising RuntimeError, the context has no host root, so the arena's
    record under `tmp_path` releases nothing and its waiting text is refused."""
    FleetLeg(arena=arena, host_root=tmp_path / HOST_ROOT_DIRNAME)
    monkeypatch.setattr(target=Path, name="home", value=staticmethod(_home_unresolvable))
    transcript = write_transcript(tmp_path / "t.jsonl", record(kind="assistant", text=WAITING))
    ctx = context(arena=arena, transcript=transcript)
    assert gate_no_idle_wait.run(ctx=ctx).exit_code == 2
    assert ctx.host_root is None
