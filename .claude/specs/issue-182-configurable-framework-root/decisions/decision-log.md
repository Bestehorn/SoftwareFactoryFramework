# Decision Log

## DL-001 — 2026-12-29T10:10:49Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one design choice (where the root is read from) applied across the hook runtime, the scripts and the git hooks.
**Driver:** Issue #182 body `Tier: M`; `proportionality.md` tier M row (several components, one design choice).
**Alternatives considered:** L — rejected, the companion repository that uses the root is #174, not this ask.
**Evidence:** issue #182 `## Ask`, `## Work items`; claim comment on #182
**Supersedes:** none
**Artifacts touched:** none

## DL-002 — 2026-12-29T10:10:49Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The configured root is read from a record of its own in the clone's git common directory, `framework-root.json`, beside #177's mode record; no record means today's paths.
**Driver:** Issue #182 open question 1; AC-1 (judge git state in the target clone from every worktree); UB-1; the git hooks a person triggers outside Claude Code.
**Alternatives considered:** `.claude/settings.local.json` — rejected, per worktree on Windows and invisible to git hooks run from a terminal; `git config --local` key — runner-up, rejected for one extra git process on every hook event; a pointer file hidden by `info/exclude` — rejected, absent from a new linked worktree; a launcher argument — rejected, the scripts would need a second source (AC-4); a member of `framework-install-mode.json` — rejected, `install_mode.record_mode` rewrites the whole record.
**Evidence:** code.claude.com/docs/en/settings ("on Windows" the local file stays per worktree); git-scm.com/docs/git-worktree CONFIGURATION FILE; `src/hooks/hooklib.py` `_git_common_dir_noexec`, `_local_settings_root`; issue-177 `src/payload/scripts/install_mode.py` `record_mode`; issue-177 design D2 and DL-003
**Supersedes:** none
**Artifacts touched:** none

## DL-003 — 2026-12-29T10:10:49Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The dispatcher, the gates and the scripts are found under the configured root, not copied into the target; the target keeps only what Claude Code itself looks for.
**Driver:** Issue #182 work item "`hooks.py` `LAUNCHER`: find the dispatcher under the root"; AC-1 (the settings accessor and the wrapper under the root); AC-5 (the target's `git status --porcelain` prints nothing).
**Alternatives considered:** move only what they read and write — rejected, the issue names the dispatcher under the root and the target would keep framework code.
**Evidence:** `src/hooks/hooks.py` `LAUNCHER`, `installed_project_dir`; `src/hooks/hooklib.py` `SETTINGS_SCRIPT`, `project_wrapper`; `src/payload/scripts/memory_compile.py` `ROOT`
**Supersedes:** none
**Artifacts touched:** none

## DL-004 — 2026-12-29T10:10:49Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Kiro (`hooklib.KIRO`, `kiro_hooks.KIRO_LAUNCHER`) stays out of this issue.
**Driver:** Issue #182 open question 3; operator decision 4 on #166 (2026-12-28): "In scope, as its own child issues (Recommended)"; #193 (K4) carries the Kiro side.
**Alternatives considered:** widen this child to Kiro — rejected by the operator's answer.
**Evidence:** #166 comments 8162899893 and 8163236846
**Supersedes:** none
**Artifacts touched:** none

## DL-005 — 2026-12-29T10:52:08Z — spec-author — phase:DESIGN

**Decision:** The record is the one-member object `{"root": "<absolute / path>"}` with no backslash anywhere, so its raw text is its value for every reader (design D1).
**Driver:** AC-4.3 — the launcher reads it before any library loads and cannot catch an exception; the bash git hooks have no JSON parser.
**Alternatives considered:** full JSON with escapes — rejected, bash cannot decode them and the readers would disagree; a plain-text path — rejected, DL-002 fixed a JSON record beside #177's.
**Evidence:** `src/hooks/hooks.py` `LAUNCHER` ("Single quotes only"); `src/hooks/tests/test_dispatcher.py` `test_registration_block_is_the_launcher_in_exec_form`; `templates/githooks/pre-commit`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-006 — 2026-12-29T10:52:08Z — spec-author — phase:DESIGN

**Decision:** No command writes the record in this change; tests write it with `json.dumps`.
**Driver:** Issue #182 Ask (read the root from one configured location); #174 (N10) is the record's first writer.
**Alternatives considered:** a `framework_settings.py` `root set`/`root get` pair — rejected, an interface no caller of this change needs.
**Evidence:** issue #182 `## Ask`, `## Work items`; requirements.md § Out of scope
**Supersedes:** none
**Artifacts touched:** design.md

## DL-007 — 2026-12-29T10:52:08Z — spec-author — phase:DESIGN

**Decision:** The scripts' resolver is `framework_settings.framework_roots`, in a file every install already ships, not a new module.
**Driver:** AC-4.2; every listed script except `memory_compile.py` and `run_checks.py` already imports the accessor.
**Alternatives considered:** a new `framework_root.py` — rejected, it needs a `layout.json` row, a `D6_SHARED` row, copy steps in both setup prompts, and breaks older installs on import; a copy per script — rejected by AC-4.
**Evidence:** `templates/README.md` "Shipped Python"; `prompts/setup-claude.txt` Part 5.3; `src/payload/scripts/framework_installer/layout.json`; `test/test_framework_install_layout.py` `D6_SHARED`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-008 — 2026-12-29T10:52:08Z — spec-author — phase:DESIGN

**Decision:** `LAUNCHER` gains the record lookup; `PREVIOUS_LAUNCHERS` keeps today's text recognised, and re-registration happens only through the steps `prompts/update.txt` already runs.
**Driver:** Issue work item "`hooks.py` `LAUNCHER`: find the dispatcher under the root"; UB-3 (no existing install may break).
**Alternatives considered:** a launcher that imports a helper — rejected, nothing of the framework is found yet; failing `selftest` on the shared block — rejected, `_registration_line` is WARN by design.
**Evidence:** `src/hooks/hooks.py` `_is_launcher_hook`, `_launch_fields`, `local_registration`, `_registration_line`, `_hooks_start_line`; `prompts/update.txt` steps 6 and 8
**Supersedes:** none
**Artifacts touched:** design.md

## DL-009 — 2026-12-29T10:52:08Z — spec-author — phase:DESIGN

**Decision:** The freshness check keeps its git calls in the target and takes the local marker from the root; the root's own trunk is #185's.
**Driver:** AC-1 ("judge git state in the target clone", the release marker under the root).
**Alternatives considered:** judge the root's clone — rejected, the follow command moves the checkout it judged and that is the update flow of #185; skip the check when configured — rejected, a behaviour the ask does not remove.
**Evidence:** `src/hooks/hooklib.py` `framework_stale`, `framework_follow_verdict`, `framework_follow_lines`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-010 — 2026-12-29T10:52:08Z — spec-author — phase:DESIGN

**Decision:** `framework_update_check.py` and `framework_update_issue.py` act wholly on the framework root's clone; `gate_reinject.update_record` follows.
**Driver:** AC-2.3; the installed tag they judge is the root's marker (AC-1.4).
**Alternatives considered:** settings under the root, git in the target — rejected, it compares the framework's release with the target's history and files the update issue on the target's tracker.
**Evidence:** `src/payload/scripts/framework_update_check.py` `installed_tag`, `common_git_dir`; `framework_update_issue.py` `WrapperRunner`, `GitRunner`; `src/hooks/gate_reinject.py` `update_record`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2026-12-29T10:52:08Z — spec-author — phase:DESIGN

**Decision:** An unusable root reads as no record in the launcher and the hook runtime, and is a refusal in the scripts and the git hooks.
**Driver:** AC-3 (scripts exit non-zero naming the path); UB-2 (gates fail open); `continuous-work.md` (a gate never wedges a session).
**Alternatives considered:** a gate that blocks on an unusable root — rejected, every tool call of the session would block; scripts that fall back to today's paths — rejected by AC-3.
**Evidence:** `src/hooks/gate_claim.py` module docstring ("Fail-open by design"); code.claude.com/docs/en/hooks (exit 2 blocks)
**Supersedes:** none
**Artifacts touched:** design.md, requirements.md

## DL-012 — 2026-12-29T10:52:08Z — spec-author — phase:DESIGN

**Decision:** Each listed script splits its paths: AC-2.1's files under the root, the target's own state (wrappers' `origin`, `run_checks.py`'s checked paths, the steward's git, `memory_compile.py`'s `CLAUDE.md` and rules) in the working directory; `ci_outage_mode.py` and `framework_installer` do not change.
**Driver:** AC-2; DL-003 (the target keeps what Claude Code reads); UB-5.
**Alternatives considered:** every path of a script under the root — rejected, lint and `memory_compile.py report` would judge files that are not the target's; moving the outage marker — rejected, the target's pre-push reads it in the target's common directory.
**Evidence:** `src/payload/scripts/memory_compile.py` `CLAUDE_MD`, `LEDGER`; `run_checks.py` `LINT_PATHS`, `BANDIT_REPORT`; `merge_steward.py` `ROOT`; `ci_outage_mode.py`; `framework_installer/cli.py`
**Supersedes:** none
**Artifacts touched:** design.md, requirements.md

## DL-013 — 2026-12-29T10:52:08Z — spec-author — phase:DESIGN

**Decision:** One agreement test in `test/` judges the launcher, both resolvers and `pre-commit` on one layout table; the end-to-end check drives `claim-before-worktree` through the args `hooks.py registration` prints.
**Driver:** AC-4.3; AC-5 (one gate, a clean target status).
**Alternatives considered:** a table per suite — rejected, copies drift; a SessionStart gate in the check — rejected, `gate_scoped_temp` writes the target's local settings and `tmp/` (#174's residual).
**Evidence:** `src/hooks/gate_claim.py` `_no_verdict`; `src/hooks/gate_scoped_temp.py`; `test/e2e_installer/pytest.ini`; `.github/workflows/ci.yml` job `installer-e2e`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-014 — 2026-12-29T11:18:39Z — spec-author — phase:DESIGN

**Decision:** The record grammar is applied to bytes by every reader alike: CR and LF removed, printable ASCII only, no backslash, five parts at the double quote, spaces (U+0020) only stripped; the git hooks run `sed` in the C locale; a non-ASCII root path is refused.
**Driver:** best-practice P1, test-architect T6, security X2; AC-4.3.
**Alternatives considered:** strip spaces only but accept any UTF-8 value (P1's edit) — rejected, an undecodable byte is U+FFFD to Python and a raw byte to bash (X2), and bash's bracket matching follows the user's locale.
**Evidence:** review/best-practice/iteration-01.md#P1; pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap07.html §7.3.1 (`print`), V1_chap08.html §8.2 (`LC_ALL`); design.md D1, D6, D10
**Supersedes:** DL-005
**Artifacts touched:** design.md

## DL-015 — 2026-12-29T11:18:39Z — spec-author — phase:DESIGN

**Decision:** A present record that is not usable makes the launcher exit 1 with one line naming the record and start no dispatcher; the hook runtime still reads it as no record; the scripts and the git hooks still refuse.
**Driver:** security X1 (B); best-practice P2, test-architect T12, devops O4; AC-3.3 restated as the conductor allowed.
**Alternatives considered:** start the in-tree dispatcher when one exists, else exit 1 (X1's edit) — rejected, the conductor asked for one behaviour, and the fallback leaves a mistyped record unseen wherever an in-tree install exists.
**Evidence:** code.claude.com/docs/en/hooks exit codes ("The action proceeds"; "`PreToolUse:<tool> hook failed` notice"); docs.python.org/3/library/sys.html `sys.exit`; `src/hooks` holds no `onFailure`
**Supersedes:** DL-011
**Artifacts touched:** requirements.md, design.md

## DL-016 — 2026-12-29T11:18:39Z — spec-author — phase:DESIGN

**Decision:** Rollback is reverting the promotion and, before the older `registration --local` runs, deleting this release's `--per-host` and `--no-commit` entries from the local settings file.
**Driver:** devops O1 (B).
**Alternatives considered:** none
**Evidence:** `src/hooks/hooks.py` `_is_launcher_hook` (matches its own `LAUNCHER`), `_without_marked_hooks`, `_steps_aside`; `prompts/update.txt` § The memory compile items 6 and 8, step 9
**Supersedes:** none
**Artifacts touched:** design.md

## DL-017 — 2026-12-29T11:18:39Z — spec-author — phase:DESIGN

**Decision:** The git hooks keep deciding the platform from the inherited `OS=Windows_NT`, with its source and its one consequence stated.
**Driver:** standards S6, best-practice P3.
**Alternatives considered:** delete the reliance (S6's second option) — rejected, the drive-letter form must be refused on POSIX and accepted on Windows, as `os.name` does for the Python readers.
**Evidence:** devblogs.microsoft.com/scripting "Accessing Environmental Variables"; learn.microsoft.com/windows/win32/procthread/environment-variables; review/best-practice/iteration-01.md#P3 (`OS=Windows_NT` measured in Git Bash)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-018 — 2026-12-29T11:18:39Z — spec-author — phase:DESIGN

**Decision:** The end-to-end status check reads an empty excludes file (`-c core.excludesFile=<empty file>`) instead of adding `--ignored`; AC-5.2 is unchanged.
**Driver:** best-practice P4, test-architect T8; scope freeze (AC-5.2's text).
**Alternatives considered:** `--ignored` in step 6 and AC-5.2 (P4's edit) — rejected, it changes a frozen criterion for the same gap.
**Evidence:** `test/e2e_installer/e2e_installer.py` `FixtureGit` (`NO_EXCLUDES_NAME`, `EXCLUDES_SETTING`); code.claude.com/docs/en/settings (the global excludes entry, cited in P4)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-019 — 2026-12-29T11:46:50Z — spec-author — phase:DESIGN

**Decision:** D1 "Usable" refuses, on every platform, a value with a `/`-separated part ending in a space or a period (a `.` or `..` part included); the launcher (`' /'`/`'./'` in `v+'/'`), both resolvers and the git hooks (`case "$ROOT_VALUE/"`) apply the same string test.
**Driver:** test-architect T13 (B); AC-4.3, AC-3.3.
**Alternatives considered:** the test on Windows only — rejected, the git hooks decide the platform by `OS` and the Python readers by `os.name`, a second place to disagree (S12); stripping the trailing characters — rejected, every reader would have to normalise alike and the record would name a directory other than its text.
**Evidence:** review/test-architect/iteration-02.md#T13; learn.microsoft.com/dotnet/standard/io/file-path-formats "Trim characters"; design.md D6 and D10 blocks run by the author on Windows (venv python, Git for Windows `sh`): every record agrees, the pre-fix launcher exits 0 silently on a trailing space.
**Supersedes:** none
**Artifacts touched:** design.md, requirements.md

## DL-020 — 2026-12-29T11:46:50Z — spec-author — phase:DESIGN

**Decision:** S12 and S13 close as residual lines inside the ten-line limit (the budget-test line merged into the #174 line, #185 and #193 joined); P5's D2 sentence is that #174 residual, not a D2 addition; D3's messages name the printable-ASCII form and the part rule.
**Driver:** standards S12, S13; best-practice P5; `proportionality.md` § Scope freeze (Residuals ≤ 10 lines).
**Alternatives considered:** P5's D2 sentence as written — rejected, it repeats the #174 residual S13 asks for (one cause, one sentence).
**Evidence:** review/standards/iteration-02.md#S12, #S13; review/best-practice/iteration-02.md#P5; requirements.md § Residuals
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-021 — 2026-12-29T11:55:16Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Approve the design at iteration 03 (A=0 B=0 across every lane) and move to TASKS; P6 (D) is applied in the same author pass, and the ::$INDEX_ALLOCATION observation becomes a findings-ledger row with the implementation.
**Driver:** review/review-latest.md Iteration 03; test-architect, security and best-practice iteration-03 READY, standards and devops READY at iteration 02.
**Evidence:** review/test-architect/iteration-03.md, review/security/iteration-03.md, review/best-practice/iteration-03.md#P6
**Artifacts touched:** review/review-latest.md

## DL-022 — 2026-12-29T12:03:14Z — spec-author — phase:TASKS

**Decision:** D1 "Usable" states Windows' trimming as the cited page gives it (a part's final period; the last part's trailing spaces and periods); the part rule itself is unchanged and stays stricter than Windows.
**Driver:** best-practice P6 (D).
**Alternatives considered:** none
**Evidence:** review/best-practice/iteration-03.md#P6; learn.microsoft.com/dotnet/standard/io/file-path-formats "Trim characters" ("If a segment ends in a single period, that period is removed"; "If the path doesn't end in a separator, all trailing periods and spaces (U+0020) are removed")
**Supersedes:** none
**Artifacts touched:** design.md

## DL-023 — 2026-12-29T12:27:50Z — issue-work-orchestrator — phase:TASKS

**Decision:** Approve the tasks at iteration 01 (both lanes READY, A=0 B=0) with S1, C1, C2 and D1–D3 applied by restatement, and move to IMPLEMENT; no toolchain manifest entry for the new files in this change.
**Driver:** review/tasks/review-latest.md Iteration 01; test-architect's manifest check.
**Evidence:** review/tasks/standards-iteration-01.md#S1, review/tasks/test-architect-iteration-01.md (The conductor's checks)
**Artifacts touched:** tasks.md, review/tasks/review-latest.md

## DL-024 — 2026-12-29T12:59:09Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** T6 writes `FrameworkRoots` as a plain class with read-only attributes (`framework`, `target`, `record`), not the frozen dataclass design § D3 shows; the existing module rule wins.
**Driver:** T1 implementer's report; src/payload/test/test_framework_settings.py `test_the_module_loads_by_path_unregistered_and_imports_from_its_directory` asserts `forbidden_constructs(...) == []` (no dataclass or NamedTuple in the module).
**Alternatives considered:** a dataclass — fails that unchanged test.
**Evidence:** src/payload/test/test_framework_settings.py `forbidden_constructs`, `FORBIDDEN_CONSTRUCTS`
**Artifacts touched:** none (T6's brief)

## DL-025 — 2026-12-29T13:20:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Accept T6's reading of an unreadable `.git` file or `commondir` as a `FrameworkRootError` naming the file, as the launcher fails there, rather than as "not configured".
**Driver:** § D3 covers only an `OSError` on the record; T6 implementer's report.
**Alternatives considered:** treat it as not configured, as `hooklib.framework_root` does — the scripts would then run against the wrong root where the launcher refuses.
**Evidence:** src/payload/scripts/framework_settings.py `framework_roots`; src/hooks/hooks.py `LAUNCHER`
**Artifacts touched:** none

## DL-026 — 2026-12-29T17:40:01Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Rebase onto origin/main 77e2fec (issue 173) keeping both intents; in test_framework_update_issue.py the trunk's issue-173 end-of-module tests stand first, then this branch's, each with its own signature lines.
**Driver:** one conflicted file in commit 4a68ca2: git aligned the shared signature tails of two different test functions.
**Alternatives considered:** this branch's tests first — rejected, the trunk's rows already stand there.
**Evidence:** the resolved file removes no trunk line and adds exactly 4a68ca2's lines (diff exit 0); 610 affected tests passed, mypy and ruff clean (code-merge-reviewer report).
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_framework_update_issue.py

## DL-027 — 2026-12-29T19:04:57Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Accept verify-01 REFUTED F1-F4 as test gaps over unchanged behaviour; rework 1 adds tests only (hooks: F1 cache key, F2 loop gate under a root, F4 unreadable record; payload: F3 FrameworkRootError), F5-F7 noted, F7 to the ledger.
**Driver:** evidence/verifier-report.md F1-F4: five mutants survived (285, 406, 406, 102, 103 passed); CI run 52582522372 green on 6fb58cc.
**Alternatives considered:** remove run_checks.tests_argv (F7) here — rejected, it predates this change and the worker policy is a design call.
**Evidence:** evidence/verifier-report.md section 2 rows F1-F4; section 5.
**Supersedes:** none
**Artifacts touched:** src/hooks/tests/test_framework_root.py, a src/payload/test framework_roots module, docs/findings-ledger.md

## DL-028 — 2026-12-29T20:06:00Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Accept verify-02 REFUTED F8 F9 (mutants round 1 did not run) as test gaps over unchanged behaviour; rework 2 adds hook tests only: framework_follow_verdict with framework_root, and the five wrapper_text sites at gate level.
**Driver:** evidence/verifier-report-02.md F8 (M6) and F9 (M9) survived 601 hook tests; F1-F4 resolved; CI run 52599067638 green on 88ef5c4. Proof cycle 2 of 3.
**Evidence:** evidence/verifier-report-02.md sections 2 and 5.
**Supersedes:** none
**Artifacts touched:** src/hooks/tests/test_framework_root.py

## DL-029 — 2026-12-29T22:07:38Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** The third check (verify-03 REFUTED F10-F15, test gaps only) exhausts the cap of three; ask the operator on the issue whether to merge after a green CI run, run a fourth check, or leave PR 207 unmerged, and add rework-3 tests for F10-F15 meanwhile.
**Driver:** evidence/verifier-report-03.md: ten mutants survive (H1-H3, H19, P9, P10, P23, P25) in code CI and the E2E pass; the same limit and question as issues 177 and 188.
**Alternatives considered:** merge on the green CI without asking (the cap reserves that call for the operator); a fourth check unasked (rejected, each round found new spots).
**Evidence:** evidence/verifier-report-03.md sections 2 and 4; issue 182 comment 8201418015.
**Supersedes:** none
**Artifacts touched:** src/hooks/tests/test_framework_root.py and src/payload/test modules (rework 3)

## DL-030 — 2026-12-30T12:49:40Z — issue-work-orchestrator — phase:MERGE

**Decision:** Merge PR 207 on its green CI run without a fourth check, as the operator answered; T25 ticked against CI run 52627178852.
**Driver:** the operator's answer to issue 182 comment 8201418015, verbatim "Merge all three" (posted on the issue as comment 8221349123).
**Alternatives considered:** a fourth check (declined by the operator).
**Evidence:** evidence/ci-verdict.txt; evidence/red/rework-3.txt (8 of 8 changes caught); evidence/green/rework-3.txt.
**Supersedes:** DL-029
**Artifacts touched:** tasks.md (T25), evidence/ci-verdict.txt
