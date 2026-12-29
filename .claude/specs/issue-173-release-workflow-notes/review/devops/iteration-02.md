# DevOps / IaC review — issue #173 — design iteration 02 (delta)

## Iteration-01 findings

- O1 — RESOLVED. D11 lead-in: "every command run from Git Bash (a Windows PowerShell 5.1 `>` is 'functionally
  equivalent to piping to `Out-File`' …)"; step 7 now reads "Dispatch the tag (`python scripts/github_wrapper.py call
  …`)", with no shell qualifier. The Python half of the same encoding path is O8.
- O2 — RESOLVED. Operability "Rollback": "`call` refuses `repos/delete-release` (`DESTRUCTIVE_OPERATIONS`; no
  subcommand sends it), so the operator deletes a wrong release on the repository's Releases page. That withdraws
  nothing from projects, which read the tag (DL-003)". The #171 sentence is left out (DL-019); accepted.
- O3 — RESOLVED. D9 "Checkout": "The workflow file that runs is the tagged commit's for a tag push and the default
  branch's for a dispatch"; D11 step 7: "when no run started (more than three tags pushed at once, or a commit
  without `release.yml`)".
- O4 — RESOLVED. D11 step 7: "dispatch it again, keeping it, once the cause has passed when its only refusal was a
  trunk run still running or its run failed on a git or forge error"; Operability "Failure" maps the same cases to
  "dispatched again, the tag kept". `rerun` is left out (DL-019); accepted.
- O5 — RESOLVED. D11 step 8: its "Restrict deletions" rule ("selected by default") "leaves step 7's deletion to
  'users with bypass permissions'".
- O6 — RESOLVED. D8: "`main` passes its `root`; the tests pass `tmp_path`"; Testing Strategy: "The token, every case
  under `tmp_path`, never the tool's own root".
- O7 — RESOLVED. D11 step 2: "a commit whose push run was cancelled, or that has none, is not releasable".

## New findings

### O8 — On Windows, the draft written through a redirect is cp1252, not UTF-8, even from Git Bash
Severity: B
Location: design.md § D11 step 4 (the fix site of O1)
Defect: Git Bash's `>` passes bytes through unchanged, but Python itself encodes a redirected standard output in the
ANSI code page: "Non-character devices such as disk files and pipes use the system locale encoding (i.e. the ANSI
codepage)" (docs.python.org `sys`, `sys.stdout`). The venv's Python 3.14.2 on this machine confirms it:
`sys.flags.utf8_mode` is 0, and `sys.stdout.encoding` is `cp1252` for a run redirected to a file. Several commit
subjects in `main`'s history contain `—` (for example `97d19d1` and `71fb48d`). `'—'.encode('cp1252')` is `b'\x97'`,
and `_notes_of` (with `TEXT_ENCODING` `utf-8` and `DECODE_ERRORS` `replace`) decodes that byte as U+FFFD. A character
outside cp1252 fails outright: `'→'` raises `UnicodeEncodeError` ("character maps to <undefined>"), so `notes` exits
on a traceback. `check_notes` accepts the garbled items, because item lines are free, so the tag publishes.
Material-because: wrong-behaviour. The documented procedure tags a message whose non-ASCII items are not UTF-8, so
the published body (AC-2.1, "whose body is the notes") and every project's update issue (AC-4.1) show U+FFFD where
the operator's text was. That tag is then listed by every project, and fixing it is the delete-and-`.N` path. This
is O1's root cause, which D11 fixed only for the shell.
Proposed-edit: in D11 step 4, replace the command with "`python -X utf8 scripts/framework_release.py notes --tag=<T>
--commit=<sha> > tmp/release-notes.txt` (`-X utf8` turns on Python's UTF-8 Mode; without it Windows Python writes a
redirected standard output in the ANSI code page, docs.python.org `sys.stdout`)". The same venv's Python with
`-X utf8` reports `utf-8` for a piped stdout. An equally small alternative: D4 "Command line" states that `main`
reconfigures `sys.stdout` to `TEXT_ENCODING`, as `src/payload/scripts/github_wrapper.py` `_force_utf8_output` does.

### O9 — "A trunk run still running" leaves out a queued run
Severity: D
Location: design.md § D11 step 7; § Operability "Failure"
Defect: `RefusedTrunkCiError` names each run's `status`, and a run that is `queued` or `waiting` is not yet running.
Read literally, step 7 sends that tag to deletion, even though dispatching it again once the run completes
publishes it.
Proposed-edit: in both places, replace "a trunk run still running" / "its trunk run was still running" with "a trunk
run not yet `completed`" / "its trunk run was not yet `completed`".

NOT-CLEAN (0 A, 1 B)
Verdict: NOT-READY
A=0 B=1 C=0 D=1
