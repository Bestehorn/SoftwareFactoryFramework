# Iteration 04 — VERIFY of the implemented diff

Best-practice lane. PR 151, head 42f3a58 against base de87cc6, excluding `.claude/specs`. No MCP documentation server
covers docs.python.org or git-scm.com, so the official pages were fetched on 2026-12-23. The host runs Python 3.14.2
and git 2.53.0.windows.1 on Windows.

## Findings

### BP4-B1 — `_write_atomically` turns a transient Windows refusal of `os.replace` into a failed `set`
Severity: B
Location: src/payload/scripts/framework_settings.py § `_write_atomically`, which `set_value` and
`_MigrationPlan.write` use; requirements.md AC-3.3, AC-3.6
Defect: The function makes one `os.replace` attempt and turns any `OSError` into a `SettingsError`. On Windows, that
refusal is transient whenever another process has the target open at that instant. Evidence:
- **The failing run.** `python scripts/run_tests.py` ran four files in the verify tree with 2 workers:
  `src/payload/test/test_framework_settings.py`, `src/payload/test/test_framework_settings_e2e.py`,
  `test/test_framework_settings_readers.py` and `src/hooks/tests/test_delivery_gates.py`. Result: `1 failed, 212
  passed`. `test_set_writes_the_scoped_file_and_keeps_other_members` failed at `accessor.set_value` in its
  `PARSE_CASES` loop with `SettingsError: config/framework.json: cannot be written: Access is denied`.
- **The same test passes otherwise.** The four files then passed (`213 passed`), the accessor file alone passed
  (`93 passed`), and the test alone passed six times out of six. The refusal is transient. The test holds no handle on
  the file: `read_json` uses `Path.read_text`.
- **Documented Windows behaviour.** CPython issue #90161 (bpo-46003), Eryk Sun, 2021-12-07: on Windows `os.replace`
  calls `MoveFileExW()` with `MOVEFILE_REPLACE_EXISTING`. Quoting: "Currently, existing opens of the destination path
  are not allowed, even if they share delete access." The reporter wrote: "The only way I could get this to work was
  to add retries with delay."
- **Seen in this project before.** The comment in the write block of `src/hooks/gate_scoped_temp.py` records that
  `os.replace` was refused while another process held the file open.
- **Why the target is exposed.** `config/framework.json` lives in the workspace tree, where editors, indexers and
  antivirus open files that were just written. The setup prompts run two `set` calls back to back
  (`prompts/setup-claude.txt`: `set gitlab.hostname`, then `set gitlab.project_id`).
Material-because: AC-3.3 requires a valid `set` to write its value and exit 0, and on Windows it exits 1 whenever
another process holds the target open for a moment. The shipped test of AC-3.3 is intermittently red, which
`tests-must-not-fail.md` forbids. `migrate` can stop midway for the same reason; the old files are kept and a re-run
converges.
Proposed-edit: in `_write_atomically`, retry `os.replace(src=temporary, dst=str(path))` on `PermissionError` only,
before the existing temporary-file removal and `SettingsError`:
- the limits are named constants, for example `REPLACE_ATTEMPTS = 5` and a pause of `REPLACE_PAUSE_SECONDS = 0.05`
  times the attempt number, under one second in all;
- one unit test monkeypatches `os.replace` to raise `PermissionError` twice and then delegate: the write lands and no
  temporary file is left;
- a second one makes it raise every time: the `SettingsError` is raised, the target is byte-for-byte unchanged and no
  temporary file is left.
No acceptance criterion changes.

### BP4-C1 — A JSON value the standard library refuses escapes as a traceback
Severity: C
Location: framework_settings.py § `_json_of` and § `_parse_integer`; requirements.md AC-3.1, AC-3.7
Defect: `_json_of` catches only `json.JSONDecodeError`. Measured with `python -I`:
- `json.loads` of an object holding a 5000-digit integer raises a plain `ValueError` ("Exceeds the limit (4300
  digits) for integer string conversion").
- `json.loads` of a 200000-deep array raises `RecursionError`.
- `_parse_integer` calls `int()` on a 5000-digit text and raises the same `ValueError`.

docs.python.org json: "Changed in version 3.11: The default parse_int of int() now limits the maximum length of the
integer string via the interpreter's integer string conversion length limitation". Neither input is realistic in a
settings file, and neither message quotes the file. The cost is a traceback with exit 1 instead of a named refusal.
The hooks fail open through `except Exception`.
Proposed-edit: in `_json_of`, after the `JSONDecodeError` clause, catch `(ValueError, RecursionError)` and raise
`SettingsError(message=f"{name}: not valid JSON: {type(error).__name__}")` outside the handler. In `_parse_integer`,
refuse a `ValueError` from `int(text)` with the existing "is not an integer" message.

## Residuals

- `hooklib.write_json_atomic` and `gate_scoped_temp` use the same single `os.replace` attempt. Both are outside this
  diff, so the conductor routes them through `issue-filing-discipline.md`, at most as a ledger row.

## Checked, no finding

- **The atomic write.** It takes these steps:
  1. `tempfile.mkstemp(prefix, suffix, dir)` opens the temporary file. docs.python.org tempfile: "an OS-level handle
     to an open file (as would be returned by os.open()) and the absolute pathname".
  2. A loop writes every byte, because `os.write` may write fewer.
  3. `os.fsync` and `os.close` run before `os.replace`, so BP-C7 is applied.
  4. An `OSError` removes the temporary file and becomes a `SettingsError`, so BP-C8 is applied.

  `os.replace(src=, dst=)` uses the keywords of the documented signature `os.replace(src, dst, *, ...)`.
- **The trunk read.** One `git cat-file --batch` runs with the names passed through `subprocess.run(input=...)`. The
  parser handles `<oid> SP <type> SP <size> LF <contents> LF` and `<object> SP missing LF` (git-scm.com git-cat-file,
  BATCH OUTPUT). Docs: "The command ignores any custom format and prints this standard format" for the missing line.
  Any other header, `ambiguous` included, is refused. The ref parts follow the check-ref-format set checked in
  iteration 2.
- **`git check-ignore -q config/gitlab.json`.** It passes one pathname, as `-q` requires ("only valid with a single
  pathname"). Exit status 0 means ignored, 1 means not ignored and 128 means fatal; anything but 0 refuses. A tracked
  file reads as not ignored ("tracked files are not shown at all since they are not subject to exclude rules"). That
  is the conservative answer AC-6.2 needs (git-scm.com git-check-ignore).
- **`isolated_git_env`.** It moved verbatim out of `merge_steward`. It strips a superset of
  `git rev-parse --local-env-vars`, which iteration 2 measured.
- **`subprocess.run`.** It is called with `capture_output=True`, with either `stdin=DEVNULL` or `input=`, and
  `timeout=60`. `TimeoutExpired` and `OSError` are caught and become `SettingsError` (docs.python.org subprocess.run).
- **`hooklib._settings_module`.** It uses `spec_from_file_location`, `module_from_spec` and `exec_module`, and leaves
  out the recipe's `sys.modules[...] = module` line on purpose (design D1). The accessor defines no dataclass, enum or
  pickled type, which are the constructs that need the registration (docs.python.org importlib, "Importing a source
  file directly"). A failed load caches nothing, and `except Exception` returns `DELIVERY_DEFAULTS` (AC-7.1).
- **The wrappers and the steward.** They insert their own directory into `sys.path` before
  `import framework_settings`. So the import still works under `python -I`, where "sys.path contains neither the
  script's directory nor the user's site-packages directory" (docs.python.org cmdline `-I`).
- **The CLI.** It uses `add_subparsers(dest=..., required=True)`, and argparse exits 2 on a usage error. A
  `SettingsError` is logged one line per detail on standard error and exits 1. The accessor source is ASCII-only.

## Verdict

NOT-READY (0 A, 1 B)
