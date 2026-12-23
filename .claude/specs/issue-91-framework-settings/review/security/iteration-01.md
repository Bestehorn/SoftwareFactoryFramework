NOT-READY

# Security review — design iteration 01, issue #91

### SEC-B1 — migrate's token refusal path is outside the non-disclosure test
Severity: B
Location: design.md § D8 `migrate` step 4; § Correctness Properties AC-5.10
Defect: Step 4 refuses "naming the first key that differs" when "the token would differ". Neither D8 nor the AC-5.10 oracle says that this refusal names the token without its value, and the only non-disclosure assertions (AC-5.10 third bullet, E2E step 4) run on a migrate that succeeds.
Evidence: D7 rule 2 takes a `config/gitlab.json` token "as held". D7 rule 1 reads the token file back stripped. So a token held with a trailing LF (today's `token-trailing-newline` case, `test_gitlab_wrapper_compat.py` `refusal_cases`) makes step 4 refuse on the token. That is the one message in this change whose natural form ("before X, after Y") carries two token values.
Material-because: security — AC-5.10 ("SHALL never print or log the token") goes untested on the one migrate path that puts token values into a message.
Proposed-edit: D8 step 4: replace "naming the first key that differs" with "naming the first key that differs; a token that would differ is named as `the GitLab token`, never by value". In Correctness Properties AC-5.10, after the `caplog` bullet: "the same `caplog`/`capsys` assertion on a refused run whose `config/gitlab.json` token ends in a line feed: exit 1, nothing written, and no record or stream holds the token or a part of it."

### SEC-C1 — the Kiro setup has no read deny for credentials/
Severity: C
Location: design.md § Security Considerations, "The token", third bullet
Defect: The bullet says "The setup prompts' settings deny `Read(./credentials/**)`". Only `prompts/setup-claude.txt` Part 5.1 has that deny. A Grep of `prompts/setup-kiro.txt` and `clients/kiro/` for `credentials/**` and `deniedPaths` finds nothing. Kiro's exposure is the same as today, because `config/gitlab.json` was never denied either. So the statement is wrong, but the design is not.
Proposed-edit: "`setup-claude.txt` Part 5.1 denies `Read(./credentials/**)`, so a Claude Code agent never reads the moved token. `config/gitlab.json`, which no deny rule covers, holds it only until `migrate`. The Kiro setup has no read deny, as today."

### SEC-C2 — migrate's read-back cannot tell the token file from the old file
Severity: C
Location: design.md § D8 step 6
Defect: Step 6 calls `gitlab_token` while `config/gitlab.json` still exists. D7 falls back to that file whenever the token file holds no token. A comparison of token values therefore passes even when the token file just written does not answer, and the delete that follows removes the only copy. Step 4's in-memory check leaves only a disk-level discrepancy to trigger this, so this is hardening.
Proposed-edit: step 6: "… and compare with step 2 again. Where step 3 gave the token file a token, the token read back must also come from `credentials/gitlab-pat.txt`."

### SEC-C3 — the moved tracked-file check loses the steward's git-environment isolation
Severity: C
Location: design.md § D7 "The token" rule 2; § D9 `merge_steward` `read_token`
Defect: Today `read_token` runs `check-ignore` through `Git.run`. That call uses `env=isolated_git_env()`, which strips `GIT_DIR`, `GIT_INDEX_FILE`, `GIT_WORK_TREE` and the other `GIT_LOCAL_ENV` names. D7 specifies a plain `git check-ignore -q config/gitlab.json` in root. With an inherited `GIT_INDEX_FILE` or `GIT_DIR`, a tracked `config/gitlab.json` would then be judged against another index, which weakens the AC-6.2 rule for the steward. Exploiting it needs a crafted parent environment.
Proposed-edit: D7 rule 2: "… runs in root without the repository-locating variables that `merge_steward.GIT_LOCAL_ENV` names, as `read_token` runs it today."

### SEC-C4 — nothing checks that git ignores the two new token copies (residual)
Severity: C
Location: design.md § D8 `migrate` step 5; § D8 `prompts/update.txt` item 1; § Security Considerations "The update worktree"
Defect: `migrate` moves the token out of a file whose ignore status `gitlab_token` checked and into `credentials/gitlab-pat.txt`, whose status nothing checks. Update item 1 copies `config/gitlab.json` into the worktree "where it is gitignored too", with no condition. Every `.gitignore` the framework installs has had both `config/gitlab.json` and `credentials/*` since commit e6dd845 (2026-05-20; `git log -S` on both setup prompts' history). Only a hand-edited `.gitignore` is exposed.
Proposed-edit: none in this change, because a check would be a new guard. Add to § Residuals: "`migrate` does not check that git ignores `credentials/gitlab-pat.txt` before it moves the token there."

### SEC-C5 — any problem in either new file opens the merge-steward gate (residual)
Severity: C
Location: design.md § D3 "Namespaces"; § D9 `delivery_settings` step 2; requirements.md UB-3, AC-3.1
Defect: The hooks read only the delivery settings, but that read validates both new files whole. Any settings error makes it return `DELIVERY_DEFAULTS`, which sets merge to direct. So a `gitlab.*` typo, or a project-scoped key in the untracked `config/framework.local.json`, lets `gate_merge_steward` allow a direct trunk push on a steward project. At the same moment the steward (exit 2) and both wrappers' delivery verbs refuse. Today only an unparseable `config/delivery.json` opens the gate (`hooklib.delivery_settings`, which reads leniently). UB-3 and AC-3.1 fix this behaviour, so this change cannot alter it.
Proposed-edit: add to § Residuals: "A settings error in either new file opens the merge-steward gate (UB-3). The gate stays silent, and `check` and the steward's refusal are the only signals."

NOT-CLEAN (0 A, 1 B)
