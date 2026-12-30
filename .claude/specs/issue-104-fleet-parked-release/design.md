# Design — issue #104: release a parked fleet leg only while a live keeper owns it; define the fleet's host paths in hooklib

Tier: M. Requirements: `requirements.md`. Decisions: `decisions/decision-log.md` (DL-002 onward).

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## 2026-12-30 — the filing prompt (operator, verbatim from issue #104)
>
> File ALL issues using the issue intake agent. They will be picked up separately by a worker.
>
> ## 2026-12-30 — the session prompt
>
> The operator invoked `/auto-work` to work the open-issue backlog autonomously. The issue-work orchestrator picked
> #104 and derived `prompt.md` from the issue body. No interview took place (`qa_log.md`).

## Overview

hooklib gains a host root (`<home>/.sff`, injectable), three fleet paths under it, the formats of the keeper heartbeat
and of a session's ownership record, and one ownership check. The release predicate becomes `release_kind`, which names
the release that applies — today's four in `gate_issue_loop`'s order, then PARKED — and `run_is_released` stays its
boolean with keyword-only fleet arguments. PARKED applies only to a run in the fleet mode, with a valid `PARKED_ON`,
whose session the live keeper's record names for this project. `gate_issue_loop` dispatches on the kind instead of its
own sequence; the other Stop gates and the two other callers consult the same functions. One run-id function,
`session_run_id`, carries every run-id derivation. §6.1 (a blocking Stop hook keeps a `-p` turn going) is proven
(`.claude/specs/issue-99-client-contract-suite/evidence/ci-verdict.txt`, DL-002), so a refused PARKED keeps the leg
working rather than losing it. Nothing this change ships writes under the host root: the keeper (K1 #107, K2 #110)
writes the heartbeat and the records.

## Design

### D1 — The host root and the fleet paths

New section of `src/hooks/hooklib.py`, after "Registry and run resolution". Constants: `HOST_ROOT_DIRNAME = ".sff"`,
`FLEET_DIRNAME = "fleet"`, `FLEET_HOST_DIRNAME = "host"`, `FLEET_LEGS_DIRNAME = "legs"`, `FLEET_STOP_DIRNAME = "stop"`,
`FLEET_HEARTBEAT_FILENAME = "heartbeat.json"`, `FLEET_RECORD_SUFFIX = ".json"`. The layout:

```
<host root>/fleet/host/heartbeat.json    the keeper heartbeat
<host root>/fleet/legs/<session>.json    the ownership record of a session
<host root>/fleet/stop/<session>         the stop file of a session (read by G1 #106; this change only names it)
```

Functions, all pure (they build a path; none creates or reads one):

- `default_host_root() -> Path` — `Path.home() / HOST_ROOT_DIRNAME`. `Path.home()` raises `RuntimeError` on Windows
  and `RuntimeError` or `KeyError` on POSIX when the home cannot be resolved (docs.python.org/3.9/library/pathlib.html,
  `Path.home`); both become `HostRootUnavailableError`.
- `host_root_or_none() -> Optional[Path]` — `default_host_root()`, or `None` when it raises `HostRootUnavailableError`.
- `fleet_heartbeat_path(*, host_root: Path) -> Path`.
- `fleet_record_path(*, host_root: Path, session: str) -> Path` and `fleet_stop_path(*, host_root: Path, session: str)
  -> Path`, keyed on the whole session id; an empty id, or one `SESSION_ID_RE.fullmatch` refuses, raises
  `FleetSessionIdError`.

Exceptions, grouped (`coding-standards.md` §5, §6): `FleetError(Exception)` taking `details=None`, with
`HostRootUnavailableError(FleetError)` and `FleetSessionIdError(FleetError)`.

Injection. `Context.__init__` gains `host_root: Optional[Path] = None`; the property `Context.host_root ->
Optional[Path]` is that value, else `host_root_or_none()` computed once. `hooks.dispatch` gains `host_root:
Optional[Path] = None` and passes it to `Context`; `kiro_hooks.main` and the command line pass nothing. No code reads
an environment variable for the root; `Path.home()` is the OS home-directory lookup (`no-environment-vars.md`). Every
test passes its own root (`tmp_path`), so no test reads or writes the real home.

### D2 — The keeper heartbeat and the ownership record

Both are JSON objects, read with `read_text` and `json.loads`; a `ValueError` (its `JSONDecodeError`,
docs.python.org/3.9/library/json.html) or `RecursionError` fails check 5 for the record and check 8 for the heartbeat,
caught as `_registry_entries` catches it. Keys other than these are ignored, so a field K1 adds changes no decision.
Field names are constants (`coding-standards.md` §1).

| File | Field | Constant | Value |
|---|---|---|---|
| heartbeat | `keeper_id` | `FLEET_FIELD_KEEPER_ID` | the token the keeper draws once at each start |
| heartbeat | `beat_at` | `FLEET_FIELD_BEAT_AT` | the beat's UTC time in `HEARTBEAT_FORMAT` (`utc_stamp`) |
| record | `session_id` | `FLEET_FIELD_SESSION_ID` | the leg's session id, whole |
| record | `project` | `FLEET_FIELD_PROJECT` | the absolute path of the directory the leg was started in |
| record | `keeper_id` | `FLEET_FIELD_KEEPER_ID` | the id of the keeper that wrote it |

The project is the directory the keeper starts the leg in, the main checkout (design report §2, Leg). Claude Code gives
hooks that directory as `CLAUDE_PROJECT_DIR`, "the directory the session started in", while the payload's `cwd`
follows the session into a worktree (code.claude.com/docs/en/hooks); `Context.project_dir` reads the variable first,
so the gates compare against the directory the keeper recorded.

The staleness bound. `FLEET_TICK_DEADLINE_SECONDS` is the tick deadline of the design report (§2, Tick), defined in
hooklib for the keeper to import (K1); `FLEET_HEARTBEAT_STALE_SECONDS = 2 * FLEET_TICK_DEADLINE_SECONDS`. A heartbeat
is live when `_heartbeat_time(value=beat_at)` parses and `abs(now - beat) <= FLEET_HEARTBEAT_STALE_SECONDS`, the
two-sided test `_newest_within_window` applies, so a beat stamped in the future is no beat either.

`fleet_ownership(*, host_root: Optional[Path], session: str, project_dir: Optional[Path], now: Optional[float] =
None) -> FleetOwnership`, a `NamedTuple` of `owned: bool` and `reason: str`. The checks run in order and the first that
fails is the reason; `now` defaults to `time.time()`:

| # | Check | Reason constant (value) |
|---|---|---|
| 1 | `host_root` is given | `OWNERSHIP_NO_HOST_ROOT` (`no host root`) |
| 2 | `project_dir` is given | `OWNERSHIP_NO_PROJECT` (`no project`) |
| 3 | `session` matches `SESSION_ID_RE` in full (`fullmatch`) | `OWNERSHIP_NO_SESSION` (`no session`) |
| 4 | the session's record is a file | `OWNERSHIP_NO_RECORD` (`no record`) |
| 5 | it parses as an object whose three fields are non-empty strings | `OWNERSHIP_MALFORMED` (`malformed record`) |
| 6 | its `session_id` equals `session` exactly | `OWNERSHIP_OTHER_SESSION` (`other session`) |
| 7 | its `project` is absolute and `Path(project).resolve() == project_dir.resolve()` | `OWNERSHIP_OTHER_PROJECT` (`other project`) |
| 8 | the heartbeat parses as an object with a non-empty `keeper_id` and a parseable `beat_at` | `OWNERSHIP_NO_HEARTBEAT` (`no heartbeat`) |
| 9 | the beat lies within the staleness bound | `OWNERSHIP_STALE` (`stale heartbeat`) |
| 10 | the heartbeat's `keeper_id` equals the record's | `OWNERSHIP_OTHER_KEEPER` (`other keeper`) |
| — | every check holds | `OWNERSHIP_OWNED` (`owned`) |

`fleet_ownership` never raises: an `OSError`, `ValueError` or `RuntimeError` in any check fails that check with its
reason. `Path.is_file` propagates permission errors (docs.python.org/3.9/library/pathlib.html, `Path.is_file`), so a
`PermissionError` under the host root answers `no record` at check 4 and `no heartbeat` at check 8, caught as `_mtime`
catches `OSError`. Check 7 resolves non-strictly ("resolved as far as possible", same page, `Path.resolve`), and a
`ValueError` there (a NUL character in `project`, on an interpreter whose `resolve` refuses one) answers `other
project`. `Path` equality is case-insensitive on Windows (same page: `PureWindowsPath('foo') ==
PureWindowsPath('FOO')`). In the requirements' words: checks 5 to 7 make a record forged, checks 8 to 10 stale, and a
foreign session is check 4 for this session while another session's record exists.

### D3 — The PARKED rule

- `FLEET_MODE = "SINGLE_ISSUE_FLEET"`; `mode_is_fleet(mode: Optional[str]) -> bool` is `(mode or "").strip()
  .replace("-", "_").upper() == FLEET_MODE` — an exact value, so `SINGLE_ISSUE_574` and `SINGLE_ISSUE_FLEET_2` are not
  the fleet mode (AC-2.2), while `mode_is_single_issue` keeps its prefix (UB-7).
- `STATE_PARKED_ON = "PARKED_ON"`; `PARKED_ON_RE = re.compile(r"^(?:(?:ci|trunk)\s+[0-9]+|(?:landing|approval)\s+#[0-9]+
  |answer|drain)$", re.IGNORECASE)` (written without the line break); `parked_on_is_valid(value: Optional[str]) -> bool`
  matches the stripped value. Every `PLACEHOLDERS` word, a `<…>` template and `ci <run>` fail it by construction.
- `phase_is_parked(value: Optional[str]) -> bool` — `(value or "").strip().upper() in PARKED_PHASES`, the form of
  `phase_is_terminal`. `_phase_is_parked(fields)` returns `phase_is_parked(value=fields.get(STATE_PHASE, ""))`, the
  same answer for every input, so `live_unparked_runs` is unchanged (UB-6); the `PARKED_PHASES` comment is restated
  to name this rule.
- `owned_parked_leg(*, phase: str, mode: str, parked_on: str, session: str, project_dir: Optional[Path], host_root:
  Optional[Path], now: Optional[float] = None) -> bool` — `phase_is_parked(value=phase) and mode_is_fleet(mode=mode)
  and parked_on_is_valid(value=parked_on) and fleet_ownership(...).owned`. The ownership check, the only step that
  reads under the host root, runs only when the three field tests hold (UB-9).

The fields come from `parse_state` through `StateCache`, so a bold `**MODE:**`, `**Phase:**` or `**PARKED_ON:**` and
any line inside a fence are no field (UB-8, AC-5.5, AC-5.6).

### D4 — `release_kind` and `run_is_released`

Constants `RELEASE_IDLE = "IDLE"`, `RELEASE_ESCALATION = "ESCALATION"`, `RELEASE_TERMINAL = "TERMINAL"`,
`RELEASE_HANDOFF = "HANDOFF"`, `RELEASE_PARKED = "PARKED"`.

```python
def release_kind(*, status: str, phase: str, awaiting: str, mode: str, parked_on: str = "", session: str = "",
                 project_dir: Optional[Path] = None, host_root: Optional[Path] = None,
                 now: Optional[float] = None) -> Optional[str]
```

The first that holds is the answer; `None` when none does:

1. `RELEASE_IDLE` — `status_is_idle(status=status)`;
2. `RELEASE_ESCALATION` — `is_substantive_escalation(value=awaiting)`;
3. `RELEASE_TERMINAL` — `phase_is_terminal(value=phase) or phase_is_terminal(value=status)`;
4. `RELEASE_HANDOFF` — `phase_is_handoff(value=phase) and mode_is_single_issue(mode=mode)`;
5. `RELEASE_PARKED` — `owned_parked_leg(...)`.

Rungs 1 to 4 are today's predicates in `gate_issue_loop.run`'s order. `run_is_released` is their disjunction today, so
the order changes no boolean:

```python
def run_is_released(status: str, phase: str, awaiting: str, mode: str, *, parked_on: str = "", session: str = "",
                    project_dir: Optional[Path] = None, host_root: Optional[Path] = None,
                    now: Optional[float] = None) -> bool:
    return release_kind(...) is not None   # every argument passed on by name
```

Called without the fleet arguments, rung 5 never holds (`fleet_ownership` fails its first check), so the answer is
today's (UB-2).
`_fields_released` passes none of them and is unchanged (UB-6).

Two `Context` methods read a state file once and pass the session's identity, so no gate repeats the field list:

- `Context.release_of(state: Path) -> Optional[str]` — `release_kind` with `Status`, `Phase`, `AWAITING_USER`, `MODE`
  and `PARKED_ON` of `state`, `session=self.session_id`, `project_dir=self.project_dir`,
  `host_root=self.host_root`.
- `Context.owned_parked_leg(state: Path) -> bool` — `owned_parked_leg` with `Phase`, `MODE` and `PARKED_ON` of `state`
  and the same identity.

### D5 — The Stop gates

`gate_issue_loop.run`. The four releases between `checked_landing` and the claim test become one call,
`kind = ctx.release_of(state=state)`, and a dispatch on it:

| Kind | Branch |
|---|---|
| `RELEASE_IDLE` | today's idle branch: counter reset, `ALLOW` logged with the Status, allow |
| `RELEASE_ESCALATION` | today's escalation branch |
| `RELEASE_TERMINAL` | today's terminal branch: the recorded value, `checked_release` for a single-issue completion delivered by queue, `checked_landing` for a loop's completion with `QUEUED_PRS`, else allow |
| `RELEASE_HANDOFF` | `checked_release(phase.strip().upper())`, as today |
| `RELEASE_PARKED` | counter reset, `ALLOW` logged as `run=<run id> Phase='PARKED' PARKED_ON='<value>': its live keeper owns it`, allow with no stderr |
| `None` | falls through to the claim test, as today |

The first four branches move unchanged, messages and log details included (UB-3). The PARKED branch sits where every
release sits: after the progress reset, before the claim test, the contract handshake and the freshness block. It
calls no wrapper verb (AC-1.1). `_brake_message` is unchanged.

`gate_session_verdict.run`. `if not lib.run_is_released(status, phase, awaiting, mode)` becomes `if
ctx.release_of(state=state) is None`. The fleet mode is a work run by prefix (`mode_is_work_run`, UB-7), so an owned
parked leg's last text must be a valid SESSION verdict (AC-1.2); everything after the release test is unchanged.

`gate_spec_stop.run`. Inside `if sid:`, right after the BROKEN check: when `verdict == lib.OWNED`, `run_dir` is not
`None` and `ctx.owned_parked_leg(state=run_dir / lib.RESUME_FILENAME)` holds, it returns `allow(...)` (counter reset,
`ALLOW` logged as a parked fleet leg its live keeper owns). It reads the run's own `resume_state.md`: the gate's other
rules read `workflow_state.md` (`ctx.owned_state_file()`), where the leg does not record PARKED. Placed before
`owned_workflow_missing` and every evidence rule, it releases the leg whatever the workflow state records (AC-1.3). It
consults the PARKED rule only, so today's releases keep the gate's own rules (UB-1).

`gate_no_idle_wait.run`. On the path that would block — `WAIT_RE` matched and `VERDICT_RE` did not — and before the
counter is read: `verdict, run_dir = ctx.resolve()`; when the verdict is OWNED and `ctx.owned_parked_leg(state=run_dir
/ lib.RESUME_FILENAME)` holds, it resets its counter, logs `ALLOW` naming the parked fleet leg and allows (AC-1.4).
No other path resolves the run, so every other decision is unchanged (UB-1). A parked leg's waiting text without a
SESSION verdict is then refused by the session-verdict gate, whose message is the one the leg needs.

### D6 — `gate_stop_failure` and `supervisor.judge`

- `gate_stop_failure.run`: `released = lib.run_is_released(status, phase, awaiting, mode)` becomes `released =
  ctx.release_of(state=state) is not None`, so an owned parked leg queues no resume request (AC-1.6); `requests`
  becomes `lib.resume_requests_dir(base=ctx.state_base)` (D7). The request's session key is written as
  `lib.RESUME_REQUEST_SESSION_ID`; every other line is unchanged.
- `supervisor.judge(request, now, *, project_dir: Optional[Path] = None, host_root: Optional[Path] = None)` passes
  `parked_on=states.field(path=state, name=lib.STATE_PARKED_ON)`,
  `session=str(request.get(lib.RESUME_REQUEST_SESSION_ID) or "")`, `project_dir` and `host_root` to `run_is_released`
  by name. These are the arguments K4 (#113) calls it with. Its returned row reads
  `request.get(lib.RESUME_REQUEST_SESSION_ID)` too. `scan` passes its `project` and `lib.host_root_or_none()`.
  Without the new arguments `judge` answers as today (AC-2.3, UB-1).
- `supervisor.requests_dir(project)` returns `lib.resume_requests_dir(base=lib.agent_state_dir(directory=project))`,
  the path it builds by hand today (UB-11).

### D7 — One run-id function and the agent-state derivations

- `session_run_id(session: str) -> str` returns `session[:8]`, today's run id (AC-3.3, UB-5). It is the one place a
  session id is sliced for the sites of AC-3.4; N1 (#138) changes its body only.
- `agent_state_dir(directory: Path, host: Host = CLAUDE) -> Path` returns `directory / host.config_dir /
  AGENT_STATE_DIRNAME`; `Context.state_base` builds its answer through it, the same path as today.
- `resume_requests_dir(base: Path) -> Path` returns `base / ORCHESTRATOR_DIRNAME / RESUME_REQUESTS_DIRNAME`.
- `RESUME_REQUEST_SESSION_ID = "session_id"`, beside `RESUME_REQUESTS_DIRNAME`: the resume request's session key, the
  one `gate_stop_failure.run` writes.

| Site | Today | After |
|---|---|---|
| `hooklib.resolve_run_dir` | `session[:8]` in the `runs/` rung (twice) and the BROKEN fallback | `session_run_id(session=session)`; `"runs"` read as `RUNS_DIRNAME` |
| `hooklib.counter_path` | `session[:8]` | `session_run_id(session=session)` |
| `hooklib._registered_runs_holding` | `key[:8]` for the fallback directory and the reported run id | `session_run_id(session=key)` |
| `gate_session_register.run` | `run_id = sid[:8]`; `state_dir = f"runs/{run_id}"` | `lib.session_run_id(session=sid)`; `f"{lib.RUNS_DIRNAME}/{run_id}"` |
| `gate_issue_loop._broken_message` | `RUN_ID: {sid[:8]}` | `RUN_ID: {lib.session_run_id(session=sid)}` |
| `hooks._selftest_checks` | a hand-built `.claude/agent-state/…/runs/{sid[:8]}`, `.resume-requests/{sid[:8]}.json` and `.hook-decisions` directory | `lib.agent_state_dir(directory=project)`, `lib.RUNS_DIRNAME`, `lib.session_run_id(session=sid)`, `lib.resume_requests_dir(...)`, and the `.hook-decisions` directory under `lib.agent_state_dir(directory=project)` |
| `hooks._selftest_session_verdict` | a hand-built run directory with `sid[:8]` | as `_selftest_checks` |
| `supervisor.requests_dir` | a hand-built `.claude/agent-state/…/.resume-requests` | D6 |
| `gate_stop_failure.run` | `ctx.state_base / ORCHESTRATOR_DIRNAME / RESUME_REQUESTS_DIRNAME` | `lib.resume_requests_dir(base=ctx.state_base)` |

Out, as the ask says: `hooks._degraded_stop`, library-free by design, the `run={sid[:8]}` and `session={sid[:8]}`
log details, and the run named in `_brake_message` and `allow_at_cap`, none of which derives a path (UB-10). The
docstrings that say `runs/<sid8>` name `session_run_id` instead.

### D8 — `run-identity.md` §5

`clients/claude/docs/run-identity.md` (no Kiro copy exists) §5 gains, after the HANDED_OFF row of the table:

- a `Phase` row: `PARKED` (whole value, any case) releases ONLY when `MODE` is exactly `SINGLE_ISSUE_FLEET` (any case,
  hyphens normalised), `PARKED_ON` is one of the values of the next row, and the keeper's ownership record
  `~/.sff/fleet/legs/<SESSION_ID>.json` names this session and this project under a live keeper heartbeat
  (`~/.sff/fleet/host/heartbeat.json`); else not finished;
- a `PARKED_ON` row: `ci <run>`, `landing #<PR>`, `trunk <run>`, `approval #<PR>`, `answer`, `drain` (whole value,
  `<run>` and `<PR>` numbers), read only with `Phase: PARKED`; any other value releases nothing.

"Six consequences" becomes "Seven", and the new consequence says: a leg the keeper started parks at a wait with
`Phase: PARKED` and `PARKED_ON:` and ends with its SESSION verdict; every Stop gate releases it only while the keeper's
ownership record names the session and the project and the keeper's heartbeat is younger than twice its tick
deadline; any other run that records PARKED keeps its brake; and `QUEUED` stays a non-release in the fleet mode too.
The HANDED_OFF row keeps its `QUEUED` clause (AC-4.3).

### Data flow

```
keeper (K1, K2)  writes  <host root>/fleet/host/heartbeat.json   keeper_id, beat_at       every tick
                 writes  <host root>/fleet/legs/<S>.json         session_id, project, keeper_id   before the leg's turn
leg S            appends runs/<session_run_id(S)>/resume_state.md   MODE: SINGLE_ISSUE_FLEET, Phase: PARKED, PARKED_ON: ci 123
Stop dispatch -> each Stop gate -> Context.release_of / Context.owned_parked_leg
              -> field tests (no host-root read unless all three hold) -> fleet_ownership -> RELEASE_PARKED or not
```

### Design choices (each reversible)

- C1 Host root `Path.home() / ".sff"`, injectable through `Context` and `hooks.dispatch`. Alternatives: `~/.claude/fleet`
  (client-bound, which §8 need 1 rejects); an environment variable (`no-environment-vars.md`); a host settings file
  (none exists for the host).
- C2 Layout `fleet/host/heartbeat.json`, `fleet/legs/<S>.json`, `fleet/stop/<S>`, keyed on the whole session id.
  Alternatives: one file listing every leg (a locked read-modify-write, and one bad write disowns every leg); keyed on
  the run id (N1 would move the files).
- C3 JSON objects, heartbeat `keeper_id` and `beat_at`, record `session_id`, `project` and `keeper_id`. Alternatives:
  `Name: value` lines (the grammar agents write, for a file a program writes); the file's mtime as the beat (any touch
  beats, while the stamp is what the keeper writes).
- C4 A record is valid when its session is exact, its project is this one and its keeper id is the live heartbeat's.
  Alternatives: the record's presence alone (a dead or replaced keeper's leftover record releases); a keyed digest (the
  key sits in a file the same user reads, so it adds no boundary).
- C5 Live when `beat_at` lies within twice the tick deadline of now, either way. Alternatives: the logon task's check
  period (binds the gates to one OS adapter); the keeper's process id alive (a reused id reads alive); the registry's
  live window (far longer than a dead keeper's last beat).
- C6 The run-id function `session_run_id(session: str) -> str`. Alternatives: `run_id(...)` (the name of the locals and
  the registry key it would be read beside); a run-directory function only (the counter and the texts need the id).
- C7 `release_kind(...) -> Optional[str]` with IDLE, ESCALATION, TERMINAL, HANDOFF, PARKED in `gate_issue_loop`'s order,
  and `run_is_released` its boolean with keyword-only fleet arguments. Alternatives: a boolean only (the issue-loop
  gate could not keep its tracker checks); the PARKED test copied into each gate (four copies of one rule).
- C8 The issue-loop gate dispatches on the kind; session-verdict and stop-failure use `release_of`; spec-stop and
  no-idle-wait consult only the PARKED rule on the run's own `resume_state.md`, no-idle-wait only on its blocking path.
  Alternatives: spec-stop reading PARKED from `workflow_state.md` (the leg does not record it there); no-idle-wait
  unchanged (it would tell a parked leg to wait in the foreground, the wrong instruction for a leg the keeper resumes).
- C9 The fleet mode is one exact value. Alternative: a prefix (`SINGLE_ISSUE_FLEET_2` would release).
- C10 PARKED_ON is a closed grammar. Alternative: any non-placeholder value (prose such as `waiting for CI` would
  release).

## Testing Strategy

Every fleet test passes its own host root under `tmp_path`, sets no environment variable and touches no real home. A
fleet arena records `Status: IN_PROGRESS`, `AWAITING_USER: none`, `CURRENT_ISSUE: 104`, `MODE: SINGLE_ISSUE_FLEET`,
`Phase: PARKED` and `PARKED_ON: ci 123` in its run's `resume_state.md` and its contract acknowledgement in the run
directory, with a live heartbeat and a valid record under its host root. Each positive case is asserted beside the same
arena without its record; each negative case differs from the arena only in what it names.

- **hooklib units** (`src/hooks/tests/test_hook_state_lib.py`):
  - `session_run_id` returns the first eight characters, a shorter id whole (AC-3.3).
  - The three paths under an injected root equal the D1 layout written as literals; the session-keyed functions raise
    `FleetSessionIdError` for `""`, `../x`, `a/b` and an id ending in a newline; `default_host_root()` equals
    `Path.home() / ".sff"`; with `Path.home` replaced by a function raising `RuntimeError`, and again by one raising
    `KeyError`, it raises `HostRootUnavailableError`, and `host_root_or_none()` and `Context.host_root` are `None`;
    `Context(host_root=X).host_root` is `X` (AC-3.1, AC-3.2).
  - `mode_is_fleet`, an exhaustive product as P-UB2: `SINGLE_ISSUE_FLEET` in lower, upper and alternating case × `_`
    or `-` at each separator × unpadded or padded with whitespace on either or both sides is true; `SINGLE_ISSUE`
    followed by each of `""`, `_574`, `_FLEET_2`, `FLEET` and `_FLEE` is false (AC-2.2). A `parked_on_is_valid`
    table: the six forms, word case and inner spacing varied; `""`, `none`, `<run>`, `ci <run>`, `ci`, `landing #`,
    `landing 12`, `waiting for CI` refused (AC-5.4).
  - `fleet_ownership`: one seeded host root per row of the D2 table, asserting its reason (AC-5.1 to AC-5.3); the
    `no session` row includes an id ending in a newline; the `other project` row includes an absolute `project`
    holding a NUL character and, with `pathlib.Path.resolve` replaced by a function raising `ValueError`, the reason
    is `other project`; with `Path.is_file` raising `PermissionError` under the host root the reason is `no record`,
    and with it raising only for the heartbeat's path, `no heartbeat`; check 9 runs with `now` at the beat minus and
    plus `FLEET_HEARTBEAT_STALE_SECONDS + 1`, both `stale heartbeat`, and at the bound exactly, both `owned` (AC-5.2).
  - `release_kind` precedence: each pair of kinds that can hold together answers the earlier (UB-3).
  - P-UB2 parity (UB-2, AC-2.3): exhaustive over the product of pools that hold every vocabulary class — Status
    `NOT_STARTED`, `IN_PROGRESS`, `COMPLETED`, empty; Phase `DONE`, `HANDED_OFF`, `QUEUED`, `PARKED`, `FIX`, empty;
    AWAITING_USER `none`, `waiting`, a substantive reason; MODE `SINGLE_ISSUE`, `SINGLE_ISSUE_FLEET`,
    `SINGLE_ISSUE_574`, `ISSUE_LOOP`, `unset`; PARKED_ON `ci 1`, `none`. The oracle is the pre-change formula written
    out in the test. It runs without the fleet arguments, and again with them and a valid record for every input, the
    oracle then being the pre-change formula, or true for Phase `PARKED`, MODE `SINGLE_ISSUE_FLEET` and PARKED_ON
    `ci 1`.
  - Routing (AC-3.4): with `hooklib.session_run_id` replaced by a function returning a marker, the `runs/` rung and
    the BROKEN fallback of `resolve_run_dir`, `counter_path`, the fallback directory and reported run id of
    `live_unparked_runs`, `gate_session_register.run` (the run directory, the seeded `RUN_ID` and `STATE_DIR`, the
    registry's `run_id` and `state_dir`), `gate_issue_loop._broken_message`, and `hooks._selftest_session_verdict`
    driven with a recording `spawn` all carry the marker. The `runs/` rung's state has no `SESSION_ID:` line and no
    registry entry; each assertion compares whole values (`RUN_ID: <marker>`, `state_dir` `runs/<marker>`).
  - Source pin (AC-3.4, AC-3.5): an `ast` walk finds no slice with upper bound 8 in `hooklib.py` outside
    `session_run_id`, in `gate_session_register.run`, `gate_issue_loop._broken_message`, `hooks._selftest_checks`,
    `hooks._selftest_session_verdict` or `supervisor.py`, and no `"agent-state"` or `".resume-requests"` string
    constant in the two self-tests or `supervisor.py`.
  - Environment pin (AC-3.1): an `ast` walk finds each of `default_host_root`, `host_root_or_none` and
    `Context.host_root`, and no `environ`, `getenv` or `putenv` name or attribute in any of them.
- **Gates, called directly** with `Context(host_root=...)`, which the helpers `Arena.ctx` (`test_stop_gates.py`),
  `context` (`test_session_verdict.py`), `decide` (`test_no_idle_wait.py`), `fail` and `stop`
  (`test_delivery_gates.py`) pass on:
  - `test_stop_gates.py` — issue loop: an owned parked leg exits 0 with empty stderr and no `NO_VERDICT` line in its
    decision log (the arena has no wrapper, so any `check-handoff` or `check-landed` attempt would show there)
    (AC-1.1); each not-owned cause exits 2 with the brake's `UNFINISHED` refusal (AC-2.1). Spec stop: an owned parked
    leg at `Phase: IMPLEMENT` with no `tasks.md`, and one with no `workflow_state.md`, exit 0 where the same runs
    without their record exit 2 (AC-1.3); each not-owned cause exits 2 (AC-2.1).
  - `test_session_verdict.py` — an owned parked leg ending in prose exits 2 and with `SESSION_TEMPLATE` exits 0
    (AC-1.2); each not-owned cause exits 0 with `not released` in the log (AC-2.1).
  - `test_no_idle_wait.py` — a waiting text of an owned parked leg exits 0 (AC-1.4); each not-owned cause exits 2
    (AC-2.1).
  - In each of the four gate suites, the unresolvable-root cause passes no host root, replaces `pathlib.Path.home`
    with a function raising `RuntimeError`, and asserts `ctx.host_root is None` beside the unreleased decision
    (AC-2.1).
  - `test_delivery_gates.py` — stop failure: no resume request for an owned parked leg, one for a not-owned one;
    `judge` answers `finished` with the new arguments and its pre-change verdict without them (AC-1.6, AC-2.3);
    `supervisor.requests_dir` equals today's literal path (UB-11); with `hooklib.resume_requests_dir` replaced by a
    function returning a marker directory, `gate_stop_failure.run` on an unreleased claimed run writes its request
    under it and `supervisor.requests_dir(project)` returns it (AC-3.5).
- **Dispatcher level, the end-to-end check** (`test_session_verdict.py`): `hooks.dispatch("stop", payload, environ={},
  cwd=arena, hooks_dir=HOOKS_DIR, host_root=host)` runs the real Stop gates in their real order. AC-1.5: exit 0 for an
  owned parked leg whose last text is a SESSION verdict, preceded by a waiting sentence in a second case. AC-5.1 to
  AC-5.6: one parametrised case per listed defect, each exits 2, and each is paired with its control — the same arena
  with the defect removed exits 0 — so the refusal is the defect's; AC-5.1 includes an absolute `project` holding a
  NUL character. For AC-2.1, the arena with `Path.is_file` raising `PermissionError` under the host root exits 2;
  neither it nor the NUL case leaves an `ABORTED` line in the decision log. UB-9: with `hooklib.fleet_ownership`
  replaced by a recorder, the fleet arena leaves a call recorded, while runs failing one field test each
  (`SINGLE_ISSUE`, `PARKED`, `ci 1`; the fleet mode, `FIX`, `ci 1`; the fleet mode, `PARKED`, `none`) leave it empty,
  and after every dispatcher case the host root holds only the files the test seeded. CI's `verify (tests)` job
  (`.github/workflows/ci.yml` job `verify`, `python scripts/run_checks.py --group tests`) runs it; no step is a
  person's. K4's harness scenario is a residual.
- **Contract text** (`test/test_run_identity_parked.py`, new): §5 of `clients/claude/docs/run-identity.md` names
  `PARKED` with `SINGLE_ISSUE_FLEET`, the six PARKED_ON forms and that any other value releases nothing, and `QUEUED` as
  a non-release; `FLEET_MODE`, `PARKED_PHASES` and `PARKED_ON_RE` of hooklib, loaded by path as
  `test/test_framework_root_agreement.py` `load_hooklib` does, agree with them, `PARKED_ON_RE` matching each §5 form
  with `<run>` and `<PR>` written as `12` and none of the four numbered forms as written (AC-4.1 to AC-4.3).
- **Existing suites unchanged** (UB-1, UB-3 to UB-8, UB-10): `test_stop_gates.py`, `test_session_verdict.py`,
  `test_no_idle_wait.py`, `test_delivery_gates.py`, `test_hook_state_lib.py`, `test_framework_follow.py`,
  `test_framework_follow_e2e.py` (a PARKED run holds no HOLD), `test_dispatcher.py`, `test_framework_root.py`.

## Correctness Properties

| Id | Kind | Oracle |
|---|---|---|
| AC-1.1 | example | issue-loop exit 0, empty stderr, no `NO_VERDICT` log line; the record-less twin exits 2 |
| AC-1.2 | example | session-verdict: prose exit 2, `SESSION_TEMPLATE` exit 0; the record-less twin's prose exits 0 |
| AC-1.3 | example | spec-stop exit 0 at IMPLEMENT without `tasks.md`, and without `workflow_state.md`; each unowned twin exits 2 |
| AC-1.4 | example | no-idle-wait exit 0 for a waiting text |
| AC-1.5 | example, dispatcher | `hooks.dispatch` exit 0 |
| AC-1.6 | example | no request file; `judge` verdict `finished` |
| AC-2.1 | example per cause | each gate's unreleased decision: exit 2, or the session-verdict gate's `not released` log; `ctx.host_root is None` for the unresolvable root; no `ABORTED` line under `PermissionError` |
| AC-2.2 | exhaustive product | normalised spellings of `SINGLE_ISSUE_FLEET` true; `SINGLE_ISSUE`, `SINGLE_ISSUE_574`, `SINGLE_ISSUE_FLEET_2` and the other near-misses false |
| AC-2.3 | exhaustive (P-UB2) | pre-change formula |
| AC-3.1 | example; source pin | injected root used; `default_host_root` and its errors; no `environ`, `getenv` or `putenv` |
| AC-3.2 | example | layout literals; `FleetSessionIdError` |
| AC-3.3 | example | first eight characters |
| AC-3.4 | example, marker; source pin | marker in every path and text, compared whole; no slice |
| AC-3.5 | example, marker; source pin | the marker directory holds the stop-failure request and is `requests_dir`'s answer; no string constant |
| AC-4.1 | text | §5's PARKED row names `SINGLE_ISSUE_FLEET` and the ownership record; `FLEET_MODE`, `PARKED_PHASES` agree |
| AC-4.2 | text | §5's PARKED_ON row holds the six forms verbatim; each, `<run>` and `<PR>` written as `12`, matches `PARKED_ON_RE`; the four numbered forms as written do not; the row says any other value releases nothing |
| AC-4.3 | text | §5 keeps `QUEUED` a non-release |
| AC-5.1 | example, dispatcher and unit | exit 2 per forged case with its exit-0 control; reasons `malformed record`, `other session`, `other project` (a NUL character included) |
| AC-5.2 | example, dispatcher and unit | exit 2 per stale case with its control; reasons `no heartbeat`, `stale heartbeat` (past the bound either way, `owned` at it), `other keeper` |
| AC-5.3 | example, dispatcher and unit | exit 2 with its control; reason `no record` |
| AC-5.4 | example, dispatcher | exit 2 per placeholder with its control |
| AC-5.5 | example, dispatcher | exit 2 per bold field with its control |
| AC-5.6 | example, dispatcher | exit 2 per fenced field with its control |
| UB-1 | existing suites | unchanged assertions pass |
| UB-2 | exhaustive (P-UB2) | pre-change formula |
| UB-3 | example and existing suites | precedence pairs; existing release and check tests |
| UB-4 | example | `Phase: QUEUED` in the fleet mode with a valid record: issue-loop exit 2 |
| UB-5 | example and existing suites | run directory, counter name, registry entry, seeded lines unchanged |
| UB-6 | existing suites | `test_framework_follow_e2e.py` PARKED cases |
| UB-7 | example | `mode_is_single_issue("SINGLE_ISSUE_FLEET")`, `mode_is_work_run(...)`, `CLAIMING_MODE_RE.match("SINGLE_ISSUE_FLEET")` true |
| UB-8 | example, dispatcher | AC-5.5 and AC-5.6 cases |
| UB-9 | example, dispatcher | the ownership recorder holds a call for the fleet arena and stays empty for each single failing field test; the host root holds only the seeded files |
| UB-10 | source; existing suite | outside the source pin's scope; `test_fail_closed_missing_library_blocks` (`_degraded_stop`) passes unchanged |
| UB-11 | example | both directories equal today's literal paths |

P-UB2 quantifies over the field vocabulary, which is closed; an exhaustive product over pools holding every class of
each field is a stronger oracle there than generated strings, so no Hypothesis sketch is given.

## Security Considerations

- Trust boundary. The host root, like the agent state, belongs to the OS user, and any process of that user, the leg's
  own tool calls included, can write the record and the heartbeat. The check coordinates cooperating programs; it is
  no access control. It refuses a run outside the fleet mode, an ordinary or desktop session that records PARKED, a
  leftover record of a dead or replaced keeper, a record copied from another session or project, and a partial or
  malformed file. A run that forges both files releases itself, as any run can today by appending `Status: IDLE` or a
  substantive `AWAITING_USER:` line, neither of which any gate verifies; the change adds no release easier than those.
- Input handling. A session id reaches a path only after `SESSION_ID_RE` matches it in full (`Payload.session_id`, and
  the path functions raise otherwise), so no separator or leading dot reaches the host root. The record's `project`
  is resolved (a filesystem lookup of that path) and compared, never read or run. Both files are parsed by
  `json.loads` only. PARKED_ON is matched whole against a closed grammar.
- Fail direction. `fleet_ownership` never raises; a failure to read, parse, resolve or compare fails its check, so
  PARKED stays unreleased: the Stop gates hold the turn, bounded by each gate's block counter, `gate_stop_failure`
  queues the resume request, and `supervisor.judge` judges the request as it judges an unreleased run.
- No credential, secret, IAM grant or network call is touched; no environment variable is set.

## Operability

- Deploy: the change ships in `src/hooks/` and `clients/claude/docs/run-identity.md` and reaches a project through a
  release and its promotion (`prompts/update.txt`). Until K1 and K2 write the files, no ownership record exists, so no
  PARKED releases and every gate decides as today (UB-1).
- Logs: each gate's decision log records the PARKED release as `ALLOW` naming PARKED and its PARKED_ON value; a PARKED
  that does not release is logged as that gate's decision for an unreleased run.
- Rollback: revert. The change writes no state and migrates nothing; a rolled-back runtime treats a parked leg as
  unfinished.
- Compatibility (`design-principles.md` §3): every new parameter is optional (`run_is_released`, `supervisor.judge`,
  `Context`, `hooks.dispatch`), so every existing caller keeps its answer; nothing breaks.
- `CONTRACT_VERSION` is not bumped. `src/hooks/MIGRATION.md` §3 bumps it for a release that changes the contract
  (state fields, gate vocabulary), so that the handshake re-delivers `gate_issue_loop.CONTRACT_TEXT` to every live run.
  That text lists no release value and does not change, and the new field and release apply only to a fleet leg, which
  no live run is before K1 #107 starts one. A bump would block every live run's turn-end once to re-deliver the same
  text, and hold the follow of every machine's checkout while another run there is live and not parked (§3b).

## Acceptance Criteria Mapping

| Criterion | Design | Tests |
|---|---|---|
| AC-1.1 | D4, D5 issue loop | `test_stop_gates.py` |
| AC-1.2 | D4, D5 session verdict | `test_session_verdict.py` (direct) |
| AC-1.3 | D3, D5 spec stop | `test_stop_gates.py` |
| AC-1.4 | D3, D5 no idle wait | `test_no_idle_wait.py` |
| AC-1.5 | D1, D5 | `test_session_verdict.py` (dispatcher) |
| AC-1.6 | D4, D6 | `test_delivery_gates.py` |
| AC-2.1 | D2, D3, D5 | `test_stop_gates.py`, `test_session_verdict.py`, `test_no_idle_wait.py` |
| AC-2.2 | D3 | `test_hook_state_lib.py` |
| AC-2.3 | D4, D6 | `test_hook_state_lib.py` (P-UB2), `test_delivery_gates.py` |
| AC-3.1, AC-3.2 | D1 | `test_hook_state_lib.py` |
| AC-3.3, AC-3.4 | D7 | `test_hook_state_lib.py` (marker, source pin) |
| AC-3.5 | D6, D7 | `test_hook_state_lib.py` (source pin), `test_delivery_gates.py` (marker) |
| AC-4.1 to AC-4.3 | D8 | `test/test_run_identity_parked.py` |
| AC-5.1 to AC-5.3 | D2 | `test_session_verdict.py` (dispatcher), `test_hook_state_lib.py` |
| AC-5.4 to AC-5.6 | D3 | `test_session_verdict.py` (dispatcher), `test_hook_state_lib.py` |
| UB-1, UB-3, UB-5, UB-6 | D5, D7 | existing suites; precedence and marker tests |
| UB-2 | D4 | `test_hook_state_lib.py` (P-UB2) |
| UB-4, UB-7 | D3, D4 | `test_stop_gates.py`, `test_hook_state_lib.py` |
| UB-8 | D3 | `test_session_verdict.py` (AC-5.5, AC-5.6) |
| UB-9 | D3, D5 | `test_session_verdict.py` (dispatcher) |
| UB-10 | D7 | `test_hook_state_lib.py` (source pin scope), `test_stop_gates.py` |
| UB-11 | D6, D7 | `test_delivery_gates.py` |

## Files

- Changed: `src/hooks/hooklib.py`, `src/hooks/gate_issue_loop.py`, `src/hooks/gate_session_verdict.py`,
  `src/hooks/gate_spec_stop.py`, `src/hooks/gate_no_idle_wait.py`, `src/hooks/gate_stop_failure.py`,
  `src/hooks/gate_session_register.py`, `src/hooks/hooks.py`, `src/hooks/supervisor.py`,
  `clients/claude/docs/run-identity.md`, `src/hooks/tests/test_hook_state_lib.py`, `src/hooks/tests/test_stop_gates.py`,
  `src/hooks/tests/test_session_verdict.py`, `src/hooks/tests/test_no_idle_wait.py`,
  `src/hooks/tests/test_delivery_gates.py`.
- New: `test/test_run_identity_parked.py`.

## Residuals

- K4 #113's harness scenario (a fake leg parks and its real Stop gates release it, in F6 #103's e2e job), X3 #119.
- K1 #107, K2 #110: the keeper writes the heartbeat every tick and each leg's record under its current keeper id
  through `write_json_atomic`; a restarted keeper's leftover records release nothing until it rewrites them. K1 also
  owns the host lock and the STOP, DRAIN and PAUSE files; `FleetOwnership.reason` and the record's `keeper_id` in the
  gates' decision log; and a size bound on the two JSON reads, should the files ever cross a user boundary.
- G1 #106: the stop file's reader, the other gates' fleet modes, and a PARKED way out in the brake's refusal text.
- `clients/common/docs/delivery.md` §3 (G2 #108 edits it) and the Kiro orchestrator's release paraphrase omit PARKED.
- N1 #138: the run the brake's and the cap's texts name still slices the session id (UB-10).
- The supervisor reads resume requests under the project directory, `gate_stop_failure` writes them under
  `Context.state_base`, which follows a configured framework root (#182); kept as today (UB-11), a ledger row.
