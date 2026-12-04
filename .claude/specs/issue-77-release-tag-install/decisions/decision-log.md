# Decision Log

## DL-001 — 2026-12-04T21:40Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S; the tag is the marker's third field (`<sha> <YYYY-MM-DD> <tag>`), and the newest release is the highest `v*` tag the framework's remote lists (`git ls-remote --tags origin "refs/tags/v*"`), not a local tag.
**Driver:** issue #77 "Open questions"; target projects have no `config/toolchain.json`; local tags may be stale or unpushed.
**Alternatives considered:** keep the tag only in `config/toolchain.json` `release_tag` (exists in this repository only); newest local tag (may name an unpushed tag).
**Evidence:** `test/test_toolchain_integrity.py` `pinned_commit` (reads `split()` field 0); `docs/reports/framework-self-update-2026-11-29.md` §5.1 step 2; `git ls-remote --tags origin "refs/tags/v*"` (2026-12-04: five annotated tags, newest v2026.11.26.1).
**Artifacts touched:** prompt.md, qa_log.md

## DL-002 — 2026-12-04T21:40Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The Kiro corrections cite kiro.dev: skills run as `/` plus the skill name and take `$ARGUMENTS` in the CLI only; Kiro CLI 3.1.0 and later fire a PostCompact (and PreCompact) hook.
**Driver:** issue #77 AC-5.
**Evidence:** kiro.dev/docs/skills ("Type `/` followed by the skill name"; "`$ARGUMENTS` and `${N}` placeholder substitution into the skill body is currently CLI-only"); kiro.dev/docs/cli/hooks (events Pre Compaction, Post Compaction; "In Kiro CLI 3.1.0 or later, the PostCompact trigger fires after a CLI V3 session compacts its conversation"), both fetched 2026-12-04.
**Artifacts touched:** none yet

## DL-003 — 2026-12-04T22:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** AC-5 covers the six sites carrying the two false Kiro claims (the issue's two plus `prompts/setup-kiro.txt` 8A.2 and its PART 8A.5 appendix entry, and the opening paragraphs of `clients/kiro/prompts/auto-work.md` and `close-session.md`); file-based prompts are corrected too: in Kiro CLI V3 they run as `/prompt-name [arguments]` and interpolate `$ARGUMENTS`.
**Driver:** spec-author report: the same sentences are copied there; fixing two of six copies leaves the contradiction the ask removes (#78 iteration-01 B1 precedent: second copies are in scope).
**Alternatives considered:** the issue's two sites only, the four copies as a ledger row — leaves shipped prose false.
**Evidence:** kiro.dev/docs/cli/chat/manage-prompts ("In V3, workspace, global, and MCP prompts appear in slash-command completion ... `/prompt-name [arguments]`"; "V3 file prompts can interpolate positional arguments with `${1}` through `${10}`, all arguments with `$ARGUMENTS`"; "Other CLI engines continue to support the `@prompt-name` form"), fetched 2026-12-04.
**Artifacts touched:** change.md

## DL-004 — 2026-12-04T22:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** An update against a framework clone with no `origin`, or whose `origin` lists no `v*` tag, stops and reports it, installing nothing.
**Driver:** AC-1 ("the framework's newest release tag"); a local tag may be unpushed (DL-001), so a fallback to it would install an unreleased state.
**Alternatives considered:** fall back to the newest local tag and say so in the PR.
**Evidence:** DL-001; `git ls-remote --tags origin "refs/tags/v*"` lists each annotated tag twice (the tag object, then `^{}` with the commit), so the spec skips `^{}` lines and pins with `rev-parse <tag>^{commit}`.
**Artifacts touched:** change.md

## DL-005 — 2026-12-04T22:30Z — issue-work-orchestrator — phase:SPEC-REVIEW

**Decision:** Apply iteration-01 B1, B2, C1-C4, D1: AC-5 adds `prompts/setup-kiro.txt` `### 8A.5` (seven sites in all); the tag fetch carries `--no-auto-gc`; the compaction-hook citation is kiro.dev/docs/hooks/types; the docstring names PostCompact as a hook `EVENTS` does not register.
**Driver:** review/spec-review-agent/iteration-01.md B1, B2, D1 (kiro.dev/docs/cli/hooks redirects to a page without the compaction hooks).
**Evidence:** kiro.dev/docs/hooks/types ("In Kiro CLI 3.1.0 or later, the `PostCompact` trigger fires after a CLI V3 session compacts its conversation"); `.claude/rules/keep-git-clean.md` "Pass `--no-auto-gc` on every fetch"; `src/hooks/kiro_hooks.py` `EVENTS`.
**Supersedes:** DL-002 (its kiro.dev/docs/cli/hooks citation only)
**Artifacts touched:** change.md, test/test_release_install_instructions.py

## DL-006 — 2026-12-04T23:25Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Proof rejected (cycle 1 of 3) before the push: reopen T1 to add rows that pin each true statement; the prose stays as committed in 74453dc.
**Driver:** evidence/verify/refutation-report.md REFUTED AC-1, AC-3, AC-4, AC-5 (V1-V10 survive the 44 rows: absent-phrase rows only).
**Alternatives considered:** push first and rework after CI — costs a second CI run, as issue #78 did.
**Evidence:** evidence/verify/refutation-report.md (V1-V10); the prose at 74453dc reviewed by the conductor against AC-1..AC-5.
**Artifacts touched:** test/test_release_install_instructions.py

## DL-007 — 2026-12-05T00:00Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Proof rejected (cycle 2 of 3): add rows for F1-F3 (step 1 names no `HEAD`; the three-field marker in order in both setup prompts and step 7; the Kiro README's prompt sentence keeps `/prompt-name [arguments]`); the prose stays as committed.
**Driver:** evidence/verify/refutation-report.md "Delta verification (rework 1)" F1-F3 (65 rows pass on each).
**Alternatives considered:** accept with F1-F3 as residuals — F2 would let a project never read as current again (AC-2's reader takes field 0).
**Evidence:** evidence/verify/refutation-report.md; evidence/green/rework-1.txt (65 passed).
**Artifacts touched:** test/test_release_install_instructions.py

## DL-008 — 2026-12-05T00:50Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Accept the proof at the 3-cycle cap: E1, E2 and step 2's stop clause are pinned by rows the conductor's mutant runs show failing; a reworded false sentence that no finite phrase list excludes is a residual (findings ledger), not a fourth cycle.
**Driver:** evidence/verify/refutation-report.md "Delta verification (rework 2)" E1, E2; `spec-phase-implement.md` "VERIFY — adversarial, bounded"; reversible (a later row can be added at any time).
**Alternatives considered:** the five-line question to the operator — its recommended answer is this one, and asking would hold a finished change on a formality.
**Evidence:** evidence/verify/rework-3-mutants.txt (E1: 1 failed; E2: 2 failed; stop clause: 1 failed; restored: True); evidence/green/rework-3.txt (76 passed).
**Artifacts touched:** test/test_release_install_instructions.py, evidence/REPORT.md, docs/findings-ledger.md
