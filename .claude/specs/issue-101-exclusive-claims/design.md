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
  to close issue 30390 "Race condition that makes it possible to create duplicated labels". The `409` is
  `create_label`'s `conflict!('Label already exists')` after a title lookup (gitlab-org/gitlab
  `lib/api/helpers/label_helpers.rb`); a concurrent loser that passes the lookup is refused by the create service's
  validation (`render_validation_error!`) or by the index, with another status, and
  `docs/api-reference/gitlab/rest/plan.md` "Project labels API" lists no statuses, so D3 does not depend on the status
  (it re-reads on any error). A project label may share its title with an ancestor group's label (merge request
  274391), hence `include_ancestor_groups=false`. The create's own title lookup includes ancestor groups
  (`available_labels_for` defaults `include_ancestor_groups: true`), so a group label `sff-claim-<N>` refuses every
  create with `409` while the read answers `404`, and the start exits 1 with the create's error (fail-closed).

Permissions: GitHub fine-grained tokens manage labels with Issues write, the permission the claim uses today
(docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens;
`docs/forge-suite.md` token table: "Issues | write | labels, issues, comments and reactions"). GitLab: creating,
editing and deleting a project label needs the Planner, Reporter, Developer, Maintainer or Owner role
(docs.gitlab.com/user/project/labels/), each of which may also edit an issue's labels and assignees, as `issue start`'s
`PUT` needs (docs.gitlab.com/user/permissions/ "Edit issues, including metadata").

Side effects: a label is not a git ref, so no push pipeline starts and no clone fetches it. GitHub runs a workflow that
declares `on: label` when the claim label is created or deleted (the `label` event, activity types `created`,
`edited`, `deleted`, docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows); no
shipped workflow declares one (`templates/ci/`). GitLab has no label pipeline source (the `CI_PIPELINE_SOURCE`
values, docs.gitlab.com/ci/jobs/job_rules/). The label is visible in the label list while the claim is live.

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

One module, shipped as one text in both packages as `github_api/claim_label.py` and `gitlab_api/claim_label.py` (the
precedent is `comment_marker.py`, issue #97 D1): standard library only, importing neither package. It holds:

- `CLAIM_LABEL_PREFIX = "sff-claim-"`; the label name is the prefix and the issue's number (GitHub) or iid (GitLab),
  so no caller text enters it.
- `Claimer`, a frozen dataclass of `host` and `run_id`; `description_of(*, claimer)` gives `host=<host> run=<run>`
  (`CLAIM_DESCRIPTION_FORMAT`); `claimer_of(*, description)` reads it back with the whole-string pattern
  `CLAIM_DESCRIPTION_RE`, whose host and run are `CLAIMER_ID_RE` within their caps, and answers `None` for any other
  description, so every claimer it reads is one that `claimer_host` and `claimer_run` accept.
- `CLAIMER_ID_RE`, `[A-Za-z0-9][A-Za-z0-9._-]*` (ASCII only), applied with `re.fullmatch` as `CLAIM_DESCRIPTION_RE`
  is, and two caps: `CLAIMER_HOST_MAX_LENGTH` is Linux's `HOST_NAME_MAX`
  (man7.org/linux/man-pages/man2/gethostname.2.html), so every Linux host name fits; a macOS host name may run to 255
  characters (gethostname(3), developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/
  man3/gethostname.3.html), which no cap within GitHub's 100 can hold, so such a host is refused naming `--host`
  (AC-1.5) and claims with a shorter `--host`; `CLAIMER_RUN_MAX_LENGTH` is what remains of GitHub's "100 characters or
  fewer" for a label description (docs.github.com/en/rest/issues/labels) after `host=`, ` run=` and the host cap, and
  the registry's run id (`gate_session_register.py`) fits within it. No space, `=` or line break can enter, so the
  description reads back exactly and no line of the claim record comment can begin with `merge-steward:`.
- `claimer_host` (for `--host` and `--claim-host`) and `claimer_run` (for `--run-id`), argparse `type` functions (the
  precedent `_ci_contract.full_sha`): a value outside `CLAIMER_ID_RE` or its option's cap raises
  `argparse.ArgumentTypeError`, so the parser exits 2 naming the option (UB-6).
- `CLAIM_RUN_DEFAULT = "unnamed"`.
- `CLAIM_RECORD_FORMAT = "Claimed for host {host}, run {run}; claim label {label}."`: the claim record comment, sent
  with `issues/create-comment` or `plan#create-an-issue-note`, which `registry.send` marks once
  (`COMMENT_WRITE_OPERATIONS`, issue #97). Its time is the comment's own `created_at` on the forge: one clock for every
  host. It starts with `Claimed`, so the steward's `CLAIM_STARTED_RE` (`^merge-steward: claim-started`, multiline)
  never matches it (UB-5).

Each package's commands module (`claim.py`, `issue.py`) holds its claim label's colour, in the form its create record
takes, and `resolve_claimer(*, host, run_id)`: `host` defaults to `socket.gethostname()` ("Return a string containing
the hostname of the machine where the Python interpreter is currently executing.", docs.python.org/3/library/
socket.html) and `run_id` to `CLAIM_RUN_DEFAULT`; a defaulted host outside `CLAIMER_ID_RE` or its cap raises the
package's claim error naming `--host` (`GitHubAPIError`, `GitLabClaimError`: exit 1). Nothing is written either way
(AC-1.5).

The run id the texts pass is the registry-derived id of the run that claimed the issue (`RUN_ID:` seeded into
`resume_state.md` by `gate_session_register.py`, `.claude/docs/run-identity.md`), which a session resuming that
run's issue reads from the earlier run's `resume_state.md`.

Rejected: the time in the description (every golden body would need a clock seam, and hosts' clocks differ); a JSON
description (longer, same content); the process id as the run default (a re-run would be a new claimer, against
AC-1.4); required options (against UB-2); a host-id file under `config/` (a new configuration with no consumer yet).

### D3 — Start

Reads come first and decide; writes follow.

1. Read the issue (`_fetch_issue`; GitLab `_read_issue`) and refuse one that is not open (UB-3).
2. Resolve the login (`_authenticated_login`; GitLab `_current_user`) and the claimer (D2).
3. Today's login rule: GitHub refuses an assignee other than the login unless `--force` (the assignee test of
   `_claim_is_held_by_another` only; the in-progress label without the login's assignment is decided by step 4);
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
`carries_legacy_claim(*, labels, assignees, in_progress_label)`: the in-progress label or any assignee.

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
  A `404` on the retire means another release retired it and clears the issue itself; this release writes nothing
  more and exits 0 (AC-3.1).
- GitHub retires by name (`issues/delete-label` takes only `{name}`; Residual R1). GitLab retires by the `id` the read
  answered, so a label created after that read is not the one deleted.
- Only a plain release whose claim label exists resolves the claimer (D2); with `--claim-host`, `--host` and
  `--run-id` are not read, and its value goes through `claimer_host` (D2).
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
- A claim ends by the holder's release, a retire-by-host, the steward's release (D7), the release the texts run after
  closing a resolved issue (D10), or the label's deletion by hand.
- An abandoned claim is made claimable by retiring it — the fleet watch W1 will run the retire-by-host for a dead host;
  an operator can run it now. A start is refused while the claim label exists or the issue carries a legacy claim
  (D3), and starters are ordered by the create (D1); R6 names what remains.
- A legacy claim from before this change: GitHub `start-issue --force` claims it; on GitLab a plain `issue release`
  (no claim label, so the issue step only) and then `issue start`.

### D7 — The steward's `issue_release_claim`

Both adapters first delete the claim label by name, a `404`, which `http_json` already answers as success (`{}`) for
a `DELETE`, meaning there was none, then run today's steps unchanged (UB-5): GitHub `DELETE /labels/sff-claim-<N>`,
then `issue_remove_label` and the `DELETE` of every assignee; GitLab `DELETE /labels/sff-claim-<N>` (`:label_id` takes
an id or a title, `rest/plan.md`), then today's `PUT` of `remove_labels` and `assignee_ids: [0]`. The steward ends
every claim on the issue because it returns or settles the work and is no claimer. `merge_steward.py` is standalone
and carries its own `CLAIM_LABEL_PREFIX` (the precedent is its `COMMENT_MARKER` copy); tests pin each copy to a
test-owned literal. The steward workflow's `issues: write` (`templates/ci/github-merge-steward.yml.template`) covers
labels.

Rejected: leaving the steward alone — a returned issue would keep the worker's claim label, and a re-claim by any other
run would be refused (AC-3.6).

### D8 — Options, defaults and the test seams

| Verb | `--host` | `--run-id` | `--claim-host` |
|---|---|---|---|
| GitHub `start-issue` and its nested `issue start` | yes | yes | — |
| GitHub `release-issue` and its nested alias `issue release` | yes | yes | yes |
| GitLab `issue start` | yes | yes | — |
| GitLab `issue release` | yes | yes | yes |
| `claim-check`, both wrappers | — | — | — |

- argparse defaults are `None`, which no `type` sees ("the type converter is only applied if the default is a
  string", docs.python.org/3/library/argparse.html); the handler resolves them (D2), so no parser's shape depends on
  the machine.
- GitHub: `_add_start_issue_arguments` gains the two options; release gets its own argument adder, and claim-check
  keeps `_add_issue_number_argument`. GitLab: `_register_claims` adds them to `start` and `release`.
- Fork parity: `test_the_parsers_match_option_by_option` compares each subparser with the fork's (`v2026.11.10.1`),
  which has none of these options, and `ParserDeviation` overrides only an attribute of an argument both sides have.
  `ParserAddition(spelling, argument, reason)` and `PARSER_ADDITIONS` list each argument the product adds on purpose:
  the test asserts the product has it and sets it aside before the comparison, which still covers every other argument
  (the pattern of `_set_deviations_aside`).
- Golden cases (`github_wrapper_fixtures.py`): routes for `issues/get-label`, `issues/create-label`,
  `issues/create-comment` and `issues/delete-label`. argv gives `--host` and `--run-id` in every case that reaches the
  claimer, golden and GitLab alike: every start case past D3 step 1 and every plain release case whose claim label
  exists (D4); every other case keeps today's argv, so no case depends on the test machine's host name. A case is
  `c_only` where its argv gives a new option, or its output or a request other than `GET` differs from the fork's (the
  parity test compares only those), so a claim-check or release case with no claim label stays a parity case where it
  is one today.
  `start-issue/exit-0/already-yours-writes-nothing` becomes `start-issue/exit-1/legacy-claim-refused`; new cases follow
  D3's and D4's rows and AC-1.5, for the flat and the nested spellings (`words`).
- The defaults, which no `GoldenCase` can fix: `test_github_wrapper_compat.py` and `test_gitlab_wrapper_compat.py`
  monkeypatch `socket.gethostname` to a fixed name; `resolve_claimer` answers that host and `unnamed`, a name outside
  the pattern and a name over the host cap are each refused naming `--host`, and one start and one release given
  neither option claim and release (UB-2).
- `test/test_wrapper_verb_instructions.py`: the `ABSENT_ROWS` row `(STEP_6_CLAUDE, "--run-id")`, whose premise is that
  no wrapper has a `--run-id` option, goes, since the release verbs now take one (D10 puts it into Step 6); the
  `remove-label` row stays; the `PRESENT_ROWS` row `(STEP_6_CLAUDE, "issue label-remove")` becomes
  `(STEP_6_CLAUDE, "issue release")`, as Step 6 now names the release verb.

### D9 — The forge race tests

`test/forge/forge_claim_race.py` and `test/forge_gitlab/forge_claim_race.py` run in the `forge` and `forge-gitlab`
jobs, which already run the whole directory (`python scripts/run_tests.py --workers 1 test/forge`, and
`test/forge_gitlab`, `.github/workflows/ci.yml`), inside the session's `ephemeral_repository` / `ephemeral_project`.

- Concurrency: `SubprocessWrapperRunner.run_together(*, argument_lists)` in each `ephemeral.py` starts every process
  before it waits for any and answers their `Invocation`s in order. Its process code, `_invoke_together`, sits beside
  `_invoke` in `test/forge/ephemeral.py`, and the GitLab `ephemeral.py` reuses it through `_REUSED`; it captures bytes,
  and each `run_together` decodes them as its own `run` does (GitLab: `STDOUT_ERRORS`, `STDERR_ERRORS`). It bounds
  each process by `SUBPROCESS_TIMEOUT_SECONDS`, as `_invoke` does: when one cannot start or outlives it, it kills every
  process it started and finishes each one's `communicate()` (the cleanup `Popen.communicate` documents after
  `TimeoutExpired`, docs.python.org/3/library/subprocess.html), then raises `ForgeCommandError`. Only `ephemeral.py`
  imports `subprocess` (layout rule); the test modules give no `--path owner=`, `repo=` or `id=`.
- `test_concurrent_claimers_leave_one_holder`: for each of several fresh issues, several claimers
  (`--host forge-host-<i> --run-id forge-run-<i>`) start it together; exactly one exits 0 and every other exits 1 with
  a claim refusal (its error names the holder or the claim label), so a claimer refused for another reason, a rate
  limit included, fails the test naming it; the claim label, read through `call`, names the winner; the issue carries
  the in-progress label and the login; its comments, re-read (bounded) until a claim record comment appears, hold one,
  marked, naming the winner (AC-1.1 to AC-1.3, AC-2.1). A loser may be refused at D3 step 4 or step 5: step 5's
  branches are proven by the golden and the GitLab create-error cases, and that no loser posts a claim record
  comment by the golden `writes` (P2). The race's issues and claimers stay within GitHub's secondary rate limits
  (docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api).
- `test_the_holder_reclaims_and_others_are_refused`: the holder's re-run exits 0 and posts nothing; another claimer's
  start and plain release exit 1, and the label, the issue's labels and its assignees are unchanged (AC-1.4, AC-2.1,
  AC-3.2).
- `test_retire_by_host`: `--claim-host` of another host exits 0 and changes nothing; of the holder's host exits 0, after
  which the label, the in-progress label and the assignment are gone and a new claimer's start exits 0; that new
  claimer's plain release exits 0 and leaves the three gone again (AC-3.1, AC-3.4, AC-3.5).
- `test_claim_check_counts_the_claim_label`: a claim label made with `call` on an otherwise unclaimed issue makes
  claim-check exit 0; retired, exit 3 (AC-4.1).
- Every issue, comment and label lives in the ephemeral repository or project and goes with it.

### D10 — The texts

Every site below runs its verb with `--run-id <run id>`, but the retire-by-host form, which reads no run id (D4):

- `clients/claude/commands/work-issue.md` Step 2: `start-issue <X> --run-id <run id>` / `issue start <X> --run-id
  <run id>`. The claim records this machine's host name (the `--host` default) and the run id and refuses an issue
  another host or run holds; a takeover, still only on the explicit go-ahead, of a claim label first runs
  `release-issue <X> --claim-host <host>` / `issue release <X> --claim-host <host>`; of a legacy claim, GitHub runs
  `start-issue <X> --force --run-id <run id>`, GitLab `issue release <X> --run-id <run id>` and then the start (D6).
  Step 8: the steward re-claim, and a release of the claim after X is closed. "Escalation and the ambiguous-issue
  path": the release.
- `clients/claude/agents/issue-work-orchestrator.md` and `clients/kiro/agents/issue-work-orchestrator.md`: SELECT
  step 4 as Step 2; the ambiguous-issue release; the steward re-claim; RESOLVE releases the claim after it closes X.
- `clients/claude/commands/auto-work.md`, `clients/kiro/prompts/auto-work.md`: the claim and the ambiguous release.
- `clients/claude/commands/close-session.md`, `clients/kiro/prompts/close-session.md`: the Step 2 re-claim; Step 6
  removes a claim with the release verb instead of `label-remove` and `assign`, which would leave the claim label live.
- `clients/common/docs/delivery.md`: the steward re-claim.
- `clients/claude/rules/issue-tracking.md` Claiming and the Metadata bullet of the issue-tracking steering in
  `prompts/setup-kiro.txt`: the claim and the release run with `--run-id <run id>`; the `auto-work.kiro.hook` prompt
  there: the claim.

Unchanged, as no statement there becomes false: `prompts/setup-claude.txt` and the rest of `prompts/setup-kiro.txt`
(they name the verbs and their contract).

### Data flow

```
start N:  read issue -> refuse? -> read login -> read sff-claim-N
            mine -> (issue writes) ; another -> exit 1 ; absent+legacy -> exit 1 ; absent -> create
            create ok | lost answer -> comment -> issue writes -> re-read issue + label -> exit 0
            create refused, another holds -> exit 1
release N: read sff-claim-N -> retire (own / --claim-host match) -> issue step ; else exit 1 or 0, no writes
            retire answers 404 -> exit 0, no further writes
claim-check N: read issue + sff-claim-N -> exit 3 iff open and none of the three
steward:  delete sff-claim-N (404 ok) -> today's label and assignee removal
```

## Testing Strategy

- Golden start cases (`github_wrapper_fixtures.py` `_start_cases`, run by `test_github_wrapper_compat.py`): acquire,
  idempotent re-claim, `--strict`, another holder with and without `--force`, a label naming no claimer with and
  without `--force` (exit 1, no write), a lost race (create error, the re-read names another), a lost answer (the
  re-read names this claimer), a create error with the label absent on the re-read (exit 1, the create's error, no
  comment and no issue write), a legacy claim refused, `--force` over a legacy claim, an unverified claim — AC-1.2 to
  AC-1.4, AC-2.1, AC-2.2, UB-3.
- Golden release cases (`_release_cases`): each row of D4, its "none" variants included, and a retire answering `404`
  (no further write), the retire written before the issue step — AC-3.1 to AC-3.5, UB-4.
- Golden claim-check cases (`_claim_check_cases`): open and closed against the claim label, the in-progress label and
  an assignee, and a claim-label read answering an error other than `404` (exit 1) — AC-4.1, UB-1.
- Given `--host`, `--run-id` and `--claim-host` values outside the pattern or over their cap exit 2 naming the option,
  in the golden cases and the GitLab compatibility suite; the defaults as D8 says — AC-1.5, UB-2, UB-6.
- GitLab exchanges (`test_gitlab_wrapper_compat.py`): start (acquire; re-claim; another holder; create `409`, the
  re-read names another; create errors, the re-read names this claimer; create errors, the label absent), release
  (keeping other assignees; a retire answering `404`, no further write), claim-check and the start refusals — AC-1.1
  to AC-1.5, AC-2, AC-3.1 to AC-3.5, AC-4.1.
- `src/payload/test/test_github_api_claim_label.py` (pytest only, cross-wrapper decision X1) pins both copies as
  `test_github_api_comment_marker.py` pins `comment_marker.py`, each loaded by path inside the test body
  (`_load_by_path`): the two copies are byte-identical and import neither package; the description round trip and the
  refusal of ids outside the pattern or the caps, by examples; `description_of` at both caps is at most GitHub's 100
  characters; the claim record text never matches `CLAIM_STARTED_RE` and carries the marker once; `CLAIM_LABEL_PREFIX`
  equals a test literal — AC-1.5, AC-3.6, UB-5, UB-6.
- `test/test_github_api_claim_label_properties.py` (`hypothesis`, a dev dependency, X1): P4 on both copies, loaded by
  path inside each test body; valid ids drawn from the test's own alphabet and caps, invalid ones holding a space,
  `=`, a line break or a non-ASCII letter, starting with `.`, `_` or `-`, or one character past the cap — never
  generated from `CLAIMER_ID_RE`.
- `src/payload/test/test_merge_steward.py`: each adapter's `issue_release_claim` sends the label deletion first,
  takes a `404`, then today's calls; the steward's prefix equals the literal — AC-3.6, UB-5.
- `test/test_github_wrapper_fork_parity.py` with `PARSER_ADDITIONS` — AC-1.5, UB-2.
- `test/test_wrapper_verb_instructions.py`: one `PRESENT_ROWS` row per D10 site naming its verb with `--run-id` — the
  start verb at the claim and re-claim sites, the release verb at the ambiguous-issue, RESOLVE, work-issue Step 8,
  close-session Step 6 and issue-tracking sites; at the three AC-5.1 sites, a row for the statement that the claim
  records the host id; a test that no code span in the D10 files under `clients/` runs a start verb, or a release
  verb without `--claim-host`, with an argument but without `--run-id`; and a test that at RESOLVE (both
  orchestrators) and work-issue Step 8 the release verb with `--run-id` stands after the close (`update-issue`), by
  position in the section's text, as `test_the_housekeeping_agent_tries_the_wrapper_before_a_cli` orders its steps by
  position (these sections have no numbered steps) — AC-5.1, AC-5.2.
- `test/test_forge_support.py`: `_invoke_together`, with `subprocess.Popen` replaced by a recorder, starts every argv
  as a list, with no shell or `env`, before the first wait, answers in argument order, and kills every process it
  started and finishes its `communicate()` when one cannot start or outlives the bound;
  `test/test_forge_gitlab_support.py` the same for GitLab's `run_together` and its decoding — AC-1.1.
- The forge race tests of D9 — AC-1.1 to AC-1.4, AC-2.1, AC-3.1, AC-3.2, AC-3.4, AC-3.5, AC-4.1.

The end-to-end check is the forge race tests, run by the `forge` and `forge-gitlab` CI jobs on ephemeral `sff-test-*`
repositories and projects; no step is a person's.

## Correctness Properties

| Id | Property | Kind | Oracle |
|---|---|---|---|
| P1 | Concurrent starts of one issue: exactly one exits 0, and the label names it | example, repeated | forge |
| P2 | A refused start or release writes nothing, a refused create aside | example | golden `writes`, GitLab, forge |
| P3 | A release retires before it clears the issue | example | golden write order |
| P4 | Round trip of every valid claimer; an invalid or over-cap id refused, read as none | property | `hypothesis` |
| P5 | claim-check exits 3 iff open with no claim label, in-progress label or assignee | examples | golden, GitLab |

P4 is `claimer_of(description_of(c)) == c` for every valid `c`, and an id outside the pattern or over its cap refused
by `claimer_host` and `claimer_run` and read as no claimer by `claimer_of`; its module is under `test/`.

## Security Considerations

- Input handling: `--host`, `--run-id` and `--claim-host` are checked against `CLAIMER_ID_RE` (ASCII, whole string) and
  their caps before they reach a label description, a comment or a request; the label name holds only the prefix and
  the issue number, so no caller text reaches an API path.
- Permissions: unchanged on GitHub (Issues write); on GitLab the label roles are those that edit issue metadata (D1).
- Trust: any token that can manage the repository's or project's labels (GitHub Issues write or Pull requests write,
  docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens; GitLab Planner
  or above, D1) can create or retire a claim label, as anyone can remove the in-progress label today; the claim
  coordinates cooperating runs and is no access control.
- Disclosure: the host id (by default the machine's host name) and the run id are published in the claim label's
  description and the claim record comment, to every reader of the repository or project. The texts pass no `--host`
  (D10), so every claim they make publishes the host name. The claim record comment stays on the issue after the
  claim ends, as no verb deletes it. A verb run by hand with `--host` publishes that id instead.
- Deletion: the verbs delete only `sff-claim-<N>` of the issue they were given; `call`'s `DESTRUCTIVE_OPERATIONS` is
  unchanged. No credential, secret or environment variable is touched.

## Operability

- A live claim is visible as the label `sff-claim-<N>` (its description names the claimer) and as the claim record
  comment on the issue; a refusal's message names the holder.
- A stuck claim is cleared with `release-issue N --claim-host H` / `issue release N --claim-host H`, H the host
  exactly as the label's description and a refusal message spell it (a host spelled otherwise matches nothing, and
  the command exits 0 having written nothing); a legacy claim as D6 says; a label whose description names no claimer
  only by deleting it (`call issues/delete-label`, `call plan#delete-a-project-label`; neither is in
  `DESTRUCTIVE_OPERATIONS`).
- Rollout and breaking changes (`design-principles.md` §3): exclusivity holds once every host that claims from the
  backlog runs a release with this change. A pre-change wrapper reads a post-change claim as its own and claims it
  (`_claim_is_held_by_another`; GitLab `start_issue`), and its release clears the issue but leaves `sff-claim-<N>`
  live, so the issue is refused to every other claimer until its holder releases it or a retire-by-host. A claim a
  pre-change wrapper made is a legacy claim, which a new start refuses until it is released, or forced on GitHub (D6).
  GitLab's `issue release` keeps other assignees (AC-3.3); close-session Step 6 releases with the release verb (D10).
  A rollback to a pre-change release leaves every claim label in place, inert to that release and live again after
  the next roll-forward.

## Acceptance Criteria Mapping

| Criterion | Design | Tests |
|---|---|---|
| AC-1.1 | D1, D3 step 5 | forge race tests, `run_together` support tests, GitLab create errors |
| AC-1.2, AC-1.3 | D3 steps 6–8, D2 | golden start, GitLab start, forge |
| AC-1.4 | D3 table row 1 | golden start, forge |
| AC-1.5 | D2, D8 | golden, GitLab compat, claim-label tests, parity |
| AC-2.1, AC-2.2 | D3 table | golden start, GitLab refusals, forge |
| AC-3.1–AC-3.5 | D4 | golden release, GitLab release; forge for AC-3.1, AC-3.2, AC-3.4, AC-3.5 |
| AC-3.6 | D7 | steward tests, prefix pins |
| AC-4.1 | D5 | golden claim-check, GitLab claim-check, forge |
| AC-5.1, AC-5.2 | D10 | `test/test_wrapper_verb_instructions.py` |
| UB-1 | D5 | golden claim-check; `gate_claim.py` untouched |
| UB-2 | D2, D8 | parity; compat start and release without the options (D8) |
| UB-3, UB-4 | D3, D4 | golden start and release |
| UB-5, UB-6 | D2, D7 | claim-label tests, steward tests |

## Files

- New: `src/payload/scripts/github_api/claim_label.py`, `src/payload/scripts/gitlab_api/claim_label.py`,
  `src/payload/test/test_github_api_claim_label.py`, `test/test_github_api_claim_label_properties.py`,
  `test/forge/forge_claim_race.py`, `test/forge_gitlab/forge_claim_race.py`.
- Changed: `src/payload/scripts/github_api/commands/claim.py`, `src/payload/scripts/gitlab_api/commands/issue.py`,
  `src/payload/scripts/merge_steward.py`, `src/payload/test/github_wrapper_fixtures.py`,
  `src/payload/test/test_github_wrapper_compat.py`, `src/payload/test/test_gitlab_wrapper_compat.py`,
  `src/payload/test/test_merge_steward.py`, `test/test_github_wrapper_fork_parity.py`,
  `test/test_wrapper_verb_instructions.py`, `test/forge/ephemeral.py`, `test/forge_gitlab/ephemeral.py`,
  `test/test_forge_support.py`, `test/test_forge_gitlab_support.py`, and the D10 texts.

## Residuals

- R1: GitHub retires by name; two retirements of one claim, overtaken by a new claim between one's read and its delete,
  can delete the new claim. Closing it needs GraphQL `deleteLabel` by node id, outside `graphql_only`.
- R2: a start that fails after creating its label exits 1 holding the claim until its holder re-runs start or a retire.
- R3: a claim label outlives an issue closed outside the texts; reopened, only its holder or a retire frees it.
- R4: dead-host detection, lease expiry and running the retire-by-host are the fleet watch's (W1).
- R5: a GitLab token with only the Security Manager role edits issue metadata but is not listed for labels: no claim.
- R6: a plain release reading no claim label, or an issue step after a stale-read start, can strip a new claim's marks.
- R7: bumping `src/hooks/CONTRACT_VERSION` so SELECT 1b fast-forwards lagging checkouts is the promotion's call.
- R8: `gate_claim.py`'s block message (unchanged, UB-1) names `issue start <N>` without `--run-id`; a claim made from it
  is run `unnamed`, refused by the texts' `--run-id` verbs and freed by a release without it or a retire-by-host.

## Iteration 03 changes

- test-architect B9 → Testing Strategy (GitLab exchanges: a retire answering `404`).
- test-architect B10 → Testing Strategy (`test_wrapper_verb_instructions.py`: the release after the close).
- test-architect C1 → D4 (only a plain release whose claim label exists resolves the claimer); D8 golden cases.
- test-architect C2, C4 → D9 `test_concurrent_claimers_leave_one_holder`.
- test-architect C3, standards C4 → Testing Strategy (one claim-label module); Files.
- test-architect C5, spec-review D1 → D10 (the `setup-kiro.txt` sites); requirements AC-5.2.
- test-architect D1 → Testing Strategy (properties module).
- spec-review C1 → Residuals R8; R6 and R7 shortened to keep the section within its limit.
- best-practice C1 → D2 (`CLAIMER_ID_RE`: macOS host names).
- best-practice C2, devops D2 → D9 Concurrency; Testing Strategy (`test_forge_support.py`).
- security C3 → D2 (`claimer_of`).
- security C4 → Security Considerations (Disclosure).
