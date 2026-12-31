# Standards review — verify 03 — issue #179 (delta 9f54de8..cf65a6f)

Fix sites. Verify-02 B1 is fixed. `write_marker_program` now calls `shlex.quote(s=MARKER_LINE)` and
`shlex.quote(s=marker.as_posix())`, the same keyword form as `test/test_fake_claude.py`. Verify-02 C1 is applied:
design § C2 step 5 lists `executable`, `data`, `retry_argv` and `env`, and § C3 step 5 shows both full-check calls
with `env=checks_environment()`, as `run_child` and `PrePushHook.full_checks` have them. Verify-02 C2 is not raised
again, and it has not happened again: DL-027 (`19:45:00Z`) comes after DL-026 (`18:45:00Z`) and before 53ca304, the
commit that adds it (`19:47:31Z`).

Delta. Every new call to a project function uses keywords. The only positional calls are to builtins that take
positional arguments only (`str.join`, `dict.get`, `frozenset`, `list.append`). Each new character is a named constant,
and `MSYS2_QUOTED` is now built from `GIT_WHITESPACE` instead of repeating it. The test's `msvc_expected` and
`backslash_run_end` restate the template's code as the test module's own reference, the pattern `msys2_expected`
already follows beside `msys2_quoted`. The literal `MSVC_QUOTED_ROWS` table pins both. At cf65a6f, `pre-push` is
byte-identical to `pre-commit`. `ruff check` and `ruff format --check` pass on all three files read from cf65a6f.
design.md is 59,251 bytes against its 60,000-byte cap and adds no acceptance-criterion id. The three new ledger rows
are 239, 231 and 224 bytes. DL-027 follows the fixed schema. Both commit subjects are imperative, 45 and 57 characters
long, and carry no tool trailer.

### D1 — The test's whitespace constant keeps the MSYS2 name for git's whitespace
Severity: D
Location: test/test_git_hooks.py § `MSVC_FORCING`
Defect: `MSVC_FORCING = frozenset(MSYS2_WHITESPACE + "*?{'")` builds the MS C runtime set from a constant named for
MSYS2. The template renamed the same value `GIT_WHITESPACE` so that both quoting rules could use it.
Proposed-edit: rename `MSYS2_WHITESPACE` to `GIT_WHITESPACE` where it is defined and at both places it is used
(`MSYS2_QUOTED`, `MSVC_FORCING`).

### D2 — The chain seam row's name names only the MSYS2 shell
Severity: D
Location: test/test_git_hooks.py § `test_a_chain_through_the_msys2_shell_starts_it_with_gits_command_line`
Defect: The row now also checks the `quote_arg_msvc` line for Git's `bin/sh.exe`, a `python` and
`.../usr/bin/bash.exe`, and its docstring says so. Its name still covers only the MSYS2 case.
Proposed-edit: rename it to `test_a_chain_on_windows_starts_the_interpreter_with_gits_command_line`.

CLEAN
