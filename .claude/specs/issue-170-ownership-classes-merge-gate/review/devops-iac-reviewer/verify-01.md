# DevOps / IaC review — verify-01 (issue 170)

Subject: the implemented diff `origin/main...a8f6016` over src, clients, prompts, templates, test and docs,
judged for CI wiring and operability. `git diff --name-only origin/main...HEAD -- cdk .github config/toolchain.json`
is empty: the change touches no IaC, no workflow and no toolchain manifest.

## Checked

**(a) End-to-end wiring, AC-10.5.** `.github/workflows/ci.yml` is unchanged. Its `installer-e2e` job (matrix
`ubuntu-latest`, `windows-latest`, `fail-fast: false`) runs `python scripts/run_tests.py --workers 1
test/e2e_installer -o addopts=`. `run_tests.py` adds no `-c` or `--rootdir`, so pytest picks up
`test/e2e_installer/pytest.ini` (`python_files = e2e_*.py`) and collects `e2e_ownership_classes.py` beside
`e2e_installer.py`. `evidence/green/wave-5.txt` shows rootdir `test\e2e_installer`, configfile `pytest.ini`,
"collected 14 items" and "14 passed" (8 existing tests plus 6 new). The `report` job already needs `installer-e2e`,
so a red leg on either OS fails the run.

The new file runs locally only. It uses a file-URL release source and bounded child processes
(`update_e2e.run_bounded`, `child_environment()`, a 120 s child timeout). It adds no dependency and no secret, and
uses no API newer than Python 3.10, which is what CI runs. Line endings are normalised: `FixtureGit` turns off
newline conversion and `checkout_files` reads CRLF as LF. The check that `.claude`, `.kiro` and `config` are
unchanged compares `git status --porcelain` before and after the run. It is automated end to end, with no human step
(`always-test-e2e.md`). The local capture ran on Windows with Python 3.14. The Ubuntu and Python 3.10 legs get their
verdict from the CI run on the pushed SHA, which is authoritative (`ci-owns-the-test-suite.md`).

**(b) Hook registration.** The PreToolUse matcher in `templates/framework-entries/settings.json.template`, and both
copies in `prompts/setup-claude.txt`, gain `Edit|MultiEdit|NotebookEdit|Write`. Each Kiro descriptor gains a
`preToolUse` entry matched on `fs_write`, the form the Kiro CLI 2.x reference documents
(`"preToolUse": [{ "command": ..., "matcher": "fs_write" }]`, https://kiro.dev/docs/cli/2x-reference/). The design
accepted the cost that every write now starts the dispatcher (D13). It is safe to operate:
- The launcher runs the dispatcher only when the dispatcher exists, and exits 0 otherwise.
- `hooks.dispatch` filters gates by `TOOLS`, so a write runs only the write gates.
- The dispatcher skips a gate that raises.
- `gate_framework_paths.run` reads only the file system (plus one `git symbolic-ref` for a reftable stub). It allows
  on `FrameworkPathsError`, `OSError`, `ValueError` and `RuntimeError`.
- `"disabled_gates": ["framework-paths"]` switches it off.
- `test/test_framework_entries.py::test_settings_hooks_are_the_registration` pins the template's hooks to
  `registration_block()`, so the shipped template and the registration cannot drift.

An installed project gets the new matcher through its update run. `structured.py` keys the dispatcher group by
`("hooks", <Event>)`, so a changed matcher makes settings.json `changed since install` (AC-4.2). That routes to the
re-paste in `prompts/update.txt`, which avoids a duplicate hook group. Clean.

**(c) Rollback and recovery of an update with conflicts.** `ApplyCommand.run`:
- needs a clean `framework-update-*` worktree;
- computes every merge and union (`merged_writes`) before the first write;
- checks links before any change (`apply_changes`);
- writes the checksum file and then the lock last (`UpdatePlan.writes`);
- prints one `conflict\t<path>` line per unresolved merge;
- commits nothing.

So a failed apply is undone by `git restore`, or by removing the update worktree. A conflict path stays in the lock's
`left_to_merge`, and `prompts/update.txt` step 5 routes it to a merge by hand, like a `changed since install` path.
`merged_content` reports a missing base, or a base whose digest differs from the recorded one, as a conflict; it
never overwrites silently. `git.merge_file` runs in a fresh temporary directory and raises `GitCallError` on an exit
code outside 0–127. A landed update is rolled back by reverting its merge, or with #171's `apply --rollback` (design
§ Operability). The gate writes no log line, which the design records; my lane did not re-raise it after
iteration-03. Clean.

**(d) Promotion residual.** The residual is accurate. Under `templates/`, the `LAYOUT` in
`scripts/toolchain_manifest.py` maps only `templates/githooks/`, `templates/docs/` and
`templates/setup-hooks.sh.template`. `config/toolchain.json` (`v2026.12.26`) has the `not_installed` entries
`templates/ci/*` and `templates/config/*`, but none for `templates/framework-entries/*`. Until that entry exists, the
manifest step of the promotion raises `ManifestUnmappedSourceError`: it exits 2, writes nothing, and names both the
source and the fix ("add an entry with its reason"). That failure is loud and does no damage; it does not break a
deploy. Routing: C1.

**Checks run, read-only.** `python scripts/suite_semaphore.py run -- python scripts/run_checks.py --group lint
--group types --group security` in the worktree: "CHECK SUMMARY - 5 passed, 0 failed, 0 skipped" (ruff-check,
ruff-format, mypy, bandit "No issues identified", detect-secrets). Nothing was deployed and no file was changed.

## Findings

### C1 — the promotion residual has no findings-ledger row

- Severity: C
- Location: `requirements.md` § Residuals; `docs/findings-ledger.md`
- Defect: the residual about the `not_installed` entry for `templates/framework-entries/*` exists only in this
  spec's Residuals. The diff adds only the AC-9.1 ledger row. Issue #168 set the precedent with its own row
  ("promoting #168 must mark the new installer test suites not_installed in config/toolchain.json"). Whoever
  promotes the next release searches the ledger, not this spec.
- Proposed-edit: the conductor adds one row in this change before the push:
  `python scripts/memory_compile.py ledger add --subject "toolchain promotion" --finding "promoting #170 must mark
  templates/framework-entries/* not_installed in config/toolchain.json" --evidence "#170 requirements.md Residuals"
  --why "manifest raises ManifestUnmappedSourceError until then" --status open`.

No A or B findings.

CLEAN

READY — A+B = 0
