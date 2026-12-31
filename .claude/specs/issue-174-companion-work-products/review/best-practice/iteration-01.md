# Best-practice review — issue #174 design, iteration 01

Reviewed at a5a72e9. No documentation MCP server for git, GitHub or Claude Code is installed. The sources are the
official web pages, read on 2026-12-31, plus a scratch git probe (git 2.53.0.windows.2, deleted afterwards).
These cited claims match the live documentation: memory "How CLAUDE.md files load" (CLAUDE.local.md from the working
directory and above; a CLAUDE.local.md "counts", so AGENTS.md is not read), sub-agents "What loads at startup"
(CLAUDE.local.md, `omitClaudeMd`), ruff's "closest" config, pytest's upward search, git-commit paths ignore staged
changes, git-rebase `--autostash`, the GitHub `private` field on `repos/create-for-authenticated-user`,
`repos/create-in-org` and `repos/get`.

### B1 — The companion is outside every working directory of the session that must read and write it
Severity: B
Location: design.md § D9 (root-instructions paragraph), § D10 "The bind"; requirements.md AC-2.2
Defect: D9 sends every Read, Write and Edit of the spec, map, lessons and ledger to `<companion>`, a directory beside
the target (D2). Claude Code gives file access only to "the directory where you launched it" plus `--add-dir` or
`permissions.additionalDirectories`, and the design adds the companion to neither.
Material-because: AC-2.2 breaks under the posture the framework recommends (setup Part 13.5, `acceptEdits`). There,
auto-approval "applies only to paths inside your working directory or `additionalDirectories`", and paths outside
"still prompt". Under `claude -p`, "Calls needing approval are denied". A target that sets
`permissions.blockWritesOutsideWorkingDirectories` makes Write and Edit refuse the companion "in every permission
mode". The same applies to the run state that #182 moves under the root (code.claude.com/docs/en/permissions "Working
directories"; /permission-modes "acceptEdits", "Tool calls denied in claude -p"; /settings-reference).
Proposed-edit: in D10 "The bind", replace "Then the root instructions are recomposed" with "Then the checkout is
merged into `permissions.additionalDirectories` of the target's `.claude/settings.local.json` (Rule 1), and the root
instructions are recomposed". In D10 "Part 11" item 17, add "the target's `.claude/settings.local.json` lists the
checkout in `permissions.additionalDirectories`". In the `test/test_companion_texts.py` row, add
"`additionalDirectories`".

### B2 — The moved token leaves the scope of the `Read(./credentials/**)` deny rule
Severity: B
Location: design.md § D6 step 3 (Machine files), § Security considerations "Credentials", § D10 "The bind"
Defect: the bind moves `credentials/` into `<companion>/credentials/`. The stage-1 target's deny rule
`Read(./credentials/**)` (Part 5.1, merged into `.claude/settings.local.json` by Rule 8) means "Path relative to current
directory" (`<cwd>/credentials/**`), so nothing denies reading `<companion>/credentials/github-pat.txt`. D9 points the
agents at the companion, and B1's edit, or `bypassPermissions`, makes reads there run without a prompt.
Material-because: security. The token can enter the model's context, and Part 5.1's "The `Read(...)` deny rules keep
secrets out of context; keep them" stops protecting it. The Security section covers commits only
(code.claude.com/docs/en/permissions, Read and Edit path-pattern table).
Proposed-edit: in D10 "The bind", after the `additionalDirectories` clause, add "and the absolute rule
`Read(//<checkout>/credentials/**)` into its `permissions.deny`". In Security considerations "Credentials", append
"The target's settings deny the Read tool `<checkout>/credentials/**` by an absolute rule (D10)."

### B3 — `git merge` refuses whenever the index differs from HEAD, and the design leaves paths staged
Severity: B
Location: design.md § D7 step 6, "Why these git forms"; § Testing strategy, commit row
Defect: D7 relies on PRE-MERGE CHECKS keeping a dirty shared checkout's changes. The same section also says the merge
"will also abort if there are any changes registered in the index relative to the HEAD commit ... the index must match
`HEAD`". A paths-given `git commit` "will ignore changes staged in the index", so they stay staged. The probe confirms
it: with `y.md` staged and `x.md` committed by path, `git merge` exits 2 ("Your local changes to the following files
would be overwritten by merge: y.md"). The design reaches that state itself: `git add` succeeds and `git commit` then
fails (no identity, a hook), or the test row stages "a file staged outside the paths". Also, `git merge --abort`
without `MERGE_HEAD` exits 128 ("There is no merge to abort").
Material-because: AC-3.1. While any path stays staged, every session's `companion commit` that has a teammate's push
to merge exits 3 and never pushes. The design says "a re-run completes", which holds only for the session whose commit
failed (git-scm.com/docs/git-merge PRE-MERGE CHECKS, `--abort`; git-scm.com/docs/git-commit DESCRIPTION).
Proposed-edit: in D7 step 6, replace "and a merge that stops is aborted (`git merge --abort`) so no merge is left in
progress" with "a `git commit` that fails unstages the paths its `git add` staged (`git reset -q -- <paths>`); a merge
git refuses before it starts (an overlapping change, or an index that does not match `HEAD`) leaves no `MERGE_HEAD`,
and a merge that stops on a conflict is aborted with `git merge --abort`". In "Why these git forms", after "keeps
them", add "provided the index matches `HEAD`". In the commit test row, add "a staged path outside the commit with a
teammate's push to merge → exit 3, commit kept, no `MERGE_HEAD`".

### C1 — Exit 3 after a merge conflict does not "ride the next `companion commit`"
Severity: C
Location: design.md § D9, work-issue Step 5 row
Defect: a rejected push clears when it is retried. A content conflict in a file without `merge=union` (the map,
`config/framework.json`) comes back at every later `companion commit`, because the same three-way merge is redone
(git-scm.com/docs/git-merge "HOW CONFLICTS ARE PRESENTED"). Until someone resolves it, no work product of this checkout
reaches `origin`.
Proposed-edit: in Step 5, replace "exit 3 the commit rides the next `companion commit`, its reason in the spec-approved
note" with "exit 3 the commit stays in the companion: a rejected push rides the next `companion commit`, while a merge
conflict stays until resolved in the companion; the reason goes in the spec-approved note".

NOT-CLEAN (0 A, 3 B)

Verdict: NOT-READY
