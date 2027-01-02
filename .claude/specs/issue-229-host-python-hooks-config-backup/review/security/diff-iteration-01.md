# Security review — diff iteration 01 — issue #229 implemented diff (head 6e6b831)

## The design's security controls, as implemented

- **The header.** `templates/githooks/pre-commit` and `pre-push` carry § The header's second line exactly. Measured on
  this host (Git Bash `sh`): with the local value `` x; touch PWNED1 $(touch PWNED2) `touch PWNED3` * ``, the header
  printed `` exec: x; touch PWNED1 $(touch PWNED2) `touch PWNED3` *: not found ``, exited 127 and created no file. With that
  value recorded, `git -c framework.gitHookCommand=fromcli config --local --get framework.gitHookCommand` printed the
  local value, so a `-c` from the command line never reaches the header.
- **A recorded value.** `_reselect` uses `recorded` only in `recorded in HOOK_COMMANDS` and in `probe(name=recorded)`
  for a member. Every line it prints names `selected`, a member, so a planted value is never started and never printed
  into the session context. `write_record` writes a member as an argument list with no shell.
- **The probe.** `find_command` skips every entry that is not absolute. `probe` returns before `run_probe` where
  `STORE_ALIAS_MARK in path`. `run_probe` goes through `run_child`: an argument list, no shell,
  `stdin=subprocess.DEVNULL`, `timeout=PROBE_TIMEOUT_SECONDS`, `PROBE_FLAGS = ("-I", "-c")`.
  `test_run_probe_reports_this_interpreter` proves `-I` against a planted `sitecustomize` with a control.
- **The copy.** `_copy_aside` uses `tempfile.mkstemp(prefix=BACKUP_PREFIX, dir=str(config.parent))`. `_write_config`
  removes it after a listing failure, a refused write and an undamaging write, and keeps it only in `_restored_error`.
- **No value printed.** `changed_settings` names only keys of `before`, each through `masked_key`. No message and no
  `logger` call receives a value of `prior_settings`. `_answer` folds a runner's exception text, which
  `LocalGit.run` and `framework_installer.git.IsolatedGit.run` build from the step and the OS reason only.
  `test_a_damaging_write_is_restored_and_fails` asserts that `NEVER_NAMED` (the remote URL and the unmasked keys) is
  never printed.
- **The lock.** `LOCK_FLAGS` is `O_WRONLY | O_CREAT | O_EXCL` plus `O_BINARY` where `os` has it, and `LOCK_MODE` is
  `0o600`. `lock.chmod(mode=stat.S_IMODE(mode))` runs before `_fill`. A `_take_lock` that raises removes nothing.
  `_drop_lock` closes the descriptor where it is still open, chmods the lock to `0o600` and then removes it (S2-C1).
  The same test asserts that the restored config keeps `CONFIG_MODE` (`0o640`) where `os.name != "nt"`.
- **The gate.** `run` returns `lib.allow(stdout=completed.stdout)` for exits 0 and 1, as it did before. That output
  now carries masked keys, paths, git's error and the probe `did` texts, and never a config value.
- **No secret in the diff.** A search of the spec's `evidence/` and of the diff's test files found no token, no
  credential URL and no `GITHUB_TOKEN`. Tests set `PYTHONPATH` only through `monkeypatch.setenv`, and the end-to-end
  module passes `PATH` only in each child's mapping.

## Findings

### SD-C1 — The restore replaces a symlinked `.git/config` with a regular file; git writes through the link
Severity: C
Location: `src/payload/scripts/setup_hooks.py` `_write_config` and `_restore`; design.md § C3 "`_restore` writes the
copy's bytes as git writes its own config file"
Defect: `_restore` takes `<common>/config.lock` and `_replace`s it over `<common>/config` without resolving a symlink.
Git's `lock_file` runs `resolve_symlink` unless `LOCK_NO_DEREF` is set, and `repo_config_set_multivar_in_file_gently`
takes its lock with flags `0` (git master `lockfile.c`, `config.c`). So where `config` is a symlink, git's damaging
write lands in the link's target, and the restore leaves that target damaged while `config` becomes a regular file
holding the copy. This is not a security defect. `config.stat()` follows the link, so the new file gets the target's
permission bits and no permission is widened.
Proposed-edit: either restate design.md § C3 as "`_restore` replaces `<common>/config` itself, a symlink included,
using git's lock protocol", or have `_write_config` name `config` as `(common / CONFIG_FILE_NAME).resolve()`, so the
copy, the lock and the rename all act on the link's target, as git does.

## Residuals

None new. The stale `config.lock` and the unnamed copy left when the gate's bound kills the setup child, and the
copies kept with nothing to sweep them, are already rows in `docs/findings-ledger.md` ("setup_hooks guarded write",
"config backup copies").

CLEAN
Verdict: READY
