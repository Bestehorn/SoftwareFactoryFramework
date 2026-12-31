# Standards review — verify 01 (`git diff 678a13c fee74db`, PR 218) — issue #209

## Findings

### V-B1 — Three commit subjects of PR 218 exceed the 72-character cap
Severity: B
Location: PR 218 commits 52118f5, 11c08f6, befec89 § subject line
Defect: The subjects are 76, 76 and 85 characters long, and `no-ai-attribution.md` caps a commit subject at 72
("commit subjects imperative, ≤72 chars, describing the change"). Under the direct merge mode the branch commits land on
trunk as written.
Material-because: unmaintainable-by-rule no-ai-attribution.md — the rule states the cap with no exemption, and nothing
else in the PR's eleven other subjects or texts breaks that rule.
Proposed-edit: reword the three subjects. Each replacement keeps the commit's body as it is:
- 52118f5 → `Write the requirements for issue 209: automatic Python git hooks` (64)
- 11c08f6 → `Add the Python git hooks setup step and the resolver's names keyword` (68)
- befec89 → `Rewrite the git hooks in Python and run the setup step automatically` (68). Its body already names
  `install`, `apply` and session start.
A message-only rewrite of `678a13c..HEAD` leaves every tree unchanged, including that of the merge 74f165c. One example
is `git filter-branch --msg-filter`. The rewritten branch then needs a lease-guarded force-push, which is the conductor's
decision under `continuous-work.md` Exception 1, and CI runs again on the new head.

### V-C1 — Two copies this change makes are neither flagged nor held equal
Severity: C
Location: `src/hooks/gate_git_hooks.py` `SESSION_FAILED`, `SETUP_COMMAND_IN_TOP`, `SETUP_COMMAND_ELSEWHERE`, `QUOTED`,
`_setup_command`; `src/payload/scripts/setup_hooks.py` `GIT_TIMEOUT_SECONDS`; design.md § Deviations flagged item 5
Defect: This change makes two copies:
- The gate repeats the setup step's failure-line form and its rule for the setup command, and uses both for its own
  failures (no script, an unexpected status, an `OSError`, a timeout).
- `setup_hooks.GIT_TIMEOUT_SECONDS` is commented as "the value of `framework_settings.GIT_TIMEOUT_SECONDS`".

Deviations item 5 names only the install-mode reader and `GIT_LOCAL_ENV`. No test holds either copy equal to its
source: the equality row of `test_setup_hooks.py` checks `GIT_LOCAL_ENV` and the mode constants only, and no row of
`test_gate_git_hooks.py` reaches the gate's `_failure`.
Proposed-edit: append to design.md § Deviations flagged item 5: "The session-start gate carries the setup step's
failure-line form and setup-command rule for its own failures, and the setup step carries the value of
`framework_settings.GIT_TIMEOUT_SECONDS`." Add an equality assertion for both copies only under `## Residuals`, because
it adds a test row.

## Conformant (no finding)

- Shipped Python is standard library only and Python 3.9: `setup_hooks.py`, `gate_git_hooks.py` and the hook program.
  Imports are absolute. Exceptions are grouped under `SetupHooksError` and `GitHookError`, each with `details=None`.
  JSON members are read through constants (`FIELD_MODE`, `GIT_HOOK_INTERPRETER`, `MANIFEST_FILES`). Call sites use
  named parameters wherever the callee accepts them. Paths use `pathlib`.
- The extensionless hook program has no line over 120 columns. The setup step writes standard error through `logging`
  and its result lines through `sys.stdout.write`, as `install_mode.py` does. The hook program's streams are its
  interface, as the bash hooks' were. The gate calls `lib._git` and `lib._describe_resolution` with `# noqa: SLF001`,
  as `gate_tdd`, `gate_reinject` and `gate_merge_steward` do.
- No toolchain file is edited. Outside the spec directory, the diff touches nothing under `.claude/`, `.githooks/`,
  `scripts/`, `config/`, `CLAUDE.md` or `.github/`. `.gitattributes` is not in `config/toolchain.json`.
- The Python under `templates/githooks/` is deviation 1, recorded in DL-018 and in the ledger row.
- No AI attribution appears in any commit message, file text or name. The branch `issue-209-python-git-hooks` follows
  the orchestrator's `issue-<X>-<slug>` form.
- The engine imports `setup_hooks` by name with the D9 siblings and lists it in `SIBLING_MODULES`. `OwnCommand.run`
  keeps its single-write error behaviour, because `naming_written` re-raises an error that comes before the first
  write as it is.
- No prompt or template keeps a stale `Part 2.2 item` cross-reference or a `scripts/setup-hooks.sh` instruction. The
  one exception is the obsolete-file sentence in `update.txt`. The deferred `docs/forLLMConsumption.md` line is
  design C6.

## Residuals

- An equality assertion for the gate's failure-line copy and for `GIT_TIMEOUT_SECONDS` (V-C1): a ledger row if wanted.

Counts: A 0, B 1, C 1, D 0.

Verdict: NOT-CLEAN (0 A, 1 B)
