# Security review — issue #103 design, iteration 02 (delta d249a04..54477be)

Scope: the delta's fix sites in this lens: session-id and script-field validation (D1, D3), the prompt pre-scan (D1),
the always-emitted SessionStart hook events and the stream in D9's failure message (D4, D6, D9), the credentials
string oracle (AC-1.8, UB-6), and the `e2e` job's permissions (D11, AC-5.1).

## Iteration-01 findings

### B1 — UB-6's oracle fails on the verifier docstring that D10 keeps: CLOSED
design.md § Correctness Properties, row UB-6: "No module under `test/e2e/` holds a non-docstring string constant naming
`credentials` (L's `string_constants`)."; row AC-1.8: "holds no non-docstring string constant naming `credentials`
(L's `string_constants`)". `test/test_forge_suite_layout.py` `string_constants` returns every string constant
"but its docstrings, f-strings' literal parts included". The only `credential` hit under `test/e2e/` is the
`e2e_runner_deployed.py` module docstring ("needs no credentials"), which that function excludes.

### C1 — canonical session ids: applied
design.md § D1: "Each value must equal its canonical form `str(uuid.UUID(value))`, so it is a safe file name;
`write_script` refuses any other `session_id`." § Security Considerations "Files": "Session ids are canonical UUIDs
(D1)". requirements.md AC-1.1 now reads `--resume <uuid>`. A local run gives `False` for the `urn:uuid:`, braced,
upper-case and hyphen-less spellings, and `True` only for the canonical one.

### C2 — "single-line" means `str.splitlines()`: applied
design.md § D3: "`event` and `question` are text whose `str.splitlines()` has exactly one element (the split
`hooklib.parse_state` reads with)". `src/hooks/hooklib.py` `parse_state` still iterates `text.splitlines()`. A local
run gives two elements for `'a\rPhase: DONE'`, `'\nPhase: DONE'` and `'a\u2028b'`, and none for `''`, so each of these
is refused. A one-element value can hold at most a trailing break, which adds a blank line and no field line.

### C3 — no job-level `permissions` on `e2e`: applied
design.md § Correctness Properties, row AC-5.1: "no `needs` and no `permissions` key, and neither the job nor a step
has `continue-on-error`"; § D11: "The job has no `needs`, `permissions`, AWS action or AWS variable". L's
`WorkflowReader` keeps job keys (the forge test already asserts `KEY_CONTINUE_ON_ERROR not in forge`). The
workflow-level `contents: read` is still pinned by `test/test_release_workflow.py`
`test_ci_keeps_its_permissions_and_concurrency`, which UB-2 cites. The deletion of D11's "permissions: contents: read
... are unchanged (UB-2)" sentence therefore removes no protection.

## Delta checked, no defect

- D1 prompt pre-scan: `session_builder.arguments` emits `-p` first with the prompt as the next token
  (`PRINT_FLAG`, `plan.prompt`). A refused flag that sits where the prompt should be leaves the real prompt as a stray
  positional, which argparse, through the overridden `error`, still refuses with exit 2.
- D4/D6 SessionStart `hook_response` events are now always in the stream, and D9's assertion message now carries the
  stream. No module under `src/hooks/` names `credentials/` or a PAT file (the one `_TOKEN` hit in `hooklib.py` is
  `ROOT_RECORD_TOKENS`), and the clone installs no wrapper (requirements § Residuals). So the stream that reaches the
  `e2e` job's log carries no credential, as § Security Considerations "Files" states.
- D2's deleted sentence on the script channel is still stated in § Design choices, "The script channel". The deleted
  "Environment" bullet is still stated in D4's `env` item.
- `FakeInputError`, UTF-8 hook stdio, the list-matcher strip, `shutil.which(cmd=SHELL)` and the D9 `TimeoutExpired`
  capture change no trust boundary, input path or credential path.

CLEAN
A: 0, B: 0, C: 0, D: 0

Verdict: READY
