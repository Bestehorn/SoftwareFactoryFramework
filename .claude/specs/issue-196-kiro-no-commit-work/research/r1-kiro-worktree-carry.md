# R1 — what a Kiro no-commit worktree must carry (research burst, 2027-01-01)

Read at origin/main f8cf4bf.

## Where Kiro hooks run

- kiro.dev/docs/cli/hooks/: "Command actions run a shell command in your project root." hooks/types.md shows a
  payload `"cwd"` only as a placeholder; custom-agents/configuration-reference.md ("includeMcpJson field") names the
  workspace file `<cwd>/.kiro/settings/mcp.json` — the workspace is the launch directory.
- `src/hooks/kiro_hooks.py` `KIRO_LAUNCHER` resolves `os.getcwd()/.kiro/hooks-bin/kiro_hooks.py` and exits 0 without
  it; hooklib `Context.project_dir` then takes `KIRO_PROJECT_DIR`, the payload cwd, the process cwd.
- The Kiro orchestrator's `## FIX`: delegated subagents inherit the SESSION cwd, the main checkout, not the worktree.
- So a session launched in the main checkout runs every hook there, against the main checkout's install. What runs
  from INSIDE the worktree is what a command started there runs: the git hooks (shared `<git common dir>` hooks run
  `scripts/run_checks.py` from the worktree top), `scripts/run_tests.py`, the wrapper, `install_mode.py`,
  `ci_outage_mode.py` (SPEC PUSH runs it "from the worktree"), and the dispatcher for a session launched there.

## What the worktree must carry

- `.kiro/hooks-bin/` whole (dispatcher, `hooklib.py`, `hooks.py`, `gate_*.py`, `CONTRACT_VERSION`); the marker
  `.kiro/FRAMEWORK_COMMIT` (`local_marker`). Under KIRO `framework_root` returns `project_dir` and reads no root
  record, so there is no indirection to the main checkout's files.
- The hidden `scripts/*` entries (#178 precedent `_runtime_roots`).
- `.kiro/steering/` and `.kiro/agents/` matter only to a session launched inside the worktree (descriptor `resources`
  `file://.kiro/steering/**/*.md`, relative `toolsSettings.write.allowedPaths`).
- Credentials: the wrapper reads `credentials/github-pat.txt` under its framework root, the cwd without a root record;
  #178 carries neither `credentials/` nor `config/framework.local.json` (`MACHINE_ROOTS` surveyed, not carried), so
  wrapper calls run from the main checkout.

## `worktree-install` today (#178)

- Claude only: `_carried_sources` refuses without `.claude/hooks/hooks.py` (`DISPATCHER_RELATIVE`); `carried_roots` is
  `.claude/hooks`, the hidden `scripts/*`, `.claude/rules`; on Windows it requires `.claude/settings.local.json`
  (`LOCAL_SETTINGS_PER_WORKTREE`).
- In a Kiro no-commit target: `_mode_problem` passes, `hidden_paths` yields `.kiro` for `/.kiro`, then it refuses
  "the main checkout … holds no install to carry".
- `.claude/specs/issue-178-worktree-no-commit-install/requirements.md`: "Claude Code only: Kiro stays out of scope until
  #166 decides it"; UB-5 "Kiro SHALL CONTINUE unaffected"; design P-8.3 pinned by
  `test/test_worktree_install_texts.py` `test_no_kiro_file_names_the_step` — #196 lifts that pin deliberately.

## Visibility and removal

- `.claude/specs/issue-194-kiro-no-commit-setup/research/kiro-behaviour.md` §1–§2: glob and grep skip excluded paths;
  read by path is allowed. New: the worktree itself lives under `/.kiro` (`.kiro/worktrees/issue-<N>/`); whether the
  ignore walker of a session in the main checkout skips the whole worktree is unsettled; `prompts/setup-kiro.txt`'s
  `git grep --untracked --no-exclude-standard` bullet is the documented fallback.
- git-scm.com/docs/git-worktree "remove": "Only clean worktrees (no untracked files and no modification in tracked
  files) can be removed." #178 research § 2 (`builtin/worktree.c` `check_clean_worktree`): ignored files do not block
  and are deleted. The #178 Claude texts keep a no-commit worktree at close-out and remove it plainly only on
  PREPARE's failure path.

## Unsettled by any source

- Whether a descriptor hook's cwd follows a shell `cd`; what the payload `cwd` holds.
- Whether CLI 2.5.1 applies ignore rules to steering, agents or `resources`.
- Which Kiro CLI major version (2.x or V3) the descriptor targets: configuration-reference says a CLI 2.x JSON profile
  with `toolsSettings` and no `permissions` block is skipped by V3 until `/upgrade-agent` (that is #131's ground).
