# Evidence report — issue #191: a team claims issues of a no-commit target on a shared claims place

This is a tier M change, delivered as PR 228.

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — the claims member, the hooks' reader, `issue_of_label` | T1.1–T1.6 | `red/wave-1.txt`: 62 failed, 1278 passed | `green/wave-1.txt`: 1340 passed |
| 2 — the GitHub wrapper in team mode | T2.1, T2.2 | `red/wave-2-github.txt`: 105 failed, 936 passed | `green/wave-2-github.txt`: 1041 passed |
| 2 — the GitLab wrapper in team mode | T2.3, T2.4 | `red/wave-2-gitlab.txt`: 89 failed, 381 passed | `green/wave-2-gitlab.txt`: 470 passed |
| 2 — the claim gate | T2.5, T2.6 | `red/wave-2-hooks.txt`: 3 failed, 382 passed | `green/wave-2-hooks.txt`: 385 passed |
| 3 — the work texts and Rule 8 | T3.1–T3.7 | `red/wave-3.txt`: 9 failed, 1351 passed | `green/wave-3.txt`: 1360 passed |
| 4 — the end-to-end race | T4.1, T4.2 | forge-only modules; they run in the `forge` and `forge-gitlab` jobs | `green/wave-4.txt`: 211 passed |
| Final — the map, the ledger, the checks | F.1–F.3 | — | `green/final.txt`: 619 passed; lint, types and security 5 of 5 passed |
| Verification fixes (DL-020) | V1, V2, V3 | the surviving mutants M11, M12 in `verify-01.md` | `green/verify-rework-1.txt`: 464 passed |
| Trunk merged in (#178, worktree install) | — | — | `green/final-merged.txt`: 1072 passed |

Every red failure is a new or edited test failing on an `AssertionError`; none failed at collection or import
(`review/verify-01.md` section 4). One T2.1 expectation was corrected during wave 2 (DL-018): `_the_target_as`
expected the claims place read twice instead of the place then the target.

## CI verdict

Run 53117543457 on 310f6ac concluded `success`, with all ten jobs green (`ci-verdict.txt`):

| Job | Result |
|---|---|
| verify (tests) | 11,930 passed, plus 1,273 in the second group |
| forge | 59 passed, `test_team_claimers_race_on_the_claims_place` among them |
| forge-gitlab | 52 passed, `test_team_claimers_race_on_the_claims_place` among them |
| e2e | 3 passed |
| installer-e2e (Windows, Ubuntu) | 48 passed each |

No job reported a skipped test. The verification fixes (2fdf365) add tests only. The trunk came in by merge
(6faa621): two conflicts, the map's Designs list and the comment above `RULE_8_TEXT`, each resolved keeping both
sides; the worktree install writes no mode record, so the `claims` member reaches each issue worktree unchanged. The
CI run for the pushed head is recorded on PR 228.

## Verification

- `review/verify-01.md`: REFUTED on V1, V2 and V3, with 10 of 12 mutants killed. Each survivor sat on a fail-closed
  line this change added:
  - V1: GitHub's refusal of an unanswered `repos/get` read of the claims place or the target;
  - V2: GitLab's `issue claims` leaving out a listed item that is no object;
  - V3: `project_number` refusing a boolean project id.
- DL-020 closed all three with tests only.
- `review/verify-02.md`: **VERIFIED**.
  - M11 and both M12 guards, re-applied one at a time, were killed by the new tests alone (8, 2 and 1 failed).
  - The product files are unchanged between 310f6ac and 2fdf365, no assertion was removed or relaxed, and the V3
    test reaches the guard through the shipped `config/gitlab.json` fallback.

## Residuals

Each bullet of the two § Residuals sections is routed as follows:
- to #186: the claims carried over into a companion's tracker;
- to #196: the Kiro work texts;
- to findings-ledger rows (subject "team claims"): the other eleven.
