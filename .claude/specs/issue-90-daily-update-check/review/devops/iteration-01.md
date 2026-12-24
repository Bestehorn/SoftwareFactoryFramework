# DevOps / operability review — issue #90 design, iteration 01

No infrastructure as code: no CDK, no AWS resource, no workflow change; clean. The end-to-end job is named correctly:
`.github/workflows/ci.yml` job `verify`, leg `tests`, runs `run_checks.py --group tests`, whose `run_tests.py` collects
`src/payload/test` (`pyproject.toml` `testpaths`), as #92's `test_framework_follow_e2e.py` is run.

### DO1-1 — A throttled call answers from another working tree's marker
Severity: B
Location: requirements.md § AC-2.2; design.md § D4 "Fresh at step 6 or 8", § D6 last paragraph, § End-to-end check scenario 1
Defect: Within the threshold the exit and the line are the record's, decided against the installed tag of whichever working tree listed last, never the caller's. After `prompts/update.txt` step 9 fast-forwards the main checkout to the release, its calls exit 10 and print `available <tag>; installed <old> (recorded …)` until the threshold passes; a linked worktree on an older marker reads a `current` record and exits 0. Scenario 1 rewrites the stamp after editing the marker, so it never exercises this.
Material-because: wrong-behaviour — exit 10 is what D9 tells the keeper's tick to act on ("runs the update steps on exit 10"), so a release the checkout already runs is reported, and actable, as available, against AC-4.2.
Proposed-edit: AC-2.2 → "WHEN the stamp names a time that is not later than now and lies less than the threshold before now, and the result file holds a valid record, THE check SHALL make no network call and write no file, and SHALL exit with the status (AC-4.5) of the state AC-4.2 to AC-4.4 decide with the record's tag as the newest tag." D4 "Fresh at step 6 or 8" → "computes `decide(newest=<the record's tag>, installed=installed_tag(root=root), record=<the record>, …)`, the record itself where that gives `None`, prints that state's line marked `recorded` with the stamp's time and exits by `exit_status`, writing nothing (AC-2.2)." D6, "a throttled call reports the recorded state the same way" → "a throttled call reports the state D4 decides the same way". Scenario 1, the marker bullet → "The marker is edited to `v2026.01.06`: the check exits 0 with `current v2026.01.06 (recorded `, and session start prints no `FRAMEWORK UPDATE`." Correctness AC-2.2, add: "a fresh `available` record for the installed tag returns 0 without listing."

### DO1-2 — A failing listing is retried on every call and leaves no trace
Severity: C
Location: design.md § Operability "Cost", "Diagnostics"
Defect: AC-3.4 writes no stamp on failure, so AC-2.3 keeps it stale and every call lists again; "At most one `ls-remote` per clone per threshold" is then false. A broken URL (a moved repository, an `origin` path from another machine) writes no file and so no session-start line; it shows only as exit 1 in the callers' output, which C1 tells the agent to pass over, and at the next setup checklist (Part 11).
Proposed-edit: Cost → "At most one successful `ls-remote` per clone per threshold; while the listing fails, every call lists again (AC-3.4), each bounded by `GIT_TIMEOUT_SECONDS`." Diagnostics, append: "A listing that keeps failing writes no file and prints no session-start line: it shows only as exit 1 with git's error in each caller's output, and fails the Part 11 checklist at the next update."

### DO1-3 — How a project turns the check off is not stated
Severity: C
Location: design.md § Operability "Rollback", "Reset"; § Residuals, first bullet
Defect: "Rollback" covers a release, not the switch. `update.mode` is project-scoped (AC-1.2), so off is a committed change that takes effect in each working tree carrying it, and AC-1.3 leaves an earlier `available` record, and its line, in place.
Proposed-edit: Operability, new bullet: "**Off.** `python scripts/framework_settings.py set update.mode off`, committed like every `config/framework.json` change (the key is project-scoped), stops every listing and write in each working tree that carries the commit; a result file written before keeps its session-start line until it is deleted (Reset) or its release is installed."

### DO1-4 — The listing's bound does not hold on Windows
Severity: C
Location: requirements.md § AC-3.1; design.md § D5 argv paragraph, § Residuals
Defect: On Windows `subprocess.run` calls `process.communicate()` with no timeout after `process.kill()` (CPython `Lib/subprocess.py`, `run`), and git starts its remote helper with `helper->err = 0`, so the helper inherits git's standard error (git `transport-helper.c`, `get_helper`). With `capture_output=True` a stalled https helper holds the call, and the lock, past `GIT_TIMEOUT_SECONDS`.
Proposed-edit: Residuals: "On Windows the bound covers the started git only: `subprocess.run` collects the pipes after its kill, and git's remote helper inherits the captured standard error, so a stalled https remote holds the call past `GIT_TIMEOUT_SECONDS`."

### DO1-5 — Exit 11 and exit 2 read as other things
Severity: C
Location: design.md § D8 C1 and the two `close-session.md` rows; § D9 exit table
Defect: Step 3 of both `close-session` texts re-issues a wait "while it exits 11", and D8 puts the check in that step, where `EXIT_HELD` is 11 for a whole cooldown. Exit 2 is also Python's own status for a script that is not installed (measured: `can't open file … [Errno 2] No such file or directory`, `exit=2`).
Proposed-edit: C1, append: "It runs once and is never re-issued: its 11 is a held release, not a wait's timeout." D9 row 2 → "usage; also Python's own exit when `scripts/framework_update_check.py` is not installed".

### DO1-6 — A call from the update's own worktree replaces the update steps' record
Severity: C
Location: design.md § D6 rules 1 and 2; § Residuals
Defect: Rule 1 (`current`) precedes rule 2 (keep the update steps' record), and the installed tag is the caller's working tree's. After `prompts/update.txt` step 7 writes the new marker in the update worktree, a stale-stamp call from there replaces `in-progress` for the newest tag with `current` before the update lands, and the main checkout's next listing records `available` again.
Proposed-edit: Residuals: "A call from a working tree whose marker already names the newest tag (the update's worktree after update step 7) replaces an `in-progress` record for it with `current` (D6 rule 1 precedes rule 2); keeping that record until the update lands is #93's."

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
