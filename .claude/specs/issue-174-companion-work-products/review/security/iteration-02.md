# Security review — iteration 02 (issue #174, commit e53e94d)

Iteration-01 findings, judged at the fix sites:

- B1 resolved. D10 merges `Read(//<checkout>/credentials/**)` in the same Rule 1 merge as the `additionalDirectories` grant, before the paragraph sends any agent to the companion. code.claude.com/docs/en/permissions gives `//path` as "Absolute path from filesystem root" and says "On Windows, paths are normalized to POSIX form before matching. `C:\Users\alice` becomes `/c/Users/alice`". Deny rules "apply when either the requested path or the file it resolves to matches". The failed-bind path is C1.
- B2 resolved: the clone URL's host must be the target's `origin` host, and with no forge Rule 9 asks nothing. B3 resolved: GitHub's `visibility` must be `private`.
- B4 resolved for a link in either checkout at plan time. `install_mode._is_under` tests `base in _resolved(path=path).parents`. Between the plan and the writes, nothing writes `P`: the clone is unbound until step 7, so D7 step 1 refuses every `companion commit`. The one write driven from the remote, step 6's merge, comes after the copies, and a re-run's plan sees whatever that merge brought. The gap that remains is a dangling link (C3).
- No new risk from the other surfaces. `listing_env()` is `isolated_git_env()` without `GIT_ASKPASS`/`SSH_ASKPASS` and with `GIT_TERMINAL_PROMPT=0`, so the isolation stays and a missing credential or an unknown host key fails closed. The exit-3 and step-7 texts name tracked paths and a merge command, never a URL or file contents. The grant's write reach equals that of the stage-1 target, whose runtime and work products were already in the working directory. Its configuration reach is C2.

### C1 — A bind that stops Rule 9 leaves a copy of the token in the companion with no deny rule
Severity: C
Location: design.md § D10 "The bind"; § D6 step 4, "Order and recovery"
Defect: Step 4 copies `credentials/` into `P` before step 5. After a step 5 failure the copies stay ("plus copies in `P`, committed or not"). D10 then stops Rule 9 because `companion show` exits 10, and it merges the deny rule only "After exit 0 or 3". A second copy of the token is therefore left in `<checkout>/credentials/` with no `Read` deny rule over it.
Proposed-edit: in D10 "The bind", replace "After exit 0 or 3, the checkout is merged into `permissions.additionalDirectories` of the target's `.claude/settings.local.json`, and the absolute rule `Read(//<checkout>/credentials/**)` into its `permissions.deny`, as Part 5.1's rules are (…)" with "Before the bind, the absolute rule `Read(//<checkout>/credentials/**)` is merged into `permissions.deny` of the target's `.claude/settings.local.json`, as Part 5.1's rules are (…); after exit 0 or 3, the checkout is merged into its `permissions.additionalDirectories`".

### C2 — The security note leaves out what `additionalDirectories` loads from the companion
Severity: C
Location: design.md § Security considerations "Who chooses the code the hooks run"; § D10 "The bind"
Defect: The note does not name the configuration the grant loads from the companion. code.claude.com/docs/en/permissions ("Additional directories grant file access, not configuration") loads skills, commands and subagents from an added directory's `.claude/`, and the `enabledPlugins` and `extraKnownMarketplaces` keys of its settings. Every bound session therefore takes these from whoever can push to the companion. That is the same trust the note already grants through the hooks, but the note does not say so.
Proposed-edit: append to the note: "The `additionalDirectories` entry also loads the companion's `.claude/skills/`, `.claude/commands/`, `.claude/agents/` and the `enabledPlugins` and `extraKnownMarketplaces` keys of its settings into every bound session (code.claude.com/docs/en/permissions, 'Additional directories grant file access, not configuration'), so the same write access chooses them."

### C3 — A dangling link at a destination is judged absent and passes the containment rule
Severity: C
Location: design.md § D6 step 3 (the destination rule, DL-018; "absent → taken")
Defect: `Path.exists()` reports "whether the symlink points to an existing file or directory" (docs.python.org, pathlib). A link committed in an existing companion whose target is missing is therefore "absent". Its nearest existing parent lies in `P`, so it passes. A copy that opens the destination for writing without `O_EXCL` then creates the file at the link's target, outside `P`.
Proposed-edit: in step 3, after "resolves to `P` or below it": "a destination that is a symbolic link (`Path.is_symlink`, true for a dangling one) is never absent and is judged by its own resolved path".

CLEAN

Verdict: READY
