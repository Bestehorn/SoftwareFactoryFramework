# Adversarial verification 04 - issue #100, finding V3-1 (AC-5.3)

Tree: worktree `issue-100`, HEAD `a80a5e5` (origin/main merged into f38a1e1). Scope: AC-5.3 after f38a1e1
(`TABLE_ROW`, `table_cells`, `missing_permissions`, the row `test_a_sentence_outside_the_table_grants_no_permission`).
`git diff --exit-code f38a1e1 HEAD -- test/test_forge_suite_layout.py docs/forge-suite.md`: exit 0. No `test/forge` or
`test/forge_gitlab` test ran locally.

## Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| AC-5.3: the layout suite fails when the token table lacks Actions write or Workflows write (V3-1) | `run_tests.py -v tmp/test_v4_*.py`, D1 to D4 and the combined mutants | FAILED-TO-REFUTE | Mutants |
| The fix keeps the real token table green | `run_tests.py test/test_forge_suite_layout.py` | FAILED-TO-REFUTE: `13 passed in 6.61s` | here |
| The red capture failed for the right reason | Read `evidence/red/rework-2.txt` | FAILED-TO-REFUTE | Red audit |
| V3-2 to V3-5 unaffected | `git diff --stat 74b5328 HEAD -- <their files>` | FAILED-TO-REFUTE | Findings |

## CI (run 51939646843, attempt 2)

- `get-run`: `head_sha` `f38a1e1b...739d`, event `pull_request`, PR 157, `completed` / `failure`.
- `get-jobs`: forge, verify (security), verify (lint), verify (types), verify (tests) `success`; forge-gitlab and
  report `failure`.
- verify (tests): `7201 passed in 117.01s`, `1055 passed in 4.39s`, `CHECK SUMMARY - 2 passed, 0 failed, 0 skipped`.
- forge-gitlab: `1 failed, 48 passed`, `forge_claim_race.py::test_claim_check_counts_the_claim_label`, `POST
  .../issues answered 502` (gitlab.com "Bad gateway"). `git diff --stat origin/main HEAD` lists nothing under
  `test/forge_gitlab` and not `gitlab_wrapper.py`.
- HEAD a80a5e5: `ci runs --sha <full sha>` answers `"runs": []`.

The run is red as a whole. The red job runs neither the layout module nor the note, so it does not bear on AC-5.3; the
merge still needs a green run on the SHA it lands.

## Red audit

`evidence/red/rework-2.txt`: the new row on the old helper fails with `AssertionError` at `assert "the permission
Actions (write)" in missing` (the sentence granted Actions write): an assertion, not a load error. Green: `33 passed`.

## Mutants

`tmp/verify04_mutants.py` wrote `tmp/test_v4_<id>.py`, each a copy of the module with one replacement whose replaced
text occurs exactly once (asserted). D mutants rewrite the note's text in memory inside
`test_the_setup_note_names_the_credential` (the credential row), so `docs/forge-suite.md` was not edited. One run,
`python scripts/run_tests.py -v tmp/test_v4_*.py`: `18 failed, 268 passed in 88.96s`; every failure an
`AssertionError` at the row's own assert. BASE, the unmutated copy: 13 passed. "Sentence row" is the new row.

| Id | Mutation | Result |
|---|---|---|
| P1 | back to any line: `name.search(line) and grants(line=line, ...)` | killed: sentence row, Actions (write) not missing |
| P2 | `name.search(cells[0])` for `fullmatch` | SURVIVED, 13 passed |
| P3 | second cell ignored | killed: sentence row |
| P4 | cells off by one: name `cells[1]`, access `cells[2]` | killed: credential row, all ten missing |
| P5 | access read from `" ".join(cells[1:])` | SURVIVED, 13 passed |
| H1a | a separator row (first cell only `-`, `:`, blank) grants everything | killed: sentence row, `[]` |
| H1b | the header row (`Permission`) grants everything | killed: sentence row, `[]` |
| T1 | leading pipe kept: `rstrip("\|")` | killed: credential row, all ten missing |
| T2 | `TABLE_ROW` guard removed | SURVIVED, 13 passed |
| T3 | cells not stripped | killed: credential row, all ten missing |
| G1 | write always granted | killed: sentence row |
| G2 | read counts as write | killed: sentence row |
| G3 | read branch without `not writes` | SURVIVED, 13 passed |
| G4 | write grant inverted | killed: both rows |
| D1 | note: Actions `read`, Workflows row deleted, prose sentence kept (verify-03 MA) | killed: `does not name: ['the permission Actions (write)', 'the permission Workflows (write)']` |
| D2 | note: Workflows row deleted | killed: `['the permission Workflows (write)']` |
| D3 | note: Actions `read` | killed: `['the permission Actions (write)']` |
| D4 | note: both rows moved below the table as `- Actions: write`, `- Workflows: write` | killed: both named |
| P2+D1, P5+D1, T2+D1 | a survivor plus D1 | killed: both named |

## Findings

- **V3-1 fixed.** D1 is verify-03's MA, which survived on 74b5328; on f38a1e1 it fails the credential row. Every edit
  that takes Actions write or Workflows write out of the token table (D1 to D4) fails it and names the missing grant;
  the real note passes.
- **V4-1 (does not refute AC-5.3).** P2, P5 and T2 survive. The new row pins that prose (P1) and a header or separator
  row (H1a, H1b) grant nothing, but not that the first cell is exactly the permission (P2), that the grant sits in the
  second cell (P5), or the leading-pipe guard (T2: the sentence has no pipe, splits into one cell, and
  `len(cells) >= 2` drops it). No table row of the note has a first cell holding a permission name beside other words,
  or a later cell holding "write" in a row whose second cell does not grant, so these three equal the shipped helper
  on the note, and each with D1 is killed. They need a confounding row the note does not hold.
- **V4-2 (outside the diff).** G3 mutates the read branch of `grants`, unchanged since 6ef7b64 (issue #10,
  `git log -L`); AC-5.3 names two write grants.
- **V4-3.** The guard reads every table row of the note, not only the token table. The other table is the GitLab one;
  its first cells (`Grant`, ``Scope `api` ``, `Owner of the test group`) name no GitHub permission.
- **V3-2 to V3-5 unaffected.** `git diff --stat 74b5328 HEAD -- test/forge test/forge_gitlab
  src/payload/scripts/merge_steward.py src/payload/test/test_merge_steward.py docs/forge-suite.md` prints nothing; the
  symbols they cite are present (`test_a_failed_pr_is_retried_alone_beside_the_next_batch`, `RETRY_ALONE_PHRASE`,
  `_judge_solo` with `train.base == trunk`, `assert solo_url`).
- **Vacuity.** No skip, xfail, mark or deselect on a row of the layout module (the Grep hits are the guard's own
  constants and docstrings); the new row asserts two memberships. `test/test_forge_suite_layout_red_probe.py` is gone.
- **Coverage.** The credential row runs both branches of `table_cells` (the note's prose and its rows) and the
  `fullmatch` line; the new row runs them on its own note.

## Restoration

`test/test_forge_suite_layout.py` and `docs/forge-suite.md` were never edited: `git diff --exit-code` on both exits 0.
The generator and the 22 copies in `tmp/` are deleted. `git status --porcelain` lists `evidence/REPORT.md` and
`evidence/ci-verdict.txt` (modified by another writer during this run), `docs/findings-ledger.md` (modified before it),
none touched here, and this report. Nothing committed or pushed.

Verdict: VERIFIED
