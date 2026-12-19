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

## Iteration 1 dispositions (the author's revision, committed as dd945b8)

Every A/B applied as proposed: A1 (D4 two searches `is:issue` then `is:pr`, `result_cap` per search, D6 step 1, D10's
pause, the AC-1.1/1.2/3.1/3.2 entries; the App-token Residuals line deleted); B1 (AC-7.1 keeps the
`prompts/setup-kiro.txt` Rung 2 copy only; `RUNG_2_LADDER` dropped; one Residuals line); B2; B3; B4 (`test/forge/ephemeral.py`
`push_branch` with the default branch restored in a `finally`); B5 (`search_type=basic`); B6 (one `Filters.admits` on
both forges, label and author casefolded per GitHub's "Search is not case sensitive"; the `"` Residuals line deleted).
Every C/D applied as listed. Owed by the change, not the spec: two findings-ledger rows (the ladder doc's Rung 2 after
promotion; standards C7's two contract modules per package once #85 lands). Author-flagged: an added week-date
example under AC-2.5; GitHub's 422 Note names `is:pull-request` while D4 sends `is:pr`.

## Iteration 2 (delta 24483c7..dd945b8) — combined 0 A, 5 B

| Lane | Verdict |
|---|---|
| spec-review-agent | NOT-CLEAN (0 A, 1 B) |
| test-architect | NOT-CLEAN (0 A, 2 B), NOT-TEST-READY (27 COVERED, 2 GAP: AC-1.4, AC-3.2) |
| standards-reviewer | NOT-CLEAN (0 A, 1 B) |
| best-practice-reviewer | NOT-CLEAN (0 A, 1 B) |
| security-reviewer, devops-iac-reviewer | CLEAN |

All iteration-1 findings resolved at their fix sites (every lane). Surviving B:

| Id | Finding | Source |
|---|---|---|
| B1 | no case shows `result_cap` judged per search: with no `--kind`, `is:issue` answered in full and `is:pr`'s `total_count` above its own items but not above both searches' items, no next page, gives `["result_cap"]` | test-architect B1 |
| B2 | the GitHub re-check is never forced to drop: for the `--author` with a space and the `--label` with `"`, the fake answers an item whose `user.login` / `labels[].name` is not that value | test-architect B2 |
| B3 | send `is:pull-request`, the spelling GitHub's 422 Note and its error text name (spec C on the same point concurs; devops' Homebrew evidence for `is:pr` is a single project's fix, the Note is the documentation) — D4 two sites, AC-1.2's parenthesis, the AC-1.1/AC-1.2 entries; `--kind pr` and the `pr` hit kind unchanged | best-practice B1 |
| B4 | D2 declares each search a lazy iterator of hits, so a first page whose answers are all dropped reads page 2 past AC-3.1's stop: restate each search as an iterator over pages, one (possibly empty) list of hits per page, as the AC-3.1 property already models | standards B1 |
| B5 | GitLab label titles are case-distinct (`app/models/label.rb`; `issue.py` compares `label in labels`): labels casefolded on GitHub, exact on GitLab, via `Filters.admits(fold_labels=)`; the AC-1.4 case restated per forge | spec B1 |

C/D to apply in the same pass: devops C (D4's 422 sentence cites the source for the spelling it now sends:
symfony/flex commit f96b8bf); best-practice C1 (`--author` is the login as `user.login` spells it; D5's "drops no
item" sentence narrowed to `author:<login>`); standards C1 (the GitHub `push_branch` names its file and message from
the branch, as GitLab's helper does), C2 (the Testing Strategy forge row lists `test/forge/ephemeral.py` and
`forge_subcommands.py`); spec D (AC-2.5 names the date and date-time forms D3 accepts instead of "not ISO 8601").

Rejected or downgraded: devops C's `is:pr` citation (superseded by B3).

## Iteration 2 dispositions (the author's revision, committed as affd6c6)

B1 (written with `is:pull-request`, per B3), B2, B3, B4 (D2: each search an iterator over pages, one possibly empty
list of hits per page; D6 unchanged), B5 (`Filters.admits(fold_labels=)`, true on GitHub, false on GitLab; GitLab's
`app/models/label.rb` and `issue.py` checked; AC-1.4 states no case and stays) applied as proposed. Every C/D applied:
devops C as restated (symfony/flex f96b8bf), best-practice C1, standards C1, C2, spec D (AC-2.5's form); requirements'
change history cites DL-006.

## Iteration 3 (delta b74ea62..affd6c6) — combined 0 A, 1 B; NOT-TEST-READY (28 COVERED, 1 GAP: AC-3.1)

| Lane | Verdict |
|---|---|
| test-architect | NOT-CLEAN (0 A, 1 B) |
| spec-review-agent, standards-reviewer, best-practice-reviewer, security-reviewer, devops-iac-reviewer | CLEAN |

All iteration-2 findings resolved at their fix sites (every lane). Surviving B:

| Id | Finding | Source |
|---|---|---|
| B1 | no case fails on an adapter that skips an all-dropped page: add to the AC-3.1 example the GitLab case with no `--kind` and `--limit 1` — `issues` and `merge_requests` one hit each, the `notes` first page full (`MAX_PER_PAGE` notes), naming a next page and holding only system notes; the recorded requests are exactly those three pages | test-architect B1 |

C/D to apply in the same pass: test-architect D1 (the `Filters.admits` property runs both `fold_labels` values);
spec C1, taking its first option (D5: `registry.pages` yields items, not pages, so each GitLab item scope yields one
list per answered item, and a notes list is D5's chunk; the AC-3.1 GitLab example's fake pages follow it — the
conductor's choice, the simpler of the two and consistent with B1's full-page note); spec C2 (delete "(`<slug>[bot]`
for an app)" from D3; one Residuals line for GitHub App authors); standards D1 ("as `issue.py` `_verify_claim`
compares labels").

Iteration 4 is the cap for tier M: the full panel reviews the delta once more.

## Iteration 3 dispositions (the author's revision, committed as a597891)

B1 (the AC-3.1 GitLab all-system-notes full page), test-architect D1, spec C1 (first option; D5 cites
`gitlab_api/transport.py` `Transport.pages`, notes taken `MAX_PER_PAGE` at a time in answer order, D2's bullet names
D5 as giving GitLab's lists), spec C2 (the parenthesis deleted; one Residuals line citing GitHub's "Search by author"
and the Dependabot `user.login` example), standards D1 applied. Residuals at ten lines.

## Iteration 4 (delta cdc3c73..a597891) — combined 0 A, 0 B; TEST-READY (29 COVERED, 0 GAP)

All six lanes CLEAN; every iteration-3 finding resolved at its fix site. The readiness gate holds (A+B == 0 against
the current artefacts; `test-architect` TEST-READY). The remaining C are applied in ONE author pass with no further
round: D5's parent lists read only for the `noteable_iid` values of the notes the drops keep, and no list for a kind
with none (test-architect C1 = spec C2, one edit); the general AC-3.1 example's GitLab notes pages full except the
last (spec C1). Design approved after that pass (DL-007).

## Tasks review

- Iteration 1 (spec-review-agent, test-architect, on eb66ed0): both CLEAN (0 A, 0 B); test-architect TEST-READY
  (29 COVERED, 0 GAP). Their C/D are wording only and the conductor applied them in one pass: the rules' option-string
  exception for D9's docstring test (spec C3); 1.4's red names the "open AND closed" row (test-architect C3); wave 2's
  green list adds VI (spec C4); 2.1/2.2's docstring test first asserts the verb and its usage line (test-architect
  C2); 2.5 restates each marker module's every-row sentence (test-architect D1); wave 3's no-red reason and the local
  forge run (test-architect C1, spec C2); 3.4 cites `issue-filing-discipline.md` (spec C1). Tasks approved (DL-008).

## Verify

- verify-01 (adversarial-verifier, on ac41a1c): REFUTED V1 V2 V3, test gaps with no wrong output (an unusable answer
  exiting 1, a null `user`, no `text_matches`); W3b outstanding until the forge jobs. Rework 1 added test cases only
  (DL-009); evidence/verify/rework-1-mutants.txt kills M2e's four parts and ten sibling guard mutants.
