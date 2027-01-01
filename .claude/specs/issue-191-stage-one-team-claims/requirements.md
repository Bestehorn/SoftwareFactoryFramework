# Requirements — issue #191: a team claims issues of a no-commit target before a companion exists

Type: FEATURE. Tier: M. Binding decisions: DL-001 to DL-005, DL-013 and DL-015 (`decisions/decision-log.md`). The ask
is the body of issue #191, child N14 of #166, which narrows AC-2.1 of #172.

## Overview

In the no-commit mode (#177) a work session writes nothing to the target's tracker but its pull request (#172), so
today it claims an issue with the local lock only. That lock lives in one clone: two contributors on two machines can
take the same issue, and neither can see what the other holds.

This change gives the team one shared claims place: a GitHub repository or GitLab project that is not the target and
that every contributor can write (DL-002). The clone's mode record names it (DL-005). While one is recorded, the claim
verbs of both wrappers take, check and retire the existing claim label `sff-claim-<N>` there, reading the target issue
only. A new read lists every claim of the place with its holder. The claim gate decides from the claim check against
the place, and the work texts and Rule 8 of the setup prompt say how a team records and uses it. While none is
recorded, #172's behaviour holds unchanged. Notes and questions stay where #172 puts them (DL-003); an abandoned claim
is retired by its host (DL-004).

## Glossary

- **No-commit install**, **mode record**, **work texts**, **refused verb** — as the Glossary of
  `.claude/specs/issue-172-no-commit-work-session/requirements.md` defines them.
- **Claims place** — a GitHub repository named `<owner>/<name>`, or a GitLab project named by its path
  (`<namespace>/<project>`, the namespace one group or nested groups) or its numeric id. It holds the claim labels of
  one target.
- **Claim verbs** — GitHub `scripts/github_wrapper.py` `start-issue`, `release-issue` and `claim-check`, each also
  spelled `issue start`, `issue release` and `issue claim-check`; GitLab `scripts/gitlab_wrapper.py` `issue start`,
  `issue release` and `issue claim-check`.
- **Claim label** — the repository or project label `sff-claim-<N>` whose description names its claimer as
  `host=<h> run=<r>` (`claim_label.py`, `CLAIM_DESCRIPTION_FORMAT`), never applied to an issue.
- **Claimer** — the host (`--host`, default the machine name) and the run id (`--run-id`) a claim verb resolves
  (`resolve_claimer`).
- **Holder** — the claimer a claim label's description names.
- **Target** — the repository the GitHub wrapper serves (the working directory's `origin`), or the project the GitLab
  wrapper serves (`gitlab.project_id`).
- **Team mode** — a clone is in team mode when it is a no-commit install AND its mode record holds a claims place. A
  wrapper judges the working directory's clone, the claim gate the session's project directory's.
- **List verb** — the new read of the claims (Requirement 3), in both wrappers; the design names it.

## Requirements

### Requirement 1 — The install records the claims place (issue work item "how the install records it")

**User story:** As the operator of a no-commit install shared by a team, I want the clone to name the team's claims
place, so that every session of the clone claims there without a committed file.

- **AC-1.1** `scripts/install_mode.py set --mode no-commit --claims <place>` SHALL write the mode record holding the
  mode, the disclosure answer where `--disclosure` is given, and the place as its `claims` member. `set` without
  `--claims` SHALL write no `claims` member, replacing the record as AC-6.1 of #172 replaces it.
- **AC-1.2** IF `set --mode committed` is given `--claims`, or the value given is not a claims place (neither a path
  of two or more non-empty `/`-separated parts holding no whitespace, nor a string of ASCII digits), THEN `set` SHALL
  exit 1, naming the option, and write nothing.
- **AC-1.3** `install_mode.py get --claims` SHALL print the recorded claims place, or `none` where there is no record
  or it holds no `claims` member. IF the record cannot be read, or its `claims` member is not a claims place (null
  included), THEN it SHALL exit 1, naming the record.

### Requirement 2 — Claim, check and release on the claims place (issue AC-1, AC-3, AC-5)

**User story:** As a contributor in a team, I want an issue I claim to be mine alone across every machine, and a
release to free it, so that no two of us work the same issue and nothing of it reaches the target's tracker.

- **AC-2.1** WHILE in team mode, WHEN a start claim verb runs for issue N, the wrapper SHALL read target issue N,
  refuse it with exit 1 when it is not open, and otherwise create the claim label `sff-claim-<N>` naming the claimer
  on the claims place. It SHALL decide only from the target issue's state and the claims place's claim label, and
  SHALL send no write request to the target: no label, assignee, comment or state change on any issue, and no
  repository or project label.
- **AC-2.2** WHILE in team mode, WHEN the claims place holds, or a concurrent start creates, a claim label naming
  another claimer, the start SHALL exit 1 naming the holder, or the claim label where the claims place's re-read shows
  none, `--force` given or not (GitHub; GitLab's `issue start` has neither option). WHEN it holds one naming this
  claimer, the start SHALL exit 0 unless `--strict` is given (GitHub; GitLab's `issue start` has neither option). The
  start SHALL exit 0 only when a fresh read of the claims place shows the claim label naming this claimer.
- **AC-2.3** WHILE in team mode, a plain release verb for issue N SHALL retire the claims place's claim label where it
  names this claimer; SHALL refuse with exit 1 and no write one naming another claimer or naming none; and SHALL
  write nothing and exit 0 where the place holds none. With `--claim-host H` it SHALL retire a claim label naming host
  H, whatever its run, and write nothing otherwise, exit 0. A release SHALL send no write request to the target.
- **AC-2.4** WHILE in team mode, the claim check verb for issue N SHALL read target issue N and the claims place's
  claim label, write nothing, and exit 3 when the target issue is open and the claims place holds no `sff-claim-<N>`,
  else 0.
- **AC-2.5** IF the working directory's mode record cannot be read, or it holds `no-commit` and its `claims` member is
  not a claims place (AC-1.3), THEN the start and release claim verbs SHALL exit 2 naming the record, as AC-1.2 of #172
  refuses a write, and the claim check and the list verb SHALL read the repository or project the wrapper serves, as
  #172 leaves every read. WHILE in team mode, IF the claims place is not one the wrapper's forge can name (GitHub:
  anything but `<owner>/<name>`), or it is the target as the forge answers it (GitHub: one read of each repository;
  GitLab: the text where both are paths or both numeric ids, else one read of the claims project), THEN every claim
  verb and the list verb SHALL exit 2 with one line on standard error naming the record or the place and the problem,
  and SHALL send no write request.

### Requirement 3 — Every contributor reads the team's claims (issue AC-2)

**User story:** As a contributor in a team, I want to see which issues are claimed and by whom, so that I pick an
issue nobody holds and know whom to ask about one that is held.

- **AC-3.1** The list verb SHALL print, for every claim label of the claims place, its issue number N and its holder's
  host and run, and for a label whose description names no claimer that description; it SHALL send read requests
  only. Outside team mode it SHALL read the repository or project the wrapper serves.

### Requirement 4 — The claim gate decides from the claims place (issue AC-4)

**User story:** As a contributor in a team, I want the claim gate to stop a worktree for an issue I have not claimed
on the claims place, so that the gate guards a team as it guards a committed install.

- **AC-4.1** WHILE the session's project directory is in team mode, WHEN the `claim-before-worktree` gate
  (`src/hooks/gate_claim.py`) sees a `git worktree add` for issue N, it SHALL run the wrapper's claim check for N as
  in a committed install: block on exit 3, allow on exit 0, and allow with its no-verdict note on any other outcome.
  It SHALL start no process but that one claim check.
- **AC-4.2** The hooks SHALL read the claims place with a reader in `src/hooks/hooklib.py` that starts no process and
  never raises. For any bytes of the mode record it SHALL return the claims place `get --claims` prints for them
  (AC-1.3), and nothing where that prints `none` or exits 1.

### Requirement 5 — Forge tests write only to test repositories (issue work item "forge-facing")

**User story:** As a maintainer of this framework, I want a forge test that names a wrong claims place to be refused,
so that no test ever writes a claim label to a real repository.

- **AC-5.1** WHILE the wrappers' test marker (`-X sff_test_marker`) is set and the clone is in team mode, IF the
  claims place is not an `sff-test-*` repository (GitHub) or a `<namespace>/sff-test-*` project path (GitLab, a
  numeric id included), THEN every claim verb and the list verb SHALL exit 2 naming the claims place and the test
  marker, and SHALL send no request.

### Requirement 6 — The work texts and the setup prompt say how a team claims (issue work items)

**User story:** As a worker in a no-commit install, I want the texts to tell me where the claim lives, so that a team
session claims and releases on the claims place and a solo session keeps the local lock.

- **AC-6.1** The work texts SHALL state that in a no-commit install where `install_mode.py get --claims` prints a
  claims place, the claim is the local lock and then the start claim verb with `--run-id <run id>`; that a refused
  start releases the lock and the issue is not taken; and that the claim is released with the release verb and
  `--run-id <run id>` right before its local lock is removed, the operator's removal after the pull request is merged
  or closed included. Where it prints `none`, the claim SHALL be the local lock only. Any other exit of `get --claims`
  SHALL stop the claim step with its standard error quoted, the issue not taken. This SHALL be stated at the
  No-commit install block's Step 2 of `work-issue.md`, SELECT step 4 of the orchestrator's "The no-commit install"
  section, the claim step and the ambiguous-issue drop of `auto-work.md`, the no-commit re-claim sentence of
  `continue-work.md`, and the no-commit Step 6 of `close-session.md`. `clients/claude/rules/issue-tracking.md` SHALL
  state the same claim.
- **AC-6.2** Rule 8 of `prompts/setup-claude.txt` SHALL hold a team question in the five-line shape of
  `continuous-work.md`, asked in the one message that asks the disclosure question whenever that is asked. Its
  options SHALL be this contributor alone (the local lock) and a team (a claims place the operator names: a private
  repository or project every contributor can write). A team answer SHALL be recorded as `--claims <place>` in the
  same `install_mode.py set --mode no-commit --disclosure <answer>` that records the disclosure answer.
- **AC-6.3** Rule 8 SHALL name the prerequisites of a team answer: every contributor holds the Write role on the
  claims repository, which deleting a label requires (GitHub,
  https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization),
  or Planner or above on the claims project (GitLab, https://docs.gitlab.com/user/project/labels/); and on GitHub a
  fine-grained personal access token "is limited to access resources owned by a single user or organization"
  (https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens),
  so a claims repository with the target's owner is covered by the one fine-grained token that selects both
  repositories, and one of another owner needs a personal access token (classic), which "can access every repository
  that you can access" (same page).

### Requirement 7 — The end-to-end check (issue work item, `always-test-e2e.md`)

**User story:** As the operator, I want CI to race two claimers on a real forge, so that exclusivity and the untouched
target are proven on every change, with no human step.

- **AC-7.1** The `forge` and `forge-gitlab` CI jobs SHALL each create a second ephemeral `sff-test-*` repository or
  project as the claims place and delete it at teardown; record it in a no-commit clone of the ephemeral target; start
  two claimers with different `--host` values together on one open target issue; and assert that exactly one start
  exits 0 and the other exits 1 naming the holder, or the claim label where the claims place's re-read shows none,
  that the list verb shows the holder, and that after the holder's release the other claimer's start exits 0. They
  SHALL assert that the target issue's labels, assignees, comments and state, the target's repository or project
  labels, and the target's branch heads are the same after the check as before it.

## Unchanged behaviour

- **UB-1** WHILE the mode record is absent or holds `committed`, every claim verb, the claim gate and the committed
  steps of the work texts SHALL CONTINUE TO claim, check and release on the project's own tracker as today.
- **UB-2** WHILE the clone is a no-commit install and no claims place is recorded, the start and release claim verbs
  SHALL CONTINUE TO be refused (AC-1.1 of #172), the claim gate SHALL CONTINUE TO allow the issue worktree without
  running the wrapper (AC-2.1 of #172), and the work texts' claim SHALL CONTINUE TO be the local lock only.
- **UB-3** In a no-commit install every other refused verb of #172, `call` of a record that is not a read record
  included, SHALL CONTINUE TO be refused whatever repository or project it names, so the pull request stays the only
  write to the target.
- **UB-4** The claim label's name and description format (`claim_label.py`, byte-identical in `github_api/` and
  `gitlab_api/`), the refusal of another claimer's label under `--force`, the refusal of a re-claim under `--strict`,
  and the claim check's exit-3 contract with the gate SHALL CONTINUE unchanged.
- **UB-5** `install_mode.read_mode`, `install_mode.read_disclosure`, `setup_hooks.recorded_mode`, the git hooks'
  `recorded_mode` and `hooklib.recorded_install_mode` SHALL CONTINUE TO read their own members and ignore `claims`.
- **UB-6** The test marker's refusal of the target (`_refuse_unless_ephemeral`) SHALL CONTINUE TO run before the
  no-commit refusal (UB-5 of #172).

## Residuals

- The claims carried over into the companion's tracker when one is bound: #186.
- The Kiro work texts: #196.
- A claims repository of another owner than the target needs a classic token (AC-6.3); a second credential file for
  the claims place, which would keep the target's token limited to the target: ledger.
- Rule 8 does not name that a fine-grained token cannot contribute where the user is an outside or repository
  collaborator (the AC-6.3 token page): ledger.
- One claims place serves one target: two targets sharing one place collide on `sff-claim-<N>`: ledger.
- An abandoned claim has no expiry; only a release by its host (`--claim-host`) retires it: ledger.
- An install whose disclosure question was answered before this change is not asked the team question by a setup
  re-run: ledger.

## User Prompts

The operator's prompts that drove this spec, verbatim from `prompts.md`:

2026-12-27, on #166:

> Split 166 into child issues using the issue intake agent

2026-12-28, the answer on #166 that filed this issue:

> Team from stage 1

2026-12-31, the backlog run that picked #191:

> /auto-work
