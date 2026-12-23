# Design review — devops lane — iteration 02 — issue #96 (delta)

## Iteration-01 findings

- C1: superseded. D1's `local_settings_file` now points a worktree run at the main checkout's file on macOS and Linux
  (code.claude.com/docs/en/settings: "In a worktree, it uses the file at the main checkout's root", except "on
  Windows"). That change opens B1.
- C2: applied. `test_a_python3_only_path_starts_the_per_host_entry` runs `registration --local` under the PATH, then
  spawns the entry it wrote.
- C3: applied (design § Residuals). C4: applied (§ Residuals, rollback line). D1: applied.

## Delta checked

- CI: CLEAN. The subprocess rows live in `src/hooks/tests/test_dispatcher.py` and the two new modules live in `test/`.
  Both directories are in pyproject `testpaths`. The `verify` job's `tests` leg (ubuntu-latest, Python 3.10) runs
  `python scripts/run_checks.py --group tests`, so no workflow edit is needed. `PATH=restricted` holds no `git`. That
  does not matter: `gate_tdd`'s command parser decides the `git commit --no-verify` block, and the gate calls git only
  for a `git push` under CI-OUTAGE MODE (`_git_common_dir`).
- Absolute-path spawn: CLEAN. The row asserts that the resolved path lies inside the scratch directory.
- Rollback residual: accurate. Today's `main` reads the event as `argv[1]`, so an earlier dispatcher ignores the
  marker. An earlier `hooks.py` prints the block for `registration --local`, so the entries are removed by hand.
- Rollout residual: accurate (the C3 text).

### B1 — update.txt runs `registration --local` in the update worktree and rewrites the main checkout's live record
Severity: B
Location: design.md § D7 (`prompts/update.txt`), § D1 (`local_settings_file`), § Test plan (AC-4.1..AC-4.3 row)
Defect: D7 places `registration --local` in update.txt's registration step, which runs in step 8, where "every check
[is] run by you, in this worktree". On macOS or Linux, D1 sends that write to the main checkout's
`.claude/settings.local.json`, so the new release's per-host block reaches the main checkout's sessions while their
dispatcher is still the previous release.
Material-because: wrong-behaviour. Claude Code "watches your settings files and reloads them when they change ...
including edits to `permissions`, `hooks`" (code.claude.com/docs/en/settings, "When edits take effect"). From step 8
until step 9's fast-forward, every running session on a python3-only host runs the new block on the old dispatcher.
That lasts indefinitely when step 9 becomes the PR's post-merge step or the PR is abandoned. Two failures follow:
(1) An event the release adds reaches `main`'s `unknown event` branch, which returns 2. Exit 2 "Blocks the tool call"
for `PreToolUse` and "Prevents Claude from stopping" for `Stop` (code.claude.com/docs/en/hooks). This is the class of
the measured incident setup-claude.txt records ("every Bash and Write call refused"). Releases do add events: 5a18930
added `stop-failure`.
(2) Whenever the block changes, the main checkout's own `selftest` and `--check` report its record as drift. The
remedy they name writes the previous block back, which turns step 8's check red.
Proposed-edit: in D7, replace the update.txt part of the first bullet with its own bullet: "`prompts/update.txt`:
memory-compile item 6, where the block is re-pasted, gives the same instruction and places it in step 9, in the main
checkout after the fast-forward and before that step's `selftest`, never in the worktree. Run from a linked worktree
on macOS or Linux, the command writes the main checkout's local settings file, and that checkout's running sessions
reload it at once while their dispatcher is the previous release. Item 8 adds: on a host without `python`, the
self-test's per-host line judges the main checkout's record against the new release, and step 9 brings it current."
In the Test plan's AC-4.1..AC-4.3 row, replace "and `update.txt`'s registration step, `registration --local`
precedes that step's `selftest`" with "and `update.txt` step 9, `registration --local` precedes that step's
`selftest`".

### C1 — At the first promotion, a step-8 run from the session's cwd starts the previous `hooks.py`
Severity: C
Location: design.md § D7
Defect: "a delegated subagent inherits the SESSION cwd (the main checkout ..." (setup-claude.txt). Until step 9,
`.claude/hooks/hooks.py` in the main checkout is the previous release. Its `main` prints the shared block for any
`registration` without `--check` and exits 0. A relative `python3 .claude/hooks/hooks.py registration --local` run
there therefore writes nothing and reports success. B1's edit (run at step 9, after the fast-forward) removes the
case, so no further edit is needed.

Verdict: NOT-READY (0 A, 1 B)
NOT-CLEAN (0 A, 1 B)
