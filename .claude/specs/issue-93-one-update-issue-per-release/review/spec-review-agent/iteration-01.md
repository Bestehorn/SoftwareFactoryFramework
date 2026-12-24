# Design review, iteration 01, lane spec-review-agent (issue #93, tier M)

Checked with no finding: every draft AC-1..AC-5, UB-1 and work item maps to an EARS criterion or to Out of scope; the
#95 boundary matches #95's own "Out of scope" (issue creation and the branch lock are #93's); the cited symbols exist
(`framework_update_check`, `framework_settings.read_settings(trunk=)`, `write_atomically`, `hooklib.project_wrapper`,
`gate_filing` regexes, both wrappers' claim/list/label verbs, GitLab `OP_UPDATE_ISSUE` destructive only with `labels`,
`claim.register`/`add_search_verb`, forge suites' `run_together`, CI jobs `forge`/`forge-gitlab`); both caps hold.

### B1 — The ordinary SELECT path can claim an update issue the new step does not take
Severity: B
Location: design.md § D10 (`SELECT`: "Any other exit: it goes on without it", "every other issue ranks as today"); requirements.md § AC-5.1
Defect: An update issue the new step does not select (it carries `framework-update-awaiting-approval`) or that `take` leaves unclaimed (held, `off`, busy, refused push) stays an open, unclaimed candidate for SELECT steps 1 to 4, which claim it with `start-issue`/`issue start` and work it through the ordinary pipeline; today's steps 0 and 1 skip only in-flight (`awaiting-verification`, `queue`) and claimed issues (`clients/claude/agents/issue-work-orchestrator.md` SELECT).
Material-because: wrong-behaviour — it contradicts issue AC-4 (no claim while a hold is open) and AC-3.6/DL-005 (an unapproved update is not taken), and bypasses the branch lock the ask requires.
Proposed-edit: D10, replace "Any other exit: it goes on without it." with "Any other exit, and an update issue this step does not select, leave it out of the rest of SELECT: steps 1 to 4 never claim an issue labelled `framework-update`."; AC-5.1, after "take it with `take` instead of the claim verb", insert "and SHALL claim no update issue with the claim verb".

### B2 — The merge goes ahead unchecked when `hold-check` exits busy or with an error
Severity: B
Location: requirements.md § AC-4.2, AC-8.2; design.md § D7
Defect: AC-8.2 makes `hold-check` exit busy (12) whenever another step of the clone holds the lock, and `file` holds it through its forge calls (D3); a failed list exits 1 (D2); AC-4.2 says "otherwise 0", and D7's sentence blocks the merge only on 11, so the update merges without the hold having been read.
Material-because: issue AC-4 ("neither claim nor merge; it checks before both") is not met on exits 12 and 1, and AC-4.2 contradicts AC-8.2 for `hold-check`.
Proposed-edit: AC-4.2, replace "and SHALL NOT merge while it exits held" with "and SHALL merge only after it exits 0 or with the off status"; D7, replace "while it exits 11, do not merge" with "merge only after it exits 0 or 13" and "`hold-check` takes the lock, reads the mode" with "`hold-check` reads the mode"; AC-8.2, "Each step SHALL" becomes "`file` and `take` SHALL" (`hold-check` writes no record).

### B3 — The takeover's ancestry test needs a commit the design never fetches
Severity: B
Location: design.md § D6 steps 1, 4 and 7 (X present); requirements.md § AC-3.4; Correctness Properties AC-3.4
Defect: Step 4 learns X with `git ls-remote`, which transfers no objects, and step 1 fetches only the trunk; when X carries the dead holder's own commit (the "else X itself" branch, tested by "with X carrying its own commit the remote stays X"), X is not local and `git merge-base --is-ancestor X T` errors ("Errors are signaled by a non-zero status that is not 1", git-scm.com/docs/git-merge-base) rather than answering 1, so under the errors-are-exceptions rule (`coding-standards.md` rule 5, `GitStepError`) `take` ends `EXIT_ERROR` with its claim held.
Material-because: wrong-behaviour — AC-3.4's takeover of a branch that is not an ancestor of the trunk never completes from a clone that has not fetched that branch.
Proposed-edit: D6 step 4, after "else its tip X" insert ", then `git fetch --no-auto-gc <remote> refs/heads/framework-update-<tag>` so that X is local"; step 7, replace "when X is an ancestor of T (`git merge-base --is-ancestor X T`), else X itself" with "when `git merge-base --is-ancestor X T` exits 0, X itself when it exits 1; any other exit is `GitStepError`".

### C1 — Output forms incomplete
Severity: C
Location: design.md § D2 (output line forms); requirements.md § AC-8.3
Defect: The listed forms omit `nothing to file` (D4 step 1), the lines of `hold-check` and `labels`, and the busy, off and not-configured lines, so `test_each_outcome_line_and_status` has no oracle for them.
Proposed-edit: add each of those lines to D2's list of forms.

### C2 — Retarget in `auto` can record `false` for an issue that carries the waiting label
Severity: C
Location: requirements.md § AC-6.1; design.md § D4 ("or the mode's label when this run created or retargeted it")
Defect: An issue filed in `ask` and retargeted after the mode became `auto` keeps the waiting label (the script never removes one, D2), yet is recorded `waiting_for_approval: false`, which contradicts AC-6.2 and the `take` refusal (17) that follows.
Proposed-edit: AC-6.1, replace "and record `false`" with "and record whether the issue carries the label after the write"; D4 likewise.

### C3 — The local lock's fate after `take` is unstated
Severity: C
Location: design.md § D10
Defect: `/close-session` Step 6 derives the claim set from `.locks/issue-<N>.lock`, and D6 step 8 leaves a failed release to the close-out, but D10 does not say which exits keep the lock.
Proposed-edit: D10, add to the exit sentences: "exit 0 and exit 1 keep `.locks/issue-<N>.lock`; every other exit releases it as step 4 does."

### C4 — The notes fetch can still offer a credential
Severity: C
Location: design.md § D5 (the fetch), § Security Considerations
Defect: The fetch gets only `listing_env()`; without `LISTING_OPTIONS`' `-c credential.helper= -c core.askPass=`, a global or system credential helper still answers, so "No credential is used" does not hold as written.
Proposed-edit: D5, "one `git fetch --depth=1 ...`" becomes "one `git -c credential.helper= -c core.askPass= fetch --depth=1 ...`".

### C5 — A failed claim check reads as a live claim
Severity: C
Location: design.md § D6 step 3; § D2 (`EXIT_ERROR` row)
Defect: "Exit other than 3 → `EXIT_NOT_TAKEN`" maps a failed `claim-check` (exit 1) to not-taken, while D2 maps a failed wrapper call to `EXIT_ERROR`.
Proposed-edit: D6 step 3: "Exit 0 → `EXIT_NOT_TAKEN`; any exit other than 0 and 3 → `ForgeCallError`."

### D1 — AC-3.4 wording against D6
Severity: D
Location: requirements.md § AC-3.4
Defect: "a fast-forward push on top of the tip it read" does not describe D6's push of X itself when X is not an ancestor of the trunk.
Proposed-edit: "by a push leased on the tip it read, of the trunk's tip when the read tip is its ancestor and of the read tip otherwise (DL-015)".

Verdict: NOT-READY (0 A, 3 B)
