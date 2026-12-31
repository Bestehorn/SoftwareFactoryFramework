# Design — Adopt an existing project into the installer's lock (issue #169)

## Overview

One verb, `adopt`, joins the engine of `src/payload/scripts/framework_installer/`. It reads the target release and
the project's files, classifies each path the target installs by content, and writes the lock; it changes no installed
file (AC-1). A file that equals an earlier framework version is recorded `merged` with that version as its base, in a
new optional lock member `bases` (DL-002). The first update reads the base wherever it reads the lock's release
content today (the merge base of `apply`, the release half of `verify`), and writes a lock without `bases` (AC-5).
Everything else `plan`, `apply`, `verify`, `status`, `own` and `rollback` do is unchanged (UB-1).

The decisions DL-001 to DL-005 bind this design: tier M; the base recorded per file in a new member of format 1, the
lock's `release_tag` the one target release; candidates by content among the cache's release tags and a marker's
commit; `adopt` after `migrate`, refusing beside an old settings file; the operator document under `templates/docs/`
with an exact layout row.

## Design

### Decisions

#### D1 — The verb and its refusals

`python scripts/framework_install.py adopt --release TAG [--source SOURCE]`. `AdoptCommand(ReleaseCommand)` lives
in a new module `framework_installer/adoption.py`; `cli.build_parser` adds it with `_add_verb` and `_add_release` (the
options `install`, `plan` and `apply` share), and `cli.ENGINE_MODULES` lists the module. `refusals` is
`(RefusedError, ReleaseError, NoLockError)`, `InstallCommand`'s, so a refusal exits with the refused status. There is
no `--group` and no `--plan-only` (D8, D9).

`InstallCommand.refuse_lock` and `InstallCommand.checked_trees` move unchanged to `ReleaseCommand`, so `install` and
`adopt` share them.

Order, every refusal before the first write and the first four before any git process:

1. `checked_tag`: a tag that is not a release tag is refused, naming it.
2. `refuse_lock`: an existing `config/framework-lock.json` is refused with `MESSAGE_LOCK_EXISTS` ("a project with a
   lock updates with plan and apply", UB-1).
3. `checked_trees`: a project with neither `.claude/` nor `.kiro/` is refused.
4. The old settings (DL-004): `config/framework.json` absent while `config/delivery.json` or `config/gitlab.json`
   exists is refused with `framework_settings.MESSAGE_MIGRATE_FIRST`. The test is `_refuse_beside_old_files`'s, made
   with the public constants `framework_settings.PROJECT_RELATIVE`, `DELIVERY_RELATIVE` and `GITLAB_RELATIVE`;
   `framework_settings` is unchanged.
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
10. The markers (D3): a present marker whose first field names no candidate commit is refused, naming the marker.

PR A is a framework update of the project in every respect, so it takes the update branch (`prompts/update.txt`
step 3) and `apply`'s rule; the framework-paths gate already treats a `framework-update-*` branch as the place a
framework file may change.

Alternatives: `adopt` on any branch (refused: the lock lands without the update branch's review path, and a dirty
tree would mix project edits into PR A); a `--group` option like `install` (refused: D8 reads the groups the project
already holds).

#### D2 — The lock member `bases`

`lock.py` gains `FIELD_BASES = "bases"`, a frozen dataclass `Base` (`release: str = ""`, `marker: str = ""`, exactly
one not empty) and the field `Lock.bases: Mapping[str, Base]`, empty by default, after `holds`. In the JSON:

```json
"bases": {
  "scripts/tool.py": {"release": "v2026.11.09"},
  ".claude/rules/house rules.md": {"marker": ".claude/FRAMEWORK_COMMIT"}
}
```

- A based path's `files` value is its source path in the base, not in the lock's release (D4), and its checksum line
  is the digest of the file at adoption, which is the digest of the unmodified base (#170 D1).
- `release` is a release tag; `marker` is the install path of a marker, and the base is the commit that marker's
  first field names when the base is read (D5). The lock holds no commit: `lock.py`'s docstring states the JSON "holds
  the tag and paths only, no URL, no commit and no digest (AC-2.4)", and #168's design gives the reason
  ("detect-secrets flags quoted hex in JSON").
- `_base_problems`, called from `_lock_problems` beside `_class_problems`, refuses: a member that is no object; a
  value that is no object, or holds a member other than `release` or `marker`, both or neither, or a value that is no
  string; a key that is no `files` key or whose class is not `merged`; a `release` that
  `framework_update_check.is_release_tag` refuses or that does not order before `release_tag` by `release_key`; a
  `marker` that is not one of `MARKER_PATHS` as a POSIX path. `read_lock` raises `InstallerError` listing each, like
  every other malformed record.
- `_lock_of` reads the member when present (absent is empty), so `read_lock` and `lock_from_bytes` give it.
  `render_lock` writes it only when not empty, sorted by path, so a lock without bases renders the bytes it renders
  today (UB-1). `LOCK_FORMAT` stays 1 (DL-002).
- `read_lock_listing` (`status`) does not read it.

Alternatives: the base as a lock-wide release (refused by DL-002); the marker's commit id in the member (refused: no
hex in the lock JSON); a release name derived from the marker's third field (refused: a marker without a tag still
reads by its first field, `prompts/update.txt` step 2).

#### D3 — The candidates

After `release_cache`, the cache holds every `v*` tag and `refs/remotes/framework/main`
(`git.FETCH_REFSPECS`). The candidates are revisions of that cache:

- **Release tags.** `CacheGit.release_tags()`, new: `for-each-ref --format=%(refname:strip=2) refs/tags/v*` in the
  cache, each name `framework_update_check.release_tag_key` accepts, that orders before the target, and whose commit
  the target's commit contains (`IsolatedGit.is_ancestor` of the two `tag_commit` revisions). A tag on a side branch
  is no candidate.
- **The markers.** Each marker of the present trees (`commands.marker_paths`) that exists. Its first field must match
  `MERGE_ID_RE`; `required_commit` resolves `<field>^{commit}` in the cache, and the target's commit must contain
  it. A marker that fails any of these is refused, naming its path (D1 step 10); the operator corrects or removes it,
  and the adoption then runs as without a marker (AC-2).

Reading: one `ls-tree` per candidate. `CacheGit.list_revision(revision=...)`, new, lists any revision;
`CacheGit.list_tree(tag=...)` becomes `list_revision` of `refs/tags/<tag>`, its result unchanged. `TreeEntry` gains
`object_id`: `TREE_RECORD_RE` matches the object id and gains a group that keeps it. The file entries
(`release.FILE_MODES`) of every candidate are read by object id, each distinct id once, in one `cat-file --batch`
(`IsolatedGit.read_objects(names=...)`). `adoption.CandidateIndex` keeps each candidate's blobs by source path and, for
no rewrite and for each rewrite the target's rows name (`Layout.rewrites`), the digest of `apply_rewrite` of each blob
read with CR LF as LF, mapped to the candidates and source paths that hold it.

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
`release.with_bases(cache=..., lock=..., files=..., root=...)`, new, gives `files` with each based path's file
replaced: the revision is `tag_commit(base.release)` or the commit the marker at `base.marker` names (read from the
project, `MERGE_ID_RE`, resolved in the cache, contained in the lock release's commit); the object
`<revision>:<files[P]>` of every based path is read in one `cat-file --batch`; the content is `apply_rewrite` of the
blob, read with CR LF as LF, with `F.rewrite`; the result is `F` with that content and `source_path` `files[P]`. A
base that cannot be read (no marker, a marker naming no such commit, no such blob) leaves no file at `P`.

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
alone. `RollbackCommand` writes `M^1`'s lock with `dataclasses.replace` (`held_lock`), so reverting the first update
restores the adopted lock with its `bases`. `OwnCommand` drops `PATH`'s base when it records `PATH` `project`, since
D2 allows a base on a `merged` path only.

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
- Write order: the source first (its git call fails before any write; an `UpdateCheckError` is an `InstallerError`,
  the error status), then the mode, then the lock files, the checksum file first and the lock JSON last. A failure
  after the first write is a `WriteError` naming the files written, as `apply`'s.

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
that text. The settings lines of D7 print as each is written, before these. `adopt` prints no URL and no commit.

#### D10 — Proposed overlays (AC-4)

`adoption.proposed_overlays`, a pure function, takes each `project` path's file, its reference and the target's
content, and gives `overlays.Overlay` items of the kind `replace`:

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
"Recording an overlay"). The operator document tells how a proposal is recorded by hand.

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
templates/docs/framework-adoption.md docs/`, and `templates/docs/README.md`'s Contents gains its row. The document is project-agnostic: placeholders
(`<tag>`, `<framework>`, `<staging>`), no repository, stack or issue number. Outline:

1. **When.** A project with framework files and no `config/framework-lock.json`, adopted at a release that ships
   `layout.json`; one project at a time.
2. **Preconditions.** Step 0a: the operator moves the project's local fixes that belong in the framework there first.
   Old settings files are migrated first (`python scripts/framework_settings.py migrate`, or
   `python <staging>/src/payload/scripts/framework_settings.py migrate` where the project holds none), the gitignored
   `config/gitlab.json` of the main checkout included, as `prompts/update.txt` step 5 copies it.
3. **PR A.** Pin and export the release as `prompts/update.txt` step 1 does; a worktree on
   `framework-update-<YYYYMMDD>`; `python <staging>/src/payload/scripts/framework_install.py adopt --release <tag>
   --source <framework>` from the worktree's root; read each line (D9); record a proposed overlay, if wanted, by
   adding its object to the lock's `overlays` and removing the path's `classes` and `reasons` entries, so the next
   update applies it; commit the lock files and the settings files, open the PR, merge it when CI is green.
4. **PR B.** The next update by `prompts/update.txt`, from the lock: `plan` and `apply` name each path, the marker is
   written at step 7.
5. **What PR B does.** An unchanged adopted file is replaced, an edited one merged against its base or left as a
   conflict, an absent one added; a `project` file is never touched.
6. **Undo.** Revert PR A's merge, which removes the lock and the settings it recorded; PR B is rolled back as any
   update (#171).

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
| `framework_installer/commands.py` | `refuse_lock` and `checked_trees` move to `ReleaseCommand`; `merge_bases` and `VerifyCommand.release_report` apply `with_bases`; `OwnCommand` drops a base |
| `framework_installer/lock.py` | `FIELD_BASES`, `Base`, `Lock.bases`, `_base_problems`, reading and rendering |
| `framework_installer/release.py` | `ReleaseFile.rewrite`, set by `release_file`; `with_bases` |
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
4. `release_tags`, `is_ancestor`, the markers: the candidates (D3, D1 step 10).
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
project, `load_installer` the engine. New fixtures there: an adoption framework of its own tags, whose older release
holds `TOOL_SOURCE`'s content at a moved source path, whose newer release is the target, and whose `main` holds an
untagged commit between them; projects built from the older release's files, with one local edit, with and without a
marker, in each tree combination. `…<module>.py` below is `src/payload/test/test_framework_installer_<module>.py`.

- **Lock** (`…lock.py`): a lock with `bases` of both kinds reads back as
  itself; `_base_problems` refuses each malformed form of D2; `test_lock_without_class_records_renders_today` and
  `test_lock_holds_no_url_or_hex` hold for a lock with `bases`, the first by rendering no `bases` member when empty.
- **Git and cache** (`…cache.py`, `…git.py`): `release_tags` lists the fixture tags; `list_revision` lists a commit;
  `TreeEntry.object_id` equals `rev-parse <tag>:<path>`; `list_tree`'s results are unchanged.
- **Release** (`…release.py`): `ReleaseFile.rewrite` is the row's pairs; `with_bases` reads a tag base at a moved
  source path with the Kiro rewrite, a marker base, and leaves no file for an unreadable base.
- **Adoption** (`…adoption.py`, new):
  - `test_adopt_records_each_class_and_changes_no_file` (AC-1): the snapshot after `adopt` equals the one before but
    for the two lock files and the settings file; each path's class, source, digest and printed word are D4's table.
  - `test_adopt_chooses_a_base_by_content` (AC-2): without a marker, the moved file's line names the older tag;
    `test_adopt_takes_the_marker_commit_as_candidate` (AC-2): a file equal only to the untagged commit's names the
    marker; `test_adopt_prefers_the_newest_tag`.
  - `test_adopt_refusals` (D1, UB-1): each refusal of D1 exits with the refused status and writes nothing, the
    existing lock among them.
  - `test_adopt_records_the_update_settings` (AC-3): unset values become `ask` and the source; set values are kept;
    a directory source records its `origin` URL without user information, and no output line holds it.
  - `test_adopt_in_each_tree_combination` (AC-4), parametrized: Claude-only, dual, Kiro-only.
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
  (`e2e.FrameworkBuilder`, `e2e.ProjectSequence`, `run_step`, `project_snapshot`): fixture releases on fixture tags of
  its own; a temporary project built from the oldest release's files with one local edit and a marker; `adopt` at the
  middle release on `framework-update-<YYYYMMDD>`, committed and merged; then `plan` and `apply` at the newest release
  on `framework-update-<tag>`, `verify --offline` clean. It runs in CI's existing `installer-e2e` job
  (`.github/workflows/ci.yml`, both runners), which runs `python scripts/run_tests.py --workers 1 test/e2e_installer
  -o addopts=` and collects `e2e_*.py` (`test/e2e_installer/pytest.ini`); the job's checkout fetches no tags, so only
  fixture tags exist. It needs git, no network and no credential (UB-2).

## Correctness Properties

- **AC-1, UB-1.** Property-based (Hypothesis over locks whose `merged` paths carry bases of either kind, releases
  ordering before the lock's): `read_lock(render_lock(lock)) == lock`; a lock without `bases` renders no `bases`
  member.
- **AC-4.** Property-based (Hypothesis over sets of `project` files built from a reference with line replacements):
  every proposed overlay is a pair two or more paths hold, `overlay_problems` accepts it, and `overlaid` applies it to
  its path's target content.
- **AC-1, AC-2.** Exhaustive examples: the rules of D4's table are finite, so each rule, and each tie of D4 "The
  base", is a case.
- **Every other criterion.** Example and integration tests, as mapped below.

## Security Considerations

- **Credentials.** The origin URL is read only by `record_source`, which strips user information and prints no URL
  (D7); `--source` passes `url_refusals` before git sees it, and git messages are scrubbed of its forms
  (`FrameworkSource.scrubbed`). No output line holds a URL or a commit.
- **Input from the project.** A marker's first field reaches git only after `MERGE_ID_RE` matched it, as a
  `<hex>^{commit}` revision, never an option. Project files are compared as bytes, never run. Every path `adopt`
  writes passes `target_on_disk`.
- **The lock** holds tags and paths only (D2), so detect-secrets has no hex to flag.
- **Proposals** are printed, never written; an overlay is a literal replacement (#170 D7).

## Operability

- **Deployment.** The verb ships in the first release after this change, which is the first that `adopt` can target.
  A project adopts with that release's engine from the export, then updates.
- **Rollback.** Reverting PR A's merge removes the lock and the settings `adopt` wrote; the project is as before.
- **Recovery.** A refusal names its reason and writes nothing; a malformed `bases` record exits with the error status
  naming each problem; an unreadable base makes its path a conflict for the update run's merge.
- **Logs.** The engine reports through `logging` (`cli.report`).

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1 | D4, `Lock.bases`, `render_lock` | `…adoption.py::test_adopt_records_each_class_and_changes_no_file`; lock tests; e2e |
| AC-2 | `CandidateIndex`, D3, D9 | `…adoption.py::test_adopt_chooses_a_base_by_content`, `::test_adopt_takes_the_marker_commit_as_candidate`, `::test_adopt_prefers_the_newest_tag` |
| AC-3 | D7 | `…adoption.py::test_adopt_records_the_update_settings` |
| AC-4 | D8, `proposed_overlays` | `…adoption.py::test_adopt_in_each_tree_combination`, `::test_adopt_proposes_recurring_overlays`; e2e |
| AC-5 | `with_bases`, `merge_bases`, `new_lock`, D13 | `…adoption.py::test_first_update_after_adopt_runs_from_the_lock`, `::test_apply_merges_an_edited_adopted_file_against_its_base`; texts rows; e2e |
| UB-1 | `refuse_lock`, `_lock_problems`, `render_lock` | `…adoption.py::test_adopt_refusals`; lock tests; the existing engine suites unchanged |
| UB-2 | fixtures | every test above runs on local fixture repositories; the `installer-e2e` job |

## Residuals

The residuals of `requirements.md` stand; none adds to this design.

## User Prompts

2026-12-30, the operator, via `/auto-work`:

> /auto-work

The run selected issue #169. The issue's own prompt, quoted in its body (filed at the operator's request on
2026-12-27):

> use the issue intake agent to file the issues that are open and not on the backlog
