# Requirements — issue #104: release a parked fleet leg only while a live keeper owns it; define the fleet's host paths in hooklib

Tier: M. Kind: FEATURE. Scope: hooklib's release predicate, its host paths and one run-id function; the four Stop
gates; the two other `run_is_released` callers; the run-id and agent-state derivations of `gate_session_register`,
`gate_issue_loop`, `hooks.py` and the supervisor; `clients/claude/docs/run-identity.md` §5. X1 (#99) proved §6.1 of
the design report, so the full scope applies (DL-002).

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

A fleet leg is a headless session the keeper starts for one issue. At a wait it records `Phase: PARKED` and a
`PARKED_ON:` value and ends its turn; the keeper resumes it when the event arrives. This change lets every Stop gate end
that turn only while a live keeper's ownership record names the leg's session, and keeps every other PARKED
unfinished. It defines the fleet's host files in hooklib under a client-neutral host root and routes every run-id
derivation through one function, so N1 (#138) changes one body. The keeper and the code that writes the record are K1
(#107) and K2 (#110); nothing this change ships writes under the host root.

## Glossary

- **Stop gates** — `gate_issue_loop`, `gate_session_verdict`, `gate_spec_stop` and `gate_no_idle_wait` (`src/hooks/`).
- **Run fields** — the fields of the `resume_state.md` of the session's OWNED run, as `hooklib.parse_state` reads them:
  the last plain `Name: value` line outside a fenced block.
- **Fleet mode** — a `MODE` whose value, trimmed, hyphens read as underscores, in any case, is exactly
  `SINGLE_ISSUE_FLEET`.
- **Valid PARKED_ON** — a `PARKED_ON` value that, trimmed, is exactly one of `ci <n>`, `landing #<n>`, `trunk <n>`,
  `approval #<n>`, `answer` or `drain`, the word in any case, `<n>` one or more digits, and the word separated from
  what follows it by any run of whitespace. Any other value is a placeholder PARKED_ON.
- **Host root** — the directory `.sff` in the OS user's home directory, or the directory a caller passes to
  `hooklib.Context` or `hooks.dispatch` in its place.
- **Keeper heartbeat** — the host-root file the keeper rewrites every tick, naming its keeper id and the beat's time.
- **Live keeper** — the keeper heartbeat parses and its time lies within the staleness bound of now, in either
  direction; the bound is twice the keeper's tick deadline (design report §2, Tick).
- **Ownership record** — the host-root file of one session that the keeper writes before the leg's turn, naming the
  session, the project and the keeper id.
- **Valid ownership record** — the session's ownership record parses as a JSON object whose session equals the
  session exactly, whose project is an absolute path naming the gates' project directory, and whose keeper id equals
  the live keeper's.
- **Owned parked fleet leg** — a run whose run fields hold fleet mode, `Phase: PARKED` (whole value, any case) and a
  valid PARKED_ON, and whose session has a valid ownership record.
- **Today's releases** — an idle Status, a substantive AWAITING_USER, a terminal Phase or Status, and HANDED_OFF with a
  single-issue MODE (`hooklib.run_is_released`, `gate_issue_loop.run`).

## Requirements

### Requirement 1 — a parked fleet leg that a live keeper owns ends its turn (issue AC-1)

As the fleet keeper, I want a leg that parked at a wait to end its turn, so that a waiting issue holds no slot and I
resume it when its event arrives.

- **AC-1.1** WHEN the Stop event fires for an owned parked fleet leg to which none of today's releases applies, THE
  issue-loop gate SHALL allow the stop and SHALL run neither `check-handoff` nor `check-landed`.
- **AC-1.2** WHEN the Stop event fires for an owned parked fleet leg, THE session-verdict gate SHALL judge the run as
  released: it SHALL allow a turn whose last text is a valid SESSION verdict (`hooklib.session_verdict_problems`) and
  refuse one whose last text is not.
- **AC-1.3** WHEN the Stop event fires for an owned parked fleet leg, THE spec-stop gate SHALL allow the stop whatever
  the run's workflow state records.
- **AC-1.4** WHEN the Stop event fires for an owned parked fleet leg whose last text ends the turn to wait, THE
  no-idle-wait gate SHALL allow the stop.
- **AC-1.5** WHEN `hooks.dispatch` runs the Stop event for an owned parked fleet leg whose last text is a valid
  SESSION verdict, THE combined decision SHALL be exit 0.
- **AC-1.6** WHEN `hooklib.run_is_released` is given the run fields of an owned parked fleet leg, its PARKED_ON
  included, with the session, the project directory and the host root, it SHALL return true; `gate_stop_failure`
  SHALL then write no resume request, and `supervisor.judge`, given the project directory and the host root, SHALL
  answer `finished`.

### Requirement 2 — every other PARKED stays unfinished (issue AC-2)

As the operator, I want PARKED to end a turn only for a leg the keeper will resume, so that no other run parks itself
out of its work.

- **AC-2.1** IF the run fields hold `Phase: PARKED`, none of today's releases applies, and the run is not an owned
  parked fleet leg — MODE is not fleet mode, PARKED_ON is a placeholder, the ownership record is absent or not valid,
  no keeper is live, or the host root cannot be resolved — THEN every Stop gate SHALL decide as it does for an
  unreleased run: the issue-loop gate refuses a run that claimed work, the session-verdict gate leaves it to the brake,
  the spec-stop gate applies its own rules, and the no-idle-wait gate refuses a last text that ends the turn to wait.
- **AC-2.2** IF MODE is `SINGLE_ISSUE`, `SINGLE_ISSUE_574` or any other value that only starts with `SINGLE_ISSUE`,
  THEN it SHALL NOT be fleet mode.
- **AC-2.3** IF a run is not an owned parked fleet leg, THEN `run_is_released`, `gate_stop_failure` and
  `supervisor.judge` SHALL answer as they do today, whatever arguments they are given.

### Requirement 3 — the fleet's host paths and one run-id function (issue AC-3)

As the implementer of the keeper and of N1, I want the fleet's host files and the run-id derivation defined once in
hooklib, so that the keeper and the gates agree on every path and N1 is a single edit.

- **AC-3.1** hooklib SHALL provide the host root, and `hooklib.Context` and `hooks.dispatch` SHALL accept a host root
  that replaces it; no code of this change SHALL read or set an environment variable for it beyond the OS
  home-directory lookup.
- **AC-3.2** hooklib SHALL provide, under the host root, the path of a session's ownership record, the path of a
  session's stop file and the path of the keeper heartbeat, the first two keyed on the whole session id; IF the
  session id is empty or does not match `hooklib.SESSION_ID_RE` in full, THEN the session-keyed path functions SHALL
  raise.
- **AC-3.3** hooklib SHALL provide one run-id function, which returns today's run id of a session id: its first eight
  characters.
- **AC-3.4** `resolve_run_dir`, `counter_path`, `_registered_runs_holding`, `gate_session_register.run` (the run id
  and `state_dir`), `gate_issue_loop._broken_message` (its `RUN_ID:` line), `hooks._selftest_checks` (the run
  directory and the resume-request file) and `hooks._selftest_session_verdict` (the run directory) SHALL derive every
  run id through the run-id function and slice no session id themselves; WHEN the run-id function's answer changes,
  every path and text these sites derive SHALL follow it.
- **AC-3.5** `supervisor.requests_dir` and `gate_stop_failure` SHALL take the resume-request directory from one
  hooklib function, and the supervisor and both self-tests SHALL take the agent-state directory from hooklib.

### Requirement 4 — the run-identity contract (issue AC-4)

As an agent working a registered run, I want §5 to state the PARKED release, so that the contract I read is the rule
the gates apply.

- **AC-4.1** `clients/claude/docs/run-identity.md` §5 SHALL list `Phase: PARKED` as a release only for fleet mode with
  a valid PARKED_ON while a live keeper's ownership record names the session.
- **AC-4.2** §5 SHALL list the PARKED_ON values `ci <run>`, `landing #<PR>`, `trunk <run>`, `approval #<PR>`,
  `answer` and `drain`, and SHALL say that any other value releases nothing.
- **AC-4.3** §5 SHALL keep `QUEUED` a non-release, for the fleet mode as for every other.

### Requirement 5 — adversarial refusals through the dispatcher (issue AC-5)

As the operator, I want forged and misplaced fleet state refused by the real gates, so that no trick of a state file
or a host file releases a turn.

Each criterion: WHEN `hooks.dispatch` runs the Stop event for a run that claimed an issue and would otherwise be an
owned parked fleet leg, IF the stated case holds, THEN the combined decision SHALL be exit 2.

- **AC-5.1** The ownership record is forged: it is not a JSON object, a field is missing or not a string, its session
  is another session's, or its project is relative or names another directory.
- **AC-5.2** The ownership record is stale: its keeper id is not the heartbeat's, the heartbeat is absent or does not
  parse, or the heartbeat's time lies outside the staleness bound.
- **AC-5.3** The only ownership record under the host root is another session's.
- **AC-5.4** PARKED_ON is a placeholder: empty, `none`, `<run>`, `ci <run>`, a word without its number, or prose.
- **AC-5.5** MODE, Phase or PARKED_ON is written only in the bold `**Name:** value` spelling.
- **AC-5.6** MODE, Phase or PARKED_ON is written only inside a fenced code block.

## Unchanged behaviour

- **UB-1** WHILE a run is not an owned parked fleet leg, every Stop gate, `gate_stop_failure` and `supervisor.judge`
  SHALL CONTINUE TO decide exactly as today, as the existing suites show unchanged.
- **UB-2** `hooklib.run_is_released` called with status, phase, awaiting and mode only SHALL CONTINUE TO return
  today's answer for every input.
- **UB-3** THE issue-loop gate SHALL CONTINUE TO apply today's releases in today's order with today's checks (idle;
  substantive escalation; terminal, with `check-handoff` for a single-issue completion under steward or watcher
  delivery and `check-landed` for a loop's completion with `QUEUED_PRS`; HANDED_OFF of a single-issue MODE, with
  `check-handoff`), then the PARKED release, only where none of these four applies, then the no-claim release.
- **UB-4** `Phase: QUEUED` SHALL CONTINUE TO release nothing, in the fleet mode as in every other.
- **UB-5** THE run id SHALL CONTINUE TO be the session id's first eight characters, and the run directory
  `runs/<run id>/`, the counter file `<name>-<run id>.count`, the registry entry's `run_id` and `state_dir`, the seeded
  `RUN_ID` and `STATE_DIR` lines, the broken-identity repair text and the resume-request file name SHALL CONTINUE TO be
  what they are today.
- **UB-6** `hooklib.live_unparked_runs` SHALL CONTINUE TO count every run whose Phase is PARKED as parked, whatever
  its MODE and ownership.
- **UB-7** `mode_is_single_issue`, `mode_is_work_run` and `CLAIMING_MODE_RE` SHALL CONTINUE TO match by prefix, so
  the fleet mode stays a single-issue MODE for HANDED_OFF, a work run for the session verdict and a claiming MODE for
  the brake.
- **UB-8** `hooklib.parse_state` SHALL CONTINUE TO read the last plain `Name: value` line outside a fenced block, so a
  bold or fenced spelling of a field is no field.
- **UB-9** No Stop gate SHALL read under the host root unless the run fields hold fleet mode, `Phase: PARKED` and a
  valid PARKED_ON, and nothing this change ships SHALL write under the host root.
- **UB-10** `hooks._degraded_stop`, the `run=…` and `session=…` log details, and the run the issue-loop gate's brake
  and cap texts name SHALL CONTINUE TO slice the session id themselves.
- **UB-11** THE resume-request directory SHALL CONTINUE TO be `issue-work-orchestrator/.resume-requests` under
  `Context.state_base` for `gate_stop_failure`, and under `<project>/.claude/agent-state` for the supervisor.

## Residuals

- K4's harness scenario (a fake leg parks and its real Stop gates release it, in F6 #103's e2e job) and X3 #119 do not
  exist yet; this change's end-to-end check is the dispatcher-level suite in CI's `verify (tests)` job. Routed to K4
  #113.
- The keeper writing the heartbeat and the ownership records (K1 #107, K2 #110), the stop file's reader and the other
  gates' fleet modes (G1 #106), the leg's texts (G2 #108), and the host lock and STOP, DRAIN and PAUSE files (K1).
- The supervisor reads resume requests under the project directory while `gate_stop_failure` writes them under
  `Context.state_base`, which follows a configured framework root (#182); kept as today (UB-11), a findings-ledger row.
- The Kiro orchestrator's release paraphrase and `clients/common/docs/delivery.md` §3 do not name PARKED; G2 #108
  edits `delivery.md`.
- The run the brake's and the cap's texts name (UB-10) is outside the ask's list of sites; it is N1 #138's to route.
