# Verifier report: issue #196, head e85d84f116c379cd485b22e63fba241eeb74c747 (PR #233)

Scope: `git diff origin/main...HEAD`. Whole-suite verdict: CI run 53227733905, read through the wrapper; no local
suite run. Every mutant was applied to one file, run against the paired tests only, and restored with
`git checkout -- <file>`; each capture ends with an empty `git diff --stat` of the mutated file.

## Results

| Id | Claim | Command (from the worktree) | Result | Capture |
|---|---|---|---|---|
| S1 | Whole suite green on the head | wrapper `get-run`, `get-jobs`, `get-logs 53227733905` | FAILED-TO-REFUTE: head_sha matches HEAD, conclusion success, 10/10 jobs success, 12174 passed, both installer-e2e legs 64 passed with the 4 KE rows | `full-suite.txt` |
| W1-M1 | AC-1.1, AC-2.4: the Kiro roots include `.kiro/steering` | drop `KIRO_STEERING_RELATIVE` from `carried_roots`; unit module, then the e2e file | FAILED-TO-REFUTE: 9 failed (KU1, KU2 x2, KU4 x5, KU7 kiro); KE2 failed, "missing .kiro/steering/..." | `mutant-W1-M1.txt` |
| W1-M2 | AC-1.2: R4 is `.kiro/hooks-bin/kiro_hooks.py` | `DISPATCHER_OF[kiro]` set to the Claude dispatcher; unit module | FAILED-TO-REFUTE: 10 failed, KU3 both cases ("a reason names .kiro/hooks-bin/kiro_hooks.py") | `mutant-W1-M2.txt` |
| W1-M3 | AC-1.3: the Kiro form needs no `.claude/` path | local-settings step no longer keyed on the client; unit module | FAILED-TO-REFUTE: 3 failed (KU6, KU2, KU7 kiro, each "worktree-install: .claude/settings.local.json ...") | `mutant-W1-M3.txt` |
| W1-M4 | AC-1.5, UB-3: `claude` is the default | `--client` default set to `kiro`; unit module | FAILED-TO-REFUTE: KU7[none] failed (exit 0, expected 1) | `mutant-W1-M4.txt` |
| W2-M1 | AC-2.1, AC-2.2: PREPARE runs the Kiro form | `--client kiro` dropped from PREPARE step 2 | FAILED-TO-REFUTE: KT5 "in order" and "no-commit runs the step" failed | `mutant-W2-M1.txt` |
| W2-M2 | AC-3.6: Step 7's row | the close-session block's Step 7 bullet deleted | FAILED-TO-REFUTE: KT1[block Step 7] failed | `mutant-W2-M2.txt` |
| W2-M3 | AC-6.5: Rule 8 names #195 alone | "the Kiro work session (#196) and" restored | FAILED-TO-REFUTE: TXT-9 and TXT-18 failed | `mutant-W2-M3.txt` |
| W2-M4 | AC-6.3: the descriptor's sentence | the added `description` sentence deleted | FAILED-TO-REFUTE: KT10[descriptor] failed | `mutant-W2-M4.txt` |
| W2-M5 | UB-1: every no-commit statement is keyed | "In a no-commit install," dropped from auto-work exit 1 | FAILED-TO-REFUTE: KT14 failed naming the sentence | `mutant-W2-M5.txt` |
| W2-M6 | AC-5.8: the `/goal` no-commit clause | the clause deleted from continue-work | FAILED-TO-REFUTE: KT11[continue-work] failed | `mutant-W2-M6.txt` |
| W2-M7 | UB-1, DL-005: the shipped descriptor keeps `\\.gitignore` | the entry deleted from `toolsSettings.write.allowedPaths` | FAILED-TO-REFUTE: KT12 failed | `mutant-W2-M7.txt` |
| W2-M8 | AC-2.7: MERGE_CLEANUP's removal not run | "is not run" changed to "is run" | FAILED-TO-REFUTE: KT6[MERGE_CLEANUP step 2] failed | `mutant-W2-M8.txt` |
| W2-M9 | AC-5.2: `required` stops before the push | PR step 3's `required` and `not-required` outcomes swapped; 8 text modules reading the Kiro orchestrator | **REFUTED (F1)**: 753 passed, 0 failed | `mutant-W2-M9.txt` |
| W2-M10 | AC-5.5: a failed run and an empty listing give their own rows | PR step 6's two blocked rows swapped; same 8 modules | **REFUTED (F2)**: 753 passed, 0 failed | `mutant-W2-M10.txt` |
| V1 | No vacuous or dodged test | Grep of the 5 test files for skip, xfail, importorskip, deselect, marks, assert-nothing | FAILED-TO-REFUTE: only `parametrize` and one `hypothesis.settings(max_examples=25)`; `test_no_kiro_file_names_the_step` removed per requirements § Superseded (DL-015); KT13 and KT14 are live guards (W2-M5) | this file |
| R1 | Red for the right reason | Grep of `evidence/red/wave-{1,2}.txt` for Import, ModuleNotFound, Name, Attribute, Syntax errors and collection errors | FAILED-TO-REFUTE: none; wave 1's 28 failures are `AssertionError` on exit status (argparse's 2, per tasks "Every wave"), wave 2's 53 are `AssertionError` on a missing passage or phrase | this file |
| C1 | Every changed line is exercised | CI coverage of `install_mode.py` against the diff's hunks | FAILED-TO-REFUTE: no changed executable line (constants, `_hidden_scripts`, `_runtime_roots`, `WorktreeRequest`, `worktree_request`, `carried_roots`, `_carried_sources`, `_command_worktree_install`, `_parser`) is in the missing list | `full-suite.txt` |
| D1 | The diff stays in design § Files | `git diff --name-only origin/main...HEAD`; Grep of `config/toolchain.json` | FAILED-TO-REFUTE: 7 product files, 5 test files, the map, the ledger and the spec directory; no toolchain key; nothing under `src/hooks/`, `clients/claude/`, `.github/workflows/`, not `prompts/setup-claude.txt` | this file |
| G1 | The restored tree is green | unit module, e2e file, 3 text modules | FAILED-TO-REFUTE: 27, 4 and 133 passed | `restored-green.txt` |

## Findings

- **F1, AC-5.2.** With PR step 3 reading "`required`: the push, then `create-pr`" and "`not-required`: no push and no
  pull request; the row `blocked: the target requires a disclosure`", every test passes. KT8
  (`test_a_kiro_no_commit_text_stops_before_the_push_without_a_disclosure`) checks that each phrase in
  `DISCLOSURE_PHRASES` appears somewhere in the section. It does not check that each disclosure answer is paired with
  its outcome, so the text can say to push to a target that requires a disclosure and still pass.
- **F2, AC-5.5.** With "Any other run that does not conclude with success: the row `blocked: no CI run on the head`"
  and "Only a second empty listing: the row `blocked: CI run <id> did not pass`", every test passes. KT9
  (`test_a_kiro_no_commit_text_awaits_every_run_of_the_head`) checks only that each phrase in `CI_WAIT_PHRASES`
  appears. It does not check which row goes with which condition.

Observation, not a finding: `prompts/setup-kiro.txt` 8A.5 item (5) and 9.4a still say "with full teardown" with no
no-commit key. The other AC-2.8 sites (the section, non-negotiable 5, the close-session block, § 8.29, 9.4c) state
the kept close-out. This is recorded as a design § Residuals line and as a findings-ledger row
("setup-kiro full teardown").

## Tree

At the start, `git status --porcelain` showed `?? .claude/specs/issue-196-kiro-no-commit-work/evidence/regress/`.
At the end it shows that entry plus `evidence/verify/`, which holds this report and its captures. Every mutated file
(`install_mode.py`, the orchestrator `.md` and `.json`, `auto-work.md`, `continue-work.md`, `close-session.md`,
`setup-kiro.txt`) is byte-identical to HEAD. Nothing was committed, pushed or stashed. The worktree's `tmp/` is
empty.

REFUTED F1 F2
