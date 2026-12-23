# Verify — devops lane — issue #96 — diff f975a98..dce489d

## Sub-lenses

- (1) End-to-end check: CLEAN. `pyproject.toml` `testpaths` holds `src/hooks/tests`, and the `verify (tests)` leg runs
  `run_checks.py --group tests` → `run_tests.py --workers auto`. Run 51255355982 on dce489d: every job `success`, and
  `verify (tests)` printed "6200 passed" with no skipped count. Its coverage table leaves out of `test_dispatcher.py`
  only the win32 branches (`RestrictedPath.env`, `_restricted_directory`, `_restricted_venv_scripts`), so the
  subprocess rows ran. `test_dispatcher.py` has no skip or xfail marker.
- (2) Rollout text: the item 6, item 8 and step 9 text of update.txt, and Part 6.2, 12.1 and 12.2 of setup-claude.txt,
  run `registration --local` after the fast-forward, in the main checkout, outside the venv and never in the update
  worktree. They also tolerate the worktree's per-host FAIL, and an agent can carry them out as written. One defect
  remains: B1.
- (3) setup-kiro host check: B2.
- (4) Observability and rollback: CLEAN. Every failure mode that D3 and D5 name reaches an exit code or a FAIL line:
  - a missing, stale or surplus record: `per_host_check` makes `--check` exit 1, and selftest FAILs on a non-shared
    host;
  - no interpreter: `_per_host_half` exits 1, selftest FAILs with the Store-alias or no-python text, and `--local` and
    `interpreter` exit 2;
  - no library: `--check` says "not checked", and `--local` exits 2;
  - a local file of the wrong type, or a failed write: `local_registration` exits 2 and leaves the file untouched.

  The rollback double-run and the unknown-event exit 2 are Residuals that an older release cannot report. They stand as
  named.

### B1 — The setup checklist runs `registration --check` inside the venv, where a correct python3 record fails and its remedy deletes it
Severity: B
Location: prompts/setup-claude.txt § PART 11 Verification checklist item 7 (Settings); § Part 12.1, the sentence "Only
those two `hooks.py` commands run with the project's venv NOT active"
Defect: Item 7 runs `python .claude/hooks/hooks.py registration --check` with no venv condition, and Part 12.1 exempts
only `registration --local` and `selftest` from the venv. Part 2.1 activates the venv and checklist item 2 checks it.
Inside a POSIX venv `python` always resolves (CPython `Lib/venv/__init__.py` `setup_python`:
`suffixes = ['python', 'python3', ...]`), so `_per_host_half` → `hook_interpreter()` answers `python` and
`per_host_check` expects no per-host entry. On a python3-only host with a correct record, the check reports "N per-host
hook(s); `registration --local` writes none" and `_check_command` exits 1. The printed remedy is
`python .claude/hooks/hooks.py registration --local`. Run in that shell, `local_registration` removes the record
(AC-2.2) and `--check` turns 0. The host is then ungated and the checklist is green. DL-007's restatement covered
`--local` and `selftest` but not `--check`.
Material-because: wrong-behaviour — on the python3-only host this change targets, the setup's final verification fails
a correct install. Following its remedy removes the AC-1.1 record and ends in a PASS, which is the false pass DL-007
rejected.
Proposed-edit: In item 7, replace "(`python .claude/hooks/hooks.py registration
   --check` exits 0; 1 prints the differing events, or the per-host report on a host
   without `python`)" with "(`python .claude/hooks/hooks.py registration --check`, started with `python3` on a host
without `python` and run with the project's venv NOT active as Part 6.2 says, exits 0; 1 prints the differing events,
or the per-host report)". In Part 12.1, replace "Only those two
`hooks.py` commands run with the project's venv NOT active" with "Those two `hooks.py` commands, like
`registration --check` in the Part 11 checklist, run with the project's venv NOT active".

### B2 — Run inside the venv, the Kiro host check prints `python` on every macOS and Linux host
Severity: B
Location: prompts/setup-kiro.txt § PART 8A, the paragraph "Before anything is copied, check the host when it runs macOS
or Linux"
Defect: The check sets no venv condition. Part 2.1 activates the venv ("everything below assumes it exists"), and the
installed `use-venv.md` (Part 8.13) says "Activate venv before any CLI command". Inside a POSIX venv,
`hooks.py interpreter` resolves `python` to the venv's `bin/python` (same `setup_python` evidence), so a python3-only
host prints `python <venv>/bin/python`. The install then goes on to copy descriptors whose `python` the Kiro hook shell
cannot start.
Material-because: AC-4.2 — run the way the setup's venv rule directs, the check can only ever answer the shared
interpreter. The required stop on a python3-only host never happens, and no Kiro gate starts there.
Proposed-edit: after "whichever of the two the host has" insert ", with the project's venv NOT active (a venv's `bin`
always holds a `python`, so inside one the check prints `python` on every host)".

### C1 — In an update, "from the prompt repository" can name a framework working tree older than the pin
Severity: C
Location: prompts/setup-kiro.txt § PART 8A host-check paragraph; prompts/update.txt step 1
Defect: Step 1 copies every asset from the staging export, never from the working tree. A working tree that predates
`interpreter` exits 2 with "unknown event 'interpreter'". The paragraph reads any exit 2 as "found no interpreter" and
stops the install.
Proposed-edit: replace "from the prompt
repository, run" with "from the prompt repository (in an update, the staging export of update.txt step 1), run".

### C2 — Residual: the subprocess rows run in CI on Linux only
Severity: C
Location: .github/workflows/ci.yml § `verify` (`runs-on: ubuntu-latest`)
Defect: The Windows restricted-PATH branch and the `.exe` lookup run only on a developer host. A Windows or macOS leg
would be outside the ask, so this is a residual and not a change here.

Verdict: NOT-CLEAN (0 A, 2 B)
