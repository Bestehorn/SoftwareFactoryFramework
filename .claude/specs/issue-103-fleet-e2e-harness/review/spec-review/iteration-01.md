# Spec review — issue #103, design iteration 01 (combined spec-review lane)

Verdict: NOT-READY

Reviewed at d249a04: `requirements.md`, `design.md`, `prompt.md`, `decisions/decision-log.md`, `research/*.md`.

### B1 — AC-1.7 contradicts D3's two session ends and their oracle
Severity: B
Location: requirements.md § AC-1.7; design.md § D3 steps 2–3, Correctness Properties row AC-1.7
Defect: AC-1.7 says every Stop exit 2 continues the session and that reaching `--max-turns` is an error, but D3 ends with success on a block once `continuations` equals `CONTINUATION_CAP`, and ends with `error_max_turns` only when an assistant event beyond the limit is needed; the AC-1.7 oracle "A Stop that always blocks, with no limit: `CONTINUATION_CAP` + 1 Stop records, then success" asserts what AC-1.7 forbids.
Material-because: AC-1.7 is contradicted by its own design and test; implemented as written, a session whose reply count equals its turn limit (D9's `MAX_TURNS`, X1's one-reply plan) ends `is_error` true, and an always-blocking Stop with no `--max-turns` never ends.
Evidence: code.claude.com/docs/en/hooks, Stop: "after stop hooks have continued the turn eight times in a row, Claude Code overrides the next block and ends the turn. The count of consecutive continuations resets each time Claude calls a tool."; design.md § D3, closing paragraph ("read as needing a turn beyond the limit").
Proposed-edit: replace AC-1.7's two IF clauses with "IF one exits 2, THEN the fake SHALL continue the session instead of ending it, unless the Stop hooks have already continued it `CONTINUATION_CAP` times in a row since the last tool call, when it SHALL end the turn as if no hook blocked (research "Hooks"); IF the session needs an assistant event after `--max-turns` of them, THEN the fake SHALL write a `result` event with `is_error` true and exit non-zero." Delete D3's sentence "AC-1.7's "reaches `--max-turns`" is read as …", which the restated AC makes redundant.

### C1 — UB-1 cites a test that checks only its collection half
Location: requirements.md § UB-1
Defect: `test/test_e2e_layout.py` `test_the_default_configuration_collects_no_e2e_test` runs `--collect-only -c pyproject.toml test/e2e` and checks only the exit code, `no tests collected` and the collection-error markers; it observes no network call, credential read or process start. Design's UB-1 row adds the guarded conftest load, so the behaviour is protected, but the requirement does not say where.
Evidence: that test's body; design.md Correctness Properties UB-1; `test/test_client_contract_layout.py` `_load_conftest_offline`.
Proposed-edit: parenthetical → "(`test/test_e2e_layout.py`: `test_the_default_configuration_collects_no_e2e_test` for the collection; the conftest's load by path under X1's `offline_guard` and `_no_process_start` for the import)".

### C2 — AC-1.1's domain is wider than D1 and its property
Location: requirements.md § AC-1.1; design.md § D1, Correctness Properties AC-1.1
Defect: `session_builder.arguments` takes any prompt and session-id string, but D1 parses `-p` as an option with a value through `argparse`, which refuses a value that starts with `-` and holds no space, and D1/D2 refuse a non-UUID `--resume`; the property "for generated plans (prompt text, …)" goes red on such a prompt unless its strategy excludes it.
Evidence: `session_builder.py` `arguments` (`PRINT_FLAG`, `plan.prompt`, any `str`); probe on the venv's Python 3.14: `-p -x` and `-p --` give "argument -p: expected one argument", `-p "- x"` and `-p -1` parse.
Proposed-edit: AC-1.1 "accept every argument list … builds for a prompt that does not start with `-` and a UUID session id"; AC-1.1 property "(prompt text not starting with `-`, …)".

### C3 — AC-1.2's "result last" has no exception for the refusals
Location: requirements.md § AC-1.2
Defect: AC-1.2 requires one `result` event last except under AC-2.5, while AC-1.1 and D1 refuse before any output (oracle: "no stdout line"), and D3's missing state file exits 2 after `system`/`init` with no `result`.
Evidence: design.md Correctness Properties AC-1.1, AC-2.1; § D3 park paragraph.
Proposed-edit: "one `result` event last, except under AC-2.5 and when the fake refuses its arguments or its script (exit 2)".

### C4 — AC-2.3's event set omits `drain`, which D3 accepts
Location: requirements.md § AC-2.3
Defect: E is limited to the values of design note §3 "A leg parks and resumes" (`ci <run> | landing #<PR> | trunk <run> | approval #<PR> | answer`), but the same section's "Stopping a leg" parks on `drain`, and D3 validates only that `event` is single-line text.
Evidence: `docs/reports/fleet-keeper-design-2026-12-04.md` §3 "Stopping a leg": "the leg parks on `drain`"; design.md § D3 validation.
Proposed-edit: "E a single-line `PARKED_ON` value (design note §3: those of "A leg parks and resumes", and `drain` of "Stopping a leg")".

### C5 — AC-4.5's last clause cannot hold for the ini pin
Location: requirements.md § AC-4.5
Defect: "each SHALL still fail on a test the default collection gathers or a test its suite should not collect" binds `test_the_e2e_configuration_holds_only_its_python_files`, which reads only `pytest.ini` (`configuration_problems`); neither named test runs the default collection.
Evidence: `test/test_e2e_layout.py` bodies; design.md D12 ("unchanged, since the ini is unchanged").
Proposed-edit: "…; the first SHALL still fail on a missing scenario or on a test its suite should not collect."

### C6 — The design's choices are not in the decision log
Location: design.md § Design choices; decisions/decision-log.md
Defect: its eight choices with refused alternatives have no DL entry; the log holds DL-001 to DL-003, phase REQUIREMENTS.
Evidence: `.claude/rules/agent-state-convention.md` §2 rule 4 ("An entry is owed for: … a design choice between alternatives"); `proportionality.md` "move rationale to the decision log".
Proposed-edit: append one phase-DESIGN entry per choice; cut each bullet of § Design choices to the choice and its DL id.

### D1 — D10 leaves the verifier's collection sentence false
Location: design.md § D10, § Files
Defect: only the run line changes, so the docstring keeps "``test/e2e/pytest.ini`` (``python_files = e2e_*.py``) collects this module" after the rename.
Proposed-edit: "Its docstring's collection sentence and run line change; its code is unchanged."

### D2 — the map's installer entry keeps "needs AWS access"
Location: design.md § D10, `docs/forLLMConsumption.md` bullet
Defect: the `test/e2e_installer/` entry says "Kept apart from `test/e2e/`, whose e2e group needs AWS access"; D10 rewrites only the `test/e2e/` entry.
Proposed-edit: add "and the `test/e2e_installer/` entry's clause on the e2e group" to that bullet.

### D3 — a residual says a documented shape was not found
Location: design.md § Residuals, third bullet
Defect: the hooks reference's Stop example shows `background_tasks` (`id`, `type`, `status`, `description`, `command`) and `session_crons` (`id`, `schedule`, `recurring`, `prompt`) elements.
Proposed-edit: "The fake sends empty `background_tasks` and `session_crons`; the element shapes of the hooks reference's Stop example are not modelled."

## Author-reported points
- UB-1 citation: C1. AC-1.7 reading: B1. `drain`: C4. AC-4.5 ini test: consistent; its clause is C5.
- `--settings` inline JSON: no finding, a superset of what `arguments` builds. `-p` value: C2.
- PreToolUse-only matchers: no finding; `hooks.py` `tool_matcher` gives matchers to tool events only.
- One worker on ubuntu-latest: no finding; `build_command` adds no `-n` when `local_workers` is 1, and xdist
  `plugin.py` sets `dist` `no`, `tx` empty at `numprocesses == 0`.
- "Same handler": no finding; the reference says only that it "runs once", and D4 states its reading.

NOT-CLEAN (0 A, 1 B)

A: 0, B: 1, C: 6, D: 3
