# Requirements — issue #174: hold the work products in a private companion repository

Tier: M (issue body `Tier: M`). Kind: FEATURE. Child N10 of #166, stage 2 of the no-commit install. Scope: the
companion commands of `src/payload/scripts/install_mode.py`, the root-record writer in
`src/payload/scripts/framework_settings.py`, the spec resolvers of `src/hooks/gate_tdd.py` and
`src/hooks/gate_spec_stop.py`, the setup prompt's companion rule, the spec steps of `/work-issue`, the issue-work
orchestrator and the spec conductor, their tests and the end-to-end check. Claude Code only.

## User Prompts

The full conversation is in `prompts.md`. The ask, verbatim (body of #174):

> Core of stage 2 of the no-commit install. A private companion repository is created or bound for a target, and what
> the framework normally commits into the target is written and committed there instead: the specs
> (`.claude/specs/<feature>/`), the findings ledger and lessons, the project map (`docs/forLLMConsumption.md`), the
> delivery settings and the framework marker. A stage 1 install (work products hidden in the target's tree) can move
> to the companion, and the companion records which target and target ref a spec belongs to. Scoped to Claude Code.
>
> > Split 166 into child issues using the issue intake agent

The operator's decisions on #166 that bind this child (`docs/reports/no-commit-install-research-2026-12-19.md` §8):
the companion repository is the target shape, reached through the hidden-in-tree stage 1 (decisions 2 and 3); a team
from stage 1, so one companion is shared by several contributors of one target (decision 7); Kiro in its own children
(decision 6, #193); the framework writes no disclosure (decision 5).

## Introduction

A no-commit install (#177) keeps the framework's files hidden in the target clone. #182 lets a record in the clone's
git common directory send the framework's own reads and writes to another directory, the framework root, but nothing
writes that record. This change makes a companion repository's checkout that root: setup creates or binds it, the
bind moves a stage-1 install's work products into it and records the binding, the spec workflow writes, commits and
pushes the spec there with a record of the target ref, and the target's tree and branches carry no work product.

## Glossary

- **Target clone** — the repository whose code is changed: its main checkout and its linked worktrees.
- **Companion repository** — a private repository holding the target's work products; its **companion checkout** is a
  clone of it on the operator's machine whose `origin` is that repository.
- **Bound** — the target clone's git common directory holds a root record (#182 design D1) naming a usable framework
  root; the framework root is then the companion checkout.
- **Work products** — the spec directories `.claude/specs/<feature>/` (every `<feature>` but `_workflow`), the
  ledger `docs/findings-ledger.md` with `docs/archive/`, the lessons `docs/lessons-learned.md`, the map
  `docs/forLLMConsumption.md`, the delivery settings `config/framework.json` (and its fallback `config/delivery.json`)
  and the marker `.claude/FRAMEWORK_COMMIT`.
- **Stage-1 install** — a no-commit install (`install_mode.py get` prints `no-commit`) of a clone that is not bound.
  A path is **hidden** in a checkout when it exists there and `git ls-files` does not list it.
- **Target ref** — the branch a target checkout has checked out, and the commit that branch names.

## Requirements

### Requirement 1 — create or bind the companion (issue AC-1)

As a contributor whose target accepts no framework file, I want setup to give my clone a private companion, so that my
work products have a versioned, shared home.

- **AC-1.1** WHEN setup applies the no-commit install and the operator chooses a companion, THE setup SHALL either
  create a private repository on the target's forge or take an existing repository the forge reports private, and
  SHALL clone it beside the target clone before it binds it.
- **AC-1.2** WHEN `install_mode.py companion bind --path <checkout>` is run from the main checkout of a no-commit
  install and is not refused, THE script SHALL record the binding as the root record naming the checkout, written
  once the moved work products are committed in the companion and before any of them is deleted from the target.
- **AC-1.3** WHILE a companion is bound, `install_mode.py companion show` SHALL print the companion checkout when run
  from the target's main checkout or any of its linked worktrees, and SHALL exit with a status of its own where none
  is bound.
- **AC-1.4** IF the install is not no-commit, or the path is not the top of a checkout of another clone, lies inside
  the target's working tree or holds it, has no `origin` remote, cannot be held as usable by the root record, or holds
  a `.gitignore` under which the credentials, the machine settings or the agent state are not ignored, THEN the bind
  SHALL exit non-zero naming the reason and change nothing in the target or the companion.

### Requirement 2 — written and committed in the companion (issue AC-2)

As a contributor, I want every work product written and committed in the companion, so that the target's tree stays
exactly the upstream's.

- **AC-2.1** WHILE a companion is bound, `memory_compile.py ledger add` and `lesson add` and `framework_settings.py
  set`, run from a target checkout, SHALL write the companion's files.
- **AC-2.2** WHILE a companion is bound, the spec directory that `/work-issue`, the issue-work orchestrator and the
  spec conductor create SHALL be under the companion checkout, and the root instructions setup writes SHALL name the
  companion checkout as the place of every work product.
- **AC-2.3** WHEN `install_mode.py companion commit` runs, THE script SHALL commit in the companion the spec directory
  it names and every changed ledger, archive, lessons, map and settings file, and no other path.
- **AC-2.4** WHILE a companion is bound, after work products are written and committed,
  `git status --porcelain --untracked-files=all` SHALL print nothing in the target's main checkout and in each of its
  linked worktrees.

### Requirement 3 — pushed to the companion, never to the target (issue AC-3)

As a team member, I want the spec on the companion's remote and none on the target's branches, so that others read it
and the upstream never receives it.

- **AC-3.1** WHEN `companion commit` or `companion bind` has made a commit, THE script SHALL merge the commits the
  companion's `origin` holds for its branch and push the branch to `origin`, never by force; IF the merge or the push
  fails, THEN it SHALL keep the commit and exit with a status of its own.
- **AC-3.2** WHILE a companion is bound, `/work-issue` and the issue-work orchestrator SHALL commit and push the spec
  with `companion commit`, and SHALL add no work product to a commit of the target.
- **AC-3.3** WHILE a companion is bound, no commit on a target branch SHALL contain a work product path.

### Requirement 4 — the target ref of a spec (issue AC-4)

As a reader of the companion, I want each spec to name the target and target ref it belongs to, so that I can find
the code it describes.

- **AC-4.1** WHEN a spec directory is committed to the companion, THE spec directory SHALL hold, in that commit, a
  record naming the target (the URL of the target clone's `origin` without user information) and the target ref of
  the checkout the spec belongs to.
- **AC-4.2** IF the checkout named for a spec is not a checkout of the bound target clone, is on no branch, or its
  clone has no `origin`, THEN `companion commit` SHALL commit nothing and exit non-zero naming the reason.

### Requirement 5 — move a stage-1 install (issue AC-5)

As a contributor who started with stage 1, I want my hidden work products moved into the companion, so that nothing is
lost and nothing stays behind.

- **AC-5.1** WHEN the bind runs on a stage-1 install, every work product hidden in the target's main checkout, and every
  spec directory hidden in it or in a linked worktree, SHALL be present in the companion with the same bytes and
  committed, and absent from the target's working trees; each moved spec SHALL hold the record of AC-4.1 for the
  checkout it was found in.
- **AC-5.2** IF a work product to move exists in the companion with other bytes, THEN the bind SHALL move nothing,
  write no record and exit non-zero naming every such path.

### Requirement 6 — the end-to-end check

As a maintainer, I want the pipeline to prove the companion path on real repositories, so that no work product leaks.

- **AC-6.1** THE end-to-end check SHALL, on temporary repositories, install stage 1 in a target clone with a spec in a
  linked worktree, bind an empty companion (the move), write a spec, a ledger row and a lesson through the bound
  clone, commit them with `companion commit`, commit code on a target branch, then bind a second target clone to a
  second checkout of the same companion and commit a spec from it, and assert AC-1.3, AC-2.3, AC-2.4, AC-3.1, AC-3.3,
  AC-4.1 and AC-5.1 from git and the files.

## Unchanged behaviour

- **UB-1** The committed install SHALL CONTINUE TO write and commit its work products in the target, and `companion
  bind` SHALL refuse it.
- **UB-2** A stage-1 install with no companion bound SHALL CONTINUE TO keep its work products hidden in the target's
  tree; `companion show` reports none bound, and the spec steps of `/work-issue` and the orchestrator SHALL CONTINUE TO
  run as today.
- **UB-3** Where no root record is present, the spec gates SHALL CONTINUE TO resolve `CURRENT_SPEC` as today.
- **UB-4** `install_mode.py` `get`, `set`, `exclude`, `marker`, `instructions` and `hidden_paths` SHALL CONTINUE TO
  behave as today, and no line of the clone's exclude file SHALL be removed.
- **UB-5** Rules 6, 7 and 8 of `prompts/setup-claude.txt` SHALL CONTINUE TO read as today, and every Kiro file and Kiro
  path SHALL CONTINUE TO be as today.

## End-to-end check

E2E: `test/e2e_installer/e2e_companion.py`, collected by `test/e2e_installer/pytest.ini`, run by the CI job
`installer-e2e` of `.github/workflows/ci.yml` on `ubuntu-latest` and `windows-latest`
(`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`). The target's and the companion's remotes
are local bare repositories: no code this change adds calls a forge (design D12), setup's forge calls (the private
creation and the privacy read) are product-wrapper records, and the forge suites already assert the private creation
of `repos/create-in-org` and `tenant-scale#create-a-project` on ephemeral `sff-test-*` repositories. Child processes
only; no session, no token, no human step.

## Out of scope

The companion's CI (#175), its tracker and claims (#186), framework updates (#185), stage-1 team claim coordination
(#191), the per-issue worktree's install (#178), the leak guard (#176), Kiro (#193).

## Residuals

- Agent state of runs started before the bind stays in the target; the hooks read the companion's from the bind on.
- A work product written later at its old path in the target stays hidden by its stage-1 exclude entry (#176).
- A joining contributor's target copy is the newest release, the companion's runtime and marker the team's (#185).
- A stage-1 install whose work products differ from those the companion holds is refused path by path, unmerged.
- The sibling-spec read (`/work-issue` Step 4, SIBLING SPECS) finds no spec on a bound sibling's target branch.
- `test_instruction_corpus_budget.py` measures the map, lessons and ledger in the target, absent once bound.
- Left from #182's residuals, being no work product: `gate_scoped_temp`, `hooks.installed_project_dir`, the installer.
- No unbind: deleting the root record sends the readers back to the target, where the moved work products are not.
- The companion's ignore rules live in its committed `.gitignore`, which a collaborator's push can change and
  `companion commit` merges in.
