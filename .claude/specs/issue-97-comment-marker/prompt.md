# Prompt — issue #97: mark every comment the framework writes with a hidden marker

Derived from issue #97 (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/97); no interview.

Type: FEATURE
Tier: M — three components post comments independently (the GitHub wrapper, the GitLab wrapper, the merge steward's own GitHubAPI and GitLabAPI clients) and each wrapper package gains a public reader that later issues consume; the design choice is where the marker is added (per command or at the transport).

## Goal

Claim records and the fleet board must be able to tell a framework-written comment from a person's even when both
are posted with one login. Add ONE hidden marker — an HTML comment naming the framework, identical on GitHub and
GitLab — to every issue, PR and MR comment that the wrappers and the merge steward post or edit, exactly once, and
give each wrapper package one function that reports whether a comment body carries it. Answer detection does NOT use
the marker (the author login decides, design Decision 3).

## Scope (the ask)

- Define the marker once per wrapper package (same text on both forges).
- One reader per wrapper package (`github_api`, `gitlab_api`): does this body carry the marker?
- The GitHub wrapper marks every issue and PR comment it posts or edits (`cmd_comment_issue` and the other comment
  writes), exactly once; a body that already carries it is not marked again.
- The GitLab wrapper marks every issue and MR note it posts or edits (`comment_issue` and the other comment writes),
  exactly once, same idempotence.
- The merge steward's `GitHubAPI` and `GitLabAPI` `pr_comment` and `issue_comment` writes carry the marker, never
  twice; its readers `last_landing` and `claim_started` parse a marked comment as they parse an unmarked one.
- Tests: unit tests in `src/payload/test/test_github_api_transport.py`, `test_gitlab_api_transport.py` and
  `test_merge_steward.py`; forge tests in `test/forge/` and `test/forge_gitlab/` proving on an ephemeral `sff-test-*`
  repository/project that a posted comment keeps the marker and the forge does not render it.

## Out of scope

- Any consumer of the reader (claim records F3, the board K8, answer acceptance ACC) — later issues.
- Comment writers outside the two wrappers and the steward (route any found to `## Residuals`).
- Changing how answers are detected.

## Integration points (by symbol)

- `src/payload/scripts/github_api/transport.py`, `src/payload/scripts/gitlab_api/transport.py` — `Transport`.
- `src/payload/scripts/github_api/commands/issues.py` — `cmd_comment_issue`; the `call` verb
  (`github_api/commands/call.py`) and its GitLab counterpart, which can send any declared comment operation.
- `src/payload/scripts/gitlab_api/commands/issue.py` — `comment_issue`; `gitlab_api/commands/mr.py`.
- `src/payload/scripts/merge_steward.py` — `GitHubAPI`, `GitLabAPI` (`pr_comment`, `issue_comment`, `last_landing`,
  `claim_started`).

## Tests and the end-to-end check

Every acceptance criterion and unchanged-behaviour clause is pinned by a test. Runtime behaviour of the shipped
wrappers changes, so the end-to-end check is the forge suites (`test/forge/`, `test/forge_gitlab/`) posting and
reading back a marked comment on ephemeral `sff-test-*` repositories and projects, run by the `forge` and
`forge-gitlab` CI jobs on every PR and trunk push (this project does not deploy; `always-test-e2e.md` local-only
project shape — the pipeline job, never a hand step).

Source: `docs/reports/fleet-keeper-design-2026-12-04.md` §5.3 and Decision 3;
`docs/reports/fleet-implementation-plan-2026-12-20.md` §5 F2.
