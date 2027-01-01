# Best-practice review — issue #194 design, iteration 01

No MCP documentation server covers git or kiro.dev; the official web documentation was read 2027-01-01, and the git
behaviours were run against git 2.53.0.windows.2 in a throwaway repository with a linked worktree.

The checked choices all hold:
- `$GIT_COMMON_DIR/info/exclude` as the clone's exclude file, and `.gitignore` taking precedence over it
  (git-scm.com/docs/gitignore, the precedence list). The run showed the exclude file applying in the linked worktree.
  A `!/keep-me.txt` line in `.gitignore` re-included a file that had its own `/keep-me.txt` entry.
- The search form `git grep --untracked --no-exclude-standard -n -e <pattern> -- <path>`
  (git-scm.com/docs/git-grep: `--untracked`, `--no-exclude-standard`, `-e` "should be used in scripts passing user
  input"). It found a file under the excluded `/.kiro`, in the main checkout and in the worktree. Without `--untracked`,
  git refuses: `fatal: --[no-]exclude-standard cannot be used for tracked contents`.
- `git status --porcelain --untracked-files=all`, which lists untracked files under `status.showUntrackedFiles=no`
  (git-scm.com/docs/git-status: the configuration variable changes only the default) and lists no ignored file
  without `--ignored`.
- `git check-ignore -v -z --non-matching --stdin`, which reports the parent directory's `/.kiro` for
  `.kiro/steering/native.md`, the `.gitignore` source for a `!` match and empty fields for a path that matches nothing.
- Kiro: grep and glob "Respect `.gitignore`" (kiro.dev/docs/reference/built-in-tools/); the read-blocking sources are
  `.kiroignore`, `~/.kiro/settings/kiroignore` and `core.excludesfile`, not `info/exclude`
  (kiro.dev/docs/kiroignore/); steering lives in `.kiro/steering/` with `inclusion: always`
  (kiro.dev/docs/steering/); an agent's `prompt` `file://` path resolves relative to the agent file, and `name` is
  derived from the filename (kiro.dev/docs/custom-agents/configuration-reference/). That last page matches E2E-5's
  oracle.
- The pre-push hook is loaded with `SourceFileLoader` + `spec_from_loader` + `exec_module`, as
  `test/test_git_hooks.py` does, not the deprecated `load_module`.

### BP-C1 — The check-ignore source oracle does not name the form git prints
Severity: C
Location: design.md § Testing Strategy, "The end-to-end check" (E2E-2)
Defect: git prints `-v`'s `<source>` for the exclude file "relative to the repository root"
  (git-scm.com/docs/git-check-ignore, OUTPUT), so the main-checkout world T reads `.git/info/exclude`, while a linked
  worktree printed the absolute `<common>/info/exclude` in the run. A literal comparison with the absolute
  `<common>/info/exclude` therefore fails on T.
Material-because: none. It is a clarification: the implementer finds it on the first red run.
Proposed-edit: after "one `git check-ignore -v -z --non-matching --stdin` call over every written path" add ", whose
  source field, resolved against T's root, is `<common>/info/exclude`".

### BP-C2 — Kiro's documentation says nothing about whether the agents' `resources` globs honour ignore files
Severity: C
Location: requirements.md § Residuals (the probe row)
Defect: every Kiro agent loads steering through `"resources": ["file://.kiro/steering/**/*.md"]`
  (`clients/kiro/agents/*.json`). The configuration reference does not say whether that glob's expansion honours
  ignore files. research/kiro-behaviour.md §1 found ripgrep's `ignore` walker in the CLI binary. So the residual
  probe's "loads" should name this second load path beside IDE steering.
Material-because: none. It restates the wording of an existing residual.
Proposed-edit: in the first residual, after "that an excluded `.kiro/` loads in the Kiro IDE and CLI" add "(steering,
  and the agents' `file://.kiro/steering/**/*.md` resources)".

## Residuals

- C: if the target's `.gitignore` re-includes the directory itself (`!/.kiro` or `!.kiro/`), status lists every file
  under `.kiro/` (seen in the run). PART 13 item 14's delete rule (AC-2.5) then removes the whole Kiro install. A `!`
  line for a single file under `.kiro/` cannot re-include it: "It is not possible to re-include a file if a parent
  directory of that file is excluded" (git-scm.com/docs/gitignore). This is a consequence of the frozen AC-2.5, so it
  is routed to the ledger.

CLEAN
