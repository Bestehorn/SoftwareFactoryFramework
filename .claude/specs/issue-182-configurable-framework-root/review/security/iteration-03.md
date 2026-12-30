# Security review — design iteration 03 (delta) — issue #182

## Iteration-02 findings

- **X5 (C) — RESOLVED.** design.md § Security considerations, "Input handling", now reads "a record that is not usable
  (D1) is no record to the hook runtime and a refusal, naming the record, to the launcher, the scripts and the git
  hooks, so it never leaves the gates off unseen (AC-3.3). A usable root that holds no `.claude/hooks/hooks.py` starts
  no gate and exits 0 with no output (AC-1.1)." The exception is now stated. With the delta's part rule, the claim
  holds for the trailing-space case too (see the first check below).

## New findings

None.

## Checked, no finding

- **The part rule closes T13's fail-open and opens no new one.** I ran D6's `LAUNCHER` verbatim on Windows (venv
  Python, a stub `hooks.py` under the root, `CLAUDE_PROJECT_DIR` set in the child only), first with the delta's
  conjunct removed:
  - Value `<root> ` (trailing space): pre-fix `exit=0 stdout='' stderr=''`, so every gate was off and nothing showed.
    New text: `exit=1`, stderr `no usable framework root in …\project\.git\framework-root.json`.
  - Values `<root>.` and `<root>/.`: pre-fix, the root's dispatcher ran. New text: `exit=1` with the same message.
  - Value `<root>`: unchanged, the dispatcher ran.

  The conjunct is an extra `and` before `os.path.isdir(v)`. It can only refuse more values, and each one it refuses
  takes the existing visible path: `e and not u and sys.exit(...)`. X3's order also holds: the form is tested before
  anything touches the path.
- **The `.`/`..` refusal and path traversal.** In iteration 02 an absolute value with `..` was accepted by design. It
  gave no reach beyond what any absolute value already gives, because the record can name any directory, and writing
  the record already requires writing the git directory. Refusing `..` therefore narrows the accepted set and removes
  no control. It also adds no new place where one reader resolves the path differently from another. The launcher's
  `' /'`/`'./'` test on `v+'/'` matched a part-by-part `endswith((' ', '.'))` test on all 19 sample values, which
  included `/`, `C:/`, `/a/b/`, `/a/.hidden`, `/a/ b`, `/a/b..c` and `/a/b...`. Directory names that begin with a
  period or contain a space inside a part are still accepted.
- **The D10 `case` line is injection-safe.** I ran the D10 block verbatim under Git for Windows `bash` (the hooks'
  shebang is `#!/usr/bin/env bash`), with records written by `json.dumps`:
  - `C:/no/such$(echo INJECTED >&2)`, ``C:/no/such`echo INJECTED >&2`;echo INJECTED`` and `C:/no/*` each gave
    `exit=1`. Stderr held only the refusal, with the value printed literally, and no `INJECTED` appeared.
  - `-n` was refused by the form `case`.
  - `<root dir> `, `<root dir>.`, `<x>/../root dir` and `<root dir>/.` were refused before `[ -d ]` with the
    value-less message.
  - `<root dir>`, which has an inner space, was accepted.

  The value is only the `case` word and never a pattern. The patterns `*' /'*` and `*'./'*` are fixed literals. An
  expanded value is not rescanned, so `$`, backticks, `;` and glob characters stay inert. The line is a no-op under
  `set -euo pipefail` (pre-commit) and `set -uo pipefail` (pre-push), because `ROOT_VALUE` is always assigned and a
  `case` with no match returns 0. A failed `tr` read still reaches the refusal through `|| ROOT_VALUE=""`.
- **Messages.** In D3, the new refusal text adds a fixed phrase and the value, which is printable ASCII as before. In
  D10, a value refused by the part rule is cleared before the message is built, so the message names only the record.
  No credential is read or printed.
- **New residual: a hook environment without `OS`.** Such a hook refuses a drive-letter record that the Python readers
  accept. That is fail-closed and visible (exit 1 naming the record), not fail-open.
- **Outside this lane: a pre-existing AC-4.3 mismatch, not introduced by the delta.** On this machine, the value
  `<root>::$INDEX_ALLOCATION` gives `os.path.isdir` True and `isfile` True for `<root>::$INDEX_ALLOCATION/.claude/hooks/hooks.py`.
  Git Bash's `[ -d ]` gives "not dir". So the launcher runs the real root's dispatcher while the git hooks refuse.
  Each reader either starts the gates or refuses visibly, so neither fails open, and writing the record already
  requires writing the git directory. It is not a security finding. I note it only so the agreement lane can route
  it.

CLEAN

Verdict: READY
A=0 B=0 C=0 D=0
