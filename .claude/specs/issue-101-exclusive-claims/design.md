# Design — issue #101: make issue claims exclusive across hosts

Tier: M. Requirements: `requirements.md`. Decisions: `decisions/decision-log.md` (DL-002 onward).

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

A claim of issue N creates the label `sff-claim-<N>` in the repository (GitHub) or project (GitLab) and never applies
it to an issue. Both forges refuse a second label of the same name, so the label's creation is the one point at which
concurrent claimers are ordered; its description names the claimer. The claim then posts a marked claim record
comment and adds the in-progress label and the assignment as today. A release reads the label and retires it only for
its own claimer (or, with `--claim-host H`, for host H), and only then clears the issue; a start refuses an issue that
carries an in-progress label or an assignee without a claim label, which keeps a new claim out while a release is
between its two steps. claim-check counts the label as a claim, and the steward retires it when it releases a claim.

## Design

### D1 — The primitive: a per-issue claim label, on both forges

GitHub (`github_api/families/issues.py`):

- create: `issues/create-label`, `POST /repos/{owner}/{repo}/labels`; a name that exists answers `422` with
  `errors[].code` `already_exists`;
- read: `issues/get-label`, `GET .../labels/{name}`, a `404` meaning no claim;
- retire: `issues/delete-label`, `DELETE .../labels/{name}`.

GitLab (`gitlab_api/families/plan.py`):

- create: `plan#create-a-project-label`, `POST /projects/:id/labels`; a name that exists answers `409` "Label already
  exists";
- read: `plan#retrieve-a-project-label` by title with `include_ancestor_groups=false`, a `404` meaning no claim;
- retire: `plan#delete-a-project-label`, by the integer `id` the read answered.

Evidence that the create is exclusive:

- GitHub: "`already_exists`: Another resource has the same value as one of your parameters. This can happen in
  resources that must have some unique key (such as label names)."
  (docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api); the errors table of
  `docs/api-reference/github/conventions.md`; the labels section of `docs/api-reference/github/rest/issues.md` (create
  answers 201, 404, 422; get 200, 404; delete 204).
- GitLab: a unique database index on project labels' (project, title), added by gitlab-org/gitlab merge request 21384
  to close issue 30390 "Race condition that makes it possible to create duplicated labels". The `409` is quoted from
  client logs (dependabot-gitlab issue 282, gitlabform issue 1006); `docs/api-reference/gitlab/rest/plan.md` "Project
  labels API" lists no statuses, so D3 does not depend on the status (it re-reads on any error). A project label may
  share its title with an ancestor group's label (merge request 274391), hence `include_ancestor_groups=false`.

Permissions: GitHub fine-grained tokens manage labels with Issues write, the permission the claim uses today
(docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens;
`docs/forge-suite.md` token table: "Issues | write | labels, issues, comments and reactions"). GitLab: creating,
editing and deleting a project label needs the Planner, Reporter, Developer, Maintainer or Owner role
(docs.gitlab.com/user/project/labels/), each of which may also edit an issue's labels and assignees, as `issue start`'s
`PUT` needs (docs.gitlab.com/user/permissions/ "Edit issues, including metadata").

Side effects: a label is not a git ref, so it starts no pipeline and no clone fetches it; no shipped workflow triggers
on label events (`templates/ci/` has none). The label is visible in the label list while the claim is live.

Rejected:

- A claim ref (`git/create-ref`, or GraphQL `updateRefs` with a zero `beforeOid`, "All updates are performed
  atomically", docs.github.com/en/graphql/reference/git): needs Contents write besides Issues; the holder must be
  encoded in a commit or tag object; `updateRefs` is not a row of the "Only in GraphQL" table that bounds
  `github_api/graphql_only.py`.
- A GitLab claim branch: needs the Developer role (docs.gitlab.com/user/permissions/ "Create new branches"), can start
  a pipeline, and every clone fetches it.
- A tag: rate-limited and can start pipelines.
- GitLab's issue `lock_version`: absent from `docs/api-reference/gitlab/rest/plan.md`, honoured only by newer servers
  and ignored without an error by older ones (gitlab.com/gitlab-org/cli/-/merge_requests/4700).
- The earliest claim record comment: rejected by DL-002.
- Applying the claim label to the issue: adding a label to an issue is not create-if-absent; only creating it is.

### D2 — The claimer, the label's text and the claim record comment

One module per wrapper package, `github_api/claim_label.py` and `gitlab_api/claim_label.py` (the precedent is
`comment_marker.py` in each package, issue #97 D1), holds:

- `CLAIM_LABEL_PREFIX = "sff-claim-"`; the label name is the prefix and the issue's number (GitHub) or iid (GitLab),
  so no caller text enters it.
- `Claimer`, a frozen dataclass of `host` and `run_id`; `description_of(claimer)` gives `host=<host> run=<run>`
  (`CLAIM_DESCRIPTION_FORMAT`); `claimer_of(description)` reads it back with the whole-string pattern
  `CLAIM_DESCRIPTION_RE` and answers `None` for a description that names no claimer.
- `CLAIMER_ID_RE`, a letter or digit followed by letters, digits, `.`, `_` or `-`, and `CLAIMER_ID_MAX_LENGTH`, set so
  the description stays within GitHub's "100 characters or fewer" for a label description
  (docs.github.com/en/rest/issues/labels). No space, `=` or line break can enter, so the description reads back
  exactly and no line of the claim record comment can begin with `merge-steward:`.
- `resolve_claimer(host, run_id)`: `host` defaults to `socket.gethostname()` ("Return a string containing the hostname
  of the machine where the Python interpreter is currently executing.", docs.python.org/3/library/socket.html) and
  `run_id` to `CLAIM_RUN_DEFAULT = "unnamed"`; a given or defaulted id outside `CLAIMER_ID_RE` or its length raises the
  package's claim error naming the option (`GitHubAPIError`, `GitLabClaimError`: exit 1, nothing written; AC-1.5).
- The colour of a claim label, one constant per forge in the form its create record takes.
- `CLAIM_RECORD_FORMAT = "Claimed for host {host}, run {run}; claim label {label}."`: the claim record comment, sent
  with `issues/create-comment` or `plan#create-an-issue-note`, which `registry.send` marks once
  (`COMMENT_WRITE_OPERATIONS`, issue #97). Its time is the comment's own `created_at` on the forge: one clock for every
  host. It starts with `Claimed`, so the steward's `CLAIM_STARTED_RE` (`^merge-steward: claim-started`, multiline)
  never matches it (UB-5).

The run id the texts pass is the run's registry-derived id (`RUN_ID:` seeded into `resume_state.md` by
`gate_session_register.py`, `.claude/docs/run-identity.md`).

Rejected: the time in the description (every golden body would need a clock seam, and hosts' clocks differ); a JSON
description (longer, same content); the process id as the run default (a re-run would be a new claimer, against
AC-1.4); required options (against UB-2); a host-id file under `config/` (a new configuration with no consumer yet).

### D3 — Start

Reads come first and decide; writes follow.

1. Read the issue (`_fetch_issue`; GitLab `_read_issue`) and refuse one that is not open (UB-3).
2. Resolve the login (`_authenticated_login`; GitLab `_current_user`) and the claimer (D2).
3. Today's login rule: GitHub refuses another login's assignment unless `--force` (`_claim_is_held_by_another`);
   GitLab refuses it (`_refuse_foreign_assignee`).
4. Read the claim label and decide:

| Claim label | The issue | GitHub | GitLab |
|---|---|---|---|
| Names this claimer | — | `--strict` refuses; else step 7 | step 7 |
| Names another claimer, or none | — | refuse, naming the holder; `--force` changes nothing | refuse, naming it |
| Absent | carries a legacy claim | refuse unless `--force`, then step 5 | refuse |
| Absent | carries neither | step 5 | step 5 |

5. Create the claim label. A success acquires it. Any error: read the label once more; it names this claimer → acquired
   (a create whose answer was lost); it names another → refuse, naming the holder (the race was lost; nothing was
   written); it is absent → raise the create's error.
6. If this invocation acquired the label, post the claim record comment.
7. Add the in-progress label and the assignment where missing: GitHub today's two additive calls, GitLab today's one
   `PUT` of `add_labels` and `assignee_ids`.
8. Re-read the issue and the claim label; exit 0 with today's output only when the issue carries both and the label
   names this claimer; else raise naming what was observed (today's `Claim ... did NOT land` / `_verify_claim`).

A failure after step 5 exits 1 and leaves the claim held by this claimer; a re-run with the same claimer completes
steps 7 and 8 and posts nothing (AC-1.4; Residual R2). The legacy-claim test is one predicate per package,
`carries_legacy_claim(labels, assignees, in_progress_label)`: the in-progress label or any assignee.

Rejected: treating a legacy claim of this login as the caller's own (today's rule, the defect); creating the label over
a legacy claim without `--force` (a start between a release's retire and its issue step would win, and the release's
issue step would then strip the new claim's label and assignment); letting `--force` override a live claim (the
takeover race the ask excludes — a takeover retires first, D6).

### D4 — Release and retire-by-host

The release verb reads the claim label first, then:

| Form | Claim label | Writes | Exit |
|---|---|---|---|
| Plain | names this claimer | retire, then the issue step | 0 |
| Plain | names another claimer, or none | none | 1 |
| Plain | absent | the issue step | 0 |
| `--claim-host H` | names host H, any run | retire, then the issue step | 0 |
| `--claim-host H` | absent, another host, or none | none | 0 |

- The issue step removes the in-progress label and the login's own assignment where present. GitHub: today's
  `issues/remove-label` and `issues/remove-assignees` with the login (UB-4). GitLab: read the issue and the token's
  user, then one `PUT` of `remove_labels` and `assignee_ids` set to the other assignees' ids, or `[UNASSIGN_ID]` when
  none remains (AC-3.3; findings-ledger row "gitlab_api issue claim").
- The retire comes first, so the in-progress label and the assignment go only once no live claim remains (AC-3);
  while the issue step is pending, D3's legacy-claim refusal keeps every new claimer out, so none is live then either.
  A `404` on the retire means another release retired it; the issue step still runs.
- GitHub retires by name (`issues/delete-label` takes only `{name}`; Residual R1). GitLab retires by the `id` the read
  answered, so a label created after that read is not the one deleted.
- With `--claim-host`, `--host` and `--run-id` are not read; its value is checked like a claimer id (D2).
- Output keeps its shape. GitHub's release verdict prints `claimed` true only when a claim label remains (the last row
  with a live claim), so every case that prints false today still does. GitLab prints the `PUT`'s issue, or the read
  issue when nothing was written.

Rejected: clearing the issue before the retire (opens the window D3 closes); retiring every claim on a plain release
(frees another's live claim, against AC-3.2); a separate retire verb (the ask names `release-issue N --claim-host H`).

### D5 — claim-check

One more read: the claim label, a `404` meaning none. `claimed` is the claim label, the in-progress label or any
assignee; exit 3 only when the issue is open and not claimed (AC-4.1). The printed shape is unchanged (GitHub
`{number, state, labels, assignees, claimed, exit_code}`, GitLab `{iid, state, claimed}`), and an API error on the new
read exits 1 as every read error does (UB-1). `src/hooks/gate_claim.py` is unchanged.

Rejected: leaving claim-check alone — a claim label without the issue's label and assignment (a start that failed after
step 5) would read as unclaimed, against AC-4.1.

### D6 — Liveness, staleness and the way back to claimable

- A claim is live exactly while its claim label exists. Nothing expires (lease policy is out of scope, `prompt.md`).
- A claim ends by the holder's release, a retire-by-host, the steward's release (D7), the release the texts run before
  closing a resolved issue (D10), or the label's deletion by hand.
- An abandoned claim is made claimable by retiring it — the fleet watch W1 will run the retire-by-host for a dead host;
  an operator can run it now. There is no takeover race: the retire and the issue step finish before any start can
  create a new label (D3), and starters after that are ordered by the create (D1).
- A legacy claim from before this change: GitHub `start-issue --force` claims it; on GitLab a plain `issue release`
  (no claim label, so the issue step only) and then `issue start`.

### D7 — The steward's `issue_release_claim`

Both adapters first delete the claim label by name, a `404` (`HostError.status`) meaning there was none, then run
today's steps unchanged (UB-5): GitHub `DELETE /labels/sff-claim-<N>`, then `issue_remove_label` and the `DELETE` of
every assignee; GitLab `DELETE /labels/sff-claim-<N>` (`:label_id` takes an id or a title, `rest/plan.md`), then
today's `PUT` of `remove_labels` and `assignee_ids: [0]`. The steward ends every claim on the issue because it returns
or settles the work and is no claimer. `merge_steward.py` is standalone and carries its own `CLAIM_LABEL_PREFIX` (the
precedent is its `COMMENT_MARKER` copy); tests pin each copy to a test-owned literal. The steward workflow's
`issues: write` (`templates/ci/github-merge-steward.yml.template`) covers labels.

Rejected: leaving the steward alone — a returned issue would keep the worker's claim label, and a re-claim by any other
run would be refused (AC-3.6).

### D8 — Options, defaults and the test seams

| Verb | `--host` | `--run-id` | `--claim-host` |
|---|---|---|---|
| GitHub `start-issue` and its nested `issue start` | yes | yes | — |
| GitHub `release-issue`, its `release` alias and nested `issue release` | yes | yes | yes |
| GitLab `issue start` | yes | yes | — |
| GitLab `issue release` | yes | yes | yes |
| `claim-check`, both wrappers | — | — | — |

- argparse defaults are `None`; the handler resolves them (D2), so no parser's shape depends on the machine.
- GitHub: `_add_start_issue_arguments` gains the two options; release gets its own argument adder, and claim-check
  keeps `_add_issue_number_argument`. GitLab: `_register_claims` adds them to `start` and `release`.
- Fork parity: `test_the_parsers_match_option_by_option` compares each subparser with the fork's (`v2026.11.10.1`),
  which has none of these options, and `ParserDeviation` overrides only an attribute of an argument both sides have.
  `ParserAddition(spelling, argument, reason)` and `PARSER_ADDITIONS` list each argument the product adds on purpose:
  the test asserts the product has it and sets it aside before the comparison, which still covers every other argument
  (the pattern of `_set_deviations_aside`).
- Golden cases (`github_wrapper_fixtures.py`): routes for `issues/get-label`, `issues/create-label`,
  `issues/create-comment` and `issues/delete-label`; argv gives `--host` and `--run-id` so every expected body is fixed.
  Each case that reaches the claim label is `c_only`, as the fork sends none of these records.
  `start-issue/exit-0/already-yours-writes-nothing` becomes `start-issue/exit-1/legacy-claim-refused`; new cases follow
  D3's and D4's rows and AC-1.5, for the flat and the nested spellings (`words`).
- `test/test_wrapper_verb_instructions.py` `ABSENT_ROWS`: the row `(STEP_6_CLAUDE, "--run-id")`, whose premise is that
  no wrapper has a `--run-id` option, goes, since the release verbs now take one (D10 puts it into Step 6); the
  `remove-label` row stays.

### D9 — The forge race tests

`test/forge/forge_claim_race.py` and `test/forge_gitlab/forge_claim_race.py` run in the `forge` and `forge-gitlab`
jobs, which already run the whole directory (`python scripts/run_tests.py --workers 1 test/forge`, and
`test/forge_gitlab`, `.github/workflows/ci.yml`), inside the session's `ephemeral_repository` / `ephemeral_project`.

- Concurrency: `SubprocessWrapperRunner.run_together(*, argument_lists)` in each `ephemeral.py` starts every process
  before it waits for any and answers their `Invocation`s in order. Its process code, `_invoke_together`, sits beside
  `_invoke` in `test/forge/ephemeral.py`; the GitLab `ephemeral.py` reuses it through `_REUSED`. Only `ephemeral.py`
  imports `subprocess` (layout rule); the test modules give no `--path owner=`, `repo=` or `id=`.
- `test_concurrent_claimers_leave_one_holder`: for each of several fresh issues, several claimers
  (`--host forge-host-<i> --run-id forge-run-<i>`) start it together; exactly one exits 0 and every other exits 1; the
  claim label, read through `call`, names the winner; the issue carries the in-progress label and the login; it holds
  exactly one claim record comment, marked, naming the winner (AC-1.1 to AC-1.3, AC-2.1).
- `test_the_holder_reclaims_and_others_are_refused`: the holder's re-run exits 0 and posts nothing; another claimer's
  start and plain release exit 1, and the label, the issue's labels and its assignees are unchanged (AC-1.4, AC-2.1,
  AC-3.2).
- `test_retire_by_host`: `--claim-host` of another host exits 0 and changes nothing; of the holder's host exits 0, after
  which the label, the in-progress label and the assignment are gone and a new claimer's start exits 0 (AC-3.4, AC-3.5).
- `test_claim_check_counts_the_claim_label`: a claim label made with `call` on an otherwise unclaimed issue makes
  claim-check exit 0; retired, exit 3 (AC-4.1).
- Every issue, comment and label lives in the ephemeral repository or project and goes with it.

### D10 — The texts

Every site below runs its verb with `--run-id <run id>`:

- `clients/claude/commands/work-issue.md` Step 2: `start-issue <X> --run-id <run id>` / `issue start <X> --run-id
  <run id>`. The claim records this machine's host name (the `--host` default) and the run id and refuses an issue
  another host or run holds; a takeover first runs `release-issue <X> --claim-host <host>`, still only on the explicit
  go-ahead. Step 8: the steward re-claim, and a release of the claim before X is closed. "Escalation and the
  ambiguous-issue path": the release.
- `clients/claude/agents/issue-work-orchestrator.md` and `clients/kiro/agents/issue-work-orchestrator.md`: SELECT
  step 4 as Step 2; the ambiguous-issue release; the steward re-claim; RESOLVE releases the claim before it closes X.
- `clients/claude/commands/auto-work.md`, `clients/kiro/prompts/auto-work.md`: the claim and the ambiguous release.
- `clients/claude/commands/close-session.md`, `clients/kiro/prompts/close-session.md`: the Step 2 re-claim; Step 6
  removes a claim with the release verb instead of `label-remove` and `assign`, which would leave the claim label live.
- `clients/common/docs/delivery.md`: the steward re-claim.

Unchanged, as no statement there becomes false: `clients/claude/rules/issue-tracking.md` Claiming (the verbs stay
idempotent and fail-closed) and `prompts/setup-{claude,kiro}.txt` (they name the verbs and that contract).

### Data flow

```
start N:  read issue -> refuse? -> read login -> read sff-claim-N
            mine -> (issue writes) ; another -> exit 1 ; absent+legacy -> exit 1 ; absent -> create
            create ok | lost answer -> comment -> issue writes -> re-read issue + label -> exit 0
            create refused, another holds -> exit 1
release N: read sff-claim-N -> retire (own / --claim-host match) -> issue step ; else exit 1 or 0, no writes
claim-check N: read issue + sff-claim-N -> exit 3 iff open and none of the three
steward:  delete sff-claim-N (404 ok) -> today's label and assignee removal
```

## Testing Strategy

- Golden start cases (`github_wrapper_fixtures.py` `_start_cases`, run by `test_github_wrapper_compat.py`): acquire,
  idempotent re-claim, `--strict`, another holder, a lost race (create error, the re-read names another), a lost answer
  (the re-read names this claimer), a legacy claim refused, `--force` over a legacy claim, an unverified claim —
  AC-1.2 to AC-1.4, AC-2.1, AC-2.2, UB-3.
- Golden release cases (`_release_cases`): each row of D4, the retire written before the issue step — AC-3.1 to AC-3.5,
  UB-4.
- Golden claim-check cases (`_claim_check_cases`): open and closed against the claim label, the in-progress label and
  an assignee — AC-4.1, UB-1.
- Invalid and over-long `--host`, `--run-id` and `--claim-host`, and an invalid defaulted host, in the golden cases and
  the GitLab compatibility suite — AC-1.5, UB-6.
- GitLab exchanges (`test_gitlab_wrapper_compat.py`): start, release keeping other assignees, claim-check and the start
  refusals — AC-1.2 to AC-1.5, AC-2, AC-3.1 to AC-3.5, AC-4.1.
- `src/payload/test/test_github_api_claim_label.py` and `test_gitlab_api_claim_label.py`: the description round trip
  over generated valid ids and the refusal of every id outside the pattern (property-based, `hypothesis`; P4); the claim
  record text never matches `CLAIM_STARTED_RE` and carries the marker once; `CLAIM_LABEL_PREFIX` equals a test literal
  — AC-1.5, AC-3.6, UB-5, UB-6.
- `src/payload/test/test_merge_steward.py`: each adapter's `issue_release_claim` sends the label deletion first,
  takes a `404`, then today's calls; the steward's prefix equals the literal — AC-3.6, UB-5.
- `test/test_github_wrapper_fork_parity.py` with `PARSER_ADDITIONS` — AC-1.5, UB-2.
- `test/test_claim_texts.py` (new): each D10 site's verb carries `--run-id`, and no code span in the D10 files runs a
  start or release verb with an argument but without it — AC-5.1, AC-5.2.
- The forge race tests of D9 — AC-1.1 to AC-1.4, AC-2.1, AC-3.2, AC-3.4, AC-3.5, AC-4.1.

The end-to-end check is the forge race tests, run by the `forge` and `forge-gitlab` CI jobs on ephemeral `sff-test-*`
repositories and projects; no step is a person's.

## Correctness Properties

| Id | Property | Kind | Oracle |
|---|---|---|---|
| P1 | Concurrent starts of one issue: exactly one exits 0, and the label names it | example, repeated | forge |
| P2 | A refused start or release writes nothing | example | golden `writes=()`, GitLab, forge |
| P3 | A release retires before it clears the issue | example | golden write order |
| P4 | `claimer_of(description_of(c)) == c` for every valid `c`; every invalid id refused | property | `hypothesis` |
| P5 | claim-check exits 3 iff open with no claim label, in-progress label or assignee | examples | golden, GitLab |

## Security Considerations

- Input handling: `--host`, `--run-id` and `--claim-host` are checked against `CLAIMER_ID_RE` and its length before
  they reach a label description, a comment or a request; the label name holds only the prefix and the issue number,
  so no caller text reaches an API path.
- Permissions: unchanged on GitHub (Issues write); on GitLab the label roles are those that edit issue metadata (D1).
- Trust: anyone with Issues write could retire or create a claim label, as anyone can remove the in-progress label
  today; the claim coordinates cooperating runs and is no access control.
- Deletion: the verbs delete only `sff-claim-<N>` of the issue they were given; `call`'s `DESTRUCTIVE_OPERATIONS` is
  unchanged. No credential, secret or environment variable is touched.

## Operability

- A live claim is visible as the label `sff-claim-<N>` (its description names the claimer) and as the claim record
  comment on the issue; a refusal's message names the holder.
- A stuck claim is cleared with `release-issue N --claim-host H` / `issue release N --claim-host H`.
- Rollout: a claim made by a wrapper before this change is a legacy claim; a new start refuses it until it is released,
  or forced on GitHub (D6).

## Acceptance Criteria Mapping

| Criterion | Design | Tests |
|---|---|---|
| AC-1.1 | D1, D3 step 5 | forge race tests |
| AC-1.2, AC-1.3 | D3 steps 6–8, D2 | golden start, GitLab start, forge |
| AC-1.4 | D3 table row 1 | golden start, forge |
| AC-1.5 | D2, D8 | golden, GitLab compat, claim-label tests, parity |
| AC-2.1, AC-2.2 | D3 table | golden start, GitLab refusals, forge |
| AC-3.1–AC-3.5 | D4 | golden release, GitLab release, forge |
| AC-3.6 | D7 | steward tests, prefix pins |
| AC-4.1 | D5 | golden claim-check, GitLab claim-check, forge |
| AC-5.1, AC-5.2 | D10 | `test/test_claim_texts.py` |
| UB-1 | D5 | golden claim-check; `gate_claim.py` untouched |
| UB-2 | D2, D8 | parity; golden cases without the options |
| UB-3, UB-4 | D3, D4 | golden start and release |
| UB-5, UB-6 | D2, D7 | claim-label tests, steward tests |

## Files

- New: `src/payload/scripts/github_api/claim_label.py`, `src/payload/scripts/gitlab_api/claim_label.py`,
  `src/payload/test/test_github_api_claim_label.py`, `src/payload/test/test_gitlab_api_claim_label.py`,
  `test/forge/forge_claim_race.py`, `test/forge_gitlab/forge_claim_race.py`, `test/test_claim_texts.py`.
- Changed: `src/payload/scripts/github_api/commands/claim.py`, `src/payload/scripts/gitlab_api/commands/issue.py`,
  `src/payload/scripts/merge_steward.py`, `src/payload/test/github_wrapper_fixtures.py`,
  `src/payload/test/test_github_wrapper_compat.py`, `src/payload/test/test_gitlab_wrapper_compat.py`,
  `src/payload/test/test_merge_steward.py`, `test/test_github_wrapper_fork_parity.py`,
  `test/test_wrapper_verb_instructions.py`, `test/forge/ephemeral.py`, `test/forge_gitlab/ephemeral.py`, and the D10
  texts.

## Residuals

- R1: GitHub retires by name; two concurrent retirements of one claim, overtaken by a whole new claim between one's read
  and its delete, can delete the new claim. Closing it needs GraphQL `deleteLabel` by node id, outside `graphql_only`.
- R2: a start that fails after creating its label exits 1 with the claim held; the orchestrators then move on, so the
  claim stays until the holder re-runs start or it is retired.
- R3: a claim label outlives an issue closed outside the texts (the web interface); such a reopened issue is claimable
  only by its holder or after a retire-by-host.
- R4: dead-host detection, lease expiry and running the retire-by-host are the fleet watch's (W1).
- R5: a GitLab token with only the Security Manager role edits issue metadata but is not listed for labels: no claim.
- R6: a plain release of an issue with no claim label (today's path) racing a new claim can strip that claim's marks.
