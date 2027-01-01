# Adversarial verification, iteration 02: issue #169 (HEAD 3b41788)

Every run is `scripts/run_tests.py --workers 1 <paths>` (e2e: `test/e2e_installer/e2e_adopt.py -o addopts=`). Each
capture is `evidence/verify/reverify-02-<id>.txt`: the mutant's diff, the complete output of each run, then the restore
(`git -c core.autocrlf=false checkout -- <file>`), with `git diff --stat` and `git status --porcelain` of `src templates
prompts test` after it. Every restore printed nothing for both (`restore-clean=True` in each capture).

## 1. Whole suite

Not run, by instruction. `git log origin/issue-169-adopt-into-lock..HEAD` fails with `unknown revision`, so the branch
is unpushed. CI verdict PENDING.

## 2. Mutants (9: 6 killed, 3 survived)

| id | symbol | mutation | tests | result |
|---|---|---|---|---|
| W4-M12 | adoption.line_pairs | unequal `replace` blocks paired | adoption file | killed: by_example[unequal-line-counts] (20 passed, 1 failed) |
| W4-M13 | adoption.held_pairs | target content alone as reference | adoption file | killed: by_example[a-candidate-as-reference] |
| W3-M19a | CandidateIndex.read | missing blob read as `b""` | adoption file | killed: candidate_index_names_a_blob_the_cache_lacks |
| W3-M19b | write_adoption | bare `raise`, no `WriteError` | adoption file | killed: adopt_names_the_files_written_before_a_failed_write |
| W3-M19c | settings_writes | `SettingsError` escapes | adoption file | killed: adopt_reports_a_settings_error_as_its_reason (traceback) |
| W3-M19d | record_source | `SettingsError`/`UpdateCheckError` escape | adoption file | **SURVIVED** (21 passed) |
| W3-M19e | record_mode | `SettingsError` escapes | adoption file | **SURVIVED** (21 passed) |
| S3-M1 | write_adoption | calls `commands.enable_tracked_hooks` after the lock | adoption file, e2e | **SURVIVED** (21 passed; 5 passed) |
| S3-M2 | OwnCommand.run | `write_all` again (runs the setup step) | own rows of commands and adoption | killed: #170 own_records_project_and_reason ("own started the processes [... config --local core.hooksPath .githooks ...]"); #169 own_drops_the_base passes |

Every kill is an `AssertionError` at the row's final assertion. Green after restore
(`reverify-02-green-after-restore.txt`): the adoption file plus `test_own_records_project_and_reason` and
`test_own_refusals` 23 passed; `e2e_adopt.py` 5 passed.

W3-M19d and W3-M19e are not equivalent mutants. `framework_settings.SettingsError` subclasses `Exception`, not
`InstallerError`. `cli.main` catches `InstallerError` alone, and W3-M19c's capture shows the escaped error as a
traceback. `set_value` writes through `write_atomically`, the function the W3-M19b row patches to raise `SettingsError`.
So when the mode's write fails after the source was recorded, the code at HEAD raises a `WriteError` that names
`config/framework.json`, as D7 "Errors" requires. Under W3-M19e the error escapes `write_adoption`'s
`except InstallerError` as a traceback that names no file.

## 3. Audit of 39c0914, 680f291, 402a6d9

FAILED-TO-REFUTE (no dodge).

- **39c0914.** It changes tests and documents only. Its removed test lines:
  - three named-argument rewrites that keep the same assertion (`inspect.isclass(object=)`, `dataclasses.is_dataclass(obj=)`, `dataclasses.fields(class_or_instance=)`);
  - the `SHARED_SHEBANG_FILES` comment, which closes F2;
  - the property tokens `old-NN`/`new-x`, now `value-NN`/`value-x`. A shared prefix now runs into the token, which exercises D10 step 2's boundaries, and the expected values are derived as before.

  It adds 5 test functions (16 → 21 items collected), each ending in an assertion. `test_adopt_records_the_update_settings` gains two more forms of the framework root as secrets.
- **680f291.** `test_framework_installer_commands.py`, trunk 32b910c → merge: 390 lines added, 0 removed, so no #209 line was dropped. 39c0914 → merge: 4 lines removed, all from #209's `EACH_CATEGORY` (`PRE_COMMIT_TARGET` → `UTIL_TARGET`), carried from trunk.
- **e2e_adopt.py.** 16 lines removed: 15 docstring lines and the `PROJECT_ROWS` line, which gains `GITHOOKS_ROWS`. `ADOPT_CHANGED` is still the two lock files and `config/framework.json`, so the AC-1 oracle still fails a run in which adopt writes a `.githooks/` file. The adopt-lines oracle now names those files `managed`.
- **402a6d9.** Its numstat over #169's paths is empty.
- **Vacuity.** The changed test files hold no skip, skipif, xfail, `importorskip`, deselect, `assume`, `reject` or commented-out test (Grep: no match). The branch changes no `pyproject.toml`, `pytest.ini`, `conftest.py`, `run_tests.py` or `run_checks.py` (diff against e9e7367 is empty).
- **DL-026 against the AC/UB text.** The choice matches.
  - AC-1: adopt "SHALL change no installed file". `setup_hooks.enable` adds execute bits to `.githooks/` files where `os.name != "nt"`, and raises `NoHooksDirectoryError` where `.githooks` is not a directory.
  - AC-5: the first `apply` runs #209 C3's setup step as part of `apply`, not as an adoption step, and e2e `test_apply_after_adopt_writes_a_lock_without_bases` passes.
  - `requirements.md`, `design.md` and `tasks.md` name no setup step (Grep: no match).
  - The e2e row change hides no present regression: `write_adoption` at HEAD calls no setup step. But S3-M1 shows that no row would catch one (F3).

## 4. Fresh look at the merged adopt path

- S3-M2: the merged `own` (#169's base drop plus #209's single `FileWriter` write) is pinned by #170's process check.
- S3-M1: see F3.

## 5. Criteria

| AC | mutants | result |
|---|---|---|
| AC-1 | S3-M1 (F3) | FAILED-TO-REFUTE |
| AC-2 | W3-M19a | FAILED-TO-REFUTE (R3a closed) |
| AC-3 | W3-M19b..e | REFUTED (R3d, R3e) |
| AC-4 | W4-M12, W4-M13 | FAILED-TO-REFUTE (R1, R2 closed) |
| AC-5 | S3-M2, e2e green | FAILED-TO-REFUTE |
| UB-1, UB-2 | no merge change in their paths | FAILED-TO-REFUTE |

## Findings

- **R3d (AC-3, D7 "Errors", W3-M19d).** No row makes `record_source` fail. Neither `set_value` of a URL source nor
  `framework_update_check.record_source` of a directory source raises in any row, so the conversion to `InstallerError`
  that D7 "Errors" names is unexercised. This is the `record_source` part of iteration 01's R3, which rework 1 did not
  cover.
- **R3e (AC-3, D7 "Errors", W3-M19e).** No row makes `record_mode`'s `set_value` fail. The failed-write row fails only
  the lock JSON. The `WriteError` that names `config/framework.json` for a failure after the source write is
  unexercised. This is the `record_mode` part of iteration 01's R3.
- **F3 (DL-026, not an AC).** No row pins "adopt runs no setup step" (the usage text of `framework_install.py`, the
  adoption.py docstring step 8). Every adoption row's project holds `.githooks/`, and since 680f291 the e2e project
  does too. Under S3-M1 on win32 adopt only sets the clone's local `core.hooksPath`, which no AC names. The POSIX
  execute-bit half is not measured on this host. A candidate row: `adopt` under the UB-12 oracle `config_run` (no
  `git config` write).

## Tree restored

Nothing was committed. HEAD is 3b41788.

- `git diff --stat -- src templates prompts test` prints nothing.
- `git status --porcelain` lists only the 10 new `evidence/verify/reverify-02-*.txt` captures, untracked.
- The instructed `core.autocrlf=false` checkout leaves `adoption.py` and `commands.py` `i/lf w/lf` (they were `w/crlf`); their content equals the index.
- `tmp/` is empty, there is no `.coverage`, and the stash list is empty.

Verdict: REFUTED R3d R3e
