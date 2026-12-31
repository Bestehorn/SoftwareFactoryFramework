# Best-practice review — design, iteration 02 (delta, issue #170)

Sources: the vendors' official pages, fetched 2026-12-29. No MCP documentation server covers git, Claude Code or Kiro.
Delta scope: D4, D6, D8, D12, D13, Security Considerations, and DL-020 to DL-023.

## Closure of iteration 01

| Id | Status | Revised text |
|---|---|---|
| A1 | CLOSED | D8: "reads the newest Kiro backup: the highest-numbered `<path>.bak.<n>` when one exists, else `<path>.bak`". The requirements Glossary "Kiro backup" is restated the same way. Testing Strategy: `test_apply_restores_a_kiro_rewrite` covers "a stale `<path>.bak` beside a matching `<path>.bak.1`", and `test_tolerant_without_matching_backup_is_managed` covers "a matching `<path>.bak` beside a non-matching `<path>.bak.1`". |
| C1 | CLOSED | D8: "It is read in the update worktree, which holds only tracked files, so a project that has not committed it gets AC-6.2's `changed since install`". |
| C2 | CLOSED | D12: "reads its exit status: 0 names the branch, 1 is a detached HEAD, and any other status, or a git that cannot start or finish, is a `HEAD` the gate cannot read". `test_reftable_head_is_asked_of_git` covers exit 0, exit 1, exit 128 and `OSError`. |

## New findings

### N-C1 — `--short` can print `heads/<name>`, which D12 reads as no update branch
Severity: C
Location: design.md § D12 "The branch"
Defect: git documents `--short` as a best effort: it will "try to shorten the value, e.g. from refs/heads/master to
master" (https://git-scm.com/docs/git-symbolic-ref, OPTIONS). Measured with git 2.53.0.windows.2 in a throwaway
reftable repository on branch `framework-update-v1`: with no other ref it prints `framework-update-v1`, exit 0. With a
tag `framework-update-v1` present it prints `heads/framework-update-v1`, also exit 0. Without `--short` it prints
`refs/heads/framework-update-v1`. In that case "0 names the branch" gives a name that fails the `framework-update-`
prefix test, so the gate refuses a write on an update branch (UB-1). This needs a ref with the same name as the
branch, and it refuses rather than allows, which is why it is graded C. D12's read of the `HEAD` file already strips
`refs/heads/`, so the full refname needs no second parser.
Proposed-edit: in D12, replace "`git symbolic-ref --quiet --short HEAD`" with "`git symbolic-ref --quiet HEAD`", and
replace "0 names the branch" with "0 prints the full refname, read as the file's `ref:` line is (`refs/heads/<name>`
is the branch)".

### N-D1 — the allow/ask precedence cites the cross-file sentence, not the evaluation order
Severity: D
Location: design.md § Security Considerations "Permission entries"
Defect: the quoted settings sentence is about a local-file `allow` against a project or managed `ask`. The framework
`allow` and the project's `deny`/`ask` sit in one file. The general rule is on the permissions page: "Rules are
evaluated in order: deny, then ask, then allow." (https://code.claude.com/docs/en/permissions). The claim holds. Only
the citation is narrower than the claim.
Proposed-edit: replace "https://code.claude.com/docs/en/settings: an `allow` rule \"doesn't outrank an `ask` rule\""
with "https://code.claude.com/docs/en/permissions: \"Rules are evaluated in order: deny, then ask, then allow\"".

## Checked without finding (changed text)

- D12, git-symbolic-ref: `--quiet` means a detached HEAD will "exit with non-zero status silently". NOTES: "status 1
  if the requested name is not a symbolic ref, or 128 if another error occurs". The same probe gives exit 1 for a
  detached reftable HEAD. A git without reftable support, or one that refuses a dubious-ownership directory, exits
  128, which D12 allows.
- D8, kiro.dev upgrade-agent: "Each original file is copied to `<filename>.json.bak`", and "If a backup file already
  exists, numbered suffixes are used". D8's `<path>.bak` / `<path>.bak.<n>` matches. Since "Every V3 launch upgrades
  pending V2-format agents", each restore adds the next number, which the newest-backup rule follows.
- D4, Claude Code settings and hooks: the hook field `args` is documented ("When present, `command` is resolved as an
  executable"), so the launcher test in `args` reads a real field. The config nests "event → matcher group → handlers",
  which matches D4's group per `hooks.<Event>`. The keys under `permissions` include the lists `allow`, `ask`, `deny`
  and `additionalDirectories`, and the scalars `defaultMode` and `blockWritesOutsideWorkingDirectories`. That matches
  D4's split: strings of lists are entries, and scalar members are kept in place. The settings page says files are
  "strict JSON", which `json.dumps(indent=2)` output is.
- D6, git-merge-file: the page is unchanged against iteration 01. `--object-id` "must take place within a valid
  repository", which supports D6's rejection, since the release blobs are in the cache. A base that is not the
  recorded one goes to the conflict route and never reaches git, so it adds no git behaviour.
- D13, Kiro 2.x: "Each trigger name maps to an array of Hook definitions" with `command` and `matcher`, and
  `preToolUse` is a trigger name. So a `preToolUse` list created where `hooks` holds none is valid.

Verdict: READY (A+B = 0)
CLEAN
