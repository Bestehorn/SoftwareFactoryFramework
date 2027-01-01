# Delivery — how a change lands, deploys and is verified (the contract after "PR CI is green")

Installed at `.claude/docs/delivery.md`. NOT auto-loaded: `/work-issue`, the issue-work orchestrator and
`/close-session` read it at their PR step. Mechanism: `scripts/merge_steward.py` (header docstring), the CI
templates under the framework's `templates/ci/`, the `merge-steward`, `session-verdict`, `archive-after-verdict`
and `stop-failure-recorder` gates. Why it
has this shape: `docs/reports/delivery-redesign-2026-10-26.md` in the framework repository.

## 1. The modes (`delivery.merge`, `delivery.verification`)

| `merge` | `verification` | After PR CI is green the worker… | Who merges | Who verifies after the deploy |
|---|---|---|---|---|
| `steward` | `watcher` | **enqueues, waits until it LANDS, hands off the post-deploy check** | the merge steward | the verdict watcher (deploy pipeline's last job) |
| `steward` | `none` | **enqueues and waits until it lands** (the landing verifies and closes) | the merge steward | nobody: the landing is the final verdict |
| `direct` | `watcher` | merges, records the landing, **hands off the post-deploy check** | the worker | the verdict watcher |
| `direct` | `session` | merges, waits for the trunk pipeline and its post-deploy check, closes | the worker | the worker (the pre-2026-10-26 lifecycle) |

Unset = `direct` + `session`. Run `python scripts/framework_settings.py get delivery.merge` (and
`get delivery.verification`) at the PR step; never guess the mode; `python scripts/framework_settings.py schema --json`
lists every key.
"PR" means a GitLab merge request on GitLab, and `#n` its `!iid` (the steward's machine lines keep the literal `PR #<n>` form on both hosts).

A no-commit install has no row. The session opens the pull request, waits for every CI run of its head, and ends at
`pull request open — target CI green`; the maintainers merge, and neither setting is read.

## 2. What the worker does before the push (everything the PR must carry)

- The evidence (`evidence/REPORT.md`, the wave captures), the ledger rows (`memory_compile.py ledger add`), the
  docs, the issue checklist ticked for every item that is DONE — all committed BEFORE the single push. Nothing
  is pushed to the trunk after the landing: no evidence PR, no ledger PR (measured: 40 % of one project's PRs
  were such follow-ups, each cancelling a real change's trunk run).
- Checklist items that only a deploy can prove get the literal suffix `(post-deploy)` — e.g.
  `- [ ] the dev smoke check passes (post-deploy)`. The watcher ticks exactly those after a green post-deploy
  check; every other item must be ticked by the worker, or the issue is not closed (§5).
- The PR body names its issue(s) with `Refs #N` (a list: `Refs #12, #13`; a project may name other words in
  `delivery.steward.reference_keywords`) — the ONLY form the steward reads as a reference; anything else is a mention,
  and a mentioned issue is never landed, verified or returned. NEVER a closing keyword (`Closes`/`Fixes`/`Resolves`/`Implements #N`, in the PR description or in
  any commit message on the branch) under `watcher` verification: the host would close the issue at landing,
  before the deploy check, and the steward refuses the PR. `Depends-on: #<PR>` lines order dependent PRs.
- An issue delivered by several PRs carries one `merge-steward: queued PR #<n>` line per PR; the watcher
  verifies it only when every one of them has landed.
- The spec push (`ci-owns-the-test-suite.md`) carries the issue branch with the reviewed spec at spec approval,
  opens no PR or MR and starts no CI wait; the PR opens after the batch push as the bullets above describe. On
  GitLab whether that push starts a branch pipeline is a per-project setting, the project's `workflow:rules`
  (docs.gitlab.com/ci/yaml/workflow); branch pipelines run by default (docs.gitlab.com/ci/pipelines/pipeline_types),
  and on GitHub a workflow whose `on: push` filters admit the branch does the same. Nobody waits for it.

## 3. Queue, landing, hand-off (`merge: steward`) — the session owns its PR until it LANDS

1. PR CI green on the PR head (a red run is fixed in one pass, `ci-owns-the-test-suite.md`).
2. `python scripts/<wrapper>.py enqueue-pr <n>` — it refuses (exit 4, reason printed) unless the queue would
   accept the PR now; fix the reason, do not work around it.
3. Post the queued note on the issue with these two machine-read lines verbatim, and APPEND `Phase: QUEUED`
   (`Status: IN_PROGRESS` stays) — QUEUED is not a release:
   ```
   merge-steward: queued PR #<n>
   merge-steward: claim-started <the ISO-8601 time the claim was taken>
   ```
4. Wait for the landing: `python scripts/<wrapper>.py wait-landed <n> --timeout-seconds 540` in the
   FOREGROUND (Bash `timeout` 600000), re-issued while it exits 11 (still queued; it prints the queue state).
   It nudges at most one due steward tick per call; the session never dispatches the steward or a deploy.
   - exit 0 `landed <sha>` → step 5.
   - exit 10 — returned, the reason printed (`queue-failed`, `queue-conflict`, dequeued, closed): the steward
     released the claim, so re-claim the issue (`start-issue <issue> --run-id <run id>` /
     `issue start <issue> --run-id <run id>`, with the `RUN_ID:` of the run that claimed it as `<run id>`), fix every
     cause in
     ONE pass (a conflict goes to `code-merge-reviewer`), push once, PR CI green, enqueue again, wait again.
   - After 3 returns, or 3 hours of waiting: APPEND `AWAITING_USER: PR #<n> has not landed after 3 h — <queue
     state>` (or the return reason) and end with `SESSION: NEEDS YOU` (§7).
5. Landed. `verification: none`: the landing verified and closed the issue → `Phase: DONE`.
   `verification: watcher`: run `python scripts/<wrapper>.py check-handoff <issue>` — exit 0 only when every
   PR the issue queued has landed and every OPEN checklist item carries `(post-deploy)`; exit 4 prints what is
   still open, and that work is finished now, never handed off. Then post the hand-off note (the landing, the
   evidence path, what the post-deploy check must show) and APPEND `Phase: HANDED_OFF`; append `Phase: DONE` +
   `Status: COMPLETED` to `workflow_state.md`. The tracker claim (in-progress label, assignee) STAYS until the
   watcher verifies the issue. The issue-loop brake releases HANDED_OFF only when `check-handoff` exits 0.
6. Close out at once — a single-issue run runs the close-out checks as its last step, a loop run its HAND_OFF
   clean-up: worktree, local branch, per-worktree venv, local lock and temp residue go; the PR landed, so its
   remote branch goes too (the host's delete-on-merge setting, or `delete-remote-branch` / `delete-branch`).
   `CronDelete` the run watchdog (a loop: at DONE). Then the SESSION verdict (§7) with the issue as a
   `landed — deploy check pending` row.

`HANDED_OFF` releases a single-issue run (`MODE: SINGLE_ISSUE`) and NOTHING else. A loop (`/issues-work`,
`/auto-work`) does not wait at step 4: it APPENDS `QUEUED_PRS: #<a> #<b>` (the whole list; the last value
wins), cleans up the worktree (the PR branch stays on the remote; a return is fixed in a fresh worktree of
it), records `Phase: LOAD_ISSUES` and works the next issue; before DONE it runs step 4 for every queued PR,
then step 5 for each landed issue — the brake refuses a loop's DONE while `python scripts/<wrapper>.py
check-landed <QUEUED_PRS…>` (exit 0 all landed, 4 not: one line per PR) reports one that has not landed.

The steward batches queued PRs whose changed files do not overlap and defers a PR whose files overlap the batch
to the next one. Changes to the files of `delivery.steward.overlap_exempt_paths` do not count as overlap — by
default `docs/findings-ledger.md`, `docs/lessons-learned.md` and `docs/archive/*.md`, so PRs that each append a
ledger row share a batch. Each entry is a path from the repository root whose `/`-separated parts are matched one
by one, case-sensitively, with the wildcards `*`, `?` and `[...]`. A project lists there only files git merges
without conflict (`merge=union` in `.gitattributes`); one without those lines sets it to `[]`. A framework release
older than this key refuses it as unknown (exit 2), so a downgrade removes it from `config/framework.json` in the
same change.

Up to `delivery.steward.batches_in_flight` (default 2) batches are in flight at once, each built on the last train of
the one before and landed only once that one landed in full, so every landed commit is a commit CI tested. A batch
whose predecessor lands only in part, or nothing, is built again on the new trunk in the same tick, at the cost of
its CI runs. A PR whose files overlap a PR in flight waits for a later batch. Up to `batches_in_flight × batch_size`
train runs (`batches_in_flight` with `parallel_trains` false) and one solo retry run are in flight at once, which the
project's CI either runs at once or queues, and a queued run's wait counts toward `train_timeout_minutes`. The runs
of a batch abandoned while they still go are not cancelled (the steward deletes its branches only) and hold their
runners beside the runs of its rebuild. The value `1` keeps one batch at a time. A framework release older than
this key refuses it as unknown (exit 2), so a downgrade removes it from `config/framework.json` in the same change.

`merge: direct` + `verification: watcher`: merge per the recorded merge authority, then
`python scripts/merge_steward.py record-landing <n>` (it posts the landing line and the
`awaiting-verification` label), then steps 5–6.

Never keep a session alive to watch another issue or a deploy (a cron, a loop, a "check back later"): post
`reverify` or a note on the issue and end.

## 4. After the landing (the verdict watcher's, not the session's)

| Event | Who | Effect on the issue |
|---|---|---|
| PR lands (train green) | steward | comment `merge-steward: landed <sha> (PR #n, …)`, label `awaiting-verification` |
| PR's train red, a conflict, PR CI red, a closing keyword, a draft, a dependency closed unlanded | steward | the PR leaves the queue (`queue-failed` / `queue-conflict`); a first red train instead keeps it queued for one automatic retry (`queue-retried`), alone in its own train beside the next batch while the other queued PRs keep landing, and a failed retry leaves the queue; on leaving, issue `needs-rework`, claim released — the waiting session's `wait-landed` exits 10 |
| PR's train could not run CI to a result (no run, cancelled, timed out) | steward | the green trains ahead land; the PR stays queued for ONE retry, alone in its own train beside the next batch, then `queue-failed` when that retry is red or cannot run either |
| PR's head moved, it was dequeued or put on hold while its train ran | steward | not landed (its new commits were never tested); it stays as it is, the trains behind it are rebuilt |
| The batch a stacked batch was built on lands only in part, or nothing | steward | the stacked batches land nothing and are built again on the new trunk in the same tick; their PRs stay queued, unblamed |
| Green post-deploy check on a commit that CONTAINS the landing | watcher | `(post-deploy)` items ticked, `verified`; checklist complete → closed with time spent and the run; else `needs-closeout`, claim released; the environment's red streak ends |
| Red post-deploy check, the environment green before it | watcher | a red streak starts at that commit; the issues landed since the last green deploy and contained in it: `verification-failed` + `needs-rework`, claim released |
| Red post-deploy check during a red streak, on an issue that landed AFTER the streak began | watcher | stays `awaiting-verification` with ONE comment naming the streak — it landed into an environment that was already red, so it is not a suspect; the first green deploy containing it verifies it |
| GitHub deploy for a commit that is not the trunk's tip when its job starts (superseded by a newer landing, an old run re-run, or off the trunk) | the deploy job's `deploy-guard` step | none: nothing is deployed, the run ends red with `REFUSED: …` and no verdict follows; a superseded landing is verified by the tip's deploy, by ancestry |

Verification is by ANCESTRY (`git merge-base --is-ancestor <landing> <deployed>`): a deploy superseded by a
newer one loses no verdict, and no one waits for a deploy of their own commit. The steward keeps ONE open
issue labelled `delivery-status` whose body holds, per environment, the machine lines
`merge-steward: <env> last-green <sha> <ISO>` and `merge-steward: <env> red-since <sha> <ISO>` — the record
the red-streak rule reads. Nothing ever closes without a green deploy that contains the landing.

## 5. Picking work back up

`/issues-work` and `/auto-work` take issues labelled `needs-rework` or `needs-closeout` FIRST (they are open and
unclaimed again). A `needs-rework` issue starts from the comment that returned it: read every failing job, fix
in a fresh worktree off `origin/<trunk>`, push once, PR CI green, enqueue. A `needs-closeout` issue only needs
its open checklist items finished and the issue closed (RESOLVE). If a red deploy is not caused by your change,
say so on the issue with the evidence, append the `reverify` label, and leave the deploy to the steward —
sessions never re-run, cancel or dispatch trunk, steward or deploy runs (one owner for trunk health).
`/close-session` treats an issue whose PR LANDED and whose open items are `(post-deploy)` only as the session's
work done; a queued, unlanded PR is not done.

The queue lives on ONE host, `delivery.host`. A second host kept as a read-only archive or
mirror has no queue: its wrapper's delivery verbs refuse (exit 2), and a PR is opened and enqueued on the
primary host only.

## 6. Labels (created once per repository; names configurable as `delivery.steward.<name>_label`)

`queue`, `queue-failed`, `queue-conflict`, `queue-retried`, `do-not-merge`, `awaiting-verification`,
`verified`, `verification-failed`, `needs-rework`, `needs-closeout`, `reverify`, `delivery-status`.

## 7. How a session ends — the SESSION verdict

The last message of every registered work run is the SESSION verdict — the issue-work orchestrator's "The
SESSION verdict" section is the binding form; `/close-session` uses the same head over its nine-row table:

```
SESSION: CAN CLOSE — 1/1 issues delivered · tasks 9/10 (1 post-deploy) · 0 filed

| Issue | Now | Tasks | PR | Next |
|---|---|---|---|---|
| #1445 | landed — deploy check pending | 9/10 | #1532 landed | watcher |
```

`CAN CLOSE` iff every row is `closed`, `landed — deploy check pending` or `filed` (in a no-commit install also
`pull request open — target CI green`), nothing waits for the operator, and the close-out is done; `NEEDS YOU — <the one decision or action>` iff a substantive
`AWAITING_USER` is recorded; `NOT DONE — <what is left and who has it>` otherwise. Nothing after the table.
The `session-verdict` Stop gate refuses a released run's turn-end without it; in the Claude desktop app the
`wrap_up` recap repeats the SESSION line verbatim and the closing message IS the block.
