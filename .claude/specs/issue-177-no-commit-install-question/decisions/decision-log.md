# Decision Log

## DL-001 — 2026-12-29T06:31:07Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one prompt and a script it calls, with two design choices, where the mode record lives and how an automated check applies the install.
**Driver:** Issue #177 body `Tier: M`; `proportionality.md` tier M row (a feature across several components with a design choice).
**Alternatives considered:** S — rejected, two choices between alternatives are a design; L — rejected, the companion repository (the new subsystem) is stage 2 of #166.
**Evidence:** issue #177 `## Ask`, `## Open questions`; the claim comment on #177 ("Tier: M, as filed")
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-002 — 2026-12-29T06:44:54Z — spec-author — phase:REQUIREMENTS

**Decision:** The draft AC-3 (local settings carry the project-instructions setting) is restated as AC-3.1 and AC-3.2: `CLAUDE.local.md` holds the root instructions and, where the target has a root `AGENTS.md`, an `@AGENTS.md` import.
**Driver:** Claude Code reads the "Project instructions" entry "from `~/.claude/settings.json`, a `--settings` file, or managed settings, and ignores it in project and local settings files"; a `CLAUDE.local.md` "stops Claude from reading `AGENTS.md`".
**Alternatives considered:** the setting in user settings — rejected, it changes every project on the machine; a `--settings` file — rejected, every launch must pass it; rules only, no `CLAUDE.local.md` — rejected, the ask names `CLAUDE.local.md` as the root instructions.
**Evidence:** code.claude.com/docs/en/memory, sections "When Claude Code reads AGENTS.md", "Choose which instruction files load", "Share one file with other coding tools"; an import inside the working directory is not external, so no approval dialog (same page, "Import additional files")
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-003 — 2026-12-29T06:44:54Z — spec-author — phase:REQUIREMENTS

**Decision:** The mode record lives in the clone's git common directory, read and written by a standard-library mode script the prompt calls; "not installed" is no marker and no mode record.
**Driver:** Issue #177 open questions 1 and 3; AC-5.3 (one answer from the main checkout and every linked worktree); the siblings N2 to N8 read the record.
**Alternatives considered:** `config/framework.local.json` — rejected, an unknown key fails every older accessor's read and a new linked worktree lacks the file; a file of its own in the tree — rejected, absent from a new linked worktree; "not installed" as no marker only — rejected, an install interrupted before Part 11 would be asked again.
**Evidence:** `src/payload/scripts/framework_settings.py` `MACHINE_FILE_NAME`, `_member_problems` ("unknown key"); `src/payload/scripts/framework_update_check.py` `RESULT_FILENAME` in the git common directory, read by `src/hooks/gate_reinject.py` `update_record`; git-scm.com/docs/gitrepository-layout
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-004 — 2026-12-29T06:44:54Z — spec-author — phase:REQUIREMENTS

**Decision:** The end-to-end check runs the mode script's no-commit steps (mode record, exclude entries, marker, `CLAUDE.local.md`) as child processes on a temporary repository with a tracked `.gitignore`, `pyproject.toml` and `AGENTS.md`; no headless session; its directory and CI job are the design's call.
**Driver:** Issue #177 open question 2; `always-test-e2e.md` (a script the pipeline runs, no human step).
**Alternatives considered:** a headless session applying the prompt — rejected, it needs a model credential the CI jobs do not hold.
**Evidence:** `test/e2e_installer/e2e_installer.py` (temporary repositories, a bare framework remote, every verb a child process, no token); `.github/workflows/ci.yml` job `installer-e2e`; `docs/forLLMConsumption.md` (the `test/e2e/` group needs AWS access)
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-005 — 2026-12-29T07:05:51Z — spec-author — phase:DESIGN

**Decision:** The mode script is `src/payload/scripts/install_mode.py`, run by setup from Rule 7's staging export (placed outside the target) and copied to `scripts/` in the no-commit mode only; the installer layout gains no row.
**Driver:** AC-1.1 (nothing written before the answer, so no target copy exists at question time); UB-1 (the committed install writes what it writes today).
**Alternatives considered:** copy it in both modes — rejected, a committed install would write a file it does not write today; a layout.json row — rejected, same reason; run a target copy — rejected, none exists before the question.
**Evidence:** `prompts/setup-claude.txt` Rule 7 (export into a staging directory), Part 5.3 (framework_settings.py copied in every install); `src/payload/scripts/framework_update_check.py` `sys.path` idiom; `test/test_framework_install_layout.py` `D6_SHARED`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-006 — 2026-12-29T07:05:51Z — spec-author — phase:DESIGN

**Decision:** The mode record is `<git common dir>/framework-install-mode.json`, one JSON object whose `mode` member is read and every other member ignored; a malformed record is an error, never a fallback.
**Driver:** DL-003 (unknown members must not break an older reader); AC-5.3.
**Alternatives considered:** a one-word file — rejected, a later member would break a reader that takes the whole file; strict members — rejected per DL-003.
**Evidence:** `src/payload/scripts/framework_update_check.py` `RESULT_FILENAME` (JSON in the common dir, written atomically); `src/payload/scripts/framework_settings.py` `write_atomically`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-007 — 2026-12-29T07:05:51Z — spec-author — phase:DESIGN

**Decision:** In the no-commit mode `.claude/settings.json` is never written: permissions merge into `.claude/settings.local.json` and hooks register with `hooks.py registration --local --no-commit`.
**Driver:** AC-2.1 and AC-2.3 for a target that tracks its own `.claude/settings.json`; #181's no-commit registration expects no framework entry in settings.json.
**Alternatives considered:** an untracked `.claude/settings.json` where the target has none — rejected, two layouts for one mode and `_doubled_half` flags a shared block beside the local registration.
**Evidence:** `src/hooks/hooks.py` module docstring, `NO_COMMIT_MARKER`, `_doubled_half`; code.claude.com/docs/en/settings ("Keep personal settings out of a repository", "Lists merge instead of overriding")
**Supersedes:** none
**Artifacts touched:** design.md

## DL-008 — 2026-12-29T07:05:51Z — spec-author — phase:DESIGN

**Decision:** `exclude` appends gitignore lines the prompt passes, `/`-anchored per created file, one entry for a directory created whole under `.claude/` or as `venv/`, `tmp/`, `credentials/`; Part 3's patterns go in as written without `!` lines; Part 1 creates no empty directory.
**Driver:** AC-2.2; Part 3's entries (`__pycache__/`) are patterns, not paths; a whole-directory entry for `scripts/` or `test/` would hide the target's own later files.
**Alternatives considered:** the script anchors paths itself — rejected, it cannot take Part 3's patterns; whole-directory entries everywhere — rejected, they hide target files.
**Evidence:** git-scm.com/docs/gitignore (info/exclude patterns are relative to the working-tree root; a leading `/` anchors); git-scm.com/docs/gitrepository-layout (`$GIT_COMMON_DIR/info` used by every worktree)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-009 — 2026-12-29T07:05:51Z — spec-author — phase:DESIGN

**Decision:** The no-commit branches live in one new Rule 8 table that governs every Part, as Rule 1 does; only Rules 6 and 7, Part 11 and the shipped-Python list change besides.
**Driver:** AC-2.3 (one branch per diverging step); UB-1 (the committed wording of each Part stays).
**Alternatives considered:** a no-commit paragraph in each Part — rejected, it rewords the committed path in every Part and spreads one decision across the prompt.
**Evidence:** `prompts/setup-claude.txt` Rule 1 (a global rule applied by every Part); `test/test_framework_update_check_texts.py` `SUBSECTION_END_RE` (Rule 7's section ends at the next `###`)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-010 — 2026-12-29T07:05:51Z — spec-author — phase:DESIGN

**Decision:** The end-to-end check is `test/e2e_installer/e2e_install_mode.py`, run by the existing `installer-e2e` job on Ubuntu and Windows with no workflow change.
**Driver:** DL-004; `always-test-e2e.md`; `.github/workflows/` is toolchain (`project-specific.md`).
**Alternatives considered:** `test/e2e/` — rejected, that group needs AWS access; a new CI job — rejected, the workflow may not be edited by hand.
**Evidence:** `test/e2e_installer/pytest.ini` (`python_files = e2e_*.py`); `.github/workflows/ci.yml` job `installer-e2e` (`run_tests.py --workers 1 test/e2e_installer -o addopts=`)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2026-12-29T07:05:51Z — spec-author — phase:DESIGN

**Decision:** A target that is not a git repository takes the committed install without the question, and no record is written.
**Driver:** requirements.md glossary (a target is a repository); the no-commit mode and the record need a git common directory.
**Alternatives considered:** ask and let `set` fail on no-commit — rejected, it offers an option that cannot work.
**Evidence:** `prompts/setup-claude.txt` Rule 6 (first discovery line, "Is this a git repo?") and situation 1 (a brand-new project); `src/payload/scripts/ci_outage_mode.py` `git_common_dir` (exits outside a repository)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-012 — 2026-12-29T07:05:51Z — spec-author — phase:DESIGN

**Decision:** `instructions --from FILE` writes `CLAUDE.local.md` from root instructions the agent composes outside the target, adding `@AGENTS.md` first where a root `AGENTS.md` exists, then excludes it.
**Driver:** AC-3.1, AC-3.2; DL-004 (the end-to-end check runs the `CLAUDE.local.md` step as a child process).
**Alternatives considered:** the agent writes `CLAUDE.local.md` and the script only adds the import — rejected, the end-to-end check could then assert only its own write for AC-3.1; the script renders Part 8.1 itself — rejected, the template is prompt text the agent fills per project.
**Evidence:** `prompts/setup-claude.txt` Part 8.1 (template with a per-project "This project" section); code.claude.com/docs/en/memory (DL-002)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-013 — 2026-12-29T07:10:14Z — spec-author — phase:DESIGN

**Decision:** The mode script ships in every install: Part 5.3 copies it beside `framework_settings.py`, and `framework_installer/layout.json` gains a `shared` row for it; UB-1 is restated to name it.
**Driver:** the spec author's point 1 on UB-1 versus the siblings, decided by the coordinator; issue #177's Ask ("the interface the siblings read") and AC-5's "a prompt and a script read".
**Alternatives considered:** a copy in the no-commit mode only — rejected, a sibling running in a committed install could not run the script.
**Evidence:** `src/payload/scripts/framework_installer/layout.json` (the `framework_settings.py` row: `shared`, no group); `test/test_framework_install_layout.py` `D6_SHARED`; `prompts/setup-claude.txt` names no `framework_install.py`, so Part 5.3's copy stays
**Supersedes:** DL-005 (its "copied to `scripts/` in the no-commit mode only; the installer layout gains no row"); DL-009 (its list of changed sections, which now includes Part 5.3)
**Artifacts touched:** requirements.md, design.md

## DL-014 — 2026-12-29T07:25:35Z — spec-author — phase:DESIGN

**Decision:** A file setup created that `git status --porcelain` still lists once its exclude entry is present is deleted by Part 11 item 16 and listed under "Files preserved / merged", as Rule 8's Rule 1 row lists a tracked path.
**Driver:** review best-practice A1 and security B1 (one root cause, `review/review-latest.md` item 1); AC-2.1, AC-2.4.
**Alternatives considered:** run `exclude` again — rejected, it writes nothing once the entry is present, so the check never converges; name it under "Skipped in the no-commit mode" (security B1's edit) — rejected, that line lists skipped steps with the issue that provides them, and no issue provides this.
**Evidence:** git-scm.com/docs/gitignore (`.gitignore` files rank above `$GIT_COMMON_DIR/info/exclude`); review/security/iteration-01.md#B1 (scratch repository with `!.vscode/settings.json`); review/best-practice/iteration-01.md#A1
**Supersedes:** none
**Artifacts touched:** design.md

## DL-015 — 2026-12-29T07:25:35Z — spec-author — phase:DESIGN

**Decision:** Of Part 3's and the Kiro standard's `.gitignore` lines, only those matching what setup or a tool it installs writes go to the exclude file; the `!` lines and the build-output and root-directory lines stay out.
**Driver:** review/best-practice/iteration-01.md#B1; D4's rule that a directory the target may use itself is never hidden whole.
**Alternatives considered:** every line as written, the `!` lines left out (DL-008) — rejected, `build/`, `/lib/` and the `cdk/` lines hide the target's own new files in this clone, and `git add` skips them silently.
**Evidence:** `prompts/setup-kiro.txt` PART 3 block; `prompts/setup-claude.txt` PART 3 block; review/best-practice/iteration-01.md#B1 (git-scm.com/docs/git-add)
**Supersedes:** DL-008 (its "Part 3's patterns go in as written without `!` lines")
**Artifacts touched:** design.md

## DL-016 — 2026-12-29T07:25:35Z — spec-author — phase:DESIGN

**Decision:** The mode script imports `common_git_dir` and `RELEASE_TAG_RE` from `framework_update_check`; the pinning test is dropped and the end-to-end check places `framework_update_check.py` and `suite_semaphore.py` beside the script.
**Driver:** review/standards/iteration-01.md#B1; `design-principles.md` 2 (reuse before adding).
**Alternatives considered:** a local copy kept equal by a pinning test (the iteration-01 design) — rejected, a second rev-parse call and a second tag pattern.
**Evidence:** `src/payload/scripts/framework_update_check.py` `common_git_dir`, `RELEASE_TAG_RE`, `UpdateCheckError`; `src/payload/scripts/framework_update_issue.py` `import framework_update_check`; `prompts/setup-claude.txt` Part 5.3, Part 2.2 item 3
**Supersedes:** none
**Artifacts touched:** design.md

## DL-017 — 2026-12-29T07:25:35Z — spec-author — phase:DESIGN

**Decision:** Rule 7's staging directory is a new directory created for this setup that only the operator can write (`tempfile.mkdtemp`), outside the target's working tree and git directory.
**Driver:** review/security/iteration-01.md#C3 (every `install_mode.py` call runs from the export); AC-1.1.
**Alternatives considered:** any directory outside the target (the iteration-01 design) — rejected, a fixed name in a shared temporary root can be created first by another account.
**Evidence:** docs.python.org/3/library/tempfile.html `mkdtemp` ("readable, writable, and searchable only by the creating user ID"; "no race conditions in the directory's creation")
**Supersedes:** DL-005 (its placement "outside the target", narrowed)
**Artifacts touched:** design.md

## DL-018 — 2026-12-29T07:25:35Z — spec-author — phase:DESIGN

**Decision:** `marker` and `instructions` write their exclude entry before their file, as D4 orders every write.
**Driver:** design.md D4 ("Every path is excluded before the Part that creates it writes it"); review/test-architect/iteration-01.md#B4 (Rule 8's exclude-before-write sentence).
**Alternatives considered:** write, then exclude (DL-012's order) — rejected, it contradicts D4.
**Evidence:** design.md D3 `marker` and `instructions` rows; design.md D4
**Supersedes:** DL-012 (its "then excludes it")
**Artifacts touched:** design.md

## DL-019 — 2026-12-29T07:25:35Z — spec-author — phase:DESIGN

**Decision:** Outside a git repository Rule 6 does not run `get`; any other non-zero exit of `get` stops setup before any write, its standard error quoted in the report.
**Driver:** review/devops/iteration-01.md#C2; design.md D2 (`get` never falls back past a broken record); AC-1.1.
**Alternatives considered:** take a failed `get` as `not-installed` and ask — rejected, the answer's `set` would replace a broken record unread.
**Evidence:** design.md D2; D3 (`ModeRecordError`, `NotAGitRepositoryError` exit 1)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-020 — 2026-12-29T07:43:47Z — spec-author — phase:DESIGN

**Decision:** Part 11 item 16 and AC-2.4 check `git status --porcelain --untracked-files=all`, not plain `git status --porcelain`.
**Driver:** review/security/iteration-02.md#C1, review/best-practice/iteration-02.md#C4 (plain status collapses a new directory into one line and obeys `status.showUntrackedFiles`); DL-014's delete branch.
**Alternatives considered:** plain `git status --porcelain` (the iteration-02 design) — rejected, the delete branch never sees a re-included file inside a new directory, and `status.showUntrackedFiles=no` blinds the check.
**Evidence:** git-scm.com/docs/git-status (`-u` modes "normal: Show untracked files and directories", "all: Also show individual files in untracked directories"; "The default can be changed using the `status.showUntrackedFiles` configuration variable")
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-021 — 2026-12-29T07:43:47Z — spec-author — phase:DESIGN

**Decision:** Rule 7's `tempfile.mkdtemp` is given a `dir` outside the target where `tempfile.gettempdir()` lies inside it.
**Driver:** review/standards/iteration-02.md#C5, review/best-practice/iteration-02.md#C6; AC-1.1 (staging outside the target's working tree).
**Alternatives considered:** `mkdtemp` with its default directory (DL-017) — rejected, under an installed target's scoped temp it creates the staging inside that target.
**Evidence:** docs.python.org/3/library/tempfile.html (`gettempdir` tries `TMPDIR`, `TEMP`, `TMP` first); `src/hooks/gate_scoped_temp.py` (points TMPDIR/TEMP/TMP at `<project>/tmp/os-temp`)
**Supersedes:** DL-017 (its default `mkdtemp` directory)
**Artifacts touched:** design.md

## DL-022 — 2026-12-29T11:25:00Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Rework 1 strengthens the tests only: V1 and V2 (text checks with no location anchor and no negation guard) and the small V3 and V4 gaps; the prompt and the script stay as they are; V5 and V6 are accepted.
**Driver:** evidence/verifier-report.md V1 (M2-03, M2-10, M2-28), V2 (M2-05, M2-29), V3 (M1-20), V4 (M1-27); `issue-filing-discipline.md` branch 2 (small and clear) for V3 and V4.
**Alternatives considered:** reword the prompt so the weak checks bite — rejected, the prompt states each obligation correctly and only the tests miss its negation; leave V3 and V4 — rejected, each is one row against a designed behaviour (D3, the common-dir exclude).
**Evidence:** evidence/verify/mutant-wave-1.txt (M1-20, M1-27 SURVIVED), evidence/verify/mutant-wave-2.txt (5 SURVIVED); CI run 52495200431 success
**Supersedes:** none
**Artifacts touched:** test/test_install_mode_texts.py, src/payload/test/test_install_mode.py

## DL-023 — 2026-12-29T11:39:33Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Rework 2 pins the whole plain text of Rules 6 and 7 verbatim in test_install_mode_texts.py instead of widening the negation heuristic, and adds the 41/63/65-digit, 64-digit upper-case and valid 64-digit marker rows.
**Driver:** evidence/verifier-report-02.md W1-W3 (16 rewording mutants survive any token heuristic) and W4 (NR-15..17).
**Alternatives considered:** more negation tokens and clause rules (each round found the next rewording); a digest of the sections (opaque failure message).
**Evidence:** evidence/verifier-report-02.md §1 W1-W4; evidence/verify/mutant-rework-1.txt
**Supersedes:** DL-022 (its rework approach for V1 and V2)
**Artifacts touched:** test/test_install_mode_texts.py, src/payload/test/test_install_mode.py

## DL-024 — 2026-12-29T12:21:24Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** verify-03 REFUTED X1 (fence lines hidden by the pin's backtick-free form); fix it as small and clear (pin on the whitespace-folded text, backticks kept), record X2 as a ledger row, and ask the operator because the third reject cycle reaches the PROOF_GATE cap.
**Driver:** evidence/verifier-report-03.md X1, X2; issue-work-orchestrator PROOF_GATE 'Cap 3 reject cycles, then the five-line question'.
**Alternatives considered:** a fourth verifier pass without asking (exceeds the cap); leaving X1 unfixed (a known, mechanical gap).
**Evidence:** evidence/verifier-report-03.md#X1, evidence/verify/mutant-rework-2.txt N-01 N-02
**Supersedes:** none
**Artifacts touched:** test/test_install_mode_texts.py, docs/findings-ledger.md

## DL-025 — 2026-12-30T13:06:59Z — issue-work-orchestrator — phase:MERGE

**Decision:** Merge PR 203 on a green CI run without a fourth check, as the operator answered; trunk (fcbda63, then f6ff05b with PR 207) merged into the branch first, both merges clean.
**Driver:** the operator's answer to issue 177 comment 8185300405, verbatim "Merge all three" (posted on the issue as comment 8221350138).
**Alternatives considered:** a fourth check (declined by the operator).
**Evidence:** evidence/merge-main-green.txt (195 passed after both merges).
**Artifacts touched:** decisions/decision-log.md, evidence/merge-main-green.txt
