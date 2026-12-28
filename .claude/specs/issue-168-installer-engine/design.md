# Design — installer engine (issue #168)

## Overview

The engine is a standard-library command, `src/payload/scripts/framework_install.py` (installed as
`scripts/framework_install.py`), backed by the package `src/payload/scripts/framework_installer/`. Its verbs are
`install`, `plan`, `apply`, `verify` and `status`. It reads a release only from a bare cache in the project's git common
directory. It takes the release's file set from a layout file that the release itself ships, and records the
installation in `config/framework-lock.json` with `config/framework-lock.sha256`. Project CI runs `verify --offline`
as the `framework-verify` check of the `lint` group of `scripts/run_checks.py`. `prompts/update.txt` and both
orchestrators' `## UPDATE` call `plan` and `apply` for a project with a lock. `test/e2e_installer/e2e_installer.py` runs
install and update through the command line in a new `installer-e2e` job of `.github/workflows/ci.yml`, on Ubuntu
and on Windows (paths and job name amended by DL-011).

## Design

### Decisions

- **D1 — The lock (Q1).** The lock is two new files: `config/framework-lock.json` (release tag, groups, install path →
  source path, paths left to the update run's merge) and `config/framework-lock.sha256` (the checksum file). The
  engine never reads or writes `config/toolchain.json`. Evidence:
  - This repository's `config/toolchain.json` is the promotion manifest. `scripts/toolchain_manifest.py` writes it,
    and `test/test_toolchain_integrity.py` and the project gate `gate_toolchain_paths` read it.
  - This repository has no lock, so after promotion `framework-verify` passes here with its note (D13). A shared file
    would make CI here verify a manifest that carries no digests.
  - UB-4 needs no change at all.
  - The November report §5.2 ("a new file in the four other projects") already gives every other project a new file.

  Deviation, flagged: §5.2 planned to extend `config/toolchain.json` in this repository.
- **D2 — Branches `apply` accepts (Q2).** `apply --release <tag>` accepts two branch forms:
  - `framework-update-<tag>`, with `<tag>` equal to `--release`;
  - the hand-run form `framework-update-<YYYYMMDD>` or `framework-update-<YYYYMMDD>-<N>`, where the date is a calendar
    date and `N` is an integer of 2 or more without a leading zero.

  Every other branch is refused: a detached HEAD, the default branch, another release's branch. Evidence:
  `prompts/update.txt` `## Task` step 3 names both forms; AC-9.1 directs every update run of a project with a lock,
  hand runs included, to `apply`; `gate_toolchain_paths._branch` already treats every `framework-update-*` branch as
  an update. The branch is read with `git symbolic-ref --quiet --short HEAD`.
- **D3 — No RELEASE file (Q3).** The engine writes no `RELEASE` file. The marker's third field already carries the
  tag (UB-2), and `framework_update_check.installed_tag` and `marker_text_tag` read it. Deviation, flagged: the
  November report §5.2 planned `<hooks folder>/RELEASE`.
- **D4 — Name and shape.** `framework_install.py` follows the shipped `framework_settings.py`,
  `framework_update_check.py` and `framework_update_issue.py` names, not `sff.py` (November report, Appendix A).
  - The entry script puts its own directory on `sys.path` as `framework_update_check.py` does, imports
    `framework_installer.cli` and exits with `main()`'s status.
  - Every module starts with `from __future__ import annotations`, uses only the standard library, absolute imports,
    named arguments and JSON field constants, and is mypy-clean under `test/test_mypy_baseline.py`.
  - `cli.main` imports every engine module before the first write, so `apply` can replace the engine's own files.
- **D5 — The layout ships in each release.** The release file set is data:
  `src/payload/scripts/framework_installer/layout.json`, read from the target release in the bare cache, never from
  the running engine. The reason is that the update run runs the project's installed, older engine against a newer
  release (`prompts/update.txt` steps 4 and 5, D14). The file holds `format` (an integer; the engine refuses a format
  it does not know), `rewrites` (named, ordered literal replacement lists) and `rows`. Each row has these fields:
  - `source`: a release path; a trailing `/` makes it a prefix that maps every blob under it, recursively;
  - `target`: the install path, which ends in `/` when `source` does;
  - `tree`: `shared`, `claude` or `kiro`;
  - optionally `group`, `exclude` (names relative to the prefix), `rewrite` (a key of `rewrites`) and `executable`
    (true).

  The layout is valid only when all of these hold:
  - `claude` targets lie under `.claude/` and `kiro` targets under `.kiro/`;
  - `shared` targets lie under neither;
  - no two rows map a blob to one install path;
  - every exact `source` exists in the release, and every prefix maps at least one blob.
- **D6 — Shipped layout content.**

  | tree | source → target | notes |
  |---|---|---|
  | claude | `clients/claude/{agents,commands,docs,rules}/` → `.claude/{same}/` | `scripts/toolchain_manifest.py` `LAYOUT` |
  | claude | `clients/common/docs/` → `.claude/docs/`; `clients/common/phases/` → `.claude/specs/_workflow/phases/` | `LAYOUT` |
  | claude | `src/hooks/` → `.claude/hooks/` | exclude `ruff.toml` (`config/toolchain.json` `not_installed`) |
  | kiro | `clients/kiro/agents/` → `.kiro/agents/`; `clients/kiro/prompts/` → `.kiro/prompts/` | setup-kiro 8A.1, 8A.5 |
  | kiro | `src/hooks/` → `.kiro/hooks-bin/` | exclude `ruff.toml`, `MIGRATION.md` (8A.2) |
  | kiro | `clients/common/phases/` → `.kiro/specs/_workflow/phases/`; `clients/common/docs/` → `.kiro/docs/` | rewrite `kiro` (8A.1) |
  | shared | `src/payload/scripts/{run_tests,suite_semaphore,run_checks,ci_outage_mode,framework_settings,framework_update_check,framework_update_issue,reap_agent_temp,memory_compile,framework_install}.py` → `scripts/` | setup Parts 2.2, 5.3, 5.4, 9 |
  | shared | `src/payload/scripts/framework_installer/` → `scripts/framework_installer/` | this change |
  | shared | `src/payload/test/{test_reap_agent_temp,test_instruction_corpus_budget}.py` → `test/` | Parts 5.4, 9 |
  | shared | `templates/githooks/` → `.githooks/` | `executable` (Part 2.2 item d) |
  | shared | `templates/setup-hooks.sh.template` → `scripts/setup-hooks.sh`; `templates/docs/codebuild-ci-backup-mechanism.md` → `docs/` | Parts 2.2, 9 |
  | shared, group `github` | `src/payload/scripts/github_wrapper.py`, `src/payload/scripts/github_api/` → `scripts/` | Part 5.3 |
  | shared, group `gitlab` | `src/payload/scripts/gitlab_wrapper.py`, `src/payload/scripts/gitlab_api/` → `scripts/` | Part 5.3 |
  | shared, group `steward` | `src/payload/scripts/merge_steward.py` → `scripts/`; `src/payload/test/{test_merge_steward,test_wrapper_delivery}.py` → `test/` | Part 7.1 |

  - The rewrite `kiro` is the ordered list (`.claude/rules/` → `.kiro/steering/`, `.claude/hooks/` →
    `.kiro/hooks-bin/`, `.claude/` → `.kiro/`). It is the `sed` program of setup-kiro `### 8A.1`, applied as
    successive `bytes.replace` calls over the whole content.
  - Groups are the project-dependent shared files. `install --group NAME` (repeatable) chooses them, the lock
    records them, and `plan`, `apply` and `verify` reuse them.
  - Excluded, because no row names them: agent-written or merged files, which stay with the setup prompts (R1 §1).
    These are `src/payload/src/aws_config.py` (Part 5.2 merges it), `templates/ci/*`, `templates/config/*`,
    `templates/pre-commit-config.yaml.template`, the READMEs, every other `src/payload/test/` file and `prompts/`.
    Also excluded: everything a prompt writes from its own text, such as `CLAUDE.md`, settings, CI, Kiro steering
    and `.kiro.hook` files (requirements, Residuals).
  - Files the prompts copy and then merge on update are framework files. Examples are the kernel rules,
    `.githooks/*`, `scripts/run_tests.py`, `scripts/reap_agent_temp.py` and a changed `gate_*.py`. An untouched copy
    is replaced, and a customised one is `changed since install` and left to the merge. Deviation, flagged: Part 2.2
    copies `.githooks/*` and `setup-hooks.sh` only when absent.
- **D7 — `kiro_hooks.py` in `.claude/hooks/`.** The `claude` row installs all of `src/hooks/` except `ruff.toml`,
  `kiro_hooks.py` included. Evidence: `src/hooks/tests/test_framework_follow_e2e.py`
  `test_kiro_host_follows_through_kiro_hooks` runs `kiro_hooks.py` from the installed hooks directory, and
  `config/toolchain.json` lists `.claude/hooks/kiro_hooks.py`. Deviation, flagged: the copy command in setup-claude
  Part 12.1 says "not kiro_hooks.py (Kiro only)" (Residuals).
- **D8 — Source, release and cache.**
  - **Source.** The source is `--source`, else the resolved `update.source_url` (`KEY_UPDATE_SOURCE_URL`) of
    `framework_settings.read_settings(root=..., namespaces=(NAMESPACE_UPDATE,))`. When both are empty, the engine
    refuses with "no framework source".
  - **Source refusals.** `framework_update_check.url_refusals` refuses the source. A source that names an existing
    directory is passed to git as `Path.resolve().as_uri()`. The engine never prints or logs the source.
  - **Cache.** Each framework source has its own cache, `<git common dir>/framework-cache/<key>.git`. `<key>` is the
    first 16 hexadecimal digits of the SHA-256 of the source as git is given it, so the release check never reads
    one source's tags for another (amended by DL-013). The cache is made with `git init --quiet --bare`, with an
    empty `hooks-off/` directory inside it. Worktrees share it.
  - **Fetch.** The engine fetches only when `rev-parse --verify --quiet refs/tags/<tag>^{commit}` fails in the cache.
    The refspecs are R2 §1's: `refs/tags/v*:refs/tags/v*` and `refs/heads/main:refs/remotes/framework/main`, with no
    `+`. The named tag comes in with the other release tags.
  - **Release check.** A tag is a release when `release_tag_key` accepts it (AC-4.1), the cache holds it after a
    fetch, and `merge-base --is-ancestor refs/tags/<tag>^{commit} refs/remotes/framework/main` exits 0 (AC-4.2).
    The engine defines exit 0 and 1 in `framework_installer.git`, with the values of
    `framework_update_issue.ANCESTOR_YES` / `ANCESTOR_NO`.
  - **Order.** Checks that start no git process run first: the tag's form (AC-4.1), the lock (AC-4.4, AC-1.5), the
    tag order (AC-4.3) and the present trees. The project-side git checks come next (top level, then D2's branch and
    clean tree), and the cache comes last.
- **D9 — Own git runner and batch parser.** `framework_installer.git` owns every git process. The reused parts are:
  - `framework_update_check`: `RELEASE_TAG_RE`, `release_tag_key`, `url_refusals`, `listing_env` (the child mapping)
    and `MARKER_PATHS`;
  - `framework_settings`: `write_atomically` (with `_replace`'s Windows retry), `read_settings` and
    `GIT_TIMEOUT_SECONDS`.

  The parts not reused, each for a reason:
  - `framework_update_issue.GitRunner` runs with `stdin=DEVNULL`, so it cannot feed `cat-file --batch`.
    `IsolatedGit` keeps its file-backed output streams.
  - `framework_settings._cat_file_batch` / `_next_answer` split the header on spaces (R2 §2). The engine has its own
    parser: answers matched by position, `name + b" missing"` read as absent, the header matched against
    `[0-9a-f]{40}([0-9a-f]{24})? (blob|tree|commit|tag) [0-9]+`, `size` bytes sliced, and a trailing LF required.
    `framework_settings.py` stays unchanged, because its callers refuse whitespace (`_ref_part`).
  - `framework_update_check.common_git_dir` runs `rev-parse --git-common-dir` without `-c credential.helper=`, which
    AC-3.4 forbids. The engine runs its own call and keeps that function's rule that a relative answer is relative to
    the root.
- **D10 — Exit statuses.** These are constants of `framework_installer.cli`: 0 success, 1 error, 2 usage (argparse),
  20 drift (November report §5.3), 21 no lock (`verify`, `status`), 22 refused (`install`, `plan`, `apply`, including
  their no-lock and bad-tag cases). Results go to stdout through `sys.stdout.write`. Reasons go through `logging`,
  which the entry script configures as the `__main__` block of `framework_update_check.py` does.
- **D11 — Digests and line endings.**
  - The digest is SHA-256 over the content with each CRLF read as LF (`checksums.normalised`, the reading of
    `test_toolchain_integrity.normalised`). The engine writes blob bytes, rewritten for a `rewrite` row.
  - A release blob that contains CR LF is refused, so an LF checkout's raw `sha256sum` matches every recorded digest
    (AC-2.3).
- **D12 — File modes.** After `write_atomically` (whose `mkstemp` file has mode 0600), the engine runs `os.chmod`:
  0o755 for an ls-tree mode `100755` or an `executable` row, and 0o644 otherwise. The index bit on a
  `core.filemode=false` clone stays with setup Part 2.2 item d (Residuals).
- **D13 — Project CI (Requirement 8).** `src/payload/scripts/run_checks.py` gains the entry
  `("lint", "framework-verify", framework_verify_argv)`. The factory behaves the way `hook_suite_argv` and
  `e2e_argv` do:
  - with no `config/framework-lock.json`: a `-c` argv that prints a note and exits 0;
  - with the lock but no `scripts/framework_install.py`: a `-c` argv that prints why and exits 1, because `runnable`
    would SKIP a missing `.py`;
  - otherwise: `(PY, "scripts/framework_install.py", "verify", "--offline")`.

  The `lint` group is the right home for three reasons:
  - The check reads files only.
  - `post-activity.md` runs `lint` locally.
  - Every PART 7 pipeline, GitHub and GitLab alike, runs one job per group with one command each, so neither the
    workflows nor PART 7 change.

  No `templates/ci/` template runs on a pull or merge request: they hold the deploy and the merge steward's delivery
  jobs.
- **D14 — Update run text.** These sentences are added inside existing items. No line opens with `<digit>. ` or `#`,
  and no item's opening words change, because `test/test_release_install_instructions.py`,
  `test_framework_update_command_texts.py`, `test_framework_update_check_texts.py` and
  `test_framework_settings_texts.py` cut steps and items by those openings and pin their phrases. Step 1 and step 9
  are not touched.
  - `prompts/update.txt` step 2, appended: "On a project with a lock (`config/framework-lock.json`), no delta means
    that step 4's `plan` names no path other than a `changed since install` path that the lock lists as left to the
    update run's merge, and that the inventory of the assets the lock does not record finds none."
  - Step 4, appended: "On a project with a lock (`config/framework-lock.json`), the paths the lock records are not
    inventoried by hand. Run `python scripts/framework_install.py plan --release <tag> --source <framework>` for the
    tag step 1 pinned. Each line it prints is a category (`replace`, `add`, `remove` or `changed since install`) and
    a path, and those lines are the table's rows for those paths. The assets the lock does not record are inventoried
    as above. A refusal or error of `plan` stops the update with the reason it printed."
  - Step 5, after its first sentence: "On a project with a lock, the next write is
    `python scripts/framework_install.py apply --release <tag> --source <framework>` in the worktree. It writes every
    path the plan names `replace` or `add`, deletes every path it names `remove` and writes the lock, so none of those
    paths is copied by hand. Each path the plan names `changed since install` is merged as this step describes, and the
    setup prompt is applied to the assets the lock does not record."
  - Step 7, after the toolchain-manifest sentence: "A project with a lock does not write the lock here: `apply` wrote
    `config/framework-lock.json` and `config/framework-lock.sha256` in step 5, and they are committed no later than
    the marker."
  - Both orchestrators' `## UPDATE` item 4, after "the delta table its PR carries (step 4).": "On a project with a
    lock (`config/framework-lock.json`), that table is the output of
    `python scripts/framework_install.py plan --release <tag> --source <framework>`, and step 5 opens its writes with
    `python scripts/framework_install.py apply --release <tag> --source <framework>` in the worktree, as update.txt
    steps 4 and 5 say; a refusal of either stops update.txt, which is item 8's case."

  The pinned phrases must stay true: step 5 keeps the `STEP_5_CLAUSE` sentence; step 7 still opens with
  `7. Write the marker` and names no `set update.source_url`; `## UPDATE` keeps `PIN`, `UPDATE_PROMPT_OF_TAG`,
  `ITEM_6_OPENING` and `PUSH_TO_BRANCH` before `FAIL_COMMAND`.
- **D15 — End-to-end check** (amended by DL-011). `test/e2e_installer/e2e_installer.py` sits beside a
  `test/e2e_installer/pytest.ini` that holds `python_files = e2e_*.py`, on the precedent of `test/forge/pytest.ini`.
  The default `tests` collection (`pyproject.toml` `testpaths`) therefore never runs it, and neither does the `e2e`
  group of `scripts/run_checks.py`, which collects `test/e2e/`: that directory holds issue #99's check of the
  deployed runner, which needs AWS access CI does not hold. There is no `conftest.py` in `test/e2e_installer/`.
  `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` runs it. The job is described under
  Testing Strategy.

### Components

| module (`src/payload/scripts/framework_installer/`) | responsibility | key symbols |
|---|---|---|
| `errors.py` | exception hierarchy | `InstallerError(message, details=None)`; `RefusedError`, `NoLockError`, `ReleaseError`, `GitCallError`, `WriteError` (its `details` lists the written paths) |
| `paths.py` | install and source path checks | `checked_path(text, what)`, `target_on_disk(root, path)` |
| `checksums.py` | digests and the `sha256sum` text | `normalised`, `digest`, `render_checksums`, `parse_checksums` |
| `layout.py` | parse and check `layout.json`, rewrite | `LAYOUT_FORMAT`, `LayoutRow`, `Layout`, `parse_layout`, `apply_rewrite` |
| `git.py` | every git process | `IsolatedGit` (argv prefix, child env, bounds, optional stdin), `CacheGit(IsolatedGit)`, `ProjectGit(IsolatedGit)`, `parse_batch` |
| `release.py` | a release's framework files | `ReleaseFile`, `read_release(cache, tag, trees, groups)` |
| `lock.py` | the lock files | `LOCK_PATH`, `CHECKSUM_PATH`, `LOCK_FORMAT`, `FIELD_*` constants, `Lock`, `read_lock`, `render_lock` |
| `project.py` | the project side | `Project` (root, present trees, `state_of(path, digest)`), `BranchRule`, `FileWriter` (write, chmod, delete, `written`) |
| `planning.py` | categories | `Category`, `PlanEntry`, `Plan`, `make_plan(lock, states, target)` |
| `verifying.py` | verify reports | `VerifyReport`, `check_offline(lock, project)`, `check_release(lock, release_files)` |
| `commands.py` | the verbs | `Command` with `InstallCommand`, `PlanCommand`, `ApplyCommand`, `VerifyCommand`, `StatusCommand` |
| `cli.py` | argparse, exit statuses, logging | `EXIT_*`, `build_parser`, `main(argv=None)` |
| `layout.json` | D5/D6 data | — |

`planning.py`, `checksums.py`, `paths.py`, `layout.py` and `lock.py` are pure. None of them starts a process or takes a
git runner, so their tests need no git; `lock.py` uses `paths.checked_path` and `checksums.parse_checksums`, and
`planning.py` reads a `lock.Lock`.

### Git calls

- **Prefix.** Every call is `git -c credential.helper= -c credential.interactive=false -c core.askPass= ...`. Cache
  calls add `-c core.hooksPath=<cache>/hooks-off --git-dir=<cache>`, and project `status` adds
  `-c core.fsmonitor=false --no-optional-locks`.
- **Process.** `subprocess.run` gets an argv list, no shell, `cwd=root` and `env=listing_env()`. Stdin is `DEVNULL`,
  or the batch names for `cat-file --batch`. Standard output and standard error each go to a
  `tempfile.TemporaryFile`, read from its start (`seek(0)`) after the call and never a pipe, as
  `framework_update_check._run_listing` and `framework_update_issue.GitRunner` run them (issue-90 design D5, "No
  pipes"). Each call is bounded by `GIT_TIMEOUT_SECONDS`, except a fetch, which has the engine's own
  `FETCH_TIMEOUT_SECONDS`. A failure raises `GitCallError` naming the step, git's exit status and git's standard
  error folded to one line, as `framework_update_issue.GitRunner.check` and `framework_update_check._listing` do.
  Each occurrence of the source in that line is replaced by `<source>`, longest form first: as given, as passed to
  git, and, for a directory source, as `Path.resolve().as_posix()`, the form git prints for a `file:` URL.
- **Calls.**
  - Project: `rev-parse --show-toplevel`, `rev-parse --git-common-dir`, `symbolic-ref --quiet --short HEAD` and
    `status --porcelain --untracked-files=normal`.
  - Cache: `init --quiet --bare` and `fetch --no-auto-gc --no-tags --quiet <url> <refspecs>`.
  - Tags: `rev-parse --verify --quiet refs/tags/<tag>^{commit}` and `merge-base --is-ancestor`.
  - Reading the release: `ls-tree -r -z --full-tree refs/tags/<tag>` and `cat-file --batch`, which reads
    `refs/tags/<tag>:<path>` names from stdin (AC-3.1).

  `<tag>` reaches argv only after `release_tag_key` has accepted it.
- **What git reads.** Git reads objects only, never a working tree. A non-bare source is fetched from its
  repository, so changes in its working tree never reach the cache (AC-3.2).

### Data flow

- **The root.** The root is the current directory. `install`, `plan` and `apply` refuse when
  `rev-parse --show-toplevel` names another directory.
- **The present trees.** `.claude/` and `.kiro/` are present when they exist at the root.
- **The target.** `read_release` gives the target: the `ReleaseFile`s (install path, source path, installed content,
  executable) of the shared rows, of the rows of the present trees and of the chosen groups. It runs three steps:
  1. It reads `layout.json`.
  2. It lists the tree, and refuses mode `120000` or `160000` under a row, a path that `checked_path` refuses, a
     target named twice and a blob with CR LF.
  3. It reads the blobs in one batch and applies each row's rewrite.

The verbs:

- **`install`:**
  1. It refuses when a lock exists or no tree is present (AC-1.5).
  2. It checks the tag and the source (AC-1.6), ensures the cache and reads the target.
  3. With `--plan-only`, it prints `write`/`overwrite` and the path for each file, lock and marker, then exits 0.
  4. Otherwise it writes every file through `FileWriter`, then one marker per present tree
     (`<commit sha> <UTC date> <tag>` LF), then the checksum file, then the lock JSON last.
- **`plan`:**
  1. It reads the lock and refuses without one (AC-4.4).
  2. It checks the tag (AC-4.1, AC-4.3), ensures the cache and refuses a non-release (AC-4.2).
  3. It reads the target for the lock's groups and records the state of each locked path: `missing`, `differs` or
     `same` against its recorded digest.
  4. It runs `make_plan` and prints one line per named path: the category, a TAB and the path, ordered by category
     (`replace`, `add`, `remove`, `changed since install`) and then by path.
- **`make_plan`:**
  1. A locked path that is missing or differs is `changed since install`.
  2. A locked path that is `same` is `replace` when the target keeps it with a different digest, `remove` when the
     target lacks it, and unnamed when the digests are equal.
  3. A target path that is not locked is `add` when no file is there, and `changed since install` when one is.
- **`apply`:**
  1. It runs `plan`'s git-free checks, then the top-level check, D2's branch check and `status --porcelain`, which
     must print nothing (AC-5.3), then the cache checks, all before any write (D8 "Order").
  2. It deletes the `remove` paths and writes the `replace` and `add` paths.
  3. It writes the new lock: `files` and digests for every target file, and `left_to_merge` = the target paths named
     `changed since install` (AC-5.2). The checksum file comes first and the JSON last. It writes no marker.
  4. On an error after the first write, `WriteError` names every path written (AC-5.5).
- **`verify --offline`:**
  1. It reads the lock and, without one, exits 21.
  2. It reads each locked path's file. A path that is missing or differs prints `left to merge` when the lock lists
     it as left to the merge, and `missing` or `differs` otherwise.
  3. It exits 20 when any `missing`/`differs` line was printed, and 0 otherwise. It starts no process and opens no
     socket.
- **`verify`:** It runs the offline report, then ensures the cache for the lock's tag and reads that release for the
  present trees and the lock's groups. It prints `release differs` for each lock entry whose source path or recorded
  digest is not the release's, which is drift.
- **`status`:** It reads the lock JSON and prints the tag, then each install path in order. Without a lock it exits
  21.

### Lock and checksum file

- `config/framework-lock.json` is `json.dumps(sort_keys=True, indent=2)` plus LF, so the same lock gives the same
  bytes on every OS (AC-3.5). It holds these members: `format`; `release_tag`; `groups` (sorted); `files`, an object
  of install path → source path; and `left_to_merge`, the sorted install paths, a subset of `files`. It holds no URL,
  no commit and no hex (D1; detect-secrets flags quoted hex in JSON, November report §5.2).
- `config/framework-lock.sha256` has one `<hex>␠␠<path>` LF line per `files` key, sorted by path. No escaping is
  needed, because `checked_path` refuses backslash, CR and LF (coreutils "cksum output modes", R2 §4).
- `read_lock` refuses with an error when:
  - either file is missing;
  - the format is unknown;
  - a checksum path is not a `files` key, or the other way round (AC-2.2);
  - `left_to_merge` holds a path that is not a `files` key;
  - `checked_path` refuses a `files` key, its source path or a `left_to_merge` path.

### Existing patterns followed

- A script dir on `sys.path` with module imports by name: `framework_update_check.py`.
- Results on stdout and reasons through `logging.basicConfig(level=logging.INFO, format="%(message)s")`: the
  `__main__` block of `framework_update_check.py`.
- Errors with `details=None`, grouped under one base: `UpdateCheckError`, `SettingsError`.
- Atomic writes: `framework_settings.write_atomically`.
- A credential-free fetch into a temporary bare repository: `framework_update_issue.release_notes`.
- A check factory that passes with a note: `run_checks.hook_suite_argv`, `e2e_argv`.
- A suite kept out of the default collection by its own `pytest.ini`: `test/forge/`.
- Test seams `recording_processes` and `recording_opens`, and real git under `tmp_path`:
  `src/payload/test/test_framework_update_check.py`.

## Testing Strategy

- **Unit and component.** These tests live in `src/payload/test/`, one module per engine module, with
  `test_framework_installer_cache.py` covering `git.CacheGit` and `test_framework_installer_commands.py` covering
  `cli` as well:
  - `test_framework_installer_{paths,checksums,layout,lock,planning}.py` (pure). In
    `test_framework_installer_paths.py::test_target_on_disk_refuses_links`, `target_on_disk` refuses a target that is
    a directory link and a target whose parent below the root is one, made with the host's kind of directory link (a
    junction on Windows, a symlink elsewhere);
  - `test_framework_installer_{git,cache,release,project,verifying}.py` (real git under `tmp_path`, git asserted on
    PATH);
  - `test_framework_installer_commands.py` (`cli.main(argv=...)` in-process, plus the entry script as a child).

  They share `src/payload/test/framework_installer_fixtures.py`. It is not a `test_*.py` file. It provides:
  - `load_installer(*, monkeypatch)`, which uses `monkeypatch.syspath_prepend` of `src/payload/scripts`;
  - `make_framework(tmp_path, releases)`, a bare fixture framework with a small fixture `layout.json` whose rows
    cover each row kind: exact, prefix, `exclude`, `group`, `rewrite`, `executable`;
  - `make_project(tmp_path, trees)`, with an `origin` at a missing path and the end-to-end projects' committed
    `.gitignore`;
  - `snapshot(root)`, mapping each path outside `.git/` to its bytes, and a variant that also maps `.git/` except
    `.git/framework-cache/`, the release caches (AC-1.4; DL-013);
  - the `recording_processes` and `recording_opens` seams.

  Expected path sets and contents are literals of the fixture.
- **Shipped layout.** `test/test_framework_install_layout.py` is a framework test, because it reads repo-only files.
  It parses the real `layout.json` and checks five things:
  - its `claude` rows equal `scripts/toolchain_manifest.py` `LAYOUT`'s `.claude/` rows, with `ruff.toml` excluded;
  - its `kiro` rows are exactly the glossary's Kiro layout: `clients/kiro/agents/` → `.kiro/agents/`,
    `clients/kiro/prompts/` → `.kiro/prompts/`, `src/hooks/` → `.kiro/hooks-bin/` excluding `ruff.toml` and
    `MIGRATION.md`, `clients/common/phases/` → `.kiro/specs/_workflow/phases/` and `clients/common/docs/` →
    `.kiro/docs/` with rewrite `kiro`;
  - its `kiro` rewrite equals the `sed` program quoted in setup-kiro `### 8A.1`;
  - its `shared` rows are exactly D6's `shared` rows, with D6's `group` and `executable` values, and every blob a
    `shared` row maps has the target `toolchain_manifest.install_path(source=...)` gives its source from `LAYOUT`;
  - every row resolves against the current product tree (`git ls-files`).
- **Texts.** `test/test_framework_install_texts.py` pins D14's sentences by site and phrase, on the folding and
  token rules of `test/test_release_install_instructions.py`.
- **Project CI.** `src/payload/test/test_run_checks.py` gains rows for `framework-verify`. The parametrised
  `test_a_short_check_runs_once_unchanged` covers the new entry automatically. `test/test_setup_prompts_gitignore.py`
  gains probes asserting that neither lock file is ignored.
- **Hypothesis.** Hypothesis is a dev dependency, and these modules are not shipped. It is used only where a
  criterion quantifies over an input domain: AC-2.2, AC-3.1's parser, AC-3.5's digest, AC-4.1, AC-4.5, AC-4.6,
  AC-5.3's branch rule, AC-6.1, AC-6.3, the D6 rewrite and the path rule.
- **End-to-end (AC-11).** `test/e2e_installer/e2e_installer.py`.
  - **Framework fixture.** It copies the tracked files of `clients/`, `src/`, `templates/` and `prompts/` from this
    checkout into a temporary work repository, reading CRLF as LF. It commits and tags with the options of
    `UpdateProject.identity` in `test_framework_update_check_e2e.py` (hooks off, a fixed user, no signing,
    `core.autocrlf=false`), and tags the first commit `v2000.01.01`. On top it builds two more commits:
    - `v2000.01.02`, the older release;
    - `v2000.01.03`, the newer release, which changes, adds and removes a file in each tree, a Kiro rewrite source
      among them.

    It also tags a side commit `v2000.01.04`, which is not on `main`, and pushes `main` and the tags into a temporary
    bare `framework.git`. The source is that repository's `Path.as_uri()`.
  - **Projects.** Claude-only, Kiro-only and dual git projects, each with an `origin` at a missing path and a
    committed `.gitignore` holding `__pycache__/`, the Python entry of the setup prompts' `.gitignore`: the installed
    engine's imports write `__pycache__/` under `scripts/` before `apply` reads `status --porcelain`.
  - **Install.** `install` runs from the checkout's `src/payload/scripts/framework_install.py`. Every later step runs
    the project's installed `scripts/framework_install.py`.
  - **Steps.** For each project it runs AC-11.2's sequence, plus AC-11.3's cases. The Claude-only project reads its
    source from `update.source_url`, set with the installed `scripts/framework_settings.py set`. Each project commits
    the install, the Claude-only project's `config/framework.json` and AC-11.3's edit with the same options, before
    `git worktree add -b framework-update-v2000.01.03`, the worktree `apply` runs in.
  - **Checksum oracle.** The checksum file is compared with one the test computes from the release blobs with
    `hashlib`, which is the AC-3.5 oracle on both runners. On both runners, the SHA-256 of every framework file
    `install` or `apply` wrote, over its bytes as read back from disk without the CRLF reading, equals its line in the
    checksum file that verb wrote. On Linux, `sha256sum` is on PATH (asserted) and `sha256sum --check` must pass in
    each project tree right after `install`, before AC-11.3's edit. On Windows the `hashlib` oracles alone apply.
  - **Repository check.** `git status --porcelain -- .claude .kiro config` of this checkout must be the same before
    and after (AC-11.5).
- **The CI job.** `.github/workflows/ci.yml` gains a job `installer-e2e` (named by DL-011):
  - `strategy.fail-fast: false`, with matrix `os: [ubuntu-latest, windows-latest]`, `runs-on: ${{ matrix.os }}`;
  - `actions/checkout@v4` with `persist-credentials: false`, then `actions/setup-python@v5` with Python 3.10 and
    `pip install -e ".[dev]"`;
  - ONE check command, `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`.

  `report` changes in two places:
  - its `needs` becomes `[verify, forge, forge-gitlab, installer-e2e]`;
  - its verdict script gains `echo "installer-e2e job: ${{ needs.installer-e2e.result }}" | tee -a verdict.txt` and
    `if [ "${{ needs.installer-e2e.result }}" != "success" ]; then status=1; fi` before `cat verdict.txt`.

  The header comment names the job. `test/test_forge_suite_layout.py` `test_the_report_judges_the_forge_job`
  compares `needs` for equality, so its expected list gains `installer-e2e`. Its forge guard still holds, because the
  new line opens with `if`. `test/test_framework_install_ci_job.py` asserts the job's matrix, its `fail-fast`, its
  one command and the report's guard, through `test_forge_suite_layout`'s `read_workflow`, `job_named`, `needs_of`
  and `run_commands`, as `test_forge_gitlab_layout.py` does.
- **Regression.** `test/test_toolchain_manifest.py`, `test/test_toolchain_integrity.py`,
  `test/test_gate_toolchain_paths.py` and UB-1's modules run unchanged in CI.

## Correctness Properties

- **AC-1.1** — Example, per fixture tree mix. The set of written paths, and each path's bytes, equal the fixture's
  literal expectation; a `rewrite` row's bytes are the rewritten blob.
- **AC-1.2** — Example: after a Kiro-only install no path under `.claude/` exists, and after a Claude-only install
  none under `.kiro/`.
- **AC-1.3** — Example: each present tree's marker is one line whose fields are the fixture's tag commit, the UTC date
  read just before or just after the call, and the tag, and `installed_tag(root=...)` returns the tag.
- **AC-1.4** — Example: the `--plan-only` paths equal the paths a real install writes in a twin project, and the
  `snapshot` variant with `.git/` is unchanged.
- **AC-1.5** — Example: with a lock, and with no tree, the exit is 22 and the `snapshot` is unchanged.
- **AC-1.6** — Example: `main`, `v2026.13.01` and the side-branch tag each exit 22, naming the tag, with the
  `snapshot` unchanged.
- **AC-1.7** — Example with `recording_processes`: every argv starts with D9's prefix; every recorded `env` equals
  `framework_update_check.listing_env()`, as `assert_credential_free_listing` in `test_framework_update_check.py`
  asserts; the source URL appears only as fetch's repository; the project's `origin` never appears; and
  `recording_opens` shows nothing under `credentials/`.
- **AC-2.1** — Example: the lock JSON's `release_tag` and `files` equal the fixture's literal.
- **AC-2.2** — Hypothesis over path→content maps: `render_checksums` gives exactly one line per path, and
  `parse_checksums` returns the map. `read_lock` refuses an extra or a missing line, and a lock whose `files` key and
  checksum line are both `../x`.
- **AC-2.3** — Example: the checksum file checked with `sha256sum --check` where it is on PATH (asserted on Linux),
  and otherwise with a GNU-format reader independent of `checksums.parse_checksums`, reports every line `OK`.
- **AC-2.4** — Example: neither file holds `://`, `@` or a 40- or 64-hex run in the JSON, and the PART 3 block
  ignores neither file.
- **AC-3.1** — Hypothesis over name lists, with spaces and missing names among them: `parse_batch` returns answers by
  position. The seam shows that no argv holds a `:<path>` object name and that cat-file reads its names from stdin.
- **AC-3.2** — Example: the cache is bare (`rev-parse --is-bare-repository` prints `true`, no index file). A non-bare
  source whose working tree was edited after the tag installs the committed blobs.
- **AC-3.3** — Example: the seam records one fetch, from the source, for an uncached tag, and none when the tag is
  cached.
- **AC-3.4** — Example: with `GIT_DIR` and `GIT_WORK_TREE` set to a decoy repository in the engine's own environment
  (`monkeypatch.setenv`), install reads the fixture and writes the project, the decoy is unchanged, and every argv
  carries the prefix.
- **AC-3.5** — Hypothesis: `digest(c) == digest(c with LF→CRLF)`. In the end-to-end run on both runners, the checksum
  file equals the one computed from the release blobs, and the raw bytes of every file written match it (Checksum
  oracle).
- **AC-4.1** — Hypothesis over strings that `release_tag_key` rejects, passed as `--release=<string>`: `plan` exits
  22 naming the string, with no git process started.
- **AC-4.2** — Example: the side-branch tag and a tag absent from the source each exit 22, naming the tag.
- **AC-4.3** — Example: an older tag exits 22 naming both tags; the lock's own tag exits 0 and names no path.
- **AC-4.4** — Example: without a lock, `plan` exits 22.
- **AC-4.5** — Hypothesis over locked entries × file states (`same`/`differs`/`missing`) × target entries (kept,
  changed, dropped, added) × project files at added paths: every named path satisfies exactly its category's clause
  of AC-4.5, written as predicates.
- **AC-4.6** — In the same Hypothesis run, an unnamed path satisfies AC-4.6's predicate, and every path that
  satisfies no category predicate is unnamed.
- **AC-4.7** — Example: the `snapshot` is unchanged after `plan`.
- **AC-4.8** — Example with the seam: every argv carries the prefix.
- **AC-5.1** — Example, in a fixture state with at least one path in each category: after `apply` in a clean
  `framework-update-<tag>` worktree:
  - the `replace` and `add` files equal the target's bytes;
  - the `remove` paths are gone;
  - the `changed since install` files are byte-identical;
  - the lock names the target.

  The path sets equal `plan`'s output for the same state.
- **AC-5.2** — Example: the new checksum file holds the target digest of every target file, the changed ones
  included, and `left_to_merge` equals the changed target paths.
- **AC-5.3** — Hypothesis over branch names: `BranchRule` accepts exactly D2's forms. Examples with a modified, a
  staged and an untracked file (the last under `status.showUntrackedFiles=no` in the project's config), `main`,
  another release's branch and a detached HEAD each exit 22 with the `snapshot` unchanged.
- **AC-5.4** — Example: HEAD, every ref and the index are unchanged after `apply`; the seam shows no
  `commit`/`push`/remote call and the prefix on every argv.
- **AC-5.5** — Example: a `FileWriter` seam that fails on a later write gives exit 1, and the log names every path
  written before the failure.
- **AC-6.1** — Hypothesis over file states and `left_to_merge` subsets:
  - the `missing`/`differs` lines are the paths that are missing or differ and are not listed;
  - the `left to merge` lines are the paths that are missing or differ and are listed;
  - the exit is 20 exactly when the first set is non-empty.
- **AC-6.2** — Example: with `subprocess.run`, `subprocess.Popen` and `socket.socket` patched to raise, `verify
  --offline` completes, and `recording_opens` shows only the lock and the recorded paths.
- **AC-6.3** — Hypothesis: a file equal to its recorded content except for CRLF is never named.
- **AC-6.4** — Example: a lock whose digest and file were both edited for one entry is named `release differs` with
  exit 20 by `verify`, but not by `verify --offline`; the argv carry the prefix.
- **AC-6.5** — Example: without a lock, `verify` exits 21 with the no-lock message.
- **AC-7.1** — Example: `status` prints the tag line and then the sorted install paths.
- **AC-7.2** — Example with the same patching as AC-6.2: `status` completes, opening only the lock JSON.
- **AC-7.3** — Example: without a lock, `status` exits 21.
- **AC-8.1** — Example: `framework-verify` is a `lint` entry of `CHECKS`. With the lock and the engine present, its
  argv is `(PY, "scripts/framework_install.py", "verify", "--offline")`, and `lint` is in `GROUP_ORDER`. A text row
  of `test/test_framework_install_texts.py` pins that setup-kiro Part 7.1's `lint` job and Part 7.2's matrix run
  `run_checks.py --group lint`, which setup-claude PART 7 takes from the Kiro standard.
- **AC-8.2** — Example in a temp project:
  - an engine stub that prints a path and exits 20 gives a FAIL whose output carries the path;
  - with the lock absent, the check PASSes with the note;
  - with the lock present and the engine absent, it FAILs.
- **AC-9.1** — Example text rows: step 4 names the `plan --release <tag>` command and the delta-table rows; step 5
  names `apply --release <tag>` in the worktree.
- **AC-9.2** — Example text row: step 5 directs every `changed since install` path to this step's merge.
- **AC-9.3** — Example text rows: step 4 keeps its inventory sentence and step 5 its "delta as your worklist"
  sentence, both scoped to the assets the lock does not record.
- **AC-9.4** — Example text rows: both `## UPDATE` item 4s name both commands, `in the worktree` and
  `config/framework-lock.json`.
- **AC-10.1** — Example table over the verbs: success exits 0; each refusal exits 22 with a reason line; a git
  failure (a fetch from an existing directory, whose name holds a space, that is not a git repository: D8 passes it
  as a `file:` URL, and git's standard error names its decoded path) exits 1 with one reason line that names the step
  and carries git's message, and the source appears in the output in none of the forms that § Git calls, "Process",
  replaces.
- **AC-10.2** — Example: `verify` reaches 0, 20, 21 and 1 (a corrupt lock), four distinct constants.
- **AC-10.3** — Example: every refusal case above asserts the `snapshot`, the lock and the markers unchanged.
- **AC-11.1** — End-to-end: the bare repository's `main` holds both release tags, and each project's `origin` is a
  missing path.
- **AC-11.2** — End-to-end: each step's exit status and output lines are asserted per project.
- **AC-11.3** — End-to-end:
  - the edited file is named by `verify --offline`, is `changed since install` in `plan` and is unchanged after
    `apply`, after which `verify --offline` lists it as `left to merge` and exits 0;
  - the Kiro-only project has no `.claude/`;
  - the refused tags and the dirty or wrong-branch `apply` exit 22.
- **AC-11.4** — Example: `test/test_framework_install_ci_job.py` reads the `installer-e2e` job and the report guard.
- **AC-11.5** — End-to-end: every repository and project lies under `tmp_path`, the source is a file URL, `origin`
  is unreachable, no credential file is created, and this checkout's `.claude`/`.kiro`/`config` status is unchanged.
- **UB-1** — Regression: the listed modules run unchanged in CI. The change edits neither
  `framework_update_check.py` nor `framework_update_issue.py`.
- **UB-2** — Example: `marker_text_tag` and `installed_tag` read the engine's markers.
- **UB-3** — Example text rows: step 5 keeps the migration-aware merge, the VERBATIM Kiro descriptors and the steering
  three-way sentences. AC-5.1 shows that `apply` leaves the merged paths byte-identical.
- **UB-4** — Regression: the toolchain tests run unchanged. In an example, `LOCK_PATH` is not `config/toolchain.json`,
  and `recording_opens` during `install`/`verify` in a project holding a decoy `config/toolchain.json` never opens it.

## Security Considerations

- **Process isolation.** Every git process gets an argv list with no shell (`nosec B603` as the siblings mark it).
  - The child mapping is `framework_update_check.listing_env()`. It strips the variables in
    `framework_settings.GIT_LOCAL_ENV`, the `GIT_CONFIG_KEY_`/`VALUE_` pairs and the askpass variables, and sets
    `GIT_TERMINAL_PROMPT=0` for that child only. The engine consults no variable's value and sets none in a shell.
  - `credential.helper=` empties the helper list, `credential.interactive=false` and `core.askPass=` stop prompts,
    and stdin is `DEVNULL` (R2 §1; https://git-scm.com/docs/gitcredentials, https://git-scm.com/docs/git-config).
  - Nothing under `credentials/` is read, which the seam test asserts.
- **The source from settings.** `url_refusals` refuses an option-like start, the `<transport>::` form (an `ext::`
  command) and user information before any git call. The source is a single argv element. The lock never stores it,
  and the engine never prints it, so no URL user information reaches a log or the lock (AC-2.4).
- **The cache.**
  - The fetch has no `+` (https://git-scm.com/docs/git-fetch), so a re-pointed tag keeps its cached commit. That
    fetch still updates the other refs and exits 1, printing no reason under `--quiet`, and the call fails with
    `GitCallError`; a re-run finds the tag cached.
  - `core.hooksPath` points at an empty directory, so a ref update runs no `reference-transaction` hook
    (https://git-scm.com/docs/githooks).
  - `--git-dir` is explicit (`safe.bareRepository`).
  - The user's global and system git configuration still apply (a proxy, `url.<base>.insteadOf`). The engine adds no
    setting that sends a credential.
- **Paths from tree listings and the lock.** `checked_path` refuses these paths:
  - empty, absolute, or holding a `\`;
  - a component that is empty, `.` or `..`;
  - a `:`, a control character, or a non-UTF-8 name;
  - a component that is `.git` or `git~1` in any case (git `path.c` `is_ntfs_dotgit`), or that ends in a space or a
    period.

  It checks each source path and each install path, from the release and from the lock. `target_on_disk` refuses a
  target that is itself a symlink or a junction, or that has such an ancestor below the root (on Windows, an entry
  whose `Path.lstat()` `st_reparse_tag` is `stat.IO_REPARSE_TAG_MOUNT_POINT`, both Python 3.8;
  https://docs.python.org/3/library/os.html, https://docs.python.org/3/library/stat.html), so no write, delete or read
  of a framework file leaves the root.
- **Links in a release.** A symlink (`120000`) or gitlink (`160000`) under a row is refused with `ReleaseError`
  (https://git-scm.com/docs/git-ls-tree).
- **Project-side calls.** The project's own `git status` runs with `core.fsmonitor=false`, so no configured monitor
  program starts.
- **What is written.** Only paths that the layout maps, the lock, the checksum file and the markers. Only `apply`
  deletes files, and only `remove` paths.

## Operability

- **Running it.** An operator installs with
  `python <framework>/src/payload/scripts/framework_install.py install --release <tag> --source <framework> [--group
  github]`, run from the project root. Afterwards the project's `scripts/framework_install.py` serves every verb.
  - A hand-run update needs a `<framework>` whose `main` contains the tag (a fresh clone, as orchestrator item 3
    makes). Otherwise `plan` refuses per AC-4.2.
  - `apply` needs the worktree clean, so a framework clone inside it must sit in an ignored directory (item 3's
    `tmp/`).
- **Logs.** Each output line is a path with its category or state. Each refusal or error is one reason line naming
  tags, paths or the git step, never the source.
- **The cache.** It can be deleted at any time; the next call that needs a release fetches again. If two engines
  fetch into one cache at once, git's ref locks fail one of them with exit 1, and the call is run again. A fetch
  that exits 1 with no git message met a ref that differs from its cached one: a re-pointed tag, or a `main` that is
  not a fast-forward (Security, The cache). Running again gets past the fetch, but every later fetch fails the same
  way: check the source, then delete the cache.
- **Recovery.** A failed `apply` leaves the uncommitted writes it names in the update worktree. Discarding the
  worktree undoes them. `install` writes the lock last, so a failed install leaves no lock and can run again. When
  `plan` refuses an unknown layout `format`, run `plan` and `apply` from
  `<framework>/src/payload/scripts/framework_install.py` in the update worktree; `apply` installs the newer engine.
- **Customized checks.** A project that adds entries to `CHECKS` in `scripts/run_checks.py` after install, as that
  file's MIGRATION NOTE invites, fails `framework-verify` until the next update's `apply`. This is the requirements'
  first residual (#170).
- **Promotion here.** The first promotion that carries the engine regenerates `config/toolchain.json`. Each new
  `src/payload/test/` file then needs an install path or a `not_installed` reason (`toolchain_manifest.derive`).
  `framework-verify` reaches this repository's installed `scripts/run_checks.py` only then. With no lock, it passes
  with its note.
- **Rollback.** Revert the change. A project with a lock keeps working on its installed engine. After a revert,
  delete `config/framework-lock.json` and `config/framework-lock.sha256` in that project's next update, together
  with the engine its step 4 inventory finds obsolete.

## Acceptance Criteria Mapping

| criterion | component | test (file `::` name) |
|---|---|---|
| AC-1.1 | commands, release, layout | `test_framework_installer_commands.py::test_install_writes_each_tree_mix`; `test/test_framework_install_layout.py::test_layout_matches_setup_prompts` |
| AC-1.2 | commands, layout | `…commands.py::test_install_writes_only_present_trees` |
| AC-1.3 | commands | `…commands.py::test_install_writes_one_marker_per_tree` |
| AC-1.4 | commands | `…commands.py::test_install_plan_only_writes_nothing` |
| AC-1.5 | commands | `…commands.py::test_install_refuses_lock_or_no_tree` |
| AC-1.6 | commands, git | `…commands.py::test_install_refuses_non_release` |
| AC-1.7 | git, commands | `…commands.py::test_install_git_calls_are_isolated` |
| AC-2.1 | lock | `test_framework_installer_lock.py::test_lock_records_tag_paths_sources` |
| AC-2.2 | checksums, lock | `test_framework_installer_checksums.py::test_one_line_per_file`; `…lock.py::test_read_lock_refuses_mismatch` |
| AC-2.3 | checksums | `…commands.py::test_sha256sum_check_reports_ok`; `e2e_installer.py::test_install` |
| AC-2.4 | lock | `…lock.py::test_lock_holds_no_url_or_hex`; `test/test_setup_prompts_gitignore.py` lock probes |
| AC-3.1 | git | `test_framework_installer_git.py::test_parse_batch_by_position`, `::test_names_only_on_stdin` |
| AC-3.2 | git (CacheGit) | `test_framework_installer_cache.py::test_cache_is_bare`, `::test_working_tree_never_read` |
| AC-3.3 | git (CacheGit) | `…cache.py::test_fetch_only_when_tag_absent` |
| AC-3.4 | git | `…git.py::test_every_call_is_isolated`, `::test_redirecting_variables_ignored` |
| AC-3.5 | checksums, lock | `…checksums.py::test_digest_ignores_crlf`; `…lock.py::test_render_is_byte_stable`; `e2e_installer.py::test_checksums_match_release` |
| AC-4.1 | commands | `…commands.py::test_plan_refuses_non_tag` |
| AC-4.2 | git (CacheGit) | `…cache.py::test_non_ancestor_tag_refused` |
| AC-4.3 | commands | `…commands.py::test_plan_refuses_older_tag` |
| AC-4.4 | commands | `…commands.py::test_plan_refuses_without_lock` |
| AC-4.5 | planning | `test_framework_installer_planning.py::test_categories_match_clauses` |
| AC-4.6 | planning | `…planning.py::test_unchanged_paths_unnamed` |
| AC-4.7 | commands | `…commands.py::test_plan_writes_nothing` |
| AC-4.8 | git, commands | `…commands.py::test_plan_git_calls_are_isolated` |
| AC-5.1 | commands, project | `…commands.py::test_apply_follows_plan` |
| AC-5.2 | planning, lock | `…commands.py::test_apply_lock_records_target_and_left_to_merge` |
| AC-5.3 | project (BranchRule) | `test_framework_installer_project.py::test_branch_rule`; `…commands.py::test_apply_refusals` |
| AC-5.4 | commands, git | `…commands.py::test_apply_commits_nothing` |
| AC-5.5 | project (FileWriter) | `…commands.py::test_apply_error_names_written_paths` |
| AC-6.1 | verifying | `test_framework_installer_verifying.py::test_offline_report` |
| AC-6.2 | verifying, commands | `…commands.py::test_verify_offline_no_process_no_socket` |
| AC-6.3 | verifying, checksums | `…verifying.py::test_crlf_not_named` |
| AC-6.4 | verifying, release | `…commands.py::test_verify_online_names_release_mismatch`, `…verifying.py::test_release_report` |
| AC-6.5 | commands | `…commands.py::test_verify_no_lock` |
| AC-7.1 | commands | `…commands.py::test_status_prints_tag_and_paths` |
| AC-7.2 | commands | `…commands.py::test_status_reads_only_lock` |
| AC-7.3 | commands | `…commands.py::test_status_no_lock` |
| AC-8.1 | run_checks, setup prompts | `src/payload/test/test_run_checks.py::test_framework_verify_is_a_lint_check`; `test/test_framework_install_texts.py::test_part_7_runs_the_lint_group` |
| AC-8.2 | run_checks | `…test_run_checks.py::test_framework_verify_outcomes` |
| AC-9.1 | update.txt | `test/test_framework_install_texts.py::test_update_steps_call_the_engine` |
| AC-9.2 | update.txt | `…texts.py::test_changed_paths_go_to_the_merge` |
| AC-9.3 | update.txt | `…texts.py::test_lockless_steps_unchanged` |
| AC-9.4 | orchestrators | `…texts.py::test_update_sections_name_the_calls` |
| AC-10.1 | cli | `…commands.py::test_exit_statuses_per_verb` |
| AC-10.2 | cli | `…commands.py::test_verify_statuses_distinct` |
| AC-10.3 | commands | `…commands.py::test_refusals_change_nothing` |
| AC-11.1 | e2e | `test/e2e_installer/e2e_installer.py::test_fixture_repositories` |
| AC-11.2 | e2e | `e2e_installer.py::test_install_and_update` |
| AC-11.3 | e2e | `e2e_installer.py::test_edited_file`, `::test_kiro_only`, `::test_refusals` |
| AC-11.4 | ci.yml | `test/test_framework_install_ci_job.py::test_e2e_job_and_report` |
| AC-11.5 | e2e | `e2e_installer.py::test_repositories_in_tmp_checkout_unchanged` |
| UB-1 | — | CI: `test_framework_update_check.py`, `test_framework_update_check_e2e.py`, `test_framework_update_issue.py` |
| UB-2 | commands | `…commands.py::test_marker_reads_with_installed_tag` |
| UB-3 | update.txt | `…texts.py::test_step_5_merge_rules_kept` |
| UB-4 | lock | CI: `test/test_toolchain_manifest.py`, `test_toolchain_integrity.py`, `test_gate_toolchain_paths.py`; `…commands.py::test_toolchain_manifest_untouched` |

Shipped-layout checks (D6): `test/test_framework_install_layout.py::test_layout_matches_setup_prompts`, plus
`test_framework_installer_layout.py` for parsing, refusals and the rewrite.

## Residuals

- On a `core.filemode=false` clone, the engine sets the file mode but not the index bit of `.githooks/*`, which stays
  with setup Part 2.2 item d.
- setup-claude Part 12.1's "not kiro_hooks.py (Kiro only)" contradicts D7. That text belongs to the setup prompt
  (ledger row).
- `install` overwrites a file that a lock-less project already holds at a framework path, and `--plan-only` marks it
  `overwrite`. For a prompt-installed project, see #169.
- No verb changes the groups after install. A tree that appears after install makes `plan` name its files `add`.
- A tag withdrawn from the source stays in the cache.
- A future `layout.json` format is refused by an older installed engine (Operability, Recovery).
- `framework_settings._next_answer` keeps its space-splitting header read; the engine ships its own `parse_batch`
  (D9). One parser for both is a ledger row.

## User Prompts

2026-12-27, the operator:

> `/auto-work` — "Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
> `.claude/agents/issue-work-orchestrator.md` exactly."

The run selected issue #168. The issue's own prompt, quoted in its body: "use the issue intake agent to file the
issues that are open and not on the backlog".
