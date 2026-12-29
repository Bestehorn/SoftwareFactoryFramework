# Decision Log

## DL-001 — 2026-12-29T01:35:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one component (`src/hooks/`) with one design choice, the form of a full local registration beside the per-host record.
**Driver:** Issue #181 body `Tier: M`; `proportionality.md` tier M row (a fix across several functions of one component with a design choice).
**Alternatives considered:** S — rejected, a new registration form and a changed check contract are a design choice, not a bounded local fix.
**Evidence:** issue #181 `## Ask`; `src/hooks/hooks.py` `local_registration`, `registration_check`, `_add_per_host_entries`
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-002 — 2026-12-29T01:35:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 1: the checks need no mode record; they judge the file that registers. A `.claude/settings.json` holding framework entries is the committed install, judged as today; otherwise the local settings file must hold the full registration.
**Driver:** #177 (N1), which owns the mode record, is open and unspecified; AC-2 and AC-4 are stated in terms of which file registers.
**Alternatives considered:** read a mode record N1 writes — rejected, it makes #181 wait on #177 and a check that reads the registering file needs no mode.
**Evidence:** issue #181 `## Open questions`, AC-2, AC-4; issue #177 `## Open questions` (mode record location undecided)
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-003 — 2026-12-29T01:35:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 2: a framework registration in both `.claude/settings.json` and the local file's full form is drift; `registration --check` reports it and exits non-zero.
**Driver:** AC-3 (each harness event runs its gates exactly once); Claude Code documents that the same handler in several settings files "runs once" but defines no equality rule, so the design cannot rely on it.
**Alternatives considered:** tolerate both — rejected, AC-3 would rest on an undocumented de-duplication.
**Evidence:** issue #181 `## Open questions`, AC-3; Claude Code hooks documentation, "runs once" sentence, as reported by the 2026-12-29 research burst
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-004 — 2026-12-29T01:43:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The full local registration carries its own trailing marker, stripped by `main` like `--per-host` and never stepping aside, so each `registration --local` form removes only the launcher hooks it wrote; the draft's unmarked full form is rejected.
**Driver:** UB-2 (`registration --local` keeps every key and hook it did not write); #96 AC-1.5, pinned by `test_local_registration_writes_removes_and_preserves`.
**Alternatives considered:** no marker, both forms removing every launcher hook — rejected, it deletes a pasted copy of the shared block that the command never wrote.
**Evidence:** design.md "Decision needed" item 1; `src/hooks/hooks.py` `_is_per_host_hook`, `main` marker stripping
**Supersedes:** none
**Artifacts touched:** design.md

## DL-005 — 2026-12-29T01:43:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept the draft's items 2, 3 and 5 to 8: the option `registration --local --no-commit`; a committed install is a `settings.json` holding a framework entry or failing to parse; exit 2 when nothing registers, 1 for drift, in the local-only judgement; one view per launcher hook; selftest's start line carries the local verdict; `--no-commit` in a committed install records and `--check` reports both files.
**Driver:** AC-1 to AC-4; UB-1 keeps the committed install's exit codes.
**Alternatives considered:** refuse `--no-commit` in a committed install — rejected, a refusal is a new interface the ask does not name.
**Evidence:** design.md "Decision needed" items 2, 3, 5, 6, 7, 8
**Supersedes:** none
**Artifacts touched:** design.md

## DL-006 — 2026-12-29T01:43:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** AC-4's selftest FAIL applies to a checkout whose `settings.json` holds no framework entry; a committed install missing an event keeps today's `--check` exit 1 and selftest WARN.
**Driver:** UB-1; `src/hooks/MIGRATION.md` records a release (StopFailure) that required a re-paste, so a FAIL there turns every unrepasted install red.
**Alternatives considered:** the literal AC-4 on every checkout — rejected, it breaks UB-1.
**Evidence:** design.md "Decision needed" item 4; requirements.md AC-4
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-007 — 2026-12-29T01:57:24Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The decisions of DL-004 to DL-006 stand; their Evidence is re-pointed at the committed sections, since the draft's "Decision needed" list was folded into the design.
**Driver:** review/standards/iteration-01.md#S3
**Evidence:** design.md § D1 `NO_COMMIT_MARKER` and its hook predicates (DL-004); § D2 CLI, § D3 rows "Nothing registers" and "Local drift", § D3 `_launcher_views`, `_doubled_half`, § D4 (DL-005); requirements.md § Requirement 4 preamble and AC-4.1 (DL-006)
**Supersedes:** the Evidence lines of DL-004, DL-005 and DL-006
**Artifacts touched:** decisions/decision-log.md

## DL-008 — 2026-12-29T01:57:24Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The one sentence of `prompts/setup-claude.txt` Part 12.1 that requires a zero-failure self-test before Part 12.2's paste is restated in this change (§ D5), not routed to #177.
**Driver:** review/devops/iteration-01.md#O1 — followed in its written order the setup path passes today and fails after this change; a shipped regression is not a residual.
**Alternatives considered:** route the sentence to #177 — rejected, the release carrying this change would ship a setup prompt that fails its own acceptance step.
**Evidence:** `prompts/setup-claude.txt` Part 12.1 and 12.2; design.md § D4
**Supersedes:** none
**Artifacts touched:** design.md

## DL-009 — 2026-12-29T01:57:24Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Which file registers is judged by a narrow framework-entry test (the launcher in `args`, or the dispatcher path `.claude/hooks/hooks.py`); `_is_framework_entry`'s `hooks.py` substring test keeps selecting the entries `registration_check` compares.
**Driver:** review/security/iteration-01.md#X1 — a project hook such as `format_hooks.py` routes a no-commit checkout to the committed judgement and silences AC-4.2.
**Alternatives considered:** narrow `_is_framework_entry` itself — rejected, it changes the committed install's `--check` (UB-1).
**Evidence:** `src/hooks/hooks.py` `_is_framework_entry`, `LAUNCHER`, `registration_check`
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-010 — 2026-12-29T02:12:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** AC-4.1 stays as frozen; the design's error row splits: with no interpreter the report also names the local file and the `--no-commit` command (spelled `<hook interpreter>`), and with no library the file cannot be located, so only the library's error is reported.
**Driver:** review/test-architect/iteration-01.md#T3, the open carve-out the spec author returned; scope freeze (no criterion narrowed).
**Alternatives considered:** narrow AC-4.1 to hosts with an interpreter — rejected, it restates the frozen ask.
**Evidence:** design.md § D3 table rows "Local, no interpreter" and "Local, no library"; `src/hooks/hooklib.py` `local_settings_file`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2026-12-29T02:30:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** DL-005's item 3 (a committed install is a `settings.json` holding a framework entry or failing to parse) stands; its Evidence is added.
**Driver:** review/standards/iteration-02.md#S6
**Evidence:** design.md § D3 `_shared_file_registers`; requirements.md UB-1
**Supersedes:** DL-007's Evidence for DL-005
**Artifacts touched:** decisions/decision-log.md

## DL-012 — 2026-12-29T02:30:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** § D5 restates both zero-failure sentences of `prompts/setup-claude.txt` Part 12.1, not one.
**Driver:** review/devops/iteration-02.md#O5 — the Part's acceptance-criterion sentence still demands a passing self-test before Part 12.2's paste.
**Evidence:** `prompts/setup-claude.txt` Part 12.1 ("Zero failures across every module AND the self-test is the acceptance criterion for this Part"); design.md § D5
**Supersedes:** DL-008 ("the one sentence")
**Artifacts touched:** design.md

## DL-013 — 2026-12-29T03:56:14Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Accept the verifier's refutation of AC-3.2 and UB-1 and add one test row driving the three untested branches (no interpreter with both files, an unreadable local file in a committed install, a non-object shared entry); no code change.
**Driver:** evidence/verifier-report.md R1-R3: mutants m27, m28, m29 survived every suite.
**Alternatives considered:** remove the guards as unreachable — rejected, each branch is reachable from the command line (the report's section 5).
**Evidence:** evidence/mutants-r1-r3.txt (each mutant now fails the new row); evidence/green-verify-fix.txt (196 passed)
**Supersedes:** none
**Artifacts touched:** src/hooks/tests/test_dispatcher.py
