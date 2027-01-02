# Decision Log

## DL-001 — 2027-01-01T10:57:50Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: requirements, design and tasks under the M caps, the full review panel, wave-parallel implementation.
**Driver:** #229's ask spans the tracked hooks, the setup script, the session-start gate and the installer end-to-end check, with one open design choice (how a selected command reaches a tracked hook).
**Alternatives considered:** S — rejected, the ask holds a design choice and more than one component.
**Evidence:** #229 body, "Tier: M" and "Open questions"; #209 comment 8278858220 (A1, A2).
**Artifacts touched:** prompts.md, decisions/decision-log.md

## DL-002 — 2027-01-01T11:10:30Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** The selection and the record cover both install modes; the no-commit framework hooks read the same record.
**Driver:** #229 title "Start the git hooks with the host's Python"; A4 "209 first, 179 reuses"; the no-commit hooks are copies of the same program (UB-3), so a committed-only scope leaves a python3-only no-commit host failing.
**Alternatives considered:** committed installs only, the no-commit hooks a ledger row — rejected, it splits one program's start in two.
**Evidence:** `templates/githooks/pre-commit` module docstring ("are this one program"); `setup_hooks._enable_no_commit`, `_repair_no_commit`.
**Artifacts touched:** requirements.md (Glossary "The git hooks", AC-1.1, AC-2.1, AC-3.2, AC-3.3, UB-4, Residuals)

## DL-003 — 2027-01-01T11:10:30Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** Open question 1 settled: both hook files keep one program whose first two lines are a fixed `#!/bin/sh` line and a line that is a shell `exec` of the recorded interpreter and a Python string; the record is per clone, outside tracked files. This supersedes #209 AC-3.4's fixed `#!/usr/bin/env` first line and its "no template starts a shell" pin.
**Driver:** AC-2.1 with UB-1 (`.githooks` stays the hooks path) on Git below 2.54 (this host `git version 2.53.0.windows.2`): Git for Windows `parse_interpreter` keeps only a command name from a `#!` line, so no first line can name a per-host interpreter; only a fixed shell line can.
**Alternatives considered:** Git 2.54 `hook.<name>.command` — runs in addition to the hooks-path hook and is not read below 2.54; untracked host-specific copies — breaks UB-1 and still names only a command on Windows; a separate sh starter file — breaks UB-4.
**Evidence:** research answer of 2027-01-01 (git-scm git-hook 2.54.0 "the default <hook-name> from the hookdir is run last"; RelNotes 2.54.0; git-for-windows `compat/mingw.c` `parse_interpreter`; pre-commit `resources/hook-tmpl` `#!/bin/sh` + `exec "$INSTALL_PYTHON"`); #229 work item "Settle open question 1 in the spec".
**Artifacts touched:** requirements.md (UB-4)

## DL-004 — 2027-01-01T11:40:00Z — spec-author — phase:DESIGN

**Decision:** The record is the local config key `framework.gitHookCommand` holding the candidate's NAME, read by the header with one `git config --local --get`; with no record the header starts `python`.
**Driver:** AC-2.1, AC-3.2; every worktree reads `<common>/config`; a common-dir file would be opened by the MSYS2 shell through a Windows path.
**Alternatives considered:** a one-line file in the git common directory; the absolute path the candidate resolved to (quoting, a moved interpreter).
**Evidence:** design.md § Data; git-scm git-worktree "CONFIGURATION FILE".
**Artifacts touched:** design.md

## DL-005 — 2027-01-01T11:40:00Z — spec-author — phase:DESIGN

**Decision:** A config write is verified by comparing `git config --local --list -z` before and after (less the written key) and a damaging write is restored from a per-write copy through `config.lock` taken with `O_EXCL`, then renamed; the copy is removed after an undamaged write.
**Driver:** AC-4.1, AC-4.2; git's own lock protocol (`lockfile.h`) so a concurrent git writer is not overwritten.
**Alternatives considered:** a plain `shutil.copyfile` restore as ccet does — ignores git's lock.
**Evidence:** design.md § Data, § Error handling; ccet `set_hooks_path_safely`.
**Artifacts touched:** design.md

## DL-006 — 2027-01-01T11:40:00Z — spec-author — phase:DESIGN

**Decision:** The gate's interpreter warning (`GIT_HOOK_INTERPRETER`, `_interpreter_line`, `INTERPRETER_LINE`) is removed; the setup child's selection lines are the one voice. No `MSYS2_ARG_CONV_EXCL` is set: every program the hook starts would inherit it (UB-3); the conversion residual is routed to the ledger.
**Driver:** AC-3.2, AC-3.3, UB-3; today's `#!/usr/bin/env python` already starts Python through the MSYS2 `env.exe`, so the conversion is not new.
**Alternatives considered:** keep the gate's warning beside the child's line — two answers to one question.
**Evidence:** design.md C3, § Residuals; git-for-windows `compat/mingw.c` `parse_interpreter`.
**Artifacts touched:** design.md

## DL-007 — 2027-01-01T11:55:00Z — issue-work-orchestrator — phase:DESIGN-REVIEW

**Decision:** Design review 01: 12 A/B findings → 7 root causes, all accepted as restatements; AC-3.2/AC-3.3 narrowed to "its hooks-path part does not fail" (what the design already does); three C findings routed to § Residuals; best-practice C1 not acted on.
**Driver:** review/review-latest.md R1–R7; spec-review C1; best-practice C1 (the replacement subcommands need Git 2.46).
**Alternatives considered:** re-select the command after a failed hooks-path repair — a second failure line where the first already names the setup command.
**Evidence:** review/review-latest.md; review/spec-review/iteration-01.md#C1.
**Artifacts touched:** review/review-latest.md

## DL-008 — 2027-01-01T11:55:00Z — issue-work-orchestrator — phase:DESIGN-REVIEW

**Decision:** Only an exit-0 write can be damaging: a refused write (or a runner that raises) removes its copy and fails with today's error; the restore writes through an `O_BINARY` lock given the config file's mode, and failure texts mask a key's subsection.
**Driver:** review R5 (a restore after a refusal reverts the lock holder's change), R2, R3, R4.
**Alternatives considered:** restore after every non-zero exit — data loss under a concurrent writer.
**Evidence:** review/spec-review/iteration-01.md#B1; review/security/iteration-01.md#S-A1, #S-B1, #S-B2.
**Supersedes:** DL-005 (its restore-after-any-failure and lock-creation parts)
**Artifacts touched:** requirements.md Glossary, design.md C3

## DL-009 — 2027-01-01T12:00:36Z — spec-author — phase:DESIGN-REVIEW

**Decision:** Applying R2, R3, R5 and security C2/C3, `_restore` drops its writes-nothing case, a raising runner counts as a non-zero exit at every git call of `_write_config`, and the lock's `chmod` is `_restore` step 2, with `mode` passed in.
**Driver:** R5 (no exit-0 damaging write leaves the copy's bytes); S-C2 (the restated "left unnamed only where the process is killed" clause); S-C3 (step 4 removes the lock after a failed step 2 or 3).
**Alternatives considered:** keep the writes-nothing case — dead after R5; judge only a raising write — a raising listing would leave the copy unnamed.
**Evidence:** review/spec-review/iteration-01.md#B1; review/security/iteration-01.md#S-C2, #S-C3; design.md C3.
**Artifacts touched:** design.md C3

## DL-010 — 2027-01-01T12:35:00Z — issue-work-orchestrator — phase:DESIGN-REVIEW

**Decision:** Design review 02: one B (the path-lookup agreement row) and the C/D restatements accepted; a read-only lock is made `0o600` before its removal (security S2-C1), not left unchanged on Windows; iteration 03 is a test-architect delta only.
**Driver:** review/review-latest.md R8; five lanes READY with no open A/B; best-practice's no-chmod option would drop a read-only flag on restore.
**Alternatives considered:** a full six-lane iteration 03 — re-reviews wording the READY lanes already passed.
**Evidence:** review/<lane>/iteration-02.md verdict lines; review/security/iteration-02.md#S2-C1.
**Artifacts touched:** review/review-latest.md

## DL-011 — 2027-01-01T12:18:22Z — issue-work-orchestrator — phase:DESIGN-REVIEW

**Decision:** The design is approved after iteration 03 (every lane READY, 0 A/B); test-architect iteration-03 C1 and C2 are applied as two test-row restatements (the restored mode from `0o640`; a failed `_replace` leaves no lock). Timestamps of DL-007, DL-008 and DL-010 ran ahead of the clock; this entry's is from `date -u`.
**Driver:** review/test-architect/iteration-03.md verdict READY; iteration-02 lanes READY.
**Alternatives considered:** leave the two C findings to the tasks review — the rows they restate are written in wave 1.
**Evidence:** review/<lane>/iteration-02.md, review/test-architect/iteration-03.md.
**Artifacts touched:** design.md § Testing Strategy AC-4.2

## DL-012 — 2027-01-01T12:30:49Z — spec-author — phase:TASKS

**Decision:** Three waves: the guarded write (C3); selection, record and forms (C2, C4); then header and gate together (C1, C5) with the end-to-end module and the texts (C6).
**Driver:** `setup_hooks.py` carries C2–C4 and has one owner per wave; the header pin reads `setup_hooks.RECORD_KEY`; removing `GIT_HOOK_INTERPRETER` (C5) breaks `test_git_hooks.py` `hook_interpreter` and `e2e_git_hooks.py` `write_isolation`, whose restatements need the header; AC-5.1 is red only before C1.
**Alternatives considered:** two waves with C2–C4 in one IMPL task — three behaviours in one implementer call; C5 in wave 2 — its pins' replacements need the header.
**Evidence:** design.md C1–C5 and § Testing Strategy "Pins this change restates or removes"; `test/test_git_hooks.py` `hook_interpreter`; `test/e2e_installer/e2e_git_hooks.py` `write_isolation`.
**Artifacts touched:** tasks.md

## DL-013 — 2027-01-01T12:53:15Z — issue-work-orchestrator — phase:TASKS-REVIEW

**Decision:** Tasks review 01: spec-review READY, test-architect 1 B; B1 accepted (3.3's gate row runs with a `hook_interpreter` fake that finds no `python`, so a gate that still judges an interpreter goes red) with every C of both lanes as restatements; iteration 02, the last, is test-architect alone.
**Driver:** review/test-architect/tasks-iteration-01.md#B1 (AC-3.4: with `patch_which` gone the real `python` resolves on every CI leg, so no wave 3 row fails).
**Alternatives considered:** keep a `patch_which` row — the design's C5 removes the lookup it patches.
**Evidence:** review/spec-review/tasks-iteration-01.md (Verdict: READY, C1–C5); review/test-architect/tasks-iteration-01.md (C1–C4).
**Supersedes:** none
**Artifacts touched:** tasks.md (by the author)

## DL-014 — 2027-01-01T12:58:15Z — spec-author — phase:TASKS-REVIEW

**Decision:** The gate module defines its own `host_command()` (2.3, used by 3.3) on `setup_hooks.select_command`, `test_setup_hooks.py` its own (2.1); the wave commands' sentences are restated to their globs, the globs unchanged.
**Driver:** review/spec-review/tasks-iteration-01.md#C3 and #C1.
**Alternatives considered:** 2.3 and 3.3 import `test_setup_hooks.py`'s helper — the installed `.claude/hooks/tests/` has no `test_setup_hooks.py`, and 2.3 would depend on 2.1 inside wave 2; widen the globs — adds modules that change neither red nor green (spec-review C1 evidence).
**Evidence:** `src/payload/scripts/framework_installer/layout.json` (`src/hooks/` installs to `.claude/hooks/` and `.kiro/hooks-bin/`; no `src/payload/test/test_setup_hooks.py` entry); `src/hooks/tests/test_gate_git_hooks.py` module docstring and `SETUP_SOURCES`.
**Artifacts touched:** tasks.md

## DL-015 — 2027-01-01T13:06:22Z — issue-work-orchestrator — phase:TASKS-REVIEW

**Decision:** Tasks review 02 (test-architect, the last): READY; its C1 (AC-3.4 traced to 3.3 and 3.6) applied by the orchestrator, and tasks.md is approved for wave 1.
**Driver:** review/test-architect/tasks-iteration-02.md (0 A, 0 B, C1; 19 of 19 criteria covered).
**Alternatives considered:** none.
**Evidence:** review/test-architect/tasks-iteration-02.md; tasks.md § Wave 3 (3.3, 3.6) and § Coverage.
**Supersedes:** none
**Artifacts touched:** tasks.md; review/review-latest.md

## DL-016 — 2027-01-01T15:41:22Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** `select_command` returns the winning `HOOK_COMMANDS` member (a string), and its `known` defaults to no probes; task 3.3's row removes the record key in its own clone rather than `World.project()` gaining an opt-out.
**Driver:** TEST 2.3's report: C2 lists `select_command(*, search_path, known)`, C4's `enable` calls it with `search_path` alone, and the return type was read two ways.
**Alternatives considered:** return the `Probe` (P2 says "returns the first member"); a required `known` (breaks C4's call).
**Evidence:** design.md C2 `select_command`, § Correctness Properties P2, C4 `enable`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-017 — 2027-01-01T16:05:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** `NoHookCommandError`'s message itself joins every candidate's `<name>: <did>` (`MESSAGE_NO_COMMAND`), its `details` holding the same lines, so `install`'s reasons carry them after `naming_written` wraps the error.
**Driver:** TEST 2.2's report: `framework_installer/commands.py` `naming_written` turns an error raised after a write into a `WriteError` whose details are the written paths, so per-candidate details alone never reach `install`'s reasons (AC-3.1).
**Alternatives considered:** change `naming_written` to keep the inner details (outside design § Files).
**Evidence:** `src/payload/scripts/framework_installer/commands.py` `naming_written`; design.md § Error handling for the selection.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-018 — 2027-01-01T18:02:51Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** `PROBE_TIMEOUT_SECONDS` is 5. Two candidates probe in at most 10 s, which stays within the gate's `SETUP_TIMEOUT_SECONDS` of 15 and leaves room for the git calls. `run_probe` and `LocalGit.run` share one `run_child` call site, so the probe adds no `nosec`.
**Driver:** IMPL 2.6's report (the design fixes no value); `test_the_setup_childs_probes_fit_within_its_bound` (task 2.3).
**Alternatives considered:** 7 s (two probes, 14 s, leave no room for the git calls within the 15 s bound); a probe call site of its own (a second B603 suppression).
**Evidence:** `src/payload/scripts/setup_hooks.py` `PROBE_TIMEOUT_SECONDS`, `run_child`; `src/hooks/gate_git_hooks.py` `SETUP_TIMEOUT_SECONDS`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-019 — 2027-01-01T18:31:56Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** On Windows `python3_only_path` also carries the directory of the git installation's `sh.exe` (its `usr/bin`, found by walking up from the git `shutil.which` finds, refused when it holds a `python` or `python3`); design C1 and "The PATH with one working candidate" restated, task 3.4's Files name `test/git_hook_stubs.py`.
**Driver:** TEST 3.1 and 3.4 reports: on the design's PATH the `mingw64/bin` git cannot spawn a `#!/bin/sh` hook ("cannot spawn …: No such file or directory") and fetch/push exit 3221225477.
**Alternatives considered:** use `cmd/git.exe`, whose wrapper adds `usr/bin` itself (ties the fixture to one Git for Windows layout the tests do not control).
**Evidence:** `test/git_hook_stubs.py` `python3_only_path`; `C:\Program Files\Git\usr\bin\sh.exe` present, no `python*` in that directory; design.md C1.
**Supersedes:** none
**Artifacts touched:** design.md, tasks.md, decisions/decision-log.md

## DL-020 — 2027-01-02T02:18:16Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Proof cycle 1 rejected on coverage only; six unit rows are added for the § Error handling failures no test ran (copy aside, listing, raising runner, no key, restore failures, record read), the code unchanged, and design § Testing Strategy names them.
**Driver:** verifier REFUTED R1 (AC-4.1), R2 (AC-4.2), R3 (AC-3.2); all 14 mutants were caught.
**Alternatives considered:** accept the gap as a residual (the failures are stated behaviour of § Error handling, so an untested one is a missing test, not out of scope).
**Evidence:** evidence/verify/verifier-report.md § 5; `src/payload/scripts/setup_hooks.py` `_copy_aside`, `_listed`, `_answer`, `_written_key`, `_take_lock`, `_drop_lock`, `_restore`, `read_record`.
**Supersedes:** none
**Artifacts touched:** design.md § Testing Strategy, decisions/decision-log.md, src/payload/test/test_setup_hooks.py

## DL-021 — 2027-01-02T03:40:02Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The diff review's two B findings are fixed in one batch (an oracle for git's error of the unreadable-config damage; named arguments at five call sites) with spec-review's D1; every C goes to the findings ledger; iteration 02 re-runs only the test-architect and standards lanes.
**Driver:** review/test-architect/diff-iteration-01.md B1 (AC-4.2); review/standards/diff-iteration-01.md B1 (coding-standards rule 4).
**Alternatives considered:** the symlinked-config C1 fixed now with `config.resolve()` (changes the restore's target, a design choice outside the frozen scope).
**Evidence:** review/review-latest.md; `src/payload/scripts/setup_hooks.py` `_damage`, `_drop_lock`, `_restore`, `_parser`.
**Supersedes:** none
**Artifacts touched:** review/review-latest.md, decisions/decision-log.md, docs/findings-ledger.md

## DL-022 — 2027-01-02T06:03:25Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The diff review converges at iteration 02 (both re-run lanes READY, 0 A, 0 B); the fix batch e528eff changes only tests, a docstring-level help text and keyword forms, so the verifier is not re-run and the PR's CI on the new head is the whole-suite verdict.
**Driver:** review/test-architect/diff-iteration-02.md and review/standards/diff-iteration-02.md, each READY with B1 RESOLVED.
**Alternatives considered:** a third verifier cycle on e528eff (the red and green captures already prove the one new row falsifiable; no production branch changed).
**Evidence:** evidence/verify/review-B1-red.txt (14 failed), evidence/verify/review-fix-green.txt (328 passed).
**Supersedes:** none
**Artifacts touched:** review/review-latest.md, decisions/decision-log.md

## DL-023 — 2027-01-02T06:17:40Z — issue-work-orchestrator — phase:PR-CI

**Decision:** Run 53257777794 on 1c7b01d failed one test outside the change, so its failed jobs are re-run with no code change; the fixture's missing 5xx recovery goes to issue intake as one issue with issue 186's product POST 500.
**Driver:** 1 failure across 2 jobs (e2e, and report, which reads it) → 1 cause: `e2e_keeper_update.py::test_the_keeper_tick_files_the_framework_update` errored at setup, where GitHub answered HTTP 500 to `create_ephemeral`'s `POST /orgs/<org>/repos`; every other job passed.
**Alternatives considered:** give `create_ephemeral` issue #215's read-back-then-resend here (a path outside design § Files, against F.1 step 4 and the frozen scope).
**Evidence:** `test/forge/ephemeral.py` `create_ephemeral`, `SERVER_ERROR_ATTEMPTS`; `git diff --name-only origin/main...HEAD` names no `test/forge/` or `test/e2e/conftest.py` path.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md
