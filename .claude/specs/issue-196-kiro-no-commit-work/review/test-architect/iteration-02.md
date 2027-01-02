# Test lane — design iteration 02 (delta), issue #196

## Prior findings

- A1 — RESOLVED. § Text pins "Loading" and § End to end "The world" register each by-path module in `sys.modules`.
  Loaded here that way (venv Python): `test_no_commit_work_texts.py`, `test_kiro_no_commit_texts.py` and
  `e2e_kiro_no_commit.py` all exec; every helper and constant the design names exists, `RULE_8_SECTION` included.
- B1 — RESOLVED. I wrote the C2/C4/C7 statements as bullets (part replaced, then statement) and ran the twin's `_units`,
  `_in_order` and `_holds` on them. All of these hold: KT1's "ledger row", KT2's group (one sentence, in order), KT5's
  two sentences and its failure path, KT7's `KEPT_ITEMS` + `PUSHES_NOTHING` at all six sites, KT9's "leaving out every
  pipeline", KT10's `END_STATE` and `LOOP_CLAUSE`, and KT11. KT6 does not hold (B3).
- B2 — RESOLVED. The C2 rows hold KT8's "first pushed", "no push and no pull request" and `AWAITING_USER`, and KT10's
  QUEUE, HAND_OFF, MERGE_CLEANUP, RESOLVE, "sibling branch" and "does not hold the push".
- C1, C2, C3, C4, D1 — applied.

## New findings

### B3 — KT6's phrase order contradicts the statement AC-2.7 requires
Severity: B
Location: design.md § Testing strategy KT6; § C2 MERGE_CLEANUP step 2; § C6 Step 6's removal sentence
Defect: KT6 reads "no-commit mode", "not run", "carried install", "excluded" in one sentence. The KT module reuses the
twin's `Row`, whose `together` is in order (`Row.gaps` → `_in_order`). But both statements say "this removal is not run
in the no-commit mode; … carried install … excluded", which is AC-2.7's own word order. Run here, `_in_order` is False
for both statements and True once the first two phrases are swapped.
Material-because: AC-2.7. Built as designed, KT6 stays red at the wave's green run, and `tests-must-not-fail.md` forbids
relaxing it.
Proposed-edit: KT6 "one sentence each: "not run", "no-commit mode", "carried install", "excluded"; each still holds
today's `git worktree remove`".

### B4 — KT8 leaves PROOF_GATE's "no push" unpinned, and its "pushes nothing" is held by another bullet
Severity: B
Location: design.md § Testing strategy KT8; § C2 rows PROOF_GATE, FIX
Defect: The consolidated security B1 fix says "KT8 pins both" (the FIX and PROOF_GATE rows). KT8 holds no phrase of the
PROOF_GATE row. KT10 reads only its verdict clause ("pre-push hook", "#179"). KT8's "pushes nothing" is a section-level
phrase, and the Close-out bullet holds it. So a text whose PROOF_GATE pushes before the disclosure check passes KT8, and
so does one that drops "IMPLEMENT's batch boundary pushes nothing".
Material-because: AC-5.2 ("first pushed at PR step 3"): a push ahead of `get --disclosure` goes untested.
Proposed-edit: KT8 replace `"pushes nothing", "the branch's first"` with `together, in order: "PROOF_GATE", "runs no
push"; together, in order: "IMPLEMENT's batch boundary", PUSHES_NOTHING, "the branch's first"`. Run here, both groups
are held by the C2 rows written as bullets.

### B5 — AC-2.8's exception keeps the local lock, and no pin reads it
Severity: B
Location: design.md § Testing strategy KT5, KT7; § Traceability AC-2.8
Defect: AC-2.8 (restated by DL-017) makes AC-2.5's failure path the one exception: it "removes the worktree and its
branch and keeps the local lock". KT5 pins the removal and `git branch -D`, and KT7 pins only the name "PREPARE's
failure path". C2 PREPARE's "the local lock is kept" is read by no row. A text that releases the lock there passes, and
the loop then takes X again and the same refusal recurs (DL-014).
Material-because: AC-2.8, the exception's lock clause is untested.
Proposed-edit: KT5's failure path adds "the local lock is kept" after "not on the issue". KT5's Criteria add AC-2.8, and
the Traceability AC-2.8 row reads "KT5, KT7".

### C5 — Three sentences outside the section lack the key KT14 reads
Severity: C. Location: § C4 Non-negotiable 3 and Exit 1; § C2 "The SESSION verdict" CAN CLOSE bullet. As written,
NN3's sentence (C2's SELECT sentence, which holds `LOCAL_LOCK_ONLY`), Exit 1's sentence (which holds `END_STATE`) and
the CAN CLOSE head sentence (`END_STATE`, per KT10) hold no "no-commit", so KT14 fails on them. Edit: C4's lead-in
becomes "Each statement opens with "In a no-commit install,""; C2's CAN CLOSE bullet becomes "The `SESSION: CAN CLOSE`
head counts an end-state row as delivered in a no-commit install."

### C6 — KT10's "not run" is held by either of two bullets
Severity: C. Location: KT10. The PR step 5 bullet and the QUEUE/HAND_OFF/MERGE_CLEANUP/RESOLVE bullet each satisfy
"not run" for the other. Edit: in place of the section-level "not run", use together, in order: ("PR step 5", "not
run") and ("QUEUE", "HAND_OFF", "MERGE_CLEANUP", "RESOLVE", "not run"). Both are held by the C2 bullets (run here).

### C7 — KT11 can pass with the committed `/goal` wording deleted
Severity: C. Location: KT11. "The sentence holding … also holds" passes vacuously when no sentence holds the committed
wording, and no test under `test/` reads "implemented and closed" (Grep: no matches). Edit: KT11 first asserts that
continue-work and 8A.5 each hold exactly one sentence with `/goal continue to work until the current issue is
implemented and closed`.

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
| AC-2.7 | KT6 | GAP (B3) |
| AC-2.8 | KT7 | GAP (B5) |
| AC-3.1 to AC-3.6 | KT1, KT2 | COVERED |
| AC-4.1 to AC-4.5 | KT3, KT4 | COVERED |
| AC-5.1 | KT10 | COVERED |
| AC-5.2 | KT8 | GAP (B4) |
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

Verdict: NOT-READY — NOT-CLEAN (0 A, 3 B); 3 C, 0 D; 41 covered, 3 gap (AC-2.7, AC-2.8, AC-5.2, each closed by its B edit).
