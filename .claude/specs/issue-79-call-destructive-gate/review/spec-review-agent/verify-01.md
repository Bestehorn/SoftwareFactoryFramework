# VERIFY 01 — spec-review-agent, correctness lane (diff 3186d59..9d184dd)

### D1 — Four GitLab family comments cite AC-1.1 for records that AC-1.3 gates
Severity: D
Location: `src/payload/scripts/gitlab_api/families/create.py`, `verify.py`, `gitlab_dedicated.py`, `tenant_scale.py` § the comments above the new `OP_` constants (design D6)
Defect: The comments over `OP_DELETE_A_TAG` ("(issue #79 AC-1.1)"), `OP_DELETE_A_RELEASE` ("(issue #79 AC-1.1)"), `OP_DELETE_PROJECT_WEBHOOK` ("(issue #79 AC-1.1)") and `OP_UPLOAD_A_PROJECT_AVATAR` ("(issue #79 AC-1.1, AC-1.2)") cite the wrong criterion. None of these records is in AC-1.1's GitLab list or AC-1.2's. They are design D4's "gate" rows, so AC-1.3 covers them, and tasks T15 and T16 already say AC-1.3.
Material-because: wording only; the code is correct.
Proposed-edit: create.py `(issue #79 AC-1.1)` → `(issue #79 AC-1.1, AC-1.3)`; verify.py and gitlab_dedicated.py `(issue #79 AC-1.1)` → `(issue #79 AC-1.3)`; tenant_scale.py `(issue #79 AC-1.1, AC-1.2)` → `(issue #79 AC-1.1 to AC-1.3)`.

### D2 — `plan.py`'s module docstring still says `call` sends every record of the family
Severity: D
Location: `src/payload/scripts/gitlab_api/families/plan.py` § module docstring ("The others, in page order, give every other section of the page … a record that ``call`` sends")
Defect: The docstring lists the `GATED_OPERATIONS` exceptions (`OP_CLONE_AN_ISSUE`, `OP_CREATE_A_MERGE_REQUEST_NOTE`). It does not name `plan#move-an-issue`, which `call` now refuses, or `plan#update-an-issue` given `labels`, which `call` now refuses unless the marker exception holds. The GitHub family docstrings got this sentence in D6; this one did not.
Material-because: wording only; the comment above `OP_MOVE_AN_ISSUE` already states the refusal.
Proposed-edit: after "…before any request is sent (issue #15 AC-3)." insert: "``call`` also refuses ``plan#move-an-issue`` (``OP_MOVE_AN_ISSUE``), and ``plan#update-an-issue`` given ``labels``, by ``commands/call.py`` ``DESTRUCTIVE_OPERATIONS`` (issue #79), unless the test marker is set and the call's ``id`` is a ``<namespace>/sff-test-*`` path."

Checked with nothing found:
- D1 tables against both `DESTRUCTIVE_OPERATIONS`: every ID, reason, subcommand and member matches. GitHub uses literals. GitLab reads `branch.OP_DELETE_BRANCH` and `branch.COMMAND` (`delete-branch`), `issue.OP_UPDATE_ISSUE` and `issue.FIELD_LABELS`, and the family `OP_` constants D1 names, and every record's `operation_id` reads its constant.
- D2 step order in `cmd_call` and `prepare_call`. GitHub `-f` and `-F` share `ARG_MEMBERS`. GitLab `-f` and `-F` share `ARG_FIELDS`, and `MEMBER_DESTINATIONS` adds `--query` and `--file`, each read through `registry.attribute_name`. The message texts equal D2's four examples. No member record has a `content_type`.
- D3: both `_common.py` hold the moved names with the base bodies. Both entry scripts bind `_test_marker_set` (and on GitLab `_is_ephemeral_project`), and every imported name is used. GitLab no longer defines `PROJECT_PATH_SEPARATOR`, and no test reads it from the wrapper. The guards are unchanged.
- D5: the edited rows match the design.
- D6: the docstrings, the usage blocks, the `Layout` sentence, the six GitHub family docstrings and the map sentences are all present.
- Nothing outside design § Files changes except `docs/findings-ledger.md`. It holds four rows for requirements § Residuals, and `issue-filing-discipline.md` requires them in this change. No subcommand module, `ephemeral.py` or toolchain file is touched.

CLEAN
