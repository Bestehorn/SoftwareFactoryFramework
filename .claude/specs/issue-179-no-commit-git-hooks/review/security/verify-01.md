# Security review — issue #179, verify 01 (diff f4adca0..2bcea0b)

### V-A1 — On Windows the hook program starts a `git.exe` that the target's tree tracks at its top
Severity: A
Location: templates/githooks/pre-commit and pre-push (one blob, 55907eb) § `git_path`; design.md § Security
Considerations "The chained hook gains no trust"
Defect: `git_path` starts `[GIT_PROGRAM, *arguments]` by its bare name. Where `NoDefaultCurrentDirectoryInExePath` is
absent, CreateProcess searches the process's working directory for a relative name. Microsoft Learn
`NeedCurrentDirectoryForExePathW`, Remarks: "If CreateProcess is called with a relative executable name, it will
automatically search for the executable, calling this function"; CPython 3.14 `subprocess.py` says the same in its
gh-101283 comment. Git runs the hook from the work tree's top, so every no-commit commit, push and mirrored hook
(`GitHook.run`, before `no_commit`) first runs `<top>/git.exe` where the tree tracks one. Git itself never runs such a
file. Before this change, git ran no framework hook in a no-commit clone: the base `setup_hooks.LINE_NO_COMMIT` says
"left untouched". Evidence, run here on Python 3.14.2 and git 2.53.0.windows.1:
- The probe tree had a tracked `git.exe` (a copy of `whoami.exe`) at its top and `framework-install-mode.json`
  `{"mode": "no-commit"}`. The head template ran as `python .git/hooks/pre-commit` from the top, with the variable
  absent for that child only. It printed `ERROR: git rev-parse --git-common-dir exited 1` and exited 1.
- Without the file, the same run exited 0.
- `git -c alias.envprobe='!python -I -c "...os.environ.get(\"NoDefaultCurrentDirectoryInExePath\")..."' envprobe`,
  started without the variable, printed `None`, so git does not add it for its children.
Material-because: security — a file that the target's tree tracks runs at every commit and push, which git itself never
does, so the framework hook widens what a writer of the target's tree controls (the standard of iteration-01 A1).
Proposed-edit:
- In the template, after the `lookup` seam, add:
```python
def git_argv(*, arguments: Sequence[str], windows: bool = ON_WINDOWS) -> List[str]:
    """``git`` and ``arguments``. On Windows ``git`` is the ``git.exe`` that ``lookup`` finds in the absolute ``PATH``
    entries: CreateProcess searches the working directory, the work tree's top, for a bare name."""
    if not windows:
        return [GIT_PROGRAM, *arguments]
    found = lookup(name=GIT_PROGRAM, search_path=os.environ.get(PATH_VARIABLE, ""))
    if found is None:
        shown = " ".join(arguments)
        raise GitQueryError(message=MESSAGE_GIT_NOT_STARTED.format(arguments=shown, reason="git is not on PATH"))
    return [str(found), *arguments]
```
- In `git_path`, replace `args=[GIT_PROGRAM, *arguments]` with `args=git_argv(arguments=arguments)`.
- In test_git_hooks.py, add these rows:
  - `git_argv(arguments=("rev-parse",), windows=True)` with `lookup` replaced returns the absolute path it found
    first. A lookup that returns None raises `GitQueryError`.
  - On Windows, the no-commit pre-commit row places a `git.exe` (a copied system program) at the work tree's top and
    exits 0. Its child environment must drop `NoDefaultCurrentDirectoryInExePath`: a session that sets the variable
    makes the row pass without the fix.
- In design.md § Security Considerations "The chained hook gains no trust", append: "The program starts `git` the
  same way on Windows: the `git.exe` of an absolute `PATH` entry, never the one in the working directory."

### V-C1 — Residual: the setup step also starts `git` by its bare name
Severity: C
Location: src/payload/scripts/setup_hooks.py § `LocalGit.run`
Defect: `LocalGit.run` starts `[GIT_PROGRAM, ...]`. CreateProcess searches the parent process's working directory (the
`cwd` argument does not change that), which is the target root when Part 2.3's command runs. This predates #179: the
base `LocalGit.run` makes the same call, and the base no-commit session start ran it before it returned 3. At the push,
`run_checks.py` and the target's suite run tree content by design (§ Security Considerations "The full checks").
Proposed-edit: none in this change. Add one findings-ledger row that points to this file.

### V-C2 — The first ledger row that iteration-01 C2 asked for did not land
Severity: C
Location: docs/findings-ledger.md; review/security/iteration-01.md C2
Defect: Only the `GIT_CONFIG_COUNT` row was added. `git grep -i -e hook-source -e noop 2bcea0b -- docs/findings-ledger.md
docs/archive` finds nothing for the other half of C2:
- `gate_tdd` lets `python scripts/setup_hooks.py --hook-source <any DIR>` through (the new ALLOWED row of
  `test_bypass_spellings.py`).
- The hooks that this command places under `.git/` show in no diff.
Proposed-edit: `python scripts/memory_compile.py ledger add --subject "no-commit hook source" --finding "a no-op hook
source passes gate_tdd, and the hooks it places under .git/ show in no diff" --evidence "#179
review/security/iteration-01.md C2" --why "agent bypass surface; no incident"`.

The rest of the diff is clean:
- **Records.** The record reads fail closed before any start.
- **The chained hook.** Its path uses a constant name and is absolute, and only it and `/bin/sh` start with no shell.
- **The `/bin/sh` retry.** It runs on `ENOEXEC` only.
- **The interpreter lookup.** It uses the absolute `PATH` entries and `.exe` only. A `\..\` in a `#!` name reaches no
  further than git's own `lookup_prog`, and the hook's author already controls the hook.
- **The own-file stop.** Every copy reads the one record, so a chain stops at the second copy.
- **Writes.** The `core.hooksPath` write passes the resolved absolute directory as an argument and reads it back. The
  record write and the copies stay under `<common>`.
- **The push.** It starts its tools by absolute venv paths.
- **The gates and prompts.** The edits change only text.
- **The e2e.** It uses no credential and no network, and writes only under `tmp_path_factory`.

NOT-CLEAN (1 A, 0 B)
