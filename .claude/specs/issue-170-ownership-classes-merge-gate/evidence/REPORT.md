# Evidence report — issue #170, ownership classes, three-way merge and the paths gate

Capture paths are relative to `evidence/`. Wave N's tasks are N.x; F.1 ran in wave 5. Each red capture fails on
assertions (`red_for_right_reason.py` printed `OK` for waves 1 to 5); each green capture passes with no skip and no
xfail. Verifier ids: iteration 1 mutants W1-A..W5-D (`verify/REPORT-verifier.md`); gap findings F-1..F-6, closed by
the gap tests of 76b1942 (`verify/gap-tests-*.txt`, `verify/REPORT-verifier-02.md`).

| Criterion | Tasks | Red / green | Verifier | Verdict |
|---|---|---|---|---|
| AC-1.1 | 2.1, 3.3, F.1 | wave-2, wave-3, wave-5 | not refuted | PASS |
| AC-1.2 | 1.1, 2.2, 3.3, 4.1, 5.1 | waves 1-5 | W2-B, W4-B killed; F-6 (Y1, Y2, R1, R2, S5) gap tests | PASS |
| AC-1.3 | 3.1, 3.3 | wave-3 | not refuted | PASS |
| AC-1.4 | 3.2 | wave-3 | not refuted | PASS |
| AC-1.5 | 2.1, 3.4 | wave-2, wave-3 | W2-A killed; F-5 (L1..L8) gap tests | PASS |
| AC-2.1 | 3.1, 4.1, F.1 | wave-3, wave-4, wave-5 | not refuted | PASS |
| AC-2.2 | 3.1, 4.1 | wave-3, wave-4 | not refuted | PASS |
| AC-3.1 | 3.1 | wave-3 | not refuted | PASS |
| AC-3.2 | 1.4, 5.1, F.1 | wave-1, wave-5 | W1-E killed | PASS |
| AC-3.3 | 1.4, 5.1 | wave-1, wave-5 | W5-A, W5-B killed | PASS |
| AC-3.4 | 3.1 | wave-3 | not refuted | PASS |
| AC-3.5 | 5.2 | wave-5 | not refuted | PASS |
| AC-4.1 | 1.3, 2.2, 2.3, 5.1, F.1 | wave-1, wave-2, wave-5 | W1-C/D, W5-C killed | PASS |
| AC-4.2 | 1.3, 5.1 | wave-1, wave-5 | F-2 (K1), F-3 (S1..S4, S6) gap tests | PASS |
| AC-4.3 | 5.1 | wave-5 | W5-D killed | PASS |
| AC-5.1 | 3.1, 3.3, F.1 | wave-3, wave-5 | W3-B killed | PASS |
| AC-5.2 | 3.1, 3.3, F.1 | wave-3, wave-5 | W3-A killed | PASS |
| AC-5.3 | 3.3 | wave-3 | not refuted | PASS |
| AC-5.4 | 3.3 | wave-3 | W3-C killed | PASS |
| AC-6.1, AC-6.2 | 3.1, 4.1, F.1 | wave-3, wave-4, wave-5 | W4-A killed | PASS |
| AC-7.1 | 2.1 | wave-2 | F-4 (O1..O7) gap tests | PASS |
| AC-7.2, AC-7.3 | 1.2, 3.1, 4.1 | wave-1, wave-3, wave-4 | W4-C killed | PASS |
| AC-8.1 | 1.7, 1.8 | wave-1-hooks | not refuted | PASS |
| AC-8.2 | 1.5, F.1 | wave-1-hooks, wave-5 | W1-A killed | PASS |
| AC-8.3 | 1.5, F.1 | wave-1-hooks, wave-5 | W1-G killed | PASS |
| AC-8.4 | 1.5, F.1 | wave-1-hooks, wave-5 | not refuted; both routes' words pinned (debf17d) | PASS |
| AC-8.5 | 1.5, 1.6, 2.4, F.1 | wave-1-hooks, wave-2, wave-5 | W1-F killed; F-1 (G1..G3) gap tests | PASS |
| AC-9.1 | 4.2 | wave-4 (the search shows `open`, then `promoted #170`) | failed to refute | PASS |
| AC-10.1..AC-10.5 | F.1 | wave-5 (`test/e2e_installer` 14 passed); `verify/e2e.txt` 14 passed | failed to refute | PASS |
| UB-1..UB-9 | as `review/test-architect/verify-01.md` | the waves' green captures | failed to refute | PASS |
| UB-10 | every suite | CI run 52781737441, `verify (tests)` (`regress/ci-52781737441-3bc6b58.txt`) | whole suite green in CI | PASS |

## Verification

- Adversarial verifier, iteration 1: 19 of 20 per-wave mutants killed; the survivor W1-B is equivalent. 29 mutants of
  added lines no test executed all survived: `REFUTED F-1..F-6`.
- Gap tests (76b1942): `verify/gap-tests-green.txt` 308 passed on the real code; with all 29 mutants applied at once
  `verify/gap-tests-mutated.txt` shows every new case failing (71 + 1) and no earlier test failing; restored.
- Iteration 2 (`verify/REPORT-verifier-02.md`): each of the 29 mutants applied alone at cfe9bf5 and killed only by
  the gap tests named after it (`verify/verify-02-<id>.txt`); restored tree 203 + 1 passed; no vacuous test:
  `VERIFIED`. UB-10 stays owed by CI.
- VERIFY panel, iteration 1: one B (standards: `structured_in_trees` duplicated `release.structured_is_read`), fixed
  in debf17d with the C and D text items; best-practice, security, devops, test-architect and spec-review READY.
  Iteration 2 standards: READY, its C and D items applied in cfe9bf5. Declined: standards C2 of iteration 1 (DL-037).
  Routed to the findings ledger: the gate's case-exact lock lookup, and the promotion step for
  `templates/framework-entries/*`.
- `run_checks.py --group lint --group types --group security` at 76b1942: ruff, ruff-format, mypy, bandit and
  detect-secrets all PASS.

## CI

- Run 52781737441 on `3bc6b58` (PR #210): `completed`, `success`. All nine jobs passed, including `verify (tests)`
  (the whole suite, UB-10) and both `installer-e2e` legs (`regress/ci-52781737441-3bc6b58.txt`).
- Before the push, the branch merged issue 171's tip (226b795, DL-039 and DL-040) and origin/main 8be0fa8. The push
  had waited on the clone's hooks: the system Code Defender hooks refused it until `scripts/setup-hooks.sh` set the
  local `core.hooksPath` to `.githooks`.
- CI runs for this batch: 1 (target 1), plus the run of the commit that records it.

## Diff

`git diff --stat origin/main...3bc6b58`: 175 files changed, 27374 insertions, 270 deletions. 65 files lie outside the
spec directory: the installer package (`lock.py`, `ownership.py`, `planning.py`, `commands.py`, `structured.py`,
`overlays.py`, `layout.json`), the paths gate and its registration, `templates/framework-entries/`, the texts and their
tests, and the end-to-end script.
