# Tasks — issue #194: the install question and a no-commit path in the Kiro setup prompt

Tier: M. Inputs: `requirements.md` (AC-1.1 to AC-6.2, UB-1 to UB-5, frozen) and the approved `design.md` (DL-018). A
TEST task writes the rows design § Testing Strategy names (UNIT-n, TXT-n, E2E-n) with the oracles it and § Correctness
Properties give them; an IMPL task builds the design sections it names, with their symbols and texts. Wave split:
DL-019.

## Every wave

- Product files only: no task edits `CLAUDE.md`, `.claude/` outside this spec directory, `.kiro/`, `.githooks/`,
  `scripts/`, `.github/workflows/` or `config/toolchain.json`.
- TEST tasks together, then the wave's commands once (red); IMPL tasks together, then the commands once (green); one
  commit per wave. Captures per `spec-phase-implement.md`: `evidence/red/wave-<n>.txt`, `evidence/green/wave-<n>.txt`.
- Red on an assertion, never on import or collection: a text pin cuts its section inside the test body, and a missing
  heading fails an assertion naming it; a new name of `install_mode.py` is asserted first (`load_script`'s `names`);
  an end-to-end step records its exit status and the row asserts it (`e2e_install_mode.py` `NoCommitSequence`,
  `LazyWorld`).
- A guard passes in a valid red run. Each TEST task names its guards; every module of a command that no TEST task
  edits is a guard too.
- An IMPL task updates the docstring of each product file it changes.

## Wave 1 — the setup prompt (D3 to D7) and its pins

```
python scripts/run_tests.py test/test_*_texts.py test/test_setup_prompts_*.py test/test_wrapper_verb_instructions.py \
  test/test_release_install_instructions.py test/test_post_activity_prompts.py test/test_no_ai_attribution_rule.py \
  test/test_framework_install_layout.py test/test_agent_rule_references.py test/test_layout.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

The two suites start together and hold every module that reads `prompts/setup-kiro.txt`: the new module is among
`test/test_*_texts.py`, and the `installer-e2e` modules copy the tracked `prompts/` into their release fixture.

- [ ] 1.1 TEST: `test/test_kiro_no_commit_texts.py` (new), TXT-1 to TXT-18 as design § Testing Strategy "Text pins"
  writes them, following `test/test_install_mode_texts.py` (its `Cut`, `Section`, `_units`, `_names` and `_affirms`,
  loaded by path under a `sys.modules` key of its own, as `test/test_git_hooks_texts.py` `_load_helpers` loads them):
  `SUBSECTION_END_RE` for Rules 6 to 8; `DIVERGING_STEPS` for R1 to R27 and `SKIP_ISSUES = {195, 196}`; TXT-2 and
  TXT-10 against setup-claude's Rule 6 and Rule 8 question blocks; `RULE_7_TEXT`, `RULE_8_TEXT` and `ITEM_14_TEXT` the
  texts of D4, D5 and D7. The cuts of 8.37's and 9.4's fenced blocks, Rule 8's search bullet and Step A's remedy are
  module-level functions, which 2.2 calls. Red: TXT-1 to TXT-16 and TXT-18 (today the prompt holds no `### Rule 7:`,
  `### Rule 8:`, item `14.`, staging sentence, Part 6.2 bullet or Summary line). Guard: TXT-17.
  — Files: `test/test_kiro_no_commit_texts.py` — Validates: AC-1.1 to AC-1.5, AC-2.1 to AC-2.9, AC-3.1, AC-4.1,
  AC-4.2, AC-5.1, AC-6.1, AC-6.2, UB-1, UB-2, UB-3 — Pair: 1.2
- [ ] 1.2 IMPL: D3's two sentences in Rule 6, its heading, `update.mode` question and skip condition unchanged; D4's
  Rule 7 and D5's Rule 8 after Rule 6, before the `---` that ends the global rules, Rule 8's table one line per row,
  R1 to R27 in D5's order; D6's Part 6.2 bullet after `scripts/framework_settings.py` and its "Shipped Python
  referenced by this prompt" entry; D7's PART 13 sentence, checklist item 14 after item 13, and the Summary's three
  lines after `- Migration date:`. No other Part's text changes: 8.37's and 9.4's own blocks and Part 2.3 stay as they
  are (UB-1, DL-011). — Files: `prompts/setup-kiro.txt` — Validates: as 1.1 — Pair: 1.1

## Wave 2 — the mode script (D1, D2), the end-to-end check, the map (D8)

```
python scripts/run_tests.py src/payload/test/test_install_mode.py src/payload/test/test_install_mode_companion.py \
  src/payload/test/test_run_checks.py src/payload/test/test_run_tests.py \
  src/payload/test/test_run_checks_no_commit_e2e.py src/payload/test/test_setup_hooks.py \
  src/payload/test/test_github_wrapper_no_commit.py src/payload/test/test_gitlab_wrapper_no_commit.py \
  src/payload/test/test_instruction_corpus_budget.py test/test_install_mode_agreement.py test/test_git_hooks.py \
  test/test_framework_install_layout.py test/cdk/test_boundaries.py test/test_client_contract_layout.py \
  test/test_*_texts.py test/test_*_contract.py test/test_wrapper_verb_instructions.py test/test_forge_suite_layout.py \
  test/test_forge_gitlab_layout.py test/test_toolchain_manifest.py test/test_instruction_corpus_budget.py \
  test/test_layout.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

The two suites start together. The first holds the readers of `src/payload/scripts/install_mode.py`, of
`docs/forLLMConsumption.md` and of `templates/README.md`; the second is the `installer-e2e` job's command, which
collects the new module and every other `e2e_*.py` module that runs the mode script. The two forge modules that run
its `set` (`test/forge/forge_no_commit_session.py`, `test/forge_gitlab/forge_no_commit_session.py`) run in the
`forge` and `forge-gitlab` jobs, whose verdict F.1 step 6 reads.

- [ ] 2.1 TEST: `src/payload/test/test_install_mode.py`, UNIT-1 to UNIT-6 as design § Testing Strategy "Unit rows"
  writes them, with the module's loading, seams and real-git fixtures; UNIT-6 names `MARKER_OF` among `load_script`'s
  `names`. Red: UNIT-1 (`get` prints `not-installed` for a Kiro marker today), UNIT-3 and UNIT-4 (`marker` takes no
  `--client` today: argparse's usage exit), UNIT-6 (no `MARKER_OF`). Guards: UNIT-2, UNIT-5, and the unchanged
  `test_get_prints_not_installed_without_a_record_or_a_marker`, `test_get_prints_committed_for_a_marker_and_no_record`
  and `test_marker_writes_its_line_after_its_entry` (UB-4). — Files: `src/payload/test/test_install_mode.py`
  — Validates: AC-3.1, UB-2, UB-4 — Pair: 2.4
- [ ] 2.2 TEST: `test/e2e_installer/e2e_kiro_no_commit.py` (new), E2E-1 to E2E-6 over the world and the sequence of
  design § Testing Strategy "The end-to-end check" steps 1 to 7, following `e2e_install_mode.py` (`_load_by_path`,
  `FixtureGit`, `NoCommitSequence`, `LazyWorld`, and the update check's end-to-end module loaded by path for
  `UpdateProject.identity` and `run_bounded`); `test/test_kiro_no_commit_texts.py` loaded by path at import, under a
  `sys.modules` key of this module's own, for 1.1's cuts; the prompt read with
  `Path.read_text(encoding="utf-8")`. The literals of E2E-2 and E2E-4 include the marker's entry
  `/.kiro/FRAMEWORK_COMMIT`, which `marker --client kiro` writes (D2).
  Red: E2E-2, E2E-3 and E2E-4 (the marker step is argparse's usage exit today). Guards: E2E-1, E2E-5, E2E-6.
  — Files: `test/e2e_installer/e2e_kiro_no_commit.py` — Validates: AC-1.2, AC-2.1, AC-2.2, AC-2.7, AC-3.1, AC-4.1,
  AC-4.2, AC-5.1, AC-6.2 — Pair: 2.4
- [ ] 2.3 TEST: TXT-19 in `test/test_kiro_no_commit_texts.py`: the bullet of the map's `## Layout` that names
  `src/payload/scripts/install_mode.py` holds D8's `.kiro/FRAMEWORK_COMMIT`, `--client kiro`, `prompts/setup-kiro.txt`
  and `e2e_kiro_no_commit.py`. Red: today's bullet names none of them. — Files: `test/test_kiro_no_commit_texts.py`
  — Validates: D8 (no criterion) — Pair: 2.5
- [ ] 2.4 IMPL: D1: `read_mode`'s fallback over `framework_update_check.MARKER_PATHS` under `clone.root`, the record
  read first and `ModeRecordError` raised before any marker is looked at; `get`'s USAGE line and `read_mode`'s
  docstring. D2: `OPTION_CLIENT`, `CLIENT_CLAUDE`, `CLIENT_KIRO`, `CLIENTS`, `KIRO_DIR_NAME`, `KIRO_MARKER_RELATIVE`,
  `MARKER_OF`; `write_marker(*, clone, line, relative=MARKER_RELATIVE)`, `_refuse_marker_line` and `_refuse_tracked`
  before `add_excludes`; `MARKER_ENTRY` removed; `marker --client` parsed with `choices=CLIENTS`, default `claude`,
  `_command_marker` printing `wrote <relative>`; `marker`'s USAGE line and help text. Standard library only.
  — Files: `src/payload/scripts/install_mode.py` — Validates: AC-3.1, UB-2, UB-4, UB-5 — Pair: 2.1, 2.2
- [ ] 2.5 IMPL: D8: the map's `src/payload/scripts/install_mode.py` bullet, keeping the phrases
  `test/test_install_mode_texts.py` `test_the_map_names_the_script` reads, the map under its cap; the
  `scripts/install_mode.py` row of `templates/README.md`, its "When to use" cell still starting with "Always" and
  naming "setup-claude's Rules 6, 8 and 9 and setup-kiro's Rules 7 and 8". — Files: `docs/forLLMConsumption.md`,
  `templates/README.md` — Validates: D8 (no criterion) — Pair: 2.3

## Final

E2E: `test/e2e_installer/e2e_kiro_no_commit.py` (2.2), collected by `test/e2e_installer/pytest.ini` and run by the
`installer-e2e` job of `.github/workflows/ci.yml` on `ubuntu-latest` and `windows-latest` through
`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`; its verdict on the pushed head is the E2E
evidence. File-system level: no Kiro session, no human step (DL-003).

- [ ] F.1 VERIFY: the conductor, after wave 2's commit:
  1. `git fetch origin --prune --no-auto-gc`, then `git merge origin/main`, each conflict resolved line by line
     (`keep-git-clean.md`).
  2. `python scripts/run_checks.py --group lint --group types --group security`, every failure it lists fixed in one
     pass.
  3. The commands of waves 1 and 2 on the merged head, green with no skip or xfail, in `evidence/green/final.txt`,
     first line `# tasks: F.1`.
  4. `git diff --name-only origin/main...HEAD` names only the paths of design § Files, this spec directory and the
     ledger files the tool writes (`docs/findings-ledger.md`, `docs/archive/findings-ledger-*.md`): not
     `prompts/setup-claude.txt` (UB-4), no source UB-5 names, nothing under `.kiro/` and no toolchain file.
  5. Each line of `requirements.md` § Residuals and `design.md` § Residuals routed per `issue-filing-discipline.md`:
     a line naming #196 or #195 gets one `python scripts/github_wrapper.py comment-issue <n> --body-file <file under
     tmp/>` where `get-issue <n>` reports it open, else a ledger row; every other line one
     `python scripts/memory_compile.py ledger add --subject "kiro no-commit setup" --finding F --evidence "#194 <file>
     Residuals" --why "outside the frozen scope"` where `python scripts/memory_compile.py search <terms>` finds none;
     the rows committed before the push; `tmp/` emptied.
  6. One push; `create-pr`; the PR's `ci` run, found with `python scripts/github_wrapper.py ci runs --sha <head SHA>`,
     awaited with `wait-run <id> --timeout-seconds 540` in the foreground, re-issued while it exits 11. `get-jobs <id>`
     shows every job `success`; `get-logs <id>` shows, in both `installer-e2e` legs, every row of
     `e2e_kiro_no_commit.py` passed and none skipped. A red run is read whole, its failures grouped by root cause and
     all fixed before one more push.
  7. `adversarial-verifier` on the pushed head with the run id, then one delta-mode pass of the review panel over the
     implemented diff, an A/B finding on the code reopening its tasks (`spec-phase-implement.md` § VERIFY).
  8. `evidence/REPORT.md`, citing step 6's verdict captured to `evidence/regress/ci-<run id>-<sha>.txt`.

  — Files: `evidence/`, `docs/findings-ledger.md` (by the tool) — Validates: the E2E rows' criteria in CI (AC-1.2,
  AC-2.1, AC-2.2, AC-2.7, AC-3.1, AC-4.1, AC-4.2, AC-5.1, AC-6.2); UB-4, UB-5 (step 4) — Pair: 1.1 to 2.5

## Coverage

| Id | TEST | IMPL |
|---|---|---|
| AC-1.1, AC-1.3, AC-1.4, AC-1.5, AC-6.1 | 1.1 | 1.2 |
| AC-1.2, AC-2.7, AC-4.1, AC-4.2, AC-6.2 | 1.1; 2.2, F.1 | 1.2 |
| AC-2.1, AC-5.1 | 1.1 (AC-2.1: TXT-15, TXT-18; AC-5.1: TXT-6, TXT-18); 2.2, F.1 | 1.2, 2.4 |
| AC-2.2 | 1.1; 2.2, F.1 | 1.2, 2.4 |
| AC-2.3 to AC-2.6, AC-2.8, AC-2.9 | 1.1 | 1.2 |
| AC-3.1 | 1.1; 2.1; 2.2, F.1 | 1.2, 2.4 |
| UB-1 | 1.1 (TXT-13, TXT-17); wave 1's unchanged pins | 1.2 |
| UB-2 | 1.1 (TXT-4); 2.1 (UNIT-1, UNIT-2) | 1.2, 2.4 |
| UB-3 | 1.1 (TXT-1); `test_the_setup_prompts_ask_the_mode_once`, unchanged | 1.2 |
| UB-4 | 2.1's unchanged rows; `test/test_install_mode_texts.py`, unchanged; F.1 step 4 | 2.4 |
| UB-5 | wave 2's unchanged `test/test_git_hooks.py`, `test_setup_hooks.py`, `test_run_checks.py`, `test_run_tests.py`; F.1 step 4 | 2.4 |
| D1, D2, D8 | 2.1 (UNIT-5, UNIT-6); 2.3 | 2.4; 2.5 |

## User Prompts

The operator's prompts that drove this spec, verbatim from `prompts.md`:

2026-12-28, on #166 ("When does Kiro get the no-commit install?"):

> In scope, as its own child issues (Recommended)

2027-01-01, the backlog run that picked #194:

> /auto-work
