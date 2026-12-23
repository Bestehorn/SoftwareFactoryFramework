# Design review — devops lane — iteration 01 — issue #96

## Concerns checked

- CI: CLEAN. The `e2e` rows live in `src/hooks/tests/test_dispatcher.py`, inside pyproject `testpaths`;
  `run_checks.py --group tests` runs them through `run_tests.py --workers auto` with no marker filter, on the `verify`
  leg `tests` (ubuntu-latest, 3.10). Nothing in `.github/workflows/` needs editing. The Windows seam (a
  `--without-pip` venv whose redirector is renamed `python3.exe`) was probed on this host: `shutil.which` finds only
  `python3`, and it starts under `-I -X utf8` with exit 0.
- Real start path: CLEAN for the spawn (exec form, `command` resolved on the restricted PATH, the launcher, the payload
  on stdin). C2 covers the record that feeds it.
- Rollout on existing installs: no host loses a gate. A python host's shared block is byte-identical (AC-2.1) and its
  per-host verdict is "absent". A python3-only host starts no gate today, so the window before `registration --local`
  runs takes nothing away from it.
- Failure modes: a missing, stale or resolver-failure record is reported by `selftest` (FAIL) and
  `registration --check` (exit 1), and `registration --local` exits 2 on a resolver failure. C1 covers which file the
  verdict reads in a worktree, and C3 covers what nothing reports.
- Rollback: C4.

### C1 — In a linked worktree, the per-host write and verdict use a file the host's sessions do not load as the root file
Severity: C
Location: design.md § D3 (the project directory), § D5, § D8 (`prompts/update.txt` bullet)
Defect: `local_registration` and `per_host_check` take `installed_project_dir()`. That function falls back to the
directory above `.claude/hooks`, because `CLAUDE_PROJECT_DIR` is not set for shell commands (measured in this session:
`None`). So when the update runs them from its worktree (update.txt step 3 "work in a git worktree", step 8 "every
check run by you, in this worktree"), they write and judge `<worktree>/.claude/settings.local.json`. The orchestrator's
sessions run from the main checkout (setup-claude.txt: "a delegated subagent inherits the SESSION cwd (the main
checkout, not the worktree)"). On macOS and Linux, Claude Code also uses the main checkout's root file in a worktree
session (code.claude.com/docs/en/settings, "Where Claude Code keeps the local file in a git repository"). As a result,
an in-worktree per-host PASS proves only a file that is deleted when the worktree is removed, and the host's own record
is first judged at update.txt step 9. A duplicate is harmless: "If you define the same handler in more than one
settings file, it runs once" (code.claude.com/docs/en/hooks).
Proposed-edit: D8, `prompts/update.txt` bullet: append "; this machine's per-host record is written and judged at
step 9, in the main checkout after the fast-forward — a run in the update worktree writes only that worktree's file."
D3, end of the worktree paragraph: append "Run from a linked worktree, the command and the check use that worktree's
file; the main checkout's file is the one the host's sessions load." Residuals, Windows line: append "; so do macOS and
Linux worktree sessions on Claude Code before v2.1.211."

### C2 — The end-to-end row spawns an entry the test builds, not the record `registration --local` writes
Severity: C
Location: design.md § Test plan, `test_a_python3_only_path_starts_the_per_host_entry`; § End-to-end check
Defect: the only test of the write (`test_local_registration_writes_removes_and_preserves`) uses a fake resolver. The
operator's real path is therefore proven only as separate pieces: the resolver under a python3-only PATH, then the
file it writes, then the harness starting that file's entry.
Proposed-edit: in that row, replace "the per-host entry, resolved and spawned as the harness does" with "the per-host
entry read from the `.claude/settings.local.json` that `python3 .claude/hooks/hooks.py registration --local` writes
in the scratch project under the same PATH, resolved and spawned as the harness does".

### C3 — Unstated residual: nothing writes or refreshes the per-host record by itself
Severity: C
Location: design.md § Residuals; requirements.md § Residuals
Defect: without the record, no hook starts on a python3-only host. That differs from the scoped-temp env block, which
`gate_scoped_temp` writes for itself at session start. Two consequences follow. A fresh clone on such a host starts
ungated. After a release that changes the registration, every other python3-only machine keeps its old per-host
matcher, event set and timeouts. Both last until `registration --local` runs on that machine, and only a hand-run
`selftest` or `--check` reports them. The update cannot fix the other machines: update.txt's Task rule ("You never hand
the operator a command to run") leaves it a PR residual. Fixing this is out of scope (it needs a new mechanism). It is
unstated, and the fleet issues this change unblocks depend on it.
Proposed-edit: add to both Residuals sections: "Nothing writes or refreshes the per-host record by itself: a fresh clone
on a python3-only host, and every other python3-only machine after a release that changes the registration, stays
ungated or stale until `registration --local` runs there. `selftest` and `registration --check` are the only reports;
the update records the other machines as a PR residual."

### C4 — The rollback is unstated
Severity: C
Location: design.md § D4
Defect: promoting the previous release leaves the per-host entries in the gitignored file. The previous `main` reads
the event as `argv[1]` and ignores the marker, so python3-only hosts stay gated. Two gaps remain. A host that has since
gained `python` runs every gate twice, because the shared and per-host handlers differ and the earlier dispatcher has
no step-aside. And the previous `hooks.py` has no `--local`: `main` prints the block for any `registration` without
`--check`. So removing the entries is a hand edit.
Proposed-edit: append to D4: "Rollback: an earlier dispatcher ignores the marker (`main` reads the event as
`argv[1]`), so a python3-only host stays gated. On a host that has gained `python`, delete the per-host entries by
hand: only this release's `registration --local` removes them."

### D1 — "`e2e` marks" reads as a pytest marker
Severity: D
Location: design.md § Test plan (opening sentence)
Defect: pyproject registers no markers, so a `@pytest.mark.e2e` would emit `PytestUnknownMarkWarning` in every CI run.
Proposed-edit: "`(e2e)` labels a row that spawns a real subprocess; it is not a pytest marker."

Verdict: READY (0 A, 0 B)
CLEAN
