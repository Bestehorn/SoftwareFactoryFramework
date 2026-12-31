# Design — Adopt an existing project into the installer's lock (issue #169)

## Overview

One verb, `adopt`, joins the engine of `src/payload/scripts/framework_installer/`. It reads the target release and
the project's files, classifies each path the target installs by content, and writes the lock; it changes no installed
file (AC-1). A file that equals an earlier framework version is recorded `merged` with that version as its base, in a
new optional lock member `bases` (DL-002). The first update reads the base wherever it reads the lock's release
content today (the merge base of `apply`, the release half of `verify`), and writes a lock without `bases` (AC-5).
Everything else `plan`, `apply`, `verify`, `status`, `own` and `rollback` do is unchanged (UB-1).

The decisions of `decisions/decision-log.md` bind this design: tier M; the base recorded per file in a new member of
format 1, the lock's `release_tag` the one target release; candidates by content among the cache's release tags and
a marker's commit; `adopt` after `migrate`, refusing beside an old settings file; the operator document under
`templates/docs/` with an exact layout row.

## Design

### Decisions

#### D1 — The verb and its refusals

`python scripts/framework_install.py adopt --release TAG [--source SOURCE]`. `AdoptCommand(NewLockCommand)` lives
in a new module `framework_installer/adoption.py`; `cli.build_parser` adds it with `_add_verb` and `_add_release` (the
options `install`, `plan` and `apply` share), and `cli.ENGINE_MODULES` lists the module. `refusals`,
`(RefusedError, ReleaseError, NoLockError)`, is `NewLockCommand`'s, so a refusal exits with the refused status. There
is no `--group` and no `--plan-only` (D8, D9).

`InstallCommand.refuse_lock`, `InstallCommand.checked_trees` and `InstallCommand.refusals` move unchanged to
`NewLockCommand(ReleaseCommand)`, new, the base of `InstallCommand` and `AdoptCommand`, as `UpdateCommand` is of
`PlanCommand` and `ApplyCommand`.

Order, every refusal before the first write and the first four before any git process:

1. `checked_tag`: a tag that is not a release tag is refused, naming it.
2. `refuse_lock`: an existing `config/framework-lock.json` is refused with `MESSAGE_LOCK_EXISTS` ("a project with a
   lock updates with plan and apply", UB-1).
3. `checked_trees`: a project with neither `.claude/` nor `.kiro/` is refused.
4. The old settings (DL-004): `config/framework.json` absent while `config/delivery.json` or `config/gitlab.json`
   exists is refused with `framework_settings.MESSAGE_MIGRATE_FIRST`. `framework_settings` gains
   `refuse_beside_old_files(*, root: Path) -> None`, the check `set_value` already makes (`_refuse_beside_old_files`
   of `_Files(root=root, project_file=None)`); step 4 calls it and raises its `SettingsError` again as
   `RefusedError(message=error.message)`.
5. `framework_source`: `--source`, else `update.source_url`; an empty source and one `url_refusals` refuses are
   refused, never named.
6. `checked_project_git`: a current directory that is not the top level is refused.
7. `checked_update_tree(project_git=..., release=TAG, texts=ADOPT_TREE_TEXTS)`: `project.BranchRule` accepts
   `framework-update-<TAG>` and `framework-update-<YYYYMMDD>[-N]`; any other branch and a detached HEAD are refused,
   then a non-empty `status --porcelain --untracked-files=normal`. `ADOPT_TREE_TEXTS` is a `TreeTexts` whose reasons
   name `adopt`.
8. `release_cache`: a tag the source lacks or its `main` does not contain is refused, naming the tag.
9. `release.read_layout`: a target without `layout.json` raises `ReleaseError` ("release {tag}: it holds no
   {LAYOUT_PATH}"), the refused status.
10. The markers (D3): a present marker whose first field names no candidate commit is refused, naming the marker's
    path and not the field.

PR A is a framework update of the project in every respect, so it takes the update branch (`prompts/update.txt`
step 3) and `apply`'s rule; the framework-paths gate already treats a `framework-update-*` branch as the place a
framework file may change.

Alternatives: `adopt` on any branch (refused: the lock lands without the update branch's review path, and a dirty
tree would mix project edits into PR A); a `--group` option like `install` (refused: D8 reads the groups the project
already holds).

#### D2 — The lock member `bases`

`lock.py` gains `FIELD_BASES = "bases"`, `FIELD_BASE_RELEASE = "release"`, `FIELD_BASE_MARKER = "marker"`, a frozen
dataclass `Base` (`release: str = ""`, `marker: str = ""`, exactly one not empty) and the field
`Lock.bases: Mapping[str, Base]`, empty by default, after `holds`. In the JSON:

```json
"bases": {
  "scripts/tool.py": {"release": "v2026.11.09"},
  ".claude/rules/house rules.md": {"marker": ".claude/FRAMEWORK_COMMIT"}
}
```

- A based path's `files` value is its source path in the base, not in the lock's release (D4), and its checksum line
  is the digest of the file at adoption, which is the digest of the unmodified base (#170 D1).
- `release` is a release tag; `marker` is the install path of a marker, and the base is that marker's `marker_commit`
  when the base is read (D3, D5). The lock holds no commit: `lock.py`'s docstring states the JSON "holds
  the tag and paths only, no URL, no commit and no digest (AC-2.4)", and #168's design gives the reason
  ("detect-secrets flags quoted hex in JSON").
- `_bases`, the reader `_lock_of` calls, refuses a member that is no object of paths to objects, as `_overlays`
  refuses a member that is no list of objects, and a base object that holds a member other than `release` or
  `marker` or a value that is no string. `_base_problems`, called from `_lock_problems` beside `_class_problems`,
  refuses: a `Base` with both or neither; a key that is no `files` key or whose class is not `merged`; a `release`
  that `framework_update_check.is_release_tag` refuses or that does not order before `release_tag` by `release_key`;
  a `marker` that is not one of `MARKER_PATHS` as a POSIX path. `read_lock` raises `InstallerError` listing each,
  like every other malformed record.
- `_lock_of` reads the member through `_bases` when present (absent is empty), so `read_lock` and `lock_from_bytes`
  give it. `render_lock` writes it only when not empty, sorted by path, so a lock without bases renders the bytes it
  renders today (UB-1). `LOCK_FORMAT` stays 1 (DL-002).
- `read_lock_listing` (`status`) does not read it.

Alternatives: the base as a lock-wide release (refused by DL-002); the marker's commit id in the member (refused: no
hex in the lock JSON); a release name derived from the marker's third field (refused: a marker without a tag still
reads by its first field, `prompts/update.txt` step 2).

#### D3 — The candidates

After `release_cache`, the cache holds every `v*` tag and `refs/remotes/framework/main`
(`git.FETCH_REFSPECS`). The candidates are revisions of that cache:

- **Release tags.** `CacheGit.release_tags(tag=...)`, new: `for-each-ref --merged=<tag_commit(TAG)>
  --format=%(objectname)%09%(refname) refs/tags/v*` in the cache, which lists only the tags whose commit the
  target's commit contains, its names given by `framework_update_check.release_tags(listing=...)`, each that orders
  before the target by `release_tag_key`. A tag on a side branch is no candidate.
- **The markers.** `commands.marker_commit(cache=..., root=..., marker=..., release=...)`, new, is the one reading
  of a marker's commit: the marker read with `commands.project_copy`, which `target_on_disk` judges, so a link is
  refused; its first field, which `MERGE_ID_RE.fullmatch` accepts; `<field>^{commit}` resolved in the cache by
  `IsolatedGit.resolve_commit`; `release`'s commit containing it (`IsolatedGit.is_ancestor`). It gives None when the
  marker is absent, its first field does not match, its commit does not resolve or `release` does not contain it; a
  link raises `project_copy`'s `RefusedError`. Of the markers of the present trees (`commands.marker_paths`), one that
  exists and whose `marker_commit` against the target is None is D1 step 10's `RefusedError`; the operator corrects
  or removes it, and the adoption then runs as without a marker (AC-2). `with_bases` treats such a base as
  unreadable (D5).

Reading: one `ls-tree` per candidate. `CacheGit.list_revision(revision=...)`, new, lists any revision;
`CacheGit.list_tree(tag=...)` becomes `list_revision` of `refs/tags/<tag>`, its result unchanged. `TreeEntry` gains
`object_id`: `TREE_RECORD_RE` matches the object id and gains a group that keeps it. The file entries
(`release.FILE_MODES`) of every candidate whose paths `paths.checked_path` accepts are read by object id, each
distinct id once, in one `cat-file --batch` (`IsolatedGit.read_objects(names=...)`). `adoption.CandidateIndex` keeps
each candidate's blobs by source path and, for no rewrite and for each rewrite the target's rows name
(`Layout.rewrites`), the digest of `apply_rewrite` of each blob read with CR LF as LF, mapped to the candidates and
source paths that hold it.

Alternatives: comparing only the blob at the target row's source path (refused: a moved source path would make every
file of an older layout `project`); computing git object ids of the project's files (refused: a rewritten file has no
blob in any candidate, and the object format is the source's).

#### D4 — The classification

`adopt` reads the target with `release.read_target` for the present trees and the chosen groups (D8). For each target
`ReleaseFile` `F` at install path `P`, the first rule that applies decides; `Project.state_of` and `checksums.digest`
judge the project's file as `plan` does:

| Rule | Recorded class | `files[P]` | Checksum line | Printed |
|---|---|---|---|---|
| no file at `P` | not recorded | — | — | `absent` |
| `F.file_class` is `seeded` | `seeded` | `F.source_path` | `F`'s digest | `seeded` |
| `F.file_class` is `tolerant` | `tolerant`; in `left_to_merge` when the file differs | `F.source_path` | `F`'s digest | `tolerant` |
| the file's digest is `F`'s | `F.file_class` | `F.source_path` | `F`'s digest | the class |
| the digest is in the index under `F`'s rewrite | `merged`, with a base | the base's source path | the file's digest | `merged` and the base |
| otherwise | `project`, reason `ADOPT_REASON` | `F.source_path` | `F`'s digest | `project` |

- **The base** is the newest matching release tag by `release_tag_key`; with no matching tag, the first matching
  marker in `MARKER_PATHS` order. Within it the source path is `F.source_path` when it holds the content, else the
  first matching path in sorted order. Any match gives the same base content, since the content is the file's; the
  choice prefers a pointer that does not depend on a project file.
- **Seeded and tolerant** follow `install`: a seeded file at its path is kept and recorded at the target's digest
  (`commands.kept_seeded`); a tolerant file is a Kiro descriptor the update run takes verbatim, so a differing
  one is left to the update run's merge (#170 UB-7) and `verify --offline` names it `left to merge`, which is no
  drift.
- **Project** paths take the target's digest, as `UpdatePlan.new_lock` records a `project` path; `ADOPT_REASON` is a
  constant ("differed from every framework version at adoption").
- **Not recorded:** an absent path, which the first update plans `add` (`planning.added_category`), so it is written
  as `install` would have written it; the structured paths (`layout.STRUCTURED_TARGETS`), which the first `apply`
  judges by the target's `structured` member and records (#170 D4 "Paths judged"); files no layout row maps, which
  the update run's inventory keeps judging (`prompts/update.txt` step 4).
- The lock's `release_tag` is the target, its groups the chosen groups, and it holds no hold, no overlay and no
  `framework_entries`.

Alternatives: a locally edited file recorded `merged` against its closest version (refused: AC-1 makes it `project`);
the marker preferred over a matching tag (refused: a tag base survives the first update's rewrite of the marker).

#### D5 — Reading a base

`release.ReleaseFile` gains `rewrite: Tuple[Tuple[str, str], ...] = ()`, the pairs `release_file` applied.
`commands.with_bases(cache=..., lock=..., files=..., root=...)`, new, beside `merge_bases`, gives `files` with each
based path's file replaced: the revision is `tag_commit(base.release)` or `marker_commit` of the marker at
`base.marker` against the lock's release (D3); the object `<revision>:<files[P]>` of every based path is read in one
`cat-file --batch`; the content is `apply_rewrite` of the blob, read with CR LF as LF, with `F.rewrite`; the result
is `F` with that content and `source_path` `files[P]`. A base that cannot be read (a `marker_commit` of None, no such
blob) leaves no file at `P`.

- `commands.merge_bases` applies `with_bases` to `read_target`'s files before `overlaid`. An unreadable base is no
  base, which `merged_content` makes a conflict; a base whose digest is not the recorded one is a conflict already
  (#170 D6 "The base").
- `VerifyCommand.release_report` applies `with_bases` the same way before `overlaid`; `verifying.check_release` is
  unchanged, so an unreadable base is `release differs`.
- `verifying.check_offline` is unchanged: a based path is `merged`, which it skips.
- `plan` reads no base: `MergedRule` names an unchanged file `replace` and an edited one `merge`; only `apply`'s merge
  reads the base.

Alternatives: the rewrite looked up again from the layout (refused: an install path does not name its row);
re-reading the base's own `layout.json` (refused: releases before the engine ship none).

#### D6 — After the first apply (AC-5)

`UpdatePlan.new_lock` builds its lock from `release_lock` and sets `classes`, `reasons`, `overlays` and
`framework_entries`; `bases` stays empty, so the lock of the first `apply` holds none, and every based path is
recorded at the target's digest and class. That `apply` writes an unchanged adopted file (`replace`), merges an
edited one against its base (`merge`, else `conflict`), writes each absent one (`add`), and leaves `project` paths
alone. `RollbackCommand` writes `M^1`'s lock with `dataclasses.replace` (`held_lock`), so rolling back a first update
at a later release restores the adopted lock with its `bases`; one at the adopted release is refused (D12 item 6).
`OwnCommand` drops `PATH`'s base when it records `PATH` `project`, since D2 allows a base on a `merged` path only.

#### D7 — The update settings (AC-3)

After the classification and before the lock, `adopt` reads `framework_settings.read_settings(root=...,
namespaces=(NAMESPACE_UPDATE,))`; a key whose `Settings.origin` is `ORIGIN_DEFAULT` is unset.

- `update.source_url` unset, which means `--source` was given (D1 step 5): a `--source` that is an existing directory
  is recorded by `framework_update_check.record_source(root=..., framework=...)` — `git -C <dir> remote get-url
  origin` in `isolated_git_env()`, the user information removed, the URL never printed or logged — which prints
  `SOURCE_RECORDED_LINE`; any other `--source` is a URL `url_refusals` accepted, written with
  `framework_settings.set_value(key=KEY_UPDATE_SOURCE_URL, ...)`, and `adopt` prints `SOURCE_RECORDED_LINE`.
- `update.mode` unset: `set_value(key=KEY_UPDATE_MODE, text=UPDATE_MODE_ASK)`, and `adopt` prints
  `MODE_RECORDED_LINE` (`update.mode recorded`).
- A set value is kept, and nothing is printed for it.
- Write order: the source first (its git call fails before any write), then the mode, then the lock files, the
  checksum file first and the lock JSON last.
- Errors: `adopt` raises each `UpdateCheckError` and `framework_settings.SettingsError` of `read_settings`,
  `record_source` and `set_value` again as `InstallerError(message=error.message, details=error.details)`, as
  `ReleaseCommand.recorded_source` does, which gives the error status. A failure after the first write is a
  `WriteError` whose details name each file written, `config/framework.json` among them, since `set_value` writes it
  outside `FileWriter`.

Alternatives: leaving `update.source_url` to `prompts/update.txt` step 7's `record-source` (refused: AC-3 makes it
`adopt`'s); `adopt` reading the origin URL through its own git call (refused: `record_source` is the one reviewed
path that keeps a credential out of output).

#### D8 — Trees and groups (AC-4)

The trees are `checked_trees`'s present trees: Claude-only, dual or Kiro-only, each read with its rows and the Kiro
rewrite where its rows name it. The groups are read from the project: `adopt` lists the target tree once and, for each
group `layout.json` names, maps the group's rows over it with `release.mapped_blobs`; a group is chosen when the
project holds a file at one of those install paths. The lock records the chosen groups, which every later update
reads.

Alternatives: `--group` as `install` takes it (refused: a group the project holds would be missed or a group it does
not hold would be reported `absent` throughout).

#### D9 — The output

After the lock JSON is written, `adopt` prints one line per target path, sorted by path: the word (`managed`,
`merged`, `seeded`, `tolerant`, `project` or `absent`, the recorded class or the absence), a TAB and the path; a
`merged` line with a base adds a TAB and the base's release tag or marker path (AC-2); a `tolerant` line in
`left_to_merge` adds a TAB and `left to merge`. Then each proposed overlay (D10): `overlay`, a TAB, the path, a TAB
and the overlay as `json.dumps(sort_keys=True, separators=(",", ":"))` of its lock object, sorted by path and then by
that text. The settings lines of D7 print as each is written, before these. `adopt` prints no URL and no commit read
from the framework source, the cache or the project's git. An overlay line quotes project file text, and
`json.dumps` escapes its control characters.

#### D10 — Proposed overlays (AC-4)

`adoption.proposed_overlays`, a pure function, takes each `project` path's file, read with CR LF as LF, its reference
and the target's content, and gives `overlays.Overlay` items of the kind `replace`:

1. **Reference.** Among the target's content and each candidate's blob at `F.source_path` with `F.rewrite` applied,
   the one with the highest `difflib.SequenceMatcher(autojunk=False)` ratio over lines, the newest on a tie.
2. **Differences.** Each `replace` opcode of the reference's lines against the file's lines whose two sides have
   equal line counts gives one pair per line: the two lines without their common prefix and suffix, each boundary
   moved outward to whitespace or the line's edge. A pair whose reference side is empty is dropped.
3. **Recurring.** A `(text, replacement)` pair recurs when two or more `project` paths hold it.
4. **Proposed.** For each path that holds a recurring pair and whose target content holds `text`, so that `overlaid`
   applies it, one `Overlay(path=..., kind=KIND_REPLACE, members={FIELD_TEXT: ..., FIELD_REPLACEMENT: ...})` that
   `overlay_problems` accepts.

`adopt` records no overlay: AC-1 decides the class of each file, and in #170 no verb writes an overlay (`lock.py`
"Recording an overlay").

Alternatives: proposing `front-matter` and `parameter` items (refused: a front-matter difference is a line-count
change, and a parameter needs a placeholder in the release); writing proposals into the lock (refused: a recorded
overlay on a `project` path never applies, and on a managed path it changes the next update).

#### D11 — Markers

`adopt` writes no marker and changes none. A marker is an installed file `install` writes, so AC-1 forbids it; the
update check and `prompts/update.txt` step 2 read the marker as the release the files hold, and after adoption they
still hold their older content, so a marker naming the target would report the project current; and a marker base
(D2) reads the marker until the first update rewrites it at step 7.

Alternative: writing the target's marker (refused for these three reasons).

#### D12 — The operator document

`templates/docs/framework-adoption.md`, installed as `docs/framework-adoption.md` by an exact row after the
`codebuild-ci-backup-mechanism.md` row of `layout.json`: `{"source": "templates/docs/framework-adoption.md",
"target": "docs/framework-adoption.md", "tree": "shared"}` (DL-005). The setup prompts' documentation `cp` blocks
(`prompts/setup-claude.txt` PART 9, `prompts/setup-kiro.txt` PART 12, each "DOCUMENTATION") gain `cp
templates/docs/framework-adoption.md docs/`, and `templates/docs/README.md`'s Contents gains its row. The document is
project-agnostic: placeholders (`<tag>`, `<framework>`, `<staging>`), no repository, stack or issue number. Outline:

1. **When.** A project with framework files and no `config/framework-lock.json`, adopted at a release that ships
   `layout.json`; one project at a time.
2. **Preconditions.** Step 0a: the operator moves the project's local fixes that belong in the framework there first.
   Old settings files are migrated on step 3's update branch, and the migration committed, before `adopt` runs
   (`python scripts/framework_settings.py migrate`, or
   `python <staging>/src/payload/scripts/framework_settings.py migrate` where the project holds none), the gitignored
   `config/gitlab.json` of the main checkout included, as `prompts/update.txt` step 5 copies it.
3. **PR A.** Pin and export the release as `prompts/update.txt` step 1 does; a worktree on
   `framework-update-<YYYYMMDD>`; `python <staging>/src/payload/scripts/framework_install.py adopt --release <tag>
   --source <framework>` from the worktree's root; read each line (D9); commit `config/framework-lock.json`,
   `config/framework-lock.sha256` and `config/framework.json`, and no gitignored file, open the PR, merge it when CI
   is green. To run `adopt` again before the commit, first discard what it wrote (the files its `WriteError` names,
   or the two lock files and the settings changes): a re-run beside them is refused.
4. **PR B.** The next update by `prompts/update.txt`, from the lock: `plan` and `apply` name each path, the marker is
   written at step 7.
5. **What PR B does.** An unchanged adopted file is replaced, an edited one merged against its base or left as a
   conflict, an absent one added; a `project` file is never touched.
6. **Undo.** Before PR B merged: revert PR A's merge, which removes the lock and the settings it recorded. After PR B
   merged, undo PR B first: where PR B's release orders after PR A's, with `rollback --merge <PR B's merge>`; where
   both are one release, the usual case under `prompts/update.txt`, `rollback` refuses the merge, so undo it with
   `git revert -m 1 <PR B's merge>` on a `framework-update-<YYYYMMDD>` branch. Then revert PR A's merge; where git
   reports a conflict on `config/framework-lock.json`, resolve it by deleting the file.

Alternatives: a section of `prompts/update.txt` (refused by DL-005: the document ships to every project).

#### D13 — The prompt lines

- `prompts/update.txt` step 4, after its lock sentences: a project with no lock whose pinned release ships
  `src/payload/scripts/framework_installer/layout.json` is adopted first, in a PR of its own, as the export's
  `templates/docs/framework-adoption.md` describes, and this update runs after that PR merged.
- `prompts/update.txt` step 4: where the project holds no `scripts/framework_install.py`, each `framework_install.py`
  command of steps 4 and 5 runs as `python <staging>/src/payload/scripts/framework_install.py` from the worktree's
  root. Without it the first update of a project installed before the engine could not run from its lock (AC-5).
- `prompts/setup-claude.txt` PART 9 and `prompts/setup-kiro.txt` PART 12, after the `cp` block: an existing install
  with no `config/framework-lock.json` takes its lock with `framework_install.py adopt`, as
  `docs/framework-adoption.md` describes.

No added line opens with digits and a period or with `#`, which `test/test_framework_install_texts.py`'s `ITEM_END_RE`
would read as the end of an item.

### Components

| Component | Change |
|---|---|
| `framework_installer/adoption.py` (new) | `AdoptCommand`, `ADOPT_TREE_TEXTS`, `ADOPT_REASON`, `MODE_RECORDED_LINE`, `CandidateIndex`, the classification, `proposed_overlays` |
| `framework_installer/cli.py` | `adopt`'s subparser; the module in `ENGINE_MODULES` |
| `framework_installer/commands.py` | `NewLockCommand`, holding `refusals`, `refuse_lock` and `checked_trees`; `marker_commit`; `with_bases`, applied by `merge_bases` and `VerifyCommand.release_report`; `OwnCommand` drops a base |
| `framework_installer/lock.py` | `FIELD_BASES`, `FIELD_BASE_RELEASE`, `FIELD_BASE_MARKER`, `Base`, `Lock.bases`, `_bases`, `_base_problems`, reading and rendering |
| `framework_installer/release.py` | `ReleaseFile.rewrite`, set by `release_file` |
| `framework_settings.py` | `refuse_beside_old_files`, public |
| `framework_installer/git.py` | `TreeEntry.object_id`; `CacheGit.release_tags`, `CacheGit.list_revision` |
| `framework_installer/layout.json` | the document's row |
| `templates/docs/framework-adoption.md` (new), `templates/docs/README.md` | the operator document and its row |
| `prompts/update.txt`, `prompts/setup-claude.txt`, `prompts/setup-kiro.txt` | D12's `cp` lines, D13's sentences |
| `docs/forLLMConsumption.md` | the verb in the engine's entry |

### Data flow

`adopt --release TAG --source SOURCE`:

1. D1 steps 1 to 9: refusals, the cache holding the target, the target's layout.
2. `list_tree(tag=TAG)` and `mapped_blobs` per group: the chosen groups (D8).
3. `read_target` for the present trees and the chosen groups: the target's files.
4. `release_tags`, `marker_commit` of each marker: the candidates (D3, D1 step 10).
5. One `ls-tree` per candidate, one `cat-file --batch` of the distinct blobs: the `CandidateIndex`.
6. The project's file at each target path: the classification (D4); `proposed_overlays` for the `project` paths
   (D10).
7. `target_on_disk` for every path `adopt` writes.
8. The settings writes (D7), then `render_lock`'s two files through `project.FileWriter`.
9. The output lines (D9). `adopt` commits nothing and moves no ref.

PR B, `plan` then `apply` at a later or equal tag: `read_lock` gives the `bases`; `plan` is unchanged; `apply` reads
the lock's release, `with_bases`, `overlaid`, merges each edited based path and writes the new lock without `bases`
(D5, D6). `verify` between PR A and PR B reads the bases the same way.

### Existing patterns followed

- A verb is a `Command` subclass with its `refusals` tuple and `run`, registered with `_add_verb` (`cli.py`).
- `install`'s order: refusals before any git process, `target_on_disk` before the first write, the lock JSON last.
- `apply`'s branch and clean-tree checks through `checked_update_tree` and a `TreeTexts` of the verb's own reasons.
- An optional lock member renders only when not empty and is judged in `_lock_problems` (`classes`,
  `held_releases`).
- One `cat-file --batch` per read (`read_contents`, `read_objects`); an isolated git (`IsolatedGit`).
- Settings written by `framework_settings.set_value`, the source URL by `framework_update_check.record_source`.
- An exact layout row for a shipped document (`codebuild-ci-backup-mechanism.md`).

## Testing Strategy

Every engine test runs offline through `src/payload/test/framework_installer_fixtures.py`: `make_framework` builds
local fixture releases on fixture tags (`v2000.*`) in a bare repository reached by a file URI, `make_project` the
project, `load_installer` the engine. New fixtures there, an adoption framework of its own tags:

- two older releases that ship no `layout.json`: the older holds `TOOL_SOURCE`'s content at a moved source path and
  the newer other content for that file; both hold one shared file's content and the Kiro guide's source;
- after them on `main`, an untagged commit that changes one file and leaves the shared file; the target release,
  whose rows give `seeded` and `tolerant` as `classed_layout()` does; a release after the target; and a side-branch
  tag that orders before the target;
- projects in each tree combination, with and without a marker naming the untagged commit, holding the moved file,
  the shared file and, under `.kiro/`, the guide at the older releases' content, and the file the untagged commit
  changed at that commit's content, each differing from the target's, one local edit of a managed file, the seeded
  and the tolerant file each differing from the target's, a file equal only to the side-branch tag and one equal only
  to the release after the target.

`…<module>.py` below is `src/payload/test/test_framework_installer_<module>.py`.

- **Lock** (`…lock.py`): a lock with `bases` of both kinds reads back as itself; `_bases` and `_base_problems`
  refuse each malformed form of D2; `test_lock_without_class_records_renders_today` and
  `test_lock_holds_no_url_or_hex` hold for a lock with `bases`, the first by rendering no `bases` member when empty.
- **Git and cache** (`…cache.py`, `…git.py`): `release_tags` lists the fixture tags that order before the given tag
  and that its commit contains: not the given tag, and no side-branch tag; `list_revision` lists a commit;
  `TreeEntry.object_id` equals `rev-parse <tag>:<path>`; `list_tree`'s results are unchanged.
- **Release** (`…release.py`): `ReleaseFile.rewrite` is the row's pairs.
- **Commands** (`…commands.py`): `with_bases` reads a tag base at a moved source path with the Kiro rewrite, a marker
  base, and leaves no file for an unreadable base; `marker_commit` gives None for each failure D3 names.
- **Adoption** (`…adoption.py`, new):
  - `test_adopt_records_each_class_and_changes_no_file` (AC-1): the snapshot after `adopt` equals the one before but
    for the two lock files and the settings file; each path's class, source, digest and printed word are D4's table;
    the differing seeded file is recorded `seeded` at the target's digest, the differing tolerant file `tolerant` and
    in `left_to_merge`.
  - `test_adopt_chooses_a_base_by_content` (AC-2): without a marker, the moved file's line names the older tag; a file
    equal only to the side-branch tag, or only to the release after the target, is recorded `project`;
    `test_adopt_takes_the_marker_commit_as_candidate` (AC-2): a file equal only to the untagged commit's names the
    marker; `test_adopt_prefers_the_newest_tag`: the shared file names the newer older tag, with and without the
    marker.
  - `test_adopt_refusals` (D1, UB-1): each refusal of D1 exits with the refused status and writes nothing, the
    existing lock among them.
  - `test_adopt_records_the_update_settings` (AC-3): each unset value is written to `config/framework.json`, its
    `Settings.origin` no longer `ORIGIN_DEFAULT`: `update.mode` `ask`, `update.source_url` the source; a set
    `update.mode` of `off`, and a set `update.source_url` with `--source` naming another source, each with the other
    unset, is kept, and no `SOURCE_RECORDED_LINE` is printed for it; a directory source
    records its `origin` URL without user information, and no output line holds it.
  - `test_adopt_in_each_tree_combination` (AC-4), parametrized: Claude-only, dual, Kiro-only; each exits 0 and records
    D4's table for its trees, the Kiro guide installed from an older release `merged` against that release's tag in
    the Kiro-only and the dual project.
  - `test_adopt_proposes_recurring_overlays` (AC-4): two `project` files with one shared replacement give its lines;
    a difference in one file gives none; the lock holds no overlay.
  - `test_first_update_after_adopt_runs_from_the_lock` (AC-5): `plan` names `replace` for an unchanged adopted file,
    `add` for an absent one and nothing for a `project` one; `apply` writes them and a lock without `bases`;
    `verify` is clean before and after.
  - `test_apply_merges_an_edited_adopted_file_against_its_base`, `test_verify_reads_the_bases`,
    `test_unreadable_base_is_a_conflict_and_release_differs`, `test_own_drops_the_base` (D5, D6).
- **Texts** (`test/test_framework_install_texts.py`): new rows pin D13's sentences in their steps and parts, and D12's
  `cp` lines.
- **Layout** (`test/test_framework_install_layout.py::test_layout_matches_setup_prompts`): `D6_SHARED` gains the
  document's tuple.
- **End-to-end** (E2E): `test/e2e_installer/e2e_adopt.py`, after `e2e_ownership_classes.py`'s pattern
  (`e2e.FrameworkBuilder`, `e2e.ProjectSequence`, `run_step`, `project_snapshot`): an older and a target fixture
  release on fixture tags of its own; a temporary project built from the older release's files with one local edit
  and a marker. It holds none of the engine rows' files (`scripts/framework_install.py`,
  `scripts/framework_installer/`), as no release before the engine ships them. `adopt` runs at the target release on
  `framework-update-<YYYYMMDD>` as D12 item 3 runs it: with this checkout's entry script (the export's), from the
  worktree's root; its result is committed and merged. Then `plan` and `apply` run at the same release, as D13 runs
  PR B, on `framework-update-<tag>` with the same entry script; then `verify --offline` runs with the engine `apply`
  installed. The oracles are the module's literals, as in `e2e_ownership_classes.py`: each step exits 0; `adopt`
  changes no path but the two lock files and `config/framework.json`, and its lock records the edited file `project`
  and a file the target release changed `merged` with the older tag as its base; `plan` names that file `replace` and
  not the edited one; after `apply` that file holds the target release's bytes, the edited file its own, and the lock
  holds no `bases`; `verify --offline` exits 0; and the `test_repositories_in_tmp_checkout_unchanged` row holds
  (UB-2). It runs in CI's existing `installer-e2e` job (`.github/workflows/ci.yml`, both runners), which runs
  `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` and collects `e2e_*.py`
  (`test/e2e_installer/pytest.ini`); the job's checkout fetches no tags, so only fixture tags exist. It needs git, no
  network and no credential (UB-2).

## Correctness Properties

- **AC-1, UB-1.** Property-based (Hypothesis over locks whose `merged` paths carry bases of either kind, releases
  ordering before the lock's): `read_lock(render_lock(lock)) == lock`; a lock without `bases` renders no `bases`
  member.
- **AC-4.** Property-based (Hypothesis over sets of `project` files built from a reference with line replacements,
  and a target content drawn with or without each replaced line):
  every proposed overlay is a pair two or more paths hold, `overlay_problems` accepts it, and `overlaid` applies it to
  its path's target content.
- **AC-1, AC-2.** Exhaustive examples: the rules of D4's table are finite, so each rule, and each tie of D4 "The
  base", is a case.
- **Every other criterion.** Example and integration tests, as mapped below.

## Security Considerations

- **Credentials.** The origin URL is read only by `record_source`, which strips user information and prints no URL
  (D7); `--source` passes `url_refusals` before git sees it, and git messages are scrubbed of its forms
  (`FrameworkSource.scrubbed`). No output line holds a URL or a commit read from the framework source, the cache or
  the project's git; an overlay line quotes project file text, and `json.dumps` escapes its control characters.
- **Input from the project.** A marker's first field reaches git only after `MERGE_ID_RE.fullmatch` accepted it, as
  a `<hex>^{commit}` revision, never an option. Project files are compared as bytes, never run. Every install path
  `adopt` reads or writes, the markers included, passes `target_on_disk`; the settings file is read and written by
  `framework_settings`.
- **The lock** holds tags and paths only (D2), so detect-secrets has no hex to flag.
- **Proposals** are printed, never written; an overlay is a literal replacement (#170 D7).

## Operability

- **Deployment.** The verb ships in the first release after this change, which is the first that `adopt` can target.
  A project adopts with that release's engine from the export, then updates.
- **Rollback.** Before PR B, reverting PR A's merge removes the lock and the settings `adopt` wrote, and the project
  is as before. After PR B, follow D12 item 6's order.
- **Recovery.** A refusal names its reason and writes nothing; a malformed `bases` record exits with the error status
  naming each problem; an unreadable base makes its path a conflict for the update run's merge.
- **Logs.** The engine reports through `logging` (`cli.report`).

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1 | D4, `Lock.bases`, `render_lock` | `…adoption.py::test_adopt_records_each_class_and_changes_no_file`; lock tests; e2e |
| AC-2 | `CandidateIndex`, `marker_commit`, D3, D9 | `…adoption.py::test_adopt_chooses_a_base_by_content`, `::test_adopt_takes_the_marker_commit_as_candidate`, `::test_adopt_prefers_the_newest_tag` |
| AC-3 | D7 | `…adoption.py::test_adopt_records_the_update_settings` |
| AC-4 | D8, `proposed_overlays` | `…adoption.py::test_adopt_in_each_tree_combination`, `::test_adopt_proposes_recurring_overlays` |
| AC-5 | `with_bases`, `merge_bases`, `new_lock`, D13 | `…adoption.py::test_first_update_after_adopt_runs_from_the_lock`, `::test_apply_merges_an_edited_adopted_file_against_its_base`; texts rows; e2e |
| UB-1 | `refuse_lock`, `_lock_problems`, `render_lock` | `…adoption.py::test_adopt_refusals`; lock tests; the existing engine suites unchanged |
| UB-2 | fixtures | every test above runs on local fixture repositories; the `installer-e2e` job |

## Residuals

The residuals of `requirements.md` stand. Recording a proposed overlay needs a verb that writes one, which #170 does
not ship; the operator document reports proposals only. No test runs the rollback of a first update from an adopted
lock or the revert of PR A after it; the undo is not an acceptance criterion: a findings-ledger row.

## User Prompts

2026-12-30, the operator, via `/auto-work`:

> /auto-work

The run selected issue #169. The issue's own prompt, quoted in its body (filed at the operator's request on
2026-12-27):

> use the issue intake agent to file the issues that are open and not on the backlog
