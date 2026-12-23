NOT-READY (0 A, 1 B)

# Standards review — issue #94, iteration 01

### B1 — new shipped calls are spelled with positional arguments that the callees accept by name
Severity: B
Location: design.md § D3 (`_record_wait`), § D4 steps 1, 3 and 4, § D2 (the `_write_info` bullet)
Defect: The design writes `datetime.now(timezone.utc).strftime(UTC_STAMP_FORMAT)`,
`(json.dumps(record) + "\n").encode("utf-8")`, `os.stat` on `waits.jsonl`, `os.replace(waits.jsonl, waits.jsonl.1)`
and `os.open(waits.jsonl, O_WRONLY | ...)` with positional arguments, but every one of these callees takes keywords.
Material-because: unmaintainable-by-rule coding-standards.md. Rule 4 says "Named parameters at all call sites", and
the shipped code applies it to stdlib calls: `src/hooks/hooks.py` `registration_check`, `_read_local_settings` and
`_canonical` call `json.loads(s=...)` and `json.dumps(obj=...)`, and `github_api/commands/claim.py` calls
`logging.getLogger(name=__name__)`. D2 does the same with `logging.getLogger(name="suite_semaphore")`. I ran each
keyword form on the venv's Python 3.14.2 and all were accepted: `datetime.now(tz=...)`, `.strftime(format=...)`,
`json.dumps(obj=...)`, `str.encode(encoding=...)`, `os.open(path=..., flags=...)`, `os.stat(path=...)`,
`os.replace(src=..., dst=...)`.
Proposed-edit:
- D3: `FIELD_AT: datetime.now(tz=timezone.utc).strftime(format=UTC_STAMP_FORMAT)`
- D4 step 1: `line = (json.dumps(obj=record) + "\n").encode(encoding="utf-8")`
- D4 step 3: "It runs `os.stat(path=...)` on `waits.jsonl`. At or over `WAIT_LOG_MAX_BYTES`, it calls
  `os.replace(src=..., dst=...)` from `waits.jsonl` to `waits.jsonl.1`."
- D4 step 4: "`os.open(path=..., flags=O_WRONLY | O_APPEND | O_CREAT | BINARY_FLAG)` on `waits.jsonl`"
- Append to D2's first bullet: "Every new or edited call passes its arguments by name where the callee accepts
  keywords (`coding-standards.md` rule 4), including `_write_info`'s `strftime`. `os.write`, `os.lseek`,
  `os.close`, `time.sleep`, `msvcrt.locking`, `fcntl.flock` and `getattr` take positional arguments only."

### C1 — `os.stat`/`os.replace` where `pathlib` has the same operation
Severity: C
Location: design.md § D4 step 3, § Testing Strategy (Seams, the `os` proxy)
Rule 8 says "`pathlib.Path` for filesystem", but the only form it forbids by name is `os.path.join`. No shipped
payload script calls `os.replace` or `os.stat`, and `reap_agent_temp.py` uses `Path.stat()`. `os.open` stays
because of its `O_APPEND`/`BINARY_FLAG` flags. The choice is tied to the proxy seam, because `Path.replace` does
not go through `suite_semaphore`'s `os`.
Proposed-edit: in D4 step 3, write "`Path.stat()` on `waits.jsonl`" and "`Path.replace(target=...)` to
`waits.jsonl.1`". In Seams, replace "or raises from `replace` when armed" with "and a failing `Path.replace` is
installed with `monkeypatch.setattr` when armed". If you keep `os.*`, record the seam reason in the decision log.
If you apply this, it replaces B1's two `os.stat`/`os.replace` spellings.

### C2 — the test loader copies a positional precedent
Severity: C
Location: design.md § Testing Strategy (Loading)
`importlib.util.spec_from_file_location("suite_semaphore", SCRIPT)` follows `test_reap_agent_temp.py` and
`test_run_checks.py` `_load()`, which are positional. I ran
`spec_from_file_location(name=..., location=...)` and it was accepted.
Proposed-edit: "loaded with `importlib.util.spec_from_file_location(name="suite_semaphore", location=SCRIPT)`".

### C3 — `_write_info` is edited but keeps literal JSON keys
Severity: C
Location: design.md § D2 (the `_write_info` bullet)
`_write_info` keeps `"pid"`, `"label"`, `"cwd"` and `"started_at"` as literals (rule 1), and so do the reads in
`holders`, `_holders_line` and `cmd_status`. Those reads predate this change, and D6 leaves `cmd_status` unedited.
`FIELD_LABEL` and `FIELD_PID` have the same values as two of those keys, so an implementer could half-convert the
`.info` schema.
Proposed-edit: append to the D2 bullet: "Its keys and the `.info` reads keep their literals. The record's `FIELD_*`
constants are not used for them." The conversion goes to a findings-ledger row and is left out of this change.

### C4 — design § Residuals is longer than proportionality.md's "≤ 10 lines"
Severity: C
Location: design.md § Residuals
The section is 13 lines (six bullets). It is unclear whether the cap counts lines or entries.
Proposed-edit: merge the two Windows bullets into one ("On Windows, a reader holding either log file open makes the
rotation fail and the log grows past the cap until a later append rotates it. An append made without the log lock
can overwrite or interleave with another writer's line, which the reader rule skips."). Cut the promotion bullet to
"At the next promotion `toolchain_manifest.py` maps the module to `test/test_suite_semaphore.py`; the promotion
lists it under `not_installed` or installs it."

### C5 — probe observations recorded in the design
Severity: C
Location: design.md § D4 steps 3 and 4
"on the developer host, Python 3.14 raised `PermissionError` with winerror 32" and "Without it the line was written
with CRLF on the developer host" are results of an uncaptured probe. proportionality.md § Evidence is test output
puts measurements in `evidence/` and says a probe is either a test or discarded. AC-1.5's no-CR assertion already
covers the CRLF case.
Proposed-edit: delete both clauses. The quoted `os.open`/`os.replace` documentation and the sentence "On Windows the
rename fails while another handle holds either file open" remain.

### C6 — the public pair maps every `OSError` to `False`
Severity: C
Location: requirements.md AC-3.2, AC-3.3
Making the pair public turns "False on `OSError`" (today's private bodies) into a public contract. Under that
contract a caller cannot tell `EBADF` or `ENOLCK` from "held". Rule 5 says "Do not signal errors with ... sentinel
values". Changing this would change today's bodies (D1) and the scope is frozen.
Proposed-edit: none in this change. Add one findings-ledger row (`issue-filing-discipline.md` branch 4).

### C7 — D3 leaves open where `waited_from` is assigned and how the timeout branch narrows it
Severity: C
Location: design.md § D3
If `waited_from` is assigned after the deadline check, a `--timeout 0` wait raises with it unset, and the AC-1.2
subprocess row then has no `timeout` record. If it is assigned before, `except SuiteSlotTimeout` still passes a
`float | None` to `_record_wait(waited_from: float)`. That is an `arg-type` error under `mypy src`
(`test/test_mypy_baseline.py`). The module avoids `assert` so that `-O` cannot remove the check ("stated so -O
cannot remove the check").
Proposed-edit: "`waited_from` is set to `now` right after `now` is read, before the deadline check" and "both
handlers record under `if waited_from is not None`".

### D1 — the `Mapping` import is not named
Severity: D
Location: design.md § D4 (`_append_wait_record` signature)
Proposed-edit: "`Mapping` from `collections.abc`, as `test_run_checks.py` imports `Sequence`".

Conformance confirmed, no finding:
- Only product files change. The worktree is clean, and `scripts/suite_semaphore.py` and `config/toolchain.json`
  are untouched (T6 diff).
- The standard library is the only dependency. `logging` is added with a fixed name and no handler. No environment
  variable is used. Constants are used for the record fields.
- `try_lock(fd=)` is keyword-only, and `_record_wait`, `_append_wait_record` and `_rotate_wait_log` are
  keyword-only.
- The py39 annotations are covered by `from __future__ import annotations`.
- The test module is in `src/payload/test/` under `testpaths`, with no skip.
- Spec sizes are within the tier-M caps: requirements 9,351 B, design 24,233 B, tasks 8,172 B.
- The specs carry no line numbers.

NOT-CLEAN (0 A, 1 B)
