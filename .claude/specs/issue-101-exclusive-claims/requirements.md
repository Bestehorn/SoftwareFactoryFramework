# Requirements — issue #101: make issue claims exclusive across hosts

Tier: M. Kind: FEATURE. Scope: the claim verbs of both wrappers (GitHub `start-issue`, `release-issue`, `claim-check`
and their nested spellings; GitLab `issue start`, `issue release`, `issue claim-check`), the merge steward's
`issue_release_claim` in both adapters, their tests, one forge race test per forge, and the texts that run the verbs.

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## 2026-12-22 — the operator
>
> `/auto-work` (2026-12-22): work the entire open backlog autonomously, end to end, per
> `.claude/agents/issue-work-orchestrator.md`. The run selected issue #101
> (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/101) after #97 closed; the issue body is the ask.
>
> ## 2026-12-22 — the orchestrator
>
> Selected #101 (no open blocked-by edge; it unblocks six fleet issues), claimed it, classified it tier M and derived
> the spec from the issue body with a research burst over the claim verbs and the forges' ordering guarantees.

## Overview

Several hosts work one backlog through one forge login. Today GitHub's `start-issue` treats any claim by that login
as the caller's own, and GitLab's `issue release` unassigns everyone, so two hosts can both hold an issue. This change
makes a claim exclusive per claimer (a host and a run) through a forge-atomic create-if-absent primitive (DL-002), the
switch recorded on #89 as the issue's Ask requires, keeps a marked claim record comment as the readable record, and
adds a retire-by-host form of the release for the fleet watch (W1, a later issue).

## Glossary

- **Claimer** — the pair (host id, run id) a claim is made for. Two invocations with the same pair are one claimer.
- **Host id** — the `--host` value; by default the machine's host name.
- **Run id** — the `--run-id` value; by default one fixed value that names no run.
- **Claim label** — the repository (GitHub) or project (GitLab) label `sff-claim-<N>` that a claim of issue N creates
  and never applies to any issue; its description names the claimer.
- **Live claim** — issue N's claim label exists.
- **Claim record comment** — the marked comment a claim posts naming its claimer; readable, not the arbiter.
- **Retire** — delete the claim label.
- **Legacy claim** — the in-progress label or an assignee on an open issue that has no claim label.
- **Start verb / release verb** — `start-issue` and `issue start` / `release-issue` and `issue release`, with their
  nested GitHub spellings.

## Requirements

### Requirement 1 — exactly one claimer holds an issue (issue AC-1)

As a fleet whose runs share one login, I want a concurrent claim to be won by exactly one run, so that no issue is
worked twice.

- **AC-1.1** WHEN several distinct claimers run the start verb on the same open, unclaimed issue concurrently, THE start
  verb SHALL exit 0 for exactly one of them and non-zero for every other, on GitHub and on GitLab.
- **AC-1.2** WHEN the start verb exits 0, THE issue SHALL carry the in-progress label and the login's assignment, and
  its claim label SHALL name that invocation's claimer.
- **AC-1.3** WHEN the start verb creates the claim label, THE wrapper SHALL post one claim record comment on the issue
  naming the host id and the run id; the comment's time is its own creation time on the forge.
- **AC-1.4** WHEN the claimer that holds an issue runs the start verb on it again, THE start verb SHALL exit 0, create
  no claim label and post no claim record comment; GitHub's `--strict` SHALL refuse this case, exit 1.
- **AC-1.5** THE start and release verbs of both wrappers SHALL take `--host` and `--run-id`. IF a value the verb uses,
  given or defaulted, is not a valid claimer id, THEN the verb SHALL exit non-zero (a given value as a usage error,
  UB-6), name the option and write nothing.

### Requirement 2 — another claimer's live claim is never touched (issue AC-2)

As a run, I want a claim held by another host or run to stop my start, so that I never take over live work.

- **AC-2.1** IF the issue's claim label names another claimer, or names no claimer the wrapper can read, THEN the start
  verb SHALL exit non-zero, name the holder where it can read one, and leave that claim label, the issue's labels and
  its assignees untouched. GitHub's `--force` SHALL NOT change this.
- **AC-2.2** IF the issue has no claim label but carries a legacy claim, THEN the start verb SHALL exit non-zero and
  write nothing, unless GitHub's `--force` is given, which claims it as today's takeover does.

### Requirement 3 — a release retires only its own claim (issue AC-3)

As a run, a fleet watch or the merge steward, I want a release to end only the claim it names, so that a release
never frees an issue another run holds.

- **AC-3.1** WHEN the release verb runs and the claim label names this claimer, THE verb SHALL retire it, then, unless
  the label was already deleted when it retired, remove the in-progress label and the login's own assignment, and
  exit 0.
- **AC-3.2** IF the release verb runs without `--claim-host` and the claim label names another claimer, or names no
  claimer the wrapper can read, THEN the verb SHALL exit non-zero and write nothing.
- **AC-3.3** WHEN the release verb runs without `--claim-host` and the issue has no claim label, THE verb SHALL remove
  the in-progress label and the login's own assignment, keeping every other assignee, on both forges.
- **AC-3.4** WHEN `--claim-host H` is given and the claim label names host H, THE release verb SHALL retire it whatever
  its run id, then clear the issue as AC-3.1 says, and exit 0.
- **AC-3.5** WHEN `--claim-host H` is given and the issue has no claim label, or its claim label names another host or
  no host the wrapper can read, THE release verb SHALL write nothing and exit 0.
- **AC-3.6** WHEN the merge steward releases a claim (returning an issue, or after verifying it), THE steward SHALL
  retire the claim label besides removing the in-progress label and the assignees as today, so that a returned issue
  can be claimed again.

### Requirement 4 — claim-check sees the claim label (issue AC-4)

As the claim gate, I want claim-check's exit 3 to keep meaning "open and claimed by nobody".

- **AC-4.1** THE claim-check verb of both wrappers SHALL exit 3 only when the issue is open and has no claim label, no
  in-progress label and no assignee, and SHALL report `claimed` true when any of the three is present.

### Requirement 5 — the texts claim and release with the run id (issue AC-5)

As an agent following the work texts, I want every claim and release I run to name the same claimer.

- **AC-5.1** THE claim in `clients/claude/commands/work-issue.md` Step 2 and in the SELECT claim of
  `clients/claude/agents/issue-work-orchestrator.md` and `clients/kiro/agents/issue-work-orchestrator.md` SHALL pass
  the run id (`--run-id <run id>`) and SHALL state that the claim records the host id, the wrapper's `--host` default.
- **AC-5.2** Every other start and release verb those files, `auto-work.md`, `close-session.md` (both clients),
  `clients/common/docs/delivery.md`, the Claiming text of `clients/claude/rules/issue-tracking.md`, and in
  `prompts/setup-kiro.txt` the Metadata bullet of the issue-tracking steering and the `auto-work.kiro.hook` prompt tell
  an agent to run SHALL pass the same run id, but the retire-by-host form, which names a host and no run id; WHERE one
  of them removes a claim, or closes a resolved issue (then after the close), it SHALL release the claim with the
  release verb and that run id, since removing the label and the assignment alone would leave the claim live.

### Tests whose expectation changes

- `src/payload/test/github_wrapper_fixtures.py`: every `_start_cases`, `_release_cases` and `_claim_check_cases` case
  that reads the claim label gains its routes; a case is `c_only` where its argv gives a new option, or its output or a
  request other than `GET` differs from the fork's; `start-issue/exit-0/already-yours-writes-nothing` becomes a
  refusal (AC-2.2).
- `src/payload/test/test_gitlab_wrapper_compat.py`: `start_exchanges`, the `issue-release` cases, `claim_check_cases`
  and `test_issue_start_refusals` gain the claim label's exchanges; `issue-release` keeps other assignees.
- `test/test_github_wrapper_fork_parity.py`: the start and release spellings admit the new options.
- `src/payload/test/test_merge_steward.py`: both adapters' `issue_release_claim` send the claim label's deletion.
- `test/test_wrapper_verb_instructions.py`: the `ABSENT_ROWS` row that bars `--run-id` from close-session's Step 6
  (its premise: no wrapper has that option) goes, as the release verbs now take it, and the `PRESENT_ROWS` row
  `(STEP_6_CLAUDE, "issue label-remove")` becomes `(STEP_6_CLAUDE, "issue release")`, as Step 6 now names the release
  verb (AC-5.2).

## Unchanged behaviour

- **UB-1** claim-check SHALL CONTINUE TO exit 0, 3, 1 and 2 under the same meanings, and `src/hooks/gate_claim.py`
  SHALL CONTINUE TO read only that exit code, unchanged.
- **UB-2** A caller that passes neither `--host` nor `--run-id` SHALL CONTINUE TO claim and release; two such callers on
  one host are one claimer, as two callers of one login are today.
- **UB-3** The start verb SHALL CONTINUE TO refuse an issue that is not open and one assigned to another login (GitHub
  unless `--force`), to add the in-progress label and the assignment additively (GitLab in one `PUT`), and to exit 0
  only after a re-read shows them.
- **UB-4** The release and start verbs SHALL CONTINUE TO leave every other label of the issue untouched; GitHub's
  release SHALL CONTINUE TO drop the in-progress label with one `issues/remove-label` and no whole-set `PATCH`.
- **UB-5** The steward's return and verify flows SHALL CONTINUE TO run their steps in today's order with today's
  comments, and `CLAIM_STARTED_RE` SHALL CONTINUE TO match only the steward's own lines.
- **UB-6** Refusals SHALL CONTINUE TO exit 1 and usage errors exit 2; every comment SHALL CONTINUE TO carry the comment
  marker exactly once.

## Residuals

- None at authoring; the design's `## Residuals` lists what the primitive leaves open.
