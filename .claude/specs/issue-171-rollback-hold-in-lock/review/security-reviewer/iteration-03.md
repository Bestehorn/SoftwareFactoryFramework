# Security review — design iteration 03, delta (issue #171)

## Iteration-02 findings

- C4 (the restore rewrites a local edit `status` cannot see): RESOLVED. The D4 restore paragraph now names both
  exceptions: an `assume-unchanged` entry's local edit, which the reset rewrites, and an ignored file at a path the
  revert re-creates, which the revert overwrites and the reset deletes. It points to Residuals, and design.md
  § Residuals carries the line ("D4's restore does not keep a local edit to an `assume-unchanged` entry, or an ignored
  file at a path the revert re-creates ... refusing them in step 6 is out of scope"). The text matches the proposed
  edit.

## Delta review (fix sites only)

- **Restore to `H` with `--` (D4 step 4, the restore paragraph, § Data flow `rollback`).** `H` is the full id that
  `rev-parse --verify --quiet HEAD` prints at step 4, read through `IsolatedGit.resolve_commit` with
  `git.ISOLATION_PREFIX`. So the argument is git's hexadecimal output, never operator text, and git cannot read it
  as an option. The `--` ends the revision, so no path follows it. A disposable probe on git 2.53.0.windows.2 merged a
  side branch and ran `git revert --no-commit --no-rerere-autoupdate -m 1 HEAD`. `git reset --hard --quiet <H> --`
  exited 0, removed `REVERT_HEAD`, left `status --porcelain --untracked-files=normal` empty and kept `HEAD` at `H`.
  After a revert that was committed (`HEAD` moved, the post-commit-timeout case), the same reset exited 0 and returned
  `HEAD` to `H` with an empty status. This supports "a `reset` without a path deletes `REVERT_HEAD`" for the `--`
  form. The recovery command that the double-failure reason prints carries only `H`, so nothing in it comes from the
  operator or a document.
- **One guarded tag reading (D1 "Reading", D2 `lock_holds`, D4 step 5, D7 "Nothing to compare", § Components).**
  Today `release_tag_key` runs `RELEASE_TAG_RE.fullmatch`, which is linear with no nested quantifier, and then `int`.
  `_calendar_date` catches its own `ValueError`, so the only exception that escapes is the `ValueError` from `int`
  on a counter past the integer-string digit limit. The reading checks first that the value is a string, so the
  readers stop at it and no `TypeError` is possible. Every reader of tag text that the project commits now names
  that one reading: `lock_holds`, and through it `working_tree_holds` and `trunk_holds`; `read_lock`; `M`'s and the
  first parent's `release_tag` at D4 step 5; and `check_history`. This closes the per-site wording that C1 of
  iteration 01 left in four places.
- **Test-only deltas** (the project's own `core.autocrlf`, `user.*` and `commit.gpgSign` settings through
  `git config`, the `subprocess.run` stand-in that fails `add`/`reset`, and the missing `file://` source under
  `tmp_path`). These set the test project's own configuration only, never the host's. They add no credential, no
  remote and no grant.

None of the changed text adds an input, a credential, a grant or a trust boundary that iteration 02 did not already
review.

Counts: 0 A, 0 B, 0 C, 0 D

Verdict: CLEAN (0 A, 0 B)
