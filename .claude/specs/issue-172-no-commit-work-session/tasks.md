# Tasks — issue #172: work an issue in the no-commit mode: no tracker writes, end at an open pull request

Tier: M. Inputs: `requirements.md`, the approved `design.md` (C1 to C6). A test named here is the § Correctness
Properties row of that name, with its oracle; "the AC-x rows" are that section's rows for AC-x.

E2E: `test/forge/forge_no_commit_session.py` (job `forge`) and `test/forge_gitlab/forge_no_commit_session.py` (job
`forge-gitlab`), on an ephemeral `sff-test-*` repository or project; their verdict on the head is the E2E evidence.

## Every wave

- Product files only: nothing under `scripts/`, `.claude/` (but this spec), `.githooks/`, `.github/` or `CLAUDE.md`.
- TEST tasks together, then the command once (red); IMPL tasks together, then the command once (green); one commit.
- Red on an assertion: a new name is asserted first (`hasattr`), and a command row asserts the exit status of its
  suite's seam (`run_main`, `run_wrapper`), so an option not yet built is red on argparse's usage status.
- An IMPL task updates the docstring of each product file it changes.

## Green before implementation

The red capture expects these green (test-architect iteration-01 C3): AC-4.1 and UB-2 (T2.11: the gate is unchanged);
UB-4 (T1.3: today's readers read `mode` alone); UB-7 (the leak-guard tests of `test/test_git_hooks.py`; no task touches
`templates/githooks/`); the UB-1, UB-3 and UB-5 rows, `test_an_unreadable_record_leaves_a_read_alone`,
`test_the_companion_creations_are_sent`, `test_a_malformed_record_runs_claim_check_as_before` and
`test_set_without_disclosure_writes_the_mode_only` (its record seeded as bytes); the steward fakes T2.1 and T2.3
narrow; every existing test the commands run that no TEST task edits, UB-6's
`test_rules_6_and_7_keep_their_reviewed_text`, `test_the_template_itself_passes` and the selftest tests among them.

## Wave 1 — the disclosure member (C2) and the hooks' mode reader (C1)

```
python scripts/run_tests.py src/payload/test/test_install_mode.py src/payload/test/test_install_mode_companion.py \
  test/test_install_mode_agreement.py test/test_framework_root_agreement.py src/hooks/tests/test_hook_state_lib.py \
  src/hooks/tests/test_dispatcher.py test/test_git_hooks.py
```

- [x] **T1.1 TEST — the disclosure member of the mode record**
  Files: `src/payload/test/test_install_mode.py`
  Covers: AC-6.1 to AC-6.3. Depends on: none.
  Do: the AC-6.1 to AC-6.3 rows through `run_main`, the mode-only `set` starting from a record that holds a disclosure.
- [x] **T1.2 IMPL — `install_mode.py` records and reads the disclosure**
  Files: `src/payload/scripts/install_mode.py`
  Covers: AC-6.1 to AC-6.3, UB-4. Depends on: T1.1.
  Do: C2: its constants, `_record_object`, `record_mode(*, clone, mode, disclosure=None)`, `read_disclosure(*, clone)`,
  `set --disclosure`, `get --disclosure`, USAGE and FILES; `read_mode` reads `mode` alone.
- [x] **T1.3 TEST — the hooks' reader agrees with `install_mode`**
  Files: `test/test_install_mode_agreement.py` (new)
  Covers: AC-2.2, UB-4. Depends on: none.
  Do: the readers loaded by path as `test/test_framework_root_agreement.py` loads them, the git hook by
  `SourceFileLoader` as `test/test_git_hooks.py` does; the AC-2.2 rows and `test_a_disclosure_member_changes_no_mode`.
- [x] **T1.4 IMPL — the mode reader of `hooklib`**
  Files: `src/hooks/hooklib.py`
  Covers: AC-2.2. Depends on: T1.3.
  Do: after `framework_root`, C1's constants, `recorded_install_mode` and `no_commit_install`; `selftest` stays the last
  definition (`test_selftest_is_the_last_definition`).

## Wave 2 — the wrappers' refusal (C3) and the gates (C4)

```
python scripts/run_tests.py src/payload/test/test_github_wrapper_*.py src/payload/test/test_gitlab_wrapper_*.py \
  src/payload/test/test_wrapper_delivery.py test/test_github_wrapper_contract.py test/test_gitlab_wrapper_contract.py
python scripts/run_tests.py src/hooks/tests/test_delivery_gates.py src/hooks/tests/test_gate_filing.py \
  src/hooks/tests/test_session_verdict.py src/hooks/tests/test_reinject.py src/hooks/tests/test_stop_gates.py \
  src/hooks/tests/test_framework_root.py src/hooks/tests/test_dispatcher.py src/hooks/tests/test_hook_state_lib.py
```

- [x] **T2.1 TEST — the GitHub wrapper's refusal**
  Files: `src/payload/test/test_github_wrapper_no_commit.py` (new), `src/payload/test/test_github_wrapper_compat.py`,
  `src/payload/test/test_wrapper_delivery.py`
  Covers: AC-1.1, AC-1.2, AC-6.4, UB-1, UB-3, UB-5. Depends on: none.
  Do: the GitHub rows of these criteria: `main(argv)` in a `git init` directory whose `.git` holds the record, with the
  fake host and `StewardRecorder` of `test_github_wrapper_marker.py`. The `subprocess.run` fakes of the other two files
  answer only the steward's command (`command[1]` ends with `scripts/merge_steward.py`) and hand every other command
  to the saved `subprocess.run`; every assertion unchanged.
- [x] **T2.2 IMPL — `github_wrapper.py` `_refuse_no_commit`**
  Files: `src/payload/scripts/github_wrapper.py`
  Covers: as T2.1. Depends on: T1.2, T2.1.
  Do: C3 for GitHub: `_no_commit_kind(*, args)`, `call` through `registry.lookup` or `registry.graphql_lookup`; the
  refusal in `main`'s `try` after `_refuse_unless_ephemeral`.
- [x] **T2.3 TEST — the GitLab wrapper's refusal**
  Files: `src/payload/test/test_gitlab_wrapper_no_commit.py` (new), `src/payload/test/test_gitlab_wrapper_compat.py`
  Covers: as T2.1. Depends on: none.
  Do: the GitLab rows, as T2.1 with the seams of `test_gitlab_wrapper_marker.py`; `capture_steward` narrowed as T2.1
  narrows its fakes.
- [x] **T2.4 IMPL — `gitlab_wrapper.py` `_refuse_no_commit`**
  Files: `src/payload/scripts/gitlab_wrapper.py`, `src/payload/scripts/gitlab_api/errors.py`
  Covers: as T2.1. Depends on: T1.2, T2.3.
  Do: C3 for GitLab: `GitLabNoCommitRefusedError`; `_no_commit_kind(*, argv, args)`, `call` looked up as
  `call.prepare_call` does; the refusal after `_refuse_unless_ephemeral` in both branches of `_run`.
- [x] **T2.5 TEST — the claim gate and the loop gate**
  Files: `src/hooks/tests/test_delivery_gates.py`
  Covers: AC-2.1, AC-5.7, UB-1. Depends on: none.
  Do: an arena whose `.git` holds the record, the recording wrapper of `install_wrapper` and `recorded_calls`, the loop
  gate through `stop`: the AC-2.1 and AC-5.7 rows.
- [x] **T2.6 IMPL — `gate_claim.run` and `gate_issue_loop._delivered_by_queue`**
  Files: `src/hooks/gate_claim.py`, `src/hooks/gate_issue_loop.py`
  Covers: as T2.5. Depends on: T1.4, T2.5.
  Do: C4: the claim gate's allow (`DECISION_ALLOW`, the `ctx.log` line, no wrapper run, #191 in its docstring);
  `_delivered_by_queue` returns False before it reads the delivery settings.
- [x] **T2.7 TEST — the filing gate**
  Files: `src/hooks/tests/test_gate_filing.py`
  Covers: AC-1.3, UB-1. Depends on: none.
  Do: the AC-1.3 rows, each block naming `no-commit`, fixing the defect now and `memory_compile.py ledger add`, and
  `test_committed_install_judges_provenance_as_before`.
- [x] **T2.8 IMPL — `gate_filing.run` in a no-commit install**
  Files: `src/hooks/gate_filing.py`
  Covers: as T2.7. Depends on: T1.4, T2.7.
  Do: C4: `_no_commit_refusal(rule=rule)` for a call `_create_calls` finds, or an unsplittable command `CREATE_RE`
  matches outside `TEXT_TOOL_RE`; the committed provenance judgement unchanged.
- [x] **T2.9 TEST — the session-verdict gate**
  Files: `src/hooks/tests/test_session_verdict.py`
  Covers: AC-5.6, UB-1, UB-6. Depends on: none.
  Do: the AC-5.6 rows, the archive row through `_archived_after_can_close`.
- [x] **T2.10 IMPL — `session_verdict_problems` and `gate_session_verdict.run`**
  Files: `src/hooks/hooklib.py`, `src/hooks/gate_session_verdict.py`
  Covers: as T2.9. Depends on: T1.4, T2.9.
  Do: C4: `no_commit` on to `_can_close_problems`, the two `NO_COMMIT_` constants, `SESSION_TEMPLATE` unchanged,
  `selftest` still the last definition; the gate passes it to both calls and to `_message`.
- [x] **T2.11 TEST — the reinjection gate and the exclude file (green before)**
  Files: `src/hooks/tests/test_reinject.py`
  Covers: AC-4.1, UB-2. Depends on: none.
  Do: the AC-4.1 and UB-2 rows in a real `git init` tree. No IMPL task: the gate is unchanged.

## Wave 3 — the work texts, the rules and docs (C5), Rule 8 (C6)

```
python scripts/run_tests.py test/test_*_texts.py test/test_wrapper_verb_instructions.py \
  test/test_selection_dependencies.py test/test_no_ai_attribution_rule.py test/test_toolchain_manifest.py \
  test/test_layout.py test/test_run_identity_parked.py test/test_session_title.py test/test_git_hooks.py \
  test/test_setup_prompts_*.py test/test_release_install_instructions.py test/test_post_activity_prompts.py \
  test/test_framework_entries.py
```

Each IMPL task writes C5's or C6's text at the sites they name, and keeps every pin the command runs green.

- [ ] **T3.1 TEST — the no-commit phrases**
  Files: `test/test_no_commit_work_texts.py` (new)
  Covers: AC-1.4, AC-3.1 to AC-3.3, AC-4.2, AC-5.1 to AC-5.5, AC-5.8, AC-6.5. Depends on: none.
  Do: a row per criterion and site, its section cut as `test/test_remote_sync_texts.py` `Cut` cuts one, failing when
  it is not found, asserting there the phrases and tokens § Correctness Properties lists; the work-issue block is cut
  from its lead at a line start (`\n**No-commit install**`).
- [ ] **T3.2 TEST — Rule 8's disclosure question**
  Files: `test/test_companion_texts.py`, `test/test_install_mode_texts.py`
  Covers: AC-6.6, AC-6.7, UB-6. Depends on: none.
  Do: `RULE_8_TEXT` becomes C6's Rule 8; `test_rule_8_asks_the_disclosure_question` in `test_install_mode_texts.py`.
- [ ] **T3.3 IMPL — `work-issue.md`**
  Files: `clients/claude/commands/work-issue.md`
  Covers: AC-1.4, AC-3.1 to AC-3.3, AC-5.1 to AC-5.5, AC-6.5. Depends on: T1.2, T3.1.
  Do: Step 0's install-mode bullet and the bold **No-commit install** block between Step 0 and Step 1.
- [ ] **T3.4 IMPL — the orchestrator**
  Files: `clients/claude/agents/issue-work-orchestrator.md`
  Covers: as T3.3, and AC-5.8. Depends on: T1.2, T3.1.
  Do: `# The no-commit install` between `# Discovery` and `# The Outer Loop`, Discovery's one `install_mode.py get`,
  and the end state in "The SESSION verdict"; Remote Sync's fenced block unchanged.
- [ ] **T3.5 IMPL — `auto-work.md` and `continue-work.md`**
  Files: `clients/claude/commands/auto-work.md`, `clients/claude/commands/continue-work.md`
  Covers: AC-1.4, AC-3.1, AC-5.8. Depends on: T3.1.
  Do: C5's clauses. Continue-work Step 2's names `framework_update_issue.py file` without `python scripts/`, so
  `test_every_caller_runs_file_after_the_check` still finds the full command there once.
- [ ] **T3.6 IMPL — `close-session.md`**
  Files: `clients/claude/commands/close-session.md`
  Covers: AC-1.4, AC-4.2, AC-5.5, AC-5.8. Depends on: T3.1.
  Do: the bold **In a no-commit install** block after "Scope" and the Issues grammar's value.
- [ ] **T3.7 IMPL — the three rules**
  Files: `clients/claude/rules/keep-git-clean.md`, `clients/claude/rules/issue-tracking.md`,
  `clients/claude/rules/issue-filing-discipline.md`
  Covers: AC-1.4, AC-3.2, AC-4.2, AC-5.5. Depends on: T3.1.
  Do: the "What to commit" sentence and the worktree bullet (the sanctioned move unchanged), the "Trackers differ"
  sentence, the rows sentence of "The findings ledger".
- [ ] **T3.8 IMPL — `delivery.md` and `run-identity.md`**
  Files: `clients/common/docs/delivery.md`, `clients/claude/docs/run-identity.md`
  Covers: AC-5.8. Depends on: T3.1.
  Do: `delivery.md` §1 and §7; the `HANDED_OFF` bullet of `run-identity.md` §5.
- [ ] **T3.9 IMPL — Rule 8 of the setup prompt**
  Files: `prompts/setup-claude.txt`
  Covers: AC-6.6, AC-6.7, UB-6. Depends on: T1.2, T3.2.
  Do: C6's paragraph and fenced question after "the update of this install (#183)"; Rule 6 and the table rows
  unchanged.

## Wave 4 — the end-to-end checks

```
python scripts/run_tests.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py test/test_layout.py
```

Written after W2's refusal, these are green when written; their red is T2.1's and T2.3's. The command runs the
layout suites that parse them; the two jobs run them.

- [ ] **T4.1 TEST — the GitHub end-to-end check**
  Files: `test/forge/forge_no_commit_session.py` (new)
  Covers: AC-1.1, AC-6.4, UB-3. Depends on: T1.2, T2.2.
  Do: "The end-to-end check" steps 1 to 8 of design § Testing Strategy: the second clone by `prepare_clone`,
  `fetch_seed` and `_invoke_together`, creations by `create_issue` and `create_pull_request`, a refusal through
  `ForgeCommandError`; no `subprocess`, no `main`, no support function added.
- [ ] **T4.2 TEST — the GitLab end-to-end check**
  Files: `test/forge_gitlab/forge_no_commit_session.py` (new)
  Covers: AC-1.1, AC-6.4, UB-3. Depends on: T1.2, T2.4.
  Do: the same steps, with `_REUSED._invoke_together`, `mr list --source-branch`, and `issue create` and `mr create`
  through the runner's `run`.

## Final — the map and the ledger

```
python scripts/run_tests.py test/test_*_texts.py test/test_*_contract.py test/test_forge_suite_layout.py \
  test/test_forge_gitlab_layout.py test/test_toolchain_manifest.py test/test_instruction_corpus_budget.py \
  test/test_layout.py
```

- [ ] **F.1 DOC — `docs/forLLMConsumption.md`**
  Files: `docs/forLLMConsumption.md`
  Covers: none (its reader tests are pins). Depends on: W1 to W4.
  Do: the `disclosure` member, `set --disclosure`, `get --disclosure`; the wrappers' no-commit refusal and disclosure
  check; `hooklib.recorded_install_mode` and the four gates' no-commit branches; the two E2E modules and their jobs;
  this spec's `design.md` among the Designs; the map under its cap.
- [x] **F.2 LEDGER — the residuals routed to the ledger**
  Files: `docs/findings-ledger.md` (written by the tool only)
  Covers: none. Depends on: W1 to W4.
  Do: per row, `memory_compile.py search <terms>`, then, where nothing is found, `python scripts/memory_compile.py
  ledger add --subject "no-commit work session" --finding F --evidence "#172 design.md Residuals" --why "outside the
  frozen scope"`, within the tool's row cap (it exits 2 over it): one row F per `→ ledger` entry of design
  § Residuals, in that entry's words shortened; the `→ #196`, `→ #191` and `→ #186` entries get no row.

Every AC and UB id is in a TEST task's Covers but UB-7, which the leak-guard tests of `test/test_git_hooks.py` hold
unchanged.

## User Prompts

The operator's prompts that drove this spec, verbatim from `prompts.md`:

2026-12-27, on #166:

> Split 166 into child issues using the issue intake agent

2026-12-28, the answers on #166 that bind this issue:

> Companion CI, local runs in stage 1

> No, the operator discloses by hand

> Team from stage 1

2026-12-31, the backlog run that picked #172:

> /auto-work
