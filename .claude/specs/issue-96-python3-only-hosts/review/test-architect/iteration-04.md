# Test-architect — issue #96 design, iteration 04 (delta)

## Iteration-03 findings
- B1 RESOLVED — the AC-2.3 row leaves out `__pycache__` directories. `hooks.py` imports only `hooklib` at module
  level, neither module writes a file at import, and `main` reads stdin before any write, so a correct step-aside
  leaves the rest of the scratch project as it was. A gate that ran still shows: the installed dispatcher blocks that
  payload with exit 2 and `forbidden` (`test_launcher_fails_open_without_a_dispatcher_and_decides_with_one`).
- C1 RESOLVED — the row reads Part 6.2, Part 12.1, Part 12.2 and step 9. Part 12.2 holds no `selftest`, so the row
  asserts presence there, and that is the right check.
- C2 RESOLVED — AC-1.5 no longer demands the file name (DL-006). Its oracle is "each exit 2 untouched". The
  `write_json_atomic` case stays as D3's detail of AC-1.1.
- C3 RESOLVED — `HERE.glob("*.py")` minus project gates is `_install`'s set. Its only `shutil.which` call today is in
  `_selftest_checks` (`src/hooks/hooks.py`), which D5 replaces, so the scan fails now and passes afterwards.
- C4 RESOLVED — the check is scoped to the paragraph holding `hooks.py interpreter`. setup-kiro.txt holds no such
  paragraph today, and `mkdir -p .kiro/agents` occurs once, in 8A.1.
- C5 RESOLVED — stderr must hold the faked error's message.

Feasibility of the changed rows:
- AC-4.1: `update.txt` step 9 holds "THIS machine's" and "every session on this machine" but not `every machine`, so
  that assertion can fail. update.txt has no other numbered item 9.
- AC-4.3: each negative fails today, on the setup-kiro.txt "Why `python`" paragraph and on the `hooklib.py` and
  `kiro_hooks.py` module docstrings.
- D1: `refs_fingerprint` is the only caller of `_git_common_dir_noexec`. The tests of `refs_fingerprint`
  (`test_stop_gates.py`) build a `git init` checkout and a plain directory, never a `.git` file (C3 below).

There are no new A or B findings.

### Non-gating
- C1 — the anchors of the AC-4.1 row. Part 12.1 names `python .claude/hooks/hooks.py selftest` twice: in the sentence
  "… installs the directory into a scratch project", and as the command in the bash block after "Run them after
  installing, from the project root". D7 places the new text "before its `selftest` command", meaning the bash block.
  A test that reads "that part's `selftest`" as the first mention fails an edit that follows D7. Part 6.2 mentions
  `selftest` once, at the start of the sentence that ends "run it after installing, on every machine", which is D7's
  anchor. Row → "`python3 .claude/hooks/hooks.py registration --local` precedes the sentence holding
  `hooks.py selftest` in Part 6.2, the `selftest` command line of Part 12.1's bash block, and the `selftest` of
  `update.txt` step 9". D7 Part 6.2 → "before the sentence holding `hooks.py selftest`".
- C2 — the D1 row: the new branch "differs from the git dir the `.git` file names" has no test case. Add "a main
  checkout made by `git init --separate-git-dir <dir>/.git` keeps the project's own file", the layout of security
  iteration-03 C1.
- C3 — the D1 row: D1 says "so `refs_fingerprint` is unchanged", but the refactor moves the `.git`-file branch, which
  no `refs_fingerprint` test reads. In the linked-worktree case, also assert "`lib.refs_fingerprint(worktree)` is not
  `None` and equals `lib.refs_fingerprint(<main checkout>)`". Both read the refs of the common dir.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | local_registration; per_host_block | COVERED |
| AC-1.2 | python3_only_path | COVERED |
| AC-1.3 | selftest_judges | COVERED |
| AC-1.4 | per_host_drift (`per_host_check` and `main --check`) | COVERED |
| AC-1.5 | local_registration (keys kept; list, `hooks` array, event object each exit 2 untouched) | COVERED |
| AC-2.1 | exec_form; per_host_block | COVERED |
| AC-2.2 | local_registration | COVERED |
| AC-2.3 | steps_aside_on_a_both_path (exit 0, no output, file list outside `__pycache__`) | COVERED |
| AC-2.4 | selftest_judges | COVERED |
| AC-3.1 | resolver; AST scan of `HERE.glob("*.py")` | COVERED |
| AC-3.2 | resolver; local_registration; host_without_an_interpreter | COVERED |
| AC-3.3 | exec_form; per_host_block | COVERED |
| AC-3.4 | test/test_kiro_hook_commands.py | COVERED |
| AC-3.5 | without_the_library | COVERED |
| AC-4.1 | phrase test (Part 6.2, Part 12.1, Part 12.2, step 9) | COVERED (C1) |
| AC-4.2 | phrase test (the paragraph holding `hooks.py interpreter`) | COVERED |
| AC-4.3 | phrase test | COVERED |
| AC-5.1 | python3_only_path | COVERED |
| AC-5.2 | python_only_path; steps_aside (exit 0, no output) | COVERED |
| AC-5.3 | CI `verify` (`--group tests`); local suite | COVERED |
| UB-1 | per_host_block (timeouts, matchers, shared block) | COVERED |
| UB-2 | per_host_drift; the three existing `--check` tests | COVERED |
| UB-3 | resolver (Store-alias case); host_without_an_interpreter | COVERED |
| UB-4 | python_interpreter_is_unchanged | COVERED |
| UB-5 | fail-open + per-host spawn | COVERED |

COVERED 25, GAP 0.

Verdict: READY — CLEAN
