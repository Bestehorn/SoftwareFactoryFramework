# Evidence report — issue #174: the companion repository holds the work products

Branch `issue-174-companion-work-products`. Tier M. Spec: `requirements.md`, `design.md`, `tasks.md`; decisions
DL-001..DL-035 (`decisions/decision-log.md`).

## Criterion → test → capture → verdict

Suites: C `src/payload/test/test_install_mode_companion.py`; S `src/payload/test/test_framework_settings.py` and the
gate suites of D11 (`gate_tdd`, `gate_spec_stop` with a root record); T `test/test_companion_texts.py` (Rule 9 of
`prompts/setup-claude.txt`, the bound branches of the command and agent texts); E the end-to-end check
`test/e2e_installer/e2e_companion.py` (CI job `installer-e2e`, both runners).

| Criteria | Tests | Captures | Verdict |
|---|---|---|---|
| AC-1.1–1.4 (create or bind the companion, `show`, the bind refusals) | C, S, T, E | red/wave-1,3; green/wave-1,3, verify-rework-1, merge-32b910c; verify/rework-1-r2 | green |
| AC-2.1–2.4 (work products written and committed in the companion) | C, S, T, E | red/wave-1,2; green/wave-1,2, merge-32b910c; verify/rework-2-r1b,r3b | green |
| AC-3.1–3.3 (pushed to the companion, never to the target) | C, E | red/wave-2,3; green/wave-2,3; verify/rework-1-r3, rework-2-r3b | green |
| AC-4.1–4.2 (the target ref of a spec) | C, E | red/wave-2; green/wave-2, merge-32b910c | green |
| AC-5.1–5.2 (move a stage-1 install) | C, E | red/wave-3; green/wave-3; verify/rework-1-r1, rework-2-r1b, rework-2-r2b | green |
| AC-6.1 (the end-to-end check) | E | red/wave-3; green/wave-3, verify-rework-1, merge-32b910c | green |
| Unchanged behaviour | S, T and the existing suites of the touched scripts and gates | every green capture | green |

`merge-32b910c.txt`, after the trunk merge of #209: 596 and 337 passed in the affected suites, and 7 passed in
`e2e_companion.py`.

## Verification

- adversarial-verifier iteration 01: REFUTED R1–R3 (surviving mutants W3-M2 read-back compare, W3-M11 root-record
  check, W2-M10 failed push taken as pushed). Closed by test rows in 9f937b6 (DL-033).
- adversarial-verifier iteration 02: R1–R3 closed; REFUTED R1b (the bind's path batches), R2b (the second ignore
  check), R3b (a commit on no branch). Closed by test rows in bb937ac (DL-034).
- The trunk merge 1bf09d6 (DL-035) took #209's Rule 8 wording into `test/test_companion_texts.py`; nothing else
  conflicted.
- adversarial-verifier iteration 03 on 1bf09d6: VERIFIED. Every mutant of R1b, R2b and R3b is killed
  (`evidence/verify/reverify-03-*.txt`); two further non-crashing variants of the R3b refusal also fail their row; no
  skip, xfail or weakened assertion in the rework; the restored tree is green (64 passed).
- Not covered by a row of T: task 1.6's rewording of the `scripts/install_mode.py` entry in the "Shipped Python"
  lists of `prompts/setup-claude.txt` and `templates/README.md`. `test/test_install_mode_texts.py` still checks that
  both lists name the script.
- One findings-ledger row from the merge review: a companion with a `.claude/hooks/hooks.py` from before #209 gets no
  `setup_hooks.py`, so session start would report the git hooks as not enabled; not observed.

## CI

PR #220, `ci` run 52992709605 (`pull_request`) on head 1068d7b6aed7ed4f2e1408d37727cd1e7829f761, the merge of trunk
e9e7367: completed, success (`evidence/ci-verdict.txt`). Every job succeeded: verify (lint, types, security, tests),
e2e, forge, forge-gitlab, installer-e2e on ubuntu-latest and windows-latest, report. Both `installer-e2e` legs ran
`test/e2e_installer/e2e_companion.py` with 7 passed and none skipped, 35 passed in `test/e2e_installer` each.
`git diff origin/main --name-only` names no install path of `config/toolchain.json` `files`.
