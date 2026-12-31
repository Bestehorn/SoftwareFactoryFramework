# Design — ownership classes, three-way merge and the framework paths gate (issue #170)

## Overview

The installer lock `config/framework-lock.json` gains four optional members under `format` 1. `classes` maps each
recorded path to one of six classes, `reasons` holds the reason of each `project` path, and `overlays` lists the
project's recorded customisations. `framework_entries` records, per structured file, the identities of the entries
the framework owns. A release carries each file's class as an optional `class` member of its `layout.json` row. It
carries the framework entries of `.claude/settings.json`, `CLAUDE.md` and `.gitignore` as three files under
`templates/framework-entries/`, named by a new optional top-level layout member `structured`.

`plan` acts on each path by the rule of its class (a Strategy per class in `planning.py`). It gains the category
`merge`, printed between `remove` and `changed since install`. `apply` three-way merges a merged file with
`git merge-file` through the engine's isolated git runner. It computes a structured file as the per-entry union, and
leaves a conflicted path as it was, printing `conflict`. The new verb `own` records a file as `project`.

A shipped pre-tool-use gate, `src/hooks/gate_framework_paths.py`, judges each Claude Code and Kiro write tool call by
the lock of the worktree that holds the target. It refuses a write to a managed framework file off an update branch
and names both routes. The refuse-or-warn answer (Q-001) is one function of that gate. A project without a lock, this
repository among them, sees no change from the gate.

## Design

### Decisions

- **D1 — The lock's new records: optional members under `format` 1.**
  - **Members.** Each is written only when it is not empty, so a lock without them renders to #168's bytes:
    - `classes`: an object of path to class. `install` and `apply` write it for every path they record: every
      `files` key and every `framework_entries` key (AC-1.1).
    - `reasons`: an object of path to reason, for each path whose class is `project` (AC-5.3).
    - `overlays`: a JSON list of overlay objects, in the project's order (D7, AC-7.1).
    - `framework_entries`: an object of structured install path to a list of entry identities (D4, AC-4.3).
  - **`Lock`.** `Lock` gains four fields with empty defaults after its five, so every construction written today stays
    valid. They are `classes: Mapping[str, str]`, `reasons: Mapping[str, str]`, `overlays: Sequence[Overlay]` and
    `framework_entries: Mapping[str, Tuple[Identity, ...]]`. `Lock.class_of(path)` gives the recorded class, and
    `managed` for a path without one (UB-3, DL-003). The class names live in a new module
    `framework_installer/ownership.py`: `CLASS_MANAGED`, `CLASS_MERGED`, `CLASS_STRUCTURED`, `CLASS_SEEDED`,
    `CLASS_PROJECT`, `CLASS_TOLERANT`, `CLASSES`, and `ROW_CLASSES` (D2).
  - **Rules.** `_lock_problems` gains these, so `render_lock` refuses what `read_lock` refuses:
    - every class is one of `CLASSES` (AC-1.5);
    - every `classes` key is a `files` key or a `framework_entries` key;
    - a `framework_entries` key is never a `files` key, and its class is `structured` or `project`; no other path has
      the class `structured`;
    - every `reasons` key has the class `project` and a text that is not blank, and every `project` path has a reason;
    - every overlay passes D7's shape rules, an unknown `kind` among them (AC-1.5);
    - every `framework_entries` key is one of D3's three paths, and each identity has its format's shape (D4);
    - `left_to_merge` paths are `files` keys or `framework_entries` keys (today: `files` keys only).
  - **Reading.** `read_lock` reads each member when present. An absent member is empty. A member of the wrong shape is
    one more problem of its one `InstallerError`, so `plan`, `apply`, `verify` and `own` exit with the error status,
    as on any malformed lock (AC-1.5, #168 AC-10.2). `read_lock_listing` (`status`) reads none of them (UB-9).
  - **The checksum file is unchanged.** It keeps one line per `files` key. A merged file's line is the digest of its
    unmodified base: the base of the next merge is that release's installed content (D6), and the lock records its
    digest. So no second digest is written, and the JSON holds no hexadecimal run (`test_lock_holds_no_url_or_hex`).
    Structured files have no line: they are not `files` keys.
  - **No format bump.** `LOCK_FORMAT` stays 1, as in #171 D1. An engine without this change checks `format` alone
    (`lock._check_format`), reads only the members it knows by name (`_text`, `_names`, `_files`), and reads such a
    lock, except one whose `left_to_merge` holds a structured path, which its `_lock_problems` refuses. A bump would
    make every older engine refuse the lock, `verify --offline` in a project's pipeline among them. The cost is that
    an older engine's `apply` writes a lock without the new members (Residuals).
  - **Alternatives.** A format bump: rejected, for the reason above. A separate file such as
    `config/framework-classes.json`: rejected, because every writer of the lock would have to keep a second record in
    step. Base digests as extra lines of the checksum file: rejected, because a second line for one path breaks
    `sha256sum --check`, and the existing line is already the base's digest.

- **D2 — Where a release carries a file's class: rows.**
  - An optional row member `class` (`layout.FIELD_CLASS`) gives one of `ROW_CLASSES`: `managed`, `merged`, `seeded`
    or `tolerant`. A row without it gives `managed`. `structured` comes from D3, never from a row. `project` is
    recorded by `own` alone. A row that gives either, or any other value, is a layout problem
    (`parse_layout`'s collected `ReleaseError`).
  - `LayoutRow` gains `file_class: str = CLASS_MANAGED`. `ReleaseFile` gains the same field with the same default, set
    by `release_file` from the row, so a prefix row gives its class to every file it maps.
  - The shipped `layout.json` gives `"class": "tolerant"` to the row `clients/kiro/agents/` → `.kiro/agents/`
    (AC-1.4). No other shipped row gives a class in this change (Residuals).
  - An older engine reads past the member (`layout._row` reads named members only), so an older engine installs a
    classed release as all managed (requirements Residuals).
  - **Alternatives.** A top-level map of target to class: rejected, because a prefix row maps many files, so the map
    would repeat the row's prefix. Classes decided in engine code: rejected, because a release could not then change a
    file's class.

- **D3 — Where a release carries the framework entries.**
  - **The member.** `layout.json` gains the optional top-level list `structured` (`layout.FIELD_STRUCTURED`). Each
    item is `{"target": <install path>, "source": <release path>}` (`FIELD_TARGET`, `FIELD_SOURCE`), and `target` is
    one of `.claude/settings.json`, `CLAUDE.md` and `.gitignore`. Each target appears at most once, and no row maps a
    structured target. `parse_layout` collects each breach as a problem. `Layout` gains
    `structured: Tuple[StructuredRow, ...]`.
  - **Trees.** The tree is the format's (D4), not the item's: `.claude/settings.json` and `CLAUDE.md` are read when the
    `claude` tree is present, and `.gitignore` always.
  - **The shipped sources.**
    - `templates/framework-entries/settings.json.template`: a JSON object with `permissions` and `hooks`.
      - `permissions` holds the rules of `prompts/setup-claude.txt` Part 5.1 that its "Tailor to the project" list
        never drops: the `Bash(...)` allow rules and the `Read(...)` deny rules. The AWS/CDK deny rules and the MCP
        allow rules stay project entries. Otherwise the union would re-add, at every update, what a non-AWS project
        dropped.
      - `hooks` is `json.loads(hooks.registration_block())["hooks"]` of this release's `src/hooks/`.
    - `templates/framework-entries/CLAUDE.md.template`: the framework's level-2 sections of Part 8.1's template, the
      `## Always` and `## Fleet conventions (all agents and the main session)` sections.
    - `templates/framework-entries/gitignore.template`: the entry lines of `prompts/setup-claude.txt` PART 3's block
      except `config/gitlab.json`; a project's own `config/gitlab.json` line stays a project entry (AC-4.1). No source
      names `config/delivery.json` or `config/gitlab.json`, which
      `test/test_framework_settings_texts.py::test_no_live_text_names_an_old_settings_file` allows only in the
      migration text of `prompts/update.txt` and the setup prompts' PART 3 block.
    - The `.template` suffix follows `templates/README.md` "Conventions". It also keeps a file named `CLAUDE.md` out
      of `templates/`.
  - **Reading.** `release.read_target(cache=..., tag=..., trees=..., groups=...)` returns
    `ReleaseTarget(files, structured)`. It reads the layout once, and reads the structured sources' blobs in the same
    `cat-file --batch` as the files' blobs. CR LF in a source is refused as `read_contents` refuses it. `read_release`
    keeps its signature and returns `read_target(...).files`.
  - An older engine ignores the member (`parse_layout` reads `rows` and `rewrites` by name). No row maps
    `templates/framework-entries/`, so the files are never installed as files.
  - **Alternatives.**
    - The three files as layout rows: rejected. An older engine would install them as managed files, and refuse a
      second row with the same target (`_shared_target_problems`).
    - Entries as constants in the engine: rejected, because the update run's older engine installs the newer
      release (#168 D5), so a release's entries would lag by a release.
    - Parsing the setup prompts at run time: rejected, because prompt prose is not a data format.

- **D4 — Entry identity and the union.**
  - **The formats.** `framework_installer/structured.py` holds the abstract `EntryFormat` (`tree`, `parse(text)`,
    `identity(entry)`, `render(...)`) and its three subclasses, keyed by target in `FORMATS`. A copy that a format
    cannot parse raises `errors.EntriesError` (an `InstallerError`).
    - `SettingsEntriesFormat` (`.claude/settings.json`, tree `claude`; keys `FIELD_PERMISSIONS`, `FIELD_HOOKS`). The
      copy is a JSON object. A permission entry is a string of a list under `permissions`, and its identity is
      `["permissions", <list name>, <rule>]`. A hook entry is a group of `hooks.<Event>`. The framework's group runs
      the dispatcher: its `args` hold the launcher, or its command and args hold the dispatcher path
      `.claude/hooks/hooks.py` in either separator, as `hooks._is_dispatcher_entry` recognises it, through
      `structured.LAUNCHER` and `structured.DISPATCHER_PATHS`, the engine's pinned copies of `hooks.LAUNCHER` and
      `hooks.DISPATCHER_PATHS` (the engine imports nothing from `src/hooks/`). Its identity is
      `["hooks", <Event>]`, whatever the form of its launch. Any other group's identity is
      `["hooks", <Event>, <its canonical JSON>]`, which is never the framework's. Every other member of the object,
      and every member of `permissions` that is not a list, is kept as it is and where it is.
    - `SectionFormat` (`CLAUDE.md`, tree `claude`). An entry is a level-2 section: a line that starts with `## `
      outside a fenced code block, through the line before the next such line. Its identity is `[<heading line>]`.
      The text before the first heading is the project's preamble: it is no entry and is always kept first.
    - `LineFormat` (`.gitignore`, tree `shared`). An entry is a line that is not blank and does not start with `#`. Its
      identity is `[<the line without trailing white space>]`. Comment and blank lines are project text, kept in place.
  - **A customised framework entry (AC-4.2).** The copy holds a target identity as the target does when it holds
    exactly one entry of that identity, equal to the target's (settings as parsed JSON, sections and lines as text
    with CR LF read as LF). When it holds one otherwise (a tailored `## Always` section, a dispatcher group in an older
    launcher form or widened by a project gate, two groups for one event), the path is named `changed since install`,
    as a copy the format cannot parse is. `apply` leaves it as it was and records it in `left_to_merge`, a managed
    file's route (AC-2.1), and the update run merges it (D14).
  - **The union (AC-4.1).** For any other copy, `union(copy, own, target)` is computed with each CR LF read as LF. A
    missing copy holds no entry (AC-4.2). The written file holds each identity once, in order:
    1. the copy's entries in their order and place, less each entry whose identity `own` holds and the target does
       not carry;
    2. the target's entries that the copy lacks, appended in the target's order. They are appended at the end of their
       list or event (settings), after one blank line (sections, lines), or into a new member at the end of the object.
    Settings are rendered as `json.dumps(indent=2, ensure_ascii=False)` plus LF, keys in their order. Sections and
    lines keep the copy's bytes.
  - **`merge` or nothing (AC-4.2).** `plan` names the path `merge` when the union differs from the copy, and nothing
    otherwise. Settings are compared as parsed JSON, so a copy's formatting alone is no change. Sections and lines are
    compared as text with CR LF read as LF.
  - **Paths judged.** These are the structured paths of the present trees in the target's `structured` member or the
    lock's `framework_entries`. A path only the lock records has no target entries, so its own entries are removed.
    A path the lock records as `project` is not judged (AC-5.2).
  - **Alternatives.**
    - Identity by the whole entry text: rejected. An edited framework section or hook group would become a project
      entry, and the target's would be added beside it, giving two `## Always` sections or a doubled dispatcher.
    - The target's entry in place of a customised one: rejected, because it overwrites a project's tailored section.
    - Markers around framework blocks in `CLAUDE.md`: rejected, because the setup prompts write no markers today and
      adding them is not this ask.

- **D5 — `plan`'s categories per class.**
  - `Category` gains `MERGE = "merge"` between `REMOVE` and `CHANGED_SINCE_INSTALL`, so `PRINT_ORDER` prints `merge`
    after `remove` and before `changed since install` (AC-3.1).
  - `make_plan` gains three inputs with empty defaults, so every call written today stays valid (UB-3, UB-10):
    - `backups`: the tolerant paths whose Kiro backup matches the recorded digest (D8);
    - `unapplied`: the paths with an overlay that does not apply (D7);
    - `structured`: each judged structured path's outcome (D4).
  - Each class is a `ClassRule` in `planning.RULES`: `ManagedRule`, `MergedRule(ManagedRule)`,
    `TolerantRule(ManagedRule)`, `SeededRule` and `ProjectRule`. `structured` is planned from the D4 outcomes. A
    locked path uses `lock.class_of(path)` (AC-1.3). A target path the lock does not record uses its `ReleaseFile`'s
    class.
  - **Precedence.**
    1. `project`: no category (AC-5.2).
    2. `seeded` with a file at the path: no category (AC-5.1).
    3. Any other path in `unapplied`: `changed since install` (AC-7.3).
    4. Then the class rule.

    Steps 1 and 2 come first because AC-5.2 names no project file, and AC-5.1 names a present seeded file in no
    category "whatever the target release holds".
  - **The rules.** `T` is the target's installed content for the path (None when the target does not install it or an
    exclusion takes it out), and `R` is the recorded digest. "Unnamed" means no category.

    | Class | Locked path | Target path the lock does not record |
    |---|---|---|
    | managed (and no class) | `same`: `remove` if no `T`, `replace` if `T` differs from `R`, else unnamed; otherwise `changed since install` (AC-2.1, AC-2.2) | `add` when missing, else `changed since install` (#168 AC-4.5, UB-3) |
    | merged | `same`: as managed; `missing`: `changed since install`; `differs`: `changed since install` if no `T`, unnamed if `T` matches `R`, else `merge` (AC-3.1, AC-3.4) | as managed |
    | tolerant | `differs` and in `backups`: `remove` if no `T`, else `replace` (AC-6.1); otherwise as managed (AC-6.2) | as managed |
    | seeded | `missing`: `add` if `T`, else unnamed (AC-5.1) | `add` when missing, else unnamed |
    | project | unnamed (AC-5.2) | — (no row gives it, D2) |
    | structured | D4 outcome: `merge`, unnamed, or `changed since install` (AC-4.2) | the same |

- **D6 — The three-way merge.**
  - **The call.** `ProjectGit.merge_file(current, base, other)` writes the three contents to files in a fresh
    `tempfile.TemporaryDirectory()`. It runs `merge-file -p -q <current> <base> <other>` through `IsolatedGit.run`:
    the isolation prefix, `listing_env()`, standard input closed, cwd the project root (UB-8). git merges into
    `<current>` "all changes that lead from `<base>` to `<other>`", and `-p` sends the result to standard output
    (https://git-scm.com/docs/git-merge-file, DESCRIPTION, OPTIONS). The exit value is "negative on error, and the
    number of conflicts otherwise (truncated to 127 ...). If the merge was clean, the exit value is 0" (same page,
    EXIT STATUS). So:
    - status 0: the result is the standard output's bytes;
    - status 1 to 127: a conflict, an outcome and not an error, so `merge_file` returns None, as
      `planning.locked_category` returns None for an unnamed path, and the result is discarded;
    - any other status: `GitCallError` naming the step, raised before any write.
  - **No labels, no `--object-id`.** A conflicted result is never written, so `-L` labels would appear nowhere.
    `--object-id` reads blobs from the repository git runs in, and the release blobs are in the cache, not the
    project.
  - **Inputs.**
    - current: the project copy, CR LF read as LF;
    - base: the lock release's installed content of the path, with the overlays the lock records (AC-3.2);
    - other: the target's installed content.

    All three are LF, so line endings are no change. The written result keeps the target's executable flag.
  - **The base.** `apply` reads the lock's release only when the plan names a merged file `merge`. It calls
    `cache.ensure_release(tag=lock.release_tag, source=...)`, then `read_target` for the present trees and the lock's
    groups, then D7's `overlaid` with the lock's overlays. A release the source no longer has raises as any release
    read does, and nothing is written.
  - **A base that is not the recorded one is a conflict.** The base's digest must equal the path's recorded digest.
    It differs when the lock gained or changed an overlay for the path after that digest was written: an overlay
    added to an already changed merged file. Merging then would treat the new overlay as a project change and drop it
    silently. So the path takes AC-3.3's route, a `conflict` left to the update run, which merges it as a
    `changed since install` path (D14). An overlay added to an unchanged merged file reaches the file through
    `replace` (AC-3.4).
  - **A conflict (AC-3.3, DL-005).** The path is left as it was, `apply` prints `conflict`, a TAB and the path after
    its writes, and the new lock lists the path in `left_to_merge`. `plan` decides `merge` from digests alone and starts
    no merge, so `plan`'s git calls are unchanged.
  - **Order.** `ApplyCommand.merged_writes` computes every merge and union before the first write, so a failing git
    call writes nothing, as #168's refusals before the first write do.
  - **Alternatives.** Python's `difflib`: rejected, because it has no three-way merge, and the ask names
    `git merge-file`. Writing the conflict markers: rejected by DL-005.

- **D7 — Overlays: the recorded shape and the placeholder.**
  - **Shape.** Each item of `overlays` is an object with `path` (an install path `checked_path` accepts) and `kind`,
    plus its kind's members, all strings (`overlays.FIELD_*`):

    | `kind` | Members | Applies to the content as |
    |---|---|---|
    | `replace` | `text` (not empty), `replacement` | `layout.apply_rewrite(content, [(text, replacement)])` |
    | `front-matter` | `line` (not empty, one line) | `line` added as the last line of the front matter, unless the front matter already holds it |
    | `parameter` | `name` (`[A-Za-z_][A-Za-z0-9_]*`), `value` | each `{{name}}` replaced with `value` |
    | `exclude` | none | the path taken out of the files the release installs |

    No string holds a CR. A missing or extra member, or an unknown `kind`, is a lock problem (AC-1.5). Front matter is
    content that starts with a `---` line and holds a later `---` line.
  - **Placeholder.** `{{name}}`, the marker form `templates/README.md` "Conventions" already uses for templates.
  - **Application (AC-7.2).** `overlays.overlaid(files, overlays)` returns `OverlaidFiles(files, unapplied)`. Each
    file's overlays apply in the lock's order to its content after the row's rewrite (`release_file`). An `exclude`
    removes the file. An overlay that does not apply leaves the content as it is and adds the path to `unapplied`
    (AC-7.3):
    - a `replace` whose `text` the content lacks;
    - a `parameter` whose `{{name}}` the content lacks;
    - a `front-matter` for content without front matter.

    The content keeps every overlay that applied, and the lock records that content's digest. An overlay naming a path
    no release file has changes nothing. The target, the base (D6) and the release half of `verify` (D11) all go
    through `overlaid`.
  - **Recording.** A project records an overlay by editing the lock's JSON. No verb records one (requirements
    Residuals). `lock.py`'s module docstring documents the record, and the gate's message points at it (D12).
  - **Alternatives.** `${name}` or `<name>`: rejected, because both occur in shipped shell and Markdown text, so a
    parameter overlay would apply where nobody meant a placeholder. One overlay object per path holding a list of
    changes: rejected, because the lock's order across paths is the requirement's order.

- **D8 — The tolerant rule.** For a tolerant path whose state is `differs`, `UpdateCommand` reads the newest Kiro
  backup: the highest-numbered `<path>.bak.<n>` when one exists, else `<path>.bak`
  (https://kiro.dev/docs/cli/v3/upgrade-agent/: "If a backup file already exists, numbered suffixes are used (.bak.1,
  .bak.2, etc.)"). It reads it through `Project.state_of(path=<backup>, digest=<recorded>)`, which reads CR LF as LF.
  The path joins `backups` when that state is `same` (AC-6.1). Otherwise the managed rule applies (AC-6.2). The backup
  is never written or deleted. It is read in the update worktree, which holds only tracked files, so a project that
  has not committed it gets AC-6.2's `changed since install` for the descriptor. A descriptor that is not restored
  stays `changed since install` and is taken verbatim by the update run (UB-7). **Alternative.** Comparing the
  descriptor's parsed JSON with the release: rejected, because the requirement names the backup as the evidence that
  the rewrite is only Kiro's.

- **D9 — Seeded, project and `own`.**
  - **Seeded.** `install_writes` drops the write of a seeded path that holds a file, and the lock still records it.
    `apply` writes a seeded path only when `plan` names it `add` (AC-5.1).
  - **Project.** No rule names a `project` path, so `apply` neither writes nor deletes it (AC-5.2). The new lock keeps
    its class and reason while the target installs it or it is a structured path (AC-1.2, D10), and drops the record
    of a `files` path the target does not install.
  - **`own`.** `commands.OwnCommand(Command)` is `own PATH --reason TEXT`, registered in `cli.build_parser` through
    `_add_verb`. Its `refusals` are `(RefusedError, NoLockError)`. Its `run`:
    1. `read_lock`. No lock raises `NoLockError`, which `outcome_of` maps to refused (AC-5.4). A malformed lock is the
       error status.
    2. `checked_path(PATH)`. A path the lock records in neither `files` nor `framework_entries` raises `RefusedError`
       naming it.
    3. A `TEXT` that is empty or blank raises `RefusedError`.
    4. The `Lock` is rebuilt with `classes[PATH] = project` and `reasons[PATH] = TEXT`. Only `render_lock`'s
       `LOCK_PATH` bytes are written, through `FileWriter`, so the checksum file is untouched (AC-5.3). An owned
       structured path keeps its `framework_entries` record unchanged.
  - **Exit statuses** are #168 D10's: success 0, refused 22, error 1. `own` prints nothing on success, starts no
    process, needs no branch, and commits nothing: the commit is the operator's.
  - **Alternative.** `own` refusing off an update branch: rejected, because the gate sends an issue worker to `own` on
    its own branch.

- **D10 — The locks `install` and `apply` write.**
  - **`install`.** The lock is `release_lock` with every file's class from its `ReleaseFile` (UB-4). It has no
    reasons, overlays or framework entries: a structured file enters the lock at its first `apply` (DL-004).
  - **`apply`.** `UpdatePlan.new_lock` gives:
    - `files` and digests: the target's overlaid files, as today;
    - `classes`: each file's target class, but `project` where the replaced lock records it (AC-1.2); `structured` for
      each judged structured path the target carries; `project` for each structured path the replaced lock records
      as `project`. A judged path the target does not carry gets no record;
    - `reasons`: the kept `project` paths' reasons;
    - `overlays`: the replaced lock's list, unchanged;
    - `framework_entries`: the target's identities for each judged structured path the target carries (AC-4.3), and
      the unchanged record of each owned structured path;
    - `left_to_merge`: the target paths named `changed since install`, the structured paths named so that the new lock
      records, and the conflict paths.

- **D11 — `verify` per class.**
  - `check_offline` skips each `files` key whose class is `merged`, `seeded` or `project`. Structured files are not
    `files` keys, so it never names them. Managed and tolerant paths are named as today (UB-6).
  - `VerifyCommand.release_report` reads the lock's release through `read_target`, applies `overlaid` with the lock's
    overlays, and calls `check_release`, which skips `project` paths (UB-6, AC-7.2).
  - `verify --offline` still reads only the two lock files and the project's files.

- **D12 — The gate `gate_framework_paths`.**
  - **Declaration.** `HOOK = "framework-paths"`, `EVENT = "pre-tool-use"`, `ORDER = 50` (framework gates 10..90, after
    `archive-after-verdict` at 45). `TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit", "fs_write", "write"}`.
    Both hosts' names share one set, as `SHELL_TOOLS` holds Claude Code's `Bash` beside Kiro's `execute_bash`.
  - **The target.** The first string of `tool_input` `file_path`, `notebook_path` or `path`:
    - `file_path` and `notebook_path` are the fields `gate_toolchain_paths._target` reads;
    - `path` is the required target of Kiro's `fs_write` (github.com/aws/amazon-q-developer-cli,
      `crates/chat-cli/src/cli/chat/tools/tool_index.json`, `fs_write` `required: ["command", "path"]`).

    No target: allow. A relative target is joined to `ctx.project_dir` (AC-8.2), then `Path.resolve()`.
  - **The containing worktree.** The gate walks the target and its parents for the first directory that holds `.git`
    as a directory or a file (the glossary's definition). It reads only the file system and starts no process. No such
    directory: allow.
  - **The branch.** `lib._git_dir_noexec(project_dir=root)` gives the git dir (a `.git` directory, or the target of a
    `.git` file's `gitdir:` line). The gate reads its `HEAD`: `ref: refs/heads/<name>` is the branch, any other content
    a detached HEAD. A reftable repository's `HEAD` is the stub `ref: refs/heads/.invalid`
    (https://git-scm.com/docs/reftable, "Backward compatibility"). For that stub only, the gate calls
    `lib._git_bytes(args=["symbolic-ref", "--quiet", "HEAD"], cwd=root)` and reads its status: 0 prints the full
    refname, read as the file's `ref:` line is (`refs/heads/<name>` is the branch); 1 is a detached HEAD; any other
    status, or the `lib.GitCallError` it raises when git cannot start or finish, is a `HEAD` the gate cannot read
    (https://git-scm.com/docs/git-symbolic-ref, EXIT STATUS: "status 1 if the requested name is not a symbolic ref, or
    128 if another error occurs"). A `HEAD` the gate cannot read allows the call: the pre-tool-use policy fails open
    (`hooks.dispatch` skips a gate that raises).
  - **The lock.** `root/config/framework-lock.json` is read with `json`. It allows when the file is missing or
    unreadable, when it is not UTF-8 or not JSON (`OSError`, `UnicodeDecodeError`, `ValueError`, `RecursionError`),
    when it is not an object, or when `files` is not an object (AC-8.5). Hooks cannot import the installer, so the
    gate keeps its own constants: `LOCK_RELATIVE`, `FIELD_FILES`, `FIELD_CLASSES`, `CLASS_MANAGED` and
    `UPDATE_BRANCH_PREFIX`. A test pins them to the engine's `lock`, `ownership` and `project.BRANCH_PREFIX` (Testing
    Strategy).
  - **The judgement.** The install path is `target.relative_to(root).as_posix()`. The call is judged (AC-8.3) when that
    path is a `files` key and its class is absent or `managed` (a `classes` member that is not an object gives no
    class), and the branch is `None` or does not start with `framework-update-`. Every other call is allowed (AC-8.5,
    UB-1, UB-2): a project's own gate is no `files` key.
  - **The Q-001 decision point.** A judged call goes to `judged_decision(message) -> lib.Decision`, whose body is
    `return lib.block(reason=message)`, an exit 2 that blocks the call on both hosts
    (https://code.claude.com/docs/en/hooks, PreToolUse exit 2; https://kiro.dev/docs/cli/2x-reference/, exit 2 blocks
    preToolUse). A warn answer replaces this one body and nothing else.
  - **The message (AC-8.4)** names the install path and gives both routes:
    - an overlay for the path recorded in `config/framework-lock.json`, the record
      `scripts/framework_installer/lock.py` describes, applied by `apply` on a `framework-update-*` branch;
    - `python scripts/framework_install.py own <path> --reason <text>`.
  - **Coexistence.** `.claude/hooks/gate_toolchain_paths.py` (`ORDER = 110`) and its test are unchanged (UB-5, DL-001).
    This repository has no lock, so the new gate allows every write here, and the toolchain gate decides as today.
  - **Alternatives.** `git rev-parse --show-toplevel` for the worktree: rejected. It costs a process on every write
    call, needs an existing directory to run in, and a gate's `lib._git` carries no isolation prefix. Reading the
    branch of `ctx.project_dir`: rejected, because AC-8.2 judges the target's own worktree.

- **D13 — Registration and the Kiro descriptors.**
  - **Claude Code.** `hooks.tool_matcher` already unions the gates' `TOOLS`, so `hooks.py registration` prints a
    PreToolUse matcher that names `Edit`, `MultiEdit`, `NotebookEdit` and `Write` with no code change (AC-8.1). A
    matcher of letters, digits, `_`, `-` and `|` is a list of exact tool names (https://code.claude.com/docs/en/hooks,
    "Matcher"). `REGISTRATION_MATCHERS` (the library-free fallback) stays `Bash`.
  - **Kiro.** Each `clients/kiro/agents/*.json` gains, in `hooks.preToolUse` (created where `hooks` holds none), the
    entry `{"command": kiro_command("preToolUse"), "matcher": "fs_write"}`; a descriptor with an `execute_bash` entry
    keeps it beside the new one. The 2.x matcher
    is a "tool-name selector ... exact names, aliases, and supported wildcard patterns"
    (https://kiro.dev/docs/cli/2x-reference/). `fs_write` and `write` are accepted CLI 2.x names of one tool
    (https://kiro.dev/docs/cli/v3/migration-guide/, "Accepted CLI 2.x names"), and the descriptors' `tools` lists use
    both, so `TOOLS` holds both and the matcher names the tool once. `kiro_hooks.main` already dispatches
    `preToolUse` to the same gates with the Kiro host. The `kiro_hooks.py` docstring, and the descriptor block and the
    `preToolUse` bullet of `prompts/setup-kiro.txt` PART 8A.2, show the `fs_write` entry.
  - **Alternative.** One entry with matcher `execute_bash|fs_write`: rejected, because a 2.x matcher is documented as a
    selector of names, aliases and wildcards, not as a `|` list.

- **D14 — `prompts/update.txt` (AC-3.5).**
  - Step 4's sentence becomes "Each line it prints is a category (`replace`, `add`, `remove`, `merge` or
    `changed since install`) and a path, ...".
  - Step 5 gains, after "so none of those paths is copied by hand.", this text: "It also writes each path the plan
    names `merge` that it merges without a conflict, and prints `conflict`, a TAB and the path for each one it leaves
    as it was. In this step a path `apply` merged is not merged by hand; each path it prints as `conflict` is merged
    as a `changed since install` path is." The memory compile's items keep their own rules for `CLAUDE.md` and the
    `hooks` block of `.claude/settings.json`.
  - No added line opens with a digit and a full stop, so `test_framework_install_texts.py` still cuts its sites
    (`ITEM_END_RE`). Every other pinned phrase of #168 D14 is kept.

- **D15 — The end-to-end check (DL-008).**
  - **The file.** `test/e2e_installer/e2e_ownership_classes.py`, collected by `test/e2e_installer/pytest.ini`
    (`python_files = e2e_*.py`) and run by the existing `installer-e2e` job on Ubuntu and Windows
    (`.github/workflows/ci.yml`), so the workflow is unchanged (AC-10.5). It loads `e2e_installer.py` and
    `framework_installer_fixtures.py` by path, as `e2e_installer.py` loads its helpers. It reuses `FixtureGit`,
    `checkout_files`, `run_step`, `project_snapshot` and `checkout_status`, and every verb runs as a child
    `sys.executable`.
  - **The framework.** This checkout's tracked files with the fixture's own `layout.json`. Its rows are the engine
    rows of `FIXTURE_ROWS` (entry script, engine package, sibling scripts) and `src/hooks/` → `.claude/hooks/`. It adds
    one exact row per class file, each `templates/installer-classes/<name>` → `docs/installer-classes/<name>`. The class
    files are the module's own release additions, as `e2e_installer.OLDER_ADDITIONS` are, never tracked in this
    checkout, and the module joins each of their paths from an existing directory and a name, as `e2e_installer.py`
    does, so `test/test_layout.py` finds no literal path that does not exist:
    - `managed.md` and `owned.md`, with no class;
    - `merged.md` (`merged`) and `seeded.md` (`seeded`);
    - `clients/kiro/agents/installer-classes-agent.json` → `.kiro/agents/installer-classes-agent.json`
      (`tolerant`);
    - `structured` naming `.gitignore` from `templates/installer-classes/gitignore`.

    The older release is tagged, then the newer one. The newer release changes every class file: `merged.md` in its
    last paragraph only. It drops the line `installer-classes-dropped/` of the structured source and adds
    `installer-classes-added/`. Both are pushed into a bare `framework.git`.
  - **The project.** A git repository holding `.claude/` and `.kiro/`, with an `origin` at a missing path and a
    committed `.gitignore` of `__pycache__/`.
  - **The steps.**
    1. `install --release <older>`, then a commit on `main`.
    2. `apply --release <older>` in a worktree on `framework-update-<older>`. An equal tag is not refused (#168
       AC-4.3), and the structured file enters the lock.
    3. The commit there, and `git merge --ff-only` of that branch into `main`.
    4. The edits of AC-10.2 on `main`, then a commit:
       - the managed file;
       - the merged file's first paragraph;
       - the project line `installer-classes-project/`;
       - the seeded file;
       - `own docs/installer-classes/owned.md --reason kept`, then an edit of that file;
       - the agent rewritten, with its `.json.bak` holding the locked bytes.
    5. `git worktree add -b framework-update-<newer>`, then `plan`, `apply` and `verify --offline` there, all with
       the project's installed `scripts/framework_install.py`.
    6. The project root's `.claude/hooks/hooks.py pre-tool-use` twice, with a `Write` payload whose absolute
       `file_path` is the managed file: first the root's copy (on `main`), then the update worktree's copy. One
       dispatcher judging both shows that the target's worktree decides (AC-8.2).
  - **Oracles** are the module's literals:
    - `plan` prints exactly `replace` for the agent, `merge` for `.gitignore` and the merged file, and
      `changed since install` for the managed file, in that order;
    - after `apply`, each file's bytes are the AC-10.3 literal, the merged file holds both paragraph edits, and the
      `.gitignore` holds `__pycache__/`, `installer-classes-project/` and `installer-classes-added/` and not
      `installer-classes-dropped/`;
    - `verify --offline` exits 0;
    - the first hook call exits 2 with standard error naming the path and `own`, and the second exits 0;
    - AC-10.5's `checkout_status` is unchanged.

### Components

| Component | Change | Symbols |
|---|---|---|
| `framework_installer/ownership.py` (new) | the class names | `CLASS_*`, `CLASSES`, `ROW_CLASSES` |
| `framework_installer/lock.py` | D1, D7 docstring | `Lock.classes`, `.reasons`, `.overlays`, `.framework_entries`, `Lock.class_of`, `FIELD_CLASSES`, `FIELD_REASONS`, `FIELD_OVERLAYS`, `FIELD_FRAMEWORK_ENTRIES`, `_lock_problems`, `render_lock`, `read_lock` |
| `framework_installer/layout.py`, `layout.json` | D2, D3 | `FIELD_CLASS`, `FIELD_STRUCTURED`, `LayoutRow.file_class`, `StructuredRow`, `Layout.structured`, `parse_layout` |
| `framework_installer/overlays.py` (new) | D7 | `Overlay`, `KIND_*`, `FIELD_*`, `overlay_problems`, `overlaid`, `OverlaidFiles` |
| `framework_installer/structured.py` (new) | D4 | `EntryFormat`, `SettingsEntriesFormat`, `SectionFormat`, `LineFormat`, `FORMATS`, `FIELD_PERMISSIONS`, `FIELD_HOOKS`, `LAUNCHER`, `DISPATCHER_PATHS`, `union`, `StructuredOutcome`, `structured_outcomes` |
| `framework_installer/release.py` | D2, D3 | `ReleaseFile.file_class`, `read_target`, `ReleaseTarget`, `StructuredSource`, `read_release` |
| `framework_installer/planning.py` | D5 | `Category.MERGE`, `ClassRule`, `ManagedRule`, `MergedRule`, `TolerantRule`, `SeededRule`, `ProjectRule`, `RULES`, `make_plan` |
| `framework_installer/git.py` | D6 | `ProjectGit.merge_file`, `STEP_MERGE_FILE`, `MERGE_FILE_ARGUMENTS`, `MERGE_CONFLICT_STATUSES` |
| `framework_installer/commands.py` | D5, D6, D9, D10, D11 | `UpdateCommand.update_plan`, `UpdatePlan.new_lock`, `.writes`, `ApplyCommand.run`, `ApplyCommand.merged_writes`, `install_writes`, `release_lock`, `OwnCommand`, `VerifyCommand.release_report` |
| `framework_installer/verifying.py` | D11 | `check_offline`, `check_release` |
| `framework_installer/errors.py` | D4 | `EntriesError` |
| `framework_installer/cli.py` | `own` | `OwnCommand` registered, `ENGINE_MODULES` gains the new modules |
| `src/payload/scripts/framework_install.py` | D5, D6, D9 | the USAGE docstring: `own PATH --reason TEXT`, the `merge` category, `apply`'s `conflict` line, 22 for `own` |
| `templates/framework-entries/*.template` (new), `templates/README.md` | D3 | the three sources, a table row each |
| `src/hooks/gate_framework_paths.py` (new) | D12 | `HOOK`, `EVENT`, `ORDER`, `TOOLS`, `run`, `judged_decision`, `containing_worktree`, `branch_of`, `lock_class`, `MESSAGE` |
| `src/hooks/hooks.py` usage docstring, `prompts/setup-claude.txt` Part 12.1 | D12 | the gate in the PreToolUse list and in the list of shipped gates |
| `clients/kiro/agents/*.json`, `src/hooks/kiro_hooks.py` docstring, `prompts/setup-kiro.txt` PART 8A.2 | D13 | the `fs_write` entry |
| `clients/claude/rules/native-tools-over-shell.md` | D13 | its "Why" sentence: Write and Edit start the PreToolUse dispatcher |
| `prompts/update.txt` | D14 | `## Task` steps 4 and 5 |
| `docs/findings-ledger.md` | AC-9.1 | one row through `memory_compile.py ledger add --status "promoted #170"` |
| `docs/forLLMConsumption.md` | the map | the classes, `own`, the gate, the `installer-e2e` job's new module |

### Data flow

- **`install`.** `read_target` gives the files with their classes. `install_writes` drops the seeded writes over
  existing files. `release_lock` records the classes. The writes and the marker follow as today.
- **`plan`.**
  1. `update_plan` runs #168's checks in their order, then `read_target` for the target.
  2. `overlaid` with the lock's overlays gives the target files and `unapplied`.
  3. `path_states` as today, then the Kiro backup states (D8) and `structured_outcomes` (D4).
  4. `make_plan` decides (D5), and `plan` prints the lines.
- **`apply`.**
  1. The same plan.
  2. If any merged path is `merge`, the base release is read and overlaid (D6).
  3. Each merged path's `merge_file` result, and each structured result, is computed.
  4. The writes: `replace`, `add`, clean merges, structured results, then the checksum file and the lock JSON last.
     `apply_changes` deletes the `remove` paths, then writes in that order.
  5. The `conflict` lines are printed.
- **`verify`.** `read_lock` → `check_offline` (D11) → without `--offline`, `release_report` → `check_release`.
- **`own`.** `read_lock` → the checks → `render_lock` → the JSON alone is written.
- **The gate.** The payload → the target → the containing worktree → the lock → the branch (only for a managed
  path) → `judged_decision` or allow.

### Existing patterns followed

- Optional lock members under format 1, omitted when empty: #171 D1 `held_releases`.
- Problems collected and raised as one `InstallerError` (`_lock_problems`, `parse_layout`).
- The verb is a `Command` subclass with #168 D10's outcomes (`outcome_of`, `cli.EXIT_BY_OUTCOME`).
- Every engine git call goes through `IsolatedGit.run` (#168 AC-3.4).
- Strategy objects per class (`planning.RULES`), and one format class per structured file (`structured.FORMATS`), per
  `design-principles.md` and `coding-standards.md` rule 9.
- The gate's structure, fail-open reads and branch prefix follow `.claude/hooks/gate_toolchain_paths.py` (`_manifest`,
  `_branch`, `_target`). Private library helpers are called with `# noqa: SLF001 — library helper`, as
  `gate_merge_steward` calls `lib._git`.
- Deviations, flagged:
  - The engine merges files for the first time. This supersedes #168 UB-3 for merged and structured files, as the
    requirements state.
  - `plan` gains a fifth category.

## Testing Strategy

Tests are written first and run through `scripts/run_tests.py`. An example test's oracle is a literal of its module
(bytes, plan lines, an exit status, a lock JSON); a property's is the relation Correctness Properties states, never a
value the code under test computes. A new module or name is read only after an assertion naming it, so a red test fails
on an assertion, not on an `ImportError`: engine tests load the engine in the test body with
`fx.load_installer(monkeypatch=...)`, and gate tests load the gate by path in the test body. The shipped module loads it
from its own `HOOKS_DIR` (`Path(__file__).resolve().parent.parent`, as `src/hooks/tests/test_dispatcher.py` names it); a
`test/` module loads `src/hooks/` modules as `test/test_kiro_hook_commands.py` loads `kiro_hooks.py`. Worlds are built
with `fx.make_framework`/`fx.make_project`; git calls are checked with `fx.recording_processes` and
`fx.isolation_failures`. `src/hooks/tests/` ships to every project (`run_checks.py` `hook_suite_argv`), so its new
module imports pytest and the standard library only; a test that needs Hypothesis or `src/payload/` is in `test/`.

- **Unit, no git** (`src/payload/test/`).
  - `test_framework_installer_lock.py`:
    - `test_lock_round_trips_class_records`: Hypothesis (Correctness Properties AC-1.1);
    - `test_read_lock_refuses_unknown_class_or_kind`: parametrized over an unknown class, an unknown kind, a missing
      kind member, an extra member, a CR in an overlay string, `project` without a reason, a reason for a non-project
      path, a class for an unrecorded path, and `structured` on a `files` key. Each case gives exit 1 through `plan`,
      `apply`, `verify` and `own`, with the problem in the message;
    - `test_lock_without_class_records_renders_today`: #168's literal bytes.
  - `test_framework_installer_layout.py`:
    - `test_row_class_is_read`: each of `ROW_CLASSES` as the row's `file_class`; `project`, `structured` and an
      unknown value each named in the `ReleaseError`;
    - `test_structured_member_is_read`: the three targets as literal `StructuredRow`s; refused, each named: an unknown
      target, a target twice, a row that maps a structured target, a member that is not a list;
    - `test_layout_without_new_members_reads_as_today`: a #168 layout gives every row `managed` and no `structured`.
  - `test_framework_installer_overlays.py` (new):
    - `test_literal_replacement_is_apply_rewrite`, `test_parameter_replaces_each_placeholder`: Hypothesis (Correctness
      Properties AC-7.2);
    - `test_front_matter_line_is_added`: literal results: added before the closing `---`; already present, unchanged;
    - `test_overlay_that_does_not_apply`: the three cases of AC-7.3, each with the path in `unapplied` and the content
      keeping the other overlays;
    - `test_exclusion_removes_the_file`: the path is absent from the result;
    - `test_overlays_apply_in_lock_order_after_rewrite`: the literal result of two overlays whose order matters.
  - `test_framework_installer_structured.py` (new):
    - `test_union_holds_unowned_and_target_entries`: Hypothesis, per format (Correctness Properties AC-4.1);
    - `test_missing_copy_holds_no_entry`: the target's literal entries;
    - `test_union_keeps_project_text_in_place`: literal files: a `CLAUDE.md` preamble and its own section, `.gitignore`
      comments, and settings `$schema`, `env`, `permissions.defaultMode` and
      `permissions.blockWritesOutsideWorkingDirectories`, each byte-equal and in place;
    - `test_project_hook_group_is_kept`: a group whose command is `python tools/secret_hooks.py` is a project entry,
      kept by the union;
    - `test_customised_framework_entry_is_left_to_merge`: a tailored `## Always` section, a dispatcher group in an
      older launcher form, and two dispatcher groups for one event each give `changed since install`;
    - `test_formatting_alone_is_no_change`: a re-indented settings copy and CR LF copies are unnamed;
    - `test_unparsable_copy_raises_entries_error`: an invalid JSON copy raises `EntriesError` and is named
      `changed since install`;
    - `test_tailored_permissions_are_kept`: a copy without the AWS rules keeps them absent.
  - `test_framework_installer_planning.py`:
    - `test_category_table_per_class`: parametrized over every combination of class, locked or not, state, target
      present, target digest equal, `backups` and `unapplied`; the oracle is D5's precedence and table restated as a
      literal;
    - `test_merge_prints_after_remove_before_changed`: the literal print order.
- **Integration, real git in temporary repositories** (`src/payload/test/`).
  - `test_framework_installer_release.py::test_read_target_reads_structured_sources`: the three sources' literal
    bytes, read in the files' `cat-file --batch`; a CR LF source refused as `read_contents` refuses it; a prefix row's
    class on each `ReleaseFile` it maps; `read_release` equal to `read_target(...).files`.
  - `test_framework_installer_git.py`:
    - `test_merge_file_clean_and_conflict`: a clean merge of literal inputs gives the literal merged bytes; a conflict
      gives None; the argv starts with `ISOLATION_PREFIX`;
    - `test_merge_file_error_raises`: a status outside 0 to 127, provoked by a `subprocess.run` stand-in, raises
      `GitCallError`.
  - `test_framework_installer_commands.py`:
    - `test_install_records_a_class_per_file`: the lock JSON equals #168's literal plus `classes`;
    - `test_install_keeps_an_existing_seeded_file`: the file's bytes unchanged, its path in the lock;
    - `test_plan_acts_by_locked_class`: the lock says `merged` and the target row says managed: `plan` prints `merge`;
      the lock `apply` then writes gives the path `managed`, the target row's class, and a class to every `files` and
      `framework_entries` key;
    - `test_apply_merges_a_merged_file`: the literal merged bytes; and a merged file whose recorded digest includes a
      `replace` overlay, changed on both sides, holds both changes and the replacement;
    - `test_apply_leaves_a_conflict`: bytes unchanged, the `conflict` line, `left_to_merge`;
    - `test_apply_conflict_when_base_is_not_recorded`: the same, for an overlay added to a changed merged file;
    - `test_apply_unions_structured_files`: the literal bytes of all three files; the own entries in the new lock; an
      entry removed only when own and dropped; a structured path the target no longer carries leaves no record;
    - `test_apply_leaves_a_customised_structured_file`: a `CLAUDE.md` with a tailored `## Always` section and a
      `.claude/settings.json` that is not JSON: `plan` names both `changed since install`; `apply` leaves both
      byte-equal and exits 0; the new lock lists both in `left_to_merge`, with the target's identities in
      `framework_entries`;
    - `test_apply_skips_seeded_and_project_files`: both byte-equal, and `plan` names neither;
    - `test_apply_keeps_project_class_and_reason`: an owned `files` path and an owned `CLAUDE.md` each keep class and
      reason, `CLAUDE.md` its `framework_entries` record, also when the target's `structured` member does not name it,
      and `apply` exits 0;
    - `test_project_gates_and_hooks_config_survive`: a `.claude/hooks/gate_local.py` and a
      `.claude/hooks/hooks.config.json` are byte-equal after `install`, `plan` and `apply` (UB-2);
    - `test_own_records_project_and_reason`: only `config/framework-lock.json` changes (`fx.snapshot`), exit 0, no
      process recorded;
    - `test_own_refusals`: no lock, an unrecorded path, an empty and a blank text: exit 22, snapshot unchanged;
    - `test_apply_restores_a_kiro_rewrite`: the target's bytes, for a matching `<path>.bak`, a CR LF backup, a stale
      `<path>.bak` beside a matching `<path>.bak.1`, and a stale `<path>.bak.1` and `<path>.bak.9` beside a matching
      `<path>.bak.10`;
    - `test_tolerant_without_matching_backup_is_managed`: no backup, a non-matching one, a matching `<path>.bak`
      beside a non-matching `<path>.bak.1`, and a matching `<path>.bak.1` and `<path>.bak.9` beside a non-matching
      `<path>.bak.10` each give `changed since install`;
    - `test_apply_applies_overlays`: the overlaid literal bytes; then `verify` with the source exits 0 and names no
      overlaid path;
    - `test_overlay_that_does_not_apply_leaves_the_path`: bytes unchanged, `changed since install`;
    - `test_verify_skips_merged_structured_seeded_project`: offline and online, with a source: exit 0, no such path
      named;
    - `test_merge_git_calls_are_isolated`: every recorded git call carries the prefix; none is `push`, `fetch` of the
      project's remote, or `commit`.
  - Each existing assertion on the lock JSON's literal bytes gains the `classes` member and keeps every other byte
    (UB-10).
- **The gate.**
  - `src/hooks/tests/test_gate_framework_paths.py` (new, shipped), on real temporary repositories:
    - `test_refuses_a_managed_path_off_an_update_branch`: parametrized over each tool and its target field, a lock
      with `managed` and with no class, the branch `main`, and a detached HEAD: exit 2;
    - `test_message_names_the_path_and_both_routes`: standard error holds the path, `config/framework-lock.json` and
      `own <path> --reason`;
    - `test_allows_every_other_call`: parametrized over no worktree, no lock, invalid JSON, a non-object lock, an
      unrecorded path, each other class, an update branch, a project gate file and an unreadable `HEAD`: exit 0;
    - `test_judges_by_the_containing_worktree`: `ctx.project_dir` in one worktree and the target in a linked worktree,
      each way round; a relative target;
    - `test_reftable_head_is_asked_of_git`: a `HEAD` stub, the target in a worktree other than `ctx.project_dir`'s, and
      `lib._git_bytes` replaced by a stand-in that records each call. Each call has
      `args=["symbolic-ref", "--quiet", "HEAD"]` and `cwd` the containing worktree's root.
      `(0, b"refs/heads/main\n")` gives `branch_of` the branch `main` and is refused,
      `(0, b"refs/heads/framework-update-v1\n")` is allowed, `(1, b"")` is refused as detached, and `(128, b"")` and a
      raised `GitCallError` are allowed;
    - `test_judged_decision_blocks`: exit 2.
  - `test/test_gate_framework_paths_contract.py` (new, not shipped). It loads `src/hooks/gate_framework_paths.py` by
    path, and the engine's `lock`, `ownership` and `project` with `fx.load_installer(monkeypatch=...)`, as
    `test/test_framework_install_layout.py` loads the engine:
    - `test_unreadable_lock_is_allowed`: Hypothesis (Correctness Properties AC-8.5);
    - `test_gate_names_the_lock_fields_the_engine_writes`: `LOCK_RELATIVE`, `FIELD_FILES`, `FIELD_CLASSES` and
      `CLASS_MANAGED` equal the engine's `lock` and `ownership` values, and `UPDATE_BRANCH_PREFIX` equals
      `project.BRANCH_PREFIX`.
- **Pins that change.** Each gains and loses nothing, and each changed assertion can still fail:
  - `src/hooks/tests/test_dispatcher.py`:
    - `test_framework_gates_are_discovered_in_order`: the literal order gains `framework-paths` (50);
    - `test_registration_matcher_is_the_union_of_the_gates_tools`: the exact framework set gains `Edit`, `MultiEdit`,
      `NotebookEdit`, `Write`, `fs_write` and `write`. Its project gate names `WebFetch`, which no framework gate
      names, in place of `Write` and `Edit`, and the union assertion names `WebFetch`. Not a weakening: the framework
      set now holds `Write` and `Edit`, so the old project gate could no longer show its join, while the exact set
      still asserts both.
  - `src/payload/test/test_framework_installer_planning.py::test_categories_match_clauses`: `CATEGORY_WORDS` gains
    `merge` after `remove`. Not a weakening: the exact-sequence assertion still fails on any other set or order.
  - `test/test_framework_install_layout.py::test_layout_matches_setup_prompts` gains two points: the Kiro agents row's
    class is `tolerant` and no other row gives one; the `structured` member names the three targets, each source a
    tracked file.
  - `test/test_kiro_hook_commands.py::test_every_descriptor_runs_pre_tool_use_for_fs_write` (new): every descriptor's
    `hooks.preToolUse` holds an entry with matcher `fs_write` and the builder's command, and every `execute_bash`
    entry stays.
  - `test/test_framework_install_texts.py`: `STEP_4_TABLE_ROWS` gains `merge`; new rows `STEP_5_MERGE_WRITTEN` and
    `STEP_5_CONFLICT_MERGED`; every other pinned phrase stays (D14).
  - `test/test_framework_entries.py` (new):
    - `test_settings_hooks_are_the_registration`: oracle `hooks.registration_block()`;
    - `test_dispatcher_recognition_is_the_hooks_one`: `structured.LAUNCHER` and `structured.DISPATCHER_PATHS` equal
      `hooks.LAUNCHER` and `hooks.DISPATCHER_PATHS`;
    - `test_settings_permissions_are_the_untailored_baseline`: each rule is in Part 5.1, and none is an MCP or `aws`
      rule;
    - `test_claude_md_sections_are_setup_sections`, `test_gitignore_lines_are_setup_lines`: each appears in Part 8.1
      and PART 3.
- **End-to-end.** D15. Run: `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`, CI's
  `installer-e2e` job on both runners. It needs git, no network and no credential.
- **AC-9.1.** The verifier runs `python scripts/memory_compile.py search update paths gate` and quotes the row.

## Correctness Properties

- **AC-1.1, AC-7.1.** Property-based (Hypothesis over locks whose `files` keys take a class from `CLASSES` other than
  `structured`, whose `framework_entries` keys are among D3's paths with the class `structured` or `project` and
  identities per format, with reasons for exactly the `project` paths, and overlays of the four kinds):
  `read_lock(render_lock(lock)) == lock`, and `classes` holds exactly one class per recorded path.
- **AC-1.5.** Property-based (Hypothesis over strings not in `CLASSES` and kinds not among the four): `read_lock`
  raises `InstallerError`, never `NoLockError` or `RefusedError`.
- **AC-4.1, AC-4.2.** Property-based, per format (Hypothesis over a target's entries, an `own` set, and a copy's
  entries, some of them drawn from the target's, equal or altered). If the copy holds a target identity otherwise than
  as one entry equal to the target's, the outcome is `changed since install`. Otherwise the union's identities are
  exactly `(copy − own) ∪ target`, each once; each entry whose identity the target carries equals the target's, and each
  other kept entry is byte-equal to the copy's.
- **AC-4.2.** Example: a missing copy unions to the target's entries; a copy equal to the union is unnamed.
- **AC-7.2.** Property-based (Hypothesis over content and `(text, replacement)` with `text` in the content):
  `overlaid` gives `apply_rewrite`'s result for that pair. Over content holding `{{name}}` and a value that holds no
  `{{name}}`: no `{{name}}` remains, and each was replaced by the value.
- **AC-8.5 (unreadable lock).** Property-based, in `test/test_gate_framework_paths_contract.py` (Hypothesis over the
  lock file's bytes): for any bytes the gate never raises, and for bytes that do not parse as a UTF-8 JSON object it
  allows.
- **AC-2.1, AC-2.2, AC-3.1, AC-3.4, AC-5.1, AC-5.2, AC-6.1, AC-6.2, AC-7.3, UB-3.** Exhaustive examples: the domain of
  `test_category_table_per_class` is finite, so every combination is a parametrized case.
- **Every other criterion.** Example and integration tests, as mapped below.

## Security Considerations

- **Input from the project.**
  - Lock records, overlays and structured copies are parsed as JSON or text, with decode and nesting errors caught.
    Every path passes `checked_path`. No record reaches a shell. An overlay is a literal byte replacement, never a
    pattern or code.
  - `own`'s reason is stored only through `json.dumps`.
- **Git.**
  - `merge-file` runs with the isolation prefix and `listing_env()`, on temporary files the engine names (absolute
    paths, never an option). It does no network access and reads no credential (UB-8).
  - The gate's one git call (reftable only) takes fixed arguments.
- **Permission entries.** `apply` removes a permission or `.gitignore` entry only when the lock records it as the
  framework's own and the release drops it (AC-4.1). Such a removal (a deny rule, `credentials/*`) shows in the update
  PR's diff. Project entries, the AWS rules among them, and every member of `permissions` that is not a list are never
  removed. A project's hook group is a project entry unless it launches the dispatcher (D4). A framework `allow` rule
  that a project deleted returns at every update (AC-4.1); a project narrows it with its own `deny` or `ask` rule,
  which the union keeps and which outranks the `allow` (`prompts/setup-claude.txt` Part 5.1: "deny always wins over
  allow"; https://code.claude.com/docs/en/permissions: "Rules are evaluated in order: deny, then ask, then allow"). A
  settings file named `changed since install` gets no framework entry from `apply`, a new `deny` rule included; the
  update run's merge brings it (D14), the route every `.claude/settings.json` takes before this change.
- **The gate** fails open on every read it cannot make. It guards against accidental edits, not against an adversary:
  shell writes are outside it (requirements Residuals). Anyone who can commit the lock can mark a file `project`, and
  that shows in the diff. An overlay's effect on a file first shows in the diff of the update that applies it; the
  change that records it shows only the overlay's text in the lock.

## Operability

- **Deployment.** The change ships with a release. The first update to that release runs the older installed engine,
  which writes no class (requirements Residuals). Structured unions act from the update after it, and the classes of
  locked files, merges included, from the one after that (UB-3). The gate reaches a project when its
  `hooks.py registration` is re-pasted (the update run's hooks step) and its Kiro descriptors are taken from the export.
  From then on every write tool call starts the hook dispatcher, in a project without a lock too (D13).
- **Rollback.** A merge-committed update is rolled back by reverting its merge, which restores the lock and the engine
  of the state before it; a squash-merged one by #171's `apply --release <previous> --rollback` (Residuals). An older
  engine reads the lock by member name, except a lock whose `left_to_merge` holds a structured path (D1). Its
  `verify --offline` names as drift each differing `merged`, `seeded` or `project` file that `left_to_merge` does not
  list.
- **Switching the gate off.** `"disabled_gates": ["framework-paths"]` in `hooks.config.json` (`hooks.disabled_gates`).
- **Recovery.** A malformed record exits 1 naming each problem, and is fixed by editing the lock. A `conflict` path is
  merged by the update run (D14). An overlay that stopped applying makes its path `changed since install` at every
  update until the overlay is corrected.
- **Logs.** The engine reports through `logging` (`cli.report`). The gate writes no log line of its own; its refusal
  text is the model's feedback. An overlay that no longer applies, and an unparsable settings copy, show in `plan` as
  `changed since install` with no reason.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | `release_lock`, `UpdatePlan.new_lock` | `…lock.py::test_lock_round_trips_class_records`; `…commands.py::test_install_records_a_class_per_file`, `::test_plan_acts_by_locked_class`; e2e |
| AC-1.2 | `ReleaseFile.file_class`, `new_lock` | `…commands.py::test_install_records_a_class_per_file`, `::test_plan_acts_by_locked_class`, `::test_apply_keeps_project_class_and_reason`; `…release.py::test_read_target_reads_structured_sources` |
| AC-1.3 | `make_plan`, `Lock.class_of` | `…planning.py::test_category_table_per_class`; `…commands.py::test_plan_acts_by_locked_class` |
| AC-1.4 | `layout.json` | `test/test_framework_install_layout.py::test_layout_matches_setup_prompts` |
| AC-1.5 | `_lock_problems`, `overlay_problems` | `…lock.py::test_read_lock_refuses_unknown_class_or_kind` |
| AC-2.1, AC-2.2 | `ManagedRule` | `…planning.py::test_category_table_per_class`; existing `test_apply_follows_plan`; e2e |
| AC-3.1 | `MergedRule`, `Category.MERGE` | `…planning.py::test_category_table_per_class`, `::test_merge_prints_after_remove_before_changed` |
| AC-3.2 | `ProjectGit.merge_file`, `ApplyCommand.merged_writes` | `…git.py::test_merge_file_clean_and_conflict`; `…commands.py::test_apply_merges_a_merged_file`; e2e |
| AC-3.3 | `ApplyCommand.run` | `…commands.py::test_apply_leaves_a_conflict`, `::test_apply_conflict_when_base_is_not_recorded` |
| AC-3.4 | `MergedRule` | `…planning.py::test_category_table_per_class` |
| AC-3.5 | `prompts/update.txt` | `test/test_framework_install_texts.py` rows `STEP_4_TABLE_ROWS`, `STEP_5_MERGE_WRITTEN`, `STEP_5_CONFLICT_MERGED` |
| AC-4.1 | `structured.union`, `read_target` | `…structured.py::test_union_holds_unowned_and_target_entries`, `::test_union_keeps_project_text_in_place`, `::test_project_hook_group_is_kept`; `…release.py::test_read_target_reads_structured_sources`; `…commands.py::test_apply_unions_structured_files`; `test/test_framework_entries.py::test_dispatcher_recognition_is_the_hooks_one`; e2e |
| AC-4.2 | `structured_outcomes`, `new_lock` | `…structured.py::test_missing_copy_holds_no_entry`, `::test_formatting_alone_is_no_change`, `::test_customised_framework_entry_is_left_to_merge`, `::test_unparsable_copy_raises_entries_error`; `…commands.py::test_apply_leaves_a_customised_structured_file` |
| AC-4.3 | `new_lock` | `…commands.py::test_apply_unions_structured_files`, `::test_apply_keeps_project_class_and_reason` |
| AC-5.1 | `SeededRule`, `install_writes` | `…commands.py::test_install_keeps_an_existing_seeded_file`, `::test_apply_skips_seeded_and_project_files`; e2e |
| AC-5.2 | `ProjectRule` | `…commands.py::test_apply_skips_seeded_and_project_files`; e2e |
| AC-5.3 | `OwnCommand` | `…commands.py::test_own_records_project_and_reason` |
| AC-5.4 | `OwnCommand.refusals` | `…commands.py::test_own_refusals` |
| AC-6.1, AC-6.2 | `TolerantRule`, D8 | `…commands.py::test_apply_restores_a_kiro_rewrite`, `::test_tolerant_without_matching_backup_is_managed`; e2e |
| AC-7.1 | `Overlay`, `read_lock` | `…lock.py::test_lock_round_trips_class_records` |
| AC-7.2 | `overlaid` | `…overlays.py::test_literal_replacement_is_apply_rewrite`, `::test_parameter_replaces_each_placeholder`, `::test_front_matter_line_is_added`, `::test_exclusion_removes_the_file`, `::test_overlays_apply_in_lock_order_after_rewrite`; `…commands.py::test_apply_applies_overlays` |
| AC-7.3 | `unapplied`, D5 precedence | `…overlays.py::test_overlay_that_does_not_apply`; `…commands.py::test_overlay_that_does_not_apply_leaves_the_path` |
| AC-8.1 | `TOOLS`, `tool_matcher`, descriptors | `test_dispatcher.py::test_registration_matcher_is_the_union_of_the_gates_tools`; `test/test_kiro_hook_commands.py::test_every_descriptor_runs_pre_tool_use_for_fs_write` |
| AC-8.2 | `containing_worktree`, `branch_of` | `test_gate_framework_paths.py::test_judges_by_the_containing_worktree`, `::test_reftable_head_is_asked_of_git` |
| AC-8.3 | `run`, `judged_decision` | `::test_refuses_a_managed_path_off_an_update_branch`, `::test_judged_decision_blocks`; e2e |
| AC-8.4 | `MESSAGE` | `::test_message_names_the_path_and_both_routes`; e2e |
| AC-8.5 | `run` | `::test_allows_every_other_call`; `test/test_gate_framework_paths_contract.py::test_unreadable_lock_is_allowed`, `::test_gate_names_the_lock_fields_the_engine_writes`; e2e |
| AC-9.1 | `docs/findings-ledger.md` | the row the verifier quotes from `memory_compile.py search update paths gate` |
| AC-10.1 to AC-10.5 | `test/e2e_installer/e2e_ownership_classes.py` | the `installer-e2e` job, both runners |
| UB-1 | `run` | `::test_allows_every_other_call` (update branch) |
| UB-2 | `ProjectRule`, `run` | `…commands.py::test_project_gates_and_hooks_config_survive`; `::test_allows_every_other_call` (project gate) |
| UB-3 | `Lock.class_of`, `make_plan` defaults | existing planning and commands tests; `…planning.py::test_category_table_per_class` |
| UB-4 | `release_lock` | `…commands.py::test_install_records_a_class_per_file`; `…lock.py::test_lock_without_class_records_renders_today` |
| UB-5 | — | existing `test/test_gate_toolchain_paths.py` |
| UB-6 | `check_offline`, `check_release` | `…commands.py::test_verify_skips_merged_structured_seeded_project`; existing `test_verify_offline_no_process_no_socket` |
| UB-7 | `TolerantRule`, update.txt | `…commands.py::test_tolerant_without_matching_backup_is_managed`; existing `STEP_5_VERBATIM_DESCRIPTORS` row |
| UB-8 | `merge_file` | `…commands.py::test_merge_git_calls_are_isolated`; existing `test_apply_commits_nothing` |
| UB-9 | `read_lock_listing` | existing `test_status_prints_tag_and_paths`, `test_status_reads_only_lock` |
| UB-10 | — | the pins of Testing Strategy "Pins that change"; CI `verify` job `tests` leg and `installer-e2e` job |

## Residuals

- #171 (branch `issue-171-rollback-hold-in-lock`) also changes `Lock`, `render_lock`, `read_lock`, `_lock_problems`,
  `UpdatePlan.new_lock`, `check_order` and `cli`, and also keeps `format` 1; the second to merge resolves the hunks.
  Its `apply --release <previous> --rollback` to a release without a `structured` member removes every entry the lock
  records as the framework's own (D4, AC-4.1), the `Read(./credentials/**)` deny rule, the `credentials/*` lines of
  `.gitignore` and the dispatcher hook groups among them; this is routed with #171.
- An older engine's `apply` drops the lock's new members: classes, reasons and overlays are lost until recorded again.
- Which shipped rows become `merged` or `seeded` is not decided here. Only the Kiro agents row gets a class (AC-1.4).
- The lock records entry identities, not entry text: a release's change to a framework section or hook group reaches
  a copy through the update run's merge, and an edited own entry that the release drops is removed (AC-4.1).
- `own` has no `--reason-file` twin (`clients/common/docs/wrapper-text.md`).

## User Prompts

2026-12-29, the operator, via `/auto-work`:

> Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
> `.claude/agents/issue-work-orchestrator.md` exactly.

The run selected issue #170. The issue's own prompt, quoted in its body:

> use the issue intake agent to file the issues that are open and not on the backlog
