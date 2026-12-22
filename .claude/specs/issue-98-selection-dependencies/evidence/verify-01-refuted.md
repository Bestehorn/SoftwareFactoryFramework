# Adversarial verification — issue #98, tier S, wave 1 (T1 + T2)

Verdict: REFUTED

HEAD `dc5759f01ff6452b3ed073bcb0ddfd81e05b3b94`, base `2b71452`. Every test command below ran in the worktree, with the
venv active, as `python scripts/run_tests.py <files> -o addopts=`. Each mutation was restored with
`git checkout HEAD -- clients/`; `git status --porcelain` printed nothing after each restore.

## Claims, commands, results

| Claim | Command / check | Result |
|---|---|---|
| Whole suite green on HEAD | `github_wrapper.py ci runs --sha dc5759f…` gives `"runs": []`; `git branch -r --contains dc5759f` lists nothing | NOT GRADED: there is no CI run because the branch is not pushed. The whole-suite verdict is the CI run on the pushed SHA. I did not run the suite locally (`ci-owns-the-test-suite.md`) |
| M0: the wave's paired tests fail without T2 | `git checkout 2b71452 --` the six `clients/` files, then run `test/test_selection_dependencies.py` | FAILED-TO-REFUTE: `43 failed, 8 passed`, exit 1. After restore: `51 passed`, exit 0 |
| M1: SELECT's "no other issue's edges" row is live | delete `, and no other issue's edges are read` from the Claude orchestrator | FAILED-TO-REFUTE: `2 failed, 49 passed`. M1 and M2 ran together; this row is one of the two failures, and M2's row is the other |
| M2: the named-issue "continues" row is live | in `issues-work.md`, `is not claimed and the run continues` becomes `… and the session ends` | FAILED-TO-REFUTE: same run; the AC-4 Scope row failed. After restore: `51 passed` |
| AC-3 is pinned in SELECT | M3: delete `, and one with an open sub-issue, recording it there as a tracking parent` from SELECT in both orchestrators | **REFUTED (F1)**: `51 passed`, exit 0 |
| AC-1 rank order, AC-1 path params, AC-2 `opened`, AC-4 `Phase: ABANDONED` are pinned | M4: in the Claude SELECT, delete `in rank order and`, both `--path …=<…>` and `(GitLab \`opened\`)`; in `work-issue.md` Step 1, delete `` (`state` `open`, GitLab `opened`) `` and `— and record \`Phase: ABANDONED\`` | **REFUTED (F2, F3)**: `51 passed`, exit 0 |
| No vacuous or dodged tests | read the test file; ran the diff of `test/` through a skip/xfail/deselect regex; read `pyproject.toml` (`testpaths`, `addopts`) | FAILED-TO-REFUTE: one test with 51 parametrized rows, each asserts. No skip, xfail, deselect or commented-out test; nothing excludes the file |
| Every section bounds the text it claims | `Section._span` asserts that its start marker occurs exactly once; I checked each end against the heading structure | FAILED-TO-REFUTE: SELECT ends at `## PREPARE`, DONE at `# Session title`, the verdict at `# Escalation`, the EVERY-exit bullet at the next 3-space bullet, Step 1 at `**Step 2`, the outer loops at `# Research…`, item 1 at `2. `, and Scope at `## The lifecycle to run`, which runs to `\Z` |
| No AC row passes on text that predates the change | M0 runs the tests on the base text | FAILED-TO-REFUTE: all 43 AC rows fail on the base. The 8 rows that pass on the base are UB rows (4 in SELECT, 2 in Step 1, 2 in the verdict) |
| The red capture failed for the right reason | `python .claude/hooks/red_for_right_reason.py evidence/red/wave-1.txt`; read the capture in full | FAILED-TO-REFUTE: `OK`, exit 0. All 43 failures are `AssertionError … does not name` at `test_selection_dependencies.py:241`; there is no collection or import error. M0 reproduces the same 43/8 split |
| Affected text tests still green; existing tests unedited | the eight files of `affected.txt`; `git diff --stat 2b71452..dc5759f` on the four existing test files | FAILED-TO-REFUTE: `610 passed`, exit 0; the diff of the four files is empty |
| UB-4 | `git diff --name-only`, each path checked against the keys of `config/toolchain.json` | FAILED-TO-REFUTE: the change touches the 8 spec files, 6 `clients/` files and 1 new test. None is a toolchain key; the `clients/` paths appear only as source values. Nothing changed under `.kiro/`, `scripts/` or `src/`. The only `.claude/` change is this spec's own directory, which holds no installed copies |
| Substance of AC-1 to AC-4 | read the diff and the unchanged passages around it; looked up the `call` records and their path defaults | FAILED-TO-REFUTE (details below) |

## Substance (attack 4)

- **Rank order.** Both SELECTs say "in rank order and through the wrapper".
- **The three `call` records exist.**
  - `issues/list-dependencies-blocked-by` and `issues/list-sub-issues` are in `src/payload/scripts/github_api/families/issues.py`. Their paths take `{issue_number}`, and `{owner}`/`{repo}` default to the origin (`github_api/commands/call.py`, `path_values`).
  - `plan#list-all-issue-links` is in `src/payload/scripts/gitlab_api/families/plan.py`. Its path is `/projects/:id/issues/:issue_iid/links`, and `:id` defaults to the configured project (`gitlab_api/commands/call.py`).
- **Open states.** Open is `open`, or `opened` on GitLab. The GitLab Issue links docs (https://docs.gitlab.com/api/issue_links/) show `"state" : "opened"`, and the link types are `relates_to`, `blocks` and `is_blocked_by`.
- **Skips.** A skipped blocker is named `#<M>` in the step's `DL-NNN` entry. A candidate with an open sub-issue is recorded as a tracking parent.
- **Shortlist.** The shortlist is the candidates read up to X, and no other issue's edges are read.
- **DONE.** All candidates skipped goes to DONE. All five stop sections count a skipped candidate as not workable.
- **Named issues.** `/work-issue` Step 1 stops before Step 2's claim with `Phase: ABANDONED`, and Step 0's "EVERY exit" bullet names that stop. The three named-issue paths do not claim and they continue; the Kiro sentence adds no ordering that works the named issue first.
- **No contradictions with the unchanged text:**
  - SELECT steps 3 and 4 "return to step 1": step 1 then discards the lost X, because it now has a live lock or an assignee.
  - DONE was rewritten to match step 2.
  - "Rows" in the verdict: a candidate passed over gets no row, and a NAMED issue gets one, as UB-2 requires.
  - Auto-work non-negotiable 1 says "work EVERY workable issue". That matches "not workable".
  - LOAD_ISSUES' `WORKABLE_ISSUES_REMAIN: yes` is wording only and gates nothing.

## Findings

- **F1 — high — AC-3 and AC-5.** Each `## SELECT` contains `tracking parent` twice. It appears once in the AC-3 clause and once in the UB-3 GitLab sentence ("GitLab reads no hierarchy: a tracking parent there is assigned to the operator"). So the AC-3 row is satisfied without the AC-3 rule. Evidence: with the clause deleted from both orchestrators (M3), the result is `51 passed`. To pass, the AC-3 row in each SELECT needs a phrase that only the AC-3 clause carries, for example `recording it there as a tracking parent`, and that row must fail under M3.
- **F2 — medium — AC-1, AC-2 and AC-5.** Three AC clauses have no row, in either `## SELECT` or in `work-issue.md` Step 1:
  - AC-1's "in rank order";
  - AC-1's path parameters (`--path issue_number=<n>`, `--path issue_iid=<iid>`);
  - AC-2's GitLab open state `opened`. Without it, an agent on GitLab compares against `open` and never skips anything.

  Evidence: M4 gives `51 passed`. To pass, add rows for `in rank order`, `--path issue_number=`, `--path issue_iid=` and `` GitLab `opened` `` to each SELECT, and for the last three to Step 1. These rows must fail under M4.
- **F3 — medium — AC-4 and AC-5.** AC-4 requires that `/work-issue` "then stops with `Phase: ABANDONED`". No Step 1 row names it. Evidence: M4 deletes it and the result is `51 passed`. To pass, add a Step 1 row for `` `Phase: ABANDONED` `` that fails under M4.

The instruction text itself says what AC-1 to AC-4 require. The refutation is that the test does not pin those rules, as AC-5 and step 5 (coverage of the change) demand.

## Tree

All mutations are restored. After the last restore, `git -C <WORKTREE> status --porcelain` printed nothing. This report is the only file I wrote.

REFUTED F1 F2 F3
