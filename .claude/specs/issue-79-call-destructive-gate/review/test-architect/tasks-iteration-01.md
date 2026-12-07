# Test architect — tasks review, iteration 01 (whole)

Reviewed: `tasks.md` against `requirements.md`, `design.md` and the base code in the worktree.

## Findings

### B1 — IMPL tasks depend on IMPL tasks of their own wave, and T14 cannot read T15's and T16's names
Severity: B
Location: tasks.md § Wave 1, T11 to T16
Defect: Wave 1 "is dispatched whole", yet T11 depends on T9, T12 on T10, T13 on T9, and T14 on T10, T15 and T16, all
tasks of the same wave. The preamble's "reads them as D1 and D3 spell them" does not cover T15's and T16's `OP_`
constants. Neither D1 ("an `OP_` constant of the record's family module") nor any task spells them, and the anchor is
not always the name (`gitlab_dedicated.OP_IMPORT_FROM_S3` is `gitlab-dedicated#import-a-project-from-an-aws-s3-bucket`).
So when the wave is dispatched whole, T14 has to guess ten names that the green run checks at import.
Material-because: unmaintainable-by-rule `parallel-by-default.md` ("tasks in a wave own disjoint files and depend only
on earlier waves").
Proposed-edit:
- T15: replace "the `OP_` constants of" with "`create.OP_DELETE_ALL_MERGED_BRANCHES`, `create.OP_DELETE_A_TAG`,
  `plan.OP_MOVE_AN_ISSUE` and `verify.OP_DELETE_A_RELEASE`, the constants of".
- T16: replace "the same for" with "`tenant_scale.OP_DELETE_A_PROJECT`, `OP_TRANSFER_A_PROJECT_TO_A_NEW_NAMESPACE`,
  `OP_TRANSFER_A_PROJECT_TO_A_GROUP`, `OP_UPDATE_A_PROJECT`, `OP_UPLOAD_A_PROJECT_AVATAR` and
  `gitlab_dedicated.OP_DELETE_PROJECT_WEBHOOK`, the same for".
- T14: replace "T15's and T16's family constants" with "the family constants T15 and T16 name".
- Depends: T11 "T1", T12 "T2", T13 "T1, T3, T5, T7", T14 "T2, T4, T6, T8".

### C1 — T2's red statement is wrong for `--file` and for a non-scalar `-F`
Severity: C
Location: tasks.md § Wave 1, T2 "Red"
Defect: "as T1, but the `--query` member cases" implies that the base sends the `--file` cases. It does not.
`registry.encode` (`_declared_values`, `KIND_ACCEPTS`) refuses a `pathlib.Path`, or a JSON list, given for `labels` or
`visibility`, both `Kind.SCALAR`, so those cases exit 2 with nothing sent on the base (`test_gitlab_api_call.py`
`ShapeCase` `--file title=…`, kind `SCALAR`). The cases are still red on the right assertion, because T2 asserts
AC-2.1's record for every case and the base's message lacks it.
Proposed-edit: replace "but the `--query` member cases: on the base `check_parameters` already refuses a body member
given with `--query` (exit 2, nothing sent), so they are red" with "but the `--query` and `--file` member cases, and a
`-F` value that is not a JSON scalar: on the base `check_parameters` already refuses a body member given with
`--query`, and `registry.encode` refuses a path or a non-scalar value for a SCALAR member (exit 2, nothing sent), so
they are red".

### C2 — T17 and T18 claim AC-5.1, which no test of theirs checks
Severity: C
Location: tasks.md § Wave 1, T17, T18 "Validates"
Defect: AC-5.1 names the two `call.py` module docstrings and the usage text, which T1 and T2 read. The GitHub family
docstrings are D6 text that no TEST task reads. "Validates: AC-5.1" on T17 and T18 therefore names a check that does
not exist.
Proposed-edit: in T17 and T18, replace "Validates: AC-5.1." with "Validates: none (D6; AC-5.1's tests read the
`call.py` docstrings and the usage text)."

### D1 — T1's red statement leaves out the AC-4.1 base scan
Severity: D
Location: tasks.md § Wave 1, T1 "Red"
Defect: AC-4.1's base-registry inclusion check also passes on the base by design, because it reads the unchanged
registry. Proposed-edit: replace "AC-1.4's sent cases and AC-4.1's synthetic cases pass" with "AC-1.4's sent cases and
AC-4.1's synthetic and base-scan cases pass".

## Checked and true

- TEST before IMPL: T1 to T8 are the TEST tasks, and every IMPL task (T9 to T19) depends on the TEST task of its files.
  All files in the wave are disjoint.
- T1 red: the base sends every GitHub class call (`check_call` judges names only, not value shapes). The fake host
  `pytest.fail`s an unrouted request. Neither `call.py` docstring holds `DESTRUCTIVE_OPERATIONS` or `sff-test-`, and
  neither usage text names `repos/delete` or `tenant-scale#delete-a-project`. Under the marker, the entry guards judge
  only the origin or the configured project (`_refuse_unless_ephemeral`), so `--path repo=SoftwareFactoryFramework`,
  `--path id=12345`, `--path id=bestehorn-sff-test/other` and `tenant-scale#transfer-a-project-to-a-group` are sent on
  the base, and those cases are red.
- T3 and T4 green on the base: `repos/delete-branch-protection` has `multi_segment` `branch`, so `feature/topic` is kept
  as `/branches/feature/topic/protection`, and `create#unprotect-repository-branches-1` is
  `DELETE /projects/:id/protected_branches/:name`. Neither is matched by AC-4.1 or in D1, and T13's and T14's green runs
  falsify them.
- T5 and T6 red: neither map bullet holds `DESTRUCTIVE_OPERATIONS`, `workflow run`, `secret` or `moves an issue`.
- T7 and T8: the base sends both calls (no value is judged before the request), and after the change no earlier step
  reads a value, so the property's message is the same for any text.
- D5 is complete: of the existing tests, only its rows send a class call. The other `issues/update`, `repos/update`
  and `plan#update-an-issue` rows give no gated member, or are refused earlier than the class step (`--input` by
  `refuse_raw_body`, argparse usage errors).
- F.1 names the CI jobs `forge` and `forge-gitlab` and their `run_tests.py` lines. F.2 and the Notes name the existing
  tests that hold UB-1 and UB-5, and the green run line includes them.

## Coverage

| Criterion | TEST / VERIFY task(s) | Status |
|---|---|---|
| AC-1.1 | T1, T2 | COVERED |
| AC-1.2 | T1, T2 (AC-2.1's record every case) | COVERED |
| AC-1.3 | T1, T2 | COVERED |
| AC-1.4 | T1, T2, F.1 | COVERED |
| AC-2.1 | T1, T2 | COVERED |
| AC-2.2 | T7, T8 | COVERED |
| AC-3.1 | T1, T2 | COVERED |
| AC-3.2 | T1, T2 | COVERED |
| AC-4.1 | T1, T2 | COVERED |
| AC-4.2 | T1, T2 | COVERED |
| AC-5.1 | T1, T2 | COVERED |
| AC-5.2 | T5, T6; `test_llm_map_within_cap` on the green run | COVERED |
| UB-1 | F.2 (named golden and compatibility cases, green run) | COVERED |
| UB-2 | T1 to T6 | COVERED |
| UB-3 | T1, T2, F.1, F.2 | COVERED |
| UB-4 | T3, T4, F.2 | COVERED |
| UB-5 | F.2 (named standard-library tests, green run) | COVERED |

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B); 17 COVERED, 0 GAP.
