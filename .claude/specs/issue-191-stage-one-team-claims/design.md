# Design — issue #191: a team claims issues of a no-commit target before a companion exists

Type: FEATURE. Tier: M. Scope: `requirements.md` (AC-1.1 to AC-7.1, UB-1 to UB-6), frozen. Binding decisions: DL-001 to
DL-015, DL-008 superseded by DL-013.

E2E: `test_team_claimers_race_on_the_claims_place` in `test/forge/forge_claim_race.py`, run by the `forge` job, and in
`test/forge_gitlab/forge_claim_race.py`, run by the `forge-gitlab` job, of `.github/workflows/ci.yml`; each on the
ephemeral `sff-test-*` target and a second ephemeral `sff-test-*` claims place it creates and deletes. Both jobs run
their whole directory (`python scripts/run_tests.py --workers 1 test/forge`, `... test/forge_gitlab`), so no workflow
changes.

## Overview

| Piece | File | Change |
|---|---|---|
| C1 Mode record | `src/payload/scripts/install_mode.py` | the `claims` member: `set --claims`, `get --claims`, `read_claims` |
| C2 Hook reader | `src/hooks/hooklib.py` | `recorded_claims_place` |
| C3 GitHub wrapper | `src/payload/scripts/github_wrapper.py`, `github_api/commands/claim.py`, `github_api/claim_label.py` | the claims kinds, the team branch of the claim verbs, `list-claims` / `issue claims` |
| C4 GitLab wrapper | `src/payload/scripts/gitlab_wrapper.py`, `gitlab_api/commands/issue.py`, `gitlab_api/commands/_common.py`, `gitlab_api/claim_label.py` | the same for GitLab, `issue claims` |
| C5 Claim gate | `src/hooks/gate_claim.py` | team mode runs the claim check |
| C6 Work texts | `clients/claude/commands/work-issue.md`, `auto-work.md`, `continue-work.md`, `close-session.md`, `clients/claude/agents/issue-work-orchestrator.md`, `clients/claude/rules/issue-tracking.md` | the team claim |
| C7 Setup prompt | `prompts/setup-claude.txt` | Rule 8: the team question and the token prerequisite |
| C8 End to end | `test/forge/ephemeral.py`, `test/forge/forge_claim_race.py`, `test/forge_gitlab/ephemeral.py`, `test/forge_gitlab/forge_claim_race.py` | the claims place of a run; the race on it |
| C9 Documentation | `docs/forLLMConsumption.md`; the module docstrings of `github_wrapper.py`, `gitlab_wrapper.py`, `github_api/commands/claim.py` and `gitlab_api/commands/issue.py`; the `GitLabNoCommitRefusedError` docstring of `gitlab_api/errors.py` | the map's `src/hooks/` bullet (the gate's team branch), `install_mode.py` bullet (the claims member, `get --claims`), `github_api/`, `gitlab_api/` and claim-label bullets, and each wrapper's "The no-commit install" paragraph (the team branch of the claim verbs, the list verb, the claim check and the list verb reading the record); the claim modules' verb accounts; the claims-place refusals, one of them raised after the handler's claims-project read; the map kept under its cap |

The claim label's format and texts are unchanged (UB-4); `claim_label.py` gains one reader, in both byte-identical
copies.

## Design

### C1 — The claims member of the mode record (AC-1.1 to AC-1.3, UB-5)

`install_mode.py` gains `FIELD_CLAIMS` (`claims`), `OPTION_CLAIMS` (`--claims`), `STATE_NO_CLAIMS` (`none`),
`LINE_RECORDED_CLAIMS` (`recorded claims {place}`) and `CLAIMS_PLACE_RE`, applied with `re.fullmatch`:
`[^\s/]+(?:/[^\s/]+)+|[0-9]+` — two or more non-empty `/`-separated parts holding no whitespace, or ASCII digits.

- `record_mode(*, clone, mode, disclosure=None, claims=None)` writes `{"mode": …}`, then `disclosure` where given, then
  `claims` where given, replacing the record as today. Before any write it raises `ModeRecordError` naming
  `--claims` when `claims` is given with `committed`, or is not a string `CLAIMS_PLACE_RE` matches (AC-1.2). The value
  is checked here and not by an argparse `type`, so the refusal exits 1 through `main`'s `InstallModeError` path, not
  2. `set` without `--claims` writes no `claims` member (AC-1.1).
- `read_claims(*, clone) -> Optional[str]` returns None where there is no record or no member. A member that is a
  string `CLAIMS_PLACE_RE` matches is returned; any other member, a JSON null, a number or a list included, raises
  `ModeRecordError` naming the record and the member (DL-010). A record `_record_object` refuses raises its error.
- The command line: `set` takes `--claims PLACE` and prints `recorded claims <place>` after its other lines. `get`
  takes `--claims`, in one mutually exclusive group with `--disclosure`, and prints `read_claims`'s place or `none`; an
  error exits 1 (AC-1.3). The module docstring's USAGE, FILES and REFUSALS name the member.

`read_mode`, `read_disclosure`, `setup_hooks.recorded_mode`, the git hooks' `recorded_mode` and
`hooklib.recorded_install_mode` read their own members and are not changed (UB-5).

### C2 — The claims reader of the hooks (AC-4.2)

`hooklib.py` gains, after `no_commit_install`, the copies `INSTALL_MODE_CLAIMS_FIELD` (`claims`) and
`INSTALL_MODE_CLAIMS_RE`, each with a comment naming its twin, and:

- `recorded_claims_place(project_dir: Path) -> Optional[str]`. It reads the record as `recorded_install_mode` does
  (`_git_common_dir_noexec`, the bytes, `_install_mode_document`) and returns the `claims` member where the object's
  `mode` is a string in `INSTALL_MODES` and the member is a string `INSTALL_MODE_CLAIMS_RE` matches whole. Everything
  else gives None: no common directory, no record, an `OSError`, a document `_install_mode_document` refuses, another
  `mode`, and any other member. That is `install_mode.read_claims` with every raise turned into None. It starts no
  process and never raises.

### C3 — The GitHub wrapper (AC-2.1 to AC-2.5, AC-3.1, AC-5.1, UB-1 to UB-4, UB-6)

**Classification.** `github_wrapper.py` gains two kinds beside `REFUSED` and `OPENS_PULL`: `CLAIMS_WRITE` for
`cmd_start_issue` and `cmd_release_issue`, which leave `REFUSED_HANDLERS`, and `CLAIMS_READ` for `cmd_claim_check` and
the new `cmd_issue_claims`. `_no_commit_kind` answers them from the handler the parser carries, so the flat and the
nested spelling of a verb are one entry. Every other handler and `call` record keeps its kind, so every other refused
verb, and a `call` of a write record whatever `--path owner=`/`repo=` it names, stays refused (UB-3).

**`_refuse_no_commit(*, args, owner, repo, token) -> Optional[ClaimsRepository]`.** `main` calls it where it calls it
today, right after `_refuse_unless_ephemeral` (UB-6), with `_detect_repo`'s owner and repo and the loaded token, and
sets its answer on `args` as `claims_place` (`claim.DEST_CLAIMS_PLACE`, DL-007). Its steps:

1. A kind of None returns None at once. No `install_mode` module, or a directory git names no clone for, returns None
   (UB-1). A failing import refuses `REFUSED`, `OPENS_PULL` and `CLAIMS_WRITE` as today and returns None for
   `CLAIMS_READ`, as step 2 treats an unreadable record.
2. `read_mode`. A `ModeRecordError` refuses `REFUSED`, `OPENS_PULL` and `CLAIMS_WRITE` with
   `UNREADABLE_RECORD_REFUSAL`, as #172 refuses a write, and returns None for `CLAIMS_READ`, so the verb reads the
   target, as #172 leaves every read (AC-2.5, DL-013). A mode other than `no-commit` returns None (UB-1). `REFUSED`
   and `OPENS_PULL` go on as today.
3. `read_claims`. A `ModeRecordError` is step 2's: `CLAIMS_WRITE` refuses, `CLAIMS_READ` returns None (AC-2.5). None:
   `CLAIMS_WRITE` refuses with `NO_COMMIT_REFUSAL`, as #172 refuses it (UB-2), and `CLAIMS_READ` returns None.
4. The marker. With the test marker set (`marker_set`) and a last `/`-separated part of the place that does not start
   with `EPHEMERAL_REPOSITORY_PREFIX`, it refuses with `{verb}: the test marker (-X sff_test_marker) is set and the
   claims place {place} is not an sff-test-* repository; nothing was sent` (AC-5.1).
5. The place. Not exactly two `/`-separated parts, or a part that is `.` or `..`, refuses with `{verb}: the claims
   place {place} ({record}) is not a repository <owner>/<name>; nothing was sent`.
6. The target (DL-015). Through a `Transport(token=token)` it reads the place and then the target with `repos/get`
   (`GET /repos/{owner}/{repo}`, `docs/api-reference/github/rest/repos.md` "Get a repository"); the transport follows
   a renamed repository's redirect (`CredentialStrippingRedirectHandler`). Equal `id`s refuse with `{verb}: the claims
   place {place} ({record}) is the target; a team's claims live in a repository that is not the target; nothing was
   written`. A read that raises (`GitHubAPIError`, `UNANSWERED_REQUEST_ERRORS`) or answers no integer `id` refuses
   with `{verb}: the claims place {place} ({record}) could not be compared with the target: {problem}; nothing was
   written`.
7. It returns `ClaimsRepository(owner, repo)`, a frozen dataclass of `claim.py`.

Every refusal is a `GitHubAPIError` raised before any write, and before any request but step 6's two reads, which
`main` logs as one line and maps to exit 2 (AC-2.5). No message carries a token. With an unreadable record `hooklib`
reads no no-commit install, so the claim gate runs the claim check, which reads the target, and its exit 3 blocks.

**The team branch of the claim verbs.** Each of the three claim handlers first reads
`getattr(args, DEST_CLAIMS_PLACE, None)`; None runs today's body unchanged (UB-1). A `ClaimsRepository` runs its team
function, which calls the existing label helpers (`_read_claim_label`, `_acquire_claim_label`, `_retire_claim_label`)
with the place's owner and repo, and reads the target only through `_fetch_issue`:

- `_team_start`: `_fetch_issue` of N on the target; a state other than `open` raises (exit 1). `resolve_claimer`, then
  `_read_claim_label` on the place. None: `_acquire_claim_label` on the place. A label: `_refuse_held_claim_label`,
  which refuses another claimer or none with or without `--force`, and this claimer under `--strict` (AC-2.2, UB-4).
  Then `_verify_claims_label`, a fresh `_read_claim_label` on the place that raises unless the label names this
  claimer. It prints `{number, state, claims, claimed, verified}`. No login read, no assignee, legacy-claim or claim
  record step, and no request but the issue read and step 6's repository read reaches the target (AC-2.1).
- `_team_release`: `_read_claim_label` on the place. None prints `{number, claims, claimed: false}`, nothing written.
  A label: `_release_retires` decides as today (a plain release refuses another claimer or none, exit 1;
  `--claim-host H` retires host H's, whatever its run, and otherwise writes nothing); a retire goes to the place, and
  its `404` counts as retired. It prints `{number, claims, claimed}`. No request but step 6's repository read reaches
  the target (AC-2.3).
- `_team_claim_check`: `_fetch_issue` of N and `_read_claim_label` on the place. `claimed` is the place's label alone;
  exit 3 when the issue is open and unclaimed, else 0 (AC-2.4, UB-4). It prints today's keys and `claims`.

In team mode the `_retire_hint` of a start or release refusal, for a label naming no claimer, names the claims place
and the label, to be deleted there by a person who can write there, in place of the `call`.

A race is ordered by the forge refusing a second label of one name, as in #101; `_acquire_claim_label`'s re-read and
`_refuse_unreadable_taken_label` are unchanged.

**The list verb** (DL-006). `list-claims` and `issue claims`, one `ClaimSubcommand` entry of `CLAIM_SUBCOMMANDS`,
taking no argument, with `cmd_issue_claims` as its handler. It reads the place, or the target where `claims_place` is
None (AC-3.1), with `registry.pages` of `issues/list-labels-for-repo` (`GET /repos/{owner}/{repo}/labels`,
`docs/api-reference/github/rest/issues.md` "List labels for a repository") and `per_page`
`_issue_list.GITHUB_MAX_PER_PAGE`. It keeps the labels whose name `claim_label.issue_of_label` reads and prints them as
one JSON list sorted by number: `{number, host, run}` where `claimer_of` reads the description, else `{number,
description}`. Past `_refuse_no_commit` it sends only that read.

**`claim_label.py`** gains `CLAIM_LABEL_RE` (`re.escape(CLAIM_LABEL_PREFIX)` then `([1-9][0-9]*)`) and
`issue_of_label(*, name: str) -> Optional[int]`, the number of a whole-matching name, else None. The two copies stay one
text.

### C4 — The GitLab wrapper (AC-2.1 to AC-2.5, AC-3.1, AC-5.1, UB-1 to UB-4, UB-6)

**Classification.** `_handler_kinds` moves `issue.start_issue` and `issue.release_issue` from `REFUSED` to
`CLAIMS_WRITE`, and gives `issue.claim_check_issue` and the new `issue.claims_issue` `CLAIMS_READ`; every other entry,
and `_call_kind`, is unchanged (UB-3).

**`_refuse_no_commit(*, argv, args, project_id) -> Optional[str]`.** `_run` passes the configured `project_id` in both
branches, still right after `_refuse_unless_ephemeral` (UB-6), and in the handler branch sets the answer on `args` as
`claims_project` (`_common.DEST_CLAIMS_PROJECT`). Steps 1 to 3 are C3's, raising `GitLabNoCommitRefusedError` (exit 2)
with `NO_COMMIT_LINE` and `UNREADABLE_LINE` for `CLAIMS_WRITE` and returning None for `CLAIMS_READ` on a failing
import, an unreadable record or claims member (AC-2.5, DL-013). GitLab names every place of AC-1.2, so there is no
form step. Then:

- The marker. With the marker set and `is_ephemeral_project(project_id=place)` false, a numeric id included, it
  refuses with `{verb}: the test marker (-X sff_test_marker) is set and the claims place {place} is not a
  <namespace>/sff-test-* project path; nothing was sent` (AC-5.1).
- The target (DL-009). Where the place and `project_id` are both paths and equal casefolded, or both numeric and equal
  as numbers, it refuses with `{verb}: the claims place {place} ({record}) is the target project; nothing was sent`.
  Where exactly one is numeric, the decision is the handler's first request (below).
- It returns the place.

**The team branch.** `start_issue`, `release_issue` and `claim_check_issue` read
`getattr(args, DEST_CLAIMS_PROJECT, None)`; None runs today's body (UB-1). A place runs, first,
`_refuse_the_target_as_claims(*, transport, project, claims)`: where exactly one of the two is numeric it reads the
claims project (`tenant-scale#retrieve-a-project`, `id` the place; docs.gitlab.com/api/projects/#retrieve-a-project)
and raises `GitLabNoCommitRefusedError`, naming the place and the target project, when its `id` equals a numeric
target, or its `path_with_namespace` (the member `test/forge_gitlab/forge_fixture.py` reads) casefolded equals a path
target, or the member it compares is not an integer `id` or a string `path_with_namespace` (DL-015); where both are
paths or both numeric it sends nothing. Then:

- start: `_read_issue` on the target and `_refuse_not_open` (exit 1); `resolve_claimer`; `_read_claim_label` on the
  place; None → `_acquire` on the place, a label → `_refuse_unless_named` with `NOT_CLAIMED`. Where `_acquire` raises
  the create's own error with `status_code` `409` (`docs/api-reference/gitlab/conventions.md`: resource already
  exists), the re-read having shown no label, the team start raises `GitLabClaimError` naming `sff-claim-<N>` and its
  unknown holder, without the create's answer, as GitHub's `_refuse_unreadable_taken_label` does; any other create
  error is raised as it is (DL-014). Then a fresh `_read_claim_label` on the place and `_verify_claim_label`. It
  prints `{iid, state, claims, claimed}`. No `_current_user`, no `PUT`, no note (AC-2.1). GitLab's `issue start` has
  no `--force` or `--strict`: another claimer or none is refused, this claimer's label is a re-claim (AC-2.2).
- release: `_read_claim_label` on the place. None, or `--claim-host H` with a label not naming host H, prints `{iid,
  claims, claimed}` with nothing written. A plain release runs `_refuse_unless_named` with `NOT_RELEASED`. A retire
  goes to the place (`_retire_claim_label`), its `404` counting as retired; no issue step (AC-2.3).
- claim-check: `_read_issue` on the target and `_read_claim_label` on the place; prints `{iid, state, claims,
  claimed}`, `claimed` the place's label alone, and returns 3 when `opened` and unclaimed (AC-2.4).

In team mode the `_retire_hint` of `_refuse_unless_named`, for a label naming no claimer, names the claims place and
the label, to be deleted there by a person who can write there, in place of the `call`.

**The list verb** (DL-006). `issue claims`, registered in `_register_claims`, handler `claims_issue`: the guard above
where a place is set, then `registry.pages` of `plan#list-all-project-labels` on the place or, with none, the target,
with `include_ancestor_groups` `false` and `search` `sff-claim-` (docs.gitlab.com/api/labels/#list-all-project-labels);
the labels `issue_of_label` reads, sorted, as `{iid, host, run}` or `{iid, description}`.

### C5 — The claim gate (AC-4.1, UB-1, UB-2)

`gate_claim.run` keeps its allow without the wrapper where `lib.no_commit_install(project_dir=ctx.project_dir)` is
true and `lib.recorded_claims_place(project_dir=ctx.project_dir)` is None (UB-2). Otherwise — a committed install, or
team mode — it runs the one `issue claim-check <N>` it runs today: exit 3 blocks, 0 allows, any other outcome allows
with its no-verdict note (AC-4.1, UB-1). Both readers start no process. The docstring's "Issue #191 will decide this
branch" sentence becomes the team rule.

### C6 — The work texts (AC-6.1, UB-2)

Each site below gains the team claim, in its own placeholders: where `python scripts/install_mode.py get --claims`
prints a claims place, the claim is the local lock and then `start-issue <X> --run-id <run id>` (GitLab
`issue start <X> --run-id <run id>`); a refused start releases the lock and the issue is not taken; the claim is
released with `release-issue <X> --run-id <run id>` (GitLab `issue release <X> --run-id <run id>`) right before its
local lock is removed, the operator's removal after the pull request is merged or closed included. Where it prints
`none`, the claim is the local lock only, as today. Any other exit of `get --claims` stops the claim step, its standard
error quoted, and the issue is not taken. Every span that runs a start or release verb names `--run-id`
(`test/test_wrapper_verb_instructions.py`).

| Site | What it states |
|---|---|
| `work-issue.md`, No-commit install block, Step 2 bullet | the whole clause; its lock stop tells the operator to release the claim, then remove the lock |
| `issue-work-orchestrator.md`, "The no-commit install", the SELECT bullet | step 4 is the lock, then the start verb in a team; a refused start releases the lock and SELECT takes the next candidate |
| `auto-work.md`, non-negotiable 3 | "the claim is the local lock only" only where `get --claims` prints `none`; a team claims with the start verb and a failed claim releases the lock |
| `auto-work.md`, the ambiguous-issue drop | in a team, the release verb right before the lock is dropped; otherwise no release |
| `continue-work.md`, Step 5's no-commit sentence | nothing is re-claimed; a team's claim stays on the claims place under the claiming run's id until its release right before the lock is removed |
| `close-session.md`, no-commit Step 6 | the kept lock keeps its team claim; the claim is released right before the lock is removed |
| `issue-tracking.md`, "Trackers differ" | in a team, the claim is also the claim label on the claims place, taken and released by the claim verbs |

### C7 — Rule 8 of the setup prompt (AC-6.2, AC-6.3)

After the disclosure question's block, Rule 8 gains a paragraph and a second block:

- **The team question**, in the five-line shape of `continuous-work.md`, goes in the one message that asks the
  disclosure question, whenever that is asked. A team answer names the claims place, a private GitHub repository
  `<owner>/<name>` or GitLab project path or id that is not the target, where every contributor holds the Write role
  (GitHub), which deleting a label requires, or Planner or above (GitLab) (AC-6.3 cites both role pages), and is
  recorded by adding `--claims <place>` to that same `install_mode.py set --mode no-commit --disclosure <answer>`.
- The token prerequisite: on GitHub a fine-grained personal access token "is limited to access resources owned by a
  single user or organization"
  (https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens),
  so a claims repository with the target's owner is covered by the one fine-grained token that selects both
  repositories, and one of another owner needs a personal access token (classic), which "can access every repository
  that you can access" (same page).

```
Who claims this repository's issues through this install: you alone, or a team?
- alone (Recommended): the claim is this clone's local lock; no other machine sees it.
- team: name the claims place, a private repository or project every contributor can write; each claim is a label there.
```

`alone` is recommended (DL-012).

### C8 — The end-to-end check (AC-7.1)

**The claims place of a run.** Each support module gains a context manager that the test enters; the session fixtures
are unchanged (DL-011):

- `test/forge/ephemeral.py`: `claims_name(*, run_id)` (`ephemeral_name(run_id=run_id)` then `-claims`) and
  `claims_repository(*, repository) -> Iterator[CreatedRepository]`: inside its `try`, `create_ephemeral` of that name
  through the fixture's runner, a refused creation's kept record (`_kept_record`) taken as the record, then the yield;
  in its `finally` the deletion of the record, None deleting nothing, as `provision` does. `delete_ephemeral`'s guard
  and resend loop move into `_delete_owned(*, wrapper, created, own)`, which refuses any record but
  `(TEST_ORGANIZATION, own)`, and which `delete_ephemeral` (own `ephemeral_name`) and the claims teardown (own
  `claims_name`) call.
- `test/forge_gitlab/ephemeral.py`: `claims_path(*, run_id)` and `claims_project(*, project) ->
  Iterator[CreatedProject]`: inside its `try`, `read_test_group`, `create_ephemeral`, a refused creation's kept record
  (`_kept_record`) taken as the record, then `wait_until_served`, which gains `project: Optional[str] = None` giving
  `--path id=<project>` where set, then the yield; in its `finally` the deletion of the record, None deleting nothing.
  `delete_ephemeral`'s guard moves into `_delete_owned(*, wrapper, created, own)` likewise, own `ephemeral_path` or
  `claims_path`.

A leftover claims place matches `is_leftover`'s prefix and is swept as a leftover target is. Only the support modules
create, delete or give `--path owner=` / `id=`, as `module_problems` and `gitlab_module_problems` require.

**The test**, `test_team_claimers_race_on_the_claims_place`, in each `forge_claim_race.py`, beside the races it reuses
(`Claimer.numbered`, the start and release arguments, the runner's `run_together`, the refusal judge):

1. Creates an open issue N through the fixture's committed clone (GitHub through `support.create_issue`).
2. Enters the claims place and makes a no-commit clone of the target in its own directory under the session
   workspace, as `forge_no_commit_session.py` `_no_commit_clone` does, with its own runner. It runs the product
   `install_mode.py set --mode no-commit --disclosure not-required --claims <place full name>` there through
   `_invoke_together`.
3. Reads, through the committed clone, issue N's labels, assignees, comment ids and state, the target's labels
   (`call issues/list-labels-for-repo`; GitLab `label list`) and its branch heads (`git ls-remote --heads origin`,
   authenticated).
4. The claim check for N in the team clone exits 3.
5. Claimers 1 and 2, different `--host` and `--run-id`, start N together (`run_together`): exactly one exits 0, and the
   other exits 1 naming the holder's host, or the claim label where the claims place's re-read shows none (AC-7.1), as
   the module's existing race judge accepts a refusal.
6. The claim check exits 0, and the list verb, read again at the pause and deadline of the module's bounded re-read
   (`_comments_once_recorded`; GitLab `_await_claim_records`) until it lists an entry for N, lists exactly one entry
   for N, naming the winner's host and run.
7. The winner releases (exit 0); the other claimer's start exits 0; it releases; the list verb, read again within the
   same bound until it lists no entry for N, lists none.
8. Reads step 3's values again and asserts them equal.

The claims place is deleted by the context manager, and the team clone and its token copy by the fixture's
`remove_tree` of the workspace.

## Data flow

1. Setup records `{"mode": "no-commit", "disclosure": <answer>, "claims": <place>}` (C7, C1).
2. A session's Step 2 reads `install_mode.py get --claims`, takes the local lock and runs the start verb (C6).
3. The wrapper's `_refuse_no_commit` returns the place; the start reads target issue N and creates `sff-claim-<N>` on
   the place, verified by a re-read (C3, C4).
4. `git worktree add` reaches the claim gate, which runs the claim check against the place (C5).
5. Any contributor's list verb shows every claim of the place (C3, C4).
6. Right before the lock is removed the release verb retires the label on the place (C6).

## Patterns followed

- The claim helpers already take the repository or project they address; the team functions pass the place. No
  second claim implementation exists.
- The claims refusals sit in `_refuse_no_commit`, after `_refuse_unless_ephemeral`, fail closed before any write,
  exit 2, as #172 C3 does; GitLab's mixed-form read is the handler's first request.
- The hook reader copies its twin's constants and reading, held equal by `test/test_install_mode_agreement.py`, as #172
  C1 does.
- The run's second forge resource is created and torn down by the support module with a name guard, as `provision`
  does.

## Deviations flagged

- `issue-tracking.md` "Claiming" says the start verb adds the in-progress label and assigns; in team mode it writes
  neither (AC-2.1), and the "Trackers differ" sentence says so (C6).
- The claim check and the list verb now read the mode record, one `git rev-parse` process, in every install; #172
  classified `claim-check` None.

## Testing Strategy

| Layer | File | Proves |
|---|---|---|
| Unit | `src/payload/test/test_install_mode.py` | C1 |
| Agreement (property) | `test/test_install_mode_agreement.py` | C2 against C1, UB-5 |
| Wrapper, in process, fake host | `src/payload/test/test_github_wrapper_team_claims.py`, `test_gitlab_wrapper_team_claims.py` (new); `test_github_wrapper_no_commit.py`, `test_gitlab_wrapper_no_commit.py` | C3, C4 |
| Unit | `src/payload/test/test_github_api_claim_label.py` | `issue_of_label`, the one text |
| Hook | `src/hooks/tests/test_delivery_gates.py` | C5 |
| Text | `test/test_no_commit_work_texts.py`, `test/test_install_mode_texts.py`, `test/test_companion_texts.py` | C6, C7 |
| End to end | `test/forge/forge_claim_race.py`, `test/forge_gitlab/forge_claim_race.py` | C1, C3, C4 against the forge |

The new wrapper modules drive `main(argv)` in a `git init` directory whose `.git` holds the record, as the no-commit
modules do, against the fake host of `github_wrapper_fixtures.py` / `gitlab_wrapper_fixtures.py` with routes for the
target and the place. Every request is recorded, so "no write to the target" is an assertion that every request
naming the target is a `GET`, and "nothing was sent" an assertion on an empty list. Each test is written and run red
before its implementation; the rows marked "passes before" are kept and stay green. The new modules read each new name
(`CLAIMS_WRITE`, `CLAIMS_READ`, `DEST_CLAIMS_PLACE`, `DEST_CLAIMS_PROJECT`, `ClaimsRepository`, `read_claims`,
`recorded_claims_place`, `issue_of_label`) after an assertion that it exists, as the agreement test's `require` does,
so a red run fails on an assertion, never at collection.

| Criterion | Test | Kind |
|---|---|---|
| AC-1.1 | `test_set_records_the_claims_place`, `test_set_without_claims_writes_no_claims_member` (from a record holding one) | example |
| AC-1.2 | `test_set_accepts_exactly_the_claims_places` (Hypothesis over drawn text, passed as `--claims=<text>`; the oracle is AC-1.2's words: two or more non-empty `/` parts without whitespace, or ASCII digits); `test_committed_with_claims_is_refused_and_writes_nothing` | property, example |
| AC-1.3 | `test_get_claims_prints_the_place_or_none`; `test_a_bad_claims_member_exits_1_naming_the_record` (null, number, list, a bad string, a record that is not JSON) | example |
| AC-2.1 | `test_team_start_claims_on_the_place_and_only_reads_the_target` (both wrappers; the target issue assigned to another login and carrying the in-progress label: exit 0, and the requests are exactly the target check's reads (GitHub's two repository reads), the target issue's read and the place's label read, create and re-read); `test_team_start_refuses_an_issue_that_is_not_open` (both wrappers) | example |
| AC-2.2 | `test_team_start_refuses_another_holder_or_none` (GitHub with and without `--force`; for a label naming none the hint names the claims place and no `call`); `test_team_start_reclaims_its_own_label` (GitHub: `--strict` refused); `test_team_start_loses_a_concurrent_create` (both wrappers; the create answers name taken, GitLab `409`; the re-read names another, and the refusal names the holder; or shows none: exit 1 and a standard-error line naming `sff-claim-<N>` that holds no `answered <status>`; GitLab, a create answering `403` with the re-read showing none: exit 1 with the create's own `answered 403` line); `test_team_start_fails_when_the_fresh_read_shows_no_label` | example |
| AC-2.3 | `test_team_release_retires_its_own_label_on_the_place`, `test_team_release_refuses_another_or_no_claimer` (for a label naming none the hint names the claims place and no `call`), `test_team_release_of_no_label_writes_nothing`, `test_team_release_by_claim_host` (matching and not), `test_team_release_counts_a_404_retired` | example |
| AC-2.4 | `test_team_claim_check_exits_3_only_when_open_and_the_place_holds_no_label` (open or not × label or none; the target's in-progress label does not count) | example |
| AC-2.5 | `test_an_unreadable_record_refuses_start_and_release_and_leaves_the_reads_alone` (an unreadable record, a no-commit record with a bad claims member: start and release exit 2 naming the record, nothing sent, and the claim check reads the target (passes before); the list verb reads the target); `test_a_bad_claims_place_refuses_every_claims_verb_with_exit_2`, parametrised over the four verbs and GitHub `a/b/c`, `123`, `./x` (nothing sent), a place whose read answers the target's `id` (the target in other case, a former name), a place whose read, or the target's, answers `404` or no integer `id` (no request after the read that fails), GitLab the target path and id (nothing sent): exit 2, one line naming the place; `test_a_mixed_form_target_is_refused_after_one_read` (GitLab: the target's `id` or path, or an answer whose compared member is not an integer `id` or a string `path_with_namespace`: one `GET`, no write; both mixings (a numeric target with a path place, a path target with a numeric place), the read answering another project's integer `id` and string `path_with_namespace`: that one `GET` first, then the target issue's read and the place's label read, create and re-read, exit 0) | example |
| AC-3.1 | `test_the_list_verb_prints_every_claim_label_of_the_place` (the place's labels served over two pages; a claimer's label, a foreign description, an unrelated label left out, every request a `GET`, sorted); `test_the_list_verb_reads_the_target_outside_team_mode` (no record, committed, no-commit without claims) | example |
| AC-4.1 | `test_team_mode_runs_one_claim_check` (the wrapper stub records exactly one run, `issue claim-check <N>`; 3 blocks, 0 allows, 2 allows with the note) | example |
| AC-4.2 | `test_the_claims_reader_agrees_with_install_mode` (below); `test_the_reader_copies_are_equal` (extended); `test_the_claims_reader_starts_no_process` | property, example |
| AC-5.1 | `test_the_marker_refuses_a_claims_place_that_is_not_a_test_one`, parametrised over the four verbs with an `sff-test-*` target (GitHub `owner/real`, `a/b/c`; GitLab `group/real`, `123`): exit 2 naming the place and the marker, nothing sent | example |
| AC-6.1 | `test_the_team_claim_at_each_site`, one case per C6 row, each failing when its section is not found and asserting that site's tokens (`install_mode.py get --claims`, its start span, the lock release, its release span, `right before`, `none`, `any other exit` and `standard error`; at the work-issue site also `merged or closed`); `test_every_start_and_release_in_a_work_text_names_the_run` (passes before) | text |
| AC-6.2, AC-6.3 | `test_rule_8_asks_the_team_question` (in the one message of the disclosure question, a second question block of at most five lines, options `alone` then `team`, `alone` marked `(Recommended)`, `private` and `every contributor can write`; a prose sentence naming `--claims <place>` with the disclosure `set`; the Write role and Planner `or above` with the two role-page URLs; the token quote and its URL, the same-owner clause (`selects both`), and the classic token for another owner with its quote `can access every repository that you can access`); `test_rule_8_asks_the_disclosure_question` finds the disclosure block among the blocks; `RULE_8_TEXT`, which pins the text and not the criterion, holds the new reviewed text | text |
| AC-7.1 | `test_team_claimers_race_on_the_claims_place` (C8), both forge jobs | end to end |
| UB-1 | `test_outside_team_mode_the_claim_verbs_address_the_target` (no record, committed, a committed record holding `claims: null`: the start claims on the target; passes before); `test_a_failing_install_mode_import_refuses_naming_it` (GitHub) and `test_an_import_of_install_mode_that_raises_refuses_naming_it` (GitLab) gain the claim check (passes before) and the list verb as rows that read the target: exit and requests as the no-record control (GitHub `assert_sent_as_the_control`, GitLab `assert_same`); the existing compat and claim-race tests (passes before) | example |
| UB-2 | `test_every_refused_verb_exits_2_and_sends_nothing` (start and release with a no-commit record and no claims), `test_reads_and_pushes_are_unchanged_in_no_commit` (claim-check), `test_no_commit_allows_the_worktree_without_running_the_wrapper`, `test_a_no_commit_text_claims_locally_and_keeps_the_notes` (all pass before) | example |
| UB-3 | `test_every_subcommand_is_classified`, whose start and release rows move to a claims class with claim-check and the list verb, every other row unchanged; `test_a_write_call_naming_the_claims_place_is_refused` | example |
| UB-4 | `test_github_api_claim_label.py`'s one-text test and #101's `--force` and `--strict` start cases (`github_wrapper_fixtures.py` `_start_cases`) (pass before); `test_issue_of_label_reads_only_claim_label_names` | example |
| UB-5 | `test_a_claims_member_changes_no_mode`, over the readers UB-5 names | example |
| UB-6 | `test_the_marker_refusal_comes_first`, extended with a team record: the marker's line, no claims line | example |

## Correctness Properties

- **`test_the_claims_reader_agrees_with_install_mode`** (AC-4.2), Hypothesis, in `test/test_install_mode_agreement.py`:
  over drawn record bytes — JSON objects with a drawn `mode` and a drawn `claims` member (places, texts with
  whitespace, empty parts, digits, non-ASCII, JSON null, numbers, lists, absent) and other members, arbitrary bytes, a
  byte-order mark, deep nesting — and no record, `hooklib.recorded_claims_place` returns the place
  `install_mode.read_claims` returns, and None where it returns None or raises `ModeRecordError`. It runs against the
  hand-built layout (`agreement_layout`) the existing agreement test uses.
- **`test_set_accepts_exactly_the_claims_places`** (AC-1.2), Hypothesis, in `src/payload/test/test_install_mode.py`:
  for drawn text, `set --mode no-commit --claims=<text>` (the `=` form, so argparse never reads the value as an option)
  exits 0 and records it exactly where AC-1.2's definition holds, and otherwise exits 1 naming `--claims` with the
  record unchanged.

## Security Considerations

- **Fail direction.** The wrappers fail closed: an unreadable record or claims member refuses the start and release
  verbs, and a place the forge cannot name, the target as the place, a GitHub place or target whose read answers no
  repository, and, under the marker, a place that is no test place refuse every claims verb, each before any write
  (AC-2.5, AC-5.1). With an unreadable record the hooks read no no-commit install, so the gate runs the claim check,
  which reads the target as #172 leaves every read, and its exit 3 blocks. The gate allows in two cases. A readable
  no-commit record whose claims member is not a claims place reads to the hooks as no claims place (AC-4.2), so the
  gate allows the worktree without the wrapper, as in a solo install, while the start verb refuses (exit 2) and the
  work text stops at `get --claims`. A claim check refused with exit 2 gets the gate's no-verdict allow (AC-4.1).
- **Writes.** A team claim verb writes only claim labels on the place. The target receives reads only. Every other
  refused verb, `call` included, stays refused whatever it names (UB-3), so the claim verbs are the only wrapper
  writes to the place.
- **Input.** The place comes from the operator's record and is checked by `CLAIMS_PLACE_RE` and the forge step; GitHub
  path parameters are percent-encoded and `.`/`..` refused by the registry, and GitLab's `quote(safe="")` encodes `/`
  in a project path.
- **Credential.** The wrapper's one token gains write on the claims place, where every contributor holds the Write
  role (GitHub) or Planner or above (GitLab). A claims repository with the target's owner is covered by one
  fine-grained token selecting both; one of another owner needs a classic token, which reaches every repository the
  user can access (C7, AC-6.3). On GitLab, a project access token cannot reach another project
  (docs.gitlab.com/user/project/settings/project_access_tokens/), so a team needs a group access token covering both
  projects (docs.gitlab.com/user/group/settings/group_access_tokens/) or a personal access token, which reaches every
  project the user can access (docs.gitlab.com/security/tokens/access_token_scopes/). No message names a token. No
  network path is added beyond the place the operator names.

## Operability

Each team verb's output names the place (`claims`). Each refusal is one line naming the verb, the place or the record,
and the problem. `install_mode.py get --claims` shows the recorded place, and the list verb shows who holds what; a
place the token cannot read is refused by GitHub's target check (exit 2), and makes GitLab's list verb exit 1 naming
the forge's answer. An abandoned claim is retired with the release verb's `--claim-host` (DL-004).

## Residuals

- The requirements' Residuals stand: #186, #196, and their ledger rows.
- A GitLab claims place that does not exist or the token cannot read, the place and the target both paths or both ids,
  reads as holding no claim label: the check exits 3, a release exits 0 writing nothing, a start exits 1 on the create,
  and the list verb exits 1 naming the forge's `404`, which is how the operator checks the place → ledger.
- A GitLab claims place naming the target by a former path passes the text check; GitLab refuses every write to a
  moved project (gitlab-org/gitlab `lib/api/helpers.rb` `find_project!`) → ledger.
- A setup-time check that the token can write the claims place → ledger.
- The setup prompt's "In-progress claim" capability bullet names no list verb and no team branch → ledger.
- `gate_claim.run`'s block message names `issue start <N>` without `--run-id`, in every install → ledger.
- Rule 8 names no GitLab token prerequisite of a team answer (Security Considerations, Credential) → ledger.

## User Prompts

The operator's prompts that drove this design, verbatim from `prompts.md`:

2026-12-27, on #166:

> Split 166 into child issues using the issue intake agent

2026-12-28, the answer on #166 that filed this issue:

> Team from stage 1

2026-12-31, the backlog run that picked #191:

> /auto-work
