# Test review — issue #174 design, iteration 02 (delta a5a72e9..e53e94d)

## Iteration-01 findings

| ID | Resolved | Mutation the revised text now catches |
|---|---|---|
| A1 | yes for the spec file; the ledger file needs B2 | a bind that drops the clone's `/.claude` exclude line: `stray.md` reaches `target-origin.git` |
| B1 | yes | deletes before `write_root_record`: the moved files are gone when the replaced writer raises |
| B2 | yes | a top-of-checkout test accepting a subdirectory; an ignore check of `credentials/` only |
| B3 | yes | Rule 9 without the non-private stop, binding a companion its forge does not report private, cloning after the bind |
| B4 | yes | a bind that rewrites or truncates the exclude file |
| B5 | yes | Rule 8 reworded (`RULE_8_TEXT`); a resolver on `hooklib.framework_root(project_dir)`, whose `CLAUDE` default reads the record under Kiro |
| B6 | yes | a `--force` push after the aborted merge: the origin's branch is no longer the teammate's commit |

### B1 — The scripts' own commits take the host's identity, signing and hooks
Severity: B
Location: design.md § Testing strategy, opening paragraph and the move row's failed-commit clause; § End-to-end check
Defect: The identity options reach only the test's own git calls, while the bind's and `companion commit`'s commit and
merge run under `isolated_git_env()`, which keeps the host's configuration (and `child_environment()` drops every
`GIT_` variable), so no companion checkout has a committer, `commit.gpgSign false` or a fixed `core.hooksPath`, and
the new `pre-commit`-hook clause fails on the identity before its hook runs.
Material-because: AC-6.1 and the move and commit rows (AC-1.2, AC-2.3, AC-3.1, AC-4.1, AC-5.1, UB-4) fail on
`ubuntu-latest` and `windows-latest`, which have no global identity (`test/forge/ephemeral.py` `COMMIT_IDENTITY`, "a
runner has no global one"; `.github/workflows/ci.yml` sets none; #95 test-architect iteration-01 B2).
Proposed-edit: append to the opening paragraph "Each companion checkout a test or the end-to-end check makes gets, by
`git config` in that checkout, `user.name`, `user.email`, `commit.gpgSign false` and `core.hooksPath` naming an empty
directory (for the failed-commit clause, the directory of its refusing `pre-commit` hook), as
`test_framework_update_issue.py` `World.configure_identity` does (#95 design D9): the scripts' git keeps the host's
configuration."

### B2 — Step 2 excludes no work product that step 6 writes
Severity: B
Location: design.md § End-to-end check, steps 2 and 6; AC-3.3
Defect: Step 2 runs `exclude` "as `e2e_install_mode.py` does", whose `EXCLUDE_ENTRIES` are `/.claude` and the placed
scripts, and `memory_compile.py` writes no entry, so step 6's `docs/findings-ledger.md` is untracked and not ignored:
`git add -A` commits it and the assertion fails a correct implementation, while dropping that file restores A1.
Material-because: AC-3.3, which AC-6.1 requires asserted, is contradicted by its own check's setup.
Proposed-edit: step 2 reads "`set --mode no-commit`, `exclude` with Rule 8's entry for every path this step writes
(`/.claude`, each placed script, `/config/framework.json`, `/docs/forLLMConsumption.md`, `/docs/lessons-learned.md`,
`/docs/findings-ledger.md`, `/credentials`), the copies of …".

### B3 — No row runs the bind with its own record present
Severity: B
Location: design.md § Testing strategy, the move row and the `test_companion_texts.py` row; D6 step 1, "Order and
recovery"; D10 "The bind"; § Error handling, the D6 step 7 row
Defect: The revision has setup run the bind again when `companion show` exits 0 after a failed bind, and names that
re-run as what deletes the files left, but every bind row starts with no record, so a step 1 refusing a record that
names the same checkout, and a Rule 9 without the re-run sentence, pass every row.
Material-because: AC-5.1 ("absent from the target's working trees") on the recovery path D10 now takes: the files a
failed step 7 leaves stay in the target.
Proposed-edit: add to the move row "after a completed bind, a moved work product put back in the target with its
bytes (the state a failed step 7 leaves) → a second bind exits 0, deletes it, makes no commit, the record unchanged";
add to the texts row "the bind run once more where `companion show` exits 0 after it failed".

### C1 — The staged-path clause asserts only git's own outcome
Severity: C
Location: design.md § Testing strategy, commit row
Defect: git's pre-merge refusal never writes `MERGE_HEAD`, so "no `MERGE_HEAD`" also holds for a clean-up with
`git reset --merge`, which resets a staged path's index and working tree to `HEAD` (git-scm.com/docs/git-reset,
DISCUSSION) and which DL-016's "not aborted" rules out.
Proposed-edit: "a staged path outside the commit with a teammate's push to merge → exit 3, commit kept, no
`MERGE_HEAD`, that path still staged with its bytes".

### C2 — The ignore refusals need the machine files in the target
Severity: C
Location: design.md § Testing strategy, bind refusals row; D6 step 2
Defect: D6 step 2 now judges each machine file of the plan by its own path, so the `credentials/x` and
`config/framework.local.json` cases refuse only when the target holds that file.
Proposed-edit: "a `.gitignore` that does not ignore `credentials/x`, one that does not ignore
`config/framework.local.json` (the target holding both)".

### C3 — Name how the `credentials` link is made
Severity: C
Location: design.md § Testing strategy, move row
Defect: A directory symlink needs a privilege or developer mode on Windows; the suite's precedent makes a junction.
Proposed-edit: "a `credentials` directory link (a junction on Windows, a symlink elsewhere, as
`test_framework_installer_project.py` makes one) → exit 1 naming it, nothing moved".

## Coverage

| Criterion | Tests | Mutation caught | Status |
|---|---|---|---|
| AC-1.1 | companion texts | non-private existing companion bound; no stop on a non-private answer | COVERED |
| AC-1.2 | move (record write raising), settings property, E2E 3 | deletes before the record | GAP (B1) |
| AC-1.3 | show, E2E 3 | record read from the worktree's git dir | COVERED |
| AC-1.4 | bind refusals | subdirectory accepted; one ignore reason dropped | COVERED |
| AC-2.1 | E2E 4 | writes landing in the target | GAP (B1) |
| AC-2.2 | texts, tdd and stop gates | project dir tried before the root | COVERED |
| AC-2.3 | commit, E2E 4 | commit without pathspec | GAP (B1) |
| AC-2.4 | E2E 8 | a file written in a target tree | GAP (B1) |
| AC-3.1 | commit, move, E2E 3, 4, 7 | force push; a failure exiting 0 | GAP (B1) |
| AC-3.2 | companion texts | bound branch or `code-merge-reviewer` missing | COVERED |
| AC-3.3 | E2E 6 | a bind dropping exclude lines | GAP (B1, B2) |
| AC-4.1 | commit, move, E2E 3, 4 | URL not stripped; record written after the commit | GAP (B1) |
| AC-4.2 | commit refusals, move | a refusal dropped | COVERED |
| AC-5.1 | move, E2E 3 | worktree spec not moved; the re-run refused | GAP (B1, B3) |
| AC-5.2 | move | partial move on conflict | COVERED |
| AC-6.1 | `e2e_companion.py`, `installer-e2e` Ubuntu and Windows | red at step 3 (exit 2) | GAP (B1, B2) |
| UB-1 | bind refusals | committed install bound | COVERED |
| UB-2 | show, companion texts, remote-sync texts | exit 0 unbound | COVERED |
| UB-3 | tdd and stop gates | order changed without a record | COVERED |
| UB-4 | install_mode suites, move (exclude file), E2E 6 | an exclude line removed by the bind | GAP (B1) |
| UB-5 | install_mode texts, `RULE_8_TEXT`, gate rows (Kiro) | Rule 8 reworded; the record read under Kiro | COVERED |

Counts: 0 A, 3 B, 3 C, 0 D. COVERED 11, GAP 10.

Verdict: NOT-READY
