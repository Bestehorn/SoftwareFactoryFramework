# Tasks — hold the work products in a private companion repository (issue #174)

Tier: M. Inputs: `requirements.md`, the approved `design.md` (DL-028). A TEST task writes the rows design § Testing
strategy names, with that row's oracles; an IMPL task builds its cited decisions. `…companion.py` is
`src/payload/test/test_install_mode_companion.py`.

Every wave:

- **Product files only.** No task edits `.claude/` outside this spec directory, `scripts/`, `CLAUDE.md`, `.githooks/`
  or `.github/workflows/` (`project-specific.md`). No live file names a path before the wave that creates it
  (`test/test_layout.py`).
- **Red on an assertion.** A row that calls a function this change adds first asserts it exists (`hasattr`,
  `inspect.signature(...)` for its keywords); a command row asserts D5's exit status and output, so a command not yet
  built is red on argparse's usage status; a text row asserts `is_file()` before it reads a file this change adds.
- **Fixtures** as § Testing strategy states: each git call `-C` its own temporary repository with
  `UpdateProject.identity`, local bare remotes, each companion checkout given `user.name`, `user.email`,
  `commit.gpgSign false` and `core.hooksPath` by `git config`.
- A row marked `(pins)` exists and runs unchanged, green in both runs. Each IMPL task updates the module docstring of
  every product file it writes for what it adds.
- A wave runs its commands red, then its IMPL tasks, then, after `git add` of the wave's new files, the same commands
  green, each through `scripts/run_tests.py`. One commit per wave.

## Wave 1 — the record writer, the gates' first candidate, the operator texts

```
python scripts/run_tests.py src/payload/test/test_framework_settings.py \
  src/payload/test/test_framework_settings_e2e.py src/payload/test/test_memory_compile_root.py \
  test/test_framework_root_agreement.py src/hooks/tests/test_tdd_gate.py src/hooks/tests/test_stop_gates.py \
  src/hooks/tests/test_framework_root.py
python scripts/run_tests.py test/test_*_texts.py test/test_setup_prompts_*.py test/test_wrapper_verb_instructions.py \
  test/test_session_title.py test/test_release_install_instructions.py test/test_post_activity_prompts.py \
  test/test_no_ai_attribution_rule.py test/test_framework_entries.py test/test_agent_rule_references.py \
  test/test_selection_dependencies.py test/test_toolchain_manifest.py test/test_framework_install_layout.py \
  test/test_layout.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

The second command holds 1.3's module and every `test/` module whose oracle reads an edited text.

- [ ] 1.1 TEST: `src/payload/test/test_framework_settings.py`, its row of § Testing strategy: `refuse_root` and
  `write_root_record` present with D3's keywords; a write round-trips through `framework_roots`; refusals of a relative
  path, a non-printable character, a part ending in a space or a period, a missing directory, each
  `FrameworkRootError` naming the path and nothing written; the Hypothesis property over path texts (printable ASCII,
  spaces, periods, non-ASCII, line ends): the writer writes exactly when `framework_roots` reads the written text back
  as that root; the reader's rows (pins). — Files: src/payload/test/test_framework_settings.py — Validates: AC-1.2 —
  Pair: 1.4
- [ ] 1.2 TEST: the gate suites' row (D11): a root record in #182 D1's text, written by the test, naming a root whose
  `.claude/specs/s/` holds red evidence, and a relative `CURRENT_SPEC` → the push gate blocks and the stop gate refuses
  on that spec; a spec in both roots → the root's is judged; the same record under the Kiro host → the project
  directory's spec is judged; no record → today's verdicts (the existing rows, pins). — Files:
  src/hooks/tests/test_tdd_gate.py, src/hooks/tests/test_stop_gates.py — Validates: AC-2.2, UB-3, UB-5 — Pair: 1.5
- [ ] 1.3 TEST: `test/test_companion_texts.py` (new), its row of § Testing strategy in full: Rule 9's order, question
  block, no-forge sentence, creation and read records with their privacy fields and stop sentences, the deny rule
  before `companion bind --path` and `additionalDirectories` after it, the re-run where `companion show` exits 0,
  item 17, the `- Companion:` line and D9's paragraph; D9's bound branches in each of its four files; Rule 8's folded
  section equal to a `RULE_8_TEXT` taken from this change's base (pins); `test/test_install_mode_texts.py` and
  `test/test_remote_sync_texts.py` (pins, not edited). — Files: test/test_companion_texts.py — Validates: AC-1.1,
  AC-2.2, AC-3.2, UB-2, UB-5 — Pair: 1.6, 1.7, 1.8
- [ ] 1.4 IMPL: `framework_settings.py` (D3): the public `refuse_root(*, root)`, judging the record text with
  `_record_value` and `_is_usable_root`, and `write_root_record(*, start, root)`, writing
  `json.dumps(obj={ROOT_MEMBER: root.as_posix()})` and a line feed with `write_atomically` into
  `_common_directory(start=start)`; a `start` that is not the top of a checkout and every refusal raise
  `FrameworkRootError` with nothing written; the readers unchanged. — Files: src/payload/scripts/framework_settings.py
  — Validates: AC-1.2 — Pair: 1.1
- [ ] 1.5 IMPL: `gate_tdd._resolve_spec_dir` and `gate_spec_stop._resolve_spec_root` (D11): `ctx.framework_root /
  spec_value` the first candidate, ahead of today's; both comments state the shared order. — Files:
  src/hooks/gate_tdd.py, src/hooks/gate_spec_stop.py — Validates: AC-2.2, UB-3, UB-5 — Pair: 1.2
- [ ] 1.6 IMPL: `prompts/setup-claude.txt` (D10): `### Rule 9: The companion repository` after Rule 8, Rules 6, 7 and
  8 unchanged; Part 11 item 17; the report's `- Companion:` line; the "Shipped Python" entry of
  `scripts/install_mode.py` naming the companion commands and Rule 9, here and in `templates/README.md`, whose cell
  still starts "Always". — Files: prompts/setup-claude.txt, templates/README.md — Validates: AC-1.1, AC-2.2, UB-5 —
  Pair: 1.3
- [ ] 1.7 IMPL: D9's bound branches, each taken only when `companion show` exits 0, exit 10 reading as today:
  `clients/claude/commands/work-issue.md` Steps 3 to 6 and `clients/claude/commands/auto-work.md`'s parenthesis. —
  Files: clients/claude/commands/work-issue.md, clients/claude/commands/auto-work.md — Validates: AC-2.2, AC-3.2, UB-2
  — Pair: 1.3
- [ ] 1.8 IMPL: D9's bound branches in the sections its table names of
  `clients/claude/agents/issue-work-orchestrator.md` and `clients/claude/agents/spec-conductor.md`. — Files:
  clients/claude/agents/issue-work-orchestrator.md, clients/claude/agents/spec-conductor.md — Validates: AC-2.2,
  AC-3.2, UB-2 — Pair: 1.3

## Wave 2 — `companion show` and `companion commit`

```
python scripts/run_tests.py src/payload/test/test_install_mode_companion.py src/payload/test/test_install_mode.py \
  src/payload/test/test_framework_settings.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

- [ ] 2.1 TEST: `…companion.py` (new), loading `install_mode.py` by path and running `main(argv=...)` as
  `test_install_mode.py` `run_main` does, on a world of a target clone and a companion checkout, each with a bare
  `origin`: the clone bound by 1.4's `write_root_record`, the companion holding D6 step 4's `.gitignore` and
  `.gitattributes`, both written by the fixture. The **show** row (AC-1.3, UB-2) and the **commit** row (AC-2.3,
  AC-3.1, AC-4.1, AC-4.2), each case of § Testing strategy with its oracle, the held lock and the merge in progress
  among them; `src/payload/test/test_install_mode.py` (pins, not edited). — Files:
  src/payload/test/test_install_mode_companion.py — Validates: AC-1.3, AC-2.3, AC-3.1, AC-4.1, AC-4.2, UB-2, UB-4 —
  Pair: 2.2
- [ ] 2.2 IMPL: `install_mode.py`: the `companion` command with `show` and `commit` — D5 (`EXIT_NOT_PUSHED`,
  `EXIT_NOT_BOUND`, `InstallModeError` subclasses with `details`, the output lines, `companion.lock`, the message
  file), D7 steps 1 to 6 with step 6 one function D6 steps 5 and 6 call, D8 (`FIELD_TARGET`, `FIELD_REF`,
  `FIELD_COMMIT`, the `<user>@` removal a step of its own, `framework_update_check.strip_user_information`
  unchanged), git as § Security considerations "Input" states; `get`, `set`, `exclude`, `marker`, `instructions` and
  `hidden_paths` unchanged; docstring USAGE, FILES (`companion.lock`, `target.json`), EXIT CODES 3 and 10, the
  import sentence naming `suite_semaphore`. — Files: src/payload/scripts/install_mode.py — Validates: AC-1.3, AC-2.3,
  AC-3.1, AC-4.1, AC-4.2, UB-4 — Pair: 2.1

## Wave 3 — `companion bind`, the end-to-end check, the map

```
python scripts/run_tests.py src/payload/test/test_install_mode_companion.py src/payload/test/test_install_mode.py \
  src/payload/test/test_framework_settings.py
python scripts/run_tests.py test/test_*_texts.py test/test_*_contract.py test/test_forge_suite_layout.py \
  test/test_forge_gitlab_layout.py test/test_wrapper_verb_instructions.py test/test_release_install_instructions.py \
  test/test_toolchain_manifest.py test/test_instruction_corpus_budget.py test/test_layout.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

The second command holds every `test/` module that reads the map.

- [ ] 3.1 TEST: `…companion.py` gains the **bind refusals** row (AC-1.4, UB-1) and the **move** row (AC-1.2, AC-3.1,
  AC-4.1, AC-4.2, AC-5.1, AC-5.2, UB-4), each case of § Testing strategy with its oracle; the directory link made as
  `test_framework_installer_project.py` `make_directory_link` makes one, the record write replaced as
  `test_install_mode.py` replaces `add_excludes`. — Files: src/payload/test/test_install_mode_companion.py —
  Validates: AC-1.2, AC-1.4, AC-3.1, AC-4.1, AC-4.2, AC-5.1, AC-5.2, UB-1, UB-4 — Pair: 3.3
- [ ] 3.2 TEST: `test/e2e_installer/e2e_companion.py` (new), design § End-to-end check steps 1 to 8 with their
  oracles, loading `test_framework_update_check_e2e.py` by path for `run_bounded`, `child_environment` and
  `UpdateProject.identity` as `e2e_install_mode.py` does, every script a `sys.executable` child, no forge and no
  token; the comment of `test/e2e_installer/pytest.ini` names the installer's, the framework root's and the
  companion's checks. Collected by that `pytest.ini`, run by the `installer-e2e` job of `.github/workflows/ci.yml`
  on `ubuntu-latest` and `windows-latest`, the workflow unchanged. Red: step 3's `companion bind` exits with the usage
  status. — Files: test/e2e_installer/e2e_companion.py, test/e2e_installer/pytest.ini — Validates: AC-1.2, AC-1.3,
  AC-2.1, AC-2.3, AC-2.4, AC-3.1, AC-3.3, AC-4.1, AC-5.1, AC-6.1, UB-4 — Pair: 3.3 (on 1.4, 2.2)
- [ ] 3.3 IMPL: `install_mode.py`: `companion bind` — D6 steps 1 to 7 and "Order and recovery", § Error handling's
  bind rows: the refusals through 1.4's `refuse_root`, the plan's four sets judged against `P`, the seeded
  `.gitignore` and `.gitattributes` and the second ignore judgement, the copies read back, each moved spec's
  `target.json`, 2.2's commit, fetch, merge and push, then `write_root_record` and the deletes, deepest first; the
  `moved`, `copied` and `bound` lines; docstring USAGE and FILES (`framework-root.json` written). — Files:
  src/payload/scripts/install_mode.py — Validates: AC-1.2, AC-1.4, AC-3.1, AC-4.1, AC-4.2, AC-5.1, AC-5.2, UB-1,
  UB-4 — Pair: 3.1, 3.2
- [ ] 3.4 IMPL: `docs/forLLMConsumption.md` (§ Documentation to update): the `install_mode.py` bullet names
  `companion bind`, `show`, `commit`, `target.json` and Rule 9, keeping the phrases `test/test_install_mode_texts.py`
  reads; the framework-root bullet's "Nothing writes the record yet (#174)" becomes "`install_mode.py companion bind`
  writes it"; the map under its cap. — Files: docs/forLLMConsumption.md — Validates: AC-1.2, AC-1.3, AC-2.3 — Pair:
  2.1, 3.1 (the behaviour stated)

## Final

- [ ] F.1 VERIFY: `python scripts/run_checks.py --group lint --group types --group security` clean, every failure it
  lists fixed in one pass; one push; every job of the PR's `ci` run on the head SHA green, awaited with
  `python scripts/github_wrapper.py wait-run <id> --timeout-seconds 540` (re-issued while it exits 11) and read through
  the wrapper, the `installer-e2e` job on both runners reporting every row of `e2e_companion.py` passed and none
  skipped (the end-to-end evidence); `git diff origin/main --name-only` names no install path of the `files` member of
  `config/toolchain.json`; the `adversarial-verifier` on the diff; `evidence/REPORT.md` naming each wave's red and
  green captures and the CI run; requirements § Residuals, and the next promotion's `not_installed` entry for
  `…companion.py`, posted as a note on #174. — Files: evidence/REPORT.md — Depends: 1.1 to 3.4 — Validates: AC-1.1
  to AC-6.1, UB-1 to UB-5

## Coverage

| Criterion | TEST tasks |
|---|---|
| AC-1.1 | 1.3 |
| AC-1.2 | 1.1, 3.1, 3.2 |
| AC-1.3 | 2.1, 3.2 |
| AC-1.4 | 3.1 |
| AC-2.1 | 3.2 |
| AC-2.2 | 1.2, 1.3 |
| AC-2.3 | 2.1, 3.2 |
| AC-2.4 | 3.2 |
| AC-3.1 | 2.1, 3.1, 3.2 |
| AC-3.2 | 1.3 |
| AC-3.3 | 3.2 |
| AC-4.1 | 2.1, 3.1, 3.2 |
| AC-4.2 | 2.1, 3.1 |
| AC-5.1 | 3.1, 3.2 |
| AC-5.2 | 3.1 |
| AC-6.1 | 3.2 |
| UB-1 | 3.1 |
| UB-2 | 1.3, 2.1 |
| UB-3 | 1.2 |
| UB-4 | 2.1, 3.1, 3.2 |
| UB-5 | 1.2, 1.3 |

Design § Testing strategy rows: `test_framework_settings.py` 1.1; the gate suites 1.2; `test_companion_texts.py` 1.3;
show and commit 2.1; bind refusals and the move 3.1; `e2e_companion.py` 3.2. GAP: 0.
