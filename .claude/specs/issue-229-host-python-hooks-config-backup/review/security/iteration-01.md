# Security review — iteration 01 — issue #229 design

### S-A1 — The restore opens `config.lock` in text mode on Windows, so the restored file is not the copy's bytes
Severity: A
Location: design.md § C3 — The guarded config write, `_restore` step 1
Defect: `os.open` with `O_WRONLY | O_CREAT | O_EXCL` and no `os.O_BINARY` gives a text-mode descriptor on Windows, so `_fill`'s `os.write` turns every LF of the copy into CRLF (measured on this host: `os.write(fd, b'a\nb\n')` left `b'a\r\nb\r\n'`; `tempfile` adds `O_BINARY` for this reason, `tempfile._bin_openflags`).
Material-because: AC-5.2 — on `windows-latest` the config file after the restore does not hold "exactly the content it held before the write", so AC-4.2's restore from the copy is not one (wrong-behaviour; outside the security lens, found at the restore).
Proposed-edit: replace `_restore` step 1 with: "1. Take `<common>/config.lock` with `os.open`, flags `O_WRONLY | O_CREAT | O_EXCL` plus `os.O_BINARY` where the platform defines it (as `tempfile` adds it), and mode `0o600`; then `os.chmod` it to `stat.S_IMODE` of the mode `_write_config` step 1 read for `<common>/config`, as git's `config.c` chmods its lock to `st.st_mode & 07777`. While another writer holds it, retry `REPLACE_ATTEMPTS` times, pausing as `_replace` pauses. The last `FileExistsError` is a failed restore, reason `<config>.lock exists`."

### S-B1 — The restore does not keep the config file's permission bits
Severity: B
Location: design.md § C3, `_write_config` step 1 and `_restore` step 1; § Security Considerations "The restore"
Defect: the lock is created with `os.open`'s default mode (`mode=511`, `0o777`, in this host's `inspect.signature(os.open)`) less the umask and renamed over `config`, whereas git's `config.c` `repo_config_set_multivar_in_file_gently` runs `chmod(get_lock_file_path(&lock), st.st_mode & 07777)` before its rename; the design says the restore writes "as git writes its own config file" and omits that step.
Material-because: security — on POSIX a restore replaces a config file its owner restricted to `0600`, because a remote URL or `http.*.extraheader` holds a credential (the case § Security Considerations names), with a `0755` file (umask 022) that every local user can read.
Proposed-edit: `_write_config` step 1 becomes "Read `<common>/config`'s bytes and its mode (`os.stat`), then copy the bytes aside (§ Data "The copy") and flush the copy to disk. ..."; `_restore` step 1 becomes the replacement text of S-A1 (its `0o600` and `os.chmod` clauses). § Security Considerations "The restore" reads "takes `config.lock` exclusively and gives it the config file's permission bits, as git does, so ...".

### S-B2 — Naming a prior setting's key can print a credential: a key's subsection is free text
Severity: B
Location: design.md § Data "Prior settings" ("Failures name keys, never values"); § C3 step 4; § Error handling `<damage>`; § Security Considerations "Secrets in the config file"
Defect: a key as `git config --list -z` prints it is `<section>.<subsection>.<name>`, and "Subsection names are case sensitive and can contain any characters except newline and the null byte" (git-scm git-config, Syntax); for `url.<base>.insteadOf`, `http.<url>.*` and `credential.<url>.*` the subsection is a URL, which can carry a user name and token (`http.<url>.*` matching includes "User name"), so `the prior setting <key> is missing after it` prints that token, and a truncation at a line end names every key after the cut.
Material-because: security — the damage text goes to standard error, into the `InstallerError` of `install` and `apply`, and at session start through the gate's `lib.allow(stdout=completed.stdout)` into the session's context (AC-4.2), from where it can be quoted onto an issue.
Proposed-edit: in § Data "Prior settings" replace "Failures name keys, never values." with "Failures never name a value nor a subsection: a key of three or more dot-separated parts is named by its first part, `*` and its last part (`remote.*.url`, `url.*.insteadof`), because a subsection can be a URL carrying a credential; a key of two parts is named whole." In § Error handling, after the `<damage>` list: "`<key>` is the key named so (§ Data)." In § Security Considerations "Secrets in the config file" replace "Failure texts name keys only." with "Failure texts name keys with their subsections masked, never a value." The AC-4.2 row's `[remote "origin"]` case then expects `remote.*.url` and `remote.*.fetch`.

### S-C1 — The header's `git` and recorded name are looked up by `sh`, not absolute-only as the text implies
Severity: C
Location: design.md § Security Considerations "What the header executes"
Defect: "One `git` from `PATH`, as every hook's own git call does" — the hook program starts `git` on Windows by the absolute path `lookup` finds ("so a `git.exe` at the work tree's top never runs", template docstring) and the probe judges absolute entries only, but `sh` resolves a relative or zero-length `PATH` entry against the working directory, the work tree's top (POSIX XBD 8.3, PATH: a zero-length prefix "indicates the current working directory"). The exposure equals today's `/usr/bin/env` lookup of `python` (DL-006), so it is not new.
Proposed-edit: replace the first sentence with "One `git`, then the recorded name, each looked up by `sh` on `PATH` as today's `/usr/bin/env` looks up `python`: a relative or empty `PATH` entry is searched in the work tree's top, unlike the hook program's own `lookup` and the probe's `find_command`."

### S-C2 — A copy holding the config's credentials is also left by an interrupted write
Severity: C
Location: design.md § C3 steps 3 to 5; § Data "The copy"; § Security Considerations "Secrets in the config file" ("kept only after a damaging write")
Defect: step 4 judges only an exit status, but `LocalGit.run` raises `SetupHooksError` when git does not start or does not finish within `GIT_TIMEOUT_SECONDS` (60, above the gate's `SETUP_TIMEOUT_SECONDS` of 15, at which `subprocess.run` kills the setup child); on either path the copy stays, unnamed, beside `config`.
Proposed-edit: step 3 becomes "Run the write; a runner that raises is judged as a write that exited non-zero, its message as git's error." The Security Considerations clause becomes "kept after a damaging write, and left unnamed only where the process is killed between the copy and its removal." A sweep of kept copies is a residual (findings-ledger row), not this change.

### S-C3 — "If anything fails, remove the lock" reads as removing another writer's lock
Severity: C
Location: design.md § C3 `_restore` step 4
Defect: after step 1's last `FileExistsError` the lock belongs to another writer; removing it makes that git writer's rename fail or lets a third writer in.
Proposed-edit: "4. If step 2 or 3 fails, remove the lock step 1 created and fail with the reason; a lock step 1 could not take is never removed."

### S-D1 — "never started" holds only for the mark's exact case
Severity: D
Location: design.md § Security Considerations "What the probe starts"
Defect: `hooklib.is_store_alias` is the case-sensitive `STORE_ALIAS_MARK in path`; a `PATH` entry spelled `...\windowsapps` is probed (with arguments, which the design notes does not open the Store).
Proposed-edit: "The Store alias, as `is_store_alias` judges its path, is never started."

NOT-CLEAN (1 A, 2 B)
Verdict: NOT-READY (A+B: 3)
