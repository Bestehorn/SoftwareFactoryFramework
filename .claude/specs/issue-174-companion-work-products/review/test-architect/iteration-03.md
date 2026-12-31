# Test review — issue #174 design, iteration 03 (delta e53e94d..15b34f5)

## Iteration-02 findings

| ID | Resolved | Mutation the revised text now catches |
|---|---|---|
| B1 | yes | a bind or commit that cannot commit on a runner without a global identity no longer fails a correct implementation: each companion checkout gets `user.name`, `user.email`, `commit.gpgSign false` (`src/payload/test/test_framework_update_issue.py` `World.configure_identity`) and `core.hooksPath` (as `UpdateProject.identity` sets it); the companion checkouts are the only ones the scripts commit or merge in |
| B2 | yes | a bind dropping the clone's exclude lines: step 6's stray spec and ledger reach `target-origin.git`; `__pycache__/` (DL-025, Rule 8 "such as `__pycache__/`") keeps step 8 clean after `scripts/__pycache__/` is written, and `install_mode._entry_problem` accepts the unanchored entry |
| B3 | yes | a step 1 that refuses a record naming the same checkout; Rule 9 without the re-run sentence |
| C1, C3 | applied | `git reset --merge` after the refused merge; `make_directory_link` exists and makes a junction on `win32` |
| C2 | applied, see B1 | dropping the fixed-path check (the "neither" case) |

### B1 — No row fails when the per-file ignore check is dropped
Severity: B
Location: design.md § Testing strategy, bind refusals row; D6 step 2; DL-027
Defect: Every `credentials` ignore case is now refused by the restored fixed `credentials/<name>` check as well, so an
implementation that checks only the fixed path passes every row, although under a `.gitignore` of `/credentials/*` and
`!/credentials/team-token.txt`, `git check-ignore -q credentials/x` exits 0 and `credentials/team-token.txt` exits 1
(measured on this host).
Material-because: AC-1.4 (credentials not ignored → the bind refuses, changing nothing): that bind copies the token into a
companion that does not ignore it (security), and DL-027's statement that the per-file check has a row is false.
Proposed-edit: append to the refusals row's ignore cases "one of `/credentials/*` and `!/credentials/team-token.txt`, the
target holding `credentials/team-token.txt`, refused naming that file".

### C1 — The merge-in-progress row passes without D7 step 3
Severity: C
Location: design.md § Testing strategy, commit row, "a merge in progress"; D7 steps 3 and 6
Defect: With step 3 removed, `companion commit --spec` writes `target.json`, step 6's `add` stages the spec into the
hand merge, and the commit dies with "fatal: cannot do a partial commit during a merge." (exit 128, measured), so the
call exits 1, commits nothing and leaves the resolution's bytes staged, and the spec stays staged under step 6's
`MERGE_HEAD` exception: the row's assertions all hold.
Proposed-edit: "a merge in progress, run with `--spec` and a changed spec (its staged resolution unchanged, no other
path staged, the spec's `target.json` unchanged, standard error naming the merge)".

### C2 — Step 7's teammate keeps the credentials file of stage 1
Severity: C
Location: design.md § End-to-end check, steps 2 and 7; Data flow item 4
Defect: Step 2's stage 1 includes `credentials/github-pat.txt` (now excluded as `/credentials`), a machine file and not a
work product, so "stage 1 in `target-b` without the work products" keeps it, and a correct bind moves it into the fresh
`target-b-companion` (D6 step 3 "Machine files … moved"; D5 `moved <path>`), against "nothing moved".
Proposed-edit: step 7 "stage 1 in `target-b` without the work products and without `credentials/`".

### C3 — The deny rule's new order is not asserted
Severity: C
Location: design.md § Testing strategy, `test/test_companion_texts.py` row; D10 "The bind"
Defect: The revision writes `Read(//<checkout>/credentials/**)` before the bind and `additionalDirectories` after it
(SEC-C1), but the row asserts only that both texts are present, so a Rule 9 that writes the rule after the bind passes.
Proposed-edit: in the row, "`Read(//<checkout>/credentials/**)` before `companion bind --path`, `additionalDirectories`
after it", as it asserts `git clone` before `companion bind`.

## Coverage

| Criterion | Tests | Mutation caught | Status |
|---|---|---|---|
| AC-1.1 | companion texts | no stop on a non-private answer | COVERED |
| AC-1.2 | move (record write raising), settings property, E2E 3 | deletes before the record | COVERED |
| AC-1.3 | show, E2E 3 | record read from the worktree's git dir | COVERED |
| AC-1.4 | bind refusals | fixed-path check dropped; per-file check dropped survives | GAP (B1) |
| AC-2.1 | E2E 4 | writes landing in the target | COVERED |
| AC-2.2 | texts, tdd and stop gates | project dir tried before the root | COVERED |
| AC-2.3 | commit, E2E 4 | commit without pathspec; a staged path committed | COVERED |
| AC-2.4 | E2E 8 | a work product or `scripts/__pycache__/` left visible | COVERED |
| AC-3.1 | commit, move, E2E 3, 4, 7 | force push; a stopped merge not aborted | COVERED |
| AC-3.2 | companion texts | bound branch or `code-merge-reviewer` missing | COVERED |
| AC-3.3 | E2E 6 | a bind dropping exclude lines | COVERED |
| AC-4.1 | commit, move, E2E 3, 4 | URL not stripped; record after the commit | COVERED |
| AC-4.2 | commit refusals, move | a refusal dropped | COVERED |
| AC-5.1 | move (second bind), E2E 3 | worktree spec not moved; the re-run refused | COVERED |
| AC-5.2 | move | partial move on conflict | COVERED |
| AC-6.1 | `e2e_companion.py`, `installer-e2e` Ubuntu and Windows | red at step 3 (exit 2) | COVERED |
| UB-1 | bind refusals | committed install bound | COVERED |
| UB-2 | show, companion texts, remote-sync texts | exit 0 unbound | COVERED |
| UB-3 | tdd and stop gates | order changed without a record | COVERED |
| UB-4 | install_mode suites, move (exclude file), E2E 6 | an exclude line removed by the bind | COVERED |
| UB-5 | install_mode texts, `RULE_8_TEXT`, gate rows (Kiro) | Rule 8 reworded; the record read under Kiro | COVERED |

Counts: 0 A, 1 B, 3 C, 0 D. COVERED 20, GAP 1.

Verdict: NOT-READY
