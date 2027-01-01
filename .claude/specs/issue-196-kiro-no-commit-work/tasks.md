# Tasks — issue #196: work an issue from Kiro in the no-commit mode, ending at an open pull request

Tier: M (DL-001). Inputs: `requirements.md` (frozen), the approved `design.md` (iteration 03, DL-021),
`decisions/decision-log.md`. A TEST task writes the design § Testing strategy rows it names (KU1 to KU7, KT1 to KT14,
KE1 to KE4); an IMPL task builds the component it names. Wave split: DL-022. `evidence/` is this spec directory's.

## Every wave

- Product files only: a task writes only paths design § Files names, never a toolchain file (`project-specific.md`),
  nothing under `src/hooks/`, `clients/claude/` or `.github/workflows/`, not `prompts/setup-claude.txt`.
- TEST tasks together, then the wave's commands once (red), into `evidence/red/wave-<n>.txt` with a `# tasks:` first
  line; IMPL tasks together, then the same commands once (green), into `evidence/green/wave-<n>.txt`; one commit per
  wave, code and tests only, after `python scripts/run_checks.py --group types` reports `mypy src` clean
  (`spec-phase-implement.md`).
- Red on an assertion, never on import or collection: a script or helper module is loaded by path under a
  `sys.modules` key of the test module's own (design § Testing strategy "Loading", "The world"); each name this change
  adds is asserted first (`require`); a `--client kiro` row asserts its exit status first, so before 1.3 it is red on
  argparse's usage status; a text pin asserts `is_file()` and that its passage is found before it reads a phrase, and
  reads each "together" group in order (`_in_order`). "Passes before" marks a guard, as does every module of a wave's
  commands that no TEST task of the wave edits.
- No skip, no xfail, no weakened assertion. Shipped code stays Python 3.9 standard library.

## Wave 1 — the Kiro form of the step (C1) and its end-to-end check

```
python scripts/run_tests.py src/payload/test/test_install_mode*.py src/payload/test/test_setup_hooks.py \
  src/payload/test/test_run_checks.py src/payload/test/test_run_tests.py src/payload/test/test_run_checks_no_commit_e2e.py \
  src/payload/test/test_git{hub,lab}_wrapper_{no_commit,team_claims}.py
python scripts/run_tests.py test/test_*_texts.py test/test_install_mode_agreement.py test/test_git_hooks.py \
  test/test_github_wrapper_coverage.py test/test_gitlab_api_properties.py test/test_framework_install_layout.py \
  test/test_framework_install_ci_job.py test/test_layout.py test/test_mypy_baseline.py \
  src/hooks/tests/test_{session_verdict,gate_git_hooks,gate_filing,delivery_gates}.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

The commands hold every module that runs, loads or reads `install_mode.py`, the third as the `installer-e2e` job runs
it. The forge modules that set the mode run in CI's `forge` and `forge-gitlab` jobs.

- [ ] 1.1 TEST: design § Testing strategy "Unit": Loading and seams (`load_by_path`, `require`, `run_main`,
  `tree_state`, `make_directory_link`, `failed_checks` copied; `write_atomically` replaced on
  `module.framework_settings`; `LOCAL_SETTINGS_PER_WORKTREE` by `monkeypatch`), `KiroStepWorld`, the oracle
  `kiro_carried_paths`, KU1 (Hypothesis over `kiro_layouts`) to KU7, KU7 one case per `--client` value (none,
  `claude`, `kiro`, `other`), the none and `other` cases requiring only `main`. Red: every row's `--client kiro`
  call, on argparse's usage status; `require` of `DISPATCHER_OF`, `KIRO_HOOKS_RELATIVE`, `KIRO_DISPATCHER_RELATIVE`,
  `KIRO_STEERING_RELATIVE`, `_hidden_scripts`; KU7's `claude` and `kiro` cases. Passes before: KU7's none and `other`
  cases. — Files: `src/payload/test/test_install_mode_worktree_kiro.py` (new)
  — Validates: AC-1.1 to AC-1.5, AC-2.4, UB-3 — Pair: 1.3
- [ ] 1.2 TEST: design § Testing strategy "End to end": the world (`e2e_kiro_no_commit.py` loaded by path and kept in
  `sys.modules`, its `build_world`, its `World.problems` opening the new world's, a `FixtureGit` `origin`), the
  sequence steps 1 to 9 through `run_step` in a module-scoped lazy world, the bytes of every path the step printed as
  placed read from the worktree right after step 4, before step 7's removal, as `e2e_worktree_install.py` reads its
  "after" half, and KE2's bytes and KE4's "held every placed path" compared against them; Resolution 1's launch (the installed
  descriptor's `execute_bash` `preToolUse` command, `shlex.split`, `sys.executable`, the worktree's top, no
  `KIRO_PROJECT_DIR`, its JSON payload), KE1 to KE4. Red: KE2 and KE4 on the step's exit status; KE3 on exit 0 where
  2 is asserted. Passes before: KE1. — Files: `test/e2e_installer/e2e_kiro_worktree_install.py` (new) — Validates:
  AC-1.1, AC-1.4, AC-2.1 to AC-2.4, AC-2.6, AC-7.1, AC-7.2, UB-2 — Pair: 1.3
- [ ] 1.3 IMPL: C1: `KIRO_HOOKS_RELATIVE`, `KIRO_DISPATCHER_RELATIVE`, `KIRO_STEERING_RELATIVE`, `DISPATCHER_OF`;
  `_hidden_scripts`, with `_runtime_roots` built from it and `survey` unchanged; `WorktreeRequest.client`;
  `worktree_request(client=)`; `carried_roots(clone=, client=)`; `_carried_sources` (the client's dispatcher and its
  message, the client's roots, the local-settings step only for `claude`); `_command_worktree_install`; `_parser`'s
  `OPTION_CLIENT` on `worktree-install`, its help and the subcommand's help naming the Kiro roots; the docstring's
  USAGE and REFUSALS. — Files:
  `src/payload/scripts/install_mode.py` — Validates: AC-1.1 to AC-1.5, AC-2.3, AC-2.4, UB-3 — Pair: 1.1, 1.2

## Wave 2 — the Kiro work texts (C2 to C7) and their pins

```
python scripts/run_tests.py test/test_*_texts.py test/test_kiro_hook_commands.py test/test_setup_prompts_*.py \
  test/test_{selection_dependencies,wrapper_verb_instructions,release_install_instructions,post_activity_prompts}.py \
  test/test_{no_ai_attribution_rule,intake_tier_twins,agent_rule_references,framework_entries,session_title}.py \
  test/test_{framework_install_layout,framework_install_ci_job,instruction_corpus_budget,layout,toolchain_manifest}.py \
  test/test_*_contract.py test/test_forge_{suite,gitlab}_layout.py src/hooks/tests/test_gate_framework_paths.py \
  src/payload/test/test_{install_mode,install_mode_companion,instruction_corpus_budget,merge_steward}.py \
  src/payload/test/test_{memory_compile_root,framework_settings}.py src/payload/test/test_framework_installer_*.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

The commands hold every module that reads a Kiro work text, the descriptor or the map (F.1 step 2 edits it), and
the end-to-end suite, whose `e2e_kiro_no_commit.py` copies the agents verbatim.

- [ ] 2.1 TEST: design § Testing strategy "Text pins": Loading (`test/test_no_commit_work_texts.py` and
  `test/test_kiro_no_commit_texts.py` by path, each kept in `sys.modules` under a key of this module's own;
  `src/hooks/gate_claim.py` as `test_worktree_install_texts.py` loads it), Matching, The cuts, KT1 to KT14 with the
  reused constants. Red: every KT row but KT13, on a missing passage or phrase; KT5's span row on the missing step
  command; KT11 on the missing no-commit clause. Passes before: KT13 (1.2's file). — Files: `test/test_kiro_no_commit_work_texts.py` (new)
  — Validates: AC-2.1, AC-2.2, AC-2.5, AC-2.7, AC-2.8, AC-3.1 to AC-3.6, AC-4.1 to AC-4.5, AC-5.1 to AC-5.8, AC-6.1
  to AC-6.4, AC-7.1, AC-7.2, UB-1, UB-4 — Pair: 2.4 to 2.8
- [ ] 2.2 TEST: design § "Changes to existing pins": TXT-9's `CAPABILITIES_SENTENCE` without `Kiro work session
  (#196)` and its named issues `[195]`; TXT-18's `RULE_8_TEXT` with the new capabilities sentence and the PART 8A
  row's clause; the docstring lines of TXT-7 and TXT-9; `SKIP_ISSUES` kept `{195, 196}`. Red: TXT-9, TXT-18. Passes
  before: TXT-7, TXT-8, TXT-17 and every other row. — Files: `test/test_kiro_no_commit_texts.py` — Validates: AC-6.4,
  AC-6.5, UB-1, UB-5 — Pair: 2.8
- [ ] 2.3 TEST: `test_no_kiro_file_names_the_step` removed, with its T6 docstring bullet and the constants only it
  reads (requirements § Superseded, DL-015). Red: none, a removal; kept, the row fails after 2.4. Passes before:
  every remaining row. — Files: `test/test_worktree_install_texts.py` — Validates: UB-3 (the Claude rows kept)
  — Pair: 2.4
- [ ] 2.4 IMPL: C2 in place (D3, PREPARE step 2 with its failure path, MERGE_CLEANUP step 2, "The SESSION verdict")
  and `# The no-commit install` between `# Discovery` and `# The Outer Loop`: its two opening statements, one bullet
  per C2 row, the part replaced then its statement; C3's `description` sentence, `toolsSettings` and `hooks`
  unchanged. — Files: `clients/kiro/agents/issue-work-orchestrator.md`, `clients/kiro/agents/issue-work-orchestrator.json`
  — Validates: AC-2.1, AC-2.2, AC-2.5, AC-2.7, AC-2.8, AC-3.1 to AC-3.5, AC-4.1 to AC-4.4, AC-5.1 to AC-5.8,
  AC-6.3, UB-1, UB-4 — Pair: 2.1, 2.3
- [ ] 2.5 IMPL: C4's six sites, each statement opening "In a no-commit install,", the committed wording kept. — Files:
  `clients/kiro/prompts/auto-work.md` — Validates: AC-2.8, AC-3.3, AC-3.4, AC-4.2, AC-5.8, UB-1 — Pair: 2.1
- [ ] 2.6 IMPL: C5's four sites (Step 2, Step 4, the definition of done, the `/goal` sentence's no-commit clause in
  that sentence). — Files: `clients/kiro/prompts/continue-work.md` — Validates: AC-3.5, AC-5.8, UB-1 — Pair: 2.1
- [ ] 2.7 IMPL: C6: the `**In a no-commit install**` block after "Scope: THIS session only.", Step 6's parenthesis,
  the Issues grammar. — Files: `clients/kiro/prompts/close-session.md` — Validates: AC-2.7, AC-2.8, AC-3.5, AC-3.6,
  AC-4.5, AC-5.7, UB-1 — Pair: 2.1
- [ ] 2.8 IMPL: C7's rows (§ 8.29's COMMIT paragraph and worktree bullet, § 8.30, § 8.32, Rule 8's sentence, PART
  8A.5's `/goal` sentence and `@auto-work` paragraph, 9.4a, 9.4c) and C3's PART 8A row clause; every statement keyed
  by "no-commit install" or "no-commit mode", the committed wording kept. — Files: `prompts/setup-kiro.txt`
  — Validates: AC-2.8, AC-4.1, AC-4.5, AC-5.8, AC-6.1, AC-6.2, AC-6.4, AC-6.5, UB-1, UB-5 — Pair: 2.1, 2.2

## Final

E2E: `test/e2e_installer/e2e_kiro_worktree_install.py`, run by the `installer-e2e` job of `.github/workflows/ci.yml`
on `ubuntu-latest` and `windows-latest` through its unchanged command; the PR's `ci` run is the end-to-end evidence.
No human step.

- [ ] F.1 VERIFY: the conductor, after wave 2's commit, in order:
  1. `git fetch origin --prune --no-auto-gc`; `git merge origin/main`, conflicts resolved line by line.
  2. C8: the `install_mode.py` bullet of `docs/forLLMConsumption.md` names the Kiro form and its roots, the map under
     its cap.
  3. The three design § Residuals lines that route a findings-ledger row: one
     `python scripts/memory_compile.py ledger add` each where `python scripts/memory_compile.py search <terms>` finds
     none, committed, with step 2's map edit, before the push.
  4. `python scripts/run_checks.py --group lint --group types --group security`; every failure fixed in one pass.
  5. On the merged head, in `evidence/green/final.txt` (first line `# tasks: F.1`): every module of both waves'
     commands but the end-to-end suite in one `run_tests.py` call, then the end-to-end suite once, green, no skip or
     xfail.
  6. `git diff --name-only origin/main...HEAD` names only design § Files, this spec directory and the ledger files:
     no key of `config/toolchain.json` `files`, nothing under `src/hooks/` (UB-4) or `clients/claude/`, not
     `prompts/setup-claude.txt` (UB-3), not `.github/workflows/` (AC-7.2).
  7. One push; `create-pr`; the PR's `ci` run awaited with `wait-run <id> --timeout-seconds 540`, re-issued on exit
     11: every job `success`, its verdict captured to `evidence/regress/ci-<run id>-<sha>.txt`, both `installer-e2e`
     legs with KE1 to KE4 passed and none skipped; a red run read whole and fixed in one push.
  8. `adversarial-verifier` on the pushed head with that run's id, then one delta review of the diff; then
     `evidence/REPORT.md` citing the captures and that file; `tmp/` emptied.

  — Files: `docs/forLLMConsumption.md`, `evidence/`, `docs/findings-ledger.md` (by the tool) — Validates: AC-7.2 (the
  job's verdict), UB-3, UB-4 (the diff) — Pair: 1.1 to 2.8

## Coverage

| Id | TEST | IMPL |
|---|---|---|
| AC-1.1, AC-1.4 | 1.1, 1.2 | 1.3 |
| AC-1.2, AC-1.3, AC-1.5 | 1.1 | 1.3 |
| AC-2.1, AC-2.2 | 1.2, 2.1 | 1.3, 2.4 |
| AC-2.3 | 1.2 | 1.3 |
| AC-2.4 | 1.1, 1.2 | 1.3 |
| AC-2.5 | 2.1 | 2.4 |
| AC-2.6 | 1.2 | 1.3 |
| AC-2.7 | 2.1 | 2.4, 2.7 |
| AC-2.8 | 2.1 | 2.4, 2.5, 2.7, 2.8 |
| AC-3.1, AC-3.2 | 2.1 | 2.4 |
| AC-3.3, AC-3.4 | 2.1 | 2.4, 2.5 |
| AC-3.5 | 2.1 | 2.4, 2.6, 2.7 |
| AC-3.6 | 2.1 | 2.7 |
| AC-4.1 | 2.1 | 2.4, 2.8 |
| AC-4.2 | 2.1 | 2.4, 2.5 |
| AC-4.3, AC-4.4 | 2.1 | 2.4 |
| AC-4.5 | 2.1 | 2.7, 2.8 |
| AC-5.1 to AC-5.6 | 2.1 | 2.4 |
| AC-5.7 | 2.1 | 2.4, 2.7 |
| AC-5.8 | 2.1 | 2.4, 2.5, 2.6, 2.8 |
| AC-6.1, AC-6.2 | 2.1 | 2.8 |
| AC-6.3 | 2.1 | 2.4 |
| AC-6.4 | 2.1, 2.2 | 2.8 |
| AC-6.5 | 2.2 | 2.8 |
| AC-7.1 | 1.2, 2.1 (KT13) | 1.2 is the check |
| AC-7.2 | 1.2, 2.1 (KT13), F.1 step 7 | none: the job is unchanged |
| UB-1 | 2.1, 2.2 (TXT-17 pins) | 2.4 to 2.8 |
| UB-2 | 1.2 (KE1) | none: no hook changes |
| UB-3 | 1.1 (KU7), 2.3, F.1 step 6 | 1.3 |
| UB-4 | 2.1 (KT5 claim-gate rows), F.1 step 6 | none: no gate changes |
| UB-5 | 2.2 (TXT-7, TXT-8 pins) | 2.8 |

Every AC and UB appears in a TEST task's `Validates:`. GAP: 0.
