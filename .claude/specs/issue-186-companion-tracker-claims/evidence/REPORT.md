# Evidence report — issue #186: point issue claims and the backlog at the companion's tracker

Tier M. PR 235.
- Implementation head: 61d7362.
- Proof-gate rework: 4b2aab2.
- Trunk cd3819a merged in 63b817a.
- Head: 9d8cb18.

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — the companion reader, the hook reader, the AC-6.1 sentence | 1.1 to 1.6 | `red/wave-1.txt`: 16 failed, 4871 passed, each an assertion; end-to-end 53 passed | `green/wave-1.txt`: 4887 passed; end-to-end 53 passed |
| 2 — the wrappers' routing and the gates | 2.1 to 2.11 | `red/wave-2.txt`: 587 failed, 8123 passed, every one an `AssertionError`; end-to-end 1 failed (2.7's row), 52 passed | `green/wave-2.txt`: 8710 passed; end-to-end 53 passed |
| 3 — the texts, the forge sessions, the map | 3.1 to 3.9 | `red/wave-3.txt`: 11 failed, 2909 passed; end-to-end 53 passed | `green/wave-3.txt`: 2920 passed; end-to-end 53 passed |

`green/final.txt` (F.1) ran on 31118b5, with the trunk e6cbfa4 merged: the three waves' modules 11183 passed, and the installer end-to-end suite 60 passed.

## Proof gate

**Cycle 1: REFUTED.** See `verify/verifier-report.md`, on 61d7362 and run 53242525812.
- F1: the nine companion tracker sites of the client texts were pinned by phrases that a rewording kept passing.
- F2: no test reached the companion checkout's error branches in either wrapper.

**Rework (DL-030, 4b2aab2).**
- `test/test_companion_texts.py` `test_the_companion_tracker_sites_keep_their_reviewed_text` pins the nine sites word for word (`TRACKER_SITE_BOUND_TEXTS`).
- New rows in `src/payload/test/test_github_wrapper_companion.py` and `test_gitlab_wrapper_companion.py` reach the raise branches, among them `test_a_tracker_verb_outside_a_clone_takes_the_target_route` and `test_an_unusable_root_record_refuses_a_tracker_read_and_write`.
- Green: `verify/review-fix-green.txt`, 708 passed.
- The trunk cd3819a merged with no conflict, and the affected modules passed 910 (`verify/merge-cd3819a-green.txt`).

**Cycle 2: VERIFIED (DL-032).** See `verify/verifier-report-02.md`, on 9d8cb18 and run 53262480283.
- F1 closed: the nine owner and negation mutants (T1 to T3) each failed the pin at exactly the mutated place. The cycle-1 mutant W3-B passed 80 in cycle 1; now it fails 3.
- F2 closed: each `_companion_checkout` except branch was deleted, inverted or given another message (G1 to G4 on GitHub, L1 to L3 on GitLab), and each was killed on an assertion.
- No vacuous test was added, and CI misses no added product line.
- The tree was restored green: `verify/reverify-02-restored-green.txt`.

## Review of the implemented diff

In `review/review-latest.md`, all six lanes are READY with 0 A and 0 B findings (DL-031): spec-review, test-architect, standards, best-practice, security and devops.
- Its D items are restated in the docstrings of `gate_filing._no_commit_refusal`, `hooklib` and `github_wrapper`, and in two rows of the design's acceptance-criteria mapping.
- Its C items went to the findings ledger.

## CI verdict

**Run 53242525812 on 61d7362** (`regress/ci-53242525812-61d7362.txt`):
- Attempt 1: nine jobs `success`. `forge` failed one test outside the diff, `forge_framework_update_ask.py::test_mode_opens_a_settings_pr`, on a GitHub HTTP 500 to the product's `create-pr` POST (DL-029); `report` read that failure. The cause is now issue #236.
- Attempt 2 (the failed jobs re-run): all ten jobs `success`.

**Run 53262480283 on 9d8cb18**, the head under cycle 2 (`regress/ci-53262480283-9d8cb18.txt`). Attempt 1 ran all ten jobs `success`:
- verify (tests): 12981 passed, and the lint, types and security groups passed.
- e2e: 3 passed.
- `forge` 60 passed and `forge-gitlab` 53 passed, with `forge_companion_session.py` passing in each.
- installer-e2e: 62 passed on Ubuntu and 62 on Windows, with `e2e_companion.py` among them.
- The complete log holds no SKIPPED, XFAIL or XPASS marker.

## Residuals

- Q001 (does a companion issue close when its pull request opens, or when it merges) is unanswered. The change ships the recommended option (DL-028); a later answer for "at merge" is new work.
- Findings-ledger rows:
  - the ten residuals of the requirements and the design;
  - the diff review's C items: companion filing refusal, companion claim-check forge, companion ssh origin and companion issue numbers;
  - the 5xx rows promoted to #236.
