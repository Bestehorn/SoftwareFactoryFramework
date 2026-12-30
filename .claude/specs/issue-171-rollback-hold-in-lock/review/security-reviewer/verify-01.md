# Security review — VERIFY pass 01 (issue #171, implemented diff)

Scope: `git diff origin/main...HEAD -- src clients docs test` at `a84c885`. Lens: argument injection into git calls,
path handling, lock JSON read from history, logged and issue text, and the restore after a failed revert.

## Checked, no finding

- **`--merge` and every git argv.** `RollbackCommand.checked_merge` checks the value against `MERGE_ID_RE`
  (`[0-9a-f]+`, fullmatch) before `read_lock` and before any git process. Later argvs carry `merge`, `parent` and
  `head` only as `IsolatedGit.resolve_commit` returns them, and that function returns nothing `COMMIT_ID_RE` does not
  fully match. This covers `revert_merge`, `is_ancestor`, `restore_arguments` (`reset --hard --quiet <head> --`),
  `add -- <LOCK_FILES>` and `commit -m <subject> -m <body>`. The subject and body are each one argv element. Their
  tag comes through `recorded_release`, then `is_release_tag`, then `RELEASE_TAG_RE.fullmatch`, so it carries no
  option, line feed or control character. `test_rollback_refusals_leave_the_tree` covers the upper-case and `HEAD`
  values without starting git.
- **Object names.** `update_merge` and `VerifyCommand.previous_release` pass their names (full ids or `HEAD^1` plus a
  constant path) to `read_objects`. The names go on the standard input of `cat-file --batch` behind `_name_bytes`,
  never into argv, and `parse_batch` reads the answers by position and size.
- **Lock JSON from history.** `recorded_release` catches `ValueError` (decode, JSON, integer digits) and
  `RecursionError`, and returns None for a non-object or a member that is no tag. `lock_from_bytes` goes through
  `_document`, which catches the same errors, then `_check_format`, then `_lock_of`. That runs `_holds`, then
  `_lock_problems`: `is_release_tag` on each hold and `checked_path` on each path. `parent_lock` also checks the
  first parent's tag. `framework_update_check.lock_holds`, which the check and `file` use, has the same guards and is
  tested with `deeply-nested-member`. If a tree object sits at the lock path, its bytes fail these parses.
- **Paths.** Both lock writes are checked by `target_on_disk` before the revert, then again inside
  `FileWriter.write` after it. So a link that the revert re-creates is refused inside the `try`, and the restore
  runs. `write_atomically` replaces the target and never follows a link. If `config` were a symlink in the first
  parent's tree, `M^1:config/framework-lock.json` would not resolve, so that case is refused as having no lock before
  any write.
- **Logged and issue text.** Reasons that carry a path or a value from outside use `repr`: `MESSAGE_MERGE_NOT_HEX`,
  `MESSAGE_UNMERGED` (surrogateescape), and the `checksums` and `paths` reasons that `MESSAGE_PARENT_LOCK` wraps.
  Branch names in reasons are restricted by `check-ref-format`, and `BranchRule` has already accepted them. In
  `file_step`, a held tag writes `held_record` and `LINE_HELD` from the record's checked tag and returns before
  `make_forge`. So no wrapper is resolved, no credential is read and no forge text is written. No new log line
  carries a credential or the framework source. The client prompts send the PR through the wrapper.
- **Restore.** Inside `revert_and_commit`, every git failure is a `GitCallError`: `IsolatedGit.run` maps
  `TimeoutExpired` and `OSError` to it. Every write failure is an `InstallerError` (`write_atomically` raises
  `SettingsError`, which `FileWriter.write` re-raises as `InstallerError`; `_set_mode` raises `InstallerError`). So
  `restore` runs `reset --hard --quiet <H> --` on each of them. When that fails too, it raises a `GitCallError` that
  names both failures and the command, with `H` in full. The tree was clean under `--untracked-files=normal`
  beforehand, so the reset discards only the revert. The ignored-file and `assume-unchanged` exceptions are
  requirements Residuals. Tests: `test_rollback_conflict_restores` and `test_rollback_failure_after_revert_restores`
  (failing add, outlasting commit, refusing hook, failed restore).
- **Network and grants.** The verb does not push, fetch or name a remote. `test_rollback_moves_no_tag` covers UB-3.
  `previous_release` reads only the project's own git (AC-4.3), and `verify --offline` still never calls it (UB-6).

## Findings

### C1 — rollback logs the working tree lock's release tag without checking or escaping it
Severity: C
Location: `src/payload/scripts/framework_installer/commands.py` § `MESSAGE_OTHER_RELEASE`, `RollbackCommand.update_merge`
Defect: `read_lock` accepts any non-empty `release_tag`: `lock._text` checks only that, and `_lock_problems` does not
check it at all. `update_merge` puts that value into its refusal as `{locked}`, and `cli.report` logs the refusal. So
control characters or a line feed in `config/framework-lock.json` reach standard error unescaped. This contradicts
design § Security Considerations ("A tag reaches a line ... only after `release_tag_key` accepts it") and the `repr`
rule the other reasons follow.
Why C: anyone who can commit that lock can already run code through the project's hooks, and this verb's own
`git commit` runs those hooks. The gap gives no new reach.
Proposed-edit: in `MESSAGE_OTHER_RELEASE`, replace `records {{locked}}:` with `records {{locked!r}}:`. The refusal test
still passes, because `names_text` accepts a tag shown as it is or through `repr`.

## Residuals

- C2 — `RollbackCommand.revert_and_commit` restores only on `InstallerError`. An interrupt (`KeyboardInterrupt`)
  during the commit, which runs the hooks and may take up to `COMMIT_TIMEOUT_SECONDS`, leaves the revert staged with
  `REVERT_HEAD` and prints no restore command. AC-3.3 does not count an interrupt as a failure, and restoring on
  `BaseException` would add a guard. This is a findings-ledger row, not a change for this issue.

Counts: 0 A, 0 B, 2 C, 0 D. CLEAN (0 A, 0 B)

Verdict: READY
A+B = 0
