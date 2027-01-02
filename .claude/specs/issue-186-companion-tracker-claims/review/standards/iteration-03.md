# Standards review — iteration 03 (delta) — issue #186 (tier M)

Lane: standards. Subject: the fix sites of `review/review-latest.md` S1 to S5, the accepted C/D edits, and DL-012 and
DL-013 in `requirements.md` and `design.md`.

## Iteration-02 findings

- **B1 FIXED.** design.md § Residuals is ten physical lines. Its first bullet is "The four residuals of
  `requirements.md` § Residuals, routed as written there.", and `requirements.md` § Residuals holds those four, each
  routed (three "ledger", one "routed with Q001's answer"). The rows iteration 02 counted keep their routing: the
  body-names-a-target-object row "→ ledger", the cross-reference row (cut to two lines) "AC-9.1 leaves system notes
  out → ledger", the `Refs #X` row "→ ledger (DL-007)", and both devops rows "→ ledger". S5's new row, "A former name
  another repository or project claims before the companion's next tracker verb takes its writes → ledger", is
  within the ten lines. No routing was dropped.
- **C1 FIXED.** C4 step 3 now reads: "read as `companion_location` reads the checkout's:
  `run_git(directory=Path.cwd(), args=GET_ORIGIN_URL)`, then `remote_location` of its first line; a failed read or a
  URL the grammar refuses offers no second host, and `gitlab.hostname`'s alone is compared." Checked against the code:
  `install_mode.run_git(*, directory, args, ...)`, `GitRun.first_line` and `GET_ORIGIN_URL` exist, and
  `_target_origin` and `_origin_url` already use them in that shape. `gitlab_wrapper.py` already imports `Path` and
  reaches `install_mode` through `_install_mode_module`.
- **D1 FIXED.** In C7's orchestrator bullet the words "on companion issue N; discipline C" and "files through
  `issue-intake-agent`, with N's `Target:` URL where N has one; PR step 4 uses the" now run at full width.

What else the revision touched also conforms:
- Every symbol S1 to S5 names exists at the path given: `test_gate_filing.py` `ALLOW_TEMPLATES`, `BLOCK_TEMPLATES`,
  `FAIL_OPEN_CREATE_TEMPLATES`, `UNSPLITTABLE_CREATE_TEMPLATES` and `test_committed_install_judges_provenance_as_before`;
  `issue.OP_RETRIEVE_PROJECT`; `github_wrapper.NO_INTEGER_ID`, `NO_ANSWER` and `FIELD_ID`.
- Every call the revision writes names its arguments: `run_git(directory=…, args=…)`, `Route(…=…)`,
  `RemoteLocation(host=…, parts=…)` and `Transport(token=token)`.
- § Files holds every file S1 to S5 touch: both wrappers, `gitlab_api/commands/issue.py`, `test_gate_filing.py`,
  `test_companion_texts.py` and the new `test_gitlab_wrapper_companion.py`. The file of S3's
  `test_a_companion_on_the_target_origin_host_is_named` is named in § Acceptance Criteria Mapping.
- The revision adds no line number, byte count or duration. HTTP statuses (`301`, `404`, `5xx`) and the property's
  "two or more characters" are domain conditions, not measurements.
- Step 6 cites docs.github.com for `full_name` because `docs/api-reference/github/rest/repos.md` lists `full_name` only
  as a `sort` value.

## New findings

### C1 — Step 6's new problem text and compared field have no constant names
Severity: C
Location: design.md § C3, Step 6; § C4, Step 6; § Error handling, the `{problem}` sentence
Defect: S5's text gives the new problem as a literal, "`it answers as <full_name>, a name its origin does not hold`".
  It also names the answer members `full_name` and `path_with_namespace` without their constants. Every other
  problem and member in this comparison has one: `NO_INTEGER_ID`, `NO_ANSWER` and `FIELD_ID` in `github_wrapper.py`,
  and the existing `FIELD_PATH_WITH_NAMESPACE` in `gitlab_api/commands/issue.py`. `coding-standards.md` rule 1 binds
  the code whatever the design says, so this is a clarification, not a violation.
Proposed-edit: in C3 step 6, "a companion answer whose `full_name` (`FIELD_FULL_NAME`, a required string, …) … is
  `COMPANION_UNCOMPARED_REFUSAL`, the problem `NAME_NOT_HELD` (`it answers as {name}, a name its origin does not
  hold`)". In C4 step 6, "whose `path_with_namespace` (`issue.FIELD_PATH_WITH_NAMESPACE`) … the problem `NAME_NOT_HELD`
  of `gitlab_wrapper.py`". In § Error handling, "or C3 step 6's `NAME_NOT_HELD`".

CLEAN

Verdict: READY
