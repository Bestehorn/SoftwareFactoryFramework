# Test architect: tasks review, iteration 01 (#182)

## Findings

### C1 — `test/test_layout.py` is no named regression reader of any wave
Severity: C
Location: tasks.md § preamble ("Green runs follow `git add` …")
Defect: the Grep rule ("each `test/test_*.py` that names a file the wave changes") never selects `test/test_layout.py`, which names no changed file but reads every tracked file (`live_text_files`) and fails on a framework path a new module or a docs edit names that does not exist; T1, T9, T16, T17 and T24 add or edit such files.
Proposed-edit: after "(a Grep for the changed file names)" add "and `test/test_layout.py`, which reads every tracked file the wave adds".

### C2 — T20 leaves a false comment in `github_wrapper.py`
Severity: C
Location: tasks.md § T20
Defect: the comment above `import framework_settings` calls the accessor the one "which only the delivery verbs read (issue #91 D9)"; once `main` calls `framework_roots` (AC-4.2, T13's counting case) every verb reads it.
Proposed-edit: append to T20 "; the comment above `import framework_settings` restated: every verb reads it through `framework_roots`".

### D1 — T17's Red names the second failing assertion
Location: tasks.md § T17
Defect: after wave 1 the root's `gate_claim.run` still calls `lib.project_wrapper(project)` on the target, finds no `target/scripts/*_wrapper.py` and returns `lib.allow()` before any `_no_verdict`, so step 3's standard-error assertion, which design § End-to-end check lists before the decision line, fails first.
Proposed-edit: "Red (after wave 1): step 3's standard error holds no `claim-before-worktree: no verdict for issue #7`, and no `NO_VERDICT` line is under `root/.claude/agent-state` (the root's gate finds no wrapper in the target and allows silently)."

### D2 — T3's Red holds for one build of the row only
Location: tasks.md § T3
Defect: "the Stop counter is in the target" holds when the row starts `root/.claude/hooks/hooks.py` directly; through `_spawn` (today's `LAUNCHER`) with no dispatcher in the target, today's run exits 0 and writes no counter at all.
Proposed-edit: "Red: no counter under the root's agent state (today's `_degraded_stop` keys it on `CLAUDE_PROJECT_DIR`)."

### D3 — T23 claims E2E step 4, which holds before T23
Location: tasks.md § T23
Defect: `memory_compile.ROOT` is `Path(__file__).resolve().parents[1]`, so `root/scripts/memory_compile.py ledger add` from the target writes `root/docs/findings-ledger.md` today; step 4 is green at T17's red capture and is no red for T23 (T16 is).
Proposed-edit: T23 "— Depends: T16 (red captured) — Validates: as T16".

## The conductor's checks (no finding)

- **New files against the manifests.** `toolchain_manifest.py` lists `git ls-tree … refs/tags/v2026.12.26` over `INSTALLABLE_TREES`, a tree with none of the new files, so `test/test_toolchain_manifest.py` stays green now. A `not_installed` entry for `src/payload/test/test_memory_compile_root.py` must NOT be added in this change. `derive` drops an entry whose path the release lacks (`test_entries_whose_path_left_the_release_are_dropped_and_reported`), so `test_regenerating_the_committed_manifest_reproduces_it` would fail. Design § Documentation to update rightly leaves it to the promotion.
  - `test_toolchain_integrity.py` iterates `files` only.
  - In `test_framework_install_layout.py`, the `src/hooks/` rows (claude, kiro) map `src/hooks/tests/test_framework_root.py` without a collision, and no `shared` row names a new payload file.
  - `test_layout.test_python_lives_only_in_src_test_and_scripts` accepts all four new paths.
  - `test/cdk/test_boundaries.py` and `test_mypy_baseline.py` read the new `src/` modules and are named readers.
- **Waves.** No two tasks of one wave own the same file.
  - T18 takes `hooklib.py` after T5. T24 takes `framework_settings.py` and `hooks.py` after T6 and T7, and `memory_compile.py` and `framework_update_check.py` after T23 and T19. Both are valid: `spec-phase-implement.md` step 3 commits each wave, only TEST authors start during the previous green run, and T24 is DOC with "Depends: wave 2".
  - Every D5 reader and every caller lives in T18's five files.
  - `CREDENTIALS_FILE`, `GIT_CONFIG_FILE`, `STEWARD_SCRIPT` and `_read_settings` are in T20's two files.
- **E2E.** The `installer-e2e` job of `.github/workflows/ci.yml` runs `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` with `os: [ubuntu-latest, windows-latest]`, and `test/e2e_installer/pytest.ini` collects `e2e_*.py`.
  - After wave 1 the test is red on an assertion (D1).
  - When green, the wrapper refuses with `EXIT_REFUSED = 2`, not `UNCLAIMED_CODE = 3`, so the gate logs `NO_VERDICT` and does not block.
- **Captures.** The brace lists and `\` continuations are bash syntax. Every command goes through `scripts/run_tests.py`, with the bounded default or `--workers 1`, and a directory target holds a suite slot (`needs_slot`). A mixed run resolves to `pyproject.toml` (`--import-mode=importlib`), as CI's `tests` leg does.
- **Red mechanisms.** Every helper a task extends exists today: `_install`, `_spawn`, `run_main`, `arena`, `ACCESSOR_SOURCES`, `call_main`, `enter_project`, `gitlab_wrapper_fixtures.run_main`, `make_world`, `run_steward_main`, `isolate`, `_load_by_path`, `FixtureGit`, `child_environment`, `CHILD_ENVIRONMENT_REMOVED` and `UpdateProject.identity`. None of the four new modules exists yet.
  - Each Red is an assertion in the test body (judged by `red_for_right_reason.judge`).
  - T2's no-backslash assertion passes today, because today's `LAUNCHER` holds no backslash. The preamble's rule for passing rows allows that.

## Coverage

| Criterion | Test task(s) | Status |
|---|---|---|
| AC-1.1 | T1, T2, T17 | COVERED |
| AC-1.2 | T3, T9, T10, T17 | COVERED |
| AC-1.3 | T9, T11 | COVERED |
| AC-1.4 | T9, T10, T11 | COVERED |
| AC-1.5 | T9, T10, T11 | COVERED |
| AC-2.1 | T4, T13, T14, T15, T16, T17 | COVERED |
| AC-2.2 | T13, T14, T15, T16 | COVERED |
| AC-2.3 | T12 | COVERED |
| AC-2.4 | T1 | COVERED |
| AC-3.1 | T4, T12, T13, T14, T15, T16 | COVERED |
| AC-3.2 | T1 | COVERED |
| AC-3.3 | T1 | COVERED |
| AC-4.1 | T3, T9 | COVERED |
| AC-4.2 | T4, T12, T13, T14, T15, T16 | COVERED |
| AC-4.3 | T1 (Linux rows in CI, T25) | COVERED |
| AC-5.1 | T17 (both runners, T25) | COVERED |
| AC-5.2 | T17 (both runners, T25) | COVERED |
| UB-1 | T4, T15, T16; the regression readers | COVERED |
| UB-2 | T2, T11 | COVERED |
| UB-3 | T2 | COVERED |
| UB-4 | T9 | COVERED |
| UB-5 | T1 | COVERED |

22 COVERED, 0 GAP.

Verdict: READY
A=0 B=0 C=2 D=3
