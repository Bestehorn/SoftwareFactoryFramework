# Tasks — issue #101: make issue claims exclusive across hosts

Tier: M. Inputs: `requirements.md`, `design.md`. Expected label names, descriptions and claim records are the test's
own literals.

Red for the right reason: a `claim_label.py` copy is loaded by path in the test body after asserting the file exists
(`test_github_api_comment_marker.py` `_load_by_path`); a new attribute is read after an `assert hasattr(...)`; a
golden or GitLab case is red on its exit code, output, `writes` or requests. No red run fails on collection.

## Wave 1 — the claim label module, the steward and the forge harness

Capture, red then green: `python scripts/run_tests.py src/payload/test/test_github_api_claim_label.py
test/test_github_api_claim_label_properties.py src/payload/test/test_merge_steward.py test/test_forge_support.py
test/test_forge_gitlab_support.py`; green adds `test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py
test/test_github_wrapper_coverage.py test/test_gitlab_api_properties.py` (the standard-library gates).

- [x] T1 TEST: both `claim_label.py` copies (parametrized) byte-identical and, by `ast`, importing neither package nor
  anything relative; by examples, `claimer_of(description=description_of(claimer=c)) == c`, `description_of` at both
  caps within GitHub's description limit, `claimer_of` `None` for a description outside `CLAIM_DESCRIPTION_RE` or
  naming an over-cap id, `claimer_host` and `claimer_run` raising `argparse.ArgumentTypeError` outside the pattern or
  past the cap; `CLAIM_LABEL_PREFIX` and `CLAIM_RUN_DEFAULT` equal literals; a formatted `CLAIM_RECORD_FORMAT` never
  matches the steward's `CLAIM_STARTED_RE` and, marked by its package's `comment_marker.marked_text`, carries the
  marker once — Files: `src/payload/test/test_github_api_claim_label.py` — Depends: none — Validates: AC-1.5, AC-3.6,
  UB-5, UB-6
- [x] T2 TEST: Hypothesis, both copies loaded by path in each body: P4's round trip over valid claimers drawn from the
  test's own alphabet and caps; invalid ids (a space, `=`, a line break or a non-ASCII letter, a leading `.`, `_` or
  `-`, one past the cap) refused by `claimer_host` and `claimer_run` and read as none by `claimer_of`; nothing
  generated from `CLAIMER_ID_RE` — Files: `test/test_github_api_claim_label_properties.py` — Depends: none —
  Validates: AC-1.5, UB-6, P4
- [x] T3 TEST: each adapter built as `recording_adapter` builds it, its recorder answering the label `DELETE` with `{}`
  (`http_json`'s answer to a `404`) and the GitHub issue `GET` with assignees, then none: `issue_release_claim` sends
  `DELETE /labels/sff-claim-<N>` first, then today's requests in order (GitHub the issue `GET`, the label removal, the
  assignees' `DELETE` when there are any; GitLab the one `PUT`); `ms.CLAIM_LABEL_PREFIX` equals the literal — Files:
  `src/payload/test/test_merge_steward.py` — Depends: none — Validates: AC-3.6, UB-5
- [x] T4 TEST: `_invoke_together` (`test/forge/ephemeral.py` under `forge_ephemeral`), `subprocess.Popen` replaced by
  a recorder as `_fake_subprocess_run` replaces `subprocess.run`: each argv a list, no `shell`, no `env`, every start
  before the first `communicate`, each bounded by `SUBPROCESS_TIMEOUT_SECONDS`, answers in argument order; a start
  raising `OSError` or a `communicate` raising `TimeoutExpired` kills every started process and finishes its
  `communicate()`, no `wait()`, then raises `ForgeCommandError`; `SubprocessWrapperRunner.run_together` starts each
  argument list as `run` starts it (the interpreter, `-X` and the marker, `PRODUCT_WRAPPER`, in the runner's
  directory) — Files: `test/test_forge_support.py` — Depends: none
  — Validates: AC-1.1
- [x] T5 TEST: GitLab's `SubprocessWrapperRunner.run_together`, same recorder: each argument list started as `run`
  starts it, decoded with `STDOUT_ERRORS` and `STDERR_ERRORS`, `Invocation`s in order, the kill-and-finish path —
  Files: `test/test_forge_gitlab_support.py` — Depends: none — Validates: AC-1.1
- [x] T6 IMPL: `claim_label.py` per D2, standard library only, one text in both packages — Files:
  `src/payload/scripts/github_api/claim_label.py`, `src/payload/scripts/gitlab_api/claim_label.py` — Depends: T1, T2
  — Validates: AC-1.5, AC-3.6, UB-5, UB-6, P4
- [x] T7 IMPL: `merge_steward.py` per D7: `CLAIM_LABEL_PREFIX` beside `COMMENT_MARKER`; both adapters'
  `issue_release_claim` delete the claim label first, then today's steps — Files: `src/payload/scripts/merge_steward.py`
  — Depends: T3 — Validates: AC-3.6, UB-5
- [x] T8 IMPL: D9 Concurrency: `_invoke_together` beside `_invoke` and `SubprocessWrapperRunner.run_together(*,
  argument_lists)`; GitLab's `run_together` reusing it through `_REUSED` and decoding as its `run` does — Files:
  `test/forge/ephemeral.py`, `test/forge_gitlab/ephemeral.py` — Depends: T4, T5 — Validates: AC-1.1

## Wave 2 — the claim verbs of both wrappers

Capture, red then green: `python scripts/run_tests.py src/payload/test/test_github_wrapper_compat.py
test/test_github_wrapper_fork_parity.py src/payload/test/test_gitlab_wrapper_compat.py`; green adds
`test/test_github_wrapper_coverage.py test/test_gitlab_api_properties.py`.

- [x] T9 TEST: the golden claim cases, flat and nested (`words`), routes for `issues/get-label`, `issues/create-label`,
  `issues/create-comment` and `issues/delete-label`, `--host`, `--run-id` and `c_only` exactly where D8 says:
  `_start_cases` per D3 — acquire (label, the claim record's literal marked text, issue writes), re-claim writing
  nothing, `--strict`, another holder and a label naming no claimer each with and without `--force`, a lost race, a
  lost answer, a create error with the label absent on the re-read, `exit-0/already-yours-writes-nothing` renamed
  `exit-1/legacy-claim-refused`, your assignment without the in-progress label refused with no write, `--force` over a
  legacy claim, an unverified claim; `_release_cases` per each D4 row and its "none" variants, a retire answering
  `404` (no further write), the retire before the issue step; `_claim_check_cases` open and closed against the label,
  the in-progress label and an assignee, and a label read failing other than `404` (exit 1) — Files:
  `src/payload/test/github_wrapper_fixtures.py` — Depends: none — Validates: AC-1.1 to AC-1.5, AC-2.1, AC-2.2, AC-3.1
  to AC-3.5, AC-4.1, UB-1, UB-3, UB-4, UB-6, P2, P3, P5
- [x] T10 TEST: D8's defaults, `socket.gethostname` monkeypatched to a fixed name: `resolve_claimer` answers it and
  `unnamed`; a name outside the pattern and one past the host cap each make the start exit 1 naming `--host`, no
  write; a start given neither option creates the label with the literal description `host=<the fixed name>
  run=unnamed`, and a release given neither option, reading a label of that description, retires it and exits 0; a
  value outside the pattern or past its cap given to `--host`, `--run-id` or `--claim-host`, flat and nested, exits 2
  with `argument <option>:` on standard error and no request — Files: `src/payload/test/test_github_wrapper_compat.py`
  — Depends: none — Validates: AC-1.5, UB-2, UB-6
- [x] T11 TEST: `ParserAddition(spelling, argument, reason)` and `PARSER_ADDITIONS` (`--host`, `--run-id` on both start
  and both release spellings, `--claim-host` on both release spellings); `test_the_parsers_match_option_by_option`
  asserts the product has each and sets it aside, as `_set_deviations_aside` does — Files:
  `test/test_github_wrapper_fork_parity.py` — Depends: none — Validates: AC-1.5, UB-2
- [x] T12 TEST: GitLab: `start_exchanges` and the start cases (acquire; re-claim; another holder; a label naming no
  claimer; a legacy claim, the in-progress label alone and the token's user's assignment alone, each refused with no
  write; create `409`, the re-read naming another; a create error, the re-read naming this claimer; a create error,
  the label absent); `issue-release` per each D4 row and its "none" variants (retire by the read's `id`, then one
  `PUT` keeping the other assignees' ids, or `[0]`; a retire answering `404`, no further write); `claim_check_cases`
  with the label's read in every case and a case claimed by the label alone; `test_issue_start_refusals` with the
  label's exchanges; a bad `--host`, `--run-id` or `--claim-host` value exits 2 with `argument <option>:` on standard
  error and no request; the defaults as T10 — Files:
  `src/payload/test/test_gitlab_wrapper_compat.py` — Depends: none — Validates: AC-1.1 to AC-1.5, AC-2.1, AC-2.2,
  AC-3.1 to AC-3.5, AC-4.1, UB-1 to UB-4, UB-6, P2, P3, P5
- [x] T13 IMPL: GitHub per D2 (colour, `resolve_claimer`), D3 (`carries_legacy_claim`), D4, D5, D8 (`type`
  `claimer_host`/`claimer_run`, default `None`; release's own adder); refusals raise `GitHubAPIError`; docstring and
  help follow — Files: `src/payload/scripts/github_api/commands/claim.py` — Depends: T6, T9, T10, T11 — Validates:
  AC-1.1 to AC-1.5, AC-2.1, AC-2.2, AC-3.1 to AC-3.5, AC-4.1, UB-1 to UB-4, UB-6
- [x] T14 IMPL: GitLab per D2, D3, D4 (retire by `id`; the issue step's `PUT` of `remove_labels` and the others' ids or
  `[UNASSIGN_ID]`), D5, D8 (`_register_claims`); refusals raise `GitLabClaimError`; help follows — Files:
  `src/payload/scripts/gitlab_api/commands/issue.py` — Depends: T6, T12 — Validates: AC-1.1 to AC-1.5, AC-2.1,
  AC-2.2, AC-3.1 to AC-3.5, AC-4.1, UB-1 to UB-4, UB-6

## Wave 3 — the texts (D10)

Capture: red `python scripts/run_tests.py test/test_wrapper_verb_instructions.py`; green adds the unchanged suites
naming a D10 file: `test/test_setup_prompts_github_wrapper.py test/test_setup_prompts_gitlab_wrapper.py
test/test_session_title.py test/test_selection_dependencies.py test/test_release_install_instructions.py
test/test_post_activity_prompts.py test/test_no_ai_attribution_rule.py test/test_agent_rule_references.py
test/test_setup_prompts_gitignore.py`.

- [x] T15 TEST: a `PRESENT_ROWS` row per D10 site naming its verb with `--run-id` (start at the claim and re-claim
  sites, the `auto-work.kiro.hook` prompt included; release at the ambiguous-issue, RESOLVE, work-issue Step 8,
  close-session Step 6 and issue-tracking sites, the `setup-kiro.txt` Metadata bullet included); a row at each AC-5.1
  site for the host-id statement; `ABSENT_ROWS` loses `(STEP_6_CLAUDE, "--run-id")` and `PRESENT_ROWS`'
  `(STEP_6_CLAUDE, "issue label-remove")` becomes `"issue release"`; a test that no code span in the `clients/` D10
  files runs a start verb, or a release verb without `--claim-host`, with an argument and no `--run-id`; a test that
  at RESOLVE (both orchestrators) and work-issue Step 8 the release with `--run-id` stands after `update-issue` —
  Files: `test/test_wrapper_verb_instructions.py` — Depends: none — Validates: AC-5.1, AC-5.2
- [x] T16 IMPL: D10's `work-issue.md` Step 2 (claim, host-id statement, refusal, takeover by claim kind), Step 8 and
  "Escalation and the ambiguous-issue path"; both `auto-work.md` — Files: `clients/claude/commands/work-issue.md`,
  `clients/claude/commands/auto-work.md`, `clients/kiro/prompts/auto-work.md` — Depends: T13, T14, T15 — Validates:
  AC-5.1, AC-5.2
- [x] T17 IMPL: D10's orchestrator sites: SELECT step 4, the ambiguous-issue release, the steward re-claim, RESOLVE's
  release after the close — Files: `clients/claude/agents/issue-work-orchestrator.md`,
  `clients/kiro/agents/issue-work-orchestrator.md` — Depends: T13, T14, T15 — Validates: AC-5.1, AC-5.2
- [x] T18 IMPL: D10's `close-session.md` sites (Step 2 re-claim; Step 6 with the release verb instead of
  `label-remove` and `assign`) and `delivery.md` (steward re-claim) — Files: `clients/claude/commands/close-session.md`,
  `clients/kiro/prompts/close-session.md`, `clients/common/docs/delivery.md` — Depends: T13, T14, T15 — Validates:
  AC-5.2
- [x] T19 IMPL: D10's Claiming text of `issue-tracking.md`, and in `setup-kiro.txt` the issue-tracking Metadata bullet
  and the `auto-work.kiro.hook` prompt — Files: `clients/claude/rules/issue-tracking.md`, `prompts/setup-kiro.txt` —
  Depends: T13, T14, T15 — Validates: AC-5.2

## Wave 4 — the forge race tests (the end-to-end check)

No IMPL: written green, run only by CI's `forge` and `forge-gitlab` jobs (T22). Local capture, collection and layout
only: `python scripts/run_tests.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py`.

- [x] T20 TEST: on `ephemeral_repository`, D9's four tests: `test_concurrent_claimers_leave_one_holder` (fresh issues,
  each started together by several claimers through `run_together`; one exits 0, the others 1 with a claim refusal;
  the label, read with `call`, names the winner; the issue carries the in-progress label and the login; one marked
  claim record naming the winner, re-read bounded), `test_the_holder_reclaims_and_others_are_refused`,
  `test_retire_by_host`, `test_claim_check_counts_the_claim_label` — Files: `test/forge/forge_claim_race.py` —
  Depends: T8, T13 — Validates: AC-1.1 to AC-1.4, AC-2.1, AC-3.1, AC-3.2, AC-3.4, AC-3.5, AC-4.1, P1, P2
- [x] T21 TEST: the same four on `ephemeral_project` in GitLab's spellings (`issue start|release|claim-check`,
  `call plan#retrieve-a-project-label`, `call plan#create-a-project-label`) — Files:
  `test/forge_gitlab/forge_claim_race.py` — Depends: T8, T14 — Validates: AC-1.1 to AC-1.4, AC-2.1, AC-3.1, AC-3.2,
  AC-3.4, AC-3.5, AC-4.1, P1, P2

## Final

- [ ] T22 E2E: the `forge` and `forge-gitlab` jobs (workflow unchanged) green on the pull request's head with T20's
  and T21's tests run, read through the wrapper — Depends: T20, T21 — Validates: AC-1.1, P1
- [x] T23 DOCS: one line under the wrappers in `docs/forLLMConsumption.md` (`claim_label.py` in both packages, the
  claim label `sff-claim-<N>` as the arbiter, `--host`, `--run-id`, `--claim-host`), the map under its cap; from the
  worktree `python scripts/memory_compile.py ledger add --subject "gitlab_api issue claim" --finding "issue release
  unassigned every assignee; it now keeps the others" --evidence "issue-101 design.md D4" --why "closes the 2026-12-04
  row in part" --status "enforced src/payload/test/test_gitlab_wrapper_compat.py"`; capture `python
  scripts/run_tests.py test/test_instruction_corpus_budget.py test/test_github_wrapper_contract.py
  test/test_gitlab_wrapper_contract.py test/test_github_graphql_contract.py test/test_gitlab_graphql_contract.py` —
  Files: `docs/forLLMConsumption.md`, `docs/findings-ledger.md` (by the tool) — Depends: T13, T14 — Documents: D2, D4

## Coverage

AC-1.1: T4, T5, T9, T12, T20, T21. AC-1.2–1.4, AC-2.1, AC-3.1, 3.2, 3.4, 3.5, AC-4.1: T9, T12, T20, T21. AC-1.5:
T1, T2, T9–T12. AC-2.2, AC-3.3, UB-1, UB-3, UB-4, P3, P5: T9, T12. AC-3.6, UB-5: T1, T3. AC-5.1, AC-5.2: T15. UB-2:
T10–T12. UB-6: T1, T2, T9, T10, T12. P1: T20, T21. P2: T9, T12, T20, T21. P4: T2.
