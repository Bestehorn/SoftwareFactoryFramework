# spec-review — tasks iteration 01 (issue #194)

Lane: tasks.md implementable and faithful to design.md (DL-018). tasks.md is under its cap and carries no line
number or figure. D1 to D8 each have an IMPL task (1.2: D3 to D7; 2.4: D1, D2; 2.5: D8). Each wave's tasks own
disjoint files and depend only on earlier waves (2.2 uses 1.1's cut functions and 1.2's text, both from wave 1). Every
TEST task names its red rows and its guards, and each red row fails on an assertion (`require` in `load_script`,
`run_main` catching argparse's `SystemExit`, the `NoCommitSequence` step records). Both wave commands name every
reader the grep finds of `prompts/setup-kiro.txt`, `src/payload/scripts/install_mode.py`, `docs/forLLMConsumption.md`
and `templates/README.md` in `test/` and `src/payload/test/`, apart from the two forge modules in C1. Every path in the
commands exists or is created by its wave. F.1 has all the steps the lane asks for.

### C1 — The wave 2 reader sentence leaves out the two forge modules that run the mode script
Severity: C
Location: tasks.md § Wave 2, the paragraph after the command
Defect: `test/forge/forge_no_commit_session.py` (`MODE_SCRIPT_PARTS`) and `test/forge_gitlab/forge_no_commit_session.py`
(`MODE_SCRIPT_PATH`) run `src/payload/scripts/install_mode.py set`. They are not in the first suite, yet the
paragraph says it "holds the readers" of that script. They run only in the `forge` and `forge-gitlab` jobs. D1 and D2
leave `set` as it is, and #172's tasks.md also left its forge modules to those jobs.
Material-because: none. This is a clarification. F.1 step 6 requires every job to succeed.
Proposed-edit: append "The two forge modules that run its `set` (`test/forge/forge_no_commit_session.py`,
`test/forge_gitlab/forge_no_commit_session.py`) run in the `forge` and `forge-gitlab` jobs, whose verdict F.1 step 6
reads."

### C2 — 1.1 leaves open whether it reuses or copies the text helpers
Severity: C
Location: tasks.md § Wave 1, task 1.1
Defect: "following `test/test_install_mode_texts.py` (its cuts, folding, sentence and negation reading)" fits two
readings: load the helpers or copy them. The precedent loads them: `test/test_git_hooks_texts.py` `_load_helpers`
loads `Cut`, `Section`, `_units`, `_names` and `_affirms` by path (`HELPERS_PATH`) under a `sys.modules` key of its
own. `test/test_install_mode_texts.py` imports only the standard library and pytest, so the chain of loads from 2.2
also works in the `installer-e2e` job.
Material-because: a copy duplicates the folding and negation logic in a second module (unmaintainable-by-rule
`design-principles.md`, rule 2: reuse before adding new abstractions).
Proposed-edit: replace the parenthesis with "(its `Cut`, `Section`, `_units`, `_names` and `_affirms`, loaded by path
under a `sys.modules` key of its own, as `test/test_git_hooks_texts.py` `_load_helpers` loads them)".

### C3 — F.1 step 8 writes the CI verdict to a path the phase does not use
Severity: C
Location: tasks.md § Final, F.1 step 8
Defect: `spec-phase-implement.md` § "Batch boundary" step 3 captures the run's verdict to
`evidence/regress/ci-<run id>-<sha>.txt`, and `spec-conductor.md` lays out `evidence/{red,green,regress,verify}/`.
F.1 names `evidence/ci-verdict.txt`, which neither of them lists.
Material-because: none. This is a clarification: the `spec-tdd-gate` reads `regress/` only during a declared outage
(`src/hooks/gate_tdd.py`).
Proposed-edit: "8. `evidence/REPORT.md`, with step 6's verdict in `evidence/regress/ci-<run id>-<sha>.txt`."

### C4 — F.1 step 7 leaves out the delta review pass that VERIFY runs for tier M
Severity: C
Location: tasks.md § Final, F.1 step 7
Defect: `spec-phase-implement.md` § VERIFY runs `adversarial-verifier` with the CI run id, "Then ONE delta-mode pass
of the review panel over the implemented diff (M/L)" before EVIDENCE_REPORT. F.1 step 7 names only the verifier.
Material-because: none. The step is a restatement of the phase, which the conductor follows either way.
Proposed-edit: "7. `adversarial-verifier` on the pushed head with the run id, then one delta-mode pass of the review
panel over the implemented diff (`spec-phase-implement.md` § VERIFY)."

### D1 — 2.2 attributes `run_bounded` to the wrong module
Severity: D
Location: tasks.md § Wave 2, task 2.2
Defect: `e2e_install_mode.py` does not define `run_bounded`. It calls `update_e2e.run_bounded` from
`src/payload/test/test_framework_update_check_e2e.py`, which it loads by path (`UPDATE_E2E_PATH`). design.md
§ Testing Strategy says the same ("the update check's end-to-end module loaded by path for `UpdateProject.identity`
and `run_bounded`").
Material-because: wording.
Proposed-edit: "following `e2e_install_mode.py` (`_load_by_path`, `FixtureGit`, `NoCommitSequence`, `LazyWorld`, and
the update check's end-to-end module loaded by path for `UpdateProject.identity` and `run_bounded`)".

### D2 — One line of 2.2 is wider than the rest of the file
Severity: D
Location: tasks.md § Wave 2, task 2.2, its "Red:" sentence
Defect: the line holding "writes (D2). Red: E2E-2, E2E-3 and E2E-4 ..." runs past the 120-column wrap that every
other prose line of tasks.md keeps.
Material-because: wording.
Proposed-edit: rewrap the line so that "Red:" starts a line within 120 columns, with no other change.

CLEAN
