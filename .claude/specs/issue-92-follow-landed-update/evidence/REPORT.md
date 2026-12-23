# Evidence report — issue #92: machines follow a landed framework update

Tier M. PR 152, branch `issue-92-follow-landed-update`. Spec, reviews and decision log (DL-001 to DL-015) beside this
file.

## What was built

- `src/hooks/hooklib.py`: a checkout is stale when the trunk's `FRAMEWORK_COMMIT` names a newer release tag (integer
  tuples, `RELEASE_TAG_RE` fullmatch, ASCII) or a different `CONTRACT_VERSION`; the verdict (main checkout only) is
  DIVERGED, BLOCKED, HOLD, FOLLOW or UNCHECKED; `framework_follow_lines` holds every text; the cache key adds the marker.
- `src/hooks/gate_reinject.py`: the lag line in every checkout, the verdict's lines in a main checkout, the
  `framework=<verdict> trunk=<key>` log fields.
- `src/hooks/gate_issue_loop.py`: one refusal per release on FOLLOW, BLOCKED and DIVERGED, HOLD and UNCHECKED logged
  only, the at-cap auto-ack; `src/hooks/CONTRACT_VERSION` bumped to `2026.12.23-framework-follow-9`.
- The follow precondition and the full-ref fast-forward in `keep-git-clean.md`, both orchestrators, `MIGRATION.md`,
  `setup-kiro.txt`, `setup-claude.txt` and `update.txt`.

## Test-first captures (`evidence/red`, `evidence/green`)

| Capture | Command | Red | Green |
|---|---|---|---|
| Wave 1 (T1, T2) | `run_tests.py src/hooks/tests` | 58 failed, 1123 passed | 1181 passed |
| Wave 2 (T3 to T6) | `run_tests.py src/hooks/tests` | 23 failed, 1185 passed | 1208 passed |
| Wave 3 (T7 to T9) | `run_tests.py test src/hooks/tests/test_crlf_hygiene.py` | 21 failed, 1505 passed | 1526 passed |
| Proof-gate rework 1 | `run_tests.py src/hooks/tests` | 3 failed, 1229 passed | 1232 passed |

Every red failure is an `AssertionError` in the rows its task declares; no collection or import error. The rows that
pin today's behaviour passed red. The wave-1 tag grid gained month 12 after the red capture (that row was red on its
`hasattr` assertion before and after; commit f630774).

## CI on the PR (whole-suite verdict)

| Run | Head | Result |
|---|---|---|
| 51439914862 | a048f2f (three waves) | success, 7/7 jobs; `6587 passed`, `1055 passed`, forge 34, forge-gitlab 34 |
| 51454775637 | fa8e07f (rework 1) | success, 7/7 jobs; `6611 passed`, forge 34, forge-gitlab 34; `gate_reinject.py` 100% |

No skip and no xfail in either run. The end-to-end module `src/hooks/tests/test_framework_follow_e2e.py` (AC-6.1)
ran in the `verify (tests)` job with every statement covered: it drives both hosts' real hook entry points through
follow, hold, blocked and diverged against a bare remote, and runs the printed fast-forward.

## Verification

- Round 1 (`verify/verifier-report.md`): CI green, 23 behaviour mutants across three waves all killed; REFUTED R1 to R5
  on error paths no test reached, plus a survivor pinning nothing (`BLOCKED_PATH_LIMIT`). Lanes: security READY (SV1-1
  C: the touched-paths diff lacked `--`, reproduced as exit 128), best-practice READY, test-architect READY, standards
  NOT-READY (ST-V1-B1 positional arguments in the new tests).
- Rework 1 (fa8e07f, DL-015): rows for R1 to R5, the path limit pinned, `--` ending the diff with a red-first row, the
  test call sites named, `utc_stamp`/`contract_version` on the constants. Standards re-review READY
  (`review/standards/verify-02.md`).
- Round 2 (`verify/verifier-report-2.md`): VERIFIED. CI run 51454775637 green; 17 of 17 rework mutants killed (R1 to
  R5, the path limit, the diff without `--`); the 16 refuted lines left the coverage missed list and none joined it;
  the renames changed no assertion.

## Residuals

Design § Residuals, posted on #92; ledger rows written by `memory_compile.py ledger add` for the landing check's short
ref, the reftable fingerprint, the unquoted ref in the printed command, and the best-practice notes C1 to C3
(`--separate-git-dir`, a failed stale check cached, the working-tree note's status without `--no-optional-locks`).

No toolchain path is touched: the T10 pathspec diff against `origin/main` prints nothing.
