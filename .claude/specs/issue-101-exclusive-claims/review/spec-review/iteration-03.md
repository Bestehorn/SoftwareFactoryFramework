# Spec review — issue #101, design iteration 03 (lane: spec-review; delta dc75450..7d37120)

## Iteration-02 findings (this lane)

| Id | Status | Evidence |
|---|---|---|
| C1 | APPLIED | Residuals R8. `src/hooks/gate_claim.py`'s block message is `{wrapper} issue start {issue}`, with no `--run-id`. R8's consequences match AC-2.1, AC-3.2 and D4: a release without `--run-id` resolves `(host, unnamed)`, which is the holder. R6 and R7 were shortened and keep their content. The section is ten lines. |
| D1 | APPLIED | AC-5.2 and D10 name "the Metadata bullet of the issue-tracking steering". That is `prompts/setup-kiro.txt` § "8.30 `issue-tracking.md`", bullet "**Metadata (set what the host supports):**", which holds `issue start` and "`issue release` to drop a claim". |

## Other lanes' iteration-02 C/D fixes (DL-015)

Every item is applied. Each one agrees with the requirements and with the rest of the design:

- test-architect B10. Each orchestrator's § RESOLVE names `update-issue` once ("close the issue via `update-issue`"),
  and so does `work-issue.md` Step 8 ("close X via `update-issue`"). Neither section has `N.N` sub-steps. The text
  order the test needs comes from `Section._span`.
- test-architect C1 (DL-016). D4's "only a plain release whose claim label exists resolves the claimer" agrees with
  AC-1.5 ("a value the verb uses"), with D2 `resolve_claimer` and with D8's argv rule. A plain release that finds no
  label resolves no host, so its golden and GitLab cases keep today's argv and their parity.
- test-architect C2 and C4. D9 agrees with P2's oracle. C3: the claim-label bullet agrees with D2's caps. D1: applied.
- standards C4. Testing Strategy and § Files New now name one module, and neither `requirements.md` nor `design.md`
  names `test_gitlab_api_claim_label.py` any more.
- best-practice C1. D2 agrees with AC-1.5 and with § Security Considerations "Disclosure" ("The texts pass no
  `--host`").
- best-practice C2 and devops D2 (DL-019). D9 and the `test/test_forge_support.py` bullet say the same thing: when a
  process cannot start or outlives the bound, the runner kills every process it started and finishes each one's
  `communicate()`.
- security C3 (DL-018). D2 `claimer_of` agrees with D3 row 2, D4 rows 2 and 5, and the Operability delete route for "a
  label whose description names no claimer".
- security C4. "Disclosure" agrees with D10: the sites pass only `--run-id`, and the takeover passes `--claim-host`.

No C/D pass added an AC id or a requirement. AC-5.2 is restated, with no new id.

## The `auto-work.kiro.hook` site (DL-017): within the ask

- The site is an agent instruction. Part 9.4a gives the hook `action: askAgent`, and its `prompt` is the text the
  agent receives. No file under `clients/kiro/` carries the hook (Glob `clients/kiro/**/*hook*`: none), so
  `prompts/setup-kiro.txt` is its only source.
- prompt.md (Integration points) names `prompts/setup-{claude,kiro}.txt` as changing "only where a statement becomes
  false", and this statement becomes false. After the change, "claim each issue with the fail-closed `issue start <N>`"
  contradicts the `--run-id` claim in `clients/kiro/prompts/auto-work.md`, the file the same prompt tells the agent to
  "execute ... exactly as written" (AC-5.2).
- A claim made as told is run `unnamed`, and that file's `--run-id` release refuses it (AC-3.2, D4 row 2). This is the
  same falsity as iteration-01 B3.
- The text left unchanged stays true. The descriptive paragraphs only tell the operator what the command does: in
  `setup-kiro.txt`, "(3) claim on pick via the fail-closed `issue start <N>`"; in `setup-claude.txt`, Part 13.1b
  item 1 and Part 13.1c item 3.
- The verb descriptions also stay true: `setup-kiro.txt`'s "`issue start` (idempotent + fail-closed ...)" and
  `setup-claude.txt`'s "Deterministic claim" still hold for one claimer.
- The new site has a row in the test plan, because Testing Strategy's "one `PRESENT_ROWS` row per D10 site" names a
  start verb at every claim site.

## A

None.

## B

None.

## C

### C1 — D9 says step 5's branches are proven, but GitHub's "create error, label absent" branch has no test
Severity: C
Location: design.md § D9 (`test_concurrent_claimers_leave_one_holder`); § Testing Strategy (golden start cases)
Defect: D9 now says "step 5's branches are proven by the golden lost-race and the GitLab create-error cases".
  D3 step 5 has three branches after a create error: re-read names this claimer, re-read names another, label absent
  (raise the create's error). The golden start list has the lost race and the lost answer only. GitLab's exchanges
  have "create errors, the label absent", but no GitHub case does. Suppose a GitHub start went on to step 6 on that
  branch. It would post the comment and add the marks, then fail at step 8. That leaves a legacy claim, which every
  start refuses (AC-2.2), and no named test fails.
Material-because: wrong-behaviour. The text this revision added claims coverage that the golden start list it cites
  does not give for GitHub.
Proposed-edit: two edits.
  - Testing Strategy, golden start cases: replace "a lost answer (the re-read names this claimer)," with "a lost
    answer (the re-read names this claimer), a create error with the label absent on the re-read (exit 1, the
    create's error, no comment and no issue write),".
  - D9: replace "the golden lost-race and the GitLab create-error cases" with "the golden and the GitLab create-error
    cases".

## D

None.

CLEAN

Verdict: READY
A: 0 B: 0 C: 1 D: 0
