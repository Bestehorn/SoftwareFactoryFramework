# Review — latest (design iteration 01, issue #168)

Panel (6 lanes, one dispatch): spec-review-agent NOT-CLEAN (1 A, 1 B); test-architect NOT-CLEAN (0 A, 3 B),
NOT-TEST-READY (52 OK, 3 GAP); standards-reviewer NOT-CLEAN (0 A, 1 B); best-practice-reviewer NOT-CLEAN (0 A, 2 B);
security-reviewer CLEAN; devops-iac-reviewer NOT-CLEAN (0 A, 1 B).

Materiality gate: every A/B names an acceptance criterion or a failure class and carries a concrete edit; none
rejected or downgraded. Deduplicated: standards B1 = best-practice BP1-1; test-architect B2 = spec-review B1.

Combined A+B after dedupe: 7 (1 A, 6 B).

## A/B to fix (apply each lane's Proposed-edit; the lane file is the text)

| id | lane source | site | defect |
|---|---|---|---|
| F1 (A) | spec-review A1 | design D14, update.txt step 2 sentence | "already current" never fires with a left-to-merge path |
| F2 (B) | test-architect B2 + spec-review B1 | Testing Strategy "Shipped layout"; AC-1.1 | shipped `kiro` and `shared` rows have no oracle |
| F3 (B) | test-architect B1 | Testing Strategy "Checksum oracle"; AC-3.5 | no Windows check of raw installed bytes |
| F4 (B) | test-architect B3 | fixture `snapshot`; AC-1.4 | snapshot omits `.git/` outside the cache |
| F5 (B) | standards B1 + best-practice BP1-1 | Git calls "Process"; D9 | output streams must be temporary files, never pipes |
| F6 (B) | best-practice BP1-2 | End-to-end "Projects"; `make_project` | `__pycache__/` makes the update worktree unclean |
| F7 (B) | devops B1 | Git calls "Process"; AC-10.1 property; Operability | git failure reason dropped; source must read `<source>` |

## C/D to apply in the same pass (restate, tighten, delete; never add a requirement)

- test-architect C1–C7; standards C1–C5 (C5: a residual line only); best-practice BP1-3, BP1-4; devops C1–C4 (C4 as
  an Operability recovery sentence); security C1, C2 (the existing `checked_path` rule, applied also to lock paths);
  spec-review C1–C5, D1–D3.

## Rejections

None.

## Coverage (test-architect)

52 OK, 3 GAP: AC-1.1 (F2), AC-1.4 (F4), AC-3.5 (F3).
