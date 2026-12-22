# Adversarial verification, round 3: issue #98, tier S, wave 1

Verdict: REFUTED

**HEAD:** `d084ccb3b8fe61b86638c093e02630bf1820dbc2`. Since `dc5759f`, `git diff --stat dc5759f..HEAD -- clients/ src/ scripts/ .kiro/` is
empty; only `test/test_selection_dependencies.py` (139 presence rows plus 2 absence rows) and spec artefacts changed.
Earlier rounds are in `evidence/verify-01-refuted.md` and `evidence/verify-02-refuted.md`.

**How the runs were made.** Every test ran in the worktree with the venv active, as
`python scripts/run_tests.py test/test_selection_dependencies.py -o addopts=`. Each mutation was restored with
`git checkout HEAD -- clients/`, and `git status --porcelain` printed nothing after every restore.

## Claims, commands, results

| Claim | Command / mutation | Result |
|---|---|---|
| Whole suite green | `github_wrapper.py ci runs --sha d084ccb…` gives `"runs": []`; `git branch -r --contains d084ccb` lists nothing | NOT GRADED: there is no CI run, so the whole-suite verdict is the CI run on the pushed SHA. I ran no local full suite |
| M0: the tests fail without T2 | revert the six `clients/` files to `2b71452` | FAILED-TO-REFUTE: `119 failed, 22 passed`. The only UB rows that fail are the 4 rows on SELECT's new GitLab sentence; both absence rows pass on the base |
| Each phrase occurs once in its section | a disposable probe (in `tmp/`, deleted after use) folded each section and counted matches for all 139 rows | FAILED-TO-REFUTE: every count is exactly 1 |
| F4 to F6 are closed | M6, exactly as in round 2 | FAILED-TO-REFUTE: `8 failed, 133 passed`, one failure for each deleted clause |
| Clause deletions and plain negations are caught | one sweep: 8 negations, 10 new clause deletions across all six files (20 rows), and 2 inserted phrases that should trip the absence test | FAILED-TO-REFUTE: `30 failed, 111 passed`, every expected row id present (list below) |
| The absence test can fail | in the sweep, append `; otherwise prioritize that issue first and work that one first.` to the Kiro sentence | FAILED-TO-REFUTE: both absence rows failed |
| Condition polarity is pinned | NEG-2: inversions at 13 sites (F7, F8, F9) | **REFUTED**: `141 passed`, exit 0 |
| Verb, forge-label and gloss polarity is pinned | NEG-3: 4 substitutions (F8, F10) | **REFUTED**: `141 passed`, exit 0 |
| Red capture failed for the right reason | `red_for_right_reason.py evidence/red/wave-1.txt` | FAILED-TO-REFUTE: `OK`, exit 0; M0 reproduces the 119/22 split |
| Affected tests green | the eight files of `affected.txt` | FAILED-TO-REFUTE: `700 passed` |
| No vacuous tests | read the test file | FAILED-TO-REFUTE: no skip, xfail or deselect; both test functions assert |

**What the sweep changed** (every edit made the row it targets fail):
- **Negations:**
  - "is not workable" became "is workable" (Claude DONE);
  - "do NOT claim X" became "claim X";
  - "is not claimed" became "is claimed" (Claude auto-work);
  - "Skip" became "Keep" (Kiro SELECT);
  - "nor is" became "… is workable" (Kiro item 1);
  - "go to DONE" became "return to step 1";
  - "`state` is `open`" became "`closed`";
  - "reads no hierarchy" became "reads the hierarchy" (Kiro).
- **Deletions:**
  - "The first candidate not skipped is issue X";
  - "rank the issues by" (Kiro);
  - Kiro DONE's "so DONE is reached…";
  - Claude verdict's not-claimed reasons;
  - Step 0's blocked stop;
  - Step 1's "Read X's edges… as … SELECT step 2…";
  - the item-1 parenthesis (Claude auto-work);
  - Kiro's "the operator names in the invoking message";
  - issues-work Scope's verdict rows;
  - issues-work lifecycle's parenthesis.

## Findings

All four findings are in text unchanged since `dc5759f`. Each one is a word that carries the meaning of an AC clause
but lies outside every row's phrase, so swapping that word cannot fail any presence row. The probe listed these
words, and NEG-2 and NEG-3 proved them with `run_tests.py` output.

- **F7 (medium, AC-4): the condition is inverted at all four AC-4 sites** (NEG-2).
  - Step 1: "If one of them is open" became "If none of them is open".
  - Claude `auto-work.md` and `issues-work.md`: "A named issue with an open blocked-by dependency" became "…without an open…".
  - Kiro `auto-work.md`: "that has an open" became "that lacks an open".

  The rule now refuses an unblocked issue, and every test still passes.
- **F8 (medium, AC-1 and AC-2): the read and filter words.**
  - SELECT: "Then read" became "Then ignore" (NEG-3).
  - Both SELECTs: "no other issue's edges are read" became "…are skipped" (NEG-2).
  - Claude SELECT and Step 1: "the links whose `link_type`" became "the links except those whose…" (NEG-2).
  - Kiro SELECT: the forge labels "(GitHub `call issues/list-dependencies-blocked-by`" and "GitLab `call plan#…`" were swapped (NEG-3).
- **F9 (low, AC-1): the subject of the stop sections** (NEG-2).
  - Both DONE sections: "a candidate skipped for" became "a candidate not skipped for".
  - Claude item 1: "it skips" became "it does not skip".
  - `issues-work.md` lifecycle: "SELECT skips" became "SELECT does not skip".
- **F10 (low, AC-4): the record words** (NEG-3).
  - Step 1: "and record `Phase: ABANDONED`" became "and never write `Phase: ABANDONED`".
  - Claude verdict: the gloss "an open blocked-by dependency" became "a closed blocked-by dependency".

**What would make this pass:** each of these rows needs a phrase that contains its operative word. The sites and
phrases:

| Finding | Site | Phrase |
|---|---|---|
| F7 | Step 1 | `If one of them is open` |
| F7 | Claude `auto-work.md`, `issues-work.md` | `A named issue with an open blocked-by dependency` |
| F7 | Kiro `auto-work.md` | `that has an open blocked-by dependency` |
| F8 | each SELECT | `Then read, in rank order` |
| F8 | each SELECT | `no other issue's edges are read` |
| F8 | each SELECT, Step 1 | ``the links whose `link_type` is `is_blocked_by` `` |
| F8 | each SELECT, Step 1 | ``(GitHub `call issues/list-dependencies-blocked-by`` |
| F8 | each SELECT, Step 1 | ``GitLab `call plan#list-all-issue-links`` |
| F9 | each DONE | `a candidate skipped for an open blocker` |
| F9 | Claude item 1 | `a candidate it skips for an open blocker` |
| F9 | `issues-work.md` lifecycle | `a candidate SELECT skips for an open blocker` |
| F10 | Step 1 | ``and record `Phase: ABANDONED` `` |
| F10 | each verdict | `an open blocked-by dependency, or a` |

The probe also lists Step 1's `X: stop with the SESSION verdict` and `its blocked-by dependencies (GitHub`. They
belong to the same class; I did not mutate them, and phrases containing those words would close them.

After those additions, the added words left outside every phrase are punctuation, connectors, `<n>`/`<X>`
placeholders, and the UB-3 premise "a tracking parent there is assigned to the operator", whose operative rule
`step 1's assignee discard keeps it out` is already pinned.

Not graded: a negating word inserted directly before a pinned phrase. Presence tests cannot close that class.

The instruction text says what AC-1 to AC-4 require (round 1's substance audit). These findings concern AC-5 and
step 5 (coverage of the change) only.

## Tree

All mutations were restored, and `git -C <WORKTREE> status --porcelain` printed nothing after the last restore. The
probe and the four captures in the main checkout's `tmp/` were deleted. This report is the only file I wrote in the
worktree.

REFUTED F7 F8 F9 F10
