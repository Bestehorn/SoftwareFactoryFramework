# Review — latest consolidation

## Iteration 1 (full panel, whole artefacts, draft 873eba2) — combined 1 A, 7 B

| Lane | Verdict |
|---|---|
| spec-review-agent | NOT-CLEAN (0 A, 2 B) |
| test-architect | NOT-CLEAN (0 A, 1 B), NOT-TEST-READY (28 COVERED, 1 GAP: AC-3.2) |
| standards-reviewer | NOT-CLEAN (0 A, 1 B) |
| best-practice-reviewer | NOT-CLEAN (0 A, 1 B) |
| security-reviewer | NOT-CLEAN (0 A, 1 B) |
| devops-iac-reviewer | NOT-CLEAN (1 A, 0 B) |

The best-practice lane wrote its file under `review/best-practice/`; the conductor moved it to
`review/best-practice-reviewer/iteration-01.md` unchanged.

Surviving A/B (each names its criterion or failure class and carries an edit that restates or removes):

| Id | Finding | Source |
|---|---|---|
| A1 | with no `--kind`, GitHub answers 422 to a search lacking `is:issue`/`is:pr` for fine-grained tokens (the forge suite's): send two searches, `is:issue` then `is:pr`, merged by D6's rounds; `result_cap` judged per search; delete the App-token Residuals line | devops A1 |
| B1 | `docs/ci-capacity-ladder.md` is read here on the installed wrapper, which lacks the verb until promotion: AC-7.1 keeps only the `prompts/setup-kiro.txt` Rung 2 copy; drop `RUNG_2_LADDER`; Residuals line plus one findings-ledger row | spec B1 |
| B2 | one "issue search" row per Section passes with one host's list unedited: per-list phrases at Part 5.3 / Part 6.2, the entry forms at both Subcommands Sections, "the same spelling on" at each AC-7.1 Section | spec B2 |
| B3 | the cap-page read with a next link has no `result_cap` assertion | test-architect B1 |
| B4 | D10 copies `forge_subcommands.py` `_push_branch`'s steps: move them into `test/forge/ephemeral.py` `push_branch(branch=)` (restoring the default branch in a `finally`), called by both | standards B1 (= devops C1) |
| B5 | GitLab searches do not pin basic search; on an advanced-search instance the 10,000-result window ends a read with no cut: send `search_type=basic` | best-practice B1 |
| B6 | GitHub filter values are pasted into `q` unescaped, so a value can add qualifiers (`repo:` included) and widen the search: run `Filters.admits` on GitHub's answered items too; two examples (an `--author` with a space, a `--label` with `"`) print no hit; delete the `"` Residuals line | security B1 |

Applying B6: the local label check must not drop an item GitHub's `label:` rightly answered, so the author states one
label comparison that both forges use and that agrees with GitHub's qualifier (cited).

C/D, applied in the same author pass without adding scope: spec C1 (round one sends every search; a page beyond a
search's first only while fewer than `limit + 1` hits are held), C2 = test-architect C3 (the created-end grammar
matched by the contract itself, the same on every supported interpreter), C3 (AC-1.3 restated to the comments the
forge search names), C4, C5, C6, C7, D1; test-architect C1 (one fixed exit-code text), C2 (AC-2.7 oracle); standards
C1 (`refuse_usage` raising), C2, C3, C4 (property module name), C5 (flag the registry name-check bypass), C6 (not
"pure"); C7 → findings-ledger row (two contract modules per package once #85 lands); best-practice C1 (the reason for
local GitLab filters, in D5 and AC-1.4's wording); security C1 (Residuals text), C2 (the origin check on every
followed page); devops C2 (the no-workflow claim restated through the seed check).

Rejected or downgraded: none.
