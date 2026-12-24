# Standards review — issue #90 design, iteration 01

### ST1-1 — The check copies the accessor's atomic write instead of reusing it
Severity: B
Location: design.md § D3 "Writes"; § Correctness Properties AC-3.5; § Files (the `framework_settings.py` row)
Defect: D3 gives the check its own `_write_atomically`, with the `PermissionError` retry of `framework_settings._replace`, although the check already imports `framework_settings` (D2). One of D3's two reasons is wrong: `framework_settings._write_atomically(*, path, data, name)` names whatever `name` its caller passes (`f"{name}: cannot be written: {reason}"`), and D2's `main` already maps a `SettingsError` to `EXIT_ERROR` as it maps an `UpdateCheckError`. The other reason, privacy, disappears if the function is renamed in `framework_settings.py`, which D1 changes anyway. `suite_semaphore` did exactly that: it made `try_lock` and `unlock` public "so every host-wide lock reuses this one cross-platform primitive", and D3 reuses that pair. Two copies keep the Windows retry (CPython issue 90161) in two places.
Evidence: `src/payload/scripts/framework_settings.py` `_write_atomically`, `_replace`, `main`; `src/payload/scripts/suite_semaphore.py` `try_lock` docstring.
Material-because: unmaintainable-by-rule `design-principles.md` (2: "reuse before adding new abstractions").
Proposed-edit: D3 "Writes" becomes: "Each file is written with `framework_settings.write_atomically(path=..., data=..., name=...)`, the accessor's `_write_atomically` made public (its callers in the accessor renamed with it), `name` being the file's name in the shared git directory: a `tempfile.mkstemp` file beside the target, `os.fsync`, and `os.replace` retried after `PermissionError` (CPython issue 90161). Its `SettingsError` ends the call with `EXIT_ERROR`, as D2's `main` maps it. The result file is written before the stamp, so a failure between them leaves a stale stamp and the next call lists again." In AC-3.5, replace `.framework-update-*.tmp` with `.framework-settings-*.tmp`. In the Files row for `framework_settings.py`, append "; `_write_atomically` made public as `write_atomically`".

### ST1-2 — "Print" leaves open how the one stdout line is written
Severity: C
Location: design.md § D2 (the opening paragraph; `run_check` steps 2, 3, 6, 7, 9); § D6 "The check prints exactly one line"
Defect: D2 says "logging (never `print`)" and sets up logging as `framework_settings.py` does: `logging.basicConfig(level=logging.INFO, format="%(message)s")`, which writes to standard error. The steps nonetheless say "print the ... line" on standard output. The accessor writes its stdout lines with `sys.stdout.write` (`_emit`). Taken literally, the steps break coding-standards.md 3. If a logger writes the line instead, it lands on standard error and the E2E's stdout assertions fail.
Proposed-edit: end D6's sentence "The check prints exactly one line on standard output" with: "written with `sys.stdout.write` as `framework_settings._emit` writes, never with `print` and never through the logger".

### ST1-3 — The design's code passes arguments by position and uses inline literals
Severity: C
Location: design.md § D3 "The lock file"; § D4 "Offset"; § D6 step 1
Defect: D2 promises "every literal a module constant" and keyword call sites. Yet D4's formula has `host_name.encode("utf-8")` and `int.from_bytes(..., "big")`, D3 has `os.open(path, os.O_RDWR | os.O_CREAT, 0o600)`, and D6 step 1 writes the record as `{"state": "current", "tag": newest, "installed": installed}`. coding-standards.md 1 and 4 apply. Graded C because `suite_semaphore.py` passes `os.open` its arguments by position. `framework_settings.py`, which the check follows, writes `encode(encoding=TEXT_ENCODING)` and `os.replace(src=..., dst=...)`. Both keyword forms below were run on this interpreter (`os.open` signature `(path, flags, mode=511, *, dir_fd=None)`).
Proposed-edit: D4: `int.from_bytes(bytes=hashlib.sha256(host_name.encode(encoding=TEXT_ENCODING)).digest()[:OFFSET_DIGEST_BYTES], byteorder=OFFSET_BYTE_ORDER) % OFFSET_SPAN_SECONDS`, with `TEXT_ENCODING = "utf-8"` and `OFFSET_BYTE_ORDER = "big"` added to D2's constants. D3: `os.open(path=..., flags=os.O_RDWR | os.O_CREAT, mode=LOCK_FILE_MODE)`, with `LOCK_FILE_MODE = 0o600`. D6 step 1: `{FIELD_STATE: STATE_CURRENT, FIELD_TAG: newest, FIELD_INSTALLED: installed}`; steps 2 to 4 likewise.

### ST1-4 — D7's decode-error branch cannot occur with `lib.read_text`
Severity: C
Location: design.md § D7 step 2; § Correctness Properties AC-5.1 to AC-5.4 (third bullet)
Defect: `hooklib.read_text` decodes with `errors="replace"`, so it never raises a decode error. A byte that is not UTF-8 becomes U+FFFD, and a record whose bad byte sits in a member the hook does not check still parses and prints its line. So "a file that is ... not UTF-8 ... print[s] nothing" holds only for some fixtures.
Evidence: `src/hooks/hooklib.py` `read_text`.
Proposed-edit: D7 step 2 becomes: "`lib.read_text`, which reads a byte that is not UTF-8 as U+FFFD, then `json.loads`; a `ValueError` gives `""`, and so does a value that is not an object." In the property, replace "a file that is not JSON, not UTF-8, or an array" with "a file that is not JSON, a record whose `tag` holds a byte that is not UTF-8, or an array".

### ST1-5 — `MARKER_PATHS` repeats the file name literal
Severity: D
Location: design.md § D2 constants
Defect: `MARKER_PATHS` writes `"FRAMEWORK_COMMIT"` twice; `hooklib` names it `MARKER_FILENAME`.
Proposed-edit: add `MARKER_FILENAME = "FRAMEWORK_COMMIT"` and write `MARKER_PATHS = (Path(".claude") / MARKER_FILENAME, Path(".kiro") / MARKER_FILENAME)`.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
