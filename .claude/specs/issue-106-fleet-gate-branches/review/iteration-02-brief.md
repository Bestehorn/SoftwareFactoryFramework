# Design review iteration 02 — delta brief (issue #106)

Iteration 01 raised 15 A/B findings across six lanes, grouped into seven root causes. The revision restated or
removed text only (scope frozen). A delta lane re-checks its own iteration-01 A/B findings against the revised
`requirements.md` and `design.md`, and looks for any defect the revision itself introduced. It does not re-review
unchanged text.

| # | Root cause | Findings | Revision |
|---|---|---|---|
| 1 | The stop gate's scanner read words before bash expands them | best-practice A1, security B1 | `$` is forbidden anywhere; unquoted `{ } * ? [` are forbidden. Restated in the Glossary, AC-3.3, D5, D6, Security. The exploit strings are refused rows. |
| 2 | P-AC3's generator emitted `$(` | spec-review A1, test-architect A1, best-practice A2 | `$` is dropped from the `MESSAGE` alphabet. |
| 3 | A Hypothesis property sat in the shipped hook suite | spec-review B1, test-architect B1, standards S-B1, devops B1 | P-AC3 moves to the unshipped `test/test_gate_fleet_stop_properties.py`, which loads the gate by path. |
| 4 | The session-start control could not print `merge --ff-only` | test-architect A2 | Both tests also replace `lib.framework_follow_verdict` to answer FOLLOW. |
| 5 | AC-1.3 contradicted AC-5.2 | spec-review B2 | AC-1.3's issue-loop clause applies in the fleet mode only. |
| 6 | Oracle gaps | test-architect B2, B3, B4 | MODE `SINGLE_ISSUE` is tested at all four call sites. The texts are asserted by literal phrases, including the lag line. The "same as today" tests compare decision-log decisions and the files written. |
| 7 | The E2E paragraph overclaimed dispatch | devops B2, test-architect C7 | Both park tests run through `hooks.dispatch`; the E2E line names the four dispatcher tests and the `verify` job's `tests` leg. |

The C and D items applied, and the residuals, are listed in `decisions/decision-log.md` DL-010 and DL-011.
