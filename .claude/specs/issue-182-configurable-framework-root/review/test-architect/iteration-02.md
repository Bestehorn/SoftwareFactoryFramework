# Test architect: design review, iteration 02 (#182), delta

## Iteration-01 findings

- T1 RESOLVED. The `test_dispatcher.py` row now reads "a usable root without `.claude/hooks/hooks.py` while the target holds a stub dispatcher that prints its path: exit 0, no output (today's launcher runs the stub)".
- T2 RESOLVED. The agreement row adds "stub venv executables at the paths the hooks test … and a `scripts/run_tests.py`", `--config` asserted both ways, "an unusable record: the refusal names the record and no stub ran". The pre-push row asserts "the stub python got `<root>/scripts/run_tests.py`".
- T3 RESOLVED. The text now says "UB-5: the agreement test's pre-push row writes `ci-outage-mode` … asserts `CI-OUTAGE MODE is ACTIVE`", and the mapping row is updated. `pre-push` prints that line when `$OUTAGE_MARKER` is a file. `ci_outage_mode.py` imports only the standard library and is unchanged (D11).
- T4 RESOLVED. The row now covers "`ledger add` and `lesson add` … `B/docs/lessons-learned.md` … `B`'s `docs/forLLMConsumption.md` (seeded with a size unlike `A`'s)".
- T5 RESOLVED. Added: "with `lib.framework_root` patched to return a third directory …", the counting stand-in paragraph, and the restated AC-4.1 that excepts the degraded Stop counter, which `test_round3.py` covers.
- T6 RESOLVED. The D1 grammar now works on bytes, accepts printable ASCII only and strips spaces only. The launcher and D10 match it, and the Hypothesis property is added. A new defect in the same area is T13.
- T7 to T12 RESOLVED. E2E step 3 now uses "`subprocess.run` … `child_environment()` plus `CLAUDE_PROJECT_DIR`". Step 6 now uses `-c core.excludesFile=`. D8 now reads "except `framework_settings`' origins". Every payload unusable case names the record and the missing directory. `registration --local --no-commit` is in the plan. AC-3.3 is restated as "the launcher SHALL exit 1 …".

## New findings

### T13: On Windows the Python readers and Git Bash disagree on a value that ends in a space or a period
Severity: B
Location: design.md § D1 "Usable"; § D6 `u=`; § D10 `case "$ROOT_VALUE"`; § Testing strategy, the agreement row
Defect: Windows drops a trailing space or period from a path component when it opens a path. Git Bash keeps them. I measured this on this host:
- `os.path.isdir` returns True for `C:/Windows `, `C:/Windows.` and `C:/Windows./System32`.
- `os.path.isfile(os.path.join('C:/Windows ','System32','notepad.exe'))` returns False.
- `[ -d … ]` in Git Bash is false for all three (with `OS=Windows_NT` set).

So for a record `{"root": "<existing dir> "}`:
- The launcher accepts the root, finds no dispatcher, and exits 0 with no message. The gates are then off and nobody sees it.
- `hooklib.framework_root` and `framework_settings.framework_roots` return a root under which no framework file can be opened.
- `pre-commit` refuses the record.

The property ("whitespace … around and inside" the tokens, values that are existing directories) runs in the local Windows paired run. There it finds this disagreement, and the design text allows no fix.
Material-because: AC-4.3 ("the same framework root, or all find it not usable") is contradicted on Windows. Failure class: wrong-behaviour (gates silently off, which is the case AC-3.3 rules out).
Proposed-edit:
- D1 "Usable": before "Then it names an existing directory." insert "No `/`-separated part of it ends in a space or a period (Windows drops both when it opens a path and Git Bash does not, so the readers would disagree)."
- D6 `u=`: insert `' /' not in v+'/' and './' not in v+'/' and` before `os.path.isdir(v)`. This keeps single quotes only and uses no backslash.
- D10: before the drive `case`, add `case "$ROOT_VALUE/" in *' /'*|*'./'*) ROOT_VALUE="" ;; esac`.
- Agreement layout table: add "a value whose last part ends in a space, one whose last part ends in a period, and one with an inner part ending in a period, each naming an existing directory".

### C and D (fix in the same pass; none adds scope)
- T14 C: The pre-push hook carries its own copy of the D10 block, but only one usable-record row judges it. Its `.pre-commit-config.yaml` fallback is never asserted. Edit: the pre-push row also asserts that the stub `pre-commit` got `--config <root>/.pre-commit-config.yaml` (no work-tree file). Add one pre-push row with a record naming a missing directory: the refusal names the record and no stub ran.
- T15 C: Git runs a hook from the top of the work tree. So in the "subdirectory of a configured checkout" row, `pre-commit` resolves the root, while the launcher and both resolvers, given the subdirectory, find it not configured (D1). Edit: state that row's expected answers per reader.
- T16 C: AC-4.1's patched-`lib.framework_root` test lists five readers. D5 also routes `framework_stale(marker_dir=…)`, `live_unparked_runs(framework_root=…)` and `gate_reinject.update_report`/`update_record` through `ctx.framework_root`. Edit: add "the release marker, the update record and the live-run read follow it" to that row.
- T17 C: The property starts the launcher, and `pre-commit` through `git commit`, for every example. Every Hypothesis test in the repository sets `@settings(deadline=None, …)` (for example `test/test_forge_support.py`, `test/cdk/test_deploy.py`). Edit: "the property runs with `deadline=None`".
- T18 D: E2E step 6, "an empty file" becomes "an empty file outside the target". An excludes file inside the target is itself untracked and would print.

E2E facts I checked in the code:
- `gate_claim._no_verdict` logs `NO_VERDICT` `issue=<n>` into `<state_base>/issue-work-orchestrator/.hook-decisions`.
- `github_wrapper.EXIT_REFUSED` is 2, not `UNCLAIMED_CODE` 3, so the gate gives "no verdict" and allows.
- `framework_settings` names its origin `config/framework.json`, relative to the root.
- The wrapper writes no file, and no earlier gate matches the command.

Steps 3 and 5 are red before the change. Step 4 is green today (`memory_compile.ROOT` is the script's parent) but still fails against a mis-split.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | dispatcher (stub in target); agreement; E2E 3 | COVERED |
| AC-1.2 | framework_root; round3; follow; E2E 3 | COVERED |
| AC-1.3 | framework_root; delivery_gates | COVERED |
| AC-1.4 | framework_root; reinject; follow | COVERED |
| AC-1.5 | delivery_gates; reinject; follow; framework_root | COVERED |
| AC-2.1 | payload rows; memory_compile_root (ledger, lessons, map); E2E 4, 5 | COVERED |
| AC-2.2 | github compat; merge_steward; run_checks; memory_compile_root | COVERED |
| AC-2.3 | update_check; update_issue | COVERED |
| AC-2.4 | agreement: venv stubs, `--config` both ways, pre-push `run_tests.py` | COVERED (T14) |
| AC-3.1 | every payload unusable case (record and missing directory) | COVERED |
| AC-3.2 | agreement: refusal names record, no stub ran | COVERED |
| AC-3.3 | agreement: launcher exit 1, stderr names record, no stub ran; `hooklib.framework_root` | COVERED |
| AC-4.1 | framework_root (patched `lib.framework_root`); round3 | COVERED (T16) |
| AC-4.2 | counting stand-in in every payload configured case | COVERED |
| AC-4.3 | agreement layout table and property | COVERED, contradicted on Windows (T13) |
| AC-5.1 | e2e_framework_root 1 to 5 | COVERED |
| AC-5.2 | e2e_framework_root 6 | COVERED |
| UB-1 | not-configured rows; existing suites | COVERED |
| UB-2 | delivery_gates; dispatcher | COVERED |
| UB-3 | dispatcher (`--local`, `--no-commit`, `--check`, previous-launcher spawn) | COVERED |
| UB-4 | framework_root (`KIRO`) | COVERED |
| UB-5 | agreement pre-push row; `ci_outage_mode.py` unchanged (D11) | COVERED |

Every criterion has a test. The verify job collects the three suites on Linux, and `installer-e2e` collects `e2e_*.py` on both runners. Every named fixture and constant exists.

Verdict: NOT-READY
A=0 B=1 C=4 D=1
