# Best-practice review — iteration 01

Sources read 2026-12-23: code.claude.com/docs/en/hooks, /settings, /settings-reference; kiro.dev/docs/cli/hooks,
/docs/hooks/actions, /docs/configuration, /docs/custom-agents/configuration-reference, /docs/cli/2x-reference;
docs.python.org/3 (shutil.which, using/windows, using/cmdline); peps.python.org/pep-0394; CPython `PC/venvlauncher.c`.
Every other fact the design, DL-002 and DL-003 cite matches them, including the renamed venv redirector (it launches
`EXENAME`, `python.exe`, from `home`, whatever its own name).

### B1 — The Store-alias test rejects the Python install manager's working `python` and `python3`
Severity: B
Location: design.md § D1 (`is_store_alias`), § D5, § D8 (`setup-kiro.txt`); requirements.md AC-3.1, AC-4.2
Defect: `is_store_alias` calls every path containing `WindowsApps` the Store alias, but the Python install manager —
python.org's Windows installer, the legacy one being "deprecated since 3.14 and will not be produced for Python 3.16"
— ships its `python` and `python3` commands as app execution aliases reached through that directory ("Ensure your
`PATH` variable contains the entry for `%UserProfile%\AppData\Local\Microsoft\WindowsApps` … If removed, shortcuts
will not be found"; "A `python3` command is also included that mimics the `python` command", docs.python.org/3/using/
windows.html). On a host whose only Python is the install manager the resolver raises `InterpreterNotFound`,
`registration --local` exits 2, the self-test names a remedy that disables the operator's Python, and the
`setup-kiro.txt` check stops a host whose `python …` command runs. Claude Code's exec form does spawn a `WindowsApps`
alias (`src/hooks/MIGRATION.md` § Incident `wsl-launcher`), so the shared `python` entry starts on that host today.
Material-because: AC-3.1 defines the hook interpreter as the first name resolving to a file that is not the Microsoft
Store alias, and the design answers "none" where `python` resolves to the install manager; AC-4.2's check then stops a
working Kiro host (wrong-behaviour).
Proposed-edit: D1 — replace the comment on `is_store_alias` with `# in a WindowsApps directory that holds no
PythonSoftwareFoundation.PythonManager_* directory (the install manager's command directories, docs.python.org "Using
Python on Windows"); a directory listing, no interpreter start`. D5 keeps `_probe_interpreter` on `lib.is_store_alias`,
and the probe's `returncode` check still fails a stub that does not run.

### B2 — The per-host check reads the worktree's local file; Claude Code reads the main checkout's
Severity: B
Location: design.md § D3 (closing paragraph), § D5 (`per_host_check`); requirements.md AC-1.3
Defect: D3 rests on "In a worktree, it uses the file at the main checkout's root" (code.claude.com/docs/en/settings,
"Where Claude Code keeps the local file in a git repository"; not on Windows) and so expects one `registration
--local` in the main checkout, but `per_host_check(project_dir, …)` reads `<project_dir>/.claude/settings.local.json`,
and the project is `installed_project_dir()` — `CLAUDE_PROJECT_DIR`, else the directory above `.claude/hooks` — which
in a worktree session is the worktree. On a python3-only macOS or Linux host, a worktree session's self-test line "the
registered hooks start on this host" and `registration --check` report the per-host entries missing while that
session's hooks start from the main checkout's file.
Material-because: AC-1.3 — the self-test reports FAIL although the per-host registration Claude Code reads matches
(wrong-behaviour), in the worktree sessions the framework works in.
Proposed-edit: D5, first bullet — replace "the framework entries of the local file" with "the framework entries of
the local file Claude Code reads for `project_dir`: on macOS and Linux, in a linked worktree, `.claude/
settings.local.json` at the main checkout's root (the parent of git's common directory); otherwise
`<project_dir>/.claude/settings.local.json`"; D3 step 2 reads, and step 5 writes, that same file.

### C1 — On Windows the resolver accepts a `.bat` or `.cmd` hit that the exec form cannot spawn
Severity: C
Location: design.md § D1; requirements.md § Glossary "Hook interpreter"
Defect: `shutil.which` on Windows matches the `PATHEXT` extensions (docs.python.org/3/library/shutil.html), which on
this host are `.COM;.EXE;.BAT;.CMD;…`, while Claude Code's exec form "requires `command` to resolve to a real
executable such as a `.exe`. The `.cmd` and `.bat` shims … can't be spawned without a shell" (code.claude.com/docs/en/
hooks). A `python3.cmd` shim first on PATH becomes the hook interpreter, its per-host entry cannot start, and
`per_host_check`, which compares entries, passes.
Material-because: wrong-behaviour on a Windows shim host, outside the ask's python3-only hosts.
Proposed-edit: D1 — "returns the first name … that `which` resolves to a path that is not the Microsoft Store alias
and, on Windows, ends in `.exe`"; else a Residuals line naming the shim host.

### C2 — PEP 394 lets `python` be Python 2
Severity: C
Location: design.md § Residuals
Defect: "If the `python` command is installed, it is expected to invoke either the same version of Python as the
`python3` command or as the `python2` command" (peps.python.org/pep-0394). The resolver answers `python` on such a
host, and the launcher's `-I` is "Added in version 3.4" (docs.python.org/3/using/cmdline.html), so no gate starts
there and no per-host entry is written. Unchanged behaviour, outside the ask.
Material-because: residual outside the ask.
Proposed-edit: Residuals — add "A host whose `python` is Python 2 (PEP 394) resolves to `python`: the launcher's `-I`
does not exist there, and the design writes no per-host entry for it."

Verdict: NOT-CLEAN (0 A, 2 B) — NOT-READY, A+B = 2
