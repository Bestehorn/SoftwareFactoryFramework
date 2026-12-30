# Design review — iteration 01, aggregated (issue 209)

Lanes: spec-review (1 A, 1 B, 5 C, 1 D), test-architect (1 A, 5 B, 3 C; 27 COVERED, 6 GAP), standards (2 B, 3 C,
1 D), best-practice (4 C, READY), security (1 B, 2 C, 1 D), devops (2 B, 7 C). After merging duplicates: 1 A, 10 B.
Verdict: NOT-READY. Every finding below is accepted; the fix is the lane's Proposed-edit unless a line says otherwise.

## A and B (must be fixed)

| ID | Lanes | Finding | Fix |
|---|---|---|---|
| R-A1 | spec A1, test A1 | Deleting the template turns `test/test_layout.py` red: `config/toolchain.json`, the `LAYOUT` row and the `MAPPING` row keep naming it | spec A1's form: `resolves` also accepts a token that is a VALUE (a source) of `config/toolchain.json` `files`; one line under "Existing tests that change"; C6 "Two things stay" ends with the sentence spec A1 gives |
| R-B1 | spec B1, devops B1 | The migrating update runs the previous release's engine, so "Then it runs the setup step" is false and the AC-4.3 property tests a path the update never takes | spec B1's Operability text and AC-4.3 property (run step 3's command in the update worktree, check the listing, then `apply`) |
| R-B2 | devops B2, best-practice C1, test C2 | A relative foreign value resolves inside each clone, so "the foreign hooks did not run" cannot fail | devops B2: the absolute path, forward slashes, of the world's `foreign-hooks/`, outside both clones |
| R-B3 | security B1 | `session_start` writes `.githooks` in a work tree that has no `.githooks` directory and calls that a repair | security B1 (a)–(d) |
| R-B4 | standards S-B1 | The gate looks the interpreter up itself, outside `hooklib.hook_interpreter` | S-B1: `hook_interpreter` gains a keyword `names` (default `HOOK_INTERPRETERS`); add `src/hooks/tests/test_hook_interpreter.py` to the changed tests |
| R-B5 | standards S-B2 | `resolves` compares through `os.path.normcase` | S-B2: plain `Path` equality |
| R-B6 | test B1 | UB-2's standard-input oracle cannot observe the read | test B1 (`Popen.stdin`, `BrokenPipeError` fails the row) |
| R-B7 | test B2, best-practice C4 | Host git settings enter the unit rows: this host's system scope sets `core.hooksPath`, and the scoped temp lies inside a work tree | test B2: `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_GLOBAL` at owned files under `tmp_path`, `GIT_CEILING_DIRECTORIES` at `tmp_path`, via `pytest.MonkeyPatch` |
| R-B8 | test B3 | UB-10 and UB-11 rows leave `which` unfixed | test B3 (`which` gives None in both rows) |
| R-B9 | test B4 | AC-2.3 is tested on one spelling | test B4's spellings |
| R-B10 | test B5 | UB-6 (linked worktree, no record) and UB-7 (`--chmod=+x` in Part 2.2) have no oracle | test B5 |

## C and D (applied in the same pass, no further round)

- R-C1 (security C1, standards S-C3): `LocalGit`'s environment drops `framework_settings.GIT_LOCAL_ENV` (a copy held
  equal by a test) and the `GIT_CONFIG_KEY_*`/`GIT_CONFIG_VALUE_*` pairs; `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` pass.
- R-C2 (security C2): the "Children" bullet says where the gate's script comes from.
- R-C3 (best-practice C2): `line_buffering=True` with `errors="backslashreplace"`.
- R-C4 (best-practice C3): one sentence on why the legacy `git config` forms are kept (the subcommands need Git 2.46).
- R-C5 (standards S-C1): Deviations item 1 restated as S-C1 gives; its residual line added.
- R-C6 (standards S-C2): `GitRunner(Protocol)` and `GitAnswer(Protocol)`.
- R-C7 (devops C1): the release notes' `Operator action needed` names the hook interpreter while Q001 is open.
- R-C8 (devops C2): the `docs/forLLMConsumption.md` bullet moves under "stay as they are until the promotion run".
- R-C9 (spec C1, devops C3): the gate allows when `--show-toplevel` is None OR names a directory other than
  `ctx.project_dir` (spec C1's step 1); UB-11's parenthetical in requirements.md and design.md is restated to match:
  a directory that is not the top level of a work tree, including one outside git.
- R-C10 (devops C4): "Failure" names the remedy, `python scripts/setup_hooks.py`, never a second `install`/`apply`.
- R-C11 (devops C5): the e2e row's diagnostics (argv, exit status, both streams, as `Step.described`).
- R-C12 (spec C2): UB-7 and UB-8 wording in requirements.md as spec C2 gives.
- R-C13 (spec C3): the mode reader accepts only `install_mode.MODES` and raises `ModeRecordError` otherwise.
- R-C14 (spec C4): the AC-4.2 oracle leaves out `src/hooks/tests/` and `src/payload/test/`.
- R-C15 (spec C5, test C1): the AC-1.5 runner rule is scoped to Parts 2.2 and 2.3, its "as something to run" half is
  test C1's mechanical form, and C5's Part 11 item 3 text is spec C5's.
- R-C16 (test C2): the recording tool exits with a status the row sets; listings are read without the fixtures'
  `-c core.hooksPath`.
- R-D1 (security D1): the unusable-record parenthetical appears only for a value that matched the grammar.
- R-D2 (standards S-D1): named parameters in the three call forms.
- R-D3 (spec D1): DL-004 cites UB-2 for UB-6; the next decision-log entry names UB-6 (conductor).

## Residuals (one line each in the design, plus a findings-ledger row; not this change)

- `gate_tdd` `HOOKS_PATH_RE` does not refuse an `include.path` file that sets `core.hooksPath` (security).
- `file-organization.md` rule 3's wording for extensionless Python hook programs (standards S-C1).
- Sessions starting at once in worktrees of one clone: the second meets `config.lock` and prints a false NOT ENABLED
  (devops C6).
- The repair and failure lines leave no `.hook-decisions/` entry (devops C7).
- `test/` runs on Linux only in CI; on Windows the hook program is proven by the e2e alone (test C3).

## Coverage (test-architect, iteration 01)

27 COVERED, 6 GAP: AC-2.3 (R-B9), UB-2 (R-B6), UB-6 and UB-7 (R-B10), UB-10 and UB-11 (R-B8). The full table is
`review/test-architect/iteration-01.md` § Coverage. Combined A+B: 11.

## Rejected or downgraded

- best-practice C1 is merged into R-B2 at B (devops B2's Material-because names AC-5.1's untested clause).
- devops C3 is merged into R-C9 and takes spec C1's gate fix as well as the UB-11 restatement.
