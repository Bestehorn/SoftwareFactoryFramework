# Requirements — issue #173: release the framework through a workflow that writes release notes

Tier: M (DL-001). Kind: FEATURE. Scope: the notes' shape inside the annotated tag's message, the release step and
`.github/workflows/release.yml` that runs it, the contract line in the update issue, the release procedure, their
tests and the end-to-end check. Settled: DL-002 (the workflow reacts to an existing tag and never creates one), DL-003
(the notes are the tag's message; the release carries the same text; the update issue reads messages over git).

## User Prompts

Copied from `prompts.md`.

> ## 2026-12-29 — the run that picked the issue
>
> User message (the command that started the autonomous run):
>
> > /auto-work
>
> The command text: "Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
> `.claude/agents/issue-work-orchestrator.md` exactly."
>
> The run selected #173 from a fresh snapshot: its `Depends on` line reads "nothing; independent of
> #168", and no tracker dependency or sub-issue is open.

> ## The issue's ask, verbatim (body of #173)
>
> > A release is today an annotated tag `vYYYY.MM.DD[.N]` pushed by hand. Its message is the only release note; no
> > procedure is documented, nothing checks the tag, and there are no release objects and no workflow that reacts to
> > a tag. Release the framework through a workflow that checks the tag and publishes a GitHub release with notes of
> > a fixed shape, and have the update issue show them: an operator in `ask` mode decides on them.
>
> > File it
>
> > Operator's precondition, not a work item: tag protection (a ruleset) and immutable releases are switched on by
> > hand; both are off today. While they are off the workflow must not assume that a tag cannot move or that a
> > release cannot be edited.

## Introduction

A release is today an annotated tag pushed by hand. Its message is the only note, in no fixed shape; nothing checks
the tag; no GitHub release exists. `v2026.12.26` changed `src/hooks/CONTRACT_VERSION` and its message does not say
so. This change fixes a shape for the notes inside the annotated tag's message, adds a release step and a workflow
that run it for a pushed or dispatched existing tag, check the tag and publish one GitHub release carrying the notes,
and has the update issue show the target release's contract line beside the notes it already quotes.

## Glossary

- **Release tag** — a tag whose name `framework_update_check.release_tag_key` accepts: `vYYYY.MM.DD` or
  `vYYYY.MM.DD.N`, the date a calendar date.
- **Framework remote** — the release step's `origin`; for the update steps, the URL `update.source_url` names.
- **Previous release tag** of a tag T — the greatest release tag below T, ordered by `release_tag_key`, among the
  tags the framework remote lists; none when no release tag lies below T.
- **Notes** — the message of the annotated tag.
- **Release step** — the command the workflow runs for one tag: its checks, then the publish.
- **Trunk CI** of a commit — the runs of `.github/workflows/ci.yml` for a push to `main` whose head commit is it.
- **List item** — a line that starts with `- `.
- **Update issue** — the issue `framework_update_issue.py file` files or retargets for a release (#93).

## Requirements

### Requirement 1 — the workflow checks the tag (issue AC-1)

As the operator, I want a pushed or dispatched tag checked before anything is published, so that a release is only
ever a correctly named commit of `main` whose trunk CI succeeded.

- **AC-1.1** WHEN a tag whose name starts with `v` is pushed, or the workflow is dispatched with a tag name, THE
  workflow SHALL run the release step for that tag, holding no repository permission beyond `contents: write` and
  `actions: read`.
- **AC-1.2** IF the tag's name is not a release tag, THEN the release step SHALL fail before any forge call,
  publishing nothing.
- **AC-1.3** IF the tagged commit is neither the tip of `main` nor an ancestor of it, THEN the release step SHALL
  fail, publishing nothing.
- **AC-1.4** IF no trunk CI run of the tagged commit has concluded `success`, no such run existing included, THEN
  the release step SHALL fail, publishing nothing.

### Requirement 2 — one release per tag (issue AC-2)

As the operator, I want exactly one release per tag, so that a repeated or concurrent run never adds or alters one.

- **AC-2.1** WHEN every check of Requirements 1 and 3 passes, THE release step SHALL publish exactly one GitHub
  release for the existing tag, not a draft, named the tag's name, whose body is the notes, and SHALL create and
  move no tag.
- **AC-2.2** IF a release for the tag exists, published or draft, THEN the release step SHALL fail and change no
  release and no tag.
- **AC-2.3** IF, right before the release is published, the framework remote's tag names another tag object or
  another commit than the checks read, THEN the release step SHALL fail, publishing nothing.

### Requirement 3 — notes of a fixed shape (issue AC-3)

As the operator, I want every release's notes in one shape, so that the changes, what I must do and whether the
contract changes are found in the same place every time.

- **AC-3.1** IF the tag is not an annotated tag, THEN the release step SHALL fail, publishing nothing.
- **AC-3.2** The notes SHALL hold the changes since the previous release tag: exactly one line that starts with
  `Changes since `, which SHALL be `Changes since <previous release tag>:` (`no release tag` in its place when there
  is none), followed directly by a list item.
- **AC-3.3** The notes SHALL hold an "Operator action needed" block: exactly one line `Operator action needed:`,
  followed directly by a list item.
- **AC-3.4** The notes SHALL hold exactly one line that starts with `Contract:`, which SHALL be
  `Contract: changed since <previous release tag>` when there is no previous release tag (written `no release tag`)
  or when the text of `src/hooks/CONTRACT_VERSION`, outer whitespace removed and an absent file read as empty,
  differs between the tagged commit and the previous release tag; else `Contract: unchanged since <previous release
  tag>`.
- **AC-3.5** The lines of AC-3.2, AC-3.3 and AC-3.4 SHALL appear in that order.
- **AC-3.6** IF the notes break AC-3.2, AC-3.3, AC-3.4 or AC-3.5, THEN the release step SHALL fail, naming the part
  broken, publishing nothing.

### Requirement 4 — the update issue shows the notes and the contract line (issue AC-4)

As an operator in `ask` mode, I want the update issue to carry the notes and whether the target changes the
contract, so that I decide on the update from the issue alone.

- **AC-4.1** WHEN an update issue is filed or retargeted, its body SHALL quote the notes of every release crossed.
- **AC-4.2** WHEN an update issue is filed or retargeted, on GitHub or GitLab, its body SHALL show the target
  release's contract line as AC-3.4 defines it for the target's tag and its previous release tag, whatever the
  target's notes hold.

## Unchanged behaviour

- **UB-1** The update check SHALL CONTINUE TO need only a credential-free `git ls-remote`
  (`src/payload/scripts/framework_update_check.py`).
- **UB-2** An update issue SHALL CONTINUE TO be filed or retargeted for a release whose notes lack the shape of
  Requirement 3, its message quoted as today.
- **UB-3** The update steps SHALL CONTINUE TO read the framework remote only over credential-free git: one listing
  and one depth-one fetch into a temporary bare repository (`framework_update_issue.crossed_tags`, `release_notes`).
- **UB-4** The update issue's body SHALL CONTINUE TO open with its provenance lines, to hold `## Ask` or
  `## Question` with exactly the lines it holds today, and to hold `## Releases crossed` with each crossed release's
  message fenced, in tag order.
- **UB-5** `.github/workflows/ci.yml` SHALL CONTINUE TO hold its triggers, permissions, concurrency and jobs as
  today, and `test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py`,
  `test/test_framework_install_ci_job.py` and `test/cdk/test_boundaries.py` SHALL CONTINUE TO pass unchanged.
- **UB-6** No file that `config/toolchain.json` lists under `files` SHALL change.

## The operator's precondition (an assumption the workflow does not rely on)

Tag protection (a ruleset) and immutable releases are switched on by hand; both are off today. The workflow assumes
neither: a tag may move and a release may be edited. It reads every fact it checks from git and the forge when it
runs, re-reads the tag right before it publishes (AC-2.3), and nothing reads the release afterwards: the update steps
read tag messages over git (DL-003).

## End-to-end check

E2E: `test/forge/forge_framework_release.py`, run by the `forge` job of `.github/workflows/ci.yml`
(`python scripts/run_tests.py --workers 1 test/forge`), on an ephemeral `sff-test-*` repository it creates and
deletes itself, never this repository. It pushes a trivial succeeding `ci.yml`, a commit and annotated tags, waits
for the commit's trunk CI run, runs the release step for a release tag and asserts one published release carrying
the notes (AC-1.3, AC-1.4, AC-2.1, AC-3.2 to AC-3.5); runs it again and asserts it fails with the release and the
tags unchanged (AC-2.2); runs it for a pushed tag with a bad name and asserts it fails before any forge call,
nothing published (AC-1.2); and runs it for a tag on a commit no trunk CI run built and asserts it fails, nothing
published (AC-1.4). AC-4.2 is checked end to end on both forges by the existing update tests,
`test/forge/forge_framework_update.py` (the `forge` job) and `test/forge_gitlab/forge_framework_update.py` (the
`forge-gitlab` job), whose update-issue assertions gain the target's contract line. No human step; the design fixes
the setup.

## Out of scope

Verbatim from the issue:

- Out of scope: signatures (decided: "GitHub protection only"); a "mechanical" classification and rings (decided:
  `auto` merges every green update, the wait is `update.minimum_release_age_days`); GitLab-hosted framework copies,
  because releases are cut only in this GitHub repository and GitLab projects read its tags over git.

## Residuals

- Switching on tag protection (a ruleset) and immutable releases is the operator's, by hand (the precondition).
- `.claude/rules/project-specific.md` and the map's "Two halves" table call `.github/workflows/` toolchain while
  `config/toolchain.json` lists no workflow: findings-ledger row "workflow ownership docs" (open).
- A tag the release step refuses is still a tag: every project's check lists it over git (UB-1) and may file its
  update issue; deleting it is the operator's (`docs/releasing.md`).
- A tag moved or deleted on the remote between the re-read of AC-2.3 and the create call: a moved tag receives the
  release, with the notes the checks read; a deleted one is created by GitHub at the default branch (docs.github.com
  "Create a release", `target_commitish`). No conditional create exists; tag protection closes both.
- The create call under the job's `GITHUB_TOKEN` first runs at the first real release; the end-to-end check creates
  with a token that holds Workflows write.
