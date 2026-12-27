# Security review — issue #168 installer engine — iteration 01

Lane: security-reviewer. Whole-artefact pass over requirements.md, design.md, decision-log.md, R1, R2; code read by
symbol: `framework_update_check.url_refusals`, `strip_user_information`, `listing_env`, `common_git_dir`,
`framework_settings.GIT_LOCAL_ENV`, `isolated_git_env`, `write_atomically`, `framework_update_issue.release_notes`,
`.github/workflows/ci.yml`.

Checked and found sound, no finding: argv-only `subprocess.run` with no shell; `<tag>` reaches argv only after
`release_tag_key`; `url_refusals` refuses the option-like start, the `::` transport form (`ext::`, `fd::`) and http(s)/
ftp(s) user information before any git call, for `--source` and the setting alike; the lock holds no URL and the engine
never prints the source; `credential.helper=` given on the command line is read after system and global config, so it
clears every helper, URL-scoped ones included; `GIT_TERMINAL_PROMPT=0` in the child mapping covers a git older than the
`credential.interactive` key; cache calls use `--git-dir=<cache>`, so the project's `.git/config` (for example an
`actions/checkout` `extraheader`) is never read by a fetch; `core.hooksPath` at an empty directory fails safe if that
directory is removed; the tag refspec has no `+`; mode `120000`/`160000` refused before any write; batch names on stdin
only after `checked_path` refused LF/CR/control characters; the new `e2e` job inherits `permissions: contents: read`,
uses `persist-credentials: false` and receives no secret; the report job's added `${{ needs.e2e.result }}` takes only
GitHub's fixed result values. The release itself is trusted code (signature checks are out of scope by the operator's
decision) and its installed hooks and scripts run in CI and in sessions anyway, so the path rules below are
defence-in-depth, which is why neither finding is graded above C.

### C1 — `checked_path` does not refuse the names Windows reads as `.git`
Severity: C
Location: design.md § Security Considerations, "Paths from tree listings"
Defect: The rule refuses "a `.git` component in any case", but NTFS also reads `.git.`, `.git ` (trailing periods or
spaces) and, where 8.3 names are on, `git~1` as `.git` (git `path.c` `is_ntfs_dotgit`: "file names that end in spaces
or periods are automatically trimmed. Therefore, `.git . . ./` is a valid way to refer to `.git/`"). git's own guard,
`core.protectNTFS`, applies only to checkout (git-config: "do not allow checkout of paths that would cause problems with
the NTFS filesystem"), and the engine never checks out, so `checked_path` is the only guard. D5 constrains a `shared`
target only to lie outside `.claude/` and `.kiro/`, so a release layout row targeting `.git./config` passes, and on the
Windows runner `install` (run in the main checkout, where `.git` is a directory) would replace the project's
`.git/config`: a config or hook injection that no diff shows. The same names also break AC-3.5's Windows/POSIX parity.
Proposed-edit: replace "- a `.git` component in any case." with "- a component that is `.git` in any case, also with
trailing spaces or periods, or the short name `git~1` (git `path.c` `is_ntfs_dotgit`), and any component that ends in
a space or a period."

### C2 — Paths read from the lock are not put through `checked_path` or `target_on_disk`
Severity: C
Location: design.md § Lock and checksum file (`read_lock` refusals); § Security Considerations, "Paths from tree
listings" and "What is written"
Defect: `checked_path` is applied only to release paths (`read_release` step 2), and `read_lock`'s refusals list none
for its own paths, yet the lock is a committed file a pull request can change. `make_plan` takes `remove` paths from
the lock alone, so `apply` would delete a locked path such as `../../../CLAUDE.md` (the main checkout's file, seen from a
`.claude/worktrees/<name>` worktree) whose recorded digest matches; `verify --offline` in pull-request CI would read
any path the lock names, absolute or through a tracked symlink, and report its match state. The design's claim "so a
write never leaves the root" covers writes, not the deletes and reads that come from the lock. Exploiting it needs a
lock edit that passes review and merges, and a known digest, so the impact is small.
Proposed-edit: in § Lock and checksum file, add to the `read_lock` refusal list "- a `files` key, its source path or a
`left_to_merge` path that `checked_path` refuses;" and in "Paths from tree listings" replace "It checks each source
path and each install path." with "It checks each source path and each install path, from the release and from the
lock." and "so a write never leaves the root" with "so no write, delete or read of a framework file leaves the root".

CLEAN
