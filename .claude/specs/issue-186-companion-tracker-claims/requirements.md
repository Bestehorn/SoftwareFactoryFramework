# Requirements — issue #186: point issue claims and the backlog at the companion's tracker

Type: FEATURE. Tier: M. Binding decisions: DL-001 (`decisions/decision-log.md`). The ask is the body of issue #186,
child N12 of #166. Q001 (`qa_log.md`) is pending: AC-6.1 states its recommended option and is marked provisional;
nothing else here is provisional.

## Ask

> In stage 1 a no-commit session writes to no tracker (N7). With a companion repository, point the issue machinery at
> the companion's tracker, where the contributor has rights: the claim (claim label, in-progress label, assignee),
> labels, phase notes, checklists, filing through intake, closing. Each companion issue names the target issue or pull
> request it is about. Nothing is written to the target's tracker except the pull request itself. Scoped to Claude
> Code.

## Overview

A no-commit session writes to no tracker (#172), and a team claims on a claims place (#191). `companion bind` (#174)
moves the work products into a private companion repository, but the issue machinery does not follow them. This change
makes the bound companion the session's tracker: both wrappers send every tracker verb to the companion and every
pull-request verb to the target, and refuse a tracker write that would reach any other repository. The claim and
filing gates decide for the companion, a companion issue names the target issue or pull request it is about, and the
work texts and rules run a committed install's tracker steps on the companion. The session still ends at the no-commit
end state, where it closes the companion issue.

## Glossary

- **No-commit install**, **mode record**, **refused verb**, **read record**, **work texts**, **companion bound**,
  **end state** — as the Glossary of `.claude/specs/issue-172-no-commit-work-session/requirements.md` defines them.
- **Claims place**, **claim verbs**, **claim label**, **claimer**, **list verb** — as the Glossary of
  `.claude/specs/issue-191-stage-one-team-claims/requirements.md` defines them.
- **Target** — the repository the GitHub wrapper serves (the working directory's `origin`,
  `github_wrapper._detect_repo`), or the project the GitLab wrapper serves (`gitlab.project_id`, which still names the
  target after the bind).
- **Companion** — the repository or project on the target's forge whose checkout `install_mode.py companion bind`
  recorded (`framework_settings.ROOT_RECORD_FILE_NAME`, member `root`): that checkout's `origin`. How the wrappers name
  it is the design's.
- **Companion mode** — a clone is in companion mode when it is a no-commit install and a companion is bound. A wrapper
  judges the working directory's clone, a gate the session's project directory's.
- **Tracker verb** — a subcommand that reads or writes issues, their comments, labels, assignees, checklists or state,
  or the labels of a repository or project:
  - GitHub: the claim verbs, the list verb, `label-add`, `label-remove`, `assign` and their `issue` spellings,
    `list-issues`, `get-issue`, `get-issue-comments`, `issue list`, `issue search`, `comment-issue`, `create-issue`,
    `update-issue`, `reopen-issue`, `checklist`, `label create`;
  - GitLab: `issue list`, `issue show`, `issue search`, `issue create`, `issue comment`, `issue start`,
    `issue release`, `issue claim-check`, `issue claims`, `issue label-add`, `issue label-remove`, `issue assign`,
    `issue close`, `issue reopen`, `label list`, `label create`;
  - on both, `call` of a record of those objects, a **tracker record**; the design lists the records.
- **Tracker write** — a tracker verb that is a refused verb; every other tracker verb is a **tracker read**.
- **Pull-request verb** — every subcommand that is not a tracker verb: the pull-request, merge-request, CI, pipeline,
  branch and delivery verbs, and `call` of a record that is not a tracker record.
- **Companion issue** — an issue of the companion. Its number is the `X` of the work texts and the `N` of the claim
  gate's `issue-<N>`.
- **Target item** — the target issue or pull request a companion issue names by its URL (AC-4.1).

## Requirements

### Requirement 1 — Tracker verbs address the companion (issue AC-1)

**User story:** As a contributor to a no-commit target with a companion, I want every issue operation to run on the
companion's tracker, where I have rights, so that the issue is again the shared record of the work.

- **AC-1.1** WHILE the working directory's clone is in companion mode, WHEN a tracker verb runs, the wrapper SHALL run
  it as a committed install runs it, every request of the verb sent to the companion after the two reads that tell the
  companion from the target (AC-3.2), and an issue number it is given naming the companion issue. A tracker write SHALL
  NOT be refused as #172 refuses a refused verb.
- **AC-1.2** WHILE in companion mode, the claim verbs SHALL take, check and release the claim — the claim label, the
  in-progress label and the assignee — and the list verb SHALL list the claim labels, on the companion, whatever
  claims place the mode record holds; they SHALL send no request to a claims place that is not the companion.
- **AC-1.3** WHILE in companion mode, a `call` of a tracker record whose path values name no repository or project
  SHALL address the companion, and a `call` of a read record SHALL address the repository or project its path values
  name, so that a target item stays readable.

### Requirement 2 — Pull-request verbs address the target (issue AC-2)

**User story:** As that contributor, I want the pull request, its CI and its branch to stay on the target, so that the
maintainers review the contribution where they work.

- **AC-2.1** WHILE in companion mode, WHEN a pull-request verb runs, the wrapper SHALL send every request it sends to
  the target, but a `call` whose path values name another repository or project.

### Requirement 3 — Nothing but the pull request is written to the target (issue AC-3)

**User story:** As a maintainer of the target, I want a contributor's session to leave my tracker untouched, so that
only the pull request reaches me.

- **AC-3.1** WHILE in companion mode, IF a tracker write would address a repository or project other than the
  companion (a `call` whose path values name another), THEN the wrapper SHALL exit 2 with one line on standard error
  naming the verb and that repository or project, and SHALL send nothing.
- **AC-3.2** WHILE in companion mode, IF the companion cannot be named (its checkout has no `origin`, or the `origin`
  names no repository or project on the target's forge), or it is the target under any name the forge resolves to it,
  THEN every tracker verb SHALL exit 2 with one line on standard error naming the companion checkout and the problem,
  and SHALL send no write request.

### Requirement 4 — A companion issue names its target item and is filed on the companion (issue AC-4)

**User story:** As a contributor, I want every companion issue to link what it is about and intake to file on the
companion, so that the private record leads to the public one and nothing is filed on the target.

- **AC-4.1** WHEN `issue-intake-agent` files a companion issue for work on a target issue or pull request, the body
  SHALL name that issue or pull request by its URL, beside the provenance lines.
- **AC-4.2** WHILE the session's project directory is in companion mode, the `issue-filing-gate`
  (`src/hooks/gate_filing.py`) SHALL judge every issue-create call of `github_wrapper.py` or `gitlab_wrapper.py` by
  its provenance lines, as in a committed install, and SHALL CONTINUE TO refuse a `gh` or `glab` issue-create call,
  and an unsplittable command holding a create word, with `_no_commit_refusal` (#172 AC-1.3).

### Requirement 5 — The claim gate decides from the companion issue's claim (issue AC-5)

**User story:** As a contributor, I want the claim gate to stop a worktree for a companion issue I have not claimed,
so that it guards a companion as it guards a committed install.

- **AC-5.1** WHILE the session's project directory is in companion mode, WHEN the `claim-before-worktree` gate
  (`src/hooks/gate_claim.py`) sees a `git worktree add` for `issue-<N>`, it SHALL run the wrapper's claim check for
  companion issue N, whatever claims place the mode record holds: block on exit 3, allow on exit 0, and allow with its
  no-verdict note on any other outcome. It SHALL start no process but that one claim check.

### Requirement 6 — The companion issue closes at the end state (Q001)

**User story:** As a contributor, I want the companion issue closed once my part is done, linking the pull request, so
that the companion's backlog holds only open work.

- **AC-6.1** (provisional: Q001 pending) The work texts SHALL state that in companion mode, WHEN issue X's row becomes
  the end-state row, the session comments on companion issue X with the pull request's URL and then closes X.

### Requirement 7 — The texts run the tracker steps on the companion (issue work items)

**User story:** As a worker in companion mode, I want the texts to say which tracker each step uses, so that a session
claims, notes, ticks, files and closes on the companion and opens only the pull request on the target.

- **AC-7.1** The work texts SHALL state that in companion mode every tracker step a committed install runs on issue X
  runs on companion issue X through the wrapper: the claim (`start-issue <X> --run-id <run id>`, GitLab
  `issue start <X> --run-id <run id>`) and its release, the labels, the phase notes, every question and answer
  `issue-tracking.md` puts on the issue, the checklist ticks, filing through `issue-intake-agent`, and the close
  (AC-6.1); that the backlog is the companion's open issues; and that X's target item is read with a `call` of a read
  record whose path values name the target. This SHALL be stated at the No-commit install block of `work-issue.md`,
  the orchestrator's "The no-commit install" section, and the no-commit sentences of `auto-work.md`,
  `continue-work.md` and `close-session.md`; with no companion bound, those sites SHALL read as today.
- **AC-7.2** The work texts SHALL state that in companion mode the pull request body names X's target item by its URL
  after `Refs`, in place of `Refs #X`, and names no companion issue.
- **AC-7.3** `clients/claude/rules/issue-tracking.md` and `clients/claude/rules/issue-filing-discipline.md` SHALL
  state that in companion mode the companion's tracker is the record — claims, notes, questions and answers,
  checklists, filing and closing — and the target takes only the pull request.
  `clients/claude/agents/issue-intake-agent.md` SHALL state that in companion mode it searches for duplicates and files
  on the companion through the wrapper only, never through a `gh` or `glab` fallback, the body naming the target item
  by its URL (AC-4.1).

### Requirement 8 — Forge tests write only to test repositories (issue work item)

**User story:** As a maintainer of this framework, I want a forge test whose companion is not a test repository to be
refused, so that no test ever writes to a real tracker.

- **AC-8.1** WHILE the wrappers' test marker (`-X sff_test_marker`) is set and the clone is in companion mode, IF the
  companion is not an `sff-test-*` repository (GitHub) or a `<namespace>/sff-test-*` project path (GitLab), THEN every
  tracker verb SHALL exit 2 naming the companion and the test marker, and SHALL send no request.

### Requirement 9 — The end-to-end check (issue work item, `always-test-e2e.md`)

**User story:** As the operator, I want CI to run a companion session's tracker writes on a real forge, so that the
untouched target is proven on every change, with no human step.

- **AC-9.1** The `forge` and `forge-gitlab` CI jobs SHALL each create two ephemeral `sff-test-*` repositories or
  projects, a target and a companion, and delete both at teardown; put a no-commit clone of the target in companion
  mode with the companion; on a companion issue whose body names a target issue by its URL, claim, add a label,
  comment, tick a checklist item, create a second companion issue and close, reading each write back on the
  companion; and open one pull request on the target. They SHALL assert that a tracker write naming the target exits
  2, that the target's issues with their labels, assignees, comments and state, and the target's labels, are the same
  after the check as before it, and that the target's only new issue or pull request is that pull request.

E2E: `test/forge/` (GitHub, CI job `forge`) and `test/forge_gitlab/` (GitLab, CI job `forge-gitlab`) run AC-9.1; the
modules are the design's.

## Unchanged behaviour

- **UB-1** WHILE the mode record is absent or holds `committed`, every subcommand of both wrappers SHALL CONTINUE TO
  address the one repository or project the wrapper serves, and the claim gate, the filing gate and the committed
  steps of the work texts SHALL CONTINUE TO behave as today.
- **UB-2** WHILE the clone is a no-commit install and no companion is bound, the wrappers, the claim and filing gates
  and the work texts SHALL CONTINUE TO behave as #172 and #191 leave them: no tracker write (N7), the claim the local
  lock, or a team's claim label on its claims place.
- **UB-3** The claim SHALL CONTINUE TO be idempotent and fail-closed — a start exits 0 only when a fresh read shows the
  claim naming this claimer, and never takes a claim another claimer holds — and the filing gate SHALL CONTINUE TO
  block a create whose body lacks a provenance line.
- **UB-4** WHILE in companion mode, every refused verb that is a pull-request verb SHALL CONTINUE TO be refused, and
  `create-pr` and `mr create` SHALL CONTINUE TO be subject to the disclosure answer (#172 AC-6.4).
- **UB-5** The test marker's refusal of the target (`_refuse_unless_ephemeral`, both wrappers) SHALL CONTINUE TO run
  before every other refusal and every request.
- **UB-6** In companion mode the end state, the close-out that keeps the worktree, the branches and the local lock, and
  the bound spec, evidence and ledger steps (#174) SHALL CONTINUE unchanged.

## Out of scope

- The Kiro client: the ask is scoped to Claude Code.
- A companion with its own credential, or on another forge than the target: Rule 9 of `prompts/setup-claude.txt` binds
  only a companion on the target's forge host, and after the bind one token serves both (`github_wrapper._load_token`).
- `prompts/setup-claude.txt` Rules 8 and 9, and `framework_update_issue.py` in a no-commit install (#183).

## Residuals

- A companion of another owner than the target needs a personal access token (classic) (#191 AC-6.3); a second
  credential for the companion, or a companion on another forge: ledger.
- Neither Rule 8 nor Rule 9 names the token's issue and label rights on the companion: ledger.
- Claim labels a team took on a claims place before the bind are not moved to the companion (they number target
  issues): ledger.
- Q001's recommended option reopens the companion issue when the maintainers ask for changes; nothing here detects
  that, or a pull request closed unmerged: routed with Q001's answer.

## User Prompts

The operator's prompts that drove this spec, verbatim from `prompts.md`:

2027-01-01, the backlog run that selected #186:

> /auto-work

2026-12-27, on #166:

> Split 166 into child issues using the issue intake agent

2026-12-28, on #166 (solo or team):

> Team from stage 1
