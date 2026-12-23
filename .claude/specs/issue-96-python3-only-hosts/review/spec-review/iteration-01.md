# Spec review — issue-96-python3-only-hosts — design iteration 01 (lane spec-review)

Reviewed: prompt.md, requirements.md, design.md, decisions/decision-log.md, against `src/hooks/hooks.py`,
`src/hooks/hooklib.py`, `src/hooks/kiro_hooks.py`, `src/hooks/tests/test_dispatcher.py`, `clients/kiro/agents/*.json`,
`prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `prompts/update.txt`.

## B — real defects

### B1 — The checks judge the worktree's local file; D3 says worktree sessions use the main checkout's
Severity: B
Location: design.md § D3 (last paragraph), § D5, § Residuals; requirements.md § AC-1.3, AC-4.1
Defect: D3 says one `registration --local` in the main checkout covers every macOS/Linux worktree session, yet D3
and D5 take the project from `installed_project_dir()` (`CLAUDE_PROJECT_DIR`, else the checkout holding `hooks.py`),
which in a worktree is the worktree: `per_host_check` finds that checkout's local file absent, so the self-test and
`--check` report FAIL / exit 1 on a host whose gates start. `prompts/update.txt` step 8 runs its checklist "in this
worktree" and its checklist item 8 needs `selftest` to pass and `--check` to exit 0. The last Residual says hook
loading from the main checkout's local file in a worktree session is documented "through permissions only", which
contradicts D3's claim.
Material-because: AC-1.3 (wrong behaviour: a false FAIL in each worktree, and a coverage claim the spec's own
Residual withdraws).
Proposed-edit: delete D3's "On macOS and Linux … covers every worktree session on that host" sentence; state that
`--local`, `--check` and the self-test act on the checkout they run in; have D8 and AC-4.1 say "run `registration
--local` in the checkout being set up or verified, before its `selftest`".

### B2 — The per-host result in `--check` turns an existing test red on the host this issue serves
Severity: B
Location: design.md § D5 (`registration --check` bullet), § Test plan (UB-1, UB-5 row); requirements.md § UB-2
Defect: D5 lets per-host drift turn `--check`'s 0 into 1. `test_registration_check_runs_from_the_command_line`
spawns `registration --check` with the inherited PATH over a scratch project that has no local file and asserts exit
0. On a host whose hook interpreter is `python3`, where `setup-claude.txt` and `update.txt` run
`python -m pytest .claude/hooks/tests`, the per-host block is required and absent, so the test exits 1. CI's
`verify` job (ubuntu, both names on PATH) stays green, so "stay green unchanged" holds only there.
Material-because: regression (the installed hooks suite fails on python3-only hosts; `tests-must-not-fail.md`).
Proposed-edit: state that `registration_check()` stays the shared-file comparison and the per-host result is combined
in `main()`'s `--check` branch; add to the test plan that this test's child gets the python-only restricted PATH;
move UB-2's "additionally reports per-host drift (exit 1)" out of Unchanged behaviour into Requirement 1.

### B3 — D5 renames the self-test lines AC-2.4 keeps, and no test proves either self-test criterion
Severity: B
Location: requirements.md § AC-2.4, AC-1.3; design.md § D5 (`_selftest_checks` bullet), § Test plan
Defect: AC-2.4 requires a python host's self-test to report "the lines it reports today" plus one; D5 renames the two
interpreter lines `_selftest_checks` reports today ("`python` resolves on PATH", "`python` on PATH is a working
interpreter"). The AC-1.3 test-plan row tests `registration --check` only; no row runs `selftest` under either
restricted PATH, so the `python3` spawn, the marker on the scratch spawns, the FAIL naming `registration --local`,
and AC-2.4 have no test that can fail.
Material-because: AC-2.4 (the design contradicts it as written); AC-1.3 (untested).
Proposed-edit: restate AC-2.4 as "today's checks, the two interpreter lines naming the hook interpreter, plus one
PASS line that the registered hooks start on this host"; add a test-plan row running `selftest` in an installed
scratch project under the python3-only and the python-only PATH (AC-1.3, AC-2.4).

## C — clarifications / risks

- C1 — design.md § D4 vs requirements.md § AC-2.3: when `hooklib` cannot be imported, D4 dispatches the per-host
  entry beside the shared one although `python` resolves, so `degraded()` runs twice per event and `_degraded_stop`
  counts each Stop refusal twice toward its cap. Restate AC-2.3 with "and the hook library imports" so it matches D4.
- C2 — requirements.md § AC-3.2, design.md § D5: today's Store-alias remedy (`_probe_interpreter`) names Windows
  Settings, and `_selftest_checks` reports "no python on PATH" when nothing resolves. AC-3.2 gives the alias remedy on
  every `InterpreterNotFound`, a Linux host with neither name included. Restate: the alias remedy when `details`
  holds a Store-alias path, else today's "no python on PATH" text.
- C3 — design.md § D8: "drops 'resolves on PATH on every machine'" is attached to `setup-claude.txt`, whose Part 6.2
  paragraph does not contain it; the phrase is in `setup-kiro.txt`'s "Why `python`" paragraph and the `hooklib.py`
  module docstring. Move the clause to the setup-kiro bullet and name the docstring (AC-4.3).
- C4 — design.md § D8 (setup-kiro bullet), DL-003: "a failing `preToolUse` command blocks the tool" rests on
  kiro.dev/docs/hooks/actions (IDE hooks); kiro.dev/docs/cli/hooks has no exit-code text, kiro.dev "What's new in 1.0
  — Hooks" says "Any other non-zero exit code is treated as an error, not a block", and kiro.dev/docs/cli/2x-reference
  says "Other exit codes: Hook failed. STDERR is shown as a warning." The stop in AC-4.2 holds on "no gate starts";
  drop the blocking claim from the prompt text. DL-003's choice stands on its other reason: a global hook file runs
  for every agent, and the descriptors carry different hook sets.
- C5 — requirements.md § AC-3.1: "no other code under `src/hooks/`" covers `src/hooks/tests/`, where the AC-5.1 row
  calls `shutil.which`; say "no shipped module". The per-host half of `--check` and `hooks.py interpreter` need
  `hooklib`, while `--check` works without it today (UB-2): state what each does when the library cannot import.

## D — nits

- D1 — design.md § Test plan: the row "AC-2.2, AC-5.2" tests the shared entry; AC-2.2 is `registration --local` on a
  python host, covered by the local-registration row. requirements.md § UB-3: `registration --local` is new, so
  "SHALL CONTINUE TO" reads as unchanged behaviour of a command that does not exist yet.
- D2 — `src/hooks/kiro_hooks.py` module docstring: its usage lines show `python .kiro/hooks-bin/kiro_hooks.py
  <event>`, not the descriptor form; D7's docstring edit can name them.

## Residuals

- C — the ask's AC-1 is not met for Kiro hosts (requirements.md § Residuals, DL-003); the issue's AC-1 item can close
  only with that deferral recorded on #96 when it is decided (`issue-tracking.md`), as the Residual plans.

Verdict: NOT-READY (A+B = 3)

NOT-CLEAN (0 A, 3 B)
