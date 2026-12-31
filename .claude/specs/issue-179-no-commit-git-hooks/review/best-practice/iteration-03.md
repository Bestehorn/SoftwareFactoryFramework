# Best-practice review — issue #179, design iteration 03 (delta 23b0a64..1217470)

No documentation MCP server covers git or Python. The sources are the official pages and repositories, fetched
2026-12-31. "Measured" means Python 3.14.2 (this host's venv) and git 2.53.0.windows.1.

## Iteration-02 items

- **D1: resolved.** C2 step 1 now says "the root of the work tree or `$GIT_DIR` for the hooks of a received push". These
  are the two cases git-scm githooks DESCRIPTION gives for a non-bare repository. `top=Path.cwd()` is still the base,
  and git-config `core.hooksPath` makes it the base in both cases ("relative to the directory where the hooks are run").

## Delta checks

- **Empty recorded value (DL-017; C2 step 1; Glossary "Chained directory"; the AC-2.4 empty row;
  `test_both_chained_directory_rules_agree`).** The design describes git's behaviour correctly.
  - git `config.c` `git_config_pathname` passes the value to `path.c` `interpolate_path`, which returns `""`, not
    NULL. `repo-settings.c` `repo_settings_get_hooks_path` returns that `""`, so `path.c` `adjust_git_path` calls
    `replace_dir(buf, git_dir_len + 5, "")`.
  - `buf->buf[len]` is the `/` after `hooks`, so `need_sep` is 0 and `strbuf_splice` leaves `/<name>`. `hook.c`
    `find_hook` then tests that path with `access(..., X_OK)`.
  - Measured: `git -c core.hooksPath= config --type=path --show-scope --get-all core.hooksPath` prints a `command`
    entry with an empty value and exits 0, so the listing can produce the empty value the record holds.
  - The explicit rule is needed. Measured: `PurePosixPath('/w/top') / ''` is `/w/top`, and `PurePosixPath('')` is
    `.`, which is not absolute. "Joined to `top` when it is relative" alone would therefore make the top the chained
    directory. Conforms.
- **`PureWindowsPath` rows (AC-2.5).** Conforms.
  - CPython 3.9 `pathlib.py` `PurePath.as_posix` is `str(self).replace(f.sep, '/')`. Measured:
    `PureWindowsPath(r'C:\t\.git\hooks\pre-commit').as_posix()` is `'C:/t/.git/hooks/pre-commit'` and holds no `\`.
  - The rows have to patch `first_line`. Pure paths "provide purely computational operations without I/O"
    (docs.python.org pathlib), so on Linux the row's first line has to come from the patch.
  - Python looks up a module-level name when the call runs. `monkeypatch.setattr` on the loaded template module
    therefore replaces `first_line` and `lookup` for `chained_argv`, as the revised step 4 says.
- **`hook.samefile(other_path=...)` (C2 step 3).** The signature is `def samefile(self, other_path):` in CPython 3.9
  `pathlib.py` and in 3.13 `pathlib/_abc.py` `PathBase`. Measured on 3.14: `(self, other_path)`. The parameter is
  positional-or-keyword, so the keyword call is valid on every supported version. Conforms.
- **Rollback `git config --local --get core.hooksPath` (§ Rollback).** No finding.
  - git-config DEPRECATED MODES lists `--get` and `--unset` as "deprecated in favor of subcommands". git's
    `Documentation/BreakingChanges.adoc` does not plan to remove them. The replacement subcommands need git 2.46 or
    later.
  - The design already uses the same modes elsewhere (the e2e's step 2, the AC-1.3 row).
  - The check limits the rollback to a local value that still names `framework-hooks`, as devops C1 intended.
- **Residuals.**
  - Measured: `pytest.ExitCode.NO_TESTS_COLLECTED` is 5 (pytest 9.2.0), which matches the no-collectable-test row.
  - The listing measured above prints the `command` entry last, and `--get` takes the last value. This matches the
    `command`-scope row ("outranks the local value read back").

### D1 — "An empty `value` gives None" reads as if the input became None
Severity: D
Location: design.md § C2 step 1
Defect: The sentence before it maps a None `value` to `common / "hooks"`. "An empty `value` gives None" can therefore
be read as an empty value taking the None branch, which is the opposite of the DL-017 rule.
Material-because: wording; DL-017 and the AC-2.4 empty-value row fix the behaviour.
Proposed-edit: replace "An empty `value` gives None, so" with "For an empty `value` it returns None, so".

CLEAN
