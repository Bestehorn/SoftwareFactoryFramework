READY

# DevOps / IaC review, issue #91 design, iteration 1

### C1 — The hooks' fallback after a settings error leaves no record, and the design does not say where the error surfaces instead
Severity: C
Location: design.md § Operability "Diagnostics"; § D4 reader table, row `hooklib.delivery_settings`
Defect: `delivery_settings` falls back to `DELIVERY_DEFAULTS` without a record (D4: "prints nothing"). That turns off `gate_merge_steward` on a machine whose machine file or local project file is invalid. Its docstring says "on a host plan that cannot enforce branch protection this gate is the enforcement". § Operability does not say where the operator sees the cause.
Evidence: `src/hooks/hooklib.py` `delivery_settings` falls back silently today, and UB-3 keeps that; `hooklib.decision_log` ("observability without touching the stderr contract") is not called on this path. Every new cause still shows up somewhere else: in the CLI that D10 tells agents to run, in both wrappers' delivery verbs (AC-7.2), in every GitLab wrapper call (D3 validates both new files whatever the namespaces), and, for the committed file, in the steward's CI tick and deploy-guard (`merge_steward.main` `load_settings` gives `ConfigError`, exit 2). So the change does not fail silently.
Proposed-edit: add to § Operability "Diagnostics": "The hooks fail open without a record (UB-3). A settings error shows instead in `get` and `check`, which agents run per D10; in both wrappers' delivery verbs (AC-7.2); in every GitLab wrapper call (AC-7.3); and, for the committed file, in the steward's CI jobs (exit 2)." Residual (adds a mechanism): one `decision_log` line (`FAIL-OPEN`, the error's message) when `delivery_settings` falls back after an exception.

### C2 — `migrate` in a live main checkout can briefly resolve the wrong token type
Severity: C
Location: design.md § D8 `migrate` step 5
Defect: Step 5 writes its targets in no stated order. D8 item 2 runs `migrate` in the main checkout while other sessions are live (update.txt step 9 expects hook lines "from sessions you did not run"). Suppose `credentials/gitlab-pat.txt` is written before `config/framework.local.json`. The token-type layer is then already gone (D7: it holds only "while the token file is absent"), and the machine file does not yet hold `token_type`. A concurrent GitLab wrapper call then sends a `bearer` or `job` token as `private`.
Evidence: design.md § D3 "Layers" 3 and 4; § D7 "The token-type layer".
Proposed-edit: step 5, append: "The machine file is written before the token file, so every intermediate state resolves the token type as step 2 did."

### C3 — The rollback paragraph leaves out what the GitLab rebuild contains and how a revert lands under the steward
Severity: C
Location: design.md § Operability "Rollback"
Defect: "a step the reverting PR records" leaves the content for later. The old wrapper needs every member of `config/gitlab.json` back, not only the token, on every machine where `migrate` ran. Under `delivery.merge = steward` the revert itself can land only through the new steward, because the gate refuses `merge-pr`.
Evidence: `src/payload/scripts/gitlab_wrapper.py` `_read_config` ("a missing file, invalid JSON or another top-level value raises"); the `src/hooks/gate_merge_steward.py` docstring ("Refused (exit 2): the wrapper's `merge-pr`").
Proposed-edit: replace the bullet's last two sentences with: "On a GitLab project the old release reads only `config/gitlab.json`. On each machine where `migrate` ran, the rollback writes it again: `hostname`, `project_id` and `in_progress_label` from `get gitlab.*`, `token_type` from `get gitlab.token_type`, and `token` from `credentials/gitlab-pat.txt`, never printed. Under `delivery.merge = steward` the revert lands through the steward this change ships, which `test_merge_steward.py`'s `World` rows exercise on `config/framework.json`."

### C4 — No resolution rule for an update PR that meets a trunk change to `config/delivery.json`
Severity: C
Location: design.md § D8, `prompts/update.txt` item 1
Defect: The update commits the deletion of `config/delivery.json`. Suppose a PR that changes that file lands while the update waits in the queue. The train then hits a modify/delete conflict, and the steward returns the update. Resolving it by keeping the deletion silently drops that change from `config/framework.json`.
Evidence: D8 item 1 (migrate's output is committed together with the deletion); update.txt step 8 (under the steward the update is enqueued, not merged).
Proposed-edit: item 1, append: "If a rebase meets a change to `config/delivery.json`, take the trunk's `config/delivery.json`, remove `config/framework.json`, and repeat this item's copy and `migrate`."

### C5 — The E2E git fixtures leave out the default-branch setting a CI runner needs
Severity: C
Location: design.md § Testing Strategy, the "Git fixtures" bullet; § End-to-end check, step 1
Defect: The fixtures name only `core.hooksPath`, `user.name` and `user.email`, but the E2E pushes `main` and reads `refs/remotes/origin/main`. git-scm.com `git-init` `--initial-branch`: "If not specified, fall back to the default name (currently `master` ...)". On a runner without `init.defaultBranch` there is no `main` to push, so the check is red in CI's `verify` job and green on a machine that sets it.
Evidence: `src/payload/test/test_merge_steward.py` `IDENTITY` also passes `commit.gpgsign=false` and `init.defaultBranch=main`, and its `git init` calls pass `-b main`.
Proposed-edit: "Each call passes `test_merge_steward.py`'s `IDENTITY` options (`core.hooksPath`, `user.name`, `user.email`, `commit.gpgsign=false`, `init.defaultBranch=main`), and each `git init` passes `-b main`."

### C6 — The T11 toolchain check leaves out toolchain paths
Severity: C
Location: tasks.md T11, the `git diff origin/main --name-only` item
Defect: Its path list leaves out `.github/workflows`, `.githooks`, `CLAUDE.md` and `test/test_instruction_corpus_budget.py`, which `project-specific.md` lists as toolchain. A hand edit of this repository's CI workflow would pass the check.
Evidence: `.claude/rules/project-specific.md`, table row "Paths", Toolchain column.
Proposed-edit: append `.github/workflows .githooks CLAUDE.md test/test_instruction_corpus_budget.py` to that command's paths.

### D1 — D9 names only one of the GitLab CI template's two `config/delivery.json` sites
Severity: D
Location: design.md § D9 "CI templates (AC-7.6)"
Defect: `templates/ci/gitlab-delivery.gitlab-ci.yml.template` also names the file in its merge-trains paragraph ("config/delivery.json keeps "merge": "steward"").
Evidence: that template's header comment, the paragraph beginning "PREFER GitLab's own merge trains".
Proposed-edit: add to the GitLab bullet: "and its merge-trains paragraph says `delivery.merge` stays `steward`".

CLEAN
