# Review latest — issue #104 — design iteration 01 (aggregate)

The six lanes returned these verdicts:
- spec-review: NOT-READY (2 B)
- test-architect: NOT-TEST-READY (9 B, 10 GAP)
- standards: NOT-READY (2 B)
- best-practice: NOT-READY (1 B)
- security: NOT-READY (1 B)
- devops: NOT-READY (1 B)

That is 16 B in total, which collapse to **13 distinct B after deduplication. No A. Combined A+B is 13.** No finding was rejected or downgraded by the materiality gate, because every B names an acceptance criterion or a failure class and carries an edit that restates or removes text.

## Surviving B (each fixed by restating, never by adding scope)

| Id | Lanes | Defect | Fix |
|---|---|---|---|
| R1 | spec-review B1 | AC-2.1 lacks "none of today's releases applies", so a non-owned PARKED leg with a substantive AWAITING_USER would be refused, contradicting UB-1 | Add the qualifier to AC-2.1 |
| R2 | spec-review B2, test-architect B9 | AC-4.2's oracle expects the template forms (`ci <run>`) to match `PARKED_ON_RE` | Each §5 form, with `<run>` and `<PR>` written as a number, matches; the four template forms as written do not |
| R3 | security B1, devops B1, best-practice B1 | `fleet_ownership` can raise: `Path.is_file` propagates `PermissionError` on 3.9, and `Path.resolve` raises `ValueError` on a NUL in `project`. The dispatcher turns that into an uncounted ABORTED, so the "fault holds the turn, bounded" claim is false | D2: `fleet_ownership` never raises; an `OSError`, `ValueError` or `RuntimeError` in any check fails that check. Restate the Fail-direction bullet. Unit and dispatcher rows: `is_file` raising `PermissionError`, and a NUL in `project` |
| R4 | standards B1 | The new `phase_is_parked` repeats `_phase_is_parked`'s test | `_phase_is_parked` delegates to `phase_is_parked`; UB-6 is unchanged |
| R5 | standards B2 | D6 uses literals and positional calls (`states.field(state, "PARKED_ON")`, `request.get("session_id")`) | Named parameters with `STATE_PARKED_ON` and a hooklib constant for the request's session field |
| R6 | test-architect B1 | The fleet fixture does not exclude today's releases (an empty Status is idle), so AC-1.1 and AC-1.2 pass without the change | State the arena's full field set (`Status: IN_PROGRESS`, `AWAITING_USER: none`, …), each positive case paired with its record-less twin |
| R7 | test-architect B2 | The unresolvable-root cause has no gate test that avoids the real home | Replace `Path.home` with one raising `RuntimeError`, pass no host root, and assert `host_root is None` beside the unreleased decision |
| R8 | test-architect B3 | Fleet-mode normalisation is tested on its negative side only | Exhaustive standard-library product: case × `_`/`-` × outer whitespace is true; the listed near-misses are false |
| R9 | test-architect B4 | The staleness bound is tested in one direction | `now` at beat ± (bound + 1) is stale, and at beat ± bound it is owned |
| R10 | test-architect B5 | The `runs/` rung marker case can pass through the SESSION_ID rung | That rung's state file has no `SESSION_ID:` and no registry entry; whole-value marker assertions |
| R11 | test-architect B6 | Nothing shows `gate_stop_failure` takes the request directory from hooklib | A marker replacement of `resume_requests_dir`, observed in both `gate_stop_failure.run` and `supervisor.requests_dir` |
| R12 | test-architect B7 | AC-3.1's no-environment-variable clause has no test | An `ast` pin: no `environ`, `getenv` or `putenv` in the host-root functions |
| R13 | test-architect B8 | UB-9 covers one gate and no write | A dispatcher recorder case for each single failing field test, and the host-root file set unchanged after every dispatcher case |

## C and D (applied in the same pass, no round of their own)

- **spec-review:** C1 (UB-3 order wording), C2 (D2 prose against the table), C3 (AC-1.6 names PARKED_ON), C4 (P-UB2 includes PARKED inputs), C5 (the `.hook-decisions` path in D7), D1, D2.
- **test-architect:** C1 through C9.
- **standards:** C1 (MIGRATION.md §3, stating why `CONTRACT_VERSION` is not bumped), C2 (one `host_root_or_none`), D1 (named arguments in the listings).
- **best-practice:** C1 (`KeyError` case for `Path.home`), C2 (the JSON size limit, a residual for K1).
- **devops:** C1 (the refusal reason is not logged; restate it or record it as a residual for K1), C2 (the `CONTRACT_VERSION` reason, the same as standards C1).

## Coverage (test-architect)

24 OK and 10 GAP: AC-1.1, AC-1.2, AC-2.1, AC-2.2, AC-3.1, AC-3.4, AC-3.5, AC-4.2, AC-5.2 and UB-9. Each closes with R6 to R13 and R2.
