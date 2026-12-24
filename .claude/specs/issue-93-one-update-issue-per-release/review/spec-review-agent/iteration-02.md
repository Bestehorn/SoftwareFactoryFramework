# Design review, iteration 02 (delta), lane spec-review-agent (issue #93, tier M)

Iteration-01 findings, each checked at its fix site: B1 resolved (AC-5.1 "SHALL claim no update issue with the claim
verb"; D10 "steps 1 to 4 never claim an issue labelled `framework-update`"; the AC-5.1 text oracle names it). B2
resolved (AC-4.2 merges only on 0 or the off status; AC-8.2, D3 and D2's `EXIT_BUSY` row limit the lock to `file` and
`take`; D7's sentence refuses the merge on every other status). B3 resolved (D6 step 4 fetches the branch ref after
`ls-remote`; step 7 maps `merge-base --is-ancestor` 0 / 1 / other; the AC-3.4 case "absent from the taker's clone").
C1 to C5 and D1 resolved (D2 output forms; AC-6.1 and D4 record the label after the write; D10 lock fate, DL-017; D5
fetch with `-c credential.helper= -c core.askPass=`; D6 step 3; AC-3.4 restated).

Fix sites checked with no material defect: `--claim-host` on both release verbs (`claim.py` `OPTION_CLAIM_HOST`,
`gitlab_api/commands/issue.py` `issue release`, `work-issue.md` Step 2); DL-017's kept lock after an exit 1 with no
claim held is safe, since `/close-session` Step 6 releases with `--run-id` and a plain release refuses another
claimer's label with nothing written (`claim.py` docstring, `release-issue`); `credential_helper_arguments`,
`CLONE_GIT_HELPER`, the session-scoped fixtures and their `tempfile.mkdtemp` workspace; `TEST_MARKER_OPTION`
`sff_test_marker` on both wrappers; the E2E order (hold before the race) against D6's call order; a local-path
`update.source_url` passes `_refusals`; the inserted SELECT step against the phrase rows of
`test/test_selection_dependencies.py`.

### C1 — The `_invoke_together` change does not say whether its existing callers keep `directory=`
Severity: C
Location: design.md § Files (`test/forge/ephemeral.py` row), § Testing Strategy (`test/test_forge_support.py`)
Defect: Three existing cases of `test/test_forge_support.py` call `forge._invoke_together(argv_lists=..., directory=tmp_path)`,
and both `run_together` methods pass `directory=self.directory`; the design says only that `_invoke_together` "takes a
working directory per process" and that "`run_together`'s cases keep passing", so a signature that drops `directory=`
breaks the three `_invoke_together` cases, which the text does not name.
Proposed-edit: Testing Strategy, replace "`run_together`'s cases keep passing" with "`run_together`'s cases and the
existing `_invoke_together` cases keep passing unchanged: one `directory` for every argv stays the default".

### C2 — AC-5.1's candidate set is wider than D10's
Severity: C
Location: requirements.md § AC-5.1; design.md § D10 (`SELECT`)
Defect: AC-5.1 selects any open update issue with no live claim and no waiting label, while D10 selects only "the
lowest-numbered open issue of its tag"; with the survivor claimed and a leftover duplicate unclaimed, AC-5.1 selects
the duplicate and `take` refuses it (AC-3.6, exit 16) on every SELECT, while D10 never selects it; D10's sentence also
reads either way ("lowest ... without ... and with no live claim").
Proposed-edit: AC-5.1, replace "an open update issue exists that has no live claim and no
`framework-update-awaiting-approval` label" with "the lowest-numbered open update issue of a tag has no live claim and
no `framework-update-awaiting-approval` label"; D10, replace "The lowest-numbered open issue of its tag labelled
`framework-update`, without" with "The lowest-numbered open issue labelled `framework-update` of its tag, when it is
without".

### D1 — The overview orders `take`'s checks unlike D6
Severity: D
Location: design.md § Overview (`take N: mode, issue, lowest, waiting, ...`)
Defect: D6 step 2 checks the waiting label before the lower-numbered issue, so an issue that is both exits 17; the
overview's order gives 16.
Proposed-edit: "take N: mode, issue, waiting, lowest, claim check, branch read, hold, claim".

### D2 — The E2E script path is relative to the clone
Severity: D
Location: design.md § End-to-end check ("The script runs as `python -X sff_test_marker src/payload/scripts/...`")
Defect: With the clone as working directory, `src/payload/scripts/framework_update_issue.py` does not resolve; the
suites start the product wrapper by its absolute path (`SubprocessWrapperRunner._argv`, `str(PRODUCT_WRAPPER)`).
Proposed-edit: "The script runs as `python -X sff_test_marker <absolute path of src/payload/scripts/framework_update_issue.py> ...`".

### D3 — Operability says a leftover duplicate is never taken; the Residuals say it is
Severity: D
Location: design.md § Operability (first bullet), § Residuals (fourth bullet)
Defect: "stays open and is never taken (AC-3.6)" contradicts "a leftover duplicate is taken once its survivor lands
and closes".
Proposed-edit: Operability, replace "is never taken (AC-3.6)" with "is not taken while its survivor is open (AC-3.6)".

Verdict: READY
