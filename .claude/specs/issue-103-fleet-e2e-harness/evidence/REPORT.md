# Evidence report — issue #103 (PR #213)

The change: `test/e2e/fake_claude.py`, a fake `claude -p` client that runs the project's real hooks from the
settings files as the documented client does. It covers SessionStart, UserPromptSubmit, PreToolUse with its blocking
reason, PostToolUse, Stop with continuations up to a cap, and StopFailure on an API error. It writes the stream-json
transcript and refuses a script it cannot honour. `test/e2e/e2e_session_hooks.py` drives one fleet session through it
against a throwaway `sff-test-*` repository, and the `e2e` job of `.github/workflows/ci.yml` runs it, with `report`
judging it.

## Test-first, per wave

| Wave | Red (right reason) | Green |
|---|---|---|
| 0 — stubs | none (stubs only) | wave-0-green.txt: 3 passed |
| 1 — the fake's arguments, script, hooks and stream | wave-1-red.txt: 19 failed | wave-1-green.txt: 341 passed |
| 2 — the scenario, the conftest's one-process rule, the map | wave-2-red.txt: 32 failed | wave-2-green.txt: 438 passed |
| 3 — the CI job and the layout pins | wave-3-red.txt: 25 failed | wave-3-green.txt: 379 passed |

Every red capture fails on assertions only (`red_for_right_reason.py` OK; verifier iteration 03, step 4).
`rebase-green.txt` (379 passed) is the run after the rebase onto `origin/main`.

## Whole suite and the end-to-end check

CI run 52881103744 on head afd808d: completed, success, 10 of 10 jobs, `e2e` and `report` among them
(`ci-verdict-4.txt`). This is task F.1's evidence. Runs 52860923799 (`ci-verdict-2.txt`) and 52873764461
(`ci-verdict-3.txt`) came before it. The latter's three attempts were red only in `forge`, on GitHub HTTP 500s to
fixture writes this change does not touch. Issue #215 is the recovery.

## Adversarial verification

- **Iteration 01** REFUTED AC-1.1 AC-1.3 AC-1.7 AC-2.1 AC-2.3 AC-2.4. The fake's refusal, matcher, turn-limit and
  append branches had no row. These were closed by rows that each kill the verifier's probe mutant (DL-009, `verify-fix-green.txt`: 144
  passed).
- **Iteration 02** REFUTED AC-1.1 AC-1.3 AC-2.1 AC-2.3 AC-2.4 with survivors N1 to N4. They were closed with every other
  uncovered refusal branch, found by a branch-coverage run: 33 of 33 mutations killed. The fake now also refuses state text
  UTF-8 cannot encode (DL-011, `verify-fix2-green.txt`: 180 passed).
- **Iteration 03** REFUTED AC-1.3 AC-1.6 E2E with survivors S1 (a timed-out entry not killed), S2 (only the first
  blocking reason) and the empty-result default. Each was closed by a row that fails on its mutant (DL-012,
  `verify-fix3-green.txt`: 183 passed). E2E was the forge 500, answered by the green run above.
- **Iteration 04** VERIFIED (`review/adversarial-verifier/verify-iteration-04.md`). S1, S2 and the empty-result default
  are each killed by their row, the timing row fails when the hook never runs, and run 52881103744 is green on
  afd808d.

## Review lanes at VERIFY

- security: READY (iteration 01).
- test-architect: READY (iteration 01).
- standards: NOT-READY at iteration 01 (B1, positional call sites), fixed in DL-009, then READY at iteration 02.

## Residuals

The AWS deployed-runner verifier stays a local command, not a CI step (DL-002). The live scenario is mutated only by
CI's `e2e` job, since the worktree holds no forge credential (verifier iteration 03, Limit).
