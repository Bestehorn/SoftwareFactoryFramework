# Best-practice review — iteration 02 (delta)

Sources read 2026-12-23: code.claude.com/docs/en/settings ("Where Claude Code keeps the local file in a git
repository"), /docs/en/hooks ("Exec form and shell form", "Hook handler fields"); git-scm.com/docs/gitrepository-layout
(gitfile, `commondir`), /docs/git-worktree (DETAILS, `--relative-paths`); git `builtin/worktree.c` `add_worktree`,
`setup.c` `read_gitfile_gently`; docs.python.org/3 (`shutil.which`, `os.replace`, using/windows). No MCP documentation
server covers these technologies.

## Iteration-01 findings

- B1 — split. DOWNGRADED-ACCEPTED on the Claude side. `_probe_interpreter` sets `is_alias = "WindowsApps" in python`
  and `works = … and not is_alias` (`src/hooks/hooks.py`), so today's `selftest` already FAILs on an install-manager-
  only host. `update.txt` requires that `selftest` together with `--check`, so the new `--check` exit 1 there fails no
  flow that passes today, and `--local` is a new command. OPEN for `setup-kiro.txt`, because DL-004's reason does not
  reach it (B1 below).
- B2 — RESOLVED. The glossary's "Local settings file", D1 `local_settings_file`, D3 step 1 and D5 `per_host_check` all
  name the file the settings page names: "In a worktree, it uses the file at the main checkout's root", and the file
  "stays with `.claude/settings.json`" "on Windows". The D1 test row covers both platforms. The home-directory,
  ownership and pre-v2.1.211 cases are listed in the Residuals.
- C1 applied (D1 looks up `<name>.exe`); C2 applied (Residuals).

## Delta choices that match their documentation

- `shutil.which("<name>.exe")` on Windows. Since 3.12, "`PATHEXT` is used now even when cmd … ends with an extension
  that is in `PATHEXT`", so a hit is `<name>.exe` itself, or a file named `<name>.exe<ext>`. A `.bat` or `.cmd` shim
  named `<name>.bat` or `<name>.cmd` is never returned. That holds the exec-form rule that "`command` [must] resolve
  to a real executable such as a `.exe`".
- `write_json_atomic` writes its temp file in the target's own directory, which avoids the documented failure ("may
  fail if src and dst are on different filesystems"). `os.replace` is then "an atomic operation (this is a POSIX
  requirement)".
- Removing only the per-host entries is safe when a copy of the shared entry is pasted into the local file: "If you
  define the same handler in more than one settings file, it runs once" (hooks, "Hook handler fields").

### B1 — `setup-kiro.txt`'s new check stops a Windows host whose install-manager `python` starts the gates
Severity: B
Location: requirements.md AC-4.2; design.md § D7 (`prompts/setup-kiro.txt`), § Residuals (install-manager line)
Defect: `setup-kiro.txt` runs no `hooks.py selftest` (the file has no `hooks.py selftest` or `hooks.py registration`
call), so DL-004's reason ("today's `selftest` already fails on that host") does not apply to it. Today the prompt
installs the descriptors on a host whose only Python is the install manager. That `python` is reached through the
`%UserProfile%\AppData\Local\Microsoft\WindowsApps` PATH entry ("If removed, shortcuts will not be found",
docs.python.org/3/using/windows.html). The descriptors' `python …` command starts there, because Windows spawns a
`WindowsApps` alias even without a shell (`src/hooks/MIGRATION.md` § Incident `wsl-launcher`). After the change,
UB-3's predicate rejects that path, `hooks.py interpreter` exits 2, and D7 stops the install with the remedy "make
`python` resolve", although `python` already resolves and runs. The same page tells readers to "use the Python install
manager" to get Python from the CPython team, and says the legacy installer "will not be produced for Python 3.16 or
later".
Material-because: regression. A Kiro setup that completes on that host today stops after this change.
Proposed-edit: AC-4.2: "`prompts/setup-kiro.txt` SHALL, on a macOS or Linux host, before Part 8A installs the
descriptors, check …". D7 `setup-kiro.txt` bullet: "before Part 8A copies the descriptors, on macOS and Linux,
`hooks.py interpreter` …". Residuals, install-manager line, append: "; `setup-kiro.txt` runs its interpreter check on
macOS and Linux only, because on Windows that check would stop this host."

### C3 — `local_settings_file` does not say how git's relative paths resolve
Severity: C
Location: design.md § D1 (`local_settings_file`)
Defect: `git worktree add` always writes `commondir` as `../..` (`builtin/worktree.c`: `write_file(sb.buf, "../..")`).
gitrepository-layout says a relative `commondir` path "is relative to $GIT_DIR". A `.git` file written under
`--relative-paths` or `worktree.useRelativePaths` (git-worktree) holds a relative `gitdir:`, which git resolves against
the `.git` file's directory (`setup.c` `read_gitfile_gently`). Read literally, the design text ("names the common git
dir, whose parent is the main checkout") resolves `../..` against the current directory. No read fails, so the
fallback never engages. The D1 test row, which builds a real linked worktree, would catch this.
Material-because: clarification. The test plan already protects the behaviour.
Proposed-edit: D1: "its `commondir` file names the common git dir (a relative `commondir` resolves against the
worktree's git dir, a relative `gitdir:` against the directory holding `.git`), whose parent is the main checkout".

### C4 — A failed write in `registration --local` exits 0
Severity: C
Location: design.md § D3 step 4
Defect: `hooklib.write_json_atomic` returns `False` when it catches an `OSError`, which includes a failed `os.replace`.
Step 4 then continues to "Exit 0, the message naming the interpreter, the file and what changed", so the command reports
a change it did not make. `selftest` and `--check` report the missing record afterwards.
Material-because: clarification of an error path. Later checks catch the outcome.
Proposed-edit: D3 step 4, before "Exit 0": "A `False` return exits 2, naming the file, which `os.replace` left as it
was."

Verdict: NOT-CLEAN (0 A, 1 B) — NOT-READY, A+B = 1
