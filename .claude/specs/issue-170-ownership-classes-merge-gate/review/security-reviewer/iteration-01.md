# Security review — iteration 01 — issue-170-ownership-classes-merge-gate

### B1 — The dispatcher-group identity claims any project hook whose command contains `hooks.py`
Severity: B
Location: design.md § D4, `SettingsEntriesFormat`; § Testing Strategy, `test_dispatcher_group_is_replaced`
Defect: D4 recognises the framework's hook group "as `hooks._is_framework_entry` recognises it". That function returns
  `LAUNCHER in args or "hooks.py" in text`, where `text` is the command and args joined (`src/hooks/hooks.py`
  `_hook_launches`). So a project group such as
  `{"matcher": "Bash", "hooks": [{"type": "command", "command": "python tools/secret_hooks.py"}]}` gets the identity
  `["hooks", "PreToolUse"]`, which the lock records as the framework's own after the first `apply`. The union then
  replaces it with the target's dispatcher group, or merges it into the project's dispatcher group, and the
  project's own guard stops running. Today `_is_framework_entry` feeds only the `registration --check` report
  (`hooks.py`, the `have = [...]` comparison) and never a write. The design's union is its first destructive use.
Material-because: security — an update silently removes a project's own PreToolUse guard from `.claude/settings.json`,
  which contradicts AC-4.1 ("every entry of the project copy that the lock does not record as the framework's own").
Proposed-edit: in D4 replace "a command or argument holds `hooks.py`, as `hooks._is_framework_entry` recognises it"
  with "its `args` hold the launcher, or its command and args hold the dispatcher path `.claude/hooks/hooks.py` in
  either separator, as `hooks._is_dispatcher_entry` recognises it". In `test_dispatcher_group_is_replaced` add the
  example "a project group whose command is `python tools/secret_hooks.py` is kept as a project entry".

### B2 — No rule keeps the non-list members of `permissions`, the project's restrictive switches among them
Severity: B
Location: design.md § D4, `SettingsEntriesFormat` and "The union (AC-4.1)"; § Testing Strategy,
  `test_union_keeps_project_text_in_place`
Defect: D4 defines a permission entry as "a string of a list under `permissions`" and keeps "every other member of the
  object" (the copy). It says nothing about a member of `permissions` that is not a list. Claude Code reads such
  members as security controls: `permissions.defaultMode`, `permissions.blockReadsOutsideWorkingDirectories` and
  `permissions.blockWritesOutsideWorkingDirectories`, the last two honoured as "`true` from any scope"
  (https://code.claude.com/docs/en/settings, "Exceptions to managed settings precedence"). A union that builds
  `permissions` from its lists drops these members, and AC-4.1 says the written file holds "these entries and no
  other". The planned literal test covers only `$schema` and `env`.
Material-because: security — an update deletes a project's `"blockWritesOutsideWorkingDirectories": true` from
  `.claude/settings.json`, which widens what every session may write.
Proposed-edit: in D4 replace "Every other member of the object is kept as it is." with "Every other member of the
  object, and every member of `permissions` that is not a list, is kept as it is and where it is." In
  `test_union_keeps_project_text_in_place` extend the settings literal with `permissions.defaultMode` and
  `permissions.blockWritesOutsideWorkingDirectories`.

### C1 — Security Considerations omit that the union re-adds a framework allow rule a project removed
Severity: C
Location: design.md § Security Considerations, "Permission entries"
Defect: AC-4.1 writes "every framework entry of the target release". So if a project deleted the Part 5.1 baseline's
  `Bash(git push:*)` or `Bash(git rebase:*)`, the allow rule comes back at every update. The section covers only
  removals.
Proposed-edit: append "A framework `allow` rule that a project deleted returns at every update (AC-4.1). A project
  narrows one with its own `deny` or `ask` rule, which the union keeps as a project entry and which outranks `allow`
  (setup-claude.txt Part 5.1: 'deny always wins over allow'; code.claude.com/docs/en/settings: an `allow` rule
  'doesn't outrank an `ask` rule')."

### C2 — Security Considerations do not say where an overlay's effect becomes reviewable
Severity: C
Location: design.md § Security Considerations, "The gate"; § D7 "Recording"
Defect: A `replace` or `parameter` overlay can change any framework file's bytes, a hook or a script included. The
  change that records the overlay shows only the lock's JSON. The file's new bytes first appear in the next update's
  diff, mixed in with the release's own changes. The section's "that shows in the diff" covers `project` only.
Proposed-edit: append to "The gate": "An overlay's effect on a file first appears in the diff of the update that applies
  it. The change that records it shows only the overlay's text in the lock."

### C3 — Residual: the gate reads wherever a `.git` file in the target's directories points
Severity: C
Location: design.md § D12, "The branch"
Defect: `hooklib._git_dir_noexec` returns any absolute `gitdir:` target without checking it. Take a write into an
  unpacked directory that carries its own `.git` file and a `config/framework-lock.json` that records the target as
  `managed`: the gate opens `<gitdir>/HEAD`. With a `\\host\share` gitdir on Windows, that read opens an SMB
  connection to `host`. This is hardening outside the ask.
Proposed-edit: none in this change; one line under design.md § Residuals.

NOT-CLEAN (0 A, 2 B)
Verdict: NOT-READY — A+B = 2
