# Spec review — issue-97-comment-marker — tasks iteration 01 (spec-review-agent, report-only, light)

Verdict: READY (0 A, 0 B; 2 C, 2 D)

What holds:
- Every AC-n and UB-n is validated by a TEST task.
- Each wave lists its TEST tasks before its IMPL tasks, and later waves depend only on earlier ones.
- Within each wave, the tasks own disjoint files.
- Every task names Files and Validates. tasks.md is under the tier-M cap and states no line numbers or figures.
- Every named file, symbol and precedent exists or is created by a task.
- The two completeness scans, run over the worktree's registries, give exactly D2's five GitHub ids and ten GitLab ids.
- All five GitHub ids are `Paging.NONE`, so `cmd_call` reaches `registry.send` for each of them.
- `World` builds its own `FakeHost`. 1.3 edits that file, so "taken by `World`" can be implemented.
- The forge suites drive the product wrappers (`test/forge/ephemeral.py` and `test/forge_gitlab/ephemeral.py` `PRODUCT_WRAPPER`).
- Loading `comment_marker.py` by path breaks no rule of the forge layout checks.

### C1 — The preamble says every UB assertion is green before the change; two are not
Severity: C
Location: tasks.md § preamble ("An assertion of an unchanged-behaviour clause (UB-n) is green before and after")
Defect: Two UB assertions are red in wave 1's red run, so the preamble's sentence is false for them:
- 1.1's UB-2 examples call `marked_members` on copies that do not exist yet, so the existence assertion fails first.
- 1.3's UB-5 runs on `MarkingHost`, which reads `ms.marked_text`, so its `hasattr` assertion fails first.
Both fail on an assertion, which is correct. A red-capture check that trusts the sentence would still flag them.
Material-because: risk. A wave-1 red capture can be rejected for tests that are red for the right reason.
Proposed-edit: replace the sentence with "An assertion of an unchanged-behaviour clause (UB-n) that reaches nothing
this change adds is green before and after; one that does (UB-2 through `marked_members`, UB-5 through `MarkingHost`)
is red on the assertion that names what it reaches."

### C2 — The `wait_landed` selection property can be written so that it never fails, or so that it fails falsely
Severity: C
Location: tasks.md § 1.2 ("the `merge-steward:` selection of `wait_landed`"); AC-3.3
Defect: The selection is the local comprehension `said` inside the poll loop of `Steward.wait_landed`
(`src/payload/scripts/merge_steward.py`). Nothing outside the loop can call it. The only trace it leaves is the
excerpt printed after the `returned:` line, cut from the selected comment as stored. On the marked sequence that
excerpt holds the comment-marker line (design D3 says so), so the two printed outputs are not equal. That leaves two
ways to write the property, both wrong:
- copy the `startswith` predicate into the test, which gives a property that cannot fail;
- compare the standard output of the marked and unmarked runs, which gives a false red.
Hypothesis also refuses `capsys` in a `@given` test, a limit already recorded in the docstring of
`test/test_github_api_call_properties.py`.
Material-because: risk. The AC-3.3 oracle for `wait_landed` can end up untested or falsely red.
Proposed-edit: in 1.2 replace "and the `merge-steward:` selection of `wait_landed` give the same on the marked as on
the unmarked sequence" with "give the same on the marked as on the unmarked sequence, and for a PR that left the
queue the excerpt `wait_landed` prints after its `returned:` line is, on the marked sequence, the marked text of the
comment it selects on the unmarked sequence, cut as `wait_landed` cuts it (standard output collected with
`contextlib.redirect_stdout`)".

### D1 — The 1.3 precedent replaces `_pages`, not `_call`
Severity: D
Location: tasks.md § 1.3 ("built with `__new__` and a recording `_call` (as `test_a_failed_deploy_job_allowed_to_fail_is_not_a_failure`)")
Defect: The cited test builds `ms.GitLabAPI.__new__(ms.GitLabAPI)` and assigns `api._pages`. It never replaces
`_call`, so it is a precedent for `__new__` plus an instance-attribute stand-in only.
Material-because: wording.
Proposed-edit: "built with `__new__`, `_call` replaced on the instance by a recorder (as
`test_a_failed_deploy_job_allowed_to_fail_is_not_a_failure` replaces `_pages`)".

### D2 — One suite in the wave-2 preamble has no directory
Severity: D
Location: tasks.md § Wave 2 preamble ("and `test_gitlab_api_call*.py` (UB-4)")
Defect: The GitLab refusal suites are named without their directory, while their GitHub counterparts carry
`src/payload/test/`.
Material-because: wording.
Proposed-edit: "`src/payload/test/test_gitlab_api_call*.py`".

CLEAN
