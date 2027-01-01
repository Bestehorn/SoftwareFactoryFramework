# Verify review — iteration 01 (spec-review lane), issue 179

Reviewed: the diff f4adca0..2bcea0b, read from git objects, against `requirements.md`, `design.md` (approved at
iteration 04), `tasks.md` and `decisions/decision-log.md` (DL-022, DL-023).

Verdict: READY — 0 A, 0 B, 0 C, 0 D.

Checked with no finding:

- C1 to C3, `templates/githooks/pre-commit` and `pre-push`. The two blobs are byte-identical (same object id) and
  LF-only, and both start `#!/usr/bin/env python`. `GitHook.run` follows C1's order: `read_input`, `git_path`,
  `no_commit_install`, then `no_commit` or `check`. `main` passes `program` and `sys.argv[1:]`. `HOOKS` maps
  `GITHOOKS_NAMES`, which equal `setup_hooks.GITHOOKS_NAMES` and git-scm githooks, to `ChainHook` beyond the two stages.
  `ChainHook.check` raises `HookNameError`. The copied record constants and both readers raise `ModeRecordError` and
  `ChainRecordError` with C1's messages. `chain` reads the record first (AC-2.6), checks for a file, the own file
  (`samefile`) and `X_OK` outside Windows. `chained_argv` covers `first_line`'s `MAX_PATH - 1` bytes, the last `/` or
  `\`, the `env` word, `path_lookup` (absolute entries, `.exe`, case-blind), `as_posix()` and `executable`.
  `run_child` takes `data` through `input=`, and its `ENOEXEC` retry runs `/bin/sh`. `PrePushHook.no_commit` chains
  first, then runs `framework_root`, `find_tool`, `MissingChecksError` and both checks always, ending with
  `ChecksBlockedError` or `LINE_CHECKS_PASSED`. Each C3 line and `MESSAGE_NO_COMMIT_VENV_REMEDY` matches the design
  word for word. No outage marker is read and no `pre-commit` stage runs. The committed `check` paths match the base
  (UB-1).
- C4 and C5, `src/payload/scripts/setup_hooks.py`. The C4 constants and three errors are present.
  `WorktreeValueError` keeps the base `stderr_line`. `resolves(hooks=)`, `write_local(value=)` and
  `NotEffectiveError.written` are in place. `read_chain`, `chained_directory`, `mirror_names` and `write_chain`
  match the design (mkstemp in `common`, retried `os.replace`). `_enable_no_commit` runs the source check, then the
  worktree refusal, then the copies, the execute bits, the chain record when the value is not kept, and the absolute
  value read back. `enable` returns `skipped` without a source (UB-3). `_repair_no_commit` follows C5 3.1 to 3.6, and
  the failure line adds ` --hook-source <staging>/templates/githooks`. Every line in both tables, the docstring's
  USAGE, FILES and EXIT CODES, and `_parser` match the design. Both of T-5's deviations are recorded in DL-022: the
  directory is made before `resolves` (still after both refusals, so AC-1.7 and AC-1.8 still write nothing), and the
  copy uses `copyfile` plus `copymode`. `framework_installer/commands.py` `enable_tracked_hooks` never calls
  `command_lines`, so the skipped result stays silent there.
- C5 gate, C6 and C7. `gate_git_hooks.py` changes only its docstring and `INTERPRETER_LINE`. `gate_tdd.py` `run`
  has the C6 text, and the docstring now says "installed ones". The four Rule 8 rows match C7 character for
  character. Part 12.1 loses only its clause. `git grep` finds no `#179` in `prompts/setup-claude.txt`.
- Tasks. T-1 to T-13 are done. The `CWD|` line, `RecordedCall.cwd` and the `python <script file name>` key are
  present. Every Correctness Properties row named in T-2, T-3, T-4, T-8, T-9 and T-10 exists under its design name.
  No skip or xfail mark was added. `MALFORMED_RECORDS` is loaded by path. Green evidence: wave 1 had 103, 167, 73 and
  4 passed; wave 2 had 185, 388 and 10 passed. DL-023 records the rebase and the `RULE_8_TEXT` re-pin. T-14, the PR
  head's CI run, is the open item, as `tasks.md` says.
- Docs. The `install_mode.py` bullet in `docs/forLLMConsumption.md` names the hooks, `e2e_no_commit_git_hooks.py`
  and this design, and keeps `MAP_BULLET_PHRASES`. The map stays under its cap. The `templates/README.md` row,
  paragraph and two table rows describe what the code does, including "committed only" for the installer, which
  `enable` makes true. `docs/findings-ledger.md` holds the seven T-13 rows with the evidence and reason T-13 gives,
  plus the two earlier rows, with no duplicates. Three of the seven rows drop an apostrophe from T-13's text, and the
  meaning is unchanged. The ledger is changed only through its tool, so this is not raised.

CLEAN
