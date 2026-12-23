# Review — latest (issue #94)

## Iteration 1 — design and tasks together

| Lane | Verdict | A | B | C/D |
|---|---|---|---|---|
| spec-review | READY | 0 | 0 | 4 C, 1 D |
| test-architect | NOT-READY | 0 | 5 | 7 C, 1 D |
| standards | NOT-READY | 0 | 1 | 7 C, 1 D |
| best-practice | READY | 0 | 0 | 2 C |
| security | READY | 0 | 0 | 2 C |
| devops | NOT-READY | 0 | 1 | 3 C |

Material: 7 B across 3 lanes. All 7 are fixed by restating text; none adds scope.

- test-architect B1 to B5: oracles that cannot fail. Fix: scripted passes create the lock directory, positive controls for AC-2.1 and AC-2.2, a row for an unopenable `waits.lock`, a fake `datetime` for the UTC check, a lone-surrogate label.
- standards B1: positional standard-library calls in the design's spellings. Fix: keyword spellings, plus one sentence listing the positional-only functions.
- devops B1: `Popen` children can outlive a failed test. Fix: each child stops itself within a bound, the waiter runs with `run --timeout`, and a `finally` kills and reaps every child.

Applied as well: every C and D except the three below.

Not applied, with reasons:
- standards C1 (`pathlib` in place of `os.stat`/`os.replace`): the rule bans `os.path`. The design works on descriptors and goes through the module's `os` seam, so it keeps `os.*` and says why in one sentence.
- standards C3 (literal keys in `_write_info`): resolved by leaving `_write_info` untouched. It no longer takes `UTC_STAMP_FORMAT`, so this change does not touch the `.info` writer.
- standards C6 (the public `False` result as a sentinel): rejected. A refused attempt is the ask's own contract (issue AC-4), and the private pair's semantics carry over unchanged under UB-1. It is not an error signal.

## Iteration 2 — delta review of commit 26e9111

| Lane | Verdict | Iteration-1 findings | New A/B |
|---|---|---|---|
| test-architect | READY | 13 closed | 0 (1 C, 1 D, applied by the orchestrator) |
| standards | READY | 6 closed, 3 ruled | 0 |
| devops | READY | 4 closed | 0 |

The other three lanes were READY at iteration 1, with no material findings. The spec is approved at iteration 2 with 0 A and 0 B. Residuals: design.md § Residuals.
