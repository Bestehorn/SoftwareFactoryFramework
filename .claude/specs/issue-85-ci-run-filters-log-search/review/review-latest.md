# Review — latest consolidation

## Iteration 1 (full panel, whole artefacts) — combined 1 A, 8 B

| Lane | Verdict |
|---|---|
| spec-review-agent | NOT-CLEAN (0 A, 2 B) |
| test-architect | NOT-CLEAN (1 A, 4 B), NOT-TEST-READY (GAP: AC-2.2, AC-3.4, AC-5.2, AC-7.2, UB-6) |
| standards-reviewer | NOT-CLEAN (0 A, 2 B) |
| best-practice-reviewer | CLEAN (5 C) |
| security-reviewer | CLEAN (1 C, 1 D) |
| devops-iac-reviewer | NOT-CLEAN (0 A, 1 B) — the same defect as standards B1 |

Surviving A/B (all pass the materiality gate: each names its criterion or failure class and carries an edit):

| Id | Finding | Source |
|---|---|---|
| A1 | AC-3.4's GitHub attribution oracle contradicts D7's forward-only cursor on unordered input | test-architect A1 (+ spec C6) |
| B1 | Rung 0 of `docs/ci-capacity-ladder.md` (read here on the installed wrapper) would name `ci runs` before promotion | spec B1 |
| B2 | one `cut` value hides a later bound behind `--max-runs`; make it a list | spec B2 |
| B3 | printed `status`/`event` checked on one run only; a case per D3 row | test-architect B1 |
| B4 | the cross-forge fixture never exercises `unretrievable`; add a 404 job | test-architect B2 |
| B5 | the docstring check cannot fail for codes/options already present; scope it to the new usage lines | test-architect B3 |
| B6 | UB-6 rows miss "before changing anything" at each rewritten site | test-architect B4 |
| B7 | new test module names match no `not_installed` pattern → installed as toolchain at promotion; rename `test_github_api_ci_contract.py`, `test_github_api_ci_group.py`, `test_gitlab_api_ci.py` | standards B1 = devops B1 (standards' names chosen: the package's module-coverage convention, spec D2) |
| B8 | `print_document` duplicates each package's `print_json` | standards B2 |

C/D (applied in the same author pass, never adding scope): spec C1–C7, D1–D2; test-architect C1–C4; standards C1;
best-practice C1–C5 (C2 and C5 as Residuals lines where joining/per-step logs would add a mechanism); security C1
(GitHub `read_log` also catches `http.client.HTTPException` and `OSError`, AC-4.5), D1; devops C1–C3 (C3: record
`.claude/commands/git-push.md`'s interim `call actions/list-workflow-runs-for-repo --query head_sha=<sha>` route as a
ledger row; no edit of that file here).

Rejected or downgraded: none.

## Iteration 1 dispositions (the author's revision, committed as 916368a)

Every A/B applied as proposed: A1 (property restricted to non-decreasing line seconds, readable `started_at`, step
times non-decreasing; "else none" added to the reference); B1 (`ci runs --sha` only in `prompts/setup-kiro.txt`'s
Rung 0 copy; wording fix in both copies; AC-7.1 restated; Residuals line merged with git-push.md's); B2 (`cut` is a
list, in the order met and at one check in the order checked; AC-4.6 "the cut not empty"; a two-bound case); B3; B4
(passing, failing and 404 jobs); B5; B6; B7 (`test_github_api_ci_contract.py`, `test_github_api_ci_group.py`,
`test_gitlab_api_ci.py`; match the `not_installed` patterns); B8 (`print_document` dropped).
Every C/D applied as proposed, these as Residuals lines: best-practice C2, C5; devops C3 (git-push.md interim route →
ledger row). devops C2: the setup prompts' minimum wrapper subcommand lists added as D9 sites (no PRESENT row: a
minimum list does not pick a run). Author-flagged, unraised: AC-4.2 "send no further request" read beside a
`--max-runs` cut while the selected runs are still searched.

## Iteration 2 (delta of 916368a) — combined 0 A, 1 B

| Lane | Verdict |
|---|---|
| spec-review-agent | NOT-CLEAN (0 A, 1 B) |
| test-architect | NOT-CLEAN (0 A, 1 B), NOT-TEST-READY (GAP: AC-4.2) |
| standards-reviewer, best-practice-reviewer, security-reviewer, devops-iac-reviewer | CLEAN |

All iteration-1 findings resolved at their fix sites (every lane). Surviving B (deduplicated: spec B1 = test-architect
B1; standards C1, best-practice C2, security C2, devops C3 name the same point):

| Id | Finding | Source |
|---|---|---|
| B1 | AC-4.2 "send no further request" contradicts D6 step 1's `--max-runs` path and AC-4.2's own two-bound case; its oracle has no stop for `--max-runs` | spec B1 (its proposed edit chosen), test-architect B1 |

C/D to apply in the same pass: spec C1 (which bounds `cut` names); test-architect C1 (exclude `-h`/`--help`), C2
(`ci runs --sha` rows), D1, D2; best-practice C1 (section options grammar); devops C1 (the ledger row covers both
files), C2 (`runner=(none)`, `labels=-`).

## Iteration 3 (delta 916368a..72e0667) — combined 0 A, 0 B; TEST-READY (32 COVERED, 0 GAP)

All six lanes CLEAN; every iteration-2 finding resolved at its fix site. The readiness gate holds (A+B == 0 against
the current artefacts; `test-architect` TEST-READY). The remaining C/D are applied in ONE author pass with no further
round: D6 step 5's "`"--max-hits"` alone" wording (spec D1, test-architect C1, standards C1, devops D1 — one edit);
D7's options fragment with literal brackets `\[\w+=\w+(, ?\w+=\w+)*\]` (spec C1) and `\w` read as Ruby's ASCII
`[A-Za-z0-9_]` (best-practice C1, security C3); the AC-3.4 GitLab property's generated markers with options both with
and without the space after a comma (test-architect C2). Design approved after that pass (DL-005).

## Tasks review

- Iteration 1 (spec-review-agent, test-architect): 0 A, 1 B each — the same B (task 3.3's ledger row written outside
  the branch); coverage 32 COVERED, 0 GAP. Applied with every C in 0dd9da9.
- Iteration 2 (delta dd43c84..0dd9da9): both CLEAN, TEST-READY. Its one C (test-architect: wave 2's green run also
  runs `test/test_github_graphql_contract.py` and `test/test_gitlab_graphql_contract.py`, which read the map 2.8 edits)
  is applied in the conductor's wave-2 green capture. Tasks approved.
