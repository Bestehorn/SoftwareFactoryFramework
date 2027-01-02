# Review — issue #196, tasks iteration 01 (consolidated)

Lanes: spec-review READY (0A 0B 3C 2D), test-architect TEST-READY (0A 0B 3C; 44 of 44 criteria covered, no gaps).
Combined A+B at tasks iteration 01: 0. The design was approved at iteration 03.

## Non-material, applied by restating the tasks (no scope added)

- KT14 (spec C1, test C1) — out of "Passes before"; red with every KT row but KT13.
- KU7 and KT12 (test C2) — KU7 one case per `--client` value; the KT12 descriptor clause dropped from "Passes before".
- Task 1.2 (test C3) — the placed paths' bytes are read from the worktree right after the install step, before removal.
- F.1 (spec C2, C3, D2) — the map edit is committed with the ledger rows; the CI verdict is captured to
  `evidence/regress/`; the installer end-to-end suite is named once.
- Task 1.3 (spec D1) — names the `_parser` help text that design C1 says names the Kiro roots.

Verdict: APPROVED — tasks iteration 01; next wave 1.
