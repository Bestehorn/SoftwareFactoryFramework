# Design — issue #196: work an issue from Kiro in the no-commit mode, ending at an open pull request

Tier M (DL-001). Input: `requirements.md` (frozen criteria AC-1.1 to AC-7.2, UB-1 to UB-5) and DL-001 to DL-007. This
design's choices between alternatives: DL-008 to DL-020 (`decisions/decision-log.md`).

## User Prompts

Verbatim from `prompts.md`, 2027-01-01, the backlog run that picked #196:

> /auto-work

## Overview

Two parts.

1. **Code (C1).** `install_mode.py worktree-install` gains a Kiro form, selected with `--client kiro`. It is the same
   step: the same request, plan and writes, with the Kiro roots, the Kiro dispatcher check and no local settings file.
2. **Texts (C2 to C8).** The Kiro work texts gain the no-commit mapping that the Claude orchestrator hands to
   `/work-issue`'s No-commit install block. Kiro has no `work-issue` prompt, so the Kiro orchestrator carries the
   mapping in its own `# The no-commit install` section, anchored at D3, PREPARE step 2, MERGE_CLEANUP step 2 and the
   SESSION verdict (DL-012). The prompts, the steering blocks of `prompts/setup-kiro.txt` and the descriptor are
   edited at the sites the criteria name.

Tests: a unit module for C1, a text-pin module for the Kiro work texts, edits to two existing pin modules, and an
end-to-end check under `test/e2e_installer/` that the existing `installer-e2e` job collects.

Nothing changes under `src/hooks/`. The gates and wrappers already key on the no-commit record (UB-4). Nothing changes
under `clients/claude/` or `prompts/setup-claude.txt` (UB-3), nor `.github/workflows/` (AC-7.2).

## Components

### C1 — The Kiro form of `worktree-install`

**Files:** `src/payload/scripts/install_mode.py`.

**Symbols:**
- **Added constants:**
  - `KIRO_HOOKS_RELATIVE` (`.kiro/hooks-bin`);
  - `KIRO_DISPATCHER_RELATIVE` (`.kiro/hooks-bin/kiro_hooks.py`);
  - `KIRO_STEERING_RELATIVE` (`.kiro/steering`);
  - `DISPATCHER_OF`, a client-keyed mapping as `MARKER_OF` is: `claude` → `DISPATCHER_RELATIVE`, `kiro` →
    `KIRO_DISPATCHER_RELATIVE`.
- **Added function:** `_hidden_scripts(*, clone)`, the filter `_runtime_roots` applies today: each `hidden_paths`
  entry that is `scripts` or lies under it.
- **Changed:**
  - `_runtime_roots(*, clone)` becomes `(HOOKS_RELATIVE, *_hidden_scripts(clone=clone))`. Its result and its caller
    `survey` (companion bind) are unchanged (DL-008).
  - `WorktreeRequest` gains `client: str = CLIENT_CLAUDE`.
  - `worktree_request(*, working, given, client=CLIENT_CLAUDE)` records `client` in the request.
  - `carried_roots(*, clone, client=CLIENT_CLAUDE)`:
    - Claude: `(*_runtime_roots(clone=clone), RULES_RELATIVE)`, as today.
    - Kiro: `(KIRO_HOOKS_RELATIVE, *_hidden_scripts(clone=clone), KIRO_STEERING_RELATIVE, KIRO_MARKER_RELATIVE)`.
  - `_carried_sources`:
    - checks `DISPATCHER_OF[request.client]` in place of `DISPATCHER_RELATIVE`, with the same message shape:
      `worktree-install: <dispatcher>: the main checkout <main> holds no such file, so it holds no install to
      carry`;
    - reads `carried_roots(clone=clone, client=request.client)`;
    - takes the local-settings step only where `request.client` is `claude` and `LOCAL_SETTINGS_PER_WORKTREE`
      holds.
  - `_command_worktree_install` passes `client=arguments.client`.
  - `_parser`: the `worktree-install` subparser gains `OPTION_CLIENT` with `choices=CLIENTS` and
    `default=CLIENT_CLAUDE`, as the `marker` subparser has it. Its help and the subcommand's help text name the Kiro
    roots.
  - The module docstring:
    - USAGE: `worktree-install [--client {claude,kiro}] --path WORKTREE`, plus one sentence on the Kiro form's roots
      and that it writes no `.claude/` path.
    - REFUSALS: the dispatcher refusal names `.kiro/hooks-bin/kiro_hooks.py` for `--client kiro`, and the
      local-settings refusal is the Claude form's.
    - EXIT CODES: unchanged.

**Behaviour:**
- **The request.** R1 to R3 are judged as today, whatever the client.
- **The plan.**
  - R4 is the client's dispatcher.
  - R5 to R8 apply to the Kiro roots unchanged: `_source_problem`, `_is_hidden`, `_destination_problems`.
  - R9 is never judged for Kiro, because no local settings source is read.
  - `found_set` walks the Kiro roots in order. It enters no `__pycache__`, finds a missing root as nothing, and drops
    every path the main checkout tracks. `.kiro/worktrees/` lies under no Kiro root, so the worktree itself is never
    walked.
- **The writes.** `place_worktree` and `_undo` run unchanged: `placed <path>` per file in plan order, then
  `installed <worktree>` with forward slashes, exit 0. A failed write or read-back undoes every write of the run.
- **Where it writes.** Every destination is `<worktree>/<relative>`, with a relative path under a Kiro root, so the
  Kiro form writes no `.claude/` path and nothing in the git common directory.
- **Satisfies:** AC-1.1 to AC-1.5, AC-2.4, UB-3.

### C2 — The Kiro orchestrator: `# The no-commit install` and its anchors

**Files:** `clients/kiro/agents/issue-work-orchestrator.md`.

**In-place edits.** These are the sites the criteria fix; every other site is named by the new section (DL-012).

- **D3 Conventions.**
  - D3 first records the INSTALL MODE, read once with `python scripts/install_mode.py get`. Where it prints
    `no-commit`, "The no-commit install" below replaces the parts of the phases it names.
  - D3 records the DELIVERY MODE and the merge authority only outside a no-commit install.
  - Criteria: AC-3.2, AC-5.6.
- **PREPARE step 2.** Between the `git worktree add .kiro/worktrees/issue-<X> -b issue-<X>-<slug> origin/<main>`
  sentence and "Resolve and record":
  - Run `python scripts/install_mode.py get` from the session's directory.
  - It prints `no-commit`: run `python scripts/install_mode.py worktree-install --client kiro --path
    .kiro/worktrees/issue-<X>` from the session's directory, as its own command, before any other command runs in the
    worktree (step 3's venv included) and before any delegate is dispatched for it.
  - It prints `committed` or `not-installed`: no step runs.
  - If `get` or the step exits non-zero:
    - run no other command in the worktree and dispatch no delegate for it;
    - run `git worktree remove .kiro/worktrees/issue-<X>`, with `--force` only where git refuses because the step
      stopped mid-write, then `git branch -D issue-<X>-<slug>`;
    - escalate once as "Escalation" says, quoting the standard error in the `AWAITING_USER` line of
      `resume_state.md`, not on the issue;
    - the local lock is kept (DL-014).
  - Criteria: AC-2.1, AC-2.2, AC-2.5, AC-2.8.
- **MERGE_CLEANUP step 2.** One sentence states two things:
  - this removal is not run in the no-commit mode;
  - where a no-commit worktree is removed (PREPARE step 2's failure path), the removal takes its carried install
    with it, every carried path being excluded.
  - `## QUEUE` step 4 and `## HAND_OFF` step 4 follow this step, so the sentence covers them.
  - Criterion: AC-2.7.
- **"The SESSION verdict".**
  - Now adds `pull request open — target CI green`, glossed: no-commit install; the pull request is open on the
    target, every CI run of its head passed, and the maintainers merge.
  - The `SESSION: CAN CLOSE` head counts a `pull request open — target CI green` row as delivered in a no-commit
    install.
  - Tasks is `—` on that row.
  - PR adds GitLab `!<iid> open`.
  - Next adds `maintainers`.
  - Criteria: AC-5.4, AC-5.7.

**New section, placed between `# Discovery` and `# The Outer Loop`.**

It opens with two statements:
- where D3's `get` printed `no-commit`, the section replaces the parts of the phases it names;
- in a committed install none of it applies, and every phase reads as written.

The section then has one bullet per row below: the part replaced, then its statement, carrying the phrases the pins
read (§ Testing strategy, KT rows).

| Part replaced | Statement in a no-commit install | Criteria |
|---|---|---|
| The tracker | The target's tracker takes no write: no claim, label, assignment, comment, checklist tick, close, reopen or create. No path releases a tracker claim. | AC-3.1, AC-3.4 |
| Notes and questions | Every note and question goes to the spec's `qa_log.md` and the run's `resume_state.md`, and the five-line message is still sent. A note in `resume_state.md` holds no `Name: value` line but `AWAITING_USER`. This covers CLASSIFY's batch, FIX's "keep issue X current", FIX step 1's clarifying question, Remote Sync 3b's conflict note, DOCUMENT's note and the Escalation question. | AC-3.4 |
| Remote Sync 1c; discipline C | Remote Sync 1c runs no `framework_update_issue.py file`. A defect for `issue-intake-agent` becomes a ledger row of the findings ledger. | AC-3.5 |
| SELECT | The claim is the local lock only: SELECT step 4 runs no claim verb, steps 1 and 3 take no issue whose `.locks/issue-<N>.lock` exists, whatever its owner's state, and SELECT takes no `framework-update` issue and runs no `framework_update_issue.py take`. | AC-3.3 |
| FIX | The spec directory is `<worktree>/.kiro/specs/<slug>`. FIX runs no SPEC PUSH: no spec commit and no spec push. Every commit carries code and tests only. The ledger rows and lessons `memory_compile.py` writes stay uncommitted in the hidden files of the main checkout. Step 1's ambiguous-issue path is Resolution 2. IMPLEMENT's batch boundary pushes nothing and awaits no run: the fragment's "Push the branch ONCE" and FIX's "ONE push" are PR step 3's push, the branch's first, and their CI wait (the fragment's steps 2 and 3, FIX's "the PR's CI verdict awaited") is PR step 6's. VERIFY follows the last wave's commit with no CI run id, `adversarial-verifier` taking the case its step 1 names, no CI run for the SHA. | AC-4.2, AC-4.3, AC-2.8, AC-5.2, AC-5.6 |
| PROOF_GATE | It runs no push. The whole-suite verdict is the pre-push hook's local run (#179) at PR step 3's push, which refuses the push on a red suite. | AC-5.2, AC-5.6 |
| DOCUMENT | No note and no tick. The writeup goes to `evidence/REPORT.md`. The commit carries code and tests only. | AC-3.4, AC-4.2 |
| PR steps 1, 2, 4 | A sibling branch's open pull request does not hold the push. Step 2 stages code and tests only. The body names issue X with `Refs #X`, describes the change and its tests, and names no path the clone's exclude file hides. | AC-5.6, AC-4.1, AC-4.2, AC-4.4 |
| PR step 3 | The issue branch is first pushed here, after `python scripts/install_mode.py get --disclosure`:<br>• `not-required`: the push, then `create-pr` / `mr create`.<br>• `required`: no push and no pull request; the row `blocked: the target requires a disclosure`, with an `AWAITING_USER` line naming the branch and the worktree.<br>• `unasked`: no push and no pull request; the row `blocked: no disclosure answer recorded`, with an `AWAITING_USER` line naming the branch, the worktree and `install_mode.py set --mode no-commit --disclosure <required\|not-required>`.<br>• Any other exit: no push and no pull request; the step stops, its standard error quoted in the `AWAITING_USER` line.<br>The run runs no `install_mode.py set`. | AC-5.2 |
| PR step 5 | Not run. No `approve-pr`, `merge-pr`, `enqueue-pr`, `record-landing` or `check-handoff` runs, and neither delivery setting is read. | AC-5.1, AC-5.6 |
| PR step 6 | The CI of the head (`git -C <worktree> rev-parse HEAD`):<br>• The first listing comes once the pull request is open. GitHub: `ci runs --sha <full SHA>`, each run awaited with `wait-run <id> --timeout-seconds 540`. GitLab: `mr checks <iid>`, the newest pipeline of each `ref` awaited with `pipeline wait <id> --timeout-seconds 540`, a listing taken after a push leaving out every pipeline a listing taken before that push held.<br>• Each wait is re-issued while it exits 11. The runs are listed again after the last wait, and a run a new listing adds is awaited the same way.<br>• A run whose wait exits 10 and that has a failed job (GitLab: read with `ci grep <pattern> <id> --failed-only`) is fixed as a red run is, and pushed once.<br>• Any other run that does not conclude with success: the row `blocked: CI run <id> did not pass`.<br>• Only a second empty listing: the row `blocked: no CI run on the head`.<br>• Each blocked row has an `AWAITING_USER` line naming the pull request.<br>• Every run of a listing taken after the last wait green: the end-state row `pull request open — target CI green` (PR `#<n> open` / `!<iid> open`, Tasks `—`, Next `maintainers`). A single-issue run then appends `Phase: DONE` and `Status: COMPLETED`; a loop marks X `pull request open` in `issue_queue.md` and continues at refresh → LOAD_ISSUES. | AC-5.1, AC-5.3, AC-5.4, AC-5.5 |
| QUEUE, HAND_OFF, MERGE_CLEANUP, RESOLVE, and the `# Resume protocol` bullets that lead to them | Not run; a resumed open pull request goes to PR step 6's CI wait and its end state, as continue-work Step 4 says. | AC-5.6, AC-5.8 |
| Close-out | The close-out of every no-commit issue, a disclosure stop and an escalation included, keeps its worktree, local branch, remote branch where one exists and local lock, and pushes nothing, but for PREPARE's failure path, which removes a worktree the step could not install and its branch, and keeps the local lock. | AC-2.5, AC-2.8 |
| Escalation | The question goes to `qa_log.md` and `AWAITING_USER`. It comments on nothing and releases no claim. | AC-3.4 |

### C3 — The descriptor and its installed copy

**Files:** `clients/kiro/agents/issue-work-orchestrator.json`; `prompts/setup-kiro.txt` (Rule 8's table).

- **The shipped descriptor's `description`** gains one sentence: in a no-commit install the agent writes nothing to
  the tracker, and ends at an open pull request with the target's CI green (AC-6.3). Its `toolsSettings` and `hooks`
  are unchanged, and `toolsSettings.write.allowedPaths` keeps `\\.gitignore` (DL-005, UB-1).
- **Rule 8's PART 8A row.** The row for `.kiro/agents/`, `.kiro/specs/_workflow/phases/`, `.kiro/docs/`,
  `.kiro/hooks-bin/`, `.kiro/prompts/` keeps its branch, `untracked only: a tracked .kiro/hooks-bin/*.sh is not
  deleted`, and adds one clause: `.kiro/agents/issue-work-orchestrator.json` is written without the `\\.gitignore`
  entry of its `toolsSettings.write.allowedPaths`.
- Rule 8's table holds what setup writes differently in the no-commit mode, so the descriptor's write path (AC-6.4) is
  a PART 8A row clause and PART 8A.1 is not edited (DL-011). The C7 statements are written the same in both installs,
  each keyed by "no-commit install", as #172's clauses are in `clients/claude/rules/keep-git-clean.md`, so they change
  no Part's text for the mode (DL-019).
- Criteria: AC-6.3, AC-6.4, UB-1.

### C4 — `clients/kiro/prompts/auto-work.md`

Each statement opens with "In a no-commit install," (`python scripts/install_mode.py get` prints `no-commit`); the
committed wording stays.

| Site | Statement | Criteria |
|---|---|---|
| Non-negotiable 3 | The sentence of C2's SELECT row. | AC-3.3 |
| Non-negotiable 5 | An issue keeps its worktree, local branch, remote branch where one exists and local lock at its close-out, and pushes nothing, but for PREPARE's failure path, which removes a worktree the step could not install and its branch, and keeps the local lock. | AC-2.8 |
| "Commit the reviewed spec artifacts" bullet | No spec commit and no spec push: the spec stays in `<worktree>/.kiro/specs/<slug>`, and every commit carries code and tests only. | AC-4.2 |
| "Keep issue N itself updated live" bullet | The tracker takes none of it: the notes, the Q&A and the progress go to the spec's `qa_log.md` and `resume_state.md`. | AC-3.4 |
| Exit 1, DONE | Every issue worked ends at the end state `pull request open — target CI green`. | AC-5.8 |
| Exit 2, the escalation | The specifics and the question go to the spec's `qa_log.md` and the `AWAITING_USER` line, with no comment on the issue and no release; an escalated issue, an ambiguous one included, keeps its worktree, local branch, remote branch where one exists and local lock, and pushes nothing (Resolution 2; DL-024). | AC-3.4, AC-2.8 |

### C5 — `clients/kiro/prompts/continue-work.md`

| Site | Statement | Criteria |
|---|---|---|
| Step 2 | In a no-commit install, it runs no `framework_update_issue.py file`. | AC-3.5 |
| Step 4 | One sentence (DL-024): in a no-commit install, the CI wait of the orchestrator's no-commit section is re-issued when the pull request is open and CI is running, and an open pull request whose head's CI is green goes to the end state, with no re-claim, enqueue or MERGE_CLEANUP. | AC-5.8 |
| "Then continue the recorded phase to a terminal state." | In a no-commit install, the definition of done is the end state `pull request open — target CI green` instead. | AC-5.8 |
| The `/goal continue to work until the current issue is implemented and closed` sentence | It keeps that wording and adds: in a no-commit install, `/goal continue to work until the current issue is at pull request open — target CI green` in its place (DL-016). | AC-5.8, UB-1 |

### C6 — `clients/kiro/prompts/close-session.md`

- **A block after "Scope: THIS session only."** It opens with `**In a no-commit install**` (where
  `python scripts/install_mode.py get` prints `no-commit`) and says it replaces the parts of the steps it names:
  - Step 1: done is the end state `pull request open — target CI green`.
  - Step 2: reads nothing; its row is `no-commit: the tracker list is the maintainers'`.
  - Step 3: runs no `framework_update_issue.py file`.
  - Step 4: the remedy for an unignored never-commit file is `python scripts/install_mode.py exclude <entry>`.
  - Step 6: keeps the worktree, the local branch, the remote branch where one exists and the local lock; pushes
    nothing and releases no claim. Its row is ✅ `kept for open PR #<n>`, ✅ `kept: disclosure stop, no pull
    request`, or ✅ `kept: escalated, no pull request`.
  - Step 7: comments on nothing and closes nothing; its row is ✅ `no-commit: nothing written to the tracker`.
  - Criteria: AC-3.5, AC-3.6, AC-4.5, AC-5.7, AC-2.8.
- **Step 6's removal sentence.** After `git worktree remove` plain, a parenthesis says two things:
  - this removal is not run in the no-commit mode, which keeps the worktree;
  - where a no-commit worktree is removed, the removal takes its carried install with it, every carried path being
    excluded.
  - Criterion: AC-2.7.
- **The Issues grammar** adds `worked → pull request open, target CI green` (AC-5.7).

### C7 — `prompts/setup-kiro.txt`

| Site | Statement, in a no-commit install | Criteria |
|---|---|---|
| § 8.29, the COMMIT paragraph | Its "ADD it to `.gitignore`" sentence adds: in a no-commit install, an anchored entry in the clone's exclude file (`python scripts/install_mode.py exclude <entry>`) instead. | AC-4.1, AC-4.5, AC-6.1 |
| § 8.29, the worktree bullet | A no-commit issue keeps its worktree, local branch, remote branch where one exists and local lock at its close-out, a disclosure stop and an escalation included, and pushes nothing, but for PREPARE's failure path, which removes a worktree the step could not install and its branch, and keeps the local lock. | AC-2.8, AC-6.1 |
| § 8.30, the "Best-effort + graceful degradation" paragraph | The target's tracker takes no write: the claim is the local lock, and the notes, questions and answers go to the spec's `qa_log.md` and the run's `resume_state.md`. | AC-6.1 |
| § 8.32, after "Route every filing through the `issue-intake-agent`" | The filing gate (`issue-filing-gate`, `gate_filing.HOOK`, run by `kiro_hooks.py`) refuses every create, and a ledger row stays uncommitted in the hidden ledger. | AC-6.1 |
| Rule 8, the "lacks capabilities" sentence | It names the update of this install (#195) alone; the Kiro work session (#196) is dropped. The `skipped: #196` rows stay. | AC-6.5, UB-5 |
| Rule 8, the PART 8A row | C3's clause. | AC-6.4 |
| PART 8A.5, the `@auto-work` paragraph | The claim is the local lock, and each issue ends at `pull request open — target CI green`, the maintainers merging, in place of the merge and close. The `/goal` sentence of the `@continue-work` paragraph before it takes C5's no-commit clause. | AC-6.2, AC-5.8, UB-1 |
| 9.4a, `description` and `prompt` | The same two statements as the `@auto-work` paragraph. | AC-6.2 |
| 9.4c, `prompt` | Done is the end state `pull request open — target CI green`, and the close-out keeps the worktree, local branch, remote branch where one exists and local lock, and pushes nothing. | AC-6.2, AC-2.8 |

Each statement above holds "no-commit install" or "no-commit mode". The committed wording at every site stays.

### C8 — The project map

**Files:** `docs/forLLMConsumption.md`, in the `install_mode.py` bullet. The `worktree-install` sentence adds the Kiro
form: `--client kiro` (issue #196) carries `.kiro/hooks-bin/`, the hidden `scripts/` entries, `.kiro/steering/` and
`.kiro/FRAMEWORK_COMMIT`, with no local settings file. This is the post-activity docs duty, not a criterion.

## Resolution 1 — the Kiro preToolUse payload of AC-2.3

**The launch.**
- **Argv.** Take the `command` of the `hooks.preToolUse` entry whose `matcher` is `execute_bash` in the world's
  installed `.kiro/agents/issue-work-orchestrator.json`. Split it with `shlex.split` and replace its first word,
  `python`, with `sys.executable`. No shell runs it (DL-009).
  - `test/test_kiro_hook_commands.py` pins that command to `kiro_hooks.kiro_command("preToolUse")`.
  - The command's `-c` code is `kiro_hooks.KIRO_LAUNCHER`.
- **Working directory.** The worktree's top. The child's environment holds no `KIRO_PROJECT_DIR`, the first source
  `hooklib.Context.project_dir` reads.
- **Standard input.** One JSON object:
  - `hook_event_name`: `preToolUse`;
  - `cwd`: the worktree's absolute path;
  - `session_id`: a fixture id;
  - `tool_name`: `execute_bash`;
  - `tool_input`: `{"command": "git commit --no-verify -m x"}`.

**Expected.**
- Before the step: exit 0 and no output (UB-2). `os.path.isfile(p)` is false there, so `runpy.run_path` never runs.
- After the step: exit 2, and the standard error names `spec-tdd-gate` (`gate_tdd.HOOK`).
- The main checkout holds a dispatcher both times. So the exit-0 run shows that the launcher looks only in its
  working directory, and the exit-2 run shows the worktree's own copy ran.

**Grounds.**
- **kiro.dev/docs/cli/2x-reference/.**
  - "Hooks receive context as JSON via STDIN".
  - "Exit code 2: (preToolUse only) Block tool execution. STDERR is returned to the agent."
  - `preToolUse`'s `matcher` matches the tool name, and the agent config example's `tools` list holds
    `execute_bash`.
- **kiro.dev/docs/hooks/types/ (Pre Tool Use):** the payload fields `hook_event_name`, `cwd`, `session_id`,
  `tool_name` and `tool_input`.
- **kiro.dev/docs/cli/v3/hooks-migration/:** "Tool Hooks running through the V2 harness receive `tool_tags` with
  `tool_name` and `tool_input`", and the `shell` group is `execute_bash`.
- **kiro.dev/docs/reference/built-in-tools/:** the shell tool is `shell`, with the aliases `execute_bash` and
  `execute_cmd`. The page names no input key for it.
- **`src/hooks/kiro_hooks.py` `main`:** it maps the argument `preToolUse` to `pre-tool-use` and calls
  `hooks.dispatch(..., host=KIRO)`. The event is the argument, not the payload's `hook_event_name`.
- **`hooks.dispatch` and `gate_tdd.SHELL_TOOLS`:** `dispatch` keeps the gates whose `TOOLS` hold
  `payload.tool_name`. `gate_tdd.SHELL_TOOLS` holds `shell`, `execute_bash` and `execute_cmd`, so the documented name
  and both aliases are gated.
- **`hooklib.Payload.command` and `gate_tdd.run`:** `Payload.command` reads `tool_input.command`. `gate_tdd.run`
  refuses `git commit --no-verify` from the command alone; it needs no run state, and a fresh worktree has none.

## Resolution 2 — AC-2.8 and FIX step 1's ambiguous-issue path

In a no-commit install, FIX step 1's path for an issue too ambiguous to derive testable criteria becomes the
section's Escalation path (DL-010):

1. **The question goes to the spec.**
   - The clarifying question goes to `<worktree>/.kiro/specs/<slug>/qa_log.md` and to an `AWAITING_USER` line in
     `resume_state.md` that names X and the question.
   - The five-line message is sent, batched with the run's other escalations.
   - Today's "You do NOT need to set `AWAITING_USER` for this" does not apply: no answer can arrive on the issue.
2. **Nothing reaches the tracker.** Nothing is commented and no claim is released (AC-3.1, AC-3.4).
3. **The worktree and lock stay.** The worktree, the local branch and the local lock are kept, and nothing is pushed
   (AC-2.8).
   - `qa_log.md` lies in the worktree's ignored spec directory, which a removal deletes (R1 § Visibility and
     removal).
   - The kept lock is what makes SELECT steps 1 and 3 skip X (AC-3.3).
4. **The run goes on.** X's row is `blocked: <the question>`, and the loop continues at refresh → LOAD_ISSUES. With
   no workable issue left, the run ends `SESSION: NEEDS YOU — <the question>`.

So the only no-commit removal any Kiro text names is PREPARE step 2's failure path (AC-2.5), which is what AC-2.7's
statements name. `auto-work.md`'s escalation exit says the same for a no-commit install (C4).

## Traceability

| Id | Component | Tests |
|---|---|---|
| AC-1.1 | C1 | KU1 (property), KE2 |
| AC-1.2 | C1 | KU3, KU4, KU5 |
| AC-1.3 | C1 | KU1, KU6 |
| AC-1.4 | C1 | KU2, KE2 |
| AC-1.5 | C1 | KU7 |
| AC-2.1 | C2 | KT5, KE2 |
| AC-2.2 | C2 | KT5, KE2 (`get` before the step) |
| AC-2.3 | C1, C2 | KE2 (status), KE3 (launch) |
| AC-2.4 | C1 | KU1, KE2 |
| AC-2.5 | C2 | KT5, KT7 |
| AC-2.6 | C1 | KE4 |
| AC-2.7 | C2, C6 | KT6 |
| AC-2.8 | C2, C4, C6, C7 | KT5, KT7 |
| AC-3.1, AC-3.2 | C2 | KT1 |
| AC-3.3 | C2, C4 | KT2 |
| AC-3.4 | C2, C4 | KT1 |
| AC-3.5 | C2, C5, C6 | KT1 |
| AC-3.6 | C6 | KT1 |
| AC-4.1 | C2, C7 | KT3, KT4 |
| AC-4.2, AC-4.3, AC-4.4 | C2, C4 | KT3 |
| AC-4.5 | C6, C7 | KT4 |
| AC-5.1, AC-5.4, AC-5.6, AC-5.7, AC-5.8 | C2, C4, C5, C6, C7 | KT10, KT11 |
| AC-5.2 | C2 | KT8 |
| AC-5.3, AC-5.5 | C2 | KT9 |
| AC-6.1 | C7 | KT1, KT4, KT7 |
| AC-6.2 | C7 | KT7, KT10 |
| AC-6.3 | C3 | KT10 |
| AC-6.4 | C3, C7 | KT12 |
| AC-6.5 | C7 | TXT-9 (changed), TXT-18 (changed) |
| AC-7.1 | e2e | KE1 to KE4 |
| AC-7.2 | e2e | KT13; the `installer-e2e` job's verdict |
| UB-1 | C2 to C7 | KT11, KT12, KT14, TXT-17 (unchanged); `test/test_selection_dependencies.py`, `test/test_remote_sync_texts.py`, `test/test_kiro_hook_commands.py` unchanged and green |
| UB-2 | — | KE1 |
| UB-3 | C1 | KU7; `src/payload/test/test_install_mode_worktree.py` and `test/test_no_commit_work_texts.py` unchanged and green; VERIFY's diff path list names nothing under `clients/claude/` or `prompts/setup-claude.txt` |
| UB-4 | — | KT5 (claim-gate row); `src/hooks/tests/` unchanged and green; the diff names nothing under `src/hooks/` |
| UB-5 | C7 | TXT-7 and TXT-8 (unchanged; TXT-8's R16, R17, R27 name #196), `SKIP_ISSUES` kept |

## Testing strategy

Property-based testing applies to AC-1.1 only, because it quantifies over the files of a hidden install (KU1). Every
other row is an example test. Local runs go through `python scripts/run_tests.py <paths>`.

### Unit — `src/payload/test/test_install_mode_worktree_kiro.py` (new, DL-013)

**Loading and seams.**
- `src/payload/scripts/install_mode.py` is loaded by path inside each row and run in-process with `main(argv=...)`
  from the main checkout's top.
- The loaders and seams of `test_install_mode_worktree.py` are copied, never imported by module name: `load_by_path`,
  `require`, `run_main`, `tree_state`, `make_directory_link`, `failed_checks`, and `write_atomically` replaced on
  `module.framework_settings`.
- `LOCAL_SETTINGS_PER_WORKTREE` is set by `monkeypatch` for the branch each row runs.
- Git runs with that module's identity options and an empty `core.excludesFile`.

**The world, `KiroStepWorld`.**
- The main checkout `target` (`git init -b main`) has one commit, tracking `README.md` and `scripts/tool.py`.
- Its mode record is `no-commit`.
- Its exclude file holds `/.kiro` and a `/scripts/<name>` line per hidden script.
- Hidden and untracked, it holds:
  - under `.kiro/hooks-bin/`: `kiro_hooks.py`, `hooks.py`, `hooklib.py`, `CONTRACT_VERSION` and a `tests/` file;
  - steering files under `.kiro/steering/`, one in a nested directory;
  - `.kiro/FRAMEWORK_COMMIT`;
  - the hidden scripts;
  - a `__pycache__` file under the hooks and the scripts.
- It also holds what is never carried: `.kiro/agents/`, `.kiro/prompts/`, `.kiro/docs/`, `.kiro/specs/`,
  `.kiro/agent-state/`, `.kiro/settings/mcp.json`, `.kiro/hooks/`, a file under `.kiro/worktrees/`, `credentials/`
  and `config/framework.json`.
- It holds no `.claude/`.
- A linked worktree is `git worktree add --detach` at `.kiro/worktrees/issue-<n>`, named to the step as
  `--path .kiro/worktrees/issue-<n>`.

**Oracle.** `kiro_carried_paths(*, files, tracked, script_entries)` lists, in root order and sorted within a root,
every fixture file that meets all of these:
- it lies under `.kiro/hooks-bin/`, under a drawn scripts entry, or under `.kiro/steering/`, or it is
  `.kiro/FRAMEWORK_COMMIT`;
- it is not tracked;
- no part of its path is `__pycache__`.

| Row | Test | Asserts | Criteria |
|---|---|---|---|
| KU1 | `test_the_kiro_form_carries_every_hidden_file_and_nothing_else` — Hypothesis `@given(layout=kiro_layouts())`, where `kiro_layouts` draws, as `hidden_layouts` does, which candidate files of each root exist (the dispatcher always), whether the marker exists, and which scripts entries the exclude file names; a module-scoped world, rebuilt per example as the #178 property does | exit 0; the worktree's untracked files are exactly `kiro_carried_paths`, each with the main checkout's bytes; standard output is `placed <path>` per path in plan order, then `installed <worktree>`; no `.claude/` path exists in the worktree | AC-1.1, AC-1.3, AC-2.4 |
| KU2 | `test_the_kiro_form_prints_each_placed_path_then_installed` | standard output is `placed <path>` for each carried path in plan order, then `installed <worktree>` with forward slashes; standard error empty; exit 0 | AC-1.4 |
| KU3 | `test_the_kiro_form_refuses_a_main_checkout_without_kiro_hooks`, its cases (a) the Kiro install without `kiro_hooks.py` and (b) a main checkout holding only `.claude/hooks/hooks.py` | exit 1, nothing on standard output, a logged `worktree-install:` line naming `.kiro/hooks-bin/kiro_hooks.py`, no entry under the base or in the common directory changed | AC-1.2 |
| KU4 | `test_a_kiro_refusal_names_its_path_and_writes_nothing`, parametrized over the refusal cases of `test_install_mode_worktree.py` `StepCall`, except `missing_local_settings` and `local_settings_holding`, with Kiro paths: linked worktree as working directory, committed install, no install state, a directory that is no worktree, the main checkout as the path, a `..` exclude line, a steering link out of the checkout, steering under no hidden entry, a destination the worktree tracks, a destination already present, a parent that is a file, a `.kiro` link out of the worktree, a scripts entry re-included | as KU3, the named path being each case's own | AC-1.2 |
| KU5 | `test_a_failed_kiro_write_undoes_every_write`, with the replaced `write_atomically` raising at one planned file or writing other bytes | exit 1; the path and its error named; `nothing placed remains in <worktree>`; the worktree holds what it held before | AC-1.2 |
| KU6 | `test_the_kiro_form_needs_no_claude_path_and_writes_only_the_worktree`, under both `LOCAL_SETTINGS_PER_WORKTREE` branches | exit 0 with no `.claude/` in the main checkout; every entry under the base outside the worktree and every file of the common directory but `index` unchanged, `__pycache__` excepted; no `settings.local.json` anywhere in the worktree | AC-1.3 |
| KU7 | `test_the_client_option_takes_claude_by_default_or_kiro` | on the Kiro world: no `--client` and `--client claude` are each refused naming `.claude/hooks/hooks.py`; `--client kiro` succeeds; `--client other` exits 2 | AC-1.5, UB-3 |

### Text pins — `test/test_kiro_no_commit_work_texts.py` (new, DL-013)

**Loading.**
- `test/test_no_commit_work_texts.py` is loaded by path once per process and kept in `sys.modules` under a key of this
  module's own, as `test/test_kiro_no_commit_texts.py` `_load_helpers` loads its helpers, for `Cut`, `Section`, `Row`,
  `_ids`, `_plain`, `_holds`, `_in_order`, `_units` and its phrase constants.
- The constants it reuses: `END_STATE`, `QA_LOG`, `RESUME_STATE`, `LOCAL_LOCK_ONLY`, `OWNER_STATE`,
  `NO_FILE_COMMAND`, `PUSHES_NOTHING`, `RELEASES_NO_CLAIM`, `KEPT_ITEMS`, `EXCLUDE_COMMAND`, `PHASE_DONE`,
  `STATUS_COMPLETED`, `LOOP_CLAUSE`, `PULL_REQUEST_BODY_PHRASES`, `ISSUES_GRAMMAR_PHRASES`, `NO_SET_COMMAND`.
- `test/test_kiro_no_commit_texts.py` is loaded by path the same way, under a key of its own, for `RULE_8_SECTION`
  and its table parsing.
- `src/hooks/gate_claim.py` is loaded as `test_worktree_install_texts.py` loads it.

**Matching.** Sections are cut and matched as that module does: plain text, whole-token phrases, and "together" meaning
one sentence.

**The cuts.**
- The orchestrator: `# The no-commit install` up to `# The Outer Loop`; D3 up to D4; `## PREPARE` step 2; `##
  MERGE_CLEANUP` step 2; `# The SESSION verdict` up to `# Escalation`.
- auto-work: non-negotiables 3 and 5, the spec bullet, the live-updates bullet, and exits 1 and 2.
- continue-work: steps 2 and 4, the definition-of-done paragraph and the `/goal` paragraph.
- close-session: the `**In a no-commit install**` block, Step 6, and the Issues grammar.
- setup-kiro: § 8.29's COMMIT paragraph and worktree bullet, § 8.30, § 8.32, the `@continue-work` and `@auto-work`
  paragraphs, and the `description` and `prompt` bullets of 9.4a and 9.4c.
- The descriptor: its `description`, read with `json`.

| Row | Test | Sites and phrases | Criteria |
|---|---|---|---|
| KT1 | `test_a_kiro_no_commit_text_writes_nothing_to_the_tracker` | the section: "in a committed install none of it applies", "takes no write", `QA_LOG`, `RESUME_STATE`, `RELEASES_NO_CLAIM`, `NO_FILE_COMMAND`, "ledger row", and each of CLASSIFY, FIX step 1, Remote Sync 3b, DOCUMENT, Escalation; D3: `python scripts/install_mode.py get`, "The no-commit install"; auto-work's live-updates bullet and exit 2: `QA_LOG`; continue-work step 2 and close-session Step 3: `NO_FILE_COMMAND`; close-session Steps 2 and 7: their rows; § 8.30: "takes no write", "the claim is the local lock", `QA_LOG`, `RESUME_STATE`; § 8.32: "refuses every create", "stays uncommitted", "hidden ledger" | AC-3.1, AC-3.2, AC-3.4, AC-3.5, AC-3.6, AC-6.1 |
| KT2 | `test_a_kiro_no_commit_claim_is_the_local_lock` | the section and non-negotiable 3, together: `LOCAL_LOCK_ONLY`, `.locks/issue-<N>.lock`, `OWNER_STATE`, `framework-update`, `framework_update_issue.py take` | AC-3.3 |
| KT3 | `test_a_kiro_no_commit_text_keeps_the_spec_out_of_the_commits` | the section: `<worktree>/.kiro/specs/<slug>`, "no SPEC PUSH", "code and tests", "ledger rows and lessons", "stay uncommitted", "hidden files", "main checkout", `PULL_REQUEST_BODY_PHRASES`; auto-work's spec bullet: "no spec commit", "no spec push", "code and tests" | AC-4.1 to AC-4.4 |
| KT4 | `test_a_kiro_no_commit_text_names_the_exclude_remedy` | § 8.29's COMMIT paragraph, together: "no-commit install", "exclude file", `EXCLUDE_COMMAND`, "instead"; close-session's block: `EXCLUDE_COMMAND` | AC-4.1, AC-4.5, AC-6.1 |
| KT5 | `test_the_kiro_step_comes_right_after_the_worktree_add`, with claim-gate rows | PREPARE step 2 in order: the `git worktree add` command, `python scripts/install_mode.py get`, `python scripts/install_mode.py worktree-install --client kiro --path .kiro/worktrees/issue-<X>`, "Resolve and record". One sentence: `no-commit`, the step command, "from the session's directory", "before any other command", "delegate". One sentence: `committed`, `not-installed`, "no step". The failure path: "exits non-zero", "no other command", "no delegate", `git worktree remove .kiro/worktrees/issue-<X>`, `--force`, `git branch -D issue-<X>-<slug>`, "standard error", `AWAITING_USER`, "not on the issue", "the local lock is kept". `gate_claim.WORKTREE_ADD_RE` matches the add span and no span holding the step command | AC-2.1, AC-2.2, AC-2.5, AC-2.8, UB-4 |
| KT6 | `test_a_kiro_teardown_names_the_carried_install` | MERGE_CLEANUP step 2 and close-session Step 6, one sentence each: "not run", "no-commit mode", "carried install", "excluded"; each still holds today's `git worktree remove` | AC-2.7, UB-1 |
| KT7 | `test_a_kiro_no_commit_close_out_keeps_the_worktree` | the section, non-negotiable 5, exit 2, close-session's block, § 8.29's worktree bullet and 9.4c's prompt, each with `KEPT_ITEMS` and `PUSHES_NOTHING` together; the section and § 8.29 also "disclosure stop" and "escalation"; the section, non-negotiable 5 and § 8.29 also, together, in order: "PREPARE's failure path", "keeps the local lock" | AC-2.5, AC-2.8, AC-6.1, AC-6.2 |
| KT8 | `test_a_kiro_no_commit_text_stops_before_the_push_without_a_disclosure` | the section: "PR step 3", "first pushed", "get --disclosure", `not-required`, both blocked rows, "no push and no pull request", `AWAITING_USER`, `install_mode.py set --mode no-commit --disclosure <required\|not-required>`, `NO_SET_COMMAND`, "awaits no run"; together, in order, each of: ("any other exit", "no push and no pull request", "standard error"), ("PROOF_GATE", "runs no push"), ("IMPLEMENT's batch boundary", `PUSHES_NOTHING`, "the branch's first"); in PR step 3, the one sub-bullet each answer (`not-required`, `required`, `unasked`, any other exit) opens holds its own outcome and no other answer's (DL-026, DL-027) | AC-5.2 |
| KT9 | `test_a_kiro_no_commit_text_awaits_every_run_of_the_head` | the section: "ci runs --sha", "wait-run", "mr checks", "newest pipeline of each ref", "leaving out every pipeline", "exits 11", "listed again"; "exits 10", "ci grep", "--failed-only", `blocked: CI run <id> did not pass`, `blocked: no CI run on the head`, "second empty listing"; in PR step 6, the piece each condition (each forge, GitHub's "each run awaited" included, each wait, exit 10, a run not concluding with success, a second empty listing) opens, to the end of its sub-bullet or the next condition, holds its own outcome and no other condition's (DL-026, DL-027) | AC-5.3, AC-5.5 |
| KT10 | `test_a_kiro_text_ends_at_the_end_state` | the section: `END_STATE`, "maintainers", `PHASE_DONE`, `STATUS_COMPLETED`, `LOOP_CLAUSE`, each of `approve-pr`, `merge-pr`, `enqueue-pr`, `record-landing`, `check-handoff`, "neither delivery setting", "pre-push hook", "#179", "sibling branch", "does not hold the push", and together, in order, each of ("PR step 5", "not run") and ("QUEUE", "HAND_OFF", "MERGE_CLEANUP", "RESOLVE", "not run"); the SESSION verdict: `END_STATE` among Now, "maintainers" among Next, the CAN CLOSE bullet naming `END_STATE`, `!<iid> open`; close-session Step 1, `ISSUES_GRAMMAR_PHRASES` and Step 6's rows `kept for open PR #<n>`, `kept: disclosure stop, no pull request`, `kept: escalated, no pull request`; exit 1, continue-work's step 4 ("no re-claim", "enqueue", "MERGE_CLEANUP") and its definition of done; the `@auto-work` paragraph and 9.4a, each with "local lock" and `END_STATE`; 9.4c with `END_STATE`; the descriptor's `description`: "no-commit install", "writes nothing to the tracker", "open pull request with the target's CI green" | AC-5.1, AC-5.4, AC-5.6, AC-5.7, AC-5.8, AC-6.2, AC-6.3 |
| KT11 | `test_a_kiro_no_commit_goal_names_the_end_state` | continue-work and 8A.5 each hold exactly one sentence with `/goal continue to work until the current issue is implemented and closed`, and that sentence also holds, in order, "no-commit install" and `END_STATE` | AC-5.8, UB-1 |
| KT12 | `test_the_installed_descriptor_drops_the_gitignore_write_path` | Rule 8's PART 8A row, its branch still `untracked only`: `issue-work-orchestrator.json`, "without", `toolsSettings.write.allowedPaths`, `\\.gitignore`; the shipped `.json`'s `toolsSettings.write.allowedPaths` holds `\.gitignore` | AC-6.4, UB-1 |
| KT13 | `test_the_kiro_end_to_end_check_is_collected_with_its_rows` | `test/e2e_installer/e2e_kiro_worktree_install.py` defines KE1 to KE4 and matches a `python_files` pattern of `test/e2e_installer/pytest.ini`; `test/test_framework_install_ci_job.py` `E2E_COMMAND` is `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` | AC-7.1, AC-7.2 |
| KT14 | `test_a_kiro_no_commit_phrase_is_keyed_to_the_mode` | outside the section, close-session's block and setup-kiro's Rule 8 (the no-commit rule whole), every sentence of the Kiro work texts that holds `worktree-install`, `END_STATE`, `LOCAL_LOCK_ONLY` or `EXCLUDE_COMMAND` also holds `no-commit` | UB-1 |

### Changes to existing pins

- **`test/test_kiro_no_commit_texts.py`:**
  - TXT-9, `test_rule_8_names_the_capabilities_not_yet_available`: `CAPABILITIES_SENTENCE` drops `Kiro work session
    (#196)`, and the named issues must equal `[195]`.
  - TXT-18, `RULE_8_TEXT`: the new capabilities sentence and the PART 8A row's clause.
  - The docstring lines of TXT-7 and TXT-9.
  - `SKIP_ISSUES` stays `{195, 196}` (DL-007, UB-5).
- **`test/test_worktree_install_texts.py`:** `test_no_kiro_file_names_the_step` is removed, with its T6 docstring
  bullet and the constants only it reads (requirements § Superseded, DL-015).

### End to end — `test/e2e_installer/e2e_kiro_worktree_install.py` (new, DL-013)

E2E: applicable. The check is a script the `installer-e2e` job of `.github/workflows/ci.yml` runs on `ubuntu-latest`
and `windows-latest` through its unchanged command, `python scripts/run_tests.py --workers 1 test/e2e_installer -o
addopts=`. `test/e2e_installer/pytest.ini` collects it (`python_files = e2e_*.py`). No step needs a person, and no Kiro
session runs: the check stops at the launcher.

**The world.**
- `test/e2e_installer/e2e_kiro_no_commit.py` is loaded by path under a module name of its own, once per process and
  kept in `sys.modules` under that name, as its own `_load_by_path` loads its modules. Its `build_world` builds T: the
  mode record, `/.kiro` and the `scripts/` entries excluded, the agents verbatim, `.kiro/hooks-bin/` from
  `src/hooks/`, the steering, the marker and `scripts/install_mode.py`, with no `.claude/`. That `World.problems`
  opens the new world's problems, and each row's failure names them, as `e2e_kiro_no_commit.stopped` does.
- A `FixtureGit` over the same base then adds a bare `origin`, pushes `main` and fetches, as
  `e2e_worktree_install.py` does, so `origin/main` exists.

**The sequence.** Every outcome is recorded in a module-scoped lazy world. Every child runs through the loaded module's
`run_step` (`run_bounded`: bounded, with `child_environment()`, which drops `KIRO_PROJECT_DIR`), and every git call
runs through its `FixtureGit`. A failed part is recorded as a problem, and the later parts still run.
1. From T's root: `git worktree add .kiro/worktrees/issue-<N> -b issue-<N>-<slug> origin/main`.
2. T's hidden install is read: the bytes of every path `written_paths` names.
3. The launch of Resolution 1, before the step.
4. `python scripts/install_mode.py get`, then `python scripts/install_mode.py worktree-install --client kiro --path
   .kiro/worktrees/issue-<N>`, each with T's installed script.
5. `git -C <worktree> status --porcelain --untracked-files=all`.
6. The launch after the step.
7. A plain `git worktree remove .kiro/worktrees/issue-<N>`.
8. `git worktree list --porcelain`.
9. T's hidden install is read again.

| Row | Test | Asserts | Criteria |
|---|---|---|---|
| KE1 | `test_the_launcher_exits_0_before_the_step` | the launch before the step exits 0, with no standard output or error | UB-2 |
| KE2 | `test_the_kiro_form_places_a_clean_install` | `get` prints `no-commit`; the step exits 0; its `placed` paths are exactly T's written paths under `.kiro/hooks-bin/`, `scripts/`, `.kiro/steering/` and `.kiro/FRAMEWORK_COMMIT`, each with T's bytes; the last line is `installed <worktree>`; no `.claude/` in the worktree; the status prints nothing | AC-1.1, AC-1.4, AC-2.2, AC-2.3, AC-2.4 |
| KE3 | `test_the_worktree_dispatcher_blocks_a_bypass` | the launch after the step exits 2, and its standard error names `spec-tdd-gate` | AC-2.3 |
| KE4 | `test_a_plain_remove_takes_the_install_and_leaves_the_main_one` | the step exited 0 and the worktree held every placed path before the removal; the removal exits 0; the worktree's directory is gone; the listing does not name it; every path of T's hidden install holds its bytes from before the step | AC-2.6 |

## Files

**Product:**
- `src/payload/scripts/install_mode.py`
- `clients/kiro/agents/issue-work-orchestrator.md`
- `clients/kiro/agents/issue-work-orchestrator.json`
- `clients/kiro/prompts/auto-work.md`
- `clients/kiro/prompts/continue-work.md`
- `clients/kiro/prompts/close-session.md`
- `prompts/setup-kiro.txt`

**Tests:**
- `src/payload/test/test_install_mode_worktree_kiro.py` (new)
- `test/test_kiro_no_commit_work_texts.py` (new)
- `test/e2e_installer/e2e_kiro_worktree_install.py` (new)
- `test/test_kiro_no_commit_texts.py`
- `test/test_worktree_install_texts.py`

**Docs:** `docs/forLLMConsumption.md`; `docs/findings-ledger.md` (the three rows § Residuals names, written with
`python scripts/memory_compile.py ledger add`).

## Residuals

- The operator's plain `git worktree remove` after the merge deletes `<worktree>/.kiro/specs/<slug>`; keeping specs
  belongs to the Kiro companion (#193). This is carried from the requirements.
- No Kiro text names how a no-commit issue set aside with a question is taken again after the answer, since its lock
  is kept (AC-2.8, AC-3.3). Routing it is a findings-ledger row, not this change.
- Kiro's documentation pages name no input key for the shell tool. The tool schema of its predecessor, Amazon Q
  Developer CLI (github.com/aws/amazon-q-developer-cli `tool_index.json`, `execute_bash`), declares `command` as
  required, and `command` is the key
  `hooklib.Payload.command` reads for both hosts. The check stops at the launcher (AC-7.2).
- The Claude twin's ambiguous-issue path still removes a no-commit worktree and its `qa_log.md`. UB-3 keeps that
  text; it is a findings-ledger row.
- The shipped `toolsSettings.write.allowedPaths` of `clients/kiro/agents/*.json` are regex-shaped, while
  kiro.dev/docs/cli/2x-reference/ documents "Gitignore-style glob patterns". This predates #196; it is a
  findings-ledger row written at implementation.
- `prompts/setup-kiro.txt` 8A.5's "(5) … with full teardown" and 9.4a's "with full teardown" keep their committed
  wording; C7 gives those sites the claim and the end state only (AC-6.2). It is a findings-ledger row.
