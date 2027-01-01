# Security review — issue #172, design iteration 01

### B1 — The disclosure refusal hands the session the command that lifts it
Severity: B
Location: design.md § C3 step 4 (`unasked`); requirements.md § AC-6.5; design.md § C5 `work-issue.md` Step 7 `unasked` bullet
Defect: The `unasked` refusal and the `AWAITING_USER` line name `install_mode.py set --mode no-commit --disclosure <required|not-required>` as the remedy, nothing reserves that command to the operator, and neither `install_mode.py set` nor any gate (no `gate_*.py` reads `install_mode`) stops a session from running it, so a session at the stop can record `not-required` itself, then push and open the pull request.
Material-because: security — the AC-6.4 refusal is the disclosure control's only mechanical stop (the push stop is text-only, DL-010), and the session it stops lifts it with one local, unrefused command, so a target that requires a disclosure receives an undisclosed pull request (Requirement 6: "the framework writes no disclosure"; #166 decision 5).
Proposed-edit: AC-6.5: "On anything but `not-required` it pushes nothing, opens no pull request and runs no `install_mode.py set`." C3 step 4 `unasked`: "`<verb>: this clone records no disclosure answer (<record>): the operator records it with python scripts/install_mode.py set --mode no-commit --disclosure <required|not-required>; nothing was sent`". C5 Step 7 `unasked` bullet: "... an `AWAITING_USER` line naming the branch, the worktree and the command the operator runs, `install_mode.py set --mode no-commit --disclosure <required|not-required>`; the session runs no `install_mode.py set`."

### B2 — The GitLab merge-request update exemption admits every member of the record
Severity: B
Location: requirements.md § Glossary "Refused verb" (the `call` exception); design.md § C3 step 1, `call` bullet
Defect: `ai-coding#update-a-merge-request` is exempt by ID, but the record (`PUT /projects/:id/merge_requests/:merge_request_iid`, its registry params) takes `state_event` (close, reopen), `labels`, `add_labels`, `remove_labels`, `assignee_ids`, `reviewer_ids`, `milestone_id`, `target_branch` and `discussion_locked` besides `description`, on any `merge_request_iid`; the stated purpose is the description alone, which is all the PR steps send (`work-issue.md` Step 7 and the orchestrator's PR step: `--raw-field-file description=<path>`), while the orchestrator's framework-update close already sends the same record with `-f state_event=close`.
Material-because: security — a `call` of the exempt record closes, relabels, reassigns or retargets a merge request on the target's tracker from a no-commit clone, a tracker write AC-1.1 refuses and the Security Considerations' "fails closed" does not admit.
Proposed-edit: Glossary: "... except GitLab `ai-coding#update-a-merge-request` given no attribute but `description`, which sets the description of the merge request `mr create` opened." C3: "GitLab's `ai-coding#update-a-merge-request` is not refused when `description` is the only attribute its `-f`, `-F`, `--raw-field-file`, `--field-file` and `--file` options give; with any other it is `REFUSED`." Correctness Properties AC-1.1: "`test_the_merge_request_update_record_is_not_refused` gives `description` only, and gives `state_event` to assert the refusal (GitLab)."

### C1 — A git failure reads as committed in the wrapper
Severity: C
Location: design.md § C3 step 2; § Security Considerations "Fail direction"
Defect: The GitHub wrapper reaches `Clone.at` only after `_detect_repo` read `.git/config`, so its `NotAGitRepositoryError` branch is taken only when `git rev-parse --git-common-dir` cannot start, exceeds `GIT_TIMEOUT_SECONDS` or exits non-zero (`framework_update_check.common_git_dir`); the refused verb is then sent. Refusing there changes UB-1 for a committed clone whose git fails, so the fix is to state it.
Proposed-edit: "Fail direction" gains: "A clone whose `git rev-parse --git-common-dir` fails reads as having no record in the wrapper, and a refused verb is sent."

### C2 — GitLab's look-up omits `--endpoint`
Severity: C
Location: design.md § C3 step 1, `call` bullet; § Security Considerations "Input"
Defect: The handler looks the record up on the call's endpoint (`prepare_call`: `registry.lookup(operation_id=..., endpoint=endpoint)`); C3 names `registry.lookup` alone, which returns the base endpoint, so "an ID resolves to the same record in both" is false for `--endpoint`. The class still agrees today: of 1,943 GitLab IDs, 45 declare several endpoints and one mixes methods (`software-supply-chain-security#set-your-user-status`, PUT and PATCH), none a GET with a write.
Proposed-edit: "GitLab `registry.lookup` on the `--endpoint` the call gives, as `prepare_call` looks it up."

### C3 — An import failure of `install_mode` other than its absence is unstated
Severity: C
Location: design.md § C3 step 2
Defect: Step 2 returns where the module is absent "as `run_tests.py` `install_mode_module` does", which raises for any other failure (a missing `framework_update_check` or `suite_semaphore`, a syntax error); neither wrapper's `main` catches that raise, so the run ends in a traceback and exit 1 — nothing sent, but not AC-1.1's one line and exit 2.
Proposed-edit: "Any other failure of the import refuses a `REFUSED` or `OPENS_PULL` verb with exit 2, naming the import error."

### C4 — The steward's direct subcommands are an unnamed bypass
Severity: C
Location: design.md § Data flow item 7; § Security Considerations "Bypass"
Defect: `python scripts/merge_steward.py record-landing <PR>` (work-issue Step 8 direct mode, orchestrator MERGE_CLEANUP) reads the token itself and posts on the pull request and every issue it references (`Steward.record_landing`, `record_issue_landings`) outside any wrapper. The no-commit blocks skip Step 8, but item 7 ("nothing reaches the forge") and "Bypass" do not name it.
Proposed-edit: "Bypass" gains: "nor a direct run of `scripts/merge_steward.py` (`record-landing` among its subcommands), which no no-commit block runs."

### C5 — GitLab reads the mode of the working directory, the request goes to the framework root's project
Severity: C
Location: design.md § C3 step 2; § Residuals
Defect: Run from a companion checkout (#174), the GitLab wrapper reads the `gitlab.project_id` and token `companion bind` moved there — the target's project — while `Clone.at(root=Path.cwd())` finds the companion's clone, which holds no mode record, so every refused verb reaches the target. GitHub is unaffected (its origin is the companion's).
Proposed-edit: Residuals gains: "The GitLab wrapper run from a companion checkout sends refused verbs to the target's project: the mode is read from the working directory's clone."

### D1 — "Bypass" holds for a readable record only
Severity: D
Location: design.md § Security Considerations "Bypass"
Proposed-edit: "the filing gate still blocks `gh issue create` and `glab issue create` while the record is readable (a malformed one reads as committed there)".

## Residuals (C)
- The branch push of a disclosure-required target is stopped by the texts only; the pre-push hook (#176) reads no disclosure (DL-010).
- `rerun`, `cancel` and `delete-remote-branch` / `delete-branch` stay allowed: they write the target's CI and refs, not its tracker, and no no-commit step runs them.

Checked and sound: every tracker-write subcommand of both wrappers is in the Glossary; classification by `args.handler` covers flat and nested spellings and option abbreviations; every GraphQL document of both registries starts with `query` or `mutation`; `create-pr` and `mr create` send the pull request alone; `call pulls/create` and `ai-coding#create-a-merge-request` are refused as writes; a malformed record leaves the wrapper refusing (AC-1.2); no message carries a token.

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B)
