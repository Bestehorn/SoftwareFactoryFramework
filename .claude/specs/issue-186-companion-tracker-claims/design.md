# Design — issue #186: point issue claims and the backlog at the companion's tracker

Type: FEATURE. Tier: M. Scope: `requirements.md` (AC-1.1 to AC-9.1, UB-1 to UB-6), frozen. Binding decisions: DL-001 to
DL-003. AC-6.1 is provisional (Q001): its text is one sentence, the same at every site that carries it (C7), so the
other answer replaces that sentence and one test constant.

E2E: `test_a_companion_session_writes_only_the_companion_and_one_pull_request` in
`test/forge/forge_companion_session.py`, run by the `forge` job, and in `test/forge_gitlab/forge_companion_session.py`,
run by the `forge-gitlab` job, of `.github/workflows/ci.yml`; each on the session's ephemeral `sff-test-*` target and a
second ephemeral `sff-test-*-companion` repository or project it creates and deletes. Both jobs run their whole
directory (`python scripts/run_tests.py --workers 1 test/forge`, `... test/forge_gitlab`), so no workflow changes.

## Overview

| Piece | File | Change |
|---|---|---|
| C1 Companion name | `src/payload/scripts/install_mode.py` | `bound_companion`, `RemoteLocation`, `remote_location`, `companion_location`, `CompanionOriginError` |
| C2 Hook reader | `src/hooks/hooklib.py` | `companion_mode`; `framework_root`'s reading factored into `_recorded_root` |
| C3 GitHub routing | `src/payload/scripts/github_wrapper.py` | the tracker class, `Route`, `_route`, the companion checks |
| C4 GitLab routing | `src/payload/scripts/gitlab_wrapper.py` | the same for GitLab |
| C5 Claim gate | `src/hooks/gate_claim.py` | companion mode runs the one claim check |
| C6 Filing gate | `src/hooks/gate_filing.py` | companion mode judges a wrapper create's provenance |
| C7 Texts | `clients/claude/commands/work-issue.md`, `auto-work.md`, `continue-work.md`, `close-session.md`; `clients/claude/agents/issue-work-orchestrator.md`, `issue-intake-agent.md`; `clients/claude/rules/issue-tracking.md`, `issue-filing-discipline.md` | the tracker steps on the companion |
| C8 End to end | `test/forge/ephemeral.py`, `test/forge/forge_companion_session.py` (new), `test/forge_gitlab/ephemeral.py`, `test/forge_gitlab/forge_companion_session.py` (new), `test/test_forge_suite_layout.py` | a run's companion; the session |
| C9 Documentation | `docs/forLLMConsumption.md`; the docstrings of `github_wrapper.py`, `gitlab_wrapper.py`, `install_mode.py`, `gate_claim.py`, `gate_filing.py`, `github_api/commands/claim.py`, `gitlab_api/commands/issue.py`; `GitLabNoCommitRefusedError` in `gitlab_api/errors.py` | the companion route |

Nothing new is recorded: the companion is named on every run from its checkout's `origin` (C1). The root record's
grammar (`framework_settings._record_value`, `hooklib._root_record_value`) admits no second member, and
`install_mode.py set` rewrites the mode record whole, so neither record can carry it. No subcommand, option or handler
changes: each wrapper hands the handler the companion in place of the target (C3, C4).

## Design

### C1 The companion's name (`install_mode.py`)

- `bound_companion(*, clone: Clone) -> Optional[Path]`: None where `read_mode` is not `no-commit`; else
  `_recorded_companion(working=clone.root)`, the resolved checkout the clone's root record names, None with no record.
  A mode record it cannot read raises `ModeRecordError`; a root record naming no usable root raises
  `CompanionRecordError` (`_roots`). A path is the Glossary's companion mode.
- `RemoteLocation`, a frozen dataclass: `host` (case folded) and `parts` (a tuple of strings); `path` joins the parts
  with `/`.
- `remote_location(*, url: str) -> Optional[RemoteLocation]`: the grammar of § Data. It starts no process.
- `companion_location(*, checkout: Path) -> RemoteLocation`: `run_git(directory=checkout, args=SHOW_TOPLEVEL)` must
  name `checkout`, as `_companion_problems` asks it (`_named_directory`), else `CompanionOriginError` with the problem
  `it is not the top of a git checkout`; then `run_git(directory=checkout, args=GET_ORIGIN_URL)`, as `_origin_url`
  reads it, and `remote_location` of its first line. A run that fails or prints nothing raises `CompanionOriginError`
  with the problem `it has no origin`; a URL the grammar refuses raises it with `its origin names no repository`. No
  message holds the URL, whose authority can hold user information (`_origin_url`'s rule).
- `CompanionOriginError(CompanionError)`.

### C2 The hook reader (`hooklib.py`)

- `_recorded_root(project_dir) -> Optional[Path]`: the reading `framework_root` does today (the root record in the
  common directory `_git_common_dir_noexec` finds, usable by design D1), None where that reads as no record.
  `framework_root` returns it, or `project_dir` where it is None: unchanged behaviour.
- `companion_mode(project_dir: Path, host: Host = CLAUDE) -> bool`: False for `KIRO`; else
  `no_commit_install(project_dir=...)` and `_recorded_root(...)` is not None. It starts no process and never raises.
  Its comment names its twin, `install_mode.bound_companion`; `test/test_install_mode_agreement.py` holds the two equal.

### The verb routing table

A verb is found by the handler its parser carries, as `_no_commit_kind` finds it, so a flat verb and its `issue`
spelling are one entry. "As #172 leaves it" means: sent to the target, the refused verbs refused, `create-pr` and
`mr create` judged by the disclosure answer (UB-4).

| Wrapper | Subcommands | Class | In companion mode |
|---|---|---|---|
| GitHub | `start-issue`, `release-issue`, `claim-check`, `list-claims`, `label-add`, `label-remove`, `assign` and their `issue` spellings (`issue claims` the list verb's); `list-issues`, `get-issue`, `get-issue-comments`, `issue list`, `issue search`; `comment-issue`, `create-issue`, `update-issue`, `reopen-issue`, `checklist`, `label create` | tracker | the companion, writes included (C3) |
| GitHub | `call` of a tracker record | tracker | the companion by default; a read record where its path values name; a write naming another: exit 2 |
| GitHub | `create-pr`, `get-pr`, `get-pr-checks`, `approve-pr`, `merge-pr`, `delete-remote-branch`, `list-prs`, `list-workflows`, `list-runs`, `get-run`, `wait-run`, `get-logs`, `get-jobs`, `rerun`, `cancel`, `ci runs`, `ci grep`; the delivery verbs `enqueue-pr`, `dequeue-pr`, `queue-status`, `wait-landed`, `check-handoff`, `check-landed`; `call` of any other record | pull request | the target, as #172 leaves it |
| GitLab | `issue list`, `show`, `search`, `create`, `comment`, `start`, `release`, `claim-check`, `claims`, `label-add`, `label-remove`, `assign`, `close`, `reopen`; `label list`, `label create` | tracker | the companion, writes included (C4) |
| GitLab | `call` of a tracker record | tracker | as GitHub's |
| GitLab | `mr create`, `list`, `get`, `checks`, `approve`, `merge`; `delete-branch`; `pipeline status`, `log`, `wait`; `ci runs`, `ci grep`; every verb of `DELIVERY_VERBS`; `call` of any other record | pull request | the target, as #172 leaves it |

The tracker records: a REST record whose path is `/repos/{owner}/{repo}/issues` or `/repos/{owner}/{repo}/labels`, or
starts with one of them followed by `/` (in `github_api/families/issues.py` and `reactions.py`: issues, their comments,
events, timeline, labels, assignees, sub-issues, dependencies, lock and reactions, and the repository's labels); on
GitLab one whose path is `/projects/:id/issues` or `/projects/:id/labels`, or starts with one of them followed by `/`
(`gitlab_api/families/plan.py` among them: issues, their notes and links, and the project's labels). A GraphQL record
is never a tracker record: its queries read where they read today and its mutations stay refused (UB-4). `issue search`
is a tracker verb for every `--kind`, as the Glossary lists it (§ Deviations flagged).

### C3 GitHub routing (`github_wrapper.py`)

`main`: after `_refuse_unless_ephemeral` (UB-5), `route = _route(args=…, owner=…, repo=…, token=…)` takes the place of
the `_refuse_no_commit` call inside the same `try`; `route.claims_place` is set as `DEST_CLAIMS_PLACE`, and
`_run_command` gets `owner=route.owner, repo=route.repo`. A delivery verb is a pull-request verb, so `steward_delegate`
is unchanged. `Route` is an immutable `typing.NamedTuple` (as in C4; DL-023): `owner`, `repo`,
`claims_place: Optional[ClaimsRepository]`.
`TRACKER_HANDLERS` holds the tracker rows' handlers and `TRACKER_PATH_ROOTS` the two roots; `_is_tracker(args)` is a
handler in `TRACKER_HANDLERS`, or `cmd_call` of a tracker record, looked up as `_call_kind` looks it up (a `graphql/`
ID, and an ID no record declares, are none). A tracker write is a tracker verb `_no_commit_kind` answers `REFUSED` or
`CLAIMS_WRITE` for. `_route`, in order:

1. A pull-request verb gets `Route(owner=owner, repo=repo, claims_place=_refuse_no_commit(…))`, today's path (AC-2.1,
   UB-4).
2. `_companion_checkout`: `install_mode` imported as `_install_mode_for` imports it, `Clone.at(root=Path.cwd())`,
   `bound_companion`. No module, no clone, or None is step 1's route (UB-1, UB-2). A failing import or a
   `ModeRecordError` refuses a tracker write with today's line (`IMPORT_FAILED_REFUSAL`, `UNREADABLE_RECORD_REFUSAL`)
   and gives a tracker read step 1's route, which reads the target as today. A `CompanionRecordError` is raised as
   `_bind_framework_root` raises it.
3. Name (AC-3.2): `companion_location`; a `CompanionOriginError`, a host other than `github.com`, or other than two
   parts is `COMPANION_UNNAMED_REFUSAL`, before any request.
4. Marker (AC-8.1): with the marker set, a companion whose repository part does not start with
   `EPHEMERAL_REPOSITORY_PREFIX` is `COMPANION_MARKER_REFUSAL`, before any request.
5. Destination (AC-3.1): for a `call` whose `_call_kind` is `REFUSED`, the `owner` and `repo` that `call.path_values`
   yields for its record and its `--path` values, with the companion as the default, must equal the companion's, case
   folded; otherwise `COMPANION_DESTINATION_REFUSAL`, naming the verb and the `<owner>/<repo>` named, before any
   request.
6. Identity (AC-3.2): a companion equal to the target, case folded, is `COMPANION_TARGET_REFUSAL`, before any request.
   Otherwise `repos/get` of the companion and then of the target through `Transport(token=token)`: the comparison of
   `_refuse_the_target_as_claims`, factored into one helper `_compare_with_target` both callers use with their own
   lines. Equal `id`s are `COMPANION_TARGET_REFUSAL`, judged after both reads and before the name, so a former name of
   the target is `COMPANION_TARGET_REFUSAL`; a companion answer whose `full_name` (`FIELD_FULL_NAME`, a required
   string, docs.github.com "Get a repository") and the origin's `<owner>/<repo>`, each case folded, differ is
   `COMPANION_UNCOMPARED_REFUSAL`, the problem `NAME_NOT_HELD`
   (`it answers as {name}, a name its origin does not hold`); an answer with no string `full_name` is the same
   refusal, the problem `the read of the companion answered no string full_name`; a failed read, no answer or no
   integer `id` is `COMPANION_UNCOMPARED_REFUSAL`, with no read after the one that failed. The `full_name` check is
   the companion caller's, on the companion answer, outside `_compare_with_target`, which keeps #191's comparison
   and hands the companion caller the body of its first read, so no third read is sent.
   The transport follows the `301` a renamed repository answers (`docs/api-reference/github/rest/repos.md` "Get a
   repository"; `_refuse_the_target_as_claims`), so a former name of either reads the same `id`. These two reads are
   DL-003's guard; AC-1.1's requests are the verb's own, after them.
7. `Route(owner=<companion owner>, repo=<companion repo>, claims_place=None)`. The handler runs its committed body on
   the companion: the claim verbs take, check and release the claim label, the in-progress label and the assignee
   there and read no claims place, and the list verb lists the companion's claim labels (AC-1.1, AC-1.2);
   `cmd_call`'s `{owner}`/`{repo}` defaults name the companion, and a read record sends its given values where they
   name (AC-1.3).

Each refusal is a `GitHubAPIError` raised inside `main`'s `try`: one `ERROR:` line, exit 2.

### C4 GitLab routing (`gitlab_wrapper.py`)

`_run`'s handler path: after `_refuse_unless_ephemeral` (UB-5) the transport is built (`Transport.from_config`, which
sends nothing), then `route = _route(argv=…, args=…, config=…, transport=…)` takes the place of the
`_refuse_no_commit` call; `route.claims` is set as `DEST_CLAIMS_PROJECT`, and the handler gets that transport and
`project=route.project`. The delivery path is unchanged. `Route` is an immutable `typing.NamedTuple` (the tests load
the script by path, outside `sys.modules`, where `@dataclass` fails; DL-022): `project: str`, `claims: Optional[str]`. `_tracker_handlers()` imports the command modules as `_handler_kinds` does; `_is_tracker` and
the tracker write are C3's. The steps are C3's, with:

- Step 3: the host, without a `:<port>` suffix and case folded, must equal that of `gitlab.hostname` or that of the
  working directory's own `origin` (the host Rule 9 binds a companion on), read as `companion_location` reads the
  checkout's: `run_git(directory=Path.cwd(), args=GET_ORIGIN_URL)`, then `remote_location` of its first line; a failed
  read or a URL the grammar refuses offers no second host, and `gitlab.hostname`'s alone is compared. The parts must be
  two or more; their path is the companion, and API requests still go only to `gitlab.hostname`. Otherwise
  `COMPANION_UNNAMED_LINE`, the problem `its origin names no project on <hostname>`.
- Step 4: `_is_ephemeral_project(project_id=<the companion path>)`.
- Step 5: the `id` that `call.path_values` yields with the companion path as `project` must be a path equal to the
  companion's, case folded; a numeric `id` is refused, since the companion is named by path and nothing is sent to
  resolve a number.
- Step 6: a configured `project_id` that is a path equal to the companion's, case folded, is refused before any
  request. Otherwise `tenant-scale#retrieve-a-project` (`issue.OP_RETRIEVE_PROJECT`) of the companion path and then of
  the configured `project_id`, their integer `id`s compared (`docs/api-reference/gitlab/rest/tenant-scale.md`
  "Retrieve a project": the path `id` an integer or a string, the answer's `id` an integer and `path_with_namespace` a
  string). Equal is `COMPANION_TARGET_LINE`, judged as C3's, before the name; a companion answer whose
  `path_with_namespace` (`issue.FIELD_PATH_WITH_NAMESPACE`) and the companion path, each case folded, differ is
  `COMPANION_UNCOMPARED_LINE`, the problem `NAME_NOT_HELD` of `gitlab_wrapper.py`; one with no string
  `path_with_namespace` is the same line, the problem
  `the read of the companion answered no string path_with_namespace`; a `GitLabAPIError`, an unanswered request or
  no integer `id` is `COMPANION_UNCOMPARED_LINE`.
- Step 7: `Route(project=<the companion path>, claims=None)`.

Each refusal is a `GitLabNoCommitRefusedError`, which `main` logs and maps to exit 2.

### C5 Claim gate (`gate_claim.py`)

`run`'s allow-without-the-wrapper condition gains `and not lib.companion_mode(project_dir=project, host=ctx.host)`. In
companion mode the gate reaches its one claim check, `issue claim-check <N>` with the wrapper of `ctx.framework_root`
in the project directory, which the wrapper sends to the companion whatever claims place is recorded (C3, C4). Exit 3
blocks, 0 allows, any other outcome takes `_no_verdict` (AC-5.1). `companion_mode` starts no process.

### C6 Filing gate (`gate_filing.py`)

Both `_no_commit_refusal` sites of `run` keep testing `lib.no_commit_install(…)`. In companion mode
(`lib.companion_mode(project_dir=ctx.project_dir, host=ctx.host)`) a parsed create call whose program is a wrapper
script (`WRAPPER_SCRIPTS`; `CreateCall` records whether it is) reaches `_judge_call`, as in a committed install (AC-4.2,
UB-3). Two cases keep `_no_commit_refusal`: a command holding a `gh` or `glab` create call (`FORGE_CLIS`), which files
on the clone's remote, the target; and a command the lexer cannot split whose raw text holds a create word
(`_raw_text_creates`), whose program is unknown.

### C7 Texts

Each site keeps every sentence it holds, so with no companion bound it reads as today (AC-7.1, UB-2). It gains a
**Companion bound** sentence or bullet at each place its row names, keyed on
`python scripts/install_mode.py companion show` exiting 0, beside the no-commit text it replaces. The AC-6.1 sentence
is the same words at each site that carries it, with the site's issue letter: "at the end-state row the session
comments on companion issue X with the pull request's URL, then closes X".

- **`work-issue.md`, the No-commit install block** — one bullet. Step 1 reads companion issue X as written, and X's
  target item with a `call` of a read record naming the target (GitHub `call issues/get` with the target's `owner`,
  `repo` and `issue_number`, or `get-pr`; GitLab `call plan#retrieve-a-project-issue` with the target's `id` and
  `issue_iid`, or `mr get`), its URL from X's `Target:` line; X with no `Target:` line, or whose `Target:` URL names
  no issue or pull request of the target, has no target item: Step 1 reads none and Step 7's body carries no `Refs`
  line. Step 2 claims with `start-issue <X> --run-id <run id>` (GitLab `issue start <X> --run-id <run id>`) on
  companion issue X whatever `get --claims` prints, a refused start releasing the lock, and releases with
  `release-issue <X> --run-id <run id>` (GitLab `issue release <X> --run-id <run id>`) right before the lock is
  removed; Step 3's gate checks that claim. Steps 4 to 7 put the labels, the phase notes, every question and answer,
  DOCUMENT's writeup and the checklist ticks on companion issue X, and a defect goes to `issue-intake-agent`, with X's
  `Target:` URL where X has one, which files on the companion. Step 7's body names X's target item with
  `Refs <target item URL>` in place of `Refs #X`, and names no companion issue (AC-7.2). The AC-6.1 sentence. The
  escalation comments on companion issue X.
- **The orchestrator's "# The no-commit install"** — one bullet: the work-issue block's Companion bound bullet applies
  to every phase; LOAD_ISSUES and SELECT read the companion's open issues, and SELECT step 4 claims with
  `start-issue <N> --run-id <run id>` (GitLab `issue start <N> --run-id <run id>`) as a committed install claims,
  released with `release-issue <N> --run-id <run id>` (GitLab `issue release <N> --run-id <run id>`) right before the
  lock is removed; CLASSIFY, FIX and DOCUMENT put their questions, notes and ticks on companion issue N; discipline C
  files through `issue-intake-agent`, with N's `Target:` URL where N has one; PR step 4 uses the
  `Refs <target item URL>` body; the AC-6.1 sentence, with N.
- **`auto-work.md`** — non-negotiable 3: the claim is the lock and then `start-issue <N> --run-id <run id>` (GitLab
  `issue start <N> --run-id <run id>`) on the companion issue, whatever `get --claims` prints, and the backlog is the
  companion's open issues. "Keep issue N itself updated live": the notes, questions and answers go on companion issue
  N. The ambiguous-issue drop: the question is commented on companion issue N and the claim released with
  `release-issue <N> --run-id <run id>` (GitLab `issue release <N> --run-id <run id>`) right before the lock is
  dropped.
- **`continue-work.md`** — Step 5: the claim is re-claimed on the companion issue with
  `start-issue <N> --run-id <run id>` (GitLab `issue start <N> --run-id <run id>`), the claiming run's `RUN_ID:` as
  `<run id>`, and nothing is re-enqueued. The definition of done: the AC-6.1 sentence.
- **`close-session.md`, the no-commit block** — Step 2 reads the companion's open issues as written. Step 7: the
  AC-6.1 sentence, for each issue of the run at the end-state row.
- **`issue-tracking.md`, "The goal"** — the companion's tracker is the record: claims, notes, questions and answers,
  checklists, filing and closing run on the companion issue through the wrapper as in a committed install, and the
  target takes only the pull request.
- **`issue-filing-discipline.md`, the rows paragraph** — the same sentence, and that the `issue-filing-gate` gate then
  judges a wrapper create by its provenance lines, as in a committed install.
- **`issue-intake-agent.md`** — Issue Mechanism Detection: in companion mode (`install_mode.py get` prints
  `no-commit` and `companion show` exits 0) the mechanism is the wrapper alone; I.2 to I.4 are not run and a `gh` or
  `glab` fallback is never used (AC-7.3's word, DL-026); the duplicate search (`issue search`) and the filing (`create-issue`, GitLab
  `issue create`) run on the companion. Drafting Phase: in companion mode the body carries
  `Target: <target item URL>`, the URL its dispatch gives, directly after the template's provenance lines, the one
  line the template does not show, and no `Target:` line where the dispatch gives none (AC-4.1).

### C8 End to end

The GitHub support module `test/forge/ephemeral.py` gains:

- `COMPANION_SUFFIX` (`-companion`) and `companion_name(*, run_id)`, `ephemeral_name` and the suffix, as `claims_name`;
  `is_leftover` already sweeps such a name, since it starts with the prefix.
- `companion_repository(*, repository)`: `claims_repository`'s body (`create_ephemeral` of the name, a refused
  creation's `_kept_record`, the yield, `_delete_owned` with `own` that name in the `finally`) moves into
  `_run_repository(*, repository, name)`, which `claims_repository` and `companion_repository` call with `claims_name`
  and `companion_name` of the run id.
- `prepare_companion_checkout(*, checkout, token, name, default_branch, git)`: `prepare_clone` and `fetch_seed` of the
  companion (`fetch_seed` takes its `default_branch`), then the D3 credential helper and the commit identity
  (`user.name`, `user.email`, `commit.gpgSign false`, as `COMMIT_IDENTITY` holds it) written into the checkout's local
  git config, so the commit and the push of `companion bind`, which `install_mode.run_git` starts with no `-c`, run on
  a runner with no global identity (DL-024).
- `target_path_arguments(*, repository)`: `--path owner=<owner> --path repo=<name>` of the run's own repository, so no
  test module holds a targeting literal (`TARGETING_ARGUMENT`).

`test/forge_gitlab/ephemeral.py` gains `companion_path`, `companion_project(*, project)` (`claims_project`'s body moved
into `_run_project(*, project, path)`, which both call with `claims_path` and `companion_path` of the run id),
`prepare_companion_checkout(*, checkout, token, companion, target, git)` (its `origin` the companion project, its
`config/gitlab.json` naming the target project and its exclude line written as `prepare_clone` writes them,
`_write_clone_config`, `_exclude_config`; the git token helper and the commit identity in its local config; left on
the companion's default branch at its seed by `fetch_seed`, DL-024) and
`target_path_arguments(*, project)` (`--path id=<path>`).

The session, one test per forge, in order; every process is started by the support module, every wrapper with the
marker:

1. Target issue T through the fixture's committed clone (`create_issue`; GitLab `issue create`), labelled with a
   label made first with `label create`, as `forge_no_commit_session.py` labels its issue.
2. Inside `companion_repository` (GitLab `companion_project`): the companion checkout (`prepare_companion_checkout`)
   and a committed reader clone of the companion (`prepare_clone`), each in a directory this module's own constant
   names under the session's workspace.
3. The no-commit clone of the target, in a directory of this module's own under the session's workspace (never
   `NO_COMMIT_DIRECTORY`'s), prepared as `forge_no_commit_session.py` `_no_commit_clone` prepares it; the
   product `install_mode.py set --mode no-commit --disclosure not-required`, then
   `install_mode.py companion bind --path <checkout>`, each through `_invoke_together`: exit 0, `bound <checkout>`.
4. Snapshot S0 through the fixture's committed clone: every issue and pull request of the target, keyed by kind and
   number (GitLab numbers issues and merge requests separately), state all, with its labels, assignees, comment ids
   (GitLab: of the notes whose `system` is false, as `forge_no_commit_session.py` `_issue_read` reads them) and state,
   and the target's labels.
5. In the no-commit clone: companion issue X (`create_issue`; GitLab `issue create`), its body one unticked task item
   and `Target: <T's URL>`; `start-issue X` with the claimer arguments `forge_claim_race.py` passes (GitLab
   `issue start`); `label-add`; `checklist --tick` (GitLab `call plan#update-an-issue` with the ticked description and
   no `id`); a second companion issue naming T's URL. Each write is read back through the reader clone: X's claim
   label, in-progress label and assignee, its label, its ticked item, the second issue.
6. A branch pushed from the fixture's committed clone (`push_branch`; on GitHub the bind moved the no-commit clone's
   credential into the companion), its pull request opened from the no-commit clone (`create_pull_request`; GitLab `mr create`)
   and listed open on the target.
7. `comment-issue X` with the pull request's URL, then the close (GitHub `update-issue X --state closed`, GitLab
   `issue close`), each read back through the reader clone.
8. A tracker write naming the target, from the no-commit clone: `call issues/create-comment` with
   `target_path_arguments` and T's number (GitLab `call plan#create-an-issue-note`): exit 2, one refusal line naming
   `call`, the companion and the target (GitHub prefixes it `ERROR:`; GitLab logs `%(message)s` alone).
9. Snapshot S1, read as S0, and read again every `LIST_PAUSE_SECONDS` until it holds the pull request's key, within
   `LIST_DEADLINE_SECONDS`: every issue of S0 as S0 holds it, the labels as S0's, and the kind-and-number keys S1 holds
   beyond S0 exactly the pull request's.

The teardown deletes the companion by its own name, the session fixture the target, and the workspace removal the
clones. `test/test_forge_suite_layout.py` `CREATION_SITES` gains the module's creation functions (`_target_issue`,
`_companion_issue`, `_second_companion_issue` with `create_issue`; `_open_pull` with `create_pull_request`). The test
modules give no targeting literal and create or delete no repository, so `module_problems` and
`gitlab_module_problems` hold.

### C9 Documentation

`docs/forLLMConsumption.md`: the `install_mode.py` bullet (`bound_companion`, `companion_location`; its no-commit
work-session sentence names the companion route; the `forge` and `forge-gitlab` jobs also run
`forge_companion_session.py`; the Designs list gains this design), the `src/hooks/` bullet (`companion_mode`, both
gates' companion branch), and the `github_api/` and `gitlab_api/` bullets (the companion route), kept under its cap.
Each wrapper's "The no-commit install" docstring paragraph and `main`/`_run` docstring name the companion route; the
module and `run` docstrings of `gate_claim.py` and the module docstring of `gate_filing.py` name the companion branch;
the team-mode paragraphs of `github_api/commands/claim.py` and `gitlab_api/commands/issue.py` hold only while no
companion is bound; `install_mode.py`'s `framework-root.json` entry names the wrappers' read of it;
`GitLabNoCommitRefusedError`'s docstring names the companion refusals.

## Data

- **The origin grammar** (`remote_location`, the forms of git-scm.com/docs/git-clone "GIT URLS"):
  - Scheme form: the text starts with a scheme `URL_SCHEME_RE` matches; the authority runs to the first `/`, `?` or
    `#` after `://` (`framework_update_check.AUTHORITY_END_CHARACTERS`); the host is the text after the authority's
    last `@`, up to that text's first `:`; the path is what follows the authority, up to its first `?` or `#`.
  - Scp form (no scheme, and not a drive prefix `<letter>:`): the text before the first `:` holds no `/` ("only
    recognized if there are no slashes before the first colon"); the host is that text after its last `@`; the path
    is what follows that `:`.
  - Anything else, a local path (a drive-letter one included) among them, is None.
  - The path loses one leading `/`, then one trailing `/`, then one trailing `.git`, and is split on `/`. None where
    the host is empty, a part is empty, `.` or `..`, or there are fewer than two parts.
- **The companion** — GitHub: host `github.com` and exactly two parts, the owner and the repository. GitLab: host
  `gitlab.hostname`'s or the target `origin`'s, without its port, two or more parts, the project path.
- **Routes** — GitHub `Route(owner, repo, claims_place)`; GitLab `Route(project, claims)`. The target's route is
  today's; the companion's carries no claims place.
- **The texts' lines** — a companion issue filed by intake: `Target: <target item URL>` directly after the provenance
  lines, where its dispatch gives a URL; the pull request body: `Refs <target item URL>`, where X has a target item.
  The target item URL is the target issue's or pull request's web address as the forge answers it.

## Error handling

`{checkout}` is the companion checkout, POSIX-style; `{companion}` its `<owner>/<repo>` or project path; `{problem}` as
`_refuse_the_target_as_claims` forms it (`NO_INTEGER_ID`, `NO_ANSWER`, the forge's error), or C3 step 6's
`NAME_NOT_HELD` or no-string-name problem (GitLab C4 step 6's).

| Condition | Exit | Standard error |
|---|---|---|
| Marker set, the target not a test one (UB-5) | 2 | today's marker line |
| A root record naming no usable root | 2 (GitLab 1, as today) | today's `_bind_framework_root` line |
| A tracker write; the `install_mode` import fails, or the mode record is unreadable | 2 | today's `IMPORT_FAILED_*` or `UNREADABLE_*` line |
| A tracker read; either of those | — | none: it reads the target, as today |
| The checkout is not the top of a git checkout, or has no `origin` (AC-3.2) | 2 | `{verb}: the companion {checkout} cannot be named: it has no origin; nothing was sent` (or `it is not the top of a git checkout`) |
| The `origin` names no repository on the forge (AC-3.2) | 2 | `… cannot be named: its origin names no repository on github.com; nothing was sent` (GitLab `no project on {hostname}`) |
| Marker set, the companion not a test one (AC-8.1) | 2 | `{verb}: the test marker (-X sff_test_marker) is set and the companion {companion} is not an sff-test-* repository; nothing was sent` (GitLab `a <namespace>/sff-test-* project path`) |
| A tracker-write `call` naming another (AC-3.1) | 2 | `{verb}: a tracker write in companion mode goes to the companion {companion} only, and this one names {named}; nothing was sent` |
| The companion is the target (AC-3.2) | 2 | `{verb}: the companion {checkout} ({companion}) is the target; nothing was written` |
| An identity read fails, or the companion answers a name its `origin` does not hold (AC-3.2) | 2 | `{verb}: the companion {checkout} ({companion}) could not be compared with the target: {problem}; nothing was written` |
| A refused pull-request verb (UB-4) | 2 | today's no-commit or disclosure line |
| A forge error in the verb's own requests | 1 | the handler's, as today |

## Data flow

1. `companion bind` writes the root record (#174); `companion show` names the checkout.
2. A tracker verb: UB-5's check on the target, then `_route` names the companion and checks it (C3, C4).
3. The handler's committed body runs on the companion: the claim, the labels, the notes, the ticks, the filing.
4. `git worktree add` reaches the claim gate, which runs the one claim check; the wrapper sends it to the companion.
5. A pull-request verb runs on the target as #172 leaves it; the pull request body names the target item.
6. At the end-state row the session comments the pull request's URL on the companion issue and closes it (AC-6.1).

## Patterns followed

- The handler contract (`handler(transport, owner, repo, args)`; GitLab's `project`) is kept: the wrapper swaps the
  pair, as #191 set the claims place on `args`. No handler changes.
- The refusals sit in the wrapper, after `_refuse_unless_ephemeral`, before any write, exit 2, as #172 C3 and #191 C3
  place theirs; the target comparison is #191's on GitHub (`_compare_with_target`, shared by both callers); on GitLab,
  C4 step 6 is its own two-read `id` comparison and `issue._refuse_the_target_as_claims` is unchanged.
- The hook reader has a twin in `install_mode` held equal by `test/test_install_mode_agreement.py`, as #172 C1 and
  #191 C2 do.
- The run's companion is created and deleted by the support module under the claims place's name guard,
  `_run_repository` (GitLab `_run_project`), which `claims_repository` and `companion_repository` (`claims_project`,
  `companion_project`) share.

## Deviations flagged

- Every tracker verb now imports `install_mode` and reads the mode record in every install; in
  companion mode also the root record, `git rev-parse --show-toplevel` and `git remote get-url origin` in the checkout
  (GitLab: and the working directory's `origin`), and the two identity reads. #191 did this for the claim check and the
  list verb.
- `issue search --kind pr` and `--kind commit` search the companion in companion mode, as the Glossary lists
  `issue search`; a target pull request is read with `get-pr` / `list-prs` (GitLab `mr get` / `mr list`).
- In companion mode the claim verbs run the committed bodies (claim label, in-progress label, assignee), not #191's team
  bodies, whatever claims place is recorded (AC-1.2).
- A tracker-write `call` naming the companion by a former name, or on GitLab by its numeric `id`, is refused: AC-3.1 is
  judged by text, with nothing sent.
- A renamed or moved companion refuses every tracker verb while its former name still redirects and its checkout's
  `origin` names it: step 6 compares the name the companion answers with the origin's (DL-012).
- `install_mode.remote_location` is a third reader of a remote URL beside `merge_steward.host_and_path` and
  `github_wrapper._detect_repo`. It is not composed on `host_and_path`, which answers a drive-letter path and an empty,
  `.` or `..` part, and the target stays named by `_detect_repo` (UB-1); where the two GitHub readers differ in text,
  C3 step 6's `id` reads decide.

## Testing Strategy

| Layer | File | Proves |
|---|---|---|
| Unit, property | `src/payload/test/test_install_mode_companion.py` | C1 |
| Agreement, property | `test/test_install_mode_agreement.py` | C2 against C1 |
| Wrapper, in process, fake host | `src/payload/test/test_github_wrapper_companion.py`, `test_gitlab_wrapper_companion.py` (new); `test_github_wrapper_no_commit.py`, `test_gitlab_wrapper_no_commit.py` | C3, C4 |
| Hook | `src/hooks/tests/test_delivery_gates.py`, `src/hooks/tests/test_gate_filing.py` | C5, C6 |
| Text | `test/test_companion_texts.py`; `test/test_no_commit_work_texts.py` (passes before) | C7 |
| Layout | `test/test_forge_suite_layout.py` | C8's creation sites |
| End to end | `test/forge/forge_companion_session.py` (`forge` job), `test/forge_gitlab/forge_companion_session.py` (`forge-gitlab` job) | AC-9.1 on the forge |

The new wrapper modules drive `main(argv)` in a `git init` target clone whose common directory holds a no-commit mode
record and a root record naming a `git init` companion checkout with an `origin` and the credential (GitLab: settings
naming the target), against the fake host of `github_wrapper_fixtures.py` / `gitlab_wrapper_fixtures.py`, with routes
for the target and the companion registered as #191's team modules register the place. Every request is recorded, so
"nothing was sent" is an empty list and "no write to the target" is every request naming the target being a `GET`. Each
test is written and run red before its implementation; the rows marked "passes before" stay green. The new modules read
each new name (`Route`, `bound_companion`, `remote_location`, `companion_location`, `companion_mode`) after an
assertion that it exists, so a red run fails on an assertion, never at collection.

## Correctness Properties

- **AC-1.1** — example, over each GitHub and GitLab tracker verb of the Glossary: exit as its committed run against the
  fake companion, every request after the identity reads names the companion, the given number is the companion
  issue's, and a tracker write is not refused; and the same holds, since the name comparison ignores case (C3, C4 step
  6), for a companion whose `origin` spells its owner and repository (GitLab its path) in another case than its
  identity read answers them, each way round: an `origin` with capitals answered in lower case, and a lower-case
  `origin` answered with capitals.
- **AC-1.2** — example: with the record's claims a place, `none` or absent, start, claim check, release and the list
  verb send to the companion only; start writes the claim label, the in-progress label and the assignee.
- **AC-1.3** — example: a tracker-record `call` naming no repository sends to the companion; a read record naming the
  target sends its `GET` to the target.
- **AC-2.1** — example, over every pull-request verb of both parsers: every request names the target, but that of a
  `call` whose path values name another repository or project, and no identity read is sent.
- **AC-3.1** — example: a tracker-write `call` naming the target, a third repository or (GitLab) a numeric `id` exits 2
  with one line naming the verb and what it names, and no request is recorded.
- **AC-3.2** — property for the grammar (below); example for the wrappers: every tracker verb with a checkout that is
  not the top of a git checkout or has no `origin`, or an `origin` on another host, of one or three parts (GitHub), or
  a local path, exits 2 naming the checkout with no request; with the companion the target in other case, no request,
  and by a former name, the two reads only; either identity read answered a 5xx, a 404 or a body with no integer `id`
  (GitLab: a `GitLabAPIError` or no integer `id`): every tracker verb exits 2 with the uncompared line, the failed read
  the last request recorded; a companion answer naming another `full_name`, or none as a string (GitLab
  `path_with_namespace`): every
  tracker verb exits 2 with the uncompared line, and no write is sent; GitLab: with `gitlab.hostname` `<h>` and the
  working directory's `origin` `git@ssh.<h>:<group>/<target>`, a companion whose `origin` is
  `git@ssh.<h>:<group>/sff-test-<x>` is named and the verb's requests address its path on `gitlab.hostname`, and a
  companion on a third host exits 2.
- **AC-4.1** — text: the intake's Drafting Phase names the `Target:` line with the target item URL after the
  provenance lines.
- **AC-4.2** — example: in companion mode every wrapper sample of `test_gate_filing.py`'s `ALLOW_TEMPLATES`,
  `BLOCK_TEMPLATES` and `FAIL_OPEN_CREATE_TEMPLATES` is decided as with no mode record (the control of
  `test_committed_install_judges_provenance_as_before`); a provenance-complete wrapper create with a `Target:` line is
  allowed; every `gh`/`glab` sample, and every sample the lexer cannot split whose raw text holds a create word
  (`UNSPLITTABLE_CREATE_TEMPLATES` and those rows of `BLOCK_TEMPLATES`), gets `_no_commit_refusal`'s answer. The
  classes are read from each sample's template, never from the rendered sample's first word or `CreateCall`; whether
  the lexer splits a sample is `lexer_splits`'s answer, so the depth-limit rows of `BLOCK_TEMPLATES` are among those
  it cannot split: a template holding `GH_PLAIN`, `gh issue` or `glab issue` is a `gh`/`glab` sample wherever that text
  stands (behind an assignment, a prefix command, `eval` or a reserved word, inside a substitution, or after a wrapper
  create, as in `second-create-call-in-the-eval-string-of-a-create-call`); one `lexer_splits` splits that holds a wrapper
  script and no such text, so every create call in it is a wrapper's, is a wrapper sample.
- **AC-5.1** — example, with a claims place recorded and without: the gate test records every `subprocess.run` of
  `gate_claim` and finds one, the claim check `issue claim-check <N>`; 3 blocks, 0 allows, 2 allows with the
  no-verdict note. Plus the agreement property (below).
- **AC-6.1** (provisional) — text: the one sentence constant at each site that carries it.
- **AC-7.1** — text: each AC-7.1 site (the first five C7 rows) holds C7's **Companion bound** text at each place its
  C7 row names, each found under the heading or lead that place stands under (each sentence or bullet, from its
  `Companion bound` lead to its end), and only those texts, taken together and never the rest of the site, are
  searched for the phrases of its C7 row: every such row `companion show` and `companion issue`; work-issue, the
  orchestrator, `auto-work.md` and `continue-work.md` the claim spans, the first three the release spans, each with
  the site's issue letter; the orchestrator, `auto-work.md` and `close-session.md` `open issues`; work-issue and the
  orchestrator `issue-intake-agent`; work-issue `Target:` and the read record; and its unbound sentences unchanged.
- **AC-7.2** — text: the work-issue bullet and the orchestrator bullet hold `Refs <target item URL>`, and the
  companion-bound text holds no `Refs #X`.
- **AC-7.3** — text: both rules hold the companion-record sentence; the intake holds the wrapper-only sentence with
  `gh`, `glab`, `never`, `issue search` and `create-issue` (GitLab `issue create`).
- **AC-8.1** — example: marker set, a test target, companion `owner/real` (GitLab `group/real`): every tracker verb
  exits 2 naming the companion and the marker, with no request.
- **AC-9.1** — end to end: the read-backs of C8 step 5 and 7, the exit 2 of step 8, and S1 equal to S0 plus the pull
  request.
- **UB-1** — example: with no record and with a committed one, each tracker verb's requests equal the no-record
  control's (`assert_sent_as_the_control`, GitLab `assert_same`); the gates' committed tests pass before.
- **UB-2** — example: a no-commit record with no root record: #172's and #191's wrapper, gate and text tests pass
  before.
- **UB-3** — example: `github_wrapper_fixtures.py` `_start_cases` in companion mode (a foreign assignee refused without
  `--force`, a re-claim idempotent, the fresh read verifying); the filing gate blocks a missing provenance line.
- **UB-4** — example: `approve-pr`, `merge-pr`, `enqueue-pr`, `dequeue-pr`, a write `call` of a non-tracker record
  (`pulls/update`, a GraphQL mutation; GitLab `mr approve`, `mr merge`) exit 2 with the no-commit line; `create-pr` and
  `mr create` are refused for `required` and `unasked`.
- **UB-5** — example: a non-test target in companion mode gets the target's marker line only, with no request.
- **UB-6** — text: the end-state, close-out and bound-step tests of `test_no_commit_work_texts.py` and
  `test_companion_texts.py` `BOUND_BRANCH_ROWS` pass before.

Hypothesis:

- **`test_remote_location_reads_the_url_grammar`** (AC-3.2), in `test_install_mode_companion.py`: drawn URLs of the
  scheme form (drawn scheme, optional user information, optional port), the scp form (optional user; a host of two or
  more characters, since a one-letter host without user information is the drive prefix) and local paths,
  drive-letter ones (`<letter>:/…`, `<letter>:\…`) included, each with a host of drawn case and parts drawn from names,
  empty, `.` and `..`, an optional trailing `/` and `.git`. The answer is
  `RemoteLocation(host=host.casefold(), parts=parts)`, of the host and parts § Data reads, exactly where § Data reads
  the text as the scheme or scp form, whatever strategy drew it, the host is not empty, every part is a name and there
  are two or more, else None, and no answer holds the user information.
- **`test_the_companion_mode_reader_agrees_with_install_mode`** (AC-5.1, AC-4.2), in
  `test/test_install_mode_agreement.py`: over the existing strategy's drawn mode-record bytes and no record, times a
  root record absent, usable or of drawn bytes, `hooklib.companion_mode` is True exactly where
  `install_mode.bound_companion` answers a path, and False where it answers None or raises.

## Security Considerations

- **Every path to the target's tracker in companion mode.** (1) A tracker verb other than `call` addresses the route
  only, and the identity step refuses a companion that is the target under any name `repos/get` or "Retrieve a
  project" resolves, or that answers a name its `origin` does not hold, before any write (AC-3.2). (2) A tracker-write
  `call` is refused unless its path values name the companion (AC-3.1). (3) A tracker-read `call` naming the target
  sends a `GET`. (4) Every other write record, GraphQL mutations included, stays refused as #172 refuses it, whatever
  it names (UB-4). (5) `create-pr` / `mr create` is the one write to the target's issues and pull requests, judged by
  the disclosure answer. (6) The claim gate runs one claim check, a read; the filing gate judges wrapper creates and
  refuses `gh`/`glab` creates and an unsplittable create with `_no_commit_refusal` (C6). (7) A write whose body names
  a target object is judged by its path (§ Residuals).
- **Fail direction.** An unnamed companion, a companion under the marker that is no test one, a failed identity read,
  a renamed companion whose former name still redirects, a failing import and an unreadable record each refuse every
  tracker write before it is sent. A tracker read then either refuses (C3 steps 3 to 6) or reads the target (step 2),
  never writes. A claim check refused with exit 2 gets the gate's no-verdict allow; the start verb is refused the same
  way, so the work text stops at its claim.
- **The one token.** After the bind the wrapper reads its token under the companion checkout (`FRAMEWORK_ROOT`,
  `_load_token`), one token for both repositories: it writes the companion's issues and labels and reads and opens the
  pull request on the target. No credential is added; no message names a token; the `origin` URL, whose authority can
  hold user information, is never printed or logged: refusals name the checkout and the owner and repository the
  grammar read.
- **The marker.** UB-5's check of the target runs first; AC-8.1's check of the companion runs before any request, so a
  forge test writes only `sff-test-*` trackers. The E2E's teardown deletes only its own `-companion` name
  (`_delete_owned`).
- **Input.** The companion's name comes from the git configuration of a checkout the operator bound. GitHub path values
  are percent-encoded and `.`/`..` refused by the registry; GitLab's `quote(safe="")` encodes `/` in a project path.

## Operability

It deploys with the next release and its promotion (`prompts/update.txt`). No record or setting is added, so there is
no migration: a bound no-commit clone is in companion mode from its first run after the promotion, and an unbound one
behaves as today. The claim gate runs the companion checkout's copy of the wrapper (`ctx.framework_root`, C5): while
that copy is older than this release, its claim check reads target issue N, and the target copy's start verb still
claims companion issue N. Each refusal is one line (GitHub prefixes it `ERROR:`) naming the verb, the checkout or the
companion, and the
problem; the handlers' output names the companion's issues. `install_mode.py companion show` names the checkout, and
each refusal after the companion is named names its `<owner>/<repo>` (GitLab its project path) as the grammar read it.
Rollback is a revert: nothing was recorded, so the previous release's no-commit refusals return, and a run claimed in
companion mode and resumed after it reads its N on the target.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | C3, C4 | `test_every_tracker_verb_runs_on_the_companion`; `test_a_companion_named_in_other_case_runs_the_verb` (both new wrapper modules) |
| AC-1.2 | C3, C4 | `test_the_claim_verbs_run_on_the_companion_whatever_claims_place` |
| AC-1.3 | C3, C4 | `test_a_tracker_record_call_defaults_to_the_companion_and_a_read_goes_where_named` |
| AC-2.1 | C3, C4 | `test_pull_request_verbs_address_the_target` (passes before); `test_every_subcommand_is_classified` (gains the tracker class, the red) |
| AC-3.1 | C3, C4 | `test_a_tracker_write_call_naming_another_is_refused` |
| AC-3.2 | C1, C3, C4 | `test_remote_location_reads_the_url_grammar`; `test_companion_location_refuses_a_checkout_without_origin`; `test_an_unnamed_companion_refuses_every_tracker_verb`; `test_a_companion_that_is_the_target_refuses_every_tracker_verb`; `test_an_uncompared_companion_refuses_every_tracker_verb` (both new wrapper modules); `test_a_companion_on_the_target_origin_host_is_named` (`test_gitlab_wrapper_companion.py`) |
| AC-4.1 | C7 | `test_the_intake_files_on_the_companion_naming_the_target_item` (`test_companion_texts.py`) |
| AC-4.2 | C2, C6 | `test_companion_mode_judges_a_create_by_its_provenance` (`test_gate_filing.py`); the agreement property |
| AC-5.1 | C2, C5 | `test_companion_mode_runs_one_claim_check` (`test_delivery_gates.py`); `test_the_companion_mode_reader_agrees_with_install_mode`; `test_the_companion_mode_reader_starts_no_process` (`test/test_install_mode_agreement.py`); `test_a_gate_started_from_the_target_logs_under_the_companion` (`test/e2e_installer/e2e_companion.py`, the `installer-e2e` job) |
| AC-6.1 | C7 | `test_the_companion_issue_closes_at_the_end_state` |
| AC-7.1 | C7 | `test_the_companion_tracker_at_each_site`, one case per AC-7.1 site (the first five C7 rows); `test_the_companion_tracker_sites_keep_their_reviewed_text`, each site's Companion bound texts word for word (DL-030) |
| AC-7.2 | C7 | `test_the_pull_request_body_names_the_target_item` |
| AC-7.3 | C7 | `test_the_rules_make_the_companion_the_record`; `test_the_intake_files_on_the_companion_naming_the_target_item` |
| AC-8.1 | C3, C4 | `test_the_marker_refuses_a_companion_that_is_not_a_test_one` |
| AC-9.1 | C8 | `test_a_companion_session_writes_only_the_companion_and_one_pull_request` (both forges) |
| UB-1 | C1 to C7 | `test_a_committed_record_sends_as_before`, `test_an_install_without_install_mode_sends_as_before` and `test_a_failing_install_mode_import_refuses_naming_it` (GitLab `test_a_committed_record_sends_as_before`, `test_no_install_mode_beside_the_script_sends_as_before`, `test_an_import_of_install_mode_that_raises_refuses_naming_it`; each gains tracker-read rows); `test_bound_companion_is_none_outside_no_commit` (`test_install_mode_companion.py`); `test_a_tracker_verb_outside_a_clone_takes_the_target_route` and `test_an_unusable_root_record_refuses_a_tracker_read_and_write` (both forges' `_companion_checkout` except branches, DL-030) |
| UB-2 | C3 to C7 | `test_every_refused_verb_exits_2_and_sends_nothing`, `test_reads_and_pushes_are_unchanged_in_no_commit`, `test_no_commit_allows_the_worktree_without_running_the_wrapper`, `test_no_commit_blocks_every_create_call`, `test_no_commit_work_texts.py` (pass before); `test_a_claims_place_answering_another_name_runs_the_claims_verbs` (`test_github_wrapper_team_claims.py`: a place whose `repos/get` answers another `full_name` and its own `id`) |
| UB-3 | C3, C4, C6 | `test_the_committed_start_cases_hold_on_the_companion`; `test_companion_mode_judges_a_create_by_its_provenance` |
| UB-4 | C3, C4 | `test_refused_pull_request_verbs_stay_refused_in_companion_mode` (passes before) |
| UB-5 | C3, C4 | `test_the_marker_refusal_comes_first` (gains a companion-mode record; passes before) |
| UB-6 | C7 | `test_no_commit_work_texts.py` end-state and close-out tests, `BOUND_BRANCH_ROWS` (pass before) |

## Files

- `src/payload/scripts/install_mode.py`
- `src/payload/scripts/github_wrapper.py`
- `src/payload/scripts/gitlab_wrapper.py`
- `src/payload/scripts/gitlab_api/errors.py`
- `src/payload/scripts/github_api/commands/claim.py`
- `src/payload/scripts/gitlab_api/commands/issue.py`
- `src/hooks/hooklib.py`
- `src/hooks/gate_claim.py`
- `src/hooks/gate_filing.py`
- `clients/claude/commands/work-issue.md`
- `clients/claude/commands/auto-work.md`
- `clients/claude/commands/continue-work.md`
- `clients/claude/commands/close-session.md`
- `clients/claude/agents/issue-work-orchestrator.md`
- `clients/claude/agents/issue-intake-agent.md`
- `clients/claude/rules/issue-tracking.md`
- `clients/claude/rules/issue-filing-discipline.md`
- `docs/forLLMConsumption.md`
- `src/payload/test/test_install_mode_companion.py`
- `src/payload/test/test_github_wrapper_companion.py` (new)
- `src/payload/test/test_gitlab_wrapper_companion.py` (new)
- `src/payload/test/test_github_wrapper_no_commit.py`
- `src/payload/test/test_gitlab_wrapper_no_commit.py`
- `src/payload/test/test_github_wrapper_team_claims.py` (UB-2's former-name row, DL-018)
- `test/e2e_installer/e2e_companion.py` (the gate row C5 turns, DL-018)
- `src/hooks/tests/test_delivery_gates.py`
- `src/hooks/tests/test_gate_filing.py`
- `test/test_install_mode_agreement.py`
- `test/test_companion_texts.py`
- `test/test_forge_suite_layout.py`
- `test/forge/ephemeral.py`
- `test/forge/forge_companion_session.py` (new)
- `test/forge_gitlab/ephemeral.py`
- `test/forge_gitlab/forge_companion_session.py` (new)

## Residuals

- The four residuals of `requirements.md` § Residuals, routed as written there.
- A tracker write whose body names a target object (GitHub sub-issue or dependency ids, GitLab
  `plan#create-an-issue-link`'s `target_project_id` and `target_issue_iid`) is judged by its path alone → ledger.
- A companion issue naming a target item's URL adds a cross-reference to it (GitHub a `cross-referenced` event,
  GitLab a system note), its details shown only to the companion's readers; AC-9.1 leaves system notes out → ledger.
- Commits on the target branch say `Refs #X` (work-issue Step 6, DOCUMENT), a target issue in companion mode; AC-7.2
  covers the pull request body only → ledger (DL-007).
- A run claimed before the promotion or resumed after a rollback, or a teammate not yet promoted, numbers X on the
  other tracker → ledger.
- No step refreshes the companion checkout's runtime copy → ledger.
- A former name another repository or project claims while the checkout's `origin` names it takes its writes → ledger.
- The diff review's residuals (DL-031), each → ledger: the filing gate's companion-mode refusal of a `gh`/`glab` create
  names no wrapper create on the companion; only unit tests prove the claim gate's exit-0 and exit-3 verdicts against a
  companion (AC-9.1 runs the claim, not the check); an `origin` of `ssh://git@ssh.github.com:443/<owner>/<repo>.git` is
  refused, nothing sent; an issue verb given a target pull-request number addresses the companion's item of that number.

## User Prompts

The operator's prompts that drove this design, verbatim from `prompts.md`:

2027-01-01, the backlog run that selected #186:

> /auto-work

2026-12-27, on #166:

> Split 166 into child issues using the issue intake agent

2026-12-28, on #166 (solo or team):

> Team from stage 1
