# Standards review — issue #93, design iteration 1

### B1 — A `take` that is not taken leaves step 3's local lock behind
Severity: B
Location: design.md § D10 (`SELECT`, "Any other exit"); requirements.md AC-5.1
Defect: D10 gives the update step its own exit branches in place of step 4's, and its non-zero branch ("it goes on without it") drops the local-lock release that `issue-tracking.md` "Claiming" ("do not start work; release your local lock and pick another") and `SELECT` step 4's failure bullet ("RELEASE your local lock (`.locks/issue-<X>.lock`) and return to step 1") require.
Material-because: unmaintainable-by-rule `issue-tracking.md`. It is also wrong-behaviour: the lock stays until this run ends, so every sibling run of the clone drops the update issue at step 3 ("if its owner is a LIVE run, drop issue X"), and close-session Step 6 counts it in this run's claim set, because it derives that set from `.locks/issue-<N>.lock` owner records.
Proposed-edit: in D10, replace "Exit 0: the run holds the issue and `framework-update-<N's tag>`, keeps the claim until its close-out" with "Exit 0: the run holds the issue and `framework-update-<N's tag>`, keeps the claim and step 3's local lock until its close-out", and replace "Any other exit: it goes on without it." with "Any other exit: it releases step 3's local lock, as step 4 does when the claim verb exits non-zero, and goes on without it."

### C1 — The Kiro filing-rule twin has no values paragraph to change "the same way"
Severity: C
Location: design.md § D1 (third bullet); requirements.md AC-1.6
Defect: The Kiro twin in `prompts/setup-kiro.txt` ("Mandatory provenance lines in every filed body") has only the indented block and the `Subject` sentence. It has no "`Origin` values:" paragraph, so "changes the same way" does not say where Kiro learns that the value belongs to the update steps.
Proposed-edit: replace the D1 sentence "The Kiro twin, ... changes the same way." with "The Kiro twin, the provenance block of `issue-filing-discipline.md` in `prompts/setup-kiro.txt`, adds `| framework-release` to its indented `Origin:` line and, after the block, the sentence: '`framework-release` is the update issue `scripts/framework_update_issue.py` files for a framework release; nothing else writes it.'"

### C2 — The wrappers' usage docstrings are missing from the change
Severity: C
Location: design.md § D9, § Files
Defect: Every verb appears in the entry scripts' usage blocks: `github_wrapper.py` lists `issue search`, `ci runs` and `ci grep`, and `gitlab_wrapper.py` lists `label create` and the `mr` verbs. Issues #84 and #85 each put both entry scripts in their Files table for "the usage lines". D9 adds four verbs and changes neither entry script.
Proposed-edit: add a Files row "`src/payload/scripts/github_wrapper.py`, `src/payload/scripts/gitlab_wrapper.py` | usage lines of `issue list`, `list-prs`, `label create` (GitHub) and `mr list` (GitLab) (D9)", and add to D9's closing paragraph "Each entry script's usage block names its new verbs."

### C3 — `GitRunner` does not say which environment it passes
Severity: C
Location: design.md § D2 (`GitRunner`)
Defect: Every git subprocess of the payload passes `env=framework_settings.isolated_git_env()`, so that no inherited `GIT_DIR`/`GIT_WORK_TREE` points git at another repository. Examples: the check's `common_git_dir` and `_origin_url`, the settings module's `_cat_file_batch`, and `merge_steward.py`. D2 states no environment for the fetch, `ls-remote`, `show`, `merge-base` and push calls.
Proposed-edit: in D2, change the `GitRunner` bullet to "`git` with a fixed argv, no shell, and `env=framework_settings.isolated_git_env()` as the check's git calls pass it (`listing_env()` for D5's calls on `update.source_url`), the remote one element of it."

### C4 — The gate test must not reach the payload script
Severity: C
Location: design.md § D1 (last bullet), § Testing Strategy (`test_gate_filing.py`)
Defect: The setup prompts install `src/hooks/tests/*.py` into `.claude/hooks/tests/` and `.kiro/hooks-bin/tests/`, and run it there. `src/payload/` does not exist in those locations. If "the body D5 renders" is produced by importing the new script, the installed hooks suite fails in every project.
Proposed-edit: in D1, change the end of the last bullet to "...whose file holds the body D5 renders, written into the test as text: the hooks suite is installed into `.claude/hooks/tests/` and `.kiro/hooks-bin/tests/`, where `src/payload/` does not exist."

### C5 — Only one of the two contract copies names the writer
Severity: C
Location: design.md § D11 (fourth bullet), § D3, § Files (`framework_update_check.py` row)
Defect: The check's docstring calls itself "the copy of the contract every project installs" and says `docs/framework-update-check.md` "states the same". D11 names `scripts/framework_update_issue.py` only in the doc's "Writers", even though D3 already edits the check.
Proposed-edit: in D11, change the bullet to "`docs/framework-update-check.md` 'Writers' and the check's docstring 'Writers' each name `scripts/framework_update_issue.py` as the update steps, in the one sentence `test_the_call_contract_is_stated` reads", and change the Files row to "public names for six helpers, behaviour unchanged, and the Writers sentence of its docstring (D3, D11)".

### C6 — The branch outlives a skipped update issue
Severity: C
Location: design.md § Residuals (#95 bullet)
Defect: Under `keep-git-clean.md`, no branch may stay behind at a terminal state. A landed update PR's head branch goes through close-session Step 6 (delete-on-merge or `delete-remote-branch`/`delete-branch`). A `framework-update-<tag>` that a `take` pushed stays on the remote once the operator closes the issue as "won't do", and no residual names who deletes it.
Proposed-edit: in the first Residuals bullet, replace "`/framework-update` hold, release, approve and skip" with "`/framework-update` hold, release, approve and skip (a skip also deletes `framework-update-<tag>` when a `take` pushed it)".

### D1 — Test module name does not match its source module
Severity: D
Location: design.md § Testing Strategy, § Files (`test_gitlab_api_mr_list.py`)
Defect: `testing.md` item 3 says a test module covers its source module. The source is `gitlab_api/commands/mr.py`, and no module named `mr_list` exists.
Proposed-edit: rename it to `test_gitlab_api_mr.py` in both sections and in the Acceptance Criteria Mapping.

Checked and conforming: the Files table lists product and project paths only, with no toolchain path. Every forge operation goes through a wrapper subcommand, `call` included. New GitHub verbs are modules of `github_api/commands/`, and `issue list` follows the `_issue_search` precedent. Standard library only. The script imports its siblings flat, as the check does. Constants, keyword-only parameters and `pathlib` are used throughout. The exception base has `details=None`, and the class hierarchy shows in the names. Exit statuses 11 to 14 mean what the check's do. The design reuses the check's lock, record helpers and `framework_settings.write_atomically`. Changing the GitLab `label create` exit is flagged in UB-5. The Claude and Kiro texts are listed in pairs for both orchestrators, `continue-work` step 2 and `close-session` step 3. The issue-draft template is paired with its Kiro copy inside `issue-intake-agent.json`. The Kiro gate is the same `gate_filing.py`. The duplicate close states its kind ("Duplicate of #N"). Labels change only additively. No AI attribution appears in any name. No environment variable is set, because `listing_env()` is a per-child mapping, as in the check.

Verdict: NOT-READY (0 A, 1 B)
