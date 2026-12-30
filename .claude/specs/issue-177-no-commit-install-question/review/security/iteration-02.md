# Security review — design iteration 02 (delta, a5e4ad0) — issue #177

## Prior findings

- B1 — RESOLVED. D8 item 16 now has an exit: a created file that its present entry cannot hide is deleted and listed
  under "Files preserved / merged". D4's last paragraph, Rule 8's Rule 1 row and Security Considerations say the same
  (DL-014). Deleting the file closes the `git add -A` path that B1 demonstrated.
- C1 — RESOLVED. The D3 `instructions` row names the replacement of an untracked `CLAUDE.local.md` and links it to
  the Part 8.1 merge.
- C2 — RESOLVED. D3 Refusals, `marker`: exactly three fields separated by single spaces, each matched whole with
  `re.fullmatch`, and the tag is matched by the imported `RELEASE_TAG_RE`.
- C3 — RESOLVED. D6: the staging directory is new, created with `tempfile.mkdtemp`, and writable only by the
  operator, outside the working tree and the git directory (DL-017). The Part 8.1 row's composed instructions file
  sits under `<staging>`, so it is private too.
- D1 — RESOLVED. Security Considerations names both `/credentials` and `credentials/*`.

## Delta checks

- DL-014 deletion scope. Item 16 limits the deletion to "a file setup created" (the report's `## Files created` for
  this run) that the check still lists once its entry is present. A tracked file can never qualify. Rule 8's
  **untracked only** branch writes no tracked path, and `marker` and `instructions` refuse a path that
  `git ls-files` lists. An operator's own untracked file that setup merged into is preserved/merged, not created, so
  it is never deleted. One gap remains: the check prints a directory where it should print the file, and a clone
  setting can make it print nothing (C1 below).
- DL-015 keeps `credentials/*` and the `.claude/` lines. DL-016's imports (`framework_update_check`, and through it
  `suite_semaphore`) do no work at import beyond their `sys.path` line. With DL-018's exclude-before-write order, a
  created file is never visible before its entry exists. DL-019 stops setup before any write when `get` fails. None
  of these adds a defect.

### C1 — Item 16's `git status --porcelain` lists a directory instead of the created file, and a clone setting can blind it
Severity: C
Location: design.md § D8 (checklist item 16)
Defect: Item 16 deletes "a file setup created that it still lists". Plain `git status --porcelain` prints an
untracked directory that holds no tracked file as one `dir/` line, so the listed path is not the created file. It can
be a directory that also holds the operator's own ignored files. Separately, a clone configured with
`status.showUntrackedFiles=no` gets no untracked lines at all, while `git add -A` still stages the re-included file,
so neither the check nor the deletion fires.
Evidence: I built a scratch repository (since deleted) with a tracked `.gitignore` of `.vscode/*` and
`!.vscode/settings.json`, an operator file `.vscode/local.json`, `/.vscode/settings.json` appended to `info/exclude`,
and setup's `.vscode/settings.json` written.
- `git status --porcelain` printed `?? .vscode/`. With `--untracked-files=all` it printed
  `?? .vscode/settings.json`.
- Under `-c status.showUntrackedFiles=no`, `git status --porcelain` printed nothing, `--untracked-files=all` still
  printed `?? .vscode/settings.json`, and `git add -A --dry-run` printed `add '.vscode/settings.json'`.
- `prompts/setup-claude.txt`'s existing **Tree clean** check already runs `git status --porcelain` plus
  `--untracked-files=all`.
Proposed-edit: In D8 item 16, replace "`git status --porcelain` prints nothing" with
"`git status --porcelain --untracked-files=all` prints nothing (one line per file, whatever the clone's
`status.showUntrackedFiles`)". In AC-2.4's tokens for item 16, replace `git status --porcelain` with
`git status --porcelain --untracked-files=all`.

CLEAN
