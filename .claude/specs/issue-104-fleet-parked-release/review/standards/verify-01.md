# Standards review — VERIFY iteration 01 — issue #104

Scope: `git diff dc8e255 50d4fcb -- src clients test docs`, checked against `.claude/rules/`, `CLAUDE.md` and design.md.

### STD-V-B1 — new and edited call sites pass arguments positionally
Severity: B
Location: `src/hooks/hooklib.py` § `_fleet_session_key`; `src/hooks/hooks.py` § `_selftest_checks`; the test helpers
and decorators listed below in `src/hooks/tests/` and `test/test_run_identity_parked.py`
Defect: The diff adds or edits call sites that pass arguments positionally to callees that accept them by keyword.
coding-standards.md rule 4 ("Named parameters at all call sites") forbids this. The same diff already writes the
keyword form of every one of these callees elsewhere: `PARKED_ON_RE.fullmatch(string=...)`, `glob(pattern=...)`,
`split(sep=...)`, `json.dumps(obj=...)`, `json.loads(s=...)`, `write_text(data=...)`,
`lib.Context(payload=lib.Payload.parse(text=...))` (`test_hook_state_lib._register_session`), and
`parametrize(argnames=..., argvalues=...)`. The sites:
- `hooklib._fleet_session_key`: `SESSION_ID_RE.fullmatch(session)`.
- `hooks._selftest_checks`, the edited `logs =` line: `.glob("*.log")`.
- Five `lib.Context(...)` calls were edited to add `host_root=`: `test_stop_gates.Arena.ctx`,
  `test_delivery_gates.stop`, `test_delivery_gates.failure_context`, `test_no_idle_wait.context` and
  `test_session_verdict.context`. Each passes `Context`'s payload and `Payload.parse`'s text positionally, and every
  one except `Arena.ctx` also calls `json.dumps(payload)`.
- `test_hook_state_lib`:
  - `json.dumps({...})` in `_register_session`, `test_the_broken_fallback_follows_the_run_id_function` and
    `test_a_registered_run_without_a_state_dir_follows_the_run_id_function`.
  - `json.loads(...)` in `_assert_seeded_identity`.
  - `ast.walk(...)` in `_run_id_slices` (twice), `_docstring_ids`, `_pinned_literals` and
    `test_the_host_root_reads_no_environment_variable`.
  - `ast.unparse(node)` in `_run_id_slices`.
- `test_delivery_gates`: `json.loads(...)` in `test_the_resume_request_directory_comes_from_hooklib`, and
  `write_text(json.dumps(obj=...), encoding=...)` twice in `seed_keeper`.
- `test_run_identity_parked.table_rows`: `section_5().split(LINE_FEED)` and `.split(TABLE_MARK)`.
- The positional `@pytest.mark.parametrize("...", ...)` decorators the diff adds: 16 in test_hook_state_lib.py, 4 in
  test_session_verdict.py, and 1 each in test_no_idle_wait.py and test_delivery_gates.py. test_stop_gates.py and
  test_run_identity_parked.py write `argnames=`/`argvalues=`, as 498 parametrize calls across `src/` and `test/` do
  (213 are positional).
Not listed, because their arguments cannot be named or the type checker refuses names:
- builtins, `dict.get` and `dict.update`, and the `str` methods with positional-only arguments;
- exception constructors;
- `strftime`, positional-only in typeshed, as the comment in `test_no_idle_wait._beat_stamp` says;
- varargs callees: `write_transcript`, `transcript`, `Path(...)`, `pytest.param`;
- calls of parameters typed `Callable[[X], None]`.
Every keyword in the proposed edit was accepted by the venv's interpreter: `json.dumps(obj=)`, `json.loads(s=)`,
`ast.walk(node=)`, `ast.unparse(ast_obj=)`, `str.split(sep=)`, `Pattern.fullmatch(string=)`, `Path.glob(pattern=)`,
`pytest.mark.parametrize(argnames=, argvalues=)`.
Material-because: unmaintainable-by-rule coding-standards.md (rule 4). The issue-100 VERIFY standards review held the
same class of site to the rule (`.claude/specs/issue-100-steward-solo-retry/review/standards/verify-01.md`
STD-V-B1).
Proposed-edit:
- `SESSION_ID_RE.fullmatch(string=session)`.
- `.glob(pattern="*.log")`.
- In each edited context helper, `lib.Context(payload=lib.Payload.parse(text=json.dumps(obj=payload)), ...)`. In
  `Arena.ctx`, `payload=lib.Payload.parse(text=self.payload() if payload is None else payload)`.
- `json.dumps(obj={...})`, `json.loads(s=...)`, `ast.walk(node=...)` and `ast.unparse(ast_obj=node)`.
- `write_text(data=json.dumps(obj=...), encoding="utf-8")`.
- `split(sep=LINE_FEED)` and `split(sep=TABLE_MARK)`.
- Each listed decorator as `@pytest.mark.parametrize(argnames=..., argvalues=..., ids=...)`.

### STD-V-C1 — one commit subject is over 72 characters
Severity: C
Location: commit 50d4fcb § subject
Defect: The subject "Record the resume-request path residual of issue 104 in the findings ledger" is 75 characters.
no-ai-attribution.md caps commit subjects at 72. The other four implementation subjects are 56 to 68 characters. The
commit is on `origin/issue-104-fleet-parked-release`, so rewording it would need a force-push (continuous-work.md
Exception 1).
Material-because: ambiguous conformance, outside the diff named for review; not gating.
Proposed-edit: none to the pushed history. If the branch is squashed at merge, give the squash commit a subject of
at most 72 characters.

## No other finding

- **Constants.** Every new JSON member is read through `FLEET_FIELD_*` or `RESUME_REQUEST_SESSION_ID`. The tests name
  their keys (`ENTRY_*`, `PAYLOAD_*`, `REGISTRY_SESSION_ID`, `REQUEST_ISSUE`, `JUDGED_VERDICT`). `supervisor.judge`
  reads its fields through `lib.STATE_*`, and `StateCache.field` upper-cases the name.
- **Exceptions.** `FleetError.__init__(self, message: str, details: Optional[Dict[str, str]] = None)` is the base of
  `HostRootUnavailableError` and `FleetSessionIdError`. Its signature matches hooklib's other error bases, and both
  raises pass `message=`.
- **Stack, imports, environment.** Shipped code gains no import. Imports are absolute, and no `print` or `os.path`
  was added. No added test line sets an environment variable: contexts take `environ={}`, and `Path.home` is
  replaced with `monkeypatch.setattr`. The `X | None` and `dict[...]` spellings appear only in annotations under
  `from __future__ import annotations`.
- **Lint.** `ruff check` and `ruff format --check` on the 15 changed Python files report "All checks passed!" and
  "15 files already formatted". `mypy` on hooklib.py, hooks.py and supervisor.py reports "Success: no issues found
  in 3 source files".
- **Toolchain and layout.** The diff touches no path in `config/toolchain.json`, only product files, and every test
  is in its suite. The ledger row is one six-cell pointer under 240 bytes that names `#104 design.md Residuals`.
- **Attribution.** No trailer or tool name appears in the five commits.
- **Design.** D1 to D8 match the code:
  - the constants and names;
  - `release_kind`'s order and signature, and the keyword-only fleet arguments of `run_is_released`;
  - `Context.release_of` and `Context.owned_parked_leg`;
  - the placement in the gates: spec-stop after the BROKEN check and before `owned_workflow_missing`, and
    no-idle-wait on the blocking path before the counter read;
  - the issue-loop gate's PARKED log detail;
  - the arguments of `judge` and `scan`, and every D7 site;
  - the §5 rows and the seventh consequence.

  `Context(host_root=)` and `dispatch(host_root=)` are keyword-only, which is how the design's callers already pass
  it. `sid[:8]` remains only in the log details, the brake and cap texts and `_degraded_stop` (UB-10).
  `docs/forLLMConsumption.md` says nothing this change alters.

NOT-CLEAN (0 A, 1 B)

A: 0, B: 1, C: 1, D: 0
Verdict: NOT-READY
