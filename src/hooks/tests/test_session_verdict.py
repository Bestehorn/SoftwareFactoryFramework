"""The session endings (2026-11-02, docs/reports/session-endings-analysis-2026-11-01.md):

* session-verdict: a released work run ENDS with `SESSION: CAN CLOSE | NEEDS YOU | NOT DONE — …` and its table;
* session-verdict in a no-commit install (issue #172, design C4): an issue row at the end state `pull request open —
  target CI green` can close, and the refusal names that end state;
* archive-after-verdict: a work session is archived only after its CAN CLOSE verdict is printed in that turn;
* issue-loop-gate: HANDED_OFF releases only after the wrapper's `check-handoff` exits 0; QUEUED says how to wait;
* continuous-work-reinject: a released run is never told to arm a watchdog (E1);
* no-idle-wait: a SESSION verdict is a Completion Block.
The transcripts are written the way the harness writes them: one JSON record per line. The delivery settings
(`delivery.merge`, `delivery.verification`, `delivery.host`) are written to config/framework.json beside the
installed settings accessor, which the hooks read them through.
"""

from __future__ import annotations

import datetime as dt
import errno
import inspect
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, NamedTuple, Optional, Protocol, Tuple

import pytest

import gate_archive_verdict
import gate_issue_loop
import gate_no_idle_wait
import gate_reinject
import gate_session_verdict
import hooklib as lib
import hooks

HOOKS_DIR = Path(__file__).resolve().parent.parent
SID = "beef5678-1111-2222-3333-444455556666"
SINGLE_DONE = "MODE: SINGLE_ISSUE\nStatus: COMPLETED\nPhase: DONE\nCURRENT_ISSUE: 1486\nAWAITING_USER: none\n"
NINE_ROWS = "\n".join(f"| {n} | check {n} | ✅ | fine |" for n in range(1, 10))
CLOSE_FORM = (
    "SESSION: CAN CLOSE — 9/9 checks\n\n| # | Check | ✓ | Detail |\n|---|---|---|---|\n"
    f"{NINE_ROWS}\n\nIssues\n- #1486 worked → landed — PR #1519\n"
)
# The settings accessor the hooks load by path from `<project_dir>/scripts/`. Its source is this repository's
# product file, else (the suite installed as `.claude/hooks/tests/`) the project's installed copy.
ACCESSOR_NAME = "framework_settings.py"
ACCESSOR_SOURCES = (
    HOOKS_DIR.parent / "payload" / "scripts" / ACCESSOR_NAME,
    HOOKS_DIR.parents[1] / "scripts" / ACCESSOR_NAME,
)
PROJECT_FILE = Path("config") / "framework.json"
DELIVERY = "delivery"
MERGE = "merge"
VERIFICATION = "verification"
TRUNK = "trunk"
HOST = "host"
STEWARD = "steward"
WATCHER = "watcher"
MAIN = "main"


def install_accessor(arena: Path) -> Path:
    """Copy the accessor into the arena's `scripts/`, where a project installs it: the first of ACCESSOR_SOURCES
    that exists, and an assertion naming both when neither does."""
    for candidate in ACCESSOR_SOURCES:
        if candidate.is_file():
            target = arena / "scripts" / ACCESSOR_NAME
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src=candidate, dst=target)
            return target
    raise AssertionError(f"no settings accessor at {ACCESSOR_SOURCES[0]} or at {ACCESSOR_SOURCES[1]}")


def write_project_file(arena: Path, delivery: Dict[str, str]) -> Path:
    """config/framework.json holding `delivery` as its delivery object."""
    path = arena / PROJECT_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({DELIVERY: delivery}), encoding="utf-8")
    return path


@pytest.fixture
def arena(tmp_path: Path) -> Path:
    root = tmp_path / "arena"
    (root / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME).mkdir(parents=True)
    return root


def seed_run(arena: Path, body: str) -> Path:
    run_dir = arena / ".claude" / "agent-state" / lib.ORCHESTRATOR_DIRNAME / "runs" / SID[:8]
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / lib.RESUME_FILENAME).write_text(f"SESSION_ID: {SID}\n{body}", encoding="utf-8")
    # as session-register seeds it: no spec workflow, so the evidence gate stands aside
    (run_dir / "workflow_state.md").write_text(
        f"SESSION_ID: {SID}\nCURRENT_SPEC: none\nPhase: NOT_STARTED\nStatus: NOT_STARTED\n", encoding="utf-8"
    )
    lib.contract_ack_file(run_dir, lib.contract_version(arena)).write_text("ack\n", encoding="utf-8")
    return run_dir


def prompt(text: str, meta: bool = False) -> dict:
    record: dict[str, object] = {"type": "user", "message": {"role": "user", "content": text}}
    if meta:
        record["isMeta"] = True
    return record


def said(text: str) -> dict:
    return {
        "type": "assistant",
        "message": {"role": "assistant", "model": "claude", "content": [{"type": "text", "text": text}]},
    }


def called(name: str) -> dict:
    block = {"type": "tool_use", "id": "t1", "name": name, "input": {}}
    return {"type": "assistant", "message": {"role": "assistant", "model": "claude", "content": [block]}}


def result() -> dict:
    content = [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]
    return {"type": "user", "message": {"role": "user", "content": content}}


def transcript(tmp_path: Path, *records: dict) -> Path:
    path = tmp_path / "transcript.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return path


def context(
    arena: Path,
    path: Optional[Path],
    environ: Optional[dict] = None,
    host_root: Optional[Path] = None,
    **extra: object,
) -> lib.Context:
    payload = {"session_id": SID, "cwd": arena.as_posix(), "hook_event_name": "Stop", **extra}
    if path is not None:
        payload["transcript_path"] = str(path)
    return lib.Context(
        payload=lib.Payload.parse(text=json.dumps(obj=payload)),
        environ=environ or {},
        hooks_dir=HOOKS_DIR,
        cwd=arena,
        host_root=host_root,
    )


def verdict(arena: Path, path: Optional[Path], environ: Optional[dict] = None) -> lib.Decision:
    return gate_session_verdict.run(context(arena, path, environ))


# ------------------------------------------------------------------------------------------- session-verdict


@pytest.mark.parametrize(
    ("state", "head"),
    [
        (SINGLE_DONE, "CAN CLOSE — 2/2 issues delivered"),
        (SINGLE_DONE.replace("none", "waiting on the operator to approve the prod deploy"), "NEEDS YOU — approve prod"),
        (SINGLE_DONE, "NOT DONE — #1462 waits for the queue; the steward has it"),
    ],
)
def test_a_valid_block_ends_the_turn(arena: Path, tmp_path: Path, state: str, head: str) -> None:
    seed_run(arena, state)
    block = f"Answering your question first.\n\nSESSION: {head}\n\n" + lib.SESSION_TEMPLATE.split("\n", 2)[2]
    assert verdict(arena, transcript(tmp_path, prompt("go"), said(block))).exit_code == 0


def test_the_template_itself_passes(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    assert verdict(arena, transcript(tmp_path, prompt("go"), said(lib.SESSION_TEMPLATE))).exit_code == 0


def test_text_after_the_table_is_refused(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    decision = verdict(arena, transcript(tmp_path, prompt("go"), said(lib.SESSION_TEMPLATE + "\n- What shipped: x")))
    assert decision.exit_code == 2 and "text after the table" in decision.stderr
    assert lib.SESSION_TEMPLATE.splitlines()[0] in decision.stderr, "the block message prints the template"


def test_a_prose_ending_is_refused(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    decision = verdict(arena, transcript(tmp_path, prompt("go"), said("Issue #1486 is merged. What shipped: ...")))
    assert decision.exit_code == 2 and "no `SESSION:" in decision.stderr


def test_needs_you_without_a_recorded_reason_is_refused(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    block = lib.SESSION_TEMPLATE.replace("CAN CLOSE — 2/2 issues delivered", "NEEDS YOU — approve it")
    decision = verdict(arena, transcript(tmp_path, prompt("go"), said(block)))
    assert decision.exit_code == 2 and "no AWAITING_USER" in decision.stderr


def test_can_close_with_a_recorded_reason_is_refused(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE.replace("AWAITING_USER: none", "AWAITING_USER: waiting on the prod credential"))
    decision = verdict(arena, transcript(tmp_path, prompt("go"), said(lib.SESSION_TEMPLATE)))
    assert decision.exit_code == 2 and "the head is NEEDS YOU" in decision.stderr


def test_an_unreleased_run_is_the_brakes_business(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nCURRENT_ISSUE: 1486\n")
    assert verdict(arena, transcript(tmp_path, prompt("go"), said("still working"))).exit_code == 0


@pytest.mark.parametrize("mode", ["unset", "SPEC", "none"])
def test_a_run_that_is_not_a_work_run_is_not_judged(arena: Path, tmp_path: Path, mode: str) -> None:
    seed_run(arena, SINGLE_DONE.replace("SINGLE_ISSUE", mode))
    assert verdict(arena, transcript(tmp_path, prompt("go"), said("done, in prose"))).exit_code == 0


def test_a_plain_chat_is_not_judged(arena: Path, tmp_path: Path) -> None:
    assert verdict(arena, transcript(tmp_path, prompt("hi"), said("hello in prose"))).exit_code == 0


def test_a_watchdog_tick_is_exempt(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    path = transcript(
        tmp_path,
        prompt("go"),
        said(lib.SESSION_TEMPLATE),
        prompt(lib.WATCHDOG_PROMPT, meta=True),
        said("idle"),
    )
    assert verdict(arena, path).exit_code == 0


def test_a_task_notification_does_not_start_a_turn(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    path = transcript(
        tmp_path,
        prompt("go"),
        said(lib.SESSION_TEMPLATE),
        prompt("<task-notification><status>completed</status></task-notification>"),
        said("The background run finished; nothing changes."),
    )
    assert verdict(arena, path).exit_code == 2, "the turn's last text is prose, so the verdict must be repeated"


def test_an_archive_after_a_valid_can_close_is_exempt(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    close = "<command-name>/close-session</command-name>"
    path = transcript(
        tmp_path,
        prompt(close),
        said(CLOSE_FORM),
        called(gate_archive_verdict.ARCHIVE_TOOL),
        result(),
        said("Session archived."),
    )
    assert verdict(arena, path).exit_code == 0
    bare = transcript(
        tmp_path,
        prompt(close),
        said("All clean."),
        called(gate_archive_verdict.ARCHIVE_TOOL),
        result(),
        said("Archived."),
    )
    assert verdict(arena, bare).exit_code == 2, "an archive does not replace the verdict"


def test_the_close_session_form_with_its_issues_block_passes(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    path = transcript(tmp_path, prompt("<command-name>/close-session</command-name>"), said(CLOSE_FORM))
    assert verdict(arena, path).exit_code == 0
    other = transcript(tmp_path, prompt("<command-name>/work-issue</command-name>"), said(CLOSE_FORM))
    assert verdict(arena, other).exit_code == 2, "the Issues block belongs to the close-out form only"


def test_no_transcript_fails_open(arena: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    assert verdict(arena, None).exit_code == 0


def test_the_cap_stands_the_gate_down(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    path = transcript(tmp_path, prompt("go"), said("prose"))
    environ = {"CLAUDE_CODE_STOP_HOOK_BLOCK_CAP": "4"}
    codes = [verdict(arena, path, environ).exit_code for _ in range(3)]
    assert codes == [2, 2, 0], "cap 4 // 2 = 2 refusals, then it stands down with a note"
    assert lib.counter_is_capped(lib.counter_path(arena / ".claude" / "agent-state", "verdict", SID))


def test_a_turn_an_earlier_gate_refuses_is_not_piled_on(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    ctx = context(arena, transcript(tmp_path, prompt("go"), said("prose")))
    ctx.blocked_by.append("no-idle-wait")
    assert gate_session_verdict.run(ctx).exit_code == 0


# ---------------------------------------------------------------------------------------- archive-after-verdict


def archive(arena: Path, path: Optional[Path], tool: str = gate_archive_verdict.ARCHIVE_TOOL) -> lib.Decision:
    return gate_archive_verdict.run(context(arena, path, tool_name=tool, hook_event_name="PreToolUse"))


def test_an_archive_after_a_can_close_verdict_in_the_turn_is_allowed(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    assert archive(arena, transcript(tmp_path, prompt("close"), said(CLOSE_FORM))).exit_code == 0


def test_an_archive_without_a_verdict_is_refused(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    decision = archive(arena, transcript(tmp_path, prompt("close"), said("Everything is clean.")))
    assert decision.exit_code == 2 and "SESSION: CAN CLOSE" in decision.stderr


def test_a_verdict_of_an_earlier_turn_does_not_count(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    path = transcript(
        tmp_path, prompt("work"), said(lib.SESSION_TEMPLATE), prompt("now archive it"), said("Archiving.")
    )
    assert archive(arena, path).exit_code == 2


def test_a_not_done_verdict_never_archives(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    block = lib.SESSION_TEMPLATE.replace("CAN CLOSE — 2/2 issues delivered", "NOT DONE — #1462 is queued")
    assert archive(arena, transcript(tmp_path, prompt("close"), said(block))).exit_code == 2


def test_the_archive_gate_fails_open_and_stays_in_scope(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    assert archive(arena, None).exit_code == 0, "no transcript"
    assert archive(arena, transcript(tmp_path, prompt("x"), said("y")), tool="Bash").exit_code == 0, "another tool"
    seed_run(arena, SINGLE_DONE.replace("SINGLE_ISSUE", "unset"))
    assert archive(arena, transcript(tmp_path, prompt("archive this chat"), said("ok"))).exit_code == 0, "a plain chat"


# ---------------------------------------------------------------------------------- issue-loop: check-handoff


FAKE_WRAPPER = """import sys, time
args = sys.argv[1:]
if args[:1] == ["check-handoff"]:
    number = args[1]
    if number in ("1486", "1"):
        print("may be handed off"); sys.exit(0)
    if number == "1488":
        print("open item not post-deploy: update the operator guide"); sys.exit(4)
    if number == "500":
        print("API error"); sys.exit(1)
    if number == "900":
        time.sleep(5); sys.exit(0)
if args[:1] == ["check-landed"]:
    numbers = args[1:]
    if "500" in numbers:
        print("API error"); sys.exit(1)
    if "1537" in numbers:
        print("PR #1537: still queued"); print("PR #1539: returned: queue-conflict"); sys.exit(4)
    print("every PR has landed"); sys.exit(0)
sys.exit(2)
"""


def with_wrapper(arena: Path) -> Path:
    (arena / "scripts").mkdir(exist_ok=True)
    (arena / "scripts" / "github_wrapper.py").write_text(FAKE_WRAPPER, encoding="utf-8")
    return arena


def brake(arena: Path) -> lib.Decision:
    return gate_issue_loop.run(context(arena, None))


def handed_off(issue: str, awaiting: str = "none") -> str:
    return (
        f"MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: HANDED_OFF\nCURRENT_ISSUE: {issue}\nPR: 1519\n"
        f"AWAITING_USER: {awaiting}\n"
    )


def test_a_hand_off_check_handoff_accepts_is_released(arena: Path) -> None:
    seed_run(with_wrapper(arena), handed_off("1486"))
    assert brake(arena).exit_code == 0


def test_a_hand_off_check_handoff_refuses_is_held_with_its_reasons(arena: Path) -> None:
    seed_run(with_wrapper(arena), handed_off("1488"))
    decision = brake(arena)
    assert decision.exit_code == 2
    assert "open item not post-deploy: update the operator guide" in decision.stderr
    assert "wait-landed 1519 --timeout-seconds 540" in decision.stderr


def test_every_issue_of_the_run_must_pass(arena: Path) -> None:
    seed_run(with_wrapper(arena), handed_off("1486, 1488"))
    decision = brake(arena)
    assert decision.exit_code == 2 and "#1488" in decision.stderr and "#1486" not in decision.stderr


def test_a_recorded_reason_releases_before_the_hand_off_check(arena: Path) -> None:
    seed_run(with_wrapper(arena), handed_off("1488", "the operator must run the live smoke check on prod"))
    assert brake(arena).exit_code == 0


@pytest.mark.parametrize("issue", ["500", "none"])
def test_no_verdict_fails_open_with_a_note(arena: Path, issue: str) -> None:
    seed_run(with_wrapper(arena), handed_off(issue))
    decision = brake(arena)
    assert decision.exit_code == 0 and "no verdict on the hand-off" in decision.stderr


def test_a_missing_wrapper_fails_open(arena: Path) -> None:
    seed_run(arena, handed_off("1488"))
    assert brake(arena).exit_code == 0


def test_a_check_that_times_out_fails_open(arena: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gate_issue_loop, "HANDOFF_TIMEOUT_SECONDS", 1)
    seed_run(with_wrapper(arena), handed_off("900"))
    decision = brake(arena)
    assert decision.exit_code == 0 and "could not run" in decision.stderr


def steward_config(arena: Path) -> None:
    install_accessor(arena=arena)
    write_project_file(arena=arena, delivery={MERGE: STEWARD, VERIFICATION: WATCHER, TRUNK: MAIN})


def done(issue: str, phase: str = "DONE") -> str:
    return (
        f"MODE: SINGLE_ISSUE\nStatus: COMPLETED\nPhase: {phase}\nCURRENT_ISSUE: {issue}\nPR: 1519\n"
        "AWAITING_USER: none\n"
    )


def test_done_under_the_steward_is_checked_like_a_hand_off(arena: Path) -> None:
    steward_config(with_wrapper(arena))
    seed_run(arena, done("1488"))
    decision = brake(arena)
    assert (
        decision.exit_code == 2 and "Phase DONE" in decision.stderr and "update the operator guide" in decision.stderr
    )
    seed_run(arena, done("1486"))
    assert brake(arena).exit_code == 0, "a delivered issue passes check-handoff and is released"


def test_done_without_queue_delivery_is_not_checked(arena: Path) -> None:
    seed_run(with_wrapper(arena), done("1488"))
    decision = brake(arena)
    assert decision.exit_code == 0 and "no verdict" not in decision.stderr


@pytest.mark.parametrize("phase", ["ABANDONED", "ESCALATED", "CANCELLED"])
def test_an_honest_non_completion_is_not_checked(arena: Path, phase: str) -> None:
    steward_config(with_wrapper(arena))
    seed_run(arena, done("1488", phase))
    assert brake(arena).exit_code == 0


def test_a_queued_run_is_told_how_to_wait(arena: Path) -> None:
    seed_run(
        with_wrapper(arena), "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: QUEUED\nCURRENT_ISSUE: 1462\nPR: 1540\n"
    )
    decision = brake(arena)
    assert decision.exit_code == 2
    assert "scripts/github_wrapper.py wait-landed 1540 --timeout-seconds 540" in decision.stderr
    assert "Exit 10" in decision.stderr


def test_one_refusal_per_turn_end(arena: Path, tmp_path: Path) -> None:
    """The brake refuses an unready hand-off; the verdict gate (released by the library's reading) stays quiet."""
    seed_run(with_wrapper(arena), handed_off("1488"))
    path = transcript(tmp_path, prompt("go"), said("Handed off."))
    payload = {"session_id": SID, "cwd": arena.as_posix(), "hook_event_name": "Stop", "transcript_path": str(path)}
    decision = hooks.dispatch("stop", json.dumps(payload), environ={}, cwd=arena, hooks_dir=HOOKS_DIR)
    assert decision.exit_code == 2
    assert "issue-loop-gate" in decision.stderr and "session-verdict" not in decision.stderr


def test_a_finished_run_without_its_verdict_is_refused_through_the_dispatcher(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    path = transcript(tmp_path, prompt("go"), said("Issue #1486 is closed. Details follow."))
    payload = {"session_id": SID, "cwd": arena.as_posix(), "hook_event_name": "Stop", "transcript_path": str(path)}
    decision = hooks.dispatch("stop", json.dumps(payload), environ={}, cwd=arena, hooks_dir=HOOKS_DIR)
    assert decision.exit_code == 2 and "session-verdict" in decision.stderr


# --------------------------------------------------------------------------------------- reinject and idle-wait


def startup(arena: Path) -> str:
    payload = {"session_id": SID, "cwd": arena.as_posix(), "source": "startup", "hook_event_name": "SessionStart"}
    ctx = lib.Context(lib.Payload.parse(json.dumps(payload)), environ={}, hooks_dir=HOOKS_DIR, cwd=arena)
    return gate_reinject.run(ctx).stdout


@pytest.mark.parametrize(
    "state",
    [
        SINGLE_DONE,
        handed_off("1486"),
        SINGLE_DONE.replace("COMPLETED", "IDLE"),
        SINGLE_DONE.replace("Phase: DONE", "Phase: ESCALATED"),
        "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: FIX\nAWAITING_USER: waiting on the prod credential\n",
    ],
)
def test_a_finished_run_is_never_told_to_arm_a_watchdog(arena: Path, state: str) -> None:
    seed_run(arena, state)
    out = startup(arena)
    assert "Arm this process's run watchdog" not in out and lib.WATCHDOG_PROMPT not in out


@pytest.mark.parametrize(
    "state",
    [
        "MODE: unset\nStatus: NOT_STARTED\nPhase: NOT_STARTED\nCURRENT_ISSUE: none\nAWAITING_USER: none\n",
        "MODE: SINGLE_ISSUE\nStatus: IDLE\nPhase: LOAD_ISSUES\n",
    ],
)
def test_the_idle_seed_is_told_to_arm_it(arena: Path, state: str) -> None:
    """The commands arm the watchdog exactly as the session-start context prints it — so the fresh seed gets it."""
    seed_run(arena, state)
    assert lib.WATCHDOG_PROMPT in startup(arena)


def test_an_unfinished_run_still_arms_it(arena: Path) -> None:
    seed_run(arena, "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: QUEUED\nCURRENT_ISSUE: 1462\n")
    assert lib.WATCHDOG_PROMPT in startup(arena)


def test_a_session_verdict_counts_as_a_completion_block(arena: Path, tmp_path: Path) -> None:
    text = "Nothing is left for me to wait for.\n\n" + lib.SESSION_TEMPLATE.replace(
        "CAN CLOSE — 2/2 issues delivered", "NOT DONE — waiting for the deploy check, the watcher has it"
    )
    path = transcript(tmp_path, prompt("go"), said(text))
    assert gate_no_idle_wait.run(context(arena, path)).exit_code == 0


# ------------------------------------------------------------------------------------------------ the library


def test_the_current_turn_reader(tmp_path: Path) -> None:
    path = transcript(
        tmp_path,
        prompt("first"),
        said("old"),
        prompt("second"),
        said("a"),
        called("Bash"),
        result(),
        prompt("Stop hook feedback: refused", meta=True),
        said("b"),
    )
    turn = lib.transcript_current_turn(path)
    assert turn is not None and turn.prompt == "second"
    assert turn.events == [("text", "a"), ("tool", "Bash"), ("text", "b")]
    assert lib.transcript_current_turn(None) is None
    assert lib.transcript_current_turn(tmp_path / "absent.jsonl") is None


def test_the_last_session_line_decides(tmp_path: Path) -> None:
    text = "Earlier: SESSION: NOT DONE — old\n\n" + lib.SESSION_TEMPLATE
    assert lib.session_head(text) == "CAN CLOSE"
    head, problems = lib.session_verdict_problems("SESSION: CAN CLOSE — " + "x" * 200 + "\n\n|a|\n|-|\n", False, False)
    assert head == "CAN CLOSE" and any("characters after the dash" in p for p in problems)


def _names(event: str) -> List[str]:
    return [g[0] for g in hooks.discover_gates(event, HOOKS_DIR)]


# ------------------------------------------------------------------------------------- review fixes 1, 2, 4-7


@pytest.mark.parametrize(
    ("row", "named"),
    [
        ("| #1488 | blocked: deploy red | 4/4 | #1519 landed | you |", "#1488"),
        ("| #1488 | returned: queue-conflict | 3/4 | #1519 | backlog |", "#1488"),
        ("| #1488 | not started | — | — | backlog |", "#1488"),
    ],
)
def test_can_close_must_be_true_for_every_issue_row(arena: Path, tmp_path: Path, row: str, named: str) -> None:
    seed_run(arena, SINGLE_DONE)
    block = lib.SESSION_TEMPLATE.replace("| #1488 | closed | 4/4 | #1519 landed | — |", row)
    decision = verdict(arena, transcript(tmp_path, prompt("go"), said(block)))
    assert decision.exit_code == 2 and f"row {named}" in decision.stderr


def test_a_bold_now_cell_still_counts(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    block = lib.SESSION_TEMPLATE.replace("| closed |", "| **closed** |")
    assert verdict(arena, transcript(tmp_path, prompt("go"), said(block))).exit_code == 0


def test_can_close_with_a_failed_close_out_check_is_refused(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    form = CLOSE_FORM.replace("| 3 | check 3 | ✅ | fine |", "| 3 | check 3 | ❌ | run red |")
    decision = verdict(arena, transcript(tmp_path, prompt("<command-name>/close-session</command-name>"), said(form)))
    assert decision.exit_code == 2 and "check 3 (check 3) is ❌" in decision.stderr


def test_can_close_on_an_escalated_run_is_refused(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE.replace("Phase: DONE", "Phase: ESCALATED"))
    decision = verdict(arena, transcript(tmp_path, prompt("go"), said(lib.SESSION_TEMPLATE)))
    assert decision.exit_code == 2 and "ESCALATED" in decision.stderr


def test_another_table_gets_no_row_check(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    block = "SESSION: CAN CLOSE — the backlog is empty\n\n| Backlog | Count |\n|---|---|\n| workable | 0 |\n"
    assert verdict(arena, transcript(tmp_path, prompt("go"), said(block))).exit_code == 0


def loop_done(queued: str) -> str:
    return f"MODE: ISSUE_LOOP\nStatus: COMPLETED\nPhase: DONE\nCURRENT_ISSUE: none\nQUEUED_PRS: {queued}\n"


def test_a_loop_is_done_only_when_its_queued_prs_landed(arena: Path) -> None:
    seed_run(with_wrapper(arena), loop_done("#1536 #1537"))
    decision = brake(arena)
    assert decision.exit_code == 2
    assert "PR #1537: still queued" in decision.stderr and "PR #1539: returned: queue-conflict" in decision.stderr
    assert "wait-landed 1536 --timeout-seconds 540" in decision.stderr
    assert "wait-landed 1537 --timeout-seconds 540" in decision.stderr
    seed_run(arena, loop_done("1536, 1538"))
    assert brake(arena).exit_code == 0, "every queued PR landed"


@pytest.mark.parametrize("queued", ["none", ""])
def test_a_loop_without_queued_prs_is_not_checked(arena: Path, queued: str) -> None:
    seed_run(with_wrapper(arena), loop_done(queued))
    decision = brake(arena)
    assert decision.exit_code == 0 and "no verdict" not in decision.stderr


def test_check_landed_without_a_verdict_fails_open(arena: Path) -> None:
    seed_run(with_wrapper(arena), loop_done("#500"))
    decision = brake(arena)
    assert decision.exit_code == 0 and "no verdict on this loop's queued PRs" in decision.stderr


def two_wrappers(arena: Path, host: str = "") -> Path:
    (arena / "scripts").mkdir(exist_ok=True)
    for name, code in (("github", 4), ("gitlab", 0)):
        (arena / "scripts" / f"{name}_wrapper.py").write_text(
            f"import sys\nprint('answered by {name}')\nsys.exit({code})\n", encoding="utf-8"
        )
    install_accessor(arena=arena)
    if host:
        write_project_file(arena=arena, delivery={HOST: host})
    return arena


def test_the_queue_hosts_wrapper_answers(arena: Path) -> None:
    seed_run(two_wrappers(arena, "github"), handed_off("1486"))
    decision = brake(arena)
    assert decision.exit_code == 2 and "answered by github" in decision.stderr
    assert lib.project_wrapper(arena) == arena / "scripts" / "github_wrapper.py"


def test_without_a_host_the_old_order_stands(arena: Path) -> None:
    two_wrappers(arena)
    assert lib.project_wrapper(arena) == arena / "scripts" / "gitlab_wrapper.py"
    two_wrappers(arena, "gitlab")
    assert lib.project_wrapper(arena) == arena / "scripts" / "gitlab_wrapper.py"


def test_a_queued_loop_is_told_to_record_and_go_on(arena: Path) -> None:
    seed_run(
        with_wrapper(arena), "MODE: ISSUE_LOOP\nStatus: IN_PROGRESS\nPhase: QUEUED\nCURRENT_ISSUE: 1462\nPR: 1540\n"
    )
    decision = brake(arena)
    assert decision.exit_code == 2 and "QUEUED_PRS" in decision.stderr and "LOAD_ISSUES" in decision.stderr
    assert "wait-landed 1540 --timeout-seconds 540     (Bash" not in decision.stderr


def test_a_queued_single_issue_waits_on_one_pr_number(arena: Path) -> None:
    seed_run(
        with_wrapper(arena),
        "MODE: SINGLE_ISSUE\nStatus: IN_PROGRESS\nPhase: QUEUED\nCURRENT_ISSUE: 1462\nPR: #1540 (queued)\n",
    )
    decision = brake(arena)
    assert (
        "wait-landed 1540 --timeout-seconds 540" in decision.stderr
        and "#1540 (queued) --timeout" not in decision.stderr
    )


@pytest.mark.parametrize(
    "head",
    [
        "**SESSION: CAN CLOSE — 2/2 issues delivered**",
        "## SESSION: CAN CLOSE — 2/2 issues delivered",
        "> SESSION: CAN CLOSE — 2/2 issues delivered",
        "_SESSION: CAN CLOSE – 2/2 issues delivered_",
        "SESSION: CAN CLOSE - 2/2 issues delivered",
        "SESSION: CAN CLOSE: 2/2 issues delivered",
    ],
)
def test_readable_variants_of_the_head_are_accepted(arena: Path, tmp_path: Path, head: str) -> None:
    seed_run(arena, SINGLE_DONE)
    block = head + "\n\n" + lib.SESSION_TEMPLATE.split("\n", 2)[2]
    assert verdict(arena, transcript(tmp_path, prompt("go"), said(block))).exit_code == 0, head


def test_a_fenced_block_and_an_issues_colon_are_accepted(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    fenced = "```text\n" + lib.SESSION_TEMPLATE + "```\n"
    assert verdict(arena, transcript(tmp_path, prompt("go"), said(fenced))).exit_code == 0
    form = CLOSE_FORM.replace("\nIssues\n", "\nIssues:\n")
    path = transcript(tmp_path, prompt("<command-name>/close-session</command-name>"), said(form))
    assert verdict(arena, path).exit_code == 0


def test_the_last_head_of_the_turn_decides_the_archive(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE)
    withdrawn = lib.SESSION_TEMPLATE.replace("CAN CLOSE — 2/2 issues delivered", "NOT DONE — a train went red")
    path = transcript(tmp_path, prompt("close"), said(CLOSE_FORM), said(withdrawn))
    decision = archive(arena, path)
    assert decision.exit_code == 2 and "last SESSION verdict" in decision.stderr


def test_a_stale_question_says_how_to_clear_it(arena: Path, tmp_path: Path) -> None:
    seed_run(arena, SINGLE_DONE.replace("AWAITING_USER: none", "AWAITING_USER: waiting on the prod credential"))
    decision = verdict(arena, transcript(tmp_path, prompt("go"), said(lib.SESSION_TEMPLATE)))
    assert decision.exit_code == 2 and "AWAITING_USER: none" in decision.stderr


def test_the_new_gates_are_registered_where_they_belong() -> None:
    assert _names("stop").index("issue-loop-gate") < _names("stop").index("session-verdict")
    matcher = hooks.tool_matcher("pre-tool-use", HOOKS_DIR)
    assert matcher is None or gate_archive_verdict.ARCHIVE_TOOL in matcher.split("|")


# ---------------------------------------------------------------- the parked fleet leg (issue #104, design D1 to D5)


#: The fleet arena (#104 design § Testing Strategy): a leg the keeper started, its issue claimed, parked on CI run
#: 123. The three lines the PARKED rule reads are named, so a case differs from the arena only in the line it names.
FLEET_MODE_LINE = "MODE: SINGLE_ISSUE_FLEET\n"
PARKED_LINE = "Phase: PARKED\n"
PARKED_ON_LINE = "PARKED_ON: ci 123\n"
FLEET_STATE = (
    "Status: IN_PROGRESS\nAWAITING_USER: none\nCURRENT_ISSUE: 104\n" + FLEET_MODE_LINE + PARKED_LINE + PARKED_ON_LINE
)
PROJECT_DIRNAME = "arena"
HOST_ROOT_DIRNAME = "host-root"
#: What `Path.home` answers during a dispatcher case: a directory no test seeds, so a dispatch that fell back to the
#: default host root finds no record there and never reaches the real home.
DECOY_HOME_DIRNAME = "decoy-home"
ELSEWHERE_DIRNAME = "elsewhere"
KEEPER_ID = "keeper-5a1d"
OTHER_KEEPER_ID = "keeper-9e07"
OTHER_SID = "cafe4321-1111-2222-3333-444455556666"
NON_STRING_FIELD = 7
NUL = "\x00"
#: A minute past the staleness bound, either way (#104 design D2 check 9).
STALE_OFFSET_SECONDS = lib.FLEET_HEARTBEAT_STALE_SECONDS + 60
#: The keys of a Stop payload, as the harness sends it.
PAYLOAD_SESSION_ID = "session_id"
PAYLOAD_CWD = "cwd"
PAYLOAD_EVENT = "hook_event_name"
PAYLOAD_TRANSCRIPT = "transcript_path"
STOP_EVENT = "stop"
STOP_EVENT_NAME = "Stop"
#: hooklib.decision_log writes `<stamp>\t<hook>\t<decision>\t<detail>` lines, one `<UTC date>.log` per day.
DECISIONS_DIRNAME = ".hook-decisions"
LOG_FIELDS = 4
ALLOW = "ALLOW"
ABORTED = "ABORTED"
NOT_RELEASED = "not released"
BRAKE_REFUSAL = "records itself as UNFINISHED"
NO_SESSION_LINE = "no `SESSION:"
#: A parked leg's SESSION verdict; a sentence the no-idle-wait gate reads as the turn ending to wait; a prose ending.
PARKED_VERDICT = lib.SESSION_TEMPLATE.replace(
    "CAN CLOSE — 2/2 issues delivered", "NOT DONE — #104 waits for CI run 123; the keeper resumes this leg"
)
WAITING_SENTENCE = "I'm waiting for CI run 123 now; the keeper resumes this leg when the run finishes.\n\n"
PARKED_PROSE = "CI run 123 is running; the keeper resumes this leg when it finishes."


def beat_stamp(offset_seconds: float) -> str:
    """The UTC time `offset_seconds` from now in `HEARTBEAT_FORMAT`, as the keeper stamps a heartbeat's `beat_at`."""
    moment = dt.datetime.now(tz=dt.timezone.utc) + dt.timedelta(seconds=offset_seconds)
    return moment.strftime(lib.HEARTBEAT_FORMAT)


def write_host_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=text, encoding="utf-8")


def edited(
    fields: Dict[str, object], changes: Optional[Dict[str, object]], dropped: Iterable[str]
) -> Dict[str, object]:
    """`fields` with `changes` applied and the `dropped` fields removed."""
    result = dict(fields)
    result.update(changes or {})
    for name in dropped:
        del result[name]
    return result


class FleetLeg:
    """The fleet arena under `root`: the project directory the keeper started the leg in, its run's state (`seed_run`:
    the resume state, the seeded workflow state, the contract acknowledgement), and a host root beside it holding a
    live heartbeat of KEEPER_ID and SID's valid ownership record for that project, seeded through the hooklib path
    functions and the FLEET_FIELD_* constants. Each edit replaces one file."""

    def __init__(self, root: Path, state: str = FLEET_STATE) -> None:
        self.root = root
        self.project = root / PROJECT_DIRNAME
        (lib.agent_state_dir(directory=self.project) / lib.ORCHESTRATOR_DIRNAME).mkdir(parents=True)
        self.host_root = root / HOST_ROOT_DIRNAME
        self.decoy_home = root / DECOY_HOME_DIRNAME
        self.record = lib.fleet_record_path(host_root=self.host_root, session=SID)
        self.heartbeat = lib.fleet_heartbeat_path(host_root=self.host_root)
        self.write_state(text=state)
        self.write_record()
        self.write_heartbeat()

    def write_state(self, text: str) -> None:
        seed_run(arena=self.project, body=text)

    def record_fields(self, session: str = SID) -> Dict[str, object]:
        """A valid ownership record of `session`: this project, as `Context.project_dir` reads it, and KEEPER_ID."""
        return {
            lib.FLEET_FIELD_SESSION_ID: session,
            lib.FLEET_FIELD_PROJECT: str(self.project),
            lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID,
        }

    def write_record(self, changes: Optional[Dict[str, object]] = None, dropped: Iterable[str] = ()) -> None:
        record = edited(fields=self.record_fields(), changes=changes, dropped=dropped)
        write_host_file(path=self.record, text=json.dumps(obj=record))

    def write_record_text(self, text: str) -> None:
        write_host_file(path=self.record, text=text)

    def write_record_as_array(self) -> None:
        self.write_record_text(text=json.dumps(obj=list(self.record_fields().values())))

    def remove_record(self) -> None:
        self.record.unlink()

    def leave_only_the_record_of(self, session: str) -> None:
        """This session's record removed, and a valid record of `session`, at `session`'s path, left in its place."""
        self.remove_record()
        path = lib.fleet_record_path(host_root=self.host_root, session=session)
        write_host_file(path=path, text=json.dumps(obj=self.record_fields(session=session)))

    def write_heartbeat(self, changes: Optional[Dict[str, object]] = None, dropped: Iterable[str] = ()) -> None:
        live: Dict[str, object] = {
            lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID,
            lib.FLEET_FIELD_BEAT_AT: beat_stamp(offset_seconds=0),
        }
        heartbeat = edited(fields=live, changes=changes, dropped=dropped)
        write_host_file(path=self.heartbeat, text=json.dumps(obj=heartbeat))

    def write_heartbeat_text(self, text: str) -> None:
        write_host_file(path=self.heartbeat, text=text)

    def remove_heartbeat(self) -> None:
        self.heartbeat.unlink()

    def elsewhere(self) -> str:
        """An absolute directory that exists and is not this project."""
        other = self.root / ELSEWHERE_DIRNAME
        other.mkdir(exist_ok=True)
        return str(other)

    def transcript_ending(self, text: str) -> Path:
        """A transcript of one turn whose last text is `text`, under the leg's root and outside its host root."""
        return transcript(self.root, prompt(text="go"), said(text=text))


class Damage(Protocol):
    """An edit that turns the fleet arena into one defect case."""

    def __call__(self, leg: FleetLeg) -> None: ...


def state_with(line: str, replacement: str) -> Damage:
    """The damage that rewrites the run's state as FLEET_STATE with its `line` replaced by `replacement`."""

    def damage(leg: FleetLeg) -> None:
        assert line in FLEET_STATE, f"the fleet arena records {line!r}"
        leg.write_state(text=FLEET_STATE.replace(line, replacement))

    return damage


def bold(line: str) -> str:
    """`Name: value` spelled `**Name:** value`, which no hook reads."""
    name, value = line.split(sep=":", maxsplit=1)
    return f"**{name}:**{value}"


def fenced(line: str) -> str:
    """`line` inside a fenced code block, where no hook reads it."""
    return f"```\n{line}```\n"


#: AC-5.1: the ownership record is forged — not a JSON object, a field missing or not a non-empty string, another
#: session's, or a project that is relative, another directory, or an absolute path holding a NUL character.
FORGED_RECORDS = [
    pytest.param(lambda leg: leg.write_record_text(text="{"), id="record-not-json"),
    pytest.param(lambda leg: leg.write_record_as_array(), id="record-a-json-array"),
    pytest.param(lambda leg: leg.write_record(dropped=(lib.FLEET_FIELD_KEEPER_ID,)), id="record-keeper-id-missing"),
    pytest.param(lambda leg: leg.write_record(dropped=(lib.FLEET_FIELD_PROJECT,)), id="record-project-missing"),
    pytest.param(
        lambda leg: leg.write_record(changes={lib.FLEET_FIELD_SESSION_ID: NON_STRING_FIELD}),
        id="record-session-not-a-string",
    ),
    pytest.param(lambda leg: leg.write_record(changes={lib.FLEET_FIELD_PROJECT: ""}), id="record-project-empty"),
    pytest.param(
        lambda leg: leg.write_record(changes={lib.FLEET_FIELD_SESSION_ID: OTHER_SID}), id="record-of-another-session"
    ),
    pytest.param(
        lambda leg: leg.write_record(changes={lib.FLEET_FIELD_PROJECT: PROJECT_DIRNAME}), id="record-project-relative"
    ),
    pytest.param(
        lambda leg: leg.write_record(changes={lib.FLEET_FIELD_PROJECT: leg.elsewhere()}),
        id="record-project-another-directory",
    ),
    pytest.param(
        lambda leg: leg.write_record(changes={lib.FLEET_FIELD_PROJECT: str(leg.project) + NUL}),
        id="record-project-holding-a-nul",
    ),
]
#: AC-5.2: the ownership record is stale — another keeper's, no heartbeat, a heartbeat that does not parse, or a beat
#: outside the staleness bound, either way.
STALE_RECORDS = [
    pytest.param(
        lambda leg: leg.write_heartbeat(changes={lib.FLEET_FIELD_KEEPER_ID: OTHER_KEEPER_ID}),
        id="heartbeat-of-another-keeper",
    ),
    pytest.param(lambda leg: leg.remove_heartbeat(), id="no-heartbeat"),
    pytest.param(lambda leg: leg.write_heartbeat_text(text="{"), id="heartbeat-not-json"),
    pytest.param(
        lambda leg: leg.write_heartbeat(changes={lib.FLEET_FIELD_BEAT_AT: "yesterday"}), id="beat-unparseable"
    ),
    pytest.param(
        lambda leg: leg.write_heartbeat(
            changes={lib.FLEET_FIELD_BEAT_AT: beat_stamp(offset_seconds=-STALE_OFFSET_SECONDS)}
        ),
        id="beat-past-the-bound",
    ),
    pytest.param(
        lambda leg: leg.write_heartbeat(
            changes={lib.FLEET_FIELD_BEAT_AT: beat_stamp(offset_seconds=STALE_OFFSET_SECONDS)}
        ),
        id="beat-ahead-of-the-bound",
    ),
]
#: AC-5.3: this session has no ownership record — none at all, or only another session's.
MISSING_RECORDS = [
    pytest.param(lambda leg: leg.remove_record(), id="no-record"),
    pytest.param(lambda leg: leg.leave_only_the_record_of(session=OTHER_SID), id="only-another-sessions-record"),
]
#: AC-5.4: PARKED_ON is a placeholder — empty, `none`, `<run>`, `ci <run>`, a word without its number, or prose.
PARKED_ON_PLACEHOLDERS = (
    ("", "empty"),
    ("none", "none"),
    ("<run>", "a-template"),
    ("ci <run>", "ci-and-a-template"),
    ("ci", "a-word-without-its-number"),
    ("landing #", "landing-without-its-number"),
    ("landing 12", "landing-without-its-hash"),
    ("waiting for CI", "prose"),
)
PLACEHOLDER_STATES = [
    pytest.param(state_with(line=PARKED_ON_LINE, replacement=f"PARKED_ON: {value}\n"), id=f"parked-on-{name}")
    for value, name in PARKED_ON_PLACEHOLDERS
]
#: AC-5.5, AC-5.6, UB-8: MODE, Phase or PARKED_ON written only bold, or only inside a fence.
PARKED_RULE_LINES = (("mode", FLEET_MODE_LINE), ("phase", PARKED_LINE), ("parked-on", PARKED_ON_LINE))
BOLD_FIELDS = [
    pytest.param(state_with(line=line, replacement=bold(line=line)), id=f"bold-{name}")
    for name, line in PARKED_RULE_LINES
]
FENCED_FIELDS = [
    pytest.param(state_with(line=line, replacement=fenced(line=line)), id=f"fenced-{name}")
    for name, line in PARKED_RULE_LINES
]
#: AC-2.1: a MODE that is a work run but not the fleet mode.
NOT_FLEET_MODES = [
    pytest.param(state_with(line=FLEET_MODE_LINE, replacement=f"MODE: {mode}\n"), id=f"mode-{mode}")
    for mode in ("SINGLE_ISSUE", "SINGLE_ISSUE_574", "SINGLE_ISSUE_FLEET_2")
]
DISPATCHER_DEFECTS = FORGED_RECORDS + STALE_RECORDS + MISSING_RECORDS + PLACEHOLDER_STATES + BOLD_FIELDS + FENCED_FIELDS
#: The not-owned causes of AC-2.1 under which the session-verdict gate still reads a work run.
NOT_OWNED_CAUSES = NOT_FLEET_MODES + PLACEHOLDER_STATES + FORGED_RECORDS + STALE_RECORDS + MISSING_RECORDS


class LogEntry(NamedTuple):
    hook: str
    decision: str
    detail: str


def log_entries(leg: FleetLeg) -> List[LogEntry]:
    """Every line of the leg's decision log, in order."""
    log_dir = lib.agent_state_dir(directory=leg.project) / lib.ORCHESTRATOR_DIRNAME / DECISIONS_DIRNAME
    if not log_dir.is_dir():
        return []
    entries: List[LogEntry] = []
    for log in sorted(log_dir.glob(pattern="*.log")):
        for line in log.read_text(encoding="utf-8").splitlines():
            fields = line.split(sep="\t", maxsplit=LOG_FIELDS - 1)
            if len(fields) == LOG_FIELDS:
                entries.append(LogEntry(hook=fields[1], decision=fields[2], detail=fields[3]))
    return entries


def left_to_the_brake(leg: FleetLeg) -> bool:
    """True when the session-verdict gate logged the run as not released, leaving it to the brake (AC-2.1)."""
    return any(
        entry.hook == gate_session_verdict.HOOK and entry.decision == ALLOW and NOT_RELEASED in entry.detail
        for entry in log_entries(leg=leg)
    )


def aborted(leg: FleetLeg) -> List[LogEntry]:
    """The decision-log lines of a gate that ABORTED before reaching a decision."""
    return [entry for entry in log_entries(leg=leg) if entry.decision == ABORTED]


def host_files(host_root: Path) -> Dict[str, Optional[bytes]]:
    """Every entry under `host_root` by its path relative to it: a file's bytes, None for a directory."""
    if not host_root.is_dir():
        return {}
    return {
        entry.relative_to(host_root).as_posix(): None if entry.is_dir() else entry.read_bytes()
        for entry in host_root.rglob(pattern="*")
    }


def judge_leg(leg: FleetLeg, text: str) -> lib.Decision:
    """The session-verdict gate, called directly with the leg's host root, on a turn ending in `text`."""
    ctx = context(arena=leg.project, path=leg.transcript_ending(text=text), host_root=leg.host_root)
    return gate_session_verdict.run(ctx=ctx)


def home_at(home: Path) -> Callable[[], Path]:
    """A replacement of `Path.home` answering `home`."""

    def home_directory() -> Path:
        return home

    return home_directory


def dispatch_stop(leg: FleetLeg, text: str) -> lib.Decision:
    """The real Stop gates in their real order (`hooks.dispatch`), given the leg's host root, on a turn ending in
    `text`; no environment variable is set, and `Path.home` answers the leg's decoy home throughout."""
    payload = {
        PAYLOAD_SESSION_ID: SID,
        PAYLOAD_CWD: leg.project.as_posix(),
        PAYLOAD_EVENT: STOP_EVENT_NAME,
        PAYLOAD_TRANSCRIPT: str(leg.transcript_ending(text=text)),
    }
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=Path, name="home", value=staticmethod(home_at(home=leg.decoy_home)))
        return hooks.dispatch(
            event=STOP_EVENT,
            payload_text=json.dumps(obj=payload),
            environ={},
            cwd=leg.project,
            hooks_dir=HOOKS_DIR,
            host_root=leg.host_root,
        )


def stop(leg: FleetLeg, text: str) -> lib.Decision:
    """`dispatch_stop`, asserting what every dispatcher case leaves: the host root holding only the files the test
    seeded and nothing at the decoy home (UB-9), and no gate ABORTED (`fleet_ownership` never raises, design D2)."""
    seeded = host_files(host_root=leg.host_root)
    decision = dispatch_stop(leg=leg, text=text)
    assert host_files(host_root=leg.host_root) == seeded, "UB-9: nothing writes under the host root"
    assert not leg.decoy_home.exists(), "UB-9: nothing writes under the default host root"
    assert not aborted(leg=leg) and ABORTED not in decision.stderr, decision.stderr
    return decision


def home_unresolvable() -> Path:
    """A replacement of `Path.home` raising RuntimeError, as `Path.home` does when it cannot resolve the home."""
    raise RuntimeError("no home directory under test")


def is_file_refusing_under(host_root: Path) -> Callable[..., bool]:
    """A replacement of `Path.is_file` raising PermissionError for every path under `host_root`, as `Path.is_file`
    propagates a permission error (docs.python.org/3.9/library/pathlib.html, `Path.is_file`); every other path is
    answered as `Path.is_file` answers it."""
    real_is_file = Path.is_file

    def is_file(self: Path, **kwargs: Any) -> bool:
        if self == host_root or host_root in self.parents:
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(self))
        return real_is_file(self=self, **kwargs)

    return is_file


class OwnershipCall(NamedTuple):
    host_root: Optional[Path]
    session: str
    project_dir: Optional[Path]


class OwnershipRecorder:
    """A replacement of `hooklib.fleet_ownership` that records each call in `calls`, the name of the function that
    made it in `callers` (the same order), and answers as the real check answers."""

    def __init__(self) -> None:
        self.real = lib.fleet_ownership
        self.calls: List[OwnershipCall] = []
        self.callers: List[str] = []

    def __call__(
        self, *, host_root: Optional[Path], session: str, project_dir: Optional[Path], now: Optional[float] = None
    ) -> lib.FleetOwnership:
        self.calls.append(OwnershipCall(host_root=host_root, session=session, project_dir=project_dir))
        # `sys._getframe` takes its depth positionally only; depth 1 is the frame that called the recorder.
        self.callers.append(sys._getframe(1).f_code.co_name)
        return self.real(host_root=host_root, session=session, project_dir=project_dir, now=now)


@pytest.fixture
def ownership_calls(monkeypatch: pytest.MonkeyPatch) -> OwnershipRecorder:
    """`hooklib.fleet_ownership` replaced by an OwnershipRecorder; -> the recorder."""
    recorder = OwnershipRecorder()
    monkeypatch.setattr(target=lib, name="fleet_ownership", value=recorder)
    return recorder


def test_an_owned_parked_leg_must_end_with_its_session_verdict(tmp_path: Path) -> None:
    """AC-1.2: the session-verdict gate judges an owned parked fleet leg as released — its prose ending is refused,
    the SESSION template ends the turn."""
    leg = FleetLeg(root=tmp_path)
    prose = judge_leg(leg=leg, text=PARKED_PROSE)
    assert prose.exit_code == 2 and NO_SESSION_LINE in prose.stderr, "the owned parked leg's prose ending is refused"
    assert judge_leg(leg=leg, text=lib.SESSION_TEMPLATE).exit_code == 0


def test_the_record_less_twin_of_an_owned_parked_leg_is_left_to_the_brake(tmp_path: Path) -> None:
    """AC-1.2: the same arena without its ownership record is not released — its prose ending exits 0."""
    leg = FleetLeg(root=tmp_path)
    leg.remove_record()
    assert judge_leg(leg=leg, text=PARKED_PROSE).exit_code == 0
    assert left_to_the_brake(leg=leg), "the gate logs the run as not released"


@pytest.mark.parametrize(argnames="damage", argvalues=NOT_OWNED_CAUSES)
def test_a_parked_leg_no_live_keeper_owns_is_left_to_the_brake(tmp_path: Path, damage: Damage) -> None:
    """AC-2.1: a run recording `Phase: PARKED` that is not an owned parked fleet leg — not the fleet mode, a
    placeholder PARKED_ON, a forged, stale or missing record — is not released: its prose ending exits 0, logged as
    not released."""
    leg = FleetLeg(root=tmp_path)
    damage(leg=leg)
    assert judge_leg(leg=leg, text=PARKED_PROSE).exit_code == 0
    assert left_to_the_brake(leg=leg), "the gate logs the run as not released"


def test_an_unresolvable_host_root_leaves_the_parked_leg_to_the_brake(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.1: given no host root, with `Path.home` raising RuntimeError, the context has no host root and the
    otherwise owned parked leg is not released."""
    leg = FleetLeg(root=tmp_path)
    monkeypatch.setattr(target=Path, name="home", value=staticmethod(home_unresolvable))
    ctx = context(arena=leg.project, path=leg.transcript_ending(text=PARKED_PROSE))
    decision = gate_session_verdict.run(ctx=ctx)
    assert ctx.host_root is None
    assert decision.exit_code == 0
    assert left_to_the_brake(leg=leg), "the gate logs the run as not released"


@pytest.mark.parametrize(
    argnames="text",
    argvalues=[
        pytest.param(PARKED_VERDICT, id="the-verdict"),
        pytest.param(WAITING_SENTENCE + PARKED_VERDICT, id="a-waiting-sentence-then-the-verdict"),
    ],
)
def test_an_owned_parked_leg_ends_its_turn_through_the_dispatcher(tmp_path: Path, text: str) -> None:
    """AC-1.5, AC-3.1: `hooks.dispatch`, given the host root, runs the real Stop gates on an owned parked fleet leg
    whose last text is its SESSION verdict, also after a waiting sentence: exit 0. The record-less twin exits 2."""
    assert gate_no_idle_wait.WAIT_RE.search(string=WAITING_SENTENCE), "the no-idle-wait gate reads it as a wait"
    twin = FleetLeg(root=tmp_path / "record-less")
    twin.remove_record()
    assert stop(leg=twin, text=text).exit_code == 2, "the record-less twin is unfinished work"
    owned = stop(leg=FleetLeg(root=tmp_path / "owned"), text=text)
    assert owned.exit_code == 0, owned.stderr


@pytest.mark.parametrize(argnames="damage", argvalues=DISPATCHER_DEFECTS)
def test_a_defect_of_the_fleet_arena_is_refused_through_the_dispatcher(tmp_path: Path, damage: Damage) -> None:
    """AC-5.1 to AC-5.6, UB-8: each listed defect of an otherwise owned parked leg that claimed an issue exits 2 with
    the brake's refusal, and the same arena without the defect exits 0, so the refusal is the defect's."""
    leg = FleetLeg(root=tmp_path / "defect")
    damage(leg=leg)
    refused = stop(leg=leg, text=PARKED_VERDICT)
    assert refused.exit_code == 2 and BRAKE_REFUSAL in refused.stderr, refused.stderr
    control = stop(leg=FleetLeg(root=tmp_path / "control"), text=PARKED_VERDICT)
    assert control.exit_code == 0, f"the control, the arena without the defect: {control.stderr}"


def test_a_host_root_is_file_refuses_is_refused_without_an_abort(tmp_path: Path) -> None:
    """AC-2.1: with `Path.is_file` raising PermissionError under the host root, the owned parked leg exits 2 with the
    brake's refusal, no gate ABORTED and nothing written under the host root; the same arena exits 0 once `is_file`
    answers again."""
    leg = FleetLeg(root=tmp_path)
    seeded = host_files(host_root=leg.host_root)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=Path, name="is_file", value=is_file_refusing_under(host_root=leg.host_root))
        refused = dispatch_stop(leg=leg, text=PARKED_VERDICT)
    assert refused.exit_code == 2 and BRAKE_REFUSAL in refused.stderr, refused.stderr
    assert not aborted(leg=leg) and ABORTED not in refused.stderr, refused.stderr
    assert host_files(host_root=leg.host_root) == seeded
    control = stop(leg=leg, text=PARKED_VERDICT)
    assert control.exit_code == 0, f"the control, `is_file` answering: {control.stderr}"


def test_the_fleet_arena_reaches_the_ownership_check_with_its_host_root(
    tmp_path: Path, ownership_calls: OwnershipRecorder
) -> None:
    """UB-9, AC-3.1: through the dispatcher the fleet arena, whose three field tests hold, reaches the ownership check,
    each call naming this session, this project directory and the host root `hooks.dispatch` was given."""
    leg = FleetLeg(root=tmp_path)
    stop(leg=leg, text=PARKED_VERDICT)
    assert ownership_calls.calls, "the fleet arena's field tests hold, so the ownership check runs"
    assert set(ownership_calls.calls) == {OwnershipCall(host_root=leg.host_root, session=SID, project_dir=leg.project)}


@pytest.mark.parametrize(
    argnames=("mode_line", "phase_line", "parked_on_line", "in_the_fleet_mode"),
    argvalues=[
        pytest.param("MODE: SINGLE_ISSUE\n", PARKED_LINE, "PARKED_ON: ci 1\n", False, id="not-the-fleet-mode"),
        pytest.param(FLEET_MODE_LINE, "Phase: FIX\n", "PARKED_ON: ci 1\n", True, id="not-parked"),
        pytest.param(FLEET_MODE_LINE, PARKED_LINE, "PARKED_ON: none\n", True, id="parked-on-a-placeholder"),
    ],
)
def test_a_run_failing_one_field_test_never_reaches_the_ownership_check(
    tmp_path: Path,
    ownership_calls: OwnershipRecorder,
    mode_line: str,
    phase_line: str,
    parked_on_line: str,
    in_the_fleet_mode: bool,
) -> None:
    """UB-9 (#104), UB-4 (#106): a run failing exactly one of the three field tests never reaches the ownership check
    through `owned_parked_leg`, and outside the fleet mode no Stop gate reaches it at all, the only step that reads
    under the host root. A fleet-mode row may reach it from `live_fleet_leg`, the issue-loop gate's text choice (#106
    design D3)."""
    state = FLEET_STATE.replace(FLEET_MODE_LINE, mode_line).replace(PARKED_LINE, phase_line)
    leg = FleetLeg(root=tmp_path, state=state.replace(PARKED_ON_LINE, parked_on_line))
    stop(leg=leg, text=PARKED_VERDICT)
    assert lib.owned_parked_leg.__name__ not in ownership_calls.callers, ownership_calls.callers
    if not in_the_fleet_mode:
        assert ownership_calls.calls == [], "UB-4: outside the fleet mode no Stop gate reads under the host root"


# ------------------------------------------------------------------ the no-commit end state (issue #172, design C4)


#: The mode record `install_mode.py set` writes in the clone's git common directory (its RECORD_FILENAME, FIELD_MODE,
#: MODE_NO_COMMIT and MODE_COMMITTED); the arena's `.git` directory is that common directory.
GIT_DIRNAME = ".git"
INSTALL_MODE_RECORD_FILENAME = "framework-install-mode.json"
INSTALL_MODE_FIELD = "mode"
NO_COMMIT_MODE = "no-commit"
COMMITTED_MODE = "committed"
#: The end state of a no-commit work session: design C4's NO_COMMIT_NOW_PREFIX and NO_COMMIT_END_STATE.
END_STATE_PREFIX = "pull request open"
END_STATE = "pull request open \u2014 target CI green"
ISSUE_TABLE_HEAD = "| Issue | Now | Tasks | PR | Next |\n|---|---|---|---|---|\n"
END_STATE_ROW = f"| #1486 | {END_STATE} | \u2014 | #1519 open | maintainers |\n"
NOT_STARTED_ROW = "| #1486 | not started | \u2014 | \u2014 | backlog |\n"
END_STATE_BLOCK = (
    "SESSION: CAN CLOSE \u2014 #1486 at its open pull request, target CI green\n\n" + ISSUE_TABLE_HEAD + END_STATE_ROW
)
NOT_STARTED_BLOCK = END_STATE_BLOCK.replace(END_STATE_ROW, NOT_STARTED_ROW)
CLOSE_SESSION_PROMPT = "<command-name>/close-session</command-name>"
PROSE_ENDING = "Issue #1486 has its pull request open and the target's CI is green."
#: The row refusal's words today, and the landmarks of `gate_session_verdict._message`: the problems come before
#: SHAPE_LANDMARK, the CAN CLOSE line of the head list between HEADS_LANDMARK and NEEDS_YOU_LANDMARK, the Now values
#: between NOW_LANDMARK and TASKS_LANDMARK.
CAN_CLOSE_ROWS_TODAY = "only closed, landed \u2014 deploy check pending, and filed rows can close"
SHAPE_LANDMARK = "End with exactly this shape"
HEADS_LANDMARK = "The head is ONE of"
NEEDS_YOU_LANDMARK = "SESSION: NEEDS YOU"
NOW_LANDMARK = "Now is one of"
TASKS_LANDMARK = "Tasks are"
#: `hooklib.SESSION_TEMPLATE` as it stood before issue #172 (UB-6): the end state joins no row of the template.
SESSION_TEMPLATE_BEFORE_172 = (
    "SESSION: CAN CLOSE \u2014 2/2 issues delivered \u00b7 tasks 8/8 (1 post-deploy) \u00b7 1 filed\n"
    "\n"
    "| Issue | Now | Tasks | PR | Next |\n"
    "|---|---|---|---|---|\n"
    "| #1486 | landed \u2014 deploy check pending | 4/4 | #1519 landed | watcher |\n"
    "| #1488 | closed | 4/4 | #1519 landed | \u2014 |\n"
    "| #1517 | filed | \u2014 | \u2014 | backlog |\n"
)


def record_install_mode(arena: Path, mode: str) -> Path:
    """The arena's mode record holding `mode`, as `install_mode.py set --mode <mode>` writes it; -> its path."""
    path = arena / GIT_DIRNAME / INSTALL_MODE_RECORD_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=json.dumps(obj={INSTALL_MODE_FIELD: mode}) + "\n", encoding="utf-8")
    return path


def between(text: str, start: str, end: str) -> str:
    """The part of `text` after the first `start` and before the next `end`; an assertion naming `start` when absent."""
    assert start in text, f"the message holds no {start!r}: {text}"
    return text.split(sep=start, maxsplit=1)[1].split(sep=end, maxsplit=1)[0]


def refusal_parts(stderr: str) -> Tuple[str, str]:
    """(the problems, the shape the message prints after them) of a session-verdict refusal."""
    assert SHAPE_LANDMARK in stderr, f"the refusal holds no {SHAPE_LANDMARK!r}: {stderr}"
    problems, shape = stderr.split(sep=SHAPE_LANDMARK, maxsplit=1)
    return problems, shape


def test_no_commit_end_state_row_can_close(arena: Path, tmp_path: Path) -> None:
    """AC-5.6: in a no-commit install, `SESSION: CAN CLOSE` over an issue row at the end state ends the turn."""
    seed_run(arena=arena, body=SINGLE_DONE)
    record_install_mode(arena=arena, mode=NO_COMMIT_MODE)
    decision = verdict(arena=arena, path=transcript(tmp_path, prompt(text="go"), said(text=END_STATE_BLOCK)))
    assert decision.exit_code == 0, decision.stderr


@pytest.mark.parametrize(
    argnames="mode",
    argvalues=[pytest.param(None, id="no-record"), pytest.param(COMMITTED_MODE, id="committed-record")],
)
def test_committed_end_state_row_is_refused(arena: Path, tmp_path: Path, mode: Optional[str]) -> None:
    """UB-1: with no mode record, or one holding `committed`, the same end-state row is refused as today, and the
    refusal names no end state beyond the row it quotes."""
    seed_run(arena=arena, body=SINGLE_DONE)
    if mode is not None:
        record_install_mode(arena=arena, mode=mode)
    decision = verdict(arena=arena, path=transcript(tmp_path, prompt(text="go"), said(text=END_STATE_BLOCK)))
    assert decision.exit_code == 2 and "row #1486" in decision.stderr, decision.stderr
    problems, shape = refusal_parts(stderr=decision.stderr)
    assert CAN_CLOSE_ROWS_TODAY in problems, f"the row refusal's words are today's: {problems!r}"
    assert END_STATE not in shape, f"the shape the message prints is today's: {shape!r}"


def test_the_no_commit_message_names_the_end_state(arena: Path, tmp_path: Path) -> None:
    """AC-5.6: in a no-commit install the refusal names the end state on the CAN CLOSE line of its head list and among
    its Now values, and a row refusal names it among the rows that can close."""
    seed_run(arena=arena, body=SINGLE_DONE)
    record_install_mode(arena=arena, mode=NO_COMMIT_MODE)
    prose = verdict(arena=arena, path=transcript(tmp_path, prompt(text="go"), said(text=PROSE_ENDING)))
    assert prose.exit_code == 2 and NO_SESSION_LINE in prose.stderr, prose.stderr
    heads = between(text=prose.stderr, start=HEADS_LANDMARK, end=NEEDS_YOU_LANDMARK)
    assert END_STATE in heads, f"the CAN CLOSE line of the head list names no end state: {heads!r}"
    nows = between(text=prose.stderr, start=NOW_LANDMARK, end=TASKS_LANDMARK)
    assert END_STATE in nows, f"the Now values name no end state: {nows!r}"
    row = verdict(arena=arena, path=transcript(tmp_path, prompt(text="go"), said(text=NOT_STARTED_BLOCK)))
    assert row.exit_code == 2 and "row #1486" in row.stderr, row.stderr
    problems, _ = refusal_parts(stderr=row.stderr)
    assert END_STATE in problems, f"the row refusal names no end state among the rows that can close: {problems!r}"


def test_no_commit_end_state_row_can_close_after_the_archive(arena: Path, tmp_path: Path) -> None:
    """AC-5.6 through `_archived_after_can_close`: a /close-session turn that printed CAN CLOSE over the end-state row
    and archived the session after it ends the turn in a no-commit install; with no record it is refused (UB-1)."""
    seed_run(arena=arena, body=SINGLE_DONE)
    records = (
        prompt(text=CLOSE_SESSION_PROMPT),
        said(text=END_STATE_BLOCK),
        called(name=gate_archive_verdict.ARCHIVE_TOOL),
        result(),
        said(text="Session archived."),
    )
    committed = verdict(arena=arena, path=transcript(tmp_path, *records))
    assert committed.exit_code == 2, "UB-1: without the record the end-state row closes nothing, so no archive exempts"
    record_install_mode(arena=arena, mode=NO_COMMIT_MODE)
    archived = verdict(arena=arena, path=transcript(tmp_path, *records))
    assert archived.exit_code == 0, archived.stderr


def test_the_library_closes_the_end_state_row_only_with_no_commit() -> None:
    """AC-5.6, UB-1 (design C4): `session_verdict_problems` closes the end-state row with `no_commit` true, and without
    it refuses the row as today; the two constants name the end state."""
    missing = [name for name in ("NO_COMMIT_NOW_PREFIX", "NO_COMMIT_END_STATE") if not hasattr(lib, name)]
    assert not missing, f"hooklib does not define {missing} yet"
    assert (lib.NO_COMMIT_NOW_PREFIX, lib.NO_COMMIT_END_STATE) == (END_STATE_PREFIX, END_STATE)
    parameters = inspect.signature(lib.session_verdict_problems).parameters
    assert "no_commit" in parameters, f"session_verdict_problems takes no `no_commit` keyword yet: {list(parameters)}"
    closed = lib.session_verdict_problems(
        text=END_STATE_BLOCK, awaiting_substantive=False, allow_issues_block=False, no_commit=True
    )
    assert closed == ("CAN CLOSE", []), closed
    head, problems = lib.session_verdict_problems(
        text=END_STATE_BLOCK, awaiting_substantive=False, allow_issues_block=False
    )
    assert head == "CAN CLOSE" and any("row #1486" in problem for problem in problems), problems


def test_the_session_template_is_unchanged() -> None:
    """UB-6: `hooklib.SESSION_TEMPLATE` is the template it was before issue #172."""
    assert lib.SESSION_TEMPLATE == SESSION_TEMPLATE_BEFORE_172
