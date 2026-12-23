# Best-practice review: VERIFY iteration 01, issue #96

Subject: the implemented diff `f975a98..dce489d` (specs excluded), branch `issue-96-python3-only-hosts`.
Lens: the technical choices the code makes, compared with each technology's own documentation (fetched
2026-12-23). None of the installed MCP documentation servers (AWS, IaC/CDK, Strands, AgentCore) covers Claude
Code, CPython, git or Kiro, so these checks use the official web documentation. The § Residuals of design.md and
DL-002/DL-003 are frozen and are not raised again.

## Choices checked against the documentation (no defect found)

1. **Exec-form entry naming `python3`; the `.exe` lookup on Windows.** Code: `hooklib.hook_interpreter`,
   `hooks.registration_block`. The Claude Code hooks page (https://code.claude.com/docs/en/hooks) says
   "`command` is resolved as an executable and spawned directly with `args`" (no shell), and "On Windows, exec
   form requires `command` to resolve to a real executable such as a `.exe`. The `.cmd` and `.bat` shims ...
   can't be spawned without a shell". The resolver looks up `<name>.exe` on `nt`, so it never picks a hit that
   exec form cannot spawn.
2. **Shared block plus per-host entries.** Code: `hooks.local_registration`, `_add_per_host_entries`,
   `_steps_aside`. The same hooks page says "Hook entries merge across settings levels rather than replacing
   each other" and "If you define the same handler in more than one settings file, it runs once". A per-host
   entry has a different `command`, and its `args` end with `--per-host`, so it is not merged away as a duplicate
   of the shared entry. Where `python` resolves, the step-aside exits 0, so a host with both names runs each gate
   once. A shared `python` entry that cannot start is a non-blocking error (residual DL-002).
3. **Exit codes and stdin.** Code: `hooks.main`. The step-aside reads the stdin payload when stdin is not a tty
   and exits 0 with no stdout. Per the hooks page, that is a success with nothing to parse. The exit-2 blocking
   path is unchanged.
4. **Where the local settings file lives.** Code: `hooklib._local_settings_root`, `local_settings_file`. The
   settings page (https://code.claude.com/docs/en/settings) says "In a worktree, it uses the file at the main
   checkout's root". It also says the file stays beside `.claude/settings.json` "on Windows". The code takes the
   `os.name == "nt"` branch on Windows and the main-checkout branch elsewhere, which matches both statements.
   The home-directory, ownership and pre-v2.1.211 cases are frozen residuals.
5. **Finding the worktree without running git.** Code: `_git_dir_noexec`, `_git_common_dir_noexec`. The git
   repository-layout page (https://git-scm.com/docs/gitrepository-layout) defines the `.git` file as
   "gitdir: <path>" and says of `commondir`: "If the specified path is relative, it is relative to $GIT_DIR".
   The code resolves `commondir` against the gitdir. A submodule's gitdir has no `commondir` file, so its common
   dir equals its gitdir and the code falls back to `project_dir`, which is the submodule's own root.
6. **`shutil.which` on Windows.** Code: `hook_interpreter`, called as `which=shutil.which`. The Python page
   (https://docs.python.org/3/library/shutil.html#shutil.which) says PATHEXT applies to a name with no extension.
   From 3.12 it also applies when the name ends in a PATHEXT extension, and the plain name is checked first. So
   `which("python.exe")` returns a `python.exe` on every supported version from 3.9 to 3.13.
7. **Arguments reaching the launcher.** Code: `hooks.LAUNCHER`, `main`. The Python command-line page
   (https://docs.python.org/3/using/cmdline.html#cmdoption-c) says that with `-c` "the first element of
   `sys.argv` will be `"-c"`", and the remaining arguments follow it. `sys.argv=[p]+sys.argv[1:]` therefore
   passes `<event> --per-host` to `main`, which removes the marker. `-I -X utf8` is unchanged.
8. **The venv redirector in the Windows test PATH.** Code: `src/hooks/tests/test_dispatcher.py`
   `_restricted_venv_scripts`. CPython's `PC/venvlauncher.c`
   (https://github.com/python/cpython/blob/main/PC/venvlauncher.c) has `#define EXENAME L"python.exe"`, which
   it appends to the `home` directory read from `pyvenv.cfg`. A copy renamed `python3.exe` therefore starts the
   base `python.exe`, as the fixture's docstring states.
9. **Kiro hook commands.** Code: `kiro_hooks.kiro_command`, `KIRO_LAUNCHER`. The Kiro hooks page
   (https://kiro.dev/docs/hooks/) says "Command actions run a shell command in your project root. The command
   receives session context as JSON on STDIN." The descriptor strings still name `python`. The new `interpreter`
   parameter is never passed a different value. The launcher resolves its path from the working directory,
   which is the project root, and its double-quoted body contains no `$`, backtick or backslash for the shell to
   expand. The agent configuration reference
   (https://kiro.dev/docs/custom-agents/configuration-reference/, page updated 2026-12-22) gives an inline hook
   only `name`, `trigger`, `matcher` and `action`, with no per-host override. That agrees with DL-003. DL-003
   already considered the global `~/.kiro/hooks/` alternative.
10. **Microsoft Store alias predicate.** Code: `hooklib.is_store_alias`. It is today's predicate, kept as UB-3
    requires. The install-manager case was raised as B1 in iteration 01 and is now a frozen residual, so it is
    not raised again.
11. **The prompts.** The changes to `prompts/setup-claude.txt`, `setup-kiro.txt` and `update.txt` say to run
    `registration --local` and the self-test without an active venv, because "a venv's `bin` always holds a
    `python`". That matches the venv documentation (https://docs.python.org/3/library/venv.html,
    `EnvBuilder.setup_python`): "On POSIX systems, if a specific executable `python3.x` was used, symlinks to
    `python` and `python3` will be created pointing to that executable, unless files with those names already
    exist."

## Findings

None.

Verdict: CLEAN
