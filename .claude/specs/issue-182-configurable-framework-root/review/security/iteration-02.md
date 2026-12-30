# Security review — design iteration 02 (delta) — issue #182

## Iteration-01 findings

- **X1 (B) — RESOLVED.** AC-3.3 now reads "the launcher SHALL exit 1 without starting a dispatcher, with a message on
  standard error that names the root record". D6 implements it with `e and not u and sys.exit('no usable framework
  root in '+f);`, which runs before `p` is built. The cited behaviour holds in code.claude.com/docs/en/hooks, § Other
  exit codes: "If you see a `PreToolUse:<tool> hook failed` notice with your hook's stderr under it, your hook didn't
  stop the call". `onFailure` is "`continue` or `block`", and "leaving the field unset" lets the action proceed, so
  the session does not wedge. DL-015 rejects my in-tree fallback, but the defect was the silence, and that is gone.
- **X2 (C) — RESOLVED.** D1 Grammar now says "every carriage return and line feed is removed; what remains is printable
  ASCII only … stripping spaces (U+0020) only". The launcher applies it as `decode('latin-1')`, `.replace(chr(13),'')
  .replace(chr(10),'')`, `all(' '<=x<='~' for x in b)` and `.strip(' ')`. D10 applies it as `tr -d '\r\n'`,
  `LC_ALL=C sed '/^[[:print:]]*$/…'` and ` *`. All four readers judge the same bytes. A NUL, a tab, U+00A0, a BOM or
  an undecodable byte is refused by every one of them.
- **X3 (C) — RESOLVED.** D1 Usable now says "Every reader tests the value's form before anything touches it, so a value
  of another form (a `//host/share` path) is never opened". On Windows the launcher requires `v[1:3]==':/'`, so no
  accepted value can start with two separators. D10's `case` runs before `[ ! -d ]` and refuses `/*` under
  `Windows_NT`.
- **X4 (C) — RESOLVED.** requirements.md § Residuals now says "until then a target with its own
  `.pre-commit-config.yaml` commits without the framework's secret scan: #179."

## New findings

### X5 — § Security considerations claims a mistyped record can never leave the gates off unseen; AC-1.1's path still does
Severity: C
Location: design.md § Security considerations, bullet "Input handling"
Defect: The new sentence "so a mistyped record never leaves the gates off unseen (AC-3.3)" is false for one kind of
mistyped value: one that names an existing directory with no `.claude/hooks/hooks.py`, such as the root's parent or a
root whose `.claude/` was removed. D1 calls that value usable, so `u` is true and no `sys.exit` runs. The last
statement, `os.path.isfile(p) and runpy.run_path(p,run_name='__main__')`, then ends with exit 0 and no output, as
AC-1.1 requires. Every gate is off, and nothing appears ("Claude never sees stderr from a hook that exits 0",
code.claude.com/docs/en/hooks). AC-1.1's behaviour passed in iteration 01 and is not reopened. Only the new claim is
wrong.
Proposed-edit: In "Input handling", replace "so a mistyped record never leaves the gates off unseen (AC-3.3)" with "so
a record the grammar refuses, or one naming no directory, never leaves the gates off unseen (AC-3.3). A value naming
an existing directory that holds no `.claude/hooks/hooks.py` starts no gate and exits 0 (AC-1.1)."

## Checked, no finding

- **The record as untrusted input, sh hooks.** `sed`'s script is a fixed literal and the record is only its stdin.
  Every use of `$ROOT_VALUE` and `$FRAMEWORK_ROOT` is double-quoted: `case`, `[ -d ]`, `${ROOT_VALUE:+ (…)}`, `-x`,
  `exec "$PRECOMMIT" … --config "$PRECOMMIT_CONFIG"` and `"$PYTHON" "$…/scripts/run_tests.py"`. The current
  `templates/githooks/` already quotes every `$MAIN_CHECKOUT` use the same way. An expanded value is never re-scanned,
  so `$`, backticks and `;` in a value are inert. The form test admits no leading `-`, and backslash is excluded, so
  `echo` interprets no escapes. Printable ASCII excludes ESC, so a value cannot inject terminal control sequences
  into a message. `set -euo pipefail` (pre-commit) and `set -uo pipefail` (pre-push) both reach the `||` refusal when
  `tr` fails.
- **The record as untrusted input, Python.** The value is never evaluated. It is joined into a path and tested for
  form, then `isdir`, then `isfile`. An absolute value can contain `..`, which is by design. A record that is a FIFO
  or a directory gives `isfile` false and exits 1 without a read.
- **A record naming an attacker's directory.** To do this, an attacker must write `<project>/.git` or the common
  directory. Today's launcher already runs `<project>/.claude/hooks/hooks.py`, and git already runs `.git/config`
  (`core.hooksPath`, `core.fsmonitor`). So the record grants no new capability, and D1 does not walk to parent
  directories.
- **Fail-open versus fail-closed.** Launcher: exit 1, visible, non-blocking. Scripts: refuse (AC-3.1). Git hooks:
  refuse before the venv lookup (AC-3.2). `hooklib.framework_root` reads an unusable record as no record, but the new
  launcher never starts a dispatcher with one. Only a `PREVIOUS_LAUNCHERS` registration (UB-3, frozen) reaches that
  code, and its gates then run from the project.
- **Logging of paths.** Messages name the record path, the value (printable ASCII) and an `OSError`'s text. They go
  to standard error only, and no credential is read or printed (D8).

CLEAN

Verdict: READY
A=0 B=0 C=1 D=0
