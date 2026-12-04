# Evidence report — issue #78

Tier S, one wave (T1-T7) plus one rework of T1 and T3 after the verifier's refutation (DL-005).

| Criterion | Test | Capture | Verdict |
|---|---|---|---|
| AC-1 (ten asset sites) | `test/test_wrapper_verb_instructions.py`: `test_a_site_names_no_missing_verb`, `test_a_site_names_the_forge_spelling` (69 rows); `test_the_housekeeping_agent_tries_the_wrapper_before_a_cli`, `test_the_housekeeping_agent_allows_a_cli_only_where_the_project_does` (12 rows, rework) | red/wave-1.txt (69 failed), green/wave-1.txt, green/rework-1.txt | pass |
| AC-2 `get-logs --failed-only` | golden `get-logs/exit-0/failed-only`, `.../exit-0/green-run-without-a-failed-job`, `.../exit-1/failed-job-log-unreadable`, `.../exit-1/red-run-without-a-failed-job`; rework: `.../exit-1/{failure,cancelled,timed-out}-run-without-a-failed-job` | red/wave-1.txt (4 failed), green/wave-1.txt, green/rework-1.txt | pass |
| AC-3 `release-issue` single DELETE | golden `release-issue/exit-0/label-and-your-assignment-dropped`, `.../another-assignee-kept`, both spellings; rework: `.../exit-1/label-delete-not-a-list`, both spellings | red/wave-1.txt (4 failed), green/rework-1.txt | pass |
| AC-4 `--body-file` CRLF kept | golden `comment-issue/exit-0/body-file-crlf` | red/wave-1.txt (1 failed), green/wave-1.txt | pass |
| AC-5 `wait-run` default 540 | `test_the_parsers_match_option_by_option[wait-run]` (named deviation) | red/wave-1.txt (1 failed), green/wave-1.txt | pass |
| UB-1 existing verbs unchanged | the other `CASES` rows and parser rows, product and fork | green/wave-1.txt (607 passed) | pass |
| UB-2 `get-logs` archive path | golden `get-logs/exit-0/archive-from-the-storage-host`, unedited | green/wave-1.txt | pass |
| UB-3 standard library, no toolchain file | `test/test_github_wrapper_coverage.py`, `test/test_toolchain_integrity.py` | green/wave-1-neighbours.txt (747 passed) | pass |

Red for the right reason: `.claude/hooks/red_for_right_reason.py` on red/wave-1.txt said OK (assertion failures, no import or collection errors). The rework's tests were written after the code; their falsification is the verifier's mutant runs (verify/refutation-report.md, "Delta verification").

CI: run 47416556498, `success`, 7 of 7 jobs, on c1cab137f838862cc8ac48ea433bbaf24908ade3 (regress/ci-47416556498-c1cab13.txt). The product code is unchanged since that SHA; the run on the pushed rework SHA is named in the issue's closing comment. CI runs this batch took: 2 (the wave; the rework after the refutation).

Verifier: REFUTED AC-1.9, AC-2, AC-3 (three surviving mutants, tests only), then VERIFIED after the rework. Implemented-diff review (review/spec-review-agent/verify-01.md): CLEAN, 0 A, 0 B; its C1-C2 and D1-D2 are one findings-ledger row.

Local checks: `run_checks.py --group lint --group types --group security`, 5 passed.

Diff (`git diff --stat 99b5bd0`, before the report): 34 files, 2039 insertions, 207 deletions; product: `src/payload/scripts/github_api/commands/{ci,claim,_common}.py`, `github_api/families/{actions,issues}.py`, `gitlab_wrapper.py` and `merge_steward.py` (text only), 9 files under `clients/`, both setup prompts, `docs/ci-capacity-ladder.md`, `templates/README.md`.

Time: claimed 2026-12-04T18:42:51Z; the tier-S 3-hour tripwire is crossed at the merge (recorded on the issue; not re-tiered: the ask did not grow).
