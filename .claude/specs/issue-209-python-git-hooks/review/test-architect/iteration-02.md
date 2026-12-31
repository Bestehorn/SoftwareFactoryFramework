# Test architect — design review, iteration 02 (delta 4563211..95e4337, issue 209)

Iteration-01 items: A1, B1, B3, B4, B5, C1 and C2 are resolved as proposed. B2 is resolved for the system and global
scopes, and its discovery half carries the new B1 below. C3 is a residual line.

### B1 — A ceiling at `tmp_path` does not stop discovery from `tmp_path` itself
Severity: B
Location: design.md § Testing Strategy, the isolation paragraph (new in this revision)
Defect: Git ignores a ceiling that equals the directory it starts in (git `t/t0060-path-utils.sh` `ancestor /foo /foo
-1`; `setup.c`: `if (ceil_offset < 0) ceil_offset = min_offset - 2`). So a row that runs git with `tmp_path` itself as
its directory still finds the enclosing work tree. The natural "outside git" rows do this: UB-11's gate row, and
`session_start` status 3 or `NotAWorkTreeError` in the setup step. On an agent host that work tree is the project,
because `gate_scoped_temp.py` sets `scoped = project / "tmp" / "os-temp"` and `tmp_path` lies under it. The gate row then
passes through step 1 ("names a directory other than `ctx.project_dir`") without testing the outside-git case.
Material-because: UB-11. The setup step's outside-git row gets the host clone's answer instead of status 3, so it is
red on a supported host. Where the host clone's value does not resolve, that row also writes the host clone's local
config.
Proposed-edit: in the isolation paragraph, replace "and sets `GIT_CEILING_DIRECTORIES` to `tmp_path`" with "and sets
`GIT_CEILING_DIRECTORIES` to the parent of `tmp_path`, so that discovery examines `tmp_path` and stops there (git
ignores a ceiling that equals its starting directory, t0060 `ancestor /foo /foo -1`)".

### C1 — UB-11's not-top-level row has no stated precondition and no write oracle
Severity: C
This revision extends UB-11 to a subdirectory of a work tree, where a write can happen. "The gate's output is empty"
fails a gate that lacks step 1 only when the enclosing value does not already resolve. Restate the row: "the enclosing
work tree's value is unset, and its `<common>/config` bytes are unchanged".

### D1 — The "Existing tests that change" list is split
Severity: D
A blank line after the `test_hook_interpreter.py` bullet breaks the list in two. Delete it.

## Coverage

| ID | Test | Oracle | Status |
|---|---|---|---|
| AC-1.1 | commands; e2e | listing ends `local .githooks`, exit 0; `config.lock` gives exit 1 naming the written paths | COVERED |
| AC-1.2 | commands | the same for `apply` in an update worktree | COVERED |
| AC-1.3 | setup_hooks, property | drawn foreign values: resolves, and each foreign value is still listed | COVERED |
| AC-1.4 | setup_hooks | worktree-scope value gives exit 1 naming the value and `worktree` | COVERED |
| AC-1.5 | texts | Part 2.3 names the command; runner named in 2.2/2.3; `_affirms` rule | COVERED |
| AC-1.6 | texts | step 3 names the staged command | COVERED |
| AC-2.1 | gate | unset, global and system rows: repaired line; listing ends `local .githooks` | COVERED |
| AC-2.2 | gate | lock, worktree and no-`.githooks` rows: command plus cause; bytes and listing kept | COVERED |
| AC-2.3 | gate | six spellings: empty output; config bytes kept | COVERED |
| AC-3.1 | git_hooks, texts | bytes equal, first line, 3.9 parse, stdlib only, shared row | COVERED |
| AC-3.2 | setup_hooks, texts | stdlib only, shared row | COVERED |
| AC-3.3 | texts | no `sh`/`bash` source for the hook or setup rows | COVERED |
| AC-3.4 | gate | first line equals the constant; the gate looks up that name only | COVERED |
| AC-3.5 | gate | None or `WindowsApps` gives the message | COVERED |
| AC-3.6 | gate | usable path gives no interpreter line | COVERED |
| AC-4.1 | texts; CI verdict | no bash file, template or row; `installer-e2e` on both runners | COVERED |
| AC-4.2 | texts | only the obsolete-file sentence; test dirs excluded | COVERED |
| AC-4.3 | commands | step-3 command, then the listing; `apply` leaves the bytes and no `setup-hooks.sh` | COVERED |
| AC-5.1 | e2e | both stage calls per clone; no foreign marker (absolute path); remote equals HEAD | COVERED |
| AC-5.2 | e2e | clone B's dispatcher prints the repaired line naming `global` | COVERED |
| AC-5.3 | e2e | literal argv lists; global value listed before each judged command | COVERED |
| UB-1 | git_hooks | recorded call; `.exe` first, `bin` second | COVERED |
| UB-2 | git_hooks | write through `Popen.stdin` beyond the pipe buffer; mypy failure; marker rows | COVERED |
| UB-3 | agreement | work-tree config, else the root's | COVERED |
| UB-4 | git_hooks | missing tools give the exits and the warning | COVERED |
| UB-5 | agreement, property | the hooks agree with the readers or exit 1 naming the record | COVERED |
| UB-6 | setup_hooks; git_hooks | local `.githooks`; linked worktree with no record uses the main venv | COVERED |
| UB-7 | layout; setup_hooks; texts | `executable` row; POSIX bits; `--chmod=+x` in Part 2.2 | COVERED |
| UB-8 | setup_hooks | no `.githooks` gives exit 1 with the path; notes under their conditions | COVERED |
| UB-9 | bypass_spellings | refused spellings kept; the setup command allowed | COVERED |
| UB-10 | setup_hooks, gate, install_mode_texts | no-commit with `which` None: nothing written, empty output, Rule 8 row | COVERED |
| UB-11 | gate; selftest | outside-git row not outside git under the stated isolation | GAP (B1) |
| UB-12 | commands | config bytes kept; no `config` write recorded | COVERED |

Verdict: NOT-READY (0 A, 1 B, 1 C, 1 D; 32 COVERED, 1 GAP)
