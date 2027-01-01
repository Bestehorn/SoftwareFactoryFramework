# Tasks — issue #178: give framework-created worktrees a working no-commit install

Tier: M (DL-001). Inputs: `requirements.md`, the approved `design.md` (design review iteration 03),
`decisions/decision-log.md`. A TEST task writes the § Testing Strategy rows it names (U1 to U8, T1 to T7, E1 to E7)
with the oracles of their § Correctness Properties rows; an IMPL task builds the D-sections it cites. `evidence/` is
this spec directory's.

## User Prompts

Verbatim from `prompts.md`, 2026-12-31, the run that picked #178:

> User (the /auto-work command): work the open-issue backlog autonomously, end to end, following
> `.claude/agents/issue-work-orchestrator.md`.

The issue's own ask (verbatim, from #178):

> In the no-commit mode the framework files are untracked. A linked worktree is a fresh checkout, so the per-issue
> worktree the framework creates off `origin/<main>` holds no `.claude/hooks`, `.claude/rules`, `scripts/` or local
> settings file. In that mode a worktree the framework creates must carry a working install, placed by a copy or link
> step after `git worktree add` and removed with the worktree. Claude Code only (Kiro is undecided on #166).

The operator's prompt on parent #166 that created the issue:

> Split 166 into child issues using the issue intake agent

## Every wave

- **Product paths only.** A task writes only paths design § Files names: never `CLAUDE.md`, `.claude/` outside this
  spec directory, `.kiro/`, `.githooks/`, `.github/workflows/`, `templates/`, `src/hooks/`, `clients/kiro/`,
  `prompts/setup-kiro.txt`, the installed `scripts/`, or a key of the `files` member of `config/toolchain.json`. No live
  file names a path before the wave that creates it (`test/test_layout.py`).
- **Red on an assertion, never an import or collection error.** A script is loaded by path (`load_by_path`) under a
  `sys.modules` name of the test module's own, each name this change adds asserted first (`require`); a
  `worktree-install` row asserts its exit status first, so before 1.3 it is red on argparse's usage status; a text row
  asserts `is_file()` and that its passage is found before it reads a phrase; a helper of another suite is copied or
  loaded by path, never imported by module name.
- **No skip, no xfail,** no weakened assertion. A row marked `(pins)` is green in both runs; E4 asserts its other
  branch off Windows.
- **Captures.** `git add` the wave's new files; run the wave's commands through `scripts/run_tests.py`, each one's
  complete output into `evidence/red/wave-N.txt`; run the IMPL tasks; `git add` again and run the same commands into
  `evidence/green/wave-N.txt`.
- **One commit per wave,** after `python scripts/run_checks.py --group types` reports `mypy src` clean.

## Wave 1 — the step and the end-to-end check

```
python scripts/run_tests.py src/payload/test/test_install_mode_worktree.py src/payload/test/test_install_mode.py \
  src/payload/test/test_install_mode_companion.py src/payload/test/test_run_checks.py \
  src/payload/test/test_run_tests.py src/payload/test/test_setup_hooks.py \
  src/payload/test/test_run_checks_no_commit_e2e.py
python scripts/run_tests.py test/test_git_hooks.py test/test_framework_install_layout.py \
  test/test_framework_install_ci_job.py test/test_layout.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

The commands hold every module that runs, loads or reads `install_mode.py`, the third as the `installer-e2e` job runs
it; CI runs the rest of the suite.

- [x] 1.1 TEST: `src/payload/test/test_install_mode_worktree.py` (new), design § Testing Strategy "Unit", with its
  fixtures and row names, `LOCAL_SETTINGS_PER_WORKTREE` set by `monkeypatch` for each branch. U1 P-2.3,
  property-based over layouts, with the `placed` and `installed` lines; U2 P-2.2; U3 P-1.2; U4 P-2.5, property-based
  over `local_settings_bytes`, then the command with the constant true and false; U5 P-4.1, P-6.2, P-8.1, one example
  per R1 to R9 and per condition of R5 and R8 as § Testing Strategy lists them, R9 with the constant true; U6 P-4.1,
  `framework_settings.write_atomically` replaced to raise `SettingsError` at a planned file after the first, then to
  write other bytes at that file; U7 P-3.2 in a clone holding each UB-3 record; U8 P-6.1. Pins:
  `test_install_mode.py` and `test_install_mode_companion.py`, not edited (the shared readers' default `command`).
  Red: `worktree-install` exits with argparse's usage status; `require` fails on `local_settings_bytes`. — Files:
  src/payload/test/test_install_mode_worktree.py — Validates: AC-1.2, AC-2.2, AC-2.3, AC-2.5, AC-3.3, AC-4.1,
  AC-6.1, AC-6.2, AC-6.3, AC-6.4, UB-1, UB-3 — Pair: 1.3
- [x] 1.2 TEST: `test/e2e_installer/e2e_worktree_install.py` (new), design § Testing Strategy "End to end": fixture
  steps 1 and 2 with their fixture checks, E1 to E7 and its five rows, with the oracles of P-2.1, P-2.2, P-2.4, P-2.5,
  P-3.1, P-3.2, P-6.1 and P-6.2; `src/payload/test/test_framework_update_check_e2e.py` loaded by path under a
  `sys.modules` key of its own for `run_bounded`, `child_environment` and `UpdateProject.identity`'s options; no
  framework module imported; every script a `sys.executable` child given an empty system and a minimal global
  gitconfig through its `env` argument only; every fixture git call with `-C`, the identity options and an empty
  `core.excludesFile`; `CLAUDE_PROJECT_DIR` only in E2's and E6's launches; the world built once (`LazyWorld`) in
  `tmp_path_factory`, each row asserting the E3 step's exit 0 before its own assertions; no network, forge, credential
  or person. Collected by `test/e2e_installer/pytest.ini`, run by `.github/workflows/ci.yml`'s `installer-e2e` job,
  neither file changed. Red: E3's `worktree-install` exits with argparse's usage status. — Files:
  test/e2e_installer/e2e_worktree_install.py — Validates: AC-1.3, AC-2.1, AC-2.2, AC-2.4, AC-2.5, AC-3.1, AC-3.2,
  AC-3.3, AC-5.1, AC-6.1, AC-6.2, UB-2, UB-3 — Pair: 1.3
- [x] 1.3 IMPL: D1 to D5: `CMD_WORKTREE_INSTALL` registered in `_parser` with `_add_command`, `OPTION_PATH` with
  metavar `WORKTREE`, `_command_worktree_install`, `worktree_request` (R1 to R3), `worktree_plan` (R4 to R6 on the
  sources, their bytes read, R9, then R7 and R8 on the destinations, every reason collected with `_collected`),
  `place_worktree` (`_write`, the read-back, `_undo`), `LINE_PLACED` and `LINE_INSTALLED`; D3's `carried_roots` and
  `RULES_RELATIVE`; D4's constants and `local_settings_bytes`; the dataclasses of § Data and records; the errors of
  § Error handling; the shared readers' keyword `command`, default `companion bind`; `_main_top_problem` factored from
  `_refuse_not_main_top`; `_unignored` factored from `ignore_problems`, which collects its error with `_collected`;
  no link of any kind (D2) and no write in the git common directory; `companion bind` and every other command
  unchanged; the docstring's first line, USAGE, REFUSALS and EXIT CODES. — Files: src/payload/scripts/install_mode.py
  — Validates: AC-1.2, AC-1.3, AC-2.1, AC-2.2, AC-2.3, AC-2.4, AC-2.5, AC-3.1, AC-3.2, AC-3.3, AC-4.1, AC-6.1,
  AC-6.2, AC-6.3, AC-6.4, UB-1, UB-3 — Pair: 1.1, 1.2

## Wave 2 — the flow texts, the setup prompt and the map

```
python scripts/run_tests.py test/test_*_texts.py test/test_setup_prompts_*.py test/test_wrapper_verb_instructions.py \
  test/test_session_title.py test/test_selection_dependencies.py test/test_release_install_instructions.py \
  test/test_post_activity_prompts.py test/test_no_ai_attribution_rule.py test/test_framework_entries.py \
  test/test_agent_rule_references.py test/test_kiro_hook_commands.py test/test_toolchain_manifest.py \
  test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py test/test_*_contract.py test/test_git_hooks.py \
  test/test_framework_install_ci_job.py test/test_instruction_corpus_budget.py test/test_layout.py
```

The command holds `test/test_worktree_install_texts.py` and every `test/` module that reads an edited text or the map.

- [x] 2.1 TEST: `test/test_worktree_install_texts.py` (new), design § Testing Strategy "Text": the passages it lists,
  cut as `test_companion_texts.py` cuts them (`Cut`, `Section`, folded text, backticks dropped); T1 P-1.1, T2 P-4.2,
  T3 P-7.1, T4 P-7.2, T5 P-8.2, the step's command as each creation passage states it, with `src/hooks/gate_claim.py`
  loaded by path, `src/hooks/` first on `sys.path` and restored after, T6 P-8.3 (pins), T7 P-5.1 (pins: 1.2 wrote the
  file; with `test/test_framework_install_ci_job.py` `E2E_COMMAND`, existing). `test/test_companion_texts.py`
  `RULE_8_TEXT` loses "the per-issue worktree's install (#178), " so `test_rule_8_keeps_its_text` pins the new text.
  Red: Step 3 and `## PREPARE` step 2 name no `worktree-install`; T5 finds no step command in either passage;
  `test_rule_8_keeps_its_text` differs at Rule 8's "lacks capabilities" sentence. — Files:
  test/test_worktree_install_texts.py, test/test_companion_texts.py — Validates: AC-1.1, AC-1.2, AC-1.3, AC-4.2,
  AC-5.1, AC-5.2, AC-7.1, AC-7.2, UB-1, UB-4, UB-5 — Pair: 2.2, 2.3, 2.4
- [x] 2.2 IMPL: `work-issue.md` (D7): Step 3's new bullet after the `git worktree add` bullet, before the
  `WORKTREE`/`BRANCH` record bullet and the venv bullet, holding the step's text as D7 lists it (the condition, the
  command, the failure path to "Escalation and the ambiguous-issue path"); Step 8's rework sentence "as Step 3 cuts
  it"; the carried-install clause in "Close out — every mode" and the escalation's first bullet, no command changed.
  — Files: clients/claude/commands/work-issue.md — Validates: AC-1.1, AC-1.2, AC-1.3, AC-4.2, AC-7.1, UB-1, UB-4 —
  Pair: 2.1
- [x] 2.3 IMPL: the orchestrator and `/close-session` (D7): `## PREPARE` step 2's sentences, the step's text as D7
  lists it, after the `git worktree add …` command sentence and before "Resolve and record", no step renumbered, its
  escalation `# Escalation`; `## MERGE_CLEANUP` step 4 "as PREPARE step 2 cuts it"; the carried-install clause in
  `## MERGE_CLEANUP` step 2, `## HAND_OFF` step 4's parenthesis and `close-session.md` Step 6, no command changed. —
  Files: clients/claude/agents/issue-work-orchestrator.md, clients/claude/commands/close-session.md — Validates:
  AC-1.1, AC-1.2, AC-1.3, AC-4.2, AC-7.1, UB-1, UB-4 — Pair: 2.1
- [x] 2.4 IMPL: `prompts/setup-claude.txt` (D8): Rule 8's sentence "The no-commit mode also lacks capabilities …"
  without "the per-issue worktree's install (#178), ", its other clauses as the base holds them; Part 13's paragraph
  and the `/work-issue` mode's item 3 each gain D8's sentence. — Files: prompts/setup-claude.txt — Validates: AC-7.2
  — Pair: 2.1
- [x] 2.5 IMPL: D10: the `install_mode.py` entry names `worktree-install --path WORKTREE`, the `installer-e2e`
  sentence `test/e2e_installer/e2e_worktree_install.py`, every phrase this wave's `test/` modules read kept, the map
  under its cap. — Files: docs/forLLMConsumption.md — Validates: none (D10; `post-activity.md` item 3) — Pair: none;
  this wave's command keeps the map's existing pins green

## Final

E2E: `test/e2e_installer/e2e_worktree_install.py`, run by the `installer-e2e` job of `.github/workflows/ci.yml` on
`ubuntu-latest` and `windows-latest`; the PR's `ci` run is the end-to-end evidence.

- [x] F.1 VERIFY, in order:
  1. `python scripts/run_checks.py --group lint --group types --group security`: every failure it lists fixed in one
     pass.
  2. The commands of waves 1 and 2 green on the head, captured in `evidence/green/final.txt`, first line
     `# tasks: F.1`.
  3. `git diff --name-only origin/main...HEAD` names only design § Files, this spec directory and the files
     `memory_compile.py ledger add` writes; no key of `config/toolchain.json` `files`, nothing under `src/hooks/`
     (UB-2), `clients/kiro/` or `templates/`, not `prompts/setup-kiro.txt` (UB-5) and not `.github/workflows/`
     (AC-5.2).
  4. Each line of requirements § Residuals and design § Residuals routed per `issue-filing-discipline.md`: the
     stage-1 line names #172, and where `python scripts/github_wrapper.py get-issue 172` reports it open it gets one
     `comment-issue 172 --body-file <file under tmp/>`, else a ledger row; every other line, where
     `python scripts/memory_compile.py search <terms>` finds no row, one row by
     `python scripts/memory_compile.py ledger add`, committed before the push.
  5. One push of the change; `create-pr`; the PR's `ci` run, its id from
     `python scripts/github_wrapper.py ci runs --sha <head SHA>`, awaited with `wait-run <id> --timeout-seconds 540`
     (`continuous-work.md`); every job `success` by `get-jobs <id>`; both `installer-e2e` legs' logs from
     `get-logs <id>` showing every row of `e2e_worktree_install.py` passed and none skipped.
  6. The `adversarial-verifier` on the pushed head, given that run's id as its whole-suite verdict, its report under
     `evidence/verify/`; a fix it causes reopens its task, repeats step 2 on the fixed head and goes out in one more
     push, whose run is awaited as step 5's.
  7. `evidence/REPORT.md` naming each wave's red and green captures, the final capture, the verifier's report, and
     the last run's id and SHA, with `evidence/ci-verdict.txt`, committed and pushed, that push's run
     awaited as step 5's; `tmp/` emptied.

  — Files: evidence/REPORT.md, evidence/ci-verdict.txt, evidence/green/final.txt, evidence/verify/,
  docs/findings-ledger.md (by the tool), docs/archive/findings-ledger-*.md (by the tool, on roll-over) — Depends: 1.1
  to 2.5 — Validates: AC-1.1 to AC-7.2, UB-1 to UB-5

## Coverage

| Criterion | Property | TEST | IMPL |
|---|---|---|---|
| AC-1.1 | P-1.1 | 2.1 | 2.2, 2.3 |
| AC-1.2 | P-1.1, P-1.2 | 1.1, 2.1 | 1.3, 2.2, 2.3 |
| AC-1.3 | P-1.1 | 1.2 (E3), 2.1 | 1.3, 2.2, 2.3 |
| AC-2.1 | P-2.1 | 1.2 | 1.3 |
| AC-2.2 | P-2.2 | 1.1, 1.2 | 1.3 |
| AC-2.3 | P-2.3 | 1.1 | 1.3 |
| AC-2.4 | P-2.4 | 1.2 | 1.3 |
| AC-2.5 | P-2.5 | 1.1, 1.2 | 1.3 |
| AC-3.1 | P-3.1 | 1.2 | 1.3 (R8); D6: no verb |
| AC-3.2 | P-3.1 | 1.2 | 1.3 (R8) |
| AC-3.3 | P-3.2 | 1.1, 1.2 | 1.3 (D2) |
| AC-4.1 | P-4.1 | 1.1 | 1.3 |
| AC-4.2 | P-4.2 | 2.1 | 2.2, 2.3 |
| AC-5.1 | P-5.1 | 1.2, 2.1 (pins) | 1.2 is the check |
| AC-5.2 | P-5.1 | 2.1 (pins), F.1 step 5 | none: the job is unchanged |
| AC-6.1 | P-6.1 | 1.1, 1.2 | 1.3 |
| AC-6.2 | P-6.2 | 1.1, 1.2 | 1.3 |
| AC-6.3 | P-2.3 | 1.1 | 1.3 (D3) |
| AC-6.4 | P-2.3 | 1.1 | 1.3 (D3) |
| AC-7.1 | P-1.1, P-7.1 | 2.1 | 2.2, 2.3 |
| AC-7.2 | P-7.2 | 2.1 | 2.4 |
| UB-1 | P-1.1, P-7.1, P-8.1 | 1.1, 2.1 | 1.3 (R2), 2.2, 2.3 |
| UB-2 | P-2.4 | 1.2 (E2), F.1 step 3 | none: no hook changes |
| UB-3 | P-3.2 | 1.1, 1.2 | 1.3 |
| UB-4 | P-8.2 | 2.1 | 2.2, 2.3 |
| UB-5 | P-8.3 | 2.1 (pins), F.1 step 3 | none: no Kiro file changes |

Every AC and UB appears in a TEST task's `Validates:`; every property P-1.1 to P-8.3 in a TEST task. GAP: 0.
