# Design — issue #106: give the gates a fleet mode and add a cooperative fleet stop gate

Tier: M. Requirements: `requirements.md`. Decisions: `decisions/decision-log.md`. Builds on #104
(`.claude/specs/issue-104-fleet-parked-release/design.md` D1 to D5), whose host root, fleet paths and
`fleet_ownership` it reuses unchanged.

## User Prompts

Copied from `prompts.md`; no question was put to the operator.

> ## 2026-12-30 — the session prompt
>
> The operator invoked `/auto-work` to work the open-issue backlog autonomously. The issue-work orchestrator picked
> #106 and derived `prompt.md` from the issue body. No interview took place.
>
> ## 2026-12-30 — the driving prompt (issue #106 body, the ask verbatim)
>
> Ask: For a live fleet leg, gate_reinject and gate_issue_loop tell the leg to park at its waits and that the keeper,
> not the leg, fast-forwards the checkout, and they ask for no watchdog. gate_stop_failure prints nothing and records;
> for a keeper-owned run it still records the failure but writes no supervisor resume request, because the keeper
> resumes the leg itself and two drivers must not resume one session. A new PreToolUse fleet stop gate refuses further
> tool calls with 'park now' while the keeper's stop file for the session exists, the cooperative stop channel.
> gate_claim stays as it is: under Decision 11 the leg claims its own issue, so claim-check exits 0 as it does today.

## Overview

One predicate, `Context.live_fleet_leg()`, asks #104's `fleet_ownership` once per dispatch whether the live keeper's
valid record names this session for this project. Three gates branch on it: `gate_reinject` swaps its wait paragraph,
its framework lines and its watchdog request for fleet texts and withholds the revision notice; `gate_issue_loop`, for
a run in the fleet mode, swaps the same parts of its contract, freshness, hand-off and brake refusals;
`gate_stop_failure` records the failure and queues no resume. A new PreToolUse gate, `gate_fleet_stop`, stats the
session's stop file on every shell and write call and, while it exists for a live fleet leg, refuses every call that is
neither a write of the run's state file nor a drain command. Every fleet text is a module constant; today's constants
are left as they are, and each fleet text is derived from or placed beside them. A session that is not a live fleet
leg takes today's path through every gate.

## Design

### D1 — hooklib: the predicate and the keeper sentences

- `Context.live_fleet_leg(self) -> bool` — `fleet_ownership(host_root=self.host_root, session=self.session_id,
  project_dir=self.project_dir).owned`, computed on the first call and kept in a new `self._live_fleet_leg:
  Optional[bool] = None` set in `__init__`. It never raises: `host_root` is `host_root_or_none()` (#104 D1) and
  `fleet_ownership` fails a check rather than raise (#104 D2). It is placed after `Context.owned_parked_leg`.
- `FLEET_FOLLOW_LINES: Tuple[str, ...]`, beside `FOLLOW_MOVE`: the keeper sentences both gates print for a stale
  framework (D6). `framework_follow_lines`, `framework_follow_verdict` and `FOLLOW_MOVE` are not edited (UB-2): the
  sanctioned-move precondition text stays #92's.

Nothing else in hooklib changes; `owned_parked_leg`, `release_kind` and `run_is_released` keep #104's bodies (UB-4).

### D2 — `gate_reinject`

Constants (texts in D6): `CONTRACT` is not edited. `CONTRACT_WAITS_START = "Independent work runs in PARALLEL"`,
`FLEET_CONTRACT_WAITS`, and `FLEET_CONTRACT = CONTRACT.partition(CONTRACT_WAITS_START)[0] + FLEET_CONTRACT_WAITS`:
today's contract up to its wait paragraph, then the fleet paragraph. `str.partition` never raises; were the anchor
gone, `FLEET_CONTRACT` would carry today's `wait-landed` and AC-1.1's test fails. `LOG_FLEET = " fleet=leg"`.

`run`: `sid = ctx.session_id` moves to the top, and `fleet = bool(sid) and ctx.live_fleet_leg()` follows it, so a
payload with no session id reads nothing under the host root. Then:

| Part of the output | Not a live fleet leg (today) | Live fleet leg |
|---|---|---|
| heading and source paragraph (compact, resume, startup) | as today | as today |
| contract | `CONTRACT` | `FLEET_CONTRACT` |
| revision notice | `lib.revision_notice(ctx.hooks_dir)` | none: `revision_notice` is not called |
| framework report | `framework_report(ctx=ctx, fleet=False)` | `framework_report(ctx=ctx, fleet=True)` |
| update report, recorded place, escalation and resume paragraphs, BROKEN and UNREGISTERED texts, dirty note | as today | as today |
| watchdog request (OWNED, Claude host, startup, resume or unknown, run not finished) | as today | none |
| decision-log detail | as today | today's detail with `LOG_FLEET` before `framework.log` |

`framework_report(ctx, fleet: bool = False)`. `framework_stale_cached` runs as today. When it answers a stale ref and
`fleet` holds, the text is the `STALE_HEAD` line (with `CONTRACT_LAG` on a contract change) followed by
`lib.FLEET_FOLLOW_LINES`, and the log is `LOG_TRUNK` only; neither `is_main_checkout` nor `framework_follow_verdict`
is called, so no git process starts for the verdict (AC-4.1). Without `fleet` the function is today's.

### D3 — `gate_issue_loop`

Constants (texts in D6): `CONTRACT_TEXT` is not edited. `CONTRACT_WAITS_START = "  * Independent work runs in
PARALLEL"`, `CONTRACT_END_START = "  * A run that is done for now ENDS"`, `FLEET_CONTRACT_WAITS_TEXT`, and
`FLEET_CONTRACT_TEXT`: with `head, _, rest = CONTRACT_TEXT.partition(CONTRACT_WAITS_START)` and
`_, end_start, end = rest.partition(CONTRACT_END_START)`, it is `head + FLEET_CONTRACT_WAITS_TEXT + end_start + end`.
`FLEET_QUEUED_LINES`, `FLEET_FINISH_LINES`, `FLEET_PARKED_WAY_OUT`, `FLEET_HANDOFF_LANDING`, and
`FLEET_FRAMEWORK_VERDICT = "FLEET"` (a decision-log word only).

The leg test. In `run`, after the fields are read, a local `def fleet_leg() -> bool` returns
`lib.mode_is_fleet(mode=mode) and ctx.live_fleet_leg()`. It is called only where a text is built — the hand-off
refusal in `checked_release`, the contract handshake, the freshness block and the brake — so no release path reads
anything new, and a run outside the fleet mode never reaches `fleet_ownership` here (AC-5.2, UB-4). For a run in the
fleet mode this narrows #104's UB-9, which kept every Stop gate off the host root unless the run was also PARKED with a
valid PARKED_ON: the text choice now reads the ownership record of a working fleet-mode run.

Message functions; each gains a keyword `fleet: bool = False`, and with it false returns today's text (UB-1):

- `_contract_message(ctx, run_dir, version, fleet=False)` — with `fleet`, `FLEET_CONTRACT_TEXT` in place of
  `CONTRACT_TEXT` and no revision notice (`revision_notice` is not called).
- `_handoff_message(state, issue, pr, reasons, wrapper, recorded="HANDED_OFF", fleet=False)` — with `fleet`, its first
  bullet (the `Phase: QUEUED` and foreground landing wait) is `FLEET_HANDOFF_LANDING` formatted with `pr =
  _first_number(pr) or "<PR>"` and `state`; the checklist bullet and the last line are today's (AC-1.4).
- `_brake_message(..., mode="", fleet=False)` — with `fleet`: the non-loop `QUEUED` branch is `FLEET_QUEUED_LINES`
  (AC-1.4); the single-issue branch (the final `else`) is `FLEET_FINISH_LINES`; `FLEET_PARKED_WAY_OUT` follows the
  `proven pause` way out (AC-1.5); the watchdog block is not added whatever `watchdog` says. The loop `QUEUED` branch
  is left as it is (it needs a loop MODE, which the fleet mode is not), and so is the hand-off branch: a fleet-mode run
  at a hand-off Phase gets `RELEASE_HANDOFF` from `hooklib.release_kind` and is judged by `checked_release`.
- `_fleet_freshness_message(run_dir, stale)` — new (D6).
- `_landed_message` is not edited: it is built only for a loop MODE with `QUEUED_PRS`, which the fleet mode never is.

`run`, the freshness block. Inside `if not ack.is_file():`, a `fleet_leg()` that holds replaces the verdict:
`framework_follow_verdict` is not called; at the cap the gate writes the auto-acknowledgement and falls through to the
brake as today; otherwise it returns `block_or_stand_down(detail=f"framework={FLEET_FRAMEWORK_VERDICT}
local={version} trunk={key} run={sid[:8]}", reason=FRAMEWORK_BLOCK_REASON, message=_fleet_freshness_message(...))`.
The main-checkout test, the cache and the acknowledgement key are today's, so the leg is refused once per release
(AC-4.2). A run for which `fleet_leg()` is false takes today's block unchanged.

The other texts the gate can give a fleet-mode run — `_broken_message`, the `allow_at_cap`, NO_VERDICT and
counter-unwritable messages — hold no desktop instruction today and are not edited; AC-1.2's tests cover the
`allow_at_cap` and NO_VERDICT ones.

### D4 — `gate_stop_failure`

`KEEPER_OWNS = "the fleet keeper owns the run"`. After today's test `if error in NOT_RESUMABLE or not claimed or
released:` (unchanged, with its reasons), a new test: when `ctx.live_fleet_leg()` holds, it logs `RECORDED` with
`run=<run> error=<error> (KEEPER_OWNS)` and returns `lib.allow()`, writing no request (AC-2.1). The failure is written
to `stop_failure.json` before either test, as today. No MODE test applies: a keeper-owned session whose run lost its
MODE is still the keeper's to resume. A run the earlier test already dismisses never reaches the ownership read, so its
log reason is today's; a run that is not a live fleet leg queues today's request (AC-5.1).

### D5 — `gate_fleet_stop`, the cooperative stop gate (new)

`src/hooks/gate_fleet_stop.py`, a framework PreToolUse gate in the form of `gate_no_sleep.py` and
`gate_framework_paths.py`:

- `HOOK = "fleet-stop"`, `EVENT = "pre-tool-use"`, `ORDER = 12` (after `no-env-vars` at 10, before `no-foreground-sleep`
  at 15 and every gate that asks the tracker or reads run evidence).
- `SHELL_TOOLS = {"Bash", "shell", "execute_bash", "execute_cmd", "executeBash"}`, `WRITE_TOOLS = {"Write", "Edit",
  "MultiEdit", "NotebookEdit", "fs_write", "write"}`, `STATE_WRITE_TOOLS = WRITE_TOOLS - {"NotebookEdit"}`, and
  `TOOLS = SHELL_TOOLS | WRITE_TOOLS`. These are the sets `gate_no_sleep.TOOLS` and `gate_framework_paths.TOOLS` declare.
- Payload and state names: `FIELD_TOOL_INPUT = "tool_input"`, `TARGET_FIELDS = ("file_path", "path")` (Claude Code's
  `file_path`, Kiro's `path`), `STATE_BRANCH = "BRANCH"`.
- Command grammar: `GIT = "git"`, `GIT_DIR_OPTION = "-C"`, `DRAIN_SUBCOMMANDS = frozenset({"add", "commit"})`,
  `PUSH = "push"`, `PUSH_OPTIONS = frozenset({"-u", "--set-upstream"})`, `HEAD_REFSPEC_PREFIX = "HEAD:"`,
  `FORBIDDEN_ANYWHERE = ("\\", "`", "$")`, `FORBIDDEN_UNQUOTED = frozenset("<>()#{}*?[")`, `SEPARATORS =
  frozenset(";&|\n")`, `BLANKS = frozenset(" \t")`, `SINGLE_QUOTE = "'"`, `DOUBLE_QUOTE = '"'`.
- Decision-log words: `DECISION_BLOCK = "BLOCK"`, `DECISION_ALLOW_DRAIN = "ALLOW_DRAIN"`.
- Exceptions: `FleetStopError(lib.FleetError)`, which inherits `details=None`, and
  `NotDrainCommandError(FleetStopError)` (`coding-standards.md` §5, §6).

Registration. Gates are discovered by file (`hooks.discover_gates`), so the module needs no registration of its own.
The PreToolUse matcher is the union of every gate's `TOOLS` (`hooks.tool_matcher`); `TOOLS` lies inside the union
today's gates declare, so `hooks.registration_block()`, every installed `settings.json` and
`templates/framework-entries/settings.json.template` stay as they are (UB-6). The installer copies `src/hooks/` whole
(`src/payload/scripts/framework_installer/layout.json`, to `.claude/hooks/` and `.kiro/hooks-bin/`), and
`config/toolchain.json` gains the file when a release is promoted (`scripts/toolchain_manifest.py`). Under Kiro,
`kiro_hooks.py` dispatches `pre-tool-use` through `hooks.dispatch`, so the gate runs there too, on Kiro's tool names in
`TOOLS`. Claude Code fires PreToolUse for a subagent's tool calls with the main conversation's `session_id`
(code.claude.com/docs/en/hooks), so a stopped leg's subagents are refused alike.

`run(ctx)`, in order; the first step that answers decides:

| # | Test | Answer |
|---|---|---|
| 1 | `ctx.payload.tool_name` not in `TOOLS` | allow |
| 2 | `ctx.session_id` empty | allow |
| 3 | `ctx.host_root` is `None` | allow |
| 4 | `stop_requested(host_root=..., session=...)` false | allow |
| 5 | `ctx.live_fleet_leg()` false | allow |
| 6 | tool in `STATE_WRITE_TOOLS` and `is_state_write(ctx=ctx, state=state)` | log `ALLOW_DRAIN` `<who> state file`, allow |
| 7 | tool in `SHELL_TOOLS` and `is_drain_command(command=ctx.payload.command, branch=branch)` | log `ALLOW_DRAIN` `<who> drain command`, allow |
| 8 | otherwise | log `BLOCK` `<who>`, `lib.block(reason=stop_message(stop=..., state=state, branch=branch))` |

`<who>` is `run=<the run directory's name, else sid[:8]> tool=<tool name>`; no log line holds the command text.
Steps 1 to 4 cost a set lookup and one `stat`, the cost every shell and write call of every session pays. Steps 1 to
5 log nothing, so a session that is not a stopped live fleet leg leaves no trace of the gate (AC-3.4, AC-5.1).

Before step 6, `verdict, run_dir = ctx.resolve()`; `state = run_dir / lib.RESUME_FILENAME` when `run_dir` is not
`None` (OWNED, or BROKEN's expected path, whose creation is the repair), else `None`; `branch = ctx.field(path=state,
name=STATE_BRANCH)` when `state` is given, else `""`.

Functions:

- `stop_requested(*, host_root: Path, session: str) -> bool` — `lib.fleet_stop_path(host_root=..., session=...)
  .is_file()`; false on `FleetSessionIdError` and on `OSError` (`Path.is_file` propagates a permission error,
  docs.python.org/3.9/library/pathlib.html, as #104's `_fleet_file_exists` handles it). A directory is no stop file.
- `is_state_write(*, ctx: lib.Context, state: Optional[Path]) -> bool` — false when `state` is `None` or `tool_input`
  is no object; the targets are every non-empty string of `TARGET_FIELDS` (a tool writes the field it reads and
  ignores the other, so each is checked); false when there is none, or one whose first component is `~` (Kiro
  expands it to the home directory); a relative target is joined to `ctx.project_dir`; true when every
  `target.resolve() == state.resolve()` (non-strict resolution; `Path` equality is case-insensitive on Windows, #104
  D2). `OSError`, `ValueError` and `RuntimeError` answer false.
- `simple_commands(*, command: str) -> List[List[str]]` — the words of each simple command, read left to right in
  three states. Plain: a blank ends a word; a separator ends the word and the simple command; a `FORBIDDEN_UNQUOTED`
  character raises; a quote enters its state; any other character extends the word. Single: every character up to the
  next `'` extends the word. Double: every character up to the next `"` extends the word. A quoted run joins the word it
  touches (`a"b c"d` is one word `ab cd`; `""` is an empty word). It raises `NotDrainCommandError` first when the
  command holds any of `FORBIDDEN_ANYWHERE`, and at the end when a quote is open. Empty simple commands are dropped. A
  backslash is refused because it is the one character that changes how a quote ends (the GNU Bash Reference Manual,
  "Double Quotes": within double quotes `$`, `` ` `` and `\` keep their special meaning); a backtick and `$` because
  every expansion that runs inside double quotes starts with one of them (parameter and arithmetic expansion, `$(…)`,
  and bash 5.3's `${ command; }`, tiswww.case.edu/php/chet/bash/NEWS, bash-5.3 item s); and unquoted braces and glob
  characters because brace and pathname expansion make new words after the scan (the same manual, "Shell Expansions");
  `!` history expansion, the one other expansion inside double quotes, is off in a non-interactive shell (bash
  `help set`, `-H`).
- `is_drain_invocation(*, words: List[str], branch: str) -> bool` — `words[0] == GIT`; every `-C` that follows is
  consumed with the word after it (none left is false); the next word is the subcommand. A subcommand in
  `DRAIN_SUBCOMMANDS` is true whatever follows. `push` is true when every following word that starts with `-` is in
  `PUSH_OPTIONS`, exactly two do not, `branch` is no placeholder (`lib.is_placeholder`), and the second is `branch` or
  `HEAD_REFSPEC_PREFIX + branch`. Anything else is false.
- `is_drain_command(*, command: str, branch: str) -> bool` — `simple_commands` gives at least one simple command and
  `is_drain_invocation` holds for each; `NotDrainCommandError` answers false.
- `stop_message(*, stop: Path, state: Optional[Path], branch: str) -> str` — the refusal of D6 with its no-state and
  no-branch variants.

The gate does not judge the options of `git add` or `git commit`: an allowed call still runs every later PreToolUse
gate (`hooks.dispatch`), so `spec-tdd-gate` still refuses `--no-verify` and `merge-steward` a trunk push (UB-7). The gate
runs no git process, so it does not check which branch a commit lands on; the push, the one act that leaves the
machine, is bound to the run's recorded `BRANCH`.

### D6 — The texts

Every text is a module constant (or a function of them); none contains `wait-landed`, `CronCreate` or `merge --ff-only`.

`hooklib.FLEET_FOLLOW_LINES`:

```
This session is a fleet leg: the fleet keeper, not this leg, fast-forwards the checkout. The keeper drains the
fleet and moves the checkout once no leg is active, so move nothing yourself: carry on to your next wait and park
there; the keeper resumes this leg.
```

`gate_reinject.FLEET_CONTRACT_WAITS`:

```
Independent work runs in PARALLEL (review lanes, research, the tasks of a wave: one message). This session is a fleet
leg: the fleet keeper started it and resumes it. A wait that the Fleet leg steps of `/work-issue` hold in this session
runs AFTER the unblocked work, in the FOREGROUND with the wrapper's bounded wait (`--timeout-seconds 540`, re-issued
while it exits 11), never with sleep. At every other wait the leg PARKS: append `Phase: PARKED` and the `PARKED_ON:`
value naming what it waits on (.claude/docs/run-identity.md §5), then end the turn with the SESSION verdict
(`SESSION: CAN CLOSE | NEEDS YOU | NOT DONE — …`, its table, nothing after it). Arm no run watchdog: the keeper
resumes the leg.
```

`gate_issue_loop.FLEET_CONTRACT_WAITS_TEXT`:

```
  * Independent work runs in PARALLEL — review lanes, research bursts and the tasks of a wave go out in one
    message. This run is a fleet leg the fleet keeper started and resumes. A wait that the Fleet leg steps of
    `/work-issue` hold in this session runs AFTER the unblocked work, in the FOREGROUND with the wrapper's bounded
    wait (`--timeout-seconds 540`, re-issued while it exits 11), never with sleep. At every other wait the leg PARKS:
    it appends `Phase: PARKED` and the `PARKED_ON:` value naming what it waits on (.claude/docs/run-identity.md §5)
    and ends the turn with the SESSION verdict. It arms no run watchdog; the keeper resumes it.
```

`gate_issue_loop.FLEET_QUEUED_LINES` (`{phase}`, `{pr}`):

```
Phase '{phase}': the PR is in the merge steward's queue, and a fleet leg does not hold that wait. Park on its
landing: append 'Phase: PARKED' and 'PARKED_ON: landing #{pr}', then end the turn with the SESSION verdict. The
keeper resumes this leg when the PR lands or comes back.
```

`gate_issue_loop.FLEET_FINISH_LINES` (`{remain}`, `{issue}`):

```
WORKABLE_ISSUES_REMAIN is '{remain}', so this is a single-issue run: FINISH issue {issue} end to
end — implement, prove, PR, CI green, then merge and close (or, where the merge steward lands the
trunk, enqueue, park on its landing, then hand off the deploy check), parking at each wait on the way.
That field selects this wording only; it does not and cannot release this gate.
```

`gate_issue_loop.FLEET_PARKED_WAY_OUT`:

```
  * parked       -> 'Phase: PARKED' with a 'PARKED_ON:' value (.claude/docs/run-identity.md §5); released
                    while the fleet keeper owns this leg, and the keeper resumes it
```

`gate_issue_loop.FLEET_HANDOFF_LANDING` (`{pr}`, `{state}`):

```
  * a PR has not landed: park on its landing — append 'Phase: PARKED' and 'PARKED_ON: landing #{pr}' to
        {state}
    and end the turn; the keeper resumes this leg when the PR lands or comes back;
```

`gate_issue_loop._fleet_freshness_message(run_dir, stale)`, `{key}` the acknowledgement key:

```
issue-loop-gate: REFUSING the stop — refs/remotes/<ref> carries FRAMEWORK REVISION {key}; this checkout runs
<local tag or contract>.
The rules, phase fragments, agents and hooks this session works under were REPLACED on the trunk.

<FLEET_FOLLOW_LINES>

Create this file so this message does not repeat:
    <lib.framework_ack_file(run_dir=run_dir, version=key)>

Then continue the work. Do not end the turn to report having read this.
```

`gate_fleet_stop.stop_message`, built from `PARK_NOW = "park now"`, `STOP_HEAD`, `STOP_STATE_LINES`,
`STOP_NO_STATE_LINES`, `STOP_GIT_LINES`, `STOP_NO_BRANCH_LINES`, `STOP_TAIL` and `STOP_NO_STATE_TAIL`:

```
fleet-stop: park now — the fleet keeper asked this leg to stop: its stop file <stop> exists.
Every shell and file-write call is refused except these two:
  * a write of this run's state file with the Edit or Write tool:
        <state>
  * the commit and push of your issue branch: one shell command made only of `git add …`, `git commit …` and
    `git push <remote> <BRANCH>` (or `HEAD:<BRANCH>`, with `-u` when needed), each as `git` or `git -C <dir>`;
    give the message with `-m "…"`. A backslash, a backtick or `$` anywhere, or an unquoted `<`, `>`, `(`, `)`, `#`,
    `{`, `}`, `*`, `?` or `[`, refuses the whole call, as does any other command.
Commit and push the work worth keeping, then APPEND at the END of the state file:
    Phase: PARKED
    PARKED_ON: drain
and end the turn with the SESSION verdict. The keeper, not you, resumes this leg.
```

Variants: with no state file, the first bullet is `* no write: the gates name no run state file for this session`
and the tail is `End the turn with the SESSION verdict. The keeper, not you, resumes this leg.`; with no BRANCH, the
second bullet names `git add …` and `git commit …` only and says `this run records no BRANCH, so no push is allowed`.

### Error handling

- `Context.live_fleet_leg` never raises; a read or parse that fails makes the session no live fleet leg, so every gate
  takes today's path (AC-5.1).
- `gate_reinject` exits 0 for every input, as today; its fleet path starts no process beyond today's freshness cache.
- `gate_issue_loop` keeps its fail-closed policy (a raise is ABORTED by the dispatcher); the fleet path adds no call that
  raises.
- `gate_stop_failure` exits 0 and prints nothing for every input (UB-8).
- `gate_fleet_stop` fails open on every read before it knows the session is a stopped live fleet leg (steps 1 to 5), so
  no session without a stop file can be refused by it, and a home directory it cannot resolve refuses nothing. After
  step 5 it fails closed: a payload whose shape it cannot read is no state-file write and no drain command, so it is
  refused. A stopped leg can always end its turn — Stop is no tool call — and the Stop gates release its
  `Phase: PARKED` with `PARKED_ON: drain` while its keeper owns it and its MODE is the fleet mode (#104 D5); a leg that
  claimed an issue in another MODE is held by the brake until its cap or K6 #117's kill. A raise inside the gate is
  skipped by `hooks.dispatch` with a note on stderr and an `ERROR` decision-log line (fail open, UB-7).

### Data flow

```
keeper (K1, K2, K6)  writes  <host root>/fleet/host/heartbeat.json, fleet/legs/<S>.json, fleet/stop/<S>
SessionStart  -> gate_reinject     -> Context.live_fleet_leg -> fleet_ownership -> FLEET_CONTRACT, FLEET_FOLLOW_LINES
PreToolUse    -> gate_fleet_stop   -> stat fleet/stop/<S> -> live_fleet_leg -> state write | drain command | park now
Stop          -> gate_issue_loop   -> mode_is_fleet -> live_fleet_leg (only where a text is built) -> fleet texts
StopFailure   -> gate_stop_failure -> stop_failure.json, then live_fleet_leg -> no .resume-requests/<run>.json
```

### Design choices (each reversible)

- C1 A live fleet leg is a session the live keeper's valid record names, with no MODE or Phase test. Alternatives: the
  fleet MODE as well (the first SessionStart of a leg sees the seeded `MODE: unset` and would be asked to arm a
  watchdog); #104's owned parked leg (a working leg would get desktop texts).
- C2 The issue-loop gate asks ownership only for a run in the fleet mode and only where it builds a text.
  Alternatives: for every claimed run (every desktop Stop would read the host root); MODE alone (a leg whose keeper
  died would be told to park, and the Stop gates refuse that park).
- C3 The stop gate judges shell and write tools only. Alternative: every tool (no `TOOLS`): the derived matcher is
  dropped (`hooks.tool_matcher`), so every tool call of every session starts the dispatcher, and every installed
  `settings.json` and the shipped template change.
- C4 A drain command is an allow-list read by the gate's own quote-aware scanner. Alternatives:
  `lib.strip_quoted` with `lib.command_segments` (it strips double-quoted runs before single-quoted ones, so
  `git commit -m 'say "hi' ; rm x ; echo '"'` reads as one commit); `shlex` (its default whitespace includes the line
  break, so `git add -A` and `rm -rf x` on two lines read as one command); allowing `cd` or `git status` (beyond the
  ask's two exceptions).
- C5 `git add` belongs to "the commit"; the push is bound to the recorded BRANCH; commit options are left to the later
  gates. Alternatives: no `git add` (a new file could not be committed); checking the checked-out branch (a git process
  per call under stop).
- C6 The fleet texts are constants beside today's, which are not edited; the two contracts are derived from today's
  with `str.partition`. Alternatives: full copies (two texts that drift); splitting today's constants (rewrites the
  desktop texts' source).
- C7 The revision notice is withheld from a live fleet leg. Alternative: filtering its lines (a filtered prose notice
  can mislead).
- C8 `gate_stop_failure` tests ownership without the MODE. Alternative: with it (a leg that lost its MODE would be
  resumed by the keeper and the supervisor).

## Testing Strategy

Every new test injects its host root under `tmp_path` (`Context(host_root=...)`, `hooks.dispatch(...,
host_root=...)`), seeds the heartbeat, the record and the stop file through `fleet_heartbeat_path`,
`fleet_record_path` and `fleet_stop_path` as `test_stop_gates.FleetArena` does, sets no environment variable and passes
`environ={}`. A suite that injects no root makes `ctx.host_root` the real `<home>/.sff`, where the gates only stat a
path keyed on a synthetic session id; nothing is written there (UB-5). Every new test that injects a host root
asserts afterwards that it holds only the seeded files (UB-5). The desktop instructions are a test constant
`DESKTOP_INSTRUCTIONS = ("wait-landed", "CronCreate", "merge --ff-only")`. The not-owned causes are #104's seven
(`malformed record`, `other session`, `other project`, `no heartbeat`, `stale heartbeat`, `other keeper`, `no record`)
plus an unresolvable root (`Path.home` replaced by a function raising `RuntimeError`).

`src/hooks/tests/test_reinject.py` (with `pinned_clock`, so the real `REVISION_NOTICE.md`, which names `CronCreate` and
`wait-landed`, is inside its window; its `dispatch` helper gains `host_root`):

- `test_a_live_leg_is_given_no_desktop_instruction` (AC-1.1): each source (`startup`, `resume`, `compact`, `""`) ×
  each verdict (OWNED with an unfinished run, BROKEN, UNREGISTERED) for a session with a valid record, with
  `lib.framework_stale_cached` replaced to answer a contract-change `FrameworkStale`, `lib.is_main_checkout` to answer
  true and `lib.framework_follow_verdict` to answer `lib.FollowVerdict(verdict=lib.FOLLOW, paths=(), more=0,
  runs=())`: the stdout holds no desktop instruction. Its control, the same rows without the record, holds
  `CronCreate` (OWNED, startup), `wait-landed` and `merge --ff-only`.
- `test_a_live_leg_is_told_to_park` (AC-1.3), through `hooks.dispatch("session-start", ..., environ={}, cwd=arena,
  hooks_dir=HOOKS, host_root=host)`: the stdout holds the test's own literals `Phase: PARKED`, `PARKED_ON:` and
  `no run watchdog` (any case), and not `lib.WATCHDOG_PROMPT`; `FLEET_CONTRACT` starts with `CONTRACT`'s text before
  `CONTRACT_WAITS_START`.
- `test_a_live_leg_with_a_stale_framework_is_told_the_keeper_moves_it` (AC-4.1): as the first test, with
  `lib.framework_follow_verdict` replaced by a function that fails the test: the stdout holds the `STALE_HEAD` line and
  the literals `the fleet keeper, not this leg, fast-forwards the checkout` and `next wait and park`; the decision-log
  line holds ` fleet=leg`.
- `test_session_start_without_a_live_leg_is_today_s` (AC-5.1, UB-1, UB-2): for each not-owned cause, the stdout and the
  decision-log decisions equal those of the same arena with an empty host root, and hold `CONTRACT`, the revision
  notice and, with the first test's three replacements, `lib.framework_follow_lines`' FOLLOW lines.

`src/hooks/tests/test_stop_gates.py` (the existing `FleetArena`, its state gaining `BRANCH` and `PR: 1540`;
`Freshness.run` gains an optional `host_root`):

- `test_loop_live_leg_texts_name_no_desktop_instruction` (AC-1.2): with `lib.today_iso` pinned inside the revision
  notice's window, a live leg in the fleet mode is refused at an unacknowledged contract, at Phase FIX with
  WORKABLE_ISSUES_REMAIN `no` and `yes`, at Phase QUEUED, with `session_crons: []` in the payload, and at Phase
  HANDED_OFF with a wrapper stub under `scripts/github_wrapper.py` exiting `HANDOFF_REFUSED` (as
  `test_delivery_gates.install_wrapper` writes one); it is allowed at the cap and at HANDED_OFF without a wrapper
  (NO_VERDICT). No stderr holds a desktop instruction.
- `test_loop_live_leg_message_functions_name_no_desktop_instruction` (AC-1.2): the exhaustive product of
  `_brake_message(fleet=True, mode=FLEET_MODE_VALUE)` over Phase {QUEUED, FIX, HANDED_OFF, PARKED}, remain {yes, no},
  issue {104, none}, watchdog {True, False, None} and PR {"", "#1540 (queued)"}; `_handoff_message(fleet=True)` with PR
  {"", "1540"}; `_contract_message(fleet=True)`; `_fleet_freshness_message`: none holds a desktop instruction.
- `test_loop_live_leg_is_told_to_park` (AC-1.3, AC-1.4, AC-1.5), through `hooks.dispatch("stop", ..., environ={},
  cwd=fleet.root, hooks_dir=HOOKS_DIR, host_root=fleet.host_root)`: the contract refusal holds the test's own literals
  `Phase: PARKED`, `PARKED_ON:` and `no run watchdog` (any case); the QUEUED refusal and the hand-off refusal hold
  `PARKED_ON: landing #1540`, and the same with no PR recorded hold `PARKED_ON: landing #<PR>`; the FIX refusal holds
  `'Phase: PARKED'` and `'PARKED_ON:'` after `THE WAYS OUT`.
- `test_loop_live_leg_stale_framework_names_the_keeper` (AC-4.2): the `Freshness` arena (real git, a stale main
  checkout) seeded as a live leg in the fleet mode, `lib.framework_follow_verdict` replaced by a function that fails
  the test: exit 2; the stderr holds `FRAMEWORK REVISION {NEW_FRAMEWORK}`, the literals `the fleet keeper, not this
  leg, fast-forwards the checkout` and `next wait and park`, and the acknowledgement path, and no `merge --ff-only`;
  once that file exists, the next stop falls through to the brake, as
  `test_freshness_told_once_falls_through_to_the_brake` shows for a desktop run.
- `test_loop_without_a_live_leg_is_today_s` (AC-5.1): for each not-owned cause, each refusal of the first test equals
  the refusal of the same arena with an empty host root in exit code, stderr, decision-log decisions
  (`FleetArena.loop_decisions`) and the relative paths of the files under the project tree; the QUEUED one holds
  `wait-landed` and the `session_crons: []` one `CronCreate`.
- `test_loop_outside_the_fleet_mode_reads_no_host_root` (AC-5.2, UB-4): MODE `SINGLE_ISSUE` with a valid record and a
  live keeper, `lib.fleet_ownership` replaced by a recorder, at each refusal of the first test (the contract handshake,
  the brake, the hand-off refusal) and at the `Freshness` stale framework (the freshness block): each equals in exit
  code, stderr and decision-log decisions the refusal of the same arena without the record, the QUEUED one holds
  `wait-landed`, and the recorder holds no call.
- `test_desktop_texts_are_today_s` (UB-1): without `fleet`, `_brake_message` at QUEUED holds `wait-landed` and with
  watchdog False `CronCreate`, `_handoff_message` holds `wait-landed`, and `CONTRACT_TEXT` holds `wait-landed`;
  `FLEET_CONTRACT_TEXT` starts with `CONTRACT_TEXT`'s text before `CONTRACT_WAITS_START` and ends with the text from
  `CONTRACT_END_START` on.

`src/hooks/tests/test_session_verdict.py` (one test restated, UB-4):
`test_a_run_failing_one_field_test_never_reaches_the_ownership_check` keeps its three rows; its `OwnershipRecorder` also
records the name of each call's caller (`sys._getframe(1).f_code.co_name`). Every row asserts that no call came from
`owned_parked_leg` — #104's PARKED field tests still gate the PARKED check — and the `not-the-fleet-mode` row asserts
that no call came at all. The two fleet-mode rows may hold calls from `live_fleet_leg`, the issue-loop gate's text
choice (D3).

`src/hooks/tests/test_fleet_gates.py` (new). It ships to every project (`.claude/hooks/tests/`), so it imports pytest,
the standard library and the `src/hooks/` modules it tests only — no Hypothesis and no sibling test module
(`conftest.py` puts only `src/hooks` on the path): its not-owned causes and decision-log reader are its own. Each test
body loads `gate_fleet_stop` by path, as `test_gate_framework_paths.load_gate` does. Its `StoppedLeg` arena: a
registered run whose state records `MODE: SINGLE_ISSUE_FLEET`, `Phase: FIX`, `CURRENT_ISSUE: 106` and
`BRANCH: issue-106-fleet-gate-branches`, a live heartbeat, a valid record and the stop file.

- `test_a_stopped_leg_is_refused_with_park_now` (AC-3.1): Bash `ls`, Bash
  `python scripts/github_wrapper.py issue comment 106`, each write tool on `src/x.py`, `Edit` of the run's
  `workflow_state.md`, `Edit` of another run's `resume_state.md`, and `Edit` with `file_path` `src/x.py` and `path` the
  state file: exit 2; the stderr holds `park now`, the stop path, the state path, `Phase: PARKED`, `PARKED_ON: drain`
  and `SESSION verdict`. For a leg no registry entry names, Bash `ls` exits 2; the stderr holds `park now`, the stop
  path, the no-state bullet and `SESSION verdict`.
- `test_a_stopped_leg_may_write_its_state_file` (AC-3.2): each tool of `STATE_WRITE_TOOLS` (Kiro's with `path`) on the
  state file written absolute, relative to the project directory, and through a `..` detour: exit 0, no stderr.
- `test_a_stopped_leg_may_commit_and_push_its_branch` (AC-3.2): `git add -A`; `git commit -m "wip; a | b > c"`;
  `git add -A && git commit -m "x" && git push origin <B>`; `git -C "D:/Code Workspace/w" push -u origin HEAD:<B>`;
  `git push --set-upstream origin <B>`; three of them on three lines: exit 0.
- `test_a_command_that_is_not_a_drain_command_is_refused` (AC-3.3), one row per clause and the shapes C4 names:
  `git status`; `git push`; `git push origin`; `git push origin main`; `git push origin <B> --force`;
  `git push origin +<B>`; `git commit -m "$(cat <<'EOF'` … `EOF` `)"`; a backtick; `git add x\ y`;
  `git add x > out`; `(git add -A)`; `git add -A # note`; `git commit -m "open`; `git commit -m x; rm -rf y`;
  `git commit -m 'say "hi' ; rm x ; echo '"'`; `git add -A` and `rm -rf x` on two lines;
  `git -c core.hooksPath=x commit -m x`; `GIT_DIR=x git push origin <B>`; the expansions
  `git push {--delete,origin} <B>`, `git push {origin,--force} <B>`, `git push {origin,:main} <B>`,
  `git push ${U:--f}${IFS}origin <B>`, `git push origin${IFS}+HEAD:main <B>`,
  `git -C {.,-c,core.hooksPath=x} commit -m x` and `git commit -m "${ rm -rf src; }"`; the globs `git add *.py`,
  `git add x?` and `git add [ab]`; the lone brace `git add x }`; the refspecs `git push origin <B>:main`,
  `git push origin <B> main` and `git push origin HEAD:main`; and `git push origin <B>` for a run whose BRANCH is
  `none`: exit 2 with `park now`.
- `test_the_stop_gate_allows_without_a_stopped_live_leg` (AC-3.4, AC-5.1): no session id; an unresolvable root; no stop
  file; a directory at the stop path; `pathlib.Path.is_file` raising `PermissionError` for the stop path; and the stop
  file present with each of #104's seven causes. Each: exit 0, no stdout or stderr, the decision and the relative paths
  of the files under the project tree (the host root outside it) equal to those of the same call under an empty host
  root, and no `fleet-stop` line in the decision log.
- `test_the_stop_gate_judges_only_tools_the_matcher_routes_today` (UB-6): `gate_fleet_stop.TOOLS` is a subset of the
  union of the `TOOLS` of every other `pre-tool-use` gate `hooks.discover_gates` finds; `test/test_framework_entries.py`
  pins the template to `hooks.registration_block()` unchanged.
- `test_the_stop_gate_through_the_dispatcher` (AC-3.1, AC-3.2, UB-5, UB-7): `hooks.dispatch("pre-tool-use", ...,
  environ={}, cwd=arena, hooks_dir=HOOKS_DIR, host_root=host)`: `ls` exits 2 with `park now`;
  `git add -A && git commit -m "wip"` exits 0; `git commit --no-verify -m "wip"` exits 2 with `spec-tdd-gate`'s refusal
  and no `park now`; a `Write` of the state file exits 0.
- `test_an_api_error_of_a_live_leg_queues_no_resume` (AC-2.1): MODE `SINGLE_ISSUE_FLEET` and `SINGLE_ISSUE`, Phase
  FIX, error `server_error`, through `gate_stop_failure.run`: exit 0, no stdout or stderr; `stop_failure.json` holds the
  failure; `lib.resume_requests_dir(base=ctx.state_base)` holds no file; the decision log holds `RECORDED` with
  `KEEPER_OWNS`.
- `test_an_api_error_without_a_live_leg_queues_today_s_request` (AC-5.1): for each not-owned cause, with
  `lib.utc_stamp` pinned, the request file and `stop_failure.json` equal those written under an empty host root, and
  the `gate_stop_failure.HOOK` decision-log decisions equal that run's.
- `test_stop_failure_through_the_dispatcher` (AC-2.1, UB-8): `hooks.dispatch("stop-failure", ..., host_root=host)`
  for the live leg exits 0 with no stdout or stderr and leaves no request.

`test/test_gate_fleet_stop_properties.py` (new, unshipped: Hypothesis is a dev dependency; it loads
`src/hooks/gate_fleet_stop.py` by path, as `test/test_gate_framework_paths_contract.py` loads its gate):
`test_drain_commands_are_allowed` and `test_one_poison_refuses_a_drain_command` (AC-3.2, AC-3.3), P-AC3 below, on
`gate_fleet_stop.is_drain_command`.

Existing suites, unchanged (AC-5.1, UB-1 to UB-3, UB-7, UB-8): `test_reinject.py`, `test_reinject_resume.py`,
`test_stop_gates.py`, `test_session_verdict.py` (but the restated test), `test_delivery_gates.py` (`gate_claim`, the
watchdog, stop failure), `test_framework_follow.py`, `test_framework_follow_e2e.py`, `test_dispatcher.py`,
`test_no_sleep.py`, `test_gate_framework_paths.py`, and `test/test_framework_entries.py`.

E2E: the real gates through `hooks.dispatch` with an injected host root, one test per event —
`test_reinject.py::test_a_live_leg_is_told_to_park` (SessionStart),
`test_stop_gates.py::test_loop_live_leg_is_told_to_park` (Stop),
`test_fleet_gates.py::test_the_stop_gate_through_the_dispatcher` (PreToolUse) and
`test_fleet_gates.py::test_stop_failure_through_the_dispatcher` (StopFailure) — run by the `tests` leg of the `verify`
job in `.github/workflows/ci.yml` (`python scripts/run_checks.py --group tests`); no step is a person's. K6
#117's stop-park-resume scenario in F6 #103's e2e job, which runs this gate under the fake client, and X3 #119's real
leg parking within the stop bound are those issues' checks; this change ships no file of #103 and depends on none.

## Correctness Properties

| Id | Kind | Oracle |
|---|---|---|
| AC-1.1 | example, product of source × verdict | no desktop instruction in stdout; the record-less control holds them |
| AC-1.2 | example per refusal; exhaustive product over the brake's arguments | no desktop instruction in any stderr |
| AC-1.3 | example, dispatcher | literals `Phase: PARKED`, `PARKED_ON:`, `no run watchdog`; no watchdog prompt |
| AC-1.4 | example, dispatcher | `PARKED_ON: landing #1540`, and `#<PR>` without a PR |
| AC-1.5 | example, dispatcher | literals `'Phase: PARKED'`, `'PARKED_ON:'` after `THE WAYS OUT` |
| AC-2.1 | example, direct and dispatcher | failure recorded, no request file, `KEEPER_OWNS` logged, silent exit 0 |
| AC-3.1 | example | exit 2; `park now`, stop path, `SESSION verdict`; with a state file, its path, `Phase: PARKED`, `PARKED_ON: drain` |
| AC-3.2 | example; property P-AC3 | exit 0 for every state-file write and generated drain command |
| AC-3.3 | example per clause; property P-AC3 | exit 2 for each listed shape and for every drain command with one poison |
| AC-3.4 | example per cause | exit 0, silent, equal to the empty-root decision |
| AC-4.1 | example | lag line and the keeper literal; the follow verdict never called |
| AC-4.2 | example, real git | lag, keeper literal and ack path, no `merge --ff-only`, verdict never called; brake after the ack |
| AC-5.1 | example per cause, each gate; existing suites | exit, output, decision-log decisions and files equal to the empty-root run's |
| AC-5.2 | example with recorder | today's refusal at each text site; no ownership call |
| UB-1 | example; existing suites | desktop texts hold their desktop instructions; fleet contracts share today's head and end |
| UB-2 | example; existing suites | FOLLOW lines for a non-leg session; `framework_follow_lines` untouched |
| UB-3 | existing suite | `test_delivery_gates.py` claim tests pass unchanged |
| UB-4 | example with recorder; restated test | no call outside the fleet mode; no call through `owned_parked_leg` when a field test fails |
| UB-5 | example, dispatcher | the host root holds only the seeded files |
| UB-6 | example; existing test | `TOOLS` ⊆ today's union; the template equals `registration_block()` |
| UB-7 | example, dispatcher | an allowed `--no-verify` commit is refused by `spec-tdd-gate` |
| UB-8 | example; existing suites | silent exit 0; supervisor suites unchanged |

P-AC3 quantifies over shell commands, so it is a Hypothesis property in the unshipped
`test/test_gate_fleet_stop_properties.py`:

```python
WORD = st.text(alphabet=string.ascii_letters + string.digits + "-_./:", min_size=1, max_size=12)
MESSAGE = st.text(alphabet=string.ascii_letters + " ;&|<>()#'", min_size=1, max_size=20)  # quoted: inert; no $
INVOCATION = st.one_of(
    WORD.map(lambda word: f"git add {word}"),
    MESSAGE.map(lambda text: f'git commit -m "{text}"'),
    st.sampled_from([f"git push origin {BRANCH}", f"git push -u origin HEAD:{BRANCH}"]),
    WORD.map(lambda word: f"git -C {word} add -A"),
)
DRAIN = st.tuples(st.lists(INVOCATION, min_size=1, max_size=4), st.sampled_from([" && ", "; ", "\n", " || "])).map(
    lambda parts: parts[1].join(parts[0])
)
POISON = st.sampled_from(["; rm -rf x", " && git status", " $(id)", " `id`", " > out", " < in", " (x)", " # c",
                          ' "open', " \\x", f" && git push origin {OTHER_BRANCH}", " && git push --force origin x",
                          " ${ id; }", " $x", " {-f,x}", " {a,b}", " *"])

@given(command=DRAIN)
def test_drain_commands_are_allowed(command: str) -> None:
    assert gate_fleet_stop.is_drain_command(command=command, branch=BRANCH)

@given(command=DRAIN, poison=POISON)
def test_one_poison_refuses_a_drain_command(command: str, poison: str) -> None:
    assert not gate_fleet_stop.is_drain_command(command=command + poison, branch=BRANCH)
```

The other criteria quantify over closed sets (sources, verdicts, refusal paths, causes, tools), which the tests
enumerate in full, so they carry no property.

## Security Considerations

- Trust boundary. The stop file, like #104's record and heartbeat, belongs to the OS user; any process of that user,
  the leg included, can write or remove it. The stop gate is the cooperative channel of the design report (§3
  "Stopping a leg"), not access control: K6 #117's job kill after the stop bound is the hard stop. Its allow-list is
  sized for a cooperating leg — it lets the leg save and park and refuses every other shell and write call the matcher
  routes to it.
- Input handling. A session id reaches a path only through `fleet_stop_path`, which refuses one `SESSION_ID_RE` does
  not match in full (#104 D1). A write target is resolved and compared, never opened. A command is scanned, never run;
  the scanner refuses the characters that change how quoting reads (backslash) or expand inside quotes (`$`,
  backtick), and the unquoted ones that redirect, open a subshell, start a comment or make new words after the scan
  (`{`, `}`, `*`, `?`, `[`). `BRANCH` is compared whole, so `+<B>`, `<B>:main` and a second refspec are refused.
- Fail direction. Every read before the leg test fails open, so a broken home directory or stop path never refuses a
  desktop session; after it, an unreadable payload is refused, which costs a stopped leg at most one retry.
- No credential, secret, IAM grant or network call is touched; no environment variable is read or set.

## Operability

- Deploy: the change ships in `src/hooks/`, `clients/claude/docs/run-identity.md`, `prompts/setup-claude.txt` and
  `prompts/setup-kiro.txt` and reaches a project through a release and its promotion (`prompts/update.txt`). Until K1
  #107 and K6 #117 write the files, no session is a live fleet leg and every gate decides as today (AC-5.1).
- Logs: `gate_reinject` adds ` fleet=leg` to a leg's line; `gate_issue_loop` logs a leg's freshness refusal as
  `framework=FLEET`; `gate_stop_failure` logs `RECORDED` with `KEEPER_OWNS`; `gate_fleet_stop` logs only for a stopped
  live fleet leg (`BLOCK` and `ALLOW_DRAIN`, each with `run=` and `tool=`; no command text).
- Rollback: revert. Nothing is written or migrated; a rolled-back runtime gives legs the desktop texts again. Until a
  revert is promoted, `{"disabled_gates": ["fleet-stop"]}` in the project's `.claude/hooks/hooks.config.json`
  (`.kiro/hooks-bin/hooks.config.json` under Kiro) switches the stop gate off from the next tool call
  (`hooks.disabled_gates`); while the file names `fleet-stop`, the `hook-suite` check of that tree fails
  `test_fleet_gates.py::test_the_stop_gate_through_the_dispatcher`, as it fails `test_no_sleep.py`'s dispatcher test
  for a disabled `no-foreground-sleep`, so the switch bridges only until the revert is promoted. A stopped keeper,
  whose heartbeat goes stale, returns every gate to today's path (AC-5.1).
- Compatibility (`design-principles.md` §3): each new parameter is a keyword with today's default; no caller changes.
- `CONTRACT_VERSION` is not bumped: `CONTRACT` and `CONTRACT_TEXT` are unchanged, and the fleet texts reach only live
  legs, of which none exists before K1 #107 (`src/hooks/MIGRATION.md` §3, as #104's Operability reasons).

## Acceptance Criteria Mapping

| Criterion | Design | Tests |
|---|---|---|
| AC-1.1, AC-1.3 (session start) | D1, D2, D6 | `test_reinject.py` |
| AC-1.2 to AC-1.5 (issue loop) | D1, D3, D6 | `test_stop_gates.py` |
| AC-2.1 | D1, D4 | `test_fleet_gates.py` |
| AC-3.1 to AC-3.4 | D5, D6 | `test_fleet_gates.py`; `test/test_gate_fleet_stop_properties.py` (P-AC3) |
| AC-4.1 | D1, D2 | `test_reinject.py` |
| AC-4.2 | D1, D3 | `test_stop_gates.py` (Freshness) |
| AC-5.1 | D1 to D5 | all three suites; existing suites |
| AC-5.2, UB-4 | D3 | `test_stop_gates.py`, `test_session_verdict.py` (restated) |
| UB-1, UB-2 | D2, D3, D6 | `test_stop_gates.py`, `test_reinject.py`; existing suites |
| UB-3 | out of the change | `test_delivery_gates.py` |
| UB-5, UB-6, UB-7 | D5 | `test_fleet_gates.py`; `test/test_framework_entries.py` |
| UB-8 | D4 | `test_fleet_gates.py`; existing supervisor suites |

## Files

- Changed: `src/hooks/hooklib.py` (`Context.live_fleet_leg`, `FLEET_FOLLOW_LINES`), `src/hooks/gate_reinject.py`,
  `src/hooks/gate_issue_loop.py`, `src/hooks/gate_stop_failure.py`, `src/hooks/hooks.py` (its docstring's PreToolUse
  list names the fleet stop gate), `clients/claude/docs/run-identity.md` (the stop-failure paragraph: no resume request
  while the fleet keeper owns the session), `prompts/setup-claude.txt` (the hook inventory: an entry for
  `gate_fleet_stop.py`, and the same clause in the `gate_stop_failure.py` entry; the PreToolUse gate list; Part 6's
  StopFailure paragraph), `prompts/setup-kiro.txt` (the `preToolUse` bullet names the fleet stop gate),
  `src/hooks/tests/test_reinject.py`, `src/hooks/tests/test_stop_gates.py`, `src/hooks/tests/test_session_verdict.py`,
  `docs/findings-ledger.md` (the rows the Residuals route there, written with `python scripts/memory_compile.py ledger
  add`).
- New: `src/hooks/gate_fleet_stop.py`, `src/hooks/tests/test_fleet_gates.py`, `test/test_gate_fleet_stop_properties.py`.

## Residuals

- `requirements.md` § Residuals: K6 #117's and X3 #119's checks (E2E), the unrouted tools (C3), G2 #108's waits, and
  the release channel for live legs (C7).
- A stopped leg may write the `BRANCH` the push is bound to, so a recorded `+main` or `x:main` makes `git push origin
  <B>` a force or trunk push; a `BRANCH` shape check is a guard no criterion holds: a findings-ledger row.
- The `<remote>` word is unconstrained, so a stopped leg may push `<B>` to any URL or path: a findings-ledger row.
- A stopped live leg outside the fleet mode is held by the brake until its cap or K6 #117's kill (Error handling).
- The scanner reads bash quoting; under Kiro on Windows the shell may be cmd.exe or PowerShell, which quote otherwise,
  and no Kiro leg exists before KR3 #133: a comment on KR3 #133.
- `gate_tdd.classify` misses brace expansion (`git commit {-m,x,-n}` skips the hooks), today's behaviour and independent
  of this change: a findings-ledger row.
