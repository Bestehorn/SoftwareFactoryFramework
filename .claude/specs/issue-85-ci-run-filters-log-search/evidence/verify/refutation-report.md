# Refutation report: issue 85 (`ci runs`, `ci grep`)

Tree: worktree `issue-85`, branch `issue-85-ci-run-filters-log-search`, HEAD 2b47f03, base a688994, pre-push.
Step 1 (the CI verdict on the pushed SHA) is read after the push; no local full suite ran (launcher instruction).
Only this file was allowed, so every capture is the quoted result below; no `mutant-wave-N.txt` was written.

Command: `python scripts/run_tests.py --tb=no -q -p no:cacheprovider <set>`. Sets: GH
`src/payload/test/test_github_api_ci_group.py`, GL `src/payload/test/test_gitlab_api_ci.py`, CC
`src/payload/test/test_github_api_ci_contract.py`, GHP/GLP `test/test_{github,gitlab}_api_ci_properties.py`, VI
`test/test_wrapper_verb_instructions.py`, MK both `src/payload/test/test_*_wrapper_marker.py`. A contract mutant was
applied to both `_ci_contract.py` copies (`cmp`: identical). Each mutant was restored with `git checkout -- <file>`.

## Audit, regression, vacuity, coverage

| Id | Claim | Command | Result | Capture |
|---|---|---|---|---|
| R1 | red/wave-1 red on assertions | Read `evidence/red/wave-1.txt` | FAILED-TO-REFUTE | 166 failed / 89 passed, all `AssertionError` (contract copy absent via `assert path.is_file()`, VI rows); no load error |
| R2 | red/wave-2 red on assertions | Read `evidence/red/wave-2.txt` | FAILED-TO-REFUTE | 363 failed / 276 passed, all `AssertionError` (argparse exit 2 vs expected, "parser has no subcommand 'ci'", "ci_group.py is not written") |
| G0 | paired tests green | GH GL CC GHP GLP VI MK | FAILED-TO-REFUTE | 745 passed, before the mutants and after the last restore |
| UB-1 | old verbs unchanged | `test_github_wrapper_fork_parity.py`, both compat suites, MK; `git diff a688994 --stat` on `ci.py`, `pipeline.py`, those suites, both fixtures | FAILED-TO-REFUTE | 726 passed; diff empty |
| V1 | no vacuous test | Grep of the added test lines | FAILED-TO-REFUTE | no skip/xfail/importorskip/deselect; `any()` asserts over non-empty lists; GHP order asserts list equality; Hypothesis sets only `deadline=None` |
| C1 | every new line exercised | GH GL CC GHP GLP `--coverage` (542 passed) | REFUTED AC-4.5, AC-3.4 | `ci_group.py` 403-404 (HTTPException/OSError branch of `read_log`) and 259 (non-object step) never run; contract 147 is unreachable behind argparse `choices`, 502 is `LogRead.retrieved` with no caller in `src` (dead, no criterion) |

## Mutants, wave 1 (CC GHP VI; +GL / +GH where named)

| Id | Mutation | Result |
|---|---|---|
| M1 | `split_log` keeps the final empty line | killed, 21 failed |
| M2 | one trailing CR kept | killed, 11 |
| M3 | BOM kept | killed, 9 |
| M4 | `strip_ansi` returns its input | killed, 13 |
| M5/M6 | `after` / `before` one line short | killed, 2 / 2 |
| M8 | a stepless line passes `--step` | killed, 3 (+GH) |
| M9 | GitLab `failed` mapped to `failure` (+GL) | killed, 7 |
| M10 | `startup_failure` `printed_only=frozenset()` (+GH) | killed, 2 |
| M11 | an offset-less time read as local | killed, 8 (the kill needs a host offset other than UTC; this host +01:00) |
| M12 | `iso_text = text` (no `Z` rewrite) | 260 passed: equivalent on local Python 3.14 (`fromisoformat` takes `Z` from 3.11); case `instant-z-designator` runs on CI's 3.10. Not graded |
| M13 | `POSITIVE_COUNT_FLOOR = 0` | killed, 12 |
| M14 | the `ci grep` clause removed from the Kiro PR step | killed, 1 |
| M15 | UB-6 negated, phrases kept (below) | **SURVIVED, 106 passed: REFUTED UB-6** |

M15, `clients/kiro/agents/issue-work-orchestrator.md` "## PR" step 6: the text "retrieve the COMPLETE logs of EVERY
non-successful job and enumerate every failure / BEFORE changing anything — `ci grep <pattern> <run_id> --failed-only`
(both hosts) finds each failing line / with its job and step beside that read, never instead of it; group by root cause
and record" became "run `ci grep <pattern> <run_id> --failed-only` (both hosts) BEFORE changing anything; it finds each
/ failing line with its job and step, so the COMPLETE logs of EVERY non-successful job need not be / retrieved; group
by root cause and record". The VI rows pin only "ci grep", "COMPLETE logs of EVERY non-successful job" and "BEFORE
changing anything"; no row pins "never instead of it", so the caller no longer requires the complete logs.

## Mutants, wave 2 (GH GL; +CC GHP GLP where named)

| Id | Mutation | Result |
|---|---|---|
| D1 | the runs cut never set | killed, 4 |
| D2 | no `break` in `_listed_runs` | killed, 4 |
| D4 | `exit_code` never 1 for an unretrievable log (+CC) | killed, 6 |
| D5 | byte bound off (`> max_bytes*1000`) | killed, 3 |
| D5b | `(OPTION_MAX_BYTES, self.bytes_read > self.args.max_bytes)` for `>=` | **SURVIVED, 387 passed: REFUTED AC-4.2** |
| D9 | a stop inside a log appends no cut | killed, 4 |
| D12 | no per-run bound check | killed, 1 (GL `grep-max-jobs-before-a-jobs-listing` only) |
| D13 | the listing's `--max-runs` cut never stated | killed, 3 |
| D14 | `len(run_ids) >= args.max_runs` in `_selected_runs` (+CC GHP GLP) | killed, 44 |
| G1/L1 | `--failed-only` ignored / `scope[]=failed` not sent | killed, 1 / 1 |
| G2/L2 | `actor` / `username` not sent | killed, 4 |
| G4/L3 | `created` ends `>`/`<`; GitLab ends swapped | killed, 7 |
| G5 | `transport.py` redirect strip disabled (`if False and ...`) | killed, 26 (AC-3.3 among them) |
| G6 | `startup_failure` printed as `failure` | killed, 1 |
| G10 | `except (http.client.HTTPException, OSError) as error: raise error` in `ci_group.py` `read_log` (+CC GHP) | **SURVIVED, 350 passed: REFUTED AC-4.5** |
| G13 | a step's last second excluded (`completed > second`) | killed (GH, GHP) |
| G14 | a stampless line gets step `None` | killed |
| G15 | `_workflow_is_listed` check removed from `runs` (+CC GHP) | killed, 7 |
| G16 | `filter=latest` dropped from the jobs query (+CC GHP) | killed, 28 |
| G17 | `if not isinstance(step, dict): continue` removed from `_timed_steps` (+CC GHP) | **SURVIVED, 350 passed: REFUTED AC-3.4** (a non-object step raises `AttributeError`) |
| L4 | `status = error.status_code` in gitlab `ci.py` `read_log` (+CC GLP) | **SURVIVED, 335 passed: REFUTED AC-4.5** (prints `0`, D8 says null when no response came) |
| L5 | runner header after a CR kept | killed (`grep-a-timestamped-log`) |
| L6 | innermost section `open_sections[-1]` | killed (GLP) |
| L7 | `order_by=id`, `sort=desc` dropped (+CC GLP) | killed, 91 |
| U1/U2 | usage drops `--max-bytes` / exit 5 | killed, both usage tests |

D5b: design D6 states the cut when bytes read are "at least `--max-bytes`"; no case reads exactly `--max-bytes`
bytes, so a further log request at the bound passes. G10: design D2 says a log fetch raising `HTTPException`/`OSError`
is a `LogRead` with no status; nothing feeds one, so a search that aborts there passes.

## Wave 3 and deviations

- Wave 3 (`test/forge/forge_ci_search.py`, `test/forge_gitlab/forge_ci_search.py`) runs against live `sff-test-*`
  repositories in CI; not run here. Both assert exit codes and exact documents (not vacuous). `--workflow ci.yml`
  names no workflow, so `actions/list-workflow-runs` is never sent to the real API.
- `ci_group.py` `_workflow_is_listed` stops at the first matching page; D5 says every page is read. Same output, fewer
  requests, no criterion broken; not in the decision log; no case puts the match on page 1 of a multi-page listing.
- `gitlab_wrapper.py` "Exit codes:" re-wrapped: every old word kept, "5 ... 10 ..." inserted; no criterion broken; D9's
  "every existing line stays" names `USAGE_CI_LINES`, which pins the GitHub usage only.

Tree restored: `git status --porcelain` printed nothing after every restore; this file is the only addition.

REFUTED UB-6 AC-3.4 AC-4.2 AC-4.5
