# DevOps / IaC review — design iteration 01 (issue #93)

### B1 — A duplicate left open by a failed reconcile is taken, and its takeover lands on the survivor's live branch
Severity: B
Location: requirements.md § AC-3.6, AC-3.4; design.md § D6 steps 2 and 7, D10 `SELECT`, Operability
Defect: When `file` fails after its create, for example from a wrapper error or timeout at D4 step 8's list or close, or because the process dies, its issue M stays open for good. Only the creator closes a duplicate, and it knows M only from the create's output (AC-2.2, DL-002). A later `file` records the lowest at D4 step 4 and closes nothing. `SELECT` then picks M (open, labelled, no live claim). `take M` reads the survivor's live `framework-update-<tag>` as "a dead holder's branch" (D6 step 7) and pushes onto it under its lease, so two workers hold the branch.
Material-because: wrong-behaviour — one transient forge failure during `file` breaks the ask's end state "ONE worker holding the branch `framework-update-<tag>`".
Proposed-edit: AC-3.6 "or N is not an open update issue" → "or N is not an open update issue, or the list shows a lower-numbered open update issue of N's tag". D6 step 2 appends "A lower-numbered open update issue of `<tag>` in the list → `EXIT_NOT_TAKEN`: only AC-2.1's survivor is ever taken." D10 "An open issue labelled `framework-update`" → "The lowest-numbered open issue of its tag labelled `framework-update`". The first Operability bullet appends "A duplicate left open by a failure after the create stays open and is never taken (AC-3.6)."

### B2 — Operability names two claim-release paths that do not exist
Severity: B
Location: design.md § Operability, third bullet
Defect: The bullet says a dead holder's claim is "released by the ordinary paths (close-out, the claim's lease, the fleet watch ...)". Neither a claim lease nor a fleet watch exists in `src/` or `clients/` (Grep: no match), and claims in `github_api/commands/claim.py` never expire. `/close-session` step 6 releases only its own session's claims ("Scope: THIS session only"). So a taker that dies after `take` leaves the update issue claimed until an operator retires the claim. DL-006 makes the taker keep that claim for its whole session.
Material-because: unmaintainable-by-rule no-guessing.md — the recovery an operator reads is not the one the code has.
Proposed-edit: Replace the bullet with "A dead holder's claim stays live until its own session resumes and closes out, or until an operator retires it with `release-issue <N> --claim-host <host>` (GitLab `issue release <N> --claim-host <host>`, `work-issue.md` step 2). No claim expires. The next `take` then takes its branch over."

### B3 — The end-to-end setup is per test, the suites' fixture is per run, and step 3 cannot exit 11 after step 2
Severity: B
Location: design.md § End-to-end check, "Setup per test" and step 3; Acceptance Criteria Mapping AC-4.1
Defect: `ephemeral_repository` and `ephemeral_project` are session-scoped, one repository per run (`test/forge/conftest.py`, `test/forge_gitlab/conftest.py`, D1). "Setup per test: an ephemeral `sff-test-*` repository (the suites' fixture)" therefore names a fixture that does not exist. In the run's single repository, step 3's `take <N>` meets step 2's live claim and exits 16 at D6 step 3, before D6 step 5 reads the hold, so `test_hold_stops_take` fails as written.
Material-because: wrong-behaviour — as written, the check of AC-4.1 (and AC-10.1's module) either fails or needs a repository per test, which the suites do not provide. On gitlab.com each deleted project also stays marked until its retention period ends (`docs/forge-suite.md`).
Proposed-edit: "Setup per test: an ephemeral `sff-test-*` repository (the suites' fixture, deleted at teardown);" → "Setup once for the module, in the run's ephemeral repository (`ephemeral_repository`, `ephemeral_project`, deleted at the session's teardown); the steps run in order, each on the state the one before left:". Step 3 → "The hold: the winner releases its claim (the release verb with its run id). With an open issue labelled `framework-update-hold`, `take <N>` exits 11, claims nothing and leaves the branch where step 2 put it, and `hold-check` exits 11. With the hold issue closed, `hold-check` exits 0."

### B4 — The clones' credential helper does not reset the helper list
Severity: B
Location: design.md § End-to-end check, setup ("a repository-local credential helper the suite writes")
Defect: git tries each configured helper in turn. A helper from a lower-priority file is overridden only by "configuring the empty-string helper" first (git-scm.com/docs/gitcredentials). This host's system file names `manager`: `git config --show-origin --get-all credential.helper` prints `file:C:/Program Files/Git/etc/gitconfig manager`. With only a local helper, Git Credential Manager answers the script's push with the developer's own credential or opens its sign-in. That is the hazard the suite's D3 (`test/forge/ephemeral.py` `HELPER_RESET`) exists to remove, and `framework_settings.isolated_git_env()` strips the `GIT_CONFIG_*` alternative.
Material-because: wrong-behaviour — the check is not reproducible: on a developer host the documented local run either asks a person to sign in or pushes as someone else.
Proposed-edit: "and a repository-local credential helper the suite writes" → "and, in its local git configuration, the two helper entries of D3 (`test/forge/ephemeral.py` `credential_helper_arguments`): `credential.helper` empty, then the host's helper reading the clone's credential file, so no configured helper is asked".

### C1 — `GitRunner` states no bound
Location: design.md § D2 `GitRunner`
`WrapperRunner` is bounded and runs with standard input closed. `GitRunner` states neither, yet it runs fetch, `ls-remote` and push against the project remote while holding the lock. Restate as: "`git` with a fixed argv and no shell, the remote one element of it, standard input closed and `framework_settings.GIT_TIMEOUT_SECONDS` as its bound, as the check's git calls run; a timeout raises `GitStepError`."

### C2 — The merge sentence lets a merge through on busy and on error
Location: design.md § D7, the `prompts/update.txt` sentence
"while it exits 11, do not merge" lets a merge through on exit 12 (another step of the clone holds the lock) and exit 1 (the hold list failed). Restate as: "merge only after it exits 0 or 13; on 11 (a hold), 12 (run it again) or 1, do not merge."

### C3 — Files omits the suites' support modules
Location: design.md § Files; End-to-end check step 1
`SubprocessWrapperRunner.run_together` starts only the product wrapper, and only in one working directory (`test/forge/ephemeral.py` `_invoke_together`). Running the script in two clones needs a variant in both `ephemeral.py` files, proved in `test/test_forge_support.py` and `test/test_forge_gitlab_support.py`. Name the four files in Files.

### C4 — Where the clones live
Location: design.md § End-to-end check, setup
Each clone holds the test token. Say that clones A and B and the bare source live under the session's workspace (`provision`'s `tempfile.mkdtemp`, removed in its `finally`), not under pytest's `tmp_path`, whose directories outlive the session (`test/forge/conftest.py` docstring).

## Residuals

- C: `take` does not run AC-1.3's trunk check. Under B1's edit, a leftover duplicate is still taken once its survivor lands and closes. A check there would be new scope.

NOT-CLEAN (0 A, 4 B)

Verdict: NOT-READY (0 A, 4 B)
