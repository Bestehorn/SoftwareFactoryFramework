# Verifier report 03 — issue #182 (tier M), head 66af83a, after rework 2

Verdict: REFUTED F10 F11 F12 F13 F14 F15. F8 and F9 are resolved. Each mutant was an exact text replacement, restored
with `git checkout -- <file>`; `git status --porcelain` was empty after each, HEAD is still `66af83a`, and this file is
the only change left in the worktree.

## 1. CI

`wait-run 52606134038`: `{"run_id": 52606134038, "status": "completed", "conclusion": "success"}`. Its `head_sha`
`66af83a96bb4fd0261e03f49a19f40f8f3d33098` equals `git rev-parse HEAD`, and the checkout log reads `HEAD is now at
9563ae1 Merge 66af83a… into fcbda63…`. `get-jobs`: forge, forge-gitlab, verify (lint, types, security, tests),
installer-e2e (ubuntu-latest, windows-latest) and report all ended `completed success`. verify (tests) printed
`8812 passed in 229.68s (0:03:49)`, with no SKIPPED or xfail line. installer-e2e printed
`test/e2e_installer/e2e_framework_root.py ....`, `12 passed in 8.05s` on ubuntu and
`test\e2e_installer\e2e_framework_root.py ....`, `12 passed in 29.33s` on windows.

## 2. Mutants

All runs were on Windows through `scripts/run_tests.py`, with named files only. "Gate" means the 11 suites of report
02, which now hold 511 tests. Each kill failed on an `E   AssertionError` about the behaviour (P24 on `DID NOT RAISE
FrameworkRootError`); none failed on a load error. Results read failed/passed.

| Id | Edit | Run | Result |
|---|---|---|---|
| M6 | follow verdict: `live_unparked_runs` without `framework_root` | test_framework_root | KILLED 4/34 |
| M9 ×5, all | `wrapper_text` without `framework_root`, each site alone, then all 5 | same | KILLED 2/36 each; 10/28 |
| H4, H5, H10 | gate_reinject: `project_dir=ctx.framework_root` in the verdict, the freshness check, the follow lines | root, reinject | KILLED 1/71, 2/70, 1/71 |
| H20, H6, H7 | gate_reinject verdict without `framework_root`; `contract_version` and the update marker from the project | same | KILLED 2/70, 8/64, 2/70 |
| H8, H12 | `wrapper_text` always absolute; `trunk_push(..., ctx.framework_root, ...)` | root, delivery (+ follow) | KILLED 1/270, 1/160 |
| H18, H17 | `framework_root` via `_git_dir_noexec`; `LAUNCHER` with `c=g;` | agreement (+ root or dispatcher) | KILLED 1/109, 1/103 |
| H13, H15, H16 | `_launch_form`, `_is_dispatcher_entry`, `_launch_event` take `LAUNCHER` only | test_dispatcher | KILLED 2/30, 2/30, 1/31 |
| P1–P5 | both `STEWARD_SCRIPT` unbound; github settings and `.git/config` roots; gitlab token from cwd | delivery, compat | KILLED, 1–2 fail each |
| P6–P8 | `LESSONS`, `FOR_LLM` under the target; `CLAUDE_MD` under the root | memory_compile_root | KILLED 1/5 each |
| P11, P12 | merge_steward `Git(cwd=roots.framework)`; `config = CONFIG_PATH` | test_merge_steward | KILLED 1/252 each |
| P13–P18b | run_checks: 7 framework paths not under `framework` | test_run_checks | KILLED, 1–2 of 35 fail |
| P19, P21, P22, P24 | `framework_roots`: `record=None`; `commondir` ignored; refusal without `{value}`; part-ending test dropped | settings, agreement, run_checks, mc_root | KILLED 2/153, 1/191, 3/158, 4/188 |
| **H1** | gate_issue_loop `_freshness_message`: `framework_follow_lines(project_dir=ctx.framework_root` | gate | **SURVIVED 511** |
| **H2** | gate_issue_loop: `framework_follow_verdict(project_dir=ctx.framework_root,` | gate | **SURVIVED 511** |
| **H3** | gate_issue_loop: `framework_stale_cached(project_dir=ctx.framework_root,` | gate | **SURVIVED 511** |
| **H19** | gate_issue_loop: `session=sid, framework_root=ctx.framework_root` → `session=sid` | gate | **SURVIVED 511** |
| **P9** | memory_compile `_bind_roots`: `RULES_DIR = roots.framework / RULES_RELATIVE` | mc_root, corpus, layout; E2E | **SURVIVED 81; 4** |
| **P10** | `ARCHIVE = roots.target / ARCHIVE_RELATIVE` | same | **SURVIVED 81; 4** |
| **P23** | framework_update_check `main`: `record_source(root=working,` | update_check, its e2e, update_issue, settings | **SURVIVED 501** |
| **P25** | `_git_directory`: no `gitdir:` → `raise FrameworkRootError(...)` in place of `return None` | 9 payload suites, agreement | **SURVIVED 1465** |
| H11, H14, P20 | equivalent mutants (§3) | — | no finding |

## 3. Vacuity judgement

The rework-2 tests are not vacuous: no skip, xfail, `importorskip` or `assume`, and `parametrize` is the only mark.
The stand-ins hide nothing:

- `stand_in_verdict_git` takes the place of `_git_bytes`, which `_git_output` also calls, so it covers all three git
  calls of the verdict and nothing more. `live_unparked_runs` reads real registry files. The direct row asserts the
  exact `FollowVerdict` both ways, and that the git directories are non-empty and all the target's.
- `session_start` replaces `_git`, which serves `git status` only.
- `ProcessRecorder(returncode=4)` drives the refusals. The site rows assert the message head and an exact
  `[expected]` wrapper list, with and without a target wrapper.

The loop-gate rows hide F10 and F11. Their `framework_stale` stand-in ignores `project_dir`. They record the
`_git_bytes` directories but never assert them. The brake row is acknowledged, and the freshness row is DIVERGED, so
neither reaches HOLD.

The equivalent mutants:

- H11: a recomputed `framework_root` reads the same files and gives the same path.
- H14: `PREVIOUS_LAUNCHERS[0]` contains `'hooks.py'`, so the existing check still matches.
- P20: after the printable-ASCII test, the only whitespace `strip()` can remove is a space.

## 4. Findings

- F8, F9: FAILED-TO-REFUTE (resolved). My re-runs match evidence/red/rework-2.txt: 7 of 7 killed, same counts.
- **F10 REFUTED AC-1.5** (D5: every git call, and "the follow command `framework_follow_lines` prints", stays in the
  project directory). `framework_follow_lines` prints `git -C "{project_dir}"`; `framework_stale` and the verdict
  run their git in `project_dir`. With the loop gate passing the root instead:
  - H1: its FOLLOW refusal tells the agent to fast-forward the root;
  - H2: the verdict reads the root's HEAD and working tree;
  - H3: it judges the root's own trunk, which D5 leaves to #185.

  Each survives 511 tests. The reinject gate's twins H4, H5 and H10 die in test_reinject's rooted arena.
- **F11 REFUTED AC-1.2** (the live runs are read under the root). The F8 fix is tested directly and through
  gate_reinject (H20 is killed), but not at the loop gate: H19 survives 511. A run live only under the root then
  gives FOLLOW and a refusal at Stop, where HOLD (logged and allowed) is due.
- **F12 REFUTED AC-2.2** (`memory_compile` measures the target's `CLAUDE.md` and `.claude/rules/`). `report`
  measures `CLAUDE_MD` plus the rules under `RULES_DIR`. No test places a rules file in either directory, so P9
  survives 81 tests and the E2E.
- **F13 REFUTED AC-2.1** (D7: `ARCHIVE` under the root). `ARCHIVE` receives the rolled ledger and lessons months and
  the rule incidents, and `search` reads it. Under P10 all of that lands in the target's `docs/archive`, and 81 tests
  and the E2E pass.
- **F14 REFUTED AC-2.1** (D7: `record_source` acts on the root). `record_source` writes `update.source_url` through
  `framework_settings.set_value(root=...)`. Under P23 the target gets a `config/framework.json` of its own; 501 tests
  pass.
- **F15 REFUTED UB-1** (D1: a `.git` file without `gitdir:` is not configured). CI coverage of `framework_settings.py`
  misses 1694, `_git_directory`'s `return None`. P25 makes every listed script refuse there and survives 1465 tests.

REFUTED F10 F11 F12 F13 F14 F15
