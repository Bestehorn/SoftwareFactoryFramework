# DevOps / operability review — issue #92 design, iteration 01

### DO1-1 — No run is ever `active`, so HOLD is inert in production
Severity: A
Location: requirements.md § AC-3.3; design.md § D4 "Live", § Correctness Properties AC-3.2 to AC-3.5, § End-to-end check scenario 2
Defect: Liveness requires registry `status == active`, a value nothing writes: `gate_session_register._upsert_registry` seeds `"status": entry.get("status") or "starting"`, no hook or payload script writes `active`, the agent texts name only `starting` (Kiro orchestrator, "Identify your entry") and `done` (Claude orchestrator close-out, Kiro `close-session`), and no spec-conductor text touches the registry. So every other run reads as not live and a contract change is FOLLOWed under a working run. The parametrized test and E2E scenario 2 pass only because they write `status: active` by hand.
Material-because: AC-3.2 (issue AC-3). This is wrong-behaviour: the checkout moves under a live, unparked run, the error D4 itself calls the harmful one.
Proposed-edit: AC-3.3 → "A registered run SHALL be live when its registry `status`, stripped and lower-cased, is not `done`, and the newer of its `last_heartbeat` and the modification time of its `resume_state.md` lies within `LIVE_WINDOW_SECONDS` of now." D4 "Live", first bullet → "`status`, stripped and lower-cased, is not `done`;" (`REGISTRY_ACTIVE` becomes `REGISTRY_DONE = "done"`). Correctness AC-3.2 to AC-3.5: move `starting` from "Not holding" to "Holding: `starting` with a fresh state mtime", and add `done` to "Not holding". E2E scenario 2: write the second entry the way the seed writes it (`status: starting`).

### DO1-2 — A linked worktree on a feature branch reports DIVERGED on the update issue
Severity: B
Location: requirements.md § Glossary "Checkout", AC-2.3, AC-4.4; design.md § D3, § D6 "BLOCKED and DIVERGED"
Defect: "Checkout" means any `Context.project_dir`, and sessions do run with it set to a linked worktree (`hooks.py` LAUNCHER note, "a resumed worktree session"; `hooklib.local_settings_file` handles that layout). An issue worktree branched before a release keeps the older marker, and its own commits make `merge-base --is-ancestor HEAD <ref>` exit 1. D6 then refuses the stop once, has the agent ask the operator, and has it post `<host>: cannot follow <tag>: DIVERGED`. The per-host-and-tag dedup then suppresses or contradicts what the main checkout itself reports.
Material-because: This is wrong-behaviour: every host that has an issue worktree open across a release gets a false lag record on the update issue, while the ask (prompt.md § Goal) is about "every machine's main checkout".
Proposed-edit: Glossary → "**Checkout** — the main checkout: `Context.project_dir` when `project_dir/.git` is a directory (`hooklib._git_dir_noexec`). In a linked worktree the session start prints the lag head only (AC-5.2), no verdict is computed, and the loop gate does not refuse on account of the release." D3 first sentence, and D6's `gate_reinject` and `gate_issue_loop` paragraphs: add "for a main checkout (Glossary)".

### DO1-3 — The stated rollback does not reach machines that already followed
Severity: B
Location: design.md § Operability "Rollback"
Defect: "A revert restores today's check" is true only when the revert ships as a NEWER release. A revert of the framework-update PR on a project's trunk puts back a marker with an OLDER tag, and with a `CONTRACT_VERSION` that is equal or lower. Neither rule of D1 step 5 makes that stale, so every machine that followed stays on the reverted release, its HEAD strictly behind the trunk, and nothing reports it.
Material-because: This is wrong-behaviour: the documented rollback silently fails on every machine except one fast-forwarded by hand.
Proposed-edit: Rollback → "A bad release, this one included, is rolled back by a newer release (`vYYYY.MM.DD.N`) promoted with `prompts/update.txt`, which pins the newest tag (step 1), and every machine follows it as FOLLOW. A revert of the framework-update PR on the trunk names an older tag and is announced to no machine. Under the reverted code, an entry in the new cache form misses under the old key."

### DO1-4 — The bootstrap release is left undecided
Severity: C
Location: design.md § Residuals, first bullet
Defect: The design leaves open whether the release that ships this bumps `CONTRACT_VERSION`. Today's hooks compare nothing else, so without a bump every existing machine needs one fast-forward by hand (MIGRATION.md §3b; update.txt "Reaching the sessions already running").
Proposed-edit: Decide it in D2. Either "this change bumps `src/hooks/CONTRACT_VERSION`, so today's check announces the release that ships it (UB-2)", with that file in § Files, or "each machine's first follow is by hand, as MIGRATION.md §3b says".

### DO1-5 — The cost and visibility of HOLD are not stated
Severity: C
Location: design.md § Operability "Cost", "Diagnostics"
Defect: HOLD writes no acknowledgement. So every turn-end of every held run computes the verdict again (three git starts, the cost `framework_stale_cached` exists to avoid) and logs `FRAMEWORK_HOLD`. Two continuous loop runs on one clone each hold the other's contract change until one of them ends, and only the decision log and the agents' context show it.
Proposed-edit: Cost → "... at Stop, on every turn-end while the release is unacknowledged, every turn-end of a HOLD included." Residuals: "A long HOLD (two loop runs that never park) shows only in the decision log and at session start."

### DO1-6 — The session-start verdict leaves no log line
Severity: C
Location: design.md § D6 `gate_reinject`, § Operability "Diagnostics"
Defect: `gate_reinject` logs `INJECTED` or `UNREGISTERED` without the verdict, and the loop gate reaches its freshness block only for a run with claimed work. On a machine whose sessions are unregistered, BLOCKED or DIVERGED is therefore recorded nowhere.
Proposed-edit: D6 `gate_reinject`: "when stale, its existing log line also carries `framework=<verdict> trunk=<ack key>`."

### DO1-7 — P2 is left to the agent to judge by hand
Severity: C
Location: design.md § D10, the rows for both orchestrators' Remote Sync 1b and for `prompts/update.txt` step 9
Defect: These texts have the agent decide "live and not parked" itself, although the hooks already compute it (D4) and print it (D6).
Proposed-edit: In those rows: "P2 is the hooks' verdict: on FOLLOW run the printed command, on HOLD wait. Where the checkout's hooks predate this change, P1 alone applies."

### DO1-8 — The window can be read two ways
Severity: D
Location: design.md § D4 "Live"
Defect: "within `LIVE_WINDOW_SECONDS` before `now` (or after it)" has two readings.
Proposed-edit: "`abs(now - newest) <= LIVE_WINDOW_SECONDS`".

NOT-CLEAN (1 A, 2 B)
