# Spec review iteration 01 (a5a72e9)

### B1 — AC-1.4 refuses the empty companion that D6 and AC-6.1 bind
Severity: B
Location: requirements.md § Requirement 1 AC-1.4; design.md § D6 steps 2 and 4
Defect: AC-1.4 refuses a companion whose "ignore rules do not ignore the credentials, the machine settings and the agent state". Every empty companion matches that, yet D6 refuses only a companion that "holds a `.gitignore`" failing `git check-ignore`, and seeds one where `P` has none. AC-6.1 and E2E step 3 bind an empty clone and expect exit 0.
Material-because: AC-1.4 contradicts AC-6.1 and D6. A test written from AC-1.4 expects the refusal that the end-to-end check forbids.
Proposed-edit: in AC-1.4, replace "or its ignore rules do not ignore the credentials, the machine settings and the agent state" with "or it holds a `.gitignore` under which the credentials, the machine settings or the agent state are not ignored".

### B2 — An existing companion is bound with no privacy verdict
Severity: B
Location: design.md § D10 "An existing companion", "A new companion"; § Security "Privacy"
Defect: D10 reads privacy only for "a companion on the target's forge". Two cases reach `companion bind` unjudged: a companion on another host, and every companion under "With no forge, only an existing companion is offered".
Material-because: security, and it contradicts AC-1.1 ("take an existing repository the forge reports private"). Specs, ledger and map get pushed to a repository that nothing judged private.
Proposed-edit: in D10, write "An existing companion is bound only when the target's forge holds it and reports it private; any other is not bound, and the report says so." Replace "With no forge, only an existing companion is offered." with "With no forge, Rule 9 asks nothing and the install stays at stage 1." In Security "Privacy", write "an existing one is bound only when the target's forge reports it private (D10)".

### B3 — Joining a team companion: Part 11 checks an unmade file; an unbound one leaves a bare stage 1
Severity: B
Location: design.md § D10 "An existing companion" and "The bind"
Defect: once the clone holds `.claude/FRAMEWORK_COMMIT`, setup skips Part 5.3's settings, Part 9's map, lessons and ledger, and Part 11's marker, before the privacy read and before the bind. Part 11 item 12 ("`docs/findings-ledger.md` exists with its table header") runs before the bind, because the bind follows item 16. A companion that is then not bound (not private, or a bind exit other than 0 or 3, "the install left at stage 1") leaves a stage 1 install with none of those files.
Material-because: wrong behaviour (UB-2). The stage 1 install that D10 says it leaves has no marker, settings or ledger, and setup's own checklist fails on the success path.
Proposed-edit: append to D10 "An existing companion": "Part 11 item 12 judges the ledger under the checkout, after the bind. When the companion is not bound, those Parts' files are made in the target as Rule 8 makes them, before the report."

### B4 — The Companion paragraph sends the phase fragments to the companion
Severity: B
Location: design.md § D9 "The root-instructions paragraph"
Defect: the paragraph maps every `.claude/specs/<feature>/` an instruction names to `<companion>`, with no exception for `_workflow`. But D1 keeps `.claude/specs/_workflow/` in the target and D6 never moves it. `spec-conductor.md` and the orchestrator's FIX read the fragments by that relative path ("Every phase's procedure is a fragment under `.claude/specs/_workflow/phases/` … A missing fragment is a blocker").
Material-because: wrong behaviour (AC-2.2's spec workflow). Read as written, a bound conductor looks for `<companion>/.claude/specs/_workflow/phases/`, which does not exist, and stops on a blocker.
Proposed-edit: in the paragraph, after "`.claude/specs/<feature>/`", insert "(every `<feature>` but `_workflow`, whose phase fragments stay in this clone)".

### B5 — "Exit 3: the commit rides the next `companion commit`" is false after a stopped merge
Severity: B
Location: design.md § D9 table, the `work-issue.md` Step 5 row; § D7 step 6
Defect: D7 aborts a merge that stops and keeps the local commit, so the conflicting change stays in `HEAD` and every later `companion commit` meets the same conflict and exits 3. Part 9 seeds `merge=union` lines for the ledger, the lessons and `docs/archive/*.md` only, so the map and `config/framework.json` have none. `post-activity.md` item 3 has every activity edit the map; no agent text routes the conflict.
Material-because: issue AC-3 ("the spec commit SHALL be pushed to the companion"). After one map conflict between two contributors (decision 7), no later spec from that checkout reaches the remote, while the spec-approved note says it rides.
Proposed-edit: in the Step 5 row, replace "exit 3 the commit rides the next `companion commit`" with "exit 3 after a refused push: the commit rides the next `companion commit`; exit 3 after a stopped merge: `git -C <companion> merge --no-edit refs/remotes/origin/<branch>` is run again and its conflict delegated to `code-merge-reviewer`, as Remote Sync delegates one, then `companion commit` runs again".

### C1 — The forge suites do not send D10's default GitHub creation record
Severity: C
Location: design.md § D10 "Why the wrapper's `call`" and § D12; requirements.md § End-to-end check
Defect: `test/forge/ephemeral.py` `REPOSITORY_CREATION` is `repos/create-in-org`; no suite sends `repos/create-for-authenticated-user`.
Proposed-edit: state that the suites send `repos/create-in-org` and `tenant-scale#create-a-project`, and that `repos/create-for-authenticated-user` is judged only by Rule 9's check of `private` in the answer.

### C2 — `target.json` names the commit before each worktree commit
Severity: C
Location: design.md § D9 table, Step 6 row; § D8
Defect: "each worktree commit is preceded by one `companion commit`" records `HEAD` before the wave's or the DOCUMENT commit, so the last `target.json` never names the final code's commit.
Proposed-edit: "each worktree commit is followed by one `companion commit --spec <slug> --target <worktree>`".

### C3 — "The same record" compares unresolved paths
Severity: C
Location: design.md § D7 step 1
Defect: `framework_settings._common_directory` joins a linked worktree's relative `commondir` (`../..`) without resolving it. The record found from a linked worktree and the one found from the main checkout are therefore unequal `Path` values.
Proposed-edit: "the working directory's record, resolved, is `T`'s record, resolved".

### C4 — The privacy read names no repository
Severity: C
Location: design.md § D10 "An existing companion"
Defect: run from the target root, `call` defaults `owner` and `repo` to "the origin in .git/config", which is the target's, and D10 gives no `--path` for `repos/get`.
Proposed-edit: "read with `call repos/get --path owner=<owner> --path repo=<name>` (GitLab `--path id=<project path>`), both taken from the companion's clone URL".

### C5 — "A second bind completes" holds only while the target's files are unchanged
Severity: C
Location: design.md § D6 "Order and recovery"; § Error handling
Defect: a failure before step 7 leaves a working stage 1 install; a ledger row written before the re-run makes the copy in `P` "other bytes", a conflict (AC-5.2).
Proposed-edit: "a second `bind` completes while the target's files are as the first left them; a file changed since is a conflict (AC-5.2)".

### D1 — Wrong design reference
Severity: D
Location: requirements.md § End-to-end check
Defect: "(design D11)" for "no code this change adds calls a forge" is wrong: that statement is in D12.
Proposed-edit: "(design D12)".

### D2 — "FIX step 4" is PREPARE step 4
Severity: D
Location: design.md § D9 table, orchestrator row
Defect: the `CURRENT_SPEC` mirror in `issue-work-orchestrator.md` is step 4 of `## PREPARE`.
Proposed-edit: "PREPARE step 4".

Verdict: NOT-READY
