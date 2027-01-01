# Test architect — design review, iteration 02 (delta 01305d8..1def9d2)

No new finding. The delta adds no acceptance-criterion id and removes no test. Every criterion keeps a test that can
fail, and the red-first order of the TEST tasks is fixed in the design.

## Iteration-01 findings

- B1 — CLOSED. The TXT-18 row now reads `test_rules_7_8_and_item_14_keep_their_reviewed_text` with criteria AC-1.1 to
  AC-1.3, AC-2.6 and AC-2.9. Its oracle compares the folded cuts of Rule 7, Rule 8 (prose, R1 to R27, fenced blocks)
  and PART 13 item 14 with `RULE_7_TEXT` (D4), `RULE_8_TEXT` (D5) and `ITEM_14_TEXT` (D7). So a branch cell of R5,
  R6, R11 or R23 that says the files are written fails, and so does an R25 or item 14 that checks a tracked file or a
  commit. P-2.6 and P-2.9 cite TXT-18. The precedent exists: `test/test_install_mode_texts.py`
  `test_rules_6_and_7_keep_their_reviewed_text` and `_first_differing_sentences`. Its `_folded` folds whitespace
  only, which is the design's "folded text" as opposed to the phrase tests' "folded plain text". DL-017 records the
  choice.
- C1 — CLOSED. E2E step 5 now builds both steering files from `prompts/setup-kiro.txt`, using the cuts of TXT-11,
  TXT-12 and TXT-17, and reads the prompt with `Path.read_text`. So E2E-5's front-matter, `inclusion: always` and
  `git grep --untracked --no-exclude-standard` assertions fail when the prompt's text lacks them. The parse check of
  the hook and the two settings files, all written from module literals, is dropped.
- C2 — CLOSED. P-1.4 names the rules each one-message sentence names. The three sentences of D3, D4 and D5 match it.
- C3 — CLOSED. After the Unit rows, the design marks UNIT-2, UNIT-5 and TXT-17 as guards. Each is paired in a TEST
  task with a test that is red today:
  - UNIT-1 is red because `read_mode` checks only `MARKER_RELATIVE`, the Claude marker, in `src/payload/scripts/install_mode.py` `read_mode`.
  - UNIT-3 is red because `marker` has no `--client` option.
  - TXT-1 is red because the staging sentence of D3 is new.

## Delta fix sites checked for test impact

- The opening sentence of Rule 8 changed ("every `install_mode.py` command setup runs under this rule"). So did the
  pre-push coverage paragraph, the disclosure-record clause ("where Rule 7 runs none, before any other write"), the
  search bullet (a framework path, never `.` or `credentials/`) and the Summary's `unasked`. All of these sit inside
  TXT-18's pinned Rule 8 and Summary cuts or TXT-16's cut. The phrases that TXT-10 and TXT-11 require are still in
  the new text. The new paragraph after the table is not a table row, so TXT-7's row parse does not see it.
- D2 removes the script's `MARKER_ENTRY`. No test imports it:
  - `src/payload/test/test_install_mode.py`, `test/e2e_installer/e2e_install_mode.py` and `test/test_git_hooks.py`
    each define their own constant.
  - So the UB-4 pin `test_marker_writes_its_line_after_its_entry` is unaffected.
- E2E-2's oracle now resolves `check-ignore`'s source against T's root before it compares. This makes the oracle
  stricter and weakens nothing.
- E2E-5 no longer asserts the hook file or the settings files. AC-4.1 keeps TXT-8 (R2, R20, R22) and TXT-18 for
  those paths, plus E2E-5 for every copied path and E2E-2 for the exclusion of every written path.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | TXT-1, TXT-2, TXT-3, TXT-18 | COVERED |
| AC-1.2 | TXT-3, TXT-18, E2E-6 | COVERED |
| AC-1.3 | TXT-4, TXT-18 | COVERED |
| AC-1.4 | TXT-5 | COVERED |
| AC-1.5 | TXT-16 | COVERED |
| AC-2.1 | E2E-1, TXT-15 | COVERED |
| AC-2.2 | TXT-6, E2E-2 | COVERED |
| AC-2.3 | TXT-6 | COVERED |
| AC-2.4 | TXT-7, TXT-8 | COVERED |
| AC-2.5 | TXT-8 (R1), TXT-15 | COVERED |
| AC-2.6 | TXT-8 (R5, R6, R9, R11, R23), TXT-18 | COVERED |
| AC-2.7 | TXT-12, TXT-13, E2E-6 | COVERED |
| AC-2.8 | TXT-7, TXT-8 (R14, R16, R17, R27) | COVERED |
| AC-2.9 | TXT-9, TXT-15, TXT-16, TXT-18 | COVERED |
| AC-3.1 | UNIT-3, UNIT-4, TXT-8 (R24), TXT-14, E2E-3 | COVERED |
| AC-4.1 | TXT-8 (R2, R18 to R22), E2E-5 | COVERED |
| AC-4.2 | TXT-11, E2E-5 (steering built from the prompt) | COVERED |
| AC-5.1 | TXT-6, E2E-4 | COVERED |
| AC-6.1 | TXT-10 | COVERED |
| AC-6.2 | TXT-10, TXT-16, E2E-6 | COVERED |
| UB-1 | TXT-13, TXT-17; existing `test/test_git_hooks_texts.py`, `test/test_setup_prompts_gitignore.py`, `test/test_framework_install_layout.py` | COVERED |
| UB-2 | UNIT-1, UNIT-2, TXT-4; existing `test_the_setup_prompts_ask_the_mode_once` (`SKIP_CONDITION`) | COVERED |
| UB-3 | existing `test_the_setup_prompts_ask_the_mode_once` (`RULE_6_KIRO`), TXT-1 | COVERED |
| UB-4 | existing `test_get_prints_not_installed_without_a_record_or_a_marker`, `test_get_prints_committed_for_a_marker_and_no_record`, `test_marker_writes_its_line_after_its_entry`, `test/test_install_mode_texts.py` | COVERED |
| UB-5 | existing `test/test_git_hooks.py`, `src/payload/test/test_setup_hooks.py`, `test_run_checks.py`, `test_run_tests.py` | COVERED |

Verdict: CLEAN (0 A, 0 B); TEST-READY (25 COVERED, 0 GAP)
