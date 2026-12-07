# Design review — spec-review-agent — iteration 01 (correctness and completeness against the code)

### B1 — D6 gives both map `call` bullets one sentence, which misstates the GitLab class
Severity: B
Location: design.md § D6, third bullet (`docs/forLLMConsumption.md`); requirements.md § AC-5.2
Defect: D6 tells both bullets that `call` refuses a record that "deletes its branches, tags, releases, webhooks, comments or runs, writes its secrets, or replaces an issue's label set". D1's GitLab table holds no comment, note or pipeline delete and no secret or variable write: `plan#delete-an-issue-note`, `verify#delete-a-pipeline` and `verify#create-a-variable` stay callable, and requirements.md § Residuals names the variable writes as left callable. The sentence also leaves out `plan#move-an-issue`, which the GitLab table does refuse.
Material-because: AC-5.2. The GitLab bullet in the project map, which every agent reads first (`pre-work.md`), would name refusals GitLab's `call` does not make and leave out one it does make. AC-5.2's test only checks that `DESTRUCTIVE_OPERATIONS` is named, so it cannot catch this.
Proposed-edit: replace "each `call` bullet: `call` refuses, exit 2 and nothing sent, a record that deletes, moves or exposes the repository or project, deletes its branches, tags, releases, webhooks, comments or runs, writes its secrets, or replaces an issue's label set" with "the GitHub `call` bullet: `call` refuses, exit 2 and nothing sent, a record that deletes, moves or exposes the repository, deletes its branches, tags, releases, webhooks, comments or workflow runs, writes its secrets, or replaces an issue's label set; the GitLab `call` bullet: a record that deletes, moves or exposes the project, deletes its branches, tags, releases or webhooks, moves an issue to another project, or replaces an issue's label set".

### C1 — AC-2.1's trigger also covers class calls that an earlier step refuses
Severity: C
Location: requirements.md § AC-2.1; design.md § D2
Defect: AC-2.1 starts "WHEN `call` refuses a call of the class". D2 (and UB-4) keep every earlier step's place and message, so those steps refuse some class calls without the reason or the subcommand. Examples: `call repos/delete --input f` is refused by `refuse_raw_body` ("its body is JSON"), and `call tenant-scale#delete-a-project --route-prefix x` by `registry.route`. Nothing is sent in either case.
Proposed-edit: in AC-2.1, replace "WHEN `call` refuses a call of the class" with "WHEN `call` refuses a call because it is of the class (the step design.md D2 adds)".

### C2 — Six GitHub family docstrings will still say `call` sends records it now refuses
Severity: C
Location: design.md § D6, § Files
Defect: `github_api/families/actions.py` and `dependabot.py` say "Every record is … sent by ``call <operation-id>`` (#28); none is gated". `agents.py` says "Every record is sent by ``call``". `codespaces.py` names only `codespaces/export-for-authenticated-user` as refused. `git.py` names only `git/create-ref` and `git/update-ref`. `issues.py` says "Every record but ``issues/create`` is sent by ``call``". D5 fixes the same claim in the `test_github_api_git.py` comment, but D6 leaves these six docstrings as they are. The GitLab family docstrings name only `GATED_OPERATIONS` records and make no "every record" claim, so they stay true.
Proposed-edit: add a D6 bullet: "Each GitHub family docstring that says `call` sends every record of the family, or lists the records `call` refuses (`actions.py`, `agents.py`, `codespaces.py`, `dependabot.py`, `git.py`, `issues.py`), names its records of `DESTRUCTIVE_OPERATIONS` as refused." Add the six files to § Files.

### D1 — D4's gate rule leaves out secrets, but the same table gates four secret writes under it
Severity: D
Location: design.md § D4, the sentence that starts "A record is gated when"
Defect: The rule reads "destroys or moves the repository or project, its history, its access or an issue's label set". The rows below it gate `actions/create-or-update-environment-secret` and three other secret writes. DL-004 states the rule with "secrets" included.
Proposed-edit: change it to "… its history, its access, its secrets or an issue's label set …".

### D2 — The record count in the AC-4.1 property does not add up
Severity: D
Location: design.md § Correctness Properties, AC-4.1
Defect: "three synthetic records per arm (one matching, one not)" accounts for two records, not three.
Proposed-edit: "three synthetic records per arm, one matching and two not, a `DELETE` of a sub-resource and a `GET` among the misses".

### D3 — D1's list of what the GitLab `issue` update verbs send leaves out `state_event`
Severity: D
Location: design.md § D1, the paragraph after the GitLab table
Defect: `issue close` and `issue reopen` send `FIELD_STATE_EVENT` (`commands/issue.py`), but the list stops at `add_labels`, `remove_labels` and `assignee_ids`. The paragraph's point still holds: none of these verbs sends `labels`.
Proposed-edit: "its update verbs send `add_labels`, `remove_labels`, `assignee_ids` and `state_event`, never `labels`."

NOT-CLEAN (0 A, 1 B)
