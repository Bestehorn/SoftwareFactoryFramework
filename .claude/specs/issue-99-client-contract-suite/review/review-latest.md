# Review — design iteration 02 (consolidated by the conductor)

Delta reviewed: `requirements.md`, `design.md`, 12a8516..60401ab. Lanes: spec-review (0 A, 1 B), test-architect (0 A,
2 B; NOT-TEST-READY), standards (CLEAN), best-practice (0 A, 2 B), security (0 A, 1 B), devops (0 A, 1 B).
Every iteration-01 finding of every lane is RESOLVED.

Combined after dedupe: **A = 0, B = 5 → A+B = 5.** No finding was rejected: each names a check that passes on a
defect or an instruction that leaks a secret, with a restating edit.

## Surviving B

1. The credential guard misses the built-in `open()` and, on Python 3.10, `pathlib` (security B1 = best-practice B3;
   spec-review C1). In AC-1.3 and UB-3, patch `builtins.open`, `io.open`, `os.open` and `pathlib.Path.open`, each
   refusing any path under `credentials/`, as `test/test_forge_support.py` `OPEN_TARGETS` does.
2. A `Monitor` watch satisfies the held session's precondition without waiting (best-practice B2): the precondition
   counts only `tool_use` blocks named `Bash`, and the held wait must be one of them.
3. The no-job-log diagnosis prints the webhook URL (devops B1 = spec-review B1): drop `call repos/list-webhooks`; read
   the hook id from the repository's Settings, Webhooks page as `docs/aws-runner.md` "Verify" does, then
   `call repos/list-webhook-deliveries --path hook_id=<id>`.
4. `expectation_problem` is tested only on matching verdicts (test-architect B1): add to its oracle a pair of
   mismatches (`proven` against relied-on `refuted` and the reverse), each giving one problem naming its pair.
5. The AC-1.3 guarded load reuses modules the default collection already imported (test-architect B2): before the
   guarded load the test removes `fleet_installed_clone`, `forge_ephemeral` and the `framework_installer` entries from
   `sys.modules` (monkeypatch, restored afterwards), so their import runs under the guard.

## C and D (apply in the same pass; restate, never add)

- AC-2.4's "no wrapper or forge call": state that under the guard the only processes the subject starts run
  `git ls-files` or `hooks.py registration` (security C1 = spec-review C2).
- "Secrets": WebFetch reaches a built-in set of preapproved documentation domains without approval; restate the
  "no approved tool reaches the network" sentence (best-practice C3).
- Requirements Residuals: a job queued past GitHub's self-hosted limit is cancelled, not failed (best-practice D2).
- Deviations: a line for the narrowed `pip install pytest pytest-xdist` against `ci.yml`'s `-e ".[dev]"` (standards C1).
- Type notations with positional arguments, `SessionRun(...)`, `InstalledClone(...)`: write them as named fields
  (standards D1).
- Collection's last sentence: `cdk.accounts`, `cdk.settings` and `cdk.errors` import only the standard library and each
  other (standards D2 = spec-review D2).
- The AST rules over `contract_*.py` fail on zero modules (test-architect C1); the AC-4.1 assert rule names its scope
  (test-architect C2); a test that fails if `settings-again` is judged after the `session-id` precondition
  (test-architect C3); the AC-2.1 rule names the context manager of its `with` block (test-architect C5).
- `session_problem` takes the run and gives a problem when `run.result` raises `ContractSessionError` or has
  `is_error` true; AC-8.6's oracle uses both (spec-review C3 = test-architect C4).
- Verdict lines: "a failed precondition fails the scenario with no verdict for the signal it guards; verdicts judged
  before it stay logged" (spec-review C4).
- The layout test's Components row and Testing Strategy name every id the mapping gives it, AC-8.7 included
  (spec-review D1 = test-architect D1).

## Coverage (test-architect)

WEAK: AC-1.3 (B5), AC-4.2 (B4). No GAP. All other AC and UB ids COVERED.
