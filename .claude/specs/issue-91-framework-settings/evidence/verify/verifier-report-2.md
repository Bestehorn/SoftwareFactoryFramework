# Verifier report 2 — issue 91, re-verify of the rework, head 709e69b4661968738d94371afe0652d3b09034c8

REFUTED

Scope: the two rework commits on 42f3a58.
- efdf9b6 (DL-014): `_replace`, `_json_of`, `_parse_integer`, `_parse_string_list` and a delivery-gates row.
- 709e69b (DL-015): the tests for R1-R11.

Method:
- Mutants ran in `.claude/worktrees/issue-91-verify` only, one at a time. Each was restored with
  `git checkout HEAD -- <file>`, and its `__pycache__` entry dropped.
- Every run was `python scripts/run_tests.py <files>` under `suite_semaphore.py run`, on Python 3.14.2 from the venv.
- There is no CI run for 709e69b; it is not pushed.
- Captures are quoted inline, because this report is the one file written.

Paired test sets:
- **FS**: test_framework_settings, _e2e and test/test_framework_settings_readers.
- **GL**: test_wrapper_delivery and test_gitlab_wrapper_compat.
- **MS**: test_merge_steward and _e2e.
- **HK**: test_delivery_gates and test_session_verdict.
- **ALL**: the union of the four, 626 tests.

## Baseline and restoration

- Before any mutant, ALL gave `626 passed`.
- After the last restore, ALL gave `626 passed`, HEAD was 709e69b, and `git status --porcelain` was empty.
- `git status --porcelain` was empty after every batch.

## 1. The 11 earlier survivors — each now killed (FAILED-TO-REFUTE)

| Id | Mutant | Set | Result | Failing test, and how it fails |
|---|---|---|---|---|
| R1 | `_command_check`: `trunk=False` | FS | 1 failed, 114 passed | `test_check_trunk_judges_the_trunk_copy_not_the_checkouts`: AssertionError "check --trunk judged the checkout's valid copy" |
| R2 | `_trunk_sources`: ref `<remote>/main` | FS | 1 failed, 114 passed | `test_trunk_reads_the_branch_delivery_trunk_names`: AssertionError "read refs/remotes/origin/main:config/framework.json" |
| R3 | `_read`: token-type layer always | FS | 1 failed, 114 passed | `test_a_delivery_read_opens_neither_gitlab_json_nor_the_token_file`: AssertionError listing gitlab.json and gitlab-pat.txt |
| R4 | `_token_or_none` re-raises | FS | 1 failed, 114 passed | `test_migrate_without_a_gitlab_token_moves_the_delivery_file`: AssertionError "migrate refused a project that holds no GitLab token" |
| R5 | `_object_of`: non-object gives `{}` | FS | 3 failed, 112 passed | `test_an_old_file_holding_no_object_fails_a_read_of_its_namespace`, all 3 rows: AssertionError |
| R6 | `_problems`: non-object gives `[]` | FS | 4 failed, 111 passed | `test_a_new_file_holding_no_object_is_refused_by_check_and_read`, all 4 rows: AssertionError "check passed" |
| R7 | `_parse_boolean`: `text == "true"` | FS | 3 failed, 112 passed | `test_set_refuses_a_boolean_text_other_than_true_or_false[yes, True, 1]`: AssertionError "was accepted" |
| R8 | `_token_type`: a refusal gives PRIVATE | GL | 1 failed, 174 passed | `test_a_legacy_gitlab_json_with_an_unknown_token_type_exits_1`: AssertionError "exits 1, got 0" |
| R9 | `load_settings`: only `""` is github | MS | 1 failed, 146 passed | `test_an_unset_host_reads_as_github[legacy-delivery-json-null-host]`: AssertionError "refused instead of read as github" |
| R10 | `_refuse_modes`: host check removed | MS | 1 failed, 146 passed | `test_the_configuration_is_validated[legacy-delivery-json-unknown-host]`: `Failed: DID NOT RAISE ConfigError` |
| R11 | `_refuse_steward_shapes`: keywords check removed | MS | 2 failed, 145 passed | `test_the_configuration_is_validated[framework-json-…, legacy-delivery-json-empty-reference-keywords]`: DID NOT RAISE |

Each failure is an assertion or a `pytest.raises` falsification, never a collection or load error.

## 2. efdf9b6's production changes — 8 mutants, 7 killed, 1 survived

| Mutant | Set | Result | Failing test, and how it fails |
|---|---|---|---|
| `_replace` reduced to one `os.replace` | FS | 2 failed, 113 passed | `test_set_retries_a_transient_replace_refusal` and `test_set_reports_a_lasting_replace_refusal`: AssertionError `[1]` |
| `REPLACE_ATTEMPTS = 4` | FS | 1 failed, 114 passed | `test_set_reports_a_lasting_replace_refusal`: AssertionError `[1, 2, 3, 4]` |
| `_replace` without the pause (`time.sleep` line replaced by `pass`) | FS, then ALL | 115 passed; ALL 626 passed | **survives: R12** |
| `_json_of` without the `except (ValueError, RecursionError)` clause | FS | 1 failed, 114 passed | `test_values_json_cannot_convert_are_settings_errors`: the 5000-digit ValueError escapes `pytest.raises(SettingsError)` |
| `_json_of` catching ValueError only | FS | 1 failed, 114 passed | same test: the 200,000-deep RecursionError escapes |
| `_parse_integer` without its except | FS | 1 failed, 114 passed | same test: the ValueError from `int()` escapes `set_value` |
| `_parse_string_list` back to `except json.JSONDecodeError` | FS | 1 failed, 114 passed | same test: the RecursionError escapes |
| hooklib `delivery_settings` keeps a blank string (`if isinstance(value, str):`) | HK | 1 failed, 191 passed | `test_delivery_settings_reads_through_the_accessor`: AssertionError, `'trunk': ''` |
| hooklib `delivery_settings` keeps a non-string (`if str(value).strip():`) | HK | 1 failed, 191 passed | same test: AssertionError, `'merge': '5'` |

The hooklib rows exercise the new delivery-gates test row; the row pins existing code.

The rework's own red capture (`evidence/red/verify-rework.txt`): 3 failed against 42f3a58, on AssertionError `[1]`, on
`SettingsError` from a refused replace, and on a ValueError that escaped. This is the right reason.

## R12 — the pause between replace attempts is untested

- **Where:** `src/payload/scripts/framework_settings.py`, `_replace`, the line
  `time.sleep(REPLACE_PAUSE_SECONDS * attempt)`.
- **Requirement:**
  - BP4-B1 asked for a retry with a pause of `REPLACE_PAUSE_SECONDS = 0.05` times the attempt number. It quotes CPython
    issue 90161: "The only way I could get this to work was to add retries with delay".
  - DL-014 records the decision as "five attempts, half a second of pauses in all", and `_replace`'s docstring says
    "retried after a short pause".
  - It serves AC-3.3 and AC-3.6: a valid `set` exits 0 while another process holds the target open for a moment.
- **Failing scenario:**
  - With the pause removed, the five attempts run back to back within microseconds.
  - An editor, indexer or antivirus that holds `config/framework.json` open for a few milliseconds outlasts all five.
    `set` then exits 1 with "cannot be written: Access is denied", the failure BP4-B1 observed.
  - The fix keeps its form and loses its effect.
- **Evidence:**
  - The mutant stays green on FS (`115 passed`) and on ALL (`626 passed`).
  - `refusing_replace` in `test_framework_settings.py` stubs `time.sleep` with `lambda seconds: None`. It records
    neither a call nor a duration.
  - No test asserts the pauses `[0.05, 0.10]` of `test_set_retries_a_transient_replace_refusal`, or the four pauses
    of the lasting refusal.

## 3. Vacuity scan of the new test lines — FAILED-TO-REFUTE

- `git diff 42f3a58 709e69b` touches `test_delivery_gates.py`, `test_framework_settings.py`,
  `test_gitlab_wrapper_compat.py` and `test_merge_steward.py`.
- In them, no added line carries skip, xfail, importorskip, deselect or collect_ignore, and no added line is a
  commented-out `def`, `assert` or decorator. The only `pytest.mark` lines are 4 parametrizes.
- No `def test_` and no `assert` line was removed.
- Every new test asserts. Each of the 11 new R-tests failed under its mutant above.
- `recording_opens` has a positive control: it asserts that `config/delivery.json` is opened and that a gitlab read
  opens both files.

REFUTED R12
