# spec-review — design iteration 02 (delta 12a8516..60401ab; issue #99, tier M)

## Iteration-01 findings

- A1 RESOLVED: Correctness Properties AC-2.4 and UB-3 name the UB-3 guard; the `Popen` ban stays on the AC-1.3 load.
- A2 RESOLVED: AC-2.2 admits `__pycache__/` paths only.
- A3 RESOLVED: UB-1. A Grep of `src/` finds no `fleet_support`, `client_contract` or `forge_ephemeral`, and no
  `import test`/`from test.` (the payload suites load their fixtures by path).
- A4 RESOLVED: § The capture hook and the shapes, `shape_of` flattens `message` one level.
- A5 RESOLVED: § Scenario `contract_cold_resume.py`, `H`. `src/hooks/wait_for.py` takes `Path(args.file)`, so the
  relative path resolves against the session's working directory.
- B1 RESOLVED: § Verdict lines, `RELIED_ON` keyed by (`assumption`, `signal`).
- C1 RESOLVED (§ The installed clone); C2 RESOLVED (§ Collection, capture-hook bullet); C3 RESOLVED (§ Collection,
  default-tests bullet); C4 RESOLVED (AC-7.4); C5 RESOLVED (Components row, Testing Strategy; the remainder is D1
  below); C6 RESOLVED (§ Recording verdicts); D1 RESOLVED (§ The probe; the replacement sentence is D2 below).

## Findings on the delta

### B1 — The red-run diagnosis prints the webhook URL, which carries a secret
Severity: B
Location: design.md § Operability, "Expected red causes", first bullet
Defect: the bullet reads the hook id with `call repos/list-webhooks`. That response holds each hook's `config.url`,
"The URL to which the payloads will be delivered" (docs.github.com REST, "List repository webhooks"), and the wrapper
prints responses unmasked (nothing in `src/payload/scripts/github_api/` redacts a hook URL). Plan §11 operator step 8
says the URL "carries a secret and is copied nowhere". The cited `docs/aws-runner.md` "Verify" takes the id from the
repository's Settings, Webhooks page for that reason ("Never copy the webhook's URL anywhere: it carries a secret").
Material-because: security. Following the bullet copies the webhook secret into the reader's terminal and session
transcript.
Proposed-edit: replace "(`call repos/list-webhooks`, then `call repos/list-webhook-deliveries --path hook_id=<id>`)"
with "(`call repos/list-webhook-deliveries --path hook_id=<id>`, with the id read from the repository's Settings,
Webhooks page as `docs/aws-runner.md` "Verify" does; never `repos/list-webhooks`, whose `config.url` carries the
secret)".

### C1 — Patching `io.open` does not reach `open()`
Severity: C
Location: design.md § Correctness Properties AC-1.3, UB-3
Defect: `builtins.open is io.open`, but `mock.patch("io.open", ...)` rebinds only the `io` attribute. Checked with
`python -I -c`: after the patch, `builtins.open` is still the original. So a plain `open("credentials/...")` in the
guarded subject is not refused. Only `Path.open` and `read_text` (which call `io.open`) and `os.open` are.
Proposed-edit: in both, "`builtins.open`, `io.open` and `os.open` of any path under `credentials/`".

### C2 — The UB-3 guard cannot show "no wrapper or forge call"
Severity: C
Location: design.md § Correctness Properties AC-2.4
Defect: the guard lets every non-`claude` process start. A wrapper call runs as a child process
(`test/forge/ephemeral.py` `SubprocessWrapperRunner._argv`: `sys.executable`, the marker, `PRODUCT_WRAPPER`), and the
in-process socket patch never sees that child's connection. So the parenthetical no longer backs the clause it
follows. The iteration-01 A1 edit caused this narrowing.
Proposed-edit: "Oracle: AC-2.2's against `tmp_path`. The UB-3 guard is active, and every process the subject starts
runs `git ls-files` or `hooks.py registration`."

### C3 — `SessionRun.result` never gives `session_problem` its no-result input
Severity: C
Location: design.md § The probe (`session_problem`); § Correctness Properties AC-8.6
Defect: `SessionRun.result` raises `ContractSessionError` on a stream with no `result` event (§ Sessions). So
`main` either ends in that traceback before `session_problem(*, result)` sees anything, or must bypass the property,
and the design does not state the no-result return of `final_result`. The AC-8.6 oracle tests a no-result input that
the stated probe path never produces.
Proposed-edit: "`session_problem(*, run)` ... gives a problem when `run.result` raises `ContractSessionError` or has
`is_error` true". AC-8.6: "`session_problem` gives one each for `is_error` true and a stream with no `result` event".

### C4 — "no verdict line when a precondition fails" contradicts the `settings-again` edit
Severity: C
Location: design.md § Verdict lines (last paragraph); § Scenario: `contract_resume.py`, signal `settings-again`
Defect: `settings-again` is "judged and logged before the `session-id` precondition". So when that precondition fails,
the scenario has already logged verdict lines, which the paragraph says it does not.
Proposed-edit: "A failed precondition fails the scenario with no verdict for the signal it guards; verdicts judged
before it stay logged."

### D1 — The layout test's Components row omits ids the mapping gives it
Severity: D
Location: design.md § Components (`test/test_client_contract_layout.py` row); § Testing Strategy (AC-8.8 line)
Defect: the Acceptance Criteria Mapping assigns AC-3.1, AC-8.7 and UB-3 to this module. The row omits them, and no
Testing Strategy line names AC-8.7's oracle (the last step, no `continue-on-error`).
Proposed-edit: in the row, "AC-3.1 to AC-3.4" and "AC-8.6 to AC-8.8, UB-1, UB-3". In Testing Strategy, "AC-8.7,
AC-8.8: the workflow file ...".

### D2 — `cdk/accounts.py` also imports two `cdk` modules
Severity: D
Location: design.md § Collection (last sentence)
Defect: the sentence says "both `cdk` modules import only the standard library", but `cdk/accounts.py` imports
`cdk.errors` and `cdk.settings`. Both of those import only the standard library.
Proposed-edit: "At run time `cdk.accounts`, `cdk.settings` and `cdk.errors` import only the standard library and each
other."

Verdict: NOT-CLEAN (0 A, 1 B)
