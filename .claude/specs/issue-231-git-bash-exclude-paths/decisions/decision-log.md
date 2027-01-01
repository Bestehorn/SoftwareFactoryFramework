# Decision Log

## DL-001 — 2027-01-01T13:40:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S: `exclude` gains an `--entries-file FILE` twin of its positional entries and refuses an entry that arrives as a Windows drive path; both setup prompts' Rule 8 state one rule — every `exclude` takes its entries from a file — replacing #194's "never from Git Bash" paragraph.
**Driver:** issue #231 AC-1 to AC-3, UB-1, UB-2 and its two open questions; `clients/common/docs/wrapper-text.md` § 4 (a phrase holding `/` goes to a file option under Git Bash, #187); `no-environment-vars.md` rule 1 (no `MSYS2_ARG_CONV_EXCL` prefix).
**Alternatives considered:** refusal alone — fails AC-1, the install cannot complete from Git Bash; `exclude` anchoring slash-less names itself — a second entry grammar beside the gitignore line both prompts share, the issue's tier-M case; a per-command `MSYS2_ARG_CONV_EXCL` prefix — forbidden; `//venv` — correct under Git Bash only, wrong from PowerShell.
**Evidence:** `src/payload/scripts/install_mode.py` `_entry_problem`, `add_excludes`; `prompts/setup-claude.txt` § Rule 8; `prompts/setup-kiro.txt` § Rule 8 (the Windows paragraph); msys2.org/docs/filesystem-paths/.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-002 — 2027-01-01T13:42:53Z — spec-author — phase:SPEC

**Decision:** change.md keeps the issue's AC-1 to AC-3, UB-1, UB-2, refines AC-1 into AC-1.1 (file channel), AC-1.2 (its refusals), AC-1.3 (Claude prompt), adds AC-4 for the Kiro work item, and leaves Kiro PART 13 item 14's text unchanged, the Rule 8 rule naming it. DL-001's timestamp 13:40:00Z was an estimate, written at 13:36Z.
**Driver:** issue #231 work items ("align the Kiro prompt's Rule 8 text from #194"); tier-S testability of the file channel.
**Alternatives considered:** editing Kiro item 14 as Claude's item 16 is edited — more text than the work item names, and `ITEM_14_TEXT` would change for no behaviour.
**Evidence:** `test/test_kiro_no_commit_texts.py` `ITEM_14_TEXT`, `REVIEWED_TEXTS`; `prompts/setup-kiro.txt` PART 13 item 14.
**Supersedes:** none
**Artifacts touched:** change.md, decisions/decision-log.md

## DL-003 — 2027-01-01T13:42:53Z — spec-author — phase:SPEC

**Decision:** Both channels or neither is a usage error (exit 2); an unreadable or empty FILE exits 1 naming it; FILE's lines decode as UTF-8 with `surrogateescape`, so an undecodable line meets `_entry_problem`'s existing refusal.
**Driver:** AC-1.2; the module's EXIT CODES (2 is argparse's usage exit, 1 an install-mode refusal).
**Alternatives considered:** strict decoding with its own refusal — a second refusal for one condition.
**Evidence:** `src/payload/scripts/install_mode.py` module docstring EXIT CODES, `_entry_problem`, `_parser`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-004 — 2027-01-01T13:42:53Z — spec-author — phase:SPEC

**Decision:** The E2E's positional `exclude /venv` row runs in repository B, and `is_drawable_entry` rejects a drive path.
**Driver:** A's `exclude_file_failures` asserts A's exact exclude bytes; `exclude_cases()` can draw `a:/b`, which AC-3 now refuses.
**Alternatives considered:** a third repository — more fixture for the same proof.
**Evidence:** `test/e2e_installer/e2e_install_mode.py` `exclude_file_failures`, `NoCommitSequence.on_b`; `src/payload/test/test_install_mode.py` `is_drawable_entry`, `ENTRY_TEXTS`; Git Bash run: `python -c ... /venv` printed `['C:/Program Files/Git/venv', '__pycache__/', '*.py[cod]', 'venv/']`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-005 — 2027-01-01T13:44:22Z — issue-work-orchestrator — phase:SPEC

**Decision:** `--entries-file` drops a leading byte-order mark (AC-1.1), and UB-1's "but a drive path" narrowing stands: `exclude` cannot tell a rewritten entry from a literal one, and AC-3 refuses the first.
**Driver:** the author's two open points; `clients/common/docs/wrapper-text.md` § 1 (the file options drop a byte-order mark); Kiro setup writes PowerShell, whose 5.1 `Set-Content -Encoding UTF8` writes one; issue #231 AC-3.
**Alternatives considered:** keep the mark — the first entry becomes `\ufeff/venv`, accepted and hiding nothing; ask the filer about UB-1 — a `C:/` line names no path git can match in a Windows tree, and setup never gives one.
**Evidence:** change.md AC-1.1, UB-1, § Tests AC-1.1 examples.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-006 — 2027-01-01T14:01:46Z — issue-work-orchestrator — phase:SPEC-REVIEW

**Decision:** Review 01 (0 A, 2 B, 4 C, 2 D): every finding applied as its proposed restatement, D1's cuts keeping change.md under its cap; review 02, the last of tier S, is a delta pass.
**Driver:** review/spec-review/iteration-01.md#B1, #B2, C1 to C4, D1, D2; `proportionality.md` (tier S: one combined pass, two iterations).
**Alternatives considered:** the author applies them — each edit is a word-for-word restatement the lane wrote.
**Evidence:** change.md AC-1.1, AC-3, AC-4, § Tests.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-007 — 2027-01-01T14:05:18Z — issue-work-orchestrator — phase:SPEC-REVIEW

**Decision:** change.md is approved; the one wave splits into three TEST tasks over disjoint files (the unit module; the three text modules; the two end-to-end modules), then two IMPL tasks (`install_mode.py`; the two prompts).
**Driver:** review/spec-review/iteration-02.md (Verdict READY); change.md § Files, § Tests; `parallel-by-default.md` (a wave's tasks own disjoint files).
**Alternatives considered:** one TEST task — the three test kinds share no file and run in separate suites.
**Evidence:** review/review-latest.md.
**Supersedes:** none
**Artifacts touched:** review/review-latest.md
