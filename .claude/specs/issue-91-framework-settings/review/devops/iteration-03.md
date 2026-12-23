READY

# DevOps / IaC review, issue #91 design, iteration 3 (delta)

## Iteration-2 B1 (update-order data loss): RESOLVED

The D8 update item 1 now copies the main checkout's `config/gitlab.json` "before step 5 writes any file". It then says: "Where the worktree then holds `config/delivery.json` or `config/gitlab.json`, nothing writes `config/framework.json` or `credentials/gitlab-pat.txt` until ... `migrate` has run: no template copy, no Part 5.3 (Kiro: Part 6.2) stub or `set`, and no "## Delivery" item 2 file". "## Delivery" item 2 now "writes its keys into `config/framework.json` with `set`, after `migrate` where an old file exists". The AC-5.12 oracle in § Correctness Properties checks for both phrases. The tasks.md `update.txt` sub-bullet and `test_update_runs_migrate_in_the_worktree_and_the_main_checkout` name the same items.

- **(a) GitHub, with a tracked `config/delivery.json`.**
  - The main checkout has no `config/gitlab.json`, so the copy does nothing.
  - The worktree holds the tracked old file, so nothing writes the project file before `migrate`.
  - `migrate` step 1 accepts a file shaped like `templates/config/delivery.json.template`: every member is `_comment`, a delivery key or a `STEWARD_DEFAULTS` name.
  - Step 3 writes `{"delivery": ...}`. The empty `gitlab` namespace is left out, and nothing goes to the machine file or the token file. The invariant holds and the old file is deleted.
  - Step 9: the fast-forward deletes the tracked `config/delivery.json`, so `migrate` prints `nothing to migrate` and exits 0 (D8 step 7, AC-5.11).
- **(b) GitLab, without `config/delivery.json`.**
  - The copy puts `config/gitlab.json` into the worktree before any write. Any early project-key `set` is therefore refused by AC-3.5, and the item forbids one anyway.
  - `migrate` writes `{"gitlab": {hostname, project_id, in_progress_label}}`. It writes the machine file only when `token_type` is held, then the token file, and deletes the worktree copy.
  - Item 2's `set delivery.host ...` then writes into the existing project file, where AC-3.5 no longer applies.
  - The committed file now carries the GitLab project keys, so the iteration-2 loss is gone.
  - Step 9: after the fast-forward the project file exists, and the old file answers no project key (D8 step 4). `migrate` moves only the token and `token_type`, the machine file before the token file (step 5). The read-back of step 6 passes before the main checkout's `config/gitlab.json` is deleted.
  - Between the fast-forward and `migrate`, the wrapper reads `gitlab.*` from the committed file and the token from the old file (D7 token rule 2).
- **(c) GitLab, with both old files.** This runs as (b), with `delivery` taken from the tracked file. One `migrate` writes both namespaces and deletes both old files. The hook commit holds `config/framework.json` and the deletion of `config/delivery.json`. Step 9 runs as in (b), because the fast-forward has already removed `config/delivery.json`.
- **The rebase rule.**
  - `migrate` deleted the worktree copy, so "repeat this item's copy" copies again from the main checkout. That checkout still holds `config/gitlab.json`, because step 9 has not run yet.
  - The repeated `migrate` meets the token file and machine file from the first run. Step 3 keeps the token the file holds and the machine file's `token_type`. The D7 token-type layer is absent both before and after, because it applies only while the token file holds no token. So the invariant passes.
  - The repeated `set` commands restore what the removed `config/framework.json` held beyond the old files.
- **A later update on a machine that never migrated** (residual #92): the worktree holds the tracked `config/framework.json` and the copied `config/gitlab.json`. `migrate` keeps the project file and moves only the token and its type. The item covers this case without a further rule.

## New findings

### C1: "then written with `set`" is unconditional after `migrate`
Severity: C
Location: design.md § D8, `prompts/update.txt` `## Settings` item 1, the sentence "The keys that Part 5.3 and "## Delivery" item 2 name are then written with `set`."
Defect: The sentence has two gaps after `migrate`.
- On (a) and (c), `migrate` has already carried `delivery.merge`, `delivery.trunk` and the workflow keys, but item 2 still describes "`delivery.merge` and `delivery.verification` at their defaults".
- Item 1 holds back the Part 5.3 stub before `migrate` but does not name it after `migrate`, so the tracked `credentials/gitlab-pat.txt.template` has no stated write point.

Setup Rule 1 applies to every file the prompt touches: "When it would change an existing value, KEEP the existing value". It already keeps a carried `"merge": "steward"`, so this is a clarification, not a change in behaviour.
Proposed-edit: replace that sentence with "The rest of Part 5.3 (Kiro: Part 6.2) and "## Delivery" item 2 then applies under setup Rule 1: a stub only where its file is missing, and a `set` only for a key `migrate` did not carry."

## Delta checked, no finding

- **D5 step 3** (BP2-C7, BP2-C8): the temporary file is synced and closed before `os.replace`. A failed write removes the temporary file and raises a settings error that names the target. A failed `migrate` write therefore leaves the old files in place, because step 6 deletes only after the read-back.
- **D9 `merge_steward`**: `--config` now names a file shaped like `framework.json`. No CI template passes `--config`. Every mention of `config/delivery.json` in `templates/ci/` is a `#` comment line (grep: four hits), so the CI behaviour does not move.
- **SR2-B1**: the steward now refuses an ignored `delivery.steward` entry. On a trunk that has not migrated, a steward CI job therefore refuses a legacy `"steward": "x"` as it does today, instead of running on defaults.
- **The update PR in steward mode**: the train is built by the default branch's steward, which reads `config/delivery.json`. `github-merge-steward.yml.template` checks out `ref: ${{ github.event.repository.default_branch }}`, so the first tick after the landing runs the new steward against `config/framework.json`. No window reads a missing file.
- **DO2-C1** is applied: the E2E bullet names the `IDENTITY` options and the `-b main` fixtures.
- **Rollback**: § Operability "Rollback" has not changed since iteration 2.

CLEAN
