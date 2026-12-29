# Review — tasks iteration 01 (aggregate)

Light panel on `tasks.md` (committed `beccc68`) against the approved design. Verdict: NOT-READY.

| Lane | A | B | Verdict |
|---|---|---|---|
| spec-review-agent | 0 | 1 | NOT-READY |
| test-architect | 0 | 1 | NOT-READY, coverage 45 criteria, 0 GAP |

Combined A+B = 2, two distinct defects.

## Material defects

1. **Task 2.8 would turn `test/test_framework_settings_texts.py::test_no_live_text_names_an_old_settings_file` red**
   (spec B1). `templates/framework-entries/gitignore.template` would carry `prompts/setup-claude.txt` PART 3's
   `config/gitlab.json` line, which that test allows only in `prompts/update.txt`'s migration text and the setup
   prompts' PART 3. Fix: leave that line out of the template and restate design D3 the same way (a project's own line
   stays a project entry, AC-4.1); add that test to wave 2's run command.
2. **Wave 5's run command leaves out the tests that read the texts 5.4 and 5.6 edit** (test B1; spec C2 is its
   `prompts/update.txt` half). Add `test/test_framework_settings_texts.py` and every module that reads
   `docs/forLLMConsumption.md` (the lane file lists the eleven) to wave 5's `run_tests.py` line.

## C/D findings to apply in the same pass

- Move the three wave-4 assertions that wave 3 already satisfies into 3.3 (test C1).
- `test_merge_git_calls_are_isolated` asserts that a `merge-file` call ran (test C2).
- The 2.3 tests assert the template exists before reading it, so they red on an assertion (test C3).
- Wave 1 also runs `test/test_framework_install_layout.py`; wave 4 also runs `test/test_instruction_corpus_budget.py`
  (test C4).
- The wave-4 `memory_compile.py search` line is named as AC-9.1's check, not a test command (spec D1).
- Requirements Residuals, folded into an existing line: the release that carries this change needs a
  `not_installed` entry for `templates/framework-entries/*` in `config/toolchain.json` at its promotion, which
  `scripts/toolchain_manifest.py --release` asks for with `ManifestUnmappedSourceError` (spec C3, test-architect note).

## Rejected

- Spec C1 (delete task 2.9's correction of the PreToolUse `matcher` examples of `prompts/setup-claude.txt` Parts 6.2
  and 12.2): kept, because this change makes those shipped examples wrong and the fix is a literal in a file 2.9
  already owns (DL-027).
</content>
