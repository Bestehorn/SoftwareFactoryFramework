# Design — issue #95: `/framework-update` and the update run, ask or automatic

Tier: M (DL-001). Requirements: `requirements.md`. Decisions: `decisions/decision-log.md`. The decided design is
`docs/reports/framework-self-update-coordination-2026-12-20.md` sections 3, 5, 6, 7 and 9; #93's design
(`.claude/specs/issue-93-one-update-issue-per-release/design.md`) is the base this extends, and neither is reopened.

## User Prompts

The run that took this issue started from the operator's message (verbatim, `prompts.md`):

> /auto-work

The issue's prompt (verbatim, from #95):

> Use the issue intake agent to file the issues for the update mechanism

The issue's ask (verbatim):

> Add a `/framework-update` command (Claude, and the Kiro equivalent) with `status`, `mode auto|ask|off`, `approve`,
> `skip`, `hold`, `release`, and the run that applies an update. In `ask` mode the update issue asks the operator; in
> `auto` mode it is ordinary backlog at once. The run that applies it ends in a PR.

## Overview

```
file (ask) ──> update issue: framework-update + framework-update-awaiting-approval, body ## Question
operator ── /framework-update ──> status | approve [N] | skip [N] | hold | release | mode auto|ask|off
                                    │          │                                   └─> worktree ─> set ─> commit ─> push ─> settings PR
                                    │          └─> close update PRs, delete framework-update-<tag>, comment, close
                                    └─> comment, remove waiting / needs-operator labels ─> ordinary backlog
SELECT ── take N exit 0 ──> UPDATE (this run): worktree issue-<N> on framework-update-<tag> ─> update.txt pinned to <tag>
        ─> PR "Refs #N" ─> CI green ─> hold-check 0 and N open, titled for <tag> ─> merge | enqueue ─> landed, N closed
        ├─ hold-check 11 | 13 ──> no merge: comment, release the claim, PR and remote branch kept
        ├─ N closed or retitled ─> no merge: close the PR, delete the branch, release the claim
        └─ cannot finish ──> push ─> fail N ─> framework-update-needs-operator, comment, claim released
take N carrying framework-update-needs-operator ──> 17, nothing claimed (approve N lets it be taken again)
```

The forge stays the one shared state (report section 5): every answer is a label, a comment or a close on the update
issue, read by every machine's next `take`; the mode is the committed setting, changed by a PR (report section 3).

## Design

### D1 — The script's new verbs (every requirement)

`src/payload/scripts/framework_update_issue.py` gains seven verbs beside `file`, `take`, `hold-check` and `labels`,
with #93's standards: standard library only, Python 3.9+, named parameters, JSON members through constants, logging
to standard error, `pathlib.Path`, errors as `UpdateIssueError` subclasses, one line on standard output (#93 D2).

```
python scripts/framework_update_issue.py status
python scripts/framework_update_issue.py approve [N]
python scripts/framework_update_issue.py skip [N]
python scripts/framework_update_issue.py hold
python scripts/framework_update_issue.py release
python scripts/framework_update_issue.py mode auto|ask|off
python scripts/framework_update_issue.py fail N --run-id R [--host H] --reason TEXT
```

`mode`'s value is an argparse choice of `framework_settings.UPDATE_MODES`; `fail` requires `--reason`; `N` is
`_issue_number`'s positive integer. Exit statuses (constants; the docstring states each per verb, AC-6.5):

| Status | Constant | New meanings |
|---|---|---|
| 0 | `EXIT_DONE` | `approve`: approved, or nothing was waiting; `skip`: skipped; `fail`: marked, claim released; `hold`: a hold is on; `release`: released, or no hold; `status`; `mode`: a settings PR opened, or the mode already set; `labels`: the four labels exist |
| 1 | `EXIT_ERROR` | as #93: a wrapper call, git, the settings or a record write failed |
| 2 | `EXIT_USAGE` | argparse |
| 12 | `EXIT_BUSY` | `approve`, `skip`: another holder has the lock file; nothing done |
| 14 | `EXIT_NOT_CONFIGURED` | no wrapper beside the script |
| 17 | `EXIT_WAITING` | `take`: also an issue carrying `framework-update-needs-operator` (D6) |
| 18 | `EXIT_NO_UPDATE_ISSUE` | `approve`, `skip`, `fail`: N is not an open update issue, or none qualifies without N |

The lines, constants in the style of #93's `LINE_*`:

- `approve`: `approved #<N>: <tag> is ordinary backlog` | `approved #<N>: nothing was waiting`
- `skip`: `skipped #<N>: <tag> will not be applied`
- `fail`: `needs the operator #<N>: framework-update-needs-operator, the claim released`
- `hold`: #93's `held: issue #<H> carries framework-update-hold`
- `release`: `released: no open issue carries framework-update-hold` | #93's `no hold`
- `status`: `mode <mode> at the trunk; hold <none | #H, ...>; update issue <none | #N <tag> <waiting for approval |
  needs the operator | ready>, <claimed | unclaimed>>; record <none | <state> <tag>[ #<issue>][ waiting]>`
- `mode`: `settings PR #<P>: update.mode <m> on <branch>; it takes effect when it merges` |
  `update.mode is already <m> at the trunk; nothing to change`
- no update issue: `no update issue: #<N> is not an open update issue` | `no update issue: none waits for the
  operator` (`approve`) | `no update issue: none is open` (`skip`)
- `take`, the new case: `waiting #<N>: framework-update-needs-operator`

Only `status` and `mode` read `update.mode`, after their own trunk fetch (`read_trunk`); `approve`, `skip`, `fail`,
`hold` and `release` read `delivery.*` from the working tree for the wrapper and the remote (`read_delivery`) and act
in every mode: an answer or a hold is never refused because of the mode, and `take` already refuses under `off`.

The classes, whose names show the hierarchy:

- `UpdateIssue` gains `needs_operator` (it carries `LABEL_NEEDS_OPERATOR`) beside `waiting`.
- `VerbStep` (abstract: `run() -> Outcome`, the project and the forge) with `ApproveStep`, `SkipStep`,
  `HoldStep`, `ReleaseStep`, `StatusStep`, `ModeStep` and `FailStep`; `target_issue(forge=..., number=...,
  qualifies=...)` returns N's `UpdateIssue` when N is an open update issue, else the lowest-numbered open update issue
  `qualifies` accepts, else raises `NoUpdateIssueError(UpdateIssueError)`, which `main` maps to
  `EXIT_NO_UPDATE_ISSUE` with its line, as it maps `NotConfiguredError`.
- `WorktreeError(GitStepError)` for D9's worktree steps.

### D2 — The forge operations added (AC-2.1, AC-2.4, AC-3.1, AC-5.3)

`UpdateForge` gains four operations, each one wrapper call through `WrapperRunner`, abstract argv methods in the two
subclasses as #93's are; an unexpected exit raises `ForgeCallError`:

| Operation | GitHub argv | GitLab argv |
|---|---|---|
| remove one label | `label-remove N --label L` | `issue label-remove N --labels L` |
| create a PR | `create-pr --head B --base T --title X --body-file F` | `mr create --source B --target T --title X` |
| close a PR | `call pulls/update --path pull_number=P -f state=closed` | `call ai-coding#update-a-merge-request --path merge_request_iid=P -f state_event=close` |
| delete a branch | `delete-remote-branch B` | `delete-branch B` |

- The removal sends one label per call: GitHub `label-remove` removes "exactly one label, leaving every other label
  intact" (`github_api/commands/claim.py` `LABEL_REMOVE_HELP`), GitLab `issue label-remove` sends `remove_labels`, "so the issue's other
  labels stay" (`gitlab_api/commands/issue.py`). No whole-set label write exists in the script (#93 D2).
- `create-pr` sends `base` `main` unless `--base` is given (`github_api/commands/pulls.py` docstring), so `--base` is
  always `delivery.trunk`; it prints the created pull request, whose `number` the script reads. `mr create` takes no
  description (`gitlab_api/commands/mr.py`) and prints the merge request, whose `iid` is read; a settings MR carries
  its title alone.
- GitHub's update record takes `state` "one of: `open`, `closed`" (`docs/api-reference/github/rest/pulls.md`, "Update
  a pull request"); GitLab's takes `state_event` "one of: `close`, `reopen`" (`docs/api-reference/gitlab/rest/
  ai-coding.md`, "Update a merge request"). Neither ID is in `GATED_OPERATIONS` or `DESTRUCTIVE_OPERATIONS` of either
  wrapper's `commands/call.py`, so `call` sends both.
- A branch is deleted only through the wrapper's own verb, the one each `DESTRUCTIVE_OPERATIONS` names for the
  record: `delete-remote-branch` for `git/delete-ref` (GitHub), `delete-branch` for `create#delete-repository-branch`
  (GitLab).

Every other operation the verbs use is #93's (`list_issues`, `read_issue`, `create_issue`, `comment_issue`,
`close_issue`, `add_label`, `open_update_prs`, `create_label`, `has_live_claim`, `release`).

### D3 — The question (AC-1.1 to AC-1.3)

`render_body` gains `question: bool`. With it, `## Question` takes the place of `## Ask`; the provenance lines and
`## Releases crossed` are unchanged:

```
## Question

Apply framework release <tag> to this project, on the branch framework-update-<tag>? Its notes open with <span>; the trunk has <installed>.
- `/framework-update approve` (Recommended): the next free worker applies it and opens its PR.
- `/framework-update skip`: this release is not applied; a newer release opens a new update issue.
- `/framework-update mode auto`: approve it, and apply every later release without asking (a settings PR).
```

`<span>` is the text before the first line boundary `str.splitlines` recognises in `<tag>`'s tag message (the `notes`
`release_notes` returns), set as an inline code span: a backtick string longer than the line's longest backtick run,
one space inside each end. CommonMark: "A code span begins with a backtick string and ends with a backtick string of
equal length", and when the contents "both begin and end with a space character, but [do] not consist entirely of
space characters, a single space character is removed from the front and back" (spec.commonmark.org/0.31.2, section
6.1). A message with no first line gives
`<span>` as `(no notes)`. Each line opens with a word or a list marker, never `/`, so GitLab extracts no quick action
from it (#93 DL-021); the span keeps a mention or a link in the message inert.

`Filing` passes `question=True` exactly when the issue carries the waiting label after its write: on a create in
`ask` mode, and on a retarget when `self.ask or issue.waiting`, the value `_retarget_or_wait` already records, so a
retarget keeps the shape and an issue still labelled from an earlier `ask` keeps its question (AC-1.3). In `auto`
the body is #93's, `## Ask` and its sentence. Labels, records, lines and statuses of `file` are unchanged (UB-3).

### D4 — `approve` (AC-2.1 to AC-2.3, AC-2.5, AC-2.6)

1. Take the lock (D10); busy → `EXIT_BUSY`, nothing done.
2. The target: N when given, else the lowest-numbered open update issue carrying the waiting or the needs-operator
   label (`target_issue`); none → `EXIT_NO_UPDATE_ISSUE`.
3. `carried` = the waiting label and the needs-operator label, those N carries, in that order. Empty → record
   `in-progress` with N, N's tag, `waiting_for_approval: false`; `approved #<N>: nothing was waiting`; no forge write
   (AC-2.2).
4. Comment `APPROVE_COMMENT` on N: "Approved with `/framework-update approve`: the update to <tag> is ordinary
   backlog; the next free worker takes it on the branch framework-update-<tag>." Then remove each label of `carried`.
   Then record as in step 3 and print `approved #<N>: <tag> is ordinary backlog`.

The comment precedes the removals: a failure after it leaves a label, so the issue still waits and `approve` run
again removes the rest; the reverse order could leave an approved issue with no answer on it (`issue-tracking.md`:
every answer goes on the issue). Removing the needs-operator label is the operator's go-ahead for a retry: the next
`take` finds the failed run's branch and no live claim and takes it over (#93 D6 step 7).

### D5 — `skip` (AC-2.4 to AC-2.6)

1. Take the lock; the target: N when given, else the lowest-numbered open update issue; none → `EXIT_NO_UPDATE_ISSUE`.
2. Close every open update PR of `framework-update-<tag>` (`open_update_prs`, then `close_pull_request` each).
3. Read the branch with `git ls-remote --exit-code <remote> refs/heads/framework-update-<tag>` (exit 2: absent, #93
   D6 step 4, without its fetch); present → `delete_branch`.
4. Comment `SKIP_COMMENT` on N: "Skipped with `/framework-update skip`: release <tag> is not applied here; a newer
   release opens a new update issue." Then close N.
5. Record `held` with N's tag and reason `skipped`; print the line.

Every write precedes the close, so a failure leaves N open and `skip N` run again finishes the work; once N is
closed, #93's `Filing._skipped` reads the tag as skipped on every machine (DL-002), and `skip N` again exits 18.
`skip` does not consult the claim: the operator's answer stands, and an update run that holds N finds N closed at its
pre-merge read and stops without merging (D11 step 6). The branch is the only one ever deleted, named from a
validated release tag (#93 `TITLE_RE`, `release_tag_key`). Known limit: GitLab's `mr list` filters by `source_branch`
and `state` only (`gitlab_api/commands/mr.py` `list_mrs`), so `skip` also closes a fork's open MR of that branch name;
a closed MR can be reopened.

### D6 — `fail`, and `take`'s new refusal (AC-5.2 to AC-5.5)

`fail N --run-id R [--host H] --reason TEXT` takes no lock and writes no record (the record `take` wrote still names
N). The update run passes TEXT in single quotes and writes no `'` into it: Bash "preserves the literal value of each
character within the quotes" (GNU Bash manual, "Single Quotes"), so nothing in it is expanded (D11 item 8).

1. Read N; not an open update issue → `EXIT_NO_UPDATE_ISSUE`, nothing written.
2. `ensure_labels` (all four; an existing label counts as created, #93 D8), then `add_label` the needs-operator label.
3. Comment `FAIL_COMMENT`: "The update to <tag> could not be finished and waits for the operator.", the reason in a
   fenced code block whose fence is longer than its longest backtick run (#93 D5's rule), then "`/framework-update
   approve <N>` lets a worker take it again on framework-update-<tag>; `/framework-update skip <N>` skips the
   release."
4. Release the claim with R and H (`release`, #93's argv).

The label precedes the release, so N is never open, unclaimed and unmarked at once; a failure before the release
leaves the claim to the run's close-out, as #93's failed release does (`/close-session` Step 6). `fail` never closes N
(any closed update issue is a skip, #93 DL-008) and never touches the branch, which keeps the run's commits.

`labels`: `LABELS` gains `LabelSpec(name=LABEL_NEEDS_OPERATOR, color=<six digits>, description="A framework update
that could not be finished; it waits for the operator.")`; `labels` exits 0 when the four exist (AC-5.5).

`Taking._refusal` checks, after the waiting label and before the list, `issue.needs_operator` → `EXIT_WAITING` with
`waiting #<N>: framework-update-needs-operator`; nothing is claimed, pushed or recorded (AC-5.4). The waiting label
keeps its line and status (UB-3). A needs-operator issue that `file` retargets keeps the label (#93 adds, never
removes, labels), so no tag is retried without the operator.

### D7 — `hold` and `release` (AC-3.4 to AC-3.6)

No lock, no record, no mode read.

`hold`: list the open issues labelled `framework-update-hold`: any → print the lowest, write nothing. Else
`ensure_labels`, then the lowest-numbered open update issue → `add_label` the hold label. Else create the hold
issue: title `HOLD_TITLE` `Framework updates held`, labelled `framework-update-hold` alone, body `HOLD_BODY`:

```
Origin: human-request
Subject: process
Filing-rationale: HUMAN-REQUEST — /framework-update hold holds every framework update until /framework-update release

## Hold

While this issue is open with the label framework-update-hold, no machine takes or merges a framework update.
`/framework-update release` closes it.
```

The title is no update title (`TITLE_RE`) and the issue lacks `framework-update`, so it is never an update issue;
`human-request` is right because the operator asked, and `gate_filing`'s `ORIGIN_RE`, `SUBJECT_RE` and `RATIONALE_RE`
accept the lines.

`release`: list the open issues labelled `framework-update-hold`; none → `no hold`. Each whose title is exactly
`HOLD_TITLE` → `close_issue`; each other → `remove_label` of the hold label. Print the released line.

Both take effect on the forge at once: `take` and `hold-check` list the hold label before they claim and before a
merge (#93 AC-4.1, AC-4.2). Known limit, not addressed here: github.com's list of a label left a just-changed issue
out for a while (#93 DL-024; ledger row "update-step list reads"), so another machine's next list can lag a `hold` or
a `release`. Under the merge steward `hold-check` runs before the enqueue only: a queued update PR is stopped with
`dequeue-pr <P> --reason '<why>'` or the steward's `do-not-merge` label (`delivery.steward.hold_label`).

### D8 — `status` (AC-3.7)

`read_trunk` (its own fetch: the mode at the trunk), the forge's open issues labelled `framework-update-hold`, the
open update issues and their lowest N with `has_live_claim(N)`, and `framework_update_check.read_record` of this
clone's result file; one line (D1), `EXIT_DONE`. It takes no lock: it writes nothing, and every writer replaces the
result file atomically (`framework_settings.write_atomically`). "Why are updates paused" has its one answer: the mode
and the hold side by side (report section 3, "The hold").

### D9 — `mode` (AC-3.1 to AC-3.3)

1. `read_trunk`; `update.mode` at the trunk equal to `<m>` → the already line, `EXIT_DONE`, nothing written.
2. The trunk's tip T (`trunk_tip`); the branch `settings-update-mode-<m>-<UTC stamp>` (`MODE_BRANCH_FORMAT`, the
   stamp `%Y%m%dT%H%M%SZ` returned by the module function `utc_stamp()`, which the AC-3.1 to AC-3.3 oracle patches):
   no `framework-update-` prefix, so no update step lists it as an update PR.
3. In a `tempfile.TemporaryDirectory(prefix=MODE_DIRECTORY_PREFIX)`: `git worktree add --detach <dir>/worktree T`
   from the project root.
4. `framework_settings.set_value(root=<worktree>, key=KEY_UPDATE_MODE, text=<m>)`: `update.mode` is a project-scope
   key, so it writes `config/framework.json` atomically once both settings files validate, and refuses with
   `MESSAGE_MIGRATE_FIRST` while that file is absent beside an old settings file (`_refuse_beside_old_files`; a
   `SettingsError`, `EXIT_ERROR`).
5. In the worktree, a `GitRunner` rooted there: `git add -- config/framework.json`; `git commit --quiet -m "Set
   update.mode to <m>"`; `git push --porcelain --force-with-lease=refs/heads/<branch>: <remote>
   HEAD:refs/heads/<branch>`, accepted only with the flag `*` (#93 `CREATE_ACCEPTED`). The commit and the push run the
   project's git hooks like any commit and push, never `--no-verify`, bounded by the new constant
   `HOOKED_GIT_TIMEOUT_SECONDS`, which `GitRunner.run` takes as a `timeout` argument whose default is
   `framework_settings.GIT_TIMEOUT_SECONDS`.
6. `create_pull_request(head=<branch>, base=delivery.trunk, title="Set update.mode to <m>", body=MODE_PR_BODY)`,
   `MODE_PR_BODY` "`/framework-update mode <m>` sets `update.mode` to `<m>` in `config/framework.json`. Every update
   step reads the mode at the trunk, so it takes effect when this PR merges."; print its number.
7. In a `finally`: when step 3 added the worktree, `git worktree remove --force <dir>/worktree` from the project root,
   a failure of it logged and never raised over the step's own error; then the temporary directory goes, then `git
   worktree prune`, so no registration outlives the step.

A detached worktree creates no local branch, so nothing local outlives the step (`keep-git-clean.md`); the empty lease
refuses a branch of that name that exists. The step never merges and never writes the trunk: the change takes effect
when its PR merges, because every step reads `update.mode` at the trunk (#93 D4 step 2, D6 step 1, D7; D8).

### D10 — Records and the lock (AC-2.6, UB-3, UB-4)

| Verb | Lock | Record written |
|---|---|---|
| `approve` | one non-blocking attempt, held for the run (#93 D3) | `{state: in-progress, tag, issue, waiting_for_approval: false}` (`in_progress_record`) |
| `skip` | the same | `{state: held, tag, reason: skipped}` (`held_record`) |
| `fail`, `hold`, `release`, `status`, `mode` | none | none |

The records are #93's shapes, so the check (`_members_are_valid`, `_is_kept`) and the session start
(`gate_reinject`) read them as today; `framework_update_check.py` does not change (UB-4). `approve` writing `false`
turns this machine's start line from `UPDATE_WAITING_LINE` to `UPDATE_IN_PROGRESS_LINE`; other machines keep theirs
until their own next record (Residuals).

### D11 — The update run (AC-1.4, AC-4, AC-5.1, AC-5.2, UB-1, UB-2)

**SELECT**, "**The framework update first.**", both twins (`clients/claude/agents/issue-work-orchestrator.md`,
`clients/kiro/agents/issue-work-orchestrator.md`): the selected issue is "without `framework-update-awaiting-approval`
and `framework-update-needs-operator`"; the exit-0 sentence becomes "Exit 0: the update issue is issue X: record it
as step 4's success records a claim (`CURRENT_ISSUE`, the session title), and go to UPDATE instead of PREPARE; the run
keeps the claim and step 3's local lock until UPDATE ends." Every phrase `test_select_takes_update_issue_first` reads
stays: the exit-1 sentence keeps "goes on to select its next issue", the other exits "goes on without it", and
"steps 1 to 4 never claim an issue labelled `framework-update`".

**UPDATE**, a new section after SELECT in both twins (the Kiro text with its own paths and tool names):

1. This run applies the update itself, in this session: never a subagent, a background task or another session
   (report section 7); it never asks the operator anything about it (AC-1.4). `<tag>` is the tag of the branch
   `take` printed.
2. The worktree: `git fetch origin --prune --no-auto-gc`; a local branch `framework-update-<tag>` an earlier run of
   this clone left is deleted when `git log origin/framework-update-<tag>..framework-update-<tag>` prints nothing, and
   is item 8's case otherwise; then `git worktree add -b framework-update-<tag> .claude/worktrees/issue-<N>
   origin/framework-update-<tag>`; `WORKTREE` and `BRANCH` recorded as PREPARE records them. The `issue-<N>` path
   keeps the `claim-before-worktree` gate checking N's claim (`src/hooks/gate_claim.py` `ISSUE_RE`), which `take` made.
3. The framework: a clone, under the worktree's `tmp/`, of the URL `python scripts/framework_settings.py get
   update.source_url --trunk` prints, run as `git -c credential.helper= -c core.askPass= clone -- '<url>' <framework>`
   (#93's credential-free options); it is the `<framework>` of `prompts/update.txt`, removed when UPDATE ends.
4. `prompts/update.txt` of `<tag>` (`git -C <framework> show <tag>:prompts/update.txt`), `## Task` steps 1 to 9, in
   the worktree, with: step 1 pins `<tag>` instead of the newest release (a newer tag is reported in the PR as the
   next update's target, as step 1 says of a release tagged after the pin); step 2's stop for `<tag>` is item 7's
   case; step 3 is item 2's worktree (update.txt step 3's own sentence, below); step 8's push, PR, merge and enqueue
   are items 5 and 6; step 9 runs once the PR has landed, as step 8 says. No CLASSIFY and no spec: the update's record
   is the delta table its PR carries (step 4). A branch taken over from an earlier run carries that run's commits and
   maybe its open PR: the run continues them and reuses that PR.
5. The PR: the PR section's steps 1 to 4 and 6, the body naming the issue `Refs #<N>` (never a closing keyword,
   `delivery.md` §2); a red run is fixed in one pass like any PR's (AC-5.1).
6. Immediately before PR step 5's merge or QUEUE's enqueue: `python scripts/framework_update_issue.py hold-check` and
   a read of N (`get-issue N` / `issue show N`):
   - exit 0, N open and titled `Framework update to <tag>` → merge or enqueue as for any PR;
   - exit 11 or 13 → no merge: comment the printed line on N, release the claim (`release-issue N --run-id <run id>` /
     `issue release N --run-id <run id>`), keep the PR and the remote branch, remove the worktree and, once `git log
     origin/framework-update-<tag>..framework-update-<tag>` prints nothing, `git branch -D framework-update-<tag>`,
     release the local lock and go on at refresh → LOAD_ISSUES; a later `take` takes the branch over once the hold is
     released or the mode allows;
   - N closed (a `skip`) or retitled (a retarget before the PR opened, #93 AC-5.2) → no merge: close the PR (D2's
     calls), delete `framework-update-<tag>` (`delete-remote-branch` / `delete-branch`), release the claim, clean up
     as above, the local branch deleted with the remote one; a retitled N is ordinary backlog for its newer release;
   - any other status → no merge: item 8's case.
   Exit 13 stops the update run although step 8 lets a run by hand merge on 13 (UB-1): in `off` no worker applies an
   update (report section 6). Once the PR is open no retarget follows (#93 AC-5.3), so N's title at this read is the
   title it lands with.
7. The landing as for any PR (QUEUE, HAND_OFF or MERGE_CLEANUP, whose `git branch -D` names
   `framework-update-<tag>`), N closed as any issue of the run closes under `delivery.verification`: the merge
   steward's landing under `none`, the verdict watcher under `watcher`, RESOLVE under `session` — update.txt step 9's
   "the update issue closes when its PR has landed". A PR the steward returns is claimed again with `take <N> --run-id
   <run id>` in place of QUEUE step 3's claim verb; its takeover keeps the branch (#93 D6); any exit but 0 at that
   re-take ends this run's hold on N as item 6's hold bullet does, and the PR leaves `QUEUED_PRS`. update.txt step 2's
   "already current" stop for `<tag>` — the trunk already carries `<tag>`, as when the verdict watcher returns a landed
   update `needs-rework` and SELECT's `take` claims it again — is returned work: the run works N as
   `.claude/docs/delivery.md` §5 does (a fix PR `Refs #<N>` from this worktree through items 5 to 7, or the `reverify`
   label with the evidence), never with `fail`. On the `reverify` route no PR opens: the run deletes
   `framework-update-<tag>` (`delete-remote-branch` / `delete-branch`), which `take` pushed at the trunk's tip for this
   claim, removes the worktree and the local branch as item 6 does, keeps the tracker claim for the verdict
   (`.claude/docs/delivery.md` §3 step 5, §5), releases the local lock and goes on at refresh → LOAD_ISSUES. Only
   `verification: watcher` returns a landed issue and consumes `reverify` (`merge_steward.py` `Steward.reverify`).
   Under `session` this stop is RESOLVE's instead: the run verifies the trunk's run and closes N, as AC-4.7's first
   clause says.
8. Cannot finish (update.txt stops at any step but step 2 for `<tag>`, its step 1 lists no `<tag>`, or an Escalation
   the run would raise for an issue): commit and push the worktree's work to `framework-update-<tag>`, run `python
   scripts/framework_update_issue.py fail <N> --run-id <run id> --reason '<one line>'` — single quotes, the line
   holding no `'`, so Bash expands nothing in it (D6) — remove the worktree and the local branch as item 6 does,
   release the local lock, go on at refresh → LOAD_ISSUES. A red CI run is not this case.

**`prompts/update.txt` step 3** gains, after its first sentence: "An update run — the orchestrator's run of an update
issue `Framework update to <release tag>` that `python scripts/framework_update_issue.py take` claimed — works instead
in the worktree on the branch `framework-update-<release tag>` that `take` pushed, fetched from the remote (the
orchestrator's UPDATE section)." The date-named branch stays for a run by hand (UB-1). Every phrase and step number the
tests pin stays: steps 7, 8 and 9 and their sentences (`test_framework_update_check_texts.py`,
`test_framework_follow_texts.py`, `test_framework_settings_texts.py`, `test_framework_update_issue_texts.py`); no test
pins step 3's branch text, and no new text names `config/delivery.json` or `config/gitlab.json`.

**`clients/claude/commands/work-issue.md`** Step 1 gains one bullet: "If X is labelled `framework-update`, it is an
update issue: Step 2 claims it with `python scripts/framework_update_issue.py take <X> --run-id <run id>` instead of
the claim verb (any exit but 0 stops with the SESSION verdict naming `take`'s line), and the agent definition's UPDATE
section replaces Steps 3 to 7 and Step 8's landing (a returned PR is re-claimed with `take <X> --run-id <run id>`);
Step 8's close-out, on the branch `framework-update-<tag>`, and its SESSION verdict follow, also where UPDATE says
refresh → LOAD_ISSUES." Without it, `/work-issue` would claim an update issue with `start-issue` and bypass the
branch lock (AC-4.9). Kiro has no `work-issue`.

UB-2: SELECT acts only where a worker selects, and UPDATE writes only its worktree, its branch, its PR and its issue,
and this machine's main checkout only through update.txt step 9's guarded fast-forward.

### D12 — The command and its texts (AC-6.1 to AC-6.4)

**`clients/claude/commands/framework-update.md`**, frontmatter:

```
---
description: Answer or steer the framework update from any session — status, approve, skip, hold, release, or mode auto|ask|off (a settings PR).
argument-hint: "[status | approve [N] | skip [N] | hold | release | mode auto|ask|off]"
disable-model-invocation: true
allowed-tools: Read, Write, Edit, Bash, Grep, Glob
---
```

The body: `$ARGUMENTS` names the subcommand, empty meaning `status`; each runs `python scripts/framework_update_issue.py
<verb> [N]` from the project root, and the command prints its line verbatim with what its status means (D1). `mode
auto` runs `mode auto` and, when it exits 0, `approve` without N, which also re-admits an update that needs the
operator (AC-2.3); its no-update-issue status is no failure, so the question's third answer approves the waiting
release (D3). After `mode` prints a settings PR, the command drives it as the orchestrator's PR section steps 5 and 6
and QUEUE drive a PR: its CI awaited with the wrapper's bounded foreground wait, a red run fixed in one pass in a
worktree of that branch (removed, with its local branch, once its fix is pushed), then merge or enqueue per `python
scripts/framework_settings.py get delivery.merge`, the branch deleted after the landing. A busy status (12) is run
again once; `fail` is the update run's verb, not offered here. The command never takes or applies an update, never
asks a question (it is the operator's answer), and names the list-lag limit of D7.

It is not a main-session command for `test/test_session_title.py`: the operator answers from any session, one already
working issues included, and a rename would replace that session's title; it names no `mcp__ccd_*` tool, so the
frontmatter test passes. `disable-model-invocation: true` keeps the model from invoking the operator's answer itself.

**`clients/kiro/prompts/framework-update.md`**: no frontmatter; `# Framework-Update — answer or steer the framework
update (Kiro)`, the counterpart sentence of the other prompts ("Kiro counterpart of the Claude Code `/framework-update`
command (`clients/claude/commands/framework-update.md`). Installed to `.kiro/prompts/framework-update.md` and invoked in
Kiro CLI as **`/framework-update <subcommand>`** in V3 and **`@framework-update`** (status only) in the other CLI
engines. The Kiro IDE reaches the same body through the `framework-update.kiro.hook` `userTriggered` hook."), a `---`
rule, then the same mapping from `$ARGUMENTS`, `.kiro/` paths and steering names. With no argument — the `@` form on
engines that interpolate none, the IDE hook — it runs `status` and lists the subcommands to name in the next message.

**`clients/kiro/README.md`**: a Contents row (`framework-update.md` | `/framework-update <subcommand>` (CLI V3) /
`@framework-update` (other CLI engines) / "Framework Update" hook (IDE) | `/framework-update`
(`clients/claude/commands/framework-update.md`)), the copy line in the Install block, and the first section's "The
prompts here read no argument" restated: "`framework-update` reads its subcommand from `$ARGUMENTS`; the others read
none", keeping "runs as `/name`" and "takes `$ARGUMENTS`" (`test_release_install_instructions.py`).

**`prompts/setup-kiro.txt`**: 8A.5 copies `framework-update.md` and adds a prose paragraph; a new `#### 9.4d
framework-update.kiro.hook` (name "Framework Update", a description, trigger `userTriggered`, action `askAgent`,
prompt "Read `.kiro/prompts/framework-update.md` COMPLETELY and execute it exactly as written, with no subcommand:
run `status` and name the subcommands."); the appendix "### Reusable prompts (PART 8A.5)" a bullet, and the report
template's prompt list the name.

**`prompts/setup-claude.txt`**: Part 6.1 a prose paragraph and the copy line
`cp clients/claude/commands/framework-update.md .claude/commands/`; the APPENDIX's commands line names
`/framework-update`. Part 13.1's counts ("FOUR narrower entry points", "All five") stay: the command is no entry point
of the orchestrator.

### D13 — Docs (AC-6.5)

- `docs/framework-update-check.md` "Files": the `held` row's "Written by" adds `skip` (`skipped`), the `in-progress`
  row's adds `approve`; "Writers" keeps its sentence and phrases (`test_docs_name_the_script`) and names `approve` and
  `skip` among the update steps.
- `docs/forLLMConsumption.md`: the layout bullet of the update steps names the new verbs, the four labels and the
  update run, under its cap.
- The script's docstring: USAGE, EXIT STATUS, OUTPUT, THE STEPS, RECORDS, LABELS and THE FORGE (one label per
  `label-remove` call, the issues `skip` and `release` close, the PRs `skip` closes, the one branch it deletes) for
  every verb (D1, D10).

## Testing Strategy

Affected tests through `python scripts/run_tests.py <paths>`; the suite is CI's. Property-based tests (hypothesis)
only where a criterion quantifies over a domain: the target choice of `approve` and `skip` over sets of open issues
and labels (AC-2.3, AC-2.4), and `release` over sets of open issues carrying the hold label (AC-3.5). Example
tests otherwise.

- `src/payload/test/test_framework_update_issue.py`, extended on #93's fake `UpdateForge` (records every call,
  answers from a model of issues, labels, claims, PRs and branches) and real git against local bare repositories: every
  D3 to D9 branch, the records and their absence, the lock busy path, each new status and line, call order where D4 to
  D7 fix it; `GitHubUpdateForge` and `GitLabUpdateForge` against a recording `WrapperRunner`, each new operation sending
  exactly its D2 row; `mode` against a bare remote holding a trunk with `config/framework.json`, the project clone's
  config holding `user.name`, `user.email` and `commit.gpgSign false` (the worktree, the file's bytes at the pushed
  branch, the trunk unchanged, `git worktree list` back to the clone alone, a refused push and a failed `set_value`
  leaving no worktree and no PR call). Its `ALL_LABELS` gains `framework-update-needs-operator`, so #93's rows that
  compare the `label create` names to it expect four.
- `src/hooks/tests/test_gate_filing.py`, a characterization row (the gate is unchanged, so it passes before any IMPL):
  the hold issue's body, written into the test as text, is allowed through `assert_verified_allow`;
  `test_framework_update_issue.py` compares the create body to the same literal (AC-3.4).
- `test/test_framework_update_command_texts.py` (new): phrase checks in the style of
  `test/test_framework_update_issue_texts.py` for D11 and D12: SELECT names `framework-update-needs-operator`, and its
  exit 0 names UPDATE and `CURRENT_ISSUE`, not `applies no release`; UPDATE names the own-session sentence, the worktree
  command, `update.source_url --trunk`, the pin, `Refs #<N>`, the one-pass fix, `hold-check` with the read of N before
  the merge and the enqueue, the outcomes of D11 item 6, `delivery.verification`, a return re-taken with `take`, step
  2's returned work, the push before `fail <N> --run-id`, and `A red CI run is not this case`; update.txt step 3 names
  the update run's branch and keeps `framework-update-<YYYYMMDD>`; `work-issue.md` Step 1 names `take <X> --run-id`,
  the UPDATE section in place of Steps 3 to 7 and Step 8's landing, a returned PR re-claimed with `take <X> --run-id`,
  and Step 8's close-out on the branch `framework-update-<tag>`; the command's frontmatter, its six mappings and the
  empty `status`, and AC-6.2's settings-PR drive (the bounded wait, the one-pass fix, `delivery.merge`); the Kiro
  prompt, README row and Install line, 8A.5, 9.4d and the appendix; setup-claude Part 6.1's copy line and the APPENDIX;
  the docs' verbs.
- Unchanged and passing: `test/test_framework_update_issue_texts.py`, `test_framework_update_check_texts.py`,
  `test_framework_follow_texts.py`, `test_framework_settings_texts.py`, `test_release_install_instructions.py`,
  `test_session_title.py`, `test_layout.py`, `test_selection_dependencies.py`, `test_wrapper_verb_instructions.py`,
  `src/payload/test/test_framework_update_check.py`, `src/hooks/tests/test_framework_update_line.py`.

## End-to-end check

`test/forge/forge_framework_update_ask.py` (GitHub) and `test/forge_gitlab/forge_framework_update_ask.py` (GitLab),
collected by the forge suites' own `pytest.ini`, run by CI's `forge` and `forge-gitlab` jobs on every pipeline
(`always-test-e2e.md`); locally `python scripts/run_tests.py --workers 1 test/forge` and `test/forge_gitlab` with the
test token. No human step. New modules, not steps of `forge_framework_update.py`: that module's steps share state in
order (#93 DL-018) and its step 4 closes the newest tag's issue, which reads as a skip of that tag in the session's
repository, and it runs in `auto`. The new modules reuse its machinery — the module fixture's shape, `_invoke_together`
of `test/forge/ephemeral.py` with one working directory per process, the bounded re-list of a label's issues (#93
DL-024) — through each suite's support module as that module does.

Setup once for the module, in the session's ephemeral `sff-test-*` repository: a local bare framework source holding
three annotated release tags, all newer than the other module's; machines A and B made as there, under directory
names of its own, each with `COMMIT_IDENTITY`'s entries in its local git configuration; in A, one commit of the marker
naming the oldest tag and `config/framework.json` with `delivery.host`, `delivery.trunk`, `update.mode` `ask` and
`update.source_url` (GitLab: also `gitlab.hostname` and `gitlab.project_id`), pushed; A's result file `available
<middle tag>`. The steps, one test each, in file order, each on the state the one before left:

1. `test_ask_mode_files_the_question`: `file` in A exits 0 `created`; the issue carries `framework-update` and
   `framework-update-awaiting-approval`; its body holds `## Question` with the three answers and the middle tag's
   first note line in a code span; A's record is `in-progress`, waiting.
2. `test_waiting_issue_is_not_taken`: `take N` in A exits 17 `waiting #N: framework-update-awaiting-approval`;
   `claim-check N` exits 3; the branch is absent.
3. `test_approve_from_the_other_machine`: `approve` in B exits 0; N carries `framework-update` alone; the approval
   comment is listed; B's record is `in-progress`, not waiting.
4. `test_approved_issue_becomes_a_pr`: `take N` in A exits 0 with the branch at the trunk's tip; the test commits on it
   in A, pushes, and opens its PR through the wrapper (`create-pr --base`, GitLab `mr create`); B's result file
   `available <newest tag>`, `file` in B exits 0 `in-progress <middle tag>: issue #N (waiting for its PR)`, B's record
   is `in-progress` with N and the middle tag, and N's title is unchanged.
5. `test_status_names_mode_hold_issue_and_record`: `status` in A names `mode ask`, no hold, `#N <middle tag> ready,
   claimed` and A's record.
6. `test_mode_opens_a_settings_pr`: `mode ask` in A exits 0 with the already line; `mode auto` exits 0 naming a PR;
   that PR is open from its branch to the default branch, the branch's `config/framework.json` holds `update.mode`
   `auto`, the trunk's still `ask`, and A's `git worktree list` names A's clone alone; the test closes the PR and
   deletes its branch in a `finally`.
7. `test_hold_and_release_on_the_update_issue`: `hold` in B exits 0 naming N; `hold-check` in A exits 11; `release`
   in B exits 0; N lacks the hold label; `hold-check` in A exits 0.
8. `test_failed_update_waits_for_the_operator`: `fail N --run-id <A's> --host <A's> --reason <text>` in A exits 0; N
   is open, carries `framework-update-needs-operator` and the fenced reason; `claim-check N` exits 3; the branch is
   present; `take N` in B exits 17 `waiting #N: framework-update-needs-operator`.
9. `test_skip_closes_pr_branch_and_issue`: `skip N` in B exits 0; step 4's PR is closed, the branch absent (`git
   ls-remote --exit-code` exits 2), N closed with the skip comment; B's record `held` `skipped`.
10. `test_hold_without_update_issue`: `hold` in A creates `Framework updates held`, labelled `framework-update-hold`
    alone, its body opening with the three provenance lines; `hold-check` exits 11; `release` closes it; `hold-check`
    exits 0.

On GitHub, before each verb that reads a label's list after a write of that label, the test first awaits that list
with the bounded re-list until it is in the state the verb must read, as `forge_framework_update.py` step 2 does:
`approve` (step 3: N in the open `framework-update` list); step 7's `hold-check`s and `release` (N in, then out of,
the open hold list); step 10's `hold` (N out of the open `framework-update` list), `hold-check` and `release` (the
hold issue in, then out of, the open hold list).

The module runs after `forge_framework_update.py` in file order, which both suites need: that module's checks count
closed update issues, and GitLab's `update_world` refuses any. Its setup asserts only that no update issue is open and
no hold is on, and it leaves neither. No workflow is pushed, so neither PR runs CI. The update run's agent part
(UPDATE) is proved by the text tests; its deterministic parts — `take`, `hold-check`, `fail`, `skip` — are these steps.

## Correctness Properties

- AC-1.1, AC-1.2: oracle — the body's `## Question` stands between the provenance lines and `## Releases crossed`
  and holds at most five lines, the first naming the tag, the branch, the span and the installed tag, then the three
  answers in order; no line starts with `/`; the span's fence is longer than every backtick run of the note line.
  Cases: a note line with backtick runs, one starting with `/close`, one with `@someone`, an empty message.
- AC-1.3: oracle — `auto` create: `## Ask`, no `## Question`, `framework-update` alone; retarget in `auto` of an issue
  still labelled: the question; of an unlabelled issue: `## Ask`, no `## Question`; in `ask`: the question. Lines and
  records as #93's tests state them (UB-3).
- AC-1.4, AC-4.1 to AC-4.9, AC-5.1, AC-5.2, AC-6: text tests above.
- AC-2.1, AC-2.2: oracle — the comment call precedes each label removal, one removal per carried label, none for a
  label N lacks, the record bytes; nothing written for neither label but the record.
- AC-2.3, AC-2.4: property — over any set of open issues with any labels (update issues, decoy titles, the hold issue,
  a waiting-labelled issue without `framework-update`), `approve` without N acts on the lowest update issue carrying
  either label and `skip` on the lowest update issue, and neither touches any other issue; none qualifying → 18, no
  call beyond the list, the result file's bytes unchanged.
- AC-2.4: oracle — call order: PR closes, the branch read, its deletion when present only, comment, close, record.
- AC-2.5, AC-5.3: oracle — N closed, labelled otherwise, or titled otherwise → 18, no write.
- AC-2.6: oracle — a held lock: `approve`, `skip` exit 12 with no call and no write; `fail`, `hold`, `release`,
  `status`, `mode` run while it is held.
- AC-3.1 to AC-3.3: oracle — as the Testing Strategy's `mode` cases; the PR call names the branch and
  `delivery.trunk`. The empty lease and a refused push are observed together: with `utc_stamp` patched to a fixed stamp,
  a branch of that name pushed to the bare remote first makes `mode` exit 1, that branch's commit unchanged, with no
  worktree and no PR call.
- AC-3.4, AC-3.6: oracle — an existing hold: no write; else the label on the lowest open update issue; else a create
  with `HOLD_TITLE`, the hold label alone and the `HOLD_BODY` text; `src/hooks/tests/test_gate_filing.py` allows that
  text, written into the test, through `assert_verified_allow`, as #93 proves the update body; no record in any case.
- AC-3.5: property — over any set of open issues carrying the hold label, exactly those titled `HOLD_TITLE` are
  closed and every other loses only the hold label.
- AC-3.7: oracle — the line for: no update issue; one waiting, one needing the operator, one ready; claimed and
  unclaimed; a hold; no record and each record state; no write.
- AC-5.3, AC-5.5: oracle — `ensure_labels`, then the label, then the comment with the fenced reason, then the release
  with R and H; no close, no branch call, no record; `labels` sends four creates.
- AC-5.4: oracle — needs-operator: 17 with its line, no claim, no push, no record; the waiting label's line unchanged.
- AC-7.1: the end-to-end check above.
- UB-1: text — update.txt keeps step 1's pin, the date-named branch and step 8's "merge only when it exits 0 or 13".
- UB-2 to UB-7: the existing tests named in the Testing Strategy unchanged and passing; no wrapper file in the diff
  (UB-5); no comment read by any verb (UB-7: the fake records no comment-list call).

## Security Considerations

- Tokens: the script reads no credential; the wrappers read theirs, git pushes with the project's credential (#93).
- Fetched code: the update run follows `prompts/update.txt` of `<tag>` and installs `<tag>`'s files from
  `update.source_url`; no step verifies that `<tag>` is the operator's release (signing is out of scope). In `auto`
  under `delivery.merge` `direct` such a tag is applied and merged with no person in the loop; `ask`, the hold and the
  release-age delay (`update.minimum_release_age_days`) are the operator's brakes.
- Untrusted input: a tag message's first line is set in a code span (D3) and the `--reason` text, passed in single
  quotes, in a fence (D6), so neither renders as a mention, a link or a GitLab quick action, nor is expanded by Bash;
  issue titles count only through `TITLE_RE` and the exact `HOLD_TITLE`; every subprocess is an argv list, and no
  forge text reaches a ref name but a validated tag.
- Destructive operations: `skip` closes the open PRs of, and deletes, `framework-update-<tag>` alone; GitHub keeps a
  closed PR's branch restorable ("You can restore the head branch of a closed pull request", docs.github.com,
  "Deleting and restoring branches in a pull request"), and the PRs close before the branch goes; `release` closes
  only hold issues; `mode` pushes only a new branch with the empty lease. No verb force-pushes, writes a whole label
  set, merges, or closes an update issue but `skip`.
- Authority: `approve`, `skip`, `hold`, `release` and `mode` are the operator's answers; the command carries
  `disable-model-invocation: true` and no rule or agent text tells an agent to run them; the update run runs
  `hold-check` and `fail` only. Nothing refuses an agent that runs them anyway (Residuals).
- `call`: `pulls/update` and `ai-coding#update-a-merge-request` are outside both wrappers' gated and destructive sets
  (D2). Bandit: the new subprocess calls carry #93's `nosec B603` justifications.

## Operability

- Run again, each verb converges: `approve` finds nothing waiting; `skip` of a closed issue exits 18; `hold` finds its
  hold; `release` finds none; `mode` finds the mode once merged, and before that opens a second PR the operator may
  close.
- A failure partway: `approve` keeps a label to remove; `skip` leaves N open until its last writes; `fail` leaves the
  claim to the close-out; `mode` removes and prunes its worktree in all cases, and a push followed by a failed PR
  create leaves the branch on the remote, named on standard error (Residuals).
- `status` answers whether updates are paused, and why. An update that needs the operator shows "needs the operator";
  `approve N` retries it on its kept branch, `skip N` ends it.
- A landed update is rolled back by an ordinary revert PR; every machine's `file` then reads the tag as skipped from
  the closed N (#93 `Filing._skipped`), so no machine re-applies it until N is reopened.
- A hold that `hold` put on the update issue ends when that issue closes (a `skip`), since every hold read lists open
  issues only (#93 AC-4.1).

## Files

| File | Change |
|---|---|
| `src/payload/scripts/framework_update_issue.py` | the verbs, the forge operations, the question, the refusal, the fourth label, the docstring (D1 to D10) |
| `clients/claude/agents/issue-work-orchestrator.md`, `clients/kiro/agents/issue-work-orchestrator.md` | SELECT, UPDATE (D11) |
| `clients/claude/commands/work-issue.md` | Step 1's update-issue bullet (D11) |
| `prompts/update.txt` | step 3's update-run sentence (D11) |
| `clients/claude/commands/framework-update.md`, `clients/kiro/prompts/framework-update.md` | new (D12) |
| `clients/kiro/README.md`, `prompts/setup-kiro.txt`, `prompts/setup-claude.txt` | rows, copy lines, prose, 9.4d, appendices (D12) |
| `docs/framework-update-check.md`, `docs/forLLMConsumption.md` | Files, Writers, map (D13) |
| `src/payload/test/test_framework_update_issue.py` | extended (Testing Strategy) |
| `test/test_framework_update_command_texts.py` | new: text tests |
| `src/hooks/tests/test_gate_filing.py` | the hold issue's body allowed (AC-3.4) |
| `test/forge/forge_framework_update_ask.py`, `test/forge_gitlab/forge_framework_update_ask.py` | new: the end-to-end check |

No wrapper, hook or check source file changes, and no toolchain file (`scripts/`, `.claude/` outside this spec, `.github/`,
`.kiro/`, `CLAUDE.md`, `config/toolchain.json`).

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1, AC-1.2 | D3 | `test_framework_update_issue.py::test_waiting_issue_body_holds_the_question`; `forge_framework_update_ask.py::test_ask_mode_files_the_question` |
| AC-1.3 | D3 | `test_framework_update_issue.py::test_body_has_question_exactly_when_waiting` |
| AC-1.4 | D11 | `test_framework_update_command_texts.py::test_update_run_asks_nothing` |
| AC-2.1, AC-2.2 | D4 | `test_framework_update_issue.py::test_approve_comments_then_removes_carried_labels`; e2e step 3 |
| AC-2.3 | D4 | `test_framework_update_issue.py::test_approve_without_number_takes_lowest_waiting` (property) |
| AC-2.4 | D5 | `test_framework_update_issue.py::test_skip_closes_prs_deletes_branch_then_closes` and `::test_skip_without_number_takes_lowest` (property); e2e step 9 |
| AC-2.5, AC-2.6 | D4, D5, D10 | `test_framework_update_issue.py::test_operator_steps_refuse_non_update_issue`, `::test_busy_lock_does_nothing` |
| AC-3.1 to AC-3.3 | D9 | `test_framework_update_issue.py::test_mode_opens_settings_pr_from_detached_worktree`, `::test_mode_failure_leaves_no_worktree`; e2e step 6 |
| AC-3.4, AC-3.6 | D7 | `test_framework_update_issue.py::test_hold_labels_update_issue_or_creates_hold_issue`, `test_gate_filing.py::test_hold_issue_body_is_allowed`; e2e steps 7, 10 |
| AC-3.5 | D7 | `test_framework_update_issue.py::test_release_closes_hold_issues_and_unlabels_others` (property); e2e steps 7, 10 |
| AC-3.7 | D8 | `test_framework_update_issue.py::test_status_line`; e2e step 5 |
| AC-4.1 to AC-4.7, AC-5.1, AC-5.2 | D11 | `test_framework_update_command_texts.py::test_select_skips_needs_operator`, `::test_update_section_applies_the_release`, `::test_update_merges_only_after_hold_check_and_issue_read` |
| AC-4.8 | D11 | `test_framework_update_command_texts.py::test_update_prompt_names_update_run_branch` |
| AC-4.9 | D11 | `test_framework_update_command_texts.py::test_work_issue_takes_update_issue` |
| AC-5.3 | D6 | `test_framework_update_issue.py::test_fail_marks_comments_then_releases`; e2e step 8 |
| AC-5.4 | D6 | `test_framework_update_issue.py::test_take_refuses_needs_operator`; e2e step 8 |
| AC-5.5 | D6 | `test_framework_update_issue.py::test_labels_creates_four` |
| AC-6.1, AC-6.2 | D12 | `test_framework_update_command_texts.py::test_command_maps_every_subcommand` |
| AC-6.3, AC-6.4 | D12 | `test_framework_update_command_texts.py::test_kiro_prompt_and_install_texts`, `::test_setup_claude_installs_command` |
| AC-6.5 | D13 | `test_framework_update_command_texts.py::test_docs_name_the_verbs`, `test_framework_update_issue.py::test_docstring_states_every_status` |
| AC-7.1 | End-to-end check | `forge_framework_update_ask.py` (both forges), steps 1 to 10 |
| UB-1 | D11 | `test_framework_update_command_texts.py::test_hand_run_keeps_date_branch`, existing update.txt text tests |
| UB-2, UB-6 | D11 | `test_framework_update_issue_texts.py::test_select_takes_update_issue_first` unchanged; `test_framework_update_command_texts.py::test_select_skips_needs_operator` |
| UB-3 | D3, D6 | #93's tests in `test_framework_update_issue.py` and `forge_framework_update.py` unchanged, except `ALL_LABELS` in `test_framework_update_issue.py`, which gains `framework-update-needs-operator` (AC-5.5) |
| UB-4 | D10 | `test_framework_update_check.py`, `test_framework_update_line.py` unchanged |
| UB-5 | Files | the wrappers' existing tests unchanged; no wrapper file in the diff |
| UB-7 | D4 to D8 | `test_framework_update_issue.py::test_no_verb_reads_comments` |

## Residuals

- The shipped paths gate: pending the operator's answer to Q-001 (re-tiered or extended on "ship").
- Approval by a comment from the operator's account: #128 (DL-005).
- No gate refuses an agent that runs an operator's verb; one shared login hides who ran it (#128): findings-ledger row.
- Other machines' start lines lag an `approve` or `skip` until their next check, `take` or tag: findings-ledger row.
- The session start names an update issue that needs the operator as in progress (#90's records): findings-ledger row.
- github.com's list lag can hide a fresh `hold`, `release` or close (#93 DL-024): ledger row "update-step list reads".
- Release authenticity: no step proves `<tag>` is the operator's release; signed tags stay open (report section 9).
- `take` does not check whether the trunk already carries the tag: #93's findings-ledger row.
- A settings branch whose PR create failed stays on the remote, and a retry pushes another: findings-ledger row.
- The update run's clone does not apply `url_refusals`, and a `'` in `update.source_url` ends item 3's single quotes; `skip` sends GitHub no `not_planned`: findings-ledger rows.
