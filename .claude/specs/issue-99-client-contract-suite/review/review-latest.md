# Review — design iteration 01 (consolidated by the conductor)

Artefacts reviewed: `requirements.md`, `design.md` at commit 12a8516. Lanes: spec-review (5 A, 1 B), test-architect
(1 A, 9 B; NOT-TEST-READY), standards (0 A, 2 B), best-practice (0 A, 1 B), security (CLEAN), devops (CLEAN).

Combined after dedupe: **A = 5, B = 13 → A+B = 18.** No finding was rejected or downgraded by the materiality gate:
every A/B names a criterion or a failure class and carries a concrete edit.

## Surviving A

1. Guard forbids the processes AC-2.4, AC-1.2 and UB-3 need (spec-review A1 = test-architect A1 = standards C8): patch
   sockets, credential opens and a `claude` argv only; the full `Popen` ban stays on the conftest load (AC-1.3).
2. `hooks.py registration` writes `__pycache__/` under the clone's `.claude/hooks/` (spec-review A2): the AC-2.2 oracle
   allows `__pycache__/` paths only.
3. UB-1's oracle is red on unchanged code (spec-review A3): no import of a `test/` module, no import of or literal
   naming `fleet_support`, `client_contract`, `forge_ephemeral`.
4. `message.usage` both flattened away and required (spec-review A4): flatten `message` one level for
   `assistant`/`user`.
5. The held session's prompt names a run-time path while plans are module constants (spec-review A5): a path relative
   to the clone.

## Surviving B

1. `RELIED_ON` keyed by (assumption, signal) (spec-review B1).
2. AC-2.1 machine check: AST rule on the conftest fixture and the single `provision` (test-architect B1).
3. AC-2.2 expected set derived independently of `hook_files` (test-architect B2).
4. No `result` event raises; AC-3.4 oracle covers it (test-architect B3).
5. AC-4.1 ordering: AST rule, last statement `assert not problems`, every `log_verdict` before it (test-architect B4).
6. AC-4.2: AST rule, `RELIED_ON` only reaches `expectation_problem` (test-architect B5).
7. `settings-again` judged and logged before the `session-id` precondition (test-architect B6).
8. Probe refusal path: `identity_problem`, `session_problem` and their negative tests (test-architect B7).
9. No `continue-on-error` on the job or a step (test-architect B8).
10. AC-10.1 oracle covers rule 1's clause (test-architect B9).
11. Helper loading stated for all three contexts (suite, capture hook under `-I`, default tests) and the deviation
    flagged (standards B1; also spec-review C2, C3, test-architect C3).
12. Reuse `cdk.accounts.load_accounts` and `cdk.settings` by absolute import instead of a second reader (standards B2).
13. The held wait must not run in the background: `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` in `H`'s settings env and a
    precondition that no wait call sets `run_in_background` (best-practice B1).

## C and D (apply in the same pass; restate, never add)

- spec-review: C1 `steward_queue` is module-scoped; C4 AC-7.4 recipe checks `AWS_EC2_METADATA_DISABLED`; C5 test lists
  agree with the mapping; C6 per-signal result lines; D1 `cdk/settings.py` imports.
- test-architect: C1 non-empty collection and exit 0; C2 name `io.open`, `os.open`; C4 process starts covered, `"claude"`
  by equality, non-empty `PLANS`; C5 log an upper bound beside the held lower bound; C6 stub exit got the exception;
  C7 `\bsecrets\b` scan; C8 one line per signal, refuted if any; C9 add `ci.yml` to UB-5's diff check; C10 as
  spec-review C4.
- standards: C1 JSON keys as shared constants; C2 keyword-only signatures and named calls; C3 a suite base error with
  `details=None`; C4 the `project-specific.md` edit moves to the first wave; C5 state that `GITHUB_PATH` is
  job-scoped on an ephemeral build, or start the binary by path; C6 reuse a `sys.modules` entry only for the same file;
  D1 `-X utf8` or "command-and-args shape"; D2 `test/test_payload_shapes.py`.
- best-practice: C1 a refuted §6.5 verdict carries the lower-bound qualifier; C2 Node 20 actions → Residuals; D1 the
  AWS SDK rules cite the SDK source, not docs.
- security: C1 fork approval named in "Trigger surface" and a Residuals line (the repository's policy read
  `first_time_contributors` on 2026-12-29); C2 "Secrets" states that a root session can read the clone's token file
  and that no approved tool reaches the network, deny rule → Residuals; C3 install only the suite's packages.
- devops: C1 a red-run cause for a job that never gets a build (webhook deliveries, log group); C2 GitHub fails a job
  queued over 24 hours, correct the residual; C3 a cancelled run stops its build; C4 the probe before `pip install`;
  C5 `shell: bash` for `pipefail` on the installer step; C6 a cancelled pending PR run is re-run by its worker;
  D1 as spec-review D1.
- conductor: requirements AC-5.3 names the header as `gate_session_register.py` writes it (restatement); requirements
  Residuals' first line is answered by DL-005 (remove).

## Coverage (test-architect)

GAP: AC-2.1. WEAK: AC-2.2, AC-2.4, AC-3.4, AC-4.1, AC-4.2, AC-5.4, AC-8.6, AC-8.7, AC-10.1, UB-3. All others COVERED.
