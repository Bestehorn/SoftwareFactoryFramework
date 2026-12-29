# Tasks — issue #177: the install-mode question and a no-commit path in the Claude setup prompt

Tier: M. Inputs: `requirements.md`, `design.md` (approved at 89b7596, `review/review-latest.md`). A TEST task writes the
rows design § Testing Strategy gives its file, with the oracles § Correctness Properties gives their criteria; option
strings, messages and expected documents are each test's own literals. E2E: `test/e2e_installer/e2e_install_mode.py`,
written in T2, red then green in wave 1 through the `installer-e2e` job's own command, and run by that CI job on
`ubuntu-latest` and `windows-latest` (T9).

Red for the right reason: a red row fails inside its test body on an assertion, never on collection or import. T1 loads
`src/payload/scripts/install_mode.py` by path inside each test body after an `assert path.is_file()`, under a name of
its own that `sys.modules` holds until the test ends (`Clone` is a dataclass), as `test_framework_update_issue.py`
`load_by_path` does, in a `@given` body through `pytest.MonkeyPatch.context()`, and reads each
name after an `assert hasattr(...)` naming it. T2 builds its world under `tmp_path_factory` inside the test bodies,
each body first asserting that the script is a file (`e2e_installer.py` `LazyScenario`, `assert_engine_present`); at
import it loads only `src/payload/test/test_framework_update_check_e2e.py`, which exists, by path under its own
`sys.modules` key, as `e2e_installer.py` `UPDATE_E2E_MODULE` does. T3's `test_layout_matches_setup_prompts` names the
missing `shared` row in its one assertion. T6 finds each section by heading inside the test body, and a heading that
is absent (`### Rule 8:` today) fails an assertion naming it. Rows that hold on today's code pass in the red run, which
is valid with them passing: the rows of `e2e_installer.py`, which T2's command also collects, and T6's UB-1 rows for
Part 8.1 and Part 12.2.

## Wave 1 — the mode script and its layout row (§ D1 to § D3)

Capture, red then green, the two suites started together; the red run is valid when every failing row is a row of T1,
T2 or T3:

```
python scripts/run_tests.py src/payload/test/test_install_mode.py test/test_framework_install_layout.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

The green run follows `git add` of the wave's new files: point 5 of `test_layout_matches_setup_prompts` resolves every
row against `git ls-files`, so an untracked `install_mode.py` fails it. Green adds `test/test_mypy_baseline.py` and
`test/test_layout.py` and `test/cdk/test_boundaries.py`.

- [x] T1 TEST: `test_install_mode.py` (new), § Testing Strategy "Unit": real git under `tmp_path` (`git init -b main`,
  the identity options of `test_framework_settings_e2e.py`), each command run as `main(argv=[...])` in-process, its
  standard output and exit code as § D3 gives them; the unit clauses of § Correctness Properties AC-2.1, AC-2.2 (the
  Hypothesis property, `@settings(deadline=None)` and no function-scoped fixture in the `@given` signature, as in
  `test/test_github_api_call_properties.py`; the refused entries; `add_excludes` patched to raise `LocalWriteError`),
  AC-3.1, AC-3.2, AC-4.1, AC-5.1, AC-5.3 (its directory outside git is a `tmp_path` directory with
  `GIT_CEILING_DIRECTORIES` set to its parent by `monkeypatch.setenv`, a variable `isolated_git_env` passes on) and
  UB-2. — Files: `src/payload/test/test_install_mode.py` — Depends: none —
  Validates: AC-2.1, AC-2.2, AC-3.1, AC-3.2, AC-4.1, AC-5.1, AC-5.3, UB-2
- [x] T2 TEST (E2E): `e2e_install_mode.py` (new), § Testing Strategy "End to end": repositories A and B, each with a
  linked worktree, every child through `run_bounded`, every git call with `UpdateProject.identity`'s options and an
  empty `core.excludesFile` (`FixtureGit`, `EXCLUDES_SETTING`), the sequence on A and on B; the E2E clauses of
  § Correctness Properties AC-2.1, AC-2.2 (the seeded line; `git check-ignore -v -z`, one path per call, its source
  the exclude file by `Path.samefile`), AC-3.1, AC-3.2, AC-4.1, AC-5.1 and AC-5.3. The fixed marker line's sha is one
  repeated digit, as `test_framework_update_check_e2e.py` `MARKER_SHA`, so the secret scan passes it. — Files:
  `test/e2e_installer/e2e_install_mode.py` — Depends: none — Validates: AC-2.1, AC-2.2, AC-3.1, AC-3.2, AC-4.1,
  AC-5.1, AC-5.3
- [x] T3 TEST: `D6_SHARED` gains `("src/payload/scripts/install_mode.py", "scripts/install_mode.py", None, False)` and
  no other row (§ D1). — Files: `test/test_framework_install_layout.py` — Depends: none — Validates: UB-1
- [x] T4 IMPL: § D1 to § D3 — the module docstring (USAGE, FILES, EXIT CODES); its own directory on `sys.path` before
  it imports `framework_settings` (`write_atomically`, `isolated_git_env`, `GIT_TIMEOUT_SECONDS`) and
  `framework_update_check` (`common_git_dir`, `RELEASE_TAG_RE`, `CALENDAR_DATE_RE`); the working directory as the
  root; the record (`FIELD_MODE`, `MODE_COMMITTED`, `MODE_NO_COMMIT`); `get`, `set --mode`, `exclude`, `marker --line`
  and `instructions --from`, each refusal before any write; `InstallModeError` and its six subclasses; `Clone`,
  `read_mode`, `record_mode`, `add_excludes`, `write_marker`, `write_local_instructions`, `_emit` and
  `main(argv=None)`; every git call with a fixed argv, no shell and its `nosec B603` reason (§ Security
  Considerations). Standard library only, Python 3.9. — Files: `src/payload/scripts/install_mode.py` — Depends: T1,
  T2 (red captured) — Validates: as T1, T2
- [x] T5 IMPL: the `shared` row `src/payload/scripts/install_mode.py` → `scripts/install_mode.py`, no `group`, not
  executable, beside the `framework_settings.py` row (§ D1). — Files:
  `src/payload/scripts/framework_installer/layout.json` — Depends: T3 (red captured) — Validates: UB-1

## Wave 2 — the setup prompt and the docs (§ D1, § D6 to § D9)

Capture, red then green; the red run is valid when every failing row is a row of T6:

```
python scripts/run_tests.py test/test_install_mode_texts.py
```

The green run follows `git add` of `test/test_install_mode_texts.py`, and adds the modules that read a file this wave
changes. Readers of `prompts/setup-claude.txt` and
`templates/README.md`: `test/test_release_install_instructions.py` and `test/test_framework_update_check_texts.py`,
both unchanged (UB-1, UB-2); `test/test_framework_{update_issue,update_command,settings,install,follow}_texts.py`;
`test/test_setup_prompts_{github_wrapper,gitlab_wrapper,gitignore,hook_interpreter}.py`;
`test/test_{wrapper_verb_instructions,remote_sync_texts,post_activity_prompts,session_title}.py`;
`test/test_{no_ai_attribution_rule,agent_rule_references,layout}.py`. Readers of the map:
`test/test_{github,gitlab}_{wrapper,graphql}_contract.py`, `test/test_forge_{suite,gitlab}_layout.py`,
`test/test_toolchain_manifest.py`, `src/payload/test/test_{merge_steward,framework_settings}.py`, and the map's cap,
`test/test_instruction_corpus_budget.py` and `src/payload/test/test_instruction_corpus_budget.py`.

- [x] T6 TEST: `test_install_mode_texts.py` (new), § Testing Strategy "Text": the sections it lists, with the
  `### Part 5.3 —`, `### Part 8.1 —` and `### Part 12.2 —` sections that UB-1's clause reads; Rule 8's table parsed
  row by row; the text clauses of § Correctness Properties AC-1.1, AC-1.2, AC-2.3, AC-2.4, AC-3.1, AC-4.1, AC-5.1,
  AC-5.2 and UB-1; § D9's rows: `### Shipped Python` names `scripts/install_mode.py`, and one bullet of the map's
  `## Layout` names `src/payload/scripts/install_mode.py`, `framework-install-mode.json`, Rule 8 and
  `e2e_install_mode.py`. — Files: `test/test_install_mode_texts.py` — Depends: wave 1 — Validates: AC-1.1, AC-1.2,
  AC-2.3, AC-2.4, AC-3.1, AC-4.1, AC-5.1, AC-5.2, UB-1
- [x] T7 IMPL: § D6 — Rule 6's sentence putting Rule 7's pin and export first, its two discovery lines, the branch
  paragraph, the question verbatim, the no-repository and failed-`get` sentences; Rule 7's two sentences. § D7 — Rule 8
  after Rule 7: its first sentence, the three branches, § D4's entry rule with its left-out lines, the table row for
  row, the closing capabilities. § D1's Part 5.3 sentence; § D8's marker paragraph, checklist item 16 and the two
  Situation lines; § D9's Shipped Python entry. No other Part's text changes (UB-1). — Files:
  `prompts/setup-claude.txt` — Depends: wave 1; T6 (red captured) — Validates: AC-1.1, AC-1.2, AC-2.3, AC-2.4,
  AC-3.1, AC-4.1, AC-5.1, AC-5.2, UB-1, UB-2
- [x] T8 DOC: § D9 — the map's `## Layout` bullet for `src/payload/scripts/install_mode.py`, the map kept under its cap
  (`post-activity.md`); the `scripts/install_mode.py` row of `templates/README.md`'s "Shipped Python" table, "Always".
  — Files: `docs/forLLMConsumption.md`, `templates/README.md` — Depends: wave 1; T6 (red captured) — Validates: UB-1

## Close (the conductor)

- [ ] T9 VERIFY: `python scripts/run_checks.py --group lint --group types --group security`, every failure fixed in
  one pass; any deviation between the docs and the implementation flagged, and `tmp/` emptied of what the task
  created (`post-activity.md` items 4 and 5); one findings-ledger row per bullet of design § Residuals (a framework
  path the target tracks gets no framework content; the promotion's `config/toolchain.json` entry for
  `src/payload/test/test_install_mode.py`) and one for requirements § Residuals' `AGENTS.md` bullet, which names its
  row, the disclosure bullet of requirements § Residuals posted as one note on #172 through
  `scripts/github_wrapper.py` where #172 does not already hold it, each row written with
  `python scripts/memory_compile.py ledger add --subject S --finding F --evidence E --why W` and committed before the
  push; push once; the CI run on the pushed head green in every job, `installer-e2e` on `ubuntu-latest` and
  `windows-latest` each reporting `e2e_install_mode.py`'s tests passed and none skipped, and `verify` reporting
  `test_install_mode.py` and `test_install_mode_texts.py` passed. — Files: `docs/findings-ledger.md` (by the tool) —
  Depends: T1 to T8 — Validates: AC-2.1, AC-2.2, AC-3.1, AC-3.2, AC-4.1, AC-5.1, AC-5.3 (the E2E, in CI)

## Coverage

| Criterion | Tasks |
|---|---|
| AC-1.1, AC-1.2 | T6, T7 |
| AC-2.1, AC-2.2 | T1, T2, T4, T9 |
| AC-2.3, AC-2.4 | T6, T7 |
| AC-3.1 | T1, T2, T4, T6, T7, T9 |
| AC-3.2 | T1, T2, T4, T9 |
| AC-4.1 | T1, T2, T4, T6, T7, T9 |
| AC-5.1 | T1, T2, T4, T6, T7, T9 |
| AC-5.2 | T6, T7 |
| AC-5.3 | T1, T2, T4, T9 |
| UB-1 | T3, T5, T6, T7, T8; wave 2's green regression readers |
| UB-2 | T1, T4, T7; `test_the_setup_prompts_ask_the_mode_once` in wave 2's green |
