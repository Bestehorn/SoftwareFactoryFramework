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
