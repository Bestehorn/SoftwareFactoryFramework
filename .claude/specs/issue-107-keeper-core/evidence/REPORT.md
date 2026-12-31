# Evidence report — issue #107: the keeper core

Branch `issue-107-keeper-core`. Tier L. Spec: `requirements.md`, `design.md`, `tasks.md`; decisions DL-001..DL-046
(`decisions/decision-log.md`).

## Criterion → test → capture → verdict

Suites: K `src/payload/test/test_fleet_keeper.py` (with `fleet_keeper_fixtures.py`); L `test/test_layout.py`,
`test/test_e2e_layout.py`, `test/test_client_contract_layout.py`; E the end-to-end check `test/e2e/e2e_keeper.py` (CI
job `e2e`, through `run_checks.py --group e2e`).

| Criteria | Tests | Captures | Verdict |
|---|---|---|---|
| AC-1.1–1.5 (one keeper per host, the host lock, the highest release keeps, delegation) | K, E | red/wave-2,5; green/wave-2,5, verify-rework-2 (`test_a_delegation_ignores_interrupts_and_forwards_sigterm`) | green |
| AC-2.1–2.9 (the tick loop, heartbeat, host conditions, deadline, `status`, stop, `tick`) | K, E | red/wave-3,4,5; green/wave-3,4,5, verify-fix (abandoned ticks count as failing) | green |
| AC-3.1–3.4 (safe mode, thresholds from the host config) | K | red/wave-4; green/wave-4, verify-fix (leave threshold), verify-rework-2 (a failed project fails the tick) | green |
| AC-4.1–4.4 (rebuildable cache and event log, read-only tracker, skipped projects) | K | red/wave-3,4; green/wave-3,4 | green |
| AC-5.1–5.6 (imports, hooks location, discovery, adapters, forge client, runtime interface) | K | red/wave-1,2,5; green/wave-1,2,5, verify-fix (forge contract), verify-rework-2 (hooks from another location) | green |
| AC-5.7 (the end-to-end check) | E, L | red/wave-5; green/wave-5, verify-fix, verify-rework-2 | green |
| AC-5.8 (client-contract triggers on keeper PRs) | L | red/wave-3; green/wave-3 | green |
| UB-1–UB-6 (unchanged behaviour) | the diff (no `src/hooks/`, wrapper, installer layout or harness file), L | all green captures | green |

## Verification

- verify-01 lanes on 44324e3: security, best-practice and devops READY (C findings only); standards NOT-READY (B1 forge
  contract duplicating adapter.py, B2 positional arguments, B3 four commit subjects over 72 characters);
  test-architect NOT-READY (B1 abandoned ticks, B2 leave threshold). Fixed in 1c73bbe (DL-045); the subjects were
  rewritten before the first push. C findings: two findings-ledger rows, one comment on #111, design wording.
- adversarial-verifier iteration 01 on 1c73bbe: REFUTED R1–R3 (54 of 58 mutants killed; every red capture red on an
  assertion; no skipped or vacuous test). Closed by test rows in b444a1c (DL-046).
- adversarial-verifier iteration 02 on b444a1c: VERIFIED. The four survivors W1-m6, W2-m5, W2-m6 and W4-m12 each fail
  their new rows (`evidence/verify/reverify-02-*.txt`); on Windows W2-m5 is caught by the fake-POSIX cases, and on a
  POSIX runner by the real-module case too; `release.py` and `stages/project_state.py` are fully covered; no skip or
  weakened assertion in the rework.

## CI

- PR #219: the first push (fb53682) started no run, because GitHub saw the union-merged ledger as conflicting with the
  trunk; the trunk merge 23ad27e (DL-047) cleared it.
- Run 52970467342 (`ci`) on 23ad27e: success, all ten jobs (`ci-verdict.txt`). `verify (tests)` 10873 passed; `e2e`
  collected `test/e2e/e2e_keeper.py` and `e2e_session_hooks.py`, 2 passed on Ubuntu (the POSIX stop path);
  `installer-e2e` 28 passed on Ubuntu and on Windows; `report` success.
- Run 52970467347 (`client-contract`) on 23ad27e: success (AC-5.8).
- CI runs of the change: one, green.
