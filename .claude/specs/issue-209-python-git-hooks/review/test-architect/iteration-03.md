# Test architect — design review, iteration 03 (delta 95e4337..58c87bd, issue 209)

Iteration-02 items: B1 (R2-B1) is resolved. With the ceiling at `tmp_path.parent`, git examines `tmp_path` and stops:
the ceiling is now a proper ancestor, which `longest_ancestor_length` counts (t0060 `ancestor /foo/bar /foo 4`).
`hooklib._git` and `LocalGit` both pass `GIT_CEILING_DIRECTORIES` through, so the gate rows and their child see the same
ceiling. C1 (R2-C4) and D1 (R2-D1) are resolved. The UB-11 GAP is closed.

The other changes contradict no row that passed:
- AC-2.1 now requires the working tree to hold `.githooks`, and AC-5.2's clone B holds it, because clone A commits it.
- The no-`.githooks` gate row moved from AC-2.2 to UB-8 with its oracle intact.
- `resolves` is now False without the directory, so every AC-2.3, AC-1.3 and UB-6 row needs `.githooks` present. Each
  row already names that work tree's own `.githooks`.
- The AC-4.3 precondition (no `local` entry) makes its step-3 check falsifiable on a fixture installed by the new engine.
- The UB-2 oracle now fails on any `OSError` from the write.

### C1 — `session_start`'s new not-top-level branch has no row of its own
Severity: C
This revision adds the step-1 branch of `session_start`: status 3 when the top level is not `cwd` (R2-C2). In every gate
row, the gate's own step 1 returns before the child starts, so no row fails when that branch is missing. Add to the
UB-11 subdirectory row: "`session_start(cwd=<that subdirectory>)` returns 3, and the enclosing `<common>/config`
bytes are unchanged."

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
| AC-2.2 | gate | lock and worktree rows: command plus cause; bytes and listing kept | COVERED |
| AC-2.3 | gate | six spellings: empty output; config bytes kept | COVERED |
| AC-3.1 | git_hooks, texts | bytes equal, first line, 3.9 parse, stdlib only, shared row | COVERED |
| AC-3.2 | setup_hooks, texts | stdlib only, shared row | COVERED |
| AC-3.3 | texts | no `sh`/`bash` source for the hook or setup rows | COVERED |
| AC-3.4 | gate | first line equals the constant; the gate looks up that name only | COVERED |
| AC-3.5 | gate | None or `WindowsApps` gives the message | COVERED |
| AC-3.6 | gate | usable path gives no interpreter line | COVERED |
| AC-4.1 | texts; CI verdict | no bash file, template or row; `installer-e2e` on both runners | COVERED |
| AC-4.2 | texts | only the obsolete-file sentence; test dirs excluded | COVERED |
| AC-4.3 | commands | local value unset first; step-3 command gives `local .githooks`; `apply` leaves the bytes and no `setup-hooks.sh` | COVERED |
| AC-5.1 | e2e | both stage calls per clone; no foreign marker (absolute path); remote equals HEAD | COVERED |
| AC-5.2 | e2e | clone B's dispatcher prints the repaired line naming `global` | COVERED |
| AC-5.3 | e2e | literal argv lists; global value listed before each judged command | COVERED |
| UB-1 | git_hooks | recorded call; `.exe` first, `bin` second | COVERED |
| UB-2 | git_hooks | `OSError` on a write beyond the pipe buffer fails the row; mypy failure; marker rows | COVERED |
| UB-3 | agreement | work-tree config, else the root's | COVERED |
| UB-4 | git_hooks | missing tools give the exits and the warning | COVERED |
| UB-5 | agreement, property | the hooks agree with the readers or exit 1 naming the record | COVERED |
| UB-6 | setup_hooks; git_hooks | local `.githooks`; linked worktree with no record uses the main venv | COVERED |
| UB-7 | layout; setup_hooks; texts | `executable` row; POSIX bits; `--chmod=+x` in Part 2.2 | COVERED |
| UB-8 | setup_hooks; gate | no `.githooks`: exit 1 with the path, and the gate prints command and path with bytes and listing kept; notes under their conditions | COVERED |
| UB-9 | bypass_spellings | refused spellings kept; the setup command allowed | COVERED |
| UB-10 | setup_hooks, gate, install_mode_texts | no-commit with `which` None: nothing written, empty output, Rule 8 row | COVERED |
| UB-11 | gate; selftest | outside git (ceiling at `tmp_path.parent`) and subdirectory (enclosing value unset, bytes kept): empty output | COVERED |
| UB-12 | commands | config bytes kept; no `config` write recorded | COVERED |

Verdict: TEST-READY (0 A, 0 B, 1 C, 0 D; 33 COVERED, 0 GAP)
