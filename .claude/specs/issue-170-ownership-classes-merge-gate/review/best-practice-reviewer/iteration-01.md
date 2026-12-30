# Best-practice review — design, iteration 01 (issue #170)

Sources are the vendors' official web pages, fetched 2026-12-29. No MCP documentation server covers git, Claude Code
or Kiro.

### A1 — D8 reads only `<path>.bak`, but Kiro numbers every backup after the first
Severity: A
Location: design.md § D8 (and requirements.md § Glossary "Kiro backup", which D8 restates)
Defect: D8 compares the recorded digest with `<path>.bak` alone. Kiro documents that when a backup already exists, a
rewrite writes a numbered one, so from the second rewrite on `<path>.bak` holds an older release's original, not the
file Kiro has just rewritten.
Source: https://kiro.dev/docs/cli/v3/upgrade-agent/ — "If a backup file already exists, numbered suffixes are used
(.bak.1, .bak.2, etc.)"; "a V3 session upgrades pending V2-format agents when it starts"; launch migration "now runs
whenever the setting is unset". D8 restores the V2 content and never deletes the backup, so the next V3 launch
rewrites the restored file again and backs it up to `<path>.bak.1`.
Material-because: wrong-behaviour. From the second update on, a descriptor that only Kiro rewrote is compared with a
stale backup. Whenever a release has changed the descriptor, the file falls to AC-6.2 (`changed since install`, the
conflict AC-6.1 exists to remove). And a stale backup that equals the recorded digest plans `replace` over a file that
Kiro did not rewrite.
Proposed-edit: in D8, replace "reads the Kiro backup `<path>.bak` (https://kiro.dev/docs/cli/v3/upgrade-agent/: "Each
original file is copied to `<filename>.json.bak` as a backup")" with "reads the newest Kiro backup: the
highest-numbered `<path>.bak.<n>` when one exists, else `<path>.bak`
(https://kiro.dev/docs/cli/v3/upgrade-agent/: "If a backup file already exists, numbered suffixes are used (.bak.1,
.bak.2, etc.)")". Restate the requirements glossary entry "Kiro backup" the same way. In § Testing Strategy,
`test_apply_restores_a_kiro_rewrite` gains the case of a stale `<path>.bak` beside a matching `<path>.bak.1`.

### C1 — the backup reaches the update worktree only when it is committed
Severity: C
Location: design.md § D8; § D15 step 4
Defect: `plan` and `apply` run in a fresh `framework-update-*` worktree. The project's own `prompts/update.txt` says "A
linked worktree holds only tracked files", so a `.json.bak` that Kiro left untracked beside the tracked descriptor is
absent where D8 looks. D15 commits the backup, so the end-to-end check never exercises the uncommitted case. The
fallback is AC-6.2's safe `changed since install`.
Proposed-edit: append to D8: "The backup is read in the update worktree, which holds only tracked files. A project
that has not committed the backup gets AC-6.2's `changed since install` for the descriptor (UB-7)."

### C2 — the reftable branch call reads a git error as a detached HEAD
Severity: C
Location: design.md § D12 "The branch"
Defect: `lib._git` returns None for every non-zero exit (`hooklib._git`: `completed.stdout if completed.returncode ==
0 else None`), and also for a git that cannot start or times out. D12 reads None as a detached HEAD, which AC-8.3
refuses. git-symbolic-ref keeps the two cases apart: "status 1 if the requested name is not a symbolic ref" and "128
if another error occurs" (https://git-scm.com/docs/git-symbolic-ref). So a reftable worktree whose git call fails is
refused. That contradicts D12's "A `HEAD` the gate cannot read allows the call" and § Security Considerations "fails
open on every read it cannot make".
Proposed-edit: in D12, replace "asks `lib._git(["symbolic-ref", "--quiet", "--short", "HEAD"], root)`, as
`gate_merge_steward` calls `lib._git`, and `None` is a detached HEAD" with "runs `git symbolic-ref --quiet --short
HEAD` in `root` with a fixed argv and reads its exit status. Exit 0 names the branch, exit 1 is a detached HEAD
(git-symbolic-ref, `--quiet`), and any other status, or a git that cannot start or finish, is a `HEAD` the gate cannot
read".

## Checked without finding

- git merge-file (https://git-scm.com/docs/git-merge-file): the order `<current> <base> <other>`; `-p` "Send results
  to standard output instead of overwriting <current>"; `-q` "do not warn about conflicts". D6 treats every status
  outside 0 to 127 as an error, which covers "negative on error". `--diff3` and `merge.conflictStyle` shape only the
  conflict output, which D6 discards. With all three inputs normalised to LF, line endings are no change on Windows.
- Claude Code hooks (https://code.claude.com/docs/en/hooks): a matcher of "Only letters, digits, `_`, `-`, spaces,
  `,`, and `|`" is an "Exact string, or list of exact strings". PreToolUse exit 2 "Blocks the tool call", and the
  block's message "is your hook's stderr". Write and Edit carry `tool_input.file_path`. MultiEdit no longer appears in
  the tools reference (https://code.claude.com/docs/en/tools-reference); naming it in an exact-name list does no harm.
- Kiro 2.x (https://kiro.dev/docs/cli/2x-reference/): "Exit code 2: (preToolUse only) Block tool execution. STDERR
  is returned to the agent." The matcher takes "exact names, aliases, and supported wildcard patterns". `fs_write`,
  `fsWrite` and `write` are one tool (https://kiro.dev/docs/cli/v3/migration-guide/). `fs_write` has
  `"required": ["command", "path"]` (aws/amazon-q-developer-cli `tool_index.json`).
- git worktree (https://git-scm.com/docs/git-worktree): the settings are "made in a `.git` file located at the top
  directory of the linked worktree", and "`HEAD`, which is different for each worktree". `_git_dir_noexec` resolves a
  relative `gitdir:` against the worktree root, so a worktree linked with `worktree.useRelativePaths` works. A
  detached HEAD is a bare object name (https://git-scm.com/docs/gitrepository-layout). A reftable `HEAD` is "a regular
  file containing `ref: refs/heads/.invalid`" (https://git-scm.com/docs/reftable). Linked worktrees carry "the same
  stub at `.git/worktrees/<wt>/HEAD`" (github.com/anthropics/claude-code/issues/64858), so D12's stub check covers
  them too.

Verdict: NOT-READY (A+B = 1)
NOT-CLEAN (1 A, 0 B)
