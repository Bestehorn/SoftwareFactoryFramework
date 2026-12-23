NOT-READY

# DevOps / IaC review, issue #91 design, iteration 2 (delta)

### B1 — The SR-A1 fix keeps out only the template copy: Part 5.3's `set` and "## Delivery" item 2 still write `config/framework.json` in the update worktree before `migrate` has both old files
Severity: B
Location: design.md § D8, `prompts/update.txt` item 1 and the paragraph after item 2 ("Item 2's file is `config/framework.json`"); § D8 setup table, row Part 5.3; requirements.md § AC-5.12
Defect: Item 1 says "step 5 copies no `config/framework.json` from the template and stubs no `credentials/gitlab-pat.txt`". It then copies the main checkout's `config/gitlab.json` into the worktree only after step 5 ("Next"). But step 5 also applies the changed Part 5.3 row ("set `gitlab.hostname` and `gitlab.project_id` with `set`") and "## Delivery" item 2 ("Item 2's file is `config/framework.json`"). Two paths lose the GitLab project keys:
- (a) On a GitLab worktree without `config/delivery.json`, no old file is present yet, so AC-3.5 does not fire and `set` creates the project file (D5 "With no file at all, `set` creates the project file").
- (b) With `config/delivery.json` present, `set` is refused with "run python scripts/framework_settings.py migrate first". Following that message runs `migrate` before the copy, which writes a delivery-only project file.

On both paths the later `migrate` keeps the existing project file (D8 step 3). The old `config/gitlab.json` "answer[s] nothing" beside it (D8 step 4), so the invariant passes and the copy is deleted. The committed file then lacks `gitlab.hostname`, `gitlab.project_id` or a customised `gitlab.in_progress_label`. Step 9's `migrate` then passes the same invariant and deletes this machine's `config/gitlab.json`, its only copy of those values.
Evidence: design.md § D5 "`set` beside an old file" (the check is relative to `Path.cwd()`, the worktree); § D8 `migrate` steps 3 and 4; § D8 update item 1 sentence order ("installed by step 5 ... Next, the main checkout's gitignored `config/gitlab.json` ... is copied"); `prompts/update.txt` step 5 ("Apply the setup prompt with the delta as your worklist").
Material-because: AC-5.12 ("Where an old file exists, the update SHALL write no `config/framework.json` and no token file before `migrate` runs"). Path (a) breaks it as written, and both paths are data-loss of the gitignored GitLab project keys.
Proposed-edit: in D8 update item 1, replace the sentences from "In the update worktree" through "Then `python scripts/framework_settings.py migrate` runs." with:
"In the update worktree, before step 5 writes any file, the main checkout's gitignored `config/gitlab.json`, when there is one, is copied into the worktree, where it is gitignored too. A linked worktree holds only tracked files, so without the copy `migrate` would lose the GitLab project keys. Step 5 installs the accessor and its readers like any asset: the hooks, `scripts/framework_settings.py`, the installed wrappers and `scripts/merge_steward.py`. Where the worktree then holds `config/delivery.json` or `config/gitlab.json`, nothing writes `config/framework.json` or `credentials/gitlab-pat.txt` until `python scripts/framework_settings.py migrate` has run: no template copy, no Part 5.3 stub or `set`, and no "## Delivery" item 2 file. `migrate` writes them. The keys that Part 5.3 and "## Delivery" item 2 name are then written with `set`."
In the rebase sentence, replace "repeat this item's copy and `migrate`" with "repeat this item's copy, `migrate` and the `set` commands that followed it". Replace "Item 2's file is `config/framework.json`, with" with "Item 2 writes its keys into `config/framework.json` with `set`, after `migrate` where an old file exists:". In § Correctness Properties AC-5.12, replace "says that step 5 copies no `config/framework.json` from the template where an old file exists" with "says that the copy of `config/gitlab.json` comes before step 5 and that nothing writes `config/framework.json` before `migrate` where an old file exists".

### C1 — The `IDENTITY` options are stated for the unit module only, not for the E2E module that pushes `main` and `develop`
Severity: C
Location: design.md § Testing Strategy, the "Git fixtures" sub-bullet (it sits under `test_framework_settings.py`); § End-to-end check
Defect: `test_framework_settings_e2e.py` commits and pushes in both tests. Its bullet names no git options. On a CI runner with no git identity and no `init.defaultBranch`, its commits and its `main` push fail, while they pass on a developer machine. T1 ("The git fixtures ... as design § Testing Strategy states") covers both modules only indirectly.
Proposed-edit: E2E bullet, append: "Its git calls use the same `IDENTITY` options and `git init -b main` / `git init --bare -b main` fixtures as `test_framework_settings.py`."

## Iteration-1 C/D items

- C1 (where a hook's silent fallback shows): applied in § Operability "Diagnostics", with the residual line in § Residuals.
- C2 (machine file before token file): applied in D8 `migrate` step 5.
- C3 (rollback values; the revert lands through the steward): applied in § Operability "Rollback".
- C4 (update PR against a trunk change to `config/delivery.json`): applied at the end of D8 update item 1. B1's edit adds the re-run `set` commands.
- C5 (`IDENTITY` whole, `-b main`): applied for `test_framework_settings.py`. The E2E module is not named (C1 above).
- C6 (T11 toolchain diff paths): applied.
- D1 (second site in the GitLab CI template): applied in D9 "CI templates".

## Delta checked, no finding

- Step 9 `migrate` in the main checkout: between the fast-forward and `migrate`, the GitLab wrapper still resolves through the committed `gitlab.*` keys and the old `config/gitlab.json` token (D7). The C2 order keeps the token type stable for live sessions.
- The token file `migrate` writes in the worktree is gitignored. `git worktree remove` leaves ignored files out of its cleanliness check, so the file goes away with the directory.
- Setup Part 5.3: the accessor is copied whether or not a wrapper is installed. On a fresh project, Part 5.3's `set` creates `config/framework.json`, and Part 7.1's template copy is then merged into it under setup Rule 1 ("When it would change an existing value, KEEP the existing value"), so nothing is overwritten.
- CI templates: the steward and deploy jobs check out the whole default branch (`github-deploy.yml.template` "Check out the default branch") and pass the token with `--token-stdin` / `--token-file`, so `scripts/framework_settings.py` is present and `gitlab_token` is never reached in CI.
- E2E AC-9.2 with `upstream` as the only remote: `Steward.fetch` fetches `self.s.remote` into `refs/remotes/<remote>/<trunk>`, and `deploy_guard` returns `EXIT_REFUSED` (4) for an ancestor. Both run offline against the local bare repository.
- `test/test_gitlab_wrapper_contract.py` and `test/test_gitlab_api_call_properties.py` write their project through `fixtures.write_config`, so their token lands in the token file and no `git check-ignore` decides it. The TA-B4 class does not reach them.
- `test/test_toolchain_integrity.py` and `test_toolchain_manifest.py` judge the pinned release, not the working tree, so the new product files do not fail them before promotion.

NOT-CLEAN (0 A, 1 B)
