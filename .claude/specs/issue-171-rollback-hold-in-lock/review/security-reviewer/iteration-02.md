# Security review — design iteration 02, delta (issue #171)

## Iteration-01 findings

- C1 (`release_tag_key` raising in the readers): RESOLVED. D1 "Reading", D2 `lock_holds`, D4 step 5 and D7 "Nothing to
  compare" carry the edit. `framework_update_check._is_release_tag` tests `isinstance(value, str)` before it calls
  `release_tag_key`, so a non-string entry is refused without the `TypeError`. `read_record`, the precedent D2 cites,
  catches `(ValueError, RecursionError)`, and that also covers the plain `ValueError` `json.loads` raises for an
  over-long integer literal.
- C2 (unquoted `-z` paths in the refusal): RESOLVED. Step 7 decodes with `surrogateescape` and shows each path through
  `repr`, which is the rule in the `framework_installer/paths.py` docstring ("shown through ``repr``, so a control
  character or a lone surrogate in it cannot break a log line").
- C3 (lazy fetch in a partial clone): RESOLVED. The Residuals of both requirements.md and design.md carry it.

## New findings (delta: the `git reset --hard --quiet HEAD` restore)

### C4 — The restore rewrites a local edit `status` cannot see
Severity: C
Location: design.md § D4, the paragraph after step 10 ("so the reset discards only what the verb wrote"); requirements.md AC-3.3
Defect: The claim covers only what `status --porcelain --untracked-files=normal` shows. A disposable probe on git
2.53.0.windows.2 reverted a merge with `git revert --no-commit --no-rerere-autoupdate -m 1 HEAD`. With
`update-index --assume-unchanged a.txt` and `a.txt` edited, `status` printed nothing and the revert kept the edit, but
`git reset --hard --quiet HEAD` put `a.txt` back to its committed text. With `--skip-worktree` the edit was kept. The
merge in a second probe deleted `gen.txt` and ignored it, and an ignored `gen.txt` held local text. The revert
overwrote that file and the reset deleted it. So when a hook refuses the commit, AC-3.3's "as they were" fails for
these two states. The probe also confirmed that the reset removes `REVERT_HEAD` and that `revert` accepts
`--no-rerere-autoupdate` (exit 0). This is C, not B, and it has no security impact. The loss is to the operator's own
uncommitted data. The framework sets neither bit: the only `update-index` uses in the repository are `--chmod`. The
git manual says using these bits to keep local changes "does not work as expected"
(`docs/reports/no-commit-install-research-2026-12-19.md`, git-update-index row), so any `reset --hard` or checkout
loses such an edit. Refusing such entries in step 6 would add a guard, so that goes to Residuals.
Proposed-edit:
- D4: replace "so the reset discards only what the verb wrote" with "so the reset discards only what the verb wrote,
  with two exceptions that `status` does not show: a local edit to an entry marked `assume-unchanged`, which the reset
  rewrites, and an ignored file at a path the revert re-creates, which the revert overwrites and the reset deletes".
- design.md § Residuals: add "AC-3.3's restore does not keep a local edit to an `assume-unchanged` entry, or an
  ignored file at a path the revert re-creates (git-update-index: the bits do not protect local changes). Refusing
  them in D4 step 6 is outside this change."

Nothing else in the delta crosses a trust boundary. The shared `LOCK_PATH`, the move of `checked_project_git`, the
`IsolatedGit.read_objects`/`resolve_commit`/`is_ancestor` refactor, the shared `trunk_holds` helper, the `update.mode`
condition of AC-2.1 and the D8 `skip` sentence all keep the isolation prefix and the stdin-only object names (cache
calls still add `global_options()`, `git.IsolatedGit` argv). They add no input, credential or grant.

Counts: 0 A, 0 B, 1 C, 0 D

CLEAN
