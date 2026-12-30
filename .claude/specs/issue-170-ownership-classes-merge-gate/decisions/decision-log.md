# Decision Log

## DL-001 — 2026-12-29T16:50:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier L, kept as one issue. The gate's replacement of `gate_toolchain_paths` in this repository is deferred to #169, because this repository has no lock yet.
**Driver:** The issue rates itself L. Each part needs the class record the first part adds. `config/framework-lock.json` is absent here (code research), and #168 UB-4 keeps `gate_toolchain_paths` refusing.
**Alternatives considered:** Split into three issues (classes and plan/apply; structured entries; the gate). Rejected: the issue is already scoped as one L, and a split adds three cycles over shared records.
**Evidence:** `tmp/issue-170.md` (Tier line, Work items); `src/payload/scripts/framework_installer/lock.py` `LOCK_PATH`; `.claude/specs/issue-168-installer-engine/requirements.md` UB-4.
**Artifacts touched:** `prompt.md`, `qa_log.md`

## DL-002 — 2026-12-29T16:50:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The open question "is the tolerant class for Kiro agents still needed" is settled as yes while the shipped Kiro agents are V2, and is not asked. The gate's refuse-or-warn question is asked as Q-001; the spec is written for the recommended answer, refuse.
**Driver:** `continuous-work.md`: a choice that precedent settles is decided, not asked. Kiro 2.37+ rewrites V2 agents in place (November report §4.2), the descriptors are still V2, and #131, which converts them, is open. #95 Q-001 offered refuse or warn and was answered only with a deferral.
**Alternatives considered:** Drop tolerant, since `update.txt` step 5 takes the descriptors verbatim. Rejected: a Kiro rewrite would then make every update a conflict.
**Evidence:** `docs/reports/framework-self-update-2026-11-29.md` §5.5 (the tolerant row); `clients/kiro/agents/issue-work-orchestrator.json` `toolsSettings`; `.claude/specs/issue-95-framework-update-command/qa_log.md` Q-001; `docs/findings-ledger.md` row `update paths gate`.
**Artifacts touched:** `prompt.md`, `qa_log.md`

## DL-003 — 2026-12-29T16:53:16Z — spec-author — phase:REQUIREMENTS

**Decision:** A locked file whose lock records no class takes the class `managed`, whose plan and apply rules are #168's categories, so an update of a lock written before classes behaves as today (UB-3).
**Driver:** The brief's unchanged-behaviour clause for a lock without classes; the first update that brings classes is run by the old installed engine (`prompt.md`, Facts, "The lock").
**Alternatives considered:** Take the target layout's class for an unclassed file. Rejected: a file the old engine left changed would be merged or skipped with no recorded base or owner.
**Evidence:** `src/payload/scripts/framework_installer/planning.py` `locked_category`, `added_category`; `.claude/specs/issue-168-installer-engine/requirements.md` AC-4.5, AC-5.2.
**Artifacts touched:** `requirements.md`

## DL-004 — 2026-12-29T16:53:16Z — spec-author — phase:REQUIREMENTS

**Decision:** Classes cover every framework file (the shared files and the structured files `.claude/settings.json`, `CLAUDE.md`, `.gitignore` included), a locked file is acted on by its lock's class, and a structured file enters the lock at its first `apply`, never at `install`.
**Driver:** Issue #170 Goal "a class per installed file"; the structured files the ask names lie outside `.claude/` and `.kiro/`; `own` must survive an update (issue AC-4); the brief's clause that `install` of a fresh project stays unchanged.
**Alternatives considered:** Classes for `.claude/` and `.kiro/` files only. Rejected: `CLAUDE.md` and `.gitignore` are structured by the ask, and shared files would need a second rule.
**Evidence:** `tmp/issue-170.md` Ask and Work items; `docs/reports/framework-self-update-2026-11-29.md` §5.5; `src/payload/scripts/framework_installer/layout.json` `rows`.
**Artifacts touched:** `requirements.md`

## DL-005 — 2026-12-29T16:53:16Z — spec-author — phase:REQUIREMENTS

**Decision:** The managed conflict is the existing `changed since install` category; a merged or structured file that `apply` computes is the new plan category `merge`; a merge with a conflict leaves the copy as it was, is printed `conflict` by `apply` and is left to the update run's merge.
**Driver:** Issue AC-1 and AC-2; #168 UB-3 routes a changed file to `prompts/update.txt` step 5; a merged file written with conflict markers would not be named by `verify --offline` (UB-6).
**Alternatives considered:** Write git's conflict markers into the file. Rejected: a committed marker would pass CI. A `conflict` category in `plan`. Rejected: `plan` does not merge.
**Evidence:** https://git-scm.com/docs/git-merge-file (exit status: the number of conflicts); `src/payload/scripts/framework_installer/verifying.py` `check_offline`; `prompts/update.txt` `## Task` step 5.
**Artifacts touched:** `requirements.md`

## DL-006 — 2026-12-29T16:53:16Z — spec-author — phase:REQUIREMENTS

**Decision:** Q-001's dependency is one criterion, AC-8.3 (the refuse decision); the message naming the routes, the resolution and the allowances hold under either answer. The write tools are `gate_toolchain_paths.TOOLS` and Kiro's `fs_write` and `write`; a lock the gate cannot read allows the call.
**Driver:** `prompt.md` open question 1 ("A different answer changes AC-5's wording and the gate's decision only"); `qa_log.md` Q-001; the pre-tool-use policy fails open.
**Alternatives considered:** Mark AC-8.2 to AC-8.5 as depending on Q-001. Rejected: they do not change with the answer.
**Evidence:** `.claude/hooks/gate_toolchain_paths.py` `TOOLS`, `_manifest`; `src/hooks/hooks.py` module docstring, "Decision semantics"; https://kiro.dev/docs/cli/v3/migration-guide/ ("Accepted CLI 2.x names").
**Artifacts touched:** `requirements.md`

## DL-007 — 2026-12-29T16:53:16Z — spec-author — phase:REQUIREMENTS

**Decision:** Overlays apply to the installed content of every class the engine writes, managed included, after the row's rewrite in the lock's order; an overlay that no longer applies makes the path `changed since install`; the parameter placeholder's form is the design's.
**Driver:** Issue AC-5 names the overlay route for a managed file, which exists only if `apply` writes a managed file with its overlays; the Goal "an update must keep a project's customisations".
**Alternatives considered:** Overlays on merged files only (the wording of issue AC-2). Rejected: no overlay route for a managed file. Dropping an overlay that no longer applies. Rejected: it reverts the customisation silently.
**Evidence:** `src/payload/scripts/framework_installer/layout.py` `apply_rewrite`; `docs/reports/framework-self-update-2026-11-29.md` §5.5, the Overlays paragraph.
**Artifacts touched:** `requirements.md`

## DL-008 — 2026-12-29T16:53:16Z — spec-author — phase:REQUIREMENTS

**Decision:** The end-to-end check also runs the project's installed hook dispatcher on the managed file, refused off an update branch and allowed on it (AC-10.4).
**Driver:** `always-test-e2e.md`: every change to runtime behaviour ships an automated end-to-end check, and the gate is runtime behaviour.
**Alternatives considered:** The gate proven by unit tests alone. Rejected by that rule.
**Evidence:** `test/e2e_installer/e2e_installer.py` `HOOKS_SOURCE` (the fixture releases ship `src/hooks/`); `.github/workflows/ci.yml` job `installer-e2e`.
**Artifacts touched:** `requirements.md`

## DL-009 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** The lock gains the optional members `classes`, `reasons`, `overlays` and `framework_entries` under `format` 1, each written only when not empty; the checksum file is unchanged, its line per `files` key being a merged file's base digest (D1).
**Driver:** Brief choice 1; #171 D1's precedent for `held_releases`; `test_lock_holds_no_url_or_hex` forbids digests in the JSON.
**Alternatives considered:** A format bump (older engines refuse the lock); a separate classes file; base digests as extra checksum lines (breaks `sha256sum --check`).
**Evidence:** `src/payload/scripts/framework_installer/lock.py` `_check_format`, `render_lock`; `.claude/worktrees/issue-171/.claude/specs/issue-171-rollback-hold-in-lock/design.md` D1.
**Artifacts touched:** `design.md`

## DL-010 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** A release carries a file's class as an optional row member `class` (managed, merged, seeded, tolerant), and the framework entries as three files under `templates/framework-entries/` named by a new optional top-level layout member `structured` (D2, D3).
**Driver:** Brief choice 2; #168 D6 keeps the structured files out of the rows; an older engine must read the release as today.
**Alternatives considered:** Structured files as rows (an older engine installs them as managed and refuses duplicate targets); entries as engine constants (lag a release); parsing the setup prompts at run time.
**Evidence:** `src/payload/scripts/framework_installer/layout.py` `_row`, `_rows`, `parse_layout`, `_shared_target_problems`; `templates/README.md` "Conventions".
**Artifacts touched:** `design.md`

## DL-011 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** The release's settings permissions are only the Part 5.1 rules that no project tailors away; the AWS/CDK and MCP rules stay project entries.
**Driver:** AC-4.1 writes every framework entry of the target, so a tailored-away rule shipped as a framework entry would return at every update.
**Alternatives considered:** A `group` on each entry (no `aws` group exists); shipping the whole Part 5.1 baseline.
**Evidence:** `prompts/setup-claude.txt` Part 5.1 "Tailor to the project"; `src/payload/scripts/framework_installer/layout.json` groups.
**Artifacts touched:** `design.md`

## DL-012 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** Entries are identified by key, not by whole text: a permission by its list and rule, the dispatcher hook group by its event, a `CLAUDE.md` section by its heading, a `.gitignore` line by itself; where the copy and the target share an identity the file holds the target's entry (D4).
**Driver:** Brief choice 2 ("how an entry is identified"); AC-4.1 is otherwise unsatisfiable for an edited framework entry without a duplicate.
**Alternatives considered:** Identity by whole text (duplicate `## Always` sections, doubled dispatcher); markers around framework blocks (the setup prompts write none).
**Evidence:** `src/hooks/hooks.py` `_is_framework_entry`, `registration_block`; `prompts/setup-claude.txt` Part 8.1, PART 3.
**Artifacts touched:** `design.md`

## DL-013 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** `apply` merges with `git merge-file -p -q <current> <base> <other>` on temporary files through `IsolatedGit.run` (exit 0 clean, 1 to 127 conflict, else error); a base whose digest is not the recorded one is a conflict (D6).
**Driver:** Brief choice 3; AC-3.2, AC-3.3; an overlay added to an already changed merged file would otherwise be dropped silently.
**Alternatives considered:** `--object-id` (the blobs are in the cache, not the project); `difflib` (no three-way merge); merging over the mismatched base.
**Evidence:** https://git-scm.com/docs/git-merge-file (DESCRIPTION, EXIT STATUS); `src/payload/scripts/framework_installer/git.py` `IsolatedGit.run`, `GitResult`.
**Artifacts touched:** `design.md`

## DL-014 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** Overlays are a lock list of `{path, kind, ...}` objects of the kinds `replace`, `front-matter`, `parameter` and `exclude`; the parameter placeholder is `{{name}}` (D7).
**Driver:** Brief choice 4; AC-7.1, AC-7.2; DL-007 left the placeholder form to the design.
**Alternatives considered:** `${name}` or `<name>` (both occur in shipped shell and Markdown text); one object per path holding a list (loses the cross-path lock order).
**Evidence:** `templates/README.md` "Conventions" (`{{PLACEHOLDER}}`); `src/payload/scripts/framework_installer/layout.py` `apply_rewrite`.
**Artifacts touched:** `design.md`

## DL-015 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** The plan's precedence puts `project` and a present `seeded` file before AC-7.3's unapplied-overlay rule, so a present seeded file is never named.
**Driver:** AC-5.1 ("whatever the target release holds") and AC-7.3 both claim a present seeded file with an overlay that does not apply.
**Alternatives considered:** AC-7.3 first (contradicts AC-5.1).
**Evidence:** `requirements.md` AC-5.1, AC-5.2, AC-7.3; `src/payload/scripts/framework_installer/planning.py` `make_plan`.
**Artifacts touched:** `design.md`

## DL-016 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** `own` is `OwnCommand(Command)` with refusals `(RefusedError, NoLockError)`, writes the lock JSON alone and commits nothing (D9).
**Driver:** Brief choice 5; AC-5.3, AC-5.4; #168 D10's statuses.
**Alternatives considered:** Refusing `own` off an update branch (the gate sends an issue worker there from its own branch).
**Evidence:** `src/payload/scripts/framework_installer/commands.py` `Command.outcome_of`, `InstallCommand.refusals`; `cli.py` `EXIT_BY_OUTCOME`.
**Artifacts touched:** `design.md`

## DL-017 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** The gate finds the containing worktree by a file-system walk and reads the branch from `HEAD` through `lib._git_dir_noexec`, asking git only for a reftable `HEAD` stub; every read it cannot make allows; Q-001 is the one function `judged_decision` (D12).
**Driver:** Brief choice 7; AC-8.2, AC-8.5; DL-006; the reftable format's `HEAD` stub names no branch.
**Alternatives considered:** `git rev-parse` on every write call (a process each time, a directory that must exist); judging by `ctx.project_dir`'s branch (AC-8.2 judges the target's worktree).
**Evidence:** `src/hooks/hooklib.py` `_git_dir_noexec`, `_git`; `.claude/hooks/gate_toolchain_paths.py` `_branch`; https://git-scm.com/docs/reftable ("Backward compatibility").
**Artifacts touched:** `design.md`

## DL-018 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** Each Kiro descriptor gains a second `preToolUse` entry with matcher `fs_write`; the gate's `TOOLS` holds `fs_write` and `write`, and the Claude Code matcher comes from `tool_matcher` unchanged (D13).
**Driver:** AC-8.1; the descriptors' `tools` lists name the tool as `fs_write` or `write`.
**Alternatives considered:** One entry with matcher `execute_bash|fs_write` (the 2.x matcher is documented as names, aliases and wildcards).
**Evidence:** https://kiro.dev/docs/cli/2x-reference/ (hooks matcher); https://kiro.dev/docs/cli/v3/migration-guide/ ("Accepted CLI 2.x names"); `clients/kiro/agents/spec-author.json` `tools`; `src/hooks/hooks.py` `tool_matcher`.
**Artifacts touched:** `design.md`

## DL-019 — 2026-12-29T17:33:38Z — spec-author — phase:DESIGN

**Decision:** The end-to-end check is a new `test/e2e_installer/e2e_ownership_classes.py` run by the existing `installer-e2e` job; it reaches the structured class by `apply` of the installed release itself before the update (D15).
**Driver:** AC-10.1 to AC-10.5; DL-004 (a structured file enters the lock at `apply`, never at `install`); #168 AC-4.3 (an equal tag is not refused).
**Alternatives considered:** A third release for the first `apply` (AC-10.1 names two); extending `e2e_installer.py` (its fixture layout carries no classes).
**Evidence:** `test/e2e_installer/pytest.ini` `python_files`; `.github/workflows/ci.yml` job `installer-e2e`; `src/payload/scripts/framework_installer/commands.py` `UpdateCommand.check_order`.
**Artifacts touched:** `design.md`

## DL-020 — 2026-12-29T18:12:16Z — spec-author — phase:DESIGN

**Decision:** A structured copy that holds a target framework identity other than as one entry equal to the target's is named `changed since install` and left to the update run's merge, judged against the target's entry (D4, AC-4.2).
**Driver:** Spec review B4: replacing the entry by the target's overwrote a project's tailored `CLAUDE.md` section, against the ask's "keep a project's customisations".
**Alternatives considered:** Judging against the lock release's entry, so an untouched entry is replaced (the lock records identities only, so `plan` would read a second release); the target's entry replacing the copy's (data loss).
**Evidence:** `review/spec-review-agent/iteration-01.md#B4`; `prompts/setup-claude.txt` Part 8.1 ("MERGE (add missing sections; keep the project's content)"); `design.md` D1 `framework_entries`.
**Supersedes:** DL-012 (its clause that the file holds the target's entry for a shared identity)
**Artifacts touched:** `requirements.md`, `design.md`

## DL-021 — 2026-12-29T18:12:16Z — spec-author — phase:DESIGN

**Decision:** The gate reads a reftable `HEAD` by the exit status of its own fixed-argv `git symbolic-ref --quiet --short HEAD`: 0 a branch, 1 a detached HEAD, anything else unreadable and allowed (D12).
**Driver:** Best-practice C2 and devops C5: `hooklib._git` returns None for a failed git as for a detached HEAD, so a git failure refused the write against the fail-open policy.
**Alternatives considered:** `lib._git` with None allowed (a reftable detached HEAD would then pass, against AC-8.3).
**Evidence:** `src/hooks/hooklib.py` `_git`; https://git-scm.com/docs/git-symbolic-ref (EXIT STATUS).
**Supersedes:** DL-017 (its `lib._git` call)
**Artifacts touched:** `design.md`

## DL-022 — 2026-12-29T18:12:16Z — spec-author — phase:DESIGN

**Decision:** The tolerant rule reads the newest Kiro backup, the highest-numbered `<path>.bak.<n>` when one exists, else `<path>.bak` (D8, the glossary's "Kiro backup").
**Driver:** Best-practice A1: Kiro numbers every backup after the first, so `<path>.bak` is stale from the second rewrite on.
**Alternatives considered:** Any backup that matches (a stale match would replace a file Kiro did not rewrite).
**Evidence:** https://kiro.dev/docs/cli/v3/upgrade-agent/ ("If a backup file already exists, numbered suffixes are used (.bak.1, .bak.2, etc.)").
**Artifacts touched:** `requirements.md`, `design.md`

## DL-023 — 2026-12-29T18:12:16Z — spec-author — phase:DESIGN

**Decision:** The gate's Hypothesis property and its pin to the engine's constants live in the unshipped `test/test_gate_framework_paths_contract.py`, and the shipped `src/hooks/tests/test_gate_framework_paths.py` imports pytest and the standard library only.
**Driver:** Test-architect A1 and devops A1: every project runs `src/hooks/tests/` and has neither Hypothesis nor `src/payload/`.
**Alternatives considered:** Hypothesis as a dependency of every project (a dependency change, `dependencies.md` rule 1).
**Evidence:** `test/test_kiro_hook_commands.py` module docstring; `src/payload/scripts/run_checks.py` `hook_suite_argv`.
**Artifacts touched:** `design.md`

## DL-024 — 2026-12-29T18:32:11Z — spec-author — phase:DESIGN

**Decision:** `structured.py` keeps its own `LAUNCHER` and `DISPATCHER_PATHS`, pinned to `hooks.LAUNCHER` and `hooks.DISPATCHER_PATHS` by `test/test_framework_entries.py::test_dispatcher_recognition_is_the_hooks_one` (D4).
**Driver:** Standards review N2: the engine's copy of the dispatcher recognition was unpinned.
**Alternatives considered:** `structured.py` importing `hooks` (no module of `src/payload/scripts/` imports from `src/hooks/`, as D12's gate imports nothing from the installer).
**Evidence:** `review/standards-reviewer/iteration-02.md#N2`; `src/hooks/hooks.py` `LAUNCHER`, `DISPATCHER_PATHS`, `_is_dispatcher_entry`; a Grep of `src/payload/scripts/` for `import hooks` and `from hooks` finds no match.
**Artifacts touched:** `design.md`

## DL-025 — 2026-12-29T18:33:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The gate reads a reftable `HEAD` through `hooklib._git_bytes(args=["symbolic-ref", "--quiet", "HEAD"])` and its exit status (0 a branch, 1 detached, other or `GitCallError` allowed), not its own `subprocess.run` (D12).
**Driver:** Standards review iteration 02 N1 (a re-implementation of the library helper); best-practice N-C1 (no `--short`).
**Alternatives considered:** The gate's own fixed-argv `subprocess.run` (DL-021; duplicates `_git_bytes`).
**Evidence:** `src/hooks/hooklib.py` `_git_bytes`, `GitCallError`; `review/standards-reviewer/iteration-02.md#N1`.
**Supersedes:** DL-021 (its own `subprocess.run` and `--short`)
**Artifacts touched:** `design.md`

## DL-026 — 2026-12-29T18:52:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Design review closes at iteration 03 (all six lanes READY, A+B = 0, 0 GAP); security N-C1 (read the branch only for a judged path) is not applied, the other C/D items go to one closing pass.
**Driver:** `spec-phase-review.md` readiness gate; N-C1 changes the gate's order of work and is a C, so the frozen scope keeps D12 as reviewed.
**Alternatives considered:** Apply N-C1 (a mechanism change after the freeze, with no change to the fail-open result).
**Evidence:** `review/review-latest.md` (iteration 03); `review/security-reviewer/iteration-02.md#N-C1`.
**Artifacts touched:** `review/review-latest.md`

## DL-027 — 2026-12-29T19:20:00Z — issue-work-orchestrator — phase:TASKS

**Decision:** The PreToolUse `matcher` examples of `prompts/setup-claude.txt` Parts 6.2 and 12.2, which this change makes stale, are corrected inside task 2.9 rather than routed as a residual.
**Driver:** `issue-filing-discipline.md` branch 2 (small and clear: a literal in a file task 2.9 already owns; no design choice).
**Alternatives considered:** A findings-ledger row (leaves a shipped example wrong after this change lands).
**Evidence:** `prompts/setup-claude.txt` (two `"matcher": "Bash|executeBash|execute_bash|execute_cmd|shell"` lines); design D13.
**Artifacts touched:** `tasks.md` (task 2.9)

## DL-028 — 2026-12-29T20:55:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Task 1.1's test builds its two layout-data paths that do not exist in wave 1 (`templates/framework-entries/`, written by 2.7, and the invented source `clients/claude/settings.json`) from prefix constants, as the same file already builds `local.template` and `second-ignore.template`; the guard and the D3 paths are unchanged.
**Driver:** `evidence/red/wave-1.txt`: `test/test_layout.py::test_every_framework_path_named_in_a_live_file_exists` failed on `test_framework_installer_layout.py:230` and `:247`, so wave 1's green run could not be green before wave 2 writes the directory.
**Alternatives considered:** Move 2.7 and 2.8 into wave 1 (their tests are wave 2's 2.3, which would then never be red); narrow the guard's scope to skip test files (a guard change outside the ask).
**Evidence:** `test/test_layout.py` `resolves` and `FRAMEWORK_PATH`; `src/payload/test/test_framework_installer_layout.py` `UNKNOWN_STRUCTURED_PAIR`, `SECOND_GITIGNORE_PAIR`.
**Artifacts touched:** `src/payload/test/test_framework_installer_layout.py`

## DL-029 — 2026-12-29T21:40:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Wave 1's open implementation choices are accepted as built: the gate reads the branch only for a path the lock judges (D12 fixes no order, and every input gets the same decision); an excluded overlay path is not `unapplied`; `merge_file`'s operand-write `OSError` is a `GitCallError`; a broken target source in `structured` is a `ReleaseError` (exit 22) and a malformed copy an `EntriesError`; `parse_layout` refuses a row onto a structured target only when the member names it (UB-3).
**Driver:** the implementers' reports of tasks 1.10 to 1.14, each naming a case D4, D6, D7, D2/D3 or D12 leaves open; DL-026's declined N-C1 changed D12's text, which this leaves unchanged.
**Alternatives considered:** Re-dispatch to the opposite reading of each (no criterion, test or design sentence prefers it).
**Evidence:** `src/hooks/gate_framework_paths.py` `run`; `framework_installer/overlays.py` `overlaid`; `git.py` `ProjectGit.merge_file`; `structured.py` `union`; `layout.py` `parse_layout`; their green runs in the implementers' reports.
**Artifacts touched:** none

## DL-030 — 2026-12-29T22:05:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Task 2.11 (wave 2) replaces `structured.py`'s own three install-path constants with `layout.py`'s `STRUCTURED_*`, so the three paths are written once.
**Driver:** tasks 1.10 and 1.12 ran in one wave, so each defined the three paths (`layout.STRUCTURED_SETTINGS` and `structured.SETTINGS_PATH` and their siblings); no later task touches `structured.py`.
**Alternatives considered:** Leave both copies (a duplicate a VERIFY standards lane reports as B).
**Evidence:** `layout.py` `STRUCTURED_TARGETS`; `structured.py` `SETTINGS_PATH`, `CLAUDE_MD_PATH`, `GITIGNORE_PATH`.
**Artifacts touched:** `tasks.md` (task 2.11)

## DL-031 — 2026-12-29T22:50:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Task 1.5's test builds its two invented client paths from prefixes (as DL-028), and task 2.12 makes `test/test_layout.py`'s `tracked()` also list untracked files git does not ignore; fixed in this change, not filed.
**Driver:** `green/wave-1.txt` passed `test_every_framework_path_named_in_a_live_file_exists` while `src/hooks/tests/test_gate_framework_paths.py` was untracked; after commit `9b1b8a0` the same test fails on its lines 99 and 101 (task 2.2's report); `issue-filing-discipline.md` branch 2 (a few lines, no design choice).
**Alternatives considered:** `git add -N` before each green run (a step every wave must remember); a findings-ledger row (leaves the guard blind to every new file until commit).
**Evidence:** `test/test_layout.py` `tracked` (`git ls-files -z`); `green/wave-1.txt`; task 2.2's run "2 failed, 59 passed" naming `test_gate_framework_paths.py:99`, `:101`.
**Artifacts touched:** `src/hooks/tests/test_gate_framework_paths.py`, `tasks.md` (task 2.12)

## DL-032 — 2026-12-29T23:40:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Wave 2's open choices are accepted as built: a `framework_entries` key needs a recorded `structured` or `project` class; `render_lock` writes identities in the order the `Lock` holds them, so tasks 4.3 and 5.3 pass them sorted; `read_target` refuses a structured source missing from the tree; and the two text sentences the new `fs_write` and Write/Edit dispatch made false are corrected inside 2.9 and 2.10.
**Driver:** the reports of tasks 2.5, 2.6, 2.9 and 2.10, each naming a case D1, D3 or D13 leaves open or a sentence in the task's own file this change falsifies.
**Alternatives considered:** Sort in `render_lock` (D1 states no order; one writer ordering is enough).
**Evidence:** `lock.py` `_entry_problems`, `render_lock`; `release.py` `check_structured_source`; `clients/claude/rules/native-tools-over-shell.md` opening paragraph; `prompts/setup-kiro.txt` PART 8A.2 launcher paragraph.
**Artifacts touched:** none

## DL-033 — 2026-12-30T00:30:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The rebase onto `origin/main` `fcbda63` keeps both appended blocks of `test_framework_installer_git.py`: main's no-automatic-maintenance test first, then this change's merge-file section.
**Driver:** the one conflict hunk of the rebase, resolved by code-merge-reviewer; main's commit 6c2c179 fixes a stale `maintenance.lock` CI failure and touches neither `git.py` nor a fixture the merge-file tests call.
**Alternatives considered:** none (the two blocks are independent additions).
**Evidence:** `test_framework_installer_git.py` `test_a_fixture_repository_starts_no_automatic_maintenance`, `test_merge_file_clean_and_conflict`; the reviewer's runs "46 passed", "9 passed", "76 passed".
**Artifacts touched:** src/payload/test/test_framework_installer_git.py

## DL-034 — 2026-12-30T05:10:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Waves 3 and 4's open implementation choices are accepted as built: a numbered Kiro backup is `<path>.bak.<n>` with `n` ASCII digits and no leading zero, the highest `n` newest, else `<path>.bak`; a failed listing of a descriptor's directory is an `InstallerError` naming it; the backup helpers are module functions of `commands.py`, since `project.py` was no task's file; `make_plan` refuses a `files` path recorded `structured`; `own` also refuses a path the path rule rejects (exit 22).
**Driver:** the reports of tasks 3.3, 3.5, 3.7 and 4.3, each naming a case D5, D8 or D9 leaves open.
**Alternatives considered:** Moving the backup helpers into `Project` (a file outside wave 4's tasks; no behaviour differs).
**Evidence:** `commands.py` `newest_backup`, `restored_paths`, `OwnCommand`; `planning.py` `rule_of`; `test_framework_installer_commands.py` `test_tolerant_without_matching_backup_is_managed`, `test_own_refusals`.
**Artifacts touched:** none

## DL-035 — 2026-12-30T08:40:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Wave 5's open choices are accepted as built: a merged path is a conflict when no base exists, when the base's digest is not the recorded one, when the project copy is gone, or when `merge-file` conflicts; the judged structured paths are those the target names or the lock records in `framework_entries`, minus `project`; conflict lines print sorted; the F.1 oracles are stricter than D15 (exact `.gitignore` lines and order, the exact set of changed paths), and `PlanCommand.summary` names `merge`.
**Driver:** the reports of tasks 5.3, 5.5 and F.1, each naming a case D4, D6 or D15 leaves open or a summary text 5.3's category made false.
**Alternatives considered:** none.
**Evidence:** `commands.py` `ApplyCommand.merged_writes`, `UpdateCommand.update_plan`, `PlanCommand.summary`; `test/e2e_installer/e2e_ownership_classes.py` `test_apply_and_verify_by_class`; evidence/green/wave-5.txt "972 passed", "14 passed".
**Artifacts touched:** none

## DL-036 — 2026-12-30T11:20:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** `SectionFormat` compares a CLAUDE.md section without the blank lines that end it (`structured._closed`), so the blank line the union writes before an appended section never makes the section before it differ.
**Driver:** verify-01 spec-review C1-2 (the choice was undocumented); D4 leaves the comparison of a section's trailing blank lines open.
**Alternatives considered:** compare sections byte-exact — every union that appends a section would report the section before it as changed.
**Evidence:** `structured.py` `_closed`, `SectionFormat.value`; review/spec-review-agent/verify-01.md.
**Artifacts touched:** none

## DL-037 — 2026-12-30T11:25:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** verify-01's findings are fixed in one batch (standards B1, C1, D1; spec-review C1, D1, D2; test-architect C1; verifier F-1..F-6 by gap tests), standards C2 is declined, and security C1 and devops C1 become ledger rows.
**Driver:** verify-01 standards NOT-READY (B1 the duplicated trees check) and the verifier's REFUTED F-1..F-6 (29 surviving mutants of unexercised lines).
**Alternatives considered:** standards C2, derive `lock.IDENTITY_SHAPES` from `structured.FORMATS` — a refactor of two modules for a C finding that names no wrong behaviour, outside the frozen scope.
**Evidence:** review/*/verify-01.md; evidence/verify/REPORT-verifier.md; evidence/verify/coverage-unexercised-mutants.txt; docs/findings-ledger.md rows "update paths gate" (case) and "toolchain promotion".
**Artifacts touched:** release.py `structured_in_trees`, commands.py, gate_framework_paths.py, framework_install.py, prompts/setup-claude.txt, src/hooks/tests/test_gate_framework_paths.py

## DL-038 — 2026-12-30T04:37:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** VERIFY converges at iteration 2 with a delta of the standards lane and the verifier only; the four lanes READY in iteration 1 with no open A or B are not re-run, and the PROOF_GATE passes pending CI's whole-suite run (UB-10).
**Driver:** verify-02 standards READY (A+B 0) and verifier VERIFIED (29 mutants each killed alone); the earlier timestamps of DL-036 and DL-037 are later than the clock read at 03:53Z and are wrong by hours, not decisions.
**Alternatives considered:** re-run the full panel — the delta touches only test files and three texts those lanes found nothing in.
**Evidence:** review/standards-reviewer/verify-02.md; evidence/verify/REPORT-verifier-02.md; evidence/verify/gap-tests-mutated.txt.
**Artifacts touched:** review/review-latest.md, evidence/REPORT.md

## DL-039 — 2026-12-30T14:18:09Z — issue-work-orchestrator — phase:PR

**Decision:** Integrate by MERGING issue 171's pushed tip (226b795, which contains origin/main cc6d09e) into this unpushed branch, then merging origin/main again once PR 208 lands. A rebase was not used.
**Driver:** `git merge-tree` against 226b795 conflicts in ten installer, lock, test and map files, and 8 of this branch's 15 commits touch them. A rebase would replay the same conflicts commit by commit; one merge resolves them in one place, where the semantic review can see both lock extensions together (171's `held_releases`, this issue's classes).
**Alternatives considered:** rebase onto origin/main after 171 lands — the same ten conflicts, spread across 8 replayed commits; wait for 171's CI before starting — idle wall time.
**Evidence:** `git merge-tree --write-tree --name-only issue-171-rollback-hold-in-lock issue-170-ownership-classes-merge-gate` (10 CONFLICT lines); `git log origin/main..HEAD` (15 commits, 8 touching the conflicting paths).
**Artifacts touched:** none yet (the merge is delegated to code-merge-reviewer)

## DL-040 — 2026-12-30T15:26:55Z — code-merge-reviewer — phase:PR

**Decision:** Merge b7849de resolves the ten conflicts by keeping both sides whole. One `lock._lock_of` reads the four class records and `held_releases`, and `release_lock` passes both. The engine's dispatcher recognition follows origin/main's new launcher: `structured.LAUNCHER`, a new pinned `PREVIOUS_LAUNCHERS`, and the settings template regenerated.
**Driver:** Each side's reader built the `Lock` from a fixed field list, so either one alone dropped the other's members. `test/test_framework_entries.py` failed twice after the merge, because 6f9c41b changed `hooks.LAUNCHER` and `_is_dispatcher_entry` while the 170 side's copies kept the old text.
**Alternatives considered:** Take 171's `_lock_of` — every `read_lock` and `lock_from_bytes` loses the classes. Take 170's `read_lock` — the holds are lost. Copy only the new `LAUNCHER` — a group with the earlier launcher becomes a project entry beside the new group, so the dispatcher runs twice per event.
**Evidence:** `test_lock_with_class_records_and_holds_round_trips` fails with either reader's field list and passes merged. The "an earlier release's launcher" case of `test_customised_framework_entry_is_left_to_merge` fails without `KNOWN_LAUNCHERS`. Tests: 67, 30, 10, 407, 41, 131, 24 and 321 passed. `run_checks` lint, types and security: 5 passed, 0 failed.
**Supersedes:** none
**Artifacts touched:** lock.py, commands.py, cli.py, git.py, verifying.py, structured.py, framework_install.py, docs/forLLMConsumption.md, templates/framework-entries/settings.json.template, test_framework_installer_{lock,git,commands,structured}.py, test/test_framework_entries.py
