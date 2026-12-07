# Design review — spec-review-agent — iteration 03 (delta; correctness against the code)

Iteration-2 findings: C1 resolved (D3: `gitlab_wrapper.py` imports `TEST_MARKER_OPTION`, `EPHEMERAL_PROJECT_PREFIX`,
`marker_set` and `is_ephemeral_project`; the first two stay read by `_refuse_unless_ephemeral`'s message, so no import
is unused). C2 resolved (Overview). C3 resolved: the E2E paragraph matches `delete_ephemeral` (nothing sent when
`created` is `None`, any non-zero exit raises), `sweep_leftovers` (GitLab skips `record.scheduled`), both
`delete_leftover` and `_already_handled` (exit 1 with `answered 404`, or `answered 400` with `ALREADY_MARKED`); and
`test/forge_gitlab/ephemeral.py` binds `LEFTOVER_AGE = _REUSED.LEFTOVER_AGE`, so one constant names both sweeps. D1 and
D2 resolved. The panel's B-Q (AC-1.2's oracle is AC-2.1's record), B-MAP (neither base bullet holds
`DESTRUCTIVE_OPERATIONS`, `moves an issue`, `workflow run` or `secret`, and `map_bullet` joins wrapped lines with one
space) and B-DUR (no "a day" left in requirements, design or tasks) are resolved. `issue.FIELD_LABELS`,
`repos/remove-collaborator` (`DELETE /repos/{owner}/{repo}/collaborators/{username}`) and `transport.py`
`RESENT_METHODS` hold as cited. Nothing passed earlier is contradicted.

### D1 — AC-1.2's reason names `--query` only; a `--file` member is refused on the base too
Severity: D
Location: design.md § Correctness Properties, AC-1.2
Defect: On the base, `plan#update-an-issue --file labels=<path>` and `tenant-scale#update-a-project --file
visibility=<path>` also exit 2 with nothing sent: `file_member` makes a `Path`, and `prepare_call`'s
`registry.encode` refuses it, since `labels` and `visibility` are `Kind.SCALAR` BODY `Param`s and `_is_scalar` takes
only `str`, `int` and `float`. The record oracle already covers these cases; the stated reason is incomplete.
Proposed-edit: "… because on the base GitLab's `check_parameters` already refuses a body member given with `--query`,
and `registry.encode` a `--file` path given for a scalar member; the same record without them is UB-2's case."

CLEAN
