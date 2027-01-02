# SoftwareFactoryFramework — map for an AI assistant

A map, not a manual: purpose, layout, the invariants a change must respect, and how to run things. Detail lives in
the files it points at. Cap: 40,000 bytes (`test/test_instruction_corpus_budget.py`).

## Purpose
An engineering framework for AI-assisted software projects. Pasting one of its prompts into Claude Code or Kiro sets
up a project, or brings an existing one up to the framework's current state: git hooks, check and test scripts, CI,
rules, agents, slash commands, agent hooks and docs. This repository develops the framework AND is set up by it.

## Two halves (read this first)
| Half | Where | Changed by |
|---|---|---|
| **Product** — what this repository develops and ships | `prompts/`, `clients/`, `src/`, `templates/` | issues, PRs, CI |
| **Toolchain** — what sessions here run on | the installed copy: `CLAUDE.md`, `.claude/`, `.githooks/`, `scripts/` (installed files), `test/test_instruction_corpus_budget.py`, `.github/workflows/` | promotion only: a release tag, then `prompts/update.txt` against this repository |

`config/toolchain.json` lists every installed file with its product source; `.claude/FRAMEWORK_COMMIT` names the
release it came from. The promotion's manifest step, in the marker's commit, regenerates the manifest from the tag:
`python scripts/toolchain_manifest.py --release <tag>` (`--check` writes nothing and exits 1 when it differs). A
hand edit of a toolchain file is refused by the `toolchain-paths` gate and fails `test/test_toolchain_integrity.py`.
Edit the product file; the change reaches the toolchain at the next promotion.
Design and rationale: `docs/reports/self-hosting-proposal-2026-11-07.md`.

## Layout
- `prompts/` — `setup-claude.txt`, `setup-kiro.txt`, `update.txt` (what an operator pastes; also the specification).
- `clients/common/` — prose more than one client uses (spec-workflow phases, `delivery.md`, `review-contract.md`,
  `wrapper-text.md`: how free text holding quotes reaches a wrapper, cited by every text that passes such text).
- `clients/claude/`, `clients/kiro/` — per-client assets, laid out like a project's `.claude/` and `.kiro/`.
- `src/hooks/` — the agent hook runtime (dispatcher `hooks.py`, `hooklib.py`, discovered `gate_*.py`) and its suite.
  A no-commit install (issue #172) is read from the project directory by `hooklib.recorded_install_mode` (the
  `install_mode` record's `mode`; `no_commit_install`): it starts no process and never raises, and a missing or
  malformed record changes nothing. There `gate_claim.py` allows an issue's worktree without a tracker claim (where
  the record names a team's claims place, `hooklib.recorded_claims_place`, issue #191, it runs the one claim check),
  `gate_filing.py` refuses every create (the routes left: fix a small defect now, else one
  `memory_compile.py ledger add` row), `gate_issue_loop.py` releases a single-issue run at `Phase: DONE` without
  `check-handoff`, and `gate_session_verdict.py` (`session_verdict_problems` given `no_commit`) also closes an issue
  row at `pull request open — target CI green`. In companion mode (issue #186: `hooklib.companion_mode`, a no-commit
  install whose root record names a usable root, False for Kiro; twin of `install_mode.bound_companion`)
  `gate_claim.py` runs its one claim check whatever claims place is recorded, the wrapper sending it to the companion,
  and `gate_filing.py` judges a wrapper script's create by its provenance lines; a `gh` or `glab` create, or one the
  lexer cannot split, is still refused.
- `src/payload/` — the project scripts and their tests, laid out like a project root (`scripts/`, `test/`, `src/`).
- `src/payload/scripts/framework_settings.py` — the settings accessor (schema, `get`/`list`/`set`/`check`/`migrate`)
  over `config/framework.json` and the gitignored `config/framework.local.json`, read by the hooks, wrappers and steward.
- The framework root (issue #182): `framework-root.json` in a clone's git common directory, holding
  `{"root": "<absolute path>"}`, names the directory the framework's own files are read from (the dispatcher, agent
  state, settings, credentials, the memory docs); git state and the harness files stay in the checkout, and with no
  record the framework root is the checkout itself. Four readers apply one grammar, held to the same answers by
  `test/test_framework_root_agreement.py`: `hooks.LAUNCHER`, before any library loads, and the git hooks
  (`templates/githooks/`) exit 1 naming an unusable record; `framework_settings.framework_roots`, the scripts'
  resolver, raises `FrameworkRootError` naming it; `hooklib.framework_root`, the hook runtime's, reads it as no record.
  `install_mode.py companion bind` writes it (#174).
  Design: `.claude/specs/issue-182-configurable-framework-root/design.md`.
- `src/payload/scripts/framework_update_check.py` — the daily framework update check (issue #90): at most about once
  a day per clone it lists the framework's release tags with one credential-free `git ls-remote` and records the
  answer in the shared git directory (`git rev-parse --git-common-dir`): `framework-update-stamp`,
  `framework-update.json`, `framework-update.lock`. The session start shows one `FRAMEWORK UPDATE` line from the
  result file (`src/hooks/gate_reinject.py` `update_report`) and never runs the check. The call contract (command, exit
  statuses, files, writers): `docs/framework-update-check.md`. Installed beside the check,
  `src/payload/scripts/framework_update_issue.py` is the update steps (issues #93 and #95): `file` files or finds the
  one update issue of a release, `take` claims it and takes its branch lock `framework-update-<tag>`, `hold-check`
  gates the update merge on a `framework-update-hold` issue, `labels` creates the four labels `framework-update`,
  `framework-update-hold`, `framework-update-awaiting-approval` and `framework-update-needs-operator`; it writes the
  `in-progress` and `held` records under the check's lock. The operator answers and steers through `/framework-update`
  (`clients/claude/commands/framework-update.md`): `status`, `approve` and `skip` (the answers on the update issue),
  `hold`, `release`, and `mode` (a settings PR for `update.mode`). The issue-work orchestrator's UPDATE section is the
  update run: it applies the release in its own session and hands a run it cannot finish to the operator with `fail`.
  Installed here since v2026.12.26 (the accessor, the check and the steps under `scripts/`): `config/framework.json`
  records `update.source_url`, this repository's own origin, and leaves `update.mode` at its default, `ask`.
- `src/payload/scripts/framework_install.py` — the installer engine (issues #168 to #171), backed by the package
  `framework_installer/`: `install [--plan-only]`, `adopt --release <tag>` (on a `framework-update-*` branch with a
  clean tree, records an existing install that has no lock in one and changes no framework file: a `seeded` or
  `tolerant` file keeps its class, any other copy of an earlier release or of a marker's commit is `merged` with that
  version as its base in the lock's `bases`, which the next `apply` merges against, and any other edited copy is
  `project`; it prints each path's class and the overlays it proposes; procedure
  `templates/docs/framework-adoption.md`), `plan --release <tag>` (categories `replace`, `add`, `remove`, `merge`,
  `changed since install`), `apply --release <tag>` (on such a branch with a clean tree), `verify [--offline]`,
  `status`, `own PATH --reason TEXT` (records PATH as `project` with the reason; only `config/framework-lock.json`
  changes) and `rollback --merge <commit>` (on such a branch, reverts an update merge and commits). It reads a release
  only from a bare cache in the git common directory, takes the file set from the release's own
  `framework_installer/layout.json`, and records the installation in `config/framework-lock.json` plus
  `config/framework-lock.sha256` (never in `config/toolchain.json`). The lock gives each path an ownership class
  (`ownership.py`; a layout row's `class`, default `managed`): `managed` is `replace`, `add` or `remove` by its
  recorded digest, an edited copy `changed since install`; an edited `merged` file is `merge`,
  three-way merged by `apply` with `git merge-file`, a conflict left as it was and printed `conflict`; `tolerant` (the
  Kiro agents) is replaced over a Kiro rewrite when its newest Kiro backup matches the recorded digest; `seeded` is
  written only where no file is; `structured` (`.claude/settings.json`, `CLAUDE.md`, `.gitignore`: the layout's
  `structured` member) gets the union of the project's entries and the release's, the framework's identities in the
  lock's `framework_entries`; `project` is never written, deleted or named by `plan`. The lock also records the
  project's overlays (`replace`, `front-matter`, `parameter`, `exclude`; added by editing the lock, as `lock.py`'s
  docstring describes), applied in the lock's order to each release read; one that does not apply makes its path
  `changed since install`. The lock's `held_releases` holds a rolled-back release: `rollback` writes it, and so does
  `apply --release <older tag> --rollback` (`plan --rollback` names it); the update check and the update steps' `file`
  answer `held` `rolled-back` for it, `verify` (online) names an `unheld rollback`, and an update past it ends the
  hold. Exit statuses: 0, 1 error, 2 usage, 20 drift, 21 no lock, 22 refused. Project CI runs
  `verify --offline` as the `framework-verify` check of the `lint` group; the `installer-e2e` job of `ci.yml` runs
  `test/e2e_installer/e2e_installer.py`, `e2e_ownership_classes.py` and `e2e_adopt.py` on Ubuntu and Windows. The
  shipped gate `src/hooks/gate_framework_paths.py` (`framework-paths`, on `Write`, `Edit`, `MultiEdit`, `NotebookEdit`
  and Kiro's `fs_write`) refuses a write to a `managed` file of the target worktree's lock off a `framework-update-*`
  branch, naming both routes (an overlay, or `own`); a worktree without a lock, this repository's among them, is
  unaffected.
  Designs: the `design.md` of `issue-168-installer-engine/`, `issue-169-adopt-into-lock/`,
  `issue-170-ownership-classes-merge-gate/` and `issue-171-rollback-hold-in-lock/` under `.claude/specs/`.
- `src/payload/scripts/install_mode.py` — the install mode (issue #177), shipped as `scripts/install_mode.py`: `get`
  answers `committed`, `no-commit` or `not-installed` from the record `framework-install-mode.json` in the git common
  directory (one per clone, never committed; with no record either marker reads as `committed`), `set --mode` writes
  it; `set --mode no-commit --disclosure {required,not-required}` also records the operator's disclosure answer as its
  `disclosure` member (refused with `committed`; issue #172), which `get --disclosure` prints (`read_disclosure`:
  `unasked` where there is none, exit 1 on any other value); `--claims PLACE` with `no-commit` (issue #191) records a
  team's claims place (`owner/repo`, a GitLab path or project id) as its `claims` member, which `get --claims` prints
  (`read_claims`: `none` where there is none); `exclude` (the clone's `info/exclude`; setup passes its entries with
  `--entries-file FILE`, because Git Bash rewrites an argument that starts with `/`, and a drive path is refused,
  issue #231), `marker`
  (`.claude/FRAMEWORK_COMMIT`, or `.kiro/FRAMEWORK_COMMIT` with `--client kiro`) and `instructions --from`
  (`CLAUDE.local.md`) are the no-commit path's local writes, and `hidden_paths` reads the hidden install's paths back
  from that file. In `prompts/setup-claude.txt` Rule 6 asks the mode; Rule 8 is the no-commit path; Rule 9 creates or
  clones a private companion repository beside the clone and binds it (issue #174). In `prompts/setup-kiro.txt`
  Rule 7 asks the mode and Rule 8 is the Kiro no-commit path (issue #194). `companion bind --path CHECKOUT`, from the
  target's main checkout, moves the hidden work products (the specs, the map, the lessons, the ledger,
  `docs/archive/`, `config/framework.json`, `config/delivery.json`, the marker) and the machine files (`credentials/`,
  `config/framework.local.json`) into the companion, copies the hook runtime where it holds none, commits and pushes,
  then writes the framework root record and deletes what it moved; `companion show` prints the bound checkout (exit
  10: none), which `bound_companion` answers (None unless `no-commit` and a root record), and `companion_location` names
  its `origin`'s host and repository or project path (`remote_location`; `CompanionOriginError`), the wrappers'
  companion (issue #186); `companion commit --message-file FILE [--spec SLUG] [--target CHECKOUT]` commits the spec
  directory and the memory paths in the companion under its `companion.lock`, merges the companion's `origin` branch and
  pushes (exit 3, as for `bind`: committed, not pushed). A spec's `target.json`, written by the bind for each spec it
  moves and by every `commit --spec`, records its target's `origin` URL, ref and commit. `worktree-install --path
  WORKTREE` (issue #178), from the main checkout right after a flow's `git worktree add`, copies the hidden install's
  untracked files under `.claude/hooks/`, the hidden `scripts/` entries and `.claude/rules/` (on Windows also
  `.claude/settings.local.json`, its temp variables naming the worktree's `tmp/os-temp`) into that linked worktree,
  regular files only, every reason judged before the first write and a failed write undone, so a plain
  `git worktree remove` takes the copies with it. In the no-commit mode (issue #180)
  `run_checks.py` judges the target by its own
  configuration with the hidden paths excluded (`ruff-check`, `ruff-format`, `mypy`, `bandit`; `detect-secrets` scans
  the tracked files that are no framework file against a copy of `.secrets.baseline` in `reports/`) and the framework
  files by the framework's profile passed by flag (`ruff-check-framework`, `ruff-format-framework`,
  `bandit-framework`); a tool the target does not configure is a note, and `e2e` keeps the target's pytest options.
  `run_tests.py` passes each hidden path as `--ignore` and adds no coverage option. The no-commit git hooks (issue
  #179): `setup_hooks.py --hook-source <staging>/templates/githooks` copies the hook program into
  `<git common dir>/framework-hooks/`, with a mirror copy of `pre-commit` under each other hook name the target's
  hook directory holds, records the replaced `core.hooksPath` in `framework-hooks-chain.json` and sets the local
  value to that absolute directory; each hook chains the target's own hook of its name first, a commit runs nothing
  else, a push then runs `run_checks.py --group lint --group types --group security` and `run_tests.py` as a local
  run (stage 1, until #175), and the session-start gate repairs the value and the mirror copies. In either mode
  (issue #229) the setup step records the first of `python` and `python3` that runs Python 3.9 or later in the local
  `framework.gitHookCommand`, which both hook files' two-line `#!/bin/sh` header `exec`s (`python` where nothing is
  recorded), and copies `.git/config` aside before each write, restoring it when a write damages the file; a commit
  that fails with `exec: <command>: not found` is repaired by the next session start or by running the setup step
  again, which selects anew. The no-commit
  `pre-push` runs a leak guard (issue #176) before its chained hook: it refuses a push whose new commits add or
  change a path that an anchored entry of `info/exclude` hides and no remote-tracking ref holds, naming each path,
  commit and ref and the `git rm --cached` remedy, and refuses as well on a missing, unreadable or entry-less exclude
  file, a malformed pushed line or a failed git query; the setup command also sets the local `push.default` to
  `nothing`, which the session start leaves as it is. A no-commit work session (issue #172) writes nothing to the
  target's tracker and ends at its open pull request with the target's CI green: the wrappers refuse the tracker
  writes and the landing verbs, or, with a companion bound (issue #186), send every tracker verb, writes included,
  to the companion's tracker, the target taking only the pull request (the `github_api/` and `gitlab_api/` bullets),
  and the gates read the mode (the `src/hooks/` bullet). The
  `installer-e2e` job runs `test/e2e_installer/e2e_install_mode.py`, `test/e2e_installer/e2e_companion.py`,
  `test/e2e_installer/e2e_no_commit_git_hooks.py`, `test/e2e_installer/e2e_worktree_install.py` and
  `test/e2e_installer/e2e_kiro_no_commit.py`; the `verify` job's `tests` leg runs
  `src/payload/test/test_run_checks_no_commit_e2e.py`; the `forge` job runs
  `test/forge/forge_no_commit_session.py` and the `forge-gitlab` job `test/forge_gitlab/forge_no_commit_session.py`
  (a no-commit clone of an ephemeral `sff-test-*` repository or project: every refused verb exits 2 and the issue
  reads unchanged; the pull request opens with `not-required` and is refused with `required`); both jobs also run
  `forge_companion_session.py` of their directory (a companion `sff-test-*-companion` repository or project bound:
  the tracker writes land on it, a write naming the target exits 2, the target gains only the pull request). Designs:
  `.claude/specs/issue-177-no-commit-install-question/design.md`, `.claude/specs/issue-180-no-commit-checks/design.md`,
  `.claude/specs/issue-174-companion-work-products/design.md`,
  `.claude/specs/issue-179-no-commit-git-hooks/design.md`, `.claude/specs/issue-176-no-commit-leak-guard/change.md`,
  `.claude/specs/issue-172-no-commit-work-session/design.md`,
  `.claude/specs/issue-178-worktree-no-commit-install/design.md`,
  `.claude/specs/issue-191-stage-one-team-claims/design.md`,
  `.claude/specs/issue-194-kiro-no-commit-setup/design.md` and
  `.claude/specs/issue-186-companion-tracker-claims/design.md`.
- `src/payload/scripts/fleet.py` — the fleet keeper (issue #107), backed by the package `fleet_keeper/`: `keep` runs
  the host's one keeper under the host lock, ticking its discovered stages until stopped; `tick` runs one forge-pass
  tick and stops; `status` prints, without the lock, whether a keeper is live, its mode, the host conditions, its last
  tick and each project's state. Not installed into projects until issue #125 (S1) ships it. Suite:
  `src/payload/test/test_fleet_keeper.py`; the `e2e` job of `.github/workflows/ci.yml` runs `test/e2e/e2e_keeper.py`.
  Design: `.claude/specs/issue-107-keeper-core/design.md`. Its `framework-update` stage
  (`fleet_keeper/stages/framework_update.py`, issue #167) runs the framework update check every tick and, on exit 10,
  `framework_update_issue.py file`; the outcome is the snapshot's `update_check` and `status`'s `update` line. Suite:
  `src/payload/test/test_fleet_framework_update.py`; e2e `test/e2e/e2e_keeper_update.py`. Spec:
  `.claude/specs/issue-167-keeper-update-check/change.md`.
- `src/payload/scripts/github_api/` — the package of the product GitHub wrapper, copied with its entry script
  `github_wrapper.py`: the transport, the registry of operation records (one `families/` module per REST family of
  `docs/api-reference/github/`, plus `graphql_only.py`) and the subcommand modules in `commands/`. Suites:
  `src/payload/test/test_github_api_*.py`, `src/payload/test/test_github_wrapper_compat.py`; in `test/`,
  `test_github_wrapper_coverage.py` (every API-reference operation covered by a record or pending) and
  `test_github_wrapper_fork_parity.py`. The product wrapper calls any declared record by its operation ID:
  `python scripts/github_wrapper.py call issues/get --path issue_number=5` (`--path`, `--query`, `-f/--raw-field`,
  `-F/--field`, and `--input FILE` for the two bodies that are not JSON, `repos/upload-release-asset` and
  `markdown/render-raw`; a refusal exits 2). `test/test_github_wrapper_contract.py` checks each record against its
  `rest/<category>.md` section. A GraphQL-only capability is a record of `graphql_only.py`, called the same way:
  `python scripts/github_wrapper.py call graphql/pinIssue -F 'input={"issueId": "<node id>"}'` (`-f`/`-F` give the
  document's variables). `test/test_github_graphql_contract.py` checks each document against `graphql/`. `call`
  refuses, exit 2 and nothing sent, a record that deletes, moves, archives or changes the visibility of the
  repository, deletes a branch, tag, release, webhook, issue comment or workflow run, writes a repository secret, or
  replaces an issue's label set (`commands/call.py` `DESTRUCTIVE_OPERATIONS`); under the forge suites' test marker a
  call whose `repo` is an `sff-test-*` repository is sent. In a no-commit install (issue #172: `github_wrapper.py`
  `_refuse_no_commit`, the verb classified by `_no_commit_kind` from its parsed arguments alone) a verb that writes the
  target's tracker or lands a pull request exits 2, nothing sent, after the test marker's refusal and before the
  steward or any handler: `start-issue`, `release-issue`, `label-add`, `label-remove`, `assign` and their `issue`
  twins, `comment-issue`, `update-issue`, `create-issue`, `reopen-issue`, `checklist` given a tick or untick,
  `label create`, `approve-pr`, `merge-pr`, `enqueue-pr`, `dequeue-pr`, and `call` of a record that is no read record
  (a REST `GET`, a GraphQL query) but Rule 9's companion creations; `create-pr` is sent only with the disclosure
  answer `not-required` (`required` and `unasked` exit 2 naming it), and an unreadable mode record refuses them all.
  Where the record names a claims repository (issue #191, the `CLAIMS_WRITE` and `CLAIMS_READ` kinds), `start-issue`,
  `release-issue` and `claim-check` take, retire and count the claim label there and only read the target, and
  `list-claims` / `issue claims` prints its claim labels; a malformed place, one that is no `sff-test-*` repository
  under the marker, or the target itself (two `repos/get` `id` reads) exits 2; the record and its `claims` member are
  read for the claim check and the list verb too, which read the target where there is none.
  In companion mode (issue #186: `_route`, after `_refuse_unless_ephemeral`) a tracker verb (`TRACKER_HANDLERS`, or
  `call` of a record under `TRACKER_PATH_ROOTS`, the issues and labels paths) runs its committed body on the
  `github.com` repository the companion checkout's `origin` names (`install_mode.companion_location`), writes included
  and no claims place read; a pull-request verb keeps #172's route. Exit 2, nothing written, where the companion
  cannot be named, is no `sff-test-*` repository under the marker, is the target or cannot be compared with it (two
  `repos/get` reads, their `id`s by `_compare_with_target`, the companion's `full_name` against its origin), or where a
  tracker-write `call` names another repository.
  The `ci` group (`commands/ci_group.py`) holds `ci runs`
  (the runs `--workflow`, `--branch`, `--sha`, `--event`, `--status`, `--actor` and the created range select, at most
  `--limit`; `--sha` takes the full commit SHA, a short one exits 2) and `ci grep PATTERN [RUN_ID ...]` (the job-log
  lines a regular expression matches, with their job and step, bounded by `--max-runs`, `--max-jobs`, `--max-hits` and
  `--max-bytes`), each printing one JSON document; their
  parser, vocabulary and documents are `commands/_ci_contract.py`, byte-identical in `github_api/` and `gitlab_api/`,
  so both wrappers take the same arguments and print the same documents. `issue search [QUERY] [--query-file PATH]
  [--phrase TEXT ...]` (`commands/_issue_search.py`) prints the issues and PRs, open and closed, whose title, body or
  comments match (with `--kind commit`, the default branch's commit messages), narrowed by `--label`, `--author` and the
  created range, at most `--limit`; `--query-file` reads the free query from a file, and each `--phrase` is sent
  enclosed in `"` after it, so a phrase search puts no `"` in argv; the document's `query` is the search text sent;
  exit 10 is no hit; its parser and document are `commands/_search_contract.py`, byte-identical in both packages.
  Installed here since v2026.11.26:
  `scripts/github_wrapper.py` is the product wrapper of the release `.claude/FRAMEWORK_COMMIT` pins (`CLAUDE.md` "This
  project").
- `src/payload/scripts/gitlab_api/` — the package of the product GitLab wrapper, copied with its entry script
  `gitlab_wrapper.py`: the transport, the registry of operation records (one `families/` module per REST family of
  `docs/api-reference/gitlab/`, plus `graphql_only.py`) and the subcommand modules in `commands/`. Suites:
  `src/payload/test/test_gitlab_api_*.py`, `src/payload/test/test_gitlab_wrapper_compat.py`; in `test/`,
  `test_gitlab_wrapper_coverage.py` (every API-reference operation covered by a record or pending). The product
  wrapper calls any declared record by its operation ID:
  `python scripts/gitlab_wrapper.py call plan#retrieve-a-project-issue --path issue_iid=5` (`--path`, `--query`,
  `-f/--raw-field`, `-F/--field`, `--file`, `--input FILE` for a raw-body upload such as
  `openapi-only#upload-package-file`, its bytes sent unchanged, `-` reading standard input, and `--route-prefix PREFIX`
  for a record whose path starts with `/<route-prefix>/`, PREFIX one of the values its page lists, such as
  `/groups/:id/-/packages/npm`; a GraphQL record's variables with `-f`/`-F`; a refusal exits 2). A request form is one
  option: `--endpoint 'METHOD path'` picks one of the endpoints an ID declares (without it, the first declared), a
  repeated `--path` fills a name's places in path order
  (`call create#delete-a-group-ssh-certificate --path id=7 --path id=12345`), `--path format=zip` writes a `[.format]`
  suffix, `--header NAME=VALUE` sends a documented request header, and a two-level member is given by its full name
  (`-f 'override_params[container_expiration_policy_attributes][cadence]=7d'`).
  `test/test_gitlab_wrapper_contract.py` checks each record against its `rest/<stage>.md` section. A GraphQL-only
  capability is a record of `graphql_only.py`, called the same way:
  `python scripts/gitlab_wrapper.py call graphql#Project.workItems -f fullPath=group/project` (`-f`/`-F` give the
  document's variables, `--file NAME=PATH` an `Upload` variable's file). `test/test_gitlab_graphql_contract.py` checks
  each document against `graphql/`. `call` refuses, exit 2 and nothing sent, a record that deletes, moves or changes
  the visibility of the project, deletes a branch, tag, release or project webhook, moves an issue, or replaces its
  label set (`commands/call.py` `DESTRUCTIVE_OPERATIONS`); under the forge suites' test marker a call whose `id` is a
  `<namespace>/sff-test-*` project is sent. In a no-commit install (issue #172: `gitlab_wrapper.py`
  `_refuse_no_commit`, raising `GitLabNoCommitRefusedError`) a verb that writes the target's tracker or lands a merge
  request exits 2, nothing sent, after the test marker's refusal and before the steward or any handler: `issue`
  `create`, `comment`, `start`, `release`, `label-add`, `label-remove`, `assign`, `close` and `reopen`,
  `label create`, `mr approve`, `mr merge`, `enqueue-pr`, `dequeue-pr`, and `call` of a record that is no read record
  but `tenant-scale#create-a-project` and `ai-coding#update-a-merge-request` given `description` alone and no
  `--input`; `mr create` is sent only with the disclosure answer `not-required`, and an unreadable mode record
  refuses them all. Where the record names a claims project (issue #191), `issue start`, `issue release` and
  `issue claim-check` work the claim label there and only read the target, and `issue claims` prints its claim
  labels; a malformed place, a non-test one under the marker, or the target itself exits 2 (a path against an id is
  decided by the handler's one read of the claims project, a `409` create naming `sff-claim-<N>`).
  In companion mode (issue #186, `_route`) a tracker verb (`_tracker_handlers`, or `call` of a record under
  `TRACKER_PATH_ROOTS`, the issues and labels paths) runs on the companion project the checkout's `origin` path names
  on `gitlab.hostname`'s host or the working directory's `origin` host, sent to `gitlab.hostname`; the refusals are
  the GitHub wrapper's, each a `GitLabNoCommitRefusedError`: a `call` `id` that is a number is refused, and the
  identity reads are `tenant-scale#retrieve-a-project`, the name its `path_with_namespace`.
  The `ci` group (`commands/ci.py`) holds `ci runs` (the pipelines the
  same run filters select, at most `--limit`) and `ci grep PATTERN [RUN_ID ...]` (the job-log lines a regular
  expression matches, with their job and section), on the parser, vocabulary and documents of the GitHub wrapper's:
  `commands/_ci_contract.py`, a byte-identical copy of `github_api/commands/_ci_contract.py`. Not installed here: the
  repository is on GitHub (`config/toolchain.json`).
- The comment marker: `comment_marker.py`, byte-identical in `github_api/` and `gitlab_api/`, holds `MARKER`
  (`<!-- software-factory-framework -->`, hidden when rendered) and its reader `carries_marker`, which is no proof of
  authorship; each `registry.send` appends it to the body of every comment write (`registry.py`
  `COMMENT_WRITE_OPERATIONS`, reached by `comment-issue`, `issue comment` and `call`), and the merge steward appends its
  own copy (`merge_steward.py` `COMMENT_MARKER`) to every comment it posts.
- The text reader: `text_file.py`, byte-identical in `github_api/` and `gitlab_api/`, holds `read_text_file`, which
  reads the file option beside every inline free-text option (`--title-file` beside `--title`, `call`'s
  `--raw-field-file` and `--field-file` beside `-f` and `-F`, `--query-file` beside `QUERY`): the file's UTF-8 text,
  its byte-order mark and one final line end dropped, an unreadable or non-UTF-8 file exit 2 naming the option and the
  path; `add_text_pair` makes an inline option and its file option one mutually exclusive pair. The merge steward
  keeps its own copy (`merge_steward.py` `read_reason_file`, behind `dequeue-pr --reason-file`). The rule agents
  follow is `clients/common/docs/wrapper-text.md`.
- The claim label: `claim_label.py`, byte-identical in `github_api/` and `gitlab_api/`, names the repository or project
  label `sff-claim-<N>` (never applied to an issue; description `host=<h> run=<r>`) whose atomic create is the arbiter
  of a claim: `start-issue` / `issue start` take it with `--host` (default the machine name) and `--run-id`, refuse
  another claimer's label even with `--force`, and `release-issue` / `issue release` retire it first (`--claim-host H`
  retires only host H's claim); `claim-check` counts it and the merge steward deletes it before releasing a claim;
  `issue_of_label` reads the issue number back from a label name, and a team's labels live on its claims place
  (issue #191).
- `templates/` — config skeletons, CI templates, git hooks, `docs/` shipped verbatim. No Python.
- `docs/reports/`, `docs/design/agents/` — this repository's own records; `docs/README.md` maps the old layout.
- `docs/releasing.md` — cutting a framework release with `scripts/framework_release.py` (`notes`, `publish`) and
  `.github/workflows/release.yml`.
- `test/` — this repository's own tests: `test_layout.py` (layout guard), `test_toolchain_integrity.py`,
  `test_session_title.py` (every main-session agent and command keeps its desktop title `<subject> · <activity>` by
  `clients/claude/docs/session-title.md`: tool allowlisted, rule present),
  `test_deploy_template.py` (the GitHub deploy template guards the trunk's tip as its deploy job's first step).
- `scripts/api_reference/` — this repository's own generator of `docs/api-reference/` (the forge API reference).
- `cdk/` — this repository's own AWS infrastructure, not shipped: the CDK app of the CodeBuild runner (`cdk/app.py`,
  one stack per file), its token store, verifier and deploy command `cdk/deploy.py`. Guide: `docs/aws-runner.md`.
- `cdk.json` — the CDK CLI's configuration: the app `python -m cdk.app`, its output in `tmp/cdk.out`.
- `config/aws_accounts.json` — this repository's AWS accounts (id, CLI profile, region), the entries the `cdk/` app
  deploys a runner to. Its `dev` account hosts the CodeBuild runner of the client-contract job (#99, plan
  `docs/reports/fleet-implementation-plan-2026-12-20.md` §11).
- `archive/` — git-ignored, local only.

## Invariants
- Everything shipped is Python 3.9+ standard library; Python lives only in `src/`, `test/`, `scripts/`, `cdk/`.
- An installable tree mirrors its install destination; `src/payload/<path>` installs at `<path>` in a project.
- Every framework path a live file names must exist (`test/test_layout.py`).
- No AI attribution in commits, PRs, issues or branches (`.claude/rules/no-ai-attribution.md`).

## Testing — where tests run
- Locally, the AFFECTED tests while you work: `python scripts/run_tests.py <paths>` (bounded workers, no fail-fast).
- CI runs every check and the full suite: `.github/workflows/ci.yml` → `python scripts/run_checks.py --group <g>`.
- Never as a commit gate. The pre-push hook runs mypy, and the suite only while CI-OUTAGE MODE is declared.
- The product suites: `src/hooks/tests/` (hook runtime), `src/payload/test/` (shipped scripts; the steward suite
  is slow, minutes).
- The CDK suite `test/cdk/`: the `cdk/` app's tests, in the default run (stacks synthesized in process, AWS calls
  against fakes). Needs Python 3.10 or later and Node.js 22 or later (the `cdk` extra, which `dev` includes; DL-006
  of `.claude/specs/issue-99-cdk-codebuild-runner/`).
- The fleet end-to-end harness `test/e2e/`: the fake client `fake_claude.py`, which takes a keeper leg's arguments,
  runs the installed project's registered hooks and follows a per-test script, and the scenarios `e2e_*.py`, each in
  its own installed clone on an ephemeral `sff-test-*` repository, one process (`conftest.py`). Run by
  `python scripts/run_checks.py --group e2e`; a local run needs the forge suite's GitHub token file. Its `pytest.ini`
  (`python_files = e2e_*.py`) keeps it out of the default run, as `test/forge/`'s does. In CI the `e2e` job runs it
  and writes both forge suites' token files; `report` fails unless it succeeded. The deployed-runner verifier
  `verify_deployed_runner.py`, which no `python_files` pattern matches, runs only on the operator's machine after
  `python -m cdk.deploy deploy`: `python scripts/run_tests.py test/e2e/verify_deployed_runner.py -o addopts=` (guide:
  `docs/aws-runner.md` "Verify"). Design: `.claude/specs/issue-103-fleet-e2e-harness/design.md`.
- The forge suite `test/forge/`: real-forge integration tests of the product wrapper and the merge steward against
  ephemeral `sff-test-*` repositories in `bestehorn-sff-test`, never this backlog. Its modules are named `forge_*.py`,
  which no default `python_files` pattern matches, so the default collection skips them; `test/forge/pytest.ini`
  (`python_files = forge_*.py`) is what collects them for `python scripts/run_tests.py --workers 1 test/forge`. Token in
  `credentials/github-sff-testing-pat.txt` (setup: `docs/forge-suite.md`). In CI the `forge` job runs beside
  `verify` with the secret `SFF_TEST_TOKEN`; `report` fails unless it succeeded. <!-- pragma: allowlist secret -->
- The GitLab forge suite `test/forge_gitlab/`: the same layout (its own `pytest.ini`, modules `forge_*.py`) against
  ephemeral `sff-test-*` projects in the gitlab.com group `bestehorn-sff-test`, run by
  `python scripts/run_tests.py --workers 1 test/forge_gitlab`. Token in `credentials/gitlab-sff-testing-pat.txt`
  (setup: `docs/forge-suite.md`). In CI the `forge-gitlab` job runs beside `verify` and `forge` with the secret
  `SFF_GITLAB_TEST_TOKEN`; `report` fails unless it succeeded. <!-- pragma: allowlist secret -->
- The client-contract suite `test/client_contract/`: live checks of what the fleet-keeper design assumes of headless
  `claude -p` sessions (#99), each scenario in its own installed `sff-test-*` clone. Modules `contract_*.py`, collected
  only by its own `pytest.ini`, run by `python scripts/run_tests.py --workers 1 test/client_contract` in the
  `client-contract` workflow on the dev CodeBuild runner after `runner_probe.py`; verdicts are `CONTRACT-VERDICT` log
  lines, results in `docs/reports/fleet-keeper-design-2026-12-04.md` §6.
- The installer's end-to-end suite `test/e2e_installer/`: modules `e2e_*.py`, collected only by its own `pytest.ini`,
  run by `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` (local temporary repositories, no
  forge, no token). Kept apart from `test/e2e/` (DL-011 of `.claude/specs/issue-168-installer-engine/`). In CI the
  `installer-e2e` job runs it on `ubuntu-latest` and `windows-latest`; `report` fails unless it succeeded.

## Common commands
- `python scripts/run_tests.py <paths>` — affected tests; no paths = all three suites (pyproject `testpaths`).
- `python scripts/run_checks.py` — the whole pipeline locally, one pass, every failure listed.
- `python scripts/ci_outage_mode.py status` — CI-outage marker.
- `python .claude/hooks/hooks.py selftest` — proves the installed hooks start and decide. The shared registration in
  `.claude/settings.json` names `python`; a host without `python` records per-host `python3` entries with
  `python3 .claude/hooks/hooks.py registration --local` in `.claude/settings.local.json` (on macOS and Linux in a
  linked worktree, the main checkout's), and `selftest` and `registration --check` judge that record;
  `hooks.py interpreter` prints the hook interpreter this host resolves (`python`, else `python3`) and its path.
  A no-commit install records the whole registration with `registration --local --no-commit`, and the checks judge
  it where `.claude/settings.json` holds no framework entry.
- `python scripts/github_wrapper.py <subcommand>` — every remote operation (needs `credentials/github-pat.txt`).
- `python -m cdk.deploy deploy` — deploys the CodeBuild runner of every `config/aws_accounts.json` entry (`--env <name>`
  for one; `synth`, `diff`, `verify` beside `deploy`), in the venv from merged main. Guide: `docs/aws-runner.md`.
- `git config core.hooksPath .githooks` (or `bash scripts/setup-hooks.sh`) — once per clone.
