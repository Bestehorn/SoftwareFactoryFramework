# DevOps / operability review — issue #90 design, iteration 02 (delta)

## Iteration 1 findings

- **DO1-1 (B) — RESOLVED.** AC-2.2 decides the throttled state "with the record's tag as the newest tag"; D4 "Fresh at
  step 6 or 8" calls `decide(... installed=installed_tag(root=root) ...)`; D6 and D9 judge it against this working
  tree's installed tag; scenario 1 expects `current v2026.01.06 (recorded ` after the marker edit; Correctness AC-2.2
  holds "a fresh `available` record for the installed tag returns 0 without listing".
- **DO1-2 (C) — RESOLVED.** Operability "Cost" and "Diagnostics" carry the proposed text.
- **DO1-3 (C) — RESOLVED.** Operability "Off" carries it; Residuals, first bullet, routes the stale line to #95.
- **DO1-4 (C) — RESOLVED** by a design change: D5 sends git's output to `tempfile.TemporaryFile(dir=<shared git
  directory>)`, never pipes, and Correctness AC-3.1 asserts files, not `subprocess.PIPE`. Checked in CPython 3.14.2
  `Lib/subprocess.py`: `run` calls `process.communicate()` after `process.kill()` on Windows, and `communicate` with
  no pipe (`[self.stdin, self.stdout, self.stderr].count(None) >= 2`, no timeout) calls only `self.wait()`, which
  waits for git alone.
- **DO1-5 (C) — RESOLVED.** C1 ends "It runs once and is never re-issued: its 11 is a held release, not a wait's
  timeout."; D9 row 2 names Python's own exit 2.
- **DO1-6 (C) — RESOLVED** as a residual (Residuals, second bullet); D9 "Writers" now contradicts it (DO2-1).

## Delta

Throttled re-decision across linked worktrees: each working tree gets its own answer from the shared record, as
designed; the defect is the contract text (DO2-1), the gap the end-to-end coverage (DO2-2). Temporary output files:
git's two output files leave nothing after a killed or crashed call (DO2-3 names the one file that can stay). "Runs
once, never re-issued": no defect. C1 applies per run of the step, the text test pins the phrase, and no gate in
`src/hooks` acts on an arbitrary command's exit 11 (`gate_no_idle_wait.py` names only `wait-run` and `pipeline wait`).

### DO2-1 — The call contract says the check keeps the update steps' record where D6 replaces it
Severity: B
Location: design.md § D9 "Writers", last sentence; § D6 rules 1 and 2; § Residuals, second bullet
Defect: D9 states "The check keeps a record of the update steps while the newest tag is the tag it names", but D6
rule 1 runs before rule 2, so a listing from a working tree whose marker already names that tag (the update's
worktree after `prompts/update.txt` step 7) replaces `in-progress` with `current`. The Residuals bullet this revision
added gives the defence against that to #93, and #93 reads D9.
Material-because: AC-6.2 — the docstring and `docs/framework-update-check.md` must state the writers that the keeper's
tick and #93 rely on, and this sentence states a keep rule the check does not implement. A #93 built on it leaves
the main checkout's throttled call deciding `available`, exit 10 (D9: the tick "runs the update steps on exit 10"),
for a release whose update is already in progress.
Proposed-edit: D9 "Writers", last sentence → "The check keeps a record of the update steps while the newest tag is
the tag it names and is newer than the calling working tree's installed tag; a listing from a working tree that
already runs that tag replaces it with `current` (D6 rules 1 and 2)."

### DO2-2 — The end-to-end check never runs two working trees on different markers
Severity: C
Location: design.md § End-to-end check, scenario 7
Defect: In scenario 7 the linked worktree and the main checkout carry the same committed `v2026.01.05` marker. The
DO1-1 property, one record giving two answers, is therefore exercised only in-process, and every scenario passes
with an `installed_tag` that reads the main checkout's marker rather than the caller's root.
Proposed-edit: Scenario 7, append: "With the linked worktree's marker then edited to `v2026.01.06`, its check exits 0
with `current v2026.01.06 (recorded `, the main checkout's check still exits 10 with `(recorded `, and the result
file is byte-identical."

### DO2-3 — A killed write can leave a file that Reset does not name
Severity: C
Location: design.md § Operability "Reset"; § D3 "Writes"
Defect: git's output files leave nothing behind: in CPython 3.14.2 `Lib/tempfile.py`, `TemporaryFile` is
`NamedTemporaryFile` with `O_TEMPORARY` on Windows ("causes the OS to delete the file when it is closed"), and
`O_TMPFILE` or an immediate unlink elsewhere. `framework_settings._write_atomically`, by contrast, removes its
`mkstemp` file only in its `except` branches, which a killed process never runs, so a `.framework-settings-*.tmp`
file can stay in the shared git directory.
Proposed-edit: Reset, append: "A call killed inside a write can leave one `.framework-settings-*.tmp` file in the
shared git directory; nothing reads it, and deleting it is safe."

### DO2-4 — A throttled exit 10 can come with no session-start line
Severity: C
Location: design.md § Operability "Diagnostics"; § D4 "Fresh at step 6 or 8"
Defect: The throttle decides afresh against this working tree's marker and today's date and writes nothing, while
the session start reads the record as written. A `held` `cooldown` record past its `until`, or a `current` record
read from a working tree on an older marker, therefore exits 10 while session start prints no `FRAMEWORK UPDATE`
line.
Proposed-edit: Diagnostics, append: "A throttled call decides afresh and writes nothing, while the session-start line
follows the record as written, so exit 10 can come with no session-start line until a listing records `available`."

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
