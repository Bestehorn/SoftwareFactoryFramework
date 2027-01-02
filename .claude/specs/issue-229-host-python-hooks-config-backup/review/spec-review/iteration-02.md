# Spec review — lane spec-review — design iteration 02 (delta) — issue #229

## Disposition of iteration 01

- A1 / R1 — FIXED. design.md § Testing Strategy "The PATH with one working candidate": "Outside Windows it makes no
  venv: in a new directory, `python3` is a new symlink to `Path(sys.executable).resolve()` and `python` a new
  executable `#!/bin/sh` script that exits 1". The hook program finds its tools under `<root>/venv/`
  (`templates/githooks/pre-commit` `TOOL_LAYOUTS`) and reads no `sys.executable`, so the base interpreter behind the
  link runs it just as the venv interpreter did.
- B1 / R5 — FIXED. requirements.md Glossary "Damaging write — a config write that exits 0 ... A write git refuses (a
  non-zero exit) changed nothing"; design.md C3 step 3 "the step removes the copy and raises `GitWriteError` as today
  ... Nothing is judged or restored"; § Error handling "Refused write"; the AC-4.2 row "A planted `config.lock` fails
  the write with git's error and leaves the config bytes unchanged and no copy". The existing
  `test_a_failed_write_fails_the_setup_step_with_gits_error` and
  `test_session_start_reports_a_write_git_refuses_and_changes_nothing` (planted lock, `world.state` unchanged, one
  line) still hold under step 3.
- C1 — FIXED. AC-3.2 and AC-3.3: "its hooks-path part does not fail".
- D1 — FIXED. § The header: "the text `':; c=...$@" # `, which ends in a space".
- D2 — FIXED by removal: the Windows bullet names `PC/launcher.c` "before that" with no CI version.
- D3 — FIXED. C2: "`hook_interpreter`'s docstring drops its sentence on the git-hook gate";
  `src/hooks/tests/test_hook_interpreter.py` is in § Files.
- R2 — FIXED. C3 `_restore` step 1: "plus `os.O_BINARY` where `os` defines it".
- R3 — FIXED. C3 step 1 "its bytes and its mode (`os.stat`)"; `_restore` step 1 "mode `0o600`", step 2 "`os.chmod`
  the lock to `stat.S_IMODE` of `mode`"; § Security Considerations "The restore ... gives it the config file's
  permission bits".
- R4 — FIXED. § Data "Prior settings": "a key of three or more dot-separated parts is named `<first>.*.<last>`";
  § Error handling "`<key>` is named as § Data 'Prior settings' states"; § Security Considerations "subsections
  masked"; the AC-4.2 row expects `remote.*.url` and `remote.*.fetch`.
- R6 — FIXED. C2: "On Windows it is this module's copy of the hook program's `path_lookup`"; C4 adds the list of
  copies; § Testing Strategy has `test_both_path_lookups_agree`. The template's `path_lookup` appends `.exe` on every
  platform, so `find_command(windows=True)` is the right counterpart on both runners.
- R7 — FIXED. The AC-1.1 row runs over three forms with a `--get-all` read-back. P2: "run through `main` in each
  install mode and through `enable`, the step leaves `git config --local --get-all framework.gitHookCommand` printing
  exactly that member".

The restated parts were checked and hold no A/B defect:
- C3's steps agree with § Data "The copy": the copy is removed after a refused write and after an undamaged one, and
  kept after a damaging one.
- They agree with § Error handling (`MESSAGE_WRITE_FAILED`, `MESSAGE_RESTORED`, `MESSAGE_RESTORE_FAILED`) and with
  `GitWriteError`'s `restored` and `copy` (false and None after a refused write).
- They agree with `test_a_failed_restore_names_the_copy`, whose planted lock `_restore` step 4 never removes.
- C3's claims hold: git's `config.c` chmods its lock to `st.st_mode & 07777`, and `tempfile._bin_openflags` adds
  `O_BINARY`.
- `setup_hooks._enable_committed` writes `core.hooksPath` through `_write_and_verify` unconditionally, so AC-5.2's
  driver meets an exit-0 write in an already installed clone.

## New findings

### C1 — a copy that step 1 made but could not fill is neither removed nor named
Severity: C
Location: design.md C3 step 1; § Security Considerations "Secrets in the config file"
Defect: § Security Considerations says the copy is "left unnamed only where the process is killed between the copy
and its removal". But step 1 creates the copy with `mkstemp` before it writes and flushes the bytes. When either of
those fails, step 1 raises `MESSAGE_NOT_COPIED`, which names only the config file, and no sentence removes the copy.
Evidence: design.md § Data "The copy" (`tempfile.mkstemp`); C3 step 1 "If any of these fails, it raises
`SetupHooksError` (`MESSAGE_NOT_COPIED`) naming the config file and the reason, and writes nothing";
`setup_hooks._write_atomically` removes its `mkstemp` file on failure (`_remove_quietly`).
Proposed-edit: C3 step 1: "If any of these fails, it removes any copy it made, as `_write_atomically` removes its
temporary file, and raises `SetupHooksError` (`MESSAGE_NOT_COPIED`) naming the config file and the reason, and writes
nothing."

### C2 — a failed `os.chmod` in `_restore` step 2 leaves the lock's descriptor open
Severity: C
Location: design.md C3 `_restore` steps 2 and 4
Defect: Step 2 now runs `os.chmod` before `_fill`, and only `_fill` closes the descriptor. If `os.chmod` raises, step 4
removes a lock that is still open. On Windows that removal raises, so `config.lock` stays and git refuses every later
config write.
Evidence: `setup_hooks._fill` closes the descriptor in its `finally`. Python `os.remove`: "On Windows, attempting to
remove a file that is in use causes an exception to be raised".
Proposed-edit: `_restore` step 4: "If step 2 or 3 fails, close the lock's descriptor where `_fill` has not, remove the
lock step 1 took, and fail with the reason. A lock step 1 could not take is never removed."

### D1 — hooklib's constant is `HOOK_INTERPRETERS`
Severity: D
Location: design.md C4, the module-docstring bullet
Defect: "now also `hooklib`'s `HOOK_COMMANDS`" names a hooklib symbol that does not exist. hooklib's constant is
`HOOK_INTERPRETERS` (`src/hooks/hooklib.py`), and `HOOK_COMMANDS` is the setup step's copy of it.
Proposed-edit: "(now also `HOOK_COMMANDS` and `STORE_ALIAS_MARK`, the copies of `hooklib`'s `HOOK_INTERPRETERS` and
`STORE_ALIAS_MARK`, and the hook program's `path_lookup` as `find_command`)".

Verdict: READY
