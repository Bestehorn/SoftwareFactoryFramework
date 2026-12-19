# Prompt — issue #85: CI run filters and job-log search on both forge wrappers

Tier: M — two new verbs on two product wrappers with one contract, their tests on fakes and on ephemeral forge
repositories, and the callers that pick a run; verb names and exit codes are design choices (DL-001).

Kind: FEATURE.

## Goal

No wrapper verb finds a CI run by branch, head SHA, event, actor or date, and none searches CI logs for text. GitHub
`list-runs` filters by workflow and status only, reads one page and prints no head SHA, yet `git-push` Step F.1 picks
"the run whose head SHA is `git rev-parse HEAD`" from `list-runs --limit 5`. GitLab `pipeline status` lists the newest
N unfiltered and `pipeline log` reads only the newest pipeline's failed jobs. Neither forge searches logs server-side,
so log search fetches each selected job's log whole and matches locally, bounded, the cut stated.

## Scope (the ask)

- A run-listing verb on both wrappers: workflow, branch/ref, head SHA, event/source, status/conclusion, actor and a
  created range sent server-side; every page up to its limit; head SHA and branch in every row (issue AC-1).
- A log-search verb on both wrappers: a pattern; runs by id or by the run-listing filters; a job/step scope;
  `--failed-only`; context lines; one hit per matching line naming run, job, step and line (AC-2); bounds on runs,
  jobs, hits and bytes with the cut stated (AC-3); distinct exit codes for match, no match and an unretrievable log,
  naming every unretrievable job (AC-4).
- One contract on both forges: the same flags and the same keys (AC-5).
- Tests on fakes of both forges, and forge-suite cases on ephemeral `sff-test-*` repositories including a red run.
- Callers: `git-push` Step F in both setup prompts, the orchestrator (both clients), `docs/ci-capacity-ladder.md`
  Rung 0 — wherever they pick a run by SHA or read logs to find a failure.

## Decided at CLASSIFY (reversible; posted on the issue)

- Names (report decision 5, its recommendation): new verbs only, in the `<noun> <verb>` vocabulary under a `ci`
  group on BOTH wrappers; `list-runs`, `get-logs`, `pipeline status` and `pipeline log` keep their contracts (the
  GitHub flat names are pinned to the fork by `test/test_github_wrapper_fork_parity.py`). The exact verb names are
  the design's.
- Exit codes (report decision 4): the new verbs use the report's proposed table (0 ok, 1 host failure, 2 usage, 5
  unsupported, 10/11/12 verdicts); no existing verb's codes change.
- Delivery (report decision 11): this issue is its own tier-M spec, not folded into a convenience-layer spec.

## Out of scope

- Moving existing verbs to the shared exit-code table or to noun-verb names (the convenience layer).
- Backlog search (issue #84).
- The installed toolchain copies (release and promotion).

## Tests

Every acceptance criterion and unchanged-behaviour clause is pinned by a test. E2E: the forge suites
(`test/forge/`, `test/forge_gitlab/`) exercise the verbs against github.com and gitlab.com on ephemeral repositories;
CI runs them.
