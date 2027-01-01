# Worktree install research — issue #178 (2026-12-31)

Written from the `spec-researcher` burst of 2026-12-31 (read-only; saved by the orchestrator).

## 1. The no-commit install today

Commands (prompts/setup-claude.txt, Rule 8 table). `install_mode.py` verbs: `get`, `set --mode`, `exclude ENTRY...`,
`marker --line`, `instructions --from`, `companion bind|show|commit` (module docstring USAGE; `CMD_*` constants). No
`reinstall-check` verb exists on this branch (it is #183's). Hooks: `python .claude/hooks/hooks.py registration --local
--no-commit`, then `selftest` (row "Parts 6.2, 12.2"). Git hooks: `python scripts/setup_hooks.py --hook-source
<staging>/templates/githooks` (rows "Part 2.2 items 1, 2, 4", "Part 2.3").

Work-tree paths, each excluded with a `/`-anchored entry before it is written (Rule 8 entry rule): the `.claude/`
directories (one entry each, or `/.claude` whole): hooks, rules, agents, commands, docs (row "Parts 8.2, 8.3, 12.1,
13.1"); `.claude/settings.local.json` (permissions, row "Parts 0.2, 5.1"; the hook registration);
`.claude/FRAMEWORK_COMMIT` (`marker`); `CLAUDE.local.md` (`instructions`; CLAUDE.md never touched); `.mcp.json`; every
file under `scripts/` by its own entry (check scripts, the Part 5.3 copies incl. `scripts/install_mode.py` and
`scripts/framework_settings.py`, the reaper); `config/framework.json`, `credentials/`; the Part 9 docs;
`.vscode/settings.json`; `venv/`, `tmp/`. Never written: `CLAUDE.md`, `.claude/settings.json`, `.gitignore`,
`.gitattributes`, `pyproject.toml`, `.pre-commit-config.yaml`, `.githooks/`, `.secrets.baseline`.

Git common dir, shared by every linked worktree: `framework-install-mode.json`, `info/exclude` (install_mode FILES);
`framework-root.json` (companion bind); `framework-hooks/`, `framework-hooks-chain.json` (setup_hooks FILES); the local
`core.hooksPath` = absolute `<common>/framework-hooks` (common `config`); `ci-outage-mode` (templates/githooks/pre-push
docstring).

Code facts:
- `hooks.LAUNCHER`: dir = `CLAUDE_PROJECT_DIR` or cwd; `<dir>/.git` (dir or `gitdir:` file) → `commondir` →
  `framework-root.json`. Usable record → `<root>/.claude/hooks/hooks.py`; none → `<dir>/.claude/hooks/hooks.py`; file
  absent → exit 0, no gate (comment above `LAUNCHER`). With a companion bound, a worktree reaches the companion's runtime
  (`companion bind` copies `.claude/hooks/` and the hidden `scripts/` files there); at stage 1 the worktree is inert.
- `registration_block(no_commit=True)` holds no path (`<python> -I -X utf8 -c <LAUNCHER> <event> --no-commit`), so a
  copied `settings.local.json` is valid in a worktree.
- `hooks.installed_project_dir`: `CLAUDE_PROJECT_DIR` when set, else the directory above `.claude/hooks`.
- `hooklib.local_settings_file` / `_local_settings_root`: the main checkout's file for a linked worktree on macOS/Linux;
  the worktree's own on Windows (`os.name == "nt"`).
- `hooks.selftest` → `_hooks_start_line` → `local_registration_check` on that file when settings.json registers nothing:
  on Windows AC-2 passes in a worktree only if `<wt>/.claude/settings.local.json` holds the full registration.
- Git hooks (pre-push docstring, `PrePushHook.no_commit`, `full_checks`): records from the common dir; the push runs
  `<framework root>/scripts/run_checks.py` and `run_tests.py` with that root's venv; root = parent of the common dir
  (main checkout) or the record's root. A worktree needs nothing for its git hooks.
- `install_mode.hidden_paths` keeps an entry only where the path exists under the checkout, so run_checks/run_tests in
  a worktree ignore whatever is carried.

## 2. Git facts

- Exclude: gitignore lists "Patterns read from `$GIT_COMMON_DIR/info/exclude`"; gitrepository-layout `info`: "This
  directory is ignored if $GIT_COMMON_DIR is set and "$GIT_COMMON_DIR/info" will be used instead." One file serves every
  worktree. Not quoted: that `/`-anchored entries anchor at each worktree's top (the E2E check asserts it).
- core.hooksPath: git-worktree CONFIGURATION FILE: "By default, the repository `config` file is shared across all
  worktrees."; a per-worktree value needs `extensions.worktreeConfig` and `git config --worktree`. `setup_hooks`
  `_refuse_worktree` refuses a worktree-scope value.
- remove: "Only clean worktrees (no untracked files and no modification in tracked files) can be removed. Unclean
  worktrees or ones with submodules can be removed with `--force`." builtin/worktree.c `check_clean_worktree` runs
  `status --porcelain --ignore-submodules=none --untracked-files=normal` (no `--ignored`): ignored files do not block;
  `delete_git_work_tree` → `remove_dir_recursively(&sb, 0)` deletes them. Untracked, unignored carried files need
  `--force`. The docs say nothing explicit about ignored files.

## 3. Claude Code facts (code.claude.com/docs/en/worktrees unless named)

- `.worktreeinclude` (DOCUMENTED): at "your project root", gitignore syntax, "Only files that match a pattern and are
  also gitignored are copied"; it applies to every worktree Claude Code creates with git (`--worktree` worktrees,
  subagent worktrees, the desktop app's parallel sessions). Plain `git worktree add`: not covered; issue
  anthropics/claude-code#83953 (closed, not planned) says such a worktree "gets nothing". Untracked file, and whether
  info/exclude counts as gitignored: NOT FOUND.
- Symlinks (DOCUMENTED): Claude Code refuses to create a worktree when `.claude`, `.claude/worktrees`, or the worktree
  directory itself is a symlink. /memory: a `.claude/rules/` symlink whose target is outside the working directory
  loads only after external-import approval, then only rules without `paths`; Edit and Write refuse to write through a
  symlink.
- Read-through (DOCUMENTED): no `.claude/skills` at the worktree root → the main checkout's skills load; the same
  read-through covers `.claude/agents` and `.claude/commands`, whether the worktree is made with `--worktree` or with
  `git worktree add`. A worktree with its own copy loads only that copy.
- settings.local.json (DOCUMENTED, /settings "Where Claude Code keeps the local file"): in a worktree, the file at the
  main checkout's root, except on Windows (it stays with `.claude/settings.json`). `.claude/settings.json` is read from
  the session's primary working directory. Matches `hooklib.local_settings_file` (#96).
- CLAUDE.local.md (DOCUMENTED, /memory): a gitignored `CLAUDE.local.md` only exists in the worktree where it was
  created; CLAUDE.md and CLAUDE.local.md load from the current working directory and the directories above it.
  INFERENCE: a session started in `<main>/.claude/worktrees/issue-N` has the main checkout above it, so the main
  CLAUDE.local.md loads through that walk; not stated for this layout. Parent `.claude/rules/`: implied only by the
  `claudeMdExcludes` example.
- Desktop worktree session (DOCUMENTED): settings, hooks, skills, agents, commands, `.mcp.json` from the main checkout
  root, `${CLAUDE_PROJECT_DIR}` there; `CLAUDE.md` files and `.claude/rules/` still load from the worktree folder.
- EnterWorktree (DOCUMENTED): `${CLAUDE_PROJECT_DIR}` still points at the directory the session started in; the hook
  input `cwd` follows Claude.
- Bash tool (DOCUMENTED, /plugins/manifest-reference "Where each variable resolves"): the variables, `CLAUDE_PROJECT_DIR`
  among them, are not present in the environment of commands run through the Bash tool. So
  `cd <wt> && python .claude/hooks/hooks.py selftest` takes the project from the carried file's location.

## 4. The framework's worktree sites

| Site | add | remove |
|---|---|---|
| work-issue.md "Step 3: Worktree off freshly-fetched `origin/<main>`" | `git worktree add .claude/worktrees/issue-<X> -b issue-<X>-<slug> origin/<main>` | — |
| work-issue.md "Close out — every mode" | — | venv first, `git worktree remove .claude/worktrees/issue-<X>`, `git branch -D` |
| issue-work-orchestrator.md `## PREPARE` step 2 | same as Step 3 | — |
| `## MERGE_CLEANUP` step 2 | — | plain; `--force` only after confirming nothing is lost |
| `## HAND_OFF` step 4 | — | "Clean up as MERGE_CLEANUP step 2" |
| `## UPDATE` item 2; items 6, 7, 8 | `git worktree add -b framework-update-<tag> .claude/worktrees/issue-<N> origin/framework-update-<tag>` | "remove the worktree" |
| close-session.md "Step 6" | — | plain; `--force` after confirming |
| continue-work.md | none (checks `git worktree list`, resumes MERGE_CLEANUP) | — |
| framework-update.md item 3 (red update PR) | `git worktree add -b <B> .claude/worktrees/<B> <remote>/<B>` | `git worktree remove .claude/worktrees/<B>` |
| prompts/update.txt step 3 "Isolate"; "## Deliverable" | worktree on `framework-update-<YYYYMMDD>` | "remove your worktree and branch" |
| framework_update_issue.py `ModeStep._settings_pull_request` (`mode`) | `worktree add --detach <tempdir>/worktree <tip>` | `_remove` (`--force`), `_prune` |
| merge_steward.py train build | `worktree add --detach <steward-train-*>` | `worktree remove --force` |

Precedent: update.txt "## Settings: config/framework.json (issue 91)" item 1 copies the main checkout's ignored
`config/gitlab.json` into the update worktree "with one shell `cp`", because "A linked worktree holds only tracked
files". Gate: `gate_claim.WORKTREE_ADD_RE` matches the command text, so a script that hides `git worktree add`
escapes `claim-before-worktree`. Delegates inherit the session cwd (the main checkout); commands run as `git -C <wt>`
or `cd <wt> && …`. No-commit updates are #183; the steward is skipped on a no-commit install (#172).

## 5. Copy vs link

- Copy: no privilege on any OS; isolated; ignored copies go with a plain `git worktree remove`. A snapshot, stale after
  the main install updates. Must skip `.claude/worktrees/`, `.claude/agent-state/`, `.claude/specs/`. A copied
  `settings.local.json` carries its `env` block, which holds the main checkout's absolute `tmp/os-temp`
  (`no-environment-vars.md` Clarification 2). Copying `credentials/` duplicates secrets.
- POSIX symlink: no privilege; git's dir.c `remove_dir_recurse` uses `lstat` and unlinks a link instead of descending.
  Claude Code: a `.claude` symlink blocks worktree creation; a rules link to the main checkout is an external import;
  Edit and Write refuse to write through links.
- Windows symlink: needs SeCreateSymbolicLinkPrivilege or administrator unless Developer Mode is on (docs.python.org
  os.symlink).
- Windows junction: no privilege; directories only, local volumes only (Microsoft, hard links and junctions). Python's
  `os` documents no way to create one. Git for Windows PR #6151 (merged 2026-03-31): before it, `git worktree remove`
  traverses NTFS junctions and deletes the target's content.
- Hard link: files only, same volume; a change through any link is visible through every link, so a worktree edit
  changes the main install.
- `.claude/worktrees/` lies inside `.claude/`: linking the worktree's `.claude` to the main one makes
  `<wt>/.claude/worktrees` the directory that holds the worktree itself.

## Open points

1. Untracked `.worktreeinclude`, and whether info/exclude matches count as gitignored: not documented.
2. Whether a session in a nested worktree loads the main CLAUDE.local.md and `.claude/rules/` through the parent walk:
   inference only.
3. The Git for Windows release that ships PR #6151, and the installed git version: not established.
4. Anchoring of `/` entries of info/exclude per linked worktree: not quoted (the end-to-end check asserts it).

## Sources

- https://code.claude.com/docs/en/worktrees ; /settings ; /memory ; /plugins/manifest-reference ; /skills
- https://github.com/anthropics/claude-code/issues/83953
- https://git-scm.com/docs/git-worktree ; gitrepository-layout ; gitignore ; githooks
- git builtin/worktree.c, dir.c (github.com/git/git master)
- https://github.com/git-for-windows/git/pull/6151
- https://docs.python.org/3/library/os.html
- https://learn.microsoft.com/en-us/windows/win32/fileio/hard-links-and-junctions
