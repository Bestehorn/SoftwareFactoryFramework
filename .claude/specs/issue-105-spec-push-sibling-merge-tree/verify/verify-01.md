# Verify 01 — issue #105, wave 1 (T-1.1 to T-1.9)

Graded: commit 1815bf672f379cbf81192e12001f6517da795808 (branch issue-105-spec-push-sibling-merge-tree, base 48c7035).
Every mutant ran in a detached scratch worktree `tmp/i105-mutant` at that SHA; the issue worktree was not edited.

## 1. Whole-suite verdict

PENDING ON CI. The branch is not pushed; the CI run of the PR head SHA is the verdict (`evidence/ci-verdict.txt`,
later). No local full suite was run. The neighbour capture `evidence/green/wave-1.txt` was not re-run here.

## 2. Red-for-right-reason audit

`python .claude/hooks/red_for_right_reason.py <worktree>/.claude/specs/issue-105-spec-push-sibling-merge-tree/evidence/red/wave-1.txt`
→ `red-for-right-reason: OK — failure is a genuine assertion/property falsification.` exit 0.
The capture reads `84 failed, 27 passed`. Each failure is an `AssertionError`: a missing phrase, a present old phrase,
an order gap, or `Cut.apply` "occurs 0 times, expected exactly once" for the four new FIX paragraphs. The 27 passes
are the 24 kept-phrase pairs, `test_no_gate_reads_sibling_merge` and the two UB-1 rows of Step 4 and Step 5.
Result: FAILED-TO-REFUTE.

## 3. Kill the mutant

Command for each run: `cd tmp/i105-mutant && python scripts/run_tests.py test/test_remote_sync_texts.py`; then
`git checkout -- .` and an empty `git status --porcelain`. Baseline before the mutants and again after them:
`111 passed`.

| Id | Mutation (sentence deleted) | Result | Rows red |
|---|---|---|---|
| M1 | work-issue Step 5: the probe-and-push sentence (`status --quiet` … `push -u origin '<branch>'` …) | `2 failed, 109 passed` — killed | Step 5 spec push (`ci_outage_mode.py status --quiet`, `exits 1`, `push -u origin '<branch>'`); Step 5 order |
| M2 | Claude orchestrator SIBLING SPECS: "and tells `spec-author` to run no command on the sibling's spec path" | `1 failed, 110 passed` — killed | FIX sibling specs (`no command on the sibling's spec path`) |
| M3 | Claude orchestrator Remote Sync 3b.c: the `merge-tree --write-tree --name-only --no-messages HEAD '<ref>'` line | `2 failed, 109 passed` — killed | Remote Sync; Remote Sync order |
| M4 | Kiro orchestrator Remote Sync 3b.f: "never merge a sibling branch into this one …" | `1 failed, 110 passed` — killed | Kiro Remote Sync (`never merge a sibling branch`) |
| M5 | ci-owns "Commit often; push once": "It is not a batch boundary (…) and starts no CI wait." | `1 failed, 110 passed` — killed | ci-owns push once (`not a batch boundary`, `starts no CI wait`) |
| M6 | delivery.md §2: the GitLab `workflow:rules` / branch-pipeline sentence | `1 failed, 110 passed` — killed | delivery section 2 (`GitLab`, `branch pipeline`, `per-project setting`, `workflow:rules`) |
| M7 | setup-claude Part 13.1b item 4: "Before the first review, the spec on each sibling branch … recorded in the decision log." | `1 failed, 110 passed` — killed | Part 13.1b item 4 P-SIB |
| P1 | work-issue Step 4: "and append one entry to the spec's decision log (…) `Decision:` … `Evidence:` `<branch>@<sha12>` and the sibling's spec path" | **`111 passed` — SURVIVED** | none |
| P2 | Claude orchestrator SIBLING SPECS: the same decision-log entry sentence | **`111 passed` — SURVIVED** | none |
| P3 | work-issue Step 5: "Post the spec-approved note on issue X, … "the spec rides the batch push" with its reason (…)" | **`111 passed` — SURVIVED** | none |
| P4 | Kiro orchestrator SIBLING SPECS (e): "and append, with your `write` tool …, one entry to this spec's decision log (…)" | **`111 passed` — SURVIVED** | none |
| P5 | Inserted `git show '<ref>':spec.md` in Step 4, `create-pr` in Step 5, `# SIBLING_MERGE` in `src/hooks/hooks.py` | `3 failed, 108 passed` — killed | Step 4 (`says 'git show'`); UB-1 Step 5 (`says 'create-pr'`); UB-9 (`['src/hooks/hooks.py'] hold 'SIBLING_MERGE'`) |

All seven requested areas (M1–M7) kill. P1–P4 probe pins whose phrase occurs more than once in its section. Each one
deletes a behaviour the change adds, and the test stays green.

### Surviving mutants

- **R1 (AC-2.4, AC-5.3) — work-issue Step 4 (P1).** D6 pins AC-2.4 with `decision log` and `<branch>@<sha12>` in the
  P-SIB-D row. The base text at 48c7035 already holds `decision log` in the CLASSIFY bullet ("no spec, code, doc or
  decision log settles"; the red capture's Step 4 missing-list omits it). The AC-2.5 sentence ("the decision log does
  not yet name") holds it again, and `<branch>@<sha12>` also appears in the `spec-author` brief sentence. Deleting the
  AC-2.4 instruction leaves every pinned phrase present.
- **R2 (AC-2.4, AC-5.3) — both orchestrators' "SIBLING SPECS while the spec is written" (P2 Claude, P4 Kiro).** The
  same cause applies: `decision log` also sits in the AC-2.5 sentence, and `<branch>@<sha12>` in the brief sentence.
  No pin is specific to the entry (`Decision:` / `Driver:` / `Evidence:`).
- **R3 (AC-1.5, AC-5.3) — work-issue Step 5 (P3).** Design § Correctness Properties pins AC-1.5 in Step 5 with
  `rides the batch push`. That phrase also occurs twice in the spec-push bullet's AC-1.4 sentences ("the spec commit
  rides the batch push in Step 7", "the spec rides the batch push"). Deleting the spec-approved note leaves Step 5 green.
  The orchestrators' AC-1.5 is covered separately, by the FIX notes rows.

## 4. Vacuity scan of `test/test_remote_sync_texts.py`

- Skip/xfail/deselect: Grep `skip|xfail|pytest\.mark\.|assert True|deselect|#\s*def test_` finds only the ten
  `@pytest.mark.parametrize` lines. No skip, xfail, commented test or assert-nothing test.
- Collapse: 111 items collected, which equals the row sum 9+6+18+5+6+1+22+13+6+24+1. Ids come from constants.
- Absence assertions are falsifiable (P5).
- Base-present phrases (each phrase a row pins that the red capture shows was already present at 48c7035):
  - Step 4 `decision log`: this is the cause of R1.
  - Step 5 `Refs #X`: this pins the unchanged commit sentence (AC-1.1 as before). It is no refutation.
  - Step 7 sync and both PR step 1 rows, `code-merge-reviewer`: the base delegation sentence satisfies it. These were
    not mutated, and are recorded rather than refuted. The reaction's pinned `Remote Sync again` brings the Remote Sync
    delegation (UB-6) with it.

## 5. Scope and coverage of the change

`git diff --name-only 48c7035 HEAD` names only the spec directory, the eleven product texts of design § Files,
`docs/design/agents/issue-work-orchestrator.md` and the test. It does not name `src/hooks/gate_tdd.py`,
`templates/githooks/pre-push`, `src/payload/scripts/ci_outage_mode.py` or `clients/claude/docs/run-identity.md` (UB-3,
UB-9). `git diff 48c7035 HEAD` shows that:

- `## Self-check` reads "Before the batch push, confirm" in ci-owns and in setup-kiro 8.34 (T-1.7, T-1.9);
- the design doc's lifecycle `PR` line and "**Remote Sync.**" bullet match D5.6 (T-1.6).

The new lines R1 to R3 name are exercised by no assertion.

## Tree restoration

`git worktree remove --force tmp/i105-mutant` exit 0. `git worktree list` shows only the main checkout (4812df3) and
the issue worktree (1815bf6), and the scratch directory is gone. Both tmp copies of base files are deleted.

At the end, the issue worktree held uncommitted edits by another actor in seven tracked files (`git diff --stat`:
18 insertions, 13 deletions), plus four reviewer `review/*/verify-01.md` files. HEAD was still 1815bf6. None of these
edits are this verifier's, and this grade covers 1815bf6 only. This file is the only one written here.

Verdict: REFUTED
