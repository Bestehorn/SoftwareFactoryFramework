# Test architect — design review, iteration 04 (issue #92, delta)

## Iteration 3 findings

| Id | State | Evidence |
|---|---|---|
| TA3-1 | RESOLVED | § Correctness Properties AC-3.2 to AC-3.5 preamble: "its `resume_state.md` records `Status: IN_PROGRESS` ... and its `workflow_state.md` is the one `gate_session_register` seeds (`Status: NOT_STARTED`) ...; a field a case names is written to `resume_state.md`". The holding case "the working `resume_state.md` beside the seeded `workflow_state.md`" fails a reader of `workflow_state.md` in its place (`gate_session_register` seeds `Status: NOT_STARTED`, in `hooklib.IDLE_STATUSES`). E2E scenario 2 reads "beside the seeded `workflow_state.md`" |
| TA3-2 | RESOLVED | single-run bullet: "It holds as `("spec-conductor",)`, from `.claude` and, with the session on the Claude host, from `.kiro`", and "at `Phase: PARKED`" among its not-holding cases |
| TA3-3 | RESOLVED | AC-4.1 to AC-4.3: "gives UNCHECKED, no refusal and no `framework-ack-*` file" |

## Findings

### TA4-1 — The no-`resume_state.md` case cannot fail now that the seeded `workflow_state.md` is the default
Severity: B
Location: design.md § Correctness Properties, AC-3.2 to AC-3.5, "Not holding: ... no `resume_state.md`"
Defect: The TA3-1 preamble gives this case the seeded `workflow_state.md` (`Status: NOT_STARTED`), which `run_is_released` releases (`status_is_idle`). So an implementation without AC-3.3's no-`resume_state.md` rule parks the run under AC-3.4 and also returns no run: the case passes either way, and the clause has no test.
Material-because: AC-3.3, "a run with no `resume_state.md` SHALL hold nothing": a run directory with only a working `workflow_state.md` would hold the release, and no test would fail.
Proposed-edit: In "Not holding", replace "no `resume_state.md`;" with "no `resume_state.md`, beside a `workflow_state.md` that records `Status: IN_PROGRESS` and `Phase: IMPLEMENT`;".

Checked, no finding: the AC-3.2 restatement and D6 HOLD's "runs `<runs>` of this clone" leave AC-3.6's oracle ("names the run ids and says `Nothing to do`") and the AC-2.4 `live and not parked` phrase test as they were. Under the new preamble the other cases still separate DL-012's rule. `Phase: PARKED` in `workflow_state.md`, beside the working `resume_state.md`, fails a gate that checks `PARKED_PHASES` on `resume_state.md` only. The spec run at `NOT_STARTED` / `IN_PROGRESS` fails a reader of `resume_state.md` only, and that run at `Status: COMPLETED` fails an any-file-unreleased rule. Loop and single-issue `HANDED_OFF` separate the `MODE` branch of `run_is_released`.

## Coverage

CP = § Correctness Properties in `test_framework_follow.py`; TX = `test/test_framework_follow_texts.py`; sN = E2E scenario N (`ci.yml` `verify` job, `tests` leg); SG = the existing `test_stop_gates.py` case.

| Criterion | Tests | State |
|---|---|---|
| AC-1.1 | CP; s1 | COVERED |
| AC-1.2 | CP grid; s1 | COVERED |
| AC-1.3 | CP | COVERED |
| AC-1.4 | CP | COVERED |
| AC-1.5 | CP | COVERED |
| AC-2.1 | CP; s1 | COVERED |
| AC-2.2 | CP; s1, s5 | COVERED |
| AC-2.3 | CP; s1, s3, s5 | COVERED |
| AC-2.4 | TX | COVERED |
| AC-2.5 | TX | COVERED |
| AC-3.1 | CP | COVERED |
| AC-3.2 | CP; s2 | COVERED |
| AC-3.3 | CP | GAP (TA4-1) |
| AC-3.4 | CP; s2 | COVERED |
| AC-3.5 | CP | COVERED |
| AC-3.6 | CP; s2 | COVERED |
| AC-3.7 | TX | COVERED |
| AC-4.1 | CP; s4 | COVERED |
| AC-4.2 | CP; s3 | COVERED |
| AC-4.3 | CP | COVERED |
| AC-4.4 | CP; s3 | COVERED |
| AC-5.1 | CP; s5 | COVERED |
| AC-5.2 | CP; s1 to s4 | COVERED |
| AC-5.3 | TX | COVERED |
| AC-6.1 | s1 to s5 | COVERED |
| Glossary "Checkout" | CP | COVERED |
| UB-1 | CP | COVERED |
| UB-2 | CP; SG | COVERED |
| UB-3 | CP; SG; s1 | COVERED |
| UB-4 | CP; SG | COVERED |
| UB-5 | CP; s2 to s4 | COVERED |

NOT-READY — NOT-CLEAN (0 A, 1 B); 30 COVERED, 1 GAP.
