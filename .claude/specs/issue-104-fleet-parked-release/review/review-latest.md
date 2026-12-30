# Review latest — issue #104 — tasks iteration 01 (aggregate)

The design was approved at design iteration 03 (see git history of this file).

Verdicts:
- spec-review: READY (0 A, 0 B; 3 C, 1 D)
- test-architect: NOT-TEST-READY (0 A, 1 B; 4 C, 1 D; coverage 34 OK, 0 GAP)

**Combined A+B is 1.**

## Surviving B

| Id | Lane | Defect | Fix |
|---|---|---|---|
| T1 | test-architect B1 | Task 1.1 expects the registry's `state_dir` to be exactly `runs/<marker>`. `_upsert_registry` writes a trailing slash, so passing that test would mean dropping the slash, which regresses UB-5 | Restate 1.1's expected values: seeded `STATE_DIR: runs/<marker>`, registry `state_dir` `runs/<marker>/`, slash kept |

## C and D (applied in the same pass)

- **test-architect:**
  - C1: the default host root under a replaced `Path.home` that returns a directory.
  - C2: the staleness bound is twice the tick deadline.
  - C3: the source pin compares constants by equality.
  - C4: AC-3.1 in 3.2's Validates.
  - D1: the Coverage table's IMPL cells.
- **spec-review:**
  - C1: the same site as test-architect C3; docstrings are excluded.
  - C2: the Tick deadline's source is named.
  - C3: the same as test-architect C4.
  - D1: 1.3 traces AC-3.5 and UB-11.

## Tasks iteration 02

The test-architect lane re-reviews the delta for T1. Spec-review was READY, and the delta only restates text in existing
tasks.
