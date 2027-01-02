# Security review — iteration 02 (delta) — issue #229 design

## Iteration-01 findings

- **S-A1 — FIXED.** C3 `_restore` step 1: "flags `O_WRONLY | O_CREAT | O_EXCL` plus `os.O_BINARY` where `os` defines it
  (as `tempfile`'s `_bin_openflags` adds it, so Windows writes the bytes untranslated), and mode `0o600`".
- **S-B1 — FIXED.** `_write_config` step 1 "Read `<common>/config`'s bytes and its mode (`os.stat`)"; `_restore(*,
  config, copy, mode)`; step 2 "`os.chmod` the lock to `stat.S_IMODE` of `mode`, as git's `config.c` chmods its lock";
  § Security Considerations "gives it the config file's permission bits, as git does". The chmod, now step 2, precedes
  `_fill`, so the lock holds no byte before it carries the config's mode. The creation window exposes nothing: the lock
  is empty and `0o600` less the umask on POSIX, and on this host it measured `0o666` (not read-only) after `os.open`.
- **S-B2 — FIXED.** § Data "Prior settings": "Failures name no value and no subsection: a key of three or more
  dot-separated parts is named `<first>.*.<last>` ..., a key of two parts whole". § Error handling: "`<key>` is named
  as § Data "Prior settings" states". § Security Considerations: "name keys with their subsections masked, never a
  value". The AC-4.2 row expects `remote.*.url` and `remote.*.fetch`. No key form leaks. The first part is a section
  name ("Only alphanumeric characters, `-` and `.` are allowed in section names"; a dotted section is the deprecated
  form whose subsection "follow[s] the same restrictions as section names"). The last part is a variable name ("allow
  only alphanumeric characters and `-`"; git-scm git-config, Syntax). So the only free text, everything between the
  first and the last dot, is masked, and a two-part key has no subsection. Named keys come only from the before
  listing, so a key the damage made up is never printed. The dropped "because" clause is rationale; § Security
  Considerations keeps the reason ("A remote URL or `http.*.extraheader` can carry a credential").
- **S-C1 — FIXED.** § Security Considerations "What the header executes" carries the proposed text.
- **S-C2 — FIXED.** C3 preamble "At every step a runner that raises counts as a git call that exited non-zero"; step 3
  removes the copy; § Security Considerations "left unnamed only where the process is killed between the copy and its
  removal"; § Residuals, the last row.
- **S-C3 — FIXED.** `_restore` step 4: "remove the lock step 1 took ... A lock step 1 could not take is never removed."
- **S-D1 — FIXED.** "The Store alias, as `is_store_alias` judges its path, is never started."

A refused write removing its copy loses nothing the restore needs: under R5 a non-zero exit changed nothing, and an
after-write listing that raises is judged as damage (C3 preamble with step 4), so the copy is kept on that path. The
error texts on the new paths (`MESSAGE_NOT_COPIED`, `MESSAGE_LIST_FAILED`, `MESSAGE_RESTORED`,
`MESSAGE_RESTORE_FAILED`, `MESSAGE_RECORD_READ`, `<damage>`) name paths, git's error, masked keys and `OSError` reasons,
and never a value.

## New findings

### S2-C1 — On Windows, a failed restore of a read-only config leaves a read-only `config.lock` it cannot remove
Severity: C
Location: design.md § C3 — `_restore` steps 2 and 4
Defect: on Windows, where `mode` lacks the owner write bit, step 2's `os.chmod` sets the lock's read-only attribute.
`_replace` over the read-only `config` then raises `[WinError 5] Access is denied`, step 4's removal raises the same,
and `config.lock` stays. This was measured on this host with `os.open`, `os.chmod(0o444)`, `os.write`, `os.replace` and
`os.unlink`; writing through the open descriptor still succeeded. Git for Windows 2.53.0 writes a `0o444` config with
exit 0 and leaves it `0o444` (also measured), so a damaging write does reach this restore. Until someone removes the
lock by hand, every later config write of the clone fails on git's lock, the session start's repair included. The
failed restore itself is reported and the copy named, as AC-4.2 asks.
Proposed-edit: step 4 becomes "If step 2 or 3 fails, `os.chmod` the lock step 1 took back to `0o600`, remove it, and
fail with the reason (on Windows a lock without the owner write bit cannot be removed). A lock step 1 could not take
is never removed."

### S2-D1 — "left unnamed only where the process is killed" leaves out a failed removal of the copy
Severity: D
Location: design.md § Security Considerations "Secrets in the config file"; § C3 steps 1, 2, 3 and 5
Defect: the design does not say what a failed removal of the copy does. With the module's `_remove_quietly` idiom the
copy stays unnamed, a case the "only" clause excludes. The copy is still no more exposed than `config`, beside which it
lies (`mkstemp`, owner-only on POSIX).
Proposed-edit: "It is kept after a damaging write, and left unnamed only where the process is killed between the copy
and its removal, or where that removal fails."

CLEAN
Verdict: READY
