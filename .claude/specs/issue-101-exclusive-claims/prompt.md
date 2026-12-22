# Prompt — issue #101: make issue claims exclusive across hosts

Derived from issue #101 (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/101); no interview.

Type: FEATURE
Tier: M — both wrappers' claim verbs, a retire-by-host form and a race test per forge, with one design choice (how
exclusivity is decided). Decision log DL-001.

## Goal

Several hosts work one backlog through ONE forge login. Today GitHub's `start-issue` treats any claim by the same
login as "mine" and GitLab's `issue release` unassigns everyone, so two hosts can both hold an issue. Make a claim
exclusive across hosts and runs that share a login: exactly one claimer holds an issue; a release retires only the
releaser's claim; a retire-by-host form (`release-issue N --claim-host H` on GitHub, the same on GitLab's
`issue release`) retires only the named host's claims, for the fleet watch (plan W1).

## Scope (the ask, issue #101 draft AC-1..AC-5)

- AC-1: several concurrent same-login claimers of one issue → exactly one holds it, on GitHub and on GitLab, over
  repeated races, in a forge test on ephemeral `sff-test-*` repositories and projects.
- AC-2: an earlier live claim of another host or run → `start-issue` / `issue start` exit non-zero and leave that
  claim, the label and the assignee untouched.
- AC-3: a release retires only the releaser's claim; the retire-by-host form retires only the named host's claims;
  the in-progress label and the shared login's assignment are removed only when no live claim remains.
- AC-4: `claim-check` exits 3 only when the issue is open with no live claim, no in-progress label and no assignee —
  the claim gate's contract (`src/hooks/gate_claim.py`) is unchanged.
- AC-5: `clients/claude/commands/work-issue.md` Step 2 and both clients' `issue-work-orchestrator.md` SELECT claim
  pass the host and the run id.
- Each claim leaves a marked claim record comment (host, run id, time) — `comment_marker.py` from #97.

## Decided before the design (decision log)

- DL-002: exclusivity comes from a forge-atomic create-if-absent primitive, not from "the earliest comment by id".
  The issue's own condition ("if readers can disagree on the earliest record, switch to a forge-atomic primitive and
  record the change on P (#89)") is met by the research (`tmp/issue-101-research-forge.md` §1-§4: ids can commit out
  of order on both forges' databases; REST lists lag writes; GitLab callers can set `created_at`). The marked claim
  record comment stays, as the human-readable record of who holds the claim.

## For the design to settle (each a recorded decision with alternatives)

1. The primitive per forge (candidates from the research: GitHub `updateRefs` / `POST git/refs` on a per-issue claim
   ref outside `refs/heads/`; GitLab branch creation; a per-issue claim label on both forges, its description holding
   host and run id; GitLab `lock_version` only where version-gated) — weigh atomicity as documented, permissions the
   wrapper's token already uses, CI side effects (a branch or tag can start pipelines), visibility and cleanup.
2. How the holder's host and run id are read back, the claim record's text format (must not collide with the
   steward's `CLAIM_STARTED_RE`), and where the host id comes from (an explicit option with a default).
3. Liveness: what makes a claim stale, and how a released or abandoned issue becomes claimable again without a
   takeover race — including the merge steward's own `issue_release_claim` (both adapters), which today removes the
   label and every assignee outside the wrapper; if a claim left behind by it would make a returned issue
   unclaimable, keeping that path working is part of this change.
4. The option names and defaults for host and run id on all three verbs, and the test seams that admit them:
   `test/test_github_wrapper_fork_parity.py` `test_the_parsers_match_option_by_option` (any new option fails it
   unless `ParserDeviation` admits it) and the golden cases that change (`c_only=True`).

## Integration points (by symbol)

- `src/payload/scripts/github_api/commands/claim.py` — `cmd_start_issue`, `cmd_release_issue`, `cmd_claim_check`,
  `CLAIM_SUBCOMMANDS`, `_claim_is_held_by_another`.
- `src/payload/scripts/gitlab_api/commands/issue.py` — `start_issue`, `release_issue`, `claim_check_issue`,
  `_register_claims`.
- `src/payload/scripts/merge_steward.py` — `GitHubAPI.issue_release_claim`, `GitLabAPI.issue_release_claim`.
- Tests: `src/payload/test/github_wrapper_fixtures.py` (`_start_cases`, `_release_cases`, `_claim_check_cases`),
  `src/payload/test/test_github_wrapper_compat.py`, `src/payload/test/test_gitlab_wrapper_compat.py`,
  `test/test_github_wrapper_fork_parity.py`, new `test/forge/forge_claim_race.py`,
  `test/forge_gitlab/forge_claim_race.py` (layout rules: only `ephemeral.py` may import `subprocess`).
- Text: `clients/claude/commands/work-issue.md` Step 2, `clients/{claude,kiro}/agents/issue-work-orchestrator.md`
  SELECT; other texts that name the verbs (`auto-work.md`, `close-session.md`, `clients/claude/rules/issue-tracking.md`
  Claiming, `clients/common/docs/delivery.md`, `prompts/setup-{claude,kiro}.txt`) change only where a statement
  becomes false.

## Out of scope

- The fleet watch itself (W1), the board's project-level record (K10), host paths (H1), lease expiry policy beyond
  what liveness needs here — later issues; route anything found to `## Residuals`.

## Tests and the end-to-end check

Runtime behaviour of the shipped wrappers changes: the end-to-end check is the new forge race tests on ephemeral
`sff-test-*` repositories and projects, run by the `forge` and `forge-gitlab` CI jobs (`.github/workflows/ci.yml`),
never a hand step.

Source: `docs/reports/fleet-keeper-design-2026-12-04.md` §5 item 9, §2 Tracker, §3, D3, D12;
`docs/reports/fleet-implementation-plan-2026-12-20.md` §5 F3, W1, K10. Research: `tmp/issue-101-research-code.md`,
`tmp/issue-101-research-forge.md` (to be summarized into the design's evidence, not committed).
