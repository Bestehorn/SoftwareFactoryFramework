# Test architect — design review, iteration 03 (delta)

## Iteration-02 findings

- B7 — RESOLVED: P-MT-D now holds "`--body-file`, `issue comment <iid> --body`, `never merge a sibling branch`";
  D3 step 3b.e reads "GitHub `comment-issue` with `--body-file` (…), GitLab `issue comment <iid> --body`". The pin
  ends in `y`, so TOKEN_TAIL `(?![\w-])` rejects "issue comment <iid> --body-file", and GitHub's `comment-issue`
  never holds "issue comment".
- C6 — RESOLVED: Orders read "work-issue Step 5 — `git -C <worktree> commit`, `python scripts/ci_outage_mode.py
  status --quiet`, `exits 1`, `push -u origin '<branch>'`, `any other exit`; both FIX spec push paragraphs — `own
  commit`, the probe, `exits 1`, `push -u origin '<branch>'`, `any other exit`; both PR steps 1 and work-issue Step 7
  sync — `merge: direct`, `Hold the batch push`". C8 tightens the last row.
- C7 — RESOLVED: P-MT-D holds `holds only letters, digits`, `consists of letters, digits`, `_, - and /`, `and <n>
  more`; D3 step 3b.c reads "consists of letters, digits, `.`, `_`, `-` and `/`, any other is counted: `and <n>
  more`".

## Delta check

Matched with the precedent's `_plain` / `_phrase_re` (`test/test_framework_follow_texts.py`: backticks dropped, `**`
kept, whitespace folded; TOKEN_HEAD / TOKEN_TAIL only at a `\w` end) and its order walk
(`test/test_framework_update_check_texts.py` `_order_gaps`: each phrase searched from the end of the previous match):

- `issue comment <iid> --body`: absent from both Remote Sync blocks today; the only "issue comment" in either
  orchestrator is the Subcommands paragraph's "comment-issue (issue comment)", which lacks "<iid> --body" (red).
- `holds only letters, digits`: D3 3b.b's plain "<slug> holds only letters, digits, ., _ and -" matches it; no text
  under `clients/` holds it today (red).
- `consists of letters, digits`, `_, - and /`: 3b.c's plain "consists of letters, digits, ., _, - and /" holds both
  (`_` is `\w`, so TOKEN_HEAD applies, and it follows a blank); the branch filter's plain "., _ and -" holds neither,
  so the pins tell the file-name rule from the ref filter. No "and /" occurs under `clients/` today (red).
- No new pin spans a bold mark: D4 item 4's plain "**One open, merge: direct → it goes first.** Hold the batch push."
  matches both order phrases with the `**` outside them.
- work-issue Step 5 order: today's cut holds `git -C <worktree> commit` (the commit bullet) and none of the probe,
  `exits 1`, `push -u origin '<branch>'` or `any other exit` (red at the probe). A D1-faithful passage names each once
  in row order; the new title "Commit and push the spec artifacts" holds no later phrase. The swaps "exits 1 → push
  nothing; any other exit → push -u origin '<branch>'" and "exits 0 → push -u origin '<branch>'; exits 1 or any other
  exit → nothing" both fail the walk. `exits 1` cannot match "exits 11".
- FIX spec push orders: the start `SPEC PUSH at spec approval` is absent today, so `Cut.apply` fails (red); PR step
  3's "push -u origin <branch>" is unquoted and outside the FIX cut.
- PR steps 1 and Step 7 sync orders: today's cuts (orchestrator "1. **Integrate remote changes …", work-issue "-
  Remote Sync the worktree once more, rebase on the latest …") hold neither `merge: direct` nor `Hold the batch push`
  (red); `Hold the batch push` occurs in no text today, and `merge: direct` only in orchestrator PR steps 5 to 8 and
  work-issue Step 8, outside the cuts. D4 names `merge:
  direct` once, in item 4, before "Hold the batch push"; item 3's "no hold:" and item 4's "records the hold" do not
  match `Hold the batch push`, so a D4-faithful prose passage passes.

### C8 — The hold order row catches one of the two mode swaps
Severity: C
Location: design.md § D6 "Orders"; § D4 items 3, 4
Defect: with the row `merge: direct`, `Hold the batch push`, the swap written direct-first ("merge: direct → go on;
merge: steward → Hold the batch push") passes, because the walk anchors on `merge: direct` and finds the hold after it;
only the steward-first swap fails.
Proposed-edit: both PR steps 1 and work-issue Step 7 sync — `merge: steward`, `merge: direct`, `Hold the batch push`
(D4's items 3 and 4 in their order: either swap then fails the walk, a passage in D4's order passes).

### D1 — The new order rows are not traced to the criteria they serve
Severity: D
Location: design.md § D6 Tests table; § Acceptance Criteria Mapping
Defect: the Step 5 / FIX spec push rows serve AC-1.2 and AC-1.4, and the hold rows AC-3.5, but
`test_the_steps_come_in_their_order` lists "AC-1.1, AC-2.1, AC-3.1", and the mapping rows "AC-1.2, AC-1.3, AC-1.4" and
"AC-3.5, AC-3.6" do not name it.
Proposed-edit: its Criteria cell reads "AC-1.1, AC-1.2, AC-1.4, AC-2.1, AC-3.1, AC-3.5"; both mapping rows add
`test_the_steps_come_in_their_order`.

## Coverage

| Criterion | Test (D6) | Status |
|---|---|---|
| AC-1.1 to AC-1.5 | spec push, order, opens-a-PR | COVERED |
| AC-1.6 | test-merge, replaced | COVERED |
| AC-2.1 to AC-2.5 | sibling specs, order | COVERED |
| AC-3.1 to AC-3.3, AC-3.7, AC-3.8 | test-merge, replaced, order | COVERED |
| AC-3.4 | test-merge (note transport on both forges, file-name rule) | COVERED |
| AC-3.5, AC-3.6 | reacts, order | COVERED |
| AC-4.1 to AC-4.3 | push-once, delivery | COVERED |
| AC-5.1 to AC-5.4 | module, CI tests leg | COVERED |
| UB-1, UB-2, UB-4 to UB-7, UB-9 | opens-a-PR, unchanged, no-gate | COVERED |
| UB-3, UB-8, UB-10 | verifier diff, `test_tdd_gate.py`, CI | COVERED |

Verdict: READY
A=0 B=0 C=1 D=1
