# Decision Log

## DL-001 — 2026-12-23T17:54:15Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M. The work is hook logic in `hooklib` plus two gates, rule and agent text on two clients, and one design choice (the contract-change marker); no new subsystem.
**Driver:** issue #92 body, "Tier: M"; proportionality.md tier table.
**Alternatives considered:** S: rejected, the ask spans several components and carries a design choice.
**Evidence:** issue #92 body § Where; prompt.md § Scope.
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-002 — 2026-12-23T17:54:15Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The machine-readable contract-change marker is `<hooks dir>/CONTRACT_VERSION`: a release changes the contract exactly when the trunk's copy differs from the checkout's.
**Driver:** issue #92 open question 1; AC-3. The hooks read only local refs (UB-1), so release notes on the forge cannot be the marker.
**Alternatives considered:** a new marker file in the release: rejected, it would duplicate `CONTRACT_VERSION`, whose documented meaning is already "bump to re-migrate every live run". A field in `FRAMEWORK_COMMIT`: rejected, that file is written per project by `prompts/update.txt` and does not ship with the release.
**Evidence:** src/hooks/MIGRATION.md § 3 "The mechanism: a versioned contract handshake"; src/hooks/hooklib.py `framework_stale`.
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-003 — 2026-12-23T17:54:15Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** A registered run holds a contract-change move only while it is LIVE and UNPARKED. A run is not live when its registry entry is not `active`, or when it shows no sign of life within a fixed window (newest of the registry `last_heartbeat` and its `resume_state.md` modification time). It is parked when its state is terminal, handed off, waiting on the operator, or `Phase: PARKED`. The current session's own run never holds its own move.
**Driver:** issue #92 open question 2; issue comment of 2026-12-22, which names H1's (#104) `Phase: PARKED`; run-identity.md § 1, "A LIVE run = an active status plus a fresh last_heartbeat".
**Alternatives considered:** registry status alone: rejected, a crashed session's entry stays `active` and would hold every contract change forever. Counting the current run: rejected, two sessions would each hold the other's move with no end; the moving run meets the new contract through the contract handshake.
**Evidence:** clients/claude/docs/run-identity.md § 1; src/hooks/hooklib.py `phase_is_terminal`, `phase_is_handoff`, `is_substantive_escalation`.
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-004 — 2026-12-23T17:54:15Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** A blocked or diverged fast-forward is reported at session start and also as one comment on the update issue, open or closed, when one exists. The agent posts it through the wrapper; the hook only names it, because hooks make no network call.
**Driver:** issue #92 work item "Also report a blocked fast-forward as a comment on the update issue, open or closed"; UB-1.
**Alternatives considered:** session start only: rejected, the issue's own work item asks for both.
**Evidence:** issue #92 body § Work items; docs/reports/framework-self-update-coordination-2026-12-20.md § 8 item 4.
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-005 — 2026-12-23T18:18:35Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A registered run is live when its `resume_state.md` or `workflow_state.md` records `Status: IN_PROGRESS` and the newest of its registry `last_heartbeat` and those files' modification times lies within `LIVE_WINDOW_SECONDS`. The registry `status` field is not read.
**Driver:** spec-author's conflict report on D4: `gate_session_register._upsert_registry` seeds `status` "starting", and no product file ever writes "active", so DL-003's test would never find a live run. Every chat session is registered too, so "starting" cannot mean working.
**Alternatives considered:** Count "starting" as live: rejected, every open chat session would hold every contract change. Make the agents write "active": rejected, that is a new obligation on every agent text, outside the ask.
**Evidence:** src/hooks/gate_session_register.py `_upsert_registry`; clients/claude/commands/auto-work.md "Set `Status: IN_PROGRESS` before the first line of real work".
**Supersedes:** DL-003 (its live test only; its parked test and its exclusion of the current run stand)
**Artifacts touched:** requirements.md (AC-3.3), design.md (D4)

## DL-006 — 2026-12-23T18:18:35Z — issue-work-orchestrator — phase:DESIGN

**Decision:** This change bumps `src/hooks/CONTRACT_VERSION`. It changes the freshness contract (the acknowledgement key and the gate messages), and only a newer `CONTRACT_VERSION` announces the release that carries it to machines still on today's hooks.
**Driver:** spec-author's residual: today's `framework_stale` compares `CONTRACT_VERSION` alone; AC-3.7, a release that changes the contract bumps `CONTRACT_VERSION`.
**Alternatives considered:** Leave it to the person tagging the release: rejected, nothing on the trunk would record it, and the first release would reach no machine, as no release has reached one since v2026.11.09.
**Evidence:** src/hooks/hooklib.py `framework_stale`; issue #92 § Ask.
**Supersedes:** none
**Artifacts touched:** design.md (D2, Files), src/hooks/CONTRACT_VERSION

## DL-007 — 2026-12-23T18:50:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A registered run other than the current session's holds a contract change when it is in either host's registry, its state is not released (`hooklib.run_is_released` on its `Status`, `Phase`, `AWAITING_USER` and `MODE`) and not `Phase: PARKED`, and its newest sign of life lies within `LIVE_WINDOW_SECONDS`. That sign is the newest of its registry `last_heartbeat` and the modification times of its `resume_state.md` and `workflow_state.md`. A run with no state file holds nothing; the registry `status` is not read.
**Driver:** review iteration 1: DO1-1 (A), ST1-2, SR1-1 and SR1-2 (B), SR1-3 (C); DL-005's `Status: IN_PROGRESS` test recast through the shared release rule.
**Alternatives considered:** SR1-1's `active` or `starting`: rejected, every chat session is `starting`; DL-005's whole-value `IN_PROGRESS`: rejected, `run_is_released` is the one rule every Stop gate already agrees on.
**Evidence:** review/devops/iteration-01.md#DO1-1; review/standards/iteration-01.md#ST1-2; review/spec-review-agent/iteration-01.md#SR1-1, #SR1-2; src/hooks/hooklib.py `run_is_released`.
**Supersedes:** DL-005
**Artifacts touched:** requirements.md (AC-3.3, AC-3.4, Glossary), design.md (D4)

## DL-008 — 2026-12-23T18:50:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The verdict, the loop gate's refusal and the update-issue report apply to a main checkout only, where `<project_dir>/.git` is a directory. A session in a linked worktree gets the lag line at session start and nothing else.
**Driver:** DO1-2 (B): an issue worktree cut before a release reads DIVERGED and would post a false "cannot follow" comment; the ask is about "every machine's main checkout".
**Alternatives considered:** a verdict for every checkout: rejected, an issue branch follows the trunk by its Remote Sync rebase, not by a fast-forward.
**Evidence:** review/devops/iteration-01.md#DO1-2; issue #92 § Ask.
**Supersedes:** none
**Artifacts touched:** requirements.md (Glossary "Checkout", Requirement 2 and 4), design.md (D3, D6)

## DL-009 — 2026-12-23T18:50:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Every git command the hooks print or the texts prescribe names the trunk by its full ref `refs/remotes/<remote>/<branch>`. The printed move is `git -C "<checkout>" merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/<remote>/<branch>`. The verdict's `status` runs with `--no-optional-locks`, and the verdict's diff and status read bytes through the same bytes helper as the batch call; `_git`'s signature is unchanged.
**Driver:** SE1-1 (A): a tag named `origin/main` wins over the tracking ref; BP1-1 (A): ignored files are overwritten by default; BP1-2 (B): status takes `index.lock`; BP1-3, BP1-5, ST1-3, SR1-6 (C).
**Alternatives considered:** A residual for ignored files (SR1-4): rejected, one option closes it.
**Evidence:** review/security/iteration-01.md#SE1-1; review/best-practice/iteration-01.md#BP1-1, #BP1-2, #BP1-3, #BP1-5.
**Supersedes:** none
**Artifacts touched:** requirements.md (AC-2.2, AC-2.5), design.md (D1, D3, D5, D6, D10)

## DL-010 — 2026-12-23T18:50:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The update-issue comment names the host and the verdict, BLOCKED or DIVERGED, but not the paths; the paths stay in the session-start report on the machine.
**Driver:** SE1-4 (C): on a public project the comment is world-readable, and the names of an operator's local files are theirs.
**Alternatives considered:** The full report on the issue: rejected for that reason.
**Evidence:** review/security/iteration-01.md#SE1-4.
**Supersedes:** none
**Artifacts touched:** requirements.md (AC-4.4), design.md (D7)

## DL-011 — 2026-12-23T18:47:19Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A git call that fails while the verdict is computed gives a fifth verdict, UNCHECKED: "cannot tell, nothing forced". It is reported at session start, never refuses a stop, writes no acknowledgement and is computed again at the next event.
**Driver:** ST1-7 (C): failure was signalled by an empty paths tuple; ST2-1 (B): the choice was unrecorded. Errors are exceptions (coding-standards.md rule 5), and a hook that cannot tell must not refuse a stop on a guess.
**Alternatives considered:** BLOCKED on a failed call: rejected, it would ask the operator about a block that may not exist.
**Evidence:** review/standards/iteration-01.md#ST1-7; review/standards/iteration-02.md#ST2-1. The stamps of DL-007 to DL-010 (18:50:00Z) were estimated; those entries were written at about 18:35Z.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md (Overview, D3, D6, D10)

## DL-012 — 2026-12-23T18:52:56Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A registered run is parked only when `run_is_released` holds for its `resume_state.md` AND for its `workflow_state.md` (each file that exists), or either records `Phase: PARKED`. The unregistered single-run `spec-conductor/workflow_state.md` is a residual. Every fast-forward a text prescribes uses the form the hook prints, `merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/<remote>/<branch>`.
**Driver:** DO2-1 and SR2-1 (B): a spec run keeps its working Status in `workflow_state.md` while `resume_state.md` stays NOT_STARTED; BP2-1 (A): `update.txt` step 9 and MIGRATION.md would keep the bare `--ff-only`, which overwrites ignored files.
**Alternatives considered:** Include the single-run file: rejected, it is not a registered run (AC-3) and no session id ties it to a host's registry.
**Evidence:** review/devops/iteration-02.md#DO2-1; review/spec-review-agent/iteration-02.md#SR2-1; review/best-practice/iteration-02.md#BP2-1.
**Supersedes:** DL-007 (its parked test only)
**Artifacts touched:** requirements.md (AC-3.4), design.md (D4, D10, Residuals)

## DL-013 — 2026-12-23T18:56:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Each host's single-run spec state `<config dir>/agent-state/spec-conductor/workflow_state.md` holds a contract change as one run named `spec-conductor` while it is unreleased and modified within `LIVE_WINDOW_SECONDS`, unless its `SESSION_ID` field names the current session.
**Driver:** SR2-1 (B): a spec-conductor session records its Status and Phase in that file, not in its run directory, so DL-012's residual would let a contract change move the hooks under a working spec run.
**Alternatives considered:** Keep it a residual (DL-012): rejected, it leaves issue AC-3 unmet for every spec-conductor run. Hold even the session that owns it: rejected when the file names that session (DL-003); a file without `SESSION_ID` holds.
**Evidence:** review/spec-review-agent/iteration-02.md#SR2-1; clients/claude/agents/spec-conductor.md "State:".
**Supersedes:** DL-012 (its residual only)
**Artifacts touched:** requirements.md (AC-3.4, AC-3.5), design.md (D4, Residuals)

## DL-014 — 2026-12-23T19:15:57Z — issue-work-orchestrator — phase:TASKS

**Decision:** The design is approved as reviewed after iteration 4 (the M cap), with TA4-1 fixed by restating the not-holding case, and the tasks are approved after tasks iteration 1 with SRT1-1 to SRT1-5 applied by restatement.
**Driver:** proportionality.md tier M caps (4 design, 2 tasks iterations); review/test-architect/iteration-04.md#TA4-1; review/spec-review-agent/tasks-iteration-01.md#SRT1-1, #SRT1-2.
**Alternatives considered:** A second tasks iteration: not needed, every finding was a wording fix the reviewer named verbatim and no lane holds an open A.
**Evidence:** review/*/iteration-03.md verdicts READY (five lanes); review/test-architect/tasks-iteration-01.md READY.
**Supersedes:** none
**Artifacts touched:** design.md (D10 test rows), tasks.md (wave 1 and 2 red expectations, T2 heading, T6 files, T8 cap bullet, T10 ledger step and pathspec)

## DL-015 — 2026-12-23T22:02:33Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Proof-gate rework cycle 1: add tests for the uncovered error paths R1 to R5 and pin BLOCKED_PATH_LIMIT, name the arguments at the added test call sites (ST-V1-B1), end the touched-paths diff argv with `--` (SV1-1) with a red-first row, use the new constants in `utc_stamp` and `contract_version` (ST-V1-C1); route BP C1 to C3 to the ledger.
**Driver:** evidence/verify/verifier-report.md REFUTED R1-R5 and W1-10; review/standards/verify-01.md ST-V1-B1; review/security/verify-01.md SV1-1 (reproduced exit 128).
**Alternatives considered:** Leave SV1-1 and ST-V1-C1 as ledger rows: rejected, each is a few lines in code this change wrote (issue-filing-discipline branch 2).
**Evidence:** the three review files and the verifier report named above.
**Supersedes:** none
**Artifacts touched:** design.md (D3 diff argv; AC-4.1 to AC-4.3 bullet per TA-V C1), the hook tests, src/hooks/hooklib.py, docs/findings-ledger.md
