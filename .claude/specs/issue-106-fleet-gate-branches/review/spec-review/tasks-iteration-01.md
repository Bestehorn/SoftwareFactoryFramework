# Tasks review — issue #106, iteration 01 (spec-review)

Reviewed: `tasks.md` against `requirements.md` and `design.md` (approved at design iteration 03).

Holds: every path of design § Files has an owning task (hooklib 0.1/1.5, gate_reinject 0.3/1.6, gate_issue_loop
0.4/1.7, gate_stop_failure 0.5/1.8, gate_fleet_stop 0.2/2.3, the three existing suites 1.1–1.3, test_fleet_gates
1.4/2.1, the properties file 2.2, the four texts 2.4, the ledger 2.5); every test § Testing Strategy names is named by
one TEST task; each wave's files are disjoint, and every cross-task dependency is on an earlier wave's interface
(1.6–1.8 and 2.3 call `live_fleet_leg` through 0.1's stub). Each TEST precedes its IMPL. Every name a test reads
exists from Wave 0 (`hooks.dispatch` and `Context` already take `host_root`). The Final section runs lint, types and
security and 0.6's diff checks before the push, and F.1 is design § Testing Strategy's E2E line (`ci.yml` runs a
branch only on `pull_request`; `verify` has the `tests` leg; `report` needs it). Under the byte cap; no line number
or measurement.

Author choices:
- Stub `run` returning `lib.allow()`: sound. `hooks.dispatch` appends `<name>: skipped after an internal error` to
  stderr and logs `ERROR` for a raising pre-tool-use gate, which every shell and write dispatch of the existing suites
  would then carry (UB-7, AC-5.1).
- D6 constants with design values in Wave 0: sound; #104's Wave 0 did the same
  (`issue-104-fleet-parked-release/tasks.md` 0.1), and the red rows fail on gate output no Wave 0 task changes.
- Four ledger rows: correct. `requirements.md` § Residuals routes the unrouted tools to a row; `design.md` § Residuals
  routes the BRANCH shape, the `<remote>` word and `gate_tdd.classify`; `review/review-latest.md` owes the last.
- F.2: in scope. `requirements.md` § Residuals names the comment on K2 #110, `design.md` § Residuals the one on KR3
  #133; `comment-issue <n> --body-file` exists (`scripts/github_api/commands/issues.py` `cmd_comment_issue`).
- No `docs/forLLMConsumption.md` edit: sound. Design § Files does not list it, and the map's `src/hooks/` entry
  describes the runtime generically ("discovered `gate_*.py`") with no per-gate inventory.

## A — Execution blockers

None.

## B — Intent deviations

None.

## C — Clarifications

### C1 — 2.2's red never reaches an assertion
Severity: C
Location: tasks.md § Wave 0, 0.2; § Wave 2, 2.2
Defect: `is_drain_command` raises `NotImplementedError` in Wave 0, so both P-AC3 properties fail on that error before
their `assert`; 2.2 is the one TEST task with no row that fails on its oracle.
Material-because: no criterion broken; Wave 2's capture still passes `red_for_right_reason.py` on 2.1's assertion
failures (`FAILED .*::` is in its `RIGHT_REASON_RE`).
Proposed-edit: in 0.2, after "raising `NotImplementedError`", insert "but `is_drain_command`, which returns `False`,
so `test_drain_commands_are_allowed` falsifies on its assertion".

### C2 — Waves 0 and 1 green-capture no `test/` module that loads the files they edit
Severity: C
Location: tasks.md § Every wave, "Captures"
Defect: only Wave 2's green adds `test/` modules, and only for 2.4's files; `test/test_run_identity_parked.py` loads
`src/hooks/hooklib.py` by path (`HOOKLIB_PATH`), `test/test_kiro_hook_commands.py` imports `hooks` and `hooklib`,
and `test/test_remote_sync_texts.py` `test_no_gate_reads_sibling_merge` reads every `src/hooks/*.py`, the new gate
included — files Waves 0 and 1 edit or create.
Material-because: none at the push (Wave 2's green runs `test_run_identity_parked.py` through `run-identity.md`);
the risk is a wave commit whose affected tests (`post-activity.md` §1) were not run.
Proposed-edit: "Green: the same files, 0.6's guard files, and every `test/` module that names a file the wave edits
or creates." — and delete "Wave 2's also every `test/` module that names a file 2.4 edits."

### C3 — 0.6's toolchain check does not say it compares the `files` keys
Severity: C
Location: tasks.md § Wave 0, 0.6
Defect: `config/toolchain.json` `files` maps each installed path to its product source, and its values include
`src/hooks/hooklib.py`, `src/hooks/gate_issue_loop.py`, `src/hooks/hooks.py` and
`src/hooks/tests/test_stop_gates.py`, which this change edits; "lists no file of `config/toolchain.json` `files`"
read against the values fails on every product file.
Material-because: wording; the intended check (no installed toolchain path) is satisfiable.
Proposed-edit: "lists no key (installed path) of `config/toolchain.json` `files`".

## D — Nits

### D1 — "Test rules" reads as binding every new test to a host root and eight causes
Location: tasks.md § Every wave, "Test rules"
Defect: `test_desktop_texts_are_today_s`, `test_loop_live_leg_message_functions_name_no_desktop_instruction` and
`test_the_stop_gate_judges_only_tools_the_matcher_routes_today` take no host root; the eight causes serve only the
rows "for each not-owned cause".
Proposed-edit: "Every new test in `src/hooks/tests/` that injects a host root follows § Testing Strategy's opening
paragraph: under `tmp_path`, seeded as `test_stop_gates.FleetArena` does, `environ={}`, and afterwards holding only
the seeded files (UB-5); a row for each not-owned cause uses its eight causes; `DESKTOP_INSTRUCTIONS` is a test
constant."

### D2 — 0.6's "existing tests untouched" is qualified by 1.2 and 1.3
Location: tasks.md § Wave 0, 0.6
Proposed-edit: "green, their existing test bodies untouched but for 1.3's restated test (1.2 edits only the
`FleetArena` and `Freshness` helpers), in every run from this wave on."

### D3 — 2.5's `--evidence` clause is unclear
Location: tasks.md § Wave 2, 2.5
Proposed-edit: "`--evidence` is `.claude/specs/issue-106-fleet-gate-branches/design.md § Residuals` for the first
three rows and the same directory's `requirements.md § Residuals` for the fourth."

### D4 — F.1's Validates omits what its tests carry
Location: tasks.md § Final, F.1
Defect: `test_loop_live_leg_is_told_to_park` validates AC-1.4 and AC-1.5, and `test_the_stop_gate_through_the_dispatcher`
UB-5 (design § Testing Strategy).
Proposed-edit: "Validates: AC-1.3, AC-1.4, AC-1.5, AC-2.1, AC-3.1, AC-3.2, UB-5, UB-7, UB-8".

Verdict: READY (A+B = 0: 0 A, 0 B)
