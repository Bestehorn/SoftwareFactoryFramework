# Standards review — issue #79 design, iteration 03 (delta, and tasks.md)

Iteration 2's B1 is applied at every site: requirements.md E2E, design.md Testing Strategy and UB-3, and tasks.md F.1.
C1, C2, C3 and D1 are applied as proposed.

### B1 — Wave 1's IMPL tasks depend on IMPL tasks of the same wave, and the names T14 reads from T15 and T16 are not pinned
Severity: B
Location: tasks.md § Wave 1, the `Depends:` of T11, T12, T13 and T14, and the preamble sentence "an IMPL task that reads
another's names reads them as D1 and D3 spell them"; design.md § D1, the paragraph on how IDs follow each forge's
precedent
Defect: T11 depends on T9, T12 on T10, T13 on T9, and T14 on T10, T15 and T16. All of these are IMPL tasks of the same
wave, but a wave's tasks "depend only on earlier waves" so that all of its IMPL tasks go out in one dispatch. The
preamble's fix works for D3's names, because D3 spells each of them. It does not work for the ten family `OP_`
constants that T14 reads from T15 and T16. D1 gives only a pattern ("an `OP_` constant of the record's family module …
(as `create.OP_CREATE_REPOSITORY_BRANCH`)"), and the existing names cannot be derived from the ID:
`gitlab_dedicated.OP_IMPORT_FROM_S3` is `"gitlab-dedicated#import-a-project-from-an-aws-s3-bucket"` (in the module T16
edits), and `branch.OP_DELETE_BRANCH` is `"create#delete-repository-branch"`. T2 writes the IDs as literals, so no
test pins these names. If T14 and T16 run at the same time, they can choose different names, and
`gitlab_api/commands/call.py` then fails at import.
Material-because: unmaintainable-by-rule `.claude/rules/parallel-by-default.md` ("tasks in a wave own disjoint files
and depend only on earlier waves"; also `.claude/specs/_workflow/phases/spec-phase-tasks.md` § Waves).
Proposed-edit: (1) In design.md § D1, after "(as `create.OP_CREATE_REPOSITORY_BRANCH`)", insert ", named `OP_` and
the ID's part after `#` in upper snake case (`create.OP_DELETE_A_TAG`, `gitlab_dedicated.OP_DELETE_PROJECT_WEBHOOK`)".
The tasks.md preamble sentence is then true as written. (2) In tasks.md, change `Depends:` to read: T11 "T1", T12 "T2",
T13 "T1, T3, T5, T7", T14 "T2, T4, T6, T8". The edit is placed in design.md and removes text from tasks.md, which sits
at its cap.

### C1 — The new E2E sentence spells out the sweep's accepted answers instead of naming their symbols
Severity: C
Location: requirements.md § Unchanged behaviour, the E2E paragraph, the parenthesis after "counts one already deleted
as handled"
Defect: "GitHub exit 1 with `HTTP 404`; GitLab `answered 404`, or `answered 400` with "has already been marked for
deletion"" restates the values of `NOT_FOUND_ANSWER` (in both `ephemeral.py`), `BAD_REQUEST_ANSWER` and
`ALREADY_MARKED` (`test/forge_gitlab/ephemeral.py`). These are forge answers, not measurements, so this is not a B. It is
still the restated-constant form that B-DUR replaced for `LEFTOVER_AGE`.
Proposed-edit: replace the parenthesis with "(each `ephemeral.py` `NOT_FOUND_ANSWER`, on GitHub with exit 1; on GitLab
also `BAD_REQUEST_ANSWER` with `ALREADY_MARKED`)".

### D1 — T14 breaks a line early
Severity: D
Location: tasks.md § Wave 1, T14, the line ending "the step after `call_values` and before"
Defect: The rest of tasks.md wraps at 120 columns. This line breaks before `check_parameters`.
Proposed-edit: reflow T14 at 120 columns.

NOT-CLEAN (0 A, 1 B)
