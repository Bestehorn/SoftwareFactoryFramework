# Verifier report 02 — issue #182 (tier M), head 88ef5c4, after rework 1

Verdict: REFUTED F8 F9. F1 to F4 are resolved. Every mutant was restored with `git checkout -- <file>` and
`git status --porcelain` was empty after each; the only change this verification leaves in the worktree is this file.

## 1. Whole-suite verdict (CI)

`wait-run 52599067638`: `{"run_id": 52599067638, "status": "completed", "conclusion": "success"}`; `head_sha`
`88ef5c495fac06d2d72e66ac91eaa7768c28ba09` = `git rev-parse HEAD`; base `fcbda63`, the head's merge base, so the checkout
`HEAD is now at 9ca38e1 Merge 88ef5c4… into fcbda63…` holds the head's tree. `get-jobs`: forge, forge-gitlab, verify
(tests, types, lint, security), installer-e2e (ubuntu-latest, windows-latest), report: all `completed success`.

- verify (tests): `testpaths: src/hooks/tests, src/payload/test, test`, `8798 passed in 232.16s (0:03:52)`, no SKIPPED
  or xfail line. Round 1's uncovered `hooklib.py` 1055-1056 and `framework_settings.py` 1775-1778 are no longer listed.
  `test_framework_root.py` misses only 191, 624, 778, 793-794: test-side fallbacks; the refusal lines 776-777 ran.
- installer-e2e ubuntu: `test/e2e_installer/e2e_framework_root.py ....`, `12 passed in 7.98s`; windows:
  `test\e2e_installer\e2e_framework_root.py ....`, `12 passed in 24.68s`.

## 2. Rebase

`git range-diff 369a602..7827886 fcbda63..88ef5c4`: all 11 commits `=` (patch-identical). The numstats of
`369a602..7827886` and `fcbda63...88ef5c4` are identical (`git diff --no-index` exit 0, no output): 72 files = the 69 of
`369a602..6fb58cc` plus the rework's 3 new evidence files. Nothing was dropped.

## 3. Mutants (Windows host, `scripts/run_tests.py`, named files)

| Id | File: edit | Run | Result | Failure line |
|---|---|---|---|---|
| F1 | hooklib `framework_stale_cached`: `CACHE_KEY_MARKER` of `project_dir` | test_framework_root | KILLED, 2 failed 22 passed | `the-root-moves-to-a-new-release: the second read answers v2026.01.02 … not v2026.03.02` |
| F1' | same: key = root marker + project marker | `-k freshness_cache` | KILLED, 1 failed 1 passed | `only-the-target-s-marker-moves: … after the checks ['v2026.01.02', 'v2026.01.02']` |
| F2a | gate_issue_loop: `_wrapper_verdict` root and `_delivered_by_queue` settings from the project | test_framework_root | KILLED, 2 failed 22 passed | `the-root-names-the-steward: the loop gate started []`; the other row started `…target/scripts/github_wrapper.py` |
| F2a' | interpreter alone from the project | `-k hand_off` | KILLED, 1 failed 1 passed | `started [StartedProcess(interpreter=…/target/venv/Scripts/python.exe` |
| F2a'' | `cwd=str(root)` | `-k hand_off` | KILLED, 1 failed 1 passed | `cwd=…/root` where `…/target` is expected |
| F2b | gate_issue_loop: no `marker_dir=ctx.framework_root` | test_framework_root | KILLED, 1 failed 23 passed | `does not hold 'this checkout runs v2026.01.02.' after the checks read ['v2026.01.01']` |
| F3 | framework_settings `framework_roots`: `except OSError: raise` | test_framework_settings | KILLED, 1 failed 119 passed | `an unreadable root record raised PermissionError ([Errno 13] …), not FrameworkRootError` |
| F3' | message without the `OSError` text | `-k unreadable_root_record` | KILLED | `the OSError's text is not named: …framework-root.json: cannot be read` |
| F3'' | always names `<start>/.git` | `-k unreadable_root_record` | KILLED | `the record …framework-root.json is not named: …target\.git: cannot be read: …` |
| F4 | hooklib `framework_root`: `except (OSError, ValueError): raise` | test_framework_root | KILLED, 1 failed 23 passed | `… gives PermissionError(…), not …target` |
| S | gate_merge_steward: settings of `ctx.project_dir` | test_framework_root, test_delivery_gates | KILLED, 4 failed 143 passed | `merge-steward did not read the third directory's steward` |
| M6 | hooklib `framework_follow_verdict`: `live_unparked_runs` without `framework_root` | the 11 gate suites | **SURVIVED**, 497 passed | F8 |
| M9 | `wrapper_text` without `framework_root`: gate_issue_loop (4 sites), gate_reinject (1) | the 11 gate suites | **SURVIVED**, 497 passed | F9 |
| M6+M9 | both together | test_dispatcher, test_framework_root_agreement | **SURVIVED**, 104 passed | F8, F9 |

The 11 gate suites are every hook suite that imports `gate_issue_loop` or `gate_reinject`: test_delivery_gates,
test_framework_follow, test_framework_root, test_framework_update_line, test_gate_overblock, test_reinject,
test_reinject_resume, test_round3, test_session_verdict, test_stop_gates, test_unpinned_fixes. The E2E script drives
PreToolUse only. Each kill is an `E   AssertionError` on the behaviour, not a load error.

## 4. Vacuity judgement

The rework's tests are not vacuous. Each one asserts what D5, D4 or D3 states, each parametrised pair pins both
directions, and the five alternative wrong implementations (F1', F2a', F2a'', F3', F3'') all die. The stand-ins:

- `framework_stale`: replaces only the three git calls and reads the marker of `marker_dir or project_dir`, as the real
  one does. The cache key, the cache file and the forwarding of `marker_dir` are real code. The no-recheck row proves
  the cached path ran, which also proves `refs_fingerprint` was not None.
- `subprocess` in `gate_issue_loop`: replaces only the process start. The gate itself computes the wrapper, the
  interpreter, the settings (the root's real accessor and `config/framework.json`) and the cwd.
- `Path.read_bytes`: refuses the record alone. `assert refused` proves the read was reached, and the payload stand-in
  sets `filename` as `open()` does.
- `framework_follow_verdict` (the F2b test, `**kwargs`, answers FOLLOW): hides the gate's `framework_root` argument. No
  other test covers that argument (F8).

Neither the rework nor the branch adds a skip, xfail, `importorskip` or `assume`. The branch's tests remove no `assert`
line; the one `-` hit in 88ef5c4 is a docstring line that was reworded. My re-runs confirm the rework-1 red captures.

## 5. Findings

- F1, F2, F3, F4: FAILED-TO-REFUTE. Commit 88ef5c4 resolves them.
- **F8 REFUTED AC-1.2** ("SHALL look for the clone's live runs there"). In D5, `framework_follow_verdict` gains
  `framework_root`. It is the only production caller of `live_unparked_runs`, and the loop gate and the reinject gate
  are its only callers. No test calls it with `framework_root` (Grep over `src/` and `test/`), so M6 survives 601 tests (497 + 104).
  `hooklib.framework_follow_verdict` answers HOLD only when the runs it reads are non-empty. Under M6, a configured
  target with a contract change and a live run registered under the root reads the target's empty registry and answers
  FOLLOW where HOLD is due. My round 1 did not run this mutant.
- **F9 REFUTED AC-1.3** (the wrapper from `<framework root>/scripts/`). In D5, `wrapper_text` gains `framework_root`,
  and the loop gate's freshness, hand-off, landed and brake messages and the reinject gate's follow lines pass
  `ctx.framework_root`. `test_delivery_gates.test_wrapper_text_names_the_wrapper_under_the_root` calls `wrapper_text`
  directly, and no gate-level test reads the named wrapper, so M9 survives 601 tests (497 + 104). Without the argument,
  `wrapper_text` names `project_wrapper(project_dir)`, which is the target's `scripts/` wrapper or `WRAPPER_PLACEHOLDER`.
  My round 1 did not run this mutant.
- F5, F6: unchanged, no refutation. F7: the findings-ledger row "run_checks tests workers" exists, per DL-027.

REFUTED F8 F9
