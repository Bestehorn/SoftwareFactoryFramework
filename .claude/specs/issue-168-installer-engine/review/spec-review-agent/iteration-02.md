# spec-review-agent — design review iteration 02 (delta, issue #168, revision a2c6c0d)

## Iteration-01 A/B

- A1 (F1) — fixed: D14's step 2 sentence now exempts a `changed since install` path the lock lists as left to the
  merge; it reads correctly inside `prompts/update.txt` step 2 ("AND the inventory of step 4 finds no delta").
- B1 (F2) — fixed: "Shipped layout" now pins the `kiro` rows literally and checks every `shared` blob against
  `toolchain_manifest.install_path`. Verified against the tree: the `kiro` pairs and excludes match setup-kiro
  `### 8A.1` (only `review-contract.md` and `delivery.md` exist under `clients/common/docs/`), `### 8A.2` (every
  `src/hooks/` file but `ruff.toml` and `MIGRATION.md`; `src/hooks/tests/` holds only `*.py` and `pytest.ini`) and
  `### 8A.5` (no rewrite on prompts); every D6 `shared` row resolves through `LAYOUT` (`src/payload/` → ``,
  `templates/githooks/`, `templates/docs/`, `templates/setup-hooks.sh.template`) to the target D6 gives.

## New findings (delta)

### C1 — git's standard error can carry the source in a form the replacement does not cover
Severity: C
Location: design.md § Git calls "Process"; § Operability "Logs"
Defect: the reason line replaces the source "as given and as passed to git", but git prints a local source as its
decoded path: `git -c credential.helper= ls-remote "file:///D:/Code%20Workspace/no-such-sff-probe"` printed
`fatal: 'D:/Code Workspace/no-such-sff-probe' does not appear to be a git repository` (exit 128), which is neither
the `file:///…%20…` form D8 passes for a directory nor a relative or backslash form an operator gives, so the path
reaches the log that "Logs" says never names the source.
Proposed-edit: "Each occurrence of the source in that line — as given, as passed to git, and for a directory as
`Path.resolve().as_posix()` — is replaced by `<source>`."

### C2 — Security and Operability disagree on whether a re-run cures a rejected tag fetch
Severity: C
Location: design.md § Security Considerations "The cache" first bullet; § Operability "The cache"
Defect: Security says the rejected fetch "still updates the other refs … a re-run finds the tag cached" (the call
then completes, as git-fetch's `--atomic` text implies for a non-atomic fetch), while Operability says "Running again
does not cure a fetch that git rejects because a tag differs from the cached one".
Proposed-edit: Operability: "A fetch that git rejects because a tag differs from the cached one still stores the
other refs, so running again completes the call, but every later fetch fails the same way: check the source, then
delete the cache."

### C3 — `sha256sum --check` "in each project tree" has no point in the sequence where it can pass
Severity: C
Location: design.md § Testing Strategy, End-to-end "Checksum oracle"; AC-2.3
Defect: after AC-11.3's edit (main tree) and after `apply` (worktree, whose lock records the target digest for the
left-to-merge file per AC-5.2) one framework file differs, so AC-2.3's precondition fails and `sha256sum --check`
reports that line `FAILED`; the sentence names no step.
Proposed-edit: "On Linux, `sha256sum` is on PATH (asserted) and `sha256sum --check` must pass in each project tree
right after `install`, before AC-11.3's edit."

### C4 — The commit before `git worktree add` omits the Claude-only project's source setting
Severity: C
Location: design.md § Testing Strategy, End-to-end "Steps"
Defect: `framework_settings.py set` writes `config/framework.json`, and `read_settings(root=...)` reads
`root/config/framework.json`, so unless that file is committed the Claude-only worktree has no `update.source_url`
and its `apply` (no `--source`) refuses with "no framework source" (D8 "Source"); the projects' commits also carry no
committer identity, which the framework fixture's commit passes with `-c user.name=... -c user.email=...`.
Proposed-edit: "Each project commits the install, the Claude-only project's `config/framework.json` and AC-11.3's
edit, with the fixture's `-c user.name=... -c user.email=...` options, before
`git worktree add -b framework-update-v2000.01.03`, the worktree `apply` runs in."

CLEAN
