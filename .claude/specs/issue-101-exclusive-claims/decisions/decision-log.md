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
