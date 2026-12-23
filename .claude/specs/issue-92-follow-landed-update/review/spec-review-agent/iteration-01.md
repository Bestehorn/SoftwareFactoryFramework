# Spec review — issue #92, iteration 01 (spec-review-agent: completeness and consistency)

### SR1-1 — A working run whose registry status is `starting` never holds a contract change
Severity: B
Location: requirements.md § AC-3.3; design.md § D4 "Live", § Correctness Properties AC-3.2 to AC-3.5 ("Not holding: `starting`"), § End-to-end check scenario 2
Defect: Live requires registry `status` to be `active`, but `gate_session_register._upsert_registry` seeds `"status": entry.get("status") or "starting"`, `spec-conductor.md` names no registry field, and `issue-work-orchestrator.md` § Run registry says "Refresh your heartbeat" without naming a status value. In this clone's `.claude/agent-state/issue-work-orchestrator/registry.json` every entry but two reads `starting`, among them run `d064c438`, whose `resume_state.md` records `MODE: ISSUE_LOOP` and `Phase: FIX`, `IMPLEMENT`, `VERIFY` for issues 77 to 79.
Material-because: AC-3 of the issue: a working run (every spec-conductor run, and loop runs like `d064c438`) reads as not live, so FOLLOW moves the checkout under it, the direction D4 itself calls harmful.
Proposed-edit: AC-3.3 → "A registered run SHALL be live when its registry `status`, stripped and lower-cased, is `active` or `starting`, and the newer of its `last_heartbeat` and the modification time of its `resume_state.md` lies within `LIVE_WINDOW_SECONDS` of now." AC-3.4 and D4 "Parked" gain "a recorded `Status` in `IDLE_STATUSES`", as `run_is_released` reads it, so a seeded session that never began work does not hold. D4 "Live" first bullet restated the same way. Correctness Properties: "Holding: `starting` with `Status: IN_PROGRESS` and a fresh state mtime"; "Not holding: `done`; `Status: NOT_STARTED`". E2E scenario 2's second entry carries `status: starting`. A new DL entry supersedes DL-003's "not `active`" clause.

### SR1-2 — On a dual project the other host's runs never hold the move of the shared checkout
Severity: B
Location: design.md § D4 "Where", § Residuals second bullet; requirements.md § Glossary "Registered run"
Defect: D4 reads only `ctx.state_base` (`<host.config_dir>/agent-state`, `Context.state_base`), but a dual project has one checkout carrying both `.claude/hooks` and `.kiro/hooks-bin` (`prompts/update.txt` step 7 writes both markers), so a Claude-side FOLLOW moves the hooks a live Kiro run reads, and the reverse; the design records this as a residual.
Material-because: AC-3 ("no registered run on the machine is active") and AC-5 ("SHALL hold for Claude and Kiro") are not met on a dual project, a configuration `prompts/update.txt` supports.
Proposed-edit: D4 "Where" → "`<project_dir>/<h.config_dir>/agent-state/issue-work-orchestrator/registry.json` for each host h of `CLAUDE` and `KIRO` whose file exists; the entry keyed by `session` is skipped in each" (`live_unparked_runs` takes `project_dir` in place of `base`). Glossary "Registered run" → "an entry of either host's registry (D4)". Delete the Residuals bullet "On a dual project, each host's verdict reads only its own registry …". The AC-3.2 to AC-3.5 parametrized test gains "a live run in the other host's registry holds".

### SR1-3 — A loop run at `HANDED_OFF` reads as parked
Severity: C
Location: requirements.md § AC-3.4; design.md § D4 "Parked"
Defect: `phase_is_handoff(Phase)` parks any run, while the `hooklib.HANDOFF_PHASES` comment and `run_is_released` make a hand-off final only under a single-issue `MODE`; in a loop run it is a checkpoint (`gate_issue_loop._brake_message`: "record the next phase (LOAD_ISSUES)").
Proposed-edit: "a hand-off `Phase` under a single-issue `MODE` (`mode_is_single_issue`)".

### SR1-4 — An ignored file at a touched path is overwritten, not BLOCKED
Severity: C
Location: design.md § D3 step 2, § D5
Defect: The `status` call lists no ignored file, and git-scm.com `git-merge` `--overwrite-ignore` reads "Silently overwrite ignored files from the merge result. This is the default behavior."; D5's "refuses and changes nothing when … a touched path changed" does not hold for an ignored path.
Proposed-edit: add to § Residuals: "An ignored file at a touched path is neither reported nor protected: the fast-forward overwrites it (`git-merge` `--overwrite-ignore` is the default)."

### SR1-5 — FOLLOW beside a staged untouched path is asserted, never run
Severity: C
Location: design.md § Correctness Properties AC-2.1; § D5
Defect: git-merge PRE-MERGE CHECKS also says merge "will also abort if there are any changes registered in the index relative to the HEAD commit", with "special narrow exceptions" by strategy; D5 cites only the overlap sentence, and the AC-2.1 test checks the verdict, not the printed command.
Proposed-edit: AC-2.1 property → "FOLLOW holds beside a modified and a staged path that the release does not touch; the printed command then exits 0 and both changes remain."

### SR1-6 — The bytes-mode batch call is unnamed, and `_git`'s signature is load-bearing
Severity: C
Location: design.md § D1 step 3; § D6 last paragraph
Defect: `_git` runs `text=True` with `stdin: Optional[str]`; `test_freshness_cache_spares_git_while_the_refs_are_unchanged` replaces it with `counting(args, cwd, stdin=None, timeout=10.0)`, so a new keyword on `_git` breaks D6's "pass unchanged".
Proposed-edit: D1 step 3 → "The batch runs through a bytes helper beside `_git` (`subprocess.run` with bytes `input`); `_git`'s signature is unchanged."

### SR1-7 — The cost of a lasting HOLD at Stop is unstated
Severity: C
Location: design.md § Operability "Cost"
Defect: HOLD writes no acknowledgement (D6 step 3), so every Stop of a held run recomputes the verdict's three git processes while the hold lasts; the `framework_stale_cached` docstring is the reason Stop-time git calls are cached.
Proposed-edit: append "While HOLD lasts, every Stop of a held run recomputes the verdict, because HOLD writes no acknowledgement."

### SR1-8 — E2E "status unchanged" has no baseline
Severity: C
Location: design.md § End-to-end check scenario 3
Defect: `gate_scoped_temp` writes `.claude/settings.local.json` at session start and running `hooks.py` writes `.claude/hooks/__pycache__/`; the fixture's `.gitignore` names neither.
Proposed-edit: "HEAD and `git status --porcelain` equal their values captured after the fixture's first session start (UB-5)."

### SR1-9 — "a run it holds"
Severity: D
Location: requirements.md § AC-2.3
Defect: "holds" collides with HOLD's "hold the release".
Proposed-edit: "the stop of a run that has claimed unfinished work".

### SR1-10 — AC-4.4 states the agent's conduct, not the report's content
Severity: D
Location: requirements.md § AC-4.4
Proposed-edit: "… the report SHALL tell the agent, on an issue of exactly that title, to post one comment naming this host and the reason unless a comment naming this host and tag is already there, and with no such issue to do nothing."

### SR1-11 — "one decision-log line"
Severity: D
Location: requirements.md § AC-3.6
Proposed-edit: "one decision-log line per Stop event".

Coverage: AC-1 to AC-5, UB-1, the E2E line and the nine work items each map to a requirement, a D-element and a named test in design.md § Acceptance Criteria Mapping; the cited code (`framework_stale`, `framework_stale_cached`, `gate_reinject`, `gate_issue_loop`, `kiro_hooks.EVENTS`, `hooks.REINJECT_SOURCES`) and the D10 text sites match the design's description.

NOT-CLEAN (0 A, 2 B) — NOT-READY
