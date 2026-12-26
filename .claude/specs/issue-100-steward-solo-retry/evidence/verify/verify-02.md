# Adversarial verification 02 (delta) - issue #100 part 1

Tree: worktree `issue-100`, branch `issue-100-steward-solo-retry-exempt-files`, HEAD
`fccc90bb7e94925bb94bf9eac5efd3ae7ffce4a4`. Each mutant was applied with an exact, unique replacement in
`src/payload/scripts/merge_steward.py`, only its rows were run with `timeout 540 python scripts/run_tests.py
src/payload/test/test_merge_steward.py -k <rows>`, then `git checkout -- src/payload/scripts/merge_steward.py`.

## CI verdict

`wait-run 51671592764`: `{"run_id": 51671592764, "status": "completed", "conclusion": "success"}` (exit 0).
`get-run`: `head_sha` `fccc90bb7e94925bb94bf9eac5efd3ae7ffce4a4` (= HEAD), `head_branch`
`issue-100-steward-solo-retry-exempt-files`, event `pull_request`, PR #157, `run_attempt` 1. `get-jobs`: forge
success, verify (tests) success, forge-gitlab success, verify (lint) success, verify (types) success, verify
(security) success, report success. fccc90b holds no `test/forge/forge_merge_steward.py` (`git cat-file -e` exit 128;
on 563b40a exit 0): the green forge job ran no part-2 steward test.

## Claims

| Claim | Command | Result |
|---|---|---|
| Suite green on the SHA | wrapper `wait-run`, `get-run`, `get-jobs` 51671592764 | FAILED-TO-REFUTE |
| A lone pending solo train stays in flight (V1-1) | M2-16, P1 | FAILED-TO-REFUTE |
| A retried PR past a full batch gets its solo train (V1-2) | M2-10a, M2-10b, M2-10d | FAILED-TO-REFUTE |
| The waits row fails, bounded, under M2-20 (V1-3) | M2-20; M2-8, M2-2 re-applied | FAILED-TO-REFUTE |
| The no-list row fails on an assertion (V1-4) | M1-5d | FAILED-TO-REFUTE |
| The named-argument diff changes no behaviour | `git diff d602260 fccc90b -- merge_steward.py`; signatures | FAILED-TO-REFUTE |
| New and changed rows not vacuous, no dodge | diff grep; rows read; mutants | FAILED-TO-REFUTE |
| Graded rows green unmutated | the 39 solo rows + `no_list_of_strings` | 43 passed in 323.45s |

## Mutants

| Id | Mutation | Rows | Result |
|---|---|---|---|
| M2-16 | `_judge_solo` pending branch removed | 01's 39 solo rows | killed, 1 failed 38 passed, 316.97s: `lone_solo_train_still_running`, AssertionError at `solo_branch()` (0 == 1; at tick 2 PR #1 got `queue-failed`, issue #101 `needs-rework`, train deleted) |
| P1 | `raise RuntimeError` in that branch | `lone_solo_train_still_running` | 1 failed, 30.00s: raised from `_judge_solo` (the branch now executes) |
| M2-10a | `not retried and ... >= batch_size`: `continue` -> `break` | `retried_pr_past_a_full_batch` | killed, 15.65s: AssertionError, no solo train (0 == 1) |
| M2-10b | pre-change `if len(chosen) >= self.s.batch_size: break` | same | killed, 21.36s: same assertion |
| M2-10d | full-batch guard removed | same | killed, 18.82s: `['#1 #2'] == ['#1']` (the PR 2 assertions bite) |
| M2-20 | `_finish_solo` beside branch returns False | `solo_train_waits` x3 | killed 3/3, 50.71s: AssertionError at `solo_branch()` (2 solo trains, a second round planned); headroom assertion held; no hang |
| M2-8 | beside branch never taken | same | killed `[green]` (trunk moved), `[red]` (solo dropped); `[missing]` passed; 42.59s; as in 01 |
| M2-2 | solo states read after the beside return | same | killed `[missing]`: CI starts 1 == 2; 37.41s; as in 01 |
| M1-5d | list-of-strings refusal removed | `no_list_of_strings` x4 | killed 2/4, 5.77s: both legacy cases fail on AssertionError (`'CHANGELOG.md'` -> None; `[..., 7]` -> the AttributeError, caught and asserted); both framework-json cases pass |

## Iteration-01 findings

- **V1-1 closed.** M2-16 and P1 both fail `test_a_lone_solo_train_still_running_stays_in_flight`; the pending branch
  runs and is required.
- **V1-2 closed.** Both forms of M2-10 fail `test_a_retried_pr_past_a_full_batch_gets_its_solo_train` on an assertion.
- **V1-3 closed.** `SteppingClock` ends the M2-20 tick (50.71s for 3 cases, all failed on assertions); M2-8 and M2-2
  still fail the changed row as in 01, so the clock change weakened nothing.
- **V1-4 closed.** M1-5d fails both `delivery.json` cases on assertions. The implementer's reading is right:
  `overlap_exempt_paths` takes kind `string-list` from its default (`framework_settings._kind_of_default`), and
  `_value_problems` refuses a `framework.json` value that is no string list ("must be string-list") while
  `load_settings` reads the file, before `_refuse_steward_shapes` runs; only a legacy value reaches
  `_refuse_exempt_paths` as held (its docstring says so). The framework-json cases check the new key's schema kind,
  which M1-5d does not touch. The row still has no red capture (added after the refusal); the M1-5d kill is its
  falsification.
- **V1-5 unchanged.** `git diff --stat d602260 fccc90b -- .../evidence/red/` is empty.
- **V1-6 unchanged.** Part 2 (563b40a) not graded: no CI run here holds it. `forge_merge_steward.py` is unchanged
  since 44a59b8 (empty diff stat); 563b40a adds a `docs/forge-suite.md` sentence and a green capture. `git grep
  skip|xfail|deselect` has no hit in `forge_merge_steward.py`. The hits in `test_forge_suite_layout.py` are its own skip
  detector (`SKIPPING_OUTCOMES`, `skipping_outcomes`).
- **V1-7.** Another writer modified `evidence/ci-verdict.txt` and added `review/standards/verify-02.md` (untracked)
  during this run; not mine, untouched.

## Named-argument diff

`git diff d602260 fccc90b -- src/payload/scripts/merge_steward.py`: 14 call sites, each positional argument made a
keyword, two wrapped: `str.split(sep=)` x3, `Report.say(text=)` x9 (`def say(self, text: str)`),
`after_red_train(number=, url=)` x1 (`def after_red_train(self, number, url, errored, train_sha, solo)`),
`label(key=)` x1 (`def label(self, key)`). No operator, literal, branch or order changed. A keyword absent from the
signature raises TypeError at the call. CI's verify (tests) ran the whole suite green on fccc90b.

## Vacuity

Grep of `git diff d602260 fccc90b -- src/payload/test/test_merge_steward.py` for added
`skip|xfail|deselect|pytest.mark|importorskip`, commented-out `def`/`assert`, and removed `assert`/`def test_`: no hit
(exit 1). The one removed `pytest.raises` became `load_refusal` plus an `isinstance(..., ms.ConfigError)` assertion,
which is stricter. Each new or changed row was failed by a mutant above.

## Restoration

`git checkout -- src/payload/scripts/merge_steward.py` after every mutant. The green run printed an empty `git diff
--stat -- src/`. Final `git status --porcelain`: the other writer's two paths and this report only. HEAD fccc90b.
Nothing committed.

Verdict: VERIFIED
