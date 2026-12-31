"""continuous-work-reinject — SessionStart (compact | resume | startup; Kiro: agentSpawn).

Puts back into context the two things an agent is likeliest to have lost: the continuous-work contract and THIS
session's own recorded place in the work. The first turn after a compaction is the likeliest moment for a
spurious stop. Identity comes from the session-keyed resolver — there is no mtime rung, because a previous
implementation handed one session another run's issue, branch and worktree as its own.

SessionStart stdout is injected as context; exit 2 would show stderr to the user only. So this always exits 0,
prints a small block, and writes nothing but its decision-log line. It also carries the two live-session
migration channels: the framework revision notice and the trunk-freshness check; and, from the record the framework
update check leaves in the shared git directory, one information line (issue #90).

The framework's side — the release marker, the contract, the update check's record and the live runs — is read
under `Context.framework_root`; the trunk refs, the follow command and `git status --porcelain` are the project
directory's (issue #182, design D5 and D9).
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Tuple

import hooklib as lib

HOOK = "continuous-work-reinject"
EVENT = "session-start"  # the dispatcher runs this gate on this event
ORDER = 30  # framework gates 10..90; a project gate takes >100 (or <10 to run first)

#: The lag report every stale checkout gets, a linked worktree included (issue #92, design D6, AC-5.2).
STALE_HEAD = "FRAMEWORK STALE: {ref} carries release {trunk}; this checkout runs {local}"
#: Added to the head when the release is a contract change (design D2).
CONTRACT_LAG = "; CONTRACT_VERSION {local} -> {trunk}"
#: How the head names a side whose marker holds no release tag.
NO_RELEASE_TAG = "no release tag"
#: What a stale session start adds to its decision-log line; the verdict only in a main checkout (DL-008).
LOG_VERDICT = " framework={verdict}"
LOG_TRUNK = " trunk={key}"
#: What a live fleet leg's session start adds to its decision-log line, before the framework's (#106 design D2).
LOG_FLEET = " fleet=leg"

#: The information line of the framework update check's record (issue #90, design D7, AC-5.1, AC-5.2), each followed
#: by UPDATE_INFORMATION (AC-5.3).
UPDATE_AVAILABLE_LINE = "FRAMEWORK UPDATE: release {tag} is available; this checkout runs {local}."
UPDATE_WAITING_LINE = "FRAMEWORK UPDATE: the update to {tag} waits for approval on issue #{issue}."
UPDATE_IN_PROGRESS_LINE = "FRAMEWORK UPDATE: the update to {tag} is in progress, issue #{issue}."
UPDATE_INFORMATION = " Information only: nothing to do in this session."
UPDATE_LINE_END = "\n"


class FrameworkReport(NamedTuple):
    """What session start says about the framework the fetched trunk carries."""

    text: str  # the FRAMEWORK STALE block; "" when the checkout is current
    log: str  # what the gate's decision-log line adds; "" when the checkout is current


def framework_report(ctx: lib.Context, fleet: bool = False) -> FrameworkReport:
    """The lag report of a stale checkout and, in a main checkout only, the verdict's lines after it (design D6).
    No git call here moves the checkout: the agent runs the printed command (UB-5). For a live fleet leg (`fleet`,
    #106 design D2) the lag report is followed by `lib.FLEET_FOLLOW_LINES` and the log is LOG_TRUNK only: neither
    `is_main_checkout` nor `framework_follow_verdict` is called (AC-4.1)."""
    stale = lib.framework_stale_cached(
        project_dir=ctx.project_dir,
        local_version=ctx.contract_version,
        host=ctx.host,
        cache_dir=ctx.state_base / lib.ORCHESTRATOR_DIRNAME,
        marker_dir=ctx.framework_root,
    )
    if stale is None:
        return FrameworkReport(text="", log="")
    head = STALE_HEAD.format(
        ref=lib.REMOTE_REFS_PREFIX + stale.ref,
        trunk=stale.trunk_tag or NO_RELEASE_TAG,
        local=stale.local_tag or NO_RELEASE_TAG,
    )
    if stale.contract_change:
        head += CONTRACT_LAG.format(local=stale.local_contract, trunk=stale.trunk_contract)
    lines = [head]
    log = LOG_TRUNK.format(key=lib.framework_ack_key(stale=stale))
    if fleet:
        lines.extend(lib.FLEET_FOLLOW_LINES)
    elif lib.is_main_checkout(project_dir=ctx.project_dir):
        verdict = lib.framework_follow_verdict(
            project_dir=ctx.project_dir, stale=stale, session=ctx.session_id, framework_root=ctx.framework_root
        )
        lines.extend(
            lib.framework_follow_lines(
                project_dir=ctx.project_dir,
                stale=stale,
                verdict=verdict,
                host=ctx.host,
                wrapper=lib.wrapper_text(project_dir=ctx.project_dir, framework_root=ctx.framework_root),
            )
        )
        log = LOG_VERDICT.format(verdict=verdict.verdict) + log
    return FrameworkReport(text="\n".join(lines) + "\n", log=log)


def update_record(project_dir: Path) -> Optional[Dict[str, object]]:
    """The framework update check's result file in the shared git directory of `project_dir`, as a JSON object
    (design D7 steps 1 and 2); None when `.git` names no git directory or the file holds no object. `update_report`
    passes the framework root, whose clone the update check writes the record in (issue #182, design D5 and D9).
    File reads only: no process starts. Raises OSError for a file it cannot read, ValueError (a file that is not
    JSON, a missing one included) and RecursionError (one nested beyond the parser's depth) for one it cannot
    parse."""
    common = lib._git_common_dir_noexec(project_dir=project_dir)  # noqa: SLF001 — library helper
    if common is None:
        return None
    record = json.loads(s=lib.read_text(path=common / lib.UPDATE_RESULT_FILENAME))
    return record if isinstance(record, dict) else None


def calendar_tag_key(tag: object) -> Optional[Tuple[int, int, int, int]]:
    """`lib.release_tag_key` of `tag` when `tag` is a string that key accepts and whose date is a calendar date (the
    rule of the check's `framework_update_check.tag_date`, design D7 step 3); None otherwise, so `v2026.13.45` and
    `v2026.02.30` give None and `v2028.02.29` its key."""
    key = lib.release_tag_key(tag=tag) if isinstance(tag, str) else None
    if key is None:
        return None
    year, month, day, _ = key
    try:
        datetime.date(year=year, month=month, day=day)
    except ValueError:
        return None
    return key


def update_line(record: Dict[str, object], local: str) -> str:
    """The FRAMEWORK UPDATE line a record gives a checkout whose marker names the release tag `local` ("" for none),
    without UPDATE_INFORMATION (design D7 steps 3 to 5); "" when the record is no news for this checkout, its `tag` is
    not a release tag whose date is a calendar date, its state is neither `available` nor `in-progress`, or a member
    has the wrong type."""
    tag = record.get(lib.UPDATE_FIELD_TAG)
    tag_key = calendar_tag_key(tag=tag)
    if tag_key is None:
        return ""
    local_key = lib.release_tag_key(tag=local)
    if local_key is not None and tag_key <= local_key:
        return ""
    state = record.get(lib.UPDATE_FIELD_STATE)
    if state == lib.UPDATE_STATE_AVAILABLE:
        return UPDATE_AVAILABLE_LINE.format(tag=tag, local=local or NO_RELEASE_TAG)
    if state != lib.UPDATE_STATE_IN_PROGRESS:
        return ""
    issue = record.get(lib.UPDATE_FIELD_ISSUE)
    waiting = record.get(lib.UPDATE_FIELD_WAITING)
    if isinstance(issue, bool) or not isinstance(issue, int) or issue <= 0 or not isinstance(waiting, bool):
        return ""
    line = UPDATE_WAITING_LINE if waiting else UPDATE_IN_PROGRESS_LINE
    return line.format(tag=tag, issue=issue)


def update_report(ctx: lib.Context) -> str:
    """The framework update check's information line for this session, UPDATE_INFORMATION and an LF; "" when the
    record is no news for this checkout or anything cannot be read or parsed (issue #90, design D7, AC-5.1 to AC-5.4).
    It reads the result file in the shared git directory and the marker, `<ctx.host.config_dir>/FRAMEWORK_COMMIT`, of
    the framework root (issue #182, design D5) as files: it starts no process, loads no settings and never raises."""
    try:
        root = ctx.framework_root
        record = update_record(project_dir=root)
        if record is None:
            return ""
        local = lib.marker_tag(line=lib.local_marker(project_dir=root, host=ctx.host))
    except (OSError, ValueError, RecursionError):
        return ""
    line = update_line(record=record, local=local)
    return line + UPDATE_INFORMATION + UPDATE_LINE_END if line else ""


CONTRACT = """A turn ends when the WORK IS FINISHED, or when one of four Proven Exceptions applies AND you have
proven it:
an irreversible action, sensitive information, a genuine design fork, or a hard blocker. Nothing else.

Stopping in order to obtain permission to continue is FORBIDDEN. Any habit, older rule, prior session or
phase description telling you to pause periodically, check in, report at intervals, or seek approval before
carrying on is VOID for the duration of the task.

None of these ends a turn:
  * an unrequested summary, status report or progress recap — report when the work is DONE, not partway;
  * "shall I continue?" / "should I proceed?" / "let me know if you want me to go on";
  * proposing the next steps instead of performing them;
  * waiting on background agents YOU dispatched — do the unblocked work while they run;
  * context-window pressure. Compaction is automatic and is not yours to invoke.

Substituting easier adjacent work for the hard task and ending on a polished report is a DISGUISED check-in,
and is the single most common form of this failure. An accurate, evidence-backed report does not make a stop
legitimate — the accuracy is what disguises it.

If a Proven Exception genuinely applies, ask in ONE shape: at most five lines — one line of context, two to
four options each with a one-line consequence, the recommended option FIRST and marked (Recommended), plain
words with nothing the reader must look up. Reversible decisions are never asked: decide, record, continue.
Record the question where the work lives (the issue, or the spec's qa_log.md) and add an AWAITING_USER line
to this run's resume_state.md naming the ACTUAL reason (e.g. `AWAITING_USER: waiting on the production
credential for the smoke test`) — a placeholder or a one-word token is REJECTED — then immediately continue
with every part of the task that does not depend on the answer.

Independent work runs in PARALLEL (review lanes, research, the tasks of a wave: one message). A pipeline you
need is awaited AFTER the unblocked work, in the FOREGROUND with the wrapper's bounded wait (`--timeout-seconds
540`, re-issued while it exits 11) — never with sleep, never by ending the turn. Where the merge steward lands
the trunk, a PR whose own CI is green is ENQUEUED and the session waits with `wait-landed` until it LANDS; only the
post-deploy check is handed off (.claude/docs/delivery.md). A run that is done for now ends with the SESSION verdict
(`SESSION: CAN CLOSE | NEEDS YOU | NOT DONE — …`, its table, nothing after it).
"""

#: Where CONTRACT's wait paragraph starts: a live fleet leg's contract replaces it from here on (#106 design D2).
CONTRACT_WAITS_START = "Independent work runs in PARALLEL"
#: A live fleet leg's wait paragraph (#106 design D6): it parks at the waits its steps do not hold in the session.
FLEET_CONTRACT_WAITS = """\
Independent work runs in PARALLEL (review lanes, research, the tasks of a wave: one message). This session is a fleet
leg: the fleet keeper started it and resumes it. A wait that the Fleet leg steps of `/work-issue` hold in this session
runs AFTER the unblocked work, in the FOREGROUND with the wrapper's bounded wait (`--timeout-seconds 540`, re-issued
while it exits 11), never with sleep. At every other wait the leg PARKS: append `Phase: PARKED` and the `PARKED_ON:`
value naming what it waits on (.claude/docs/run-identity.md §5), then end the turn with the SESSION verdict
(`SESSION: CAN CLOSE | NEEDS YOU | NOT DONE — …`, its table, nothing after it). Arm no run watchdog: the keeper
resumes the leg.
"""
#: A live fleet leg's contract: CONTRACT up to its wait paragraph, then the fleet paragraph (#106 design D2).
FLEET_CONTRACT = CONTRACT.partition(CONTRACT_WAITS_START)[0] + FLEET_CONTRACT_WAITS


def run(ctx: lib.Context) -> lib.Decision:  # noqa: C901 — one block per verdict, in order
    sid = ctx.session_id
    # A payload with no session id reads nothing under the host root (#106 design D2).
    fleet = bool(sid) and ctx.live_fleet_leg()
    fleet_log = LOG_FLEET if fleet else ""
    out: List[str] = []
    rule = f"{ctx.host.rules_dir}/continuous-work.md"
    out.append(f"## Continuous work is in force ({rule})\n")
    source = ctx.payload.source or "unknown"
    if source == "compact":
        out.append(
            "The conversation was just COMPACTED. Details of earlier tool calls and reasoning are gone; the WORK\n"
            "is not. Do NOT restart, re-plan, summarize, or ask whether to continue — re-read the state below plus\n"
            "any file you still need, then resume the recorded step.\n"
        )
    elif source == "resume":
        out.append(
            "The session was RESUMED in a new process. Every background task of the previous process — a CI\n"
            "wait, a suite, a dispatched agent — is GONE: the harness reports each as `stopped` and runs no turn\n"
            "for it (measured 2026-10-10: 82 of 82). Re-issue every wait you were holding, in the FOREGROUND with\n"
            "a bounded timeout (`wait-run <id> --timeout-seconds 540` / `pipeline wait <id> --timeout-seconds\n"
            "540`, re-issued while it exits 11), then continue the recorded step. Do not summarize.\n"
        )
    else:
        out.append(f"Session start (source: {source}). If work is already in flight below, continue it.\n")
    out.append(FLEET_CONTRACT if fleet else CONTRACT)

    if not fleet:  # a live fleet leg gets no revision notice: a filtered prose notice can mislead (#106 C7)
        notice = lib.revision_notice(hooks_dir=ctx.hooks_dir)
        if notice:
            out.append(notice)

    framework = framework_report(ctx=ctx, fleet=fleet)
    if framework.text:
        out.append(framework.text)
    update = update_report(ctx=ctx)
    if update:
        out.append(update)

    out.append("## Your recorded place in the work\n")
    if not sid:
        out.append(
            "The harness supplied no session id, so this run cannot be identified. Read your own state file "
            "before acting.\n"
        )
        return lib.allow(stdout="\n".join(out))

    base = ctx.state_base
    verdict, run_dir = ctx.resolve()
    if verdict == lib.OWNED and run_dir is not None:
        state = run_dir / lib.RESUME_FILENAME
        lines = [f"State file: {state}"]
        for name in (
            "MODE",
            "Status",
            "Phase",
            "CURRENT_ISSUE",
            "BRANCH",
            "WORKTREE",
            "PR",
            "WORKABLE_ISSUES_REMAIN",
            "AWAITING_USER",
        ):
            value = ctx.field(state, name) or "(unrecorded)"
            lines.append(f"- {name + ':':<24} {value}")
        out.append("\n".join(lines) + "\n")
        phase, status = ctx.field(state, "Phase"), ctx.field(state, "Status")
        finished = (
            lib.phase_is_terminal(phase)
            or lib.phase_is_terminal(status)
            or lib.phase_is_handoff(phase)
            or lib.is_substantive_escalation(ctx.field(state, "AWAITING_USER"))
        )
        if (
            not fleet
            and ctx.host.name == lib.CLAUDE.name
            and source in ("startup", "resume", "unknown")
            and not finished
        ):
            # A session-only cron dies with its process: every new process arms its own watchdog once. Kiro has no
            # session cron (its agentSpawn arrives as source "unknown"), so it is never told to arm one. A FINISHED
            # run (terminal, handed off, or waiting on its operator) has nothing to resume: no watchdog (E1). The
            # freshly seeded run (Status NOT_STARTED) and work in flight get it — the commands arm it from here. A
            # live fleet leg is resumed by its keeper: no watchdog (#106 design D2).
            out.append(
                "Arm this process's run watchdog ONCE, before other work (continuous-work.md): CronCreate with\n"
                f"cron {lib.WATCHDOG_CRON!r}, recurring true, durable false, and exactly this prompt:\n"
                f"    {lib.WATCHDOG_PROMPT}\n"
                "It fires only while the session is idle, so it resumes a turn that died on an API error and\n"
                "costs nothing while you work.\n"
            )
        if lib.is_substantive_escalation(ctx.field(state, "AWAITING_USER")):
            out.append(
                "An escalation/approval wait IS recorded above. Verify it is still real before anything else: if it\n"
                "has been answered, or has cleared, append `AWAITING_USER: none` at the END of that file and carry\n"
                "on. While it genuinely stands, work every part of the task that does NOT depend on the answer —\n"
                "a recorded wait is never a licence to idle.\n"
            )
        else:
            out.append(
                "Resume this phase NOW. Verify the record against reality first (git status in the worktree, the\n"
                "issue and PR via the wrapper) — reality wins; reconcile the file to it. Never redo a step the\n"
                "evidence shows is done. Correct a field by APPENDING a new block at the END of that file: every hook\n"
                "reads the LAST occurrence, so an edit at the top is read by nobody.\n"
            )
        ctx.log(hook=HOOK, decision="INJECTED", detail=f"run={sid[:8]} source={source}{fleet_log}{framework.log}")
    elif verdict == lib.BROKEN:
        expected = (run_dir / lib.RESUME_FILENAME) if run_dir is not None else "(unknown)"
        out.append(
            "CANNOT BE READ. The registry declares a run for this session, but its state file does not exist:\n"
            f"    {expected}\n\n"
            "Every Stop gate is therefore judging this session on nothing, and the next one will REFUSE your\n"
            "turn-end until this is repaired. Create that exact path — do NOT invent a readable run-id label,\n"
            "because the gates key on the registry run id and a hand-chosen name puts your state where nothing\n"
            f"reads it. Include a plain `SESSION_ID: {sid}` line. Then carry on with the work.\n"
        )
        ctx.log(hook=HOOK, decision="BROKEN", detail=f"run={sid[:8]} expected={expected}{fleet_log}{framework.log}")
    else:
        out.append(
            "No orchestrator/spec run is registered for this session, so there is no recorded place to restore.\n"
            "That is normal for an ordinary session. It is NOT an invitation to guess: this hook deliberately\n"
            'does not fall back to "the most recently touched run", because doing so previously handed one\n'
            "session another run's issue number, branch and worktree as though they were its own.\n"
        )
        singleton = lib.resolve_owned_state_file(base, sid, ctx.states)
        if singleton is not None and singleton.is_file():
            lines = [
                "A single-run spec workflow IS recorded at the shared location:",
                f"    {singleton}",
            ]
            for name in ("CURRENT_SPEC", "Phase", "Status", "CURRENT_TASK"):
                lines.append(f"- {name + ':':<24} {ctx.field(singleton, name) or '(unrecorded)'}")
            lines.append("Re-read that spec's tasks.md and its decision log, then continue the recorded phase.")
            out.append("\n".join(lines) + "\n")
            ctx.log(
                hook=HOOK,
                decision="UNREGISTERED_SINGLETON",
                detail=f"session={sid[:8]} spec_state={singleton}{fleet_log}{framework.log}",
            )
        else:
            ctx.log(hook=HOOK, decision="UNREGISTERED", detail=f"session={sid[:8]}{fleet_log}{framework.log}")

    dirty = lib._git(["status", "--porcelain"], ctx.project_dir)  # noqa: SLF001 — library helper
    if dirty and dirty.strip():
        count = len([line for line in dirty.splitlines() if line.strip()])
        out.append(
            f"Note: the working tree has {count} uncommitted change(s) — likely work in progress. Finish and "
            "commit\nit per keep-git-clean.md rather than treating it as done.\n"
        )
    return lib.allow(stdout="\n".join(out))
