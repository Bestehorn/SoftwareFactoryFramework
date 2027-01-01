"""issue-loop-gate — Stop gate. The PRIMARY mechanical brake against ending a turn on unfinished work.

One sentence: while this session's run has CLAIMED tracked work and does not affirmatively say it is idle,
finished or escalated, the turn MAY NOT END. Session-identity aware; loop safety is a bounded, progress-aware
block counter (default 8, `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, clamped to [1, 64]).

What this gate got wrong before, all measured (MIGRATION.md): identity resolved from a registry entry whose
state file never existed (inert for 189 sessions); the gate condition was WORKABLE_ISSUES_REMAIN, which
/work-issue sets to `no`; `stop_hook_active` let it block once per chain; silence on allow hid inertness;
the brake armed on one magic Status token; a seeded ordinary session was told to finish "issue none"; the cap
was a duty cycle and the handshake could spend it.

The delivery settings, the wrapper and its interpreter, the contract, the release marker and the live runs are read
under `Context.framework_root`; every git call and the wrapper's working directory are the project directory (issue
#182, design D5).

In a no-commit install (`hooklib.no_commit_install` of the project directory, issue #172 design C4) a single-issue
run at a completion value is released without `check-handoff`, whatever the delivery settings hold: its session ends
at an open pull request, not at a landing. A malformed or a `committed` mode record changes nothing.
"""

from __future__ import annotations

import re
import subprocess  # nosec B404  # the project's own wrapper with a fixed argv, no shell
from pathlib import Path
from typing import List, Optional, Tuple

import hooklib as lib

HOOK = "issue-loop-gate"
EVENT = "stop"  # the dispatcher runs this gate on this event
ORDER = 20  # framework gates 10..90; a project gate takes >100 (or <10 to run first)
#: `check-handoff <issue>` (the wrapper's delivery verb, run by the merge steward): 0 = may be handed off,
#: 4 = not yet (the reasons are printed); anything else is no verdict and fails open, logged.
HANDOFF_REFUSED = 4
HANDOFF_TIMEOUT_SECONDS = 25
QUEUED_PHASES = frozenset({"QUEUED"})
#: The terminal values that claim the work is DONE. Under steward or watcher delivery a single-issue run recording one
#: of these instead of HANDED_OFF goes through the same check-handoff; ABANDONED / ESCALATED / CANCELLED are honest
#: non-completions and are not checked. A closed, fully ticked issue passes check-handoff anyway.
COMPLETION_VALUES = frozenset({"DONE", "COMPLETE", "COMPLETED", "FINISHED", "CLOSED"})
#: The FRAMEWORK FRESHNESS block's hook decision-log entries (issue #92, design D6): `FRAMEWORK_HOLD`,
#: `FRAMEWORK_UNCHECKED`, and the acknowledgement the gate writes itself at the cap.
FRAMEWORK_DECISION = "FRAMEWORK_{verdict}"
FRAMEWORK_AUTO_ACK = "FRAMEWORK_AUTO_ACK"
FRAMEWORK_BLOCK_REASON = "framework stale"
#: The verdict word of a live fleet leg's freshness refusal in the decision log only (#106 design D3).
FLEET_FRAMEWORK_VERDICT = "FLEET"
#: The verdicts on which the loop gate only logs and falls through to the brake: HOLD has nothing to do yet, and
#: UNCHECKED cannot tell (DL-011). Neither writes an acknowledgement, so the run is told once the verdict clears.
LOGGED_ONLY_VERDICTS = frozenset({lib.HOLD, lib.UNCHECKED})
#: The verdicts under which nothing is forced, so the refusal has the run record its wait for the operator.
CANNOT_FOLLOW_VERDICTS = frozenset({lib.BLOCKED, lib.DIVERGED})
#: How the run records that wait, keyed as its acknowledgement is (design D6).
AWAITING_CHECKOUT = "AWAITING_USER: waiting for the checkout to be updated to framework {key}"
#: The Stop payload's list of the session's crons, which the brake reads for an armed run watchdog.
FIELD_SESSION_CRONS = "session_crons"

CONTRACT_TEXT = """THE CONTRACT, in force from now on for this run:

  * A turn ends when the WORK IS FINISHED, or when one of four Proven Exceptions applies and you have PROVEN
    it: an irreversible action, sensitive information, a genuine design fork, or a hard blocker. Nothing else.
  * Stopping in order to obtain permission to continue is FORBIDDEN. Any habit, older rule or phase
    description telling you to pause, check in, report at intervals, or seek approval before carrying on is
    VOID for the duration of the task.
  * These specifically DO NOT end a turn: an unrequested progress summary; "shall I continue?"; proposing
    next steps instead of performing them; waiting on background agents you dispatched (do the unblocked work
    meanwhile); context-window pressure (compaction is automatic and is not yours to invoke).
  * Substituting easier adjacent work for the hard task and ending on a polished report is a DISGUISED
    check-in and is the single most common form of this failure. An accurate report does not make a stop
    legitimate — the accuracy is what disguises it.
  * If a Proven Exception genuinely applies, the question has ONE shape: at most five lines — one line of
    context, two to four options each with its one-line consequence, the recommended option FIRST and marked
    (Recommended), in plain words with no ids or references the reader must look up. Reversible decisions are
    never asked: decide, record, continue. Record the question on the issue or in the spec's qa_log.md, and
    MECHANICALLY as an `AWAITING_USER` line in this run's resume_state.md naming the ACTUAL reason — for
    example `AWAITING_USER: waiting on the production credential for the smoke test`. A placeholder or a
    one-word token is rejected. Then continue with every part of the task that does not depend on the answer.
  * Independent work runs in PARALLEL — review lanes, research bursts and the tasks of a wave go out in one
    message. A pipeline you need is awaited AFTER the unblocked work, in the FOREGROUND with the wrapper's
    bounded wait (`--timeout-seconds 540`, re-issued while it exits 11) — never with sleep, never by ending the
    turn. Where the project lands through the merge steward, the PR is ENQUEUED once its own CI is green and the
    session waits with `wait-landed` until it LANDS; only the post-deploy check is handed off.
  * A run that is done for now ENDS with the SESSION verdict: `SESSION: CAN CLOSE | NEEDS YOU | NOT DONE — …`,
    then its table, and nothing after it.
"""

#: Where CONTRACT_TEXT's wait bullet starts and where its last bullet starts: a live fleet leg's contract replaces
#: the text between them (#106 design D3).
CONTRACT_WAITS_START = "  * Independent work runs in PARALLEL"
CONTRACT_END_START = "  * A run that is done for now ENDS"
#: A live fleet leg's wait bullet (#106 design D6): it parks at the waits its steps do not hold in the session.
FLEET_CONTRACT_WAITS_TEXT = """\
  * Independent work runs in PARALLEL — review lanes, research bursts and the tasks of a wave go out in one
    message. This run is a fleet leg the fleet keeper started and resumes. A wait that the Fleet leg steps of
    `/work-issue` hold in this session runs AFTER the unblocked work, in the FOREGROUND with the wrapper's bounded
    wait (`--timeout-seconds 540`, re-issued while it exits 11), never with sleep. At every other wait the leg PARKS:
    it appends `Phase: PARKED` and the `PARKED_ON:` value naming what it waits on (.claude/docs/run-identity.md §5)
    and ends the turn with the SESSION verdict. It arms no run watchdog; the keeper resumes it.
"""
#: A live fleet leg's contract: CONTRACT_TEXT up to its wait bullet, the fleet bullet, then CONTRACT_TEXT from its
#: last bullet on (#106 design D3).
FLEET_CONTRACT_TEXT = (
    CONTRACT_TEXT.partition(CONTRACT_WAITS_START)[0]
    + FLEET_CONTRACT_WAITS_TEXT
    + "".join(CONTRACT_TEXT.partition(CONTRACT_WAITS_START)[2].partition(CONTRACT_END_START)[1:])
)
#: The brake's QUEUED wording for a live fleet leg outside a loop run (#106 design D3, D6): `{phase}`, `{pr}`.
FLEET_QUEUED_LINES: Tuple[str, ...] = (
    "Phase '{phase}': the PR is in the merge steward's queue, and a fleet leg does not hold that wait. Park on its",
    "landing: append 'Phase: PARKED' and 'PARKED_ON: landing #{pr}', then end the turn with the SESSION verdict. The",
    "keeper resumes this leg when the PR lands or comes back.",
)
#: The brake's single-issue wording for a live fleet leg (#106 design D3, D6): `{remain}`, `{issue}`.
FLEET_FINISH_LINES: Tuple[str, ...] = (
    "WORKABLE_ISSUES_REMAIN is '{remain}', so this is a single-issue run: FINISH issue {issue} end to",
    "end — implement, prove, PR, CI green, then merge and close (or, where the merge steward lands the",
    "trunk, enqueue, park on its landing, then hand off the deploy check), parking at each wait on the way.",
    "That field selects this wording only; it does not and cannot release this gate.",
)
#: The way out the brake adds after `proven pause` for a live fleet leg (#106 design D3, D6).
FLEET_PARKED_WAY_OUT = (
    "  * parked       -> 'Phase: PARKED' with a 'PARKED_ON:' value (.claude/docs/run-identity.md §5); released\n"
    "                    while the fleet keeper owns this leg, and the keeper resumes it"
)
#: The hand-off refusal's first bullet for a live fleet leg (#106 design D3, D6): `{pr}`, `{state}`.
FLEET_HANDOFF_LANDING = (
    "  * a PR has not landed: park on its landing — append 'Phase: PARKED' and 'PARKED_ON: landing #{pr}' to\n"
    "        {state}\n"
    "    and end the turn; the keeper resumes this leg when the PR lands or comes back;\n"
)


def _broken_message(sid: str, run_dir: Path) -> str:
    return f"""{HOOK}: REFUSING the stop — this session's run state is MISSING, so no gate can judge your work.

The registry declares a run for this session, but the state file it names does not exist:
    {run_dir / lib.RESUME_FILENAME}

That means every Stop gate has been INERT for this session. Fix it now, then keep working:

  1. Create that exact directory and file. Use the path above VERBATIM — do not invent a readable run-id
     label. The gates key on the registry's run id, and a hand-chosen name puts your state where nothing
     reads it. That divergence is the measured cause of an agent ending four turns while under an explicit
     instruction never to stop.
  2. The file must carry plain `Name: value` lines. A bold `**Name:**` spelling is read by NO hook, and a
     line inside a fenced code block is ignored. Include `SESSION_ID: {sid}` so a hook can recover this run
     even if its state later moves.
  3. Record these fields WITH THESE VALUES, unless you genuinely are mid-work on a tracked issue:

         SESSION_ID: {sid}
         RUN_ID: {lib.session_run_id(session=sid)}
         MODE: unset
         Status: NOT_STARTED
         Phase: NOT_STARTED
         CURRENT_ISSUE: none
         AWAITING_USER: none

     The VALUES matter as much as the names. This gate treats an UNRECOGNISED `Status` as work in flight, so
     inventing one here re-arms the gate against you. If you ARE mid-work on a tracked issue, record the real
     Status, Phase and CURRENT_ISSUE instead.
  4. Then CONTINUE the work you were doing. Do not end the turn to report this.
"""


def _contract_message(ctx: lib.Context, run_dir: Path, version: str, fleet: bool = False) -> str:
    """The contract refusal; for a live fleet leg (`fleet`), FLEET_CONTRACT_TEXT and no revision notice, whose
    desktop instructions a leg does not follow (#106 design D3)."""
    contract = FLEET_CONTRACT_TEXT if fleet else CONTRACT_TEXT
    notice = "" if fleet else (lib.revision_notice(ctx.hooks_dir) or "")
    return f"""{HOOK}: REFUSING the stop — this run has not yet ingested the CURRENT continuous-work contract
({version}), so it may not be in your context.

{contract}
{notice}
ACKNOWLEDGE AND CONTINUE — two steps, then carry on with the work:

  1. Create this file so this message does not repeat:
         {lib.contract_ack_file(run_dir, version)}
  2. Confirm this run's state file carries plain `Name: value` lines including `SESSION_ID: {ctx.session_id}`,
     `Status`, `Phase`, `CURRENT_ISSUE` and `AWAITING_USER`. Append corrections at the END of the
     file; hooks read the LAST occurrence of each field, ignore anything inside a fenced code block, and
     cannot see a bold `**Name:**` spelling at all.

Then RESUME the task. Do not end the turn to report having read this.
"""


def _freshness_message(ctx: lib.Context, run_dir: Path, stale: lib.FrameworkStale, verdict: lib.FollowVerdict) -> str:
    """The refusal of a run whose main checkout a newer release has passed (design D6): the release, the verdict's
    lines as `hooklib.framework_follow_lines` words them, the wait to record when nothing can be forced, and the
    acknowledgement, keyed on the release, that stops the repeat."""
    key = lib.framework_ack_key(stale=stale)
    lines = [
        f"{HOOK}: REFUSING the stop — {lib.REMOTE_REFS_PREFIX}{stale.ref} carries FRAMEWORK REVISION {key}; this "
        f"checkout runs {stale.local_tag or stale.local_contract}.",
        "The rules, phase fragments, agents and hooks this session works under were REPLACED on the trunk, and they",
        "are read from this checkout, which nobody has moved.",
        "",
        *lib.framework_follow_lines(
            project_dir=ctx.project_dir,
            stale=stale,
            verdict=verdict,
            host=ctx.host,
            wrapper=lib.wrapper_text(project_dir=ctx.project_dir, framework_root=ctx.framework_root),
        ),
        "",
    ]
    if verdict.verdict in CANNOT_FOLLOW_VERDICTS:
        lines += [
            f"Append `{AWAITING_CHECKOUT.format(key=key)}` to",
            f"    {run_dir / lib.RESUME_FILENAME}",
            "and continue every part of the work that does not depend on it.",
            "",
        ]
    lines += [
        "Then create this file so this message does not repeat:",
        f"    {lib.framework_ack_file(run_dir=run_dir, version=key)}",
        "",
        "Do not end the turn to report having read this.",
    ]
    return "\n".join(lines) + "\n"


def _fleet_freshness_message(run_dir: Path, stale: lib.FrameworkStale) -> str:
    """The refusal of a live fleet leg whose main checkout a newer release has passed (#106 design D6): the release,
    `hooklib.FLEET_FOLLOW_LINES` in place of the verdict's lines, and the acknowledgement, keyed on the release."""
    key = lib.framework_ack_key(stale=stale)
    lines = [
        f"{HOOK}: REFUSING the stop — {lib.REMOTE_REFS_PREFIX}{stale.ref} carries FRAMEWORK REVISION {key}; this "
        f"checkout runs {stale.local_tag or stale.local_contract}.",
        "The rules, phase fragments, agents and hooks this session works under were REPLACED on the trunk.",
        "",
        *lib.FLEET_FOLLOW_LINES,
        "",
        "Create this file so this message does not repeat:",
        f"    {lib.framework_ack_file(run_dir=run_dir, version=key)}",
        "",
        "Then continue the work. Do not end the turn to report having read this.",
    ]
    return "\n".join(lines) + "\n"


def _first_number(value: str) -> str:
    """The first number of a field (`#1540 (queued)` -> `1540`), "" when it names none."""
    match = re.search(r"\d+", value or "")
    return match.group(0) if match else ""


def _wrapper_verdict(ctx: lib.Context, verb: str, calls: List[List[str]]) -> Tuple[Optional[bool], str]:
    """Run `<wrapper> <verb> <args>` once per call: (True, "") when every call exits 0, (False, what they printed)
    when one exits 4, (None, detail) when there is no verdict — no wrapper, an error, a timeout. The wrapper and its
    interpreter come from the framework root; the wrapper runs in the project directory (issue #182, design D5)."""
    project = ctx.project_dir
    root = ctx.framework_root
    wrapper = lib.project_wrapper(project_dir=root)
    interpreter = lib.python_interpreter(project_dir=root)
    if wrapper is None or not interpreter:
        return None, f"no git wrapper under scripts/ to run {verb}"
    refused: List[str] = []
    for args in calls:
        try:
            completed = subprocess.run(  # nosec B603  # the project's own wrapper, fixed argv, no shell
                [interpreter, str(wrapper), verb, *args],
                cwd=str(project),
                capture_output=True,
                text=True,
                timeout=HANDOFF_TIMEOUT_SECONDS,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return None, f"{verb} {' '.join(args)} could not run ({exc.__class__.__name__}: {exc})"
        said = (completed.stdout + completed.stderr).strip()
        if completed.returncode == HANDOFF_REFUSED:
            refused.append(said[:600] or f"{' '.join(args)}: refused")
        elif completed.returncode != 0:
            return None, f"{verb} {' '.join(args)} exited {completed.returncode}: {said[:200]}"
    return (False, "\n".join(refused)) if refused else (True, "")


def _handoff_verdict(ctx: lib.Context, issue: str) -> Tuple[Optional[bool], str]:
    """check-handoff for every issue number the run records (one call each, so each reason names its issue)."""
    numbers = re.findall(r"\d+", issue or "")
    if not numbers:
        return None, f"CURRENT_ISSUE '{issue}' names no issue"
    refused: List[str] = []
    for number in numbers:
        ok, said = _wrapper_verdict(ctx, "check-handoff", [[number]])
        if ok is None:
            return None, said
        if not ok:
            refused.append(f"#{number}: {said}")
    return (False, "\n".join(refused)) if refused else (True, "")


def _landed_message(state: Path, recorded: str, numbers: List[str], said: str, wrapper: str) -> str:
    waits = "\n".join(f"        python {wrapper} wait-landed {n} --timeout-seconds 540" for n in numbers)
    return (
        f"{HOOK}: REFUSING the stop — Phase {recorded}, but this loop's queued PRs have not all landed. check-landed "
        "said:\n"
        + "\n".join(f"    {line}" for line in said.splitlines())
        + "\n\nBefore DONE, wait for each in the FOREGROUND (Bash timeout 600000), re-issued while it exits 11:\n"
        f"{waits}\n"
        "A return (exit 10) is yours again: fix it in one pass, push once, get the PR's own CI green, enqueue it\n"
        "again. Then append the PRs still queued as `QUEUED_PRS:` (or `QUEUED_PRS: none`) to\n"
        f"    {state}\n"
        "and end with the SESSION verdict.\n"
    )


def _handoff_message(
    state: Path, issue: str, pr: str, reasons: str, wrapper: str, recorded: str = "HANDED_OFF", fleet: bool = False
) -> str:
    """The hand-off refusal; for a live fleet leg (`fleet`), its first bullet parks on the landing in place of the
    foreground landing wait (#106 design D3)."""
    number = _first_number(value=pr) or "<PR>"
    if fleet:
        landing = FLEET_HANDOFF_LANDING.format(pr=number, state=state)
    else:
        landing = (
            f"  * a PR has not landed: append 'Phase: QUEUED' to {state} and wait for it in the foreground —\n"
            f"        python {wrapper} wait-landed {number} --timeout-seconds 540"
            "     (Bash timeout 600000)\n"
            "    re-issued while it exits 11; exit 10 means it came back: fix it in one pass, push once, "
            "enqueue again;\n"
        )
    return (
        f"{HOOK}: REFUSING the stop — Phase {recorded}, but issue {issue} may not be handed off yet. check-handoff "
        "said:\n"
        + "\n".join(f"    {line}" for line in reasons.splitlines())
        + "\n\nA hand-off leaves ONLY the post-deploy check open. So:\n"
        + landing
        + "  * an open checklist item is not `(post-deploy)`: finish it and tick it — or, when only the operator "
        "can,\n"
        "    append an AWAITING_USER line naming it.\n"
        "Then end the turn with the SESSION verdict.\n"
    )


def _brake_message(
    sid: str,
    state: Path,
    status: str,
    phase: str,
    claim: str,
    remain: str,
    issue: str,
    watchdog: "bool | None" = None,
    pr: str = "",
    wrapper: str = "scripts/<wrapper>.py",
    mode: str = "",
    fleet: bool = False,
) -> str:
    lines = [
        f"{HOOK} (the ISSUE-LOOP brake): REFUSING the stop — run {sid[:8]} records itself as UNFINISHED.",
        f"    Status: {status}",
        f"    Phase:  {phase}",
        f"    Claimed work: {claim}",
        "",
        "Your own state file says this run has claimed tracked work and has not recorded itself as idle,",
        "finished, or escalated — so by that record the work is not done. An unrequested summary, a progress",
        "report, or 'shall I continue?' does not end a turn. Neither does waiting on background agents you",
        "dispatched — do the unblocked work while they run.",
        "",
    ]
    if (phase or "").strip().upper() in QUEUED_PHASES and lib.mode_is_loop(mode):
        lines += [
            f"Phase '{phase}' in a loop run: a queued PR does not hold the loop. Append the whole list of this run's",
            "queued PRs as `QUEUED_PRS: #a #b` and continue with LOAD_ISSUES -> SELECT. Before DONE, wait for every",
            f"queued PR with `python {wrapper} wait-landed <n> --timeout-seconds 540` (re-issued on 11) and handle",
            "each return (exit 10): fix it in one pass, push once, enqueue again.",
        ]
    elif (phase or "").strip().upper() in QUEUED_PHASES and fleet:
        lines += [line.format(phase=phase, pr=_first_number(value=pr) or "<PR>") for line in FLEET_QUEUED_LINES]
    elif (phase or "").strip().upper() in QUEUED_PHASES:
        lines += [
            f"Phase '{phase}': the PR is in the merge steward's queue, and this session waits until it LANDS.",
            "Wait in the FOREGROUND, bounded:",
            f"    python {wrapper} wait-landed {_first_number(pr) or '<PR>'} --timeout-seconds 540"
            "     (Bash timeout 600000)",
            "re-issued while it exits 11. Exit 0: it landed — append 'Phase: HANDED_OFF' (verification watcher)",
            "or 'Phase: DONE' (verification none). Exit 10: it came back — read the reason, fix it in one pass,",
            "push once, get the PR's own CI green and enqueue again. Not landed after 3 hours: append an",
            "AWAITING_USER line naming the queue state.",
        ]
    elif lib.phase_is_handoff(phase):
        lines += [
            f"Phase '{phase}' hands ONE issue to the merge steward — in a loop run that is a checkpoint, not the end:",
            "record the next phase (LOAD_ISSUES) and SELECT the next workable issue yourself.",
        ]
    elif remain.strip().lower() in ("yes", "true"):
        lines += [
            f"WORKABLE_ISSUES_REMAIN is '{remain}': select the next-highest-priority unlocked workable issue",
            "YOURSELF (LOAD_ISSUES -> SELECT) and keep going. Which issue to work is your decision, not the",
            "user's.",
        ]
    elif lib.is_placeholder(issue):
        lines += [f"This run claims tracked work as {claim}. Finish it end to end before any turn ends."]
    elif fleet:
        lines += [line.format(remain=remain, issue=issue) for line in FLEET_FINISH_LINES]
    else:
        lines += [
            f"WORKABLE_ISSUES_REMAIN is '{remain}', so this is a single-issue run: FINISH issue {issue} end to",
            "end — implement, prove, PR, CI green, then merge and close (or, where the merge steward lands the",
            "trunk, enqueue, wait with wait-landed until it LANDS, then hand off the deploy check) — before any turn",
            "ends. That field selects this wording only; it does not and cannot release this gate.",
        ]
    lines += [
        "",
        "THE WAYS OUT, all by APPENDING a new block at the END of",
        f"    {state}",
        "(hooks read the LAST occurrence of each field):",
        "  * finished     -> 'Phase: DONE'  (or COMPLETE/COMPLETED/FINISHED/CLOSED/ABANDONED/ESCALATED/CANCELLED)",
        "  * handed off   -> 'Phase: HANDED_OFF' — a single-issue run whose PR has LANDED and whose open items are",
        "                    all (post-deploy); check-handoff verifies both, and the verdict watcher owns the rest",
        "                    (never in a loop run)",
        "  * not begun    -> 'Status: NOT_STARTED'",
        "  * proven pause -> an 'AWAITING_USER' line naming the actual reason in full. A placeholder or a",
        "                    one-word token is rejected; write the reason you would give a person.",
    ]
    if fleet:
        # A live fleet leg parks at the waits it does not hold, and its keeper, not a watchdog, resumes it.
        lines.append(FLEET_PARKED_WAY_OUT)
    elif watchdog is False:
        lines += [
            "",
            "ALSO: this session has no run watchdog armed, so a turn that dies on an API error idles until a person",
            "notices. Arm it once per process (continuous-work.md) with CronCreate:",
            f"    cron: {lib.WATCHDOG_CRON!r}   recurring: true   durable: false",
            f"    prompt: {lib.WATCHDOG_PROMPT}",
        ]
    return "\n".join(lines) + "\n"


def run(ctx: lib.Context) -> lib.Decision:  # noqa: C901 — the brake: every release, then every refusal, in order
    sid = ctx.session_id
    base = ctx.state_base
    if not sid:
        # A session the harness gave no id for cannot be attributed to a run. Attributing it any other way is
        # the borrow-another-run's-state bug this family exists to avoid.
        ctx.log(HOOK, "ALLOW", "no session_id in payload")
        return lib.allow()

    counter = lib.counter_path(base, "loop", sid)
    verdict, run_dir = ctx.resolve()

    if verdict == lib.UNREGISTERED or run_dir is None and verdict != lib.BROKEN:
        lib.counter_reset(counter)
        ctx.log(HOOK, "ALLOW", f"unregistered session {sid[:8]}")
        return lib.allow()

    blocks = lib.counter_read(counter)
    cap = ctx.block_cap

    def at_cap() -> bool:
        # TRUE once the count is reached OR a previous turn already gave up on this run. Durable, so the cap
        # is an escape and not a duty cycle (measured: 8 refusals, 1 release, 8 more, forever).
        return blocks >= cap or lib.counter_is_capped(counter)

    def allow_at_cap(reason: str) -> lib.Decision:
        lib.counter_mark_capped(counter)
        ctx.log(HOOK, "ALLOW_AT_CAP", f"run={sid[:8]} blocks={blocks} reason={reason}")
        return lib.allow(
            stderr=(
                f"{HOOK}: this gate no longer objects — {blocks} consecutive blocks for run {sid[:8]} with no change "
                f"in the recorded state ({reason}). THE WORK IS NOT DONE; the gate is standing down so the session "
                "cannot wedge, and is NOT certifying completion. Re-launch with /continue-work (or /auto-work for a "
                "whole-backlog run) to resume. It re-arms as soon as the run records a change.\n"
            )
        )

    def block_or_stand_down(detail: str, reason: str, message: str) -> lib.Decision:
        # A block is only legitimate if it can be COUNTED, because the count is the escape.
        if not lib.counter_bump(counter):
            ctx.log(
                HOOK,
                "ALLOW_COUNTER_UNWRITABLE",
                f"run={sid[:8]} counter={counter} reason={reason}",
            )
            return lib.allow(
                stderr=(
                    f"{HOOK}: this gate cannot persist its block counter at {counter}, so its bounded-escape "
                    "guarantee does not hold — standing down rather than refusing with no way out. THE WORK MAY NOT "
                    "BE DONE. Fix the counter path, then re-run.\n"
                )
            )
        ctx.log(HOOK, "BLOCK", detail)
        return lib.block(message)

    if run_dir is None:  # every verdict but OWNED returned above; a Stop gate that raises fails closed
        raise RuntimeError(f"{HOOK}: verdict {verdict!r} resolved no run directory")
    if verdict == lib.BROKEN:
        if at_cap():
            return allow_at_cap("identity unrepaired")
        return block_or_stand_down(
            f"broken identity run={sid[:8]} expected={run_dir}",
            "broken identity",
            _broken_message(sid, run_dir),
        )

    state = run_dir / lib.RESUME_FILENAME
    status = ctx.field(state, "Status")
    phase = ctx.field(state, "Phase")
    awaiting = ctx.field(state, "AWAITING_USER")
    remain = ctx.field(state, "WORKABLE_ISSUES_REMAIN")
    issue = ctx.field(state, "CURRENT_ISSUE")
    mode = ctx.field(state, "MODE")
    spec = ctx.field(state, "CURRENT_SPEC")
    branch = ctx.field(state, "BRANCH")

    def fleet_leg() -> bool:
        # A run in the fleet mode that the live keeper owns gets the fleet texts (#106 design D3). Asked only where a
        # refusal's text is built, so no release reads anything new and a run outside the fleet mode never reads under
        # the host root (AC-5.2, UB-4).
        return lib.mode_is_fleet(mode=mode) and ctx.live_fleet_leg()

    # PROGRESS RESETS THE COUNT, so a working run never reaches the cap and the cap message is true. Two signals:
    # the recorded state fields changed, or the transcript shows real tool calls since the last stop attempt —
    # a long phase (VERIFY) changes no field for hours, and the cap once stood the gate down on such a run.
    fingerprint = "|".join([status, phase, issue, awaiting, branch, remain])
    if lib.counter_note_progress(counter, fingerprint):
        lib.counter_reset(counter)
        lib.counter_note_progress(counter, fingerprint)
        blocks = 0
        ctx.log(HOOK, "PROGRESS", f"run={sid[:8]} recorded state changed; count reset")
    calls = lib.transcript_tool_calls_since(counter, ctx.payload.transcript_path)
    if blocks and calls is not None and calls >= lib.TRANSCRIPT_PROGRESS_TOOL_CALLS:
        lib.counter_reset(counter)
        lib.counter_note_progress(counter, fingerprint)
        blocks = 0
        ctx.log(HOOK, "PROGRESS", f"run={sid[:8]} {calls} tool calls since the last stop attempt; count reset")

    # THE RELEASES. Each is an AFFIRMATIVE statement by the run that the turn may end. Anything else holds.
    def checked_release(recorded: str) -> lib.Decision:
        """The release of a single-issue run that says its issue is delivered: check-handoff decides (B3)."""
        ok, said = _handoff_verdict(ctx, issue)
        if ok is None:
            lib.counter_reset(counter)
            ctx.log(HOOK, "NO_VERDICT", f"run={sid[:8]} {recorded} of '{issue}' not verified: {said}")
            return lib.allow(
                stderr=(
                    f"{HOOK}: no verdict on the hand-off of issue {issue} — {said}. Allowing it; the landing and the "
                    "checklist are NOT verified. Give the wrapper a working `check-handoff` verb (the steward's).\n"
                )
            )
        if ok:
            lib.counter_reset(counter)
            ctx.log(HOOK, "ALLOW", f"run={sid[:8]} Phase='{recorded}' mode='{mode}', check-handoff passed")
            return lib.allow()
        if at_cap():
            return allow_at_cap("check-handoff still refuses the hand-off")
        return block_or_stand_down(
            f"run={sid[:8]} {recorded} refused: {said.splitlines()[0][:160] if said else ''}",
            "hand-off refused",
            _handoff_message(
                state=state,
                issue=issue,
                pr=ctx.field(path=state, name="PR"),
                reasons=said,
                wrapper=lib.wrapper_text(project_dir=ctx.project_dir, framework_root=ctx.framework_root),
                recorded=recorded,
                fleet=fleet_leg(),
            ),
        )

    def checked_landing(recorded: str, numbers: List[str]) -> lib.Decision:
        """The DONE of a loop run that queued PRs: every one must have landed (check-landed)."""
        ok, said = _wrapper_verdict(ctx, "check-landed", [numbers])
        if ok is None:
            lib.counter_reset(counter)
            ctx.log(HOOK, "NO_VERDICT", f"run={sid[:8]} {recorded} with QUEUED_PRS {numbers} not verified: {said}")
            return lib.allow(
                stderr=(
                    f"{HOOK}: no verdict on this loop's queued PRs {', '.join('#' + n for n in numbers)} — {said}. "
                    "Allowing it; their landing is NOT verified. Give the wrapper a working `check-landed` verb.\n"
                )
            )
        if ok:
            lib.counter_reset(counter)
            ctx.log(HOOK, "ALLOW", f"run={sid[:8]} Phase='{recorded}', check-landed passed for {numbers}")
            return lib.allow()
        if at_cap():
            return allow_at_cap("check-landed still finds queued PRs that have not landed")
        return block_or_stand_down(
            f"run={sid[:8]} {recorded} refused: queued PRs {numbers} not all landed",
            "queued PRs not landed",
            _landed_message(
                state,
                recorded,
                numbers,
                said,
                lib.wrapper_text(project_dir=ctx.project_dir, framework_root=ctx.framework_root),
            ),
        )

    # One answer for every release, in `hooklib.release_kind`'s order (#104 design D4, D5); None falls through.
    kind = ctx.release_of(state=state)
    if kind == lib.RELEASE_IDLE:
        lib.counter_reset(counter)
        ctx.log(HOOK, "ALLOW", f"run={sid[:8]} Status='{status}' is idle")
        return lib.allow()
    if kind == lib.RELEASE_ESCALATION:
        lib.counter_reset(counter)
        ctx.log(HOOK, "ALLOW", f"run={sid[:8]} AWAITING_USER='{awaiting}'")
        return lib.allow()
    if kind == lib.RELEASE_TERMINAL:
        # The Phase decides when it is terminal (close-out pairs `Status: COMPLETED` with `Phase: ABANDONED`).
        recorded = (phase if lib.phase_is_terminal(phase) else status).strip().upper()
        if recorded in COMPLETION_VALUES and lib.mode_is_single_issue(mode) and _delivered_by_queue(ctx, issue):
            return checked_release(recorded)
        queued = re.findall(r"\d+", ctx.field(state, "QUEUED_PRS") or "")
        if recorded in COMPLETION_VALUES and lib.mode_is_loop(mode) and queued:
            return checked_landing(recorded, queued)
        lib.counter_reset(counter)
        ctx.log(HOOK, "ALLOW", f"run={sid[:8]} terminal Phase='{phase}' Status='{status}'")
        return lib.allow()
    if kind == lib.RELEASE_HANDOFF:
        return checked_release(phase.strip().upper())
    if kind == lib.RELEASE_PARKED:
        # A parked fleet leg its live keeper owns: the keeper resumes it, so no wrapper verb is asked (AC-1.1).
        lib.counter_reset(counter=counter)
        ctx.log(
            hook=HOOK,
            decision="ALLOW",
            detail=(
                f"run={sid[:8]} Phase='{phase.strip().upper()}' "
                f"PARKED_ON='{ctx.field(path=state, name=lib.STATE_PARKED_ON)}': its live keeper owns it"
            ),
        )
        return lib.allow()

    # The run must have CLAIMED tracked work: every session is seeded and OWNED, so without this an ordinary
    # session that recorded a Status was told to finish "issue none".
    claim = ""
    if not lib.is_placeholder(issue):
        claim = f"issue={issue}"
    elif not lib.is_placeholder(mode) and lib.CLAIMING_MODE_RE.match(mode.replace("-", "_")):
        claim = f"mode={mode}"
    elif not lib.is_placeholder(spec):
        claim = f"spec={spec}"
    if not claim:
        lib.counter_reset(counter)
        ctx.log(
            HOOK,
            "ALLOW",
            f"run={sid[:8]} Status='{status}' but no tracked work claimed (issue='{issue}' mode='{mode}' "
            f"spec='{spec}')",
        )
        return lib.allow()

    # CONTRACT HANDSHAKE — AFTER every release (a routine bump must not refuse idle sessions) and never
    # standing the gate down at the cap (it auto-acks and FALLS THROUGH to the brake).
    version = ctx.contract_version
    if not lib.contract_acknowledged(run_dir, version):
        if at_cap():
            _write_ack(
                lib.contract_ack_file(run_dir, version),
                f"auto-acknowledged after {blocks} blocks; the contract was delivered but never acknowledged\n",
            )
            ctx.log(
                HOOK,
                "CONTRACT_AUTO_ACK",
                f"run={sid[:8]} blocks={blocks}; falling through to the brake rather than standing down",
            )
        else:
            return block_or_stand_down(
                f"contract {version} unacked run={sid[:8]}",
                "contract unacknowledged",
                _contract_message(ctx=ctx, run_dir=run_dir, version=version, fleet=fleet_leg()),
            )

    # FRAMEWORK FRESHNESS — a fetched trunk carries a newer framework release than this MAIN checkout. A linked
    # worktree follows the trunk by its own rebase, so it never refuses on freshness (DL-008). Same shape as the
    # contract handshake, keyed on the release (one refusal per run and release, UB-4). Cached on the tracking
    # refs' fingerprint: three git calls per turn-end was the measured cost of asking anew. The verdict reads the
    # working tree, so it is computed afresh, and only while the run has not acknowledged the release. No hook
    # moves the checkout (UB-5): the refusal prints the move, and the agent runs it.
    stale = (
        lib.framework_stale_cached(
            project_dir=ctx.project_dir,
            local_version=version,
            host=ctx.host,
            cache_dir=ctx.state_base / lib.ORCHESTRATOR_DIRNAME,
            marker_dir=ctx.framework_root,
        )
        if lib.is_main_checkout(project_dir=ctx.project_dir)
        else None
    )
    if stale is not None:
        key = lib.framework_ack_key(stale=stale)
        ack = lib.framework_ack_file(run_dir=run_dir, version=key)
        if not ack.is_file():
            # A live fleet leg's keeper moves the checkout, so the leg is told so and no follow verdict is computed
            # (#106 design D3); None stands for that.
            follow = (
                None
                if fleet_leg()
                else lib.framework_follow_verdict(
                    project_dir=ctx.project_dir, stale=stale, session=sid, framework_root=ctx.framework_root
                )
            )
            if follow is not None and follow.verdict in LOGGED_ONLY_VERDICTS:
                held = f" held_by={','.join(follow.runs)}" if follow.verdict == lib.HOLD else ""
                ctx.log(
                    hook=HOOK,
                    decision=FRAMEWORK_DECISION.format(verdict=follow.verdict),
                    detail=f"run={sid[:8]} trunk={key}{held}",
                )
            elif at_cap():
                _write_ack(
                    path=ack,
                    text=(
                        f"auto-acknowledged after {blocks} blocks; the framework notice was delivered "
                        "but never acknowledged\n"
                    ),
                )
                ctx.log(
                    hook=HOOK,
                    decision=FRAMEWORK_AUTO_ACK,
                    detail=f"run={sid[:8]} trunk={key} blocks={blocks}; falling through to the brake",
                )
            elif follow is None:
                return block_or_stand_down(
                    detail=f"framework={FLEET_FRAMEWORK_VERDICT} local={version} trunk={key} run={sid[:8]}",
                    reason=FRAMEWORK_BLOCK_REASON,
                    message=_fleet_freshness_message(run_dir=run_dir, stale=stale),
                )
            else:
                return block_or_stand_down(
                    detail=f"framework={follow.verdict} local={version} trunk={key} run={sid[:8]}",
                    reason=FRAMEWORK_BLOCK_REASON,
                    message=_freshness_message(ctx=ctx, run_dir=run_dir, stale=stale, verdict=follow),
                )

    # THE PRIMARY BRAKE.
    if at_cap():
        return allow_at_cap(f"still working at phase '{phase}'")
    return block_or_stand_down(
        f"run={sid[:8]} working phase='{phase}' status='{status}' claim='{claim}' remain='{remain}'",
        "unfinished work",
        _brake_message(
            sid=sid,
            state=state,
            status=status,
            phase=phase,
            claim=claim,
            remain=remain,
            issue=issue,
            watchdog=lib.watchdog_armed(ctx.payload.data.get(FIELD_SESSION_CRONS)),
            pr=ctx.field(path=state, name="PR"),
            wrapper=lib.wrapper_text(project_dir=ctx.project_dir, framework_root=ctx.framework_root),
            mode=mode,
            fleet=fleet_leg(),
        ),
    )


def _delivered_by_queue(ctx: lib.Context, issue: str) -> bool:
    """A real issue number, and a project whose delivery runs through the steward or the verdict watcher — where a
    "done" single-issue run must have landed its PR and left only (post-deploy) items open. False in a no-commit
    install, before the delivery settings are read: its session ends at an open pull request, so no check-handoff is
    asked (issue #172 design C4)."""
    if lib.is_placeholder(issue) or not re.search(r"\d", issue or ""):
        return False
    if lib.no_commit_install(project_dir=ctx.project_dir):
        return False
    settings = lib.delivery_settings(project_dir=ctx.framework_root)
    return settings.get("merge") == "steward" or settings.get("verification") == "watcher"


def _write_ack(path: Path, text: str) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    except OSError:
        pass
