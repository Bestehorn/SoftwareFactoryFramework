# Design — issue #172: work an issue in the no-commit mode: no tracker writes, end at an open pull request

Type: FEATURE. Tier: M. Scope: `requirements.md` (AC-1.1 to AC-6.7, UB-1 to UB-7), frozen. Binding decisions: DL-001 to
DL-020.

E2E: `test/forge/forge_no_commit_session.py`, run by the `forge` job, and `test/forge_gitlab/forge_no_commit_session.py`,
run by the `forge-gitlab` job, of `.github/workflows/ci.yml`; each on an ephemeral `sff-test-*` repository or project.

## Overview

| Piece | File | Change |
|---|---|---|
| Mode reader of the hooks | `src/hooks/hooklib.py` | `recorded_install_mode`, `no_commit_install`; the verdict's `no_commit` |
| Mode record | `src/payload/scripts/install_mode.py` | the `disclosure` member: `set --disclosure`, `get --disclosure`, `read_disclosure` |
| Wrappers | `src/payload/scripts/github_wrapper.py`, `gitlab_wrapper.py`, `gitlab_api/errors.py` | the no-commit refusal |
| Gates | `src/hooks/gate_claim.py`, `gate_filing.py`, `gate_session_verdict.py`, `gate_issue_loop.py` | a no-commit branch each |
| Work texts | `clients/claude/commands/work-issue.md`, `auto-work.md`, `continue-work.md`, `close-session.md`, `clients/claude/agents/issue-work-orchestrator.md` | the no-commit overrides |
| Rules and docs | `clients/claude/rules/keep-git-clean.md`, `issue-tracking.md`, `issue-filing-discipline.md`, `clients/common/docs/delivery.md`, `clients/claude/docs/run-identity.md` | the exclude remedy, the kept worktree, the local notes, the uncommitted row, the end state |
| Setup prompt | `prompts/setup-claude.txt` | Rule 8: the disclosure question, one sentence shortened |

`src/hooks/gate_reinject.py` is not changed: `git status --porcelain` omits what the exclude file covers, since ignored
files are listed only with `--ignored` (git-scm git-status), and git reads `$GIT_COMMON_DIR/info/exclude` for every
worktree (git-scm gitignore). AC-4.1 is proved by tests of it.

What a no-commit session reads from the git common directory of the clone:

| Path | Written by | Read by |
|---|---|---|
| `framework-install-mode.json` | `install_mode.py set` | the wrappers (`install_mode`), the gates (the hooklib reader), the work texts (`install_mode.py get`) |
| `info/exclude` | `install_mode.py exclude` | git (status, add), the leak guard (#176) |
| `framework-root.json` | `install_mode.py companion bind` | `companion show`, which decides the bound branch (#174) |

## Design

### C1 — The mode reader of the hooks (AC-2.2)

`hooklib.py` gains, after `framework_root`:

- Copies of `install_mode`'s constants, each with a comment naming its twin, as the `ROOT_RECORD_*` constants do:
  `INSTALL_MODE_RECORD_FILENAME` (`framework-install-mode.json`), `INSTALL_MODE_FIELD` (`mode`), `INSTALL_MODES`
  (`committed`, `no-commit`) and `INSTALL_MODE_NO_COMMIT`.
- `recorded_install_mode(project_dir: Path) -> Optional[str]`. The common directory is `_git_common_dir_noexec`'s; none
  gives None. It reads the record's bytes, decodes them as strict UTF-8, parses them with `json.loads`, and returns the
  `mode` member of the object when that is a string in `INSTALL_MODES`. An absent or unreadable record, an
  `OSError`, a `UnicodeDecodeError`, a `ValueError`, a `RecursionError`, a value that is not an object and any other
  `mode` give None. That is `install_mode._recorded_mode`'s reading (`_record_document`) with every raise turned into
  None. It starts no process and never raises.
- `no_commit_install(project_dir: Path) -> bool`: `recorded_install_mode(project_dir) == INSTALL_MODE_NO_COMMIT`.

Every gate passes `ctx.project_dir`, never `ctx.framework_root`: with a companion bound the framework root is the
companion checkout, whose clone holds no mode record. The reader does not depend on the host.

### C2 — The disclosure member of the mode record (AC-6.1 to AC-6.3, UB-4)

`install_mode.py` gains `FIELD_DISCLOSURE` (`disclosure`), `DISCLOSURE_REQUIRED` (`required`),
`DISCLOSURE_NOT_REQUIRED` (`not-required`), `DISCLOSURES`, `STATE_UNASKED` (`unasked`), `OPTION_DISCLOSURE`
(`--disclosure`) and `LINE_RECORDED_DISCLOSURE` (`recorded disclosure {answer}`).

- `_record_object(*, path)` returns the record's object, or None where there is no record. It raises `ModeRecordError`
  as `_recorded_mode` raises today, and `_recorded_mode` reads `mode` from it (no change of behaviour, UB-4).
- `record_mode(*, clone, mode, disclosure=None)` writes `{"mode": mode}`, or `{"mode": mode, "disclosure":
  disclosure}` where a disclosure is given, replacing the record as today. A disclosure given with `committed` raises
  `ModeRecordError` naming `--disclosure` before any write (AC-6.2). A disclosure outside `DISCLOSURES` raises it too.
- `read_disclosure(*, clone) -> str` returns `unasked` with no record or no member. It returns the member where it is
  in `DISCLOSURES`, and raises `ModeRecordError` naming the record and the member otherwise. A record that
  `_record_object` refuses raises its error.
- The command line: `set` takes `--disclosure {required,not-required}` and prints `recorded <mode>`, then
  `recorded disclosure <answer>` when it was given. `get --disclosure` prints `read_disclosure`'s value. An error exits
  1 through `main`'s existing `InstallModeError` path. The module docstring's USAGE and FILES name the member.

`read_mode`, `setup_hooks.recorded_mode` and the git hooks' `recorded_mode` keep reading `mode` alone (UB-4).

### C3 — The no-commit refusal of the wrappers (AC-1.1, AC-1.2, AC-6.4, UB-3, UB-5)

Each wrapper gains `_refuse_no_commit`. It runs after `_refuse_unless_ephemeral` and before the steward or any handler:

- GitHub: in `main`, inside the `try` that already maps `GitHubAPIError` to `EXIT_REFUSED`.
- GitLab: in `_run`, in the delivery branch and in the handler branch, each right after `_refuse_unless_ephemeral`. It
  raises `GitLabNoCommitRefusedError`, a subclass of `GitLabProjectRefusedError` in `gitlab_api/errors.py`, so `main`'s
  existing handler logs it and returns `EXIT_PROJECT_REFUSED`.

Its steps:

1. **Classify.** `_no_commit_kind(*, args)` (GitLab `_no_commit_kind(*, argv, args)`: from `argv[0]` for a delivery
   verb, else from `args`) returns `REFUSED`, `OPENS_PULL` or None:
   - `REFUSED` for the refused verbs of the Glossary. A verb is found by the handler its parser carries
     (`args.handler`), so a flat verb and its nested twin (`start-issue`, `issue start`) are one entry. The delivery
     verbs `enqueue-pr` and `dequeue-pr`, which have no handler, are found by name.
   - `checklist` is `REFUSED` when a tick or untick option, in either form, is given.
   - `call` is `REFUSED` unless its record is a read record or an exempt record. The wrapper looks the record up
     first: GitHub `registry.lookup`, or `registry.graphql_lookup` for a `graphql/` ID; GitLab `registry.lookup` on the
     call's `--endpoint`, as `call.prepare_call` looks it up. A REST record is a read record when its `method` is
     `GET`, and a GraphQL record when its `document`, leading blanks stripped, starts with `query`. The exempt records
     are Rule 9's companion creations, `repos/create-for-authenticated-user`, `repos/create-in-org` (GitHub) and
     `tenant-scale#create-a-project` (GitLab), and GitLab's `ai-coding#update-a-merge-request` when `description` is
     the only attribute the names of `call.MEMBER_DESTINATIONS` give (`--query`, `-f`, `-F`, `--raw-field-file`,
     `--field-file`, `--file`, read by `registry.attribute_name`) and no `--input` is given. With any other attribute,
     or with `--input`, it is `REFUSED`. An ID no record declares is left to the handler, which refuses it with exit 2
     before any request (`cmd_call`).
   - `OPENS_PULL` for `create-pr` (GitHub) and `mr create` (GitLab).
   - None for every other subcommand, the unparsed delivery verbs included. It returns at once: no module is imported
     and no git process starts (UB-3).
2. **Read the mode.** It imports the `install_mode` beside the script at the point of use, as `run_tests.py`
   `install_mode_module` does. Where there is no such module it returns: the mode script ships in the same release as
   the wrapper (`framework_installer/layout.json`, tree `shared`), and only an install older than #177 lacks it. Any
   other failure of the import refuses a `REFUSED` or `OPENS_PULL` verb with exit 2, naming the import error. Then
   `install_mode.Clone.at(root=Path.cwd())`: `NotAGitRepositoryError` returns (UB-1). `install_mode.read_mode`
   follows; a `ModeRecordError` refuses, naming the record and its problem (AC-1.2). A mode other than `no-commit`
   returns (UB-1).
3. **Refuse.** `REFUSED` refuses with `<verb>: this clone is a no-commit install (<record>): a work session writes
   nothing to the target's tracker and lands no pull request; nothing was sent`.
4. **The disclosure.** `OPENS_PULL` reads `install_mode.read_disclosure`: `not-required` returns. `required` refuses
   with `<verb>: this clone records the disclosure answer required (<record>): the operator discloses and opens this
   pull request by hand; nothing was sent`. `unasked` refuses with `<verb>: this clone records the disclosure answer
   unasked (<record>): the operator records it with python scripts/install_mode.py set --mode no-commit --disclosure
   <required|not-required>; nothing was sent`. A `ModeRecordError` refuses as in step 2.

The wrappers' own credential and repository checks still come first, and the test marker's refusal runs before this
one (UB-5). No message carries a token.

### C4 — The gates (AC-1.3, AC-2.1, AC-5.6, AC-5.7)

- **`gate_claim.run`**: after the issue number is matched, `lib.no_commit_install(project_dir=ctx.project_dir)` allows
  with `ctx.log(hook=HOOK, decision=DECISION_ALLOW, detail=f"issue={issue} no-commit install: no tracker claim")`,
  where `DECISION_ALLOW = "ALLOW"`; the wrapper is not run. The docstring says so, and that #191
  will decide this branch from its shared claim place.
- **`gate_filing.run`**: in a no-commit install, a command for which `_create_calls` returns any call, or, for a command
  the lexer cannot split, whose raw text `CREATE_RE` matches outside a text tool (`TEXT_TOOL_RE`), gets
  `_no_commit_refusal(rule=rule)`. That `lib.block` message says that the clone is a no-commit install and nothing is
  filed on the target's tracker, that a small and clear defect is fixed now, and that anything else becomes one row
  through `python scripts/memory_compile.py ledger add`. The provenance judgement of a committed install is unchanged
  (UB-1).
- **`hooklib.session_verdict_problems`** gains `no_commit: bool = False`, passed on to `_can_close_problems`. With it
  true, a Now cell starting with `NO_COMMIT_NOW_PREFIX` (`pull request open`) also closes. The refusal then names
  `NO_COMMIT_END_STATE` (`pull request open — target CI green`) among the rows that can close. With it false the
  function and its messages are as today (UB-1). `SESSION_TEMPLATE` is unchanged (UB-6).
- **`gate_session_verdict.run`** computes `no_commit = lib.no_commit_install(project_dir=ctx.project_dir)` and passes it
  to both `session_verdict_problems` calls (`_archived_after_can_close` included) and to `_message`. With
  `no_commit`, `_message` adds `pull request open — target CI green` to its CAN CLOSE line and its Now line.
- **`gate_issue_loop._delivered_by_queue`** returns False when `lib.no_commit_install(project_dir=ctx.project_dir)`,
  before it reads the delivery settings. So the terminal release of a single-issue run asks no `check-handoff`. The
  run records no `QUEUED_PRS`, and the loop branch is not reached.

### C5 — The work texts and the rules (AC-1.4, AC-3.1 to AC-3.3, AC-4.2, AC-5.1 to AC-5.5, AC-5.8, AC-6.5)

`work-issue.md`, `close-session.md` and the orchestrator each gain one no-commit block that names every step it
replaces, as `work-issue.md` Step 1 hands a `framework-update` issue to the orchestrator's UPDATE section; #174's
in-step "Bound to a companion" bullets stay as written. `auto-work.md`, `continue-work.md` and the rules gain one
clause at each site named below. In a committed install none of them applies, and every step reads as written (UB-1). A
claim or release verb is named with no argument, so `test/test_wrapper_verb_instructions.py` counts no call. No block
lies in a spec-push section of `test/test_remote_sync_texts.py`.

**`work-issue.md`.** Step 0 gains the bullet "**The install mode.** `python scripts/install_mode.py get`; where it prints
`no-commit`, the **No-commit install** block replaces the parts of Steps 1 to 8 it names." That bold block sits between
Step 0 and Step 1 and says:

- Step 1: reads only; an issue labelled `framework-update` is not taken (#183).
- Step 2: the local lock only; no tracker claim, no parent link. Where `.locks/issue-<X>.lock` exists, whatever its
  owner's state, the session stops with X as `not started: locked (<lock path>): /continue-work resumes an unfinished
  run; after its pull request is merged or closed the operator removes the lock`.
- Step 3: the claim gate allows the worktree; the spec directory as Step 3 decides it.
- Steps 4 to 7: every note and question that `issue-tracking.md` and these steps put on issue X goes to the spec's
  `qa_log.md` and to `resume_state.md` instead, and the five-line message is still sent. A note in `resume_state.md`
  holds no `Name: value` line but `AWAITING_USER`.
- Unbound (`companion show` exits 10): no spec commit and no spec push at Step 5, and every commit carries code and
  tests only. The ledger rows and lessons `memory_compile.py` writes stay uncommitted in the hidden files of the main
  checkout. Bound: the bound bullets of Steps 5 and 6, as written.
- A defect for `issue-intake-agent` becomes a findings-ledger row. DOCUMENT writes the writeup to `evidence/REPORT.md`
  and ticks nothing.
- Step 7: its first bullet is not run, and a sibling branch's open pull request does not hold the push. Before the
  push, `python scripts/install_mode.py get --disclosure`:
  - `not-required`: the push, then `create-pr` / `mr create`. The body names issue X with `Refs #X`, describes the
    change and its tests, and names no path the clone's exclude file hides.
  - `required`: no push and no pull request; the row `blocked: the target requires a disclosure`, with
    `AWAITING_USER: the target requires a disclosure: push <branch> from <worktree> and open its pull request by hand`.
  - `unasked`: no push and no pull request; the row `blocked: no disclosure answer recorded`, with an `AWAITING_USER`
    line naming the branch, the worktree and the command the operator runs, `install_mode.py set --mode no-commit
    --disclosure <required|not-required>`.
  - The session runs no `install_mode.py set`. Any other exit stops the step, its standard error quoted.
- Then the CI of the head, `git -C <worktree> rev-parse HEAD`. The first listing comes after the pull request is open:
  GitHub `ci runs --sha <full SHA>`, each run awaited with `wait-run <id> --timeout-seconds 540`; GitLab
  `mr checks <iid>`, the newest pipeline of each `ref` awaited with `pipeline wait <id> --timeout-seconds 540`, a
  listing taken after a push leaving out every pipeline that a listing taken before that push held. Each wait is
  re-issued while it exits 11. The runs are listed again after the last wait, and a run a new listing adds is awaited
  the same way.
  - A run whose wait exits 10 and that has a failed job (GitLab: the failed jobs of pipeline `<id>` read with
    `ci grep <pattern> <id> --failed-only`, not with `pipeline log`, which reads the project's newest pipeline) is
    fixed, once a listing taken after the last wait adds no run, as Step 7 fixes a red run, pushed once, and the new
    head's runs are listed the same way.
  - Any other run that does not conclude with success: the row `blocked: CI run <id> did not pass`, with an
    `AWAITING_USER` line naming the pull request.
  - Only a second empty listing gives the row `blocked: no CI run on the head`, with an `AWAITING_USER` line naming
    the pull request.
- Step 8: none of its three modes. No approval, merge, enqueue, `record-landing` or `check-handoff`, and neither
  delivery setting is read. Every run of the last listing green: the end-state row, then `Phase: DONE` and
  `Status: COMPLETED`.
- The close-out of a no-commit issue, a disclosure stop included, keeps the worktree, the local branch, the remote
  branch where one exists and the local lock, pushes nothing, and runs `CronDelete` for the watchdog.
- The verdict row: `pull request open — target CI green`, Tasks `—`, PR `#<n> open` (GitLab `!<iid> open`), Next
  `maintainers`.
- The escalation path writes the question to `qa_log.md` and `AWAITING_USER`; it comments on nothing and releases no
  claim.

**`issue-work-orchestrator.md`.** A level-1 section `# The no-commit install`, between `# Discovery` and
`# The Outer Loop`. Discovery runs `install_mode.py get` once. The section maps the work-issue block onto the phases:

- Remote Sync 1c runs no `framework_update_issue.py file`; 3b.e's conflict note goes to `qa_log.md`; discipline C
  writes a ledger row.
- SELECT takes no `framework-update` issue. Its steps 1 and 3 skip an issue whose `.locks/issue-<N>.lock` exists,
  whatever its owner's state, and its step 4 is the local lock only.
- CLASSIFY and FIX step 1 write their questions to `qa_log.md`. An unbound FIX runs no SPEC PUSH, and its ledger rows
  and lessons stay uncommitted in the main checkout's hidden files.
- PROOF_GATE's whole-suite verdict is the pre-push hook's local run (#179).
- DOCUMENT adds no note and no tick. PR step 2 stages code and tests. PR step 3 runs only after the work-issue block's
  `install_mode.py get --disclosure` check, with its rows and `AWAITING_USER` lines; the run runs no
  `install_mode.py set`. PR step 4 uses the no-commit body.
- PR step 5 is not run. PR step 6's wait is the CI wait of the head as the work-issue block states it (`ci runs --sha`;
  GitLab `mr checks`, a listing taken after a push leaving out every pipeline that a listing taken before that push
  held; the second listing; the `blocked` rows), and it ends at the end state, not at QUEUE, HAND_OFF or
  MERGE_CLEANUP. A single-issue run then records `Phase: DONE` and `Status: COMPLETED`; a loop marks X
  `pull request open` in `issue_queue.md` and continues at refresh → LOAD_ISSUES.
- QUEUE, HAND_OFF, MERGE_CLEANUP and RESOLVE are not run. Each no-commit issue's close-out keeps its worktree, branch,
  remote branch where one exists and lock, and pushes nothing.

"The SESSION verdict" adds the Now value `pull request open — target CI green` (no-commit install: the pull request is
open on the target, every CI run of its head passed, the maintainers merge). It adds `maintainers` to Next, says that
such a row's Tasks cell is `—`, and lets CAN CLOSE count it.

**`auto-work.md`.**

- Non-negotiable 3: the local lock only in a no-commit install.
- The spec bullet: no spec commit or push unbound.
- "Keep issue N itself updated live": `qa_log.md` instead.
- "When you may stop" item 2: `qa_log.md` and `AWAITING_USER`, no comment and no release.
- The `/goal` condition adds "or, in a no-commit install, its pull request open with the target's CI green".

**`continue-work.md`.** Step 2 runs no `framework_update_issue.py file` in a no-commit install. Step 5 re-claims and
re-enqueues nothing, and a green pull request goes to the end state, not to QUEUE. Done adds the end state.

**`close-session.md`.** A bold block after "Scope", **In a no-commit install**:

- Step 1's done is the end state.
- Step 2 reads nothing; its row says `no-commit: the tracker list is the maintainers'`.
- Step 3 runs no `framework_update_issue.py file`.
- Step 4's remedy for an unignored never-commit file is `python scripts/install_mode.py exclude <entry>`.
- Step 6 keeps what work-issue's close-out keeps, pushes nothing and releases no claim; its row is ✅
  `kept for open PR #<n>`, or ✅ `kept: disclosure stop, no pull request` after a disclosure stop.
- Step 7 comments on nothing and closes nothing; its row is ✅ `no-commit: nothing written to the tracker`.

The Issues grammar adds `worked → pull request open, target CI green`.

**`keep-git-clean.md`.** The "What to commit" sentence gains "in a no-commit install, an anchored entry in the clone's
exclude file (`python scripts/install_mode.py exclude <entry>`) instead". The worktree bullet gains "a no-commit issue
keeps its worktree, branch, remote branch where one exists and local lock at its close-out, and pushes nothing".

**`issue-tracking.md`.** The "Trackers differ" sentence gains "in a no-commit install the target's tracker takes no
write: the claim is the local lock, and the notes, questions and answers go to the spec's `qa_log.md` and the run's
`resume_state.md`".

**`issue-filing-discipline.md`.** The rows sentence of "The findings ledger" gains "in a no-commit install the
`issue-filing-gate` gate refuses every create, and with no companion bound a row stays uncommitted in the hidden
ledger".

**`delivery.md`.** §1 gains a paragraph under the table: a no-commit install has no row. The session opens the pull
request, waits for every CI run of its head, and ends at `pull request open — target CI green`; the maintainers merge,
and neither setting is read. §7's CAN CLOSE sentence adds that value for a no-commit install.

**`run-identity.md`.** §5's `HANDED_OFF` bullet gains one sentence: in a no-commit install a single-issue run at the
end state records `Phase: DONE`, which the brake releases without `check-handoff`, whatever the delivery settings.

### C6 — Rule 8 of the setup prompt (AC-6.6, AC-6.7, UB-6)

The "lacks capabilities" paragraph ends at "the update of this install (#183)". Then a paragraph and a fenced block:

- **The disclosure question**, in the five-line shape of `continuous-work.md`, goes in the one message of Rule 6 when
  Rule 6 asks the install-mode question, and applies only to a `no-commit` answer. Where Rule 6's `install_mode.py get`
  prints `no-commit` and `install_mode.py get --disclosure`, run the same way, prints `unasked`, it is asked without
  Rule 6's question, in one message with Rule 9's question where that is asked too. The answer is recorded with
  `install_mode.py set --mode no-commit --disclosure <answer>` right after Rule 6's `set`, and "Situation" names it. A
  work session on a target that requires a disclosure stops before its branch push and tells the operator; the
  framework writes no disclosure.

  ```
  Does this repository require contributors to disclose AI-assisted work in their pull requests?
  - required (Recommended): each work session stops before its push; you disclose and open the pull request by hand.
  - not-required: each work session pushes its branch and opens the pull request itself.
  ```

Rule 6 and the table rows, the Part 7, Part 7.1 and items 5b and 14 rows included, are unchanged.

## Data flow

1. Setup records `{"mode": "no-commit", "disclosure": <answer>}` in the common directory (C2, C6).
2. The session reads `install_mode.py get` at Step 0 and takes the no-commit block (C5).
3. `git worktree add` passes the claim gate without a claim (C4).
4. The spec, the evidence and `qa_log.md` stay under the hidden `.claude/`, and the ledger rows stay in the main
   checkout's hidden files. Commits carry code and tests, and git keeps the excluded paths out of `git status`.
5. Before the push comes the disclosure check. The push's pre-push hook runs the leak guard (#176) and the full checks
   as a local run (#179). Then `create-pr` passes the wrapper's disclosure check (C3).
6. The head's runs listed (`ci runs --sha`, GitLab `mr checks`), awaited and listed again, then the end state. A
   single-issue run records `Phase: DONE`; the loop gate releases it without `check-handoff`, and the verdict gate
   accepts the end-state row (C4).
7. Any refused verb a text or a child process such as `framework_update_issue.py file` sends exits 2, and nothing
   reaches the forge through the wrappers (C3).

## Patterns followed

- The refusal sits where `_refuse_unless_ephemeral` sits and fails closed the same way: a refusal before any request,
  exit 2.
- The hooklib reader copies its twin's constants and grammar as `framework_root` does for the root record, and an
  agreement test holds them equal (`test/test_framework_root_agreement.py`).
- The wrapper imports `install_mode` as `run_tests.py` `install_mode_module` does.
- Each text's block follows `work-issue.md` Step 1's `framework-update` override: one place, read once, naming the
  steps it replaces.

## Deviations flagged

- `keep-git-clean.md` calls per-issue worktrees ephemeral. A no-commit worktree outlives its session while the
  pull request is open, and the rule says so (C5).
- `issue-tracking.md` makes the issue the live record. In a no-commit install the work texts put that record in
  `qa_log.md` and `resume_state.md` (DL-004), and the rule says so (C5).
- `issue-filing-discipline.md` commits a ledger row with its change and files through `issue-intake-agent`. In a
  no-commit install nothing is filed (AC-1.3), and with no companion bound the row stays uncommitted in the hidden
  ledger (AC-3.2); the rule says so (C5).
- `remote-ci-must-pass.md` completes a push with no CI configured. A no-commit head that lists no run stops at
  `blocked: no CI run on the head` and asks the operator (AC-5.3).

## Testing Strategy

| Layer | File | What it proves |
|---|---|---|
| Agreement (property) | `test/test_install_mode_agreement.py` | C1 against `install_mode` |
| Unit | `src/payload/test/test_install_mode.py` | C2 |
| Wrapper, in process, fake host | `src/payload/test/test_github_wrapper_no_commit.py`, `test_gitlab_wrapper_no_commit.py` | C3 |
| Hook | `src/hooks/tests/test_delivery_gates.py`, `test_gate_filing.py`, `test_session_verdict.py`, `test_reinject.py` | C4, AC-4.1 |
| Text | `test/test_no_commit_work_texts.py`, `test/test_companion_texts.py` (`RULE_8_TEXT`), `test/test_install_mode_texts.py` | C5, C6 |
| End to end | `test/forge/forge_no_commit_session.py`, `test/forge_gitlab/forge_no_commit_session.py` | C2 and C3 against the forge |

The wrapper tests run `main(argv)` in a `git init` directory whose `.git` holds the record and whose origin is set, as
`test_github_wrapper_marker.py` and `test_gitlab_wrapper_marker.py` drive `main`. Their fake host records every
request (`Run.requests`) and their `StewardRecorder` every steward start, so "nothing was sent" is an assertion on two
empty lists, and the refusal an assertion on the one log record naming the verb, `no-commit` and the record path.

**The end-to-end check.** Each forge suite's session fixture provisions the ephemeral repository or project. The test
then:

1. Creates an issue through the fixture's committed clone.
2. Makes a second clone in a directory of its own under the session workspace (the fixture clone's parent, as
   `forge_framework_update.py` `_machine` places its machines), prepared as the fixture's clone is (`prepare_clone`,
   `fetch_seed`), with a `SubprocessWrapperRunner` bound to it. It runs the product
   `src/payload/scripts/install_mode.py set --mode no-commit --disclosure not-required` in that clone through the
   support module's `_invoke_together`, that clone its one working directory, as `_run_steps` starts the update script
   (GitLab: `_REUSED._invoke_together`).
3. Reads the issue's labels, assignees, comment ids and state (the reads of `forge_claim_race.py`).
4. Runs every refused issue verb on that issue in the second clone. Each exits 2 with the no-commit line.
5. Pushes a branch from the second clone (`push_branch`) and opens its pull request. `list-prs --head` (GitLab
   `mr list --source-branch`) lists exactly one, open.
6. Runs the approve, merge and enqueue verbs on it; each exits 2 with the no-commit line, and the pull request is still
   open.
7. Runs `install_mode.py set --mode no-commit --disclosure required` as step 2 does and pushes a second branch. The
   open verb exits 2 with `the disclosure answer required`, and no pull request lists that branch.
8. Reads the issue again and asserts it equal to the first read.

A verb goes through the runner's `run`, whose `Invocation` holds the exit and the standard error. On GitHub every
issue and pull-request creation goes through the support module's `create_issue` and `create_pull_request`, since no
`test/forge/forge_*.py` spells `create-issue` or `create-pr` (`test_no_forge_module_spells_a_creation_command`); a
refused one is asserted through the `ForgeCommandError` the helper raises, whose message holds the exit and the
standard error (`_failure`), and the verb in its line is read as `support.CREATE_ISSUE_SUBCOMMAND`, since a literal
`create-issue` fails that test. On GitLab `issue create` and `mr create` go through `run`. Neither module imports
`subprocess` or reads `main` (`module_problems`, `gitlab_module_problems`), and no support-module function is added.
The fixture deletes the repository, and its `remove_tree` of the workspace removes the second clone and its token copy.

## Correctness Properties

- **AC-1.1**:
  - `test_every_refused_verb_exits_2_and_sends_nothing` (both wrappers, parametrised over the Glossary list). A control
    run with no record shows each argv sends its request or starts the steward. With the no-commit record the test
    asserts exit 2, an empty `Run.requests`, no `StewardRecorder` start and one log record naming the verb, `no-commit`
    and the record path. The write record of its `call` row is in neither `GATED_OPERATIONS` nor
    `DESTRUCTIVE_OPERATIONS`.
  - `test_every_subcommand_is_classified`, which walks each wrapper's parser: every handler is refused, opens a pull
    request, is `call` or `checklist`, or is in the allowed set.
  - `test_a_write_record_call_is_refused_and_a_read_record_call_is_sent`.
  - `test_the_companion_creations_are_sent`: `repos/create-for-authenticated-user`, `repos/create-in-org` (GitHub) and
    `tenant-scale#create-a-project` (GitLab) each reach the fake host.
  - `test_the_merge_request_update_is_sent_with_description_alone` (GitLab): sent given `description` alone; refused
    with `state_event` beside it, and with `--input`.
  - `test_enqueue_starts_no_steward`.
  - E2E steps 4 and 6, each asserting the no-commit line.
- **AC-1.2**: `test_an_unreadable_record_refuses_a_write_naming_it`, `test_an_unreadable_record_leaves_a_read_alone`.
- **AC-1.3**: `test_no_commit_blocks_every_create_call`, `test_no_commit_blocks_an_unsplittable_create`; each asserts
  the block names `no-commit`, fixing the defect now and `memory_compile.py ledger add`. UB-1:
  `test_committed_install_judges_provenance_as_before`.
- **AC-1.4, AC-3.1 to AC-3.3, AC-4.2, AC-5.1 to AC-5.5, AC-5.8, AC-6.5**: phrase tests in
  `test/test_no_commit_work_texts.py`, one per criterion and site. Each finds its section by its heading or bold lead,
  fails when the section is not found, and asserts there the phrases and tokens its criterion states for that site:
  - AC-1.4: the work-issue block, the orchestrator section, auto-work's non-negotiable 3 and "Keep issue N itself
    updated live", continue-work Step 2, the close-session block's Step 3 bullet, and the "Trackers differ" sentence
    of `issue-tracking.md`;
  - AC-3.1 to AC-3.3, AC-5.1 to AC-5.4, AC-6.5: the work-issue block, which holds every token of each criterion but
    AC-5.2's loop clause; the orchestrator section, for what it maps (no SPEC PUSH, code and tests, the uncommitted
    ledger rows, `get --disclosure` and no `install_mode.py set`, `ci runs --sha`, `mr checks`, `leaving out every
    pipeline`, PR step 5 not run, the end state, the single-issue `Phase: DONE` and `Status: COMPLETED`, and the
    loop's `pull request open` in `issue_queue.md` and refresh → LOAD_ISSUES); AC-3.2 also the rows sentence of
    `issue-filing-discipline.md` "The findings ledger" (there `issue-filing-gate`, `refuses every create`, `no
    companion bound`, `stays uncommitted`);
  - AC-5.5: the work-issue block (every token, `CronDelete` and Step 2's lock stop included); the orchestrator section
    (the four kept items, `pushes nothing`, SELECT's `.locks/issue-<N>.lock` skip); the close-session block's Step 6
    bullet (`keeps what work-issue's close-out keeps`, `pushes nothing`, `releases no claim`); the worktree bullet of
    `keep-git-clean.md` (the four kept items, `pushes nothing`);
  - AC-5.8: `delivery.md` §1 and §7, `run-identity.md` §5 (there `end state`), "The SESSION verdict", the
    close-session Issues grammar, auto-work's `/goal` condition and continue-work's Done;
  - AC-4.2: the "What to commit" sentence of `keep-git-clean.md` and the close-session block's Step 4 bullet.
- **AC-2.1**: `test_no_commit_allows_the_worktree_without_running_the_wrapper` (a wrapper stub that records any run;
  the decision log holds one `claim-before-worktree` `ALLOW` line naming the no-commit install),
  `test_a_malformed_record_runs_claim_check_as_before`.
- **AC-2.2**: `test_the_hook_reader_agrees_with_install_mode`, a Hypothesis property over drawn record bytes (JSON
  objects with drawn `mode` and other members, arbitrary bytes, a byte-order mark, deep nesting), plus no record. The
  hooklib reader returns the mode `_recorded_mode` returns, and None where it raises.
  `test_the_reader_copies_are_equal` checks the constants, and `test_the_reader_starts_no_process` patches
  `subprocess`.
- **AC-4.1**: `test_a_tree_whose_untracked_files_are_excluded_gets_no_note` in a real `git init` tree; UB-2:
  `test_an_unexcluded_untracked_file_gets_the_note`. Both pass before the change as well: the gate is unchanged.
- **AC-5.6**: `test_no_commit_end_state_row_can_close`, `test_no_commit_end_state_row_can_close_after_the_archive`
  (`_archived_after_can_close`), `test_committed_end_state_row_is_refused` (UB-1),
  `test_the_no_commit_message_names_the_end_state`.
- **AC-5.7**: `test_no_commit_done_is_released_without_check_handoff_under_the_steward` (a `config/delivery.json` with
  `merge: steward`, the wrapper stub recording no call).
- **AC-6.1 to AC-6.3**: `test_set_records_the_disclosure`, `test_set_without_disclosure_writes_the_mode_only` (from a
  record that holds a disclosure), `test_committed_with_disclosure_is_refused_and_writes_nothing`,
  `test_get_disclosure_prints_each_answer_and_unasked`, `test_a_bad_disclosure_member_exits_1_naming_the_record` (a
  member of another value, and a record that is not JSON).
- **AC-6.4**: `test_open_pull_is_sent_only_when_not_required`, `test_required_and_unasked_refuse_naming_the_answer`:
  the `required` refusal holds `the disclosure answer required`, and the `unasked` one `the disclosure answer unasked`
  and `install_mode.py set --mode no-commit --disclosure`; E2E step 7 asserts `the disclosure answer required`.
- **AC-6.6, AC-6.7**: `RULE_8_TEXT` updated, and `test_rule_8_asks_the_disclosure_question`: one fenced block in
  Rule 8, `required` first and marked `(Recommended)`, the `set --disclosure` command named, and no
  `the work session's tracker writes and merge (#172)` left in Rule 8.
- **UB-1**: `test_a_committed_record_sends_as_before` (both wrappers, a `git init` directory holding
  `{"mode": "committed"}`): `comment-issue` / `issue comment`, `enqueue-pr` and `create-pr` / `mr create` send their
  requests or start the steward as with no record; the gates' committed rows above.
- **UB-3**: `test_reads_and_pushes_are_unchanged_in_no_commit`. **UB-4**: `test_a_disclosure_member_changes_no_mode`
  over the three readers. **UB-5**: `test_the_marker_refusal_comes_first`, asserting the marker's line and no
  no-commit line. **UB-6**: the existing `test_rules_6_and_7_keep_their_reviewed_text`,
  `test_the_template_itself_passes` and the selftest. **UB-7**: the existing leak-guard tests of
  `test/test_git_hooks.py`. The UB-4 and UB-7 tests pass before the change as well.

## Security Considerations

- **Fail direction.** The wrapper fails closed: an unreadable record refuses every write, and an `unasked` or
  unreadable disclosure refuses the pull request. A clone whose `git rev-parse --git-common-dir` fails reads as having
  no record in the wrapper, and a refused verb is sent. The hooks fail open to today's behaviour, since a gate must
  never wedge a session. A malformed record reads as committed there: the claim gate runs `claim-check` (a read), and
  the filing gate judges provenance, while the wrapper still refuses the create. The verdict gate refuses the
  end-state row.
- **Bypass.** A forge CLI or a direct API request outside the wrappers is not refused, nor a direct run of
  `scripts/merge_steward.py` (`record-landing` among its subcommands), which no no-commit block runs.
  `use-git-wrapper-scripts.md` forbids the first two, and the filing gate still blocks `gh issue create` and
  `glab issue create` while the record is readable (Residuals).
- **Input.** The `call` record lookup reuses the registry the handler uses, GitLab's on the call's `--endpoint`, so an
  ID resolves to the same record in both. Messages name the verb and the record path and never a token or a body.
- **No new credential, permission or network path.**

## Operability

Each wrapper refusal is one line on standard error naming the verb and the mode record; the disclosure refusals also
name their remedy (the hand disclosure, the operator's `set` command), and the filing gate's block names the two routes
left. The claim gate's allow is a `ctx.log` line in the hook decision log. `install_mode.py get --disclosure` shows the
recorded answer.

## Acceptance Criteria Mapping

| Criterion | Component | Tests |
|---|---|---|
| AC-1.1, AC-1.2 | C3 | wrapper no-commit tests, E2E |
| AC-1.3 | C4 | `test_gate_filing.py` |
| AC-1.4 | C5 | `test_no_commit_work_texts.py` |
| AC-2.1 | C4 | `test_delivery_gates.py` |
| AC-2.2 | C1 | `test_install_mode_agreement.py` |
| AC-3.1 to AC-3.3 | C5 | `test_no_commit_work_texts.py` |
| AC-4.1 | unchanged gate | `test_reinject.py` |
| AC-4.2 | C5 | `test_no_commit_work_texts.py` |
| AC-5.1 to AC-5.5, AC-5.8 | C5 | `test_no_commit_work_texts.py` |
| AC-5.6 | C4 | `test_session_verdict.py` |
| AC-5.7 | C4 | `test_delivery_gates.py` |
| AC-6.1 to AC-6.3 | C2 | `test_install_mode.py` |
| AC-6.4 | C3 | wrapper no-commit tests, E2E |
| AC-6.5 | C5 | `test_no_commit_work_texts.py` |
| AC-6.6, AC-6.7 | C6 | `test_companion_texts.py`, `test_install_mode_texts.py` |
| UB-1 to UB-7 | all | as listed under Correctness Properties |

## Residuals

- A pull-request head in a fork, on either forge (DL-005) → ledger.
- The Kiro work texts, the Kiro copies of the verdict words and `prompts/setup-kiro.txt` §8.29, §8.30 and §8.32 → #196.
- A shared claim place and sibling discovery without the in-progress label, which narrows AC-2.1 → #191.
- Notes and questions written to a companion's tracker → #186.
- Rule 8's Part 7, Part 7.1 and items 5b and 14 rows still read `skipped: #172` for steps this change leaves out → ledger.
- After the end state nothing reads the pull request: the Stop gate at `Phase: DONE` (as in the direct mode), no step
  that removes the kept worktree and its local lock once it is merged or closed, no resume of its review feedback or
  of a pull request opened by hand after a disclosure stop → ledger.
- Not refused in a no-commit install: a forge CLI or API request outside the wrappers, a direct `merge_steward.py` run,
  the wrappers' `rerun`, `cancel`, `delete-remote-branch` and `delete-branch`, which write CI and refs, and the exempt
  merge-request update of any merge request the token writes, whose description's quick actions GitLab runs
  (`/close`, `/label`, `/assign`, `/approve`, `/target_branch`, `/lock`) → ledger.
- The GitLab wrapper run from a companion checkout reads the companion clone's mode and sends refused verbs to the
  target's project → ledger.
- `blocked: no CI run on the head` is also the row of a pull request that conflicts with its base, which gets no
  `pull_request` run, and of a head whose run GitHub or GitLab has not yet created when an empty first listing is
  followed at once by the second → ledger.
- The disclosure stops are text-only: the pre-push hook reads no disclosure, and nothing refuses a session's own
  `install_mode.py set` (DL-014) → ledger.

## User Prompts

The operator's prompts that drove this design, verbatim from `prompts.md`:

2026-12-27, on #166:

> Split 166 into child issues using the issue intake agent

2026-12-28, the answers on #166 that bind this issue:

> Companion CI, local runs in stage 1

> No, the operator discloses by hand

> Team from stage 1

2026-12-31, the backlog run that picked #172:

> /auto-work
