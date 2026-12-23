# Adversarial re-verification 2 — issue #92, PR 152, after proof-gate rework 1

Tree under test: `fa8e07fc9deb5388f86a20cebdacfaa154f7bb09` (`fa8e07f` on `a048f2f`), the worktree HEAD and the  # pragma: allowlist secret
CI run's `head_sha`. Scope: the rework. Every mutation ran in a private clone of that SHA (`tmp/issue92-verify2-tree` of the
main checkout). Its `git ls-files -s` was byte-identical to the worktree's; it was deleted afterwards.

## Results

| Id | Claim | Command | Result | Capture |
|---|---|---|---|---|
| V1 | The whole suite is green on the pushed SHA | wrapper `ci runs --sha`, `wait-run`, `get-run`, `get-jobs`, `ci grep`, run 51454775637 | FAILED-TO-REFUTE: `success`, 7 of 7 jobs `success`, `6611 passed`, `CHECK SUMMARY - 7 passed, 0 failed, 0 skipped` | full-suite-2.txt |
| V2 | R1 is exercised (git cannot start, cannot execute, or times out) | CI term-missing; mutants R1-a, R1-b, R1-c | FAILED-TO-REFUTE: 730-731 left the missed list; 3 of 3 killed | full-suite-2.txt, mutant-rework-1.txt |
| V3 | R2 is exercised (a short batch; cat-file cannot run) | CI term-missing; mutants R2-a, R2-b | FAILED-TO-REFUTE: 822 and 877-878 left the list; 2 of 2 killed | same |
| V4 | R3 is exercised (malformed cache entries miss) | CI term-missing; mutants R3-a, R3-b, R3-c, R3-c2, R3-d | FAILED-TO-REFUTE: 1042, 1044, 1046 and 1078-1079 left the list; 5 of 5 killed | same |
| V5 | R4 is exercised (an unreadable sign of life counts as absent) | CI term-missing; mutants R4-a, R4-b, R4-c | FAILED-TO-REFUTE: 1195-1196, 1202 and 1205-1206 left the list; 3 of 3 killed | same |
| V6 | R5 is exercised (the singleton log line; an unknown verdict) | CI term-missing; mutants R5-a, R5-b | FAILED-TO-REFUTE: `gate_reinject.py 87 0 100%` (was `225-233`), 1373 left the list; 2 of 2 killed | same |
| V7 | W1-10 (`BLOCKED_PATH_LIMIT = 1`) is killed | `run_tests.py src/hooks/tests/test_framework_follow.py -k <the rework rows>` | FAILED-TO-REFUTE: killed, `assert 1 == 10` | mutant-rework-1.txt |
| V8 | The SV1-1 rows kill a diff argv without `--` | the same command, `"--"` removed in `_changed_touched_paths` | FAILED-TO-REFUTE: 3 of 3 rows fail | mutant-rework-1.txt |
| V9 | The renames changed no assertion | `git show fa8e07f --unified=0 -- src/hooks/tests/`, removed lines | FAILED-TO-REFUTE | none |
| V10 | No vacuous or dodged test | Grep of `test_framework_follow*.py`; `git diff --name-only a048f2f fa8e07f` | FAILED-TO-REFUTE | none |
| V11 | The SV1-1 red capture fails for the right reason | V8 regenerates it; Read of `evidence/red/verify-rework-1.txt` | FAILED-TO-REFUTE | mutant-rework-1.txt |
| V12 | Every changed line of the rework is exercised | CI term-missing, hooklib 465, 634, 636, 1136 | FAILED-TO-REFUTE: none is on the missed list | full-suite-2.txt |

## The mutants and the rows they failed

The selection was the 30 rework rows: the 7 new tests plus `test_blocked_names_each_changed_touched_path`. The baseline
gave `30 passed` before the mutants and `30 passed` after them, and every mutant run recorded `restored=True`.

- R1-a: `_git_bytes` catches `SubprocessError` only. Failed: `[git-not-found]`, `[git-cannot-execute]` and
  `[cat-file-cannot-run]`. R1-b: it catches `OSError` only. Failed: `[git-times-out]`. R1-c: `from None`. Failed: 3
  rows, `assert <class 'NoneType'> is <class 'FileNotFoundError'>` and its two siblings.
- R2-a: line 822 raises instead of stopping. Failed: all 3 short-batch rows. R2-b: lines 877-878 re-raise. Failed:
  `[cat-file-cannot-run]`.
- R3-a: line 1042 becomes `pass`. Failed: `[seven-fields]` (`assert 3 > 3`, a cache hit) and `[five-fields]`
  (`KeyError: 'local_tag'`). R3-b: line 1044 becomes `pass`. Failed: `[ref-not-a-string]`. R3-c: line 1046 becomes
  `pass`. Failed: `[contract-change-a-number]` and `[contract-change-a-string]`. R3-c2: `isinstance(..., (bool, int))`.
  Failed: `[contract-change-a-number]`, so that row pins the exact type. R3-d: a cache file that is not JSON re-raises.
  Failed: `[not-json]`.
- R4-a: an unreadable mtime counts as now. Failed: `[resume-state-mtime-unreadable]`, `assert ('feed5678',) == ()`.
  R4-b: an absent or non-string heartbeat counts as now. Failed: `[heartbeat-absent]` and `[heartbeat-not-a-string]`.
  R4-c: an unparseable heartbeat counts as now. Failed: `[heartbeat-unparseable]`. The `beside-a-fresh-*` rows still
  pass, because another sign of life holds them.
- R5-a: `{framework.log}` is dropped from line 236. Failed: `test_a_recorded_single_run_spec_logs_the_verdict_and_the_key`,
  because `'framework=FOLLOW trunk=v2026.12.21.10'` is missing. R5-b: `return []` for an unknown verdict. Failed:
  `test_an_unknown_verdict_has_no_words`, `DID NOT RAISE ValueError`.
- W1-10: failed `[beyond-the-path-limit]`, `design D3 caps a BLOCKED verdict at 10 paths`.
- SV1-1: failed `[committed-HEAD]`, `[untracked-HEAD]` and `[untracked-at-the-trunk-ref-path]`, each with
  `assert ('UNCHECKED', (), 0) == ('FOLLOW', (), 0)`.

17 of 17 mutants were killed, and none of the failures is a collection or import error.

## Coverage (V2 to V6, V12)

- **The runs.** Run 51454775637 reports `hooklib.py 1210 69 94%` and `gate_reinject.py 87 0 100%`. The previous run,
  51439914862, reported `1210 85 93%` and `87 6 93% 225-233`.
- **What changed.** The missed list lost exactly the 16 R lines (730-731, 822, 877-878, 1042, 1044, 1046, 1078-1079,
  1195-1196, 1202, 1205-1206, 1373), and no line joined it. The rework edits hooklib line for line, so these numbers
  name the same statements in both runs.
- **The 69 lines still missed** are the set the first verification accepted: unchanged lines, or lines hit in e2e
  child processes.

## V9 to V11

- **V9.** The two removed assertion lines, `assert shutil.which(GIT) is not None, GIT_REQUIRED`, now read
  `shutil.which(cmd=GIT)`: the same assertion, with the function's own parameter name. The other removed lines are:
  - call-site spellings (`parametrize(argnames=, argvalues=)`, `json.loads(s=)`, `monkeypatch.setattr(target=, name=,
    value=)`, `subprocess.run(args=)`);
  - the recorder's dispatch, which is equivalent while `raised` and `cuts` are empty;
  - the path-limit oracle, which is now stricter: it is built from the pinned 10, plus an assert.

  The hook suite went from 1208 to 1232 rows and CI from 6587 to 6611: +24 in each, the new rows, none skipped.
  `HEARTBEAT_FORMAT`, `CONTRACT_FILENAME` and `UNVERSIONED` equal the literals they replace.
- **V10.** Grep finds no `skip`, `xfail`, `importorskip`, deselection, `collect_ignore` or commented-out test. Its two
  hits are the constant `INTERNAL_ERROR` and the docstring "Never a skip". The rework touches no pytest config, and
  every new row asserts.
- **V11.** The red capture reads `3 failed, 1229 passed`: the three SV1-1 rows, each the `AssertionError`
  `('UNCHECKED', (), 0) == ('FOLLOW', (), 0)`. V8 reproduces it exactly. The other 21 new rows passed red, as they
  should: they pin existing behaviour, and V2 to V6 show that each fails without it.

## The tree

The worktree was never mutated: `git diff --quiet HEAD` exits 0 at `fa8e07f`. Its untracked files are this report,
`full-suite-2.txt`, `mutant-rework-1.txt`, and `evidence/REPORT.md` and `review/standards/verify-02.md`, which other
lanes wrote. The clone's `git status --porcelain --untracked-files=no` was empty before its deletion. The clone, the
driver and the logs in the main checkout's `tmp/` are deleted.

VERIFIED
