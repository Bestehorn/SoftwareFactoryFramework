# Requirements — issue #196: work an issue from Kiro in the no-commit mode, ending at an open pull request

Type: FEATURE. Tier: M (DL-001). Client: Kiro. Binding decisions: DL-001 to DL-007, DL-016, DL-017
(`decisions/decision-log.md`).
Inputs: `research/r1-kiro-worktree-carry.md` (R1), `research/r2-kiro-texts-and-twin.md` (R2). Stage 1 of #166.

## User Prompts

Verbatim from `prompts.md`, 2027-01-01, the backlog run that picked #196:

> /auto-work

## Ask

The body of issue #196, verbatim:

> The Kiro twin of N6 (#178) and N7 (#172), stage 1. In the no-commit mode `.kiro/` is untracked, so the per-issue
> worktree the Kiro orchestrator cuts off `origin/<main>` holds no install; it must carry a working one, removed with
> the worktree. A Kiro work session on such a target writes nothing to the target's tracker, keeps spec, ledger and
> lessons out of the pushed branch, and ends at "pull request open"; the maintainers merge.

## Introduction

No Kiro work text names the no-commit mode; Kiro has no `work-issue` prompt, so the Kiro orchestrator carries what the
Claude one hands to `/work-issue`'s No-commit install block (R2). `worktree-install` refuses a Kiro target (R1). This
change gives the step a Kiro form (DL-003), runs it at PREPARE, and maps every tracker write, spec push, merge and
teardown of the Kiro work texts onto the no-commit install. The gates and wrappers already apply (R2).

## Glossary

- **No-commit install** — `python scripts/install_mode.py get`, run from the session's directory, prints `no-commit`.
- **Main checkout** — the clone's main working tree: the Kiro session's directory, holding the hidden install.
- **Hidden install** — the files the Kiro no-commit install (#194) writes in the main checkout, each under an anchored
  entry of the clone's exclude file; `install_mode.hidden_paths` lists them.
- **Per-issue worktree** — `.kiro/worktrees/issue-<X>`, created by `## PREPARE` step 2's
  `git worktree add .kiro/worktrees/issue-<X> -b issue-<X>-<slug> origin/<main>`.
- **The step** — `python scripts/install_mode.py worktree-install`. **Kiro form**: given `--client kiro` (DL-004).
  **Claude form**: without it, as #178 ships it.
- **Kiro work texts** (the issue's "Kiro texts") — `clients/kiro/agents/issue-work-orchestrator.md` and `.json`,
  `clients/kiro/prompts/auto-work.md`, `continue-work.md`, `close-session.md`, and in `prompts/setup-kiro.txt` § 8.29,
  § 8.30, § 8.32, Rule 8, PART 8A.5's `@auto-work` paragraph, 9.4a and 9.4c.
- **Head** — the last commit of the pull request's branch, by its full SHA.
- **End state** — the verdict row whose Now cell is `pull request open — target CI green` (`clients/common/docs/delivery.md`
  § 1).

## Requirements

### Requirement 1 — The Kiro form of the step (work item 1, DL-003)

**User story:** As a Kiro worker, I want one shipped command to place a working install in a worktree, so that its
gates and scripts run.

- **AC-1.1** `install_mode.py worktree-install --client kiro --path WORKTREE`, run from the top of the main checkout of
  a no-commit install with WORKTREE a linked worktree of its clone, SHALL copy to the same path below WORKTREE each file
  the main checkout holds and does not track under `.kiro/hooks-bin/`, under each `hidden_paths` entry that is
  `scripts` or lies under it, under `.kiro/steering/`, and at `.kiro/FRAMEWORK_COMMIT`, `__pycache__/` excepted, and
  SHALL place no other file.
- **AC-1.2** IF the main checkout holds no `.kiro/hooks-bin/kiro_hooks.py`, THEN the Kiro form SHALL exit 1 before any
  write, with a `worktree-install:` line naming that path. Every other refusal of the Claude form but the local settings
  file's, and its undo of a failed write (`install_mode.py` docstring, REFUSALS and EXIT CODES), SHALL apply to it.
- **AC-1.3** The Kiro form SHALL write no `.claude/` path and need none, on Windows included, and SHALL write nothing
  in the git common directory and no path outside WORKTREE, Python caches excepted.
- **AC-1.4** WHEN the Kiro form succeeds, it SHALL print `placed <path>` per file, then `installed <worktree>` with
  forward slashes, and exit 0.
- **AC-1.5** `--client` SHALL take `claude`, the default, or `kiro`, as `marker --client` does.

### Requirement 2 — The worktree carries the install and loses it with the worktree (issue AC-1, AC-2)

**User story:** As a worker, I want the install in place before the worktree's first command and gone with it, so
that no work is ungated and nothing is left behind.

- **AC-2.1** (issue AC-1) WHILE the no-commit mode is active, WHEN the Kiro orchestrator creates
  `.kiro/worktrees/issue-<N>/`, it SHALL place a working install in it first and SHALL remove it with the worktree.
- **AC-2.2** `## PREPARE` step 2 SHALL run `install_mode.py get` from the session's directory after its
  `git worktree add`. Where it prints `no-commit`, PREPARE SHALL run the Kiro form on the worktree from the session's
  directory, before any other command runs in the worktree (step 3's venv included) and before any delegate is
  dispatched for it. Where it prints `committed` or `not-installed`, no step SHALL run.
- **AC-2.3** (issue AC-2) WHEN that step has run, the `kiro_command` command SHALL find its dispatcher from the worktree,
  and `git -C <worktree> status --porcelain` SHALL print nothing. "Find its dispatcher": `kiro_command("preToolUse")`,
  run with the worktree as working directory and an `execute_bash` call of `git commit --no-verify` as its payload,
  starts the worktree's `.kiro/hooks-bin/kiro_hooks.py` (`kiro_hooks.KIRO_LAUNCHER`), which blocks it with exit 2.
- **AC-2.4** WHEN the step has exited 0, each file AC-1.1 names SHALL be readable below the worktree's top with the
  bytes the main checkout held at the step.
- **AC-2.5** IF `get` or the step exits non-zero, THEN PREPARE SHALL run no other command in the worktree and dispatch no
  delegate for it, SHALL remove the worktree and its branch (`git worktree remove` plain, `--force` only where git
  refuses because the step stopped mid-write, then `git branch -D issue-<X>-<slug>`), and SHALL escalate once, quoting
  the standard error in the `AWAITING_USER` line, not on the issue.
- **AC-2.6** WHEN a plain `git worktree remove` removes a per-issue worktree the step populated, its directory SHALL be
  gone with everything the step placed, `git worktree list` SHALL no longer name it, and every file of the main
  checkout's hidden install SHALL hold the bytes it held before the step.
- **AC-2.7** `## MERGE_CLEANUP` step 2 (which `## QUEUE` step 4 and `## HAND_OFF` step 4 follow) and `close-session.md`
  Step 6 SHALL state that these removals are not run in the no-commit mode, and that where a no-commit worktree is
  removed (AC-2.5's path) the removal takes its carried install with it, every carried path being excluded.
- **AC-2.8** The Kiro work texts and § 8.29's worktree bullet SHALL state that the close-out of every no-commit issue, a
  disclosure stop and an escalation included, keeps its worktree, local branch, remote branch where one exists and
  local lock, and pushes nothing; the one exception is AC-2.5's failure path, which removes the worktree and its branch
  and keeps the local lock.

### Requirement 3 — No tracker write (issue AC-3, DL-002 a)

**User story:** As a maintainer, I want my tracker left as I left it, so that the framework never appears there.

- **AC-3.1** (issue AC-3) WHILE the no-commit mode is active, the Kiro texts SHALL direct no claim, label, assignment,
  comment, checklist tick, close, reopen or create on the target's tracker.
- **AC-3.2** Discovery D3 SHALL record the install mode, read once with `python scripts/install_mode.py get`. Where it
  prints `no-commit`, one section of the orchestrator SHALL name each part of a phase it replaces, and SHALL state that
  in a committed install none of it applies.
- **AC-3.3** The Kiro work texts SHALL state that in a no-commit install the claim is the local lock only: SELECT step 4
  runs no claim verb, steps 1 and 3 take no issue whose `.locks/issue-<N>.lock` exists whatever its owner's state, and
  SELECT takes no `framework-update` issue and runs no `framework_update_issue.py take`. Non-negotiable 3 of
  `auto-work.md` SHALL state the same.
- **AC-3.4** The Kiro work texts SHALL state that in a no-commit install every note and question they put on issue X
  goes to the spec's `qa_log.md` and the run's `resume_state.md`, a note there holding no `Name: value` line but
  `AWAITING_USER`: CLASSIFY's batch, FIX's "keep issue X current", FIX step 1's clarifying question, Remote Sync 3b's
  conflict note, DOCUMENT's note, the Escalation question, and `auto-work.md`'s "Keep issue N itself updated live" and
  its escalation stop. No path releases a tracker claim; DOCUMENT ticks nothing and writes `evidence/REPORT.md`.
- **AC-3.5** The Kiro work texts SHALL state that in a no-commit install Remote Sync 1c, `continue-work.md` Step 2 and
  `close-session.md` Step 3 run no `framework_update_issue.py file`, and that discipline C's defect becomes a
  findings-ledger row.
- **AC-3.6** In a no-commit install, `close-session.md` Step 2 SHALL read nothing, its row
  `no-commit: the tracker list is the maintainers'`. Step 7 SHALL comment on and close nothing, its row ✅
  `no-commit: nothing written to the tracker`.

### Requirement 4 — The branch carries code and tests only (issue AC-4)

**User story:** As a maintainer, I want the change and its tests only, so that no framework file reaches my repository.

- **AC-4.1** (issue AC-4) WHILE the no-commit mode is active, the pushed branch SHALL contain no path under `.kiro/`, and
  the clean-tree wording SHALL name the local exclude instead of a `.gitignore` edit.
- **AC-4.2** The Kiro work texts SHALL state that in a no-commit install the spec directory is
  `<worktree>/.kiro/specs/<slug>`, FIX runs no SPEC PUSH (no spec commit, no spec push), and every commit carries code
  and tests only: DOCUMENT's commit, PR step 2's staging, and `auto-work.md`'s spec-process bullet.
- **AC-4.3** The Kiro work texts SHALL state that in a no-commit install the ledger rows and lessons
  `memory_compile.py` writes stay uncommitted in the hidden files of the main checkout.
- **AC-4.4** The Kiro work texts SHALL state that in a no-commit install the pull request body names issue X with
  `Refs #X`, describes the change and its tests, and names no path the clone's exclude file hides.
- **AC-4.5** § 8.29 and `close-session.md` Step 4 SHALL name, for a no-commit install, an entry written with
  `python scripts/install_mode.py exclude` as the remedy for an unignored never-commit file, in place of a `.gitignore`
  entry.

### Requirement 5 — The session ends at an open pull request with the target's CI green (issue AC-5, DL-002 c, DL-016)

**User story:** As the operator, I want the session to end when its pull request waits only for the maintainers.

- **AC-5.1** (issue AC-5) WHEN the pull request is open, the session SHALL end with that as its recorded end state,
  without approving, merging or enqueueing.
- **AC-5.2** The Kiro work texts SHALL state that in a no-commit install the issue branch is first pushed at PR step 3,
  after `python scripts/install_mode.py get --disclosure` (DL-006). `not-required`: the push, then `create-pr` /
  `mr create`. `required` or `unasked`: no push and no pull request, the row `blocked: the target requires a
  disclosure` or `blocked: no disclosure answer recorded`, and an `AWAITING_USER` line naming the branch, the worktree
  and, for `unasked`, `install_mode.py set --mode no-commit --disclosure <required|not-required>`. Any other exit: no
  push and no pull request; the step stops, its standard error quoted in the `AWAITING_USER` line. The session runs no
  `install_mode.py set`.
- **AC-5.3** The Kiro work texts SHALL state that once the pull request is open the session lists the CI runs of the
  head (GitHub `ci runs --sha <full SHA>`; GitLab `mr checks <iid>`, the newest pipeline of each `ref`, a listing taken
  after a push leaving out every pipeline a listing taken before that push held). It waits for each listed run with
  `wait-run <id> --timeout-seconds 540` (GitLab `pipeline wait`), re-issued while it exits 11. It lists the runs again
  after the last wait, and awaits a run the new listing adds the same way.
- **AC-5.4** The Kiro work texts SHALL state that WHEN every run of a listing taken after the last wait has concluded
  with success, issue X's row is the end-state row: PR `#<n> open` (GitLab `!<iid> open`), Tasks `—`, Next
  `maintainers`. A single-issue run then appends `Phase: DONE` and `Status: COMPLETED` to `resume_state.md`. A loop run
  marks X `pull request open` in `issue_queue.md` and continues at refresh → LOAD_ISSUES.
- **AC-5.5** The Kiro work texts SHALL state that a run whose wait exits 10 and that has a failed job (GitLab: read with
  `ci grep <pattern> <id> --failed-only`) is fixed as PR step 6 fixes a red run and pushed once. Any other run that
  does not conclude with success gives the row `blocked: CI run <id> did not pass`. Only a second empty listing gives
  `blocked: no CI run on the head`. Each such row has an `AWAITING_USER` line naming the pull request.
- **AC-5.6** The Kiro work texts SHALL state that in a no-commit install PR step 5, QUEUE, HAND_OFF, MERGE_CLEANUP and
  RESOLVE are not run, and no `approve-pr`, `merge-pr`, `enqueue-pr`, `record-landing` or `check-handoff` runs. Neither
  delivery setting is read, a sibling branch's open pull request does not hold the push, and PROOF_GATE's whole-suite
  verdict is the pre-push hook's local run (#179), as the Claude orchestrator's `# The no-commit install` states.
- **AC-5.7** "The SESSION verdict" SHALL name the end state among the Now values and count an end-state row as
  delivered under `SESSION: CAN CLOSE`. In a no-commit install: `close-session.md` Step 1's done SHALL be the end
  state; its Issues grammar SHALL hold `worked → pull request open, target CI green`; Step 6's row SHALL be ✅
  `kept for open PR #<n>`, ✅ `kept: disclosure stop, no pull request`, or ✅ `kept: escalated, no pull request`.
- **AC-5.8** `auto-work.md`'s DONE exit and `continue-work.md`'s definition of done SHALL name the end state for a
  no-commit install. `continue-work.md`'s resume step SHALL take an open pull request whose head's CI is green to the
  end state, with no re-claim, enqueue or MERGE_CLEANUP. The end state SHALL be held by the SESSION verdict and the
  run state; in a no-commit install the `/goal` sentence of `continue-work.md` and of PART 8A.5 SHALL name the end
  state `pull request open — target CI green` in place of `implemented and closed` (DL-016).

### Requirement 6 — The setup prompt and the descriptor (work items: steering, `@auto-work`, hooks)

**User story:** As the operator, I want no installed steering, prompt or descriptor to contradict a no-commit session.

- **AC-6.1** For a no-commit install, § 8.29 SHALL state AC-4.5's remedy and AC-2.8's close-out. § 8.30 SHALL state that
  the target's tracker takes no write, that the claim is the local lock, and that notes, questions and answers go to
  the spec's `qa_log.md` and the run's `resume_state.md`. § 8.32 SHALL state that the filing gate refuses every create
  and that a ledger row stays uncommitted in the hidden ledger.
- **AC-6.2** PART 8A.5's `@auto-work` paragraph and 9.4a's description and prompt SHALL name, for a no-commit install,
  the local lock as the claim and the end state in place of the merge and close. 9.4c's prompt SHALL name the end state
  as done and the close-out of AC-2.8.
- **AC-6.3** The `description` of `clients/kiro/agents/issue-work-orchestrator.json` SHALL state that in a no-commit
  install the agent writes nothing to the tracker and ends at an open pull request with the target's CI green.
- **AC-6.4** WHILE in the no-commit mode, the installed `.kiro/agents/issue-work-orchestrator.json` SHALL hold no
  `\\.gitignore` entry in `toolsSettings.write.allowedPaths` (DL-005).
- **AC-6.5** Rule 8's sentence naming as not yet available the capabilities the mode lacks SHALL name the update of
  this install (#195) and SHALL NOT name #196. TXT-9 (`test_rule_8_names_the_capabilities_not_yet_available`) SHALL
  pin that sentence to #195 alone (DL-002 b, DL-007).

### Requirement 7 — The automated end-to-end check (work item, `always-test-e2e.md`)

**User story:** As the maintainer, I want CI to prove the carry on Linux and Windows, with no person in the loop.

- **AC-7.1** A check `test/e2e_installer/e2e_<name>.py` SHALL build a temporary git repository holding a Kiro no-commit
  hidden install (the mode record, `/.kiro` and the `scripts/` entries excluded, `.kiro/hooks-bin/` from `src/hooks/`,
  `.kiro/steering/`, the marker, `scripts/install_mode.py`) and no `.claude/`. It SHALL create a worktree with PREPARE's
  `git worktree add` form, assert UB-2 there, run the Kiro form, assert AC-1.1, AC-1.4, AC-2.3 and AC-2.4, remove the
  worktree with a plain `git worktree remove`, and assert AC-2.6.
- **AC-7.2** The `installer-e2e` job of `.github/workflows/ci.yml` SHALL run it on `ubuntu-latest` and `windows-latest`
  through its existing command, `test/e2e_installer/pytest.ini` (`python_files = e2e_*.py`) collecting it, with no
  change to the job. No step SHALL need a person, and no Kiro session runs: the check stops at the launcher.

## Unchanged behaviour

- **UB-1** The committed Kiro install SHALL CONTINUE TO claim, comment, push the spec and merge as today, with no added
  step: WHILE `get` prints `committed` or `not-installed`, the Kiro work texts read as today, the descriptor is
  installed as today, and PART 8A.5's `/goal` sentence keeps its committed wording.
- **UB-2** `KIRO_LAUNCHER` SHALL CONTINUE TO exit 0 when the dispatcher is absent.
- **UB-3** The Claude form SHALL CONTINUE TO carry, refuse and print as #178 ships it, a main checkout without
  `.claude/hooks/hooks.py` still refused. Every Claude text (`clients/claude/`, `prompts/setup-claude.txt`) SHALL
  CONTINUE unchanged.
- **UB-4** The gates and wrappers SHALL CONTINUE unchanged: the claim-gate allow, the filing-gate refusal, the
  issue-loop release and the wrappers' no-commit refusals already apply to Kiro (R2 § Already in force).
- **UB-5** Rule 8's `skipped: #196` rows SHALL CONTINUE, and TXT-7 (`test_every_row_of_rule_8_takes_one_branch`) SHALL
  CONTINUE TO accept them (DL-002 b, DL-007).

Superseded: #178 UB-5 ("Kiro SHALL CONTINUE unaffected") and its pin `test/test_worktree_install_texts.py`
`test_no_kiro_file_names_the_step` no longer hold, since the Kiro texts name the step (DL-003).

## Out of scope

- The Kiro companion (#193): every Kiro no-commit session is unbound.
- A team claim for Kiro: Kiro setup's Rule 8 asks no claims question (DL-002 a).
- The Kiro CLI V3 descriptor format, which skips `toolsSettings` (#131).
- The update of a Kiro no-commit install and `## UPDATE`'s worktree (#195).
- Whether a main-checkout session's ignore walker hides the nested worktree (R1 § Visibility and removal, unsettled);
  Rule 8's search bullet (`git grep --untracked --no-exclude-standard`) is the documented fallback.
- The tracker texts of the other Kiro agents: the filing gate and the wrappers refuse their writes (UB-4).

## Residuals

- The operator's plain `git worktree remove` after the merge deletes `<worktree>/.kiro/specs/<slug>`, which is ignored
  (R1 § Visibility and removal). Keeping specs is the companion's (#193).
