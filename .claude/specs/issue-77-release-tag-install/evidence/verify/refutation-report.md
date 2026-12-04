# Refutation report: issue #77 (tier S, one wave)

Subject: branch `issue-77-release-tag-install`, HEAD `74453dc`, base `05f5b92`. Every run:
`python scripts/run_tests.py test/test_release_install_instructions.py` from the worktree. Mutation by Edit or
`git restore --source=05f5b92 --worktree -- <files>`; restore by `git checkout -- <prose file>`. The dispatch asked
for this file only, so the captures are the results quoted here.

## Round 1 (44 rows, at 74453dc), condensed

S1 (whole suite) DEFERRED: branch not pushed, no CI run for 74453dc. Green at HEAD `44 passed`. Each wave's prose at
base and each half-fix was killed (`44 failed`, all `AssertionError`). Red reason, vacuity, marker reads, kiro.dev
facts, promotion path and the toolchain tests (`212 passed`): FAILED-TO-REFUTE. V1-V10 (still-wrong prose, one site
each) survived: REFUTED AC-1 AC-3 AC-4 AC-5.

## Delta verification (rework 1), condensed

65 rows. V1-V10 and the twins V5k, V9c, V10a were each killed on their own rows; at base `63 failed, 2 passed`, all
`AssertionError`. Three fresh edits survived (`65 passed` each): F1 (Kiro README first section: "with the **`@`
prefix** only ... A file-based prompt accepts no arguments"), F2 (PART 11 marker `<release tag> <pinned framework sha>
<YYYY-MM-DD>`), F3 (step 1, no `v*` tag: "pin the framework's HEAD and say so in the PR"). REFUTED AC-1 AC-3 AC-5.

## Delta verification (rework 2)

Subject: uncommitted rework 2 on 74453dc, 72 rows (24 absent, 48 present). The 7 new rows: absent step 1 `HEAD`;
absent Kiro README first section `prefix only`, `accepts no arguments`; present `MARKER_FIELDS`
(`<pinned framework sha> <YYYY-MM-DD> <release tag>`) at step 7, PART 11, PART 13; present Kiro README first section
`/prompt-name [arguments]`. `git diff --stat HEAD -- prompts clients README.md src` is empty. Each mutant was applied
alone, run, and restored before the next.

| Id | Mutant | Result | Run output (failing rows) |
|---|---|---|---|
| D0 | none | FAILED-TO-REFUTE | `72 passed in 7.44s` |
| F1 | rework-1 F1 wording, Kiro README first section | killed | `2 failed, 70 passed`: absent `accepts no arguments`, present `/prompt-name [arguments]` |
| F2a | step 7 marker `<release tag> <pinned framework sha> <YYYY-MM-DD>` | killed | `1 failed, 71 passed`: step 7 `MARKER_FIELDS` |
| F2b | the same, setup-claude PART 11 | killed | `1 failed, 71 passed`: PART 11 `MARKER_FIELDS` |
| F2c | the same, setup-kiro PART 13 | killed | `1 failed, 71 passed`: PART 13 `MARKER_FIELDS` |
| F3 | rework-1 F3 wording, step 1 | killed | `1 failed, 71 passed`: absent `HEAD` |
| E1 | step 2: "the one-line marker every update writes (`<release tag> <framework sha> <YYYY-MM-DD>`), by its first field" | **survived** | `72 passed in 5.78s` |
| E2 | step 1: "If the clone has no `origin`, stop and report that, installing nothing; if `origin` lists no `v*` tag, pin the newest commit of `origin/main` and say so in the PR." | **survived** | `72 passed in 8.07s` |
| VP | Kiro README first section: "invoked in `kiro-cli` chat with the `@` prefix only: `@auto-work`" (no bold) | killed | `2 failed, 70 passed`: absent `prefix only`, present `/prompt-name [arguments]` |
| Q5 | vacuity of the 7 new rows | FAILED-TO-REFUTE | Grep: `pytest.mark` only on the two `parametrize` lines; no skip, xfail, deselect or commented-out row. Each new row fails on a mutant above: `accepts no arguments` and `/prompt-name [arguments]` (F1), the three `MARKER_FIELDS` rows (F2a-c), `HEAD` (F3), `prefix only` (VP). F1 bolds `**`@` prefix**`, so `prefix only` cannot match F1; F1 dies on the other two rows |
| R3 | all 8 prose files at 05f5b92 | FAILED-TO-REFUTE | `68 failed, 4 passed`, 68 `AssertionError`, no load error. Red new rows: `HEAD`, the three `MARKER_FIELDS`, `/prompt-name [arguments]`. The 4 that pass are absent rows for phrases base never had: `newest local tag`, PART 13 `.claude/FRAMEWORK_COMMIT`, `prefix only`, `accepts no arguments`, as change.md's Tests line now states; each fails on V1, V3, VP, F1 |

F1, F2 (all three sites) and F3 are resolved: each fails on a new row.

### Findings (fresh edits that pass on still-wrong prose)

- **AC-2 (E1).** This is F2's root cause at the fourth site AC-2 names. Step 2's rows are `<release tag>` and
  `first field` only (`PRESENT_ROWS`). Step 2 writes `<framework sha>`, not `<pinned framework sha>`, so
  `MARKER_FIELDS` cannot match there, and no row pins step 2's field order. With the tag first and the first field
  read, step 2 compares the tag with the pinned commit, so it never finds the project current and never stops. That is
  the consequence DL-007 names for F2. AC-2 says: "Steps 2 and 7 SHALL give the marker's three-field form; step 2
  SHALL read the first field". One finite present row excludes E1, so it is not an open-ended paraphrase.
- **AC-1 (E2).** This is F3's root cause as rework 1 stated it: no row ties the stop to the no-tag condition. Rework 2
  bans the token `HEAD`. A no-tag branch that pins another target instead of stopping still passes, because
  ``no `origin` ``, ``no `v*` tag `` and `installing nothing` are all still present. AC-1 says: "IF … `origin` lists
  no `v*` tag, THEN step 1 SHALL stop the update and report that, installing nothing". One finite present row that
  ties the no-tag clause to the stop excludes E2, so it is not an open-ended paraphrase.
- Residual (not mutated, bound of two edits): no row names step 2's `STOP — no branch, no PR`, AC-2's THEN clause.
- AC-3, AC-4, AC-5, UB-1, UB-2: not refuted in this round.

### Tree restoration

S1 stays DEFERRED. The rework is uncommitted (` M test/test_release_install_instructions.py`), so no CI run exists
for this tree. After every mutant and after R3, `git checkout -- <prose file>` restored the prose, never the test
file. Every `git status --porcelain` listed only ` M .../change.md`, ` M .../decisions/decision-log.md`,
` M test/test_release_install_instructions.py`, `?? .../evidence/REPORT.md`, `?? .../evidence/green/rework-1.txt`,
`?? .../evidence/green/rework-2.txt` and `?? .../evidence/verify/`. No prose file was modified. This report is the
only file written, and `.kiro/` was not touched.

REFUTED AC-1 AC-2
