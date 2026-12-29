# Requirements — ownership classes, three-way merge and the framework paths gate (issue #170)

## Overview

Today `apply` (#168) writes only the paths its plan names `replace` or `add`, and leaves every locked file that changed
since install to the update run's prose merge (`prompts/update.txt` `## Task` step 5; #168 UB-3, "The engine merges
nothing"). No shipped gate keeps issue work out of framework files.

This change records a class for each framework file in the installer lock, and makes `plan` and `apply` act per class:
replace, three-way merge, per-entry union, seed, or skip. It records overlays as data and adds the verb `own`. It also
ships a paths gate for Claude Code and Kiro, which judges a write by the lock of the worktree that holds the target.
For merged and structured files, this change supersedes #168 UB-3.

Out of scope: the engine and the lock themselves (#168); adopting an existing project (#169); the November report's
capability check (`docs/reports/framework-self-update-2026-11-29.md` §6); converting the Kiro agents to V3 (#131).

## Glossary

- **Lock**, **framework file**, **differs**, **clean**, **update worktree**, the plan categories `replace`, `add`,
  `remove` and `changed since install`, and the success, refused, error and no-lock statuses: as
  `.claude/specs/issue-168-installer-engine/requirements.md` defines them, with the amendments below.
- **Installed content** (amended): the release file's content, with its layout row's rewrite applied and then the
  file's recorded overlays (Requirement 7).
- **Unchanged since install**: the file is present and does not differ.
- **Class**: the one value the lock records for a framework file: `managed`, `merged`, `structured`, `seeded`,
  `project` or `tolerant`. The same six classes serve the files of both client trees and the shared files.
- **Structured file**: `.claude/settings.json`, `CLAUDE.md` or `.gitignore`. The framework owns entries of such a file,
  not the whole file: the hook and permission entries of `settings.json`, and the framework's blocks of `CLAUDE.md`
  and `.gitignore`.
- **Framework entries**: the entries of a structured file that a release carries. #168 D6 keeps these files out of
  the layout; the design names where a release carries them.
- **Framework's own entries**: the entries of a structured file that the lock records as the framework's.
- **Overlay**: a project's recorded change to the installed content of one framework file. It is one of four kinds: a
  parameter, an added front-matter line, an exclusion, or a literal replacement.
- **Write tool**: a tool that writes a file. These are Claude Code's `Write`, `Edit`, `MultiEdit` and `NotebookEdit`
  (the tools `gate_toolchain_paths.TOOLS` judges), and Kiro's `fs_write` and `write`
  (https://kiro.dev/docs/cli/v3/migration-guide/, "Accepted CLI 2.x names").
- **Containing worktree**: the working tree whose root is the nearest directory, at or above a target path, that
  holds a `.git` directory or a `.git` file.
- **Update branch**: a branch whose name starts with `framework-update-`.
- **Kiro backup**: beside a tolerant file `<path>`, the highest-numbered `<path>.bak.<n>` when one exists, else
  `<path>.bak`. When Kiro CLI rewrites a V2 agent descriptor in place, it copies the original there
  (https://kiro.dev/docs/cli/v3/upgrade-agent/: "Each original file is copied to `<filename>.json.bak` as a backup";
  "If a backup file already exists, numbered suffixes are used (.bak.1, .bak.2, etc.)").
- **The gate**: the pre-tool-use gate this change ships in `src/hooks/`.

## Requirement 1 — The lock records a class per framework file

**User story:** As the engine, I want each framework file's class in the lock, so that `plan`, `apply`, `verify` and
the gate act on each file by its class.

- AC-1.1 The lock that `install` and `apply` write SHALL record exactly one class for each framework file it records.
- AC-1.2 Each file's class SHALL be the class the release gives it: its layout row's class, `managed` when the row
  gives none, and `structured` for a structured file. A file that the replaced lock records as `project` SHALL stay
  `project`, with its reason, in the lock `apply` writes, when the target release installs it or it is a structured
  file.
- AC-1.3 `plan` and `apply` SHALL act on a locked file by the class its lock records. They SHALL act on a target path
  the lock does not record by the class the target release gives it.
- AC-1.4 The layout row of the Kiro agent descriptors (`clients/kiro/agents/` into `.kiro/agents/`) SHALL give the
  class `tolerant`.
- AC-1.5 IF a lock records a class that is none of the six, or an overlay that is none of the four kinds, THEN `plan`,
  `apply`, `verify` and `own` SHALL refuse the lock with the error status, as `lock.read_lock` refuses a malformed lock.

## Requirement 2 — Managed files

**User story:** As the update run, I want an untouched managed file replaced and a changed one left to me, so that an
update overwrites no project change to a framework file.

- AC-2.1 WHEN a managed file is not unchanged since install, `plan` SHALL name it `changed since install`, which is
  the conflict for the worker. `apply` SHALL leave the file byte-for-byte as it was, and SHALL record it as left to
  the update run's merge (#168 AC-5.2).
- AC-2.2 WHEN a managed file is unchanged since install, `plan` SHALL name it:
  - `replace` when the target release's installed content for it differs from its recorded digest;
  - `remove` when the target release does not install it;
  - nothing when the target's installed content matches the recorded digest.

  `apply` SHALL write each `replace` path with the target's installed content and delete each `remove` path.

## Requirement 3 — Merged files

**User story:** As the update run, I want the engine to three-way merge a customised merged file, so that both the
project's changes and the release's changes survive and only real conflicts reach me.

- AC-3.1 WHEN a merged file differs and the target release installs it, `plan` SHALL name it `merge` if the target's
  installed content differs from the recorded digest, and nothing if it matches. `plan` SHALL print the `merge` lines
  after the `remove` lines and before the `changed since install` lines.
- AC-3.2 WHEN `apply` updates a path that `plan` names `merge`, it SHALL three-way merge the path as
  `git merge-file <current> <base> <other>` merges (https://git-scm.com/docs/git-merge-file):
  - current: the project copy;
  - base: the installed content of the lock's release, which includes the file's recorded overlays;
  - other: the target release's installed content.

  When the merge has no conflict, `apply` SHALL write the result to the path.
- AC-3.3 IF the merge of AC-3.2 has a conflict, or the base does not match the path's recorded digest, THEN `apply`
  SHALL:
  - leave the path byte-for-byte as it was;
  - print `conflict`, a TAB and the path;
  - record the path as left to the update run's merge.
- AC-3.4 A merged file that is unchanged since install SHALL be planned and applied as AC-2.2 states. A merged file
  that is missing SHALL be planned and applied as AC-2.1 states, and so SHALL a merged file that differs when the
  target release does not install it.
- AC-3.5 WHERE the project has a lock, `prompts/update.txt` `## Task` step 5 SHALL direct the update run to merge each
  path `apply` prints as `conflict` in the way it merges a `changed since install` path. It SHALL direct the update
  run not to merge by hand any path that `apply` merged.

## Requirement 4 — Structured files

**User story:** As a project, I want an update to keep my settings entries and my blocks of `CLAUDE.md` and
`.gitignore`, so that the framework changes only the entries it owns.

- AC-4.1 WHEN `apply` updates a structured file that `plan` names `merge`, the file it writes SHALL hold these entries
  and no other:
  - every entry of the project copy that the lock does not record as the framework's own;
  - every framework entry of the target release.

  So `apply` SHALL remove an entry only when the lock records it as the framework's own and the target release does
  not carry it.
- AC-4.2 `plan` SHALL name a structured file `changed since install` when its project copy cannot be parsed, or holds,
  under the identity of a framework entry of the target release, anything other than that one entry (the design
  defines an entry's identity). `apply` SHALL leave such a file byte-for-byte as it was, and SHALL record it as left to
  the update run's merge. `plan` SHALL name any other structured file `merge` when the file that AC-4.1 gives differs
  from the project copy, and nothing when it does not. A missing structured file counts as a copy that holds no entry.
- AC-4.3 The lock that `apply` writes SHALL record, for each structured file whose class is `structured`, the target
  release's framework entries as the framework's own.

## Requirement 5 — Seeded and project files, and `own`

**User story:** As a project, I want a seeded file to become mine once it is written, and an owned file never touched,
so that no update overwrites my copy.

- AC-5.1 `install` and `apply` SHALL write a seeded file only when no file is at its path. `plan` SHALL name a seeded
  file `add` when no file is at its path, the target release installs it, and AC-7.3 does not apply. It SHALL name a
  present seeded file in no category, whatever the file's content and whatever the target release holds for it.
- AC-5.2 No verb SHALL write or delete a project file, and `plan` SHALL name no project file.
- AC-5.3 WHEN `own <path> --reason <text>` runs in a project whose lock records `<path>`, the engine SHALL record in the
  lock the class `project` and the reason `<text>` for `<path>`. It SHALL change no other file, and SHALL exit with the
  success status.
- AC-5.4 IF `own` finds any of these, THEN it SHALL refuse with the refused status and change no file:
  - no lock;
  - a `<path>` that the lock does not record;
  - an empty `<text>`.

## Requirement 6 — Tolerant files

**User story:** As a Kiro project, I want an update to undo Kiro's in-place rewrite of a V2 agent descriptor when the
rewrite is only Kiro's, so that the rewrite does not make every update a conflict.

- AC-6.1 WHEN a tolerant file differs and its Kiro backup matches the file's recorded digest (each CR LF read as LF),
  `plan` SHALL name the file `replace` when the target release installs it, and `remove` when the target does not.
  `apply` SHALL then write the target's installed content to the file or delete it, as it does for a managed file
  that is unchanged since install.
- AC-6.2 Any other tolerant file SHALL be planned and applied as a managed file (Requirement 2).

## Requirement 7 — Overlays

**User story:** As a project, I want a recurring customisation recorded as data and applied at every update, so that I
never edit a framework file by hand to keep it.

- AC-7.1 The lock SHALL record overlays as data. Each overlay SHALL name one install path and one of the four kinds,
  and SHALL hold the data its kind needs.
- AC-7.2 WHEN `plan`, `apply` or the release half of `verify` computes a file's installed content, it SHALL apply each
  overlay that the lock records for the file. It SHALL apply them in the lock's order, after the row's rewrite:
  - a literal replacement replaces each occurrence of its text with its replacement, as `layout.apply_rewrite` applies
    one pair;
  - an added front-matter line adds its line to the file's front matter;
  - a parameter replaces each placeholder of its name with its value;
  - an exclusion takes the file out of the files that the release installs in the project.
- AC-7.3 IF an overlay does not apply to the content of a path that is neither a project file nor a seeded file with
  a file at its path, THEN `plan` SHALL name the path `changed since install` and `apply` SHALL leave the path
  byte-for-byte as it was. An overlay does not apply when it is:
  - a literal replacement whose text the content does not hold;
  - a parameter whose placeholder the content does not hold;
  - a front-matter line for content that has no front matter.

## Requirement 8 — The framework paths gate

**User story:** As a project, I want the gate to refuse issue work at a managed framework file, so that a correction
goes through an overlay or `own`, and the next update does not silently overwrite it.

- AC-8.1 The framework SHALL ship the gate in `src/hooks/` as a pre-tool-use gate on the write tools. The PreToolUse
  matcher that `hooks.py registration` prints SHALL name the Claude Code write tools. Each
  `clients/kiro/agents/*.json` descriptor SHALL run its `preToolUse` hook for Kiro's write tools.
- AC-8.2 The gate SHALL judge a target path by its containing worktree:
  - the lock is that worktree's `config/framework-lock.json`;
  - the branch is the one that worktree's HEAD names;
  - the install path is the target relative to that worktree's root.

  The gate SHALL read a relative target against the project directory that `hooklib.Context.project_dir` gives.
- AC-8.3 (Depends on Q-001; written for its recommended answer.) WHEN a write tool targets an install path that the
  containing worktree's lock records with the class `managed`, or with no class, and that worktree is not on an update
  branch (a detached HEAD included), the gate SHALL refuse the call.
- AC-8.4 The gate's message for a call that AC-8.3 judges SHALL name the install path and the two routes:
  - an overlay for the file, recorded in the lock and applied by `apply` on an update branch;
  - `python scripts/framework_install.py own <path> --reason <text>`.
- AC-8.5 The gate SHALL allow every other write tool call. These include a call that:
  - targets a path in no worktree;
  - targets a path whose containing worktree holds no lock, or a lock the gate cannot read as JSON;
  - targets an install path the lock does not record, or records with another class;
  - targets a path whose containing worktree is on an update branch.

## Requirement 9 — The ledger row

**User story:** As a maintainer, I want the deferred gate's ledger row to point at this issue, so that the finding
reads as promoted.

- AC-9.1 `python scripts/memory_compile.py search update paths gate` SHALL find a row whose subject is
  `update paths gate` and whose status is `promoted #170`. The row SHALL be written in this change by
  `python scripts/memory_compile.py ledger add`.

## Requirement 10 — End-to-end check

**User story:** As a maintainer, I want CI to update a real temporary project that holds one file of each class, on
Ubuntu and Windows, so that every class rule and the gate are proven through the shipped scripts without a person.

- AC-10.1 A script `test/e2e_installer/e2e_*.py` SHALL create, inside a temporary directory:
  - a local bare framework repository whose `main` carries an older and a newer release. Their layout gives one file
    each of the classes `managed`, `merged`, `seeded` and `tolerant`, and they carry framework entries for one
    structured file;
  - a temporary project with an `origin` remote that any contact would fail on.
- AC-10.2 Before the update to the newer release, the script SHALL bring the project to a lock that records each of
  these classes, and whose framework's own entries for the structured file include one that the newer release drops.
  It SHALL then:
  - change the managed file;
  - change the merged file where the newer release does not change it;
  - add a project entry to the structured file;
  - change the seeded file;
  - run `own` for one more framework file, and change that file;
  - rewrite the tolerant file as Kiro CLI does, with its Kiro backup holding the locked content.
- AC-10.3 Through the project's installed `scripts/framework_install.py`, the script SHALL run `plan` and `apply` of the
  newer release in a clean worktree on `framework-update-<newer tag>`, and then `verify --offline`. It SHALL assert:
  - the managed file is named `changed since install` and left as it was (AC-2.1);
  - the merged file holds both its own change and the release's change (AC-3.2);
  - the structured file keeps the project entry and loses the dropped entry (AC-4.1);
  - the seeded file and the owned file are left as they were (AC-5.1, AC-5.2);
  - the tolerant file holds the newer release's content (AC-6.1);
  - `verify --offline` exits with the success status.
- AC-10.4 The script SHALL run the project's installed hook dispatcher with a `Write` payload twice: once targeting
  the managed file in a worktree on another branch, and once targeting it in the update worktree. It SHALL assert the
  refusal (AC-8.3) and the allowance (AC-8.5).
- AC-10.5 The `installer-e2e` job of `.github/workflows/ci.yml` SHALL run the script on its Ubuntu runner and on its
  Windows runner. The script SHALL need no human step, no credential and no network. It SHALL leave this repository's
  `.claude/`, `.kiro/` and `config/` unchanged (#168 AC-11.5).

## Unchanged behaviour

- UB-1 A write tool call whose containing worktree is on an update branch SHALL CONTINUE TO pass the gate.
- UB-2 A project's own gates (the `gate_<name>.py` files the release does not ship) and its `hooks.config.json` SHALL
  CONTINUE TO be left byte-for-byte as they were by `install`, `plan` and `apply`. The gate SHALL allow writes to them.
- UB-3 A file that the lock records with no class takes the class `managed`. Every file of a lock written before this
  change is such a file. So `plan` and `apply` SHALL CONTINUE TO treat such a file as #168 AC-4.5, AC-4.6 and AC-5.1
  treat a locked path. They SHALL CONTINUE TO name a target path that the lock does not record, and whose class is
  neither `seeded` nor `structured`, as #168 AC-4.5 names it. The lock that `apply` writes records the classes that
  AC-1.2 gives.
- UB-4 `install` into a project that holds no file at any path it writes SHALL CONTINUE TO write the paths, contents,
  markers and checksum file that #168 AC-1.1 to AC-1.3 name. Its lock JSON SHALL differ from today's only by the
  classes it records.
- UB-5 `.claude/hooks/gate_toolchain_paths.py` and `test/test_gate_toolchain_paths.py` SHALL CONTINUE TO stay as they
  are. That gate SHALL CONTINUE TO refuse as #168 UB-4 states (DL-001).
- UB-6 `verify` SHALL CONTINUE TO name paths as #168 AC-6.1 to AC-6.5 state, with two exceptions. `verify --offline`
  names no file of the classes `merged`, `structured`, `seeded` and `project`, so none of these files causes the drift
  status. The release half names no `project` file. `verify --offline` SHALL CONTINUE TO open no network connection,
  and to read only the lock and the project's files (#168 AC-6.2).
- UB-7 When AC-6.1 does not restore a Kiro agent descriptor, the descriptor SHALL CONTINUE TO be named
  `changed since install`. The update run SHALL CONTINUE TO take it verbatim from the export (`prompts/update.txt`
  `## Task` step 5). The engine merges no descriptor.
- UB-8 Every git process the engine starts, `git merge-file` among them, SHALL CONTINUE TO be an isolated git call
  (#168 AC-3.4). `apply` SHALL CONTINUE TO commit nothing, push nothing and never contact the project's remote (#168
  AC-5.4).
- UB-9 `status` SHALL CONTINUE TO print the lock's release tag and the lock's install paths, reading the lock alone
  (#168 AC-7.1, AC-7.2).
- UB-10 The suites `src/payload/test/test_framework_installer_*.py`, `src/hooks/tests/`, `test/e2e_installer/` and
  `test/test_gate_toolchain_paths.py` SHALL CONTINUE TO pass, with no assertion removed or relaxed:
  - an assertion on the lock's content gains the class records;
  - `test_framework_gates_are_discovered_in_order` and `test_registration_matcher_is_the_union_of_the_gates_tools` in
    `src/hooks/tests/test_dispatcher.py` gain the gate and its tools, and lose nothing;
  - `test_categories_match_clauses` in `src/payload/test/test_framework_installer_planning.py` gains `merge`, and loses
    nothing.

## Residuals

- The gate replaces `gate_toolchain_paths` here only once #169 adopts this repository, which has no
  `config/framework-lock.json`; until then the gate allows every write here (DL-001). Promoting this change here needs
  a `not_installed` entry `templates/framework-entries/*` in `config/toolchain.json` (`ManifestUnmappedSourceError`).
- The first update to a classed release runs the earlier engine, which writes no class: structured unions act from
  the update after it, and the classes of locked files from the one after that (UB-3).
- The gate judges write tools on `managed` files only, not a shell command; a hand edit of a `tolerant` file outside
  an update surfaces at the next update as `changed since install` (AC-6.2).
- Kiro CLI V3 names further write tools (`str_replace`, `fs_append`, `delete_file`; kiro.dev migration guide). The
  shipped descriptors stay V2 until #131.
- No verb records an overlay: a project records one in the lock by hand, in the record that the design defines.

## User Prompts

2026-12-29, the operator, via `/auto-work`:

> Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
> `.claude/agents/issue-work-orchestrator.md` exactly.

The run selected issue #170. The issue's own prompt, quoted in its body:

> use the issue intake agent to file the issues that are open and not on the backlog
