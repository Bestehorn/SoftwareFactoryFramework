# Best-practice verify — issue #90, implementation 189a43d..fe66359, round 01

Sources read 2026-12-24. git-scm.com (2.98.0): `git-ls-remote`, `git` (OPTIONS `-c`, ENVIRONMENT
`GIT_TERMINAL_PROMPT`), `git-rev-parse`, `gitcredentials` and `gitrepository-layout`. git master `credential.c`
(`credential_config_callback`, `credential_apply_config`, `select_all`, `credential_from_url_1`) and `prompt.c`
(`git_prompt`). docs.python.org/3: `subprocess`, `tempfile`, `os` (`replace`, `fsync`, Inheritance of File
Descriptors), `msvcrt`, `hashlib`, `stdtypes` (`int.from_bytes`) and `urllib.parse`. CPython 3.9 `Lib/hashlib.py`,
`Lib/subprocess.py` and `Modules/clinic/posixmodule.c.h`. No documentation MCP server installed here covers git or
the Python standard library, so the official web pages were used.

Run: `python scripts/run_tests.py src/payload/test/test_framework_update_check.py
src/payload/test/test_framework_update_check_e2e.py src/hooks/tests/test_framework_update_line.py` gave
`162 passed` on win32 with Python 3.14.2, including the end-to-end rows that list tags with the real git.

## Checked, no finding

- **The listing argv.** `--refs`: "Do not show `HEAD` or peeled tags in the output". The pattern is a glob "matched
  against the 'tail' of a ref", and the output is `<oid> TAB <ref> LF`, which is what `newest_tag` splits. A listing
  with no match "exits with status 0", and `newest_tag` then raises, as AC-3.4 requires.
- **`-c credential.helper=`.** gitcredentials: "configured to the empty string, this resets the helper list to
  empty". `credential_config_callback` runs `string_list_clear` on an empty value. `credential_apply_config` uses
  `select_fn = select_all`, which returns 0, so every matching `credential.<url>.helper` entry is collected in
  configuration order. The `-c` value "will override values from configuration files" and is read last, so a
  URL-scoped helper such as Git Credential Manager's is cleared as well.
- **No askpass, no terminal prompt.** `git_prompt` reads `GIT_ASKPASS`, then the `core.askPass` value, and only when
  that value is NULL `SSH_ASKPASS`; it runs one only `if (askpass && *askpass)`. So the empty `-c core.askPass=`
  already stops the `SSH_ASKPASS` fallback, and removing both variables from the child's mapping is redundant but
  harmless. After that, `git_env_bool("GIT_TERMINAL_PROMPT", 1)` false gives "terminal prompts disabled".
  `_listing_env` sets the variable in the child's `env` mapping only. The bound on an ssh passphrase prompt is
  already in design § Security Considerations.
- **`rev-parse --git-common-dir`.** "Show `$GIT_COMMON_DIR` if defined, else `$GIT_DIR`". For `--git-dir`: "when
  relative, is relative to the current working directory". `common_git_dir` runs with `cwd=root` and joins a
  relative answer to `root`, which is correct. `isolated_git_env` drops `GIT_DIR` and `GIT_COMMON_DIR`.
  (`--path-format=absolute` would make the join unnecessary. That is not needed, so it is not a finding.)
- **Timeout with files, not pipes.** run(): "If the timeout expires, the child process will be killed and waited
  for". In CPython `run`, `except TimeoutExpired` calls `process.kill()` and then, on Windows,
  `process.communicate()`. With no pipe attached, `communicate` takes the branch where
  `[self.stdin, self.stdout, self.stderr].count(None) >= 2` and calls `self.wait()` alone, so it returns when git
  ends and does not wait for an inherited write end held by a helper. "An existing file object with a valid file
  descriptor" is a documented stdout/stderr value. On Windows `TemporaryFile` "is an alias for
  NamedTemporaryFile", and the file is removed when closed. The `seek(0)` reads back what the child wrote, which the
  end-to-end rows confirm.
- **The lock.** `msvcrt.locking`: the region "extends from the current file position ... and may continue beyond
  the end of the file", and `LK_NBLCK` "If the bytes cannot be locked, OSError is raised". `try_lock` calls `lseek`
  to 0 first, and the POSIX branch uses `LOCK_EX | LOCK_NB`. The descriptor from `os.open` is "non-inheritable by
  default" (Inheritance of File Descriptors), so the git child never holds the lock.
- **Atomic writes.** `os.replace`: "If successful, the renaming will be an atomic operation (this is a POSIX
  requirement)", and it "may fail if src and dst are on different filesystems". `mkstemp(dir=path.parent)` keeps the
  rename within one directory. `os.fsync` runs before the replace (on Windows "the MS `_commit()` function"), and the
  `PermissionError` retry covers the hook holding the target open. The result file is written before the stamp.
- **Host offset.** `hashlib.new(name=..., data=...)`: CPython 3.9 defines `__hash_new(name, data=b'', **kwargs)`,
  so both keywords work there. The docs deprecate only the undocumented `string` keyword (3.15, removal in 3.19).
  I called it with the same keywords on 3.13.12 and 3.14.2. `int.from_bytes` passes `byteorder`, whose default only
  arrived in 3.11. `os.close(fd=...)` is accepted in 3.9 (clinic `close($module, /, fd)`). SHA-256 of
  `socket.gethostname()` is stable across interpreters, unlike `hash()`, as design D4 cites.
- **User information, and why not `urllib.parse`.** `strip_user_information` ends the authority at `/`, `?` or
  `#` (`AUTHORITY_END_CHARACTERS`), as git's `credential_from_url_1` does with `strcspn(cp, "/?#")`. It removes the
  text up to the last `@`, which covers git's first-`@` userinfo. `urlsplit` would change the stored value: "`\n`,
  `\r` and tab `\t` characters are removed from the URL at any position" (3.10) and "leading C0 control and space
  characters are stripped" (3.12). `geturl()` lowercases the scheme, and `urlsplit` "does not perform validation".
  So its behaviour differs between 3.9 and 3.12, and the hand-written split is the better-supported choice for a
  byte-exact value.
- **`gate_reinject.update_report`.** It uses file reads only. `lib.read_text` turns `OSError` into `""`, which
  `json.loads` rejects with a `ValueError`, and `RecursionError` is caught too. `_git_common_dir_noexec` resolves a
  relative `commondir` against the git directory, as gitrepository-layout states ("relative to $GIT_DIR").
- **Python 3.9.** All six new or changed modules start with `from __future__ import annotations`. The only `X | None`
  is a deferred annotation in `test/test_framework_update_check_texts.py`. There is no `match`, no parenthesized
  `with`, no `zip(strict=)`, no `datetime.UTC`, no `delete_on_close` and no other API newer than 3.9 in the shipped
  files or their tests. `typing.Literal` dates from 3.8.

No A or B finding, and no C that fits this change's scope.

CLEAN

Verdict: READY (0 A, 0 B)
