# Verifier report: issue #194, PR 230, head a89a33f0b43810b34f7e2e995c7ea0b25c6f4fa5

Tree at start: clean but for the untracked `evidence/regress/`. Each mutant: one Edit in the worktree, the paired
tests, then `git checkout -- <file>`. After each, `git status --porcelain` printed only that untracked line and
`git diff --stat -- <file>` printed nothing. At the end, HEAD is a89a33f and `git diff`, `git diff --cached` and
`git stash list` are empty. Scratch under `tmp/verify-194/` was removed.

## 1. Whole-suite verdict

`python scripts/github_wrapper.py get-run 53134528370`: `head_sha` a89a33f0b438…, `status: completed`,
`conclusion: success`, PR 230. `get-jobs 53134528370`: all 10 jobs `success`. `get-logs`: verify (tests)
`12064 passed`; installer-e2e ubuntu and windows `e2e_kiro_no_commit.py ......` and `59 passed`. No skipped or
xfailed test. `git ls-remote` shows the branch at a89a33f.

## 2. Mutants (run with `python scripts/run_tests.py <paths>`; e2e with `--workers 1 … -o addopts=`)

| Id | Mutation | Result | Killed by |
|---|---|---|---|
| W2-M1 | `read_mode` fallback reads only `MARKER_RELATIVE` | 1 failed, 140 passed | UNIT-1 |
| W2-M2 | `MARKER_OF[kiro]` = `MARKER_RELATIVE` | unit 3 failed; e2e 3 failed | UNIT-3, -4, -6; E2E-2, -3, -4 |
| W2-M3 | `_refuse_tracked(relative=MARKER_RELATIVE)` | 1 failed | UNIT-4 |
| W2-M4 | marker entry `/.claude/FRAMEWORK_COMMIT` always | e2e 2 failed; unit 1 failed | E2E-2, E2E-4; UNIT-3 |
| W2-M5 | `_write` before `add_excludes` | 1 failed | `test_a_failed_exclude_leaves_the_written_file_absent[marker]` |
| W2-M6 | `--client` default `kiro` | 3 failed | three UB-4 rows |
| W2-M7 | `choices=CLIENTS` removed | 1 failed (`KeyError: 'codex'`) | UNIT-5 |
| W1-M1 | Rule 7's write-nothing clause reversed | 2 failed | TXT-3, TXT-18[Rule 7] |
| W1-M2 | R14 `skipped: #195` → `untracked only` | 2 failed | TXT-8[R14], TXT-18[Rule 8] |
| W1-M3 | search bullet loses `--no-exclude-standard` | texts 2 failed; e2e 2 failed | TXT-11, TXT-18; E2E-1, E2E-5 |
| W1-M4 | `/.kiro` entry bullet deleted | 2 failed | TXT-6, TXT-18 |
| W1-M5 | item 14 "prints nothing" → "prints only framework paths" | 2 failed | TXT-15, TXT-18[item 14] |
| W1-M6 | Part 6.2 "copy from" → "never copy from" | 1072 passed; 59 passed | SURVIVED |
| W1-M7 | Rule 6 "outside the target's" → "never outside the target's" | 1072 passed; 59 passed | SURVIVED |
| W1-M8 | PART 13 "the marker is written with" → "is never written with" | 127 passed | survives TXT-14; R24 still holds the step |
| W1-M9 | Summary `- Disclosure answer:` deleted | 1 failed | TXT-16 |
| W1-M10 | R19 → `skipped: #196` | 2 failed | TXT-8[R19], TXT-18 |
| W1-M11 | Rule 6 heading reworded | 1 failed | TXT-1 (UB-3) |

Both survivors edit sections whose pins test phrase presence only (`_sentence_holding`, `_missing`, no `_affirms`).
DL-017's full-text pin TXT-18 covers only Rule 7, Rule 8 and item 14. W1-M8 is no refutation: R24 of Rule 8 holds
the same command, and Rule 8 governs every Part in the no-commit mode.

Green after the restores: texts plus unit `192 passed`; `e2e_kiro_no_commit.py` `6 passed`.

## 3. Vacuity scan

None of the three test files has a skip, xfail, importorskip or deselect mark, or any `pytest.mark` other than
`parametrize`. None has a commented-out test or a row that asserts nothing. The guards that pass on trunk are
intended: UNIT-2, UNIT-5, TXT-17, E2E-1, E2E-5 and E2E-6. UNIT-5 kills W2-M7, and E2E-1 and E2E-5 kill W1-M3.
E2E-5's layout half checks only files its fixture copied; AC-4.1 is held by TXT-8 R2 and R18 to R22 (W1-M10).

## 4. Red for the right reason

`evidence/red/wave-1.txt`: 47 failed (TXT-1 to TXT-16 and TXT-18). Each failure is an `AssertionError`, either a gap
report or `Cut.apply`'s "`### Rule 7:` occurs 0 times, expected exactly once". TXT-17 passed, and there was no
import or collection error. `evidence/red/wave-2.txt`:
- UNIT-1 failed with `not-installed` where `committed` was expected.
- UNIT-3 and UNIT-4 failed with exit 2, "unrecognized arguments: --client kiro".
- UNIT-6 failed on the `hasattr` assert `defines no MARKER_OF`.
- TXT-19 failed because the map bullet lacks 4 phrases.
- E2E-2, E2E-3 and E2E-4 failed with the marker exiting 2 and the exclude file lacking `/.kiro/FRAMEWORK_COMMIT`.

All of them are assertions.

## 5. Criteria

| Claim | Evidence | Result |
|---|---|---|
| AC-1.1 staging directory outside the target | W1-M7 survives | REFUTED |
| AC-1.1 question, write nothing first; AC-1.2, AC-1.3 | W1-M1, TXT-18 pins Rule 7 | FAILED-TO-REFUTE |
| AC-1.4, AC-1.5, AC-6.1, AC-6.2 | TXT-5 (`_affirms`), TXT-10, TXT-16 (W1-M9), E2E-6 | FAILED-TO-REFUTE |
| AC-2.1 to AC-2.6, AC-2.8, AC-2.9 | W1-M2, M4, M5, M10; E2E-1, E2E-2 | FAILED-TO-REFUTE |
| AC-2.7 Part 6.2 copies the mode script in both modes | W1-M6 survives | REFUTED |
| AC-3.1 | W2-M2 to M5; R24 is pinned by TXT-8 and TXT-18 | FAILED-TO-REFUTE |
| AC-4.1, AC-4.2, AC-5.1 | W1-M10, W1-M3, W1-M4, W2-M4 | FAILED-TO-REFUTE |
| UB-1 | TXT-17 guard, Part 2.3, 8.37 and 9.4 kept | FAILED-TO-REFUTE |
| UB-2, UB-3, UB-4 | W2-M1, W1-M11, W2-M6 | FAILED-TO-REFUTE |
| UB-5 | `git diff --stat origin/main...HEAD` names no setup-claude, pre-push, setup_hooks, run_checks or run_tests file | FAILED-TO-REFUTE |

Coverage of the diff: every changed line of `install_mode.py` runs under UNIT-1 to UNIT-6 or the UB-4 rows. Every new
text of `setup-kiro.txt` has a TXT row. The map and README lines serve D8, which has no criterion.

## Refutations

- **AC-1.1**: edit `prompts/setup-kiro.txt` Rule 6, "only the operator can write, outside the target's working
  tree" → "only the operator can write, never outside the target's working tree". Run
  `python scripts/run_tests.py test/test_kiro_no_commit_texts.py test/test_install_mode_texts.py
  test/test_framework_update_check_texts.py` → `117 passed`; the whole wave 1 command → `1072 passed`, e2e
  `59 passed`. TXT-1 checks phrase presence only (`_sentence_holding`).
- **AC-2.7**: edit Part 6.2, "- `scripts/install_mode.py`: copy from" → "- `scripts/install_mode.py`: never copy
  from". Run `python scripts/run_tests.py test/test_kiro_no_commit_texts.py test/test_install_mode_texts.py
  test/test_framework_install_layout.py test/test_release_install_instructions.py` → `176 passed`; the whole wave 1
  command → `1072 passed`, e2e `59 passed`. The committed install's copy (DL-008) is gone; TXT-13 checks phrase
  presence only (`_missing`). R13 still covers the no-commit half.

Verdict: REFUTED (AC-1.1, AC-2.7)

## Re-check at cc99e45

DL-023 pins Rule 6's staging paragraph and Part 6.2's mode-script bullet in TXT-18. Each row: one Edit of the
prompt, `python scripts/run_tests.py test/test_kiro_no_commit_texts.py`, `git checkout -- prompts/setup-kiro.txt`.

| Id | Mutation | Result |
|---|---|---|
| R-M6 | W1-M6 ("never copy from") | 1 failed: TXT-18[Part 6.2 mode-script bullet] |
| R-M7 | W1-M7 ("never outside") | 1 failed: TXT-18[Rule 6 staging paragraph] |
| R-M12 | "a new directory created" → "an existing directory reused" | 1 failed: TXT-18[Rule 6] |
| R-M13 | "…git directory, or inside the target where that is simpler" | 1 failed: TXT-18[Rule 6] |
| R-M14 | "in every install but a committed one" | 1 failed: TXT-18[Part 6.2] |
| R-M15 | the bullet gains "A committed install skips this copy." | 1 failed: TXT-18[Part 6.2] |
| P1 | a new Part 6.2 bullet: "A committed install skips the … copy above." | 53 passed |
| P2 | a new Rule 6 paragraph: "create `<staging>` inside" the target's `tmp/` | 53 passed |

P1 and P2 add an instruction outside both pinned texts instead of rewording them. Only a whole-section pin catches
that, and both sections hold other issues' text, so they refute neither claim. DL-023 swaps the labels W1-M6 and
W1-M7. After each row `git diff -- prompts/setup-kiro.txt` is empty; the test module's `split(sep=…)` edit and
`review/*/diff-iteration-01.md` are another session's files.

Verdict: VERIFIED
