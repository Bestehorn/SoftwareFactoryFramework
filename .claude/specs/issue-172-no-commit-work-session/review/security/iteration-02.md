# Security review — issue #172, design iteration 02 (delta 4090b8c..bb1b689)

## Iteration-01 findings

| Id | Status | Evidence |
|---|---|---|
| B1 | FIXED | AC-6.5: "pushes nothing, opens no pull request and runs no `install_mode.py set`". C3 step 4 `unasked`: "the operator records it with python scripts/install_mode.py set ...". C5 Step 7: "the command the operator runs" and "The session runs no `install_mode.py set`". The missing mechanical stop is a Residual (DL-014), as the scope freeze requires. |
| B2 | FIXED | Glossary: "given no attribute but `description`". C3: exempt only when `description` is the only name the `call.MEMBER_DESTINATIONS` options give (`--query`, `-f`, `-F`, `--raw-field-file`, `--field-file`, `--file`) and no `--input` is given, else `REFUSED`. `test_the_merge_request_update_is_sent_with_description_alone` refuses `state_event` and `--input`. What the description text itself does is C1. |

Iteration-01 C1 to C5 and D1 are applied (Fail direction, the `--endpoint` look-up, the import failure, Bypass, Residuals).

## New findings

### C1 — The exempt update reaches any merge request, and GitLab runs its description's quick actions
Severity: C
Location: requirements.md § Glossary "Refused verb" (the `call` exception); design.md § C3 step 1, `call` bullet; § Residuals
Defect: The classifier reads attribute names only. `--path id` and `--path merge_request_iid`, the record's placeholders, which `check_parameters` accepts, send the description to any merge request the token can write. GitLab also executes the quick actions of a saved description: "Quick actions are executed from both new comments and description, and when you edit existing ones" (GitLab quick-actions doc). So a call that gives only `description` still closes (`/close`), labels (`/label`), assigns (`/assign`, `/assign_reviewer`), approves (`/approve`), retargets (`/target_branch`) or locks (`/lock`). `/merge` does not land: its command runs only when `params[:merge_request_diff_head_sha]` matches the head (`lib/gitlab/quick_actions/merge_request_actions.rb`), and the record does not declare that name, so `check_parameters` refuses it. Closing either gap needs a guard (checking the iid that `mr create` opened, or reading the text), which is scope. Removing the exemption is no fix either: `mr create` takes no description (`gitlab_api/commands/mr.py`), so AC-3.3 would fail on GitLab.
Proposed-edit: Glossary: "... GitLab `ai-coding#update-a-merge-request` given no attribute but `description`, which the texts send only for the merge request `mr create` opened." Residuals gains: "The exempt merge-request update is sent for any merge request the token can write, and GitLab runs the quick actions its description holds (`/close`, `/label`, `/assign`, `/approve`, `/target_branch`, `/lock`); the wrapper reads neither → ledger."

### C2 — The orchestrator's disclosure mapping omits "runs no `install_mode.py set`"
Severity: C
Location: design.md § C5 `issue-work-orchestrator.md`, PR step 3 bullet; § Correctness Properties AC-6.5
Defect: B1's fix states the ban in the work-issue block only. The orchestrator section is the text an autonomous loop runs, and the loop meets the same `unasked` stop on every issue of the clone. That section says only "PR step 3 runs only after the work-issue block's `install_mode.py get --disclosure` check, with its rows", and its phrase test asserts `get --disclosure` only.
Proposed-edit: "PR step 3 runs only after the work-issue block's `install_mode.py get --disclosure` check, with its rows and `AWAITING_USER` lines; the run runs no `install_mode.py set`." AC-6.5's orchestrator tokens in Correctness Properties gain "no `install_mode.py set`".

### C3 — The close-session Step 6 row names a pull request that a disclosure stop does not have
Severity: C
Location: design.md § C5 `close-session.md` block, Step 6 bullet
Defect: After a disclosure stop no pull request exists, yet the bullet's row is `kept for open PR #<n>`. The bullet also leaves "pushes nothing" to the work-issue block, which a standalone `/close-session` does not read, while `close-session.md` Step 6 asserts `git log origin/<branch>..<branch>` empty, and an unpushed branch fails that assertion. The branch is still not pushed: Step 1 resumes the recorded phase, and Step 7's check stops it again.
Proposed-edit: "Step 6 keeps what work-issue's close-out keeps, pushes nothing and releases no claim; its row is ✅ `kept for open PR #<n>`, or ✅ `kept: <the issue's blocked row>` where no pull request was opened."

## Checked and sound

- **Companion creations.** `repos/create-for-authenticated-user` (`POST /user/repos`), `repos/create-in-org` (`POST /orgs/{org}/repos`) and `tenant-scale#create-a-project` (`POST /projects`) each create a new repository or project. None of their body members writes an existing project's issues, merge requests or branches: `import_url`, `mirror` and `template_project_id` pull into the new project. The GitHub `call` has no method or endpoint option, and the GitLab ID is declared on one endpoint. No tracker write and no landing rides on them.
- **The update's other options.** None of them can give an attribute:
  - `--path` names are checked against the placeholders `id` and `merge_request_iid` (`undocumented`);
  - the record declares no `HEADER` parameter, so any `--header` is refused;
  - its path has no route prefix (`registry.route`);
  - it is declared once, so any other `--endpoint` is refused (`registry.lookup`);
  - it has no `content_type`, so `--input` is refused by the classifier and by `refuse_raw_body`.
- **A disclosure-required branch.** The close-out leaves it no path to the target:
  - unbound, there is no spec push;
  - bound, "no target branch is pushed at this step" (work-issue Step 5, the orchestrator's COMPANION SPEC COMMIT);
  - Remote Sync step 2 and Step 6 integrate without pushing;
  - Step 7's first bullet is not run, the check comes before the push, and any other exit stops the step;
  - "pushes nothing" replaces Step 8's "otherwise push, never discard" in the work-issue block, the orchestrator section and `keep-git-clean.md`;
  - every resume (continue-work Step 5, the watchdog, close-session Step 1) re-enters the check;
  - there is no remote branch to keep.

  What is left is a session's own unrefused `git push`, which is text-only: the recorded Residual (DL-010, DL-014).
- No new message carries a token. The E2E second clone's token copy lies under the session workspace, which `remove_tree` removes, as `forge_framework_update.py` `_machine` does.

Verdict: READY
