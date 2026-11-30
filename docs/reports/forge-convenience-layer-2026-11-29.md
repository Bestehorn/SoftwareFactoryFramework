# A uniform convenience layer over the forge wrappers (2026-11-29)

Discussion report; nothing here is implemented. Terms:

- **Forge**: GitHub or GitLab. **Product wrapper**: `src/payload/scripts/github_wrapper.py` + `github_api/`, and
  `src/payload/scripts/gitlab_wrapper.py` + `gitlab_api/` (installed in `scripts/`).
- **Bare layer**: the API operations each product wrapper declares, one *record* per REST or GraphQL operation, plus
  `call <operation-id>`, which sends any one of them. **Gated**: on `call`'s refusal list (`GATED_OPERATIONS`), so only
  a named verb sends it. **Convenience verb**: a hand-written subcommand that composes records and adds a guarantee (a
  complete read, a refusal, a verifying re-read).
- **Fork**: a project's own wrapper. Short names: chess; Gateway GitHub fork and Gateway GitLab fork (both in
  AWSBedrockGateway); ccet; Insights (Insights Analyzer).
- **The orchestrator**: `clients/claude/agents/issue-work-orchestrator.md` and its Kiro twin; LOAD_ISSUES 2, SELECT 4,
  QUEUE 2, RESOLVE are its phases and steps, D3 its in-progress convention.
- **The steward**: `src/payload/scripts/merge_steward.py`, the merge queue (only with `config/delivery.json`); its
  *watcher* (`verification: watcher`) closes issues after the post-deploy check.
- **Part 5.3**: the wrapper chapter of `prompts/setup-claude.txt`. **Rung N**: a step of `docs/ci-capacity-ladder.md`.
  **Free, Premium, Ultimate**: GitLab's plans. **The self-update report**:
  [framework-self-update-2026-11-29.md](framework-self-update-2026-11-29.md).

## 1. The question and the direct answer

> Did we already check the code of these functions and then determine which of these functions we want to build
> on top of the bare API functions, so that we can continue using these and have a uniform way to interact with
> the repo APIs?

**No.** Nobody compared the forks' convenience functions one by one; this is the first comparison of all seven
wrappers (five forks, two products).

- **Only chess's wrapper was used**: the GitHub product was rewritten to parity with chess@3eae33ec409a, which this
  repository ran verbatim until PR #71 (`v2026.11.10.1:config/toolchain.json`; blob `99e0fc18`), the oracle of
  `test/test_github_wrapper_fork_parity.py`.
- **Verbs were kept because something calls them, not for their value**: #12 and #17 (criterion UB-1.1) kept only
  what `clients/`, `src/hooks/` and `src/payload/` call, and the parity test compares only that set. #13 compared no
  GitLab fork, though #11 lists two.
- **Drops were blanket**: PR #71 dropped 37 chess verbs no installed asset named; #72 restored three. The 34 missing
  include `list-available`, `list-in-progress`, `get-issue-dependencies`, `get-job-logs`, `get-variable`.
- **GitLab parity was deferred**: Part 5.3 says the checklist toggle and issue metadata "arrive in a later framework
  release"; `gitlab_wrapper.py` still says "#15 builds them", but #15 closed 2026-11-11 and its spec
  (`.claude/specs/issue-15-gitlab-gated-kept-keys/`) builds neither.
- **Never done**: the Gateway forks, ccet and Insights appear in no spec, decision log, test or ledger row; the
  `qa_log.md` of #13, #17, #28, #41 records the operator interview as skipped.
- **The drops hurt**: orchestrator session 1aba3b99 failed on `invalid choice: 'list-available'` at
  2026-11-26T16:47:34Z (its transcript; the run's DL-004 of 2026-11-12 had still used it).

**Which to build on the bare layer**: 37 core-now verbs, the same on both forges. The new logic is `issue available`,
`issue relations` and the close precondition; the rest exists on one forge already (section 3).

- issue: `status`, `start` (prints the claim time), `release`, `available`, `in-progress`, `list`, `show`, `notes`,
  `create`, `comment`, `edit`, `close`, `reopen`, `checklist`, `label-add`, `label-remove`, `assign`, `relations`
- pr: `create`, `show`, `checks`, `approve`, `merge`, `comment`
- delivery: `check-pr`, `record-landing`, handed to the steward like the six existing delivery verbs
- ci: `runs`, `show`, `wait`, `jobs`, `logs`, `rerun`, `cancel`, `variable get`, `variable set`
- a guarded `branch delete`; `verbs --json` (the verb list agents read)

Your three examples, as the products handle them today:

| Example | GitHub product | GitLab product | Gap |
|---|---|---|---|
| Is X in progress? | `claim-check` / `issue claim-check` | `issue claim-check` | Exit 0 means claimed OR not open; only the JSON separates them, and the JSON differs per forge. |
| Open, not in progress, not blocked | none | none | No wrapper or fork checks "blocked"; the orchestrator has the agent build the list itself (LOAD_ISSUES 2, SELECT 0-2) from `list-issues`, which on GitHub prints only `#n state title` (GitLab: full objects). |
| Set X in progress | `start-issue` / `issue start` | `issue start` | Both re-read. GitLab `issue start` replaces the assignee list (other assignees dropped); GitHub `release-issue` rewrites the whole label set (a concurrent label addition is lost, inferred). |

"Claimed" is the in-progress label OR any assignee in both products (`claim.py`, `gitlab_api/commands/issue.py`),
narrower than the orchestrator's D3 convention (any assignee, or an `in-progress`/`in progress`/`wip`/`doing` label).
ccet has no claim verb and no additive label add: adding a label is a whole-set `update-issue --labels` (its
`remove-label` is a single-label DELETE).

## 2. What exists today

Section 3's GitHub and GitLab columns name each product's verbs (GitHub: flat names, the six claim verbs also nested
as `issue ...`; GitLab: groups `issue`, `label`, `mr`, `pipeline`). Both carry six delivery verbs (`enqueue-pr`,
`dequeue-pr`, `queue-status`, `wait-landed`, `check-handoff`, `check-landed`) handed off to `merge_steward.py`
(`DELIVERY_VERBS`), and `call`, which sends any declared record (GitHub: 1,272 REST, 29 GraphQL) except the gated
ones, so issue creation and merging each keep one named verb (exceptions: the steward files its status issue with its
own client; a GitLab note can run `/clone`). `call` adds none of a convenience verb's refusals or verifying re-reads.

| Fork | File | Lines | Verbs | Framework pin | Notes |
|---|---|---|---|---|---|
| chess | `chess/scripts/github_wrapper.py` | 5,733 | 65 + 6 nested | 5a18930 | What the parity test compares against. A third of its verbs serve only chess. Other scripts import it as a library. |
| Gateway GitHub fork | `AWSBedrockGateway/scripts/github_wrapper.py` | 4,536 | 42 + 6 nested | b5ccd935 | Frozen archive: writes exit 3 unless overridden. Embeds project deploy guards. |
| Gateway GitLab fork | `AWSBedrockGateway/scripts/gitlab_wrapper.py` | 5,946 | 46 | b5ccd935 | Claim receipts (`scripts/claim_ownership.py`); guarded branch delete. |
| ccet | `ccet/scripts/github_wrapper_script.py` | 3,627 | 31 | 510b377 | No claim verbs; several failures exit 0 (spot-checked). |
| Insights | `Insights Analyzer/scripts/gitlab_wrapper.py` | 6,413 | 50 | 510b377 | Most writes print a refusal and exit 0 (spot-checked). |

Verbs: GitHub forks count flat plus nested `issue` verbs, GitLab forks leaf commands. These rows and the Forks columns
below read the local checkouts, which lag their trunks (`git rev-list --count HEAD..origin/<trunk>`, 2026-11-29):
chess by over 1,600 commits, to 7,802 lines with eight more verbs (such as `list-prs`, `ensure-label`) and
`start-issue --claimant`; AWSBedrockGateway by 1,221 (GitLab fork 6,173 lines); Insights by 816 (6,781 lines, a
`runner-mode` group); the Gateway GitHub fork and ccet keep their line counts.

## 3. The catalogue

Rec.: **core-now** (build into both product wrappers in this work); **core-later** (when a caller or a section 6
decision needs it); **extension** (the project keeps it, outside the toolchain); **drop**. The GitHub and GitLab
columns are the products today; Forks names forks with a similar verb. Guarantees are proposals; "Needed by" lists are
not exhaustive. Exit codes (principle 4): 0 ok, 1 host failure or unverified write, 2 usage, 3 unclaimed, 4 refused,
5 unsupported, 10 not success, 11 timeout, 12 pending. Your three examples are `issue status`, `issue available` and
`issue start` in 3.1.

### 3.1 Claim and in-progress status

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `issue status` (aliases `issue claim-check`, `claim-check`) | One issue read plus `GET /user`. Same JSON on both forges: state, labels, assignees, `claimed`, `held_by_me` (label AND caller), `held_by_other`, delivery state, `blocked_by` with `--relations`. Exit 3 open and unclaimed, 0 claimed or not open, 1 missing (as today). Labels from `merge_steward.load_settings`, which wins over `config/gitlab.json` (proposed, principle 7). | `claim-check`; label hard-coded (`LABEL_IN_PROGRESS`) | `issue claim-check`; JSON iid, state, claimed | chess, Gateway forks, Insights; GitLab forks exit 0 on a 404 (inferred) | `gate_claim.py` (exit 3), orchestrator, setup prompts | core-now |
| `issue start` (alias `start-issue`) | Refuses a closed issue or another's claim unless `--force`; `--strict` refuses an own claim too. Additive writes; re-read must show label AND caller. Refusal exit 4. | label added if absent; verified | `assignee_ids` PUT replaces the set; GraphQL `issueSetAssignees` `APPEND` has no record | chess; Gateway GitHub fork (no `--force`); Gateway GitLab fork, Insights (note every run) | `issue-tracking.md`, SELECT 4, `work-issue.md`, `auto-work.md` | core-now |
| claim-started marker | `issue start` prints the claim time; the caller posts `merge-steward: claim-started <ISO>` once. | by hand (QUEUE 2) | by hand | Gateway GitLab fork, Insights | steward `claim_started`, `delivery.md` | core-now |
| `issue release` (alias `release-issue`) | Additive label removal; only the caller unassigned unless `--all-assignees` (GitLab: GraphQL `REMOVE`, no record); re-read; idempotent. | whole-set label PATCH; no re-read | clears every assignee; no re-read | chess, Gateway forks (ownership guard, clear all), Insights; ccet `remove-label` | `issue-tracking.md`, orchestrator, `work-issue.md`; steward `issue_release_claim` (own client) | core-now |
| `issue available` | Every page of open issues minus pull requests, claimed, in-flight (`queue`, `awaiting-verification`) and blocked issues (decision 1); returned work first; JSON; empty is exit 0; a failed blocker read is `blocked: unknown`. | missing | missing (`not[labels]` form unverified) | chess `list-available` (one page, claims only) | LOAD_ISSUES 2, SELECT 0-1 | core-now |
| `issue in-progress` | The complement, with assignees and `held_by_me`. | missing | missing | chess `list-in-progress` (label only, one page) | LOAD_ISSUES 4 | core-now |
| `--run-id` receipts | Claim posts a receipt naming the run; release refuses another run's claim (4). | missing | missing | Gateway forks (`--override-claim-owner`, exits 40-46); ccet comments; chess trunk `start-issue --claimant` (a `claim-holder:` comment) | `close-session.md` Step 6 | core-later (decision 3) |

The Gateway forks' `reconcile-claims` (`.locks/` against the tracker; flat on GitHub, under `issue` on GitLab) is
core-later; chess `claim-issue` (label only) and the Gateway GitHub fork's `release-stale-lock` drop. SELECT step 2
ranks by "dependencies between issues", so excluding blocked issues is new. The start date `issue-tracking.md` asks
for belongs to `issue time` (3.6); the machine-read claim time is the `claim-started` marker.

### 3.2 Backlog listing and reads

The GitHub flat names (`list-issues`, `get-issue`, `get-issue-comments`) are pinned to the chess contract: golden
cases, and `test_the_parsers_match_option_by_option` fails on any added option. New output and flags go on `issue
list/show/notes`; the GitHub `issue` group has only the six claim verbs today.

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `issue list` | Every page; `--state` (default open; `opened` accepted), `--labels`, `--exclude-labels`, `--assignee login\|*\|none`, `--limit` (0 = all); no pull requests; JSON with labels and assignees. | `list-issues`: text, limit 30 | full objects; no `--state` default (closed too), no `--limit` | all five; Gateway forks one page; ccet includes PRs | orchestrator, intake, product-management, housekeeping (bodies), `auto-work.md` | core-now |
| `issue show` | JSON; missing is exit 1 (as today), and so is an HTTP-200 non-issue; `--body-out FILE` for exact bytes. | `get-issue`: any JSON passes | any object passes | all five; Gateway GitLab fork checks `iid` | orchestrator, housekeeping, `work-issue.md`, `continue-work.md`, `close-session.md` | core-now |
| `issue notes` | Every comment, oldest first, every page; `--user-only` drops system notes. | `get-issue-comments` | missing; `call plan#list-all-issue-notes` is newest first | all five; Gateway GitHub fork one page | LOAD_ISSUES 2, `work-issue.md`, `close-session.md` | core-now |

A GitLab `get-issue` is a usage error (exit 2), and so is GitHub `issue show` today. One JSON shape maps `iid` to
number, `opened` to open and label objects to names; on GitLab it narrows today's full objects, a breaking change to
flag (`design-principles.md` rule 3). Dedupe's "title/body search" (`docs/ci-capacity-ladder.md` Rung 2) has no verb;
`issue list --search` maps to GitLab `search` and GitHub `search/issues-and-pull-requests` (untested).

### 3.3 Issue writes

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `issue create` | `--body-file`, `--labels`; deduplication stays with intake. | `create-issue` | inline body only | all five | `gate_filing.py`, intake, setup prompts | core-now |
| `issue comment` | `--body-file`; GitHub accepts a PR number. | `comment-issue` | inline only | all five (GitLab forks `issue note`) | orchestrator; Q&A verbatim on the issue | core-now |
| `issue edit` | Title and body only; `--body-file` byte-exact (today CRLF becomes LF); `--labels` refused (exit 2); re-read. | `update-issue` (also whole-set `--labels`) | missing; `call plan#update-an-issue` ungated | all five | orchestrator, `work-issue.md` | core-now |
| `issue close` | `--reason`, `--comment-file`; checklist precondition (decision 6); re-read. | `update-issue --state closed` | `issue close`, no re-read | all five; none checks the list | RESOLVE, housekeeping, `issue-tracking.md`; the steward's watcher (complete lists only) | core-now |
| `issue reopen` | Idempotent; re-read. | `reopen-issue` | no re-read | chess, ccet, GitLab forks | `close-session.md`, setup prompts | core-now |
| comment edit/delete; `issue attach` | | `call`; attach gated | `call`; attach = `plan#create-an-upload` + link | chess, Insights; Gateway forks, Insights | none | drop; extension |

The label ban and the close precondition become mechanisms only if `call` refuses whole-set label writes
(`issues/update`/`plan#update-an-issue` with `labels`, `issues/set-labels`, `issues/remove-all-labels`) and state
writes, and `update-issue --state` goes through `issue close` (decision 10). GitLab issue notes, `issue comment`
included, run quick actions (`/relabel`, `/close`, `/clone`, `/move`), gated in `call` for MR notes only;
`plan#move-an-issue` is ungated (GitHub gates `graphql/transferIssue`).

### 3.4 Checklists

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `issue checklist` (alias `checklist`) | Counts and unticked items as JSON. `--tick TEXT`: exactly one match, else exit 4 (today 1); already ticked is a no-op; fenced lines ignored; other bytes kept (as ccet); re-read must show only that change, else exit 1. `--require-complete` (exit 4), `--allow-post-deploy`. | `checklist`: a re-run or no match exits 1; not fence-aware; strips the toggled line's trailing spaces | missing; only a whole-description `call` | chess, ccet (no re-read), GitLab forks | Part 5.3 ("required, on both hosts"), `close-session.md`, `issue-tracking.md`; orchestrator "best-effort" | core-now |

`merge_steward.py` has its own `CHECKBOX_RE`: it skips fences and needs no space after the bullet or `]`, while
`CHECKLIST_ITEM_RE` counts fenced lines, so a fenced `- [ ]` example splits the counts; `+` bullets count only in ccet
and the GitLab forks; `(post-deploy)` is a suffix in `delivery.md` §2 but matched anywhere by the steward. One parser
ends it, in a module installed with both wrappers (the steward is absent in direct-merge projects), and serves
`check-handoff` too. Residual: an edit between read and write is lost (no conditional issue write on either forge).
Also proposed: `--add TEXT` (core-later) for `issue-tracking.md`'s "add newly-discovered items".

### 3.5 Labels and assignees

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `issue label-add` / `label-remove` | `--labels` (comma) and repeatable `--label`; additive; absent label exit 0, missing issue exit 1 (a GitHub 404 means either: re-read); `--ensure` on GitHub (need unverified; GitLab `add_labels` creates); re-read (no fork re-reads). | remove takes one `--label`; absent exits 1 | `--labels` | chess, Gateway forks (claim guard), Insights; ccet remove only | `issue-tracking.md`, orchestrator, `work-issue.md`, `close-session.md`, `delivery.md` §5 | core-now |
| `issue assign` | `--me`/`--user` add; GitLab Free holds one assignee, so a foreign one is refused, never replaced (Free's answer to a second id unverified); `--unassign-me` (new); re-read. | additive; no re-read | replaces the set (no `APPEND` record) | chess; Gateway forks, Insights (default `--me`) | orchestrator, `work-issue.md`, `close-session.md` | core-now |
| `label list` / `label ensure` | Every page; `ensure` creates if absent, exit 0 either way, for the twelve `delivery.md` §6 labels. | `call` | create not idempotent | Gateway forks (one page), Insights; chess trunk `ensure-label` | setup prompts, `update.txt`, intake | core-later |

The Gateway GitLab fork's `issue label-list` (labels without the body, for its claim-drift hook) drops: `issue status`
carries `labels`.

### 3.6 Dependencies, links and sub-issues: what "blocked" means

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `issue relations` | `blocked_by`, `blocking`, `parent`, `children` with live state; every page; exit 5 if unsupported. | `call issues/list-dependencies-blocked-by`, `-blocking`, `list-sub-issues`, `get-parent` | `call plan#list-all-issue-links`; blocking links Premium/Ultimate; no issue parent or children record (epics: `plan#list-all-issues-for-an-epic`) | chess `get-issue-dependencies` (one page, no parent) | `issue available`, `issue status`, SELECT 2, `close-session.md` Step 2 | core-now |
| `issue block` / `unblock` | Number resolved to the forge's id; link created; checked by `issue relations`. | `call issues/add-blocked-by-dependency` / `remove-dependency-blocked-by` | `call plan#create-an-issue-link` / `delete-an-issue-link` | chess `link-issue`, `unlink-issue` | none today | core-later |
| `issue set-parent` | Attach a child; exit 5 where unavailable. | `call issues/add-sub-issue`; detach `remove-sub-issue` | `call plan#assign-an-issue-to-an-epic` (deprecated, Premium) or `graphql#workItemUpdate` (experiment) | chess `add-sub-issue` | `issue-tracking.md`, SELECT 4, `work-issue.md`, intake (best effort) | core-later |
| `issue time` | GitLab native; GitHub an org date field where defined, else a structured comment. | no time field; org issue fields (org repositories only) | `call plan#add-spent-time-for-an-issue`, `start_date`/`due_date` | none | `issue-tracking.md`, SELECT 4, RESOLVE | core-later |

Not an issue relation: the steward's `Depends-on: #N` (PR body, `depends_on`); the `blocked` predicate keeps them apart.

### 3.7 PR / MR lifecycle

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `pr create` | `--body-file`, `--draft` (GitLab: `Draft:` title prefix), base defaults to trunk; an existing PR for the head is returned (`existing: true`). | `create-pr`: `--base` defaults to `main`, not the trunk (ccet's is `master`) | `mr create`: no description (only `call`) | all five | orchestrator, `work-issue.md`; steward `referenced_issues` reads `Refs #X` | core-now |
| `pr show` | State, draft, merged, mergeable, SHAs, `--body-out`; `--with-reviews` adds `approved` as the steward's `pr_approved` computes it. | `get-pr`: no reviews | `mr get`: no approvals | all five; Gateway GitHub fork reviews | orchestrator (approval poll), `continue-work.md` | core-now |
| `pr checks` | One verdict with run ids: 0 success, 10 not, 12 pending, 1 error. | no verdict, no run ids | raw list | all five | orchestrator, `work-issue.md` | core-now |
| `pr approve` | Own-PR refusal is exit 4. | `approve-pr` | `mr approve` | chess, Gateway GitHub fork, ccet | orchestrator | core-now |
| `pr merge` | `--expect-head-sha` (body `sha`); refused (4) unless checks are green; re-read; merge SHA printed. | `merge-pr` | `mr merge`: always removes the source branch | all five; GitLab forks exit 0 on refusal (spot-checked) | `gate_merge_steward.py` (must learn `pr merge`), orchestrator | core-now |
| `pr comment` | `--body-file`; on GitLab a quick-action line (`/merge`) is refused (4). | `comment-issue <pr>` | none; `call` gates the MR note, not `create#create-a-merge-request-thread` | GitLab forks `mr note` | steward `pr_comment`, `setup-kiro.txt` Rung 3 | core-now |
| `pr update`, `pr list`, close; ready, rebase, reopen, review | | `call`; rebase gated | `call`; ready is a title edit; rebase gated | several forks | `pr create` (`pr list --head`); steward `pr_close` | core-later; drop |

The steward's `HostAPI` already comments on, labels, lists, closes and reads PRs with its own client. GitLab runs
quick actions in threads too (docs.gitlab.com), so `/merge` keeps an ungated path (draft notes unverified). Auto-merge
on green is gated on both forges (`GATED_NOT_SENT`, #30 D5); Insights' `--when-pipeline-succeeds` is an extension.

### 3.8 Delivery and merge queue

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `check-pr` | The steward's enqueue check, dry run; 0 accepted, 1 host, 2 usage, 4 refused with the first failing rule. It never reads the PR's state: a closed PR can pass. | not in `DELIVERY_VERBS` (nor `UNPARSED_DELIVERY_VERBS`) | not in `DELIVERY_VERBS` | none | steward docstring, `templates/README.md` | core-now |
| `record-landing` | After a direct merge under watcher verification: `merge-steward: landed` on the PR and each `Refs` issue, plus `awaiting-verification`; exit 4 if not merged. | missing (steward only) | missing (steward only) | none | `delivery.md` §3, orchestrator, `work-issue.md`, `setup-claude.txt` (call the steward directly) | core-now |
| six kept verbs | Same names; token on stdin. GitHub parses `enqueue-pr` (no `--allow-pending`) and `dequeue-pr` (`--reason` required); GitLab passes all through. | present | present | chess, Gateway GitLab fork (three each) | `gate_issue_loop.py`, `delivery.md` | keep; align the arguments |
| deploy admission | Chess `require-newest-trunk-run`, `require-green-deploy`; core already has the steward's `deploy-guard` (CI, no token). | missing | missing | chess | none | extension |

`merge_steward.py` uses its own clients: a second HTTP stack. Where it is not installed, `check-handoff` exits 2
(observed here; GitLab's wrapper refuses first). The steward refuses direct mode only for `enqueue`, so a direct +
watcher project gets real 0/4 verdicts; `gate_issue_loop.py` reads other exits as no verdict. Wrapper `check-pr` and
`record-landing` only delegate to existing steward commands, like the six kept verbs.

### 3.9 CI runs, jobs, logs and waits

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `ci runs` | `--workflow`, `--branch`, `--sha`, `--status` server-side; complete pages; head SHA in rows; `--expect-sha` (ccet's `--expect-head-sha` exits 1). | `list-runs`: `--workflow` and `--status` only, one page, no SHA in rows | `pipeline status`: newest N, no filter | all five | orchestrator, git-push skill, steward `ci_state` | core-now |
| `ci show` | One run; unknown id exit 1. | `get-run` | `call` only | all five | orchestrator | core-now |
| `ci wait` | `<id>` or `--sha`; 540 s default, 590 s max; 4 transient read failures tolerated; 0 / 10 / 11. | `wait-run`: 3,600 s | `pipeline wait`: 540 s | all five; ccet, Insights rules say background | `parallel-by-default.md`, gate remedies | core-now |
| `ci jobs` | Every page; `--failed-only`, `--show-steps`, `--step-status`. | `get-jobs`: one page | `call` only | chess, Gateway GitHub fork, ccet; GitLab forks by stage | capacity ladder, `remote-ci-must-pass.md` | core-now |
| `ci logs` | Failed jobs from the jobs API; each log whole; unretrievable is exit 1. | `get-logs` (defect, section 4) | latest pipeline only | all five | `ci-owns-the-test-suite.md` | core-now |
| `ci rerun` / `ci cancel` | One attempt. | present (#72) | `call` only | chess, ccet, Gateway GitHub fork; GitLab forks retry only | setup prompts | core-now |
| `ci dispatch` | Refuses protected workflows (the steward's deploy exempt). | `call` | `call` | chess, ccet, Gateway GitHub fork (inputs) | steward `trigger_*` (own client), steward-wake template | core-later (decision 7) |
| `ci liveness`; artifact download | | missing; `call` | `call` | chess; GitLab forks | Rung 0 is served by `ci jobs --show-steps` | core-later |

`list-workflows` stays (keep) as `ci workflows`: Part 5.3 and `setup-kiro.txt` 6.3 verify installs with it.

### 3.10 CI variables and secrets

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `ci variable get` | JSON value, `updated_at` (GitHub only); 404 is `set: false`, exit 0; other failures exit 1; GitLab `--scope`; masked values redacted (GitLab returns them). | `call actions/get-repo-variable` | `call verify#retrieve-a-single-variable` | chess, Gateway GitHub fork, ccet | `docs/ci-capacity-ladder.md` Rung 1 | core-now |
| `ci variable set` | Upsert (GitHub PATCH, GitLab PUT, create only on a 404); confirm-read must equal the value, else exit 1. | `call actions/update-repo-variable` | `call verify#update-a-variable` | chess (re-reads), Gateway GitHub fork; ccet human-only | Rung 1 (flip mandatory) | core-now; which variables per config (decision 7) |
| `set-secret` | Sealed box. | `call`; caller seals (PyNaCl) | a masked variable | Gateway GitHub fork | none | drop on GitHub (`tech-stack.md`) |

A GitLab `ci variable set --masked` (core-later) would take the value from a file or stdin, not argv as `call` does,
for the `gitlab-delivery` template's masked `STEWARD_TOKEN` file variable.

### 3.11 Branches, commits and files

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `branch delete` | Refuses (4) trunk, default, protected, name policy, the head of an open PR or MR, `--expect-sha` mismatch, with `--require-merged` a tip not on the default branch; absent is exit 0; re-read. | `delete-remote-branch`, no guard | `delete-branch`, no guard | all five; Gateway GitLab fork guarded (4/5/6/8), Insights open-MR guard | orchestrator, `work-issue.md`, `close-session.md`, `delivery.md` | core-now |
| branch create, commit revert; repo push, file get/put | | file get via `call`, the rest gated | same | Gateway forks, Insights, chess | none | extension |

`keep-git-clean.md` keeps a queued PR's branch until it lands; no wrapper guard stops `git push --delete`, nor `call`
while `git/delete-ref`, `create#delete-repository-branch` and `create#delete-all-merged-branches` stay ungated
(decision 10). The Gateway GitLab fork's codes are pinned by its tests and its `--force` passes only the open-MR block:
one 4 changes its contract, and its 5 is principle 4's "unsupported" (decision 4). GitHub has no REST revert, so the
second row needs git transport (inferred).

### 3.12 Releases (for the self-update report)

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `release latest` | Newest `vYYYY.MM.DD[.N]` tag; others (`cv-suite-final`) skipped. | `call repos/list-tags`; always sends a token | own instance only (the transport refuses github.com) | chess reads Release objects (404 here) | the self-update report's update check (its 5.3) | core-later; core-now if the wrapper runs that check (decision 9) |

Asset download (chess `download-public-asset`: caller-given SHA-256, atomic replace) is core-later and unreachable
through GitHub `call` (`repos/get-release-asset` pins the JSON Accept; GitLab links carry no digest). Release writes
(chess: digest-gated) stay an extension.

This repository has no GitHub Release objects: `call repos/list-releases` returned `[]` on 2026-11-29, while
`git ls-remote --tags origin` lists five annotated release tags, `v2026.11.09` to `v2026.11.26.1` (plus
`cv-suite-final`). An update check must read tags, or releases must publish Release objects (decision 9). Only
`git ls-remote --tags` serves projects on both forges: `gitlab_api/transport.py` refuses every other origin.

### 3.13 Diagnostics and discovery

| Verb | Guarantees | GitHub | GitLab | Forks | Needed by | Rec. |
|---|---|---|---|---|---|---|
| `auth check` | GET only: identity, expiry, scopes, project role; GET probes where no scope header comes (fine-grained PAT); token never printed; 0 / 1 / 2 (GitLab's 2 needs an entry-script change: a bad `config/gitlab.json` exits 1). A `job` token reads none of it. | none; `call` gives identity only (scopes are headers) | none; `call` reaches it all | chess `token-info`, Gateway forks (`check-token-scopes`, `instance access-report`) | setup prompts | core-later; core-now for agent install |
| admin diagnostics | Webhooks, visibility, alerts, billing, environments, schedules, version. | `call` (prints a hook's whole `config.url`; chess the host only); no Actions-billing record | `call`; version needs `--endpoint 'GET /version'` | chess, Gateway GitHub fork, ccet, Insights | none (prose only) | extension |
| `verbs --json` | No credential (a branch before the credential load, as chess `CREDENTIAL_FREE_COMMANDS`); every verb, unparsed delivery verbs included, with options, aliases, per-forge support, exit codes; a new contract version. | missing; `--help` omits three delivery verbs | missing; `--help` shows the six only in docstring usage lines | none | coverage test (principle 9), `gate_claim.py`, `gate_issue_loop.py` | core-now |

Neither wrapper records this metadata (aliases only for the six GitHub claim pairs, exit codes scattered, no wrapper
contract version), so `verbs --json` needs a new table. A coverage test over it would flag `check-pr` (steward verbs
must map to wrapper verbs), `get-variable`, and `remove-label --run-id` if options are listed; the GitLab checklist
toggle only against a declared per-forge required set. Only a fork-parity check would have caught `list-available`,
which no asset named. Also core-later: `auth check --delivery` (GitLab trunk protection, Maintainers, merge trains, as
the Gateway GitLab fork's `instance access-report`) for the `gitlab-delivery` setup.

## 4. Gaps that matter now

| Asset | What it tells agents | Reality |
|---|---|---|
| `close-session.md` Step 6 | `remove-label` with `--run-id` | no product has `remove-label` (it is `label-remove`) nor `--run-id` |
| `docs/ci-capacity-ladder.md` Rung 1 | `get-variable`, flip and confirm-read | no variable verb |
| steward docstring, `templates/README.md` | `check-pr` through the git wrapper (docstring); an agent-run steward verb (README) | not in `DELIVERY_VERBS`; only a direct `merge_steward.py check-pr` runs |
| Part 5.3, `close-session.md` | checklist toggle required on both hosts | GitLab has none; the orchestrator calls it best-effort |
| Orchestrator "Subcommands you rely on" | notes, edit, run-scoped logs, metadata | GitLab lacks them; the paragraph says both "STOP and report it" and "skip cleanly" |
| Orchestrator, `work-issue.md` | PR body `Refs #X` | GitLab `mr create` has no description; only `call` writes one |
| `issue-filing-discipline.md`, `delivery.md`, `work-issue.md`, `close-session.md`, orchestrator | GitHub spellings (`create-issue`, `delete-remote-branch`) | GitLab exit 2 |
| `work-issue.md`, `close-session.md` | a deleted head branch leaves a GitLab MR "without its source" | GitLab closes the MR (both GitLab forks; docs unchecked) |
| housekeeping agent (both clients), Discovery 3-4 | `gh`/`glab`, then a `scripts/` glob `*issue*`, `*ticket*`, `*bug*` | the glob misses both wrappers; `gh` is forbidden |
| setup prompts' GitLab minimum set | no `issue notes` | the orchestrator and `close-session.md` read comments on both forges |

Defects in existing verbs:

- GitHub `get-logs --failed-only` (ported from chess `cmd_get_logs`) filters archive names on `failed` and printed 0
  bytes for failed run 45349651679, against 345,733 without the flag (observed in the product inventory); chess's
  trunk fixed it after the ported snapshot (daa42bebd6).
- GitHub `release-issue` PATCHes the whole label set, against the additive rule; a concurrent label addition is lost
  (inferred). GitLab `issue start` and `issue assign` replace assignees; `issue release` clears all.
- GitHub `--body-file` is read with `Path.read_text` (`_common.resolve_body`), which turns CRLF into LF: a body read and
  written back changes every line ending.
- GitHub `wait-run` defaults to 3,600 s, above the 600 s tool ceiling.
- `call` does not refuse `repos/delete`, `repos/transfer` or the visibility update. One unintended `call repos/delete`
  went out during this study against a non-existent repository (404); `call repos/get` showed this repository intact.

Section 1 lists the core-now set these gaps feed into.

## 5. Design principles

1. **Two layers, one transport**: verbs compose declared records over the single Transport (pagination, rate limits,
   coverage tests); no hand-built URLs; `merge_steward.py` migrates onto it.
2. **One vocabulary**: `<noun> <verb>` (issue, pr, ci, branch, label, release, auth); PR means MR, run means pipeline,
   number means iid; same flags on both forges; old spellings stay as aliases (decision 5).
3. **One contract per verb**: inputs, JSON keys and exit codes identical on both forges, tested against fakes of both;
   integration tests use ephemeral `sff-test-*` repositories only.
4. **One exit-code table**: 0 ok; 1 host or unverifiable write; 2 usage; 3 claim-check only; 4 refused after reading;
   5 unsupported on this forge or tier (new; the Gateway GitLab fork's 5 is a refused branch name); 10/11/12
   verdicts; 20-99 extensions (Gateway forks use 40-61, spot-checked). A refusal is never exit 0 (decision 4).
5. **Writes are additive, idempotent, verified**: no whole-set label or assignee writes; a re-run is exit 0; every
   write ends with a re-read; writes are never retried, reads retry with backoff.
6. **Lists are complete**: every page, or the cut is stated; pull requests are not issues.
7. **One predicate per concept** (claimed, held by me, blocked, delivery state, checklist parser) in one forge-neutral
   standard-library module.
8. **Extensions live outside the toolchain** (decision 8; proposed `scripts/forge_extensions/<forge>/`); they cannot
   shadow a core verb but can attach a pre-write guard, which keeps the Gateway deploy and dispatch guards without a
   fork.
9. **Agents learn verbs from the wrapper**: `verbs --json` is the truth; a coverage test scans `clients/`, `prompts/`,
   `templates/`, `src/hooks/` and fails on a verb or flag missing on either forge.
10. **Safety lives in named verbs and `call`'s gate list**: one path for create, merge, branch delete; destructive
    records gated (decision 10); free text by `--body-file`; requests bounded; no token on argv. Handlers return data,
    a stable Python API for forks that import internals (chess `DISPATCH`, ccet `_api_json`).
11. **Every fork verb has a migration route** (core verb, extension or `call` record), in a table the self-update
    report's capability check (its section 6) reads; that update never rewrites a fork (its 5.5), so neither report
    says who moves a fork's callers. `prompts/update.txt` has no such step today.

## 6. Decisions for the operator

1. **What counts as blocked?** The forge's dependency links plus a configurable `blocked` label; free again once every
   blocker closes (recommended): works on every GitLab plan, the label is a manual override. / Links only: GitLab needs
   a paid plan. / The label only: no API reads, but it drifts from the real dependencies.
2. *Settled, not asked:* `issue start` reports `blocked_by` and refuses nothing (`issue available` already excludes
   blocked issues); an opt-in refusal can come later without breaking a caller.
3. **Should a claim record which agent run made it, so one run cannot release another's?** Not now; correct
   `close-session.md` Step 6, which calls a `--run-id` flag no wrapper has (recommended): nothing to build. / Opt-in by
   config: protects runs sharing one token. / Always on: one more comment per claim. The self-update report's Step 0a
   (its decision 5) upstreams chess's `start-issue --claimant`, such a record: one answer must cover both.
4. **Move both wrappers to one exit-code table** (a refusal becomes 4, not 1; GitLab refusals stop exiting 0)? Yes,
   with a bump of the wrapper contract version `verbs --json` adds, a `Breaking` release note (self-update report,
   Appendix A) and the old codes kept one release (recommended): callers get a release to adapt. / Keep today's codes:
   a refusal stays indistinguishable from a host failure (both 1). / Change at once: callers break unannounced.
5. **Which verb names do agents use?** `issue/pr/ci <verb>` on both forges, GitHub's flat names (`create-issue`) as
   frozen aliases (recommended): nothing installed breaks. / Retire the flat names after N releases: every installed
   caller is rewritten first. / Each forge's own names: agents keep sending GitHub names to GitLab (exit 2).
6. **Should `issue close` refuse while a task item is unticked?** Yes, with `--administrative <reason>` for duplicate,
   obsolete, resolved elsewhere or won't-do (recommended): no close over open items once `update-issue --state`, `call`
   state writes and GitLab `/close` notes go through it (decision 10). / No: the rule stays prose, caught afterwards by
   the `/close-session` audit and the steward's watcher.
7. **What may agents change in CI (variables, workflow starts)?** What project config lists (recommended): Rung 1's
   mandatory flip and read-back keeps working. / Nothing, as ccet's rules say: Rung 1 must be rewritten. / Anything:
   an agent could start a protected workflow such as a deploy.
8. **Should the framework ship any project's extra verbs?** No, projects keep them as extensions (recommended): the
   framework tests only the core. / Optional packs (chess releases, Gateway auto-revert): reusable, and tested here.
9. **What should the framework's update check read?** Tags, through one credential-free `git ls-remote --tags`
   (recommended): one read serves both forges; the self-update report (its 5.3) runs it in `sff.py status --refresh`,
   so `release latest` is needed only if the wrapper runs the check. / Release objects at each tag, via the Releases
   API: assets with digests, one more release step.
10. **Should `call` refuse destructive operations** (repository delete, transfer, visibility, release, webhook and
    branch deletion, secret writes, whole-set label writes)? Yes (recommended): an unintended repository delete was
    sent in this study. / No: one `call` can still delete or transfer the repository.
11. **How should this be delivered?** One small change for the section 4 gaps, then a tier-M spec for the layer
    (recommended): broken instructions are fixed now, the layer gets a full review. / One tier-L spec: the gaps wait. /
    The gaps only: the forges stay non-uniform. The self-update report's Phase 4 and its chess move wait for this spec.

## 7. Method and sources

- **Inventoried** (read-only but for one unintended `call repos/delete`, section 4): the seven wrappers in section 2.
  chess (as `v2026.11.10.1`) and both products by an argparse walk under `python -I`; the other four by AST
  extraction from the local checkouts, plus `--help -B` for the Gateway GitHub fork. Nothing in a consumer project
  was changed; that `--help` was the only code run there.
- **Prior work**: issues #11-#17, #28, #41, #72; PR #71; their specs, decision logs and `qa_log.md`; the findings
  ledger; run 1aba3b99 state and transcript; `config/toolchain.json` at `v2026.11.10.1`.
- **Callers**: text greps; they include prose mentions.
- **Verification**: two adversarial lenses per concept (thirteen concepts) re-checked the first draft claim by claim
  against code, documents and docs.gitlab.com; confirmed corrections are in the rows, notes and decisions. 44 of
  their refutations or proposed additions were rejected or narrowed on re-check (wrong, already covered, or needing no
  change). Open claims are marked "unverified", "inferred", "untested" or "spot-checked".
- **Unverified**: the GitLab `not[labels]` form; GitLab Free's answer to `link_type=blocks` and to a second assignee;
  the `issues/get-parent` answer with no parent; the dependency records under API version 2022-11-28 (chess pins
  2026-03-10); GitLab hidden-variable values; a GitLab `bearer` token on `personal_access_tokens/self`; the non-chess
  forks' extra verbs beyond code and help text.
