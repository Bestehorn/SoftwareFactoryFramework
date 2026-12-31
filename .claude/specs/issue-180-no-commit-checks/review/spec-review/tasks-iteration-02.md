# Spec review, lane spec-review, tasks iteration 02 (issue #180, tier M) — delta

Reviewed: the revised `tasks.md` (untracked on b7815c8, read whole) against `requirements.md` and `design.md` as
approved at design iteration 04, at the fix sites of iteration 01. Measured: 15,000 bytes (cap 15,000, no margin),
widest line 119 columns, LF endings.

## Iteration 01 findings

- **B1 / test-architect C2: resolved.** 0.2 leaves both D4 constants empty, 1.6 sets them, and Coverage pairs 1.2
  with 1.6. 1.2 now fails red on its assertion: neither source is empty (`src/hooks/ruff.toml`; the root
  `pyproject.toml` `[tool.bandit]` `skips = ["B101"]`). Nothing else relied on the deleted exemption. The tests
  touching 0.2's other design values (`EXIT_MODE_REFUSED`, `PIP_PACKAGES`, the three templates) go red because `main`
  and `inventory` do not use those values yet.
- **C1: resolved.** 2.3 has no D3 read and leaves the unreadable-configuration row to 3.3. 3.1 carries the
  `pyproject.toml`-directory row. AC-6.2 is in the `Validates:` of 3.1 and 3.3 and in the Coverage row.
- **C2 / test-architect C1: resolved.** `run_tests.main` calls `suite_slot(label=…)` through the module attribute
  (`src/payload/scripts/run_tests.py` `main`), so the stand-in that "Test rules" and 2.2 put on the loaded module
  replaces it.
- **C3: resolved.** Searched by product path, the Grep over `test/` no longer matches the `Run:` lines of
  `e2e_runner_deployed.py`, `forge_ci_search.py` or `test/cdk/test_app.py`. For 1.4 it adds
  `test/e2e_installer/e2e_install_mode.py`, whose docstring says "Everything is local: no network, no forge, no
  token".
- **D1: resolved.** 3.5 names the secret scan, matching the "Hidden paths" bullet of Residuals.
- **Test-architect C3, C4, C5, D1: resolved**, in 3.1, 1.2, 2.1 and "Test rules". For C5: `test_run_checks.py` calls
  `run_checks.main` only in `test_chg_list_shows_the_bandit_command_whole` and in the run helper of the root-record
  tests, and every caller of that helper uses `isolate`. The child-process tests reach `run_check` through `DRIVER`,
  not `main`.

## The brief's questions

- **2.1's refusal test without its moved row can still go red.** Its three rows are a malformed record, a directory
  at the exclude file's path, and an `install_mode` whose import raises. Each expects exit 2 and no command recorded.
  In Wave 2's red run `main` calls no `install_state` (0.2), and today's `run_checks.py` imports no `install_mode`,
  so every row runs today's checks and fails on that assertion.
- **2.3 is enough for Wave 2's green run.** The read-once test needs D1's call site. The committed-state rows need
  the `None` branch and the `NotAGitRepositoryError` line. The refusal rows need the import, `ModeRecordError` and
  `InstallModeError` rows. The last of these is raised by 1.4's `hidden_paths` through `_exclude_bytes`, which turns
  every `OSError` other than `FileNotFoundError` into `InstallModeError`. No row reads D3. 2.2 depends on 2.4 only.
- **3.1's added row fails red on an assertion.** 2.3 reads no configuration file, so the no-commit run goes on to
  today's inventory and records commands. Today's `bandit_argv`, the only code that touches `pyproject.toml`, tests
  `Path("pyproject.toml").is_file()`, so a directory with that name raises nothing.
- **The waves are still file-disjoint.** Wave 1's six tasks own six different files, and 1.6 is the only one on
  `run_checks.py`. The file sets of Waves 2 and 3 are unchanged.

## Findings

### D1 — The Coverage table leaves 1.6 out of AC-3.1 and the E2E
Severity: D
Location: tasks.md § Coverage, the row AC-1.2, AC-2.1, AC-2.2, AC-3.1, AC-5.1 and the row E2E
Defect: 1.6 builds D4, which serves AC-3.1 as well as AC-3.2 (design § D4 heading). The E2E's `ruff-check-framework`
`E501` assertion holds only with 1.6's `lint.select`, because ruff's default rules do not include E501
(docs.astral.sh/ruff/default-rules/) and `--isolated` reads no configuration file. Both rows leave 1.6 out.
Proposed-edit: append "; AC-3.1 also 1.6" to that row's IMPL cell, and write the E2E IMPL cell as "1.4, 1.6, 2.3,
2.4, 3.3". tasks.md is at its cap, so cut as many bytes as these add. For example, change Final's "and after 0.4's
diff checks" to "and 0.4's diff check" (0.4 now has one), and delete " (today's behaviour kept)" from the UB-1 row.

Verdict: READY — CLEAN (0 A, 0 B)
