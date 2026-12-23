# Spec review — issue-96-python3-only-hosts — design iteration 04 (lane spec-review, delta)

Delta: `git diff d4a27ff 507d549` of requirements.md and design.md, and DL-006, checked against `src/hooks/hooks.py`
(`main`, `_is_project_gate`, `HERE`), `src/hooks/hooklib.py` (`_git_common_dir_noexec`, `refs_fingerprint`),
`src/hooks/tests/test_dispatcher.py` (`_install`), `config/toolchain.json`, `prompts/setup-claude.txt` (Parts 6.2,
11, 12.1, 12.2), `prompts/update.txt` (steps 5, 8, 9; items 6, 8) and `prompts/setup-kiro.txt` (8A.1, 8A.2).

## Iteration-03 findings

- B1 — RESOLVED. D7's item-8 sentence covers the self-test's per-host line and the per-host half of `--check`, both
  in item 8 and in the setup checklist that step 8 runs in the worktree (setup-claude.txt Part 11 item 7). It calls
  their FAIL and exit 1 expected there and moves the remedy to step 9, step 5's run of Parts 6.2, 12.1 and 12.2
  included.
- B2 — RESOLVED. The AC-2.3 row leaves out `__pycache__` directories.
- C1 — RESOLVED. D7 and the AC-4.1..AC-4.3 row name Part 12.1 and Part 12.2. C1 below covers the row's oracle.
- C2 — RESOLVED. AC-1.5 is f483680's text again, with iteration 2's per-hook wording. DL-006 records the withdrawal,
  and D3 keeps the write-failure exit 2 as a detail of AC-1.1.
- D1 — RESOLVED ("runs the degraded path twice"). D2 — RESOLVED ("that the removal empties"). D3 — RESOLVED (the
  `local_settings_file` paragraph is rewrapped).

## B — new defects in the changed text

None. These were checked and raise no finding:
- The unknown-event residual. `hooks.py` `main` returns 2 when `event not in EVENTS`, and it reads the event as
  `argv[1]`, so an older dispatcher ignores the marker.
- The `_git_dir_noexec` split. `refs_fingerprint` reaches the git dir only through `_git_common_dir_noexec`.
- The AC-3.1 scan's file set. `_install` copies `HOOKS_DIR.glob("*.py")` minus `hooks._is_project_gate`, and
  `hooks.HERE` is that directory.
- The text rows. 8A.1 holds the only `mkdir -p .kiro/agents` in setup-kiro.txt, and Part 6.2 and update.txt step 9
  each mention `selftest` once.

## C — clarifications / risks

- C1 — design.md § Test plan (row AC-4.1..AC-4.3): Part 12.1 mentions `selftest` four times. Its `hooks.py` bullet
  holds `python .claude/hooks/hooks.py selftest` before the command block, while D7 puts the command "before its
  `selftest` command", in the block after "Run them after installing". If "precedes that part's `selftest`" is read
  as the first occurrence, the test fails against correct text. Change it to "precedes the `hooks.py selftest`
  command that part runs (in Part 12.1, the one in the block after "Run them after installing")".
- C2 — design.md § D1 (`local_settings_file`) and the D1 row: D1 compares the RESOLVED common dir with "the git dir
  the `.git` file names". `_git_common_dir_noexec` joins a relative `gitdir:` to `project_dir` without resolving it,
  so a split-out `_git_dir_noexec` returns that path unresolved. A relative `gitdir:` to a separate git dir named
  `.git` then "differs" from itself, and D1 takes its parent again. No row case covers the clause. Change the
  phrase to "differs from the resolved git dir the `.git` file names", and add "a `--separate-git-dir` checkout
  whose git dir is named `.git`" to the D1 row's fall-back cases.
- C3 — design.md § Test plan (row AC-3.1): the scan reads only the top-level `*.py`, so it leaves out `tests/`. That
  directory ships (`config/toolchain.json` lists the `.claude/hooks/tests/` modules, and update.txt item 6 installs
  `tests/`), and its spawn helper calls `shutil.which(command, path=restricted)`, as AC-5.1 requires. AC-3.1 says
  "no other shipped module under `src/hooks/`". Add to the row "the suite under `tests/` is left out, because AC-5.1
  resolves `command` on the restricted PATH", so that a verifier does not read the helper as an AC-3.1 breach.

## D — nits

- D1 — design.md § D3 step 4: "(the exit 0 of AC-1.1 follows a write)" does not fit the unchanged-content case,
  where step 4 exits 0 without writing. "(AC-1.1's exit 0 presumes the write succeeded)" states the intent.

## Residuals

None new.

Verdict: READY

CLEAN
