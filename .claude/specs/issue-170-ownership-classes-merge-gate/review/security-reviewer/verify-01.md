# Security review — verify-01 (implemented diff `origin/main...a8f6016`) — issue-170-ownership-classes-merge-gate

## Verified, no finding

- **Lock paths.**
  - Every `files` key and source path passes `checked_path`.
  - A `classes` key must be a `files` or `framework_entries` key (`_class_problems`).
  - A `reasons` key's class must be `project` (`_reason_problems`).
  - A `framework_entries` key must be one of `STRUCTURED_TARGETS` (`_entry_problems`).
  - An overlay `path` passes `checked_path`. Its members refuse a non-string, a lone surrogate and a CR
    (`overlay_problems`).
  - So no record names an absolute path or a path outside the root.
- **`own PATH --reason TEXT`.**
  - `checked_path` runs first, then PATH must be a `files` or `framework_entries` key (`OwnCommand.recorded_path`).
  - The reason reaches disk only through `render_lock`'s `json.dumps`, which escapes to ASCII.
  - Only `LOCK_PATH` is written, through `write_all`.
- **Three-way merge.**
  - `ProjectGit.merge_file` runs `git` with `ISOLATION_PREFIX`, then `merge-file -p -q`, then three absolute paths in
    a `tempfile.TemporaryDirectory`. There is no shell, and the environment is `listing_env()`.
  - Exit statuses 1 to 127 are a conflict. Any other non-zero status raises `GitCallError`. That happens inside
    `merged_writes`, which runs before `apply_changes`, so the project has had no write yet.
  - `merged_content` uses a base only when the base's digest is the recorded one.
- **Links.**
  - Every new read and write goes through `target_on_disk`, so a link refuses: `project_copy`, `newest_backup`
    (its directory), `Project.state_of` of the backup name, and the merged and structured writes in `apply_changes`.
  - The Kiro backup reader only reads.
- **Overlays and release sources.**
  - Overlays are literal byte replacements on the release's content. `_check_shapes` runs before any is applied.
  - A structured source must pass `checked_path` and be a file-mode blob (`check_structured_source`).
- **Grants.** `templates/framework-entries/settings.json.template` adds no rule beyond what `prompts/setup-claude.txt`
  Part 5.1 already ships on `origin/main` (`git grep` there finds `Bash(git push:*)` and `Read(./credentials/**)`).
- **Gate.**
  - It fails open on `OSError`, `ValueError` (which includes `UnicodeDecodeError` and `JSONDecodeError`),
    `RecursionError`, `RuntimeError` and `FrameworkPathsError`.
  - The lock is read as strict UTF-8.
  - `test_reftable_head_is_asked_of_git` now asserts the reftable call's argv and its cwd (it03 N3-C2 is closed).
  - A probe on this host (Python 3.14.2) used a temporary project whose lock records `.claude/rules/x.md`, with
    HEAD `main`. Every one of these targets was refused with exit 2:
    - `.CLAUDE/RULES/X.MD`;
    - a trailing `.`, a trailing space, and `::$DATA`;
    - `..` inside the path, and the relative path;
    - the 8.3 short name;
    - the `\\?\` prefix, and `\\localhost\D$\`;
    - a junction to the root, and a junction to `.claude`.

## Findings

### V1-C1 — The gate matches the install path with case, so a different-case path to a managed file is allowed where the file system ignores case
Severity: C
Location: src/hooks/gate_framework_paths.py § `run`, `lock_class` (AC-8.3)
Defect: `run` looks up `resolved.relative_to(root).as_posix()` as an exact key of `files`. `Path.resolve()` gives a
  component its on-disk case only on Windows, and only when that component exists (`_getfinalpathname`). On POSIX it
  never does: `posixpath.realpath` only follows links, and `posixpath.normcase` "has no effect under Posix"
  (stdlib source). macOS volumes are case-insensitive by default (Apple, Disk Utility file system formats). So on
  macOS, a `Write` or `Edit` of `.claude/rules/X.md` changes the managed file `.claude/rules/x.md`, and the gate allows
  it. On Windows the same happens for a managed file that is missing. In the probe above, with `.claude/rules/gone.md`
  recorded and absent, `gone.md` exits 2 and `GONE.md` exits 0.
Material-because: none at A or B. The harm is a hand edit that the next update overwrites. The design scopes the gate
  to accidental edits and not to an adversary (§ Security Considerations "The gate"), and the edit is the project's
  own file, visible in its diff.
Proposed-edit: in `lock_class`, when `install_path` is not a `files` key and `sys.platform` is `win32` or `darwin`,
  look up the `files` key whose `casefold()` equals `install_path.casefold()`. Add a test row for a target in a
  different case. If the conductor counts the fallback lookup as a new mechanism, record this under `## Residuals`
  and add a findings-ledger row instead.

CLEAN
Verdict: READY
A+B = 0
