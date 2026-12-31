# Security review — issue #179, design iteration 01 (3e8301c)

### A1 — On Windows the interpreter lookup starts a file of the target's tree
Severity: A
Location: requirements.md § AC-2.5; design.md § C2 step 4, § Security Considerations "The chained hook gains no trust"
Defect: `shutil.which` on Windows searches the working directory before PATH, with every PATHEXT extension, and git runs the hook from the work tree's top, so a tracked `sh.bat` at the root becomes the interpreter of a chained `#!/bin/sh` hook (the e2e's own `.git/hooks` stubs) at every commit; Git for Windows `path_lookup` searches PATH entries only (`<entry>\<name>.exe`, then `<entry>\<name>`), so the claimed parity is false. Evidence: docs.python.org/3.9 `shutil.which` ("On Windows, the current directory is always prepended to the path whether or not you use the default or provide your own"); `C:/Program Files/Python314/Lib/shutil.py` `which`, `_win_path_needs_curdir` (3.12+: the working directory unless `NoDefaultCurrentDirectoryInExePath` exists, Microsoft Learn `NeedCurrentDirectoryForExePathW` Remarks; the match is returned as the relative `.\<name><ext>`); git-for-windows `compat/mingw.c` `path_lookup`, `lookup_prog`.
Material-because: security — a file the target's tree tracks runs at commit time, which git itself never does, so the framework hook widens what a writer of the target's tree controls.
Proposed-edit: AC-2.5, replace "The interpreter is found with `shutil.which` and given" with "The interpreter is found with `shutil.which`, a result that is not an absolute path counting as not found, and is given". C2 step 4, replace "this program finds it with `which`, a module-level seam bound to `shutil.which`." with "this program finds it with `which`, a module-level seam bound to `shutil.which`, and treats a result that is not absolute as not found: on Windows `shutil.which` searches the working directory first and returns that match as `.\<name><ext>`." Security Considerations, replace "On Windows, the interpreter is a name looked up on PATH, as `path_lookup` looks it up." with "On Windows, the interpreter is a name looked up on PATH; a match in the working directory, which `shutil.which` searches first, is refused, so no file of the target's tree starts as the interpreter." Correctness Properties AC-2.5: `test_an_interpreter_not_on_path_fails_naming_it` gains the row "`which` returns `.\sh.BAT`".

### B1 — The recursion guard misses a chained copy of the hook program
Severity: B
Location: requirements.md § AC-2.4; design.md § C2 step 2
Defect: Only a chained directory that resolves to `framework-hooks` is refused, but every copy of the program takes its branch from the one install-mode record and chains the one recorded value (DL-004); a committed install's local `.githooks`, recorded by the setup step after `install_mode.py set --mode no-commit` replaces the record (its USAGE: "replacing one that exists"), holds a copy, and a copy from a release with this change chains itself without end.
Material-because: security — every commit and push of such a clone spawns an unbounded chain of Python processes, a denial of service of the host.
Proposed-edit: AC-2.4, replace "or the chained directory resolves to the framework hook directory" with "or the chained hook resolves to the running program's own file". C2 step 2, replace its text with "**No recursion.** A chained hook that resolves to this program's own file chains nothing (AC-2.4). Every copy reads the one chain record, so a chain stops at the first copy it reaches; `framework-hooks` itself is the first case." Correctness Properties AC-2.4 gains the row "a record naming a directory that holds a copy of the program: the commit exits 0".

### B2 — Hooks of every other name stop running, the target's secret scans among them
Severity: B
Location: design.md § C4 `HOOK_NAMES`, § Security Considerations, § C7 Part 2.3 row, § Residuals; requirements.md § Requirement 2 user story
Defect: The local value names `framework-hooks`, which holds only `pre-commit` and `pre-push`, and git then looks for every hook there only (git-scm git-config `core.hooksPath`: "Git will try to find your hooks in that directory ... instead of in `$GIT_DIR/hooks`"), so a target's `commit-msg` and `prepare-commit-msg` (git-secrets installs both, to scan commit messages and merge commits: awslabs/git-secrets README) and husky's other hooks stop running, which the no-commit install did not do before, and no text says so.
Material-because: security — a secret scan the target installed is switched off without a word, against Requirement 2's "never silently replaces them".
Proposed-edit: Security Considerations, add the bullet "**Hooks of other names.** While the local value names the framework hook directory, git runs no hook but `pre-commit` and `pre-push`: a target's `commit-msg`, `prepare-commit-msg` or `post-checkout` hook, git-secrets' message and merge scans among them, does not run." C7 Part 2.3 row, append "; the target's hooks of other names (commit-msg, prepare-commit-msg and the rest) do not run". Residuals, add "Chaining the target's hooks of other names: routed per `issue-filing-discipline.md`."

### B3 — The push-time secret scan does not scan what is pushed
Severity: B
Location: design.md § Security Considerations "Secrets", § C3 pre-push (last paragraph), § C7 Part 2.2 row
Defect: The full checks scan `git ls-files` of the checked-out work tree as it stands (`run_checks.py` `tracked_files`, `scanned_files`, `NoCommitCommands.detect_secrets`) and nothing where the target holds no `.secrets.baseline`, so a secret that one pushed commit adds and a later one removes, or that a pushed ref other than the checkout holds, reaches the remote unscanned, while DL-006 drops the commit-time scan because the push gates the leak.
Material-because: security — the design and the operator's Rule 8 text claim a leak control at the push that pushed history and other refs pass unscanned.
Proposed-edit: Security Considerations "Secrets", replace the bullet with "There is no scan at the commit. At the push, the full checks scan the tracked files of the checked-out work tree against a copy of the target's baseline, and scan nothing where the target has none (DL-006). A secret that a pushed commit adds and a later one removes, or that only a pushed ref other than the checkout holds, is not scanned; the leak guard is #176." C7 Part 2.2 row, replace "the secret scan runs at the push, in `scripts/run_checks.py`" with "the secret scan of the checked-out files runs at the push, in `scripts/run_checks.py`, where the target has a `.secrets.baseline`".

### C1 — The `#!` line read has no bound and no decoding rule
Severity: C
Location: design.md § C2 step 4
Defect: "the first line up to `\r` or `\n`" states no read bound and no decode error handler; `parse_interpreter` reads at most `MAX_PATH - 1` bytes and gives no name when no line end lies within them.
Proposed-edit: after "the first line up to `\r` or `\n`", insert "within the file's first 259 bytes (no line end there: no name), decoded as UTF-8 with `surrogateescape`".

### C2 — Residual: the agent's bypass surface in a no-commit install
Severity: C
Location: design.md § Security Considerations "Agent bypass"
Defect: For the ledger, not this change's text: `gate_tdd.classify` gives `bypass=''` for `python scripts/setup_hooks.py --hook-source tmp/noop`, and the framework hooks are untracked files under `.git/`, so no-op hooks leave no trace in a diff; `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git commit -m x` also classifies `bypass=''` (pre-existing).
Proposed-edit: none in this change; one findings-ledger row each.

Clean: malformed records (AC-2.6 fails closed), argument lists with no shell, the chained value's reach (git's own scopes, `.git/hooks`), and the writes, all in the git common directory.

NOT-CLEAN (1 A, 3 B)
