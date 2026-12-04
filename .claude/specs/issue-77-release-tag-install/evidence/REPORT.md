# Evidence report — issue #77

Tier S, one wave (T1-T4) plus two reworks of T1 after the verifier's refutations (DL-006, DL-007), all before the single push. Rework 2 pinned the marker's field order in step 7 and both setup prompts, banned `HEAD` from step 1, and pinned the Kiro README's `/prompt-name [arguments]` (green/rework-2.txt, 72 passed).

| Criterion | Test (`test/test_release_install_instructions.py`) | Capture | Verdict |
|---|---|---|---|
| AC-1 update pins the newest release | `prompts/update.txt` Task step 1 and `## Deliverable` rows: `rev-parse HEAD`, `later HEAD`, `newer HEAD` absent; `ls-remote --tags origin`, `fetch origin tag`, `rev-parse "<tag>^{commit}"`, `archive <tag>`, ``no `v*` tag``, ``no `origin` `` present; rework: `installing nothing`, `--no-auto-gc` present, `newest local tag` absent | red/wave-1.txt, green/wave-1.txt, green/rework-1.txt | pass |
| AC-2 already current; three-field marker | step 2 `<release tag>`, `first field`; step 7 two-field form absent, `<release tag>` present | red/wave-1.txt, green/wave-1.txt | pass |
| AC-3 setup prompts pin and write the marker | both `## GLOBAL EXECUTION RULES`: `` `prompts/update.txt` step 1 ``; PART 11 / PART 13 before `### Verification checklist`: `FRAMEWORK_COMMIT`, `` `prompts/update.txt` step 7 ``; rework: `from that export`, `<release tag>`, `.claude/` vs `.kiro/FRAMEWORK_COMMIT` | red/wave-1.txt, green/wave-1.txt, green/rework-1.txt | pass |
| AC-4 README "For agents" | `## For agents`: `ls-remote --tags`, `never main`, `CLAUDE.md`, `.claude/`, the three prompt paths; rework: `not the target project` | red/wave-1.txt, green/wave-1.txt, green/rework-1.txt | pass |
| AC-5 Kiro texts (seven sites, DL-003, DL-005) | absent: the false `/name`, no-arguments and no-compaction-hook claims in `clients/kiro/README.md`, `src/hooks/kiro_hooks.py`, `prompts/setup-kiro.txt` 8A.2, 8A.5 and its appendix, the openings of `auto-work.md` and `close-session.md`; present: `.kiro/skills/`, `kiro.dev/docs/skills`, `PostCompact`; rework: ``runs as `/name` ``, ``takes `$ARGUMENTS` ``, `PostCompact` in 8A.2, `in V3`, `may take arguments`, `/prompt-name [arguments]`, `$ARGUMENTS`, `/name [arguments]` | red/wave-1.txt, green/wave-1.txt, green/rework-1.txt | pass |
| UB-1, UB-2 promotion and marker reader | `test/test_toolchain_integrity.py`, `test/test_toolchain_manifest.py`, unedited | green/wave-1-neighbours.txt (1612 passed) | pass |

Red for the right reason: `.claude/hooks/red_for_right_reason.py` on red/wave-1.txt (44 failed) said OK. The rework rows were written after the prose; their falsification is the verifier's V1-V10 mutant runs (verify/refutation-report.md).

Verifier: REFUTED AC-1, AC-3, AC-4, AC-5 on the first pass (V1-V10: ten still-wrong edits passed the 44 absent-heavy rows); REFUTED AC-1, AC-3, AC-5 after rework 1 (F1-F3 passed 65 rows); REFUTED AC-1, AC-2 after rework 2 (E1: step 2's marker order; E2: step 1's no-tag stop), "Delta verification (rework 2)". Rework 3 pinned both and step 2's stop clause; the conductor's mutant runs kill each (verify/rework-3-mutants.txt) and HEAD is green (green/rework-3.txt, 76 passed). The proof is accepted at the 3-cycle cap (DL-008); a paraphrase no phrase list excludes is a findings-ledger residual. Four absent rows guard still-wrong edits the base never had, so they are falsified by those edits rather than red at base (change.md Tests).

CI: the run on the pushed SHA (the only push of this batch) is named in the issue's closing comment, with the trunk run after the merge. Local checks: `run_checks.py --group lint --group types --group security`, 5 passed.

Diff: 8 product files (`prompts/update.txt`, both setup prompts, `README.md`, `clients/kiro/README.md`, `clients/kiro/prompts/{auto-work,close-session}.md`, the `src/hooks/kiro_hooks.py` docstring) and the new test module. No `config/toolchain.json` installed file.

Post-merge: tag the merge commit `v2026.12.04` (annotated, as the earlier releases) and push the tag.
