# Verifier report: issue #181, PR 200

## Round 1 (head 8b6f3b0)

1. Whole suite: `get-run 52439405270` `head_sha` 8b6f3b065f2b39a594bb6e961154e3c550c13367 (= HEAD = remote branch),
   success; `verify (tests)` 8103 + 1273 passed, 0 failed, 0 skipped. Affected `test_dispatcher.py`
   `test_hook_interpreter.py`: 32 passed.
2. Mutants: copies of `src/hooks`, one anchored edit of `hooks.py` each (matched once), run on `test_dispatcher.py`
   (26 rows); the control m00 failed 0. Failed rows per mutant:

| Criterion | Mutant (mutation): failed rows |
|---|---|
| AC-1.1 | m01 (`full=False`): 1; m02 (no `python` marker): 5; m03 (`_recorded_block` shared): 3 |
| AC-1.2 | m04 (writes `settings.no-commit.json`): 1; m05 (rewrites `README.md`): 1 |
| AC-2.1 | m06 (expects no `no_commit`): 3; m06b (absent settings.json registers): 3 |
| AC-2.2 | m07 (`_registration_line` ignores the file): 2 |
| AC-3.1 | m08 (no-commit hook steps aside): 1; m09 (argv strip deleted): 0, equivalent; m10 (entries doubled): 8; m11 (no-commit views only): 1; m12 ("by hand" line dropped): 1 |
| AC-3.2 | m13 (`doubled` raises no exit): 1; m14 (per-host selected): 3; m15 (self-test ignores `doubled`): 1; m27 (`_hook_interpreter_name` except removed): 0 |
| AC-4.1 | m16 (exit 0): 4; m17 (plain `--local`): 3; m17b (no path): 3; m17c (wrong local path): 1; m26 (no-interpreter report, no path): 1; m21b (any `hooks.py` text, DL-009): 2 |
| AC-4.2 | m18 (`python` host skips): 2 |
| UB-1 | m20 (unreadable shared routed local): 2; m20b (non-object): 2; m21 (older path): 2; m22 (per-host half dropped): 2; m28 (`_doubled_half` `LocalSettingsError` except removed): 0; m29 (`_hook_launches` guard removed): 0 |
| UB-2 | m23 (every launcher removed): 3; m24 (any `--no-commit` removed): 2; m25 (no-commit kept): 3 |
| Waves | W1 (`hooks.py` of b2c071c): 5; W2 (docs of a73e79f~1): 0 of 41 |

3. Vacuity: no skip, xfail, `pytest.mark`, deselect or commented-out test added; none deleted.
4. Red for the right reason: `red-wave-1.txt` 5 of 26 failed, each an `AssertionError`, no collection error; W1
   reproduced the same 5.
5. Coverage: three reachable changed branches ran in no test (m27-m29 also survived four other suites, 169/169):
   R1 AC-3.2 the `_hook_interpreter_name` except (both files, no interpreter); R2 UB-1 the `_doubled_half`
   `LocalSettingsError` except (D3, D4 "today"); R3 UB-1 the `_hook_launches` non-object guard (Error handling
   "raises nothing"). The other misses run in subprocess rows or are unreachable and serve no criterion.
6. Design: D1 (m09 equivalent, `main` reads only `argv[1]`), D2, D3, D4 met; D5 word for word, carries no criterion.

| Claim | Command | Result | Capture |
|---|---|---|---|
| Whole suite | `get-run`, `ci grep` 52439405270 | FAILED-TO-REFUTE | 1 |
| AC-1.1 AC-1.2 AC-2.1 AC-2.2 AC-3.1 AC-4.1 AC-4.2 UB-2 | mutants | FAILED-TO-REFUTE | 2 |
| AC-3.2 | m27 | REFUTED (R1) | 2, 5 |
| UB-1 | m28 m29 | REFUTED (R2, R3) | 2, 5 |
| Vacuity, red audit | scan, W1 | FAILED-TO-REFUTE | 3, 4 |

Tree restored: copies under `tmp/verify-181/` deleted, W2 restored with `git checkout HEAD --`.

REFUTED AC-3.2 UB-1

## Re-verification (6345f2c)

R.1 Whole suite and delta. `get-run 52444844920`: `head_sha` 6345f2ce429bbfbe0e386006e41d65fae08ca8db (= worktree
HEAD = `ls-remote` branch head), completed, success. `ci grep --job verify`: `verify (tests)` 8104 passed, 1273
passed, CHECK SUMMARY 2 passed 0 failed 0 skipped; lint, types, security 0 failed. `git diff --name-status 8b6f3b0
6345f2c`: the one code path is `M src/hooks/tests/test_dispatcher.py` (77 lines added, none removed). The other paths
are spec records: `decisions/decision-log.md` (DL-013 appended), and `evidence/` `ci-verdict.txt`,
`green-verify-fix.txt`, `mutants-r1-r3.txt`, `verifier-report.md` added. `hooks.py` and every other `src/` file are
unchanged.

R.2 Mutants: fresh copies of the worktree's `src/hooks` under `tmp/verify-181b/m/<id>/`, one anchored edit each
(matched once), run as `run_tests.py <copy>/hooks/tests/test_dispatcher.py` (27 rows). Each b/c variant keeps its
branch but changes the answer, so a row asserting only "no traceback" would let it survive.

| Id | Mutation | Result | Killed by |
|---|---|---|---|
| m00 | none | 27 passed | - |
| m27 | `_hook_interpreter_name` except removed | 1 failed, 26 passed | `InterpreterUnavailableError` out of `--check` |
| m27b | that except returns `SHARED_INTERPRETER` | 1 failed, 26 passed | the `<hook interpreter> ... registration --local` remedy |
| m28 | `_doubled_half` `LocalSettingsError` except removed | 1 failed, 26 passed | `LocalSettingsError` out of `--check` |
| m28b | that except returns `(True, "")` | 1 failed, 26 passed | `_assert_today_lines`: WARN where today PASSes |
| m28c | that except adds a "remove the framework entries from" line | 1 failed, 26 passed | `DOUBLED_REMEDY not in report` |
| m29 | `_hook_launches` non-object guard removed | 1 failed, 26 passed | `AttributeError` in `_shared_file_registers` |
| m29b | that guard returns a launcher launch | 1 failed, 26 passed | exit 0 (got 1: "2 framework entries") |

In every mutant, the one failure is `test_the_check_survives_what_it_cannot_resolve_or_read`. The copies are deleted.

R.3 Vacuity: the row and its three helpers hold no skip, xfail, `pytest.mark`, deselect or commented-out assertion.
The file's one hit is a comment in another test. The assertions pin D3 and D4, each with a value: with no
interpreter, both files register and the run exits 1, naming both files, both remedies, `<hook interpreter>` and the
resolver's error (D3 Both, DL-010). A committed install with an unreadable local file exits 1 naming that file, adds
no both-files line, and gives today's self-test marks for `python3` and `python` (D3 per-host drift, D4). A
non-object shared entry still registers and exits 0 (D3 current; Error handling).

| Claim | Command | Result | Capture |
|---|---|---|---|
| Whole suite | `get-run`, `ci grep` 52444844920 | FAILED-TO-REFUTE | R.1 |
| AC-3.2 (R1) | m27 m27b | FAILED-TO-REFUTE | R.2 |
| UB-1 (R2, R3) | m28 m28b m28c m29 m29b | FAILED-TO-REFUTE | R.2 |
| Delta test-only, no dodge | `git diff`, scan | FAILED-TO-REFUTE | R.1, R.3 |

Tree restored: no worktree file was mutated. Before this section was written, `git -C <worktree> status --porcelain`
listed only `evidence/ci-verdict.txt`.

VERIFIED
