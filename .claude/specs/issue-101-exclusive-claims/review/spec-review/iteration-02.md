# Spec review — issue #101, design iteration 02 (lane: spec-review; delta fc81e98..5856347)

## Iteration-01 findings

| Id | Status | Evidence |
|---|---|---|
| B1 | RESOLVED | D4: a `404` on the retire "writes nothing more and exits 0"; AC-3.1, AC-3.4 restated; D6 drops "There is no takeover race"; R6 names the stale-issue-read window; Data flow row; golden release case "a retire answering `404` (no further write)". The `404` is not a resent DELETE of this release: `github_api/transport.py` `send` retries only a rate-limit refusal, `gitlab_api/transport.py` only a `429`. GitLab's retire by the read's `id` also spares a newer label. |
| B2 | RESOLVED | D3 step 3 applies only the assignee test of `_claim_is_held_by_another` (`claim.py`: `any(login != me ...)` is its own first test); the in-progress label without the login goes to step 4, whose "Names this claimer" row reaches step 7, so AC-1.4's re-run completes. |
| B3 | RESOLVED | D10 and AC-5.2 now name `clients/claude/rules/issue-tracking.md` Claiming and the `prompts/setup-kiro.txt` issue-tracking text; `test/test_wrapper_verb_instructions.py` already addresses `SETUP_KIRO`, so the new PRESENT row can be written. |
| B4 | RESOLVED | D8 last bullet and requirements § Tests whose expectation changes carry `(STEP_6_CLAUDE, "issue label-remove")` → `(STEP_6_CLAUDE, "issue release")`; no `STEP_6_KIRO` row names `label-remove` (`PRESENT_ROWS`, `ABSENT_ROWS`). |
| B5 | RESOLVED | D9 `test_retire_by_host` ends with the new claimer's plain release (AC-3.1); Testing Strategy forge line and the Mapping row list AC-3.1. |
| C1 | APPLIED | D10 Step 8 and RESOLVE release after the close; AC-5.2 "(then after the close)". Neither release verb checks the issue's state (`claim.py` `cmd_release_issue`, `issue.py` `release_issue`), so the release after the close runs. |
| C2–C6, D1 | APPLIED | D7 (`merge_steward.py` `http_json` docstring "404 on a DELETE is success"); D9 bounded re-read; D8 and requirements `c_only` rule (the parity test compares stdout, exit code and non-`GET` requests, `test_github_wrapper_fork_parity.py` docstring); Overview (#89); AC-1.5; D8 table. |

Nothing was rejected: DL-010 to DL-014 adopt each finding.

## A

None.

## B

None.

## C

- C1 — Residual not named. `src/hooks/gate_claim.py`'s block message tells the agent to claim with
  `{wrapper} issue start {issue}`, without `--run-id`. The ask's AC-4 and UB-1 keep the gate unchanged, so a claim
  made from that message is run `unnamed`. The texts' `--run-id` start then refuses it as another claimer's (AC-2.1),
  and their `--run-id` release refuses to retire it (AC-3.2), so it stays live until a retire-by-host. No artefact
  says so. Edit (Residuals; the author words it to fit the section): "R8: the claim gate's block message
  (`gate_claim.py`, unchanged per AC-4 and UB-1) names `issue start <N>` without `--run-id`; a claim made from it is
  run `unnamed`, and only a release without `--run-id` or a retire-by-host frees it."

## D

- D1 — requirements AC-5.2 and design D10 call the `prompts/setup-kiro.txt` text the Claiming text's "copy". It is
  the steering's own sentence in its "Metadata (set what the host supports)" bullet ("`issue release` to drop a claim
  you can't act on now"), and that bullet is the section the new PRESENT row has to address. Edit: "the Claiming text
  of `clients/claude/rules/issue-tracking.md` and the Metadata bullet of the issue-tracking steering in
  `prompts/setup-kiro.txt`".

CLEAN

Verdict: READY
A: 0 B: 0 C: 1 D: 1
