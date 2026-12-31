# Combined review — issue-176 `change.md`, iteration 01 (tier S, all lenses)

### A1 — AC-5 turns two #179 pre-push rows red that the Tests keep unedited
Severity: A
Location: change.md § AC-5; § Tests (AC-5, UB-3)
Defect: `test/test_git_hooks.py` `test_no_commit_hooks_pass_their_standard_input_byte_for_byte[pre-push]` feeds every byte value and asserts exit 0 with those bytes chained; `test_a_failing_chained_hook_fails_the_hook_with_its_status[pre-push]` feeds `ref_lines` (local oid `LOCAL_OBJECT`, forty `1`s the clone lacks) and asserts exit 3 with the stub run twice. AC-5 requires exit 1 before the chained hook for both inputs, the Tests name no edit of either row, and the UB-3 line keeps "the #179 rows, unedited".
Material-because: regression — the wave cannot go green without editing #179 rows the spec does not authorise editing (`tests-must-not-fail.md`).
Proposed-edit: append to Tests § AC-5: "The pre-push cases of the #179 rows `test_no_commit_hooks_pass_their_standard_input_byte_for_byte` and `test_a_failing_chained_hook_fails_the_hook_with_its_status` feed pushed lines of commits the checkout holds (AC-5 replaces #179 AC-2.2's arbitrary pre-push input); their pre-commit cases are unedited."

### B1 — AC-3's added line contradicts four #179 one-line rows the spec does not name
Severity: B
Location: change.md § AC-3; § Tests (AC-3); § Tasks T-2, T-3
Defect: `src/payload/test/test_setup_hooks.py` `test_no_commit_setup_writes_the_absolute_value` and `test_no_commit_setup_run_again_keeps_the_chain_record` (one-element expected line lists), `test_no_commit_setup_mirrors_the_chained_hook_names` (`len(lines) == 1`), and `test/e2e_installer/e2e_no_commit_git_hooks.py` `test_setup_sets_the_absolute_value_and_writes_nothing_in_the_tree` (`one_line_failures`) assert the no-commit setup prints exactly one line; AC-3 adds a second, and `setup_hooks.command_lines` documents "one line and no note".
Material-because: regression — four existing rows go red, and the spec does not record that #179's one printed line changes.
Proposed-edit: append to Tests § AC-3: "The #179 rows that assert one printed line (`test_no_commit_setup_writes_the_absolute_value`, `test_no_commit_setup_run_again_keeps_the_chain_record`, `test_no_commit_setup_mirrors_the_chained_hook_names`, e2e `test_setup_sets_the_absolute_value_and_writes_nothing_in_the_tree`) expect the set line, then the `push.default` line."

### B2 — T-6's Rule 8 edit breaks `test_rule_8_keeps_its_text`, a file no task owns
Severity: B
Location: change.md § Files (`prompts/setup-claude.txt`); § Tasks T-6
Defect: `test/test_companion_texts.py` `test_rule_8_keeps_its_text` asserts Rule 8's whole folded section equals `RULE_8_TEXT`, which holds the Part 2.3 row, the Part 11 item 3 row and "the leak guard (#176)"; T-6 changes all three, and neither Files nor any task names that file.
Material-because: regression — CI's suite fails on T-6's edit, and the pinned text has no owner in the wave.
Proposed-edit: Files: add "`test/test_companion_texts.py`: `RULE_8_TEXT` restated to Rule 8's new text"; T-6: append "and `RULE_8_TEXT` in `test/test_companion_texts.py`".

### C1 — git's "absent" answers are not failed queries
Location: § AC-5; § Terms (carries, Held)
Defect: AC-5 refuses on any failed git query, but `git config --get core.ignorecase` exits 1 where the key is unset (git-scm git-config: "The default is false"; `git init` writes it only where it probes a case-insensitive file system), and an existence probe of a held path or a remote oid exits non-zero for "absent". Read literally, every push on Linux is refused.
Proposed-edit: AC-5: "… or IF a git query of the guard fails (an unset `core.ignorecase` is false; an absent object or path is an answer, not a failure), THEN …"

### C2 — "a push with no refspec fails" holds only where `push.default` decides
Location: § AC-3
Defect: git-scm git-push: a refspec or `--all`/`--mirror`/`--tags`, then `remote.<name>.push`, take precedence over `push.default`; a worktree-scope value outranks the local one.
Proposed-edit: "A `git push` with no refspec, where no `remote.<name>.push` or worktree-scope `push.default` applies, SHALL then fail."

### C3 — the pushed-line grammar is not stated
Location: § Terms (Pushed line); § AC-5
Defect: only Zero is defined. git-scm githooks: a local commit named "by something other than a name which could be expanded … will be supplied as it was originally given", so the local-ref field can hold spaces; "does not match its grammar" has no oracle, and the oid that reaches git's argument list is unbounded.
Proposed-edit: Terms: "An oid is 40 or 64 lowercase hex digits. The local oid, remote ref and remote oid are the last three space-separated fields; the local ref is the text before them."

### C4 — AC-1's remedy clause has no assertion
Location: § Tests (AC-1)
Proposed-edit: "Each asserts exit 1, the path, commit and ref, the remedy line, the remote ref unmoved, …"

### C5 — "through git" cannot hold for AC-5's rows
Location: § Tests (preamble, AC-5)
Defect: git never writes a malformed line or an oid the clone lacks; those rows start the hook directly, as #179's rows do with `World.run_fed`.
Proposed-edit: "Each hook row runs the real hook program through git; AC-5's malformed line and missing oid start it directly (`World.run_fed`)."

### C6 — `test/git_hook_stubs.py` is listed and owned by no task
Location: § Files; § Tasks
Defect: T-1's and T-3's modules both load it; the wave's disjoint-files rule (`parallel-by-default.md`) needs one owner.
Proposed-edit: T-1: "the guard rows in `test/test_git_hooks.py` and `test/git_hook_stubs.py`".

### C7 — the copied exclude grammar is held by constants, not by answers
Location: § Files (the templates)
Defect: the guard copies the behaviour of `install_mode.whole_lines` and `_named_path`; equal constants do not catch drift in the copied logic. The precedent for a copied rule is an agreement row (`test_both_chained_directory_rules_agree`, `test/test_framework_root_agreement.py`).
Proposed-edit: "… plus copies of `install_mode`'s exclude grammar, held to the answers of `whole_lines` and `_named_path` by a test."

### C8 — the Windows git-lookup invariant is tested on the commit path only
Location: § Tests (UB-3)
Defect: the guard adds git starts on the push path; `test_a_no_commit_hook_never_starts_a_git_from_the_work_trees_top` (#179 V-A1) runs a commit only, so a guard query started outside `git_argv` would run a `git.exe` at the work tree's top undetected.
Proposed-edit: add to Tests: "V-A1 for a push: with the stand-ins at the top, a guarded no-commit push runs none of them."

### C9 — Residual: framework bytecode under an unanchored line
Location: § Residuals
Defect: Rule 8 hides `scripts/__pycache__/` only through the unanchored `__pycache__/` line, which `_named_path` reads as no path, so a force-added framework `.pyc` alone passes the guard. Outside the ask's grammar (DL-002).
Proposed-edit: Residuals: "Files hidden only by an unanchored or glob line (`scripts/__pycache__/`) are not judged: a ledger row."

### D1 — DL-007's `_refuse_tracked` evidence
Location: decisions/decision-log.md DL-007
Defect: `install_mode._refuse_tracked` guards only the marker and `CLAUDE.local.md` writers, not `exclude`; DL-008 supersedes that part, so no spec edit is owed.
Proposed-edit: none in `change.md`; a later entry may correct the evidence.

Verdict: NOT-READY (1 A, 2 B)
