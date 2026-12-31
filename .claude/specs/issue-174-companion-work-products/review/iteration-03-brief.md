# Iteration 03 brief — what changed for each iteration-02 finding

- O8 (B) / SR-C2: D7 step 3 refuses a merge in progress (`MERGE_HEAD`), exit 1, after the lock and before step 4's `target.json`, so not at step 5 as O8 proposed (DL-023); D7 step 6 unstages nothing while `MERGE_HEAD` is present and aborts only a merge the call started; D5 lock sentence restated; Error handling first row names the refusal, third row the unstage exception, exit-3 row "no merge of its own"; commit row refusal "a merge in progress" (DL-027).
- O9 / BP-C2 / SR-C1: D5 exit 3 names git's folded standard error, "after a stopped merge (`MERGE_HEAD` written)"; D9 Step 5 "a failed fetch, a merge git refused before starting, or a failed push".
- TA-B1: Testing strategy opening paragraph: each companion checkout gets `user.name`, `user.email`, `commit.gpgSign false`, `core.hooksPath` by `git config`, as `test_framework_update_issue.py` `World` (`configure_identity`); End-to-end preamble points to it.
- TA-B2: End-to-end step 2 lists Rule 8's exclude entries, plus `__pycache__/` (DL-025).
- TA-B3: move row adds the second bind over a put-back work product; texts row adds the bind run once more after a failed bind with `companion show` exit 0.
- TA-C1: commit row staged-path clause asserts the path still staged with its bytes.
- TA-C2: refusals row runs both machine-file ignore cases with the target holding both files and with neither (DL-027).
- TA-C3: move row names the junction or symlink of `test_framework_installer_project.py` `make_directory_link`.
- SR-C3: D6 step 2 restores the `credentials/<name>` and `config/framework.local.json` checks beside the per-file check.
- SR-C4: Error handling splits the seeded-`.gitignore` failure into its own row (re-run refused at D6 step 2); the re-run claim limited to a failed `add`/`commit`, in that row and in D6 "Order and recovery" (DL-026).
- SR-C5: D10 item 12 judges the ledger under the checkout when bound, in the target otherwise.
- SR-D1: D9 Step 6 command carries `--message-file <file>`.
- STD-C-08: D8 `target` row: the `<user>@` removal is `install_mode`'s own step; `strip_user_information` unchanged.
- BP-C1: D10 bind: `additionalDirectories` takes the checkout as `companion show` prints it; only the deny rule uses the `//` form.
- SEC-C1: D10 bind: the deny rule is merged before the bind, `additionalDirectories` after exit 0 or 3; Data flow item 1 and Security "Credentials" follow that order.
- SEC-C2: Security "Who chooses the code" names the skills, commands and subagents an `additionalDirectories` entry loads once trusted; `enabledPlugins`/`extraKnownMarketplaces` dropped, the docs give them for `--add-dir` only (DL-024).
- SEC-C3: D6 step 3: a destination that is a symbolic link, dangling included, is never absent and is judged by its own resolved path.

requirements.md unchanged. Decision log: DL-023 to DL-027.
