# Design — issue #93: one framework-update issue per release across machines

Tier: M (DL-001). Requirements: `requirements.md`. Decisions: `decisions/decision-log.md` (DL-001 to DL-021). The
decided design is `docs/reports/framework-self-update-coordination-2026-12-20.md` sections 2.3, 3, 5, 6, 7 and 9; this
design does not reopen it.

## User Prompts

The run that took this issue started from the operator's message (verbatim, `prompts.md`):

> /auto-work

The issue's prompt (verbatim, from #93):

> Use the issue intake agent to file the issues for the update mechanism

The issue's ask (verbatim):

> When a machine's check reports "available `<tag>`", N machines sharing only a forge must end with ONE open issue
> `Framework update to <tag>` and ONE worker holding the branch `framework-update-<tag>`. Every step is a
> deterministic script step, on GitHub and GitLab alike.

## Overview

```
check exits 10 ──> file: trunk ─> list ─┬─ open, tag >= <tag> ─────────────> record in-progress (found)
                                        ├─ open, older tag, no update PR ──> retitle ─> record (retargeted)
                                        ├─ open, older tag, update PR ─────> record older tag (waiting)
                                        ├─ none open, closed for <tag> ────> record held skipped
                                        └─ none ─> labels ─> create ─> list ─> close own duplicate ─> record
SELECT ──> take N: mode, issue, waiting, lowest, claim check, branch read, hold, claim ─> push | takeover ─> record
prompts/update.txt merge ──> hold-check ─> merge only on 0 or off
setup ──> labels
```

The issue is the record and the place the operator is asked; the branch `framework-update-<tag>` is the lock, created
by a push whose lease demands the ref be absent (report section 2.3). Every step reaches the forge through the wrapper
beside the script and git, and writes the check's result file under its lock.

## Design

### D1 — The filing gate and its texts (AC-1.6, UB-1, UB-2, UB-6)

- `src/hooks/gate_filing.py`: `ORIGIN_RE` gains `framework-release` as a fifth alternative; the module docstring's
  `Origin:` line and the block message's `Origin:` line list it. `SUBJECT_RE`, `RATIONALE_RE`, `SPAWNED_RE`,
  `SPAWNED_FROM_RE` and every other decision are unchanged, so a body lacking a line is still refused (UB-1) and the
  rationale vocabulary stays the four values (UB-2).
- The update issue's body carries `Subject: process` (a framework update changes the project's toolchain, not what a
  user of the delivered system experiences) and `Filing-rationale: HUMAN-REQUEST — update.mode <mode> files one issue
  per framework release`: the operator's chosen mode is the request (DL-007).
- `clients/claude/rules/issue-filing-discipline.md` "Filing mechanics": the fenced `Origin:` line adds
  `| framework-release`, and the values paragraph adds "`framework-release` — the update issue
  `scripts/framework_update_issue.py` files for a framework release; nothing else writes it". The Kiro twin, the
  provenance block of `issue-filing-discipline.md` in `prompts/setup-kiro.txt`, adds `| framework-release` to its
  indented `Origin:` line and, after the block, the sentence "`framework-release` is the update issue
  `scripts/framework_update_issue.py` files for a framework release; nothing else writes it."
- `clients/claude/docs/issue-draft-template.md` and the template inside `clients/kiro/agents/issue-intake-agent.json`
  list the value on their `Origin:` line, marked as the update steps' own and never drafted (UB-6).
- The script's create call runs in a subprocess the PreToolUse gate never sees (the gate's declared residual "create
  calls through an interpreter"), so the gate's acceptance is proved on the body itself: a gate test runs a
  `create-issue --body-file` command whose file holds the body D5 renders, written into the test as text: the hooks
  suite is installed into `.claude/hooks/tests/` and `.kiro/hooks-bin/tests/`, where `src/payload/` does not exist.

### D2 — The script (every requirement)

`src/payload/scripts/framework_update_issue.py`, installed as `scripts/framework_update_issue.py` beside the check,
`framework_settings.py`, `suite_semaphore.py` and the wrappers. Standard library only, Python 3.9+, absolute imports
of `framework_update_check`, `framework_settings` and `suite_semaphore` after putting its own directory on `sys.path`
as the check does; logging to standard error, never `print` for diagnostics; named parameters; JSON members through
constants; `pathlib.Path` (DL-004).

```
python scripts/framework_update_issue.py file
python scripts/framework_update_issue.py take <N> --run-id <run id> [--host <host>]
python scripts/framework_update_issue.py hold-check
python scripts/framework_update_issue.py labels
```

Every step runs from the project root. Exit statuses (constants; the docstring states them, AC-8.3):

| Status | Constant | Meaning |
|---|---|---|
| 0 | `EXIT_DONE` | `file`: recorded the update issue, or no `available` record; `take`: taken; `hold-check`: no hold; `labels`: the three labels exist |
| 1 | `EXIT_ERROR` | a wrapper call, a git command, the settings or the record write failed; details on standard error |
| 2 | `EXIT_USAGE` | usage (argparse) |
| 11 | `EXIT_HELD` | `file`: the tag is skipped; `take`, `hold-check`: a hold label is on an open issue |
| 12 | `EXIT_BUSY` | `file`, `take`: another holder has the lock file: nothing done |
| 13 | `EXIT_OFF` | `update.mode` at the trunk is `off`: no forge call, no record |
| 14 | `EXIT_NOT_CONFIGURED` | no wrapper beside the script, or `update.source_url` empty when `file` needs it |
| 15 | `EXIT_LANDED` | `file`: the trunk already carries the tag |
| 16 | `EXIT_NOT_TAKEN` | `take`: a live claim, a refused claim, a refused push (claim released), not an open update issue, or a lower-numbered open update issue of its tag |
| 17 | `EXIT_WAITING` | `take`: the issue carries `framework-update-awaiting-approval` |

11 to 14 mirror the check's own meanings of those statuses. Output: one line on standard output, of the forms
`nothing to file`, `in-progress <tag>: issue #<N> (found|created|reconciled|retargeted|waiting for its PR)`,
`held <tag>: skipped|hold`, `landed <tag> on the trunk`, `taken #<N>: framework-update-<tag> at <sha>`,
`taken over #<N>: ...`, `not taken #<N>: <reason>`, `waiting #<N>: framework-update-awaiting-approval`, `no hold`,
`held: issue #<H> carries framework-update-hold`, `labels present`,
`busy: another update step of this clone is running`, `off: update.mode is off at the trunk; nothing done` and
`not configured: <what is missing>`, the last three in the style of the check's `LINE_BUSY`, `LINE_OFF` and
`LINE_NOT_CONFIGURED`; an error prints nothing there.

The classes, whose names show the hierarchy:

- `UpdateIssueError(Exception)` (`message`, `details=None`), with `ForgeCallError`, `GitStepError` and
  `RecordError` under it; `main` maps each to `EXIT_ERROR`.
- `UpdateIssue` (dataclass): `number`, `tag`, `state`, `labels`; built only from a list entry whose title matches
  `TITLE_RE` (`^Framework update to (?P<tag>\S+)$`) with a tag `release_tag_key` accepts.
- `UpdateForge` (abstract), with `GitHubUpdateForge` and `GitLabUpdateForge`: one method per forge operation of the
  table below, each returning parsed JSON or a status, each raising `ForgeCallError` on an unexpected exit.
- `WrapperRunner`: runs `[sys.executable, <test marker option when this interpreter has it>, <wrapper>, *argv]` with
  the project root as the working directory, standard input closed, both streams captured and a bounded timeout
  (a named constant). The test marker `-X sff_test_marker` is forwarded when `sys._xoptions` holds it, so the forge
  suites' guard holds in every wrapper the script starts.
- `GitRunner`: `git` with a fixed argv and no shell, the remote one element of it, with
  `env=framework_settings.isolated_git_env()` as the check's git calls pass it (`listing_env()` for D5's calls on
  `update.source_url`), standard input closed, both streams to files and `framework_settings.GIT_TIMEOUT_SECONDS` as
  its timeout, as `framework_update_check._run_listing` runs; a timeout raises `GitStepError`.

The wrapper is the one beside the script: `delivery.host` `github` names `github_wrapper.py`, `gitlab` names
`gitlab_wrapper.py`; with no `delivery.host`, the first of `gitlab_wrapper.py` and `github_wrapper.py` that exists,
the rule of `hooklib.project_wrapper`. None → `EXIT_NOT_CONFIGURED`.

| Operation | GitHub argv | GitLab argv |
|---|---|---|
| list issues of a label | `issue list --state open\|closed --labels <label>` | `issue list --state opened\|closed --labels <label>` |
| read issue N | `get-issue N` | `issue show N` |
| create | `create-issue --title T --body-file F --labels L` | `issue create --title T --description B --labels L` |
| comment | `comment-issue N --body B` | `issue comment N --body B` |
| close | `update-issue N --state closed` | `issue close N` |
| retitle and rewrite | `update-issue N --title T --body-file F` | `call plan#update-an-issue` with `issue_iid`, `title`, `description` |
| add a label | `label-add N --labels L` | `issue label-add N --labels L` |
| open update PRs | `list-prs --head framework-update-<tag>` | `mr list --source-branch framework-update-<tag>` |
| create a label | `label create --name --color --description` | `label create --name --color --description` |
| claim check | `claim-check N` (exit 3: no live claim) | `issue claim-check N` (exit 3) |
| claim | `start-issue N --run-id R [--host H]` | `issue start N --run-id R [--host H]` |
| release | `release-issue N --run-id R [--host H]` | `issue release N --run-id R [--host H]` |

The script never sends a whole-set label write (`update-issue --labels`): labels change only through `label-add`.
GitLab's update record `plan#update-an-issue` is the one its `issue close` already sends; `call` sends it with no
labels member. A body file is written in a `tempfile.TemporaryDirectory`, the scoped temp directory.

### D3 — The result file, the lock and the check's helpers (AC-8.1, AC-8.2, UB-3)

The script reads and writes the check's files in `framework_update_check.common_git_dir(root=...)`:
`RESULT_FILENAME` and `LOCK_FILENAME`. `file` and `take`, the steps that write a record, open the lock file and make
ONE non-blocking attempt, `suite_semaphore.try_lock(fd=...)`; a busy lock exits `EXIT_BUSY` having done nothing, as
the check does. The step holds the lock for its whole run, forge calls included, so two workers of one clone never
file or take at once (DL-004), and releases it with `suite_semaphore.unlock` before it exits. `hold-check` and
`labels` write no record and take no lock (AC-8.2).

Records are the check's shapes, written with `framework_settings.write_atomically(path=..., data=..., name=...)`
while the lock is held:

| Outcome | Record |
|---|---|
| found, created, reconciled, retargeted, waiting on an update PR, taken | `{state: in-progress, tag, issue, waiting_for_approval}` (`IN_PROGRESS_MEMBERS`) |
| skipped | `{state: held, tag, reason: skipped}` (`UPDATE_STEPS_HELD_MEMBERS`) |
| hold at `take` | `{state: held, tag, reason: hold}` |
| landed, off, busy, not taken, waiting at `take`, error | no write |

The record's `tag` is the tag of the issue it names (DL-009): the found issue's own tag, the target after a create or
a retarget, the older tag while its update PR is open. The check keeps such a record while the newest tag is that tag
and newer than the working tree's installed tag (`docs/framework-update-check.md` "Writers"), so a newer release
makes the check list again and `file` run again; a record naming the target while an older update PR is open would be
kept for ever and the newer issue never filed.

The check gives public names, with unchanged behaviour, to the helpers this script reuses, so nothing is copied
(DL-012): `open_lock` (today `_open_lock`), `record_bytes` (`_record_bytes`), `listing_env` (`_listing_env`, the
credential-free environment), `url_refusals` (the URL rules of `_refusals`, which calls it), `release_tags` (the
release tags of a listing, whose greatest `newest_tag` returns) and `marker_text_tag` (the third-field rule of
`_marker_tag`, applied to a marker's text). Its command, exit statuses, output and files are unchanged (UB-3).

### D4 — `file`: look, retarget, wait, skip, create, reconcile (AC-1.2 to AC-1.5, AC-1.7, AC-2, AC-5.2 to AC-5.4, AC-6)

1. Take the lock (D3). Read the result file with `framework_update_check.read_record`; unless its state is
   `available`, print `nothing to file` and exit 0 (AC-1.2). `<tag>` is its `tag`.
2. Read `delivery.*` from the working tree, `git fetch --no-auto-gc <remote> <trunk>`, then read `update.mode` at the
   trunk (`framework_settings.read_settings(..., trunk=True)`). `off` → `EXIT_OFF` (AC-6.3).
3. The trunk's installed tag: `git show <trunk ref>:.claude/FRAMEWORK_COMMIT` and the `.kiro` marker, each through
   `marker_text_tag`, the greater kept; a marker absent at the trunk counts as none. When it is `<tag>` or newer →
   `EXIT_LANDED`, no forge call, no record (AC-1.3): a checkout behind its trunk (#92) is not a new release.
4. List the open update issues (`framework-update`, open, every page). Among those whose tag is `<tag>` or newer, the
   lowest number is recorded with its own tag → `EXIT_DONE` (AC-1.4).
5. Else, when open update issues of older tags exist, take the lowest-numbered one, O, of tag `<old>`. List the open
   update PRs of `framework-update-<old>`:
   - none → in `ask` mode first add `framework-update-awaiting-approval` (AC-6.1), then retitle O to
     `Framework update to <tag>` and rewrite its body with D5's body for `<tag>`; record O with `<tag>` (AC-5.2). A
     failure after the label leaves the older release waiting again, never the newer one unlabelled;
   - one or more → no forge write; record O with `<old>` (AC-5.3). When it lands and closes, the check's next listing
     answers `available <tag>` again and step 6 or 7 follows.
6. Else list the closed update issues. One titled for `<tag>` → record `held` `skipped` → `EXIT_HELD` (AC-5.4). Any
   closed update issue for `<tag>` counts: a duplicate closed by reconcile always had an open survivor (step 4 stops
   first), and a completed update is on the trunk (step 3 stops first), so what remains is a "won't do" on either
   forge, which has no close reason on GitLab (DL-008).
7. Else create: ensure the labels (D8), render D5's body, create `Framework update to <tag>` labelled
   `framework-update`, plus `framework-update-awaiting-approval` in `ask` mode (AC-1.5, AC-1.7, AC-6.1). The number the
   create printed is this run's own, M (DL-002).
8. Reconcile: list the open update issues again, every `RECONCILE_PAUSE_SECONDS` until the list shows M or
   `RECONCILE_DEADLINE_SECONDS` pass (then read M and fail naming its state and labels, DL-024), and keep those for
   `<tag>`. When M is the lowest, record M. Otherwise comment `Duplicate of #<lowest>` on M, close M, and record the
   lowest (AC-2.1). Only M is ever closed (AC-2.2).

`waiting_for_approval` is whether the recorded issue carries the waiting label: read from the list for an issue found
or waited on (AC-6.2), and after the write for one this run created or retargeted (AC-6.1), so an issue retargeted in
`auto` that still carries the label from an earlier `ask` records `true`.

Why one survivor (the oracle of AC-2.1): forge numbers grow with creation, and every machine reconciles on a list that
shows its own issue. GitLab's list shows a created issue at once; github.com's left it out for a while (CI run
51536975747, DL-024), and AC-10.2 proves on each forge that a created issue is listed within the bounded re-list. The
lowest issue L was created before every other M, so a list that shows M shows L: every other machine closes its own,
and L's creator sees no lower one and keeps it.

### D5 — The body and the notes of the releases crossed (AC-1.5)

The releases crossed are named by a listing of `update.source_url` with the check's own command form
(`LISTING_OPTIONS`, `LISTING_PATTERN`) under `listing_env()`, after `url_refusals` passes; `release_tags` gives the
names, and those newer than the trunk's installed tag and not newer than `<tag>` are kept, in tag order.

Their notes are their tag messages: the framework's releases are annotated tags whose message states the release
(`git for-each-ref` over this repository's `refs/tags`). In a `tempfile.TemporaryDirectory`, `git init --bare`, then
one `git -c credential.helper= -c core.askPass= fetch --no-auto-gc --depth=1 --no-tags <url>
refs/tags/<t>:refs/tags/<t> ...` (the `-c` options of `LISTING_OPTIONS`) for the crossed tags under `listing_env()`,
then `git for-each-ref --format=<name, NUL, %(contents)> refs/tags`; the directory is deleted. git documents
`--depth` as "Limit fetching to the specified number of commits from the tip of each remote branch history" and
`--no-tags` as disabling "automatic tag following" (git-scm.com/docs/git-fetch), and `contents` as "The message in a
commit or a tag object" (git-scm.com/docs/git-for-each-ref). No credential is used; a failure raises `GitStepError`,
nothing is created, and the next `file` (the check still answers `available`) tries again (DL-010).

The body, rendered by one function from the mode, the tags and the messages:

```
Origin: framework-release
Subject: process
Filing-rationale: HUMAN-REQUEST — update.mode <mode> files one issue per framework release

## Ask

Apply framework release <tag> to this project, on the branch framework-update-<tag>. The trunk has <installed>.

## Releases crossed

### <t1>

<fence>
<message of t1>
<fence>

### <tag>

<fence>
<message of tag>
<fence>
```

Each message is set inside a fenced code block, `<fence>` a line of backticks longer than the longest backtick run in
the message and at least three, so no line of the message closes it: "The closing code fence must be at least as long
as the opening fence", and "The content of a code fence is treated as literal text, not parsed as inlines"
(spec.commonmark.org/0.31.2, section 4.5). GitLab extracts quick actions only from paragraphs, which "ensures they are
not in HTML blocks, quote blocks, or code blocks" (gitlab.com/gitlab-org/gitlab `lib/gitlab/quick_actions/extractor.rb`
`perform_regex`, DL-021).

### D6 — `take` (AC-3, AC-4.1, AC-3.6, AC-6.3)

1. Take the lock (D3). Read `delivery.*`, fetch the trunk, read `update.mode` at the trunk; `off` → `EXIT_OFF`.
2. Read issue N. Not open, not labelled `framework-update`, or a title `TITLE_RE` rejects → `EXIT_NOT_TAKEN`.
   `<tag>` is its title's tag. It carries `framework-update-awaiting-approval` → `EXIT_WAITING` (AC-3.6). List the open
   update issues; a lower-numbered one of `<tag>` → `EXIT_NOT_TAKEN`: only AC-2.1's survivor is ever taken (AC-3.6).
3. Claim check of N. Exit 0 (a live claim) → `EXIT_NOT_TAKEN`, nothing written (AC-3.2); any exit other than 0 and 3
   → `ForgeCallError`.
4. Read the branch: `git ls-remote --exit-code <remote> refs/heads/framework-update-<tag>` — exit 2 when absent ("Exit
   with status "2" when no matching refs are found", git-scm.com/docs/git-ls-remote), else its tip X, then
   `git fetch --no-auto-gc <remote> refs/heads/framework-update-<tag>` so X is in the clone for step 7's ancestry test.
5. The hold, immediately before the claim: list the open issues labelled `framework-update-hold`; any → record `held`
   `hold` with `<tag>` → `EXIT_HELD` (AC-4.1).
6. Claim N with the forge's claim verb, `--run-id` and `--host` passed through. Non-zero → `EXIT_NOT_TAKEN`, nothing
   pushed (AC-3.2). Claims are exclusive across hosts: the claim label `sff-claim-<N>` is created once
   (`github_api/commands/claim.py` docstring, issue #101).
7. Push, with the trunk tip T:
   - X absent → `git push --porcelain --force-with-lease=refs/heads/framework-update-<tag>: <remote>
     T:refs/heads/framework-update-<tag>` (AC-3.1). git: "If <expect> is the empty string, then the named ref must not
     already exist" (git-scm.com/docs/git-push).
   - X present → the takeover (AC-3.4, DL-015): step 3 showed no live claim and step 6 holds the only one, so X is a
     dead holder's branch. Push T when `git merge-base --is-ancestor X T` exits 0, X itself when it exits 1; any other
     exit is `GitStepError` ("Errors are signaled by a non-zero status that is not 1", git-scm.com/docs/git-merge-base).
     The push carries `--force-with-lease=refs/heads/framework-update-<tag>:<X>`: a fast-forward on top of X, or X
     kept, refused when the branch moved since step 4. git: the lease "will protect <refname> (alone), if it is going to
     be updated, by requiring its current value to be the same as the specified value <expect>"
     (git-scm.com/docs/git-push).
8. Accepted (exit 0 with the ref's porcelain flag `*` on the create push, ` ` or `=` on the takeover) → record
   `in-progress` with N, `<tag>`, `waiting_for_approval: false` → `EXIT_DONE`, the line naming the branch and its tip
   (AC-3.5). Refused (non-zero exit, a porcelain line flagged `!` for the ref) or failed → release N with the release
   verb and the same `--run-id`/`--host` → `EXIT_NOT_TAKEN` (AC-3.3); a create push answered `=` found the branch
   already at T and counts as refused: git checks a lease only on a ref that "is going to be updated", and `=` is "a
   ref that was up to date and did not need pushing" (git-scm.com/docs/git-push). A failed release is `EXIT_ERROR`,
   the claim then released by the run's close-out like any other.

Every push carries a lease; the script never force-pushes. After a successful `take` the worker keeps the claim and
the branch; applying the release is #95's update run (DL-006).

### D7 — `hold-check` and the merge (AC-4.2)

`hold-check` takes no lock (it writes no record; the merge step's record is #95's), reads the mode (`off` →
`EXIT_OFF`), lists the open issues labelled `framework-update-hold` and exits `EXIT_HELD` when there is one, else
`EXIT_DONE`. `prompts/update.txt` step 8, the one merge of an update today, gains one sentence before its merge:
"Where `scripts/framework_update_issue.py` exists, run `python scripts/framework_update_issue.py hold-check` first;
merge only when it exits 0 or 13; on any other status do not merge and report the status: an open issue labelled
`framework-update-hold` holds every update." Its `enqueue-pr` path under the steward is the merge too, so the sentence
precedes both (DL-011).

### D8 — The labels and `labels` (AC-1.7, AC-9.1, DL-003, DL-005)

Constants: `LABEL_UPDATE = "framework-update"`, `LABEL_HOLD = "framework-update-hold"`,
`LABEL_AWAITING_APPROVAL = "framework-update-awaiting-approval"`, each with a fixed colour (six hexadecimal digits;
GitHub takes them "without the leading `#`", docs.github.com/en/rest/issues/labels#create-a-label; GitLab "in 6-digit
hex notation with leading '#' sign", docs.gitlab.com/api/labels) and a one-line description; `GitLabUpdateForge` sends
`#<digits>`, `GitHubUpdateForge` the digits alone. `labels` (and step 7 of D4 before a create) runs `label create`
for each; the verb's own idempotency (D9) makes an existing label success, so no list is read first. `labels` exits
`EXIT_DONE` when all three exist afterwards, `EXIT_ERROR` otherwise.

### D9 — The wrapper verbs (AC-7, UB-5)

The verbs and their spellings are DL-014. GitHub, each a module of `src/payload/scripts/github_api/commands/`
(CLAUDE.md "This project"):

- `issue list` in the nested `issue` group, added by a private module `_issue_list.py` (`add_list_verb`) that
  `claim.register` calls beside `_issue_search.add_search_verb`, the precedent of `issue search`. It sends
  `issues/list-for-repo` with `state`, `labels` and `per_page` `GITHUB_MAX_PER_PAGE`, follows `link` to the last page,
  leaves out entries with `pull_request` ("GitHub's REST API considers every pull request an issue",
  docs.github.com/en/rest/issues/issues#list-repository-issues), and prints one indented JSON list.
- `list-prs` in `list_prs.py`: `pulls/list` with `head` `<owner>:<branch>` (the origin's owner, as the handler
  receives it), `state` and paging; GitHub: `head` filters "by head user or head organization and branch name in the
  format of `user:ref-name`", `state` is `open`, `closed` or `all` (docs.github.com/en/rest/pulls/pulls#list-pull-
  requests). Prints one JSON list.
- `label create` in `label.py` (a `label` group, the spelling GitLab already has): `issues/create-label` with `name`,
  `color`, `description`; on an error answer it reads `issues/get-label`: present → exit 0 printing the label, absent
  → the create's error (exit 1). GitHub answers "422 Validation failed" for a taken name (same page as D8), the case
  `claim._names_taken` reads.

GitLab:

- `mr list` in `gitlab_api/commands/mr.py`: `ai-coding#list-project-merge-requests` with `source_branch` ("Returns
  merge requests with the given source branch") and `state` (`opened`, `closed`, `locked`, `merged` or `all`, the API
  default `all`, docs.gitlab.com/api/merge_requests), the verb's default `opened`, every page, one JSON list.
- `label create` in `label.py`: unchanged for an absent label; on an error answer it reads
  `plan#retrieve-a-project-label`: present → exit 0 printing it, absent → the error. The docs state no status for an
  existing name (docs.gitlab.com/api/labels), so the read-back decides, as the claim label's acquire does in
  `gitlab_api/commands/issue.py`.

Every new verb passes the entry script's test-marker guard like every other subcommand, and each entry script's usage
block names its new verbs. `list-issues`, its line output and the fork parity test
(`test/test_github_wrapper_fork_parity.py`) are untouched: the new verbs are new subcommands, not new options of a
fork verb.

### D10 — The callers and `SELECT` (AC-1.1, AC-5.1, UB-3, UB-4)

The six caller sections that run the check (Remote Sync 1c in `clients/claude/agents/issue-work-orchestrator.md` and
`clients/kiro/agents/issue-work-orchestrator.md`; step 2 of `clients/claude/commands/continue-work.md` and
`clients/kiro/prompts/continue-work.md`; step 3 of `clients/claude/commands/close-session.md` and
`clients/kiro/prompts/close-session.md`) keep their sentences and add one after them: "When it exits 10, run
`python scripts/framework_update_issue.py file` once from the project root; it files or finds the release's update
issue, and the step continues whatever that exits too."

`SELECT` of both orchestrators gains, before step 0 "Returned work first", a step: **The framework update first.** The
lowest-numbered open issue labelled `framework-update` of its tag, when it is without
`framework-update-awaiting-approval` and with no live claim (`claim-check` exits 3), is selected before every other
issue (decision 6: "first in the ranking, nothing interrupted", DL-013). The run takes its local lock
`.locks/issue-<N>.lock` as step 3 does, and its claim is
`python scripts/framework_update_issue.py take <N> --run-id <run id>` in place of step 4's claim verb. Exit 0: the run
holds the issue and `framework-update-<N's tag>`, keeps the claim and the local lock until its close-out
(`/close-session` step 6 releases both), and goes on to select its next issue, because the update run is #95's
(DL-006). Exit 1 keeps the local lock too, since exit 1 includes a failed release with the claim still held (D6
step 8) and close-out releases the claims its lock records name, and the run goes on to select its next issue; every
other exit releases the local lock as step 4 does when the claim verb exits non-zero, and goes on without it (DL-017).
Whatever `take` exits, and whether or not this step selects it, steps 1 to 4 never claim an issue labelled
`framework-update`. The step applies only where a worker selects, so nothing in flight is interrupted; every other
issue ranks as today (UB-4).

### D11 — Install, update and docs (AC-9, AC-4.2)

- `prompts/setup-claude.txt`: the Part 5.3 copy step copies `framework_update_issue.py` with the check and, once a
  real token is pasted, runs `python scripts/framework_update_issue.py labels`; the Part 11 item for the update check
  names the script; the shipped-Python list names it; the required wrapper subcommands name `issue list`, `list-prs`
  and `label create` (GitHub) and `mr list` (GitLab).
- `prompts/setup-kiro.txt`: the same in Part 6.2, PART 13's update-check item, its shipped-Python list and its
  subcommand list.
- `prompts/update.txt`: step 8's sentence (D7). Its asset copy carries the new script as any new asset.
- `docs/framework-update-check.md` "Writers" and the check's docstring "Writers" each name
  `scripts/framework_update_issue.py` as the update steps, in the one sentence `test_the_call_contract_is_stated`
  reads, its phrases kept; `docs/forLLMConsumption.md` adds the script to the layout bullet of the check, under its cap.
- The script's docstring is the contract every project installs: usage, exit statuses, the records it writes, the
  labels.

## Testing Strategy

Affected tests run through `python scripts/run_tests.py <paths>`; the suite is CI's. Property-based tests
(hypothesis, a dev dependency in `pyproject.toml`) only where a criterion quantifies over a domain: the sets of open
and closed update issues and tags of AC-1.4, AC-2.1, AC-5.2 to AC-5.4. Example tests otherwise.

- `src/hooks/tests/test_gate_filing.py`: a `framework-release` body, written into the test as text (D1), is allowed
  through `assert_verified_allow`; a body missing each line is still refused; the four other values and only the four
  rationale values pass; the block message names the new value.
- `src/payload/test/test_framework_update_issue.py`: the steps against a fake `UpdateForge` (records every call, answers
  from a model of issues, claims and PRs) and real git against local bare repositories as the remote and as
  `update.source_url` (annotated tags created by the test), in `tmp_path`, with the working tree's markers and
  `update.mode` set apart from the trunk's. Covers every D4, D6, D7, D8 branch, the records and their absence, the
  lock busy path, the exit statuses, the forge choice, and the lease pushes (a create push of another commit onto an
  existing branch refused, one answered `=` counted refused, a moved branch refusing the takeover). `GitHubUpdateForge`
  and `GitLabUpdateForge` run against a recording `WrapperRunner`: each operation of the D2 table sends exactly its
  row's argv, `claim-check` exit 3 reads as no live claim, and another unexpected exit raises `ForgeCallError`.
  `WrapperRunner` runs against a `subprocess.run` recorder as `recording_processes` records the check's calls: the
  argv starts `[sys.executable, -X sff_test_marker, <wrapper>]` when the marker is set, without it otherwise (DL-020).
- `src/payload/test/test_github_api_issue_list.py`, `test_github_api_list_prs.py`, `test_github_api_label.py`,
  `test_gitlab_api_mr.py`, `test_gitlab_api_label.py`: requests and output against the wrappers' recorded
  transport fakes, as the existing command tests do.
- `src/payload/test/test_framework_update_check.py`: the public helpers of D3 answer as their private forms did.
- `test/test_forge_support.py`, `test/test_forge_gitlab_support.py`: the suites' concurrent start runs each process in
  its own working directory, every one started before the first is waited for; `run_together`'s cases and the existing
  `_invoke_together` cases keep passing unchanged: one `directory` for every argv stays the default.
- `test/test_framework_update_issue_texts.py`: the oracles of AC-1.1, AC-1.6, AC-4.2, AC-5.1, AC-9 and UB-6 below.
  Phrase checks in the style of `test/test_framework_update_check_texts.py`, whose caller tests keep passing (UB-3).

## End-to-end check

`test/forge/forge_framework_update.py` (GitHub) and `test/forge_gitlab/forge_framework_update.py` (GitLab), collected
by the forge suites' own `pytest.ini`, run by CI's `forge` and `forge-gitlab` jobs on every pipeline
(`always-test-e2e.md`); locally `python scripts/run_tests.py --workers 1 test/forge` and `test/forge_gitlab` with the
test token. No human step.

Setup once for the module, in the run's ephemeral `sff-test-*` repository (the session-scoped `ephemeral_repository`
and `ephemeral_project`, deleted at the session's teardown): a local bare repository holding two annotated release
tags, the `update.source_url`; a commit on the default branch with `.claude/FRAMEWORK_COMMIT` naming an older tag and
`config/framework.json` with `delivery.host`, `delivery.trunk`, `update.mode` `auto` and `update.source_url`. Two
clones, machine A and machine B, each with its own git directory (its own result file), its credential file and, in
its local git configuration, the two helper entries of the suites' D3 (`credential_helper_arguments` of
`test/forge/ephemeral.py`, `CLONE_GIT_HELPER` of `test/forge_gitlab/ephemeral.py`): `credential.helper` empty, then
the helper reading the clone's credential file, so no other configured helper is asked. The commit is made in clone A
on the remote's current default-branch tip and pushed from there, B is cloned after the push, and the fixture's clone
stays at the seed. The clones and the bare source live under the session's workspace (the fixture's `tempfile.mkdtemp`,
removed at its teardown), not under pytest's `tmp_path`. Each result file starts as `available <newest tag>`.
The script runs as `sys.executable -X sff_test_marker <script> ...`, `<script>` this checkout's
`src/payload/scripts/framework_update_issue.py` as an absolute path, built from `CHECKOUT` as `PRODUCT_WRAPPER` is,
with its clone as working directory, so it starts the product wrapper beside it, guarded. Two machines' runs start
together through `_invoke_together` of `test/forge/ephemeral.py`, which takes a working directory per process and
starts every process before it waits for any, bounded as today; each `ephemeral.py` answers them as its `run_together`
does (DL-019).

The steps are one test function each, run in file order (the suites refuse a distributed run,
`refuse_distributed_run`), each on the state the one before left (DL-018):

1. Two filers: `file` in A and B together. Pass: exactly one open issue `Framework update to <tag>` labelled
   `framework-update`; every other issue the two created is closed with a `Duplicate of` comment; both result files
   are `in-progress` naming the open issue; its body holds both tags' messages and the provenance lines.
2. The hold: an open issue labelled `framework-update-hold`; `take` of step 1's issue exits 11 with no claim and no
   branch, and `hold-check` exits 11; with the hold issue closed, `hold-check` exits 0.
3. Two racing claimers: `take <N> --run-id forge-run-a` in A and `--run-id forge-run-b` in B together. Pass: exactly
   one exits 0, the other exits 16; `framework-update-<tag>` exists at the trunk tip; the claim label names the winner;
   only the winner's result file changed during this step.
4. The skip: the update issue closed by the test; `file` with `available <tag>` exits 11 and records `held` `skipped`.
5. The forge facts the design relies on (AC-10.2, the issue's probe as a test): a create push of a commit other than
   the branch's tip, onto the existing branch, with the empty lease exits non-zero with its porcelain line flagged `!`;
   an issue whose number `create` printed is in an `issue list` of its label within the bounded re-list; `label
   create` of an existing label exits 0. On github.com every list read of the suite waits the same way (DL-024).

## Correctness Properties

- AC-1.1: oracle — each caller section names the `file` command once, after the check's command, with "continues
  whatever". Cases: the six sections.
- AC-1.2, AC-1.3: oracle — no forge call recorded by the fake and the result file's bytes unchanged. Cases: no record,
  `current`, `held`, `in-progress`; trunk marker equal to and newer than `<tag>`; `.kiro` marker only; a working tree
  whose markers are older than a trunk that carries `<tag>` (landed), and one whose markers carry `<tag>` over a trunk
  that does not (not landed).
- AC-1.4: property — for any set of open update issues containing one of tag `<tag>` or newer, the record names the
  lowest such number with its tag and the fake records no write. Titles that are not update titles are ignored.
- AC-1.5, AC-1.6: oracle — the created title is exact, the labels are `framework-update` (plus the waiting label in
  `ask`), the body opens with exactly `Origin: framework-release`, `Subject: process`,
  `Filing-rationale: HUMAN-REQUEST — update.mode <mode> files one issue per framework release` (`<mode>` the
  trunk's), and holds the message of each tag crossed in order and no other, each in a fence longer than its longest
  backtick run; `gate_filing` allows the create command with that body (`assert_verified_allow`); the filing rule, the
  Kiro twin and both templates list `framework-release`. Cases: one tag crossed, several, a trunk with no marker, a
  working-tree marker unlike the trunk's, a message holding a backtick fence and a `/close` line.
- AC-1.7: oracle — `label create` precedes `create`; an existing label's success continues. Cases: all absent, all
  present, one failing (error, no create).
- AC-2.1, AC-2.2: property — over any set of open issues for `<tag>` and any own number M in it, `file` closes M iff
  M is not the minimum, after commenting `Duplicate of #<min>` on M, closes nothing else, and records the minimum. E2E
  step 1 proves it on the forges.
- AC-3.1: oracle — the push argv holds the empty lease for the exact ref; the bare remote holds the branch at T.
- AC-3.2: oracle — no push and no claim attempt after a live claim; no push after a refused claim. Cases: claim check
  0, claim verb non-zero; a failing claim check exits 1.
- AC-3.3: oracle — release follows a refused or failed push with the same run id. Cases: an existing branch at another
  commit created after step 4 (`!`), one at T (`=`, counted refused), a failing remote.
- AC-3.4: oracle — with X an ancestor of T the remote moves to T; with X carrying its own commit, absent from the
  taker's clone before step 4, `take` exits 0, records `in-progress` with N and `<tag>`, and the remote stays X; with
  the branch moved after step 4 the push is refused and AC-3.3 follows. No push lacks a lease.
- AC-3.5: oracle — the record is `in-progress` with N, `<tag>`, `false`; no release call.
- AC-3.6: oracle — no claim and no push. Cases: waiting label, mode `off`, closed issue, foreign title, an update title
  without the `framework-update` label, a lower-numbered open update issue of N's tag; the working tree's
  `update.mode` differs from the trunk's in every case.
- AC-4.1, AC-4.2: oracle — with a hold issue open, no claim, no push, `held` `hold` recorded, `hold-check` 11, and 0
  with none, also while another step holds the lock; the hold is read after the claim check and before the claim (call
  order). Text: `prompts/update.txt` step 8 runs `hold-check` before its merge and merges only after 0 or 13.
- AC-5.1: oracle — in each `## SELECT` the update step precedes `**Returned work first.**` and names the
  lowest-numbered open issue labelled `framework-update` of its tag, `framework-update-awaiting-approval`,
  `claim-check` exit 3,
  `framework_update_issue.py take <N> --run-id` and that steps 1 to 4 never claim an issue labelled
  `framework-update`.
- AC-5.2, AC-5.3: property — for any set of open update issues all of older tags, with or without an open update PR
  for the lowest one's branch: retitle and body rewrite of that issue alone and a record of `<tag>` iff no PR; no
  write and a record of the older tag iff a PR.
- AC-5.4: property — with no open update issue and any set of closed ones, `held` `skipped` iff one is titled for
  `<tag>`, else a create.
- AC-6.1 to AC-6.3: oracle — label and `waiting_for_approval` per mode; in `ask` the label write precedes the retitle
  (call order); found issues, and one retargeted in `auto` that keeps the label, report their own label; under `off`,
  `file`, `take` and `hold-check` each exit 13 with no call and the result file's bytes unchanged. Cases: `auto`,
  `ask`, `off`, for create, retarget and found; the working tree's `update.mode` differs from the trunk's in every case.
- AC-7.1 to AC-7.3: oracle — the requests sent (operation, query, paging; a call without `--state` sends `open`,
  GitLab `opened`), pull requests left out, the printed JSON, exit 0 on a read-back that finds the label, exit 1 when
  it does not.
- AC-8.1, AC-8.2: oracle — `read_record` accepts every record written, each written through `write_atomically` while a
  second `try_lock` fails; a held lock makes `file` and `take` exit 12 with no call and no write, and `labels` exit 0
  with its `label create` calls sent.
- AC-8.3: oracle — each outcome's line and status; the docstring states every status.
- AC-9.1, AC-9.2: oracle — each setup prompt's copy step, update-check checklist item and shipped-Python list name the
  script, it runs `labels`, its subcommand list names the four verbs; both "Writers" and the map name the script.
- AC-10.1, AC-10.2: the end-to-end check above.
- UB-1, UB-2: the existing gate tests unchanged and passing, plus the cases above. UB-3: the existing check tests
  unchanged and passing. UB-4: the claim tests and the forge claim race unchanged and passing. UB-5: the fork parity
  test and the existing command tests unchanged and passing; GitLab `label create` of an absent label sends what it
  sends today. UB-6: every occurrence of `framework-release` in the issue-draft template and the Kiro intake
  template carries "never drafted".

## Security Considerations

- Tokens: the script never reads a credential. The wrappers read theirs from `credentials/`, as today; git pushes with
  the project's configured credential. Nothing prints a token or a URL's user information: `update.source_url` is
  stored stripped (#90) and refused by `url_refusals` otherwise; the listing and the notes fetch run with
  `-c credential.helper= -c core.askPass=` under `listing_env()`: no helper, no askpass and no terminal prompt.
- The wrapper is the one forge path: every issue, label, claim and PR operation is a wrapper subcommand; git touches
  only the project's remote for fetch, `ls-remote` and push, and the framework source for the listing and the fetch.
- Untrusted input: issue titles, bodies and labels from the forge, and tag messages. A title matters only through
  `TITLE_RE` and `release_tag_key`; nothing from the forge or a tag message reaches a shell (every subprocess is an argv
  list) or a ref name other than a validated tag; numbers are parsed as integers from the wrapper's JSON. A tag message
  is set inside a fenced code block (D5).
- Destructive operations: none. The script closes only the duplicate it created, never deletes a branch or a label,
  never force-pushes, never writes a whole label set. The new verbs read, or create a label.
- Bandit: the subprocess calls carry the `nosec B603` justifications the check uses (fixed argv, no shell).

## Operability

- Every step is idempotent: run again, `file` finds what an earlier run created, `labels` finds what exists, `take`
  finds the claim or the branch. A failure leaves the check's `available` record, so the next caller runs `file`
  again; a failed notes fetch creates nothing. A duplicate left open by a failure after the create stays open and is
  not taken while its survivor is open (AC-3.6, Residuals).
- The output line and the result file tell a session what happened; the session-start line of #90 reads the record.
- A dead holder's claim stays live until its own session resumes and closes out, or until an operator retires it with
  `release-issue <N> --claim-host <host>` (GitLab `issue release <N> --claim-host <host>`, `work-issue.md` Step 2). No
  claim expires. The next `take` then takes its branch over.
- An operator stops every update by labelling any open issue `framework-update-hold`; removing the label resumes.

## Files

| File | Change |
|---|---|
| `src/payload/scripts/framework_update_issue.py` | new: the four steps (D2 to D8) |
| `src/payload/scripts/framework_update_check.py` | public names for six helpers, behaviour unchanged, and the Writers sentence of its docstring (D3, D11) |
| `src/payload/scripts/github_wrapper.py`, `src/payload/scripts/gitlab_wrapper.py` | usage lines of `issue list`, `list-prs`, `label create` (GitHub) and `mr list` (GitLab) (D9) |
| `src/payload/scripts/github_api/commands/_issue_list.py` | new: `issue list` (D9) |
| `src/payload/scripts/github_api/commands/claim.py` | `register` calls `add_list_verb` (D9) |
| `src/payload/scripts/github_api/commands/list_prs.py` | new: `list-prs` (D9) |
| `src/payload/scripts/github_api/commands/label.py` | new: `label create` (D9) |
| `src/payload/scripts/gitlab_api/commands/mr.py` | `mr list` (D9) |
| `src/payload/scripts/gitlab_api/commands/label.py` | `label create` read-back (D9) |
| `src/hooks/gate_filing.py` | `framework-release` (D1) |
| `clients/claude/rules/issue-filing-discipline.md`, `clients/claude/docs/issue-draft-template.md`, `clients/kiro/agents/issue-intake-agent.json` | the value (D1) |
| `clients/claude/agents/issue-work-orchestrator.md`, `clients/kiro/agents/issue-work-orchestrator.md` | Remote Sync 1c, `SELECT` (D10) |
| `clients/claude/commands/continue-work.md`, `clients/kiro/prompts/continue-work.md`, `clients/claude/commands/close-session.md`, `clients/kiro/prompts/close-session.md` | the `file` sentence (D10) |
| `prompts/setup-claude.txt`, `prompts/setup-kiro.txt` | copy, `labels`, checklist, lists, filing-rule twin (D1, D11) |
| `prompts/update.txt` | step 8 `hold-check` (D7) |
| `docs/framework-update-check.md`, `docs/forLLMConsumption.md` | Writers, map (D11) |
| `src/hooks/tests/test_gate_filing.py` | cases (Testing Strategy) |
| `src/payload/test/test_framework_update_issue.py`, `test_framework_update_check.py`, `test_github_api_issue_list.py`, `test_github_api_list_prs.py`, `test_github_api_label.py`, `test_gitlab_api_mr.py`, `test_gitlab_api_label.py` | new or extended |
| `test/test_framework_update_issue_texts.py` | new: text tests |
| `test/forge/forge_framework_update.py`, `test/forge_gitlab/forge_framework_update.py` | new: the end-to-end check |
| `test/forge/ephemeral.py` (the GitLab suite reaches it unchanged through `_REUSED`) | `_invoke_together` takes a working directory per process, one `directory` for every argv the default; `run_together` keeps passing its one (End-to-end check, DL-019) |
| `test/test_forge_support.py`, `test/test_forge_gitlab_support.py` | cases of the per-process working directory (Testing Strategy) |

No toolchain file changes (`scripts/`, `.claude/` outside this spec, `.github/`, `.kiro/`, `CLAUDE.md`,
`config/toolchain.json`).

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | D10 callers | `test_framework_update_issue_texts.py::test_every_caller_runs_file_after_the_check` |
| AC-1.2, AC-1.3 | D4 steps 1 to 3 | `test_framework_update_issue.py::test_file_without_available_record_changes_nothing`, `::test_file_exits_landed_when_trunk_carries_tag` |
| AC-1.4 | D4 step 4 | `test_framework_update_issue.py::test_file_records_lowest_open_issue_of_tag_or_newer` (property) |
| AC-1.5 | D4 step 7, D5 | `test_framework_update_issue.py::test_file_creates_issue_with_notes_of_releases_crossed` |
| AC-1.6 | D1 | `test_gate_filing.py::test_framework_release_body_is_allowed`, `test_framework_update_issue_texts.py::test_filing_texts_name_framework_release` |
| AC-1.7 | D8 | `test_framework_update_issue.py::test_file_creates_absent_labels_before_issue` |
| AC-2.1, AC-2.2 | D4 step 8 | `test_framework_update_issue.py::test_reconcile_keeps_lowest_and_closes_only_own` (property); `forge_framework_update.py::test_two_filers_leave_one_open_issue` |
| AC-3.1 | D6 step 7 | `test_framework_update_issue.py::test_take_pushes_with_empty_lease` |
| AC-3.2 | D6 steps 3, 6 | `test_framework_update_issue.py::test_take_pushes_nothing_after_live_or_refused_claim` |
| AC-3.3 | D6 step 8 | `test_framework_update_issue.py::test_take_releases_claim_after_refused_push`, `::test_forge_classes_send_each_operation_argv` |
| AC-3.4 | D6 step 7 | `test_framework_update_issue.py::test_take_over_dead_holder_branch_by_lease` |
| AC-3.5 | D6 step 8 | `test_framework_update_issue.py::test_take_records_in_progress_and_keeps_claim` |
| AC-3.6 | D6 steps 1, 2 | `test_framework_update_issue.py::test_take_claims_nothing_when_waiting_off_or_not_update_issue` |
| AC-4.1 | D6 step 5 | `test_framework_update_issue.py::test_take_records_hold_before_claim`; `forge_framework_update.py::test_hold_stops_take` |
| AC-4.2 | D7 | `test_framework_update_issue.py::test_hold_check_status`, `test_framework_update_issue_texts.py::test_update_merge_runs_hold_check_first` |
| AC-5.1 | D10 `SELECT` | `test_framework_update_issue_texts.py::test_select_takes_update_issue_first` |
| AC-5.2, AC-5.3 | D4 step 5 | `test_framework_update_issue.py::test_file_retargets_without_update_pr_and_waits_with_one` (property), `::test_forge_classes_send_each_operation_argv` |
| AC-5.4 | D4 step 6 | `test_framework_update_issue.py::test_file_records_skipped_for_closed_issue_of_tag` (property); `forge_framework_update.py::test_closed_issue_skips_tag` |
| AC-6.1 to AC-6.3 | D4, D6, D7 | `test_framework_update_issue.py::test_mode_decides_waiting_label_and_off_calls_nothing`, `::test_forge_classes_send_each_operation_argv` |
| AC-7.1 | D9 | `test_github_api_issue_list.py::test_issue_list_prints_every_page_without_pull_requests` |
| AC-7.2 | D9 | `test_github_api_list_prs.py::test_list_prs_filters_by_owner_head`, `test_gitlab_api_mr.py::test_mr_list_filters_by_source_branch` |
| AC-7.3 | D9 | `test_github_api_label.py::test_label_create_existing_is_success`, `test_gitlab_api_label.py::test_label_create_existing_is_success` |
| AC-8.1, AC-8.2 | D3 | `test_framework_update_issue.py::test_records_are_check_records`, `::test_busy_lock_does_nothing` |
| AC-8.3 | D2 | `test_framework_update_issue.py::test_each_outcome_line_and_status`, `::test_docstring_states_every_status` |
| AC-9.1, AC-9.2 | D11 | `test_framework_update_issue_texts.py::test_setup_copies_script_and_runs_labels`, `::test_docs_name_the_script` |
| AC-10.1, AC-10.2 | End-to-end check | `forge_framework_update.py` (both forges): `test_two_filers_leave_one_open_issue`, `test_two_racing_claimers_one_holder`, `test_forge_facts` |
| UB-1, UB-2 | D1 | existing `test_gate_filing.py` cases, `::test_other_origins_and_rationales_unchanged` |
| UB-3 | D3, D10 | existing `test_framework_update_check.py`, `test_framework_update_check_texts.py` |
| UB-4 | D6, D10 | existing claim tests, `forge_claim_race.py` (both forges), `test/test_selection_dependencies.py` (its `SELECT` rows) |
| UB-5 | D9 | `test_github_wrapper_fork_parity.py`, existing `issues` tests and GitLab `label` tests of `test_gitlab_wrapper_compat.py` |
| UB-6 | D1 | `test_framework_update_issue_texts.py::test_intake_never_drafts_framework_release` |

## Residuals

- #95: the update run after `take` (applying the release on `framework-update-<tag>`, its PR, merge and pushes on a
  taken-over branch, re-reading a retargeted title); `/framework-update` hold, release, approve and skip (a skip also
  deletes `framework-update-<tag>` when a `take` pushed it); the ask-mode question; marking a failed update; naming
  `prompts/update.txt`'s branch by tag. Until #95 ships, a taken update issue stays claimed and unapplied; the operator
  applies it with `prompts/update.txt`, whose step 9 closes it; #93 and #95 are best released together.
- #92: a checkout behind its trunk gets `EXIT_LANDED` from `file` and keeps its `available` line until it follows.
- The fleet keeper's tick runs `file` on exit 10 when the keeper exists (the check's docstring), in the keeper's issue.
- `take` does not check whether the trunk already carries the tag, so a leftover duplicate is taken once its survivor
  lands and closes (devops review residual): new scope.
- Closing the duplicate with GitHub `state_reason` `duplicate` needs a new `update-issue` option (best-practice C3).
