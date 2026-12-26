# Self-update across machines: settings, the check, one updater, ask or auto (2026-12-20)

Discussion report; nothing was changed. It continues
[framework-self-update-2026-11-29.md](framework-self-update-2026-11-29.md) (cited as "the November report"), which
covers the release format, the engine, the lock file and how customisations survive. This report covers what the
operator's 2026-12-20 prompt adds: a settings mechanism, the check marker, an ask-or-automatic switch, and how N
machines agree that exactly one of them updates and exactly one question reaches the operator. External facts come
from three research passes over fetched documentation and source; "(unverified)" marks what no fetched page
confirmed. "Inference:" marks reasoning.

## 1. The proposal in brief

1. **Three kinds of state, three homes.** Mixing them is what makes the problem look hard.

   | State | Example | Home | Reaches other machines |
   |---|---|---|---|
   | Project settings | update mode, check interval | a committed settings file, changed by PR | at their next fetch |
   | Machine state | "this machine checked at 09:14" | a file in the clone's shared git directory, never committed | never, and need not |
   | Live shared state | "an update to v… is being worked", "the operator approved" | the forge: one issue and one branch | at once |

2. **Settings.** One committed file with a schema shipped by the framework, read by code and by agents through one
   command. It holds `update.mode` (`auto`, `ask` or `off`) and `update.check_interval_hours` (default 24). Section 3.
3. **The check.** At most once per interval per machine, one credential-free `git ls-remote --tags`, guarded by a
   stamp and a lock so that parallel workers on the machine skip it. "Nothing new" stays local. Section 4.
4. **One update, one updater.** A machine that sees a new release looks for the open update issue; if there is none
   it creates it. The issue is the record and the place the operator is asked; a branch with a fixed name is the
   lock, because creating a branch is atomic on the forge and creating an issue is not. Section 5.
5. **Ask or automatic.** In `auto` the issue is an ordinary backlog issue and the next free worker takes it. In `ask`
   it carries the question and waits; the operator approves once, from any session on any machine. Section 6.
6. **The update never blocks work.** It runs as its own issue in its own worktree and ends in a PR. Other workers
   meet it only as a trunk that moved, which they handle at every sync already. Section 7.
7. **Every machine follows.** Each machine fast-forwards its main checkout at its next safe point. Section 8.

The operator's proposed route (an issue on the backlog that one worker takes) is kept. Two things are added to it:
the branch as the lock, and a rule for duplicates.

## 2. What other tools do

### 2.1 Self-updating developer tools (single machine)

| Tool | Interval and marker | Ask or auto | Not blocking | Lock |
|---|---|---|---|---|
| oh-my-zsh | `zstyle ':omz:update' frequency <days>`, code default 13; stamp file `.zsh-update` holding `LAST_EPOCH`, tested before any git call | `mode prompt\|auto\|reminder\|disabled`, default `prompt` | 2-second network timeout; an experimental background mode reports at the next prompt | `mkdir update.lock`; a lock older than 24 hours is removed |
| Homebrew | `HOMEBREW_AUTO_UPDATE_SECS`, default 86400; marker is the mtime of `.git/FETCH_HEAD` | `HOMEBREW_NO_AUTO_UPDATE`; no notify-only mode | none: it runs before `install` and others, the most criticised behaviour (discussions 578, 3305) | fail-fast file lock |
| update-notifier (npm) | `updateCheckInterval`, default one day; `lastUpdateCheck` in a per-package config file, written on success only | notify only: "We first tried automatic updating, which we discovered wasn't popular" | a detached child process checks; the result is shown on the next run | none needed: the check only writes a cache |
| Claude Code | checks "on startup and periodically"; interval not documented | `autoUpdatesChannel` (`latest`, or `stable` about a week old), `minimumVersion`, `DISABLE_AUTOUPDATER` | installs beside the running version; takes effect at the next start | per-version lock files; stale locks blocked updates (issues 15883, 15012) |
| Claude Code plugins | after the first message plus a random delay of up to ten minutes | `autoUpdate` per marketplace, settings entry over local toggle over default | the update lands on disk; a session takes it at `/reload-plugins` | not documented |
| APT periodic | one interval key per stage (`Update-Package-Lists`, `Download-Upgradeable-Packages`, `Unattended-Upgrade`); one stamp file per stage | which stages are non-zero | a system timer, never a foreground command | `flock` with a timeout |
| pre-commit | no automatic update: a committed `rev`, moved only by `pre-commit autoupdate` | — | — | — |

Patterns that carry over: an interval with a cheap local stamp tested before any network call; a ladder of separately
switchable stages (check, fetch, install, activate); a cooldown before a new release is taken (oh-my-zsh `cooldown`,
VS Code's 12-hour `extensions.autoUpdateDelay`, the `stable` channel); a pin and a floor; a random delay so that
machines do not check in the same second.

Patterns that do not carry over: a local stamp or lock says nothing to another machine (Claude Code's documentation:
a machine "can't see processes running on other machines"); a per-user preference file would give each machine its
own answer to "ask or auto"; updating the install in place changes files under running sessions.

### 2.2 Updates that arrive as pull requests

- **Renovate.** The choice lives in the committed `renovate.json`: `dependencyDashboardApproval` (approve before a PR
  exists), `automerge`, `prCreation`. One issue, the Dependency Dashboard, is found by exact title; every other open
  issue with that title is closed ("Closing duplicate issue" in its source). The dashboard is the record and the
  input: each checkbox carries a hidden marker that Renovate re-reads on every run. Branch names are deterministic
  (`renovate/<topic>`), and an existing branch means the update exists. `minimumReleaseAge` holds a release back. A
  PR closed unmerged means "ignore this version". Documented failure: a new dashboard on every run when the issue
  list came back empty (issue 12948), so the reconcile step is needed, not optional.
- **Dependabot.** `.github/dependabot.yml`; a `cooldown` with a documented 3-day default; no ask-or-auto setting
  (auto-merge is a separate workflow). A newer version closes the old PR with "Superseded by".
- **copier and cruft.** A committed answers file (`.copier-answers.yml`, `.cruft.json`) records the installed
  template version; the update is a three-way merge; `cruft check` exits 1 when behind. copier's `_migrations` run for
  every version between the old and the new one.
- **actions-template-sync.** The branch is named after the template commit; the run ends early when
  `git ls-remote --heads` finds that branch.
- **Nx, Angular, Rails.** A release carries its own migration steps, applied in version order across skipped
  versions, one commit per migration.
- **AI-agent frameworks.** Spec Kit (`specify … upgrade`, a manifest of file hashes, refuses to overwrite a changed
  file without `--force`), BMAD (`npx bmad-method update`, customisations in a reserved folder), Agent OS (replace the
  folder, then re-run the project install). All are manual, none goes through a PR, none coordinates machines.
  Inference: on the multi-machine part there is nothing to borrow from this group.

### 2.3 Machines that share only a forge

| Primitive | Atomic | Source |
|---|---|---|
| Creating a branch by push | yes: the push states the expected old value, and "if `<expect>` is the empty string, then the named ref must not already exist"; the server checks each ref at update time | git-push, gitprotocol-pack |
| Creating an issue | no: no unique title, no idempotency key on GitHub or GitLab; two machines can create the same issue | REST documentation of both |
| Adding a label or an assignee | no: additive and idempotent, or last writer wins; no conditional write on either forge | REST documentation of both |
| Creating a label | yes on GitHub (422 `already_exists`); GitLab 409 per older documentation (unverified on the current page) | GitHub REST troubleshooting |
| GitHub issue search | lags: a third-party report of a duplicate check missing an issue "for hours", fixed by using the list endpoint | triton PR 4534 |
| CI concurrency group, GitLab `resource_group` | yes, server-side; GitHub keeps one pending run and drops the rest, so the job must be idempotent | both CI documentations |

Fleet prior art: kured (a lock annotation naming its holder, an optional `--lock-ttl` after which another node takes
over, a manual release), Flatcar locksmith (a semaphore with named holders, no expiry, an operator `unlock`),
Rancher's system-upgrade-controller (one coordinator and a "done" label). A lock kept as a git branch is documented
by IBM's GitOps tooling with its caveat: a crashed holder leaves the branch and someone must delete it. Commit dates
are written by the client; only forge-side times (an issue's creation time) can be compared across machines
(unverified from a fetched page; standard git behaviour).

Inference: an issue alone cannot be the lock. Tools that use an issue as the single record (Renovate) create first
and reconcile after. The branch can be the lock but says nothing to a person. Using both is what Renovate does.

## 3. Settings: one mechanism for code and for workers

**Today.** There is no general mechanism. Each topic has its own committed JSON file with its own reader:
`config/delivery.json` (read by `hooklib.delivery_settings`, the wrappers and the merge steward, defaults for absent
keys), `config/gitlab.json`, `config/aws_accounts.json`, `config/toolchain.json`. Agents learn values from prose or by
reading the file. The fleet-keeper decisions add more settings (budget caps, stop-all, stacked batches).

**Proposed.**

| Piece | What it is |
|---|---|
| Schema | a file shipped with each release and owned by the framework: for every key its type, default, allowed values, one-line meaning and scope (`project` or `machine`) |
| Project file | `config/framework.json`, committed, holding only the values the project changed; an unknown key is an error, as in `delivery.json` |
| Machine file | `config/framework.local.json`, gitignored, accepted only for keys whose scope is `machine` (for example a per-host worker limit) |
| Accessor | one standard-library script: `get <key>` prints the value and where it came from (default, project, machine), `list --json` prints all, `set <key> <value>` validates and writes, `check` validates the files |
| Readers | scripts and hooks import the accessor's function; agents run the command and never parse a file |

Precedence is default, then project, then machine, the order git config and Claude Code settings use (later wins).
An update key is never machine-scoped, so no machine can answer "ask or auto" differently from the others.

**Reading the current value.** A machine whose checkout is behind would read an old value. The accessor therefore
reads project-scoped keys from the fetched trunk (`git show <remote>/<trunk>:config/framework.json`) when asked with
`--trunk`, and the updater asks that way before each step that cannot be taken back (claiming, merging). chess
already reads its delivery settings from the trunk copy for the same reason (the November report, step 0a).

**Changing a value.** `set` on a project key writes the file in a worktree and opens a small PR: the change is
reviewed by CI, recorded in history, and reaches every machine. That is how the switch synchronises. The cost is the
PR's CI time before it takes effect, which is why the hold below exists.

**The hold (decision 3).** Beside the committed mode, the label `framework-update-hold` on any open issue stops
updates at once on every machine: the updater lists open issues with that label before it claims and before it
merges, and stops if one exists. `/framework-update hold` puts the label on the open update issue, or on a new hold
issue when none is open; `/framework-update release` removes it. The hold pauses; it does not change the mode. A
status command names both places, so "why are updates paused" has one answer.

**Existing files (decision 7: one file from the start).** The keys of `config/delivery.json` and `config/gitlab.json`
move into `config/framework.json` as the namespaces `delivery.*` and `gitlab.*` in the release that introduces the
accessor. That is a breaking change for every project, so it needs three things. The release carries a migration step
that writes the new file from the old ones and deletes them. Every reader (`hooklib.delivery_settings`, both wrappers,
the merge steward, the CI templates that name the files) moves to the accessor in the same release. For one release
the accessor falls back to the old files when the new one is absent, because a machine or a CI run on an older trunk
still has them (proposal; whether one release is enough is open). Not moved: `config/toolchain.json` (the lock, written
by the engine, not a setting), the GitLab token (`config/gitlab.json` is gitignored and holds `token` beside
`hostname`, `project_id` and `in_progress_label`, per `templates/config/gitlab.json.template`; a secret cannot enter a
committed file, so only the other keys move and the token needs a home in `credentials/`: open, issue 91),
`config/aws_accounts.json` (the project's application configuration, read by
`src/aws_config.py`; proposal, open) and everything in `credentials/`.

**At install.** The install's single batched question (the November report 5.1 step 4) gains one line: update mode,
`ask` recommended.

## 4. The check

- **Who.** Whatever already runs deterministically on the machine. With the fleet keeper (decided 2026-12-15): the
  keeper's tick, which costs no model tokens. Until the keeper exists, and in projects without it: the steps that
  already use the network (the orchestrator's Remote Sync, `/continue-work`, `/close-session`). Never a hook.
- **Throttle.** A stamp file in the clone's shared git directory, where the CI-outage marker already lives, so every
  worktree and session of the clone sees it. A worker reads the stamp first; fresh means done, no network. A file
  lock (the primitive `suite_semaphore.py` already has for Windows and POSIX) stops two workers checking at once; the
  loser does not wait, it skips. The stamp is written only after a successful check, as update-notifier does. A
  random offset of up to an hour keeps N machines from checking in the same minute.
- **What.** One `git ls-remote --tags` against the framework URL, compared with the tag in
  `.claude/FRAMEWORK_COMMIT` (its third field since the 2026-12-20 promotion). No token, no API call. No installed
  file records that URL today (`config/toolchain.json` has `release_tag` and no URL key), so the check needs it
  added: a settings key or the lock's proposed `source` field (open, issue 90).
- **Result, kept beside the stamp:** current; available `<tag>`; available but held (cooldown not passed, release
  skipped, mode `off`). The session-start hook reads this file only.
- **`off`.** No check at all: the deterministic off switch. `ask` checks and files; `auto` checks, files and applies.
- **Cooldown.** `update.minimum_release_age_days` (decided: default 2, this repository 0) replaces the fixed ring
  schedule of the November report's decision 3 with one number per project. The age is counted from the tag's date.

Only "a release is available" is shared, by the issue of section 5. "I checked and found nothing" is not shared:
each machine's own check costs one small request a day, and sharing it would need a write to the forge per machine
per day for no gain.

## 5. One update across N machines

A machine whose check says "available `<tag>`" runs these steps. All of them are deterministic script steps
(`sff.py claim` in the November report's terms), not model judgement.

1. **Look.** List open issues carrying the label `framework-update` through the list endpoint, never the search
   endpoint. One exists for this tag or a newer one: record "update in progress, issue N" in the local result file
   and stop. Sessions on this machine now know without asking the forge again.
2. **Create.** None exists: create the issue with the exact title `Framework update to <tag>`, the label, the
   release notes of every release crossed, and a body the filing gate accepts. This needs a new `Origin` value
   (for example `framework-release`): an update is not an observed defect, and today's gate would refuse it.
3. **Reconcile.** List again. More than one open issue for the tag: the lowest number stays; each machine closes the
   one it created as a duplicate of it. Every machine applies the same rule, so they converge without talking to
   each other.
4. **Mode `ask`:** stop here; section 6. **Mode `auto`:** the issue is now ordinary backlog.
5. **Take.** A worker claims the issue with the normal claim verb (with the fleet: the ordered claim record), then
   pushes the branch `framework-update-<tag>` with the condition "must not exist". The push decides: if it is
   refused, another worker holds the update, and this worker releases its claim and returns to other work.
   `prompts/update.txt` names its branch by date today (`framework-update-<YYYYMMDD>`, with `-2`, `-3` when taken),
   which two machines can both create; naming it by tag is part of this step (issue 95).
6. **Stale holder.** The claim's lease and the fleet watch release a dead machine's claim as for any issue. The
   branch of a dead holder is taken over only when the issue shows no live claim, by a fast-forward push on top of it.

**A newer release while one is open.** Before the PR exists, the updater retargets: it retitles the issue and renames
nothing else (the branch is created at step 5). After the PR exists, that update finishes and the next check opens the
next issue. There is never more than one open update issue.

**Skipping a release.** Closing the update issue as "won't do" skips that tag, as closing a Renovate or Dependabot PR
does. Machines find the closed issue by label and tag and report "held". A newer release opens a new issue.

**A failed update.** A red PR is fixed like any red PR. An update that cannot be finished releases the claim and
marks the issue as needing the operator; no machine retries the same tag on its own.

**Alternative not recommended: a scheduled CI job in the project does the check.** One server-side checker with a
concurrency group removes the race entirely. Against it: the project's CI must reach the framework's host (the two
gitlab.aws.dev projects reaching github.com: unverified), a project without CI gets nothing, and the November report
kept project CI from fetching the framework. The race it removes is already closed by steps 3 and 5.

## 6. Ask or automatic

| Mode | Check | Issue | Applies | Operator does |
|---|---|---|---|---|
| `auto` | yes | yes, ordinary backlog | the next free worker, which also merges the PR once its checks are green (section 9, remaining question 2) | nothing |
| `ask` | yes | yes, labelled as waiting for approval, body = the question | after approval | approves or declines once |
| `off` | no | no | never | runs an update by hand when wanted |

**The question is asked once, on the issue.** It follows the five-line shape: what the release changes in one line,
then approve, skip this release, or switch to automatic. No session on any machine asks; the issue does
(`issue-tracking.md`: every question to the operator goes on the issue).

**How machines mention it.** The session-start hook adds one line from the local result file ("framework update to
`<tag>` waits for approval, issue N"). This is information, not a question, and does not stop anything. Whether N
machines should each mention it, or only the tracker should, is decision 5.

**How the operator answers.** From any session on any machine: "approve the framework update" (a `/framework-update
approve|skip` command). That session writes the approval onto the issue, removes the waiting label, and the issue
becomes ordinary backlog for whichever machine is free. Answering by a comment typed on the forge works only where
the project has a separate fleet account (fleet decision 3: otherwise an operator comment and an agent comment come
from the same account).

**Toggling.** `/framework-update mode auto|ask|off` and `status`, which call the accessor's `set` and so open the
settings PR of section 3; `hold` and `release` for the immediate stop.

## 7. The update never blocks or disturbs work

- **Its own unit of work.** The update is an issue. The detecting worker files it and goes back to its own issue;
  filing is three forge calls. With the keeper, the update runs as one more headless worker in a free slot. Without
  it, the next session that picks up backlog takes it. This replaces the November report's open question about a
  `claude --bg` session (its decision 4): no new kind of session is needed.
- **Why not a sub-session started by the detecting worker.** A background subagent dies with its session (stop
  forensics: 0 of 82 woke the model); the desktop app refuses to start a session on a turn the operator did not type
  (fleet-keeper report section 1). A worker cannot reliably start anything that outlives it; the keeper can.
- **Isolation.** The update is applied in a worktree on `framework-update-<tag>` and reaches the trunk only as a PR
  through the project's CI and, where configured, the merge steward. No working tree but its own changes.
- **In-flight issue branches.** They meet the update as trunk commits at their next sync. An issue branch and the
  update edit the same file only when issue work changed a framework file. Nothing shipped prevents that today: no
  paths gate exists in `src/hooks/`; the only one is this repository's own project gate (`toolchain-paths`). The
  November report proposes a shipped gate (its Appendix A); until one exists, such an overlap surfaces as an ordinary
  merge conflict in the update PR or the issue branch (open, issue 95). Shared files (the project's own `CLAUDE.md`
  additions, settings) are merged, not overwritten.
- **Running sessions.** A session keeps the hooks, rules and agents of the checkout it runs from until that checkout
  moves (section 8).
- **Priority.** Proposal: the update issue is ranked first for the next free slot, and no running work is
  interrupted for it. Decision 6.

## 8. Every machine follows

After the merge the trunk carries the new release. On each machine:

1. The next check or fetch sees that the trunk's marker names a newer tag than the main checkout's. This compares the
   release tag, not `CONTRACT_VERSION`, which reads `2026.11.02-delivery-8` at all seven release tags (`v2026.11.09`
   to `v2026.12.20`) and so never announced one.
2. At a **safe point** the machine fast-forwards its main checkout: the checkout is strictly behind, and no path the
   fast-forward touches is modified or untracked. This is the one sanctioned move of a shared main
   (`keep-git-clean.md`), with the November report's relaxation from "fully clean" to "touched paths clean".
3. Sessions on that machine take the new hooks at their next hook event, new agents at the next delegation, new rules
   at the next compaction.
4. A checkout that cannot be fast-forwarded (diverged, or dirty in a touched path) is reported on that machine and on
   the update issue; nothing is forced.

**What "safe point" should mean** is decision 4. A release whose notes carry a contract change (state fields, gate
vocabulary) can break a run that started under the old contract, so the proposal is: a release marked that way is
taken only when no registered run on the machine is active or all are parked; any other release is taken at once.

The update issue closes when the PR has landed. Machines that have not yet followed are not the issue's business:
each reports its own lag at session start.

## 9. Decisions for the operator

All seven are answered; the answers follow the list. Decisions 3 and 7 went against the recommendation, and section 3
is revised to match.

1. **Two or three update modes?** (a) Three: `auto`, `ask`, `off` (recommended): `off` is the hard stop that does not
   even check, `ask` is the operator's "switch off". (b) Two: automatic on or off, where off still checks and asks.
2. **What stops two machines updating at once?** (a) The issue as the record and the question, a branch with a fixed
   name as the lock, duplicates closed by lowest number (recommended): one updater guaranteed. (b) The issue alone,
   with the same duplicate rule: simpler, but for a short time two workers can both start. (c) The branch alone (the
   November report): nothing on the backlog for a person to see.
3. **Where does the switch live?** (a) In the committed settings file, changed by a small PR, read from the trunk
   before each irreversible step (recommended): reviewed and recorded; takes effect after the PR's CI. (b) The same,
   plus a label on the forge as an immediate hold: stops at once, two places to look. (c) On the forge only (a
   repository variable): immediate, but needs wider token rights and leaves no history in the repository.
4. **When does a machine move to the new release?** (a) At once for ordinary releases; for releases marked as
   changing the contract, only when no run on that machine is active (recommended). (b) Always at once. (c) Always
   only between issues: safest, and a busy machine can lag for days.
5. **Who tells the operator in `ask` mode?** (a) The issue asks; every machine's session start adds one line
   (recommended): hard to miss. (b) The issue only: quiet, and missed if nobody reads the backlog.
6. **Does the update jump the queue?** (a) First for the next free slot, nothing interrupted (recommended).
   (b) Ranked like any issue.
7. **One settings file or one per topic?** (a) A new `config/framework.json` with schema and accessor; existing files
   exposed read-only through the same command and folded in later (recommended). (b) Fold `delivery.json` and
   `gitlab.json` in now: one file sooner, a breaking change for every project. (c) A new `config/update.json` and no
   general mechanism: least work, and the next setting repeats the question.

### Answers (2026-12-20, asked one at a time; question, verbatim answer, decision)

1. "How many update modes should a project be able to choose from?" **Answer:** "Three: auto, ask, off
   (Recommended)". **Decided:** `update.mode` is `auto`, `ask` or `off`; `off` does not check.
2. "What stops two machines from installing the same framework update at once?" **Answer:** "Issue plus branch
   (Recommended)". **Decided:** the issue is the record and the question, the branch `framework-update-<tag>` is the
   lock, duplicate issues are closed and the lowest number stays (section 5).
3. "Where should the update switch (auto / ask / off) be stored so that all machines see the same value?"
   **Answer:** "Settings file plus forge hold". **Decided:** the mode lives in the committed settings file and changes
   by PR; beside it a hold on the forge stops updates at once (section 3, "The hold").
4. "Once an update has landed on the main branch, when should each machine switch its local checkout to the new
   release?" **Answer:** "At once, except contract changes (Recommended)". **Decided:** as section 8 proposes; a
   release therefore has to state in its notes whether it changes the contract.
5. "In ask mode, how should you learn that a framework update is waiting for your approval?" **Answer:** "Issue plus
   a line per session (Recommended)". **Decided:** the issue asks once; every session start adds one line.
6. "When an update is ready to be installed, how should it be ordered against the other issues on the backlog?"
   **Answer:** "First for the next free worker (Recommended)". **Decided:** first in the ranking, nothing interrupted.
7. "How should framework settings such as the update mode and the check interval be stored in a project?"
   **Answer:** "One file for everything now". **Decided:** `config/framework.json` holds the delivery and GitLab
   settings from the start; the recommended later fold-in is dropped (section 3, "Existing files").

**Follow-up, 2026-12-20.** The operator asked: "does this mean we need to have a CI run before this value is
"visible"? This may be minutes or hours before an update is "recognized" on the main branch." Clarification: yes for
a change of the mode, which counts from the merge of its PR; no for detecting a release, which needs no PR. The urgent
direction, stopping, is immediate through the hold. Offered: a live value on the forge that overrides the file, or
honouring a stricter settings PR from the moment it opens. **Answer:** "Keep file plus hold". **Decided:** decision 3
stands unchanged; a loosening of the mode waits for its PR to merge.

### The remaining questions (asked one at a time, 2026-12-22 to 2026-12-24)

These close the November report's decisions 1, 2, 5 and 6 and the cooldown default; its decision 3 (rings) is the
cooldown setting and its decision 4 (background session) is answered by section 7.

1. "What should prove that a framework release really comes from you, before a machine installs it?" **Answer:**
   "GitHub protection only". **Decided:** no signed tags and no signature check in the updater; trust rests on the
   framework's GitHub account, its tag protection and immutable releases. Consequences: the signing parts of the
   November report (its phase 1 keys, `allowed_signers`, `git verify-tag`) are dropped; tag protection and immutable
   releases have to be switched on for the framework repository (the November report found neither on 2026-11-29;
   not re-checked).
2. "In automatic mode, may the worker merge the finished update pull request on its own?" The question stated that
   with account-only trust the November report advised that agents never merge alone. **Answer:** "Every update".
   **Decided:** in `auto` the worker merges every update whose checks are green, conflicts included once it has
   resolved them; the "mechanical" test of the November report is dropped. Residual, stated: whoever controls the
   framework's GitHub account can ship a release that lands unseen in every project in `auto`. What still stands
   between: the waiting time below with this repository as the first tester, the project's own CI, and the hold.
3. "How long should a new framework release wait before projects install it?" **Answer:** "0 days here, 2 days
   elsewhere (Recommended)". **Decided:** `update.minimum_release_age_days` defaults to 2; this repository sets 0.
4. "Should each [existing project] get one last update by hand now, pinned to a release, before the automatic
   mechanism exists?" **Answer:** "No, wait for the mechanism". **Decided:** no hand update now; the projects stay on
   their October installs until the mechanism exists, and their first update will be large.
5. "Should the update mechanism cover [the three Kiro-only folders]?" **Answer:** "Once we have implemented the
   changes, I will do a manual "update" to the latest version of the framework project by projectto see if this works
   and then we will use the update mechanism for these projects to keep the automatically updated." **Decided:** yes.
   After the mechanism is built the operator updates the projects by hand, one by one, to the newest release as the
   trial; from then on the mechanism keeps them current. Consequence: the mechanism has to work in a project that
   has only the Kiro files, so Kiro support is part of the first build, not a later phase (my reading of the answer;
   the answer also sets the order for the four projects of question 4).

Decided without asking, as implementation detail: the check writes the "held" state and the update-issue step
writes "in progress, issue N" into the machine's result file.

**Filed 2026-12-20** through issue intake, at the operator's request: 91 (settings, first), 90 (the check), 93 (one
update issue and its lock), 95 (the command and the update run), 92 (machines follow; independent). Sections 3, 4, 5,
7 and 8 were corrected on 2026-12-21 for what the intake runs found in the code: the GitLab token, the missing
framework URL, the branch named by date, the absent shipped paths gate, and seven release tags, not five.

## 10. Not verified

- GitLab's response to creating a branch or a label that exists (400 and 409 per secondary sources).
- Whether the forge's list-issues endpoint shows a new issue at once on both forges (GitHub documents nothing).
- That gitlab.aws.dev machines can run `git ls-remote` against github.com without a credential.
- The keeper does not exist yet; "the keeper's tick does the check" rests on the fleet-keeper design.
- How long a settings PR takes to land in each project, which is the delay of a mode change under decision 3(a).
- Whether a hook update that arrives mid-run has ever broken a run; decision 4(a) assumes it can.

## Sources

Fetched by the research passes: oh-my-zsh `tools/check_for_upgrade.sh`; Homebrew `utils/auto-update.sh`,
`cmd/update.sh`, discussions 578, 3305; update-notifier readme and `check.js`; code.claude.com `setup`,
`settings`, `plugins/loading`; `apt.systemd.daily`; docs.renovatebot.com (dashboard, automerge, minimum-release-age,
configuration options) and Renovate's `platform/github/index.ts`; docs.github.com (Dependabot options, REST issues,
labels, git refs, troubleshooting, workflow concurrency); docs.gitlab.com (issues, branches, labels, resource
groups); copier and cruft documentation; AndreasAugustin/actions-template-sync `sync_template.sh`; nx.dev, angular.dev
and Rails upgrade guides; Spec Kit `docs/upgrade.md`, BMAD and Agent OS update pages; git-scm.com `git-push`,
`gitprotocol-pack`, `git-config`; kured, Flatcar locksmith and update operator, Rancher system-upgrade-controller;
IBM MAS GitOps locking. In this repository: the November report,
[fleet-keeper-design-2026-12-04.md](fleet-keeper-design-2026-12-04.md) (decisions 1, 2, 3, 12),
`src/hooks/hooklib.py` (`delivery_settings`, `framework_stale`), `templates/config/delivery.json.template`,
`prompts/update.txt`, `.claude/FRAMEWORK_COMMIT`.
