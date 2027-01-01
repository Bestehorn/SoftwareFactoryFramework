# Kiro and an excluded `.kiro/` — research, 2027-01-01

Installed: Kiro CLI 2.5.1 (`kiro-cli.exe`), the IDE agent extension 1.1.718. Current docs describe CLI 3.x. Every URL
read 2027-01-01.

## 1. Search tools skip excluded files; reading is not blocked

- https://kiro.dev/docs/reference/built-in-tools/: glob and grep "Respects `.gitignore`"; `.git/info/exclude` and
  the global excludes file are not mentioned.
- The CLI 2.5.1 binary contains ripgrep's `ignore` walker (`ignore-0.4.x/src/walk.rs`, `grep-searcher-`, the strings
  `info/exclude`, `excludesfile`). The walker's defaults respect ".gitignore, .git/info/exclude and the global gitignore
  globs" (https://docs.rs/ignore/latest/ignore/struct.WalkBuilder.html). Open issue
  https://github.com/kirodotdev/Kiro/issues/8472 (Kiro 2.3.0): "glob and grep return empty results for any gitignored
  path."
- The IDE agent (`kiro.kiro-agent/dist/extension.js`): `grep_search` runs ripgrep with `--hidden --glob !.git` and never
  `--no-ignore`; the glob and file-search tools add `--no-ignore` only when the model passes
  `includeIgnoredFiles: "yes"`. ripgrep respects `$GIT_DIR/info/exclude` and `core.excludesFile`
  (https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md).
- Read permission: https://kiro.dev/docs/kiroignore/ lists `~/.kiro/settings/kiroignore` and "Git's global ignore file
  (configured via `core.excludesfile` in your git config)"; the IDE code loads exactly those plus
  `kiroAgent.agentIgnoreFiles` (default empty). `.git/info/exclude` is not on the list, so `fs_read` of
  `.kiro/steering/x.md` is allowed. A `.kiro/` entry in the GLOBAL excludes file would block reads too.

## 2. Loading

- IDE steering: `listSteeringDirectory` walks `.kiro/steering/` with no ignore check (code reading of the minified
  bundle; not stated in the docs). Only the nested `AGENTS.md` scan applies ignore rules.
- Steering, hooks and configuration docs (https://kiro.dev/docs/steering/, /hooks/, /configuration/) say nothing about
  gitignore. What gates loading is workspace trust: workspace agents are "loaded only if the workspace is trusted"
  (https://kiro.dev/docs/custom-agents/); CLI 2.33's untrusted interactive V3 session does not load hooks, agents,
  MCP servers or steering (https://kiro.dev/changelog/cli/2-33/).
- CLI 2.5.1 steering, agents and hooks: Rust, not inspected; an agent's `file://.kiro/steering/**/*.md` resource pattern
  and ignore rules: not documented.

## 3. Headless

- `kiro-cli chat --help` (2.5.1): `--no-interactive`, `-a, --trust-all-tools`, `--trust-tools <TOOL_NAMES>`, `--agent`,
  `--require-mcp-startup`, `--agent-engine <v2|v1|kas>`. Docs form: `kiro-cli chat --no-interactive "prompt"`
  (https://kiro.dev/docs/cli/headless/). The IDE has no documented headless mode.
- Authentication (https://kiro.dev/docs/getting-started/authentication/): a stored `kiro-cli login`, else the
  `KIRO_API_KEY` environment variable (Pro tiers and up; an admin enables it on a managed subscription). No file or flag
  key option is documented; the device flow needs a person at a browser.
- So a probe runs either with an environment variable (forbidden here, `no-environment-vars.md`) or on the operator's
  stored login (one human sign-in, not on a CI runner). No machine path exists for CI.

## 4. Global locations

https://kiro.dev/docs/configuration/: `~/.kiro/steering/`, `~/.kiro/agents/`, `~/.kiro/hooks/`, `~/.kiro/skills/`;
specs have no global location. Global steering failing to load in the IDE: issues #8121, #9117.
