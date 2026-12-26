# Design — issue #100: stop a failing PR and append-only files from stalling the merge steward

Tier: M. Implements `requirements.md` (AC-1.1 to AC-5.3, UB-1 to UB-11).

## User Prompts

The operator's message that started the run (verbatim, `prompts.md`):

> /auto-work

The issue's prompt (verbatim, from #100):

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

The issue's Ask (verbatim, from #100):

> Today a failed PR is re-queued with its original queue time (`Steward.after_red_train`, setting `retry_culprit_once`),
> so `Steward.plan` puts it at the head of the next batch and a deterministic failure costs a whole round in which
> nothing lands. Retry a failed PR alone in its own train beside the next batch, never at its head, drop it from the
> queue on a second failure, and stop counting changes to append-only shared files as overlap in `plan`. The exempt set
> is a setting whose default is the paths the project merges with git's union driver (`.gitattributes`:
> docs/findings-ledger.md, docs/lessons-learned.md, docs/archive/*.md); the Decision 9 clarification also names the docs
> map, which is edited in place rather than appended, so the spec decides whether the default includes
> docs/forLLMConsumption.md and records it in its decision log. The steward gets its first forge test (findings-ledger
> row 'forge S4 scope', promoted here). Follows F2 (#97), which edits merge_steward.py's comment posting that the
> needs-rework return uses.

The issue's acceptance criteria (verbatim, from #100):

> - AC-1 When plan builds a batch, changes to the configured append-only shared files shall not count as overlap.
> - AC-2 When a PR fails a train, the steward shall retry it alone in its own train beside the next batch, never at its
>   head, while the other queued PRs keep landing.
> - AC-3 If a PR fails its solo retry, then the steward shall remove it from the queue and return it to its issue as
>   needs-rework with the reason.
> - AC-4 The steward suite shall cover a deterministic culprit, a flaky culprit and a batch whose only overlap is an
>   append-only file.
> - AC-5 A forge test on an ephemeral sff-test-* repository shall land a batch past a failing PR. It needs Workflows and
>   Actions write on SFF_TEST_TOKEN, which the operator adds; the docs/forge-suite.md token table is updated to match.

## Overview

Three changes to `src/payload/scripts/merge_steward.py`, one setting in `src/payload/scripts/framework_settings.py`,
and a forge test:

1. `Steward.plan` stops counting files the new setting `delivery.steward.overlap_exempt_paths` matches as overlap.
2. A PR on its retry (`retried_label`) is never planned into a batch: `plan` builds it alone on the trunk, in a solo
   train beside the batch; `Steward.finish` judges the batch first and the solo train after it.
3. A failed solo train takes the PR out of the queue and returns its issues as needs-rework with the reason.

The work comes in two parts (D13): part 1 (AC-1 to AC-4) needs nothing from outside; part 2 (AC-5) needs the test
token's new permissions (`qa_log.md` Q-001); both merge together.

## Design

### D0 — what the steward does today

- **One batch per round.** `Steward.tick` calls `plan` only when `finish` returns False, and `finish` returns True while
  any train of any batch in flight (`trains_in_flight`, the remote branches `<train_prefix><batch>-<k>`) is pending or a
  landing's records are incomplete. Inside a batch `build` pushes every cumulative train and starts their CI together;
  with `parallel_trains` false it pushes only the last train, and `Settings.batch_size` is then one.
- **The retry.** `land` lands the longest green prefix (cut by `_still_landable`) and blames train L+1's newest PR
  through `after_red_train`, which adds `retried_label` when `errored` or `retry_culprit_once` holds and the label is
  absent. The PR keeps `queue_label`; `GitHubAPI.queued_prs` and `GitLabAPI.queued_prs` stamp it with the time that
  label was added, and `plan` sorts by `(enqueued_at, number)`, so the PR heads the next batch. Every cumulative train
  of that batch contains it, so a deterministic failure leaves `land` no green prefix.
- **State.** Labels, the train branches and their commit trailers (`TRAILER_RE`: `Steward-PR`, `Steward-PRs`,
  `Steward-Issues`, `Steward-Batch`, `Steward-Base`) and comment marks (`CULPRIT_MARK` with the judged train's SHA,
  `RETRY_MARK`); the module docstring's "ONE TICK. Stateless".
- **The merge.** `build` merges each PR in a detached worktree of the trunk commit, so git reads the trunk's
  `.gitattributes`: "Git consults … `.gitattributes` file in the same directory as the path in question, and its
  parent directories up to the toplevel of the work tree"; the union driver "take[s] lines from both versions, instead
  of leaving conflict markers" (git-scm.com/docs/gitattributes). The setup prompts install the three `merge=union`
  lines in every project (`prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `prompts/update.txt`).

### D1 — the exempt-set setting (AC-1.1, AC-1.2, AC-1.5)

- **Key.** `delivery.steward.overlap_exempt_paths`, a new last row of `framework_settings._STEWARD_ROWS` (last, so the
  schema order of the existing keys is unchanged). Its kind is `string-list` (`_kind_of_default`), its scope project,
  so `STEWARD_DEFAULTS`, `schema`, `get`, `set` (a JSON array) and `check` carry it with no other accessor change. The
  issue names `templates/config/delivery.json.template`; it is gone since #91
  (`test/test_framework_settings_texts.py` `test_the_old_templates_are_gone`). The schema row is the one definition,
  and `templates/config/framework.json.template` lists only values a project changes, so it stays as it is.
- **Default.** `["docs/findings-ledger.md", "docs/lessons-learned.md", "docs/archive/*.md"]`, the `merge=union` lines
  of `.gitattributes`. Meaning: "The files whose changes do not count as overlap when the steward plans a batch: paths
  from the repository root, each '/'-separated part matched alone with the wildcards *, ? and [...] ([!...] negates);
  list only files git merges without conflict (merge=union in .gitattributes)."
- **Matching.** A module function `overlap_exempt(*, path: str, patterns: Sequence[str]) -> bool` splits `path` and
  each pattern at `PATH_SEPARATOR` (`"/"`); a pattern matches when it has as many parts as the path and
  `fnmatch.fnmatchcase(name=part, pat=pattern_part)` holds for each pair. Python's fnmatch treats `/` as an ordinary
  character ("the filename separator ('/' on Unix) is not special to this module") and `fnmatchcase` "is
  case-sensitive and does not apply os.path.normcase()" (docs.python.org/3.9/library/fnmatch.html): hence the split,
  and the same answer on every OS. `PurePosixPath.match` is not used: a relative pattern there matches "from the
  right" (docs.python.org/3.9/library/pathlib.html), so `docs/archive/*.md` would match `vendor/docs/archive/a.md`. For
  an entry with a `/` written with `*`, `?`, `[...]` and `[!...]`, this is gitattributes' own set (git's `[^...]`
  negation and `[:alpha:]` classes are plain set members to fnmatch): there "An asterisk "*" matches anything except a
  slash", and a separator at the beginning or middle makes the pattern relative to the file's directory
  (git-scm.com/docs/gitignore).
  A slash-less entry names a root-level file, where gitattributes would match it at any depth; the meaning text says
  "from the repository root".
- **Path form.** The strings `HostAPI.pr_files` returns (GitHub `filename` of "List pull requests files", GitLab
  `new_path` and `old_path` of the merge request diffs), the strings `plan` intersects today.
- **Validation.** `_refuse_steward_shapes`, the steward's check of value shapes the schema does not judge (beside
  `train_prefix` and `reference_keywords`), refuses an entry with an empty part (so `""`, a leading or trailing `/`,
  `//`), a `\`, or `**`: each would silently match nothing, or not what the same text means in `.gitattributes`. The
  `ConfigError` names `KEY_STEWARD_OVERLAP_EXEMPT_PATHS` and the entry; `main` turns it into exit 2.
  `_refuse_steward_shapes` also refuses a value that is no list of strings, as it does `reference_keywords`: a legacy
  `config/delivery.json` value reaches it as held. An empty list is valid.

### D2 — `docs/forLLMConsumption.md` stays out of the default (AC-1.2)

`.gitattributes` gives the map no union driver: it is edited in place. When two PRs of one batch edit the same lines of
it, `build` fails to merge the second, and `Steward.reject` takes that PR out of the queue with `conflict_label` and
returns its issue as needs-rework, where today the overlap test only defers it to the next batch. Exempting the map
would turn a one-round wait into a rework cycle. A project may still add it to the setting.

### D3 — overlap in `plan` (AC-1.3, AC-1.4, AC-1.6)

`plan` computes each ordinary PR's footprint as the paths of `pr_files` that `overlap_exempt` does not match, and both
the deferral test (`chosen and footprint_of_pr & footprint`) and the union into the batch's footprint use it. A PR whose
files are all exempt has an empty footprint, so it is never deferred and defers no one. With an empty setting every
path counts, as today. `pr_files` is still called once per eligible ordinary PR; nothing else in the steward reads the
files.

### D4 — the retry state across ticks (AC-2.1, AC-2.8)

- `retried_label` on a queued PR means it is on its retry: a solo train is due or running. The label and its default
  are unchanged.
- A new train commit trailer `Steward-Solo: #<n>` (constant `TRAILER_SOLO`) marks a solo train; the name has only
  letters after `Steward-` because `TRAILER_RE` reads `Steward-[A-Za-z]+`. `Train` gains `solo: bool = False`, set by
  `trains_in_flight` from that trailer.
- A new PR comment mark `SOLO_PASSED_MARK` (`<!-- merge-steward-solo-passed:{sha} -->`, the solo train's SHA) makes the
  judgement of D6's moved-trunk green case idempotent, as `CULPRIT_MARK` makes blame idempotent.
- No other state: no new label, no setting besides D1, nothing outside git and the tracker.

### D5 — planning the solo train (AC-2.2, AC-2.3, AC-2.4)

```
plan(trunk):
    queued = sorted queue (as today); empty -> "queue empty"
    chosen, footprint, solo = [], set(), None
    for pr in queued:
        retried = retried_label in pr.labels
        if not retried and len(chosen) >= batch_size: continue      # today: break
        verdict, why = eligibility(pr, landed, ahead=[] if retried else chosen numbers, closed)
        reject -> reject(pr, failed_label, ...)   # removes queue_label and retried_label, returns its issues
        wait   -> report, continue
        if retried:
            if solo is None: solo = pr, report "retried alone beside the batch"
            else: report "waits: one solo retry per round"
            continue
        D3 footprint test; chosen.append(pr)
    nothing chosen and no solo -> "no eligible PR this round"
    return build(trunk, chosen) if chosen + build(trunk, [solo], solo=True) if solo
```

- The pseudo-code abbreviates its calls: every new or changed call site names its arguments (coding-standards.md rule
  4), and `_train_states` is keyword-only, like `overlap_exempt` and `_end_retry`.
- Once the batch is full, the scan goes on only to find a PR on its retry; an ordinary PR past a full batch is still
  not examined, as with today's `break`.
- `build(trunk, chosen, solo=False)` gains the keyword `solo`, which adds `Steward-Solo: #<n>` to the train commit.
  Every check of `build` applies to a solo PR as to a batch PR: a head moved after CI waits, a closing keyword in a
  commit is refused, a conflict is refused with `conflict_label`. The batch is built first; each build takes its own id
  from `_fresh_batch`, which never repeats an id.
- In flight after a plan: at most one ordinary batch and one solo train, both on the same trunk commit. No train is
  built on another batch's train; stacking is #102.

### D6 — judging (AC-2.5 to AC-2.8, AC-3.1)

```
finish(trunk):
    batches = trains_in_flight(); record their ids (as today)
    for each ordinary batch, by id: today's loop body (abandon on a moved base, states, land)
    solo batches present:
        for each solo batch: states = _train_states(trains)   # today's reading of CI states, factored out
        an ordinary batch still in flight -> report "the solo retry of PR #n waits for the batch beside it";
                                             in flight; return
        trunk = fetch()                       # the trunk as this tick's landings left it
        for each solo batch, by its states:
            pending -> in flight
            base == trunk or _landed_upto(...) -> land(...) as today
            else: green -> _end_retry(...)
                  any other state (failure, error, cancelled) ->
                      after_red_train(..., solo=True, errored=state in (error, cancelled))
                  delete_trains(trains)
```

- `_train_states` is today's per-train reading moved into one method used by both loops: `missing` is dispatched
  again after `dispatch_grace_minutes` and is `error` after twice that, `pending` past `train_timeout_minutes` is
  `error`. The solo loop reads its trains' states before it waits for the batch, so a missing solo run is dispatched
  again after `dispatch_grace_minutes`; reading judges nothing (AC-2.5).
- The abandon rule for an ordinary batch ("the trunk moved past its base") does not apply to a solo train: its verdict
  is about the PR alone on the commit it was built on, and stays valid when the trunk moves.
- With the trunk unmoved, `land` lands a green solo train with every landing record (`after_landing`, which removes
  `queue_label` and `retried_label`, and `after_batch_landed`) and blames a red one. `land` passes
  `solo=culprit_train.solo` to `after_red_train`; nothing else in `land` changes.
- `_end_retry(*, number: int, url: str, train_sha: str)` posts, unless a comment of the PR carries the mark,
  "merge-steward: its solo retry passed ({url}): it was tested alone on the trunk, but the trunk has moved on since, so
  it is no longer on its retry and, while it carries the queue label, keeps its place for the next batch.
  {SOLO_PASSED_MARK}", then removes `retried_label`. Comment before label, so a tick interrupted between them leaves the
  label and the train, and the next tick repeats the judgement with no second comment. A PR that still carries its
  queue label keeps its queue time and place; it is an ordinary queued PR again.

### D7 — `after_red_train` (AC-2.1, AC-3.1, AC-3.2)

- The signature gains `solo: bool = False`; call sites name it.
- `retry = not solo and (errored or retry_culprit_once) and retried_label not in pr.labels`: a failed solo train always
  drops, whatever the PR's labels.
- The retry comment says the PR "stays queued for ONE retry, alone in its own train beside the next batch", and why (its
  own CI was green; a flaky suite or runner must not bounce a good change), and that a failure of that retry takes it
  out of the queue. It keeps `RETRY_MARK` and the culprit mark.
- The drop of a solo train has its own two texts, each with the run link: red, "CI failed on its solo retry, the train
  that tested it alone on the trunk, after a train with it failed before; the other queued PRs kept landing", then
  today's instruction (read every failing job, fix them all, push once, enqueue again when its own CI is green);
  not run, "its solo retry train could not run CI to a result (no run, cancelled or timed out), after a train with it
  failed before", then today's errored instruction (`workflow_dispatch`, `train_timeout_minutes`). A drop of an
  ordinary train keeps today's two texts.
- Labels, the culprit mark and the return are today's: `queue_label` and `retried_label` removed, `failed_label` added,
  the PR comment, then `_return_issue(rework_label, "merge-steward: PR #<n> left the queue — <text>")` for every
  referenced issue, which releases the claim. Both comments go through `pr_comment` and `issue_comment`, which mark them
  (`marked_text`, F2).

### D8 — no breaking change (UB-1, UB-6)

`retry_culprit_once` keeps its key, type and default, and true still gives a red culprit one retry; only where the retry
runs changes. Its meaning text becomes "Whether the culprit of a red train that does not carry retried_label is retried
once, alone in its own train beside the next batch (a train that could not run its CI is always retried so)", and
`retried_label`'s "The label of a PR on its one retry after a failed train: it is tested alone in its own train beside
the next batch." Mixed versions, once `delivery.steward.overlap_exempt_paths` is removed (Operability): an older
steward reads a solo train as a one-train batch (it ignores the trailer) and lands it on an unmoved trunk, else abandons
it, and the still-labelled PR is retried at the head as today; this steward builds a solo train for a PR that an older
steward labelled `retried_label`.

### D9 — `wait-landed`'s due test (AC-2.5, UB-8)

`_landing_due` treats a PR in a solo batch as due only when its train and every train of the ordinary batch beside it
have finished CI (no train of either is `pending` or `missing`), so `wait-landed` never nudges a tick that would
leave the solo train unjudged.

### D10 — reporting

New lines go through `Report.say`, the module's one reporting path (DL-008): the solo train planned, a second retried
PR waiting, the solo train waiting for the batch, and each judgement.

### D11 — texts (Requirement 2, 3, AC-1.1)

- The module docstring's ONE TICK steps 2 and 3: the culprit is retried once alone in its own train beside the next
  batch and judged after it; a failed retry leaves the queue; exempt files leave the overlap test.
- `clients/common/docs/delivery.md` §4: the "PR's train red…" row says the one automatic retry runs alone in its own
  train beside the next batch and a failed retry leaves the queue; the errored row says the ONE retry runs alone beside
  the next batch, then `queue-failed`. §3 gains a paragraph naming `delivery.steward.overlap_exempt_paths`, its default,
  and that a project lists only files git merges without conflict (`merge=union` in `.gitattributes`); one without
  those lines sets it to `[]`.
- `docs/findings-ledger.md`: one row appended with `python scripts/memory_compile.py ledger add`, subject
  `forge S4 scope`, status `promoted #100` (the file is written only through the tool).

### D12 — the forge test (AC-5.1 to AC-5.3, UB-11)

- **Its own repository.** A module fixture of `test/forge/forge_merge_steward.py` calls `refuse_distributed_run`, then
  provisions a second ephemeral repository with `provision` of `test/forge/ephemeral.py`, under its own
  `tempfile.mkdtemp` workspace with the wrapper and git runners bound to its clone; the sweep and the teardown are
  `provision`'s. The test pushes a workflow file and runs workflows, and the session repository's tests rely on neither
  ever happening there (`forge_ci_security.py` `test_no_workflow_has_run`, `forge_ci_search.py`).
- **The CI the trains run.** On the clone's default branch the fixture commits `.github/workflows/ci.yml`, a module
  constant: `on: workflow_dispatch` only, `permissions: contents: read`, one job on `ubuntu-latest` that checks out the
  dispatched ref (`actions/checkout@v5`, the first node24 major (github.com/actions/checkout),
  `persist-credentials: false`) and runs `test ! -e forge/steward-culprit.txt`.
  It pushes it authenticated, then waits, bounded by a module constant, until `call actions/list-repo-workflows` lists
  it. A dispatch runs only "if the workflow file exists on the default branch", and the run uses the dispatched ref's
  copy (docs.github.com "Events that trigger workflows", `workflow_dispatch`), which every train inherits from the
  trunk. A fine-grained token pushes a workflow file only with Workflows write
  (github.com/orgs/community/discussions/35410); `trigger_ci` (`POST …/dispatches`) needs Actions write and `ci_state`
  Actions read (docs.github.com "Permissions required for fine-grained personal access tokens").
- **The queue.** Labels from `call issues/create-label` (`queue`, `queue-failed`, `queue-retried`, `needs-rework`,
  `awaiting-verification`, `in-progress`); three issues from `create-issue`, each labelled `in-progress` with
  `label-add`; three branches from `push_branch`: `steward-culprit` (whose file the workflow refuses), `steward-first`
  and `steward-second`, each with a PR from `create-pr` (base the default branch, body `Refs #<its issue>`), created in
  that order so their numbers rise.
- **The steward, in process.** The module loads `src/payload/scripts/merge_steward.py` by path under a fixed
  `sys.modules` key, restoring `sys.path` after the load as `ephemeral.product_wrapper` does. It writes
  `{"delivery": {...}}` to a `framework.json` in the workspace, outside the clone, and reads it with `load_settings`:
  `merge` steward, `verification` watcher, `trunk` the default branch, `host` github; under `steward`,
  `retry_culprit_once` true, `require_pr_ci` false and `ci_workflow` `ci.yml`, the rest default (`deploy_workflow`
  empty, so no deploy is dispatched). `require_pr_ci` is off because `GitHubAPI.head_ci` reads check runs and a
  fine-grained token has no Checks API access (`docs/forge-suite.md`). It builds `Git(cwd=<clone>, …)` with `Git.extra`
  extended by `credential_helper_arguments(clone=<clone>)` (the suite's per-command helper, so `.git/config` holds no
  token), `GitHubAPI(token=…, settings=…, git=…)` with the token `read_test_token` reads from the clone's credential
  file, and a `Steward`. The product file resolves its clone from its own path (`ROOT`; `main` builds `Git(ROOT, …)`),
  so a subprocess of it would act on the framework checkout; and no forge module but `ephemeral.py` may import
  `subprocess` or read an attribute `main` (`test/test_forge_suite_layout.py` `module_problems`). `Steward.tick` is the
  code the merge-steward workflow runs after its argument parsing.
- **The rounds.** `Steward.enqueue(number=…, allow_pending=False)` for the culprit, first and second, in that order
  (its tick dispatch answers 404, as the repository has no steward workflow, and `enqueue` reports it and goes on).
  Then tick, wait, tick, wait, tick, each wait bounded by a module constant and ending when every in-flight train's
  `ci_state` is neither `pending` nor `missing`; a train still pending at the bound fails the test, naming it.
  - Tick 1 plans one batch of three cumulative trains, each holding the culprit; all go red.
  - After tick 2: nothing landed (the trunk is the workflow commit); the culprit carries `queue` and `queue-retried`;
    in flight are a batch whose trains' `Steward-PRs` name only first and second, and a solo train whose `Steward-Solo`
    names the culprit.
  - After tick 3: the trunk is the batch's last train, the SHA read after tick 2; first and second carry a
    `merge-steward: landed <sha>` comment and are closed or merged; the culprit carries `queue-failed` and neither
    `queue` nor `queue-retried`; its issue carries `needs-rework` and not `in-progress`, with a comment naming the
    failed solo retry; no `steward/train-*` branch remains.
- **The oracle.** The asserts read the repository through the product wrapper (`get-pr`, `get-issue`,
  `get-issue-comments`) and git (`ls-remote`, the train commits' messages), never through the steward's adapter.
- **Teardown.** `provision` deletes the repository, and with it any queued run, and removes the workspace; the
  steward's `Git` is closed.
- **Operator setup it needs.** The token gains Actions write and Workflows write (Q-001); the test organization lets
  GitHub-hosted runners run jobs for its private repositories (`create_ephemeral` makes the repository private).
- **Texts and the layout test.** `docs/forge-suite.md`: Actions becomes write (listing workflow runs; dispatching the
  steward test's train runs), a Workflows write row (pushing the steward test's workflow file), the "Not needed"
  sentence drops Workflows, and the opening paragraph says the steward test creates a second repository of its own and
  why. `test/test_forge_suite_layout.py` `TOKEN_PERMISSIONS` moves Actions to write and gains Workflows write, so
  `test_the_setup_note_names_the_credential` checks the new table. `docs/forLLMConsumption.md`'s forge-suite line names
  the merge steward beside the product wrapper. `.github/workflows/ci.yml` is unchanged: the `forge` job runs
  `python scripts/run_tests.py --workers 1 test/forge`, and `test/forge/pytest.ini` collects every `forge_*.py`.

### D13 — delivery in two parts

- **Part 1** (AC-1 to AC-4): D1 to D11 and their tests. It needs nothing from outside and is built and committed
  meanwhile; its PR may be opened for its CI verdict, but it is not merged before Q-001 is answered.
- **Part 2** (AC-5): D12 — the forge test, `docs/forge-suite.md`, the `TOKEN_PERMISSIONS` and UB-11 rows and the map
  line. It needs the test token's Actions write and Workflows write; until then it waits on a pushed branch with no PR.
- **Merging** (DL-009). Parts 1 and 2 merge together: once Q-001 is answered, part 2's commits go onto part 1's branch
  and that one PR merges, so the steward's new behaviour ships with its end-to-end check
  (`always-test-e2e.md`). Part 1 merges alone only if the operator answers Q-001 with "leave the token as it is"; AC-5
  then stays open on the issue.

### Files

| Path | Part | Change |
|---|---|---|
| `src/payload/scripts/merge_steward.py` | 1 | D1, D3 to D11 |
| `src/payload/scripts/framework_settings.py` | 1 | `_STEWARD_ROWS`: the D1 row; D8's two meaning texts |
| `src/payload/test/test_merge_steward.py` | 1 | the rows of the Testing Strategy; the new key in `TODAYS_STEWARD_DEFAULTS` |
| `src/payload/test/test_framework_settings.py` | 1 | the new key, last, in `TODAYS_STEWARD_DEFAULTS` |
| `clients/common/docs/delivery.md` | 1 | D11 |
| `docs/findings-ledger.md` | 1 | D11, through `memory_compile.py ledger add` |
| `test/forge/forge_merge_steward.py` (new) | 2 | D12 |
| `docs/forge-suite.md` | 2 | D12 |
| `test/test_forge_suite_layout.py` | 2 | `TOKEN_PERMISSIONS`; the UB-11 row |
| `docs/forLLMConsumption.md` | 2 | the forge-suite line |

### Decisions

| Id | Decision | Driver |
|---|---|---|
| D1 | Key `overlap_exempt_paths`, a string list matched part by part with `fnmatchcase` | AC-1.1; fnmatch and pathlib docs (D1) |
| D2 | The default leaves out `docs/forLLMConsumption.md` | `.gitattributes` gives it no union driver; `build` + `reject` turn a same-lines edit into a conflict return |
| D4 | The solo train is marked by a commit trailer, the moved-trunk pass by a comment mark | the stateless tick (module docstring); `TRAILER_RE`, `CULPRIT_MARK` precedent |
| D5 | One solo train per round, the earliest-queued eligible retried PR | AC-2.3; bounds the extra CI to one train beside the batch |
| D6 | A solo train waits while an ordinary batch is in flight and is judged after it | AC-2.6; a solo landing first would make the batch beside it abandon its base |
| D6 | A green solo train on a moved trunk ends the retry; the PR stays queued as one that never failed | AC-2.8; a fast-forward to it is impossible, and its pass shows it is not a deterministic culprit |
| D7 | A failed solo train drops the PR whatever its labels | AC-3.1 |
| D10 | New report lines use `Report.say`, not `logging` | the module's one reporting path; the print is pre-existing (DL-008) |
| D12 | The forge test owns a second repository and drives `Steward.tick` in process with `require_pr_ci` off | UB-11; `ROOT` of the product file; `module_problems`; no Checks API for fine-grained tokens |

## Testing Strategy

- **Unit, example-based** — `src/payload/test/test_merge_steward.py`, on its `World`: a real bare origin and CI clone,
  `FakeHost` for the tracker, `MarkingHost` too where a row reads comments back (`ON_BOTH_HOSTS`,
  `MADE_ON_BOTH_HOSTS`). `World` keeps `retry_culprit_once` false unless a row sets it.
- **Property-based** — Hypothesis (already a dev dependency in `pyproject.toml`; no dependency changes) over
  `overlap_exempt`, the one criterion that quantifies over an input domain (AC-1.1: paths and entries).
- **Settings** — `src/payload/test/test_framework_settings.py` and `test_merge_steward.py`
  `test_the_steward_defaults_are_the_schemas`, whose literal oracles gain the key, last.
- **Layout** — `test/test_forge_suite_layout.py`, default collection, no network (part 2): AC-5.3 and UB-11.
- **Forge, the end-to-end check** — `test/forge/forge_merge_steward.py` in the `forge` job of
  `.github/workflows/ci.yml` (part 2), never run locally against a forge; its verdict is that job's.

Test-side helpers in `test_merge_steward.py`: `World` gains a PR and a trunk push that commit several files,
`batches()` (batch id to index to branch), `solo_branch()` (the in-flight branch whose commit carries `Steward-Solo`)
and `set_train(branch, state)`; `trains()` and `set_trains()` keep their meaning while one batch is in flight.
`FakeHost.pr_remove_label` gains `_maybe_fail`, as `issue_comment` has. Two existing rows change their expectation,
both by this spec: `test_an_errored_train_lands_the_green_prefix_and_is_retried_once`, whose last phrase becomes the
errored solo reason (AC-3.2, D7), and the literal default oracles (AC-1.2).
`test_a_pr_dequeued_while_its_train_ran_is_not_landed` gains the hold-label case (UB-4). Every other existing row is
unchanged and guards a UB.

Local runs: `python scripts/run_tests.py src/payload/test/test_merge_steward.py
src/payload/test/test_framework_settings.py test/test_forge_suite_layout.py`.

## Correctness Properties

- **AC-1.1** — property: for paths drawn from safe segments, the path itself as entry matches; an entry with any part
  replaced by `*` matches; an entry of another part count never matches, even all `*`. Examples:
  `docs/archive/*.md` matches `docs/archive/2026-12.md`, not `docs/archive/incidents/a.md`, not
  `vendor/docs/archive/a.md`; `docs/findings-ledger.md` does not match `docs/Findings-Ledger.md`; `docs/?.md` matches
  `docs/a.md`, not `docs/ab.md`; `docs/[ab].md` matches `docs/b.md`, not `docs/c.md`; the case example runs also with
  `os.path.normcase` patched to `ntpath.normcase`.
- **AC-1.2** — example: `STEWARD_DEFAULTS` and `defaults_under` equal the literal, which holds the three paths and not
  the map.
- **AC-1.3, AC-4.3** — example: trunk with `.gitattributes` (`docs/findings-ledger.md merge=union`) and the ledger; PR 1
  changes `a.txt` and appends a row, PR 2 changes `b.txt` and appends another: one batch of two trains; both green, the
  trunk is train 2 and its ledger holds both rows.
- **AC-1.4** — example: PR 1 changes `a.txt` and appends a row; PR 2 changes only the ledger: it joins PR 1's batch.
- **AC-1.5** — example, parametrized: `""`, `/docs/x.md`, `docs/`, `docs//x.md`, `docs\x.md`, `docs/**/x.md` each
  raise `ConfigError` naming the key and the entry.
- **AC-1.6** — example: with `["docs/notes.md"]` (union-merged), PRs overlapping only on it share a batch while PRs
  overlapping only on the ledger are deferred; with `[]` the ledger overlap defers.
- **AC-2.1** — example: a red culprit keeps `queue`, gains `queue-retried`, and its comment holds "alone in its own
  train beside the next batch".
- **AC-2.2** — example: PRs 1, 2, 3 all red; after the tick, the batch's trains' `Steward-PRs` name 2 and 3 only, and
  one solo train names 1, its `Steward-Base` the trunk.
- **AC-2.3** — example: PRs 1 and 2 seeded with `queue-retried`, PR 3 plain: a solo train for 1, a batch of 3, no train
  holds 2, which keeps its labels; with PR 1 also on hold, the solo train is PR 2's and PR 1 keeps `queue` and
  `queue-retried`.
- **AC-2.4** — example: a retried PR with red PR CI is refused (`queue-failed`, both queue labels gone, issue
  returned); one with the hold label waits, no solo train; retried PR 2 with `Depends-on: #1`, PR 1 ordinary and queued
  earlier: PR 1's batch is built, PR 2 waits, no solo train; a retried PR whose file the trunk changed (`push_main`) is
  refused with `queue-conflict`, no solo train.
- **AC-2.5, UB-8** — example, parametrized over the solo train `success`, `failure` and `missing` (`ms.utcnow` patched
  past `dispatch_grace_minutes` and short of twice it, as `test_a_retry_rebuilt_in_the_same_second_is_a_new_batch`
  patches it), the batch pending: the trunk, the solo branch, `queue` and `queue-retried` stay, no `queue-failed`; for
  `missing`, the host's calls hold `("ci", <solo branch>)` a second time; and `wait_landed` dispatches no tick for the
  solo PR meanwhile (`landing_grace_minutes` 0, `eval_seconds=0`, as the `wait_landed` rows set them); with both finished and no tick since, `wait_landed` dispatches one tick.
- **AC-2.6, AC-2.8, AC-4.2** — example: PRs 1, 2 red; batch of 2 and solo of 1 both green: the trunk is the batch's
  train; PR 1 keeps `queue`, loses `queue-retried`, carries one solo-passed comment, and the same tick plans it into an
  ordinary batch at train 1; green, it lands.
- **AC-2.7, AC-4.2** — example: one PR red then solo green: the trunk is the solo train; landed comment; `queue` and
  `queue-retried` gone; issue 101 holds the landing line and `awaiting-verification`.
- **AC-2.8, UB-5** — example (the trunk moved by `push_main`, only the solo train in flight): `pr_remove_label` fails
  once during the moved-trunk pass: the tick raises; the next tick leaves one solo-passed comment, no `queue-retried`,
  no solo branch.
- **AC-3.1** — example, `retry_culprit_once` true, parametrized over the solo train `failure` and `cancelled`, with the
  trunk moved by `push_main` while the solo train ran and `queue-retried` removed by hand: the PR is dropped all the
  same (`queue-failed`, neither queue label), its comment carrying the red or the errored solo reason.
- **AC-3.2, AC-2.6, AC-4.1** — example on both hosts: PRs 1, 2, 3 red; then batch green and solo red, parametrized over
  the solo train `failure` and `cancelled`: the trunk is the batch's last train; PR 1 has `queue-failed`, neither queue
  label, a comment naming its solo retry (the red solo reason, or for `cancelled` the errored one), the solo train's
  run link `https://ci/<solo branch>` and the culprit mark; issue 101 has `needs-rework`, no `in-progress`, no assignee,
  and the comment "merge-steward: PR #1 left the queue — …" naming the solo retry and that link.
- **AC-3.2 (not run)** — `test_an_errored_train_lands_the_green_prefix_and_is_retried_once`: cancelled, then solo
  cancelled: the errored solo reason.
- **AC-5.1, AC-5.2** — forge: D12's three ticks and their asserts. **AC-5.3** — layout: `TOKEN_PERMISSIONS`.
- **UB-1** — `test_a_red_train_drops_only_its_culprit`, `test_a_red_first_train_lands_nothing`.
- **UB-2** — `test_the_landed_commit_is_exactly_the_tested_train`, `test_a_moved_trunk_lands_nothing_and_rebuilds`.
- **UB-3** — `test_overlapping_footprints_go_to_separate_batches`.
- **UB-4** — the conflict, ineligible, head-moved, dequeued, closing-keyword and dependency rows, and
  `test_a_pr_dequeued_while_its_train_ran_is_not_landed` parametrized with `do-not-merge` added instead of `queue`
  removed.
- **UB-5** — `test_an_interrupted_landing_is_completed_by_the_next_tick`,
  `test_an_interrupted_culprit_judgement_writes_one_culprit_comment`.
- **UB-5 (solo)** — one PR red, then solo green with `issue_comment` failing once: the trunk is the solo train; the next
  tick leaves one landing line on issue 101 and on the PR, `awaiting-verification`, no solo-passed comment, no solo
  branch.
- **UB-6** — the settings rows; schema order unchanged before the new last key.
- **UB-7** — `test_serial_mode_tests_one_pr_at_a_time`. **UB-8** — the `wait_landed` rows. **UB-9** — the
  `MarkingHost` rows.
- **UB-10** — the existing rows of those commands, a `status --json` row listing a batch and a solo train in flight,
  and a `dequeue` row (`queue` gone, the comment).
- **UB-11** — `forge_ci_security.py` `test_no_workflow_has_run`, unchanged, and a `test/test_forge_suite_layout.py`
  row that reads `forge_merge_steward.py` with `ast` (`parameter_names`): the module creates its own repository with
  `provision`, and no function of it takes the session fixture `ephemeral_repository`.

## Security Considerations

- **The setting is trusted configuration.** The tick runs the default branch's copy of the steward and its settings
  (`templates/ci/github-merge-steward.yml.template` checks out the default branch, and the GitLab `merge-steward` job
  (`templates/ci/gitlab-delivery.gitlab-ci.yml.template`) runs only on the default branch), so a PR cannot widen the
  exempt set for its own batch. An exemption changes only which PRs share a batch: every landing is still the exact
  commit a green train tested (UB-2).
- **External input.** PR paths are data compared with `fnmatchcase`; no pattern comes from a PR, nothing runs a shell.
  The steward reads PR comments for its marks (`CULPRIT_MARK`, `SOLO_PASSED_MARK`) and, as today, does not check who
  wrote them. A forged mark can stop a judgement's records from being written. It can never land a commit, because
  only a green train lands (UB-2).
- **The forge test's token.** Read from the clone's credential file into the `GitHubAPI` header; never logged, and
  `HostError` texts carry the URL and the answer, not the headers. git authenticates through the suite's per-command
  helper. The token gains Actions write and Workflows write, on the test organization only (a fine-grained token whose
  resource owner is `bestehorn-sff-test`). The test's workflow reads contents only and gets no secret.

## Operability

- **Rollout.** A product change: it reaches a project with a release and its update (`prompts/update.txt`).
- **Logs.** D10's `Report.say` lines in the merge-steward run's log.
- **Turning it off.** `delivery.steward.overlap_exempt_paths: []` restores today's overlap test; with
  `retry_culprit_once: false` a red culprit leaves the queue at once and only a train that could not run gets a solo
  retry. A downgrade mid-flight is safe (D8) only when the same change removes `delivery.steward.overlap_exempt_paths`
  from `config/framework.json`: the previous release refuses the key as unknown (exit 2), and its steward then lands
  nothing, the PR that would remove the key included.
- **CI cost.** At most one extra train per round, the solo train beside the batch; with `parallel_trains` false that is
  two runs in flight instead of one, which a project's CI concurrency queues.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | `overlap_exempt` | `test_exempt_patterns_match_part_by_part`, `test_an_exempt_pattern_matches_paths_of_its_shape` (Hypothesis) |
| AC-1.2 | `_STEWARD_ROWS` | `test_the_steward_defaults_are_the_schemas`; `test_framework_settings.py` default rows |
| AC-1.3 | `Steward.plan` | `test_an_append_only_file_is_not_overlap` |
| AC-1.4 | `Steward.plan` | `test_a_pr_changing_only_exempt_files_joins_the_batch` |
| AC-1.5 | `_refuse_steward_shapes` | `test_a_refused_exempt_entry_is_a_configuration_error` |
| AC-1.6 | `Steward.plan` | `test_the_exempt_set_is_the_configured_one` |
| AC-2.1 | `after_red_train` | `test_a_failed_pr_is_retried_alone_beside_the_next_batch` |
| AC-2.2 | `Steward.plan`, `Steward.build` | `test_a_failed_pr_is_retried_alone_beside_the_next_batch` |
| AC-2.3 | `Steward.plan` | `test_one_solo_retry_per_round` |
| AC-2.4 | `Steward.plan` | `test_a_retried_pr_must_be_eligible_for_its_solo_train` |
| AC-2.5 | `Steward.finish`, `_landing_due` | `test_a_solo_train_waits_for_the_batch_beside_it`, `test_wait_landed_does_not_nudge_for_a_waiting_solo_train` |
| AC-2.6 | `Steward.finish` | `test_a_deterministic_culprit_leaves_the_queue_while_the_batch_lands` |
| AC-2.7 | `Steward.finish`, `land` | `test_a_flaky_culprit_lands_from_its_solo_train` |
| AC-2.8 | `_end_retry` | `test_a_flaky_culprit_beside_a_landing_batch_rejoins_the_queue`, `test_an_interrupted_solo_pass_comments_once` |
| AC-3.1 | `after_red_train` | `test_a_failed_solo_retry_drops_the_pr_whatever_its_labels`, the deterministic-culprit row |
| AC-3.2 | `after_red_train`, `_return_issue` | the deterministic-culprit row (both hosts); `test_an_errored_train_lands_the_green_prefix_and_is_retried_once` |
| AC-4.1 | suite | the deterministic-culprit row |
| AC-4.2 | suite | the two flaky-culprit rows |
| AC-4.3 | suite | `test_an_append_only_file_is_not_overlap` |
| AC-5.1 | `forge_merge_steward.py` | `test_a_batch_lands_past_a_failing_pr` |
| AC-5.2 | `forge` job | `test_the_forge_job_runs_beside_verify`, `test_the_forge_path_collects_every_forge_test` |
| AC-5.3 | `docs/forge-suite.md` | `test_the_setup_note_names_the_credential` |
| UB-1 to UB-11 | as listed | Correctness Properties |

## Residuals

- Not in this ask: a GitLab forge test of the steward and forge tests of the delivery CI templates (the promoted row
  'forge S4 scope' names them); stacked batches (#102); a bound on a flaky PR that passed its solo retry on a moved
  trunk (D6), is ordinary again and can head a later batch and fail it once more.
- The open ledger row 'merge_steward after_red_train' holds for the solo drop, which reuses that code unchanged.
- The module's `print`-based reporting (`Report.say`) against `coding-standards.md` rule 3: findings-ledger row
  'merge_steward reporting' (DL-008).
- The steward trusts a comment mark from any commenter (`pr_comment_texts`), so a forged culprit mark keeps a failing
  PR on its solo retry. Reading marks only from the steward's own comments is not in this ask.
- The forge test runs its train CI in a private repository of the test organization, so it needs that organization's
  GitHub-hosted Actions usage for private repositories (an operator-side setting, noted on Q-001).
