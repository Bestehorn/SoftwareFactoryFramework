# Standards review — issue #173 design, iteration 01

### S1 — The shipped functions' unit tests sit in another module's test file
Severity: B
Location: design.md § Testing Strategy, `test/test_framework_release.py` list (the `previous_release_tag` property bullet and the AC-3.4 `contract_line` table bullet); § Acceptance Criteria Mapping row AC-3.2 to AC-3.6
Defect: D3 puts `previous_release_tag` and `contract_line` in the shipped `src/payload/scripts/framework_update_issue.py`, but their direct unit tests (the Hypothesis property and the case table) go into `test/test_framework_release.py`, the release tool's test module, not into the test module of the source that defines them.
Material-because: unmaintainable-by-rule `.claude/rules/testing.md`: rule 1 puts tests beside what they test (`src/payload/test/` for the shipped scripts) and rule 3 says a test module covers its source module. The precedent is the same: `release_tag_key`'s Hypothesis property is in `src/payload/test/test_framework_update_check.py` `test_release_tags_order_as_integer_tuples_like_hooklib`, and `src/payload/test/test_framework_update_issue.py` already imports `hypothesis`.
Proposed-edit: Move both bullets, word for word, from the `test/test_framework_release.py` list to the `src/payload/test/test_framework_update_issue.py` list. In the mapping row AC-3.2 to AC-3.6, replace "`test_framework_release.py` tables, property and draft round trip" with "`test_framework_release.py` `check_notes` table and draft round trip; `src/payload/test/test_framework_update_issue.py` `previous_release_tag` property and `contract_line` table".

### S2 — The release workflow uses the product wrapper and does not say it departs from the wrapper rule
Severity: C
Location: design.md § D7, second paragraph; § Security Considerations "Forge calls"
Defect: All three calls against this repository go through `src/payload/scripts/github_wrapper.py`. But `use-git-wrapper-scripts.md` names `scripts/github_wrapper.py` for every operation against this repository's remote, and says the product wrapper reaches sessions only through promotion. D7 gives a reason: the installed `scripts/github_api/commands/call.py` has no `--raw-field-file` (confirmed: no match). It does not say that this departs from the rule, and DL-010 cites the rule as its driver. Whether this conforms is ambiguous, because CLAUDE.md says the toolchain wrapper has been the product wrapper since v2026.11.26.
Proposed-edit: Append to D7's second paragraph: "This departs from the path `use-git-wrapper-scripts.md` names (`scripts/github_wrapper.py`): the product wrapper reads the same credential file, and the installed copy lacks `--raw-field-file`."

### S3 — `ReleaseStepError` claims failures that arrive in another exception family
Severity: C
Location: design.md § D4 "Errors"
Defect: The tree describes `ReleaseStepError` as "a git or forge command failed". But git runs through `framework_update_issue.GitRunner`, whose `check` raises `GitStepError`. `WrapperRunner.run` raises `ForgeCallError` when the wrapper cannot start or times out. Both are `UpdateIssueError`s, so the tree shows one base class for failures that arrive under two (`coding-standards.md` rule 6).
Proposed-edit: Restate the leaf as "`ReleaseStepError` — a forge call exited non-zero, `merge-base --is-ancestor` exited neither 0 nor 1, or the token file could not be written". Restate the sentence after the tree as "A git command that fails or cannot run (`GitStepError`) and a wrapper that cannot start (`ForgeCallError`) arrive as `framework_update_issue.UpdateIssueError`; the command line reports them as exit 1."

### S4 — The list of JSON member constants is incomplete
Severity: C
Location: design.md § D6, closing paragraph "JSON members through constants"
Defect: The list leaves out `workflow_runs`, the member D7 says the runs sit under, and `name` and `body`, which step 10 sends and D12 asserts (`coding-standards.md` rule 1).
Proposed-edit: Add `FIELD_WORKFLOW_RUNS`, `FIELD_NAME`, `FIELD_BODY` to the list.

### S5 — The refusal exceptions' names do not show their parent class
Severity: C
Location: design.md § D4 "Errors"
Defect: `TagNameError`, `TagMissingError`, `NotesError`, `NotOnTrunkError`, `TrunkCiError` and `TagMovedError` sit under `ReleaseRefusedError`, but none of the names contains "Release" or "Refused". `coding-standards.md` rule 9 says the hierarchy must be visible from class names. Conformance is ambiguous: the module the tool reuses has the same pattern (`GitStepError` → `WorktreeError`), while `test/forge/ephemeral.py` follows the rule (`ForgeSuiteError` → `ForgeSetupError`).
Proposed-edit: Rename the refusal leaves to `RefusedTagNameError`, `RefusedTagMissingError`, `RefusedNotesError`, `RefusedNotOnTrunkError`, `RefusedTrunkCiError`, `RefusedReleaseExistsError` and `RefusedTagMovedError` everywhere in design.md (the D4 tree, D6, D12, Testing Strategy).

### S6 — The rollback names a wrapper operation that the wrapper refuses
Severity: C
Location: design.md § Operability, "Rollback"
Defect: The text says "the wrapper's `repos/delete-release` is a destructive, gated operation". `repos/delete-release` is in `DESTRUCTIVE_OPERATIONS` (`REASON_DELETES_A_RELEASE`, and no subcommand sends it). `call` refuses it except on an `sff-test-*` repository under the test marker (`marker_exception`), so no wrapper path deletes a release in this repository. The sentence reads as if one does.
Proposed-edit: "Rollback: `call` refuses `repos/delete-release` (`DESTRUCTIVE_OPERATIONS`; no subcommand sends it), so the operator deletes a wrong release in the repository's web interface; the tag is the operator's as today."

### S7 — D8's "never expanded" statement contradicts its own run line
Severity: C
Location: design.md § D8, second paragraph; § Security Considerations "Untrusted input"
Defect: D8 says "an expression is never expanded into the script", but the same step's `run:` expands `'${{ github.token }}'` into the script, as the Tick step of `templates/ci/github-merge-steward.yml.template` does. The statement holds only for the tag.
Proposed-edit: Replace with "the tag's expression is never expanded into the script (the token's is, in the merge-steward template's form)". In Security Considerations, write "no tag expression inside the script".

### S8 — Some example calls pass arguments by position
Severity: D
Location: design.md § D5 steps 1 and 5; § D6 steps 1 and 5
Defect: `check_tag_name(tag)`, `contract_line(git, location=(), …)` and `check_notes(message, previous=P, …)` pass arguments by position. `coding-standards.md` rule 4 requires named parameters, and D2/D4 declare keyword-only signatures.
Proposed-edit: Write `check_tag_name(tag=tag)`, `contract_line(git=git, location=(), ref=<C>, previous=P)` and `check_notes(message=message, previous=P, contract=…)`.

NOT-CLEAN (0 A, 1 B)
Verdict: NOT-READY
A=0 B=1 C=6 D=1
