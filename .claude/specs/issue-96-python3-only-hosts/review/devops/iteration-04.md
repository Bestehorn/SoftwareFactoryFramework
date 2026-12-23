# Design review — devops lane — iteration 04 — issue #96 (delta)

## Iteration-03 findings

- B1: RESOLVED. D7's item 8 sentence now covers the self-test's per-host line and the per-host half of
  `registration --check`, in item 8 and in the setup prompt's checklist. It names their FAIL and exit 1 in the update
  worktree as expected, and it defers their remedy and the step-5 commands of Part 6.2, 12.1 and 12.2 to step 9.
- B2: RESOLVED. Step 9 now says "On every machine it runs after that machine's fast-forward, including the PR's single
  post-merge step", and the AC-4.1..AC-4.3 test row pins `every machine`.
- C1: RESOLVED. The shared-record residual now has the proposed text, including the remedy rewriting the record for
  every checkout and the exit 2 on an unknown event after a rollback.

## Delta checked

- CI: CLEAN. `test/` is in pyproject `testpaths`, so the `verify` job's `tests` leg (`run_checks.py --group tests`)
  collects the widened phrase test (Part 12.1, Part 12.2, step 9). The top-level AST scan and the `__pycache__`
  exclusion live inside the tests and need no workflow change.
- Observability: CLEAN. After AC-1.5's write-failure clause was withdrawn, D3 still exits 2 naming the file on both
  refusals. The AC-1.1/AC-1.5 test row asserts that for the `False` return of `write_json_atomic`.
- Rollback: CLEAN beyond the residual C1 fixed.

### B1 — The texts run `registration --local` and `selftest` with the venv active, whose `python` hooks never see
Severity: B
Location: design.md § D7 (setup-claude.txt Part 6.2, Part 12.1, Part 12.2; update.txt step 9 and item 8)
Defect: D7 puts the command where the project's venv is active. Part 2.1 activates it, the setup runs inside it, and
the installed `use-venv.md` requires it ("The project venv for everything", setup-claude.txt Part 8.1). Part 12.1's
`selftest` and step 9 both run in a checkout that has that venv. The resolver reads the PATH of the shell that runs
it (D1, `shutil.which`), and every POSIX venv's `bin` holds `python`: CPython `Lib/venv/__init__.py` `setup_python`
creates `python`, `python3` and `python3.X`. Hooks start with Claude Code's own environment (code.claude.com hooks:
"Handlers run in the current directory with Claude Code's environment"; "Claude Code resolves `command` as an
executable on `PATH`"). Activating the venv inside one shell call does not change that environment. So on a
python3-only host the command answers `python`, writes no per-host entry and removes any entry an earlier run wrote
(AC-2.2). `selftest`'s per-host line and `--check`'s per-host half pass on the same answer. Meanwhile the harness finds
no `python` and no gate starts, which is the false pass requirements § Overview describes. In the other direction, a
correct record written outside the venv fails a `--check` run inside it, and following that check's
`registration --local` remedy there deletes the record.
Material-because: wrong-behaviour — the procedure AC-4.1 has the prompts give defeats AC-1.1 and AC-1.3 on exactly
the python3-only host this change targets, and its proof reports PASS.
Proposed-edit: in D7's setup-claude.txt bullet, replace "and then `selftest`;" with "and then `selftest`, both
without activating the project's venv first (they need only the standard library): the command judges the PATH of
the shell that runs it, the hooks start with Claude Code's own environment, and a venv's `bin` always holds a
`python`;". In the update.txt bullet, replace "before that step's `selftest`." with "before that step's `selftest`,
both without the venv activated, as setup-claude.txt says.", and after "against the new release" add ", and are run,
like `selftest`, without the venv activated". In the Test plan's AC-4.1..AC-4.3 row, after "step 9 naming
`every machine`", add ", and Part 6.2 and step 9 naming `venv`".

Verdict: NOT-READY (0 A, 1 B)
NOT-CLEAN (0 A, 1 B)
