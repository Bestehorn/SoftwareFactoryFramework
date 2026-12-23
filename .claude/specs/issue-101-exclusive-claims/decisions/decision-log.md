# Decision Log

## DL-001 — 2026-12-22T22:35:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: both wrappers' claim verbs, a retire-by-host form and a race test per forge, with one design choice (the claim record and its ordering rule, or a forge-atomic fallback).
**Driver:** issue #101 body ("Tier: M — both wrappers' claim verbs, a new retire-by-host form and their forge tests, with a design choice in the record format and the fallback primitive"); `proportionality.md` tier table.
**Alternatives considered:** S (rejected: two components and a new interface other issues consume); L (rejected: no new subsystem).
**Evidence:** issue #101 body; `.claude/rules/proportionality.md` § Tiers
**Artifacts touched:** `.claude/specs/issue-101-exclusive-claims/`

## DL-002 — 2026-12-22T22:55:00Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** Claim exclusivity comes from a forge-atomic create-if-absent primitive; the marked claim record comment stays as the readable record, not the arbiter.
**Driver:** issue #101 ("if readers can disagree on the earliest record, switch to a forge-atomic primitive and record the change on P (#89)"); research: ids commit out of order (MySQL AUTO-INC, PostgreSQL sequences), REST lists lag writes (~10 s observed), GitLab callers may set a note's `created_at`.
**Alternatives considered:** earliest live comment by id with re-read until stable (narrows, cannot close the window); a settle delay (same).
**Evidence:** docs.github.com/en/rest/issues/comments; dev.mysql.com innodb-auto-increment-handling; postgresql.org message 4CCB4344.3010602; docs/api-reference/gitlab/rest/plan.md "Create an issue note"; docs.github.com/en/graphql/reference/git `updateRefs`
**Artifacts touched:** prompt.md

## DL-003 — 2026-12-22T23:15:00Z — spec-author — phase:DESIGN

**Decision:** The primitive on both forges is a per-issue repository/project label `sff-claim-<N>`, created to claim, never applied to an issue, its description naming the claimer; retired by delete (GitLab by the read's id).
**Driver:** DL-002; prompt.md "For the design to settle" item 1 (atomicity, permissions already used, no CI side effects, cleanup).
**Alternatives considered:** a claim ref via `git/create-ref` or GraphQL `updateRefs` (Contents write; `updateRefs` outside `graphql_only`); a GitLab branch (Developer role, pipelines, fetched by every clone); tags (rate limits, pipelines); GitLab `lock_version` (version-gated, silently ignored).
**Evidence:** docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api `already_exists`; gitlab-org/gitlab MR 21384 (issue 30390); docs.gitlab.com/user/project/labels/ prerequisites; docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens; design.md D1
**Artifacts touched:** design.md, requirements.md

## DL-004 — 2026-12-22T23:16:00Z — spec-author — phase:DESIGN

**Decision:** A claimer is (host id, run id): `--host` defaults to `socket.gethostname()`, `--run-id` to the fixed `unnamed`, both validated; the label description holds only `host=… run=…` and the claim record's time is the comment's forge `created_at`.
**Driver:** prompt.md item 2; UB-2 (callers without the options keep working); AC-1.4 (a re-run must be the same claimer).
**Alternatives considered:** time in the description (clock seam in every golden body, host clocks differ); process id as run default (breaks idempotence); required options (breaks callers); a host-id file in `config/` (no consumer yet).
**Evidence:** docs.python.org/3/library/socket.html `gethostname`; docs.github.com/en/rest/issues/labels description limit; merge_steward.py `CLAIM_STARTED_RE`; design.md D2
**Artifacts touched:** design.md, requirements.md

## DL-005 — 2026-12-22T23:17:00Z — spec-author — phase:DESIGN

**Decision:** Start refuses a live claim of another claimer even with `--force`, and refuses an in-progress label or assignee without a claim label unless GitHub `--force`; after any create error it re-reads the label to tell a lost race from a lost answer.
**Driver:** AC-2 (another's live claim untouched); the window between a release's retire and its issue step; GitLab's 409 evidenced only by client logs.
**Alternatives considered:** treating a same-login legacy claim as the caller's (today's defect); creating over a legacy claim (a start inside a release's window would be stripped); keying on the 422/409 status (undocumented on GitLab).
**Evidence:** claim.py `_claim_is_held_by_another`; github_wrapper_fixtures.py `start-issue/exit-0/already-yours-writes-nothing`; dependabot-gitlab issue 282; design.md D3
**Artifacts touched:** design.md, requirements.md

## DL-006 — 2026-12-22T23:18:00Z — spec-author — phase:DESIGN

**Decision:** Release retires the claim label first and then removes the in-progress label and only the login's own assignment (GitLab keeps other assignees); `--claim-host H` retires only host H's claim and otherwise writes nothing, exit 0; another's claim on a plain release exits 1.
**Driver:** AC-3 ("removed only when no live claim remains"); findings-ledger row "gitlab_api issue claim".
**Alternatives considered:** clearing the issue before the retire (the issue step would run while the claim is live); a separate retire verb (the ask names `release-issue N --claim-host H`).
**Evidence:** gitlab_api/commands/issue.py `release_issue` (`assignee_ids: [0]`); docs/findings-ledger.md "gitlab_api issue claim"; design.md D4
**Artifacts touched:** design.md, requirements.md

## DL-007 — 2026-12-22T23:19:00Z — spec-author — phase:DESIGN

**Decision:** A claim is live exactly while its label exists, with no expiry; claim-check counts the label; the steward's `issue_release_claim` deletes the label by name first (404 tolerated), with its own copied prefix constant.
**Driver:** AC-4; AC-3.6 (a returned issue must be claimable again); prompt.md out of scope (lease expiry beyond liveness).
**Alternatives considered:** time-based staleness (lease policy is W1's); leaving claim-check or the steward unchanged (a held label reads unclaimed; a returned issue stays blocked).
**Evidence:** src/hooks/gate_claim.py (reads only the exit code); merge_steward.py `Steward._return_issue`, `verify_issue`, `COMMENT_MARKER` copy; design.md D5–D7
**Artifacts touched:** design.md, requirements.md

## DL-008 — 2026-12-22T23:20:00Z — spec-author — phase:DESIGN

**Decision:** Test seams: `ParserAddition`/`PARSER_ADDITIONS` in the fork-parity test for the new options; claim-label golden cases `c_only`; the forge race tests run concurrent wrapper processes through a new `run_together` on each `SubprocessWrapperRunner`, its process code in `test/forge/ephemeral.py`.
**Driver:** prompt.md item 4; forge layout rule (only `ephemeral.py` imports `subprocess`).
**Alternatives considered:** a `ParserDeviation` per option (it only overrides attributes of arguments both sides have); threads over `run` in the test module (its first-use `product_wrapper` load rewrites `sys.path` and `sys.modules`).
**Evidence:** test/test_github_wrapper_fork_parity.py `_set_deviations_aside`; test/test_forge_suite_layout.py `module_problems`; test/forge/ephemeral.py `_invoke`, `product_wrapper`; design.md D8–D9
**Artifacts touched:** design.md

## DL-009 — 2026-12-22T23:21:00Z — spec-author — phase:DESIGN

**Decision:** The texts pass `--run-id <run id>` on every start and release and name the host as the `--host` default; close-session Step 6 removes a claim with the release verb, and RESOLVE / work-issue Step 8 release the claim before closing; AC-5 is restated accordingly.
**Driver:** AC-5; a release without the run id would be refused, and a label-remove or a bare close would leave the claim label live (a reopened issue blocked, a label per closed issue).
**Alternatives considered:** a computed `--host "$(hostname)"` in the texts (may differ from `socket.gethostname()`, breaking start/release idempotence); retiring the label inside the close verbs (another verb changed; misses keyword closes).
**Evidence:** clients/claude/commands/close-session.md Step 6 (`label-remove <N> --label in-progress`); clients/claude/agents/issue-work-orchestrator.md RESOLVE (`update-issue` state closed); test/test_wrapper_verb_instructions.py `ABSENT_ROWS`; design.md D10
**Artifacts touched:** design.md, requirements.md

## DL-010 — 2026-12-22T23:46:00Z — spec-author — phase:DESIGN

**Decision:** A release whose retire answers `404` writes nothing more and exits 0, leaving the issue step to the release that retired the label; AC-3.1 and AC-3.4 are restated to say so.
**Driver:** review/spec-review/iteration-01.md#B1 (a second release's issue step strips a claim made after the first release cleared the issue); issue AC-3.
**Alternatives considered:** keep running the issue step after a `404` (strips the new claim's marks); re-read the issue before the issue step (narrows the window, adds a read and still races).
**Evidence:** design.md D4, D6, R6; requirements.md AC-3.1, AC-3.4
**Artifacts touched:** design.md, requirements.md

## DL-011 — 2026-12-22T23:47:00Z — spec-author — phase:DESIGN

**Decision:** A given `--host`, `--run-id` or `--claim-host` is checked by argparse `type` functions (`claimer_host`, `claimer_run`) and exits 2; only a defaulted host is checked in the handler (exit 1); ids are ASCII `re.fullmatch`, the host capped at Linux `HOST_NAME_MAX` and the run at what GitHub's description limit leaves.
**Driver:** review/standards/iteration-01.md#B3 (UB-6: usage errors exit 2); review/best-practice/iteration-01.md#BP-B1 (one shared cap refuses real host names); review/security/iteration-01.md#C2 (`$` accepts a trailing line break).
**Alternatives considered:** handler-side check for given values (exit 1, against UB-6 and the `full_sha` precedent); one shared cap (refuses a `<instance-id>.<region>.compute.internal` host name).
**Evidence:** github_api/commands/_ci_contract.py `full_sha`; man7.org/linux/man-pages/man2/gethostname.2.html (`HOST_NAME_MAX`); docs.python.org/3/library/argparse.html ("the type converter is only applied if the default is a string"); src/hooks/gate_session_register.py (`run_id = sid[:8]`)
**Supersedes:** DL-004 (its "both validated" clause only)
**Artifacts touched:** design.md, requirements.md

## DL-012 — 2026-12-22T23:48:00Z — spec-author — phase:DESIGN

**Decision:** `claim_label.py` is one text shipped byte-identical in both packages, importing neither; each package's commands module holds the label colour and `resolve_claimer`, which raises the package's claim error.
**Driver:** review/standards/iteration-01.md#B2 (the cited `comment_marker.py` precedent is one pinned text; per-package colour and error imports would make two unpinned copies).
**Alternatives considered:** two per-package modules (the claimer grammar free to diverge between forges); one text raising a neutral error the commands translate (an extra translation layer with no other consumer).
**Evidence:** github_api/comment_marker.py module docstring ("one text, shipped byte for byte"); src/payload/test/test_github_api_comment_marker.py (`read_bytes` equality)
**Artifacts touched:** design.md

## DL-013 — 2026-12-22T23:49:00Z — spec-author — phase:DESIGN

**Decision:** The texts release a resolved issue's claim after closing it, exempt the retire-by-host form from `--run-id`, take over by claim kind (retire-by-host for a claim label; `--force` or a plain release for a legacy claim), and also change the issue-tracking Claiming text and its `setup-kiro.txt` copy.
**Driver:** review/spec-review/iteration-01.md#C1 (release before close leaves an open unclaimed resolved issue), #B3 (always-loaded rule instructs a refused release); review/test-architect/iteration-01.md#B5; review/devops/iteration-01.md#B2.
**Alternatives considered:** release before close (today's DL-009 order; opens a claim window on a resolved issue); one takeover command for every claim kind (a no-op on a legacy claim, AC-3.5).
**Evidence:** clients/claude/commands/work-issue.md Step 8 (marker removed after `update-issue` close); clients/claude/rules/issue-tracking.md Claiming ("Release an unactionable claim with `issue release <iid>`"); prompts/setup-kiro.txt issue-tracking steering ("`issue release` to drop a claim")
**Supersedes:** DL-009 (its release-before-closing order only)
**Artifacts touched:** design.md, requirements.md

## DL-014 — 2026-12-22T23:50:00Z — spec-author — phase:DESIGN

**Decision:** Test seams: P4 moves to `test/test_github_api_claim_label_properties.py`; the AC-5 checks become `PRESENT_ROWS` rows and one span test in `test/test_wrapper_verb_instructions.py` (no `test/test_claim_texts.py`); a golden case is `c_only` where it gives a new option or differs from the fork in output or a non-`GET` request; the defaults are tested in the compat suites with `socket.gethostname` monkeypatched; `_invoke_together` gets a recorder test in the forge support suites.
**Driver:** review/test-architect/iteration-01.md#B1, #B2, #B3, #B4; review/standards/iteration-01.md#B1, #C1; review/spec-review/iteration-01.md#C4.
**Alternatives considered:** a new `test/test_claim_texts.py` (repeats the row mechanism of the existing module); every claim-label case `c_only` (drops parity checks the fork still passes).
**Evidence:** test/test_github_api_comment_marker_properties.py docstring (X1: Hypothesis lives in `test/`); test/test_github_wrapper_fork_parity.py docstring (compares output, exit code, non-`GET` requests); src/payload/test/test_github_wrapper_compat.py (`run_main` in process with `monkeypatch`); test/test_forge_support.py (`_fake_subprocess_run` recorder)
**Supersedes:** DL-008 (its "claim-label golden cases `c_only`" clause only)
**Artifacts touched:** design.md, requirements.md

## DL-015 — 2026-12-23T00:20:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Design iteration 02 is NOT-READY on two test-architect B findings; iteration 03 is reviewed by test-architect and spec-review only.
**Driver:** review/review-latest.md (iteration 02): 0 A, 2 B, all from test-architect; standards, best-practice, security, devops READY with no open A/B.
**Alternatives considered:** the full six-lane panel again (re-reviews text four lanes already passed; their open items are restatements).
**Evidence:** review/test-architect/iteration-02.md#B9 #B10; review/<lane>/iteration-02.md verdict lines
**Artifacts touched:** review/review-latest.md

## DL-016 — 2026-12-23T00:08:52Z — spec-author — phase:DESIGN

**Decision:** Only a plain release whose claim label exists resolves the claimer; golden and GitLab cases give `--host` and `--run-id` exactly where the claimer is resolved (a start past D3 step 1, such a release), every other case keeps today's argv.
**Driver:** review/test-architect/iteration-02.md#C1 ("every case that reaches the claimer" undefined for a release with no claim label; a defaulted case depends on the test machine's host name).
**Alternatives considered:** C1 as written, the options in every release case without `--claim-host` (makes the parity cases `exit-0/not-claimed-writes-nothing` and `exit-0/your-assignment-without-the-label` `c_only`; C1's "no parity case is lost" does not hold for them); resolving the claimer on every release (a release that never compares a claimer refused for its host name).
**Evidence:** src/payload/test/github_wrapper_fixtures.py `_release_cases` (neither case sets `c_only`); test/test_github_wrapper_fork_parity.py `FORK_CASES`; design.md D4, D8
**Artifacts touched:** design.md

## DL-017 — 2026-12-23T00:08:52Z — spec-author — phase:DESIGN

**Decision:** The `auto-work.kiro.hook` prompt in `prompts/setup-kiro.txt` is a D10 site named in AC-5.2 (its claim passes `--run-id`); the setup prompts' descriptive auto-work paragraphs stay unchanged.
**Driver:** review/test-architect/iteration-02.md#C5; review/review-latest.md (decide with spec-review iteration-01 B3's precedent, DL-013).
**Alternatives considered:** a residual (leaves an installed agent prompt directing a claim that `auto-work.md`'s `--run-id` release refuses); changing every setup-prompt sentence that names `issue start <N>` (they describe the command to the operator, and no statement there becomes false, prompt.md Integration points).
**Evidence:** prompts/setup-kiro.txt `#### 9.4a auto-work.kiro.hook` prompt ("claim each issue with the fail-closed `issue start <N>`"); prompts/setup-claude.txt Part 13.1c item 3; DL-013
**Artifacts touched:** design.md, requirements.md

## DL-018 — 2026-12-23T00:08:52Z — spec-author — phase:DESIGN

**Decision:** `claimer_of` reads a claimer only when its host and run are `CLAIMER_ID_RE` within their caps; any other description names no claimer (start and plain release refuse it, `--claim-host` leaves it, it is deleted by hand).
**Driver:** review/security/iteration-02.md#C3 (a description is forge data any label manager writes; no `--claim-host` can name an over-cap host).
**Alternatives considered:** reading any `CLAIMER_ID_RE` id whatever its length (a holder no `--claim-host` accepts, repeated unbounded in refusals).
**Evidence:** design.md D2 (`claimer_host`, `claimer_run`), Operability (stuck claim); requirements.md AC-2.1, AC-3.2, AC-3.5
**Artifacts touched:** design.md

## DL-019 — 2026-12-23T00:08:52Z — spec-author — phase:DESIGN

**Decision:** When one process cannot start or outlives the bound, `_invoke_together` kills every process it started and finishes each one's `communicate()` rather than calling `wait()`.
**Driver:** review/best-practice/iteration-02.md#BP2-C2; review/devops/iteration-02.md#D2 (the cannot-start branch untested).
**Alternatives considered:** `kill` then `wait()` (the documentation: "After a call to communicate() raises TimeoutExpired, do not call wait()").
**Evidence:** docs.python.org/3/library/subprocess.html `Popen.communicate`; test/forge/ephemeral.py `_invoke` (`subprocess.run` bounded by `SUBPROCESS_TIMEOUT_SECONDS`)
**Artifacts touched:** design.md

## DL-020 — 2026-12-23T00:45:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Design approved at iteration 03: every lane READY with 0 A and 0 B; the three iteration-03 C findings applied by the conductor as test-plan restatements.
**Driver:** review/spec-review/iteration-03.md and review/test-architect/iteration-03.md verdict lines (READY, 0 A, 0 B); the four other lanes READY at iteration 02.
**Alternatives considered:** a fourth iteration for three C restatements (the cap allows it; C findings do not gate).
**Evidence:** review/review-latest.md (iteration 03)
**Artifacts touched:** design.md (Testing Strategy, D8 defaults bullet, D9, Correctness Properties P4), review/review-latest.md

## DL-021 — 2026-12-23T00:27:03Z — spec-author — phase:TASKS

**Decision:** Four waves: claim-label module, steward and forge harness; both wrappers; the D10 texts after the verbs they name exist; the forge race tests written green; one IMPL task (T8) owns both `ephemeral.py` files.
**Driver:** spec-phase-tasks.md § Waves (a wave's tasks depend only on earlier waves); design.md D9 (GitLab's `run_together` reuses `_invoke_together` through `_REUSED`); D10 texts pass `--run-id`, which today's parsers refuse with exit 2.
**Alternatives considered:** the texts in wave 1 (its commit would direct an option the wrappers refuse); two IMPL tasks for the two `ephemeral.py` (the GitLab one would depend on a task of its own wave); the forge race tests as wave-2 TESTs (no local red capture exists for a CI-only suite).
**Evidence:** test/forge_gitlab/ephemeral.py `_load_reused`, `_REUSED`; test/test_wrapper_verb_instructions.py `ABSENT_ROWS` (`--run-id`); .claude/specs/issue-97-comment-marker/tasks.md Wave 3
**Artifacts touched:** tasks.md

## DL-022 — 2026-12-23T01:40:00Z — issue-work-orchestrator — phase:TASKS

**Decision:** Tasks approved at iteration 01 with every finding applied by the conductor as the lane's own proposed edit; no second tasks pass.
**Driver:** review/spec-review/tasks-iteration-01.md (0 A, 2 B) and review/test-architect/tasks-iteration-01.md (0 A, 1 B), each B carrying an exact Proposed-edit; coverage 26 of 27 with the one gap closed by test-architect B1's edit.
**Alternatives considered:** a second tasks iteration (the cap allows it; it would re-check edits worded by the reviewers themselves).
**Evidence:** review/review-latest.md (tasks iteration 01); tasks.md T9, T10, T12, T23
**Artifacts touched:** tasks.md, review/review-latest.md

## DL-023 — 2026-12-23T02:16:08Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Reject standards VERIFY B2 (the 84-character subject of commit 9cf2c6b): the pushed history is not rewritten.
**Driver:** review/standards/verify-iteration-01.md#B2; rewording needs a force push of the pushed branch (continuous-work.md Proven Exception 1) for a cosmetic gain.
**Alternatives considered:** force-push the reworded commit; squash-merge the PR (departs from the merge-commit convention of PR 146).
**Evidence:** git log 9e52239..9b0d08a (eleven other subjects 32-70 characters); no hook enforces the length.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-024 — 2026-12-23T02:26:59Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Proof INSUFFICIENT: reopen the test tasks of waves 2 for R-1, R-2 and C-1..C-5 (tests only, no code change), apply the panel B/C findings in one pass.
**Driver:** evidence/verify/verifier-report.md (REFUTED R-1 R-2 C-1..C-5); review/test-architect B1, C2; review/devops B1, C1; review/standards B1; review/best-practice C1.
**Alternatives considered:** none (PROOF_GATE requires VERIFIED).
**Evidence:** evidence/verify/mutant-wave-2b.txt, mutant-wave-2d.txt, coverage-claim-verbs.txt
**Supersedes:** none
**Artifacts touched:** design.md D1 D2; the clients/ run-id definitions; claim.py; issue.py; both compat suites
