# Using the framework in repositories that accept none of its files (2026-12-19)

**Scope.** Research report; nothing was changed. The decisions taken on it are recorded in §8 (2026-12-28). The
question: some projects, open-source ones in particular, do not allow development assets such as this framework's
files to be committed. Can the framework be used there, and do other software-factory frameworks or similar assets
address the case? Four research lanes ran in parallel (the
framework's own footprint, Claude Code and Kiro configuration, git techniques, prior art and open-source policy).
The Claude Code claims were re-read against the vendor pages afterwards; three prior-art claims were spot-checked.

**Citations.** A URL (without `https://`) or a repository path plus a section or symbol follows each claim.
"Inference:" marks reasoning that no source states. "(unverified)" marks a claim seen only in a search summary or a
secondary source. Repository paths are product files. Vendor pages were read on 2026-12-19.

## 1. The answer in brief

**Yes, for the part that runs on the developer's machine. No, for the part that runs on the upstream forge.**

| Part of the framework | Can it work with nothing committed upstream? |
|---|---|
| Rules, agents, commands, skills, hook gates | Yes. Claude Code and Kiro both load them from places git never sees (§4) |
| Local checks and tests | Yes, after the scripts stop assuming their own location is the project root (§7) |
| Run state, memory, transcripts, credentials, temp files | Already local and ignored today (§3) |
| Specs, findings ledger, lessons, the project map | Only if they move out of the upstream tree: today the workflow commits them (§3) |
| Git hooks | Yes, from outside the tree, but they must chain to the upstream's own hooks and lint profile (§4.3) |
| Per-issue worktrees | With rework: untracked files do not appear in a new worktree (§4.4) |
| CI workflows, merge steward, verdict watcher, labels, claims, update pull requests | No. They need files on the upstream default branch or write access to its tracker. A companion repository or a fork can stand in for CI (§6 option C) |

Three further findings change the shape of the work:

1. **The framework has no such mode today, and two earlier reports rejected the nearest designs** (a plugin, a global
   install) for the normal case. Their objection, "gates outside the reviewed repository", does not apply here: the
   target refuses the gates in its tree anyway (§3.3).
2. **No surveyed framework solves the whole case.** The spec-driven ones treat the committed spec as the source of
   truth; GitHub Spec Kit closed a request for a global mode as not planned. Beads is the only one with a named
   switch (`bd init --stealth`, `bd init --contributor`). A handful of small purpose-built tools hide personal agent
   files; none covers CI, git hooks, worktrees or team state (§5).
3. **Hiding the files does not settle the policy question.** Some projects ban AI-assisted contributions outright;
   others require a disclosure that this framework's `no-ai-attribution.md` rule forbids writing. A no-commit mode
   needs a per-target disclosure setting, and must not be offered as a way around a ban (§2).

**Decided on 2026-12-27 and 2026-12-28** (§8): the companion repository, reached through the hidden-in-tree stage,
for both kinds of target, for Claude Code and Kiro, for a team from the first stage; the framework writes no
disclosure. The work is issue #166 with 18 child issues (§8.1). The text below is the recommendation as it stood.

**Recommended direction** (Inference, for your decision in §8): a *companion repository* that owns everything the
framework normally commits (specs, ledger, lessons, map, delivery settings, CI), combined with tooling that reaches
the upstream clone without being tracked. Start with the cheapest carrier, files in the tree hidden through
`.git/info/exclude`, and move the tooling into a Claude Code plugin later. The work is larger than tier L and would
be split into issues.

## 2. The use case and the norm

### 2.1 Three kinds of target

| Kind | Examples | What a no-commit mode means there |
|---|---|---|
| Accepts AI-assisted work, does not want tool files in the tree | Linux kernel (a patch adding `CLAUDE.md`, `GEMINI.md`, `.cursorrules` was objected to on the list; a maintainer argued they are personal and belong in an ignore file: lkml.indiana.edu/hypermail/linux/kernel/2508.1/10572.html); cue-lang keeps its OpenSpec tooling ignored (github.com/cue-lang/cue/commit/6a78eff55d0ed36cea1dfcb3dbd6cefbf7b56ed1); mflux ignores `CLAUDE.md`, `.claude/agents/` and `.mcp.json` and points contributors at `.git/info/exclude` (github.com/mflux-community/mflux/blob/main/docs/development/Claude-setup.md); client repositories with the same wish | The intended use case |
| Accepts AI-assisted work under conditions | LLVM: human in the loop, disclosure required, autonomous agents banned (llvm.org/docs/AIToolPolicy.html). QEMU: small fixes and tests allowed, an `AI-used-for:` trailer (qemu.org/docs/master/devel/llm-usage.html). Kubernetes: disclosure in the pull request text, AI trailers prohibited (kubernetes.dev/docs/guide/contributing/). Django, Ghostty, Rust, CPython, Apache similar in kind | Usable only with a per-target disclosure setting and a human author of record |
| Refuses AI-assisted contributions | Gentoo (wiki.gentoo.org/wiki/Project:Council/AI_policy), NetBSD (netbsd.org/developers/commit-guidelines.html), Zig (ziglang.org/code-of-conduct/), Servo (book.servo.org/policy/ai-usage.html) | Out of scope. The contribution itself is refused; hiding the tooling would be misrepresentation |

None of the written policies that were fetched addresses agent configuration files as such; that stance shows only in
mailing-list threads, issues and ignore files. The picture is not one-sided: 495 of the 1,000 most-starred
repositories carry some agent instruction file (simplify-software.org/blog/agents-md), and systemd, rust-lang/rust and
Apache Pulsar commit an `AGENTS.md`.

### 2.2 Obligations that remain with zero footprint

- **Disclosure formats contradict each other.** QEMU wants `AI-used-for:` without the tool name, LLVM suggests
  `Assisted-by:`, Apache recommends `Generated-by:`, Kubernetes forbids such trailers and wants the disclosure in the
  pull request text (URLs above; apache.org/legal/generative-tooling.html).
- **This collides with a fleet rule.** `clients/claude/rules/no-ai-attribution.md` forbids any attribution of work to a
  tool in commits, pull requests and issues. On a target of the second kind, following the rule breaks the target's
  policy.
- **Human-written prose.** LLVM, QEMU and Kubernetes refuse AI-written commit messages or pull request descriptions;
  the framework's agents write both today (`clients/claude/commands/work-issue.md`).
- **Sign-off.** Only a human may add `Signed-off-by`
  (github.com/torvalds/linux/blob/master/Documentation/process/coding-assistants.rst).
- **Autonomy.** LLVM bans autonomous agents; `/auto-work` is one.

## 3. What the framework puts into a project today

Source: `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `prompts/update.txt`, `src/hooks/`, `src/payload/`,
`templates/`. Part numbers refer to `prompts/setup-claude.txt`.

### 3.1 Footprint by class

| Class | Files | Today | Zero-commit status |
|---|---|---|---|
| Already local | `.claude/settings.local.json`, `.claude/agent-state/`, `.claude/worktrees/`, `credentials/*`, `tmp/`, `/reports/` | ignored (Part 3) | No change, except that the ignore entries are written into the tracked `.gitignore` |
| Instructions | `CLAUDE.md`, `.claude/rules/`, `.claude/agents/`, `.claude/commands/`, `.claude/docs/`, `.claude/specs/_workflow/phases/`, `.mcp.json` | committed (Parts 8, 12.1, 0.1) | Movable (§4.1) |
| Hook runtime | `.claude/hooks/` and the registration block in `.claude/settings.json` (Part 12.2) | committed | Movable; the registration can live in `settings.local.json` (§4.1), but `hooks.py` `registration_check` reads only `.claude/settings.json` |
| Scripts | `scripts/run_tests.py`, `run_checks.py`, the forge wrapper and its package, `memory_compile.py`, `merge_steward.py`, others; their tests in `test/` | committed; CI calls them (Part 7) | Movable for local use; path assumptions in §3.2 |
| Git hooks | `.githooks/pre-commit`, `.githooks/pre-push`, `.pre-commit-config.yaml`, `.secrets.baseline`, `core.hooksPath=.githooks` (Parts 2.2, 2.3) | committed | Must move out of the tree and stop imposing the framework's lint profile (§4.3) |
| Edits to files the project owns | `.gitignore`, `.gitattributes`, `pyproject.toml` (ruff, mypy, pytest, bandit sections, dev extras), `README.md`, existing CI files, `.vscode/settings.json` (Parts 3, 4, 7, 10) | committed | Not possible; each needs an out-of-tree equivalent |
| Work products | `.claude/specs/<feature>/` (Part 12.4 "do NOT ignore"), `docs/findings-ledger.md`, `docs/lessons-learned.md`, `docs/forLLMConsumption.md`, `.claude/FRAMEWORK_COMMIT` | committed; under `/work-issue` the spec is its own pushed commit (Part 13.1b) | Must be stored elsewhere |
| Forge side | CI workflow files, `merge-steward.yml`, `config/delivery.json`, twelve labels, the in-progress claim (label and assignee), issue comments, branch protection, update pull requests (Parts 7, 7.1, 5.3; `prompts/update.txt` step 8) | on the default branch or the tracker | Not possible upstream |

### 3.2 Path assumptions in the code

- `src/hooks/hooklib.py` `Host`: `config_dir=".claude"`, `hooks_dir=".claude/hooks"`, project root from
  `CLAUDE_PROJECT_DIR` (Kiro: `.kiro`, `.kiro/hooks-bin`, `KIRO_PROJECT_DIR`). Frozen constants, no override.
- `src/hooks/hooks.py` `LAUNCHER`: `<project>/.claude/hooks/hooks.py`; exits 0 when the file is absent.
- `src/hooks/hooklib.py` `DELIVERY_CONFIG`, `project_wrapper`: `config/delivery.json`, `scripts/<forge>_wrapper.py`;
  the gates fail open when these are absent.
- `src/payload/scripts/memory_compile.py`, `merge_steward.py`: root is the parent of the script's own directory.
- `src/payload/scripts/github_wrapper.py`, `run_checks.py`: paths relative to the current directory
  (`credentials/github-pat.txt`, `scripts/run_tests.py`, `reports/`).
- `templates/githooks/pre-commit`: the venv at the main checkout, `.pre-commit-config.yaml` in the worktree.

### 3.3 What the repository already says about this

No install mode based on a local exclude file, an overlay or a location outside the tree exists in `prompts/`,
`clients/`, `src/` or `templates/`. Two earlier reports considered neighbours of it for the normal case and turned
them down:

- [framework-self-update-2026-11-29.md](framework-self-update-2026-11-29.md), Appendix B, design "Plugin plus
  companion": scored lowest; the stated flaws were gates outside the reviewed repository, none on a clone without the
  plugin, and one untracked settings line turning them off.
- [self-hosting-proposal-2026-11-07.md](self-hosting-proposal-2026-11-07.md) §8: a global install was rejected in
  favour of the in-repository pinned install.

Inference: both objections assume a repository that can carry the gates. Where it cannot, the comparison is between
gates held locally and no gates at all, and the weakness (an untracked setting disables them) is the accepted price.

### 3.4 The hardest blockers, in order

1. CI and delivery need files on the upstream default branch and write access to its tracker.
2. The workflow commits its own artefacts into the target: specs, ledger rows, ignore and attribute edits.
3. Worktrees branch from `origin/<main>`; untracked framework files are absent there.
4. Fixed `.claude` and script-relative roots.
5. The git hooks rewrite or block upstream source to the framework's lint profile (ruff `--fix`, format, bandit,
   mypy, a secret scan that fails without `.secrets.baseline`).
6. An outside contributor cannot label, assign or close upstream issues.
7. Clean-tree checks count untracked files: `src/hooks/gate_reinject.py`, `clients/claude/rules/keep-git-clean.md`,
   `clients/claude/commands/close-session.md`.

## 4. The mechanisms available

### 4.1 Claude Code

| Asset | User scope `~/.claude/` | Uncommitted project files | Plugin | Other |
|---|---|---|---|---|
| Always-on instructions | `~/.claude/CLAUDE.md`, `~/.claude/rules/`: every project on the machine | `CLAUDE.local.md` at the project root, loaded beside `CLAUDE.md`; it may import `@~/…` files, four hops deep, after a one-time approval dialog | **Not carried**: a `CLAUDE.md` at the plugin root is not loaded; instructions go into a skill | `--add-dir <dir>` with `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1` loads that directory's `CLAUDE.md` and `.claude/rules/*.md` (not path-scoped rules); `--append-system-prompt-file`; a `SessionStart` hook printing context |
| Agents, commands, skills | yes | untracked `.claude/agents`, `.claude/commands`, `.claude/skills` | yes, namespaced `plugin:name` | `--plugin-dir` for one session |
| Hooks | `~/.claude/settings.json` | `.claude/settings.local.json` (same events and input as project hooks; reloaded on change) | `hooks/hooks.json`, scripts addressed by `${CLAUDE_PLUGIN_ROOT}` | `--settings <file>` |
| Permissions, `env` block | yes | `settings.local.json`; its allow rules need no trust step while untracked | no | `--settings`, managed settings |
| MCP servers | `~/.claude.json` | none uncommitted at project scope | `.mcp.json` in the plugin | `--mcp-config` |
| Executables | — | — | `bin/` is on the Bash tool's `PATH` while the plugin is enabled | — |
| Persistent data | `~/.claude/projects/<project>/` (memory, transcripts) | — | `${CLAUDE_PLUGIN_DATA}`, kept across plugin updates | — |

Sources: code.claude.com/docs/en/memory, /settings, /plugins-reference, /cli-reference, /worktrees.

Facts that decide a design:

- **`settings.local.json` is the one project-scoped carrier that needs no ignore entry.** Claude Code adds
  `**/.claude/settings.local.json` to the user's global git excludes the first time it writes the file; it outranks
  the committed `settings.json` (code.claude.com/docs/en/settings).
- **A plugin can be enabled for one project only**: `enabledPlugins` in `settings.local.json` is the local scope
  (code.claude.com/docs/en/settings; scope details from the plugin pages, read by the research lane).
- **User scope is not project scope.** `~/.claude/rules/` applies to every project; nothing there is limited to one
  repository except by `paths:` patterns or by `claudeMdExcludes` in other projects.
- **The `AGENTS.md` trap.** By default Claude Code reads a repository's `AGENTS.md` only when no `CLAUDE.md` or
  `CLAUDE.local.md` exists at or above the working directory. An overlay that adds either hides the upstream's own
  agent guidance unless "Project instructions" is set to `claude-md-and-agents-md`
  (code.claude.com/docs/en/memory, "When Claude Code reads AGENTS.md").
- **No symlinked `.claude`.** Worktree creation refuses when `.claude` or `.claude/worktrees` is a symlink; a rules
  symlink pointing outside the working directory is treated as an external import needing approval; Edit and Write
  refuse to write through a symlink (code.claude.com/docs/en/worktrees, /memory).

### 4.2 Kiro

- Global steering in `~/.kiro/steering/` applies to all workspaces; workspace steering wins a conflict; an
  `AGENTS.md` placed there is picked up (kiro.dev/docs/steering/).
- Global skills and hooks locations exist; **no global location for specs was found** in the pages searched
  (kiro.dev/docs/configuration/, read by the research lane).
- The framework's Kiro hook registration lives inside the committed `.kiro/agents/*.json` descriptors
  (`prompts/update.txt` step 6). Whether Kiro loads agent descriptors from the home directory with hooks intact was
  not verified.
- Inference: Kiro's uncommitted route is an ignored `.kiro/` in the tree; it has no per-project carrier outside it.

### 4.3 Git

| Technique | What it gives | Documented limits |
|---|---|---|
| `.git/info/exclude`, `core.excludesFile` | Per-clone or per-user ignore patterns, never transmitted; one `info/exclude` serves every linked worktree | Does nothing for tracked files. `git clean -x` deletes ignored files; `git stash -a` stashes then removes them. ripgrep skips them by default (git-scm.com/docs/gitignore, /git-clean, /git-stash; github.com/BurntSushi/ripgrep GUIDE.md) |
| `update-index --skip-worktree` / `--assume-unchanged` | Hides a local edit to a tracked file | The git manual says this "does not work as expected" and that git has no way to ignore changes to tracked files (git-scm.com/docs/git-update-index). Not usable for `.gitignore` or `pyproject.toml` |
| `core.hooksPath` to an absolute path outside the tree, applied to one clone with `includeIf "gitdir:…"` | Hooks with no file in the repository | It replaces `.git/hooks`: the upstream's own hooks stop unless the external hook calls them. pre-commit refuses to install while it is set; husky overwrites it on `npm install` (git-scm.com/docs/git-config; pre-commit.com; github.com/typicode/husky `index.js`). `--no-verify` skips it |
| Second repository over the same tree (`--git-dir` elsewhere; vcsh; git-dupe) | History for scattered local files at their expected paths | Each linked worktree needs its own setup; exposed to `git clean -x`, `git stash -a`, `git add -f` and to an upstream that later adds the same path (github.com/RichiH/vcsh; github.com/BrianWeiHaoMa/git-dupe) |
| Independent repository nested in one excluded directory | Versioned, and `git clean` refuses to delete an untracked nested repository without a second `-f` | Files must all sit under that one directory (git-scm.com/docs/git-clean) |
| NTFS junctions or symlinks into the tree | Files appear at expected paths | Symlinks need a privilege or Developer Mode on Windows; `git worktree remove --force` is reported to delete through junctions (secondary sources); Claude Code's symlink refusals in §4.1 (gitforwindows.org/symbolic-links.html) |
| Parent "wrapper" directory around the upstream clone | Config found by tools that walk up: `CLAUDE.md` and `CLAUDE.local.md`, ruff, pytest | `.claude/settings.json` is read from the session's primary working directory, not from parents; husky and pre-commit do not walk up (code.claude.com/docs/en/settings; docs.astral.sh/ruff/configuration/; docs.pytest.org/en/stable/reference/customize.html) |
| jj `git.private-commits` | A revset jj refuses to push | The commits still exist locally; jj snapshots untracked files unless ignored (docs.jj-vcs.dev/latest/config/) |

CI without a file in the upstream:

- **A fork.** Workflows are disabled on forks until enabled; a `push`-triggered workflow on a fork-only branch runs;
  `workflow_dispatch` and schedules need the file on the fork's default branch. Commits pushed to any repository of a
  fork network are reachable from the others, so tooling commits on a public fork are not private
  (docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows;
  docs.github.com/en/pull-requests/collaborating-with-pull-requests/working-with-forks/about-forks).
- **A private companion repository** whose workflow checks out the upstream ref with `actions/checkout`
  (`repository`, `ref`, `path`); no upstream commit is involved (github.com/actions/checkout).
- **Local runners**: `act -W <dir>` reads workflows from outside `.github/workflows`; `gitlab-ci-local --file`
  (nektosact.com/usage/index.html; github.com/firecow/gitlab-ci-local).

Leak guards: a `pre-push` hook receives the remote and the pushed refs and aborts on a non-zero exit;
`push.default nothing` forces an explicit refspec (git-scm.com/docs/githooks, /git-push).

### 4.4 Worktrees

- git: a linked worktree is a fresh checkout; untracked and ignored files are absent
  (git-scm.com/docs/git-worktree).
- Claude Code reads **untracked** `.claude/skills`, `.claude/agents` and `.claude/commands` through from the main
  checkout when the worktree has none; `CLAUDE.md` and `.claude/rules/` load from the worktree, where they are
  absent. A `.worktreeinclude` file at the project root copies ignored files into worktrees Claude Code creates
  (code.claude.com/docs/en/worktrees). Whether an *untracked* `.worktreeinclude` is honoured was not verified.
- In a desktop-app worktree session, settings, hooks, skills, agents, commands and `.mcp.json` are read from the main
  checkout's root and `${CLAUDE_PROJECT_DIR}` points there (same page).
- `settings.local.json` is read at the main checkout's root from a worktree, **except on Windows**, where it stays
  with the session's own directory (code.claude.com/docs/en/settings, "Where Claude Code keeps the local file").
  Inference: on Windows a terminal session started inside a worktree finds no local settings, so hooks registered
  only there do not run.
- The framework's own per-issue worktrees (`git worktree add` off `origin/<main>`, Part 13.1) get nothing untracked.

## 5. Prior art

### 5.1 Frameworks

| Tool | Where its files live | No-commit mode | Source |
|---|---|---|---|
| Beads | `.beads/` in the repository | **Yes, named.** `bd init --stealth` skips hook installation and agent-file edits and turns off its git steps; `bd init --contributor` routes planning issues to a separate repository such as `~/.beads-planning`; `BEADS_DIR` relocates the database | github.com/gastownhall/beads |
| GitHub Spec Kit | `.specify/`, `specs/`, agent directories | No; a global mode was closed as not planned | github.com/github/spec-kit/issues/2612 |
| OpenSpec | `openspec/` and agent skill directories | No flag; maintainers point to `.git/info/exclude` | github.com/Fission-AI/OpenSpec/discussions/789 |
| Get-Shit-Done | `.planning/` in the repository, commands in `~/.claude` | `planning.commit_docs: false` plus an ignore entry; an issue reports leaks because agents commit directly | github.com/gsd-build/get-shit-done/issues/790 |
| Superpowers | Plugin under `~/.claude/plugins`; plans and specs in `docs/superpowers/` | No; the maintainer prefers committing | github.com/obra/superpowers/issues/807 |
| AI-DLC workflows | CLI per user; `aidlc/` and harness directories in the project | No; only personal settings are ignored | github.com/awslabs/aidlc-workflows |
| BMAD-METHOD, Conductor, Task Master, cc-sdd | In the repository | None found | github.com/bmad-code-org/BMAD-METHOD; developers.googleblog.com (Conductor) |
| Agent OS | Base install in `~/agent-os`, compiled into a per-project copy | Partial | buildermethods.com/agent-os/updating |
| Tessl | `tessl.json` and `.tessl/` in the project | `tessl install --global` | tessl.io/blog |
| Kiro | `.kiro/` in the workspace; `~/.kiro/` for steering, skills, hooks | Global scope, not for specs | kiro.dev/docs/steering/ |
| Hosted agents (Devin, Jules, Copilot personal instructions) | In the service | Inherent | jules.google/docs/environment/ |

The AWS agent-factory blueprint and Strands-based factories build agents rather than instrument a target repository,
so the question does not arise for them (see
[aws-agent-factory-blueprint-comparison-2026-12-19.md](aws-agent-factory-blueprint-comparison-2026-12-19.md)).

### 5.2 Tools built for exactly this problem

| Tool | Mechanism | Source |
|---|---|---|
| git-dupe | A second repository inside the project's `.git`; files stay at their paths and out of `git status`; Windows 11 supported; one init per worktree | github.com/BrianWeiHaoMa/git-dupe |
| monodev | External store; applies and removes agent files, with a managed `.git/info/exclude` block | github.com/danieljhkim/monodev |
| swarf | A project directory mirrored to a home store and a remote; `.git/info/exclude`, symlinks, a sync daemon | github.com/mschulkind-oss/swarf |
| claude-devkit | Rules, a local issue tracker and a post-commit hook, all listed in `.git/info/exclude`; local mode is its default | github.com/aaudemarspiguet/claude-devkit |
| aimhooman, garita | Outbound guards: exclude known AI artefacts at session start, unstage leaks, strip attribution, block pushes | github.com/rmyndharis/aimhooman; github.com/GHEgar/garita |

Older, non-AI precedents for the same shape: Debian asks upstreams not to ship a `debian/` directory and keeps
packaging in a separate repository overlaid at build time (wiki.debian.org/UpstreamGuide); Android `repo` local
manifests add private projects without touching the upstream manifest
(gerrit.googlesource.com/git-repo/+/HEAD/docs/manifest-format.md).

### 5.3 The patterns, and what nobody solves

Eight patterns appear: home-directory scope; a plugin or package cache; in-tree but locally excluded; a shadow
repository or overlay store; rerouting the planning state to another repository; a single stealth switch;
service-side state; an outbound guard.

None of the surveyed tools provides:

- a framework-owned CI run for a repository that will not carry its workflow files;
- shared team state tied to someone else's repository (the overlay stores are per person);
- git hooks relocated rather than skipped, coexisting with the upstream's own hook tool;
- worktrees that carry the hidden files;
- handling of the `AGENTS.md` trap of §4.1;
- a guarantee against leaks (an exclude entry is bypassed by `git add -f` or an agent committing directly);
- disclosure adapted to the target's policy;
- recovery when the upstream later adds its own file at a path the overlay occupies.

## 6. Options for the framework

All three are Inference built on §3 to §5; none exists.

**A. Local mode: the same files, in the tree, hidden.** Install as today, commit nothing. Every installed path goes
into `.git/info/exclude`; the hook registration goes into `.claude/settings.local.json`; `CLAUDE.md` becomes
`CLAUDE.local.md`; no tracked file is edited; git hooks live outside the tree and call the upstream's own; a
`pre-push` guard refuses a push containing a framework path. A nested repository gives the hidden files history.
*For:* least code change, every path assumption of §3.2 still holds. *Against:* `git clean -x` and `git stash -a`
remove the install; worktrees are empty (§4.4); a path collision when the upstream adds its own `scripts/` or
`.claude/`; nothing is shared with a second developer; no CI.

**B. Out-of-tree tooling: a Claude Code plugin plus a state directory.** Agents, commands, skills, hooks and scripts
ship in a plugin enabled at local scope; the always-on rules arrive through `CLAUDE.local.md` importing files from
the home directory, or through a `SessionStart` hook; state and work products live under `${CLAUDE_PLUGIN_DATA}` or a
per-project directory in the home directory. *For:* immune to `git clean`, present in every worktree, nothing to
collide with, updates are a plugin version. *Against:* a plugin cannot carry always-on rules (§4.1); every root
assumption of §3.2 must become configurable; Kiro has no equivalent carrier (§4.2); on Windows the local settings
file is per worktree (§4.4); this is the design the self-update report scored lowest for the normal case.

**C. A companion repository.** A private repository, yours or the team's, holds what the framework normally commits
into the target: specs, ledger, lessons, the map, `config/delivery.json`, and a CI workflow that checks out the
upstream ref or fork branch and runs `scripts/run_checks.py` on it. The upstream clone sits beside it or nested in
it. It is the Debian packaging-repository shape, and Beads' contributor mode in larger form. *For:* the only option
that gives CI, team sharing, review of specs and a place for framework updates to land as pull requests; issues and
claims can use the companion's tracker where the contributor has rights. *Against:* two repositories per project;
the upstream's own CI stays the authority for the contribution; C carries no tooling into the clone by itself, so it
needs A or B.

| Capability | A local mode | B plugin | C companion (with A or B) |
|---|---|---|---|
| Rules, agents, commands, hook gates | yes | yes, rules by import or hook | as its carrier |
| Survives `git clean -x` | no | yes | state yes |
| Works in a new worktree | no, needs a copy step | yes (Windows caveat) | as its carrier |
| Specs and ledger versioned and shared | per person only | per person only | yes |
| CI on the work | local runs only | local runs only | yes, in the companion |
| Issue claims and labels | no | no | on the companion's tracker |
| Framework updates | local re-install | plugin update | pull request in the companion |
| Kiro | yes (ignored `.kiro/`) | no | as its carrier |
| Change to the framework | moderate | large | large |

**Recommendation.** C as the target shape, because it is the only one that keeps the framework's evidence chain
(spec, review, CI verdict) alive. Reach it in stages: A first, since it needs the fewest changes and already covers a
single contributor; then the companion repository for work products and CI; B last, when the path assumptions have
been made configurable for the companion anyway.

## 7. What it would cost in the framework

Product files a no-commit mode touches, whichever option is chosen:

1. **Install prompt.** A mode switch in `prompts/setup-claude.txt` and `prompts/setup-kiro.txt`: no edit to
   `.gitignore`, `.gitattributes`, `pyproject.toml`, `README.md` or CI files; excludes written to `.git/info/exclude`.
2. **Tool configuration without `pyproject.toml`.** ruff, mypy and pytest accept a configuration file by flag
   (docs.astral.sh/ruff/configuration/; docs.pytest.org/en/stable/reference/customize.html); `run_checks.py` would
   pass it. The upstream's own lint profile, not the framework's, governs upstream source.
3. **Hook registration.** `hooks.py` `registration_check` and `selftest` accept `settings.local.json`.
4. **Roots.** `hooklib.py` `Host` and the script roots of §3.2 take a configured location (options B and C).
5. **Clean-tree checks.** `gate_reinject.py`, `keep-git-clean.md`, `close-session.md` and the agents that require an
   empty `git status --porcelain` already see nothing once the paths are excluded; the rule text that says to add a
   `.gitignore` entry needs the local-exclude alternative.
6. **Git hooks.** Outside the tree, absolute `core.hooksPath`, chaining to the upstream's hooks; no `ruff --fix` on
   upstream files; no dependency on a committed `.secrets.baseline`.
7. **Worktrees.** A copy or link step after `git worktree add` (option A), and the Windows caveat of §4.4.
8. **Work products.** Spec, ledger and lesson writes go to the companion or a local store; `/work-issue` no longer
   pushes the spec as a commit of the target.
9. **Tracker.** Claim, labels and comments either off, or pointed at the companion's tracker.
10. **Delivery.** `merge: direct` with no self-merge: the upstream's maintainers merge. The session ends at "pull
    request open, upstream CI green", a state `clients/common/docs/delivery.md` does not have today.
11. **Disclosure.** A per-target setting that overrides `no-ai-attribution.md` where the target requires disclosure,
    and switches agent-written pull request prose off where the target forbids it.
12. **Leak guard.** A `pre-push` check for framework paths and `push.default nothing`.
13. **`AGENTS.md`.** Set "Project instructions" to `claude-md-and-agents-md` in the local settings.
14. **Updates.** `.claude/FRAMEWORK_COMMIT` stays local; `prompts/update.txt` delivers by re-install or into the
    companion instead of a pull request to the target.

## 8. Decisions

All seven were answered by the operator: 2, 3 and the install question on 2026-12-27, the other five on 2026-12-28.
The questions and the verbatim answers are comments on issue #166; the work is its 18 child issues (§8.1).

1. **Which targets.** Only repositories that accept AI-assisted work but not tool files (recommended), or also those
   with disclosure conditions, which adds items 10 and 11 of §7. Repositories that ban such work stay out.
   **Decided:** both kinds are in scope ("we do not shorten the implementation of this. All of these repo types are
   in scope.").
2. **Where the work products live.** A companion repository (recommended: CI, sharing, review), or a local store
   only (simpler, one person, no CI).
   **Decided:** the companion repository is the target shape.
3. **First carrier for the tooling.** Hidden in the tree (recommended first step), or a plugin from the start.
   **Decided:** hidden in the tree first; the plugin (option B) is not part of #166. When setup is applied to a
   repository where the framework is not installed, the operator is asked for the install mode.
4. **CI stand-in.** The companion's CI (recommended), a fork branch (public, commits reachable from upstream's
   network), or local runs only.
   **Decided:** the companion's CI; until the companion exists (stage 1), the full checks run locally at push time,
   disclosed as local runs. The fork branch is out.
5. **Disclosure.** Whether a target's disclosure rule may override `no-ai-attribution.md` for that target.
   **Decided:** no. The framework never writes a disclosure and the rule stays without exception; for a target that
   requires one, the work stops before the pull request and the operator discloses by hand. This replaces the
   override of §7 item 11 and the per-target disclosure setting of §1 finding 3: the install only records that the
   target requires a disclosure.
6. **Kiro.** In the first version (only the hidden-in-tree carrier works for it), or Claude Code first.
   **Decided:** in scope of #166, as its own child issues beside the Claude Code ones.
7. **Solo or team.** One contributor per upstream, or several sharing a backlog; the second requires the companion.
   **Decided:** a team from stage 1. Stage 1 therefore needs a shared place for claims before a companion exists,
   which this report did not foresee (#191); where it lives is that issue's design choice.

### 8.1 The issues

Parent: #166. The children were filed through issue intake on 2026-12-27 and 2026-12-28. Where the code had moved
past this report (the delivery settings in `config/framework.json`, `hooks.py registration --local`, the claim
label, the update check and update issue), the issues follow the code.

| Stage | Claude Code and shared code | Kiro |
|---|---|---|
| 1, hidden in the tree | #177 install question and path, #181 hook registration, #180 checks, #179 git hooks, #176 leak guard, #178 worktrees, #172 working an issue, #183 update, #191 team coordination | #194 install question and path, #196 working an issue, #195 update |
| 2, companion repository | #182 configurable roots, #174 work products, #175 companion CI, #186 tracker and claims, #185 updates | #193 companion |

Two risks the Kiro check of 2026-12-28 added to §9: Kiro's `glob` and `grep` respect `.gitignore`
(kiro.dev/docs/reference/built-in-tools/), and it is not verified whether that covers `.git/info/exclude` or whether
an excluded `.kiro/` still loads (#194 settles it with a probe); and no headless Kiro is confirmed, so the Kiro
end-to-end checks stop at the hook boundary.

## 9. Not verified

- Kiro: loading agent descriptors and their hooks from the home directory; a global specs location; whether
  `.git/info/exclude` counts as `.gitignore` for Kiro's search tools, and whether an excluded `.kiro/` still loads;
  whether a headless Kiro session exists for an automated check.
- Claude Code: whether an untracked `.worktreeinclude` is honoured; whether
  `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD` takes effect from the `env` block of `settings.local.json`; the
  Windows worktree inference of §4.4 was read from the documentation, not run.
- No technique was tried on a real upstream clone; `git worktree remove --force` deleting through junctions rests on
  secondary reports.
- Prior art read only as search summaries: SuperClaude, claude-flow, Task Master, Factory, OpenHands, Aider, Cursor,
  Windsurf, Codex CLI, Gemini CLI, rulesync, dotagents; Mesa's, Fedora's, FreeBSD's and Godot's policies; whether
  Beads' stealth mode writes `.git/info/exclude`.
- quilt, stgit, git-series and downstream-overlay workflows were not researched.
- The policy pages change often (QEMU moved from a ban to a conditional policy; the kernel's trailer guidance
  changed in October 2026); re-read a target's policy before each use.
