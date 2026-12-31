# Standards review — issue #103 fix batch, verify iteration 02 (2338aac..5569662)

## Iteration-01 findings

- B1 — resolved. All thirteen sites now pass their argument by keyword. In `test/e2e/fake_claude.py`, `load_script`,
  `_group_entries` and `_source_entries` call `enumerate(iterable=…)`. In `test/test_e2e_layout.py`, both
  `verdict_problems` calls use `enumerate(iterable=…)`, `scenario_modules` uses `glob(pattern=…)`, and
  `e2e_python_files` and `test_no_path_under_the_e2e_suite_is_named_for_the_default_collection` use `rglob(pattern=…)`.
  In `test/test_fake_claude.py`, `_refusal_problems` and `_names_any_path` use `search(string=…)`,
  `_transcript_problems` uses `with_name(name=…)`, `_imports` uses `ast.walk(node=…)`, and the
  `LIMIT_NAMING.search(string=…)` call now sits in `_max_turns_end_problems`. A Grep of the four changed `.py` files
  finds no other positional `enumerate`, `search`, `match`, `fullmatch`, `glob`, `rglob`, `with_name` or `ast.walk`
  call. The one hit, `COLLECTED_ITEM.match(line.strip())` in `test_e2e_layout.py` `collected_items`, comes from
  eba3b31b, which is on `origin/main`: `git log origin/main..HEAD -- test/test_e2e_layout.py` does not list it. That line
  pre-dates this PR and is outside this change's scope.
- C1 — resolved through the decision-log option that the finding offered. DL-010 records that the import relies on
  pytest's own requirement. The claim holds: `venv/Lib/site-packages/pytest-9.2.0.dist-info/METADATA` contains
  `Requires-Dist: pluggy<2,>=1.6`.
- C2 — resolved. The `hang` row of design.md § D3 now carries the proposed text verbatim, and it matches
  `SessionLeg._hang` `never_set.wait(timeout=HANG_STEP_SECONDS)`. A Grep finds no `Event().wait` in the spec directory,
  `test/` or `docs/`.
- D1 — resolved. `test/e2e/e2e_session_hooks.py` deletes `TYPE_RESULT`, `RESUME_STATE_NAME` and `RUN_KEY_LENGTH`, and
  its four uses read `fake_claude.TYPE_RESULT`, `fake_claude.RESUME_STATE_NAME` and `fake_claude.RUN_KEY_LENGTH`.
  `fake_claude` defines all three with the values the scenario dropped: `"result"`, `"resume_state.md"` and `8`.

## A/B findings

None.

## C/D findings

None.

No finding on the following delta lines:
- The malformed-settings rows' `SETTINGS_MATCHER`, `HANDLER_TYPE`, `HANDLER_ARGS` and `HANDLER_TIMEOUT` meet
  `coding-standards.md` rule 1: both accesses, `target[case.key]` and `_token_naming(token=case.key)`, go through a named
  constant, never a literal. These names sit beside the fake's `KEY_MATCHER`, `KEY_TYPE`, `KEY_ARGS` and `KEY_TIMEOUT`,
  which hold the same values. Giving a documented key the module's own name is an existing convention of
  `test/test_fake_claude.py`: `STREAM_TYPE`, `BLOCK_TYPE`, `RUN_KEY_LENGTH` and `RESUME_STATE_NAME` pre-date the batch,
  and the comment above the new constants says so ("this module's names, as the payloads' keys are"). These rows also
  write the very key that the refusal must name, so if they read the fake's `KEY_*`, a misspelt key in the fake would
  go undetected. This does not conflict with D1: the scenario tests the hooks and uses the fake as its tool, while this
  module tests the fake. Every other new JSON access uses a constant: `fake.KEY_*`, `PAYLOAD_TOOL_NAME`,
  `RESULT_ERRORS`, `STREAM_EXIT_CODE` and `WRITE_FILE_PATH`.
- Every new call to a callee that has a keyword form names its arguments: `shutil.which(cmd=…)`,
  `re.compile(pattern=…, flags=…)`, `Path.rglob(pattern=…)`, `str.format(index=…)`, the module helpers (`_step_naming`,
  `_refused_step`, `_matched_call`, `_max_turns_end_problems`, `_state_lines_problems`, `_parking_block`,
  `_write_refusal`, `_seeded_state(…, final_line_end=…)`) and `pytest.mark.parametrize`. The calls that stay positional
  are of two kinds. `sorted`, `set`, `len`, `list`, `isinstance`, `any` and the `list`, `dict` and `str` methods take
  that argument positionally. `str(error)` follows the codebase's convention: 59 occurrences of this conversion in 38
  files under `src/` and `test/`, and none of `str(object=`.
- `ruff check` reports "All checks passed!" and `ruff format --check` reports "4 files already formatted" for the four
  changed `.py` files, so lines stay within 120 columns. A Grep finds no `print(`, `os.path`, relative import, `skip` or
  `xfail` in the delta.
- DL-009 and DL-010 are appended at the end of `decisions/decision-log.md` and continue the sequence after DL-008,
  following the schema in `agent-state-convention.md` §2.
- `evidence/verify-fix-green.txt` is a captured test run (`proportionality.md` "Evidence is test output").
- The diff touches no `src/` file and no toolchain file; its seven paths lie under the spec directory and `test/`.

A: 0, B: 0, C: 0, D: 0

CLEAN

Verdict: READY
