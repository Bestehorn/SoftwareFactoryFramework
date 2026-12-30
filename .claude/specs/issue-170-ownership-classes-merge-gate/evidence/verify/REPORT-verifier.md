# Adversarial verification: issue 170, head a8f6016

Worktree `.claude/worktrees/issue-170`, branch `issue-170-ownership-classes-merge-gate`, base origin/main fcbda63. Every
capture here was regenerated; no prior `evidence/` was trusted. Tests ran through `python scripts/run_tests.py
--workers 1`. Each mutation was made with Edit and reverted with `git checkout -- <file>`; `git status --porcelain --
src` was empty after every revert.

## Step 1: whole suite

| Claim | Command | Result | Capture |
|---|---|---|---|
| CI green on a8f6016 | `github_wrapper.py ci runs --sha a8f6016...`, `--branch` | NOT ESTABLISHED: `{"runs": [], "cut": null}`; the branch is not on the remote (push control). A local full suite is barred by the launcher; the verdict is owed by CI | full-suite.txt |

## Step 2: one or more mutants per wave (paired tests)

| Id | Claim | Mutation | Result |
|---|---|---|---|
| W1-A | AC-8.2 | judge `ctx.project_dir`, not the target's worktree | KILLED (7 failed) |
| W1-B | DL-029 lazy branch read | branch read before `lock_class` | SURVIVED (79 passed), equivalent: O-1 |
| W1-C/D | AC-4.1 | own clause dropped (text); dropped = copy minus target (settings) | KILLED (6; 4) |
| W1-E | AC-3.2 | `merge_file` operands swapped | KILLED (1) |
| W1-F | AC-8.5 | every recorded class refused | KILLED (5) |
| W1-G | AC-8.3 | detached HEAD allowed | KILLED (25) |
| W2-A/B | AC-1.5, AC-1.2 | unknown class accepted; row class dropped | KILLED (1; 1) |
| W3-A..D | AC-5.2, 5.1, 5.4, UB-6 | project planned managed; seeded overwritten; blank reason accepted; verify checks seeded | KILLED (35; 1; 1; 1) |
| W4-A..C | AC-6.1/6.2, 1.2, 7.2/7.3 | backup numbers as text; project dropped from lock; overlays ignored | KILLED (2; 1; 2) |
| W5-A..D | AC-3.3, 3.3, 4.1, 4.3 | unrecorded base merged; conflict unreported; own ignored; stale entries kept | KILLED (1 each) |

Captures: `mutant-wave-<1a..5d>-*.txt`. O-1: DL-029 records "every input gets the same decision"; `branch_of` errors
fail open either way, so the eager read changes no decision. No criterion states the laziness. FAILED-TO-REFUTE.

## Step 3: vacuity

FAILED-TO-REFUTE. The diff adds no skip, xfail, skipif, importorskip, deselect, commented-out test or `assert True`;
the two removed asserts are the dispatcher pins the design's "Pins that change" replaces. The tests with no assert of
their own delegate to asserting helpers (`_present_in_order`, `row.check`). The oracles are literal grids (planning),
`FormatOracle` (an independent restatement of D4), and `hooks.registration_block()` as the design names it.

## Step 4: red for the right reason

FAILED-TO-REFUTE. red/wave-1 (39), wave-1-hooks (79: 77 on the gate-existence assertion, 2 dispatcher pins), wave-2
(17), wave-3 (335), wave-4 (4), wave-5 (12): every failure is an AssertionError; none is a load or collection error.

## Step 5: coverage of the change

| Claim | Command | Result | Capture |
|---|---|---|---|
| Paired suites green, restored tree | `run_tests.py --workers 1 --coverage` on the 13 installer files, the gate, contract and entries tests | 532 passed, exit 0 | green-after-restore-coverage.txt |
| Every added line executed | coverage JSON intersected with `git diff -U0 origin/main...HEAD` | 61 added executable lines unexecuted in process | same |
| Child runs or e2e pin them | 29 mutants of those lines at once; affected files, then `test/e2e_installer` | ALL SURVIVED: 735 passed; 14 passed | coverage-unexercised-mutants.txt |

| Id | Criterion | Unexercised behaviour (surviving mutants) | Result |
|---|---|---|---|
| F-1 | AC-8.5 | a write call naming no target, or whose `tool_input` is no object, allowed (`_target`, `run`; G1 refuses it); fail open for a `.git` with no git dir (G2) and a reftable name that is not UTF-8 (G3) | REFUTED |
| F-2 | AC-4.2 "a missing structured file counts as a copy that holds no entry" | `commands.project_copy` giving None (K1 gives `b""`, so a missing `.claude/settings.json` reads as unparseable); only `structured.union(copy=None)` is tested | REFUTED |
| F-3 | AC-4.2 "cannot be parsed ... leave byte-for-byte" | `UNPARSABLE_COPIES` holds "not JSON" and "not a JSON object" only. S1 decodes a non-UTF-8 copy with replacement (apply would rewrite it); S2, S3, S4, S6 drop the settings shape checks | REFUTED |
| F-4 | AC-7.1 "hold the data its kind needs" | overlay path not a string, refused path, member not a string, not UTF-8, empty, multi-line `line`, bad parameter name (O1..O7) | REFUTED |
| F-5 | design D1 "Rules" | lock refusals: `classes`/`reasons` not an object, `overlays` not a list, malformed `framework_entries`, blank reason, entries key that is a `files` key, of no structured path, of a wrong class, identity length (L1..L8) | REFUTED |
| F-6 | design D3 "Reading", DL-029 | structured item not an object, prefix row onto a structured target, source not a file or of a refused kind, unparseable target source as exit 22 (Y1, Y2, R1, R2, S5) | REFUTED |

Unexecuted, serving no criterion (not refuted): `ProjectRule.locked`/`added` (its `keeps` is always true, so
`planned_locked` returns first); `rule_of` and `structured_category` unknown-word raises; `structured.format_of` for an
unknown path; the gate's tool-not-in-`TOOLS` allow (the dispatcher runs a gate only for its `TOOLS`);
`merged_content` for a vanished copy (AC-3.4 plans a missing merged file as AC-2.1); `overlays._check_shapes`
(`read_lock` refuses first); the `OSError` reports of `newest_backup`, `project_copy` and `merge_file`.

## Other criteria

| Claim | Evidence | Result |
|---|---|---|
| AC-9.1 | green/wave-4.txt: `memory_compile.py search update paths gate` prints the 2026-12-30 row, `promoted #170` | FAILED-TO-REFUTE |
| UB-5 | `git diff --stat origin/main...HEAD -- .claude/hooks/gate_toolchain_paths.py test/test_gate_toolchain_paths.py` is empty | FAILED-TO-REFUTE |
| UB-8 | `test_merge_file_clean_and_conflict` asserts the isolation prefix of every `merge-file` call | FAILED-TO-REFUTE |
| UB-1, 2, 3, 4, 6, 7, 9 | the paired suites (532 passed) and the mutants above | FAILED-TO-REFUTE |
| UB-10 | the rest of `src/hooks/tests/` and `test/test_gate_toolchain_paths.py` were not run here | NOT ESTABLISHED: owed by CI |

## End-to-end (run last)

| Claim | Command | Result | Capture |
|---|---|---|---|
| AC-10.x, UB-10 e2e | `run_tests.py --workers 1 test/e2e_installer -o addopts=` on the restored tree | 14 passed, exit 0, first run (`test_repositories_in_tmp_checkout_unchanged` included; no re-run needed) | e2e.txt |

## Tree

Restored. `git status --porcelain -- src` is empty after the last revert and before the e2e run. The untracked files are
this directory and the review lanes' `verify-01.md` files. `docs/findings-ledger.md` holds two new rows that a review
lane added (security V1-C1 and a promotion residual); this verifier wrote none. `tmp/verify-*`, `tmp/verify_*.py` and
`.coverage` were deleted; `tmp/` holds only the orchestrator's two briefs. No stash entry exists.

REFUTED F-1 F-2 F-3 F-4 F-5 F-6
