# Security review — design iteration 01 — issue #186

### B1 — In companion mode the filing gate lets a `gh` or `glab` create call file on the target
Severity: B
Location: design.md § C6 Filing gate; requirements.md AC-4.2; design.md § Correctness Properties AC-4.2
Defect: C6 lifts `_no_commit_refusal` from every create call in companion mode. That includes `gh issue create` and `glab issue create`, which file on the clone's own remote (the target) and go through none of C3's or C4's routing.
Evidence: `gate_filing.run` blocks every create call of a no-commit install, and `_create_arguments` treats a `FORGE_CLIS` program (`gh`, `glab`) as a create call. `issue-intake-agent.md` § Issue Mechanism Detection I.2/I.3 and § Filing Step F.2 `GH_CLI`/`GLAB_CLI` still document the CLI fallback. An intake body carries every provenance line by construction, so `_judge_call` allows it. After C6, the only thing stopping that body going to the target through `gh` is C7's new intake sentence, which is prose. The wrappers' routing covers only the wrappers' own requests (C3, C4).
Material-because: security — a provenance-complete `gh`/`glab` issue create run in the target clone passes the gate and files on the target's tracker. #172's gate blocks this today, and the ask forbids it ("Nothing is written to the target's tracker except the pull request itself").
Proposed-edit: C6 → "Both `_no_commit_refusal` sites keep testing `lib.no_commit_install(…)`. In companion mode (`lib.companion_mode(project_dir=ctx.project_dir, host=ctx.host)`) a parsed create call whose program is a wrapper script (`WRAPPER_SCRIPTS`) reaches `_judge_call`, as in a committed install (AC-4.2, UB-3). Two cases keep `_no_commit_refusal`: a `gh` or `glab` create call (`FORGE_CLIS`), which files on the clone's remote, and a command the lexer cannot split, whose program is unknown." AC-4.2 → "… the `issue-filing-gate` SHALL judge every issue-create call of a wrapper script by its provenance lines, as in a committed install, in place of the no-commit refusal (`_no_commit_refusal`, #172 AC-1.3); a `gh` or `glab` issue-create call SHALL CONTINUE TO get that refusal." Add to Correctness Properties AC-4.2: "a `gh issue create` and a `glab issue create` carrying every line are blocked with `_no_commit_refusal`'s answer."

### C1 — The `Target:` URL's cross-reference on the target item is established, not open
Severity: C
Location: design.md § Residuals (the cross-reference line); § Security Considerations "Every path to the target's tracker"
Defect: The residual calls the cross-reference "not established". Forge documentation establishes it: every companion issue's `Target:` line (AC-4.1) adds an entry to the target item's activity.
Evidence: GitLab "System notes" (docs.gitlab.com/user/project/system_notes/): a mention from a private project adds "… mentioned in <private-project>#N" to the mentioned issue, and only members of the private project see it. GitHub "Issue event types" (docs.github.com/en/rest/using-the-rest-api/issue-event-types): `cross-referenced`, "referenced from another issue or pull request". GitLab's issue-notes list includes system notes. So C8 step 4/9's GitLab "comment ids" comparison will see the note, because the snapshot token can see the companion.
Proposed-edit: replace the residual with "A companion issue naming a target item's URL adds a cross-reference to that item: on GitLab a 'mentioned in' system note that only the companion's members see, on GitHub a `cross-referenced` event. C8's GitLab snapshot counts only notes whose `system` is false → routed with Q001's answer."

### C2 — Operability tells the reader to print the companion's origin URL
Severity: C
Location: design.md § Operability
Defect: "`git -C <checkout> remote get-url origin` the companion" prints a URL whose authority can hold user information. § Security Considerations "The one token" says that URL is never printed, and an agent that follows this line puts it in the transcript.
Evidence: design.md § C1 `companion_location` ("No message holds the URL"); `install_mode._origin_url` docstring ("The URL is never printed or logged").
Proposed-edit: replace that clause with "`install_mode.py companion show` names the checkout, and every companion refusal names the `<owner>/<repo>` (GitLab the project path) that the grammar read."

### C3 — `companion_location` can name an enclosing repository's origin
Severity: C
Location: design.md § C1 `companion_location`
Defect: The design names the companion with `git -C <checkout> remote get-url origin`. Suppose the bound checkout stops being the top of a git checkout: its `.git` is gone, but the directory and the root record remain. git then reads the origin of whatever repository it discovers above the checkout, and the tracker writes go there. The identity step catches that only when the enclosing repository is the target.
Evidence: `install_mode.run_git` uses `framework_settings.isolated_git_env`, which drops `GIT_DIR`-style variables but sets no discovery ceiling. `framework_settings._is_usable_root` and `hooklib._is_usable_root` accept any existing directory. `install_mode._companion_problems` asks `SHOW_TOPLEVEL` at bind time only.
Proposed-edit: C1 `companion_location` → "`run_git(directory=checkout, args=SHOW_TOPLEVEL)` must name `checkout`, as `_companion_problems` asks it (`_named_directory`); otherwise `CompanionOriginError` with the problem `it is not the top of a git checkout`. Then `GET_ORIGIN_URL` …" — this fills in AC-3.2's "cannot be named" and adds no requirement.

### D1 — The body-named residual's GitLab example is already refused
Severity: D
Location: design.md § Residuals (the body-named target object line); § Security Considerations item (7)
Defect: The line gives `plan#move-an-issue`'s `to_project_id` as its GitLab example. `call` already refuses that record outside the test marker, and it refuses `plan#clone-an-issue` always. The live case is `plan#create-an-issue-link`: a tracker-record write whose body `target_project_id`/`target_issue_iid` links a target issue.
Evidence: `gitlab_api/commands/call.py` `DESTRUCTIVE_OPERATIONS` (`plan.OP_MOVE_AN_ISSUE`) and `GATED_OPERATIONS` (`plan.OP_CLONE_AN_ISSUE`); `gitlab_api/families/plan.py` `plan#create-an-issue-link`.
Proposed-edit: in that residual, replace "GitLab `plan#move-an-issue`'s `to_project_id`" with "GitLab `plan#create-an-issue-link`'s `target_project_id` and `target_issue_iid`".

Verdict: NOT-READY (0 A, 1 B)
