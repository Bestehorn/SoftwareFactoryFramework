# Security review — iteration 02 (delta) — issue-170-ownership-classes-merge-gate

## Closure of iteration 01

| ID | Status | Revised text |
|---|---|---|
| B1 | CLOSED | D4: "its `args` hold the launcher, or its command and args hold the dispatcher path `.claude/hooks/hooks.py` in either separator, as `hooks._is_dispatcher_entry` recognises it". Testing Strategy: "`test_project_hook_group_is_kept`: a group whose command is `python tools/secret_hooks.py` is a project entry, kept by the union". `src/hooks/hooks.py` `_is_dispatcher_entry` tests `LAUNCHER in args` (list membership) or a `DISPATCHER_PATHS` member in the joined text, so `tools/secret_hooks.py` no longer matches. |
| B2 | CLOSED | D4: "Every other member of the object, and every member of `permissions` that is not a list, is kept as it is and where it is." `test_union_keeps_project_text_in_place` names "`permissions.defaultMode` and `permissions.blockWritesOutsideWorkingDirectories`, each byte-equal and in place". Security Considerations: "every member of `permissions` that is not a list are never removed". |
| C1 | CLOSED | Security Considerations: "A framework `allow` rule that a project deleted returns at every update (AC-4.1); a project narrows it with its own `deny` or `ask` rule, which the union keeps and which outranks the `allow`". |
| C2 | CLOSED | Security Considerations, "The gate": "An overlay's effect on a file first shows in the diff of the update that applies it; the change that records it shows only the overlay's text in the lock." |
| C3 | OPEN (C, does not gate, not re-raised) | design.md § Residuals has no line for it. D12 "The branch" still reads `HEAD` under the `gitdir:` target that `hooklib._git_dir_noexec` returns unchecked. |

## Delta questions

- **Does the gate's `git symbolic-ref` call pass data as an option?** No. D12 runs "`git symbolic-ref --quiet --short HEAD`
  in `root` through `subprocess.run` with a fixed argv". The only value derived from the project, `root`, goes in as
  `cwd` and never as an argv element. Security Considerations: "The gate's one git call (reftable only) takes fixed
  arguments." `hooklib._git`, whose run D12 copies, passes no shell and has a timeout. "A git that cannot start or
  finish" is allowed, so a hang cannot hold the call.
- **Can a crafted settings entry now be mistaken for the dispatcher?** A group whose text holds the dispatcher path (for
  example a monorepo's `pkg/.claude/hooks/hooks.py`) still gets `["hooks", <Event>]`. For an event the target carries,
  the restated AC-4.2 names that file `changed since install` and leaves it byte-for-byte. It is never replaced or
  merged into the target's group, so iteration 01's destructive path is gone. The group is removed only when a release
  drops that event's identity, which design.md § Residuals already accepts: "an edited own entry that the release drops
  is removed (AC-4.1)". This is not a new finding.
- **Does leaving a customised entry in place stop a framework deny from being restored?** `apply` does not restore it.
  AC-4.2 leaves the whole file "byte-for-byte as it was", so `apply` adds no target entry, including a `deny` the
  project lacks. No deny is removed either. The path goes into `left_to_merge`. `prompts/update.txt` step 5 merges each
  `changed since install` path and applies the setup prompt (Part 5.1, the permissions baseline). That is the route
  every `.claude/settings.json` takes today, because no `layout.json` row maps it. So nothing regresses compared with
  today. The section does not say this: see N-C2.

## New findings

### N-C1 — D12 sets no order between reading the lock and reading the branch
Severity: C
Location: design.md § D12, "The branch", "The lock", "The judgement"
Defect: D12 describes "The branch" before "The lock" and does not say which comes first. Read in that order, the gate
  opens `<gitdir>/HEAD`, and in a reftable worktree starts git, for a write into any directory with a `.git` (an
  unpacked archive, a third-party clone). Yet only a worktree whose `config/framework-lock.json` records the path as a
  managed `files` key can be judged (AC-8.3).
Proposed-edit: at the start of "The branch" insert "The gate reads the branch only for a path the lock judges: a `files`
  key whose class is absent or `managed`."

### N-C2 — Security Considerations do not say that a customised settings file gets no framework entry from `apply`
Severity: C
Location: design.md § Security Considerations, "Permission entries"
Defect: The restated AC-4.2 leaves `.claude/settings.json` byte-for-byte when any one of its framework entries is
  customised. A `deny` rule that the target release adds then reaches the file only through the update run's merge.
  The section describes only what `apply` removes and what it re-adds.
Proposed-edit: append "A settings file named `changed since install` gets no framework entry from `apply`, a new `deny`
  rule included; the update run's merge (D14) brings it, the route every `.claude/settings.json` takes today."

CLEAN
Verdict: READY — A+B = 0
