# Best-practice review — issue 209 design, iteration 01 (whole artefact)

No installed MCP documentation server covers git or CPython. These sources were used instead, all accessed
2026-12-30: git-scm.com git-config, githooks and git; git-for-windows `compat/mingw.c` (raw, branch `main`);
docs.python.org `sys`; the git 2.46.0 release notes. Two local probes were also run: git 2.53.0.windows.1 and
Python 3.14.2.

The design's claims about these technologies check out. They are listed here so that the next iteration does not
look at them again:

- The executable bit, and git setting the hook's working directory to the root of the work tree (githooks,
  DESCRIPTION).
- A relative `core.hooksPath` resolves against the directory the hooks run in (git-config `core.hooksPath`).
- The last value wins (git-config FILES).
- Exit 1 when the key is absent (git-config `get`).
- `--type=path` expands `~` and `%(prefix)/`, and drops `:(optional)` values whose path is missing, the same way
  git reads the key itself.
- The `-z --show-scope` layout `scope NUL value NUL`, confirmed by the probe on this machine.
- `parse_interpreter` reads the `#!` line, takes `env` as the interpreter and starts it with the hook's path. This
  is the same mechanism today's `#!/usr/bin/env bash` hooks rely on.
- `-I` keeps the script's directory off `sys.path`, and `-X utf8` works under `-I`.
- `os.chmod` is skipped on Windows.
- `ensurepip` and `pip --no-index`.
- The venv layouts: `Scripts/*.exe` on Windows, `bin/` elsewhere.
- Joining to `top` before `resolve()`, which avoids the relative result that Python 3.9's `resolve` gives for a
  missing path on Windows.
- The installer's `ProjectGit` adds no `core.hooksPath` to project calls (`framework_installer/git.py`
  `ISOLATION_PREFIX`), so `enable` through it reads the real local value.

### C1 — A relative foreign value makes the e2e "foreign hooks did not run" assertion vacuous
Severity: C
Location: design.md § Testing Strategy, "Foreign value" (AC-5.1)
Defect: The design gives the foreign value as `foreign-hooks/`. If written as that relative text, git resolves it
against each clone's root (git-config `core.hooksPath`: "A relative path is taken as relative to the directory where
the hooks are run"). No `foreign-hooks/` exists there, so "an absent marker means git did not choose it" does not
hold. The positive assertion that the tracked hooks ran still catches a failed override, which is why this is C and
not B.
Material-because: AC-5.1's clause "the foreign hooks did not [run]" would be checked only trivially.
Proposed-edit: replace "sets `core.hooksPath` to `foreign-hooks/`" with "sets `core.hooksPath` to the absolute path of
the world's `foreign-hooks/` directory (a relative value would resolve inside each clone)".

### C2 — Messages printed before a child start are block-buffered and appear after the child's output
Severity: C
Location: design.md § C1, "Children and output" (with "pre-push" and the ACTIVE banner)
Defect: When `sys.stdout` is not a terminal, it is block-buffered (docs.python.org `sys`: "When interactive, the
`stdout` stream is line-buffered. Otherwise, it is block-buffered"). A hook captured by an agent's shell or by CI
writes to a pipe. So the type-check line and the CI-OUTAGE ACTIVE banner stay in Python's buffer while
`pre-commit` or `run_tests.py` writes straight to the inherited descriptor. The banner then appears only after the
whole suite has finished. The bash `echo` wrote each line immediately. A `#!` line cannot carry `-u`:
`parse_interpreter` strips options, and on Linux `env` would receive "python -u" as a single argument.
Material-because: the order of the hook's messages changes from the bash hooks' order.
Proposed-edit: replace "reconfigured with `errors="backslashreplace"`, so a path the console cannot encode never fails a
commit" with "reconfigured with `errors="backslashreplace"` and `line_buffering=True`, so a path the console cannot
encode never fails a commit and every line is written before the next child starts".

### C3 — The `git config` forms used are git-config's DEPRECATED MODES; say why they are kept
Severity: C
Location: design.md § C2, `effective` and `enable` step 5; § C4 step 3 (through the child)
Defect: git-config § DEPRECATED MODES lists `--get-all` (replaced by `git config get --all`) and the implicit
`git config <name> <value>` (replaced by `git config set`). The subcommands arrived in Git 2.46 (RelNotes 2.46.0:
"The operation mode options (like "--get") ... have been deprecated and replaced with subcommands"). The old forms
still work, so keeping them is the right choice for clones that run a git older than 2.46. The design does not say
so, and a later "modernisation" to the subcommands would break those clones.
Material-because: unmaintainable-by-rule `design-principles.md` rule 3 (avoid breaking changes): without the reason,
the next edit has nothing to stop it.
Proposed-edit: append to the `effective` bullet list: "These are the legacy option forms that git-config lists under
DEPRECATED MODES. They are kept because `git config get` and `git config set` need Git 2.46, and the legacy forms keep
working."

### C4 — Unit tests must replace both config scopes: this host's system scope already sets `core.hooksPath`
Severity: C
Location: design.md § Testing Strategy, table rows "Setup step" and "Gate"; § Correctness Properties AC-2.1
("an unset value")
Defect: On this machine, `git config --type=path -z --show-scope --get-all core.hooksPath` printed
`system NUL C:\Program Files/GitDefender/lib/git-defender/hooks NUL local NUL .githooks NUL`. A test that sets only the
scope its case needs (for example `GIT_CONFIG_GLOBAL`) still reads the host's system file. Its "no value was set" and
"replacing the `<scope>` value" expectations then depend on the machine. git skips the build-time system file only
when `GIT_CONFIG_SYSTEM` is set (git-scm git, ENVIRONMENT).
Material-because: the AC-2.1 "unset value" case would fail on this development host and pass on CI runners.
Proposed-edit: in both rows, replace "foreign values from `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` files set with
`pytest.MonkeyPatch`" with "every test points both `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_GLOBAL` at files it owns (empty
unless the case sets a foreign value), set with `pytest.MonkeyPatch`, so no host value enters a listing".

## Counts

A 0, B 0, C 4, D 0.

Verdict: READY — CLEAN
