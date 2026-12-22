# Review — issue #101, design iteration 01 (consolidated)

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| spec-review | NOT-READY | 0 | 5 | 6 | 1 |
| test-architect | NOT-READY | 0 | 8 | 4 | 2 |
| standards | NOT-READY | 0 | 3 | 3 | 1 |
| best-practice | NOT-READY | 0 | 1 | 3 | 0 |
| security | READY | 0 | 0 | 2 | 1 |
| devops | NOT-READY | 0 | 2 | 3 | 1 |
| **Total** | **NOT-READY** | **0** | **19** | **21** | **6** |

Every B is to be fixed in iteration 02 by restating or removing spec text (scope frozen). Overlaps, merged:

- Hypothesis placement: standards B1 = test-architect B1 → P4 moves to `test/`.
- Close-session Step 6 `PRESENT_ROWS`: spec-review B4 = test-architect B6.
- The takeover / stuck-claim route: devops B2 and test-architect B5 (one restatement of D10 and AC-5.2 that names the
  `--claim-host` form's own rule and the legacy-claim / unreadable-label routes).
- Breaking change flagged: devops B1 and standards C3 (one Rollout restatement, both directions, plus rollback).
- 404 on a steward `DELETE`: spec-review C2 = devops D1 (`http_json` answers `{}`).
- AC-5 tests: test-architect B4 and standards C1 — express each site check where the existing
  `test/test_wrapper_verb_instructions.py` rows fit; keep a new module only for what rows cannot say; B4's gaps
  (the host statement, a close/removal site that never runs the release verb) must be covered either way.

Conductor's calls on the C/D findings: apply every C and D whose fix is a restatement of existing text (spec-review
C1–C6, security C1–C2 and D1, best-practice C1–C3, devops C1–C3, standards C2 and D1, the test-architect C/D items);
a C that would add a mechanism goes to `## Residuals` instead.
