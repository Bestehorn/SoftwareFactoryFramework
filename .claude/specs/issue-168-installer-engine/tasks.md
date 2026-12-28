# Tasks — installer engine (issue #168)

Paths are relative to the worktree root. Engine modules are named by file in the task text, under
`src/payload/scripts/framework_installer/`. An IMPL task names the TEST tasks it pairs with.

Every TEST task inherits this rule: a test that uses the engine calls `load_installer(monkeypatch=...)` in its own
body, inside `pytest.MonkeyPatch.context()`, and a test of the shipped `layout.json` reads it there too. Neither is
loaded at module level, in a pytest fixture, or through a `monkeypatch` argument of a `@given` test.

## Wave 1 — Git runner, update texts, project check

- [x] 1.1 TEST: the shared fixtures and the git runner. Fixtures: `load_installer(*, monkeypatch)` (`syspath_prepend`
  of `src/payload/scripts` on the preamble's `pytest.MonkeyPatch.context()`, keyword-only as `load_hooklib`);
  `make_framework(tmp_path, releases)`, a bare fixture framework whose fixture `layout.json` holds an exact, a prefix,
  an `exclude`, a `group`, a `rewrite` and an `executable` row, and with a release tag on a side commit that `main`
  does not contain;
  `make_project(tmp_path, trees)` with an `origin` at a missing path and a committed `.gitignore` holding
  `__pycache__/`; `snapshot(root)` and its variant that also maps `.git/` except `.git/framework-cache/`; the
  `recording_processes` and `recording_opens` seams. Tests: `test_parse_batch_by_position` (Hypothesis over name lists
  with spaces and missing names: answers by position, `name + b" missing"` read as absent, D9's header pattern, a
  trailing LF required); `test_names_only_on_stdin` (no argv holds a `:<path>` object name, and `cat-file --batch`
  reads its names from stdin); `test_every_call_is_isolated` (every argv starts with § Git calls' prefix, every child
  `env` equals `framework_update_check.listing_env()`, nothing under `credentials/` is opened). The wave's runs include
  UB-1's `test_framework_update_check.py`, `test_framework_update_check_e2e.py` and `test_framework_update_issue.py`,
  unchanged. — Files: src/payload/test/framework_installer_fixtures.py,
  src/payload/test/test_framework_installer_git.py — Validates: AC-3.1, AC-3.4, UB-1
- [x] 1.2 TEST: `test/test_framework_install_texts.py` pins D14's sentences by site and phrase, on the folding and
  token rules of `test/test_release_install_instructions.py`: `test_update_steps_call_the_engine` (step 4 names the
  `plan --release <tag>` command and the delta-table rows; step 5 names `apply --release <tag>` in the worktree);
  `test_changed_paths_go_to_the_merge` (step 5 sends every `changed since install` path to its merge);
  `test_lockless_steps_unchanged` (step 4's inventory sentence and step 5's "delta as your worklist" sentence stay,
  scoped to the assets the lock does not record); `test_update_sections_name_the_calls` (both `## UPDATE` item 4s name
  both commands, `in the worktree` and `config/framework-lock.json`); `test_step_5_merge_rules_kept` (the
  migration-aware merge, the VERBATIM Kiro descriptors and the steering three-way sentences);
  `test_part_7_runs_the_lint_group` (setup-kiro Part 7.1's `lint` job and Part 7.2's matrix run
  `run_checks.py --group lint`, which setup-claude PART 7 takes from the Kiro standard). The wave's runs include
  `test/test_release_install_instructions.py`, `test/test_framework_update_command_texts.py`,
  `test/test_framework_update_check_texts.py` and `test/test_framework_settings_texts.py`, unchanged. — Files:
  test/test_framework_install_texts.py — Validates: AC-8.1, AC-9.1, AC-9.2, AC-9.3, AC-9.4, UB-3
- [x] 1.3 TEST: `test_run_checks.py` gains `test_framework_verify_is_a_lint_check` (`framework-verify` is a `lint`
  entry of `CHECKS`; with the lock and the engine present its argv is
  `(PY, "scripts/framework_install.py", "verify", "--offline")`; `lint` is in `GROUP_ORDER`) and
  `test_framework_verify_outcomes` (in a temp project: an engine stub that prints a path and exits 20 gives a FAIL
  whose output carries the path; a stub that prints a `left to merge` line and exits 0 gives a PASS; with the lock
  absent the check PASSes with the note; with the lock present and the engine absent it FAILs). — Files:
  src/payload/test/test_run_checks.py — Validates: AC-8.1, AC-8.2
- [x] 1.5 IMPL: (for 1.1) `__init__.py`: empty, as `github_api/__init__.py` is. `errors.py`:
  `InstallerError(message, details=None)` and `RefusedError`, `NoLockError`, `ReleaseError`, `GitCallError`,
  `WriteError` (its `details` lists the written paths). `git.py`: `IsolatedGit`
  (§ Git calls' prefix and "Process": argv list, no shell, `cwd=root`, `env=listing_env()`, stdin `DEVNULL` or the
  batch names, both streams to a `tempfile.TemporaryFile`, `GIT_TIMEOUT_SECONDS`, a `GitCallError` naming the step,
  git's exit status and its folded standard error); `ProjectGit` (`rev-parse --show-toplevel`, its own
  `rev-parse --git-common-dir` with a relative answer read against the root, `symbolic-ref --quiet --short HEAD`,
  `status --porcelain --untracked-files=normal` with `-c core.fsmonitor=false --no-optional-locks`); `parse_batch`;
  and `CacheGit`'s `--git-dir=<cache>` and its object read, `cat-file --batch` with `refs/tags/<tag>:<path>` names on
  stdin. — Files: src/payload/scripts/framework_installer/__init__.py,
  src/payload/scripts/framework_installer/errors.py, src/payload/scripts/framework_installer/git.py — Validates:
  AC-3.1, AC-3.4
- [x] 1.6 IMPL: (for 1.2) D14's sentences in `prompts/update.txt` steps 2, 4, 5 and 7 and in both orchestrators'
  `## UPDATE` item 4, inside existing items: no line opens with `<digit>. ` or `#`, no item's opening words change,
  and step 5's `STEP_5_CLAUSE`, step 7's `7. Write the marker` opening and `## UPDATE`'s `PIN`,
  `UPDATE_PROMPT_OF_TAG`, `ITEM_6_OPENING` and `PUSH_TO_BRANCH` before `FAIL_COMMAND` stay. — Files:
  prompts/update.txt, clients/claude/agents/issue-work-orchestrator.md,
  clients/kiro/agents/issue-work-orchestrator.md — Validates: AC-9.1, AC-9.2, AC-9.3, AC-9.4, UB-3
- [x] 1.7 IMPL: (for 1.3) `framework_verify_argv` and the `CHECKS` entry
  `("lint", "framework-verify", framework_verify_argv)` per D13: the note and exit 0 with no lock, the reason and
  exit 1 with the lock but no `scripts/framework_install.py`, else `verify --offline`. — Files:
  src/payload/scripts/run_checks.py — Validates: AC-8.1, AC-8.2

## Wave 2 — Path rule, digests, layout parser, the cache

- [x] 2.1 TEST: `test_framework_installer_paths.py`: Hypothesis over the path rule, under which `checked_path` refuses
  exactly the paths of § Security "Paths from tree listings and the lock" (empty, absolute or holding a `\`; an empty,
  `.` or `..` component; a `:`, a control character or a non-UTF-8 name; a `.git` or `git~1` component in any case; a
  component ending in a space or a period); `test_target_on_disk_refuses_links`, in which `target_on_disk` refuses a
  target that is a directory link and a target whose parent below the root is one, made with the host's kind of
  directory link (a junction on Windows, a symlink elsewhere). — Files:
  src/payload/test/test_framework_installer_paths.py — Validates: AC-2.2, AC-2.3
- [x] 2.2 TEST: `test_framework_installer_checksums.py`: `test_one_line_per_file` (Hypothesis over path→content maps:
  `render_checksums` gives exactly one `<hex>␠␠<path>` LF line per path, sorted by path, and `parse_checksums`
  returns the map); `test_digest_ignores_crlf` (Hypothesis: `digest(c) == digest(c with LF→CRLF)`). — Files:
  src/payload/test/test_framework_installer_checksums.py — Validates: AC-2.2, AC-3.5
- [x] 2.3 TEST: `test_framework_installer_layout.py`: `parse_layout` reads every row kind of the fixture layout and
  refuses an unknown `format`, a `claude` target outside `.claude/`, a `kiro` target outside `.kiro/`, a `shared`
  target under either, and two rows that map one install path; a prefix
  row maps every blob under it except its `exclude` names; Hypothesis over contents: `apply_rewrite` applies the
  `kiro` list as successive `bytes.replace` calls in its order (D6). — Files:
  src/payload/test/test_framework_installer_layout.py — Validates: AC-1.1, AC-1.2
- [x] 2.4 TEST: `test_framework_installer_cache.py` (`git.CacheGit`): `test_cache_is_bare`
  (`rev-parse --is-bare-repository` prints `true`, no index file, an empty `hooks-off/`); `test_working_tree_never_read`
  (after a non-bare source's working tree is edited past the tag, the cache answers the committed blobs);
  `test_fetch_only_when_tag_absent` (the seam records one fetch, from the source with R2 §1's refspecs and no `+`, for
  an uncached tag, and none for a cached one); `test_non_ancestor_tag_refused` (the side-branch tag and a tag absent
  from the source are each refused, naming the tag). — Files: src/payload/test/test_framework_installer_cache.py —
  Validates: AC-3.2, AC-3.3, AC-4.2
- [x] 2.5 IMPL: (for 2.1) `checked_path(text, what)`, and `target_on_disk(root, path)`, which reads each component below
  the root with `Path.lstat()` and refuses a symlink or, on Windows, an entry whose `st_reparse_tag` is
  `stat.IO_REPARSE_TAG_MOUNT_POINT`. — Files: src/payload/scripts/framework_installer/paths.py — Validates: AC-2.2,
  AC-2.3
- [x] 2.6 IMPL: (for 2.2) `normalised`, `digest`, `render_checksums`, `parse_checksums` (D11, § Lock and checksum file).
  — Files: src/payload/scripts/framework_installer/checksums.py — Validates: AC-2.2, AC-3.5
- [x] 2.7 IMPL: (for 2.3) `LAYOUT_FORMAT`, `LayoutRow`, `Layout`, `parse_layout`, `apply_rewrite` per D5. — Files:
  src/payload/scripts/framework_installer/layout.py — Validates: AC-1.1, AC-1.2
- [x] 2.8 IMPL: (for 2.4) `CacheGit`, beside 1.5's constructor and leaving it unchanged:
  `<git common dir>/framework-cache/<key>.git`, one per source (DL-013), made with `init --quiet --bare` and an empty
  `hooks-off/`;
  `-c core.hooksPath=<cache>/hooks-off`; the source per D8 "Source refusals" (`url_refusals`, an existing directory
  passed as `Path.resolve().as_uri()`, never printed or logged) with § Git calls' three forms replaced by `<source>`
  in a `GitCallError`; the fetch only when
  `rev-parse --verify --quiet refs/tags/<tag>^{commit}` fails, bounded by `FETCH_TIMEOUT_SECONDS`; the release check
  through `merge-base --is-ancestor` with the values of `ANCESTOR_YES` and `ANCESTOR_NO`; `ls-tree -r -z --full-tree`.
  — Files: src/payload/scripts/framework_installer/git.py — Validates: AC-3.2, AC-3.3, AC-4.2

## Wave 3 — Lock, release, project side

- [x] 3.1 TEST: `test_framework_installer_lock.py`: `test_lock_records_tag_paths_sources` (`release_tag` and `files`
  equal the fixture's literal); `test_read_lock_refuses_mismatch` (an extra checksum line, a missing one, a lock whose
  `files` key and checksum line are both `../x`, an unknown `format`, a missing file, a `left_to_merge` path that is
  not a `files` key); `test_lock_holds_no_url_or_hex` (no `://`, `@` or 40- or 64-hex run in the JSON);
  `test_render_is_byte_stable` (`json.dumps(sort_keys=True, indent=2)` plus LF, sorted `groups` and `left_to_merge`).
  `test/test_setup_prompts_gitignore.py` gains probes that the PART 3 block ignores neither lock file. — Files:
  src/payload/test/test_framework_installer_lock.py, test/test_setup_prompts_gitignore.py — Validates: AC-2.1,
  AC-2.2, AC-2.4, AC-3.5
- [x] 3.2 TEST: `test_framework_installer_release.py`: over `make_framework`, `read_release(cache, tag, trees,
  groups)` gives the `ReleaseFile`s (install path, source path, installed content, executable) of the shared rows, of
  the present trees' rows and of the chosen groups, with each row's rewrite applied and the blobs read in one batch;
  it refuses a mode `120000` or `160000` entry under a row (`ReleaseError`), a path `checked_path` refuses, a target
  named twice, a blob with CR LF, an exact `source` absent from the release and a prefix that maps no blob. — Files:
  src/payload/test/test_framework_installer_release.py — Validates: AC-1.1, AC-1.2, AC-2.3, AC-3.1
- [x] 3.3 TEST: `test_framework_installer_project.py`: `test_branch_rule` (Hypothesis over branch names: `BranchRule`
  accepts exactly D2's forms, `framework-update-<tag>` with the `--release` tag and `framework-update-<YYYYMMDD>` or
  `framework-update-<YYYYMMDD>-<N>` with a calendar date and `N` an integer of 2 or more without a leading zero);
  `Project` names the present trees and gives `state_of(path, digest)` as `missing`, `differs` or `same`, CRLF read as
  LF; `FileWriter` writes through `write_atomically`, sets 0o755 for an ls-tree mode `100755` or an `executable` row
  and 0o644 otherwise, deletes, refuses a target `target_on_disk` refuses, and lists each written path in `written`.
  — Files: src/payload/test/test_framework_installer_project.py — Validates: AC-5.3, AC-5.5
- [x] 3.4 IMPL: (for 3.1) `LOCK_PATH`, `CHECKSUM_PATH`, `LOCK_FORMAT`, the `FIELD_*` constants, `Lock`, `read_lock` with
  § Lock and checksum file's refusals, `render_lock`. — Files: src/payload/scripts/framework_installer/lock.py —
  Validates: AC-2.1, AC-2.2, AC-2.4, AC-3.5
- [x] 3.5 IMPL: (for 3.2) `ReleaseFile` and `read_release` per § Data flow "The target" and D11. — Files:
  src/payload/scripts/framework_installer/release.py — Validates: AC-1.1, AC-1.2, AC-2.3, AC-3.1
- [x] 3.6 IMPL: (for 3.3) `Project`, `BranchRule`, `FileWriter` (D2, D12). — Files:
  src/payload/scripts/framework_installer/project.py — Validates: AC-5.3, AC-5.5

## Wave 4 — Plan categories and verify reports

- [x] 4.1 TEST: `test_framework_installer_planning.py`: `test_categories_match_clauses` (Hypothesis over locked
  entries × file states `same`/`differs`/`missing` × target entries kept, changed, dropped and added × project files at
  added paths: every path `make_plan` names satisfies exactly its category's AC-4.5 clause, written as predicates, and
  the entries are ordered by category, then path); `test_unchanged_paths_unnamed` (in the same run, an unnamed path
  satisfies AC-4.6's predicate, and every path that satisfies no category predicate is unnamed). — Files:
  src/payload/test/test_framework_installer_planning.py — Validates: AC-4.5, AC-4.6
- [x] 4.2 TEST: `test_framework_installer_verifying.py`: `test_offline_report` (Hypothesis over file states and
  `left_to_merge` subsets: the `missing`/`differs` lines are the paths that are missing or differ and are not listed,
  the `left to merge` lines are those that are listed, and the report is drift exactly when the first set is
  non-empty); `test_crlf_not_named` (Hypothesis: a file equal to its recorded content except for CRLF is never named);
  `test_release_report` (an entry whose source path or digest is not the given `ReleaseFile`'s is named
  `release differs`, and an entry that equals its `ReleaseFile` is not named). — Files:
  src/payload/test/test_framework_installer_verifying.py — Validates: AC-6.1, AC-6.3,
  AC-6.4
- [x] 4.3 IMPL: (for 4.1) `Category`, `PlanEntry`, `Plan`, `make_plan(lock, states, target)` per § Data flow
  "`make_plan`". — Files: src/payload/scripts/framework_installer/planning.py — Validates: AC-4.5, AC-4.6
- [x] 4.4 IMPL: (for 4.2) `VerifyReport`, `check_offline(lock, project)` and `check_release(lock, release_files)`, which
  reports `release differs` for an entry whose source path or recorded digest is not the release's. — Files:
  src/payload/scripts/framework_installer/verifying.py — Validates: AC-6.1, AC-6.3, AC-6.4

## Wave 5 — install, verify, status and the command line

- [x] 5.1 TEST: `test_framework_installer_commands.py`, through `cli.main(argv=...)` in-process and the entry script
  as a child, each test with the oracle § Correctness Properties gives its criterion:
  `test_install_writes_each_tree_mix`, `test_install_writes_only_present_trees`,
  `test_install_writes_one_marker_per_tree`, `test_install_plan_only_writes_nothing`,
  `test_install_refuses_lock_or_no_tree`, `test_install_refuses_non_release`, `test_install_git_calls_are_isolated`,
  `test_sha256sum_check_reports_ok`, `test_marker_reads_with_installed_tag`, `test_verify_offline_no_process_no_socket`,
  `test_verify_online_names_release_mismatch`, `test_verify_no_lock`, `test_verify_statuses_distinct`,
  `test_status_prints_tag_and_paths`, `test_status_reads_only_lock`, `test_status_no_lock`,
  `test_toolchain_manifest_untouched`. The wave's runs include UB-4's `test/test_toolchain_manifest.py`,
  `test/test_toolchain_integrity.py` and `test/test_gate_toolchain_paths.py`, unchanged. — Files:
  src/payload/test/test_framework_installer_commands.py — Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-1.5,
  AC-1.6, AC-1.7, AC-2.3, AC-6.2, AC-6.4, AC-6.5, AC-7.1, AC-7.2, AC-7.3, AC-10.2, UB-2, UB-4
- [x] 5.2 TEST: `test_framework_installer_git.py::test_redirecting_variables_ignored`: with `GIT_DIR` and
  `GIT_WORK_TREE` set to a decoy repository (`monkeypatch.setenv`), `install` reads the fixture and writes the
  project, the decoy is unchanged and every argv carries the prefix. — Files:
  src/payload/test/test_framework_installer_git.py — Validates: AC-3.4
- [x] 5.3 IMPL: (for 5.1, 5.2) `commands.py`: `Command`, `InstallCommand`, `VerifyCommand`, `StatusCommand` (the
  source per D8 "Source": `--source`, else `update.source_url` through `read_settings`, else "no framework source";
  D8 "Order"; `install` per § Data flow, with `--plan-only`'s `write`/`overwrite` lines, `--group` and the lock JSON
  written last; `verify` and `status` per § Data flow). `cli.py`: the `EXIT_*` constants of D10, `build_parser`,
  `main(argv=None)`, results through `sys.stdout.write`. `framework_install.py`: its own directory on `sys.path`,
  `logging.basicConfig` as the `__main__` block of `framework_update_check.py` sets it, exit with `main()`'s status.
  — Files: src/payload/scripts/framework_installer/commands.py, src/payload/scripts/framework_installer/cli.py,
  src/payload/scripts/framework_install.py — Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-1.5, AC-1.6, AC-1.7,
  AC-2.3, AC-3.4, AC-6.2, AC-6.4, AC-6.5, AC-7.1, AC-7.2, AC-7.3, AC-10.2, UB-2, UB-4

## Wave 6 — plan, apply and the shipped layout

- [x] 6.1 TEST: `test_framework_installer_commands.py` gains, each with the oracle § Correctness Properties gives its
  criterion: `test_plan_refuses_non_tag`, `test_plan_refuses_older_tag`, `test_plan_refuses_without_lock`,
  `test_plan_writes_nothing`, `test_plan_git_calls_are_isolated`, `test_apply_follows_plan`,
  `test_apply_lock_records_target_and_left_to_merge`, `test_apply_refusals` (a modified, a staged and an untracked
  file, the last under `status.showUntrackedFiles=no`; `main`; another release's branch; a detached HEAD),
  `test_apply_commits_nothing`, `test_apply_error_names_written_paths`, `test_exit_statuses_per_verb` (its git failure
  a fetch from an existing directory, whose name holds a space, that is not a git repository) and
  `test_refusals_change_nothing`. — Files: src/payload/test/test_framework_installer_commands.py — Validates: AC-4.1,
  AC-4.3, AC-4.4, AC-4.7, AC-4.8, AC-5.1, AC-5.2, AC-5.3, AC-5.4, AC-5.5, AC-10.1, AC-10.3, UB-3
- [x] 6.2 TEST: `test/test_framework_install_layout.py::test_layout_matches_setup_prompts` parses the shipped
  `layout.json` and checks the five points of § Testing Strategy "Shipped layout": the `claude` rows against
  `LAYOUT`'s `.claude/` rows, `ruff.toml` excluded; the `kiro` rows against the glossary's Kiro layout; the `kiro`
  rewrite against setup-kiro `### 8A.1`'s `sed` program; the `shared` rows against D6's, with D6's `group` and
  `executable` values and `toolchain_manifest.install_path(source=...)`'s targets; every row against `git ls-files`.
  — Files: test/test_framework_install_layout.py — Validates: AC-1.1
- [x] 6.3 IMPL: (for 6.1) `PlanCommand` and `ApplyCommand` in `commands.py` per § Data flow `plan` and `apply` (D8
  "Order", D2's branch and the clean tree checked before any write, the checksum file before the lock JSON, no marker,
  `WriteError` naming the written paths), and their parsers in `cli.py`, whose `main` imports every engine module
  before the first write (D4). — Files: src/payload/scripts/framework_installer/commands.py,
  src/payload/scripts/framework_installer/cli.py — Validates: AC-4.1, AC-4.3, AC-4.4, AC-4.7, AC-4.8, AC-5.1,
  AC-5.2, AC-5.3, AC-5.4, AC-5.5, AC-10.1, AC-10.3, UB-3
- [x] 6.4 IMPL: (for 6.2) `layout.json` with `format`, the `kiro` rewrite and D6's rows. — Files:
  src/payload/scripts/framework_installer/layout.json — Validates: AC-1.1

## Final

- [x] F.1 TEST: `test/test_framework_install_ci_job.py::test_e2e_job_and_report` asserts, through
  `test_forge_suite_layout`'s `read_workflow`, `job_named`, `needs_of` and `run_commands`, the `installer-e2e` job's
  matrix `os: [ubuntu-latest, windows-latest]`, its `fail-fast: false`, its one command
  `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` and the report's `installer-e2e` guard; the
  expected `needs` of `test/test_forge_suite_layout.py::test_the_report_judges_the_forge_job` gains `installer-e2e`
  (job name, command and paths of F.1 to F.3 amended by DL-011). — Files:
  test/test_framework_install_ci_job.py, test/test_forge_suite_layout.py — Validates: AC-11.4
- [x] F.2 E2E: `test/e2e_installer/e2e_installer.py` per § Testing Strategy "End-to-end (AC-11)": the framework fixture
  (`v2000.01.01` to `v2000.01.04`, committed and tagged with `UpdateProject.identity`'s options, pushed into a
  temporary bare `framework.git`), the Claude-only, Kiro-only and dual projects, `install` from the checkout's
  `src/payload/scripts/framework_install.py` and every later step from the project's installed
  `scripts/framework_install.py`, the checksum oracle and the repository check, in `test_fixture_repositories`,
  `test_install_and_update`, `test_install`, `test_checksums_match_release`, `test_edited_file`, `test_kiro_only`,
  `test_refusals` and `test_repositories_in_tmp_checkout_unchanged`. The `installer-e2e` job of
  `.github/workflows/ci.yml` (task F.3) runs it through `python scripts/run_tests.py --workers 1 test/e2e_installer -o
  addopts=` on `ubuntu-latest` and `windows-latest` for every pull request. — Files:
  test/e2e_installer/e2e_installer.py — Validates: AC-2.3, AC-3.5, AC-11.1, AC-11.2, AC-11.3,
  AC-11.5
- [x] F.3 IMPL: (for F.1) the `installer-e2e` job of `.github/workflows/ci.yml` per § Testing Strategy "The CI job"
  (`strategy.fail-fast: false`, the matrix, `actions/checkout@v4` with `persist-credentials: false`,
  `actions/setup-python@v5` with Python 3.10, `pip install -e ".[dev]"`, one check command), the report's `needs` and
  its two verdict lines before `cat verdict.txt`, and the header comment; `test/e2e_installer/pytest.ini`, a
  `[pytest]` section holding `python_files = e2e_*.py`, as `test/forge/pytest.ini`, with no `conftest.py` beside it
  (D15). — Files: .github/workflows/ci.yml, test/e2e_installer/pytest.ini — Validates: AC-11.4
