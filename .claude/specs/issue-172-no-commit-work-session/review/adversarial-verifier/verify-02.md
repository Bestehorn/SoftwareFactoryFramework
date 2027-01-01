# Adversarial verification 02 — issue #172, delta for V-1, V-2, V-3

Head `8267ff8c42d7836f92697fd48ed7c03f19fb4065`, branch `issue-172-no-commit-work-session`. The subject is DL-026's
tests-only fix of verify-01's V-1 to V-3. `git show 8267ff8 --stat` lists three test files and three spec files, and no
file under `src/payload/scripts/`. Each mutant was applied with Edit to the product file and run through
`python scripts/run_tests.py --tb=line <files>` in the venv, then restored with `git checkout -- <file>`. After every
restore, `git diff --stat src/payload/scripts/` printed nothing. The orchestrator owns `evidence/`, so this report quotes
the runs and writes no capture there.

## Baseline and whole-suite verdict

- `run_tests.py` over `test_install_mode.py`, `test_github_wrapper_no_commit.py` and `test_gitlab_wrapper_no_commit.py`
  at `8267ff8`: `263 passed in 62.09s`.
- CI run 53086219443 is success on `4f65bba`, the parent (verify-01 § Step 1). `8267ff8` is not pushed. Its CI run is
  the orchestrator's to read, and this pass does not grade it.

## Mutants

GH is `github_wrapper.py` with `test_github_wrapper_no_commit.py`; GL is `gitlab_wrapper.py` with
`test_gitlab_wrapper_no_commit.py`. Each wrapper mutant was applied to both wrappers in one run. Neither test file loads
the other wrapper, and neither wrapper calls `record_mode` (Grep: no match).

| Id | Finding | Mutation | Result | Killed by | Failure |
|---|---|---|---|---|---|
| V1a | V-1 | `_install_mode_module`: both `except` bodies `return None` (fail open, verify-01's survivor) | KILLED, 15 failed, 151 passed | GH 9 of 9 rows of `test_a_failing_install_mode_import_refuses_naming_it`; GL 6 of 6 rows of `test_an_import_of_install_mode_that_raises_refuses_naming_it` | `AssertionError` `assert 0 == 2`: the write was sent or the steward started |
| V1b | V-1 | `error.name != INSTALL_MODE_MODULE` (inverted name check) | KILLED, 12 failed, 154 passed | GH 3 rows of `test_an_install_without_install_mode_sends_as_before` and 3 `another-module-not-found` rows; GL 3 rows of `test_no_install_mode_beside_the_script_sends_as_before` and 3 `module-not-found-naming-another-module` rows | `AssertionError` on the exit code (`2 == 0`, `0 == 2`) |
| V1d | V-1 | `_refuse_no_commit`: `if install_mode is None: return` deleted | KILLED, 6 failed, 160 passed | GH and GL missing-module rows, 3 each | The product raises `AttributeError: 'NoneType' object has no attribute 'Clone'` at the mutated site (`github_wrapper.py:614`, `gitlab_wrapper.py:697`) |
| V2a | V-2 | `_call_kind`: `except ValueError: return REFUSED` (verify-01's survivor) | KILLED, 8 failed, 158 passed | GH 2 rows of `test_call_of_an_undeclared_id_is_classified_none` (`assert 'refused' is None`) and 2 of `..._gets_the_handler_refusal` (the no-commit refusal was logged); GL `test_a_call_no_record_declares_is_left_to_the_handler` (classification dict differs) and 3 rows of `..._meets_the_handlers_refusal` (messages differ from the control's) | `AssertionError` |
| V2b | V-2 | `_call_kind`: `except ValueError: raise` | KILLED, 8 failed, 158 passed | The same 8 tests as V2a | The registry's `ValueError` escapes `main` from the mutated site (`github_api/registry.py` lookups, `gitlab_api/registry.py` `lookup`) |
| V3a | V-3 | `_refuse_disclosure`: the raise for a value outside `DISCLOSURES` deleted | KILLED, 10 failed, 87 passed (`test_install_mode.py`) | All 10 rows of `test_record_mode_refuses_a_disclosure_that_is_no_answer` (5 values × 2 prior records) | `AssertionError` `record_mode accepted the disclosure 'maybe': the record holds b'{... "disclosure": "maybe" ...}'` |
| V3b | V-3 | The same raise's message with `{disclosure}` for `{disclosure!r}` | KILLED, 10 failed, 87 passed | The same 10 rows | `AssertionError` `"''" in '--disclosure  is not a disclosure answer: ...'` |

A sibling that makes a missing module refuse is covered by V1b's missing-module rows, whose stand-in the GitLab log
confirms (`ModuleNotFoundError: import of install_mode halted; None in sys.modules`). V1d and V2b are killed by an
exception that the product code raises at the mutated line after every fixture ran, not by a load, collection or
fixture error. Their behaviour (crashing instead of sending, or instead of the handler's refusal) is what the test rejects.

Coverage of the change: every line verify-01 reported as missing is now executed by a test that fails when the line
changes:
- `_install_mode_module`'s `ModuleNotFoundError` branch and name check (V1b);
- the failure assignments and the `Exception` branch (V1a);
- the import-failure raise (V1a: the raise is what turns the verb into exit 2);
- `if install_mode is None: return` (V1d);
- `_call_kind`'s `except ValueError: return None` (V2a, V2b);
- `install_mode.py`'s `_refuse_disclosure` raise for a value that is no answer (V3a, V3b).

## Vacuity scan of the new tests

- A Grep of the commit's added lines for skip, xfail, importorskip, skipif, `assert True`, `noqa`, `pragma` and a bare
  `pass` found nothing.
- Every new test carries a guard that fails it when its stand-in or its control does not take effect:
  - `missing.lookups > 0` and `len(failing.raised) == 1` (GH);
  - the refused no-commit run before `hide_install_mode`, and `control.requests or control.steward_calls` (GL);
  - `assert_the_control_writes` (GH);
  - `assert_no_record_declares` on each ID (GH);
  - the declared write IDs classified `REFUSED` beside the undeclared ones classified None (GL);
  - `after == prior` and `refused is not None` (V-3).
- No over-broad mock:
  - GH's meta path finder answers `install_mode` alone; `find_spec` returns None for every other name.
  - GL's stand-ins are a `sys.modules` None entry and a real `install_mode.py` put first on `sys.path`.
  - Both go through the wrapper's own import statement.
- Every new test name appears in a FAILED list above, so each is collected and run in the default selection.

## The new tests introduce no defect

`python scripts/run_checks.py --group lint --group types`:
- ruff check: `All checks passed!`;
- ruff format: `621 files already formatted`;
- mypy src: `Success: no issues found in 383 source files`;
- summary: `CHECK SUMMARY - 3 passed, 0 failed, 0 skipped`, exit 0.

## Verdict

| Claim | Command | Result |
|---|---|---|
| V-1: an install with no `install_mode` is served as before, and any other failure of the import refuses the verb, naming it (both wrappers) | V1a, V1b, V1d over both wrapper test files | FAILED-TO-REFUTE |
| V-2: `call` of an ID no record declares is left to the handler (both wrappers) | V2a, V2b over both wrapper test files | FAILED-TO-REFUTE |
| V-3: `record_mode` refuses a disclosure that is no answer, names it and writes nothing | V3a, V3b over `test_install_mode.py` | FAILED-TO-REFUTE |
| The new tests are not vacuous | Grep of the added lines, guard review, the kills above | FAILED-TO-REFUTE |
| The new tests introduce no lint or type defect | `run_checks.py --group lint --group types` | FAILED-TO-REFUTE |

Tree restored: after the last restore `git diff --stat src/payload/scripts/` printed nothing, and `git status --porcelain`
lists only this report. `run_checks.py` wrote `reports/checks-lint.json` and `reports/checks-types.json`. Both are
gitignored; `reports/` already held `bandit.txt` and `checks-security.json`. No commit, push or edit other than this
report was made.

VERIFIED
