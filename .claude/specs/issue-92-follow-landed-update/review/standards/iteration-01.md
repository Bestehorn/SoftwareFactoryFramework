# Standards review — issue #92 design, iteration 01

### ST1-1 — A public hooklib function changes its return type without a breaking-change flag
Severity: B
Location: design.md § D1 (the `FrameworkStale` bullet); § Operability "Rollback"
Defect: `framework_stale` and `framework_stale_cached` go from `Optional[Tuple[str, str]]` to a six-field `FrameworkStale`. A caller that unpacks two values (`ref, version = stale`, which is how `gate_reinject.run` and `gate_issue_loop.run` read it today) now raises `ValueError`. The design only says that index access still works.
Evidence: the `src/hooks/hooklib.py` module header says "Callers may rely on these names and on the functions below; nothing else", and project gates (ORDER > 100) import the library.
Material-because: unmaintainable-by-rule `design-principles.md` (3: "If unavoidable, flag explicitly").
Proposed-edit: append to the D1 `FrameworkStale` bullet: "Breaking change (design-principles.md 3): a caller that unpacks the old pair raises `ValueError`. The two callers in `src/hooks` change here; a project gate reads `.ref` and `.trunk_contract`." Append to § Operability "Rollback": "A project gate that unpacks the pair changes with this release."

### ST1-2 — Liveness depends on a registry `status` value that nothing writes
Severity: B
Location: requirements.md AC-3.3, AC-3.4; design.md § D4 "Live", "Parked"; § Correctness Properties AC-3.2 to AC-3.5
Defect: The only code that writes the registry, `gate_session_register._upsert_registry`, sets `status` to `starting` and keeps any existing value. The product texts tell a run to set `status` to `done` at the end and never name `active` (Grep of `clients/`, `prompts/`, `src/hooks/`). So a working run's entry reads `starting`, which D4 tests as "not holding". HOLD then fires only in the E2E fixture, which writes `active` by hand. Dropping the `active` test alone does not fix this: every seeded chat session (`starting`, `Status: NOT_STARTED`) would then hold for a whole window, because AC-3.4's parked set leaves out the idle statuses that `run_is_released` already releases.
Evidence: `src/hooks/gate_session_register.py` `_upsert_registry`; `clients/claude/agents/issue-work-orchestrator.md` § DONE ("Set your registry entry `status` to done"); `clients/claude/docs/run-identity.md` §1 (names the keys, not the values); `src/hooks/hooklib.py` `run_is_released`, `status_is_idle`.
Material-because: AC-3.2 (issue AC-3): a working run is never read as live, so the checkout moves under it. The E2E only covers a state written by hand.
Proposed-edit: AC-3.3 becomes "A registered run SHALL be live when its registry `status` is not terminal (`phase_is_terminal`, which reads `done`) and the newer of its `last_heartbeat` and the modification time of its `resume_state.md` lies within `LIVE_WINDOW_SECONDS` of now." AC-3.4 becomes "A registered run SHALL be parked when `run_is_released` holds for the `Status`, `Phase`, `AWAITING_USER` and `MODE` of its `resume_state.md`, or its `Phase` is `PARKED`." D4 "Live" and "Parked" and the test rows say the same: `starting` with `Status: IN_PROGRESS` holds, `Status: NOT_STARTED` does not, and `HANDED_OFF` counts as parked only with a `SINGLE_ISSUE` MODE. Delete `REGISTRY_ACTIVE`.

### ST1-3 — The design does not say how the bytes-mode batch call relates to `_git`
Severity: C
Location: design.md § D1 step 3; § D3 first paragraph
Defect: D1 says the `cat-file --batch` call "runs in bytes", but `hooklib._git` works in text mode (`text=True`, `stdin: Optional[str]`), and D3 says every call goes through `_git`. Adding a keyword to `_git` would break the four-parameter `counting` stub that `test_stop_gates.test_freshness_cache_spares_git_while_the_refs_are_unchanged` puts in place of `lib._git`, and the design says that test passes unchanged.
Proposed-edit: D1 step 3: "The call goes through `_git_bytes`, a sibling of `_git` with the same fixed argv, no shell and `# nosec` note, so `_git`'s signature stays as it is."

### ST1-4 — The cache key's field names are not made constants
Severity: C
Location: design.md § D8 "Key", "Value"
Defect: D8 makes the value's field names module constants. The key's names, including the new `marker`, stay as the literals `framework_stale_cached` writes today (`"fingerprint"`, `"key"`, `"result"`). This conflicts with coding-standards.md 1.
Proposed-edit: end D8 "Value" with: "Every key and value field name, `marker` included, is a module constant."

### ST1-5 — The design's code shows positional call sites
Severity: C
Location: design.md § D1 step 2; § D6 `gate_issue_loop` steps 1 and 3
Defect: `marker_tag(local_marker(...))`, `framework_ack_key(stale)`, `framework_ack_file(run_dir, key)` and `_freshness_message(ctx, run_dir, stale, verdict)` pass arguments by position. coding-standards.md 4 requires named parameters at every call site. Graded C because the surrounding gate code also passes them by position.
Proposed-edit: write `marker_tag(line=local_marker(project_dir=..., host=...))`, `framework_ack_key(stale=stale)`, `framework_ack_file(run_dir=run_dir, version=key)` and `_freshness_message(ctx=ctx, run_dir=run_dir, stale=stale, verdict=verdict)`.

### ST1-6 — "Live" and `PARKED` depart from run-identity.md without saying so
Severity: C
Location: design.md § D4 "Live", "Parked"; decisions/decision-log.md DL-003
Defect: run-identity.md §1 and the orchestrator's "Run registry & locks" define LIVE as an active status plus a fresh `last_heartbeat`. D4 also counts the state file's mtime, yet DL-003 cites §1 as its driver. A hook reads `Phase: PARKED`, but that value is missing from run-identity.md §5, which agent-state-convention.md §1b names as the authoritative vocabulary. The fleet plan adds it under #104.
Proposed-edit: end D4 "Live" with: "This widens run-identity.md §1 by the state file's mtime, for this check only; the orchestrator's lock reclaim keeps §1." End D4 "Parked" with: "`PARKED` is #104's value; run-identity.md §5 lists it once #104 lands."

### ST1-7 — An empty `paths` tuple signals a failed check
Severity: C
Location: design.md § D3 BLOCKED; § D6 BLOCKED
Defect: "If either call fails, the verdict is BLOCKED with no path" makes `paths == ()` an in-band error marker (coding-standards.md 5). The hook runtime never raises (see the `hooklib` header), so the failure should be an explicit field rather than an empty tuple.
Proposed-edit: in D3, `FollowVerdict` gains `checked: bool  # BLOCKED: False when the touched paths could not be read`. D6 BLOCKED prints "could not be checked" based on that field.

### ST1-8 — `resolve_run_dir`'s state_dir rule is copied
Severity: C
Location: design.md § D4 "State file"
Defect: D4 repeats `resolve_run_dir`'s declared-directory test (`RUNS_RELATIVE_RE`, no `..`, fallback to `runs/<key[:8]>`) for other runs. run-identity.md §1 names three hand-copied resolvers as the cause of Incident `mtime-borrow` ("Add no fourth copy").
Proposed-edit: D4 "State file": "resolved by `declared_run_dir(orch=..., state_dir=..., session=...)`, factored out of `resolve_run_dir` so that both call it."

### ST1-9 — DL-003's Decision field is four sentences
Severity: D
Location: decisions/decision-log.md DL-003
Defect: The schema makes `Decision` one sentence (agent-state-convention.md §2). The log is append-only, so the entry is not edited; later entries keep the field to one sentence.
Proposed-edit: none.

### ST1-10 — Constants joined by semicolons
Severity: D
Location: design.md § D3 and § D4 code blocks
Defect: `FOLLOW = ...; HOLD = ...` and `REGISTRY_STATUS = ...; ...` trigger E702 under `src/hooks/ruff.toml` (its `select` includes `E`).
Proposed-edit: put one constant on each line.

NOT-CLEAN (0 A, 2 B)
