# Security review — issue #178 design, iteration 01

### C1 — a `..` part or a link inside a carried root is followed, so `credentials/` or `.claude/agent-state/` can be carried
Severity: C
Location: design.md § D5 ("so it holds no `..` part"); § Error handling R5, R8
Defect: `hidden_paths` keeps an exclude line such as `/scripts/../credentials` (`_named_path` keeps it; `_is_under`
  accepts it because `<main>/scripts/../credentials` resolves strictly below the root), `_runtime_roots` keeps it because
  it starts with `scripts/`, and every `CheckoutWalk` path under it starts with that root, so D5's "it holds no `..` part"
  is false and the step would carry `<main>/credentials/*` to `<worktree>/credentials/*` (AC-6.3); a link inside
  `.claude/hooks/` that resolves into `credentials/` or `.claude/agent-state/` is likewise not `escaped` (it resolves
  inside the checkout), so its target's bytes are carried (AC-6.3, AC-6.4). On the destination side R8 as written
  accepts a nearest existing parent that is a link the worktree's branch tracks and that resolves inside the worktree
  (`scripts` → `src`), so the carried files land in an unignored directory (AC-2.2). Each case needs a crafted exclude
  line or link in the operator's own install, or a tracked link at a carried directory on the trunk; no trust boundary
  is crossed, hence C.
Proposed-edit: § D5, replace "the relative path a `CheckoutWalk` path, so it holds no `..` part" with "the relative path
  a `CheckoutWalk` path; a carried path holding a `..` part is refused (R5)". R5 → "R5 a carried source whose relative
  path holds a `..` part, or whose resolved path is not `<main checkout resolved>/<relative>` as the OS compares paths
  (it resolves out of the main checkout, or a link inside it points elsewhere), named and never read — judged in
  `worktree_plan`, so `CheckoutWalk` and `companion bind` are unchanged". R8, replace "whose nearest existing parent is
  no directory at or under the worktree" with "whose nearest existing parent, resolved, is not its own path under the
  resolved worktree (a link or a `..` on the path) or is no directory".

### C2 — a tracked `.gitignore` negation outranks the exclude file, so "every carried file is ignored" is not guaranteed
Severity: C
Location: design.md § Overview ("so it is ignored in the worktree"); § D6
Defect: a `.gitignore` in the work tree takes precedence over `$GIT_COMMON_DIR/info/exclude` (git-scm.com/docs/gitignore,
  the order of precedence; "the last matching pattern decides the outcome" only within one level), so a branch whose
  `.gitignore` holds a negation such as `!/.claude/rules/` or `!/scripts/*.py`, newer on `origin/<main>` than in the main
  checkout, leaves carried files untracked and unignored in the worktree after an exit 0: AC-2.2 fails with no
  refusal, a plain removal refuses (AC-3.2), and a `git add` there stages framework files into the target, which the
  no-commit mode exists to prevent.
Proposed-edit: R8, append "or that `git -C <worktree> check-ignore --stdin -z` does not report ignored (the call
  `ignore_problems` makes for `companion bind`), judged once over every planned destination"; § D6, replace "so it is
  ignored" with "and R8 has confirmed with `git check-ignore` in the worktree that it is ignored". (A tightening of R8
  that enforces AC-2.2; no criterion is added.)

### C3 — residual: the copied `./`-relative `Read` deny rules anchor at the worktree
Severity: C
Location: design.md § D4; requirements.md AC-2.5 (frozen)
Defect: Part 5.1's deny rules `Read(./credentials/**)` and `Read(./config/aws_accounts.json)` are relative to the
  session's current directory (code.claude.com/docs/en/permissions, "Read and Edit": "`path` or `./path` — Path relative
  to current directory"), so in a Windows session started in the worktree the copied rules deny
  `<worktree>/credentials/**`, which holds nothing (AC-6.3), and not the main checkout's `credentials/`, which lies
  outside the worktree; under `bypassPermissions` only a deny rule stops that read. Not a regression: before this change
  such a session had no local settings file at all. AC-2.5 fixes the permissions verbatim (P-2.5, E4), so changing them
  is outside this ask.
Proposed-edit: add to design.md § Residuals: "On Windows a session started in the worktree reads the copied
  `permissions`, whose `./`-relative `Read` deny rules (Part 5.1) anchor at the worktree, not at the main checkout's
  `credentials/`; only the companion's `//` rule keeps its target. Not this ask (AC-2.5 copies the permissions
  verbatim): a findings-ledger row."

Verdict: READY — CLEAN (0 A, 0 B)
