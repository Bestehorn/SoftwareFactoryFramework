# Evidence report — issue #95: `/framework-update` and the update run, ask or automatic

Branch `issue-95-framework-update-command`, PR 156. Tier M (DL-001). Design approved at iteration 03 (DL-013),
tasks at iteration 02 (DL-014), verify rework 1 (DL-015).

## Criteria and their proof

| Criteria | Tests | Captured in |
|---|---|---|
| AC-1.1 to AC-1.3, AC-2.1 to AC-2.6, AC-3.1 to AC-3.7, AC-5.3 to AC-5.5, UB-3, UB-7 | `src/payload/test/test_framework_update_issue.py` (T-1.1), `src/hooks/tests/test_gate_filing.py::test_hold_issue_body_is_allowed` (T-1.2) | red: `red/wave-1-script.txt`; green: `green/wave-1.txt`, `green/rework-1-mode-status.txt` |
| AC-3.3 failure paths (verify V-1): the PR create failing after the push, the temporary directory refused, a failed `git worktree remove` | `test_mode_failure_leaves_no_worktree`, rows `the-pr-create-fails-after-the-push`, `the-temporary-directory-cannot-be-made`, `worktree-remove-fails-after-set-value-refuses` | `green/rework-1-mode-status.txt`, `verify/mutant-rework-1-*.txt` |
| AC-3.7 both operator labels | `test_status_line[waiting-for-approval-and-needs-the-operator]` | `green/rework-1-mode-status.txt` |
| AC-1.4, AC-4.1 to AC-4.9, AC-5.1, AC-5.2, AC-6.1 to AC-6.5, UB-1, UB-2, UB-6 | `test/test_framework_update_command_texts.py` (T-1.3) and the text suites that read an edited file | red: `red/wave-1-texts.txt`; green: `green/wave-1.txt`, `green/rework-1-texts.txt` |
| AC-7.1 on both forges | `test/forge/forge_framework_update_ask.py`, `test/forge_gitlab/forge_framework_update_ask.py` (T-2.1, T-2.2) | layout: `green/wave-2.txt`, `green/rework-1-layout.txt`; run: `ci-verdict.txt` (CI `forge`, `forge-gitlab`) |
| UB-4, UB-5 | the check's and the wrappers' suites unchanged; the empty-diff final checks | `green/wave-1.txt`; CI `verify (tests)` |

E2E: the forge-facing ask modules run in the pipeline's `forge` and `forge-gitlab` jobs against ephemeral `sff-test-*`
repositories; no human step.

## Red, green and the checks

- Red, wave 1: `red/wave-1-texts.txt` (27 failed, 93 passed, every failure an assertion) and `red/wave-1-script.txt`
  (67 failed, 144 passed).
- Green, wave 1: `green/wave-1.txt` (1395 passed, exit 0). Wave 2: `green/wave-2.txt` (22 passed, the layout suites).
- Rework 1: `green/rework-1-mode-status.txt` (69 passed: every `mode`, `status` and docstring row),
  `green/rework-1-texts.txt` (625 passed), `green/rework-1-layout.txt` (22 passed), `green/rework-1-map-cap.txt`
  (the map under its cap, 1 passed), `green/rework-1-checks.txt` (`run_checks.py --group lint --group types --group
  security`: 5 passed, 0 failed).
- The toolchain-path diff and the wrapper/hook/check-source diff against `origin/main` print nothing (UB-4, UB-5).

## CI

`ci-verdict.txt`: run 51597492559 on daaba35, all seven jobs success; `forge` and `forge-gitlab` 49 passed each, the
ten ask tests of each module collected and passed; `verify (tests)` 7115 + 1055 passed. The rework head 0298dff:
run 51614700305, all seven jobs success; `forge` and `forge-gitlab` 49 passed each; `verify (tests)` 7119 + 1055 passed.

## Review and verification

- VERIFY lanes, iteration 01: test-architect, standards, security and devops READY (`review/*/verify-01.md`); their
  C/D findings applied in rework 1 except STD-C2 and STD-D1, declined in DL-015, and STD-C3, a ledger row.
- Adversarial verifier, iteration 01: REFUTED V-1 (AC-3.3 failure paths untested); nine mutants killed
  (`verify/mutant-*.txt`), `verify/full-suite.txt`. Iteration 02 (rework 1): VERIFIED, V-1 resolved; the rows green
  in `verify/rework-1-rows.txt` (14 passed); eight of nine mutants killed (`verify/mutant-rework-1-*.txt`, plus the
  implementer's `verify/mutant-rework-1-mode-pr-create.txt`); the survivor is V2-1/V2-2, graded C, a ledger row
  (DL-016).

## Findings ledger

Committed with the spec (654ae69): "update-issue operator verbs", "update-issue approve/skip", "session-start update
line", "framework-update mode", "update run clone", "update-issue skip"; #93's "update-step list reads" and
"update-issue take" are cited, not re-added. Verify adds "forge update suites" (STD-C3) and "update mode clean-up"
(V2-1, V2-2).

## Residuals

`design.md` § Residuals. Two issue items stay open: the shipped paths gate waits on the operator's answer to Q-001
(asked on the issue at claim); approval by a comment from the operator's account moved to #128 (recorded on the issue
2026-12-24).
