# Decision Log

## DL-001 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The spec is tier M: three gates gain fleet branches and one gate is new, with a design choice in what the stop gate allows.
**Driver:** the issue's Tier line, copied to `prompt.md` ("Tier: M").
**Evidence:** `prompt.md` Tier line; `.claude/rules/proportionality.md` § Tiers, row M.
**Artifacts touched:** `requirements.md`, `design.md`

## DL-002 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A live fleet leg is a session the live keeper's valid ownership record names (`fleet_ownership(...).owned`), with no MODE or Phase test.
**Driver:** issue AC-1 and AC-5 key the fleet texts on the ownership record; a leg's first SessionStart sees the seeded `MODE: unset`.
**Alternatives considered:** the fleet MODE as well (the first SessionStart would ask for a watchdog); #104's owned parked leg (a working leg would get desktop texts).
**Evidence:** `design.md` § Design choices C1; `requirements.md` § Glossary "Live fleet leg"; `src/hooks/hooklib.py` `fleet_ownership`.
**Artifacts touched:** `requirements.md`, `design.md`

## DL-003 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The issue-loop gate asks ownership only for a run in the fleet mode and only where it builds a text, which narrows #104's UB-9 to runs outside the fleet mode and #104's UB-1 and AC-2.3 to sessions that are not live fleet legs.
**Driver:** issue AC-5 keys "as today" on the ownership record, so the text choice must read it for a working fleet-mode run.
**Alternatives considered:** ownership for every claimed run (every desktop Stop reads the host root); MODE alone (a leg whose keeper died is told to park and the Stop gates refuse that park).
**Evidence:** `design.md` § D3 "The leg test", C2; `requirements.md` § Overview, UB-4; `.claude/specs/issue-104-fleet-parked-release/requirements.md` UB-1, AC-2.3, UB-9.
**Artifacts touched:** `requirements.md`, `design.md`

## DL-004 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** `gate_stop_failure` tests ownership without a MODE test.
**Driver:** issue AC-2: the keeper resumes the leg itself, and two drivers must not resume one session.
**Alternatives considered:** with the MODE test (a leg that lost its MODE would be resumed by the keeper and the supervisor).
**Evidence:** `design.md` § D4, C8.
**Artifacts touched:** `design.md`

## DL-005 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The stop gate judges the shell and write tools only, a subset of the union today's PreToolUse gates declare.
**Driver:** UB-6: `hooks.registration_block()`, every installed `settings.json` and the shipped template stay unchanged.
**Alternatives considered:** every tool (no `TOOLS`): the derived matcher is dropped and every tool call of every session starts the dispatcher.
**Evidence:** `design.md` § D5 Registration, C3; `src/hooks/hooks.py` `tool_matcher`.
**Artifacts touched:** `requirements.md`, `design.md`

## DL-006 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Under a stop the gate allows only a state-file write and a drain command (`git add`, `git commit`, `git push <remote> <B>` or `HEAD:<B>`) read by its own quote-aware scanner; the push is bound to the recorded BRANCH and commit options are left to the later gates.
**Driver:** issue AC-3 ("park now", the cooperative stop channel) and the design report §3 "Stopping a leg": the leg saves its work and parks.
**Alternatives considered:** `lib.strip_quoted` with `lib.command_segments` and `shlex` (both misread quoted or multi-line commands); allowing `cd` or `git status`; no `git add`; checking the checked-out branch (a git process per call).
**Evidence:** `design.md` § D5, C4, C5; `requirements.md` § Glossary "Drain command".
**Artifacts touched:** `requirements.md`, `design.md`

## DL-007 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The stop gate fails open on every read before it knows the session is a stopped live fleet leg and fails closed after it.
**Driver:** AC-3.4 and AC-5.1: a broken home directory or stop path must never refuse a desktop session.
**Alternatives considered:** fail closed throughout (an unresolvable home directory would refuse every session's shell and write calls).
**Evidence:** `design.md` § Error handling, § Security Considerations "Fail direction".
**Artifacts touched:** `design.md`

## DL-008 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The fleet texts are module constants beside today's, which are not edited; the two fleet contracts are derived from today's with `str.partition`, and the revision notice is withheld from a live fleet leg.
**Driver:** UB-1 (today's constants and message functions keep their text) and issue AC-1 (no desktop instruction reaches a leg).
**Alternatives considered:** full copies (two texts that drift); splitting today's constants (rewrites the desktop texts' source); filtering the revision notice's lines (a filtered prose notice can mislead).
**Evidence:** `design.md` § D2, D3, D6, C6, C7.
**Artifacts touched:** `design.md`

## DL-009 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** `gate_fleet_stop.ORDER = 12`: after `no-env-vars` and before `no-foreground-sleep` and every gate that asks the tracker or reads run evidence.
**Driver:** `hooks.dispatch` stops a PreToolUse call at its first block, so a stopped leg is refused before any later gate does work.
**Evidence:** `src/hooks/gate_no_env_vars.py` `ORDER`; `src/hooks/gate_no_sleep.py` `ORDER`; `src/hooks/hooks.py` `dispatch` (the `pre-tool-use` break); `design.md` § D5.
**Artifacts touched:** `design.md`

## DL-010 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Design iteration 01's A/B findings reduce to seven root causes, each closed by restating text: `$` forbidden anywhere and `{`, `}`, `*`, `?`, `[` forbidden unquoted; `$` dropped from P-AC3's `MESSAGE`; P-AC3 moved to the unshipped `test/test_gate_fleet_stop_properties.py`; the session-start tests pin the follow verdict to FOLLOW; AC-1.3 restricted to the fleet mode for the issue-loop gate; the oracles restated (MODE `SINGLE_ISSUE` at each text site, literal phrases, decision-log decisions and files compared); the E2E line names the four dispatcher tests.
**Driver:** best-practice A1, A2; security B1; spec-review A1, B1, B2; test-architect A1, A2, B1, B2, B3, B4; standards S-B1; devops B1, B2.
**Evidence:** `review/best-practice/iteration-01.md`, `review/security/iteration-01.md`, `review/spec-review/iteration-01.md`, `review/test-architect/iteration-01.md`, `review/standards/iteration-01.md`, `review/devops/iteration-01.md`; tiswww.case.edu/php/chet/bash/NEWS bash-5.3 item s.
**Artifacts touched:** `requirements.md`, `design.md`

## DL-011 — 2026-12-30T21:31:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The stop gate's log lines name the run and the tool but never the command text; devops C2's `command=` detail is not taken.
**Driver:** security C2 (a refused command can carry a token typed inline) against devops C2 (a correlation id per line).
**Alternatives considered:** `command=<command[:160]!r>` as `gate_merge_steward` logs it.
**Evidence:** `review/security/iteration-01.md#C2`; `review/devops/iteration-01.md#C2`; `design.md` § D5 `<who>`, § Operability "Logs".
**Artifacts touched:** `design.md`

## DL-012 — 2026-12-30T21:44:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Design iteration 02 ends with five lanes READY; test-architect B5 is closed by restatement: AC-3.1 asks for the `Phase: PARKED` / `PARKED_ON: drain` append only when the gates name a state file, and the no-state test row also asserts the stop path and `SESSION verdict`.
**Driver:** test-architect B5 (AC-3.1 contradicted D6's no-state variant, and the row could not fail on a missing stop path).
**Evidence:** `review/test-architect/iteration-02.md#B5`; the READY verdicts of `review/spec-review/iteration-02.md`, `review/standards/iteration-02.md`, `review/best-practice/iteration-02.md`, `review/security/iteration-02.md`, `review/devops/iteration-02.md`.
**Artifacts touched:** `requirements.md`, `design.md`

## DL-013 — 2026-12-30T21:54:51Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Approve the design as reviewed at iteration 03 (every lane READY, A+B = 0) and move to TASKS.
**Driver:** `review/test-architect/iteration-03.md` verdict READY — CLEAN, B5 resolved, coverage 22 of 22.
**Evidence:** `review/test-architect/iteration-03.md` (Verdict line); `review/review-latest.md`.
**Artifacts touched:** `design.md`, `review/review-latest.md`

## DL-014 — 2026-12-30T22:27:44Z — issue-work-orchestrator — phase:TASKS_REVIEW

**Decision:** Approve `tasks.md` at tasks iteration 01 (both lanes READY, A+B = 0) and begin Wave 0; the author's stub `run` returning `lib.allow()` and its four ledger rows stand.
**Driver:** `review/spec-review/tasks-iteration-01.md` and `review/test-architect/tasks-iteration-01.md` verdicts READY.
**Evidence:** both lane files (Verdict lines); `review/review-latest.md`.
**Artifacts touched:** `tasks.md`, `review/review-latest.md`

## DL-015 — 2026-12-31T01:05:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** A state-file write needs at least one target and every non-empty `file_path` and `path` the state file; a target starting `~` is none (restated Glossary and D5 `is_state_write`).
**Driver:** `review/security/verify-iteration-01.md` B1 (Kiro `fs_write` writes `path`, the gate read `file_path` first) and C1 (`~` expanded by Kiro).
**Alternatives considered:** read the field per tool (Claude tools `file_path`, Kiro tools `path`): rejected, a tool's field set is the client's and may change; checking every field holds for both.
**Evidence:** `review/security/verify-iteration-01.md#B1`; `src/hooks/gate_fleet_stop.py` `_write_target`.
**Artifacts touched:** `requirements.md` (Glossary), `design.md` (D5), `src/hooks/gate_fleet_stop.py`, `src/hooks/tests/test_fleet_gates.py`

## DL-016 — 2026-12-31T01:05:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Close every surviving mutant of verify iteration 01 (N1–N15 and the design-text ones S20, S23, S28–S30, L04, F02) and every uncovered new line of `gate_fleet_stop.py` with a test row; F.1's refutation is answered by the green rerun.
**Driver:** `review/adversarial-verifier/verify-iteration-01.md` (REFUTED F.1 AC-3.1 AC-3.2 AC-3.3 AC-4.2 UB-6); `review/test-architect/verify-iteration-01.md` C1, C2.
**Alternatives considered:** only the criterion survivors: rejected, the design-text ones would refute the next iteration the way issue 103's did (its DL-011).
**Evidence:** `evidence/ci-verdict.txt` (attempt 2 success, nine jobs); the verifier's survivor table.
**Artifacts touched:** `src/hooks/tests/test_fleet_gates.py`, `src/hooks/tests/test_stop_gates.py`, `src/hooks/tests/test_reinject.py`

## DL-017 — 2026-12-31T02:05:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Accept VERIFY at iteration 02. The verifier VERIFIED and security is READY. Test-architect's one B was the red attempt 1 of run 52879081738, and attempt 2 is green on the same head. Close the design-text survivor P11 with a row. Route security's C1 (Kelvin-sign Path equality, from #104 D2) to a findings-ledger row.
**Driver:** review/adversarial-verifier/verify-iteration-02.md (VERIFIED, P11), review/security/verify-iteration-02.md (READY, C1), review/test-architect/verify-iteration-02.md (B1 = the red attempt).
**Alternatives considered:** a third test-architect pass for the green rerun: rejected, its B1 named only the CI verdict, now quoted in `evidence/ci-verdict.txt`.
**Evidence:** evidence/ci-verdict.txt (52879081738 attempt 2, nine jobs success).
**Artifacts touched:** tasks.md (F.1), docs/findings-ledger.md, src/hooks/tests/test_reinject.py
