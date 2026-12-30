# Security review — issue #103 design, iteration 01

Scope: the `e2e` job's two forge secrets, the clone's test token, the fake's hook execution, `CLAUDE_PROJECT_DIR`,
`hang`/teardown, `delete_ephemeral`. Read at d249a04: `requirements.md`, `design.md`, `test/forge/ephemeral.py`, both
`write_credential.py`, `test/fleet_support/installed_clone.py`, `.github/workflows/ci.yml`, `src/hooks/hooks.py`
`LAUNCHER`, `src/hooks/hooklib.py` `parse_state`, `test/e2e/e2e_runner_deployed.py`, `docs/forge-suite.md` "The token".

### B1 — UB-6's oracle fails on the verifier docstring that D10 keeps
Severity: B
Location: design.md § Correctness Properties, row UB-6; § D10
Defect: The UB-6 AST oracle "No module under `test/e2e/` holds a string naming `credentials`" also matches the
verifier's module docstring, which D10 moves into `test/e2e/` and changes only in its run line. That docstring says
"...so collection makes no AWS call and needs no credentials", so the secret-print guard is red as specified, and the
implementer has to choose on the spot between weakening the oracle and rewriting the verifier.
Evidence: `test/e2e/e2e_runner_deployed.py` module docstring, sentence "needs no credentials" (Grep `credential`, one
hit, inside the docstring). D10: "Its body is unchanged. Its docstring's run line becomes the one documented command".
A module docstring is an `ast.Constant` string.
Material-because: wrong-behaviour — UB-6's guard, the only mechanical check that no e2e module names the credential
files, fails against the file D10 specifies, so the guard is either red or relaxed ad hoc.
Proposed-edit: in row UB-6 replace "No module under `test/e2e/` holds a string naming `credentials`." with "No string
constant of a module under `test/e2e/`, docstrings excepted, names `credentials`."

### C1 — "parses as a UUID" does not make a session id a safe file name
Severity: C
Location: design.md § D1 (`--session-id`/`--resume`); § Security Considerations "Files"; § D2 `write_script`
Defect: `uuid.UUID(value)` accepts `urn:uuid:<id>`, `{<hex>}`, a leading space and a `0x` prefix. So a value that
"parses as a UUID" can still hold `:`, braces or white space, and the fake would use that raw value as a file name and
as `session_id[:8]`. On Windows, `:` names an NTFS alternate data stream. No `/`, `\` or `.` can pass, so traversal is
not possible. `write_script` gets no check at all, but Security Considerations states the containment for both paths.
Evidence: local `python -I -c` run (3.14.2): `'urn:uuid:12345678-1234-5678-1234-567812345678' parses as
12345678-...`, `'{1234...5678}' parses`, `' 2345678123456781234567812345678' parses`,
`'0x345678123456781234567812345678' parses`.
Proposed-edit: in D1 replace "Each value must parse as a UUID, so it is a safe file name." with "Each value must
equal its canonical form `str(uuid.UUID(value))`, so it is a safe file name; `write_script` refuses any other
`session_id` the same way." In Security Considerations replace "Session ids are UUIDs" with "Session ids are
canonical UUIDs (D1)".

### C2 — "single-line" must mean what the state reader splits on
Severity: C
Location: design.md § D3 (validation of `event` and `question`)
Defect: `hooklib.parse_state` splits a state file with `str.splitlines()`, which also breaks at `\r`, `\x0b`, `\x0c`,
`\x1c` to `\x1e`, `\x85`, `\u2028` and `\u2029`. A newline-only check would let a `\r` in `ask.question` append a
`Phase: DONE` field line, and the gates read the last one (`agent-state-convention.md` §1b). The script comes from the
scenario author, so this is a correctness guard, not a trust boundary.
Evidence: `src/hooks/hooklib.py` `parse_state`: `for raw_line in text.splitlines():`. Local run:
`'a\rPhase: DONE'.splitlines()` gives `['a', 'Phase: DONE']`, and `'a\u2028b'` and `'a\x85b'` each split in two.
Proposed-edit: in D3 replace "`event` and `question` are single-line text, so they cannot add a field line" with
"`event` and `question` are non-empty text whose `str.splitlines()` has exactly one element (the split
`hooklib.parse_state` reads with), so they cannot add a field line".

### C3 — no oracle protects the "only `contents: read`" claim for the new job
Severity: C
Location: design.md § Correctness Properties, rows AC-5.1 and UB-2; § Security Considerations "Secrets"
Defect: Security Considerations says "the workflow still has only `contents: read`". UB-2 pins only the workflow-level
`permissions:`, and its diff check accepts any change inside the `e2e` job block. So a job-level `permissions:` on
`e2e` would widen `GITHUB_TOKEN` for the job that holds both forge tokens, and every listed oracle would still pass.
Evidence: D11's YAML has no `permissions` key. The AC-5.1 row checks `runs-on`, `needs`, `continue-on-error`,
checkout, install, writers, command and AWS, but not `permissions`. The UB-2 row's diff check allows "the `e2e` job".
Proposed-edit: in row AC-5.1 replace "no `needs` and no `continue-on-error`" with "no `needs`, no `continue-on-error`
and no `permissions` key".

NOT-CLEAN (0 A, 1 B) — NOT-READY
A: 0, B: 1, C: 3, D: 0
