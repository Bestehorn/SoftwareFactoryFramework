# Security review — issue #96, design iteration 02 (delta)

## Iteration-01 findings

- B1 — RESOLVED. D2 `_is_per_host_entry` requires the launcher in `args` and the trailing marker, D3 step 2 removes
  only those entries and keeps "a project's own hook and a pasted copy of the shared entry", and the test-plan row
  keeps "a project entry whose args name a `*hooks.py` script". `per_host_check` (D5) judges the same set.
- B2 — RESOLVED. Glossary "Hook interpreter" ("on Windows a `.exe`"), D1 (looked up "as `<name>.exe`"), AC-2.3
  ("whose hook interpreter is `python`"), AC-3.2 ("such an executable"), test row "a `.bat` hit on Windows".
- C1, C2, C3 — applied (Residuals; D3 step 2 with AC-1.5; the Rollback residual).

## Delta questions with no finding

- A crafted `.git` file gains nothing. A repository cannot deliver a `.git` entry: git does not check one out, and
  `core.protectHFS`/`core.protectNTFS` extend that refusal to its look-alikes (git-scm git-config). So `.git` is
  written by local git or by someone who can already write the checkout, who controls `.claude/settings.json`,
  `.claude/hooks/` and, through `gitdir:`, the repository config git executes for the operator (`core.fsmonitor`,
  `core.hooksPath`). The write's content is fixed: the launcher entries, which run the target session's own
  `.claude/hooks/hooks.py`, plus the target file's own keys. A target that is not a JSON object is refused (AC-1.5).
  The non-attacker layouts are C1.
- `write_json_atomic(..., sort_keys=False)`: the temp file is `NamedTemporaryFile(dir=<target dir>, delete=False)`,
  which has a random name, is created exclusively and has mode 0600 on POSIX. `os.replace` replaces a symlink at the
  target and does not write through it. Key order is the only change. The unhandled `False` return is B1.
- The step-aside: the shared entry carries no marker and so never steps aside. The per-host entry steps aside only
  when the PATH lookup that the harness's own spawn depends on answers `python`. Planting a `python` in a writable
  PATH directory turns it off. Planting a `python3` ahead of the real one today, or a `python` on a python host, has
  the same effect, so the trust base is unchanged.

## Findings

### B1 — `registration --local` exits 0 with a success message when `write_json_atomic` fails
Severity: B
Location: design.md § D3 step 4; requirements.md AC-1.1
Defect: `hooklib.write_json_atomic` catches `OSError` and returns `False` (`src/hooks/hooklib.py`
`write_json_atomic`). Step 4 specifies only "Exit 0, the message naming the interpreter, the file and what changed",
so a write that did not happen exits 0 and reports success. This failure is real on this file: `gate_scoped_temp`
records that "os.replace refused while another process held settings.local.json open" (Windows). On macOS and Linux,
the `.claude/` that D1 targets in a worktree, the main checkout's, can be read-only or owned by another user, and
then the `mkdir` or temp-file creation raises `PermissionError`. The standards iteration-01 B1 edit that this step
adopts said "a `False` return exits 2 naming the file", and the revision dropped that clause. No test row covers a
failed write.
Material-because: AC-1.1 (exit 0 follows the write) — security: the one command that installs the gates on a
python3-only host reports them installed while the host stays ungated.
Proposed-edit: D3 step 4, replace "Exit 0, the message naming the interpreter, the file and what changed." with "A
`False` return → exit 2 naming the file, which stays as it was (AC-1.5); otherwise exit 0, the message naming the
interpreter, the file and what changed." Test-plan row AC-1.1, AC-1.5, AC-2.2, AC-3.2: append "; a
`write_json_atomic` that returns `False` exits 2 naming the file".

### C1 — the common dir's parent is the main checkout only when the common dir is that parent's `.git`
Severity: C
Location: design.md § D1 `local_settings_file`; § Residuals (the v2.1.211 line)
Defect: in a linked worktree of a bare repository (`/srv/repo.git`) or of a `--separate-git-dir` checkout, the
common dir is not `<checkout>/.git`. D1 then resolves to `/srv/.claude/settings.local.json`, and
`write_json_atomic`'s `mkdir(parents=True)` creates `.claude/` there: a write outside every checkout, which the checks
then judge. The residual's ownership case has the same shape. Claude Code keeps the file in the starting directory
"when the repository root or its `.git` or `.claude` entry isn't owned by your user" (code.claude.com/docs/en/settings,
the section D1 cites). D1 still reads that other user's file, and on a group-writable checkout replaces it. A relative
`commondir` "is relative to $GIT_DIR" (git-scm gitrepository-layout), and git writes it as `../..`.
Proposed-edit: D1, replace "whose parent is the main checkout" with "whose parent is the main checkout when the
common dir is that parent's `.git` directory (a relative `commondir` resolved against the worktree's git dir,
gitrepository-layout)". Replace "Any read or parse failure falls back" with "Any other layout, and any read or parse
failure, falls back". Residual, append: "; in those cases `selftest` and `--check` judge a file Claude Code does not
load, and in the ownership case that file belongs to another user."

### C2 — removal works per entry, so a hook appended to a per-host entry's `hooks` array goes with it
Severity: C
Location: design.md § D2 `_is_per_host_entry`, § D3 step 2
Defect: an entry is a matcher group holding a `hooks` array. D3 removes the whole entry when one of its hooks carries
the launcher and the marker, so the next run deletes a project hook that an operator added to that group by hand.
Proposed-edit: D3 step 2, replace "Remove every per-host entry (`_is_per_host_entry`) from every event array" with
"Remove every per-host hook (its `args` hold the launcher and end with the marker) from each entry's `hooks`, then
every entry left with no hook".

### D1 — the glossary's "Per-host entry" is looser than D2's predicate
Severity: D
Location: requirements.md § Glossary "Per-host entry"; design.md § D2
Defect: the glossary says "a framework entry whose arguments end with the per-host marker", and the glossary no
longer defines "framework entry". D2 requires the launcher in `args`. Read through `_is_framework_entry` (any
`hooks.py` substring), the glossary's wording also matches a project hook `x_hooks.py … --per-host`.
Proposed-edit: Glossary → "a settings hook entry one of whose hooks has `args` that hold the launcher and end with
the per-host marker".

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B)
