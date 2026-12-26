# Adversarial verification 01 - issue #100 part 1

Tree: worktree `issue-100`, HEAD `d602260ed5ec20e2a2d8efda165862dad76b3fc8`. Each mutant was applied by exact
replacement (old text asserted to occur once) to `merge_steward.py` or `framework_settings.py`, only its rows were run
through `scripts/run_tests.py src/payload/test/test_merge_steward.py -k ...`, then `git checkout --` restored the file;
`git diff --stat` of both files was empty after every mutant.

## CI verdict

`wait-run 51658060887`: `"status": "completed", "conclusion": "success"`. `get-run`: `head_sha`
`d602260ed5ec20e2a2d8efda165862dad76b3fc8` (= HEAD), event `pull_request`, PR #157, attempt 1. `get-jobs`: forge
success, verify (lint) success, verify (security) success, forge-gitlab success, verify (types) success, verify
(tests) success, report success. d602260 does not hold part 2 (44a59b8): the green `forge` job ran no steward test.

## Claims

| Claim | Command | Result |
|---|---|---|
| Suite green on the SHA | wrapper `wait-run`, `get-run`, `get-jobs` 51658060887 | FAILED-TO-REFUTE |
| Wave 1 rows fail without their behaviour | M1-1..M1-8 | FAILED-TO-REFUTE (V1-4) |
| Wave 2 rows fail without their behaviour | M2-1..M2-24 | REFUTED V1-1, V1-2 |
| No vacuous or dodged row | Grep skip/xfail/marks/commented rows; rows read | FAILED-TO-REFUTE |
| Red for the right reason | `evidence/red/wave-1..3.txt` read | FAILED-TO-REFUTE (V1-4) |
| Every new line exercised | probe P1 | REFUTED V1-1 |
| Killing rows green unmutated | `-k` over both files, 73 rows | 73 passed |

## Mutants

| Id | Mutation | Verdict, killing row |
|---|---|---|
| M1-1 | whole-path `fnmatchcase` | killed: `exempt_patterns[a-star-never-crosses-a-slash]`, shape property |
| M1-2 | `fnmatch.fnmatch` | killed: `[case-sensitive]`, `[case-sensitive-under-ntpath-normcase]` |
| M1-3 | `*` crosses `/` (whole-path fallback) | killed: `[a-star-never-crosses-a-slash]`, property |
| M1-4 | part count unchecked | killed: property (`'*' matches '0/0'`) |
| M1-5a/b/c | empty-part / `\` / `**` refusal dropped | killed: `refused_exempt_entry` 8 / 2 / 2 cases |
| M1-5d | list-of-strings refusal dropped | killed by AttributeError only (V1-4) |
| M1-6 | footprint ignores the exempt set | killed: `append_only_file`, `only_exempt_files_joins`, `configured_one` |
| M1-7 | the default set used, not the configured | killed: `the_exempt_set_is_the_configured_one` |
| M1-8 | default holds the docs map | killed: `steward_defaults_are_the_schemas`, legacy row, `every_default_is_todays` |
| M2-1 | D7 `not solo` removed | killed: `failed_solo_retry_drops[red,cancelled]` |
| M2-2 | solo states read after the batch wait | killed: `solo_train_waits[missing]` |
| M2-3 | cancelled solo, moved trunk, deleted unjudged | killed: `failed_solo_retry_drops[cancelled]` |
| M2-4 | solo train landed on a moved trunk | killed: `flaky_culprit_beside` x2, `interrupted_solo_pass` x2 |
| M2-5 | `_end_retry` without the mark check | killed: `interrupted_solo_pass` x2 |
| M2-6 | `_landing_due` ignores the batch beside | killed: `wait_landed_does_not_nudge` |
| M2-7a | held retried PR takes and builds the slot | killed: `one_solo[on-hold]`, `eligible[on-hold,depends-on]` |
| M2-7b | held retried PR consumes the slot | killed: `one_solo[the-earliest-on-hold]` |
| M2-8 | solo judged beside a running batch | killed: `solo_train_waits[green,red]` |
| M2-9 | retried PR counts the batch ahead | killed: `eligible[depends-on]` |
| M2-10 | full batch: `continue` -> today's `break` | SURVIVED, 37 rows passed (V1-2) |
| M2-11 | `land` passes `solo=False` | killed: `errored_train_lands` x2 |
| M2-12 | ordinary loop judges the solo train | killed: `solo_train_waits` x3 |
| M2-13 | solo judged on the pre-landing trunk | killed: `flaky_culprit_beside` x2 |
| M2-14 | last retried PR wins the slot | killed: `one_solo[the-earliest-retried-pr]` |
| M2-15 | retried PR skips `eligibility` | killed: `eligible[red-pr-ci,on-hold,depends-on]` |
| M2-16 | `_judge_solo` pending branch removed | SURVIVED, 37 rows passed (V1-1) |
| P1 | `raise` in that pending branch | never executed, 37 rows passed (V1-1) |
| M2-17 | `_end_retry` keeps `queue-retried` | killed: `flaky_culprit_beside` x2, `interrupted_solo_pass` x2 |
| M2-20 | `_finish_solo` not in flight beside a batch | hang only (V1-3) |
| M2-24 | solo drop never `errored` | killed: `failed_solo[cancelled]`, `deterministic_culprit[cancelled]` x2 |

The 37 rows: `-k "solo or retried_alone or culprit or retry_once or errored_train or retry_rebuilt or
missing_train_run"`, every row that can build a solo train (a seeded `queue-retried`, `retry_culprit_once` true, a
cancelled or missing train; the file read for all `tick` callers).

## Findings

- **V1-1 REFUTED** (AC-3.1, AC-2.7; design D6 "pending -> in flight"). No row ticks while a solo train with no
  batch beside it is still running. P1 (`raise RuntimeError` in `_judge_solo`'s `any(found == "pending" ...)` branch)
  and M2-16 (the branch removed) both pass all 37 solo rows. Under M2-16 the next tick after a lone solo train is built
  finds `base == trunk`, `land` blames the pending train, and the PR leaves the queue with `queue-failed` and its issue
  returned while its CI still runs: the common path of every retry with nothing beside it. Every solo row either sets
  the solo train's state before its next tick or ticks no more.
- **V1-2 REFUTED** (AC-2.2; D5 "the scan goes on only to find a PR on its retry"). M2-10 survives: no row queues a
  PR on its retry behind a full batch (`parallel_trains` false, or `batch_size` PRs queued earlier), so restoring
  today's `break` leaves such a PR without its solo train and no row fails.
- **V1-3** `test_a_solo_train_waits_for_the_batch_beside_it` freezes `ms.utcnow`; under M2-20 the tick plans a second
  round, `_fresh_batch` loops on `time.sleep(0.25)` for a new second that never comes, and the row hangs (stopped by
  `taskkill` after more than 3 minutes). It never passes, but reports no failure; no other row covers M2-20.
- **V1-4** `test_an_exempt_set_that_is_no_list_of_strings_is_a_configuration_error` (4 cases) has no red capture: it
  came in 157738a, after 766280d shipped the list refusal; it is absent from `red/wave-1.txt` (37 failures) and
  passed in `red/wave-2.txt`. Under M1-5d only `[legacy-delivery-json-a-list-holding-a-number]` fails, on an
  `AttributeError`; both bare-string cases pass, because the string's own `/` trips the empty-part refusal and the row
  asserts only that the key is named.
- **V1-5** Red captures: wave 1 (37), wave 2 (25) and wave 3 (1) fail on `AssertionError` only (`hasattr`, `in
  STEWARD_DEFAULTS`, `solo_branch()`, equality, phrases); no collection or import error. The AC-2.4 cases green in red
  are not vacuous (M2-15, M2-9). No skip, xfail, deselect or commented-out row in either test file;
  `forge_merge_steward.py` (44a59b8) holds none either.
- **V1-6** Not graded: AC-5.1 to AC-5.3, part 2, have no CI run on any SHA read here.
- **V1-7** During this run another writer left uncommitted edits in the worktree (`decisions/decision-log.md`,
  `clients/common/docs/delivery.md`, `docs/findings-ledger.md`) and untracked lane files; not mine, untouched; no row
  run here reads them.

## Restoration

Every mutant restored with `git checkout --`; the product files' `git diff --stat` empty before the 73-row green run;
HEAD d602260. My only write in the worktree is this file.

Verdict: REFUTED
