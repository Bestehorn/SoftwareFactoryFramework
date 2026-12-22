# Decision Log

## DL-001 — 2026-12-22T16:52:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S: instruction text in the six files the issue names plus one new text test; no new interface.
**Driver:** issue #98 body, "Tier: S — a bounded change of one component's selection instructions plus one text test".
**Alternatives considered:** tier M — rejected, the ask is a skip rule in existing SELECT/Step 1 text with no design choice.
**Evidence:** issue #98 "## Where" and "## Acceptance criteria (draft)"; `proportionality.md` tier table.
**Supersedes:** none
**Artifacts touched:** `.claude/specs/issue-98-selection-dependencies/`

## DL-002 — 2026-12-22T16:52:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The Kiro `auto-work` prompt gains one sentence for an issue the operator names in the invoking message (the prompt reads no arguments); no argument parsing is added.
**Driver:** issue #98 "## Where" lists `clients/kiro/prompts/auto-work.md` for the named-issue path "(the Kiro prompt reads no arguments today)"; AC-5 pins the rule in all three named-issue paths.
**Alternatives considered:** add `$ARGUMENTS` to the Kiro prompt — rejected, a new interface outside the ask; leave the Kiro prompt untouched — rejected, AC-5 names it.
**Evidence:** `clients/kiro/prompts/auto-work.md` header ("a V3 file prompt may take arguments; this one reads none"); `clients/kiro/agents/issue-work-orchestrator.md` "The SESSION verdict" (`not started: <why>` for a NAMED issue).
**Supersedes:** none
**Artifacts touched:** `.claude/specs/issue-98-selection-dependencies/change.md`

## DL-003 — 2026-12-22T17:00:00Z — issue-work-orchestrator — phase:FIX

**Decision:** The shortlist is the ranked candidates read in order up to the first one AC-2 and AC-3 do not skip; no fixed top-N, and all skipped means DONE.
**Driver:** issue #98 AC-1 "for the shortlist only"; a fixed N would reach DONE while lower-ranked workable issues stay open.
**Alternatives considered:** a fixed top-N shortlist — rejected for the false DONE above.
**Evidence:** change.md AC-1; clients/claude/agents/issue-work-orchestrator.md "## SELECT" step 1 (DONE when nothing workable remains).
**Supersedes:** none
**Artifacts touched:** .claude/specs/issue-98-selection-dependencies/change.md

## DL-004 — 2026-12-22T17:52:00Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Accept verifier findings F1–F3 and fix them in the test only: an AC-3 phrase unique to its clause, rows for rank order, the path parameters, GitLab `opened` and `Phase: ABANDONED`.
**Driver:** evidence/REPORT.md F1 (M3: 51 passed with the AC-3 clause deleted), F2 and F3 (M4: 51 passed).
**Alternatives considered:** reword the instruction text to drop the second "tracking parent" — rejected, the GitLab sentence is UB-3's own text and correct.
**Evidence:** evidence/REPORT.md "Findings"; change.md "## Tests" restated to list the rows.
**Supersedes:** none
**Artifacts touched:** test/test_selection_dependencies.py, .claude/specs/issue-98-selection-dependencies/change.md

## DL-005 — 2026-12-22T18:22:00Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Accept verification round-2 findings F4–F6 and fix them in the test only, with one sweep of every remaining AC/UB clause so a third round has nothing of this kind left.
**Driver:** evidence/REPORT.md round 2, M6: 66 passed with the Step 1 is_blocked_by filter, the GitHub-only sub-issue reads and the named paths' read-as-SELECT clause deleted.
**Alternatives considered:** close with F6 (low) as a residual — rejected, a row costs one line.
**Evidence:** evidence/REPORT.md "Findings" F4, F5, F6.
**Supersedes:** none
**Artifacts touched:** test/test_selection_dependencies.py

## DL-006 — 2026-12-22T19:30:00Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** At the 3-reject cap, apply the verifier's own row phrases for F7–F10 and run one confirming round instead of asking: every finding is test-phrase coverage, the instruction text has been confirmed in all three rounds, and the fix is reversible.
**Driver:** evidence/REPORT.md round 3 (NEG-2, NEG-3: 141 passed with operative words inverted); orchestrator PROOF_GATE "Cap 3 reject cycles"; continuous-work "Reversible decisions are never asked".
**Alternatives considered:** ask the operator to accept with a residual — rejected, the fix is mechanical with exact phrases supplied; accept without the fix — rejected, AC-4's condition was invertible at all four sites.
**Evidence:** evidence/REPORT.md "What would make this pass"; verify-01/02-refuted.md.
**Supersedes:** none
**Artifacts touched:** test/test_selection_dependencies.py
