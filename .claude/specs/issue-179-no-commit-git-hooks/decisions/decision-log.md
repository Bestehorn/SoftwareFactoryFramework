# Decision Log

## DL-001 — 2026-12-31T13:20:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one hook set for the no-commit mode, branches of the setup step and the session-start repair, the setup prompt's rows, and one design choice (how a hook finds and runs the chained hook).
**Driver:** issue #179 body `Tier: M`; `proportionality.md` tier table (several components with a design choice).
**Alternatives considered:** S (refused: a new hook set and a design choice); L (refused: no new subsystem).
**Evidence:** `src/payload/scripts/setup_hooks.py` `enable` (returns `skipped` on a no-commit install), `prompts/setup-claude.txt` Rule 8 rows naming #179.
**Supersedes:** none
**Artifacts touched:** prompt.md, qa_log.md, prompts.md

## DL-002 — 2026-12-31T13:20:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The pre-push hook of a no-commit install runs the full checks (`scripts/run_checks.py`, whose no-commit inventory of #180 judges the target by its own configuration) and refuses the push when they fail, saying the verdict is a local run; AC-3 is read as the framework's profile, which the no-commit inventory applies to framework files only.
**Driver:** #166 decision 2 (2026-12-28, "Companion CI, local runs in stage 1"), recorded on #179; the issue's Ask "neither rewrite nor block the target's source on the framework's lint profile".
**Alternatives considered:** report the local run without refusing the push (refused: a verdict that gates nothing is no verdict, and the committed install's outage mode refuses a red push for the same reason).
**Evidence:** #166 comment of 2026-12-28T18:35:55Z; `src/payload/scripts/run_checks.py` module docstring "THE NO-COMMIT MODE"; `templates/githooks/pre-push` `PrePushHook.run_suite`.
**Supersedes:** none
**Artifacts touched:** none yet

## DL-003 — 2026-12-31T13:45:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The no-commit hooks live in `<git common directory>/framework-hooks/`, named by an absolute local `core.hooksPath`; the local config and the common directory are shared by every linked worktree of the clone.
**Driver:** AC-1 (absolute, outside the working tree), AC-5 (linked worktrees); issue open question "where the hook directory lives".
**Alternatives considered:** a hidden directory in the main checkout (refused: inside a working tree, against AC-1); the staging export (refused: temporary).
**Evidence:** research burst 2026-12-31, answer 4 (gitrepository-layout "hooks"; `path.c` `common_list`); `src/payload/scripts/install_mode.py` FILES (records in the common directory, the same for every worktree).
**Supersedes:** none
**Artifacts touched:** none yet

## DL-004 — 2026-12-31T13:45:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** One hook program: `templates/githooks/pre-commit` and `pre-push` gain a no-commit branch, taken when the install-mode record in the git common directory holds `"mode": "no-commit"`; the record grammar is a copy of `install_mode`'s constants that a test holds equal, as `setup_hooks.py` does.
**Driver:** #209 design C1 (one program, its stage from its name); `setup_hooks.py` module docstring (copied constants held equal by tests).
**Alternatives considered:** a second program for the no-commit mode (refused: two copies of the root, venv and output code); choosing the branch by the program's own directory (refused: the record is the one source of the mode).
**Evidence:** `templates/githooks/pre-commit` `GitHook.run`; `src/payload/scripts/setup_hooks.py` `recorded_mode`.
**Supersedes:** none
**Artifacts touched:** none yet

## DL-005 — 2026-12-31T13:45:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The chained hook is `<dir>/<hook name>`, `<dir>` the directory the `core.hooksPath` value replaced by the setup step named (a relative value resolved against the work tree's top, where git runs hooks), else `<git common directory>/hooks`; the replaced value is recorded in the common directory when the setup step or the session-start repair writes. It is spawned directly with the hook's arguments, environment and working directory, its standard input passed through; an absent hook, or on POSIX a non-executable one, chains nothing, as git; on Windows the `#!` line names the interpreter, as Git for Windows `parse_interpreter` reads it.
**Driver:** AC-2; issue work item "how the chained hooks are found".
**Alternatives considered:** `git hook run` with `-c core.hooksPath=` (refused: Git 2.36 for the command and 2.40 for `--to-stdin`, above the 2.27 floor; from 2.54 it runs configured hooks a second time).
**Evidence:** research burst 2026-12-31, answers 1 to 4 (`builtin/hook.c` v2.36.0/v2.40.0, git-for-windows `compat/mingw.c` `parse_interpreter`, pre-commit `hook_impl.py` `_run_legacy`, githooks DESCRIPTION).
**Supersedes:** none
**Artifacts touched:** none yet

## DL-006 — 2026-12-31T13:45:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The no-commit pre-commit hook runs the chained hook only: no lint, format, security or secret scan of its own. The secret scan runs at the push, in the full checks, where #180's no-commit `detect-secrets` scans against a copy of the target's baseline or passes with a note where the target has none.
**Driver:** AC-3, AC-4; issue open question 1 (the secret scan); a leak becomes irreversible at the push, which DL-002's checks gate.
**Alternatives considered:** a commit-time scan with a baseline outside the tree (refused: a second baseline nobody audits, and AC-4's failure mode).
**Evidence:** `src/payload/scripts/run_checks.py` `NoCommitCommands.detect_secrets` (the note where the target configures no scan); `prompts/setup-claude.txt` Part 2.2 "What runs where".
**Supersedes:** none
**Artifacts touched:** none yet

## DL-007 — 2026-12-31T13:45:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The session-start repair (`setup_hooks.py --session-start`) judges a no-commit install too: an effective value that is not the framework's hook directory (husky's `prepare` rewrites it) is replaced by it and recorded as the chained value; pre-commit's refusal of `pre-commit install` while `core.hooksPath` is set is reported in the setup prompt, not repaired.
**Driver:** issue open question 2 (husky, pre-commit); AC-2.
**Alternatives considered:** report husky's overwrite only (refused: the framework hooks would stay off until someone acts).
**Evidence:** research burst 2026-12-31, answer 5 (husky `index.js` writes a local `core.hooksPath .husky/_`; pre-commit `install_uninstall.py` "Cowardly refusing to install hooks with `core.hooksPath` set.").
**Supersedes:** none
**Artifacts touched:** none yet

## DL-008 — 2026-12-31T13:45:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** In the no-commit mode the CI-outage marker is not read (the full checks run on every push) and `memory-reconcile` does not run (there is no framework `.pre-commit-config.yaml`); the ledger and lessons still roll at write time through `memory_compile.py`.
**Driver:** issue open question 3; DL-002.
**Alternatives considered:** keep the outage path (refused: it would only repeat what DL-002 already runs).
**Evidence:** `templates/githooks/pre-push` `PrePushHook.check`; `templates/pre-commit-config.yaml.template` `memory-reconcile`; `issue-filing-discipline.md` "the tool rolls the oldest rows ... at write time".
**Supersedes:** none
**Artifacts touched:** none yet

## DL-009 — 2026-12-31T13:45:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The setup step's command line places the no-commit hooks from a directory it is given (`--hook-source DIR`, a release export's `templates/githooks`) and refuses a no-commit install without it; the installer's in-process `enable` passes no source and keeps today's skip, the no-commit update being #183's.
**Driver:** AC-1; `setup_hooks.py` runs from the staging export before anything is installed (its docstring); #183 owns the no-commit update.
**Alternatives considered:** derive the source from the script's own location (refused: the installed `scripts/setup_hooks.py` has no `templates/` beside it); install a fourth hidden copy of the hook program (refused: one more copy to keep in step).
**Evidence:** `src/payload/scripts/setup_hooks.py` module docstring and `enable`; `framework_installer/commands.py` (`setup_hooks.enable(root=root, git=ProjectGit(root=root))`).
**Supersedes:** none
**Artifacts touched:** none yet

## DL-010 — 2026-12-31T14:45:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept the author's choices: the chain record `<common>/framework-hooks-chain.json` (`{"scope", "value"}`, null for no value, written by `os.replace`); the write order copy, record, config value; the hooks copied again on every command-line run; no notes on a no-commit install; `--hook-source` unread on the committed install.
**Driver:** DL-005, DL-009; author's report on design.md (choices the log did not cover).
**Alternatives considered:** the record inside the hook directory (refused: the common directory already holds the framework's records).
**Evidence:** `design.md` (the setup step's component and its error handling).
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-011 — 2026-12-31T14:45:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The Part 12.1 `gate_git_hooks.py` bullet loses "a no-commit install is skipped" (AC-7.4), the Part 11 row of Rule 8 splits into a "shipped command" row (items 3, 5a) and a "skipped: #172" row (5b, 14), and #209's UB-10 pin of "Part 2.3 skipped: #179" is superseded; the signal case of AC-2.3 is dropped.
**Driver:** `test_every_row_of_rule_8_takes_one_branch` (one branch per cell); the bullet describes the gate, which now judges no-commit installs; a signal status differs on Windows.
**Alternatives considered:** keep the bullet under Rule 8's "no Part's own text changes" (refused: it would state false behaviour).
**Evidence:** author's report on design.md; `prompts/setup-claude.txt` Part 12.1 `gate_git_hooks.py` bullet.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-012 — 2026-12-31T16:10:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The framework hook directory holds, besides `pre-commit` and `pre-push`, a copy of the program under each githooks name the chained directory holds as a file; under such a name the no-commit program only chains. The setup step and the session-start repair (from the framework's own `pre-commit` copy) add the missing copies.
**Driver:** security B2 of iteration 01 (a target's `commit-msg` stops running); the issue's Ask "They call the target's own hooks". This meets the ask rather than widening it: with only two names the design dropped the target's other hooks.
**Alternatives considered:** state the loss in Rule 8 and the Residuals (refused: commitlint on husky's `commit-msg` would stop silently); copy under every githooks name (refused: a Python start on every ref update and index write).
**Evidence:** `review/security/iteration-01.md` B2; husky `index.js` (14 hook stubs in `.husky/_`), research burst answer 5.
**Supersedes:** none
**Artifacts touched:** review/review-latest.md

## DL-013 — 2026-12-31T16:10:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The full checks of the no-commit pre-push are `run_checks.py --group lint --group types --group security`, then `run_tests.py` with no argument; `run_checks.py` is not changed.
**Driver:** devops B1 of iteration 01: the `tests` group runs `run_tests.py --workers auto` and an unslotted hook suite on a developer's host, against `ci-owns-the-test-suite.md`.
**Alternatives considered:** change the no-commit inventory's test rows (refused: UB-6, and #180's ledger row "run_checks tests workers" owns it).
**Evidence:** `review/devops/iteration-01.md` B1; `src/payload/scripts/run_checks.py` `pytest_argv`.
**Supersedes:** DL-002 (the command; the refusal on red and the local-run wording stand)
**Artifacts touched:** review/review-latest.md

## DL-014 — 2026-12-31T16:10:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The setup step and the session-start repair refuse, before any write, an effective `core.hooksPath` of `worktree` scope, which a local value cannot outrank; the write order stays copies, chain record, local value, read-back.
**Driver:** spec-review B1 of iteration 01 (the shared record overwritten by a value that then wins); test-architect B3 (the order).
**Alternatives considered:** write the record after the read-back (refused: a failed record write would leave the hooks on, chaining the default directory instead of the replaced one).
**Evidence:** `review/spec-review/iteration-01.md` B1; git-scm git-config FILES (the worktree scope is read last).
**Supersedes:** none
**Artifacts touched:** review/review-latest.md

## DL-015 — 2026-12-31T16:50:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept the author's revision choices: the setup and repair lines name the mirror copies they add (`; also chains <names>`); both full-check commands always run and pass only when both exit 0 (no fail-fast); a mirror name in a committed install keeps today's `HookNameError`; the setup step reads the chain record for the mirror names, a malformed record exiting 1 naming it.
**Driver:** author's report on the iteration-01 revision (points 1 to 4); DL-012, DL-013; `ci-owns-the-test-suite.md` (every failure in one run).
**Alternatives considered:** a silent mirror sync (refused: a write the session cannot see); skip `run_tests.py` after a red `run_checks.py` (refused: fail-fast).
**Evidence:** `design.md` C3, C4, C5 after the revision.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-016 — 2026-12-31T17:40:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The up-front refusal of a `worktree`-scope value raises a new `WorktreeValueError` under `SetupHooksError`, which prints its message as is; `NotEffectiveError` stays the read-back failure.
**Driver:** standards B1 and spec-review C1 of iteration 02 (the line would print "outranks" twice).
**Alternatives considered:** a flag on `NotEffectiveError` that drops the suffix (refused: one class, two meanings).
**Evidence:** `review/standards/iteration-02.md` B1; `setup_hooks.py` `NotEffectiveError.stderr_line`.
**Supersedes:** none
**Artifacts touched:** review/review-latest.md

## DL-017 — 2026-12-31T17:40:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** An empty recorded value chains nothing; a `command`-scope effective value at setup or repair is a Residual and a findings-ledger row, not a widened refusal.
**Driver:** security C1 and C2 of iteration 02; `proportionality.md` scope freeze (AC-1.8, AC-5.5 name the `worktree` scope only).
**Alternatives considered:** chain `/<name>` as git does (refused: on Windows `/` is not git's root); refuse `command` too (refused: new scope).
**Evidence:** `review/security/iteration-02.md` C1 (`git -c core.hooksPath= rev-parse --git-path hooks/pre-commit` printed `/pre-commit`), C2.
**Supersedes:** none
**Artifacts touched:** review/review-latest.md, docs/findings-ledger.md

## DL-018 — 2026-12-31T18:30:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Iteration 04, the last design iteration of tier M, is reviewed by the test-architect and spec-review lanes only; AC-5.6's ordering clause is removed rather than given a Linux-only symlink row.
**Driver:** iteration 03: four lanes CLEAN and the one B is test rows only (`review/review-latest.md`); `proportionality.md` (cap 4); test-architect iteration-03 note on AC-5.6 (`shutil.copy` copies into a directory, so no portable row fails on the order).
**Alternatives considered:** the full panel again (refused: the delta touches no lane's concern but these two); a symlink row (refused: Linux-only for an order C5 still states).
**Evidence:** `review/test-architect/iteration-03.md` B1 and its AC-5.6 note; the four CLEAN lane files of iteration 03.
**Supersedes:** none
**Artifacts touched:** review/review-latest.md

## DL-019 — 2026-12-31T19:00:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The design is approved at iteration 04 (A+B 0, TEST-READY); its two non-gating items (test-architect C1, spec-review D1) are carried into the TASKS pass.
**Driver:** `proportionality.md` tier M readiness gate; iteration-04 verdicts.
**Alternatives considered:** none
**Evidence:** `review/test-architect/iteration-04.md`, `review/spec-review/iteration-04.md`.
**Supersedes:** none
**Artifacts touched:** review/review-latest.md

## DL-020 — 2026-12-31T19:55:00Z — issue-work-orchestrator — phase:TASKS

**Decision:** The tasks-01 findings are applied by the conductor in `tasks.md`; the confirming tasks-02 pass (test-architect only, on T-8) runs alongside wave 1, whose tasks it does not touch.
**Driver:** tasks-01: one B, in T-8 (wave 2), with the lane's proposed edit applied verbatim; `parallel-by-default.md`.
**Alternatives considered:** block wave 1 on tasks-02 (refused: no wave-1 task depends on T-8).
**Evidence:** `review/test-architect/tasks-01.md` B1; `tasks.md` T-8.
**Supersedes:** none
**Artifacts touched:** tasks.md, review/review-latest.md

## DL-021 — 2026-12-31T20:20:00Z — issue-work-orchestrator — phase:TASKS

**Decision:** The tasks are approved as reviewed at tasks iteration 02 (the cap): its one B (T-8's by-path load of `MALFORMED_RECORDS` needs a `sys.modules` entry) is fixed with the lane's proposed edit, verbatim, and T-2's implementer was told to keep `MALFORMED_RECORDS` unchanged (its C1).
**Driver:** `proportionality.md` (tier M: 2 tasks iterations); `review/test-architect/tasks-02.md` B1 (`AttributeError: 'NoneType' object has no attribute '__dict__'` without the entry).
**Alternatives considered:** copy the cases into `test/test_git_hooks.py` (refused: two copies to keep equal).
**Evidence:** `review/test-architect/tasks-02.md` B1, C1; `tasks.md` T-8.
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-022 — 2026-12-31T22:10:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Accept T-5's two deviations from C4/C5: `_enable_no_commit` creates `<common>/framework-hooks` before it tests whether the effective value resolves to it (after both refusals), and the repair's mirror copies use `shutil.copyfile` plus `shutil.copymode` instead of `shutil.copy`.
**Driver:** T-5 report: in C4's order `resolves` is False for a deleted directory, so a re-run would record the framework directory as the replaced value (breaks AC-1.5); `shutil.copy` copies INTO a directory at the target name.
**Alternatives considered:** keep C4's order (refused: loses the target's chained value).
**Evidence:** `src/payload/scripts/setup_hooks.py` `_enable_no_commit`, `_repair_no_commit`; `evidence/green/wave-1.txt` (167 passed).
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/setup_hooks.py

## DL-023 — 2026-12-31T23:55:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The rebase onto f4adca0 (#174) keeps both sides of the map's `install_mode.py` bullet (both e2e modules and all four designs named), and #174's `RULE_8_TEXT` pin in `test/test_companion_texts.py` is updated to the merged Rule 8, whose #179 rows design C7 replaces.
**Driver:** the rebase conflict in `docs/forLLMConsumption.md`; `test_rule_8_keeps_its_text` failing on the merged Rule 8 (1 failed, 370 passed); precedent 1bf09d6 (#174 re-pinned Rule 8 after #209).
**Alternatives considered:** none (taking either side wholesale would drop facts).
**Evidence:** code-merge-reviewer report; commit 497717a; affected runs 371, 114, 471, 186 and 19 passed.
**Supersedes:** none
**Artifacts touched:** docs/forLLMConsumption.md, test/test_companion_texts.py

## DL-024 — 2026-12-31T17:34:15Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Verify-01 rework 1 fixes security A1 (git by its PATH-only absolute path on Windows), devops B1 (full checks without git's repository variables), best-practice B1 (MSYS2 `sh.exe` command line by `quote_arg_msys2`), standards B2, B3 and the D. The design is restated for the first three; no AC changes.
**Driver:** review/security/verify-01.md#V-A1, review/devops/verify-01.md#B1, review/best-practice/verify-01.md#B1 (each reproduced on this host); review/standards/verify-01.md#B2, #B3.
**Alternatives considered:** residuals for the three (refused: each breaks an AC the change claims — AC-2.1/2.5, AC-6.1 — or opens a path git itself never runs).
**Evidence:** the four verify-01 lane files; CI run 53005669874 success 10/10 on 2bcea0b.
**Supersedes:** none
**Artifacts touched:** design.md, templates/githooks/pre-commit, templates/githooks/pre-push, test/test_git_hooks.py, test/git_hook_stubs.py, src/hooks/tests/test_bypass_spellings.py, src/payload/scripts/setup_hooks.py

## DL-025 — 2026-12-31T17:34:15Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Downgrade standards B1 (subjects of 9809f48 and 45ceade over 72 characters) to the existing ledger row; the pushed branch is not rewritten. Security V-C1, V-C2 and devops C1 go to the findings ledger; devops C2 and the test-architect C need no change.
**Driver:** review/standards/verify-01.md#B1: the fix is a pushed-history rewrite (force-push, continuous-work.md Exception 1) for a defect no gate checks; precedent #209 DL-026.
**Alternatives considered:** recut the series onto a new branch and a new PR (refused: loses PR 221's CI and review record for a cosmetic defect).
**Evidence:** review/standards/verify-01.md#B1; docs/findings-ledger.md row "commit subject cap"; review/security/verify-01.md#V-C1, #V-C2; review/devops/verify-01.md#C1, #C2.
**Supersedes:** none
**Artifacts touched:** docs/findings-ledger.md

## DL-026 — 2026-12-31T18:45:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Accept the verifier's REFUTED V1 (proof cycle 1 of 3): rework 1 adds the AC-1.5 deleted-directory row, killed-mutant W1-M25 as its red, and restates design C4 steps 3.3/3.4 and C5 step 3.3 to the order and copy calls DL-022 accepted.
**Driver:** review/adversarial-verifier/verify-iteration-01.md#V1 (W1-M25 survives 199 + 2 + 6 rows; the probe shows the record rewritten to the framework directory).
**Alternatives considered:** none (a surviving mutant on a reachable AC path is a test gap).
**Evidence:** evidence/verify/mutant-wave-1.txt; CI run 53005669874 success.
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_setup_hooks.py, design.md

## DL-027 — 2026-12-31T19:45:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Verify-02 rework 2 (proof cycle 2 of 3) adds the tab, line feed and carriage return quoting rows (V2), starts every non-MSYS2 Windows chain with git's `quote_arg_msvc` command line (best-practice verify-02 B1, which corrects its own verify-01 claim that the list form matched), and fixes standards verify-02 B1. The design is restated; three C residuals go to the ledger.
**Driver:** review/adversarial-verifier/verify-iteration-02.md#V2 (R2-Q3 survives 12 rows); review/best-practice/verify-02.md#B1 (a `#!/bin/bash` hook on an O'Brien path exits 127 from the program, 0 from git); review/standards/verify-02.md#B1.
**Alternatives considered:** list form for non-MSYS2 interpreters plus a residual (refused: breaks AC-2.1/AC-2.5 for every MSYS2 program but sh).
**Evidence:** CI run 53021998196 success 10/10 on 9f54de8; the three verify-02 lane files; devops and security verify-02 CLEAN.
**Supersedes:** DL-024 (its "list form for every other interpreter" part)
**Artifacts touched:** design.md, templates/githooks/pre-commit, templates/githooks/pre-push, test/test_git_hooks.py, test/git_hook_stubs.py, docs/findings-ledger.md

## DL-028 — 2026-12-31T20:50:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The proof gate passes at cycle 3: the verifier's VERIFIED, with surviving mutant R3-G1 (VT and FF in the whitespace set) as a ledger row; the standards D wording notes are not applied. T-14 is ticked on run 53028034269, and PR 221 merges once the report head's CI is green.
**Driver:** review/adversarial-verifier/verify-iteration-03.md (19 of 20 killed; R3-G1 delivers the same arguments); review/best-practice/verify-03.md and review/standards/verify-03.md CLEAN.
**Alternatives considered:** a fourth rework for R3-G1 (refused: no AC-visible difference, and the cap is three cycles).
**Evidence:** evidence/verify/rework-2-mutants.txt; evidence/regress/ci-53028034269-cf65a6f.txt.
**Supersedes:** none
**Artifacts touched:** tasks.md, evidence/REPORT.md, docs/findings-ledger.md
