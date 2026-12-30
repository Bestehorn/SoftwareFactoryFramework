# Test architect — design review, iteration 01 (#182)

### T1 — AC-1.1's absent-dispatcher clause has no discriminating case
Severity: B
Location: design.md § Testing strategy, row `src/hooks/tests/test_dispatcher.py`
Defect: "an installed root without a dispatcher exits 0 with no output" names no dispatcher in the target, so it is green before the change and a launcher that falls back to `<project>/.claude/hooks/hooks.py` passes it.
Material-because: AC-1.1 ("SHALL exit 0 without starting a dispatcher when that file is absent") is not tested.
Proposed-edit: "a usable root without `.claude/hooks/hooks.py` while the target holds a stub dispatcher that prints its path: exit 0, no output (today's launcher runs the stub)".

### T2 — AC-2.4's `run_tests.py` and config clauses are unreachable
Severity: B
Location: design.md § Testing strategy, row `test/test_framework_root_agreement.py` ("no venv, so the refusal names the venv…") and the pre-push sentence under the table
Defect: with no venv both hooks exit at their venv check before `PRECOMMIT_CONFIG` is used or `scripts/run_tests.py` runs, so only the venv clause can fail.
Material-because: AC-2.4 (`scripts/run_tests.py` from the root; `.pre-commit-config.yaml` from the work tree, else the root) is not tested.
Proposed-edit: the git-hook rows give the root stub `venv` executables (at the paths the hooks test) that print their arguments, and a stub `scripts/run_tests.py`; assert `--config <work tree>/.pre-commit-config.yaml` with that file present and `--config <root>/.pre-commit-config.yaml` without it; the pre-push row writes `ci-outage-mode` in the target's common directory and asserts the stub python got `<root>/scripts/run_tests.py`; the unusable rows assert no stub ran (AC-3.2).

### T3 — UB-5 rests on tests that do not exist
Severity: B
Location: design.md § Testing strategy ("`ci_outage_mode`'s existing tests cover UB-5 unchanged"); § Acceptance criteria mapping, row UB-5
Defect: a Grep of `ci_outage_mode|ci-outage-mode` over the three suites finds only a layout row (`test_framework_install_layout.py`), prose phrases (`test_remote_sync_texts.py`) and `gate_tdd`'s own test; none exercises `pre-push`'s `OUTAGE_MARKER`, which D10 edits around.
Material-because: UB-5 is not protected (regression).
Proposed-edit: replace the sentence with "UB-5: the configured pre-push row (T2) writes `ci-outage-mode` in the target's common directory and asserts `CI-OUTAGE MODE is ACTIVE`"; mapping row UB-5 → "agreement test, pre-push row".

### T4 — AC-2.1's lessons and map are never asserted
Severity: B
Location: design.md § Testing strategy, row `src/payload/test/test_memory_compile_root.py`
Defect: the row checks `LEDGER` and `CLAUDE_MD`, while D7 rebinds `FOR_LLM`, `LESSONS`, `LEDGER` and `ARCHIVE` one by one in `main`; a missed `LESSONS` or `FOR_LLM` passes every row.
Material-because: AC-2.1 names "the lessons, the map" under the framework root.
Proposed-edit: "`ledger add` and `lesson add` from `A` write `B/docs/findings-ledger.md` and `B/docs/lessons-learned.md` and nothing in `A`; `report` measures `A`'s `CLAUDE.md` and `B`'s `docs/forLLMConsumption.md` (seeded with a size unlike `A`'s)".

### T5 — AC-4.1 and AC-4.2 have no oracle a bypassing reader fails
Severity: B
Location: design.md § Testing strategy, rows `src/hooks/tests/test_framework_root.py` and `src/payload/test/test_framework_settings.py`
Defect: both assert where files land under a real record, which a reader with its own copy of D1 also satisfies; nothing counts calls of `framework_settings.framework_roots`.
Material-because: AC-4.1 ("every reader … SHALL take its root from that function") and AC-4.2 ("called once per run") are not tested.
Proposed-edit: `test_framework_root.py` adds "with `lib.framework_root` patched to return a third directory, `state_base`, `contract_version`, the accessor, `project_wrapper` and `python_interpreter` follow it"; each payload row's configured case adds "`framework_settings.framework_roots` wrapped by a counting stand-in: `main` calls it once". `hooks._degraded_stop` cannot load the library (D5): restate AC-4.1 as "every reader … other than the library-free Stop counter".

### T6 — The readers disagree on whitespace; AC-4.3 is tested by examples only
Severity: B
Location: design.md § D1 "Grammar" ("after stripping whitespace"); § D10 (`tr -d '\r\n'`, `[[:space:]]`); § Testing strategy ("Example tests throughout…")
Defect: measured in Git Bash: for the bytes `C2 A0` + `{"root": "/tmp"}` the launcher's split-and-`strip()` grammar matches with value `/tmp` while D10's `sed -E` pattern prints nothing (the hook refuses); `tr -d '\r\n'` also deletes a CR inside the value that the Python readers keep. The table holds neither case.
Material-because: AC-4.3 ("the same framework root, or all find it not usable") is contradicted; one grammar parsed four ways is an input domain.
Proposed-edit: D1 "after stripping whitespace" → "after stripping only space, tab, line feed, vertical tab, form feed and carriage return", plus "the value holds no control character"; "Example tests throughout: the layouts are a finite table, not an input domain" → "Example tests for the layouts, plus one Hypothesis property over record texts (grammar tokens, ASCII and non-ASCII whitespace, CR/LF, backslash, BOM, absolute, relative and other-platform paths): the launcher and both resolvers agree on every example, `pre-commit` on a bounded `max_examples`".

### C findings (same pass; none adds scope)
- T7 C — E2E step 3: `run_bounded` takes no environment and `child_environment` drops `CLAUDE_PROJECT_DIR` (`CHILD_ENVIRONMENT_REMOVED`); restate as "a bounded `subprocess.run` with `child_environment()` plus `CLAUDE_PROJECT_DIR=<target>`".
- T8 C — E2E step 6: give the status call `-c core.excludesFile=` (as `e2e_installer.py` does for `git add`) so a global ignore list cannot hide a leak.
- T9 C — E2E step 5 expects `(config/framework.json)`; D8 says a framework file under a usable root "is named in full", but the accessor names origins relative to its root. Restate D8 to except the accessor's origins.
- T10 C — the payload rows' unusable case asserts the record only; AC-3.1 also names "the path the record holds": use a record naming a missing directory and assert both.
- T11 C — UB-3's `--no-commit`: the `test_dispatcher.py` row adds "`registration --local --no-commit` over a previous-launcher no-commit hook leaves one new entry per event".
- T12 C — D6 bullet 2 lets an unopenable record raise in the launcher, which AC-3.3 ("resolve every path as for a directory that is not configured") does not allow; restate one of them.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | agreement; dispatcher; E2E 3 | GAP (T1) |
| AC-1.2 | framework_root; round3; follow; E2E 3 | COVERED |
| AC-1.3 | framework_root; delivery_gates | COVERED |
| AC-1.4 | framework_root; reinject; follow | COVERED |
| AC-1.5 | delivery_gates; reinject; follow; framework_root | COVERED |
| AC-2.1 | payload rows; E2E 4, 5 | GAP (T4) |
| AC-2.2 | github compat; merge_steward; run_checks; memory_compile_root | COVERED |
| AC-2.3 | update_check; update_issue | COVERED |
| AC-2.4 | agreement | GAP (T2) |
| AC-3.1 | payload unusable rows | COVERED (T10) |
| AC-3.2 | agreement | COVERED |
| AC-3.3 | agreement | COVERED (T12) |
| AC-4.1 | framework_root | GAP (T5) |
| AC-4.2 | framework_settings | GAP (T5) |
| AC-4.3 | agreement | GAP (T6) |
| AC-5.1 | e2e_framework_root 1–5 | COVERED |
| AC-5.2 | e2e_framework_root 6 | COVERED (T8) |
| UB-1 | not-configured rows; existing suites | COVERED |
| UB-2 | delivery_gates; dispatcher | COVERED |
| UB-3 | dispatcher | COVERED (T11) |
| UB-4 | framework_root | COVERED |
| UB-5 | none (cited tests absent) | GAP (T3) |

Named files and fixtures exist; `pytest.ini` collects `e2e_*.py` for `installer-e2e` on both runners.

Verdict: NOT-READY
A=0 B=6 C=6 D=0
