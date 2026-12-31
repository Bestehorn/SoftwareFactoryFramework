# Best-practice review — issue #174 design, iteration 02 (delta a5a72e9..e53e94d)

No documentation MCP server is installed for Claude Code, git or GitHub. The sources are the official pages, read on
2026-12-31.

## Iteration-01 findings

- **B1 resolved.** D10 merges the checkout into `permissions.additionalDirectories` of the target's
  `.claude/settings.local.json`, and item 17 and the texts row check it. The docs say files in an additional directory
  "become readable without prompts" (code.claude.com/docs/en/permissions "Working directories"). An untracked local
  file "applies its allow rules and additional directories without the trust step" (same page, "When your local
  settings file needs trust").
- **B2 resolved.** `Read(//<checkout>/credentials/**)` is the documented absolute form ("`//path` | Absolute path from
  filesystem root"). The docs also say "On Windows, paths are normalized to POSIX form before matching.
  `C:\Users\alice` becomes `/c/Users/alice`", so writing `C:\x` as `//c/x` is correct. Deny rules apply without trust,
  and Read deny rules also cover Grep, Glob and the `cat`/`head` that Claude Code recognises (permissions "Read and
  Edit"). The `//` form is also unaffected by "a permission rule that starts with `/` ... anchors at the session's
  primary working directory" (code.claude.com/docs/en/settings, "Where Claude Code keeps the local file").
- **B3 resolved.** DL-016 matches git-merge's PRE-MERGE CHECKS: a merge "will stop without doing anything when local
  uncommitted changes overlap", and it "will also abort if there are any changes registered in the index relative to
  the `HEAD` commit ... generally, the index must match `HEAD`". It also matches `--abort`, which "is equivalent to
  `git reset --merge` when `MERGE_HEAD` is present" (git-scm.com/docs/git-merge). Iteration 01's probe measured both:
  the refused merge exits 2 and leaves no merge state, and `--abort` without `MERGE_HEAD` exits 128. Because the index
  matches `HEAD` and the merge overlaps no local change, the abort keeps the unstaged files of other sessions. Two
  more forms are documented git: `-F -` reads the message from standard input (git-commit `-F`), and
  `fetch --no-auto-gc` is a git-fetch option.
- **C1 resolved.** D9 Step 5 now separates a failed fetch or push from a stopped merge (DL-017).

## Brief items 3 and 4

- **The credential prompt.** git-scm.com/docs/git says of `GIT_TERMINAL_PROMPT`: "If this Boolean environment
  variable is set to false, git will not prompt on the terminal". gitcredentials "REQUESTING CREDENTIALS" says git
  falls back to askpass programs and the terminal prompt only "Without any credential helpers defined". So a
  configured helper still supplies the push credential. `listing_env()` keeps the global and system configuration:
  `framework_settings.isolated_git_env` drops only `GIT_LOCAL_ENV` and the `GIT_CONFIG_KEY_*`/`GIT_CONFIG_VALUE_*`
  variables. The choice is sound.
- **`visibility` versus `private` (DL-015).** In "Get a repository", `private` is "required, boolean", and on
  Enterprise Cloud `visibility` is one of `public`, `private` or `internal`
  (docs.github.com/en/enterprise-cloud@latest/rest/repos/repos). An internal repository reports private: the cli/cli
  maintainers record "Repository.isPrivate for internal repositories is true" (github.com/cli/cli/issues/4151).
  Judging `visibility` is therefore the correct test. `visibility` is not in the response's required list
  (docs.github.com/en/rest/repos/repos, API version 2022-11-28). An answer without it is not bound, which is the
  fail-closed direction.

## Findings

### C1 — `additionalDirectories` takes the checkout as a plain path, not in the `//` form
Severity: C
Location: design.md § D10 "The bind"
Defect: one sentence writes both entries and ends "(... the checkout in the `//` form ..., `C:\x` written `//c/x`)".
That can be read as covering the `additionalDirectories` entry as well. That key takes a plain path ("On Windows, use
forward slashes (`/`) or backslashes (`\`); Claude Code accepts both", code.claude.com/docs/en/settings-reference
`permissions.additionalDirectories`). Written there, `//c/x` is the network path `\\c\x`, not the drive path
(permissions "Network paths").
Proposed-edit: replace "the checkout is merged into `permissions.additionalDirectories`" with "the checkout, as
`companion show` prints it, is merged into `permissions.additionalDirectories`". Replace "(Rule 1; the checkout in
the `//` form" with "(Rule 1; only this rule writes the checkout in the `//` form".

### C2 — D9 Step 5 does not route exit 3 after a merge that git refuses
Severity: C
Location: design.md § D9, work-issue Step 5 row
Defect: D7 step 6 and Error handling separate a merge that git refuses (no `MERGE_HEAD`) from one that stops. Step 5
routes only a failed fetch or push and a stopped merge. The stopped-merge branch says to run the named merge again.
While the paths keep their changes, git refuses that merge again ("will stop without doing anything",
git-scm.com/docs/git-merge PRE-MERGE CHECKS), and there is no conflict for `code-merge-reviewer`.
Proposed-edit: in Step 5, replace "exit 3 after a failed fetch or push:" with "exit 3 after a failed fetch, a refused
merge or a failed push:".

CLEAN

Verdict: READY
