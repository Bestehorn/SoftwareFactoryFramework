# Spec review iteration 02 (delta a5a72e9..e53e94d)

Iteration-01 B1 to B5, C1 to C5, D1 and D2 are each resolved at their fix sites. The delta adds no acceptance-criterion id and does not breach decisions 2, 3, 5, 6 or 7 of the research report §8.

### C1 — A merge refused at git's pre-merge check fits neither exit-3 branch
Severity: C
Location: design.md § D9 table, `work-issue.md` Step 5 row; § D5 exit statuses
Defect: D7 step 6 now gives exit 3 for a merge git refuses before it starts, which writes no `MERGE_HEAD` (an overlapping uncommitted change, or a path another session staged). The Step 5 row routes only "a failed fetch or push" and "a stopped merge". A merge re-run by hand is refused again for the same reason, so `code-merge-reviewer` gets no conflict to resolve.
Proposed-edit: in the Step 5 row, write "exit 3 after a failed fetch, a merge git refused before starting, or a failed push: the commit rides the next `companion commit`"; in D5's exit-3 bullet, write "after a stopped merge (`MERGE_HEAD` written)".

### C2 — D9's re-run merge runs outside `companion.lock`, and D7 step 6 aborts it
Severity: C
Location: design.md § D5 lock bullet; § D7 step 6; § D9 Step 5 row
Defect: D5 says the lock "serializes every session of the machine that writes through that companion checkout". But the merge D9 Step 5 re-runs by hand, and `code-merge-reviewer`'s resolution and `merge --continue`, hold no lock. While that merge is in progress, a `companion commit` from another session does one of two things:
- With paths to commit, its `git add` stages a conflicted path as resolved. git then refuses the commit ("cannot do a partial commit during a merge"), and the `git reset -q -- <paths>` that follows puts that path's index entry back to `HEAD`.
- With nothing to commit, it runs the merge. git refuses it ("You have not concluded your merge (MERGE_HEAD exists)"), so `MERGE_HEAD` is present, and D7 step 6 aborts with `git merge --abort`. That discards the resolution in progress.

Proposed-edit: in D7 step 6, replace "a merge that stops with `MERGE_HEAD` present is aborted" with "a merge this call started that stops (no `MERGE_HEAD` before it, one after) is aborted". In D5, replace the lock's last sentence with "It serializes every `bind` and `commit` on that checkout; the merge D9 Step 5 re-runs by hand is outside it."

### C3 — D6 step 2 no longer judges machine settings that the target does not hold
Severity: C
Location: design.md § D6 step 2; requirements.md AC-1.4
Defect: the revision replaced the probes `credentials/<name>` and `config/framework.local.json` with "a machine file of step 3, by its own path". A target that holds no `config/framework.local.json` therefore binds a companion whose `.gitignore` does not ignore that path, and AC-1.4 refuses that companion. The file, which `prompts/setup-claude.txt` names as the home of "Machine-only values (`gitlab.token_type`)", would then show as untracked in the companion when a later machine setting writes it there.
Proposed-edit: in D6 step 2, write "it holds a `.gitignore` under which `credentials/<name>`, `config/framework.local.json`, `.claude/agent-state/<name>` or a machine file of step 3, by its own path, is not ignored (`git -C P check-ignore`)".

### C4 — "A re-run completes" is false after the seeded `.gitignore` fails the judgement
Severity: C
Location: design.md § Error handling, the row "A copy whose read-back differs, a machine file the seeded `.gitignore` does not ignore, …"
Defect: step 4 writes the seeded `.gitignore` before it repeats the judgement, and the failure leaves that file in `P`. A re-run therefore finds a `.gitignore` in `P` at step 2 and is refused for the same reason. It does not complete, as the row says.
Proposed-edit: move "a machine file the seeded `.gitignore` does not ignore" to its own row, with the result "exit 1 naming the file; `P` keeps the seeded `.gitignore`, so a re-run is refused at D6 step 2 (AC-1.4) until the companion's ignore rules change".

### C5 — Item 12 judges the companion's ledger even when the companion is not bound
Severity: C
Location: design.md § D10 "An existing companion"
Defect: "Part 11 item 12 judges the ledger under the checkout, after the bind" applies in every case. When the companion is not bound, the next sentence makes the ledger in the target, and item 12 never judges it.
Proposed-edit: "Part 11 item 12 judges the ledger after the bind: under the checkout when the companion is bound, in the target otherwise."

### D1 — The Step 6 command omits the required `--message-file`
Severity: D
Location: design.md § D9 table, `work-issue.md` Step 6 row
Defect: D5 makes `--message-file FILE` a required option of `companion commit`. The revised row's `companion commit --spec <slug> --target <worktree>` omits it.
Proposed-edit: "`companion commit --spec <slug> --target <worktree> --message-file <file>`".

Verdict: READY
