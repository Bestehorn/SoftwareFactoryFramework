# Decision Log

## DL-001 — 2026-12-29T00:50:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S: a prompt-text port inside one agent file plus one new test module.
**Driver:** Issue #184 body `Tier: S — prompt-text change in one agent file, no new interface`; `proportionality.md` tier S row.
**Alternatives considered:** M — rejected, no design choice across components.
**Evidence:** issue #184 body; `clients/kiro/agents/issue-intake-agent.json` member `prompt`, heading `# Scope Indicator Classification`
**Supersedes:** none
**Artifacts touched:** change.md

## DL-002 — 2026-12-29T00:50:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Port the tier handling only; the rest of the 2026-09-30 intake revision stays out (open question 1).
**Driver:** The ask names "the tier section"; `proportionality.md` scope freeze — the ask decides, never the analysis.
**Alternatives considered:** full parity with the Claude twin — rejected, a larger ask than the operator's.
**Evidence:** issue #184 `## Ask` quote; `git show --stat d2fe664`
**Supersedes:** none
**Artifacts touched:** change.md `## Residuals`

## DL-003 — 2026-12-29T00:50:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Land independently of #135 (open question 2); the renderer then starts from twins that agree on the tier.
**Driver:** #135 is open with no branch of this run touching it; nothing in #184 depends on it.
**Alternatives considered:** wait for #135 — rejected, it leaves the drift in place for an unbounded time.
**Evidence:** issue #184 `## Open questions`; issue #135 state open
**Supersedes:** none
**Artifacts touched:** change.md

## DL-004 — 2026-12-29T00:50:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The AC-4 test is a new module `test/test_intake_tier_twins.py`, and the `prompt` edit re-encodes only that member.
**Driver:** The two pinning modules belong to issues #93 and #78; UB-1 requires every other member unchanged.
**Alternatives considered:** rows in `test_framework_update_issue_texts.py` — rejected, its docstring scopes it to #93; a whole-file `json.dump` — rejected, it rewrites the PowerShell-style `"name":  ` spacing of every member.
**Evidence:** `test/test_framework_update_issue_texts.py` module docstring; `clients/kiro/agents/issue-intake-agent.json` first line `"name":  "issue-intake-agent"`
**Supersedes:** none
**Artifacts touched:** change.md `## Tasks`

## DL-005 — 2026-12-29T00:50:03Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Apply review iteration 01: B1 (the test also rejects `scope indicator` and requires `tier` in three sections), B2 (an encoding test plus a captured decoded-prompt diff against origin/main), C1 (the legend label rule) and D1 (AC-4 names the AC-2 condition).
**Driver:** review/iteration-01.md B1, B2, C1, D1.
**Alternatives considered:** a permanent test comparing the prompt with git history for B2 — rejected, after the merge it compares the file with itself.
**Evidence:** review/iteration-01.md; change.md `## Tests`
**Supersedes:** none
**Artifacts touched:** change.md

## DL-006 — 2026-12-29T00:55:48Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Apply review iteration 02 (A1: `tier` matched case ignored; C1: the prompt diff is quoted in REPORT.md) and approve as reviewed at the tier-S cap of two iterations.
**Driver:** review/iteration-02.md A1, C1; `proportionality.md` tier S, max 2 iterations.
**Alternatives considered:** a third review pass — rejected, the cap is two and both findings are one-phrase restatements.
**Evidence:** review/iteration-02.md; change.md `## Tests`
**Supersedes:** none
**Artifacts touched:** change.md
