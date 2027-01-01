# Review — latest (design iteration 02, delta)

Files reviewed: `requirements.md` and `design.md` after the iteration-01 fixes (DL-014, DL-015). Iteration 01 is summarized at the end.

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| spec-review | READY | 0 | 0 | 1 | 2 |
| test-architect | NOT-READY | 0 | 1 | 6 | 0 |
| standards | READY | 0 | 0 | 1 | 1 |
| security | READY | 0 | 0 | 1 | 0 |
| best-practice | READY (iteration 01) | 0 | 0 | — | — |
| devops | READY (iteration 01) | 0 | 0 | — | — |

**Material findings: 0 A, 1 B. Every iteration-01 finding is resolved.**

- **S1 (test-architect B1).** GitLab's mixed-form target read has no passing case. The fix is to add both mixings to `test_a_mixed_form_target_is_refused_after_one_read`:
  - a numeric place against a path target;
  - a path place against a numeric target.

  In each, the read answers another project's `id` and `path_with_namespace`, and the start then goes on with its own requests and exits 0.

**Restatements applied with S1:**

| Source | Change |
|---|---|
| test-architect C1 | A `403` from the create keeps its own line. |
| test-architect C2, spec-review C1 | "no request after the read that fails". |
| test-architect C3 | The literal words `any other exit` and `standard error`. |
| test-architect C4 | The full AC-6.3 wording is checked. |
| test-architect C5 | The "passes before" marks. |
| test-architect C6 | The read rows of the import tests compare against the run with no record. |
| standards C1 | The `GitLabNoCommitRefusedError` docstring is added to C9. |
| standards D1 | The requirements header names DL-013 and DL-015. |
| spec-review D1, D2 | AC-2.5's GitLab parenthetical and one description of the read's answer. |
| security C1 | One sentence in the Credential bullet: a GitLab project access token reaches one project. The Rule 8 half goes to a ledger residual. |

**Iteration 01:** 0 A and 7 B findings, of which 6 were distinct. R1 to R6 were all applied, together with DL-014, DL-015 and the C and D restatements.

## Iteration 03 (delta, test-architect): READY, 0 A 0 B 0 C 0 D. Every lane READY; design approved 2027-01-01T06:56Z.
