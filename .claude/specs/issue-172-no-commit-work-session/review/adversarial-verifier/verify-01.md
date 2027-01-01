# Adversarial verification 01 — issue #172 (tier M)

Head `4f65bba2b4656fc48c29c3e08831f63bc20519c4`, branch `issue-172-no-commit-work-session`, PR 227, base `fcc3683`.
Every mutation was restored byte-for-byte. After the last restore `git status --porcelain` and `git diff HEAD --stat`
print nothing, and HEAD is `4f65bba`. The orchestrator owns `evidence/`, so this report quotes the runs and writes no
capture there. Each mutant ran through `python scripts/run_tests.py <files>` in the venv.

## Step 1 — whole-suite verdict

- `wait-run 53086219443 --timeout-seconds 540` printed `"status": "completed", "conclusion": "success"`, exit 0.
  `get-run` printed `head_sha 4f65bba2b4656fc48c29c3e08831f63bc20519c4`, which is the tree under test.
- `ci grep "forge_no_commit_session.py::test_a_no_commit_clone" 53086219443 --context 14`:
  - job `forge`: `...opens_one_pull_request` `PASSED [ 93%]`;
  - job `forge-gitlab`: `...opens_one_merge_request` `PASSED [ 82%]`.

## Step 2 — kill the mutant, per wave

| Id | Wave | Mutation | Tests run | Result |
|---|---|---|---|---|
| M1a | W1 | `recorded_install_mode` accepts any string mode | `test/test_install_mode_agreement.py` | KILLED, 1 failed (example `"No-Commit"`) |
| M1b | W1 | `read_disclosure` returns `unasked` | `test_install_mode.py -k disclosure` | KILLED, 4 failed |
| M1c | W1 | `_refuse_disclosure` committed check off | same | KILLED, 4 failed (AC-6.2 rows) |
| M2a | W2 | GitHub `REFUSED_HANDLERS` without `cmd_comment_issue` | `test_github_wrapper_no_commit.py` | KILLED, 6 failed (classification included) |
| M2b | W2 | GitHub `_refuse_undisclosed` always returns | same | KILLED, 4 failed (AC-6.4) |
| M2c | W2 | GitLab without `issue.close_issue`; delivery-branch `_refuse_no_commit` removed | `test_gitlab_wrapper_no_commit.py` | KILLED, 8 failed (2 close rows, 6 delivery rows) |
| M2d | W2 | `gate_claim` no-commit branch off | `test_delivery_gates.py` | KILLED (`found (2, [claim-check])`) |
| M2e/f | W2 | `gate_filing` split and unsplittable branches off | `test_gate_filing.py` | KILLED, `127 of 127` and `8 of 8` not refused |
| M2g | W2 | `_delivered_by_queue` no-commit return off | `test_delivery_gates.py` | KILLED (`check-handoff` ran) |
| M2h | W2 | `gate_session_verdict` `no_commit = False` | `test_session_verdict.py` | KILLED, 3 failed |
| M2i | W2 | GitHub no-commit refusal moved before the marker refusal (UB-5) | `test_github_wrapper_no_commit.py` | KILLED (`test_the_marker_refusal_comes_first`) |
| M2j | W2 | GitHub `_no_commit_kind` default `REFUSED` (UB-3) | same | KILLED, 22 UB-3 rows and 4 unreadable-read rows |
| M3a | W3 | work-issue block without "no path the clone's exclude file hides" | `test_no_commit_work_texts.py` | KILLED (AC-3.3 row) |
| M3b | W3 | Rule 8 without `(Recommended)` | `test_install_mode_texts.py`, `test_companion_texts.py` | KILLED, 2 failed (AC-6.6, RULE_8_TEXT) |

W4 was not mutated locally. Its two modules create ephemeral `sff-test-*` repositories and run only in the `forge` and
`forge-gitlab` jobs (tasks.md W4), and their red is T2.1's and T2.3's, whose mutants M2a to M2c were killed. Step 1
quotes both modules `PASSED`. They assert exit 2 and exactly one refusal line per verb (`_refusal_problems`), and the
issue read after the refused verbs equal to the read before them.

## Step 3 — vacuity scan

- A `grep` of the diff's added test lines for skip, xfail, importorskip, skipif and `assert True` found nothing
  (exit 1). `test/forge*/` holds no skip or xfail.
- Every refusal row first runs a control with no record, which must send a request or start the steward.
- The edited existing tests relax no assertion:
  - the compat and delivery fakes now intercept only the steward's command and hand every other command on;
  - `e2e_companion.py` step 5 asserts the new no-commit ALLOW line (DL-025).
- No finding.

## Step 4 — red for the right reason

In `evidence/red/`, every failure is an assertion failure:

| Capture | Failed | `E   AssertionError` lines |
|---|---|---|
| `wave-1.txt` | 18 | 18 |
| `wave-2-gates.txt` | 8 | 8 |
| `wave-2-wrappers.txt` | 77 | 77 |
| `wave-3.txt` | 37 | 37 |

No line reports an ImportError, ModuleNotFoundError, AttributeError or collection error. No finding.

## Step 5 — coverage of the change

Two coverage runs:
- `run_tests.py --coverage` over the W2 wrapper command: 887 passed. Its exit 1 is the `--cov-fail-under=80` gate over
  all of `src` (78.43% total), not a test failure.
- `run_tests.py --coverage src/payload/test/test_install_mode.py test/test_install_mode_agreement.py`: 94 passed.

Among the lines these runs report missing, the ones this change added are:

- **V-1** (AC-1.1 fail-closed, design C3 step 2, and UB-1 for an install with no `install_mode.py`). Lines:
  - `github_wrapper.py` 574-579, 582, 613;
  - `gitlab_wrapper.py` 654-659, 662, 696.

  That is `_install_mode_module`'s `ModuleNotFoundError` and `Exception` branches, the import-failure refusal, and
  `_refuse_no_commit`'s `if install_mode is None: return`. Survivor mutant: both wrappers catch any import exception
  and return None (fail open). 852 tests passed, exit 0 (`test_{github,gitlab}_wrapper_{no_commit,compat,marker}.py`,
  `test_wrapper_delivery.py`).
- **V-2** (AC-1.1 and UB-3, design C3 step 1: "An ID no record declares is left to the handler"). Lines:
  - `_call_kind` `except ValueError: return None`, `github_wrapper.py` 531-532 and `gitlab_wrapper.py` 615-616.

  Survivor mutant: `return REFUSED` in both. The same 852 passed in the same run as V-1.
- **V-3** (AC-6.1, design C2: "A disclosure outside `DISCLOSURES` raises it too"). Lines:
  - `install_mode.py` 660, the `_refuse_disclosure` raise for a value that is no answer.

  Argparse `choices` keep the command line from reaching it, and no test calls `record_mode(disclosure=...)` with
  another value. A grep of the test suites for `record_mode(` and `is not a disclosure answer` finds only
  `test_install_mode_companion.py`, which gives no disclosure.

The remaining missing lines of the two wrappers predate the change: `git blame` names 82cb657, 51e1b2f, 53eefcd and
f8920af, none in `origin/main..HEAD`.

## Scope and property mapping

- Every AC and UB id has a test named in design § Correctness Properties, and the test exists. One name differs:
  GitLab's `test_the_merge_request_update_is_sent_with_description_alone` is
  `test_the_merge_request_update_record_is_not_refused`, with the same oracle. Its docstring names the design row.
  This is not refuted.
- The diff touches no toolchain path (`scripts/`, `.github/`, `CLAUDE.md`, `templates/githooks/`).
- The edits to the import scans (`test_github_wrapper_coverage.py`, `test_gitlab_api_properties.py`) trace to DL-023,
  and the `e2e_companion.py` edit traces to DL-025.
- No behaviour outside the Glossary and C1 to C6.

## Verdict

| Claim | Result |
|---|---|
| Whole suite green on the head (run 53086219443) | FAILED-TO-REFUTE |
| Every wave's paired tests fail without their behaviour (M1a to M3b) | FAILED-TO-REFUTE |
| No vacuous or dodged test | FAILED-TO-REFUTE |
| Red captures red on assertions | FAILED-TO-REFUTE |
| Every new line exercised | REFUTED V-1, V-2, V-3 |

Tree restored: `git status --porcelain` is empty and `git diff HEAD --stat` is empty at `4f65bba`. The ignored
`.coverage` data file and the two tmp captures were deleted.

REFUTED V-1 V-2 V-3
