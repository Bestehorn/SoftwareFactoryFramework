# DevOps / IaC review — VERIFY iteration 01 (implemented diff `9e52239..9b0d08a`)

The change has no IaC, CDK or AWS content. Files were read at HEAD (`9b0d08a`) with `git show`. The working tree
carries one mutant, in `src/payload/scripts/merge_steward.py`; no file under `test/forge*` is mutated.

## Checked and clean

- **The CI jobs collect the race tests.** `git diff --stat 9e52239..9b0d08a -- .github templates` is empty, so the
  `forge` and `forge-gitlab` jobs still run `python scripts/run_tests.py --workers 1 test/forge` and the `test/forge_gitlab`
  equivalent. Both `pytest.ini` files set `python_files = forge_*.py`, which matches `forge_claim_race.py`.
  `test_the_forge_path_collects_every_forge_test` and its GitLab counterpart check that the collected set equals the
  module-level `test_` functions. Local run of the layout and support suites: "89 passed in 104.45s".
  `report` still fails unless both forge jobs succeed.
- **Cleanup.** Every issue, comment, note and label the race modules create lives in the session's
  `ephemeral_repository` / `ephemeral_project`, and the teardown and the leftover sweep delete them. No module
  creates anything outside the run's repository or project. The labels created through `call` in
  `test_claim_check_counts_the_claim_label` are deleted inside the test.
- **No orphaned processes.** On `OSError` or `SubprocessError`, `_invoke_together` stops
  `processes[len(answers):]`: every process that started and was not yet answered is killed, then `communicate()`d.
  Processes already answered were reaped by their `communicate`. Three recorder tests cover this:
  `test_a_process_that_cannot_start_stops_every_started_one`,
  `test_a_process_outliving_the_bound_stops_every_started_one` and
  `test_run_together_kills_every_started_process_when_one_fails`.
- **A leftover claim label on GitHub.** `_retire_hint` prints how to clear it: `release-issue <N> --claim-host <host>`
  for a label that names a claimer, or `call issues/delete-label --path name=sff-claim-<N>` for one that names none.
- **The steward.** `http_json` returns "404 on a DELETE is success" for the deletion of an absent label. The template
  tokens cover label deletion: GitHub `issues: write`; GitLab "role Maintainer, scopes `api`".
- **Rollout.** The only `.claude/` path in the diff is `.claude/specs/issue-101-exclusive-claims/`, so no toolchain
  file changes. `.claude/FRAMEWORK_COMMIT` is `e97ff68… v2026.12.21`, and the installed texts and wrapper stay on that
  release together; the `--run-id` texts exist only in `clients/` and `prompts/`. At promotion, LAYOUT row
  `("src/payload/", "")` installs `scripts/github_api/claim_label.py`. The `not_installed` entries
  `src/payload/scripts/gitlab_api/*` and `src/payload/test/test_github_api_*.py` cover the other new sources, so
  `toolchain_manifest.py --release` raises no `ManifestUnmappedSourceError`.

## Findings

### B1 — A resumed run releases with its own run id and is refused, leaving the claim label live
Severity: B
Location: D10 texts § the definition of `<run id>` (`clients/claude/commands/work-issue.md` Step 2;
`clients/claude/agents/issue-work-orchestrator.md` and `clients/kiro/agents/issue-work-orchestrator.md` SELECT step 4;
both `auto-work.md`; both `close-session.md`; `clients/common/docs/delivery.md`); design.md § D2 (the paragraph "The run id
the texts pass…"); AC-5.2
Defect: Every site defines `<run id>` as "this run's registry-derived `RUN_ID:`". A new session that resumes an
earlier run's issue therefore passes a run id that differs from the one in the claim label. Its RESOLVE release,
its close-session Step 6 release and its close-session reopen-and-re-claim are all refused, so `sff-claim-<N>`
stays live after the issue is closed.
Evidence:
- `src/hooks/gate_session_register.py`: `run_id = sid[:8]`.
- `clients/claude/commands/continue-work.md`: "This session may be a NEW session resuming a PREVIOUS session's
  work. In that case the registry entry keyed by THIS `session_id` is a freshly seeded run", and "Do not adopt the
  other run's directory as your own state dir". The values it carries forward do not include `RUN_ID`.
- `github_api/commands/claim.py` `_release_retires`: `if label.holder != claimer: raise GitHubAPIError(…
  "not releasing; nothing was written" …)`.
- GitLab `issue release`: `_refuse_unless_named(…, outcome=NOT_RELEASED)`.
Material-because: AC-5.2 requires every release to "pass the same run id" as the claim; on the documented
`/continue-work` path it passes a different one. That is wrong-behaviour: the claim label outlives the closed issue
and refuses every later claimer, the reopening session included.
Proposed-edit: at each site listed under Location, replace "this run's registry-derived `RUN_ID`" (and its variants
"this run's `RUN_ID:` in its `resume_state.md`" and "the run's registry-derived id") with "the `RUN_ID` of the run
that claimed the issue: this run's registry-derived one, or, when this session resumes an earlier run's issue
(`/continue-work`), the earlier run's `RUN_ID:` read from that run's `resume_state.md`". In design.md D2, replace
"The run id the texts pass is the run's registry-derived id" with "The run id the texts pass is the registry-derived
id of the run that claimed the issue, which a session resuming that run's issue reads from the earlier run's
`resume_state.md`".

### C1 — GitLab's start refusal does not say how to clear the claim
Severity: C
Location: `src/payload/scripts/gitlab_api/commands/issue.py` § `NOT_CLAIMED`, `_refuse_unless_named`
Defect: A start refused by a claim label ends "not claimed, nothing changed". GitHub's refusal prints
`release-issue <N> --claim-host <host>`, or for a label that names no claimer the `call issues/delete-label`
command. GitLab's `NOT_RELEASED` names `--claim-host <host>`, which does nothing for a label that names no claimer.
The design's Operability section is met, since the refusal names the holder, but an operator on GitLab has to look
up the command.
Proposed-edit: when the label names a claimer, end the start refusal with "; `issue release <iid> --claim-host
<host>` retires it, only when it is abandoned". When it names none, end it with "; only `call
plan#delete-a-project-label --path label_id=sff-claim-<iid>` frees it". This follows `_retire_hint` in
`github_api/commands/claim.py`.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
A: 0 B: 1 C: 1 D: 0
