# Test-architect review, design iteration 01

### A1 — The guard on AC-2.4 and UB-3 forbids the processes those tests need
Severity: A
Location: design.md § Correctness Properties AC-2.4, UB-3
Defect: AC-2.4 runs under the AC-1.3 guard, whose `subprocess.Popen.__init__` raises, yet `hook_files` runs `git ls-files` and `install_framework` runs `hooks.py registration`; UB-3 puts it around the AC-1.2 test, a `pytest --collect-only` subprocess.
Material-because: AC-2.4's test cannot pass as written.
Proposed-edit: UB-3: "around every new default test's subject, `socket.socket.connect`, any open under `credentials/` and a start of `claude` raise". AC-2.4: "(the UB-3 guard is active)". The full `Popen` ban stays on the AC-1.3 conftest load.

### B1 — AC-2.1 has no machine check
Severity: B
Location: design.md § Correctness Properties AC-2.1; § Testing Strategy
Defect: no test compares repositories across scenarios, and "function-scoped" is described, not checked.
Material-because: AC-2.1 is not tested.
Proposed-edit: `test_client_contract_layout.py`, AC-2.1, example: "AST: conftest `installed_clone` is a `pytest.fixture` with no `scope`, calls `refuse_distributed_run` before its one `with` block and yields once inside it; `installed_clone.py` enters `provision` once, as a `with` item; no `contract_*.py` calls `provision`." Delete the live sentence.

### B2 — The AC-2.2 file-set oracle is the subject's own output
Severity: B
Location: design.md § Correctness Properties AC-2.2, AC-2.4
Defect: the expected set is `hook_files`' result, so a `hook_files` that drops a nested file or a gate passes.
Material-because: AC-2.2 ("the files `layout.json` maps") is not tested.
Proposed-edit: "the files under `.claude/hooks/` equal the set the test derives from `git ls-files -z -- src/hooks/` and `layout.json`'s `.claude/hooks/` row, not from `hook_files`; it holds `hooks.py` and `tests/conftest.py`, lacks `ruff.toml`; bytes equal."

### B3 — A stream with no `result` event is not pinned to fail
Severity: B
Location: design.md § Sessions; § Correctness AC-3.4
Defect: `final_result` is undefined for a stream without a `result` event and the oracle tests none, so an exit-0 run with no result can pass `require`.
Material-because: AC-3.4 ("never by the exit code alone") is untested where only the exit code remains.
Proposed-edit: Sessions: "`final_result` raises `ContractSessionError` naming the plan when no `result` event exists." AC-3.4 oracle, append: "and fails for no `result` event with exit 0; of two, it judges the last."

### B4 — AC-4.1's "before it asserts" has no check
Severity: B
Location: design.md § Correctness AC-4.1
Defect: "every verdict precedes the scenario's single assertion" names no test; an inline assert before the next verdict passes every listed test.
Material-because: AC-4.1's ordering is not tested; a refuted verdict then logs no line (AC-9.1).
Proposed-edit: AC-4.1, append: "AST: in each `contract_*.py` test function the only `assert` is the last statement, `assert not problems`, and every `log_verdict` call precedes it."

### B5 — The AC-4.2 oracle cannot fail
Severity: B
Location: design.md § Correctness AC-4.2
Defect: "the logged verdict is still `refuted`" logs a verdict the test built; nothing checks a verdict is computed without `RELIED_ON`.
Material-because: AC-4.2 is not tested.
Proposed-edit: append: "AST: `RELIED_ON` is read only as `expectation_problem`'s `relied_on=`, and no `Verdict(...)` argument names `RELIED_ON` or `expectation_problem`."

### B6 — A resume that ignores its new `--settings` is a precondition failure, not `refuted`
Severity: B
Location: design.md § Scenario `contract_resume.py`, `session-id`, `settings-again`
Defect: if run 2 does not apply file 2, `capture-2.jsonl` has no `SessionStart` record and the `session-id` precondition stops the scenario before AC-5.4's verdict line.
Material-because: AC-9.1 (record the refuted verdict, rewrite the scenario) cannot be met for AC-5.4.
Proposed-edit: "`settings-again` is judged and logged before the `session-id` precondition; an absent or empty `capture-2.jsonl` is `refuted`."

### B7 — The probe's refusal path is never exercised
Severity: B
Location: design.md § The probe; § Correctness AC-8.6
Defect: the default test checks step order and `PROBE_PLAN`; the live step exits 0 on a correct runner; a probe accepting any ARN or ignoring `is_error` passes both.
Material-because: AC-8.6's "fail it … unless" is not tested.
Proposed-edit: The probe: "checks `identity_problem(*, identity, account_id, role)` and `session_problem(*, result)`; `main` exits 1 on a problem." AC-8.6 test: "the dev `assumed-role/<role_name(env="dev")>/…` ARN gives none; another role or account, a `:user/` ARN, no `Arn`, `is_error` true and no result each give one."

### B8 — `continue-on-error` is not refused
Severity: B
Location: design.md § Correctness AC-8.6, AC-8.7
Defect: with `continue-on-error` on the job or a step, a failing probe or suite passes the job; `test_forge_suite_layout.py` refuses it for `forge`.
Material-because: AC-8.6 and AC-8.7 ("fail when any scenario fails") are not protected.
Proposed-edit: AC-8.7 oracle, append: "neither the job nor any step carries `continue-on-error`."

### B9 — The AC-10.1 oracle passes with rule 1 unchanged
Severity: B
Location: design.md § Correctness AC-10.1
Defect: rule 1's "`templates/ci/` for `.github/workflows/`" is prose outside the Toolchain column, so the grep passes today.
Material-because: AC-10.1's rule-1 half is not tested.
Proposed-edit: "no Toolchain cell names `.github/workflows/`, the clause "`templates/ci/` for `.github/workflows/`" is absent, and each line naming it calls it this repository's own."

## C and D

- C1 AC-1.2: assert a non-empty AST set and exit 0, as `test_the_forge_path_collects_every_forge_test` does.
- C2 AC-1.3: `Path.read_text` opens through `io.open`, past a `builtins.open` patch; name `io.open`, `os.open`.
- C3 `capture_hook.py` runs under `-I`, which keeps its directory off `sys.path`; say it loads `payload_shapes.py` by path.
- C4 AC-3.2: list the starts covered (`subprocess`, `os.system`, `os.exec*`); match `"claude"` by equality (`BASE_ENV` holds `claude-opus`); non-empty `PLANS` per module; say how default tests load the helpers.
- C5 AC-7.3: held is a lower bound, so `cold > held` proves no refutation; log an upper bound beside it.
- C6 AC-2.3: "workspace absent" is the stub's act; assert its exit got the exception.
- C7 AC-8.4: scan `\bsecrets\b`; `secrets['X']` and `toJSON(secrets)` evade `secrets.`.
- C8 AC-9.2: a multi-signal assumption gets one line; state the rule (refuted if any is).
- C9 UB-2: the cited tests do not pin `ci.yml`'s jobs; add it to UB-5's diff check.
- C10 AC-7.4 recipe oracle omits `AWS_EC2_METADATA_DISABLED`.

## Coverage

| Criterion | Test | Verdict |
|---|---|---|
| AC-1.1 to AC-1.3 | `test_client_contract_layout.py` | COVERED |
| AC-2.1 | none | GAP (B1) |
| AC-2.2, AC-2.4 | `test_installed_clone.py` | WEAK (A1, B2) |
| AC-2.3 | `test_installed_clone.py` | COVERED |
| AC-3.1 to AC-3.3 | `test_client_contract_layout.py` | COVERED |
| AC-3.4 | same | WEAK (B3) |
| AC-4.1 | same | WEAK (B4) |
| AC-4.2 | same | WEAK (B5) |
| AC-5.1 | `contract_stop_gate.py` | COVERED |
| AC-5.2, AC-5.3, AC-6.1, AC-7.1, AC-7.2 | `contract_resume.py` | COVERED |
| AC-5.4 | `contract_resume.py` | WEAK (B6) |
| AC-6.2 to AC-6.4 | `test_contract_shapes.py`; live | COVERED |
| AC-7.3 | `contract_cold_resume.py` | COVERED |
| AC-7.4 | recipe test; `contract_broken_credentials.py` | COVERED |
| AC-8.1 to AC-8.5, AC-8.8 | `test_client_contract_layout.py` | COVERED |
| AC-8.6 | step order; live exit | WEAK (B7, B8) |
| AC-8.7 | last step | WEAK (B8) |
| AC-9.1 to AC-9.4 | record checks | COVERED |
| AC-10.1 | record check | WEAK (B9) |
| UB-1, UB-2, UB-4 to UB-6 | named tests | COVERED |
| UB-3 | AC-1.2 test; guard | WEAK (A1) |

Verdict: NOT-CLEAN (1 A, 9 B); NOT-TEST-READY
