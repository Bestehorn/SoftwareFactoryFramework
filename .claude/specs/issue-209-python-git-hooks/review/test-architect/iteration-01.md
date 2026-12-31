# Test architect — design review, iteration 01 (issue 209)

### A1 — Deleting the template turns `test/test_layout.py` red
Severity: A
Location: design.md § C6 Removal; § Testing Strategy "Existing tests that change"
Defect: `scripts/toolchain_manifest.py` `LAYOUT`, `test/test_toolchain_manifest.py` `MAPPING` and `config/toolchain.json` keep naming `templates/setup-hooks.sh.template` (C6, DL-012) and none is a `config/toolchain.json` `files` entry, so `test_every_framework_path_named_in_a_live_file_exists` reports all three once AC-4.1 deletes the template.
Material-because: regression — measured: the guard's `FRAMEWORK_PATH` pattern finds the path in all three files, each judged live; the design changes neither.
Proposed-edit: add to "Existing tests that change": "`test/test_layout.py` `resolves`: for `config/toolchain.json`, `scripts/toolchain_manifest.py` and `test/test_toolchain_manifest.py` only, a path the release of `.claude/FRAMEWORK_COMMIT` holds also resolves (`git cat-file -e <commit>:<path>`): they describe the installed release until its promotion (C6, DL-012)."

### B1 — UB-2's standard-input oracle does not observe the read
Severity: B
Location: design.md § Correctness Properties UB-2
Defect: "started with a large standard input exits 0 after reading it" also passes for a hook that never reads it: `subprocess.run(input=...)` ignores the broken pipe (`Lib/subprocess.py` `Popen._stdin_write`).
Material-because: UB-2 ("read all of its standard input") is not protected.
Proposed-edit: "UB-2: the test writes a standard input larger than a pipe buffer through `Popen.stdin` and closes it; a `BrokenPipeError` on that write fails the row, and the hook exits 0."

### B2 — The host's git environment enters the setup-step and gate oracles
Severity: B
Location: design.md § Testing Strategy, rows "Setup step" and "Gate"
Defect: No row isolates the system and global scopes or repository discovery: here `git config -z --show-scope --get-all core.hooksPath` lists `system C:\Program Files/GitDefender/lib/git-defender/hooks`, failing AC-2.1's unset row and UB-8's no-system-value case; `gate_scoped_temp.py` puts TMPDIR/TEMP/TMP at `<project>/tmp/os-temp`, inside a work tree, so a `tmp_path` "outside git" (UB-11, status 3) is not.
Material-because: AC-2.1, UB-8, UB-11 — rows red on a supported host.
Proposed-edit: append to both rows: "every row points `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_GLOBAL` at files of its own under `tmp_path` (empty unless the row sets a value) and sets `GIT_CEILING_DIRECTORIES` to `tmp_path`, with `pytest.MonkeyPatch`."

### B3 — No row shows the interpreter line suppressed where AC-3.5 does not apply
Severity: B
Location: design.md § Correctness Properties UB-10, UB-11
Defect: Neither row fixes `which`, so a gate that adds the `GIT HOOKS CANNOT RUN` line on status 3 passes with a usable interpreter.
Material-because: UB-10, UB-11 ("print nothing about the hooks"), AC-3.5's boundary.
Proposed-edit: "UB-10: With a no-commit record and `which` giving None, ..."; "UB-11: In a directory outside git, with `which` giving None, the gate's output is empty, ..."

### B4 — AC-2.3 is tested on one spelling only
Severity: B
Location: design.md § Correctness Properties AC-2.3
Defect: The oracle uses "the value already right", but the Glossary's "resolves to `.githooks`" covers every spelling; a `resolves` comparing text with `.githooks` passes.
Material-because: AC-2.3 is not tested over its domain.
Proposed-edit: "AC-2.3: for `.githooks`, `./.githooks`, `.githooks/`, the absolute path of the work tree's `.githooks`, on Windows that path in another letter case, and `.githooks` read from a linked worktree, the gate's output is empty and the bytes of `<common>/config` are unchanged."

### B5 — Two unchanged-behaviour clauses have no oracle
Severity: B
Location: design.md § Correctness Properties UB-6, UB-7
Defect: UB-6 "the main checkout's venv unless a record names another root": no agreement row is a linked worktree without a record, so a hook taking the root from `--show-toplevel` passes. UB-7 "commit them with an executable index mode (Part 2.2)": no text row, while C5 rewrites items 2c and 2e beside it.
Material-because: UB-6 and UB-7 are not protected.
Proposed-edit: "UB-6: ... and in a linked worktree with no record, the pre-commit hook runs the main checkout's venv (`test_git_hooks.py`)." "UB-7: ... and Part 2.2 of both prompts still names `--chmod=+x` for `.githooks/` (`test_git_hooks_texts.py`)."

### C1 — AC-1.5's text oracle is unscoped and partly not mechanical
Severity: C
Over a whole prompt, "every sentence that names it" fails on C5's own Part 11 item 3 (no runner named); "as something to run" has no mechanical form. Scope the runner rule to Parts 2.2 and 2.3; state the second as: no prose sentence holds `setup-hooks.sh` and `run` without a negation in the clause before it (`_affirms`).

### C2 — Helper details the oracles depend on
Severity: C
`foreign.gitconfig` names `foreign-hooks/` by absolute path (a relative value resolves in the clone, where "no foreign marker" cannot fail); the recording tool exits with a status the row sets (UB-2's failing rows); listings are read without the fixtures' `-c core.hooksPath`.

### C3 — Residual
Severity: C
`verify` runs `test/` on Linux only; on Windows the hook program is proven by the e2e's happy path alone.

## Coverage

| ID | Test | Oracle | Status |
|---|---|---|---|
| AC-1.1 | commands; e2e | ends `local .githooks`, exit 0; `config.lock` → exit 1 naming paths | COVERED |
| AC-1.2 | commands | the same for `apply` | COVERED |
| AC-1.3 | setup_hooks, property | resolves; foreign still listed | COVERED |
| AC-1.4 | setup_hooks | worktree value → exit 1 naming it | COVERED |
| AC-1.5 | texts | command and runner named (C1) | COVERED |
| AC-1.6 | texts | step 3 names staged command | COVERED |
| AC-2.1 | gate | repaired line; listing (B2) | COVERED |
| AC-2.2 | gate | lock, worktree rows; bytes kept | COVERED |
| AC-2.3 | gate | one spelling | GAP (B4) |
| AC-3.1 | git_hooks, texts | bytes equal, first line, 3.9 parse, stdlib, shared | COVERED |
| AC-3.2 | setup_hooks, texts | stdlib, shared row | COVERED |
| AC-3.3 | texts | no `sh`/`bash` source | COVERED |
| AC-3.4 | gate | first line = constant; lookup | COVERED |
| AC-3.5 | gate | None / WindowsApps → message | COVERED |
| AC-3.6 | gate | usable → no line | COVERED |
| AC-4.1 | texts; CI verdict | no bash file or row; both legs | COVERED |
| AC-4.2 | texts | only the obsolete sentence | COVERED |
| AC-4.3 | commands | bash release → apply → migrated | COVERED |
| AC-5.1 | e2e | both stage calls; no marker; remote = HEAD | COVERED |
| AC-5.2 | e2e | repaired line names `global` | COVERED |
| AC-5.3 | e2e | global listed before judged calls | COVERED |
| UB-1 | git_hooks | call and tool order | COVERED |
| UB-2 | git_hooks; agreement | read not observed | GAP (B1) |
| UB-3 | agreement | config rows | COVERED |
| UB-4 | git_hooks | missing tools | COVERED |
| UB-5 | agreement, property | four readers agree | COVERED |
| UB-6 | setup_hooks; agreement | no linked row without record | GAP (B5) |
| UB-7 | layout; setup_hooks | prompt clause untested | GAP (B5) |
| UB-8 | setup_hooks | exit 1; notes (B2) | COVERED |
| UB-9 | bypass_spellings | refused kept; command allowed | COVERED |
| UB-10 | setup_hooks, gate, install_mode_texts | `which` unfixed | GAP (B3) |
| UB-11 | gate; selftest | `which` unfixed (B2) | GAP (B3) |
| UB-12 | commands | config bytes; no config write | COVERED |

Verdict: NOT-READY (1 A, 5 B, 3 C, 0 D; 27 COVERED, 6 GAP)
