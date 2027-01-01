# Test lane — design iteration 03 (delta), issue #196

Method: I wrote the changed statements as bullets, each in its design shape: the section's rows as "part replaced, then
statement" with sub-bullets for PR step 3. I also wrote PREPARE step 2 with its failure-path sub-bullets, MERGE_CLEANUP
step 2 and close-session Step 6 with the AC-2.7 sentence, C4's sites with the "In a no-commit install," lead-in, the
SESSION verdict's CAN CLOSE and Now bullets, and the two `/goal` sentences. Then I ran `_units`, `_in_order`, `_holds`
and `_plain` of `test/test_no_commit_work_texts.py` on them (venv Python, module loaded by path and registered in
`sys.modules`). Each pin was checked twice, once as written and once with the pinned clause removed.

## Prior findings

- B3 — RESOLVED. KT6 now reads "not run", "no-commit mode", "carried install", "excluded". `_in_order` is True in one
  sentence at MERGE_CLEANUP step 2 and at close-session Step 6, and False for the iteration-02 order at both sites.
  Both sites still hold `git worktree remove`.
- B4 — RESOLVED. KT8's groups ("PROOF_GATE", "runs no push") and ("IMPLEMENT's batch boundary", `PUSHES_NOTHING`, "the
  branch's first") are each held by their own bullet. Drop "It runs no push" from PROOF_GATE, or "pushes nothing" from
  the FIX row, and the group is False. No other bullet satisfies either group, the Close-out row's "pushes nothing"
  included.
- B5 — RESOLVED. KT5's failure path holds "the local lock is kept" in the PREPARE step 2 cut, and drops it when that
  sub-bullet is removed. The PREPARE step 2 text of today holds no such phrase. KT5's Criteria and the Traceability
  AC-2.8 row both name AC-2.8 (KT5, KT7).
- C5 — APPLIED. With C4's lead-in, the NN3 and Exit 1 sentences hold `no-commit`. So do the CAN CLOSE sentence ("counts
  a `pull request open — target CI green` row as delivered in a no-commit install") and the Now value's gloss. KT14
  finds no unkeyed sentence at NN3, Exit 1, the SESSION verdict or PREPARE step 2. KT2 holds at NN3, and KT10's CAN
  CLOSE bullet holds `END_STATE`.
- C6 — APPLIED. KT10's ("PR step 5", "not run") and ("QUEUE", "HAND_OFF", "MERGE_CLEANUP", "RESOLVE", "not run") are
  each True. Each group is False when its own bullet's "not run" is removed, so neither bullet covers for the other.
- C7 — APPLIED. KT11 holds at continue-work and at 8A.5: each has exactly one sentence with the committed `/goal`
  wording, and that sentence holds "no-commit install" and then `END_STATE`. It fails at both sites when the committed
  wording is removed. KT14 finds no unkeyed sentence at either site.
- Consolidated spec B1 (KT8 "awaits no run"): the FIX-row sentence "IMPLEMENT's batch boundary pushes nothing and
  awaits no run: …" holds the phrase, and no other sentence of the section does. It fails when the clause is removed.
- Consolidated security C2 (KT8's ("any other exit", "no push and no pull request", "standard error")): the PR step 3
  "Any other exit" sub-bullet holds it.

## New findings

### C8 — The keep rows' "keeps the local lock" is read by no pin
Severity: C. Location: design.md § Testing strategy KT7; § C2 Close-out row, § C4 Non-negotiable 5, § C7 § 8.29
worktree bullet. Spec D1 added "and keeps the local lock" to these three exception clauses, and DL-017 says every keep
statement carries the exception. KT7 reads only "PREPARE's failure path" there. Run here, changing that clause to
"releases the local lock" at any of the three sites still passes KT7. § 8.29 is a site AC-2.8 names. The acting
instruction, PREPARE step 2, is pinned by KT5 (B5), so this does not gate. Edit: in KT7, replace "the section,
non-negotiable 5 and § 8.29 also "PREPARE's failure path"" with "the section, non-negotiable 5 and § 8.29 also,
together, in order: "PREPARE's failure path", "keeps the local lock"". Run here, all three statements as written hold
the group.

## Coverage

| Id | Tests | Covered |
|---|---|---|
| AC-1.1 | KU1 (property), KU2, KE2 | COVERED |
| AC-1.2 | KU3, KU4, KU5 | COVERED |
| AC-1.3 | KU1, KU6, KE2 | COVERED |
| AC-1.4 | KU2, KE2 | COVERED |
| AC-1.5 | KU7 | COVERED |
| AC-2.1 | KT5, KE2, KE4 | COVERED |
| AC-2.2 | KT5, KE2 | COVERED |
| AC-2.3 | KE2, KE3 | COVERED |
| AC-2.4 | KU1, KE2 | COVERED |
| AC-2.5 | KT5, KT7 | COVERED |
| AC-2.6 | KE4 | COVERED |
| AC-2.7 | KT6 | COVERED |
| AC-2.8 | KT5, KT7 | COVERED |
| AC-3.1 to AC-3.6 | KT1, KT2 | COVERED |
| AC-4.1 to AC-4.5 | KT3, KT4 | COVERED |
| AC-5.1 | KT10 | COVERED |
| AC-5.2 | KT8 | COVERED |
| AC-5.3, AC-5.5 | KT9 | COVERED |
| AC-5.4, AC-5.6, AC-5.7 | KT10 | COVERED |
| AC-5.8 | KT10, KT11 | COVERED |
| AC-6.1 | KT1, KT4, KT7 | COVERED |
| AC-6.2 | KT7, KT10 | COVERED |
| AC-6.3 | KT10 | COVERED |
| AC-6.4 | KT12 | COVERED |
| AC-6.5 | TXT-9, TXT-18 (changed) | COVERED |
| AC-7.1 | KE1 to KE4 | COVERED |
| AC-7.2 | KT13; `installer-e2e` verdict | COVERED |
| UB-1 | KT6, KT11, KT12, KT14, TXT-17; three modules unchanged | COVERED |
| UB-2 | KE1 | COVERED |
| UB-3 | KU7; `test_install_mode_worktree.py`, `test_no_commit_work_texts.py` unchanged; diff path list | COVERED |
| UB-4 | KT5 claim-gate row; `src/hooks/tests/` unchanged | COVERED |
| UB-5 | TXT-7, TXT-8 | COVERED |

Verdict: TEST-READY — CLEAN (0 A, 0 B); 1 C, 0 D; 44 covered, 0 gap.
