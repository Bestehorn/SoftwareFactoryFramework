# Standards review — iteration 02 (delta) — issue #186 (tier M)

Lane: standards. Subject: the fix sites of `review/review-latest.md` R1 to R10 and the accepted C/D edits in
`requirements.md` and `design.md` (DL-008 to DL-010).

## Iteration-01 findings

- **B1 FIXED.** C9 now holds the proposed text: the map's `install_mode.py` bullet (`bound_companion`,
  `companion_location`, the `forge`/`forge-gitlab` jobs running `forge_companion_session.py`, the Designs list), the
  `src/hooks/`, `github_api/` and `gitlab_api/` bullets; "the module and `run` docstrings of `gate_claim.py` and the
  module docstring of `gate_filing.py` name the companion branch; the team-mode paragraphs of
  `github_api/commands/claim.py` and `gitlab_api/commands/issue.py` hold only while no companion is bound". It also names
  `install_mode.py`'s `framework-root.json` entry and `GitLabNoCommitRefusedError`'s docstring. § Files lists
  `src/payload/scripts/github_api/commands/claim.py`, `src/payload/scripts/gitlab_api/commands/issue.py` and
  `src/payload/scripts/gitlab_api/errors.py`; the Overview C9 row matches.
- **B2 FIXED.** § Deviations flagged: "`install_mode.remote_location` is a third reader of a remote URL beside
  `merge_steward.host_and_path` and `github_wrapper._detect_repo`. It is not composed on `host_and_path` ... where the
  two GitHub readers differ in text, C3 step 6's `id` reads decide."
- **B3 FIXED.** C8: "`claims_repository`'s body ... moves into `_run_repository(*, repository, name)`, which
  `claims_repository` and `companion_repository` call"; GitLab "`claims_project`'s body moved into
  `_run_project(*, project, path)`, which both call". § Patterns followed names both.
- **C1 FIXED.** § Patterns followed: "the target comparison is #191's on GitHub (`_compare_with_target`, shared by both
  callers); on GitLab, C4 step 6 is its own two-read `id` comparison and `issue._refuse_the_target_as_claims` is
  unchanged."
- **C2 FIXED.** C3 step 1 `Route(owner=owner, repo=repo, claims_place=_refuse_no_commit(…))`, step 7
  `Route(owner=<companion owner>, repo=<companion repo>, claims_place=None)`.
- **C3 FIXED.** C7 intake bullet: "`Target: <target item URL>` ... directly after the template's provenance lines, the
  one line the template does not show".
- **D1 FIXED.** C1: "`run_git(directory=checkout, args=GET_ORIGIN_URL)`, as `_origin_url` reads it".

Checked and conforming in the revision: every symbol the fix sites name exists at the path given
(`install_mode.SHOW_TOPLEVEL`, `_named_directory`, `_companion_problems`, `_target_origin`; `gate_filing.WRAPPER_SCRIPTS`,
`FORGE_CLIS`, `_raw_text_creates`, `_judge_call`, `CreateCall`; `github_wrapper.IMPORT_FAILED_REFUSAL`,
`UNREADABLE_RECORD_REFUSAL`, `_install_mode_for`, `_bind_framework_root`; `issue.OP_RETRIEVE_PROJECT`; the
`ephemeral.py` helpers `claims_repository`, `claims_project`, `_kept_record`, `_delete_owned`, `_write_clone_config`,
`_exclude_config`; `test_gate_filing.py` `FAIL_OPEN_CREATE_TEMPLATES`, `UNSPLITTABLE_CREATE_TEMPLATES`,
`test_committed_install_judges_provenance_as_before`; the UB-1/UB-5/AC-2.1 tests in the two `*_no_commit.py`
modules); every file the revision names is in § Files; every call site the revision writes names its arguments; no
line number, byte count or duration in either spec (the `43 KB` of DL-006 is in the decision log); `requirements.md`
§ Residuals is seven lines.

## New findings

### B1 — design.md § Residuals runs past proportionality.md's ten lines
Severity: B
Location: design.md § Residuals
Defect: The revision added the two devops rows and restated the cross-reference row to three lines, so the section is
  fourteen lines; its first four bullets (the classic token, the token's rights, the claim labels on a claims place,
  Q001's option) restate `requirements.md` § Residuals row for row.
Material-because: unmaintainable-by-rule `proportionality.md` § Scope freeze ("recorded in `## Residuals` (≤ 10
  lines)").
Proposed-edit: delete the four bullets beginning "A companion of another owner needs a classic token", "Neither Rule 8
  nor Rule 9 names", "Claim labels a team took" and "Q001's recommended option reopens", and put in their place the one
  line "- The four residuals of `requirements.md` § Residuals, routed as written there." (the section is then ten
  lines).

### C1 — C4 step 3 reads the working directory's `origin` without naming the reader
Severity: C
Location: design.md § C4, Step 3; § Deviations flagged, first bullet
Defect: R10's text compares the companion host with "that of the working directory's own `origin` as
  `remote_location` reads it", but `remote_location` starts no process and `gitlab_wrapper.py` runs no git today;
  which call reads that URL, and what a failed read or a refused URL leaves, is unstated, beside three existing
  `GET_ORIGIN_URL` readers (`install_mode._origin_url`, `_target_origin`, C1's `companion_location`).
Proposed-edit: "or that of the working directory's own `origin`, read as `companion_location` reads the checkout's
  (`run_git(directory=Path.cwd(), args=GET_ORIGIN_URL)`, then `remote_location` of its first line; a failed read or a
  URL the grammar refuses offers no second host)".

### D1 — A broken wrap in the orchestrator bullet
Severity: D
Location: design.md § C7, the orchestrator's "# The no-commit install" bullet
Defect: The DL-010 edit left "discipline C" and "files through" on two short lines.
Proposed-edit: reflow to "...on companion issue N; discipline C files through `issue-intake-agent`, with N's
  `Target:` URL where N has one; ...".

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY (0 A, 1 B)
