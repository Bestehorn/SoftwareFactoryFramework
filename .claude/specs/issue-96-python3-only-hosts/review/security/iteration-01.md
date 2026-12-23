# Security review — issue #96, design iteration 01

### B1 — `registration --local` deletes a project's own local hook whose command mentions `hooks.py`
Severity: B
Location: design.md § D3 step 3 and § D5 `per_host_check`; requirements.md § Glossary "Framework entry", UB-3
Defect: D3 removes every entry `_is_framework_entry` matches. That predicate matches any hook whose `command` or
`args` contain the substring `hooks.py`, not only the launcher. Run against the worktree's `src/hooks/hooks.py`,
`_is_framework_entry({"hooks":[{"type":"command","command":"python","args":[".claude/hooks/secret_scan_hooks.py"]}]})`
returns `True`. So `registration --local` deletes that project entry from `.claude/settings.local.json`, and AC-4.1
has every operator run the command on every machine. This contradicts UB-3 and the glossary's own definition
("whose arguments carry the launcher"). Today the predicate drives only the read-only `--check` report.
Material-because: security — a project's own enforcement hook in the local file is removed without notice, and
`--check` and the new self-test line report it as framework drift whose stated remedy is the command that deletes it.
Proposed-edit: D3 step 3 → "Remove every entry one of whose hooks has `args` that contain `LAUNCHER` and end with
`PER_HOST_MARKER` (an entry a previous `--local` wrote); drop an event list that becomes empty and a `hooks` object
that becomes empty. Every other key and entry stays in its place, including any other entry `_is_framework_entry`
matches (UB-3)." D5 `per_host_check` → "the marker-carrying launcher entries of the local file must equal the
per-host block …". Glossary, add: "Per-host entry — an entry whose args carry the launcher and end with the per-host
marker." A pasted copy of the shared entry in the local file needs no removal: "If you define the same handler in more
than one settings file, it runs once" (code.claude.com/docs/en/hooks, Hook locations).

### B2 — on Windows the resolver accepts a `.bat`/`.cmd` shim that exec form cannot start
Severity: B
Location: requirements.md § Glossary "Hook interpreter", AC-2.3; design.md § D1, § D4, § D5
Defect: `hook_interpreter` looks names up with `shutil.which`, which on Windows matches PATHEXT shims. With a
directory holding only `python.bat`, `shutil.which('python', path=<dir>)` returned `<dir>\python.BAT` (Python 3.14.2,
this host). Exec form "requires `command` to resolve to a real executable such as a `.exe`. The `.cmd` and `.bat`
shims … can't be spawned without a shell" (code.claude.com/docs/en/hooks, Exec form). pyenv-win's shims are `.bat`
files (pyenv-win issue #161: the shim system "does not produce <script>.exe"). On a Windows host where `python`
resolves only to such a shim, the resolver answers `python`. Then `--local` writes no per-host entry (D3 step 4), a
per-host entry steps aside (D4), and the new "the registered hooks start on this host" line passes ("PASS on a shared
host", D5). The harness meanwhile cannot start `python`, so no gate runs.
Material-because: security — the enforcement check this change adds (the AC-2.4 PASS line) reports gates running on a
host where exec form cannot start the named interpreter, and on that host the step-aside also turns off the per-host
entry, the only one that could still enforce.
Proposed-edit: Glossary "Hook interpreter" → "the first of `python`, `python3` that resolves on the host's PATH to a
file exec form can spawn: not the Microsoft Store alias and, on Windows, a `.exe`." D1, after "returns the first name"
→ "On Windows each name is looked up as `which(name + ".exe")`, because exec form spawns no `.bat`/`.cmd`
(code.claude.com hooks, Exec form); elsewhere as `which(name)`." AC-2.3 "where `python` resolves to a file that is not
the Microsoft Store alias" → "where the hook interpreter is `python`". Test plan row AC-3.1/AC-3.2, add the case
"`python` is only a `.bat` → `python3`, or raises".

### C1 — the step-aside checks that `python` resolves, not that it starts
Severity: C
Location: design.md § D4
Defect: on a per-host host where `python` later resolves to a file that is not a working interpreter, the per-host
entry exits 0 and the shared entry fails to start, so no gate runs. This is no worse than today on that host. The
self-test's "working interpreter" probe (D5) reports FAIL, and nothing reports it at run time.
Proposed-edit: add to design.md § Residuals: "A per-host entry steps aside on a name lookup alone; a `python` that
resolves but does not run leaves the host ungated until `selftest` (its working-interpreter line) and
`registration --local` are re-run."

### C2 — a malformed `hooks` value in the local file is left unspecified
Severity: C
Location: design.md § D3 step 2; requirements.md UB-3
Defect: step 2 refuses a file that is not an object, but does not say what happens when `hooks` is present and is not
an object, or when an event value is not a list. Steps 3 and 4 must either replace that value (data loss) or raise
(a traceback, not exit 2).
Proposed-edit: D3 step 2 → "Unreadable, not a JSON object, a `hooks` value that is not an object, or an event value
that is not a list → exit 2, the file untouched (UB-3)."

### C3 — lost update beside the local file's other writers
Severity: C
Location: design.md § D3 step 5
Defect: the temp file plus `os.replace` keeps the file from being torn, but not from a lost update. Two other writers
change the same file: Claude Code itself saves "Yes, and don't ask again" approvals there (code.claude.com/docs/en/
settings, "Claude Code writes it too"), and `scoped-temp-init` writes it at SessionStart. If one of them writes between
this command's read and its replace, that write is lost. The window is narrow, and an operator runs the command by hand.
Proposed-edit: add to design.md § Residuals: "`registration --local` read-modify-writes without a lock; a concurrent
write by Claude Code or `scoped-temp-init` in that window is lost."

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B)
