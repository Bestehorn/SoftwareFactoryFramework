# Spec review — issue #101, design iteration 01 (lane: spec-review)

## A

None.

## B

### B1 — A release whose retire answers 404 still runs the issue step, stripping a new claim
Severity: B
Location: design.md § D4 (third bullet), § D6 (third bullet), § Residuals R6
Defect: two releases of one claim (the holder's and a `--claim-host` retire, or the steward's): X retires and clears the issue, a new claimer passes D3 (no label, no legacy marks) and claims, then Y, whose retire answered 404, "still runs" the issue step and removes that claimer's in-progress label and the login's assignment; D3's legacy refusal cannot stop this because X already cleared the marks, so D6's "There is no takeover race" is false.
Material-because: issue AC-3 ("keeping every other claimant's ... label and assignee"); wrong-behaviour: the new holder's step-8 re-read fails and it exits 1 holding the claim (R2), or it works an issue showing no claim.
Proposed-edit: D4: replace "A `404` on the retire means another release retired it; the issue step still runs." with "A `404` on the retire means another release retired it and clears the issue itself; this release writes nothing more and exits 0." (AC-3.1: append "; a retire that finds the label already deleted writes nothing more"). D6: replace "There is no takeover race: ... ordered by the create (D1)." with "A start is refused while the claim label exists or the issue carries a legacy claim (D3), and starters are ordered by the create (D1); R6 names what remains." R6: append "; likewise a start whose issue read precedes a whole claim and retire can create its label before that release's issue step."

### B2 — D3 step 3 names `_claim_is_held_by_another`, which refuses the holder's own re-run
Severity: B
Location: design.md § D3 step 3 and its closing paragraph; requirements.md AC-1.4
Defect: `claim.py` `_claim_is_held_by_another` is True also for the `in-progress` label with the login not assigned; when step 7's `issues/add-labels` lands and `issues/add-assignees` fails, the label names this claimer, yet the re-run is refused at step 3 ("already claimed by another worker") unless `--force`.
Material-because: AC-1.4 (the holder's re-run exits 0) contradicted; D3's recovery path for a failure after step 5 cannot run.
Proposed-edit: step 3: "GitHub refuses an assignee other than the login unless `--force` (the assignee test of `_claim_is_held_by_another` only); the `in-progress` label without the login's assignment is decided by step 4's table."

### B3 — Two shipped texts keep telling agents to release without the run id
Severity: B
Location: design.md § D10 ("Unchanged, as no statement there becomes false")
Defect: `clients/claude/rules/issue-tracking.md` Claiming says "Release an unactionable claim with `issue release <iid>`" and `prompts/setup-kiro.txt`'s issue-tracking text says "`issue release` to drop a claim you can't act on now"; that release now runs as run `unnamed`, so for every claim the texts make with `--run-id <run id>` it is AC-3.2's refusal: exit 1, nothing written, the claim left live.
Material-because: wrong-behaviour — an always-loaded rule instructs a release the wrapper refuses; prompt.md changes such texts "where a statement becomes false".
Proposed-edit: move both from D10's "Unchanged" paragraph into its list: "`clients/claude/rules/issue-tracking.md` Claiming and the issue-tracking text of `prompts/setup-kiro.txt`: the claim and the release run with `--run-id <run id>`."

### B4 — The close-session Step 6 rewrite breaks a `PRESENT_ROWS` row no list names
Severity: B
Location: requirements.md § Tests whose expectation changes; design.md § D8 (last bullet)
Defect: `test/test_wrapper_verb_instructions.py` `PRESENT_ROWS` holds `(STEP_6_CLAUDE, "issue label-remove")`, asserted by `test_a_site_names_the_forge_spelling`; D10 replaces Step 6's `label-remove` removal with the release verb, which drops that phrase.
Material-because: regression, and unmaintainable-by-rule `tests-must-not-fail.md` — the test fails and the spec gives no authority to change it.
Proposed-edit: append to both lists: "the `PRESENT_ROWS` row `(STEP_6_CLAUDE, "issue label-remove")` becomes `(STEP_6_CLAUDE, "issue release")`, as Step 6 now names the release verb."

### B5 — The forge test never shows a claimer's own release
Severity: B
Location: design.md § D9, § Testing Strategy (forge line), § Acceptance Criteria Mapping (AC-3.1–AC-3.5 row)
Defect: issue AC-3 requires the release behaviour "as the race test shows"; D9 shows another claimer's refused release (AC-3.2) and `--claim-host` (AC-3.4, AC-3.5) but no holder's plain release (AC-3.1), while the mapping row claims forge coverage for AC-3.1 to AC-3.5.
Material-because: issue AC-3 not tested as the ask states.
Proposed-edit: end `test_retire_by_host` with "; that new claimer's plain release (its own `--host` and `--run-id`) exits 0, after which the claim label, the in-progress label and the assignment are gone (AC-3.1)"; add AC-3.1 to the Testing Strategy forge line; mapping row tests: "golden release, GitLab release; forge for AC-3.1, AC-3.2, AC-3.4, AC-3.5".

## C

- C1 — design.md § D10 (work-issue Step 8, orchestrator RESOLVE): releasing before the close leaves X open and unclaimed between the two calls, so another host can claim a resolved issue; today's Step 8 close-out removes the marker after the close. Edit: "close X, then release the claim" (D4 has no open-state check).
- C2 — design.md § D7: `merge_steward.py` `http_json` answers `{}` for a `DELETE` that gets 404 ("404 on a DELETE is success"); no `HostError` is raised. Edit: "a `404` answers `{}` (`http_json`), meaning there was none".
- C3 — design.md § D9 `test_concurrent_claimers_leave_one_holder` asserts one claim record comment right after the race, from the comment list DL-002's research found to miss a just-created comment for seconds. Edit: "re-reads the comments, bounded, until a claim record comment appears, then holds exactly one".
- C4 — requirements.md § Tests whose expectation changes, design.md § D8: fork parity compares output, exit code and non-`GET` requests (`test_github_wrapper_fork_parity.py` docstring), so a claim-check case with no claim label still matches the fork; marking it `c_only` drops its UB-1 parity check. Edit: "is `c_only` where its output or a non-`GET` request differs from the fork's".
- C5 — requirements.md § Overview: the issue's Ask ties the switch to recording it on P (#89); no artefact says it is posted. Edit: "...(DL-002), the switch recorded on #89 as the issue's Ask requires".
- C6 — requirements.md AC-1.5 vs design.md § D4 (`--claim-host` does not read `--host`/`--run-id`). Edit AC-1.5: "IF a value the verb uses, given or defaulted, is not a valid claimer id, ...".

## D

- D1 — design.md § D8 table: "its `release` alias and nested `issue release`" — the alias is the nested spelling (`claim.py` `CMD_ISSUE_GROUP_RELEASE`, `RELEASE_ALIAS_HELP`). Edit: "GitHub `release-issue` and its nested alias `issue release`".

NOT-CLEAN (0 A, 5 B)

Verdict: NOT-READY
A: 0 B: 5 C: 6 D: 1
