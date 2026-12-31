# Research — issue #169 adopt into the lock (codebase)

Worktree origin/main 283b33a. Every claim cites a path and a symbol. Written by the orchestrator from the
spec-researcher's report (the researcher is read-only).

## 1. The installer engine today

- **Verbs** (`src/payload/scripts/framework_installer/cli.py` `build_parser`, `commands.py` module docstring):
  `install`, `plan`, `apply`, `rollback --merge`, `verify [--offline]`, `status`, `own PATH --reason`.
  `install` refuses an existing lock (`InstallCommand.refuse_lock`), then writes the release files, the marker of
  each present tree and the lock files (`install_writes`). `plan`/`apply` need a lock (`UpdateCommand.update_plan`
  → `read_lock`); an equal tag is allowed (`check_order`). `apply` runs only on `framework-update-<tag>` or
  `framework-update-<YYYYMMDD>[-N]` (`project.BranchRule`), in a clean tree (`checked_update_tree`), and writes no
  marker.
- **Lock** (`lock.py` docstring, `Lock`, `render_lock`; `LOCK_FORMAT = 1`): `config/framework-lock.json` holds
  `format`, `release_tag` (ONE per project), `groups`, `files` (install path → source path), `left_to_merge`, and the
  optional `classes` (path → class), `reasons` (required for each `project` path — `_reason_problems`), `overlays`,
  `framework_entries` (structured paths only), `held_releases`. `config/framework-lock.sha256` has one
  `<hex>  <path>` line per `files` key (`checksums.render_checksums`); the digest is SHA-256 with CR LF read as LF
  (`checksums.digest`). No per-file release or base member. #170 design D1 ("The checksum file is unchanged"): a
  merged file's line is the digest of its unmodified base. A class may only name a `files` or `framework_entries`
  key (`_class_problems`), so a `project` file is a `files` key with a checksum line and a reason.
- **Classes** (`ownership.py` `CLASSES`): managed, merged, structured, seeded, project, tolerant. A layout row may
  give only `ROW_CLASSES` (managed, merged, seeded, tolerant); `project` comes only from `own`.
- **`apply` by class** (`planning.py` `RULES`, `make_plan`): managed `same` is replaced, a differing one becomes
  `changed since install`; a differing merged file is merged (`MergedRule`); project is never named.
- **Merge base** (`commands.py` `merge_bases`, `merged_content`): always `lock.release_tag`'s file with the
  overlays applied; a base whose digest is not the recorded one is a conflict.
- **Classes after an update** (`UpdatePlan.new_lock`): each path takes the target row's class, except recorded
  `project` paths — a `merged` class written by adopt lasts only until the first `apply`.
- **Verify** (`verifying.py`): `check_offline` skips merged, seeded and project paths; `check_release` (online)
  skips only `project` and names any digest that is not the lock release's `release differs`.
- **Bare cache** (`git.py` `CacheGit.ensure`, `ensure_release`): `<git common dir>/framework-cache/<16 hex of
  sha256(source)>.git`, `init --bare`, empty `hooks-off/`; fetches only when the tag is missing, refspecs
  `refs/tags/v*:refs/tags/v*` and `refs/heads/main:refs/remotes/framework/main` (`FETCH_REFSPECS`); refuses a tag
  `main` does not contain (`on_main`); reads with `cat-file --batch` (`read_blobs`) and `ls-tree -r -z --full-tree`
  (`list_tree`). Source: `--source`, else `update.source_url` (`ReleaseCommand.framework_source`). No tag-listing
  method.
- **`layout.json`** (`layout.py` `parse_layout`; `release.py` `read_layout`, `read_target`): read from the target
  tag, never the running engine. A release without it fails ("it holds no {LAYOUT_PATH}"); `read_target` refuses
  an exact `source` missing from the tag.
- **Sibling specs** (merged): #168 engine (PR #190, 19cf38d), #170 classes/merge/gate (PR #210 3347f2f, fix PR #211
  dc8e255), #171 rollback hold (PR #208, 8be0fa8). #168 Residuals: a project with a marker and no lock "is adoption
  (#169)"; `install` would overwrite such a project's files.
- **Release tags vs the engine**: none of `v2026.11.09` … `v2026.12.26` carries `layout.json` or contains 19cf38d
  (`git cat-file -e`, `git merge-base --is-ancestor`). Adopt cannot read any existing tag; the lock's tag must ship
  a layout.

## 2. `adopt`, PR A / PR B

- No `adopt` verb exists in `src/`, `prompts/`, `templates/`, `clients/` (unrelated: `reap_agent_temp.py`
  `Quarantine.adopt`, `fleet.py adopt N`).
- `docs/reports/framework-self-update-2026-11-29.md` §7: PR A "adopt" changes no installed content — equal to a
  release file → managed, equal to an earlier version → merged, any other → project, proposes overlays; PR B is the
  normal update. §8 phase 6: adopt, then one issue per project. §5.2's per-merged-file base checksums were not built
  (#170 D1).
- `docs/reports/framework-self-update-coordination-2026-12-20.md`: projects stay on their October installs; the
  Kiro-only folders are included; Kiro support is part of the first build.
- #170 hand-over item: retire `gate_toolchain_paths` once THIS repository is adopted.

## 3. Markers, `update.txt`, settings

- `framework_update_check.py`: `MARKER_PATHS` `.claude/FRAMEWORK_COMMIT`, `.kiro/FRAMEWORK_COMMIT`;
  `marker_text_tag` reads field three; `installed_tag` returns the greater tag or "".
  `framework_update_issue.trunk_installed_tag` reads the markers. Neither reads the lock's `release_tag`.
- Real installs: this repository `v2026.12.26`; the four projects' markers (November report §3) are October
  commits 5a18930, b5ccd93, 510b377 — before `v2026.11.09`. Kiro-only folders carry no marker.
- `prompts/update.txt`: step 2 reads the marker's SHA; step 5's Kiro steering merge base is "the framework revision
  the project last installed"; steps 4–5 use `plan`/`apply` only "On a project with a lock".
- `framework_settings.py`: `update.mode` (default `ask`), `update.source_url` (default ""). `set_value` refuses
  project keys while `config/framework.json` is absent beside `config/delivery.json`/`config/gitlab.json`
  (`_refuse_beside_old_files`, `MESSAGE_MIGRATE_FIRST`). `migrate` writes `config/framework.json`, never the lock.

## 4. The three open questions

- **(a) Base per file or per project**: one `release_tag`, one digest per file (`Lock`); `merge_bases` reads only
  `lock.release_tag`; `check_release` flags any other digest. A per-file base needs a new optional lock member and
  changes to `merge_bases`, `merged_content`, `check_release`; #170 D1 keeps format 1 and an older engine's `apply`
  drops unknown members (#170 Residuals). For the four projects the base would be a pre-tag commit; the cache
  fetches `main`, but `ensure_release` requires a tag.
- **(b) Before or after `migrate`**: after — `set_value` refuses project keys until `migrate` whenever an old file
  exists; until then `update.source_url` reads "" in legacy mode, so adopt needs `--source`. October installs lack
  `scripts/framework_settings.py` (absent in `v2026.11.26.1`, present in `v2026.12.26`).
- **(c) Where the operator document goes**: `docs/README.md` — `docs/` is never installed into a project;
  `templates/docs/README.md` — only project-agnostic documents, shipped through an exact `layout.json` row. The
  maintainer procedures (`docs/releasing.md`, `docs/framework-update-check.md`) stay in `docs/`. The Ask says the
  framework "also ships the document".

## 5. Releases and fixtures

- `RELEASE_TAG_RE` `v(\d{4})\.(\d{2})\.(\d{2})(?:\.(\d+))?`, `release_tag_key`, `release_tags`.
  `framework_update_issue` lists tags with `for-each-ref refs/tags` (`FOR_EACH_REF`).
- `src/payload/test/framework_installer_fixtures.py` `make_framework`: commits each `Release` with a fixture
  `layout.json`, annotated tags `v2000.01.0x`, `SIDE_TAG`, bare `framework.git`, `file:` URI; `CLASSED_RELEASE`,
  `MERGING_RELEASE`; `make_project(trees=...)`. Suites `src/payload/test/test_framework_installer_*.py`.
- E2E `test/e2e_installer/e2e_installer.py` builds the framework from `git ls-files` of `clients/ src/ templates/
  prompts/` with `FIXTURE_ROWS`; Claude-only, Kiro-only, dual; child processes, no network;
  `e2e_ownership_classes.py`; `pytest.ini` collects `e2e_*.py`. CI job `installer-e2e` (Ubuntu + Windows,
  `fail-fast: false`, `run_tests.py --workers 1 test/e2e_installer -o addopts=`), required by `report`; its
  `actions/checkout@v4` uses defaults (depth 1, no tags), so an "older release tag" in the E2E is a fixture tag.

## 6. Trees

- `project.Project.present_trees` (`layout.TREE_DIRS`); rows carry `tree` shared/claude/kiro (`_tree_problems`);
  `release.row_is_read`. The `kiro` rewrite maps `.claude/rules/`→`.kiro/steering/`, `.claude/hooks/`→
  `.kiro/hooks-bin/`, `.claude/`→`.kiro/`; `clients/kiro/agents/` is `tolerant`. Kiro steering and hook descriptors
  written by `setup-kiro.txt` PART 8/9 are not release files (#168 Residuals).

## Open points

- The lock's tag must ship `layout.json`; no real tag does yet — the first readable release is the first tag after
  283b33a.
- Adopt writes no marker (AC-1); the update check reads only markers.
- After PR A, `run_checks.py` `framework_verify_argv` fails a project with a lock but no
  `scripts/framework_install.py` (only where the current `run_checks.py` runs; `v2026.12.26`'s has no
  `framework-verify`).
- Once a lock exists, `src/hooks/gate_framework_paths.py` refuses edits of managed files off `framework-update-*`.
- AC-1's "any other file → project" covers only paths the layout maps (a class needs a `files` key).
- Not verified: whether `git merge-file` merges an identical change on both sides cleanly.
