"""Tests of the installer engine's verbs and command line, ``framework_installer.commands`` and
``framework_installer.cli`` with the entry script ``framework_install.py`` (issue #168, ``tasks.md`` tasks 5.1 and
6.1; AC-1.1 to AC-1.7, AC-2.3, AC-4.1, AC-4.3, AC-4.4, AC-4.7, AC-4.8, AC-5.1 to AC-5.5, AC-6.2, AC-6.4, AC-6.5, AC-7.1
to AC-7.3, AC-10.1 to AC-10.3, UB-2 to UB-4; design § Data flow, D2, D4, D8, D10 and § Correctness Properties).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as
``test_framework_installer_release.py`` loads it. The engine is loaded by ``load_engine(patch=...)``, which calls
``load_installer(monkeypatch=...)``, in each test's own body inside its ``pytest.MonkeyPatch.context()``, never at
module level or in a pytest fixture (the ``tasks.md`` preamble). ``cli.py`` is the first engine module each test
imports, so a missing ``cli.py`` fails each test on that assertion; a test that runs the entry script asserts it is a
file first. Each name a test reads is asserted defined before it is read. Every project and framework is built before
any recording block, since the fixtures' own git calls start processes too. The helpers are module-level so that task
6.1's ``plan`` and ``apply`` rows reuse them. Those rows load the engine through ``load_update_engine(patch=...)``,
which asserts ``commands.PlanCommand`` and ``commands.ApplyCommand`` defined right after ``cli`` (design
§ Components), so a checkout without task 6.3's verbs fails each of them on that assertion, whether or not task 5.3's
verbs are there. Their Hypothesis property is a ``@given`` function defined in the test's body after the load (the
pattern of ``test_framework_installer_project.py::test_branch_rule``).

How the tests drive the engine (``Engine.run``): in process, ``cli.main(argv=[...])`` from the project root, with
``sys.stdout`` and ``sys.stderr`` replaced and a handler on the root logger for the reasons; as a child,
``sys.executable`` runs ``src/payload/scripts/framework_install.py`` from the project root through
``fx.run_bounded``. The ``Outcome`` holds the exit status, what went to standard output, and the reasons (the log
records in process, standard error for the child).

The interface these tests fix for task 5.3 (design § Components names the symbols, D10 the statuses, § Data flow the
lines; where the spec leaves a line's exact text open, only what it fixes is asserted):

* ``cli.main(argv=None)`` runs one verb with the current directory as the project root (§ Data flow "The root") and
  returns its exit status as an ``int``. Its results go to ``sys.stdout``, looked up at each write; its reasons go
  through ``logging`` to a logger that propagates to the root logger (D10).
* ``cli``'s D10 constants: ``EXIT_SUCCESS`` 0, ``EXIT_ERROR`` 1, ``EXIT_USAGE`` 2, ``EXIT_DRIFT`` 20,
  ``EXIT_NO_LOCK`` 21, ``EXIT_REFUSED`` 22.
* ``framework_install.py <verb> ...``, run from the project root, exits with ``main()``'s status, its reasons on
  standard error (D4, D10).
* The verbs and options (requirements; D8 "Source"; D14; design § Operability "Running it"):
  ``install --release TAG --source SOURCE [--group NAME]... [--plan-only]``; ``verify [--offline] [--source SOURCE]``,
  where ``--source`` serves the release check of ``verify`` without ``--offline`` (D8 "Source"); ``status``.
* ``install`` writes exactly the framework files of the shared rows, of the present trees and of the chosen groups,
  one marker per present tree, ``config/framework-lock.sha256`` and ``config/framework-lock.json``, and nothing else
  outside ``.git/``. The marker is one line, ``<release commit> <UTC date as YYYY-MM-DD> <tag>`` and a line feed
  (UB-2; ``prompts/update.txt`` ``## Task`` step 7 names the date's form). The lock JSON holds ``release_tag``,
  ``groups`` (sorted), ``files`` (install path to source path) and ``left_to_merge`` (empty after an install); the
  checksum file is one ``<sha256>␠␠<path>`` LF line per framework file, sorted by path (§ Lock and checksum file).
* ``install --plan-only`` prints one line per path ``install`` would write (each framework file, both lock files and
  each marker) and nothing else: ``write``, or ``overwrite`` where a file is there already, one separator (a TAB, as
  ``plan`` separates, or a space) and the path (§ Data flow ``install`` step 3).
* ``verify`` prints one line per path it names and nothing else: ``missing``, ``differs``, ``left to merge`` or
  ``release differs``, one separator (a TAB or a space) and the path (§ Data flow ``verify --offline``, ``verify``;
  § Operability "Logs"). Without a lock it exits 21 and its reasons carry the message of the ``errors.NoLockError``
  that ``lock.read_lock`` raises; with a lock ``read_lock`` refuses, it exits 1 (AC-10.2).
* ``status`` prints the tag line, which holds the lock's release tag as one whitespace-separated field, then each
  install path of the lock's ``files``, sorted, one per line, and nothing else. It opens the lock JSON and no other
  file (AC-7.2's oracle), so it does not read the checksum file.

The interface the rows of task 6.1 fix for task 6.3 (§ Data flow ``plan``, ``make_plan`` and ``apply``; D2, D8, D10;
D14 names the options):

* ``plan --release TAG [--source SOURCE]`` reads the target for the present trees and the lock's groups and prints one
  line per path it names and nothing else: the category, a TAB and the path, the categories ``replace``, ``add``,
  ``remove`` and ``changed since install`` in that order and the paths of each sorted (§ Data flow ``plan`` step 4).
  It writes no file outside the bare cache (AC-4.7). Its refusals exit 22 with a reason (D10): a tag
  ``release_tag_key`` rejects, named, with no git process started (D8 "Order"); a tag that orders before the lock's,
  naming both; no lock; a tag that is no release (AC-4.2). A tag equal to the lock's is planned.
* ``apply --release TAG [--source SOURCE]``, run from the root of a worktree on one of D2's branches
  (``framework-update-<TAG>``, ``framework-update-<YYYYMMDD>``, ``framework-update-<YYYYMMDD>-<N>``) whose
  ``status --porcelain --untracked-files=normal`` prints nothing, deletes the ``remove`` paths, writes the ``replace``
  and ``add`` paths with the target's content, leaves each ``changed since install`` path as it is, and writes
  ``config/framework-lock.sha256`` and ``config/framework-lock.json`` for the target: ``files`` and the digest of
  every target file, the lock's groups, and ``left_to_merge`` the target paths ``plan`` names ``changed since
  install`` (AC-5.2). It writes no marker, commits nothing and changes no ref and no index (AC-5.4). It refuses with
  exit 22, writing nothing, on another branch, a detached HEAD or a tree that is not clean (AC-5.3), and for ``plan``'s
  reasons. A failure after its first write exits 1, its reasons naming every path written before it (AC-5.5).
* A git failure exits 1 with one reason line that names the step (``fetch --no-auto-gc --no-tags --quiet`` for the
  fetch, § Git calls "Calls") and carries git's standard error folded to one line, each form of the source in it
  replaced by ``<source>`` (§ Git calls "Process"); the output holds the source in none of those forms (AC-10.1).

Rows:

* ``test_install_writes_each_tree_mix`` (AC-1.1): for the Claude-only, Kiro-only and dual mixes, each without and with
  the ``github`` group, half in process and half through the entry script, the written paths and each one's bytes
  equal the fixture's literal, the Kiro rewrite applied, and the lock files are the release's.
* ``test_install_writes_only_present_trees`` (AC-1.2): a Kiro-only install leaves no ``.claude/`` and a Claude-only
  one no ``.kiro/``, while each writes its own tree.
* ``test_install_writes_one_marker_per_tree`` (AC-1.3): each present tree's marker is one line of the tag's commit,
  the UTC date read before or after the call, and the tag; an absent tree has none; ``installed_tag`` reads the tag.
* ``test_install_plan_only_writes_nothing`` (AC-1.4): ``--plan-only`` prints exactly the paths a real install writes
  in a twin project, ``overwrite`` for the one file already there, and leaves ``snapshot_with_git`` unchanged.
* ``test_install_refuses_lock_or_no_tree`` (AC-1.5): a second install over a lock, and an install with no tree, exit
  22 with the ``snapshot`` unchanged.
* ``test_install_refuses_non_release`` (AC-1.6): ``main``, ``v2026.13.01``, the side-branch tag and a tag the source
  lacks each exit 22 naming the tag, the ``snapshot`` unchanged.
* ``test_install_git_calls_are_isolated`` (AC-1.7): every git process carries § Git calls' prefix, the child mapping
  of ``listing_env()``, the root as its directory, no shell; the source appears only as a fetch's repository; the
  project's ``origin`` never appears; nothing under ``credentials/`` is opened.
* ``test_sha256sum_check_reports_ok`` (AC-2.3): after an install, a GNU-format reader of the test's own, independent
  of ``checksums.parse_checksums``, finds every line ``OK``; so does ``sha256sum --check`` where it is on PATH, which
  it must be on Linux.
* ``test_marker_reads_with_installed_tag`` (UB-2): ``marker_text_tag`` reads each marker's tag and ``installed_tag``
  the project's, for a Kiro-only and a dual install of different tags.
* ``test_verify_offline_no_process_no_socket`` (AC-6.2): with ``subprocess.run``, ``subprocess.Popen`` and
  ``socket.socket`` replaced by functions that raise, ``verify --offline`` names the edited and the deleted file and
  exits 20, opening only the lock files and the recorded paths.
* ``test_verify_online_names_release_mismatch`` (AC-6.4): with one entry's file and digest edited alike, ``verify
  --offline`` names nothing and exits 0; ``verify`` names it ``release differs`` and exits 20, every git process
  isolated.
* ``test_verify_no_lock`` (AC-6.5): without a lock, ``verify`` with and without ``--offline`` exits 21 with
  ``read_lock``'s no-lock message, writing nothing.
* ``test_verify_statuses_distinct`` (AC-10.2): through the entry script ``verify --offline`` exits 21 with no lock, 0
  after an install, 20 after an edit and 1 with a corrupt lock JSON; the four ``cli`` constants are D10's and
  distinct.
* ``test_status_prints_tag_and_paths`` (AC-7.1): in process and through the entry script, the tag line, then the
  sorted install paths.
* ``test_status_reads_only_lock`` (AC-7.2): with the patching of AC-6.2, ``status`` exits 0, opening the lock JSON
  alone.
* ``test_status_no_lock`` (AC-7.3): without a lock, ``status`` exits 21 with a reason, writing nothing.
* ``test_toolchain_manifest_untouched`` (UB-4): ``LOCK_PATH`` and ``CHECKSUM_PATH`` are D1's files, not
  ``config/toolchain.json``, and ``install``, ``verify --offline`` and ``verify`` never open a decoy
  ``config/toolchain.json``, which stays unchanged.

The rows of task 6.1, each over a dual project with the older release installed with the ``github`` group (the newer
one for AC-4.3), the install committed and, for an update, the project's edits committed, ``apply`` running in a linked
worktree of it:

* ``test_plan_refuses_non_tag`` (AC-4.1): Hypothesis over strings ``release_tag_key`` rejects, passed as
  ``--release=<string>``: ``plan`` exits 22 naming the string, with no git process started.
* ``test_plan_refuses_older_tag`` (AC-4.3): with the newer release locked, ``plan`` of the older one exits 22 naming
  both tags, the ``snapshot`` unchanged; ``plan`` of the lock's own tag exits 0 and names no path.
* ``test_plan_refuses_without_lock`` (AC-4.4): without a lock, ``plan`` exits 22 with a reason, the ``snapshot``
  unchanged.
* ``test_plan_writes_nothing`` (AC-4.7): in process and through the entry script, ``plan`` prints the fixture's
  literal plan of a state with a path in each category, and the ``snapshot`` is unchanged.
* ``test_plan_git_calls_are_isolated`` (AC-4.8): every git process of a ``plan`` and of a ``plan`` that fetches is an
  isolated call, as AC-1.7's row judges ``install``'s.
* ``test_apply_follows_plan`` (AC-5.1, UB-3): in a clean ``framework-update-<tag>`` worktree whose state puts a path
  in each category, ``apply`` writes the ``replace`` and ``add`` files with the target's bytes, deletes the ``remove``
  paths and leaves the ``changed since install`` files byte-identical, changing exactly those paths and the lock
  files, which name the target; the paths are those ``plan`` prints for the same state.
* ``test_apply_lock_records_target_and_left_to_merge`` (AC-5.2): after ``apply``, the checksum file holds the target
  digest of every target file, the changed ones included, and ``left_to_merge`` is the target paths ``plan`` named
  ``changed since install``, a changed path the target drops left out.
* ``test_apply_refusals`` (AC-5.3): a modified, a staged and an untracked file (the last under
  ``status.showUntrackedFiles=no`` in the project's config) on branches D2 accepts, ``main``, another release's branch
  and a detached HEAD each exit 22 with a reason, the ``snapshot`` unchanged.
* ``test_apply_commits_nothing`` (AC-5.4): ``apply`` leaves HEAD, every ref and the index as they were; the seam
  shows no ``commit``, ``push`` or remote call, the prefix and ``listing_env()`` on every git process, never the
  project's ``origin``, and nothing opened under ``credentials/``.
* ``test_apply_error_names_written_paths`` (AC-5.5): with ``framework_settings.write_atomically``, through which
  ``FileWriter`` writes, failing on the third write, ``apply`` exits 1 and its reasons name both paths written before.
* ``test_exit_statuses_per_verb`` (AC-10.1): a table over the verbs: each success exits 0; each refusal exits 22 with
  a reason line; each git failure, a fetch from an existing directory whose name holds a space and that is not a git
  repository, exits 1 with one reason line that names the step and carries git's message (the test's own fetch
  computes it), and the output holds the source in none of § Git calls' forms.
* ``test_refusals_change_nothing`` (AC-10.3): every refusal of ``plan``, ``apply`` and ``install`` above leaves the
  ``snapshot``, both lock files and every marker as they were.

Issue #170 (task 3.3; design D5, D9, D10, D11): every assertion on the lock JSON's members gains ``classes``, each
file's class, ``managed`` for a release whose rows give none (``lock_failures``, ``update_lock_failures``; UB-10). A
test records a ``project`` path or a structured path by editing the lock JSON, as a project that commits its lock may
(``record_project``, ``record_structured``). The rows, over ``fx.CLASSED_RELEASE`` and its successor
``fx.CLASSED_LATER_RELEASE``:

* ``test_install_records_a_class_per_file`` (AC-1.1, AC-1.2, UB-4): an install of a release whose rows give no class
  and of the classed release writes #168's paths, contents and checksum file, and a lock JSON that is #168's members
  plus ``classes`` and nothing else, in its bytes as D1 renders them.
* ``test_install_keeps_an_existing_seeded_file`` (AC-5.1): a seeded file the project holds is left byte for byte and
  recorded with the release's source, digest and the class ``seeded``.
* ``test_verify_skips_merged_structured_seeded_project`` (UB-6): changed merged, seeded, project and structured files
  leave ``verify --offline`` and ``verify`` with a source at exit 0, naming nothing.
* ``test_own_records_project_and_reason`` (AC-5.3): ``own <path> --reason <text>`` of a ``files`` path and of a
  structured path changes the lock JSON alone, to the lock before with the class ``project`` and the reason, prints
  nothing, starts no process and exits 0.
* ``test_own_refusals`` (AC-5.4): no lock, a path the lock does not record or the path rule refuses, an empty and a
  blank text each exit 22 with a reason, the ``snapshot`` unchanged.
* ``test_plan_acts_by_locked_class`` (AC-1.1 to AC-1.3): a changed file the lock records ``merged`` and the target row
  gives no class is ``merge``, printed after ``remove``; the lock ``apply`` writes gives it ``managed``.
* ``test_apply_skips_seeded_and_project_files`` (AC-5.1, AC-5.2): ``plan`` names no present seeded file and no project
  file, whatever the target holds; ``apply`` leaves each byte for byte.

Issue #170 task 4.1 (design D7, D8, D9, D10), each an update from ``fx.CLASSED_RELEASE`` to ``fx.CLASSED_LATER_RELEASE``
whose plan, files and lock are literals: ``LATER_PLAN`` is the plan of an untouched install, and ``later_lock_failures``
judges the lock ``apply`` writes against D10's members as D1 renders them. A test records overlays by editing the lock
JSON in D7's "Recording" shape (``record_overlays``), and Kiro's backups as committed files beside the descriptor
(``BackupCase``, D8):

* ``test_apply_keeps_project_class_and_reason`` (AC-1.2, D9 "Project"): a ``files`` path recorded ``project`` that the
  target installs keeps its class and reason in the lock ``apply`` writes; the record of one the target drops is gone.
  A structured ``CLAUDE.md`` recorded ``project`` keeps its class, its reason and its ``framework_entries`` record,
  whether the target's ``structured`` member names it or not (task 5.1).
* ``test_project_gates_and_hooks_config_survive`` (UB-2): a project's own gate and its ``hooks.config.json`` are byte
  for byte as they were after ``install``, ``plan`` and ``apply``.
* ``test_apply_restores_a_kiro_rewrite`` (AC-6.1): a rewritten descriptor whose newest backup matches its recorded
  digest is ``replace`` and gets the target's bytes; every backup stays as it was.
* ``test_tolerant_without_matching_backup_is_managed`` (AC-6.2, UB-7): a rewritten descriptor whose newest backup is
  missing or does not match is ``changed since install``, left as it was and in ``left_to_merge``.
* ``test_apply_applies_overlays`` (AC-7.2): overlays apply in the lock's order after the row's rewrite; ``apply`` writes
  the overlaid literal bytes and keeps the overlays; ``verify`` with the source then exits 0 and names no path.
* ``test_overlay_that_does_not_apply_leaves_the_path`` (AC-7.3): each of D7's three overlays that do not apply makes
  its path ``changed since install``, left byte for byte; a present seeded file stays unnamed.

Issue #170 task 5.1 (design D4, D6, D10): ``classed_update`` takes the installed and the target tag, the structured
paths to record (``record_structured``) and the files whose recorded digest an earlier ``apply`` changed
(``edit_entry``). The merge rows update from ``fx.MERGING_RELEASE`` to its successor, whose merged ``tool.py``
differs in its last line; the union rows update from ``fx.CLASSED_RELEASE`` to its structured successor
``fx.STRUCTURED_LATER_RELEASE`` or to ``fx.CLASSED_LATER_RELEASE``, whose layout names no structured file. Each file's
bytes after ``apply`` are the module's literals, and ``apply`` prints ``conflict``, a TAB and the path for each conflict
and nothing else:

* ``test_apply_merges_a_merged_file`` (AC-3.2): the literal clean merge; and for a merged file whose recorded digest
  includes a ``replace`` overlay, changed on both sides, both changes and the replacement.
* ``test_apply_leaves_a_conflict`` (AC-3.3): the file byte for byte, its ``conflict`` line, the path in
  ``left_to_merge``.
* ``test_apply_conflict_when_base_is_not_recorded`` (AC-3.3, D6): the same, for an overlay recorded for a merged file
  the project had already changed.
* ``test_apply_unions_structured_files`` (AC-4.1 to AC-4.3): the literal union of each of D3's three files, the
  target's identities in ``framework_entries``, an entry removed only when own and dropped; a structured path the
  target no longer carries loses its own entries and leaves no record.
* ``test_apply_leaves_a_customised_structured_file`` (AC-4.2): a tailored ``## Always`` section and settings that are
  not JSON are ``changed since install``, byte for byte, in ``left_to_merge``, with the target's identities recorded.
* ``test_merge_git_calls_are_isolated`` (UB-8): a merging ``apply`` starts ``git merge-file``, every git process
  isolated, nothing committed, pushed or fetched from the project's remote.
* ``test_project_copy_of_a_missing_structured_file_is_none`` (AC-4.2; verify-01 F-2, mutant K1): in process,
  ``commands.project_copy`` gives None for each structured path with no file, each copy's bytes, and ``b""`` for an
  empty copy.

Issue #171 (``tasks.md`` task 3.2; AC-3.2, AC-3.4, AC-5.2, UB-4; design D1, D5 and D6) adds ``--rollback`` to ``plan``
and ``apply``. The interface its rows fix for task 3.4:

* ``plan --release TAG --rollback [--source SOURCE]`` prints the plan from the lock's release to ``TAG`` as ``plan``
  prints one, then one line ``hold``, a TAB and the lock's release tag, and writes nothing (#168 AC-4.7).
* ``apply --release TAG --rollback [--source SOURCE]`` writes the lock ``apply`` writes (#168 AC-5.2), whose
  ``held_releases`` member holds the lock's release tag beside the lock's holds newer than ``TAG`` (D5, D6).
* With ``--rollback``, a ``TAG`` that does not order before the lock's release tag exits 22 and writes nothing
  (AC-3.4); without it, ``plan`` keeps #168's order check (UB-4, ``test_plan_refuses_older_tag``).
* ``apply`` without ``--rollback`` writes, of the lock's holds, exactly those newer than ``TAG`` (AC-5.2).

Rows of #171, each over a dual project with a release installed with the ``github`` group and the install committed:

* ``test_plan_rollback_names_hold`` (AC-3.2): with the newer release locked, ``plan --release <older> --rollback``, in
  process and through the entry script, prints the plan from the newer release to the older one built from
  ``fx.INSTALLED``, then ``hold``, a TAB and the newer tag, and leaves the ``snapshot`` unchanged.
* ``test_apply_rollback_writes_hold`` (AC-3.2, UB-5): through the entry script, in a clean worktree on a hand-run
  branch, ``apply --release <older> --rollback`` follows that plan and writes the older release's lock, whose
  ``held_releases`` is the newer tag alone and whose checksum file has no line for it.
* ``test_rollback_option_refuses_a_tag_not_older`` (AC-3.4, UB-4): with the older release locked, ``plan --rollback``
  and ``apply --rollback`` of the lock's own tag and of the newer tag each exit 22 with a reason, the ``snapshot``,
  both lock files and every marker unchanged; ``plan`` of both tags without ``--rollback`` exits 0.
* ``test_apply_keeps_newer_holds_only`` (AC-5.2, D6): a lock of the older release holding a tag before the newer
  release, the newer tag itself and a tag after it, which ``verify --offline`` accepts; ``apply`` of the newer release
  writes a lock holding the tag after it alone.
* ``test_apply_rollback_keeps_newer_holds`` (AC-5.2 with ``--rollback``): a lock of the newer release holding a tag
  before the older release and a tag after the newer one; ``apply --release <older> --rollback`` writes a lock
  holding the newer tag and the tag after it, in tag order.

Issue #171 ``tasks.md`` task 4.1 (AC-3.1, AC-3.3, UB-3; design D4 and § Correctness Properties) adds the verb
``rollback``. The interface its rows fix for task 4.3:

* ``rollback --merge COMMIT``, run from the root of a worktree, is ``commands.RollbackCommand``; each row asserts that
  name defined after building its fixtures and before its first ``rollback``, so it fails on that assertion until the
  verb exists. ``COMMIT`` is lower-case hexadecimal digits.
* For an update merge ``M`` that ``HEAD`` (``H``) contains, whose release is the working tree's lock's, on a branch D2
  accepts for the release of ``M``'s first parent, in a clean tree, it makes one commit on the branch whose parent is
  ``H``, whose tree is the one ``git revert --no-commit -m 1 M`` gives but for the two lock files, and whose lock files
  are those of ``M^1`` with ``held_releases`` the tags of ``H``'s holds, ``M^1``'s holds and ``M``'s tag newer than
  ``M^1``'s tag. Its subject is ``Roll back framework release <tag>``; its body holds ``This reverts commit <M>,
  reversing changes made to <M^1>.`` and ``The lock holds <tag>.``. It prints ``rolled back <tag> on <branch> at
  <commit>``, the commit in full, exits 0, and starts no ``push``, ``fetch``, ``pull``, ``remote`` or ``ls-remote``,
  every git call isolated as AC-1.7's row judges ``install``'s.
* Each refusal before the revert exits 22 with a reason of its own and leaves ``repository_state`` and ``fx.snapshot``
  as they were; a ``--merge`` value that is not lower-case hexadecimal and a project without a lock start no git
  process (D4 steps 1 and 2). A revert that conflicts outside the lock files exits 22 naming the path. Any other
  failure after the revert began exits 1 after ``git reset --hard --quiet <H> --``, which leaves ``fx.snapshot``,
  ``REVERT_HEAD`` and every member of ``repository_state`` but the index file as they were; when that reset fails too,
  the reasons name both failures and that command, ``H`` in full.
* Neither ``rollback`` nor ``apply --rollback`` deletes or moves a tag of the project or of its bare cache (UB-3).

Each rollback row's project takes the values ``fx.GitFixture.identity`` names into its own config through ``git
config`` (``core.hooksPath`` the fixture's empty hooks directory, or the refusing hook's), so no setting of this host
decides the engine's revert, reset and commit. Its update merge is ``apply`` of the release in a worktree on
``framework-update-<tag>``, committed and merged into ``main`` with ``--no-ff``.

* ``test_rollback_commits_revert_and_hold`` (AC-3.1): the commit, its tree against the fixture's own ``git revert``,
  its lock files, its message, the printed line, a clean tree and the git calls, as above.
* ``test_rollback_after_rollback_keeps_both_holds`` (AC-3.1): over ``OLDER_TAG``, ``NEWER_TAG`` and
  ``fx.THIRD_RELEASE``, rolling back the later merge and then the earlier one leaves the lock of the earlier merge's
  first parent holding both later tags.
* ``test_rollback_keeps_first_parent_holds`` (AC-3.1): the older release's lock on ``main`` holds a tag before it and
  ``v2000.01.02.1``, which the update merge's lock does not hold; the rollback's lock holds ``v2000.01.02.1`` and the
  newer tag.
* ``test_rollback_refusals_leave_the_tree`` (AC-3.3): an upper-case id and ``HEAD``, no lock, an id that names no
  commit, a commit that is no merge, a merge ``HEAD`` does not contain, a merge that is no update merge, a release
  other than the lock's, ``main``, the merge's own release branch, a detached ``HEAD`` and a tree that is not clean.
* ``test_rollback_refuses_merges_without_lock_or_release`` (AC-3.3): over a ``main`` that merged a project file before
  any install, then the install's branch, then a lock recording ``v2026.13.01``, then a project change: a merge that
  holds no lock, a merge whose first parent holds none, a merge whose lock records no release tag, a merge that is no
  update merge, and a worktree on a branch with no commit, whose ``HEAD`` names none.
* ``test_rollback_conflict_restores`` (AC-3.3): a revert that conflicts on ``scripts/tool.py``.
* ``test_rollback_failure_after_revert_restores`` (AC-3.3): a ``subprocess.run`` stand-in fails ``git add``, lets a
  ``git commit`` run and then raises ``subprocess.TimeoutExpired`` for it, or fails ``git add`` and ``git reset``; and
  a ``pre-commit`` hook refuses the commit.
* ``test_rollback_moves_no_tag`` (UB-3): ``rollback`` and ``apply --rollback`` each exit 0, and the tag refs of the
  project and of the cache list the same objects after them.

Issue #171 ``tasks.md`` task 5.1 (AC-4.1 to AC-4.3, UB-6; design D7 and § Correctness Properties) adds ``verify``'s
history read. The interface its rows fix for task 5.3:

* ``verify`` without ``--offline`` prints, after the offline report and before the release report, one line
  ``unheld rollback``, a TAB and the release tag the lock of ``HEAD^1`` records, when the working tree's lock records
  a tag that orders before it and does not hold it; that line is drift (exit 20), and it is printed even when the
  release half then fails (exit 1). ``commands.VerifyCommand.previous_release`` is the read; each row asserts it
  defined once its fixtures are built and before its first ``verify``, so it fails on that assertion until the read
  exists.
* A ``HEAD`` with no parent, a ``HEAD^1`` with no lock and a ``HEAD^1`` whose lock records no release tag name
  nothing (AC-4.2).
* The read is one ``cat-file --batch`` with ``HEAD^1:config/framework-lock.json`` on its standard input, the isolation
  prefix, the project root as its directory, no ``--git-dir=``, and neither the framework source nor the bare cache
  named (AC-4.3). ``verify --offline`` makes no such read (UB-6).

Each history row's update merge is built as the rollback rows build theirs; its hand revert is the fixture's own
``git revert --no-edit -m 1`` of that merge, committed in a worktree on a hand-run branch.

* ``test_verify_names_unheld_rollback`` (AC-4.1): ``verify`` on the hand revert exits 20 with that line alone; on the
  rollback verb's commit of the same merge, which holds the newer tag, it exits 0 and prints nothing; on the hand
  revert with ``--source`` naming a missing framework, through the entry script, it exits 1 and still prints the line.
* ``test_verify_history_without_parent_or_lock`` (AC-4.2): on an untouched install whose ``HEAD`` is a root commit,
  whose ``HEAD^1`` holds no lock, or whose ``HEAD^1``'s lock records ``v2026.13.01``, ``verify`` exits 0 and prints
  nothing.
* ``test_verify_history_with_unreadable_previous_lock`` (AC-4.2): the same where ``HEAD^1``'s lock JSON is cut short
  after the newer tag, or is a JSON array holding an object that records it.
* ``test_verify_history_is_isolated`` (AC-4.3): on the hand revert, exactly one recorded ``cat-file`` carries
  ``HEAD^1:config/framework-lock.json`` on its standard input and is the read above; every git call of ``verify`` is
  isolated as AC-1.7's row judges ``install``'s, none pushes, fetches or reaches a remote, and none names ``origin``.
* ``test_verify_offline_reads_no_history`` (UB-6): on the hand revert, with every process start and socket refused
  and ``VerifyCommand.previous_release`` replaced by a recorder, ``verify --offline`` exits 0, prints nothing, never
  calls the read, and opens only the lock files and the recorded paths.

Issue #169 ``tasks.md`` task 2.2 (AC-2, AC-5, UB-1; design D3 "The markers", D5 "Reading a base") fixes two functions
of ``commands`` for task 2.4. Each row asserts the function defined and its keywords (``inspect.signature``) after
loading the engine and before its first call, so it fails on that assertion until the function exists. Every row runs
in process on the adoption framework (``fx.make_adoption_framework``) and a project of it
(``fx.make_adoption_project``), whose bare cache holds the target release and, after its one fetch, every ``v*`` tag
and ``main`` of the source:

* ``marker_commit(*, cache, root, marker, release)`` gives the commit in full that the first field of the marker at the
  install path ``marker`` below ``root`` names, when ``MERGE_ID_RE`` fully matches that field, the cache resolves it to
  a commit and the commit of the release tag ``release`` contains it; otherwise None, and None for an absent marker. The
  marker is read with ``project_copy``, so a marker below a link raises its ``errors.RefusedError``.
* ``with_bases(*, cache, lock, files, root)`` gives the ``release.ReleaseFile`` items of ``files`` with the file of each
  path ``lock.bases`` names replaced: the blob at the lock's source path in the base (the release tag's commit, or the
  marker's ``marker_commit`` against the lock's release), the file's ``rewrite`` applied, with that source path; a base
  that cannot be read leaves no file at its path. Every other file is as it was.

The rows:

* ``test_marker_commit_gives_none_for_each_failure`` (AC-2, D3), one case per failure: the Claude marker naming the
  untagged commit gives that commit, and the same marker rewritten by the case gives None: absent; a first field
  ``MERGE_ID_RE`` refuses (the untagged commit in upper case, a release tag), which git would resolve to a commit the
  target contains; the project's own commit, which the cache does not hold; the side-branch tag's commit and the commit
  of the release after the target, which the cache holds and the target does not contain. The fixture's own git
  confirms what the cache holds and contains.
* ``test_marker_commit_refuses_a_linked_marker`` (D3): with ``.claude/`` a link (a junction on Windows, a symlink
  elsewhere) to a directory whose marker names the untagged commit, the Claude marker raises ``RefusedError`` naming
  it, while the Kiro marker of the same project gives that commit.
* ``test_with_bases_reads_each_base`` (AC-5, D5): over the target's files of a dual project, a lock whose ``bases`` hold
  a tag base of ``tool.py`` at its moved source path (the older release's content, not the newer's), a tag base of the
  Kiro guide (the older content with the Kiro rewrite applied), a marker base (the untagged commit's hook), a marker
  base whose marker names the side-branch commit and a tag base whose release holds no blob at the recorded source:
  ``with_bases`` gives the first three with that content and source path, no file for the last two, and every other
  file unchanged.
* ``test_install_refuses_lock_or_no_tree``, ``test_install_refuses_non_release``, ``test_exit_statuses_per_verb`` and
  ``test_refusals_change_nothing`` run unchanged while ``refusals``, ``refuse_lock`` and ``checked_trees`` move to
  ``NewLockCommand`` (D1, UB-1).

The rows of issue #209's task 2.6 (its design C3 and § Operability "Release and promotion"; AC-1.1, AC-1.2, AC-4.3,
UB-12) each own their git configuration through ``OwnedGitConfig``: ``GIT_CONFIG_SYSTEM`` and ``GIT_CONFIG_GLOBAL`` at
files under ``tmp_path``, the global one setting ``core.hooksPath`` to the absolute path of a foreign directory, and
``GIT_CEILING_DIRECTORIES`` at ``tmp_path.parent``, set through ``pytest.MonkeyPatch`` for the engine in process and
given to the test's own git calls as their child mapping. The listing is ``git config --show-scope --get-all
core.hooksPath`` read that way, without the fixtures' ``-c core.hooksPath``. These rows run the engine in process only,
since ``fx.run_bounded`` gives a child no ``GIT_`` variable:

* ``test_install_enables_the_tracked_hooks`` (AC-1.1): ``install`` exits 0 and the listing is the foreign global value
  with ``local .githooks`` last; with ``<common>/config.lock`` present it exits 1, the files it wrote standing and its
  reasons naming every one.
* ``test_apply_enables_the_tracked_hooks`` (AC-1.2): the same for ``apply`` in a ``framework-update-<tag>`` worktree of
  a project whose local value is unset.
* ``test_update_replaces_the_bash_hooks`` (AC-4.3): a release with bash hooks and a row that installs
  ``scripts/setup-hooks.sh`` from ``setup-hooks.sh.template`` is installed and committed; once the local value
  ``install`` set is unset, the listing holds no ``local`` entry;
  ``python <checkout>/src/payload/scripts/setup_hooks.py`` in the update worktree ends it with ``local .githooks``;
  ``apply`` of a release with this checkout's hooks leaves their bytes in ``.githooks/``, no
  ``scripts/setup-hooks.sh``, and the listing still ending with ``local .githooks``.
* ``test_plan_and_plan_only_write_no_git_config`` (UB-12): ``plan`` and ``install --plan-only`` leave
  ``<common>/config`` unchanged with no recorded ``config`` write and, issue #229 UB-5, no
  ``config.framework-backup-*`` copy in the common directory; a real ``install`` in a twin project shows that the same
  oracle sees the write it makes.
* ``test_install_fails_where_no_candidate_works`` (issue #229 AC-3.1): with ``setup_hooks.lookup_command`` and
  ``run_probe`` replaced by fakes under which no candidate of ``HOOK_COMMANDS`` is working, ``install`` exits 1, its
  reasons naming each candidate and what it did; ``<common>/config`` is unchanged and no copy exists.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_commands.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

import contextlib
import copy
import dataclasses
import hashlib
import importlib.util
import inspect
import io
import json
import logging
import os
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import (
    Any,
    Callable,
    Dict,
    FrozenSet,
    Iterator,
    List,
    Mapping,
    NamedTuple,
    NoReturn,
    Optional,
    Sequence,
    Set,
    Tuple,
)

import hypothesis
import pytest
from hypothesis import strategies as st

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "framework_installer_fixtures.py"
FIXTURES_MODULE = "framework_installer_fixtures"


def _load_fixtures() -> ModuleType:
    """The shared fixtures, loaded by path once per process; ``sys.modules`` holds them for their dataclasses."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == FIXTURES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = _load_fixtures()

# --- The engine's names (design § Components, D10) ------------------------------------------------------------------
CLI_MODULE = "cli"
LOCK_MODULE = "lock"
ERRORS_MODULE = "errors"
CHECK_MODULE = "framework_update_check"
NAME_MAIN = "main"
NAME_LOCK_PATH = "LOCK_PATH"
NAME_CHECKSUM_PATH = "CHECKSUM_PATH"
NAME_READ_LOCK = "read_lock"
NAME_NO_LOCK_ERROR = "NoLockError"
NAME_LISTING_ENV = "listing_env"
NAME_INSTALLED_TAG = "installed_tag"
NAME_MARKER_TEXT_TAG = "marker_text_tag"
ENTRY_SCRIPT = fx.SCRIPTS_DIR / "framework_install.py"
MISSING_ENTRY_SCRIPT = f"{ENTRY_SCRIPT} is not a file: the entry script is not written yet (issue #168, design D4)"

# --- The exit statuses (design D10) ---------------------------------------------------------------------------------
EXIT_SUCCESS = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_DRIFT = 20
EXIT_NO_LOCK = 21
EXIT_REFUSED = 22
#: Each D10 constant of `framework_installer.cli` and its value.
EXIT_CONSTANTS: Mapping[str, int] = {
    "EXIT_SUCCESS": EXIT_SUCCESS,
    "EXIT_ERROR": EXIT_ERROR,
    "EXIT_USAGE": EXIT_USAGE,
    "EXIT_DRIFT": EXIT_DRIFT,
    "EXIT_NO_LOCK": EXIT_NO_LOCK,
    "EXIT_REFUSED": EXIT_REFUSED,
}
#: The constants of the four outcomes of `verify` (AC-10.2).
VERIFY_CONSTANTS: Tuple[str, ...] = ("EXIT_SUCCESS", "EXIT_DRIFT", "EXIT_NO_LOCK", "EXIT_ERROR")

# --- The command line (requirements; design D8, D14, § Operability "Running it") ------------------------------------
VERB_INSTALL = "install"
VERB_VERIFY = "verify"
VERB_STATUS = "status"
OPTION_RELEASE = "--release"
OPTION_SOURCE = "--source"
OPTION_GROUP = "--group"
OPTION_PLAN_ONLY = "--plan-only"
OPTION_OFFLINE = "--offline"
LOG_FORMAT = "%(message)s"

# --- What the verbs print (design § Data flow) ----------------------------------------------------------------------
WRITE = "write"
OVERWRITE = "overwrite"
MISSING = "missing"
DIFFERS = "differs"
LEFT_TO_MERGE = "left to merge"
RELEASE_DIFFERS = "release differs"
PLAN_ONLY_WORDS: Tuple[str, ...] = (WRITE, OVERWRITE)
VERIFY_WORDS: Tuple[str, ...] = (MISSING, DIFFERS, LEFT_TO_MERGE, RELEASE_DIFFERS)
#: What may stand between a line's word and its path: a TAB, as `plan` prints, or a space.
WORD_SEPARATORS: Tuple[str, ...] = ("\t", " ")

# --- The lock (design D1, § Lock and checksum file) -----------------------------------------------------------------
LOCK_PATH = "config/framework-lock.json"
CHECKSUM_PATH = "config/framework-lock.sha256"
LOCK_FILES: Tuple[str, ...] = (CHECKSUM_PATH, LOCK_PATH)
FIELD_RELEASE_TAG = "release_tag"
FIELD_GROUPS = "groups"
FIELD_FILES = "files"
FIELD_LEFT_TO_MERGE = "left_to_merge"
FIELD_FORMAT = "format"
#: The lock `format` and the JSON's indent (design D1; issue #170 D1 keeps `format` 1).
LOCK_FORMAT = 1
LOCK_JSON_INDENT = 2
#: The class records of issue #170 design D1, each a member only when it is not empty.
FIELD_CLASSES = "classes"
FIELD_REASONS = "reasons"
FIELD_OVERLAYS = "overlays"
FIELD_FRAMEWORK_ENTRIES = "framework_entries"
TEXT_ENCODING = "utf-8"
LINE_FEED = "\n"
LINE_FEED_BYTES = b"\n"
CHECKSUM_LINE = "{digest}  {path}\n"
#: A line of GNU coreutils' untagged checksum format ("cksum output modes"): the digest, a space, the mode flag (a
#: space for text, `*` for binary) and the name; groups 1 and 2 are the digest and the name.
GNU_CHECK_LINE_RE = re.compile(pattern=r"([0-9a-f]{64}) [ *](.+)")
GNU_DIGEST_GROUP = 1
GNU_NAME_GROUP = 2
CHECK_OK = "OK"
CHECK_FAILED = "FAILED"
CHECK_UNREADABLE = "FAILED open or read"
CHECK_MALFORMED = "improperly formatted"
SHA256SUM_PROGRAM = "sha256sum"
CHECK_OPTION = "--check"
LINUX_PLATFORM = "linux"
#: This repository's promotion manifest, which the engine never reads or writes (design D1, UB-4).
TOOLCHAIN_PATH = "config/toolchain.json"
TOOLCHAIN_DECOY = b'{"decoy": "the engine never opens this file"}\n'

# --- The markers (requirements, Glossary "Marker"; UB-2) ------------------------------------------------------------
MARKER_NAME = "FRAMEWORK_COMMIT"
MARKER_SEPARATOR = " "

# --- The tree mixes and the edits -----------------------------------------------------------------------------------
CLAUDE_ONLY: Tuple[str, ...] = (fx.TREE_CLAUDE,)
KIRO_ONLY: Tuple[str, ...] = (fx.TREE_KIRO,)
DUAL: Tuple[str, ...] = (fx.TREE_CLAUDE, fx.TREE_KIRO)
NO_GROUP: Tuple[str, ...] = ()
GITHUB_GROUP: Tuple[str, ...] = (fx.GROUP_GITHUB,)
LOCAL_EDIT = b"A local edit\n"
#: A file the project holds at a framework path before `install` (design Residuals, `overwrite`).
PROJECT_TOOL = b"# the project's own scripts/tool.py\n"
#: A lock JSON cut short: `read_lock` refuses it with a plain `InstallerError` (AC-10.2).
CORRUPT_LOCK = b'{"format": 1,\n'
#: The tags `install` refuses (AC-1.6 with AC-4.1, AC-4.2), each with whether the entry script runs it.
NON_RELEASES: Tuple[Tuple[str, bool], ...] = (
    ("main", False),
    ("v2026.13.01", True),
    (fx.SIDE_TAG, False),
    (fx.ABSENT_TAG, True),
)

# --- The isolation rows (AC-1.7, AC-6.4; design § Git calls) --------------------------------------------------------
FETCH_COMMAND = "fetch"
CREDENTIALS_DIR = "credentials"
CREDENTIALS_FILE = f"{CREDENTIALS_DIR}/github-pat.txt"
FAKE_TOKEN = b"not-a-real-token\n"
ASKPASS_VARIABLES = ("GIT_ASKPASS", "SSH_ASKPASS")
ASKPASS_PROGRAM = "an-askpass-that-must-not-run"
TERMINAL_PROMPT_VARIABLE = "GIT_TERMINAL_PROMPT"
TERMINAL_PROMPT_ON = "1"
#: The calls AC-6.2 and AC-7.2 forbid, replaced by functions that record the attempt and raise.
FORBIDDEN_CALLS: Tuple[Tuple[ModuleType, str], ...] = ((subprocess, "run"), (subprocess, "Popen"), (socket, "socket"))
ATTRIBUTE_STDOUT = "stdout"
ATTRIBUTE_STDERR = "stderr"


# --- Running the engine ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    """One run of the engine: its exit status, its standard output, and its reasons (the log records in process,
    standard error for the entry script)."""

    status: int
    output: str
    log: str

    def lines(self) -> List[str]:
        return self.output.splitlines()

    def text(self) -> str:
        """Standard output and the reasons together, for a check that a run names something."""
        return f"{self.output}{LINE_FEED}{self.log}"

    def described(self) -> str:
        return f"exit {self.status}\n--- stdout\n{self.output}\n--- reasons\n{self.log}"


def exit_status(*, code: object) -> int:
    """The status a `SystemExit` code stands for (argparse raises one for a usage error)."""
    if code is None:
        return EXIT_SUCCESS
    return code if isinstance(code, int) else EXIT_ERROR


class Engine:
    """The engine loaded from this checkout: `cli` in process, and the entry script beside the package."""

    def __init__(self, *, installer: Any, cli: ModuleType) -> None:
        self.installer = installer
        self.cli = cli

    def module(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        return self.installer.module(name=name, names=names)

    def sibling(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        return self.installer.sibling(name=name, names=names)

    def run(self, *, root: Path, arguments: Sequence[str], child: bool = False) -> Outcome:
        """One verb from the project root `root`: through `cli.main` in process, or the entry script as a child."""
        if child:
            return self.run_child(root=root, arguments=arguments)
        return self.run_in_process(root=root, arguments=arguments)

    def run_in_process(self, *, root: Path, arguments: Sequence[str]) -> Outcome:
        """`cli.main(argv=arguments)` with `root` as the current directory, its standard streams and its log captured;
        a returned status that is not an `int` fails on an assertion."""
        output = io.StringIO()
        errors = io.StringIO()
        handler = logging.StreamHandler(stream=errors)
        handler.setFormatter(fmt=logging.Formatter(fmt=LOG_FORMAT))
        logger = logging.getLogger()
        level = logger.level
        with pytest.MonkeyPatch.context() as patch:
            patch.chdir(path=root)
            patch.setattr(target=sys, name=ATTRIBUTE_STDOUT, value=output)
            patch.setattr(target=sys, name=ATTRIBUTE_STDERR, value=errors)
            logger.addHandler(hdlr=handler)
            logger.setLevel(level=logging.DEBUG)
            try:
                status: object = self.cli.main(argv=list(arguments))
            except SystemExit as stopped:
                status = exit_status(code=stopped.code)
            finally:
                logger.removeHandler(hdlr=handler)
                logger.setLevel(level=level)
        assert isinstance(status, int) and not isinstance(status, bool), f"cli.main returned {status!r}, not a status"
        return Outcome(status=status, output=output.getvalue(), log=errors.getvalue())

    def run_child(self, *, root: Path, arguments: Sequence[str]) -> Outcome:
        """`python framework_install.py <arguments>` from `root`, bounded, through `fx.run_bounded`."""
        assert ENTRY_SCRIPT.is_file(), MISSING_ENTRY_SCRIPT
        completed = fx.run_bounded(argv=[sys.executable, str(ENTRY_SCRIPT), *arguments], cwd=root)
        return Outcome(status=completed.returncode, output=completed.stdout, log=completed.stderr)


def load_engine(*, patch: pytest.MonkeyPatch, names: Sequence[str] = ()) -> Engine:
    """The engine of this checkout through `load_installer`, `cli` first, with `main` and each of `names` defined."""
    installer = fx.load_installer(monkeypatch=patch)
    cli = installer.module(name=CLI_MODULE, names=(NAME_MAIN, *names))
    assert callable(cli.main), "framework_installer.cli.main is not callable (design § Components)"
    return Engine(installer=installer, cli=cli)


def install_arguments(*, tag: str, source: str, groups: Sequence[str] = (), plan_only: bool = False) -> List[str]:
    """`install --release <tag> --source <source>`, a `--group` per group, and `--plan-only` when asked."""
    arguments = [VERB_INSTALL, OPTION_RELEASE, tag, OPTION_SOURCE, source]
    for group in groups:
        arguments.extend((OPTION_GROUP, group))
    if plan_only:
        arguments.append(OPTION_PLAN_ONLY)
    return arguments


def verify_arguments(*, offline: bool, source: Optional[str] = None) -> List[str]:
    """`verify`, with `--offline` and `--source <source>` when asked."""
    arguments = [VERB_VERIFY]
    if offline:
        arguments.append(OPTION_OFFLINE)
    if source is not None:
        arguments.extend((OPTION_SOURCE, source))
    return arguments


STATUS_ARGUMENTS: Tuple[str, ...] = (VERB_STATUS,)


# --- The fixture's expectations -------------------------------------------------------------------------------------


def expected_files(*, tag: str, trees: Sequence[str], groups: Sequence[str]) -> Dict[str, bytes]:
    """The framework files an install of `tag` writes for `trees` and `groups`: install path to installed content."""
    return fx.installed_files(tag=tag, parts=(fx.TREE_SHARED, *trees, *groups))


def marker_paths(*, trees: Sequence[str]) -> List[str]:
    """The marker of each tree in `trees`, `.claude/FRAMEWORK_COMMIT` and `.kiro/FRAMEWORK_COMMIT`."""
    return [f"{fx.TREE_DIRS[tree]}/{MARKER_NAME}" for tree in trees]


def sha256_hex(*, data: bytes) -> str:
    """The SHA-256 of `data` as lower-case hexadecimal digits, over the bytes as they are."""
    hasher = hashlib.sha256()
    hasher.update(data)
    return hasher.hexdigest()


def checksum_file(*, digests: Mapping[str, str]) -> bytes:
    """The checksum file of `digests` as § Lock and checksum file writes it: one `<hex>␠␠<path>` LF line per path,
    sorted by path."""
    text = "".join(CHECKSUM_LINE.format(digest=digests[path], path=path) for path in sorted(digests))
    return text.encode(encoding=TEXT_ENCODING)


def file_digests(*, files: Mapping[str, bytes]) -> Dict[str, str]:
    """Each install path's SHA-256 of its installed content (a release blob holds no CR LF, design D11)."""
    return {path: sha256_hex(data=content) for path, content in files.items()}


def written_paths(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """The files of `after` that `before` did not hold with the same bytes, sorted."""
    return sorted(path for path, data in after.items() if data is not None and before.get(path) != data)


def removed_paths(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """The paths of `before` that `after` does not hold."""
    return sorted(set(before) - set(after))


def changed_paths(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """Every path a snapshot gained, lost or changed between `before` and `after`."""
    return sorted(path for path in {*before, *after} if before.get(path, b"") != after.get(path, b""))


def lock_document(*, data: Optional[bytes]) -> Tuple[Optional[Dict[str, Any]], str]:
    """The lock JSON `data` as an object, or None and why it is not one."""
    if data is None:
        return None, f"{LOCK_PATH} is not written"
    try:
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return None, f"{LOCK_PATH} is not UTF-8 JSON: {error}"
    if not isinstance(document, dict):
        return None, f"{LOCK_PATH} is not a JSON object: {document!r}"
    return document, ""


def expected_classes(*, files: Mapping[str, bytes], classes: Optional[Mapping[str, str]]) -> Dict[str, str]:
    """The class the lock records for each install path of `files`: its entry of `classes`, or `managed` for every one
    when `classes` is None, as for a release whose rows give no class (issue #170 AC-1.1, AC-1.2, UB-4, UB-10)."""
    if classes is None:
        return dict.fromkeys(files, fx.CLASS_MANAGED)
    return {path: classes[path] for path in files}


def lock_failures(
    *,
    after: Mapping[str, Optional[bytes]],
    tag: str,
    groups: Sequence[str],
    files: Mapping[str, bytes],
    classes: Optional[Mapping[str, str]] = None,
) -> List[str]:
    """Each way the lock files in `after` are not those of an install of `tag` with `groups` that wrote `files`
    (AC-2.1, AC-2.2; § Lock and checksum file), each file with its class of `classes`, `managed` by default (issue #170
    AC-1.1, UB-10)."""
    failures: List[str] = []
    expected_checksums = checksum_file(digests=file_digests(files=files))
    if after.get(CHECKSUM_PATH) != expected_checksums:
        failures.append(f"{CHECKSUM_PATH} holds {after.get(CHECKSUM_PATH)!r}, not {expected_checksums!r}")
    document, problem = lock_document(data=after.get(LOCK_PATH))
    if document is None:
        return [*failures, problem]
    expected = {
        FIELD_RELEASE_TAG: tag,
        FIELD_GROUPS: sorted(groups),
        FIELD_FILES: {path: fx.INSTALL_SOURCES[path] for path in files},
        FIELD_LEFT_TO_MERGE: [],
        FIELD_CLASSES: expected_classes(files=files, classes=classes),
    }
    for name, value in expected.items():
        if document.get(name) != value:
            failures.append(f"{LOCK_PATH} {name} is {document.get(name)!r}, not {value!r}")
    return failures


def install_failures(
    *,
    before: Mapping[str, Optional[bytes]],
    after: Mapping[str, Optional[bytes]],
    tag: str,
    trees: Sequence[str],
    groups: Sequence[str],
    installs_as: Optional[str] = None,
    classes: Optional[Mapping[str, str]] = None,
) -> List[str]:
    """Each way an install of `tag` for `trees` and `groups` departs from the fixture's literal (AC-1.1): the written
    paths, each framework file's bytes, the lock files, and nothing removed. `installs_as` is the tag whose
    `fx.INSTALLED` literal the release installs, `tag` itself by default, and `classes` the class of each file, every
    one `managed` by default (issue #170 UB-4)."""
    files = expected_files(tag=installs_as or tag, trees=trees, groups=groups)
    failures: List[str] = []
    written = written_paths(before=before, after=after)
    expected = sorted({*files, *LOCK_FILES, *marker_paths(trees=trees)})
    if written != expected:
        failures.append(f"install wrote {written}, not {expected}")
    removed = removed_paths(before=before, after=after)
    if removed:
        failures.append(f"install removed {removed}")
    wrong = {path: after.get(path) for path, content in files.items() if after.get(path) != content}
    if wrong:
        failures.append(f"these files do not hold their installed content: {wrong}")
    failures.extend(lock_failures(after=after, tag=tag, groups=groups, files=files, classes=classes))
    return failures


# --- Reading what the verbs print -----------------------------------------------------------------------------------


def word_and_path(*, line: str, words: Sequence[str]) -> Optional[Tuple[str, str]]:
    """`line` as one of `words`, one separator and a path, or None when it is not such a line."""
    for word in sorted(words, key=len, reverse=True):
        rest = line[len(word) :]
        if line.startswith(word) and len(rest) > 1 and rest[0] in WORD_SEPARATORS:
            return word, rest[1:]
    return None


def unread_lines(*, outcome: Outcome, words: Sequence[str]) -> List[str]:
    """The lines of `outcome`'s standard output that are not a word of `words`, a separator and a path."""
    return [line for line in outcome.lines() if word_and_path(line=line, words=words) is None]


def named_paths(*, outcome: Outcome, word: str, words: Sequence[str]) -> List[str]:
    """The paths `outcome` prints with `word`, in its order, its lines read as `words`."""
    entries = [word_and_path(line=line, words=words) for line in outcome.lines()]
    return [entry[1] for entry in entries if entry is not None and entry[0] == word]


# --- Project edits --------------------------------------------------------------------------------------------------


def recorded_digests(*, root: Path) -> Dict[str, str]:
    """The checksum file under `root` read as GNU's untagged format by the test itself: install path to digest."""
    digests: Dict[str, str] = {}
    for line in (root / CHECKSUM_PATH).read_bytes().decode(encoding=TEXT_ENCODING).splitlines():
        match = GNU_CHECK_LINE_RE.fullmatch(string=line)
        assert match is not None, f"{CHECKSUM_PATH} holds the line {line!r}, not <sha256>  <path>"
        digests[match.group(GNU_NAME_GROUP)] = match.group(GNU_DIGEST_GROUP)
    return digests


def edit_entry(*, root: Path, path: str, data: bytes) -> None:
    """The framework file `path` and its recorded digest both changed to `data`'s, so only the release can tell."""
    digests = recorded_digests(root=root)
    assert path in digests, f"{CHECKSUM_PATH} records no {path!r}: {sorted(digests)}"
    digests[path] = sha256_hex(data=data)
    fx.write_bytes(path=root / path, data=data)
    fx.write_bytes(path=root / CHECKSUM_PATH, data=checksum_file(digests=digests))


def utc_date() -> str:
    """Today's UTC date as `YYYY-MM-DD`, the marker's second field (`prompts/update.txt` `## Task` step 7)."""
    return datetime.now(tz=timezone.utc).date().isoformat()


def marker_failures(*, data: Optional[bytes], commit: str, dates: Sequence[str], tag: str) -> List[str]:
    """Each way the marker `data` is not one line `<commit> <date> <tag>` LF with its date one of `dates` (AC-1.3)."""
    if data is None:
        return ["the marker is not written"]
    if not data.endswith(LINE_FEED_BYTES) or data.count(LINE_FEED_BYTES) != 1:
        return [f"the marker {data!r} is not one line ending in a line feed"]
    fields = data.decode(encoding=TEXT_ENCODING)[: -len(LINE_FEED)].split(sep=MARKER_SEPARATOR)
    if len(fields) != 3 or fields[0] != commit or fields[1] not in dates or fields[2] != tag:
        return [f"the marker's fields are {fields}, not [{commit!r}, one of {list(dates)}, {tag!r}]"]
    return []


# --- The seams of AC-6.2 and AC-7.2 ---------------------------------------------------------------------------------


def refusing(*, what: str, attempts: List[str]) -> Callable[..., Any]:
    """A stand-in for `what` that records the attempt and raises."""

    def refuse(*args: Any, **kwargs: Any) -> Any:
        attempts.append(f"{what}{args!r}")
        raise AssertionError(f"{what} was called: AC-6.2 and AC-7.2 forbid every process and socket")

    return refuse


@contextlib.contextmanager
def no_process_no_socket() -> Iterator[List[str]]:
    """`subprocess.run`, `subprocess.Popen` and `socket.socket` replaced for one block by stand-ins that record each
    attempt in the list yielded and raise."""
    attempts: List[str] = []
    with pytest.MonkeyPatch.context() as patch:
        for target, name in FORBIDDEN_CALLS:
            patch.setattr(target=target, name=name, value=refusing(what=f"{target.__name__}.{name}", attempts=attempts))
        yield attempts


def opened_paths(*, record: Any) -> Set[Path]:
    """Every path `recording_opens` saw, resolved against the current directory, which the caller keeps the root."""
    return {Path(path).resolve() for path in record.paths}


def resolved(*, root: Path, paths: Sequence[str]) -> Set[Path]:
    return {(root / path).resolve() for path in paths}


# --- The isolation checks (AC-1.7; design § Git calls) --------------------------------------------------------------


def source_forms(*, framework: Any) -> List[str]:
    """Each form of the fixture's source a git argv could carry: its URL and its path, as given and as POSIX."""
    return sorted({framework.url, str(framework.bare), framework.bare.as_posix()}, key=len, reverse=True)


def source_failures(*, record: Any, framework: Any) -> List[str]:
    """Each git argv that carries the source anywhere but as a fetch's repository argument, and each fetch that does
    not name the source as given (AC-1.7)."""
    forms = source_forms(framework=framework)
    failures: List[str] = []
    for call in record.git_processes():
        fetch = call.git is not None and call.git.command == FETCH_COMMAND
        if fetch and framework.url not in call.git.arguments:
            failures.append(f"{call.argv} does not fetch from the source")
        for element in call.argv:
            carries = any(form in element for form in forms)
            if carries and not (fetch and element == framework.url and element in call.git.arguments):
                failures.append(f"{call.argv} carries the source in {element!r}")
    return failures


def origin_uses(*, record: Any, origin: Path) -> List[List[str]]:
    """Every recorded git argv that names the project's `origin`, as a remote or by its path."""
    forms = (str(origin), origin.as_posix())
    return [
        call.argv
        for call in record.git_processes()
        if any(element == fx.ORIGIN or any(form in element for form in forms) for element in call.argv)
    ]


# --- The GNU checksum reader of AC-2.3 ------------------------------------------------------------------------------


def gnu_check(*, root: Path) -> List[Tuple[str, str]]:
    """What `sha256sum --check` reports for the checksum file under `root`, read by the test itself in GNU's untagged
    format, independent of `checksums.parse_checksums`: each line's name and its verdict, the digest taken over the
    file's bytes as they are."""
    data = (root / CHECKSUM_PATH).read_bytes()
    assert data.endswith(LINE_FEED_BYTES), f"{CHECKSUM_PATH} does not end in a line feed: {data!r}"
    verdicts: List[Tuple[str, str]] = []
    for line in data.decode(encoding=TEXT_ENCODING)[: -len(LINE_FEED)].split(sep=LINE_FEED):
        match = GNU_CHECK_LINE_RE.fullmatch(string=line)
        if match is None:
            verdicts.append((line, CHECK_MALFORMED))
            continue
        name = match.group(GNU_NAME_GROUP)
        target = root / name
        if not target.is_file():
            verdicts.append((name, CHECK_UNREADABLE))
            continue
        same = sha256_hex(data=target.read_bytes()) == match.group(GNU_DIGEST_GROUP)
        verdicts.append((name, CHECK_OK if same else CHECK_FAILED))
    return verdicts


# --- AC-1.1: every tree mix -----------------------------------------------------------------------------------------


class InstallCase(NamedTuple):
    """One install of `test_install_writes_each_tree_mix`: the project's name, its trees, the groups, the tag, and
    whether the entry script runs it."""

    name: str
    trees: Tuple[str, ...]
    groups: Tuple[str, ...]
    tag: str
    child: bool


INSTALL_CASES: Tuple[InstallCase, ...] = (
    InstallCase(name="claude", trees=CLAUDE_ONLY, groups=NO_GROUP, tag=fx.OLDER_TAG, child=False),
    InstallCase(name="claude-github", trees=CLAUDE_ONLY, groups=GITHUB_GROUP, tag=fx.NEWER_TAG, child=True),
    InstallCase(name="kiro", trees=KIRO_ONLY, groups=NO_GROUP, tag=fx.NEWER_TAG, child=False),
    InstallCase(name="kiro-github", trees=KIRO_ONLY, groups=GITHUB_GROUP, tag=fx.OLDER_TAG, child=True),
    InstallCase(name="dual", trees=DUAL, groups=NO_GROUP, tag=fx.OLDER_TAG, child=True),
    InstallCase(name="dual-github", trees=DUAL, groups=GITHUB_GROUP, tag=fx.NEWER_TAG, child=False),
)


def test_install_writes_each_tree_mix(tmp_path: Path) -> None:
    """AC-1.1: an install writes the shared files, the layout of each present tree, the chosen groups' files and the
    lock for the release, each file with its installed content (the Kiro rewrite applied), and nothing else but the
    markers."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    projects = {
        case.name: fx.make_project(tmp_path=tmp_path, trees=case.trees, name=case.name) for case in INSTALL_CASES
    }
    before = {name: fx.snapshot(root=project.root) for name, project in projects.items()}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        outcomes = {
            case.name: engine.run(
                root=projects[case.name].root,
                arguments=install_arguments(tag=case.tag, source=framework.url, groups=case.groups),
                child=case.child,
            )
            for case in INSTALL_CASES
        }
    failures: Dict[str, List[str]] = {}
    for case in INSTALL_CASES:
        outcome = outcomes[case.name]
        problems = [] if outcome.status == EXIT_SUCCESS else [f"install: {outcome.described()}"]
        problems.extend(
            install_failures(
                before=before[case.name],
                after=fx.snapshot(root=projects[case.name].root),
                tag=case.tag,
                trees=case.trees,
                groups=case.groups,
            )
        )
        if problems:
            failures[case.name] = problems
    assert failures == {}, f"installs that depart from the fixture's literal (AC-1.1): {failures}"


# --- AC-1.2: only the present trees ---------------------------------------------------------------------------------


def foreign_tree_failures(*, root: Path, outcome: Outcome, present: str, absent: str) -> List[str]:
    """Each way an install into a project with the tree `present` only touched the tree `absent` (AC-1.2), or did not
    write `present`'s files at all."""
    failures = [] if outcome.status == EXIT_SUCCESS else [f"install: {outcome.described()}"]
    directory = fx.TREE_DIRS[absent]
    if (root / directory).exists() or (root / directory).is_symlink():
        failures.append(f"{directory}/ exists after an install with no {absent} tree")
    stray = [key for key in fx.snapshot(root=root) if key == directory or key.startswith(f"{directory}/")]
    if stray:
        failures.append(f"paths under {directory}/: {stray}")
    own = [
        path
        for path in expected_files(tag=fx.OLDER_TAG, trees=(present,), groups=GITHUB_GROUP)
        if path.startswith(f"{fx.TREE_DIRS[present]}/")
    ]
    unwritten = sorted(path for path in own if not (root / path).is_file())
    if not own:
        failures.append(f"the fixture installs nothing under {fx.TREE_DIRS[present]}/")
    if unwritten:
        failures.append(f"the {present} tree's files {unwritten} are not written")
    return failures


def test_install_writes_only_present_trees(tmp_path: Path) -> None:
    """AC-1.2: a Kiro-only install writes no path under `.claude/`, and a Claude-only install none under `.kiro/`."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    kiro = fx.make_project(tmp_path=tmp_path, trees=KIRO_ONLY, name="kiro-only")
    claude = fx.make_project(tmp_path=tmp_path, trees=CLAUDE_ONLY, name="claude-only")
    arguments = install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        kiro_outcome = engine.run(root=kiro.root, arguments=arguments)
        claude_outcome = engine.run(root=claude.root, arguments=arguments, child=True)
    failures = {
        "kiro-only": foreign_tree_failures(
            root=kiro.root, outcome=kiro_outcome, present=fx.TREE_KIRO, absent=fx.TREE_CLAUDE
        ),
        "claude-only": foreign_tree_failures(
            root=claude.root, outcome=claude_outcome, present=fx.TREE_CLAUDE, absent=fx.TREE_KIRO
        ),
    }
    assert failures == {"kiro-only": [], "claude-only": []}, f"AC-1.2: {failures}"


# --- AC-1.3: one marker per present tree ----------------------------------------------------------------------------


def test_install_writes_one_marker_per_tree(tmp_path: Path) -> None:
    """AC-1.3: an install writes each present tree's marker, one line of the release's commit, the UTC date and the
    tag, and no marker of an absent tree; `installed_tag` reads the tag."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    cases = (
        ("claude", CLAUDE_ONLY, fx.OLDER_TAG, False),
        ("kiro", KIRO_ONLY, fx.NEWER_TAG, True),
        ("dual", DUAL, fx.OLDER_TAG, False),
    )
    projects = {name: fx.make_project(tmp_path=tmp_path, trees=trees, name=name) for name, trees, _, _ in cases}
    results: Dict[str, Tuple[Outcome, Tuple[str, str], str]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_INSTALLED_TAG,))
        for name, _, tag, child in cases:
            first = utc_date()
            outcome = engine.run(
                root=projects[name].root, arguments=install_arguments(tag=tag, source=framework.url), child=child
            )
            results[name] = (outcome, (first, utc_date()), check.installed_tag(root=projects[name].root))
    failures: Dict[str, List[str]] = {}
    for name, trees, tag, _ in cases:
        outcome, dates, installed = results[name]
        problems = [] if outcome.status == EXIT_SUCCESS else [f"install: {outcome.described()}"]
        after = fx.snapshot(root=projects[name].root)
        for tree in fx.TREE_DIRS:
            (marker,) = marker_paths(trees=(tree,))
            if tree in trees:
                found = marker_failures(data=after.get(marker), commit=framework.commits[tag], dates=dates, tag=tag)
                problems.extend(f"{marker}: {problem}" for problem in found)
            elif marker in after:
                problems.append(f"{marker} is written, though the project has no {tree} tree")
        if installed != tag:
            problems.append(f"installed_tag reads {installed!r}, not {tag!r}")
        if problems:
            failures[name] = problems
    assert failures == {}, f"AC-1.3: {failures}"


# --- AC-1.4: --plan-only writes nothing -----------------------------------------------------------------------------


def test_install_plan_only_writes_nothing(tmp_path: Path) -> None:
    """AC-1.4: `install --plan-only` prints every path `install` writes in a twin project, each `write` or
    `overwrite`, and leaves every path outside the bare cache unchanged, `.git/` included."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    planned = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="planned")
    twin = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="twin")
    for project in (planned, twin):
        fx.write_bytes(path=project.root / fx.TOOL_TARGET, data=PROJECT_TOOL)
    before = fx.snapshot_with_git(root=planned.root)
    twin_before = fx.snapshot(root=twin.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        plan = engine.run(
            root=planned.root,
            arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP, plan_only=True),
        )
        real = engine.run(
            root=twin.root,
            arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
            child=True,
        )
    after = fx.snapshot_with_git(root=planned.root)
    assert plan.status == EXIT_SUCCESS, f"install --plan-only: {plan.described()}"
    assert real.status == EXIT_SUCCESS, f"install in the twin project: {real.described()}"
    assert changed_paths(before=before, after=after) == [], "install --plan-only changed a path outside the cache"
    assert unread_lines(outcome=plan, words=PLAN_ONLY_WORDS) == [], f"not write/overwrite and a path: {plan.lines()}"
    entries = [word_and_path(line=line, words=PLAN_ONLY_WORDS) for line in plan.lines()]
    planned_words = {entry[1]: entry[0] for entry in entries if entry is not None}
    assert len(planned_words) == len(entries), f"install --plan-only names a path twice: {plan.lines()}"
    written = written_paths(before=twin_before, after=fx.snapshot(root=twin.root))
    assert sorted(planned_words) == written, f"--plan-only names {sorted(planned_words)}; install writes {written}"
    expected_words = {path: OVERWRITE if isinstance(before.get(path), bytes) else WRITE for path in written}
    assert planned_words == expected_words, "overwrite is for a file the project already holds, write for the rest"


# --- AC-1.5: a lock, or no tree -------------------------------------------------------------------------------------


def test_install_refuses_lock_or_no_tree(tmp_path: Path) -> None:
    """AC-1.5: `install` over an existing lock, and `install` in a project with no client tree, exit 22 and write
    nothing."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    locked = fx.make_project(tmp_path=tmp_path, trees=CLAUDE_ONLY, name="locked")
    treeless = fx.make_project(tmp_path=tmp_path, trees=(), name="no-tree")
    treeless_before = fx.snapshot(root=treeless.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        first = engine.run(root=locked.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url))
        locked_before = fx.snapshot(root=locked.root)
        again = engine.run(root=locked.root, arguments=install_arguments(tag=fx.NEWER_TAG, source=framework.url))
        no_tree = engine.run(
            root=treeless.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url), child=True
        )
    assert first.status == EXIT_SUCCESS, f"the first install: {first.described()}"
    assert again.status == EXIT_REFUSED, f"install over a lock: {again.described()}"
    assert changed_paths(before=locked_before, after=fx.snapshot(root=locked.root)) == [], "install over a lock wrote"
    assert no_tree.status == EXIT_REFUSED, f"install with no tree: {no_tree.described()}"
    assert changed_paths(before=treeless_before, after=fx.snapshot(root=treeless.root)) == [], "install with no tree"


# --- AC-1.6: a tag that names no release ----------------------------------------------------------------------------


def test_install_refuses_non_release(tmp_path: Path) -> None:
    """AC-1.6: `install` refuses a tag that is not a release tag, one that is no calendar date, the side-branch tag
    `main` does not contain and a tag the source lacks, each with exit 22 naming the tag, writing nothing."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    before = fx.snapshot(root=project.root)
    results: List[Tuple[str, Outcome, List[str]]] = []
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        for tag, child in NON_RELEASES:
            arguments = install_arguments(tag=tag, source=framework.url, groups=GITHUB_GROUP)
            outcome = engine.run(root=project.root, arguments=arguments, child=child)
            results.append((tag, outcome, changed_paths(before=before, after=fx.snapshot(root=project.root))))
    failures: Dict[str, List[str]] = {}
    for tag, outcome, changed in results:
        problems = [] if outcome.status == EXIT_REFUSED else [f"exit {outcome.status}, not {EXIT_REFUSED}"]
        if tag not in outcome.text():
            problems.append("the reason does not name the tag")
        if changed:
            problems.append(f"it changed {changed}")
        if problems:
            failures[tag] = [*problems, outcome.described()]
    assert failures == {}, f"AC-1.6: {failures}"


# --- AC-1.7: isolated git calls -------------------------------------------------------------------------------------


def test_install_git_calls_are_isolated(tmp_path: Path) -> None:
    """AC-1.7: every git process `install` starts is an isolated git call: § Git calls' prefix, the child mapping of
    `listing_env()`, the root as its directory, no shell; the source only as a fetch's repository; never the project's
    remote; nothing read from `credentials/`."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    fx.write_bytes(path=project.root / CREDENTIALS_FILE, data=FAKE_TOKEN)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        for variable in ASKPASS_VARIABLES:
            patch.setenv(name=variable, value=ASKPASS_PROGRAM)
        patch.setenv(name=TERMINAL_PROMPT_VARIABLE, value=TERMINAL_PROMPT_ON)
        expected_env = check.listing_env()
        patch.chdir(path=project.root)
        with fx.recording_opens() as opened, fx.recording_processes() as record:
            outcome = engine.run(
                root=project.root,
                arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
            )
        processes = [call.argv for call in record.git_processes()]
        fetches = record.git_commands(command=FETCH_COMMAND)
        isolation = fx.isolation_failures(record=record, root=project.root, env=expected_env)
        sources = source_failures(record=record, framework=framework)
        origins = origin_uses(record=record, origin=project.origin)
        credentials = opened.with_part(name=CREDENTIALS_DIR)
    assert outcome.status == EXIT_SUCCESS, f"install: {outcome.described()}"
    assert processes, "install started no git process"
    assert fetches, f"install fetched nothing into its new cache: {processes}"
    assert isolation == [], f"git calls that are not isolated (AC-1.7): {isolation}"
    assert sources == [], f"the source outside a fetch's repository argument (AC-1.7): {sources}"
    assert origins == [], f"git calls that name the project's remote (AC-1.7): {origins}"
    assert credentials == [], f"paths under credentials/ were opened (AC-1.7): {credentials}"


# --- AC-2.3: sha256sum --check --------------------------------------------------------------------------------------


def test_sha256sum_check_reports_ok(tmp_path: Path) -> None:
    """AC-2.3: in the LF project an install wrote, every line of the checksum file checks `OK`, read by the test's own
    GNU-format reader and, where it is on PATH (on Linux it must be), by `sha256sum --check`."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        outcome = engine.run(
            root=project.root,
            arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
            child=True,
        )
    assert outcome.status == EXIT_SUCCESS, f"install: {outcome.described()}"
    paths = sorted(expected_files(tag=fx.OLDER_TAG, trees=DUAL, groups=GITHUB_GROUP))
    assert gnu_check(root=project.root) == [(path, CHECK_OK) for path in paths]
    program = shutil.which(cmd=SHA256SUM_PROGRAM)
    if sys.platform.startswith(LINUX_PLATFORM):
        assert program is not None, f"{SHA256SUM_PROGRAM} is not on PATH on Linux (design § Correctness, AC-2.3)"
    if program is not None:
        completed = fx.run_bounded(argv=[program, CHECK_OPTION, CHECKSUM_PATH], cwd=project.root)
        assert completed.returncode == 0, fx.outcome(completed=completed)
        assert fx.sha256sum_results(output=completed.stdout) == [(path, CHECK_OK) for path in paths]


# --- UB-2: the marker reads as it always has ------------------------------------------------------------------------


def marker_text(*, root: Path, path: str) -> Optional[str]:
    """The marker `path` under `root` as text, None when it is not a file."""
    target = root / path
    return target.read_bytes().decode(encoding=TEXT_ENCODING) if target.is_file() else None


def test_marker_reads_with_installed_tag(tmp_path: Path) -> None:
    """UB-2: `marker_text_tag` reads the tag from each marker the engine writes, and `installed_tag` the project's."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    cases = (("kiro-only", KIRO_ONLY, fx.NEWER_TAG, True), ("dual", DUAL, fx.OLDER_TAG, False))
    projects = {name: fx.make_project(tmp_path=tmp_path, trees=trees, name=name) for name, trees, _, _ in cases}
    reads: Dict[str, Tuple[int, str, List[str]]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_INSTALLED_TAG, NAME_MARKER_TEXT_TAG))
        for name, trees, tag, child in cases:
            root = projects[name].root
            outcome = engine.run(root=root, arguments=install_arguments(tag=tag, source=framework.url), child=child)
            texts = [marker_text(root=root, path=path) for path in marker_paths(trees=trees)]
            tags = [check.marker_text_tag(text=text) if text is not None else "<no marker>" for text in texts]
            reads[name] = (outcome.status, check.installed_tag(root=root), tags)
    expected = {name: (EXIT_SUCCESS, tag, [tag] * len(trees)) for name, trees, tag, _ in cases}
    assert reads == expected, "the engine's markers do not read as UB-2's `<sha> <date> <tag>`"


# --- AC-6.2: verify --offline reads only the lock and the files -----------------------------------------------------


def test_verify_offline_no_process_no_socket(tmp_path: Path) -> None:
    """AC-6.2: with every process start and socket refused, `verify --offline` names the edited and the deleted file
    and exits 20, opening only the lock files and the recorded paths."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    recorded = expected_files(tag=fx.OLDER_TAG, trees=DUAL, groups=GITHUB_GROUP)
    allowed = resolved(root=project.root, paths=(*LOCK_FILES, *recorded))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        installed = engine.run(
            root=project.root,
            arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
        )
        fx.write_bytes(path=project.root / fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT)
        (project.root / fx.TOOL_TARGET).unlink()
        patch.chdir(path=project.root)
        with fx.recording_opens() as opened, no_process_no_socket() as attempts:
            outcome = engine.run(root=project.root, arguments=verify_arguments(offline=True))
        seen = opened_paths(record=opened)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    assert attempts == [], f"verify --offline started a process or opened a socket (AC-6.2): {attempts}"
    assert outcome.status == EXIT_DRIFT, f"verify --offline: {outcome.described()}"
    assert unread_lines(outcome=outcome, words=VERIFY_WORDS) == [], outcome.described()
    named = {word: named_paths(outcome=outcome, word=word, words=VERIFY_WORDS) for word in VERIFY_WORDS}
    expected = {MISSING: [fx.TOOL_TARGET], DIFFERS: [fx.HOUSE_RULES_TARGET], LEFT_TO_MERGE: [], RELEASE_DIFFERS: []}
    assert named == expected, f"verify --offline: {outcome.described()}"
    assert sorted(seen - allowed) == [], "verify --offline opened files other than the lock and the recorded paths"
    assert (project.root / LOCK_PATH).resolve() in seen, "verify --offline did not read the lock"


# --- AC-6.4: verify checks the lock against its release -------------------------------------------------------------


def test_verify_online_names_release_mismatch(tmp_path: Path) -> None:
    """AC-6.4: an entry whose file and recorded digest were edited alike is not named by `verify --offline`, which
    exits 0, and is named `release differs` by `verify`, which exits 20; every git process is isolated."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        installed = engine.run(
            root=project.root,
            arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
        )
        edit_entry(root=project.root, path=fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT)
        offline = engine.run(root=project.root, arguments=verify_arguments(offline=True))
        expected_env = check.listing_env()
        patch.chdir(path=project.root)
        with fx.recording_processes() as record:
            online = engine.run(root=project.root, arguments=verify_arguments(offline=False, source=framework.url))
        processes = [call.argv for call in record.git_processes()]
        isolation = fx.isolation_failures(record=record, root=project.root, env=expected_env)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    assert offline.status == EXIT_SUCCESS, f"verify --offline: {offline.described()}"
    assert offline.lines() == [], f"verify --offline names a file that matches its recorded digest: {offline.lines()}"
    assert online.status == EXIT_DRIFT, f"verify: {online.described()}"
    assert unread_lines(outcome=online, words=VERIFY_WORDS) == [], online.described()
    named = {word: named_paths(outcome=online, word=word, words=VERIFY_WORDS) for word in VERIFY_WORDS}
    expected = {MISSING: [], DIFFERS: [], LEFT_TO_MERGE: [], RELEASE_DIFFERS: [fx.HOUSE_RULES_TARGET]}
    assert named == expected, f"verify: {online.described()}"
    assert processes, "verify started no git process to read the release"
    assert isolation == [], f"git calls of verify that are not isolated (AC-6.4): {isolation}"


# --- AC-6.5: verify without a lock ----------------------------------------------------------------------------------


def test_verify_no_lock(tmp_path: Path) -> None:
    """AC-6.5: without a lock, `verify`, with and without `--offline`, reports that no lock exists with exit 21 and
    writes nothing."""
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    source = (tmp_path / "no-framework.git").as_uri()
    before = fx.snapshot(root=project.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        lock_module = engine.module(name=LOCK_MODULE, names=(NAME_READ_LOCK,))
        errors = engine.module(name=ERRORS_MODULE, names=(NAME_NO_LOCK_ERROR,))
        with pytest.raises(expected_exception=errors.NoLockError) as caught:
            lock_module.read_lock(root=project.root)
        message = caught.value.message
        outcomes = {
            "verify --offline": engine.run(root=project.root, arguments=verify_arguments(offline=True)),
            "verify --offline, entry script": engine.run(
                root=project.root, arguments=verify_arguments(offline=True), child=True
            ),
            "verify": engine.run(root=project.root, arguments=verify_arguments(offline=False, source=source)),
        }
    failures = {
        name: outcome.described()
        for name, outcome in outcomes.items()
        if outcome.status != EXIT_NO_LOCK or message not in outcome.text()
    }
    assert failures == {}, f"verify without a lock does not exit {EXIT_NO_LOCK} with {message!r}: {failures}"
    assert changed_paths(before=before, after=fx.snapshot(root=project.root)) == [], "verify without a lock wrote"


# --- AC-10.2: the four statuses of verify ---------------------------------------------------------------------------


def test_verify_statuses_distinct(tmp_path: Path) -> None:
    """AC-10.2, D10: through the entry script, `verify --offline` exits 21 without a lock, 0 on an untouched install,
    20 after an edit and 1 on a corrupt lock, with a reason line (AC-10.1); `cli`'s four constants are those values,
    each distinct."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    offline = verify_arguments(offline=True)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch, names=tuple(EXIT_CONSTANTS))
        constants = {name: getattr(engine.cli, name) for name in EXIT_CONSTANTS}
        no_lock = engine.run(root=project.root, arguments=offline, child=True)
        installed = engine.run(
            root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url), child=True
        )
        success = engine.run(root=project.root, arguments=offline, child=True)
        fx.write_bytes(path=project.root / fx.TOOL_TARGET, data=fx.TOOL_OLDER + LOCAL_EDIT)
        drift = engine.run(root=project.root, arguments=offline, child=True)
        fx.write_bytes(path=project.root / LOCK_PATH, data=CORRUPT_LOCK)
        error = engine.run(root=project.root, arguments=offline, child=True)
    assert constants == dict(EXIT_CONSTANTS), f"cli's exit constants are {constants}, not D10's"
    assert len({constants[name] for name in VERIFY_CONSTANTS}) == len(VERIFY_CONSTANTS), constants
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    reached = {
        "EXIT_SUCCESS": success.status,
        "EXIT_DRIFT": drift.status,
        "EXIT_NO_LOCK": no_lock.status,
        "EXIT_ERROR": error.status,
    }
    expected = {name: EXIT_CONSTANTS[name] for name in VERIFY_CONSTANTS}
    details = {name: run.described() for name, run in zip(VERIFY_CONSTANTS, (success, drift, no_lock, error))}
    assert reached == expected, f"verify --offline's statuses: {details}"
    assert reason_lines(outcome=error), f"verify --offline on a corrupt lock gave no reason line: {error.described()}"


# --- AC-7.1: status prints the tag and the paths --------------------------------------------------------------------


def status_failures(*, outcome: Outcome, tag: str, paths: Sequence[str]) -> List[str]:
    """Each way `status`'s output is not the tag line followed by `paths`, one per line (AC-7.1)."""
    if outcome.status != EXIT_SUCCESS:
        return [f"status: {outcome.described()}"]
    lines = outcome.lines()
    if not lines or tag not in lines[0].split():
        return [f"the first line does not hold the tag {tag}: {lines}"]
    if lines[1:] != list(paths):
        return [f"the lines after the tag are {lines[1:]}, not {list(paths)}"]
    return []


def test_status_prints_tag_and_paths(tmp_path: Path) -> None:
    """AC-7.1: `status` prints the lock's release tag and then every install path the lock records, sorted, one per
    line, in process and through the entry script."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        installed = engine.run(
            root=project.root,
            arguments=install_arguments(tag=fx.NEWER_TAG, source=framework.url, groups=GITHUB_GROUP),
        )
        in_process = engine.run(root=project.root, arguments=STATUS_ARGUMENTS)
        child = engine.run(root=project.root, arguments=STATUS_ARGUMENTS, child=True)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    paths = sorted(expected_files(tag=fx.NEWER_TAG, trees=DUAL, groups=GITHUB_GROUP))
    failures = {
        "in process": status_failures(outcome=in_process, tag=fx.NEWER_TAG, paths=paths),
        "entry script": status_failures(outcome=child, tag=fx.NEWER_TAG, paths=paths),
    }
    assert failures == {"in process": [], "entry script": []}, f"AC-7.1: {failures}"


# --- AC-7.2: status reads only the lock -----------------------------------------------------------------------------


def test_status_reads_only_lock(tmp_path: Path) -> None:
    """AC-7.2: with every process start and socket refused, `status` completes, opening the lock JSON and no other
    file."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        installed = engine.run(root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url))
        patch.chdir(path=project.root)
        with fx.recording_opens() as opened, no_process_no_socket() as attempts:
            outcome = engine.run(root=project.root, arguments=STATUS_ARGUMENTS)
        seen = opened_paths(record=opened)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    assert attempts == [], f"status started a process or opened a socket (AC-7.2): {attempts}"
    assert outcome.status == EXIT_SUCCESS, f"status: {outcome.described()}"
    assert sorted(seen) == [(project.root / LOCK_PATH).resolve()], "status opened more than the lock JSON (AC-7.2)"


# --- AC-7.3: status without a lock ----------------------------------------------------------------------------------


def test_status_no_lock(tmp_path: Path) -> None:
    """AC-7.3: without a lock, `status` reports it with exit 21, in process and through the entry script, writing
    nothing."""
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    before = fx.snapshot(root=project.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        outcomes = {
            "in process": engine.run(root=project.root, arguments=STATUS_ARGUMENTS),
            "entry script": engine.run(root=project.root, arguments=STATUS_ARGUMENTS, child=True),
        }
    failures = {
        name: outcome.described()
        for name, outcome in outcomes.items()
        if outcome.status != EXIT_NO_LOCK or not outcome.text().strip()
    }
    assert failures == {}, f"status without a lock does not report it with exit {EXIT_NO_LOCK}: {failures}"
    assert changed_paths(before=before, after=fx.snapshot(root=project.root)) == [], "status without a lock wrote"


# --- UB-4: config/toolchain.json is never the lock ------------------------------------------------------------------


def test_toolchain_manifest_untouched(tmp_path: Path) -> None:
    """UB-4, D1: the lock files are not `config/toolchain.json`, and `install`, `verify --offline` and `verify` in a
    project that holds a decoy `config/toolchain.json` never open it and leave it as it was."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    decoy = project.root / TOOLCHAIN_PATH
    fx.write_bytes(path=decoy, data=TOOLCHAIN_DECOY)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        lock_module = engine.module(name=LOCK_MODULE, names=(NAME_LOCK_PATH, NAME_CHECKSUM_PATH))
        lock_files = (lock_module.LOCK_PATH, lock_module.CHECKSUM_PATH)
        patch.chdir(path=project.root)
        with fx.recording_opens() as opened:
            runs = {
                "install": engine.run(
                    root=project.root,
                    arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
                ),
                "verify --offline": engine.run(root=project.root, arguments=verify_arguments(offline=True)),
                "verify": engine.run(
                    root=project.root, arguments=verify_arguments(offline=False, source=framework.url)
                ),
            }
        decoy_opened = decoy.resolve() in opened_paths(record=opened)
    assert lock_files == (LOCK_PATH, CHECKSUM_PATH), f"the lock files are {lock_files}, not design D1's"
    assert TOOLCHAIN_PATH not in lock_files, "the lock is config/toolchain.json (UB-4)"
    failures = {name: run.described() for name, run in runs.items() if run.status != EXIT_SUCCESS}
    assert failures == {}, f"runs that did not succeed: {failures}"
    assert not decoy_opened, f"the engine opened {TOOLCHAIN_PATH} (UB-4, D1)"
    assert decoy.read_bytes() == TOOLCHAIN_DECOY, f"the engine changed {TOOLCHAIN_PATH}"


# ====================================================================================================================
# Task 6.1: `plan` and `apply` (design § Data flow `plan`, `make_plan` and `apply`; D2, D8, D10, D14)
# ====================================================================================================================

# --- The engine's names of task 6.3 (design § Components, D9) -------------------------------------------------------
COMMANDS_MODULE = "commands"
SETTINGS_MODULE = "framework_settings"
NAME_PLAN_COMMAND = "PlanCommand"
NAME_APPLY_COMMAND = "ApplyCommand"
NAME_RELEASE_TAG_KEY = "release_tag_key"
NAME_WRITE_ATOMICALLY = "write_atomically"
NAME_SETTINGS_ERROR = "SettingsError"
KWARG_NAME = "name"

# --- The command line of `plan` and `apply` (D14) -------------------------------------------------------------------
VERB_PLAN = "plan"
VERB_APPLY = "apply"
#: AC-4.1's form of the tag option: the string joined to it, so a string that opens with `-` is still its value.
RELEASE_EQUALS = f"{OPTION_RELEASE}="
#: A source no fetch may reach: `plan` without a lock refuses before the cache (D8 "Order").
MISSING_SOURCE_NAME = "no-framework.git"

# --- What `plan` prints (§ Data flow `plan` step 4) -----------------------------------------------------------------
REPLACE = "replace"
ADD = "add"
REMOVE = "remove"
CHANGED_SINCE_INSTALL = "changed since install"
#: The categories in the order `plan` prints them.
PLAN_CATEGORIES: Tuple[str, ...] = (REPLACE, ADD, REMOVE, CHANGED_SINCE_INSTALL)
PLAN_SEPARATOR = "\t"
PLAN_LINE = "{category}\t{path}"
#: Where `printed_plan` files a line that is not a category, a TAB and a path.
UNREAD_CATEGORY = ""

# --- Tags (AC-4.1, AC-4.3) ------------------------------------------------------------------------------------------
#: A release tag that orders before every fixture release, which the source does not hold.
EARLIER_TAG = "v2000.01.01"
#: A tag of the release form whose date is no calendar date.
NO_CALENDAR_DATE = "v2026.13.01"
#: Strings `release_tag_key` rejects: a branch, nothing, no calendar date, padding, a capital, short fields, a ref, a
#: line feed, a trailing dot, an option's dashes and digits that are not ASCII.
NON_TAG_EXAMPLES: Tuple[str, ...] = (
    fx.TRUNK,
    "",
    NO_CALENDAR_DATE,
    "v2000.02.30",
    "v2000.01.03 ",
    " v2000.01.03",
    "V2000.01.03",
    "v2000.1.3",
    "refs/tags/v2000.01.03",
    "v2000.01.03\n",
    "v2000.01.03.",
    "-v2000.01.03",
    OPTION_RELEASE,
    "v\uff12\uff10\uff10\uff10.01.03",
)
#: Near-misses of the tag form: field widths around the right ones, any month and day, an optional fourth field.
TAG_LIKE_PATTERN = r"v[0-9]{3,5}\.[0-9]{1,3}\.[0-9]{1,3}(?:\.[0-9]{0,3})?"
NON_TAG_TEXT_SIZE = 24
NON_TAG_PROPERTY_EXAMPLES = 150

# --- The branches (design D2) ---------------------------------------------------------------------------------------
BRANCH_PREFIX = "framework-update-"
#: `framework-update-<tag>` of the release the update installs.
UPDATE_BRANCH = f"{BRANCH_PREFIX}{fx.NEWER_TAG}"
#: The hand-run forms `framework-update-<YYYYMMDD>` and `framework-update-<YYYYMMDD>-<N>`, accepted for any release.
HAND_RUN_BRANCH = f"{BRANCH_PREFIX}20261227"
SECOND_HAND_RUN_BRANCH = f"{BRANCH_PREFIX}20261227-2"
THIRD_HAND_RUN_BRANCH = f"{BRANCH_PREFIX}20261227-3"
#: The branch of a release other than the one `apply` installs (AC-5.3).
OTHER_RELEASE_BRANCH = f"{BRANCH_PREFIX}{fx.OLDER_TAG}"

# --- The roots AC-5.3 refuses ---------------------------------------------------------------------------------------
WORKTREE_MODIFIED = "modified"
WORKTREE_STAGED = "staged"
WORKTREE_UNTRACKED = "untracked"
ROOT_MAIN = "main"
ROOT_OTHER_RELEASE = "another release's branch"
ROOT_DETACHED = "detached HEAD"
#: The roots whose `apply` the entry script runs; `cli.main` runs the others in process.
CHILD_REFUSALS: FrozenSet[str] = frozenset({WORKTREE_STAGED, ROOT_MAIN, ROOT_DETACHED})

# --- The fixture's own git calls ------------------------------------------------------------------------------------
INSTALL_COMMIT = "Install the framework"
EDIT_COMMIT = "Edit the installed files"
WORKTREE_ADD: Tuple[str, ...] = ("worktree", "add", "--quiet")
NEW_BRANCH_FLAG = "-b"
DETACH_FLAG = "--detach"
STAGE: Tuple[str, ...] = ("add", "--")
HIDE_UNTRACKED: Tuple[str, ...] = ("config", "status.showUntrackedFiles", "no")
PLAIN_STATUS: Tuple[str, ...] = ("status", "--porcelain")
#: The status `apply` judges the tree by (§ Git calls "Calls").
ENGINE_STATUS: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=normal")
REV_PARSE_HEAD: Tuple[str, ...] = ("rev-parse", "HEAD")
HEAD_REF_NAME: Tuple[str, ...] = ("rev-parse", "--symbolic-full-name", "HEAD")
EVERY_REF: Tuple[str, ...] = ("for-each-ref", "--format=%(refname) %(objectname)")
STAGED_ENTRIES: Tuple[str, ...] = ("ls-files", "--stage")
INDEX_FILE: Tuple[str, ...] = ("rev-parse", "--git-path", "index")
INFO_EXCLUDE = "info/exclude"
CREDENTIALS_EXCLUDE = f"{LINE_FEED}{CREDENTIALS_DIR}/{LINE_FEED}".encode(encoding=TEXT_ENCODING)
UNTRACKED_NOTE = "notes.txt"
UNTRACKED_BYTES = b"An untracked note\n"
#: A file the project holds where the newer release adds one (AC-4.5's last clause).
PROJECT_AGENT = b'{"name": "the project agent"}\n'
#: The git subcommands that commit, push or reach a remote (AC-5.4).
REMOTE_COMMANDS: FrozenSet[str] = frozenset({"commit", "push", "pull", "remote", "ls-remote"})

# --- AC-5.5's seam --------------------------------------------------------------------------------------------------
#: The write of `apply` the seam fails: the third, so two paths are written before it.
FAILING_WRITE = 3
INJECTED_FAILURE = "{name}: cannot be written: a failure the test injects (AC-5.5)"

# --- AC-10.1's table (D10; § Git calls "Calls" and "Process"; R2 §1) ------------------------------------------------
KIND_SUCCESS = "success"
KIND_REFUSAL = "refusal"
KIND_GIT_FAILURE = "git failure"
#: Each kind of row and its exit status.
KIND_STATUSES: Mapping[str, int] = MappingProxyType(
    {KIND_SUCCESS: EXIT_SUCCESS, KIND_REFUSAL: EXIT_REFUSED, KIND_GIT_FAILURE: EXIT_ERROR}
)
#: An existing directory that is not a git repository, its name holding a space.
NOT_A_REPOSITORY = "not a repository"
NOT_A_REPOSITORY_FILE = "README.txt"
NOT_A_REPOSITORY_BYTES = b"No git repository here\n"
FETCH_OPTIONS: Tuple[str, ...] = ("--no-auto-gc", "--no-tags", "--quiet")
FETCH_REFSPECS: Tuple[str, ...] = ("refs/tags/v*:refs/tags/v*", "refs/heads/main:refs/remotes/framework/main")
#: What the reason of a failed fetch names its step by.
FETCH_STEP = " ".join((FETCH_COMMAND, *FETCH_OPTIONS))
#: What a reason holds where git's message named the source.
SOURCE_PLACEHOLDER = "<source>"
SCRATCH_CACHE = "scratch-cache.git"
SCRATCH_INIT: Tuple[str, ...] = ("init", "--quiet", "--bare")
GIT_DIR_FLAG = "--git-dir={path}"


# --- The update states (AC-4.5's clauses over the fixture; § Correctness Properties AC-5.1, AC-5.2) -----------------


@dataclass(frozen=True)
class Edit:
    """A change a project makes to an installed path before an update: its new bytes, or None to delete the file."""

    path: str
    data: Optional[bytes]


@dataclass(frozen=True)
class UpdateCase:
    """One update from the older release to the newer: the project's name, its edits, the plan `plan` prints for it
    (category to paths, the fixture's literal), the paths the new lock leaves to the merge, and whether the entry script
    runs `apply`."""

    name: str
    edits: Tuple[Edit, ...]
    plan: Mapping[str, Tuple[str, ...]]
    left_to_merge: Tuple[str, ...]
    child: bool


#: The plan from the older release to the newer for an untouched dual install with the `github` group.
UNEDITED_PLAN: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {
        REPLACE: (fx.HOOKS_TARGET, fx.GUIDE_TARGET, fx.TOOL_TARGET),
        ADD: (fx.ADDED_RULE_TARGET, fx.ADDED_AGENT_TARGET),
        REMOVE: (fx.DROPPED_RULE_TARGET,),
        CHANGED_SINCE_INSTALL: (),
    }
)
#: A state with a path in each category: a locked file edited that the target keeps and one it changes, a locked file
#: deleted that the target keeps (not the only git hook: `apply` refuses a tree without `.githooks/`, design UB-8),
#: and a project file where the target adds one.
EACH_CATEGORY = UpdateCase(
    name="each-category",
    edits=(
        Edit(path=fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT),
        Edit(path=fx.TOOL_TARGET, data=fx.TOOL_OLDER + LOCAL_EDIT),
        Edit(path=fx.UTIL_TARGET, data=None),
        Edit(path=fx.ADDED_AGENT_TARGET, data=PROJECT_AGENT),
    ),
    plan=MappingProxyType(
        {
            REPLACE: (fx.HOOKS_TARGET, fx.GUIDE_TARGET),
            ADD: (fx.ADDED_RULE_TARGET,),
            REMOVE: (fx.DROPPED_RULE_TARGET,),
            CHANGED_SINCE_INSTALL: (fx.HOUSE_RULES_TARGET, fx.TOOL_TARGET, fx.UTIL_TARGET, fx.ADDED_AGENT_TARGET),
        }
    ),
    left_to_merge=(fx.HOUSE_RULES_TARGET, fx.TOOL_TARGET, fx.UTIL_TARGET, fx.ADDED_AGENT_TARGET),
    child=True,
)
#: A state whose changed paths include one the target drops, which the new lock does not record.
DROPPED_CHANGED = UpdateCase(
    name="dropped-changed",
    edits=(
        Edit(path=fx.DROPPED_RULE_TARGET, data=fx.DROPPED_RULE + LOCAL_EDIT),
        Edit(path=fx.UTIL_TARGET, data=fx.UTIL + LOCAL_EDIT),
    ),
    plan=MappingProxyType(
        {
            REPLACE: (fx.HOOKS_TARGET, fx.GUIDE_TARGET, fx.TOOL_TARGET),
            ADD: (fx.ADDED_RULE_TARGET, fx.ADDED_AGENT_TARGET),
            REMOVE: (),
            CHANGED_SINCE_INSTALL: (fx.DROPPED_RULE_TARGET, fx.UTIL_TARGET),
        }
    ),
    left_to_merge=(fx.UTIL_TARGET,),
    child=False,
)
UPDATE_CASES: Tuple[UpdateCase, ...] = (EACH_CATEGORY, DROPPED_CHANGED)


# --- Running `plan` and `apply` -------------------------------------------------------------------------------------


def load_update_engine(*, patch: pytest.MonkeyPatch, names: Sequence[str] = ()) -> Engine:
    """`load_engine`, then `commands.PlanCommand` and `commands.ApplyCommand` asserted defined (design § Components):
    until task 6.3 builds them, every row of task 6.1 fails on that assertion."""
    engine = load_engine(patch=patch, names=names)
    engine.module(name=COMMANDS_MODULE, names=(NAME_PLAN_COMMAND, NAME_APPLY_COMMAND))
    return engine


def plan_arguments(*, tag: str, source: str) -> List[str]:
    """`plan --release <tag> --source <source>` (D14)."""
    return [VERB_PLAN, OPTION_RELEASE, tag, OPTION_SOURCE, source]


def apply_arguments(*, tag: str, source: str) -> List[str]:
    """`apply --release <tag> --source <source>` (D14)."""
    return [VERB_APPLY, OPTION_RELEASE, tag, OPTION_SOURCE, source]


def plan_lines(*, plan: Mapping[str, Sequence[str]]) -> List[str]:
    """The lines `plan` prints for `plan` (category to paths): each category in print order, its paths sorted, each
    line the category, a TAB and the path (§ Data flow `plan` step 4)."""
    return [
        PLAN_LINE.format(category=category, path=path)
        for category in PLAN_CATEGORIES
        for path in sorted(plan[category])
    ]


def printed_plan(*, outcome: Outcome) -> Dict[str, List[str]]:
    """The paths `outcome`'s standard output names per category, each line read as the category, a TAB and the path;
    a line without a TAB is filed whole under `UNREAD_CATEGORY`."""
    plan: Dict[str, List[str]] = {category: [] for category in PLAN_CATEGORIES}
    for line in outcome.lines():
        category, separator, path = line.partition(PLAN_SEPARATOR)  # str.partition takes its separator positionally
        if separator:
            plan.setdefault(category, []).append(path)
        else:
            plan.setdefault(UNREAD_CATEGORY, []).append(line)
    return plan


def reason_lines(*, outcome: Outcome) -> List[str]:
    """The lines of `outcome`'s reasons that are not blank."""
    return [line for line in outcome.log.splitlines() if line.strip()]


def names_text(*, outcome: Outcome, text: str) -> bool:
    """`outcome` names `text`, as it is or as its `repr`."""
    printed = outcome.text()
    return text in printed or repr(text) in printed


def target_files(*, tag: str) -> Dict[str, bytes]:
    """The framework files of `tag` for a dual project with the `github` group: install path to installed content."""
    return expected_files(tag=tag, trees=DUAL, groups=GITHUB_GROUP)


# --- The update projects --------------------------------------------------------------------------------------------


def make_edits(*, root: Path, edits: Sequence[Edit]) -> None:
    """Each of `edits` under `root`: the file written with its bytes, or deleted."""
    for edit in edits:
        if edit.data is None:
            (root / edit.path).unlink()
        else:
            fx.write_bytes(path=root / edit.path, data=edit.data)


def installed_project(*, engine: Engine, tmp_path: Path, framework: Any, name: str, edits: Sequence[Edit] = ()) -> Any:
    """A dual project `name` with the older release installed in process with the `github` group, the install
    committed, then `edits` made and committed."""
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL, name=name)
    installed = engine.run(
        root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
    )
    assert installed.status == EXIT_SUCCESS, f"install in {name}: {installed.described()}"
    project.commit_all(message=INSTALL_COMMIT)
    if edits:
        make_edits(root=project.root, edits=edits)
        project.commit_all(message=EDIT_COMMIT)
    return project


def add_worktree(*, project: Any, tmp_path: Path, name: str, branch: Optional[str]) -> Path:
    """A linked worktree of `project` at `tmp_path / name`, on the new branch `branch`, or on a detached HEAD for
    None."""
    path = tmp_path / name
    head = [DETACH_FLAG] if branch is None else [NEW_BRANCH_FLAG, branch]
    project.git(args=[*WORKTREE_ADD, *head, path.as_posix()])
    return path


@dataclass(frozen=True)
class UpdateRun:
    """One update of an `UpdateCase` in its `framework-update-<tag>` worktree: the outcomes of `plan` and `apply`, and
    the worktree's `snapshot` before and after."""

    case: UpdateCase
    planned: Outcome
    applied: Outcome
    before: Mapping[str, Optional[bytes]]
    after: Mapping[str, Optional[bytes]]


def run_update(*, engine: Engine, tmp_path: Path, framework: Any, case: UpdateCase) -> UpdateRun:
    """`case`'s project with the older release installed and its edits committed, then `plan` and `apply` of the
    newer release in a new worktree on `framework-update-<newer tag>`."""
    project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name=case.name, edits=case.edits)
    worktree = add_worktree(project=project, tmp_path=tmp_path, name=f"{case.name}-update", branch=UPDATE_BRANCH)
    before = fx.snapshot(root=worktree)
    planned = engine.run(root=worktree, arguments=plan_arguments(tag=fx.NEWER_TAG, source=framework.url))
    applied = engine.run(
        root=worktree, arguments=apply_arguments(tag=fx.NEWER_TAG, source=framework.url), child=case.child
    )
    return UpdateRun(case=case, planned=planned, applied=applied, before=before, after=fx.snapshot(root=worktree))


# --- What `apply` leaves (AC-5.1, AC-5.2) ---------------------------------------------------------------------------


def files_only(*, snapshot: Mapping[str, Optional[bytes]]) -> Dict[str, bytes]:
    """The files of a `snapshot`, path to bytes, without its directories."""
    return {path: data for path, data in snapshot.items() if data is not None}


def apply_failures(
    *,
    before: Mapping[str, Optional[bytes]],
    after: Mapping[str, Optional[bytes]],
    plan: Mapping[str, Sequence[str]],
    target: Mapping[str, bytes],
    lock_files: Sequence[str] = LOCK_FILES,
) -> List[str]:
    """Each way `after` departs from AC-5.1 for `plan`, what `plan` printed for `before`: a `replace` or `add` file
    without the target's bytes, a `remove` path still there, a `changed since install` path not as it was, and a
    change to any path but those and `lock_files`, the two lock files unless the caller judges their bytes itself."""
    old = files_only(snapshot=before)
    new = files_only(snapshot=after)
    failures = [
        f"{path} holds {new.get(path)!r}, not the target's {target.get(path)!r}"
        for path in (*plan[REPLACE], *plan[ADD])
        if new.get(path) != target.get(path)
    ]
    failures.extend(f"the {REMOVE} path {path} is still there" for path in plan[REMOVE] if path in new)
    failures.extend(
        f"the {CHANGED_SINCE_INSTALL} path {path} went from {old.get(path)!r} to {new.get(path)!r}"
        for path in plan[CHANGED_SINCE_INSTALL]
        if new.get(path) != old.get(path)
    )
    changed = sorted(path for path in {*old, *new} if old.get(path) != new.get(path))
    expected = sorted({*plan[REPLACE], *plan[ADD], *plan[REMOVE], *lock_files})
    if changed != expected:
        failures.append(f"apply changed {changed}, not the planned paths and the lock files {expected}")
    return failures


def update_lock_failures(
    *,
    after: Mapping[str, Optional[bytes]],
    tag: str,
    files: Mapping[str, bytes],
    left_to_merge: Sequence[str],
    classes: Optional[Mapping[str, str]] = None,
) -> List[str]:
    """Each way the lock files in `after` are not those `apply` of `tag` writes for the target `files` over the
    `github` group (AC-5.2): one checksum line per target file with its target digest, and the JSON's tag, groups,
    files, `left_to_merge` and `classes`, each target file's of `classes`, `managed` by default (issue #170 AC-1.1,
    AC-1.2, UB-10)."""
    failures: List[str] = []
    expected_checksums = checksum_file(digests=file_digests(files=files))
    if after.get(CHECKSUM_PATH) != expected_checksums:
        failures.append(f"{CHECKSUM_PATH} holds {after.get(CHECKSUM_PATH)!r}, not {expected_checksums!r}")
    document, problem = lock_document(data=after.get(LOCK_PATH))
    if document is None:
        return [*failures, problem]
    expected = {
        FIELD_RELEASE_TAG: tag,
        FIELD_GROUPS: sorted(GITHUB_GROUP),
        FIELD_FILES: {path: fx.INSTALL_SOURCES[path] for path in files},
        FIELD_LEFT_TO_MERGE: sorted(left_to_merge),
        FIELD_CLASSES: expected_classes(files=files, classes=classes),
    }
    failures.extend(
        f"{LOCK_PATH} {name} is {document.get(name)!r}, not {value!r}"
        for name, value in expected.items()
        if document.get(name) != value
    )
    return failures


def update_failures(*, run: UpdateRun, target: Mapping[str, bytes]) -> List[str]:
    """Each way `run` departs from AC-5.1 and AC-5.2: `plan`'s lines, `apply`'s status, the paths it changed, and the
    lock it wrote, whose `left_to_merge` is the target paths `plan` named `changed since install`."""
    failures: List[str] = []
    expected_lines = plan_lines(plan=run.case.plan)
    if run.planned.status != EXIT_SUCCESS or run.planned.lines() != expected_lines:
        failures.append(f"plan does not print {expected_lines}: {run.planned.described()}")
    if run.applied.status != EXIT_SUCCESS:
        failures.append(f"apply: {run.applied.described()}")
    printed = printed_plan(outcome=run.planned)
    merged = sorted(path for path in printed[CHANGED_SINCE_INSTALL] if path in target)
    if merged != sorted(run.case.left_to_merge):
        failures.append(f"the target paths plan names {CHANGED_SINCE_INSTALL} are {merged}")
    failures.extend(apply_failures(before=run.before, after=run.after, plan=printed, target=target))
    failures.extend(
        update_lock_failures(after=run.after, tag=fx.NEWER_TAG, files=target, left_to_merge=run.case.left_to_merge)
    )
    return failures


# --- Refusals (D10, AC-5.3, AC-10.3) --------------------------------------------------------------------------------


def refusal_problems(*, outcome: Outcome, changed: Sequence[str]) -> List[str]:
    """Each way a refusal departs from D10 and AC-10.3: an exit other than 22, no reason line, a changed path."""
    problems = [] if outcome.status == EXIT_REFUSED else [f"exit {outcome.status}, not {EXIT_REFUSED}"]
    if not reason_lines(outcome=outcome):
        problems.append("no reason line")
    if changed:
        problems.append(f"it changed {list(changed)}")
    return problems


def refusal_failures(*, results: Mapping[str, Tuple[Outcome, Sequence[str]]]) -> Dict[str, List[str]]:
    """Each refusal of `results` (name to its outcome and the paths it changed) that departs from D10 or AC-10.3."""
    failures: Dict[str, List[str]] = {}
    for name, (outcome, changed) in results.items():
        problems = refusal_problems(outcome=outcome, changed=changed)
        if problems:
            failures[name] = [*problems, outcome.described()]
    return failures


def dirty_worktrees(*, project: Any, tmp_path: Path) -> Dict[str, Path]:
    """Worktrees of `project` on branches D2 accepts whose trees are not clean: a modified file, a staged one, and an
    untracked one, which `status.showUntrackedFiles=no` in the project's config hides from a plain `git status`."""
    modified = add_worktree(project=project, tmp_path=tmp_path, name=WORKTREE_MODIFIED, branch=UPDATE_BRANCH)
    fx.write_bytes(path=modified / fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT)
    staged = add_worktree(project=project, tmp_path=tmp_path, name=WORKTREE_STAGED, branch=HAND_RUN_BRANCH)
    fx.write_bytes(path=staged / fx.UTIL_TARGET, data=fx.UTIL + LOCAL_EDIT)
    project.git(args=[*STAGE, fx.UTIL_TARGET], cwd=staged)
    project.git(args=HIDE_UNTRACKED)
    untracked = add_worktree(project=project, tmp_path=tmp_path, name=WORKTREE_UNTRACKED, branch=SECOND_HAND_RUN_BRANCH)
    fx.write_bytes(path=untracked / UNTRACKED_NOTE, data=UNTRACKED_BYTES)
    return {WORKTREE_MODIFIED: modified, WORKTREE_STAGED: staged, WORKTREE_UNTRACKED: untracked}


def wrong_branch_roots(*, project: Any, tmp_path: Path) -> Dict[str, Path]:
    """Clean trees of `project` on branches D2 refuses for the newer release: `main`, the older release's branch and a
    detached HEAD."""
    return {
        ROOT_MAIN: project.root,
        ROOT_OTHER_RELEASE: add_worktree(
            project=project, tmp_path=tmp_path, name="other-release", branch=OTHER_RELEASE_BRANCH
        ),
        ROOT_DETACHED: add_worktree(project=project, tmp_path=tmp_path, name="detached", branch=None),
    }


def guarded_files(*, root: Path) -> Dict[str, Optional[bytes]]:
    """Both lock files and both markers under `root`, each path's bytes, None where it is not a file (AC-10.3)."""
    paths = (*LOCK_FILES, *marker_paths(trees=DUAL))
    return {path: (root / path).read_bytes() if (root / path).is_file() else None for path in paths}


@dataclass(frozen=True)
class RefusalCase:
    """One refusal of AC-10.3: its name, the root it runs from, its verb and tag, and whether the entry script runs
    it."""

    name: str
    root: Path
    verb: str
    tag: str
    child: bool

    def arguments(self, *, source: str) -> List[str]:
        """`<verb> --release <tag> --source <source>`, the shape `plan`, `apply` and `install` share."""
        return [self.verb, OPTION_RELEASE, self.tag, OPTION_SOURCE, source]


#: The tags `plan` refuses with the older release locked (AC-4.1 to AC-4.3), each with whether the entry script runs it.
PLAN_REFUSED_TAGS: Tuple[Tuple[str, bool], ...] = (
    (fx.TRUNK, False),
    (NO_CALENDAR_DATE, True),
    (EARLIER_TAG, False),
    (fx.SIDE_TAG, True),
    (fx.ABSENT_TAG, False),
)
#: The tags `apply` refuses in a clean worktree on a branch D2 accepts, each with whether the entry script runs it.
APPLY_REFUSED_TAGS: Tuple[Tuple[str, bool], ...] = ((fx.TRUNK, True), (EARLIER_TAG, False), (fx.SIDE_TAG, True))


def refusal_cases(*, project: Path, lockless: Path, apply_roots: Mapping[str, Path], clean: Path) -> List[RefusalCase]:
    """Every refusal of `plan`, `apply` and `install` (AC-1.5, AC-1.6, AC-4.1 to AC-4.4, AC-5.3): `project` holds the
    older release, `lockless` no lock, `apply_roots` are AC-5.3's roots and `clean` a clean worktree on a hand-run
    branch."""
    cases = [
        RefusalCase(name=f"plan of {tag!r}", root=project, verb=VERB_PLAN, tag=tag, child=child)
        for tag, child in PLAN_REFUSED_TAGS
    ]
    cases.extend(
        RefusalCase(name=f"apply: {name}", root=root, verb=VERB_APPLY, tag=fx.NEWER_TAG, child=name in CHILD_REFUSALS)
        for name, root in apply_roots.items()
    )
    cases.extend(
        RefusalCase(name=f"apply of {tag!r}", root=clean, verb=VERB_APPLY, tag=tag, child=child)
        for tag, child in APPLY_REFUSED_TAGS
    )
    cases.extend(
        (
            RefusalCase(name="plan without a lock", root=lockless, verb=VERB_PLAN, tag=fx.NEWER_TAG, child=True),
            RefusalCase(name="apply without a lock", root=lockless, verb=VERB_APPLY, tag=fx.NEWER_TAG, child=False),
            RefusalCase(name="install over the lock", root=project, verb=VERB_INSTALL, tag=fx.NEWER_TAG, child=False),
            RefusalCase(name="install of 'main'", root=lockless, verb=VERB_INSTALL, tag=fx.TRUNK, child=True),
        )
    )
    return cases


def refused_run(*, engine: Engine, case: RefusalCase, source: str) -> List[str]:
    """`case` run once: each way it departs from D10 and AC-10.3, an exit other than 22, no reason, or a change to the
    `snapshot`, a lock file or a marker under its root."""
    before = fx.snapshot(root=case.root)
    guarded = guarded_files(root=case.root)
    outcome = engine.run(root=case.root, arguments=case.arguments(source=source), child=case.child)
    problems = refusal_problems(
        outcome=outcome, changed=changed_paths(before=before, after=fx.snapshot(root=case.root))
    )
    guarded_after = guarded_files(root=case.root)
    if guarded_after != guarded:
        problems.append(f"the lock files or markers changed: {changed_paths(before=guarded, after=guarded_after)}")
    return [*problems, outcome.described()] if problems else []


# --- AC-5.4: the repository and the credentials ---------------------------------------------------------------------


def ignore_credentials(*, project: Any) -> None:
    """`credentials/` in the project's `info/exclude`, which its linked worktrees share, so a credentials file in one
    leaves its tree clean."""
    exclude = project.root / fx.GIT_DIR_NAME / INFO_EXCLUDE
    existing = exclude.read_bytes() if exclude.is_file() else b""
    fx.write_bytes(path=exclude, data=existing + CREDENTIALS_EXCLUDE)


def index_digest(*, project: Any, worktree: Path) -> str:
    """The SHA-256 of `worktree`'s index file, the one `rev-parse --git-path index` names."""
    named = Path(project.git(args=INDEX_FILE, cwd=worktree).strip())
    index = named if named.is_absolute() else worktree / named
    return sha256_hex(data=index.read_bytes())


def repository_state(*, project: Any, worktree: Path) -> Dict[str, str]:
    """What AC-5.4 keeps: the worktree's HEAD and the ref it names, the main checkout's HEAD, every ref, the staged
    entries and the index file's digest."""
    return {
        "HEAD": project.git(args=REV_PARSE_HEAD, cwd=worktree),
        "the ref HEAD names": project.git(args=HEAD_REF_NAME, cwd=worktree),
        "the main checkout's HEAD": project.git(args=REV_PARSE_HEAD),
        "every ref": project.git(args=EVERY_REF, cwd=worktree),
        "the staged entries": project.git(args=STAGED_ENTRIES, cwd=worktree),
        "the index file": index_digest(project=project, worktree=worktree),
    }


# --- AC-5.5's seam --------------------------------------------------------------------------------------------------


def relative_target(*, root: Path, given: Any) -> str:
    """The path `given` to a write as an install path below `root`, or whole when it lies outside."""
    target = Path(os.fsdecode(filename=given)).resolve()
    try:
        return target.relative_to(root.resolve()).as_posix()
    except ValueError:
        return target.as_posix()


class FailingWrites:
    """A stand-in for `framework_settings.write_atomically` that raises the module's `SettingsError` on its `failing`th
    call and delegates every other to the real one; `written` lists the paths below `root` written, in order."""

    def __init__(self, *, settings: ModuleType, root: Path, failing: int) -> None:
        self.settings = settings
        self.real = settings.write_atomically
        self.root = root
        self.failing = failing
        self.calls = 0
        self.written: List[str] = []

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.calls += 1
        if self.calls == self.failing:
            raise self.settings.SettingsError(message=INJECTED_FAILURE.format(name=kwargs.get(KWARG_NAME)))
        self.real(*args, **kwargs)
        self.written.append(relative_target(root=self.root, given=kwargs.get(fx.KWARG_PATH, args[0] if args else "")))


# --- AC-10.1's git failure ------------------------------------------------------------------------------------------


def not_a_repository(*, tmp_path: Path) -> Path:
    """An existing directory under `tmp_path` that is not a git repository, its name holding a space."""
    directory = tmp_path / NOT_A_REPOSITORY
    fx.write_bytes(path=directory / NOT_A_REPOSITORY_FILE, data=NOT_A_REPOSITORY_BYTES)
    return directory


def directory_source_forms(*, directory: Path) -> List[str]:
    """§ Git calls "Process"'s forms of a directory source, longest first: as given, as passed to git
    (`Path.resolve().as_uri()`) and as `Path.resolve().as_posix()`, the form git prints for a `file:` URL."""
    resolved = directory.resolve()
    return sorted({str(directory), resolved.as_uri(), resolved.as_posix()}, key=len, reverse=True)


def git_fetch_message(*, tmp_path: Path, directory: Path) -> str:
    """git's own standard error for § Git calls' fetch from `directory`'s `file:` URL into a scratch bare repository,
    folded to one line, each form of the source replaced by `<source>`: the message AC-10.1's reason carries."""
    scratch = tmp_path / SCRATCH_CACHE
    made = fx.run_bounded(argv=[fx.GIT_PROGRAM, *SCRATCH_INIT, scratch.as_posix()], cwd=tmp_path)
    assert made.returncode == fx.GIT_SUCCESS, fx.outcome(completed=made)
    fetch = [FETCH_COMMAND, *FETCH_OPTIONS, directory.resolve().as_uri(), *FETCH_REFSPECS]
    fetched = fx.run_bounded(argv=[fx.GIT_PROGRAM, GIT_DIR_FLAG.format(path=scratch.as_posix()), *fetch], cwd=tmp_path)
    assert fetched.returncode != fx.GIT_SUCCESS and fetched.stderr.strip(), fx.outcome(completed=fetched)
    message = " ".join(fetched.stderr.split())
    for form in directory_source_forms(directory=directory):
        message = message.replace(form, SOURCE_PLACEHOLDER)  # str.replace takes its values positionally
    return message


@dataclass(frozen=True)
class VerbCase:
    """One row of AC-10.1's table: the verb, the kind of outcome it shows, the root it runs from, its arguments, and
    whether the entry script runs it."""

    verb: str
    kind: str
    root: Path
    arguments: Tuple[str, ...]
    child: bool


def verb_cases(
    *, project: Path, fresh: Path, update: Path, hand_run: Path, source: str, broken: str
) -> Tuple[VerbCase, ...]:
    """AC-10.1's rows after the install: `project` holds the older release, `update` and `hand_run` are its clean
    worktrees on `framework-update-<newer tag>` and on a hand-run branch, `fresh` has no lock, and `broken` names an
    existing directory that is not a git repository."""
    newer, absent = fx.NEWER_TAG, fx.ABSENT_TAG
    return (
        VerbCase(verb=VERB_STATUS, kind=KIND_SUCCESS, root=project, arguments=STATUS_ARGUMENTS, child=False),
        VerbCase(
            verb=VERB_VERIFY,
            kind=KIND_SUCCESS,
            root=project,
            arguments=tuple(verify_arguments(offline=True)),
            child=True,
        ),
        VerbCase(
            verb=VERB_VERIFY,
            kind=KIND_SUCCESS,
            root=project,
            arguments=tuple(verify_arguments(offline=False, source=source)),
            child=False,
        ),
        VerbCase(
            verb=VERB_PLAN,
            kind=KIND_SUCCESS,
            root=project,
            arguments=tuple(plan_arguments(tag=newer, source=source)),
            child=True,
        ),
        VerbCase(
            verb=VERB_PLAN,
            kind=KIND_REFUSAL,
            root=project,
            arguments=tuple(plan_arguments(tag=fx.TRUNK, source=source)),
            child=False,
        ),
        VerbCase(
            verb=VERB_PLAN,
            kind=KIND_GIT_FAILURE,
            root=project,
            arguments=tuple(plan_arguments(tag=absent, source=broken)),
            child=False,
        ),
        VerbCase(
            verb=VERB_APPLY,
            kind=KIND_SUCCESS,
            root=update,
            arguments=tuple(apply_arguments(tag=newer, source=source)),
            child=False,
        ),
        VerbCase(
            verb=VERB_APPLY,
            kind=KIND_REFUSAL,
            root=project,
            arguments=tuple(apply_arguments(tag=newer, source=source)),
            child=True,
        ),
        VerbCase(
            verb=VERB_APPLY,
            kind=KIND_GIT_FAILURE,
            root=hand_run,
            arguments=tuple(apply_arguments(tag=absent, source=broken)),
            child=True,
        ),
        VerbCase(
            verb=VERB_INSTALL,
            kind=KIND_REFUSAL,
            root=project,
            arguments=tuple(install_arguments(tag=newer, source=source)),
            child=False,
        ),
        VerbCase(
            verb=VERB_INSTALL,
            kind=KIND_GIT_FAILURE,
            root=fresh,
            arguments=tuple(install_arguments(tag=fx.OLDER_TAG, source=broken)),
            child=True,
        ),
    )


def git_failure_problems(*, label: str, outcome: Outcome, child: bool, message: str, forms: Sequence[str]) -> List[str]:
    """Each way a git failure's reasons depart from AC-10.1: no line names the step and carries git's `message`, more
    than one reason line from the entry script (which logs at its `basicConfig` level), and a form of the source in
    the output."""
    reasons = reason_lines(outcome=outcome)
    problems: List[str] = []
    if not any(FETCH_STEP in line and message in line for line in reasons):
        problems.append(f"{label}: no reason line names `{FETCH_STEP}` and carries git's message {message!r}")
    if child and len(reasons) != 1:
        problems.append(f"{label}: {len(reasons)} reason lines, not one")
    leaked = [form for form in forms if form in outcome.text()]
    if leaked:
        problems.append(f"{label}: the output holds the source as {leaked}")
    return problems


def verb_case_problems(*, case: VerbCase, outcome: Outcome, message: str, forms: Sequence[str]) -> List[str]:
    """Each way `outcome` departs from AC-10.1 for `case`: its kind's exit status; for a refusal or a git failure, a
    reason line; for a git failure, `git_failure_problems`."""
    label = f"{case.verb} {case.kind}{' through the entry script' if case.child else ''}"
    expected = KIND_STATUSES[case.kind]
    problems = [] if outcome.status == expected else [f"{label}: exit {outcome.status}, not {expected}"]
    if case.kind != KIND_SUCCESS and not reason_lines(outcome=outcome):
        problems.append(f"{label}: no reason line")
    if case.kind == KIND_GIT_FAILURE:
        problems.extend(
            git_failure_problems(label=label, outcome=outcome, child=case.child, message=message, forms=forms)
        )
    return [*problems, f"{label}: {outcome.described()}"] if problems else []


# --- AC-4.1: a string that is no release tag ------------------------------------------------------------------------


def test_plan_refuses_non_tag(tmp_path: Path) -> None:
    """AC-4.1, D8 "Order": for every string `release_tag_key` rejects, passed as `--release=<string>`, `plan` exits 22
    naming the string, with no git process started."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_RELEASE_TAG_KEY,))
        accepted = [text for text in NON_TAG_EXAMPLES if check.release_tag_key(tag=text) is not None]
        assert accepted == [], f"release_tag_key accepts these examples of a non-tag: {accepted}"
        installed = engine.run(
            root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
        )
        assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"

        def rejected(text: str) -> bool:
            return check.release_tag_key(tag=text) is None

        non_tags = st.one_of(
            st.sampled_from(elements=NON_TAG_EXAMPLES),
            st.text(max_size=NON_TAG_TEXT_SIZE),
            st.from_regex(regex=TAG_LIKE_PATTERN, fullmatch=True),
        ).filter(condition=rejected)

        @hypothesis.settings(max_examples=NON_TAG_PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(text=non_tags)
        def plan_refuses(text: str) -> None:
            arguments = [VERB_PLAN, f"{RELEASE_EQUALS}{text}", OPTION_SOURCE, framework.url]
            with fx.recording_processes() as record:
                outcome = engine.run(root=project.root, arguments=arguments)
            started = [call.argv for call in record.git_processes()]
            assert outcome.status == EXIT_REFUSED, f"plan --release={text!r}: {outcome.described()}"
            assert names_text(outcome=outcome, text=text), f"plan does not name {text!r}: {outcome.described()}"
            assert started == [], f"plan --release={text!r} started git before its tag check (D8 'Order'): {started}"

        plan_refuses()


# --- AC-4.3: a tag before the lock's --------------------------------------------------------------------------------


def test_plan_refuses_older_tag(tmp_path: Path) -> None:
    """AC-4.3: with the newer release locked, `plan` of the older release exits 22 naming both tags and writes nothing,
    in process and through the entry script; `plan` of the lock's own tag is not refused and names no path."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    older = plan_arguments(tag=fx.OLDER_TAG, source=framework.url)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        installed = engine.run(
            root=project.root, arguments=install_arguments(tag=fx.NEWER_TAG, source=framework.url, groups=GITHUB_GROUP)
        )
        before = fx.snapshot(root=project.root)
        refused = {
            "in process": engine.run(root=project.root, arguments=older),
            "entry script": engine.run(root=project.root, arguments=older, child=True),
        }
        changed = changed_paths(before=before, after=fx.snapshot(root=project.root))
        same = engine.run(root=project.root, arguments=plan_arguments(tag=fx.NEWER_TAG, source=framework.url))
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    failures = {
        name: outcome.described()
        for name, outcome in refused.items()
        if outcome.status != EXIT_REFUSED or fx.OLDER_TAG not in outcome.text() or fx.NEWER_TAG not in outcome.text()
    }
    assert failures == {}, f"plan of a tag before the lock's does not exit {EXIT_REFUSED} naming both: {failures}"
    assert changed == [], f"the refused plan changed {changed}"
    assert same.status == EXIT_SUCCESS, f"plan of the lock's own tag (AC-4.3: not refused): {same.described()}"
    assert same.lines() == [], f"plan of the lock's own tag names paths: {same.lines()}"


# --- AC-4.4: no lock ------------------------------------------------------------------------------------------------


def test_plan_refuses_without_lock(tmp_path: Path) -> None:
    """AC-4.4: in a project with no lock, `plan` exits 22 with a reason, in process and through the entry script, and
    writes nothing."""
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    arguments = plan_arguments(tag=fx.NEWER_TAG, source=(tmp_path / MISSING_SOURCE_NAME).as_uri())
    before = fx.snapshot(root=project.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        outcomes = {
            "in process": engine.run(root=project.root, arguments=arguments),
            "entry script": engine.run(root=project.root, arguments=arguments, child=True),
        }
    failures = {
        name: outcome.described()
        for name, outcome in outcomes.items()
        if outcome.status != EXIT_REFUSED or not reason_lines(outcome=outcome)
    }
    assert failures == {}, f"plan without a lock does not exit {EXIT_REFUSED} with a reason: {failures}"
    assert changed_paths(before=before, after=fx.snapshot(root=project.root)) == [], "plan without a lock wrote"


# --- AC-4.7: plan writes nothing ------------------------------------------------------------------------------------


def test_plan_writes_nothing(tmp_path: Path) -> None:
    """AC-4.7: `plan`, in process and through the entry script, prints the fixture's literal plan of a state with a
    path in each category and leaves the project's `snapshot` unchanged: no project file, no lock, no marker."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    arguments = plan_arguments(tag=fx.NEWER_TAG, source=framework.url)
    runs: Dict[str, Tuple[Outcome, List[str]]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(
            engine=engine, tmp_path=tmp_path, framework=framework, name=EACH_CATEGORY.name, edits=EACH_CATEGORY.edits
        )
        before = fx.snapshot(root=project.root)
        for name, child in (("in process", False), ("entry script", True)):
            outcome = engine.run(root=project.root, arguments=arguments, child=child)
            runs[name] = (outcome, changed_paths(before=before, after=fx.snapshot(root=project.root)))
    expected = plan_lines(plan=EACH_CATEGORY.plan)
    details = {name: outcome.described() for name, (outcome, _) in runs.items()}
    assert {name: outcome.status for name, (outcome, _) in runs.items()} == dict.fromkeys(runs, EXIT_SUCCESS), details
    printed = {name: outcome.lines() for name, (outcome, _) in runs.items()}
    assert printed == dict.fromkeys(runs, expected), f"plan does not print {expected}: {details}"
    changed = {name: paths for name, (_, paths) in runs.items()}
    assert changed == dict.fromkeys(runs, []), f"plan changed project paths (AC-4.7): {changed}"


# --- AC-4.8: plan's git calls are isolated --------------------------------------------------------------------------


def test_plan_git_calls_are_isolated(tmp_path: Path) -> None:
    """AC-4.8: every git process of a `plan` and of a `plan` that fetches carries § Git calls' prefix and the child
    mapping of `listing_env()`, runs from the root with no shell, names the source only as a fetch's repository and
    never the project's remote, and nothing under `credentials/` is opened."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    fx.write_bytes(path=project.root / CREDENTIALS_FILE, data=FAKE_TOKEN)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        installed = engine.run(
            root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
        )
        for variable in ASKPASS_VARIABLES:
            patch.setenv(name=variable, value=ASKPASS_PROGRAM)
        patch.setenv(name=TERMINAL_PROMPT_VARIABLE, value=TERMINAL_PROMPT_ON)
        expected_env = check.listing_env()
        patch.chdir(path=project.root)
        with fx.recording_opens() as opened, fx.recording_processes() as record:
            planned = engine.run(root=project.root, arguments=plan_arguments(tag=fx.NEWER_TAG, source=framework.url))
            fetching = engine.run(root=project.root, arguments=plan_arguments(tag=fx.ABSENT_TAG, source=framework.url))
        processes = [call.argv for call in record.git_processes()]
        fetches = record.git_commands(command=FETCH_COMMAND)
        isolation = fx.isolation_failures(record=record, root=project.root, env=expected_env)
        sources = source_failures(record=record, framework=framework)
        origins = origin_uses(record=record, origin=project.origin)
        credentials = opened.with_part(name=CREDENTIALS_DIR)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    assert planned.status == EXIT_SUCCESS, f"plan: {planned.described()}"
    assert fetching.status == EXIT_REFUSED, f"plan of a tag the source lacks (AC-4.2): {fetching.described()}"
    assert processes, "plan started no git process"
    assert fetches, f"plan of a tag the cache lacks fetched nothing: {processes}"
    assert isolation == [], f"git calls of plan that are not isolated (AC-4.8): {isolation}"
    assert sources == [], f"the source outside a fetch's repository argument (AC-4.8): {sources}"
    assert origins == [], f"git calls of plan that name the project's remote (AC-4.8): {origins}"
    assert credentials == [], f"plan opened paths under credentials/ (AC-4.8): {credentials}"


# --- AC-5.1: apply follows the plan ---------------------------------------------------------------------------------


def test_apply_follows_plan(tmp_path: Path) -> None:
    """AC-5.1, UB-3: in a clean `framework-update-<tag>` worktree whose state puts a path in each category, `apply`
    writes the `replace` and `add` files with the target's bytes, deletes the `remove` paths, leaves the `changed since
    install` files byte-identical and changes nothing else but the lock, which names the target; the paths are the
    ones `plan` prints for the same state."""
    assert all(EACH_CATEGORY.plan[category] for category in PLAN_CATEGORIES), "the state lacks a category (AC-5.1)"
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        run = run_update(engine=engine, tmp_path=tmp_path, framework=framework, case=EACH_CATEGORY)
    target = target_files(tag=fx.NEWER_TAG)
    expected_lines = plan_lines(plan=EACH_CATEGORY.plan)
    assert run.planned.status == EXIT_SUCCESS, f"plan: {run.planned.described()}"
    assert run.planned.lines() == expected_lines, f"plan does not print {expected_lines}: {run.planned.described()}"
    assert run.applied.status == EXIT_SUCCESS, f"apply: {run.applied.described()}"
    failures = apply_failures(before=run.before, after=run.after, plan=printed_plan(outcome=run.planned), target=target)
    assert failures == [], f"apply departs from the plan it follows (AC-5.1): {failures}"
    document, problem = lock_document(data=run.after.get(LOCK_PATH))
    assert document is not None, problem
    named = (document.get(FIELD_RELEASE_TAG), document.get(FIELD_FILES))
    expected = (fx.NEWER_TAG, {path: fx.INSTALL_SOURCES[path] for path in target})
    assert named == expected, f"the lock apply wrote names {named}, not the target {expected}"


# --- AC-5.2: the lock records the target and the paths left to the merge -------------------------------------------


def test_apply_lock_records_target_and_left_to_merge(tmp_path: Path) -> None:
    """AC-5.2: after `apply`, the checksum file holds the target digest of every target file, the changed ones
    included, and `left_to_merge` is the target paths `plan` named `changed since install`, so a changed path the
    target drops is left out; one update runs `apply` in process, the other through the entry script."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        runs = [run_update(engine=engine, tmp_path=tmp_path, framework=framework, case=case) for case in UPDATE_CASES]
    target = target_files(tag=fx.NEWER_TAG)
    failures = {run.case.name: update_failures(run=run, target=target) for run in runs}
    assert failures == {case.name: [] for case in UPDATE_CASES}, f"AC-5.2: {failures}"


# --- AC-5.3: apply outside a clean update worktree ------------------------------------------------------------------


def test_apply_refusals(tmp_path: Path) -> None:
    """AC-5.3, D2: `apply` refuses with exit 22 and a reason, changing nothing, in a tree with a modified, a staged or
    an untracked file (the last hidden by `status.showUntrackedFiles=no`), each on a branch D2 accepts, and in clean
    trees on `main`, on another release's branch and on a detached HEAD."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    results: Dict[str, Tuple[Outcome, Sequence[str]]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        roots = {
            **dirty_worktrees(project=project, tmp_path=tmp_path),
            **wrong_branch_roots(project=project, tmp_path=tmp_path),
        }
        hidden = project.git(args=PLAIN_STATUS, cwd=roots[WORKTREE_UNTRACKED])
        shown = project.git(args=ENGINE_STATUS, cwd=roots[WORKTREE_UNTRACKED])
        arguments = apply_arguments(tag=fx.NEWER_TAG, source=framework.url)
        for name, root in roots.items():
            before = fx.snapshot(root=root)
            outcome = engine.run(root=root, arguments=arguments, child=name in CHILD_REFUSALS)
            results[name] = (outcome, changed_paths(before=before, after=fx.snapshot(root=root)))
    assert hidden == "", f"status.showUntrackedFiles=no does not hide the untracked file: {hidden!r}"
    assert UNTRACKED_NOTE in shown, f"--untracked-files=normal does not show {UNTRACKED_NOTE}: {shown!r}"
    failures = refusal_failures(results=results)
    assert failures == {}, f"apply outside a clean update worktree (AC-5.3): {failures}"


# --- AC-5.4: apply commits nothing ----------------------------------------------------------------------------------


def test_apply_commits_nothing(tmp_path: Path) -> None:
    """AC-5.4: `apply` leaves HEAD, every ref and the index as they were; every git process it starts is an isolated
    call that neither commits, pushes nor reaches a remote, never names the project's `origin`, and nothing under
    `credentials/` is opened."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        ignore_credentials(project=project)
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="update", branch=UPDATE_BRANCH)
        fx.write_bytes(path=worktree / CREDENTIALS_FILE, data=FAKE_TOKEN)
        unclean = project.git(args=ENGINE_STATUS, cwd=worktree)
        before = repository_state(project=project, worktree=worktree)
        lock_before = (worktree / LOCK_PATH).read_bytes()
        for variable in ASKPASS_VARIABLES:
            patch.setenv(name=variable, value=ASKPASS_PROGRAM)
        patch.setenv(name=TERMINAL_PROMPT_VARIABLE, value=TERMINAL_PROMPT_ON)
        expected_env = check.listing_env()
        patch.chdir(path=worktree)
        with fx.recording_opens() as opened, fx.recording_processes() as record:
            outcome = engine.run(root=worktree, arguments=apply_arguments(tag=fx.NEWER_TAG, source=framework.url))
        processes = [call.argv for call in record.git_processes()]
        isolation = fx.isolation_failures(record=record, root=worktree, env=expected_env)
        remote = [call.argv for call in record.git_processes() if call.git and call.git.command in REMOTE_COMMANDS]
        origins = origin_uses(record=record, origin=project.origin)
        credentials = opened.with_part(name=CREDENTIALS_DIR)
    after = repository_state(project=project, worktree=worktree)
    assert unclean == "", f"the update worktree is not clean before apply: {unclean!r}"
    assert outcome.status == EXIT_SUCCESS, f"apply: {outcome.described()}"
    assert (worktree / LOCK_PATH).read_bytes() != lock_before, "apply did not write the lock"
    assert processes, "apply started no git process"
    assert isolation == [], f"git calls of apply that are not isolated (AC-5.4): {isolation}"
    assert remote == [], f"apply committed, pushed or reached a remote (AC-5.4): {remote}"
    assert origins == [], f"git calls of apply that name the project's remote (AC-5.4): {origins}"
    assert credentials == [], f"apply opened paths under credentials/ (AC-5.4): {credentials}"
    assert after == before, f"apply changed the repository (AC-5.4): before {before}, after {after}"


# --- AC-5.5: an error after the first write -------------------------------------------------------------------------


def test_apply_error_names_written_paths(tmp_path: Path) -> None:
    """AC-5.5: with `framework_settings.write_atomically`, through which `FileWriter` writes, failing on the third
    write of `apply`, `apply` exits 1 and its reasons name each path written before the failure."""
    planned_writes = len(UNEDITED_PLAN[REPLACE]) + len(UNEDITED_PLAN[ADD])
    assert 1 < FAILING_WRITE <= planned_writes, "the seam must fail a later write among the plan's file writes"
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        settings = engine.sibling(name=SETTINGS_MODULE, names=(NAME_WRITE_ATOMICALLY, NAME_SETTINGS_ERROR))
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="update", branch=UPDATE_BRANCH)
        seam = FailingWrites(settings=settings, root=worktree, failing=FAILING_WRITE)
        patch.setattr(target=settings, name=NAME_WRITE_ATOMICALLY, value=seam)
        outcome = engine.run(root=worktree, arguments=apply_arguments(tag=fx.NEWER_TAG, source=framework.url))
    assert seam.calls >= FAILING_WRITE, (
        f"apply wrote {seam.calls} times, so the seam never failed: {outcome.described()}"
    )
    assert len(seam.written) == FAILING_WRITE - 1, f"the seam let {seam.written} through before it failed"
    assert outcome.status == EXIT_ERROR, f"apply after a failed write: {outcome.described()}"
    unnamed = [path for path in seam.written if path not in outcome.log]
    assert unnamed == [], f"the reasons do not name the written paths {unnamed} (AC-5.5): {outcome.described()}"


# --- AC-10.1: the exit status of each verb --------------------------------------------------------------------------


def test_exit_statuses_per_verb(tmp_path: Path) -> None:
    """AC-10.1, D10: over the verbs, each success exits 0; each refusal exits 22 with a reason line; each git failure, a
    fetch from an existing directory whose name holds a space and that is not a git repository, exits 1 with one
    reason line naming the step and carrying git's message, the source in none of § Git calls' forms."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="project")
    fresh = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="fresh")
    broken = not_a_repository(tmp_path=tmp_path)
    message = git_fetch_message(tmp_path=tmp_path, directory=broken)
    first = VerbCase(
        verb=VERB_INSTALL,
        kind=KIND_SUCCESS,
        root=project.root,
        arguments=tuple(install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)),
        child=True,
    )
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        results = [(first, engine.run(root=first.root, arguments=first.arguments, child=first.child))]
        project.commit_all(message=INSTALL_COMMIT)
        update = add_worktree(project=project, tmp_path=tmp_path, name="update", branch=UPDATE_BRANCH)
        hand_run = add_worktree(project=project, tmp_path=tmp_path, name="hand-run", branch=HAND_RUN_BRANCH)
        cases = verb_cases(
            project=project.root,
            fresh=fresh.root,
            update=update,
            hand_run=hand_run,
            source=framework.url,
            broken=str(broken),
        )
        results.extend((case, engine.run(root=case.root, arguments=case.arguments, child=case.child)) for case in cases)
    forms = directory_source_forms(directory=broken)
    failures = [
        problem
        for case, outcome in results
        for problem in verb_case_problems(case=case, outcome=outcome, message=message, forms=forms)
    ]
    assert failures == [], "AC-10.1:\n" + "\n".join(failures)


# --- AC-10.3: a refusal changes nothing -----------------------------------------------------------------------------


def test_refusals_change_nothing(tmp_path: Path) -> None:
    """AC-10.3: every refusal of `plan`, `apply` and `install`, from the tag checks to the tree and branch checks of
    `apply` and the missing lock, exits 22 with a reason and leaves the `snapshot`, both lock files and every marker
    of its root as they were, and the main checkout untouched."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    lockless = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="lockless")
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        apply_roots = {
            **dirty_worktrees(project=project, tmp_path=tmp_path),
            **wrong_branch_roots(project=project, tmp_path=tmp_path),
        }
        clean = add_worktree(project=project, tmp_path=tmp_path, name="clean", branch=THIRD_HAND_RUN_BRANCH)
        cases = refusal_cases(project=project.root, lockless=lockless.root, apply_roots=apply_roots, clean=clean)
        project_before = fx.snapshot(root=project.root)
        results = {case.name: refused_run(engine=engine, case=case, source=framework.url) for case in cases}
        project_after = fx.snapshot(root=project.root)
    failures = {name: problems for name, problems in results.items() if problems}
    assert failures == {}, f"refusals that exit otherwise or change a project file, the lock or a marker: {failures}"
    assert changed_paths(before=project_before, after=project_after) == [], "the refusals changed the main checkout"


# ====================================================================================================================
# Issue #170 task 3.3: the classes in `install`, `verify`, `own`, `plan` and `apply` (design D5, D9, D10, D11)
# ====================================================================================================================

# --- `own` (design D9) ----------------------------------------------------------------------------------------------
VERB_OWN = "own"
OPTION_REASON = "--reason"
#: A reason with quotes, which the lock holds only through `json.dumps` (design § Security Considerations).
OWN_REASON = 'the project words its "house" rules itself'
STRUCTURED_REASON = "the project keeps its own ignore lines"
EMPTY_REASON = ""
BLANK_REASON = " \t "
#: A project file the lock records in neither `files` nor `framework_entries` (AC-5.4).
UNRECORDED_PATH = fx.TREE_PROJECT_FILES[fx.TREE_CLAUDE][0]
#: A path the path rule refuses, for its component `..` (`paths.checked_path`; design D9 `own` step 2).
REFUSED_PATH = "../outside.md"
#: The paths `test_own_records_project_and_reason` owns, each with its reason: a `files` path and a structured path.
OWNED: Tuple[Tuple[str, str], ...] = ((fx.HOUSE_RULES_TARGET, OWN_REASON), (fx.GITIGNORE, STRUCTURED_REASON))

# --- A structured record in the lock (design D1, D4 `LineFormat`) ---------------------------------------------------
#: `fx.GITIGNORE_ENTRIES` read as D4's line identities.
GITIGNORE_IDENTITIES: Tuple[Tuple[str, ...], ...] = (("__pycache__/",), ("tmp/",))
PROJECT_IGNORE_LINE = b"local/\n"

# --- An install over a seeded file (AC-5.1) -------------------------------------------------------------------------
PROJECT_HOUSE_RULES = b"# The project's own house rules\n"

# --- The update from the classed release to its successor (design D5) -----------------------------------------------
MERGE = "merge"
CLASSED_UPDATE_BRANCH = f"{BRANCH_PREFIX}{fx.CLASSED_LATER_TAG}"
#: The merged file changed after the classed release installed it.
LOCKED_CLASS_EDITS: Tuple[Edit, ...] = (Edit(path=fx.TOOL_TARGET, data=fx.TOOL_NEWER + LOCAL_EDIT),)
#: What `plan` prints for that state (design D5's table and print order): the merged file `merge`, the unchanged
#: managed files the target changes `replace` and the one it drops `remove`, and the unchanged seeded files nothing.
LOCKED_CLASS_PLAN: Tuple[str, ...] = (
    PLAN_LINE.format(category=REPLACE, path=fx.HOOKS_TARGET),
    PLAN_LINE.format(category=REPLACE, path=fx.GUIDE_TARGET),
    PLAN_LINE.format(category=REMOVE, path=fx.UTIL_TARGET),
    PLAN_LINE.format(category=MERGE, path=fx.TOOL_TARGET),
)
#: The paths recorded `project` before the update: one the project edits and the target changes, and an unchanged one
#: the target drops.
SKIPPED_OWNED: Tuple[str, ...] = (fx.GUIDE_TARGET, fx.UTIL_TARGET)
#: A seeded file and a project file the project edits.
SKIPPED_EDITS: Tuple[Edit, ...] = (
    Edit(path=fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT),
    Edit(path=fx.GUIDE_TARGET, data=fx.GUIDE_NEWER_KIRO + LOCAL_EDIT),
)
#: The seeded and project paths `apply` leaves as they are: an edited and an unchanged seeded file the target changes,
#: an edited project file the target changes and an unchanged one the target drops.
SKIPPED_PATHS: Tuple[str, ...] = (fx.HOUSE_RULES_TARGET, fx.ADDED_RULE_TARGET, fx.GUIDE_TARGET, fx.UTIL_TARGET)
#: What `plan` prints for that state: only the unchanged files whose class is `managed` or `merged`, which the target
#: changes, are `replace`.
SKIPPED_PLAN: Tuple[str, ...] = (
    PLAN_LINE.format(category=REPLACE, path=fx.HOOKS_TARGET),
    PLAN_LINE.format(category=REPLACE, path=fx.TOOL_TARGET),
)

# --- verify per class (design D11) ----------------------------------------------------------------------------------
#: A changed file of each class `verify --offline` skips: the merged file, an edited and a deleted seeded file, an
#: edited project file, and the structured `.gitignore`, which is no `files` key.
VERIFY_SKIPPED_EDITS: Tuple[Edit, ...] = (
    Edit(path=fx.TOOL_TARGET, data=fx.TOOL_NEWER + LOCAL_EDIT),
    Edit(path=fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT),
    Edit(path=fx.ADDED_RULE_TARGET, data=None),
    Edit(path=fx.GUIDE_TARGET, data=fx.GUIDE_NEWER_KIRO + LOCAL_EDIT),
    Edit(path=fx.GITIGNORE, data=fx.GITIGNORE_BYTES + PROJECT_IGNORE_LINE),
)
#: A project file whose recorded digest the project changed with it, so only the release half could name it.
VERIFY_RERECORDED_PROJECT = fx.UTIL_TARGET


# --- The lock JSON, written and edited by the test ------------------------------------------------------------------


def lock_json_bytes(*, document: Mapping[str, Any]) -> bytes:
    """`document` as design D1 writes the lock JSON: `json.dumps(sort_keys=True, indent=2)`, a line feed, UTF-8."""
    text = json.dumps(obj=document, sort_keys=True, indent=LOCK_JSON_INDENT) + LINE_FEED
    return text.encode(encoding=TEXT_ENCODING)


def lock_json_failures(*, data: Optional[bytes], expected: Mapping[str, Any]) -> List[str]:
    """How the lock JSON `data` departs from the object `expected`, or from its bytes as design D1 renders them."""
    document, problem = lock_document(data=data)
    if document is None:
        return [problem]
    if document != dict(expected):
        return [f"{LOCK_PATH} holds {document!r}, not {dict(expected)!r}"]
    rendered = lock_json_bytes(document=expected)
    if data != rendered:
        return [f"{LOCK_PATH} is {data!r}, not the bytes {rendered!r} (design D1)"]
    return []


def install_lock_document(
    *, tag: str, groups: Sequence[str], files: Mapping[str, bytes], classes: Optional[Mapping[str, str]]
) -> Dict[str, Any]:
    """The lock JSON an install of `tag` with `groups` that wrote `files` writes: #168's members and `classes`, each
    file's class of `classes` (`managed` for every one when None), and no other member (issue #170 UB-4, D10)."""
    return {
        FIELD_FORMAT: LOCK_FORMAT,
        FIELD_RELEASE_TAG: tag,
        FIELD_GROUPS: sorted(groups),
        FIELD_FILES: {path: fx.INSTALL_SOURCES[path] for path in files},
        FIELD_LEFT_TO_MERGE: [],
        FIELD_CLASSES: expected_classes(files=files, classes=classes),
    }


def read_lock_document(*, root: Path) -> Dict[str, Any]:
    """The lock JSON under `root` as an object; a lock that is not one fails on an assertion."""
    path = root / LOCK_PATH
    document, problem = lock_document(data=path.read_bytes() if path.is_file() else None)
    assert document is not None, problem
    return document


def write_lock_document(*, root: Path, document: Mapping[str, Any]) -> None:
    """`document` written as the lock JSON under `root`; the checksum file is left as it is."""
    fx.write_bytes(path=root / LOCK_PATH, data=lock_json_bytes(document=document))


def owned_document(*, document: Mapping[str, Any], path: str, reason: str) -> Dict[str, Any]:
    """A copy of the lock JSON `document` with `path` given the class `project` and the reason `reason`, every other
    member as it is (design D9 `own` step 4)."""
    owned: Dict[str, Any] = copy.deepcopy(x=dict(document))
    owned.setdefault(FIELD_CLASSES, {})[path] = fx.CLASS_PROJECT
    owned.setdefault(FIELD_REASONS, {})[path] = reason
    return owned


def record_project(*, root: Path, path: str, reason: str) -> None:
    """`path` recorded `project` with `reason` by an edit of the lock JSON under `root`, as a project that commits its
    lock may record it (design § Security Considerations, "The gate"); the checksum file is left as it is."""
    document = owned_document(document=read_lock_document(root=root), path=path, reason=reason)
    write_lock_document(root=root, document=document)


def record_structured(*, root: Path, path: str, identities: Sequence[Tuple[str, ...]]) -> None:
    """`path` recorded by an edit of the lock JSON under `root` as a structured file whose framework entries are
    `identities`: the record design D10 has `apply` write (D1, D4)."""
    document = read_lock_document(root=root)
    document.setdefault(FIELD_CLASSES, {})[path] = fx.CLASS_STRUCTURED
    document.setdefault(FIELD_FRAMEWORK_ENTRIES, {})[path] = [list(identity) for identity in identities]
    write_lock_document(root=root, document=document)


def record_overlays(*, root: Path, overlays: Sequence[Mapping[str, str]]) -> None:
    """`overlays` appended in their order to the `overlays` list of the lock JSON under `root`, as a project records
    an overlay by editing its lock (design D7 "Recording", the record `lock.py`'s docstring describes): each object its
    `path`, `kind` and that kind's members. The checksum file is left as it is."""
    document = read_lock_document(root=root)
    document.setdefault(FIELD_OVERLAYS, []).extend(dict(overlay) for overlay in overlays)
    write_lock_document(root=root, document=document)


def own_arguments(*, path: str, reason: str) -> List[str]:
    """`own <path> --reason <reason>` (design D9)."""
    return [VERB_OWN, path, OPTION_REASON, reason]


# --- AC-1.1, AC-1.2, UB-4: install records a class per file ---------------------------------------------------------


class ClassedInstall(NamedTuple):
    """One install of `test_install_records_a_class_per_file`: the project's name, the tag, the tag whose
    `fx.INSTALLED` literal the release installs, each file's class (None: every one `managed`), and whether the entry
    script runs it."""

    name: str
    tag: str
    installs_as: str
    classes: Optional[Mapping[str, str]]
    child: bool


CLASSED_INSTALLS: Tuple[ClassedInstall, ...] = (
    ClassedInstall(name="unclassed", tag=fx.OLDER_TAG, installs_as=fx.OLDER_TAG, classes=None, child=False),
    ClassedInstall(
        name="classed", tag=fx.CLASSED_TAG, installs_as=fx.NEWER_TAG, classes=fx.CLASSED_FILE_CLASSES, child=True
    ),
)


def classed_install_failures(
    *,
    case: ClassedInstall,
    outcome: Outcome,
    before: Mapping[str, Optional[bytes]],
    after: Mapping[str, Optional[bytes]],
) -> List[str]:
    """Each way `case`'s install departs from UB-4 and D10 `install`: its status, #168's paths, contents and checksum
    file, and a lock JSON that is #168's members plus `classes` and nothing else."""
    failures = [] if outcome.status == EXIT_SUCCESS else [f"install: {outcome.described()}"]
    failures.extend(
        install_failures(
            before=before,
            after=after,
            tag=case.tag,
            trees=DUAL,
            groups=GITHUB_GROUP,
            installs_as=case.installs_as,
            classes=case.classes,
        )
    )
    files = expected_files(tag=case.installs_as, trees=DUAL, groups=GITHUB_GROUP)
    expected = install_lock_document(tag=case.tag, groups=GITHUB_GROUP, files=files, classes=case.classes)
    failures.extend(lock_json_failures(data=after.get(LOCK_PATH), expected=expected))
    return failures


def test_install_records_a_class_per_file(tmp_path: Path) -> None:
    """Issue #170 AC-1.1, AC-1.2, UB-4, D10 `install`: into a project that holds no file at a path it writes, `install`
    writes #168's paths, contents and checksum file, and a lock JSON that is #168's members plus `classes`, one class
    per recorded file: its row's, `managed` for a row that gives none; in process and through the entry script."""
    newer_paths = sorted(expected_files(tag=fx.NEWER_TAG, trees=DUAL, groups=GITHUB_GROUP))
    assert sorted(fx.CLASSED_FILE_CLASSES) == newer_paths, "the classed release's classes do not cover what it installs"
    framework = fx.make_framework(tmp_path=tmp_path, releases=(*fx.FIXTURE_RELEASES, fx.CLASSED_RELEASE))
    projects = {case.name: fx.make_project(tmp_path=tmp_path, trees=DUAL, name=case.name) for case in CLASSED_INSTALLS}
    before = {name: fx.snapshot(root=project.root) for name, project in projects.items()}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        outcomes = {
            case.name: engine.run(
                root=projects[case.name].root,
                arguments=install_arguments(tag=case.tag, source=framework.url, groups=GITHUB_GROUP),
                child=case.child,
            )
            for case in CLASSED_INSTALLS
        }
    failures = {
        case.name: classed_install_failures(
            case=case,
            outcome=outcomes[case.name],
            before=before[case.name],
            after=fx.snapshot(root=projects[case.name].root),
        )
        for case in CLASSED_INSTALLS
    }
    assert failures == {case.name: [] for case in CLASSED_INSTALLS}, f"issue #170 UB-4, AC-1.1: {failures}"


# --- AC-5.1: install keeps a present seeded file --------------------------------------------------------------------


def test_install_keeps_an_existing_seeded_file(tmp_path: Path) -> None:
    """Issue #170 AC-5.1, D9 "Seeded": `install` leaves a seeded file the project already holds byte for byte and still
    records it in the lock, with its release source, its release digest and the class `seeded`; it writes every other
    file, the seeded file it does not hold among them."""
    seeded = {path: fx.CLASSED_FILE_CLASSES[path] for path in (fx.HOUSE_RULES_TARGET, fx.ADDED_RULE_TARGET)}
    assert seeded == dict.fromkeys(seeded, fx.CLASS_SEEDED), f"the classed release's rules are not seeded: {seeded}"
    framework = fx.make_framework(tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE,))
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    fx.write_bytes(path=project.root / fx.HOUSE_RULES_TARGET, data=PROJECT_HOUSE_RULES)
    before = fx.snapshot(root=project.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        outcome = engine.run(
            root=project.root,
            arguments=install_arguments(tag=fx.CLASSED_TAG, source=framework.url, groups=GITHUB_GROUP),
        )
    after = fx.snapshot(root=project.root)
    files = expected_files(tag=fx.NEWER_TAG, trees=DUAL, groups=GITHUB_GROUP)
    assert outcome.status == EXIT_SUCCESS, f"install: {outcome.described()}"
    kept = after.get(fx.HOUSE_RULES_TARGET)
    assert kept == PROJECT_HOUSE_RULES, f"install wrote {kept!r} over the present seeded file (AC-5.1)"
    written = written_paths(before=before, after=after)
    expected_written = sorted({*files, *LOCK_FILES, *marker_paths(trees=DUAL)} - {fx.HOUSE_RULES_TARGET})
    assert written == expected_written, f"install wrote {written}, not {expected_written}"
    wrong = {path: after.get(path) for path in expected_written if path in files and after.get(path) != files[path]}
    assert wrong == {}, f"these files do not hold their installed content: {wrong}"
    lock = lock_failures(
        after=after, tag=fx.CLASSED_TAG, groups=GITHUB_GROUP, files=files, classes=fx.CLASSED_FILE_CLASSES
    )
    assert lock == [], f"the lock does not record the kept seeded file as the release's (D9 'Seeded'): {lock}"


# --- UB-6: verify skips merged, structured, seeded and project files ------------------------------------------------


def test_verify_skips_merged_structured_seeded_project(tmp_path: Path) -> None:
    """Issue #170 UB-6, D11: after a changed merged file, an edited and a deleted seeded file, an edited project file,
    a project file whose recorded digest changed with it, and a changed structured `.gitignore`, `verify --offline`
    and `verify` with a source both exit 0 and name no path."""
    classes = {path: fx.CLASSED_FILE_CLASSES[path] for path in (fx.TOOL_TARGET, fx.HOUSE_RULES_TARGET)}
    assert classes == {fx.TOOL_TARGET: fx.CLASS_MERGED, fx.HOUSE_RULES_TARGET: fx.CLASS_SEEDED}, classes
    framework = fx.make_framework(tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE,))
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    root = project.root
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        installed = engine.run(
            root=root, arguments=install_arguments(tag=fx.CLASSED_TAG, source=framework.url, groups=GITHUB_GROUP)
        )
        assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
        for path in (fx.GUIDE_TARGET, VERIFY_RERECORDED_PROJECT):
            record_project(root=root, path=path, reason=OWN_REASON)
        record_structured(root=root, path=fx.GITIGNORE, identities=GITIGNORE_IDENTITIES)
        make_edits(root=root, edits=VERIFY_SKIPPED_EDITS)
        edit_entry(root=root, path=VERIFY_RERECORDED_PROJECT, data=fx.UTIL + LOCAL_EDIT)
        outcomes = {
            "verify --offline": engine.run(root=root, arguments=verify_arguments(offline=True)),
            "verify": engine.run(root=root, arguments=verify_arguments(offline=False, source=framework.url)),
        }
    failures = {
        name: outcome.described()
        for name, outcome in outcomes.items()
        if outcome.status != EXIT_SUCCESS or outcome.lines() != []
    }
    assert failures == {}, f"verify names a merged, structured, seeded or project file (UB-6): {failures}"


# --- AC-5.3: own records project and the reason ---------------------------------------------------------------------


@dataclass(frozen=True)
class OwnRun:
    """One `own` of `test_own_records_project_and_reason`: its path and reason, its outcome, the project's `snapshot`
    before and after, the lock JSON before it, and the argv of every process it started."""

    path: str
    reason: str
    outcome: Outcome
    before: Mapping[str, Optional[bytes]]
    after: Mapping[str, Optional[bytes]]
    document: Mapping[str, Any]
    processes: List[List[str]]


def own_run_failures(*, run: OwnRun) -> List[str]:
    """Each way `run` departs from AC-5.3 and D9 `own`: exit 0, nothing printed, no process, the lock JSON the only
    changed path, and it the lock before with the path's class `project` and its reason, as D1 renders it."""
    failures = [] if run.outcome.status == EXIT_SUCCESS else [f"exit {run.outcome.status}, not {EXIT_SUCCESS}"]
    if run.outcome.lines():
        failures.append(f"own printed {run.outcome.lines()}")
    if run.processes:
        failures.append(f"own started the processes {run.processes}")
    changed = changed_paths(before=run.before, after=run.after)
    if changed != [LOCK_PATH]:
        failures.append(f"own changed {changed}, not {LOCK_PATH} alone")
    expected = owned_document(document=run.document, path=run.path, reason=run.reason)
    failures.extend(lock_json_failures(data=run.after.get(LOCK_PATH), expected=expected))
    return [*failures, run.outcome.described()] if failures else []


def test_own_records_project_and_reason(tmp_path: Path) -> None:
    """Issue #170 AC-5.3, D9 `own`: `own <path> --reason <text>`, for a `files` path and for a structured path the lock
    records, gives the path the class `project` and the reason, keeps every other member of the lock JSON (the
    structured path's `framework_entries` among them), changes no other file, prints nothing, starts no process and
    exits 0."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    runs: List[OwnRun] = []
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        installed = engine.run(
            root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
        )
        assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
        record_structured(root=project.root, path=fx.GITIGNORE, identities=GITIGNORE_IDENTITIES)
        for path, reason in OWNED:
            before = fx.snapshot(root=project.root)
            document = read_lock_document(root=project.root)
            with fx.recording_processes() as record:
                outcome = engine.run(root=project.root, arguments=own_arguments(path=path, reason=reason))
            processes = [call.argv for call in (*record.runs, *record.processes)]
            after = fx.snapshot(root=project.root)
            runs.append(
                OwnRun(
                    path=path,
                    reason=reason,
                    outcome=outcome,
                    before=before,
                    after=after,
                    document=document,
                    processes=processes,
                )
            )
    failures = {run.path: own_run_failures(run=run) for run in runs}
    assert failures == {path: [] for path, _ in OWNED}, f"own (AC-5.3): {failures}"


# --- AC-5.4: own's refusals -----------------------------------------------------------------------------------------


class OwnRefusal(NamedTuple):
    """One refusal of `own`: its name, whether its project holds a lock, the path and the reason it is given, and
    whether the entry script runs it."""

    name: str
    locked: bool
    path: str
    reason: str
    child: bool


OWN_REFUSALS: Tuple[OwnRefusal, ...] = (
    OwnRefusal(name="no lock", locked=False, path=fx.TOOL_TARGET, reason=OWN_REASON, child=True),
    OwnRefusal(
        name="a path the lock does not record", locked=True, path=UNRECORDED_PATH, reason=OWN_REASON, child=False
    ),
    OwnRefusal(name="a path the path rule refuses", locked=True, path=REFUSED_PATH, reason=OWN_REASON, child=False),
    OwnRefusal(name="an empty text", locked=True, path=fx.TOOL_TARGET, reason=EMPTY_REASON, child=False),
    OwnRefusal(name="a blank text", locked=True, path=fx.TOOL_TARGET, reason=BLANK_REASON, child=True),
)


def test_own_refusals(tmp_path: Path) -> None:
    """Issue #170 AC-5.4, D9 `own` steps 1 to 3: without a lock, for a path the lock does not record or the path rule
    refuses, and for an empty and a blank text, `own` exits 22 with a reason and leaves the `snapshot` unchanged, in
    process and through the entry script."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    locked = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="locked")
    lockless = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="lockless")
    results: Dict[str, Tuple[Outcome, Sequence[str]]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        installed = engine.run(
            root=locked.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
        )
        assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
        assert (locked.root / UNRECORDED_PATH).is_file(), f"the project holds no {UNRECORDED_PATH}"
        for case in OWN_REFUSALS:
            root = locked.root if case.locked else lockless.root
            before = fx.snapshot(root=root)
            outcome = engine.run(
                root=root, arguments=own_arguments(path=case.path, reason=case.reason), child=case.child
            )
            results[case.name] = (outcome, changed_paths(before=before, after=fx.snapshot(root=root)))
    failures = refusal_failures(results=results)
    assert failures == {}, f"own's refusals (AC-5.4): {failures}"


# --- AC-1.3: plan acts by the class the lock records ----------------------------------------------------------------


@dataclass(frozen=True)
class ClassedUpdate:
    """One update from the classed release to its successor in a `framework-update-<tag>` worktree: the outcomes of
    `plan` and `apply`, the worktree's `snapshot` before and after, and the worktree itself, for a verb run after
    `apply`."""

    planned: Outcome
    applied: Outcome
    before: Mapping[str, Optional[bytes]]
    after: Mapping[str, Optional[bytes]]
    worktree: Path


#: No structured path recorded in the lock, and no recorded digest changed, before an update (`classed_update`).
NO_RECORDS: Mapping[str, Any] = MappingProxyType({})


def prepared_update(
    *,
    engine: Engine,
    tmp_path: Path,
    framework: Any,
    name: str,
    owned: Sequence[str],
    edits: Sequence[Edit],
    overlays: Sequence[Mapping[str, str]] = (),
    recorded: Mapping[str, Sequence[Tuple[str, ...]]] = NO_RECORDS,
    rerecorded: Mapping[str, bytes] = NO_RECORDS,
    installed_tag: str = fx.CLASSED_TAG,
    target_tag: str = fx.CLASSED_LATER_TAG,
) -> Tuple[Any, Path]:
    """A dual project `name` with the release `installed_tag` installed in process with the `github` group and
    committed; each path of `recorded` recorded in its lock as a structured file with its identities
    (`record_structured`), each of `owned` recorded `project`, `overlays` recorded (`record_overlays`), each file of
    `rerecorded` and its recorded digest changed to its bytes (`edit_entry`: the state an earlier `apply` of the lock's
    release leaves), and `edits` made, all committed; then a new worktree on `framework-update-<target_tag>`. The
    project and the worktree's root."""
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL, name=name)
    installed = engine.run(
        root=project.root, arguments=install_arguments(tag=installed_tag, source=framework.url, groups=GITHUB_GROUP)
    )
    assert installed.status == EXIT_SUCCESS, f"install in {name}: {installed.described()}"
    project.commit_all(message=INSTALL_COMMIT)
    for path, identities in recorded.items():
        record_structured(root=project.root, path=path, identities=identities)
    for path in owned:
        record_project(root=project.root, path=path, reason=OWN_REASON)
    if overlays:
        record_overlays(root=project.root, overlays=overlays)
    for path, data in rerecorded.items():
        edit_entry(root=project.root, path=path, data=data)
    make_edits(root=project.root, edits=edits)
    project.commit_all(message=EDIT_COMMIT)
    branch = f"{BRANCH_PREFIX}{target_tag}"
    return project, add_worktree(project=project, tmp_path=tmp_path, name=f"{name}-update", branch=branch)


def classed_update(
    *,
    engine: Engine,
    tmp_path: Path,
    framework: Any,
    name: str,
    owned: Sequence[str],
    edits: Sequence[Edit],
    overlays: Sequence[Mapping[str, str]] = (),
    recorded: Mapping[str, Sequence[Tuple[str, ...]]] = NO_RECORDS,
    rerecorded: Mapping[str, bytes] = NO_RECORDS,
    installed_tag: str = fx.CLASSED_TAG,
    target_tag: str = fx.CLASSED_LATER_TAG,
) -> ClassedUpdate:
    """`prepared_update`'s project, by default with the classed release installed; then `plan` and `apply` of the
    release `target_tag`, by default the later classed release, in its new worktree on `framework-update-<tag>`."""
    _, worktree = prepared_update(
        engine=engine,
        tmp_path=tmp_path,
        framework=framework,
        name=name,
        owned=owned,
        edits=edits,
        overlays=overlays,
        recorded=recorded,
        rerecorded=rerecorded,
        installed_tag=installed_tag,
        target_tag=target_tag,
    )
    before = fx.snapshot(root=worktree)
    planned = engine.run(root=worktree, arguments=plan_arguments(tag=target_tag, source=framework.url))
    applied = engine.run(root=worktree, arguments=apply_arguments(tag=target_tag, source=framework.url))
    return ClassedUpdate(
        planned=planned, applied=applied, before=before, after=fx.snapshot(root=worktree), worktree=worktree
    )


def applied_class_failures(*, document: Mapping[str, Any]) -> List[str]:
    """Each way the lock JSON `apply` of the later classed release wrote departs from AC-1.1 and AC-1.2: its `files`
    are the later release's, `classes` gives each its target class (`scripts/tool.py` `managed`), and there is a class
    for every `files` and `framework_entries` key and for nothing else."""
    files = document.get(FIELD_FILES)
    classes = document.get(FIELD_CLASSES)
    entries = document.get(FIELD_FRAMEWORK_ENTRIES, {})
    if not isinstance(files, dict) or not isinstance(classes, dict) or not isinstance(entries, dict):
        return [
            f"{LOCK_PATH} holds no {FIELD_FILES}, {FIELD_CLASSES} and {FIELD_FRAMEWORK_ENTRIES} objects: {document}"
        ]
    failures: List[str] = []
    if sorted(files) != sorted(fx.CLASSED_LATER_INSTALLED):
        failures.append(f"{FIELD_FILES} records {sorted(files)}, not {sorted(fx.CLASSED_LATER_INSTALLED)}")
    if classes.get(fx.TOOL_TARGET) != fx.CLASS_MANAGED:
        failures.append(f"{fx.TOOL_TARGET} has the class {classes.get(fx.TOOL_TARGET)!r}, not the target row's managed")
    file_classes = {path: classes.get(path) for path in files}
    target_classes = {path: fx.CLASSED_LATER_FILE_CLASSES.get(path) for path in files}
    if file_classes != target_classes:
        failures.append(f"the {FIELD_FILES} paths have the classes {file_classes}, not their target's {target_classes}")
    if sorted(classes) != sorted({*files, *entries}):
        failures.append(f"{FIELD_CLASSES} names {sorted(classes)}, not each recorded path {sorted({*files, *entries})}")
    return failures


def test_plan_acts_by_locked_class(tmp_path: Path) -> None:
    """Issue #170 AC-1.1, AC-1.2, AC-1.3, D5, D10: where the lock says `merged` and the target's row gives no class,
    `plan` acts by the lock and names the changed merged file `merge`, after `remove`; the lock `apply` then writes
    gives that path `managed`, the target row's class, and a class to every `files` and `framework_entries` key."""
    assert fx.CLASSED_FILE_CLASSES[fx.TOOL_TARGET] == fx.CLASS_MERGED, "the classed release does not merge tool.py"
    assert fx.CLASSED_LATER_FILE_CLASSES[fx.TOOL_TARGET] == fx.CLASS_MANAGED, "the later release classes tool.py"
    framework = fx.make_framework(tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE, fx.CLASSED_LATER_RELEASE))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        run = classed_update(
            engine=engine,
            tmp_path=tmp_path,
            framework=framework,
            name="locked-class",
            owned=(),
            edits=LOCKED_CLASS_EDITS,
        )
    expected = list(LOCKED_CLASS_PLAN)
    assert run.planned.status == EXIT_SUCCESS, f"plan: {run.planned.described()}"
    assert run.planned.lines() == expected, f"plan does not print {expected} (AC-1.3): {run.planned.described()}"
    assert run.applied.status == EXIT_SUCCESS, f"apply: {run.applied.described()}"
    document, problem = lock_document(data=run.after.get(LOCK_PATH))
    assert document is not None, problem
    failures = applied_class_failures(document=document)
    assert failures == [], f"the lock apply wrote (AC-1.1, AC-1.2): {failures}"


# --- AC-5.1, AC-5.2: apply skips seeded and project files -----------------------------------------------------------


def test_apply_skips_seeded_and_project_files(tmp_path: Path) -> None:
    """Issue #170 AC-5.1, AC-5.2, D5 precedence, D9: `plan` names no present seeded file, whatever the target holds for
    it, and no project file, whether the target changes or drops it; `apply` leaves each of them byte for byte and
    changes only the paths `plan` names and the lock files."""
    seeded = {path: fx.CLASSED_FILE_CLASSES[path] for path in (fx.HOUSE_RULES_TARGET, fx.ADDED_RULE_TARGET)}
    assert seeded == dict.fromkeys(seeded, fx.CLASS_SEEDED), f"the classed release's rules are not seeded: {seeded}"
    framework = fx.make_framework(tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE, fx.CLASSED_LATER_RELEASE))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        run = classed_update(
            engine=engine,
            tmp_path=tmp_path,
            framework=framework,
            name="seeded-and-project",
            owned=SKIPPED_OWNED,
            edits=SKIPPED_EDITS,
        )
    expected = list(SKIPPED_PLAN)
    held = [path for path in SKIPPED_PATHS if not isinstance(run.before.get(path), bytes)]
    assert held == [], f"the update worktree holds no {held}"
    assert run.planned.status == EXIT_SUCCESS, f"plan: {run.planned.described()}"
    assert run.planned.lines() == expected, (
        f"plan does not print {expected} (AC-5.1, AC-5.2): {run.planned.described()}"
    )
    assert run.applied.status == EXIT_SUCCESS, f"apply: {run.applied.described()}"
    kept = {path: run.after.get(path) for path in SKIPPED_PATHS}
    assert kept == {path: run.before.get(path) for path in SKIPPED_PATHS}, (
        "apply wrote or deleted a seeded or project file"
    )
    failures = apply_failures(
        before=run.before, after=run.after, plan=printed_plan(outcome=run.planned), target=fx.CLASSED_LATER_INSTALLED
    )
    assert failures == [], f"apply departs from the plan it follows: {failures}"


# ====================================================================================================================
# Issue #170 task 4.1: `plan` and `apply` by class, overlays and the Kiro backup (design D7, D8, D9, D10)
# ====================================================================================================================

# --- What `plan` prints (design D5) ---------------------------------------------------------------------------------
#: The categories in the order `plan` prints them, `merge` after `remove` (issue #170 D5, AC-3.1).
CLASSED_PLAN_CATEGORIES: Tuple[str, ...] = (REPLACE, ADD, REMOVE, MERGE, CHANGED_SINCE_INSTALL)
#: The plan from the classed release, installed and left as it is, to its successor (design D5's table): the managed
#: and merged files the target changes are `replace` and the managed file it drops is `remove`; the present seeded
#: files and the files the target keeps as they are are unnamed.
LATER_PLAN: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {REPLACE: (fx.HOOKS_TARGET, fx.GUIDE_TARGET, fx.TOOL_TARGET), REMOVE: (fx.UTIL_TARGET,)}
)

# --- AC-1.2, D9 "Project": the project paths the lock `apply` writes keeps and drops --------------------------------
#: The `files` paths recorded `project` that the target installs: each keeps its class and its reason (AC-1.2).
KEPT_OWNED: Tuple[str, ...] = (fx.GUIDE_TARGET,)
#: The `files` path recorded `project` that the target drops: the lock `apply` writes holds no record of it (D9).
DROPPED_OWNED: Tuple[str, ...] = (fx.UTIL_TARGET,)
#: The project's edit of the kept project file, which the target changes too.
KEPT_OWNED_EDITS: Tuple[Edit, ...] = (Edit(path=fx.GUIDE_TARGET, data=fx.GUIDE_NEWER_KIRO + LOCAL_EDIT),)
#: What `plan` prints for that state: `LATER_PLAN` without the two project paths (AC-5.2).
KEPT_OWNED_PLAN: Mapping[str, Tuple[str, ...]] = MappingProxyType({REPLACE: (fx.HOOKS_TARGET, fx.TOOL_TARGET)})
#: Design D3's structured install paths, in its order.
STRUCTURED_PATHS: Tuple[str, ...] = (fx.SETTINGS_TARGET, fx.CLAUDE_MD_TARGET, fx.GITIGNORE)
#: The structured path recorded `project` (issue #170 task 5.1): it keeps its class, its reason and its
#: `framework_entries` record unchanged, whether the target's `structured` member names it or not (AC-1.2, D10).
OWNED_STRUCTURED: Tuple[str, ...] = (fx.CLAUDE_MD_TARGET,)
#: The project's own `CLAUDE.md`, which `apply` leaves as it is (AC-5.2).
OWNED_CLAUDE_MD = b"# The project's own instructions\n\n## Always\n- The project words this section itself.\n"
#: The framework entries of `fx.CLASSED_STRUCTURED` as design D4 identifies them, sorted (DL-032): the record the
#: first `apply` of the classed release writes (D10), which a test writes into the lock with `record_structured`.
CLASSED_IDENTITIES: Mapping[str, Tuple[Tuple[str, ...], ...]] = MappingProxyType(
    {
        fx.SETTINGS_TARGET: (
            ("hooks", "PreToolUse"),
            ("permissions", "allow", "Bash(git status:*)"),
            ("permissions", "deny", "Bash(git push --force:*)"),
        ),
        fx.CLAUDE_MD_TARGET: (("## Always",), ("## Fleet conventions (all agents and the main session)",)),
        fx.GITIGNORE: GITIGNORE_IDENTITIES,
    }
)
#: The framework entries of `fx.STRUCTURED_LATER_STRUCTURED`, identified and sorted the same way: the record the lock
#: `apply` of the structured successor writes for each structured path it judges (AC-4.3).
STRUCTURED_LATER_IDENTITIES: Mapping[str, Tuple[Tuple[str, ...], ...]] = MappingProxyType(
    {
        fx.SETTINGS_TARGET: (
            ("hooks", "PreToolUse"),
            ("hooks", "Stop"),
            ("permissions", "allow", "Bash(git diff:*)"),
            ("permissions", "allow", "Bash(git status:*)"),
        ),
        fx.CLAUDE_MD_TARGET: (("## Always",), ("## Delivery",)),
        fx.GITIGNORE: (("__pycache__/",), ("reports/",)),
    }
)
#: The project's `.claude/settings.json` and `.gitignore` equal to the structured successor's entries, so the union
#: of each is the copy and `plan` names neither (D4 "`merge` or nothing").
UNNAMED_STRUCTURED_EDITS: Tuple[Edit, ...] = (
    Edit(path=fx.SETTINGS_TARGET, data=fx.STRUCTURED_LATER_SETTINGS),
    Edit(path=fx.GITIGNORE, data=fx.STRUCTURED_LATER_GITIGNORE),
)

# --- UB-2: a project's own gate and its hooks configuration ---------------------------------------------------------
PROJECT_GATE_PATH = f"{fx.CLAUDE_HOOKS_TARGET}gate_local.py"
PROJECT_GATE = b'"""A gate of the project\'s own, which no release ships."""\nHOOK = "local"\n'
HOOKS_CONFIG_PATH = f"{fx.CLAUDE_HOOKS_TARGET}hooks.config.json"
HOOKS_CONFIG = b'{"disabled_gates": ["framework-paths"]}\n'
#: The project's own files in `.claude/hooks/`, beside the framework files `apply` replaces and removes there.
PROJECT_HOOK_FILES: Mapping[str, bytes] = MappingProxyType(
    {PROJECT_GATE_PATH: PROJECT_GATE, HOOKS_CONFIG_PATH: HOOKS_CONFIG}
)
GATES_PROJECT = "project-gates"

# --- The Kiro backup (design D8; https://kiro.dev/docs/cli/v3/upgrade-agent/: "If a backup file already exists,
# numbered suffixes are used (.bak.1, .bak.2, etc.)") -----------------------------------------------------------------
BACKUP_SUFFIX = ".bak"
NUMBERED_BACKUP_SUFFIX = ".bak.{number}"
CRLF_BYTES = b"\r\n"
#: A descriptor as Kiro's upgrade rewrote it: it differs from every recorded digest.
KIRO_REWRITTEN_AGENT = b'{\n  "name": "agent",\n  "tools": ["*"]\n}\n'
#: A backup that matches no recorded digest.
STALE_AGENT = b'{"name": "a descriptor an earlier release installed"}\n'
#: The tolerant descriptors and the content the classed release installs and records for each, which its successor
#: installs unchanged (`fx.CLASSED_LATER_INSTALLED`).
TOLERANT_CONTENTS: Mapping[str, bytes] = MappingProxyType(
    {fx.AGENT_TARGET: fx.AGENT, fx.ADDED_AGENT_TARGET: fx.ADDED_AGENT}
)


def numbered_backup(*, number: int) -> str:
    """The suffix of Kiro's backup number `number`: `.bak.<number>`."""
    return NUMBERED_BACKUP_SUFFIX.format(number=number)


def crlf(*, data: bytes) -> bytes:
    """`data` with each LF written as CR LF."""
    return data.replace(LINE_FEED_BYTES, CRLF_BYTES)  # bytes.replace takes its values positionally


class BackupCase(NamedTuple):
    """A tolerant descriptor the project holds as Kiro's upgrade rewrote it: its install `path`, and each backup beside
    it, the suffix after `path` (`.bak`, `.bak.<n>`) mapped to the backup's bytes."""

    path: str
    backups: Mapping[str, bytes]


#: The projects of `test_apply_restores_a_kiro_rewrite`, each with two descriptors whose newest backup (the highest
#: numbered `.bak.<n>`, else `.bak`) matches the recorded content: a matching `.bak`; a CR LF `.bak`; a stale `.bak`
#: beside a matching `.bak.1`; a stale `.bak.1` and `.bak.9` beside a matching `.bak.10`.
RESTORED_PROJECTS: Mapping[str, Tuple[BackupCase, ...]] = MappingProxyType(
    {
        "restored-bak": (
            BackupCase(path=fx.AGENT_TARGET, backups=MappingProxyType({BACKUP_SUFFIX: fx.AGENT})),
            BackupCase(
                path=fx.ADDED_AGENT_TARGET, backups=MappingProxyType({BACKUP_SUFFIX: crlf(data=fx.ADDED_AGENT)})
            ),
        ),
        "restored-numbered": (
            BackupCase(
                path=fx.AGENT_TARGET,
                backups=MappingProxyType({BACKUP_SUFFIX: STALE_AGENT, numbered_backup(number=1): fx.AGENT}),
            ),
            BackupCase(
                path=fx.ADDED_AGENT_TARGET,
                backups=MappingProxyType(
                    {
                        numbered_backup(number=1): STALE_AGENT,
                        numbered_backup(number=9): STALE_AGENT,
                        numbered_backup(number=10): fx.ADDED_AGENT,
                    }
                ),
            ),
        ),
    }
)
#: The projects of `test_tolerant_without_matching_backup_is_managed`, each with two descriptors whose newest backup
#: is missing or does not match: no backup; a stale `.bak`; a matching `.bak` beside a stale `.bak.1`; a matching
#: `.bak.1` and `.bak.9` beside a stale `.bak.10`.
UNRESTORED_PROJECTS: Mapping[str, Tuple[BackupCase, ...]] = MappingProxyType(
    {
        "unrestored-bak": (
            BackupCase(path=fx.AGENT_TARGET, backups=MappingProxyType({})),
            BackupCase(path=fx.ADDED_AGENT_TARGET, backups=MappingProxyType({BACKUP_SUFFIX: STALE_AGENT})),
        ),
        "unrestored-numbered": (
            BackupCase(
                path=fx.AGENT_TARGET,
                backups=MappingProxyType({BACKUP_SUFFIX: fx.AGENT, numbered_backup(number=1): STALE_AGENT}),
            ),
            BackupCase(
                path=fx.ADDED_AGENT_TARGET,
                backups=MappingProxyType(
                    {
                        numbered_backup(number=1): fx.ADDED_AGENT,
                        numbered_backup(number=9): fx.ADDED_AGENT,
                        numbered_backup(number=10): STALE_AGENT,
                    }
                ),
            ),
        ),
    }
)

# --- AC-7.2, AC-7.3: overlays recorded in the lock (design D7 "Shape", "Recording") ---------------------------------
OVERLAY_PATH = "path"
OVERLAY_KIND = "kind"
OVERLAY_TEXT = "text"
OVERLAY_REPLACEMENT = "replacement"
OVERLAY_LINE = "line"
OVERLAY_NAME = "name"
OVERLAY_VALUE = "value"
OVERLAY_REPLACE = "replace"
OVERLAY_FRONT_MATTER = "front-matter"
OVERLAY_PARAMETER = "parameter"
OVERLAY_EXCLUDE = "exclude"
#: D7 "Placeholder": `{{name}}`.
PLACEHOLDER_OPEN = "{{"
PLACEHOLDER_CLOSE = "}}"
#: The line that opens front matter (D7 "Shape").
FRONT_MATTER_OPENER = b"---\n"


def replace_overlay(*, path: str, text: str, replacement: str) -> Mapping[str, str]:
    """A `replace` overlay object of the lock JSON."""
    return MappingProxyType(
        {OVERLAY_PATH: path, OVERLAY_KIND: OVERLAY_REPLACE, OVERLAY_TEXT: text, OVERLAY_REPLACEMENT: replacement}
    )


def parameter_overlay(*, path: str, name: str, value: str) -> Mapping[str, str]:
    """A `parameter` overlay object of the lock JSON."""
    return MappingProxyType(
        {OVERLAY_PATH: path, OVERLAY_KIND: OVERLAY_PARAMETER, OVERLAY_NAME: name, OVERLAY_VALUE: value}
    )


def front_matter_overlay(*, path: str, line: str) -> Mapping[str, str]:
    """A `front-matter` overlay object of the lock JSON."""
    return MappingProxyType({OVERLAY_PATH: path, OVERLAY_KIND: OVERLAY_FRONT_MATTER, OVERLAY_LINE: line})


def exclude_overlay(*, path: str) -> Mapping[str, str]:
    """An `exclude` overlay object of the lock JSON."""
    return MappingProxyType({OVERLAY_PATH: path, OVERLAY_KIND: OVERLAY_EXCLUDE})


#: The text of the Kiro guide that only the row's rewrite writes (`fx.GUIDE_LATER` holds `.claude/rules/` there).
GUIDE_REWRITTEN_TEXT = ".kiro/steering/"
#: Overlays that apply (AC-7.2): two replacements of `hooks.py` whose order matters, since the second replaces the
#: text the first writes; a replacement of the Kiro guide's text after its rewrite; an exclusion of `github_tool.py`.
APPLIED_OVERLAYS: Tuple[Mapping[str, str], ...] = (
    replace_overlay(path=fx.HOOKS_TARGET, text="later", replacement="later, kept"),
    replace_overlay(path=fx.HOOKS_TARGET, text="kept", replacement="kept by the project"),
    replace_overlay(path=fx.GUIDE_TARGET, text=GUIDE_REWRITTEN_TEXT, replacement="the project's "),
    exclude_overlay(path=fx.GITHUB_TOOL_TARGET),
)
#: The overlaid literal bytes of `fx.HOOKS_LATER` and `fx.GUIDE_LATER_KIRO`.
OVERLAID_HOOKS = b"HOOKS = 'later, kept by the project'\n"
OVERLAID_GUIDE = b"Read the project's house rules.md last.\n"
#: What `plan` prints with those overlays: the overlaid files `replace`, the excluded one `remove` (D5: an exclusion
#: takes `T` away), beside `LATER_PLAN`'s.
APPLIED_OVERLAYS_PLAN: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {
        REPLACE: (fx.HOOKS_TARGET, fx.GUIDE_TARGET, fx.TOOL_TARGET),
        REMOVE: (fx.GITHUB_TOOL_TARGET, fx.UTIL_TARGET),
    }
)


def overlaid_later_files() -> Dict[str, bytes]:
    """The later classed release's installed content with `APPLIED_OVERLAYS`: the overlaid `hooks.py` and guide, and
    no `github_tool.py`."""
    files = dict(fx.CLASSED_LATER_INSTALLED)
    files.update({fx.HOOKS_TARGET: OVERLAID_HOOKS, fx.GUIDE_TARGET: OVERLAID_GUIDE})
    del files[fx.GITHUB_TOOL_TARGET]
    return files


#: A replacement text, a parameter and a front-matter line the later release's content does not hold.
ABSENT_TEXT = "a text no release holds"
ABSENT_PARAMETER = "project_name"
OWNER_LINE = "owner: the project"
#: Overlays that do not apply (AC-7.3's three cases), and one on the present seeded house rules, which stay unnamed.
UNAPPLIED_OVERLAYS: Tuple[Mapping[str, str], ...] = (
    replace_overlay(path=fx.HOOKS_TARGET, text=ABSENT_TEXT, replacement="the project's text"),
    parameter_overlay(path=fx.GUIDE_TARGET, name=ABSENT_PARAMETER, value="the project"),
    front_matter_overlay(path=fx.TOOL_TARGET, line=OWNER_LINE),
    front_matter_overlay(path=fx.HOUSE_RULES_TARGET, line=OWNER_LINE),
)
#: The paths whose overlay does not apply and that are neither project nor present seeded files.
UNAPPLIED_PATHS: Tuple[str, ...] = (fx.HOOKS_TARGET, fx.GUIDE_TARGET, fx.TOOL_TARGET)
#: What `plan` prints for them: each `changed since install`, `tool.py` though the lock records it `merged`.
UNAPPLIED_PLAN: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {REMOVE: (fx.UTIL_TARGET,), CHANGED_SINCE_INSTALL: UNAPPLIED_PATHS}
)


# --- The plan and the lock of an update to the later classed release ------------------------------------------------


def classed_plan_lines(*, plan: Mapping[str, Sequence[str]]) -> List[str]:
    """The lines `plan` prints for `plan` (category to paths; a category it lacks names none): each category in print
    order, `merge` among them, its paths sorted, each line the category, a TAB and the path (issue #170 D5)."""
    unknown = sorted(set(plan) - set(CLASSED_PLAN_CATEGORIES))
    assert not unknown, f"no such category {unknown}: the categories are {CLASSED_PLAN_CATEGORIES}"
    return [
        PLAN_LINE.format(category=category, path=path)
        for category in CLASSED_PLAN_CATEGORIES
        for path in sorted(plan.get(category, ()))
    ]


def plan_with(*, plan: Mapping[str, Sequence[str]], category: str, paths: Sequence[str]) -> Dict[str, Tuple[str, ...]]:
    """A copy of `plan` (category to paths) with `paths` added to `category`."""
    extended = {name: tuple(named) for name, named in plan.items()}
    extended[category] = (*extended.get(category, ()), *paths)
    return extended


def later_lock_failures(
    *,
    after: Mapping[str, Optional[bytes]],
    files: Mapping[str, bytes],
    classes: Mapping[str, str],
    left_to_merge: Sequence[str] = (),
    reasons: Optional[Mapping[str, str]] = None,
    overlays: Sequence[Mapping[str, str]] = (),
    framework_entries: Optional[Mapping[str, Sequence[Tuple[str, ...]]]] = None,
    tag: str = fx.CLASSED_LATER_TAG,
) -> List[str]:
    """Each way the lock files in `after` are not those `apply` of the release `tag`, by default the later classed
    release, writes (design D10) for the target's overlaid files `files`: one checksum line per file with the digest
    of its content, and the lock JSON, in its bytes as D1 renders them, holding #168's members for `files`, the
    `github` group and `left_to_merge`, the class of `classes` for each file and each structured path of
    `framework_entries`, `reasons` when given, `overlays`, the replaced lock's list, when it is not empty, and
    `framework_entries` (path to identities, in the order the lock lists them) when given (issue #170 D1, D10)."""
    entries = dict(framework_entries or {})
    failures: List[str] = []
    expected_checksums = checksum_file(digests=file_digests(files=files))
    if after.get(CHECKSUM_PATH) != expected_checksums:
        failures.append(f"{CHECKSUM_PATH} holds {after.get(CHECKSUM_PATH)!r}, not {expected_checksums!r}")
    expected: Dict[str, Any] = {
        FIELD_FORMAT: LOCK_FORMAT,
        FIELD_RELEASE_TAG: tag,
        FIELD_GROUPS: sorted(GITHUB_GROUP),
        FIELD_FILES: {path: fx.INSTALL_SOURCES[path] for path in files},
        FIELD_LEFT_TO_MERGE: sorted(left_to_merge),
        FIELD_CLASSES: {path: classes[path] for path in (*files, *entries)},
    }
    if reasons:
        expected[FIELD_REASONS] = dict(reasons)
    if overlays:
        expected[FIELD_OVERLAYS] = [dict(overlay) for overlay in overlays]
    if entries:
        expected[FIELD_FRAMEWORK_ENTRIES] = {
            path: [list(identity) for identity in identities] for path, identities in entries.items()
        }
    failures.extend(lock_json_failures(data=after.get(LOCK_PATH), expected=expected))
    return failures


def planned_outcomes(*, runs: Mapping[str, ClassedUpdate]) -> Dict[str, str]:
    """What `plan` gave in each of `runs`, for a failure message."""
    return {name: run.planned.described() for name, run in runs.items()}


# --- AC-1.2, D9 "Project": apply keeps a project path's class and reason --------------------------------------------


def test_apply_keeps_project_class_and_reason(tmp_path: Path) -> None:
    """Issue #170 AC-1.2, D9 "Project", D10 `apply`: a `files` path the replaced lock records `project`, which the
    project edited and the target changes, keeps the class `project` and its reason in the lock `apply` writes, with
    the target's digest; the record of a `project` path the target drops is not kept. A structured `CLAUDE.md` the
    replaced lock records `project` keeps its class, its reason and its `framework_entries` record unchanged, both when
    the target's `structured` member does not name it (the later classed release) and when it does (the structured
    successor). `plan` names none of these paths, `apply` exits 0 and leaves each file as it was."""
    owned = (*KEPT_OWNED, *DROPPED_OWNED)
    installed = {path: path in fx.CLASSED_LATER_INSTALLED for path in owned}
    expected_installed = {**dict.fromkeys(KEPT_OWNED, True), **dict.fromkeys(DROPPED_OWNED, False)}
    assert installed == expected_installed, f"which owned paths the later release installs: {installed}"
    named = {
        "the later classed release": fx.FIELD_STRUCTURED in fx.classed_later_layout(),
        "the structured successor": all(path in fx.STRUCTURED_LATER_STRUCTURED for path in OWNED_STRUCTURED),
    }
    assert named == {"the later classed release": False, "the structured successor": True}, (
        f"which targets name the owned structured path in their structured member: {named}"
    )
    owned_entries = {path: CLASSED_IDENTITIES[path] for path in OWNED_STRUCTURED}
    owned_claude_md = Edit(path=fx.CLAUDE_MD_TARGET, data=OWNED_CLAUDE_MD)
    framework = fx.make_framework(
        tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE, fx.CLASSED_LATER_RELEASE, fx.STRUCTURED_LATER_RELEASE)
    )
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        run = classed_update(
            engine=engine,
            tmp_path=tmp_path,
            framework=framework,
            name="kept-project",
            owned=(*owned, *OWNED_STRUCTURED),
            edits=(*KEPT_OWNED_EDITS, owned_claude_md),
            recorded=owned_entries,
        )
        named_run = classed_update(
            engine=engine,
            tmp_path=tmp_path,
            framework=framework,
            name="kept-structured",
            owned=OWNED_STRUCTURED,
            edits=(owned_claude_md, *UNNAMED_STRUCTURED_EDITS),
            recorded=owned_entries,
            target_tag=fx.STRUCTURED_LATER_TAG,
        )
    expected = classed_plan_lines(plan=KEPT_OWNED_PLAN)
    assert run.planned.status == EXIT_SUCCESS, f"plan: {run.planned.described()}"
    assert run.planned.lines() == expected, f"plan does not print {expected} (AC-5.2): {run.planned.described()}"
    assert run.applied.status == EXIT_SUCCESS, f"apply: {run.applied.described()}"
    left = (*owned, *OWNED_STRUCTURED)
    kept = {path: run.after.get(path) for path in left}
    assert kept == {path: run.before.get(path) for path in left}, "apply wrote or deleted a project file (AC-5.2)"
    kept_owned = (*KEPT_OWNED, *OWNED_STRUCTURED)
    classes = {**fx.CLASSED_LATER_FILE_CLASSES, **dict.fromkeys(kept_owned, fx.CLASS_PROJECT)}
    failures = later_lock_failures(
        after=run.after,
        files=fx.CLASSED_LATER_INSTALLED,
        classes=classes,
        reasons=dict.fromkeys(kept_owned, OWN_REASON),
        framework_entries=owned_entries,
    )
    assert failures == [], f"the lock apply wrote does not keep the project class and reason (AC-1.2): {failures}"
    assert named_run.planned.status == EXIT_SUCCESS, f"plan: {named_run.planned.described()}"
    assert named_run.planned.lines() == [], f"plan names a path (AC-5.2, D4): {named_run.planned.described()}"
    assert named_run.applied.status == EXIT_SUCCESS, f"apply: {named_run.applied.described()}"
    held = {path: named_run.after.get(path) for path in STRUCTURED_PATHS}
    assert held == {path: named_run.before.get(path) for path in STRUCTURED_PATHS}, f"apply wrote {held} (AC-5.2)"
    judged = [path for path in STRUCTURED_PATHS if path not in OWNED_STRUCTURED]
    named_classes = {
        **fx.CLASSED_FILE_CLASSES,
        **dict.fromkeys(judged, fx.CLASS_STRUCTURED),
        **dict.fromkeys(OWNED_STRUCTURED, fx.CLASS_PROJECT),
    }
    named_failures = later_lock_failures(
        after=named_run.after,
        files=expected_files(tag=fx.NEWER_TAG, trees=DUAL, groups=GITHUB_GROUP),
        classes=named_classes,
        reasons=dict.fromkeys(OWNED_STRUCTURED, OWN_REASON),
        framework_entries={**{path: STRUCTURED_LATER_IDENTITIES[path] for path in judged}, **owned_entries},
        tag=fx.STRUCTURED_LATER_TAG,
    )
    assert named_failures == [], (
        f"the lock apply wrote does not keep the owned structured path's records when the target names it (AC-1.2, "
        f"D10): {named_failures}"
    )


# --- UB-2: a project's own gates and hooks configuration ------------------------------------------------------------


def project_hook_files(*, snapshot: Mapping[str, Optional[bytes]]) -> Dict[str, Optional[bytes]]:
    """What `snapshot` holds at each path of `PROJECT_HOOK_FILES`."""
    return {path: snapshot.get(path) for path in PROJECT_HOOK_FILES}


def test_project_gates_and_hooks_config_survive(tmp_path: Path) -> None:
    """Issue #170 UB-2: a project's own gate `.claude/hooks/gate_local.py` and its `.claude/hooks/hooks.config.json`,
    beside the framework files `apply` replaces and removes in `.claude/hooks/`, are byte for byte as they were after
    `install`, after `plan` and after `apply` (the entry script runs it); `plan` names neither."""
    released = sorted(set(PROJECT_HOOK_FILES) & set(fx.INSTALL_SOURCES))
    assert released == [], f"a release installs the project's own files {released}"
    framework = fx.make_framework(tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE, fx.CLASSED_LATER_RELEASE))
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL, name=GATES_PROJECT)
    for path, data in PROJECT_HOOK_FILES.items():
        fx.write_bytes(path=project.root / path, data=data)
    held: Dict[str, Dict[str, Optional[bytes]]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        installed = engine.run(
            root=project.root,
            arguments=install_arguments(tag=fx.CLASSED_TAG, source=framework.url, groups=GITHUB_GROUP),
        )
        held[VERB_INSTALL] = project_hook_files(snapshot=fx.snapshot(root=project.root))
        project.commit_all(message=INSTALL_COMMIT)
        worktree = add_worktree(
            project=project, tmp_path=tmp_path, name=f"{GATES_PROJECT}-update", branch=CLASSED_UPDATE_BRANCH
        )
        before = fx.snapshot(root=worktree)
        planned = engine.run(root=worktree, arguments=plan_arguments(tag=fx.CLASSED_LATER_TAG, source=framework.url))
        held[VERB_PLAN] = project_hook_files(snapshot=fx.snapshot(root=worktree))
        applied = engine.run(
            root=worktree, arguments=apply_arguments(tag=fx.CLASSED_LATER_TAG, source=framework.url), child=True
        )
        after = fx.snapshot(root=worktree)
    held[VERB_APPLY] = project_hook_files(snapshot=after)
    expected = classed_plan_lines(plan=LATER_PLAN)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    assert planned.status == EXIT_SUCCESS, f"plan: {planned.described()}"
    assert planned.lines() == expected, f"plan does not print {expected}: {planned.described()}"
    assert applied.status == EXIT_SUCCESS, f"apply: {applied.described()}"
    assert held == dict.fromkeys(held, dict(PROJECT_HOOK_FILES)), f"the project's own hook files changed (UB-2): {held}"
    failures = apply_failures(
        before=before, after=after, plan=printed_plan(outcome=planned), target=fx.CLASSED_LATER_INSTALLED
    )
    assert failures == [], f"apply departs from the plan it follows: {failures}"


# --- AC-6.1, AC-6.2, D8: the Kiro backup ----------------------------------------------------------------------------


def backup_paths(*, cases: Sequence[BackupCase]) -> List[str]:
    """The install path of every backup of `cases`."""
    return [f"{case.path}{suffix}" for case in cases for suffix in case.backups]


def backup_edits(*, cases: Sequence[BackupCase]) -> Tuple[Edit, ...]:
    """The project's edits for `cases`: each descriptor rewritten as Kiro's upgrade writes it, and each backup beside
    it with its bytes."""
    edits = [Edit(path=case.path, data=KIRO_REWRITTEN_AGENT) for case in cases]
    edits.extend(
        Edit(path=f"{case.path}{suffix}", data=data) for case in cases for suffix, data in case.backups.items()
    )
    return tuple(edits)


def backup_updates(
    *, engine: Engine, tmp_path: Path, framework: Any, projects: Mapping[str, Sequence[BackupCase]]
) -> Dict[str, ClassedUpdate]:
    """`classed_update` of each project of `projects`, its descriptors rewritten and its backups committed."""
    return {
        name: classed_update(
            engine=engine, tmp_path=tmp_path, framework=framework, name=name, owned=(), edits=backup_edits(cases=cases)
        )
        for name, cases in projects.items()
    }


def backup_plans(*, projects: Mapping[str, Sequence[BackupCase]], category: str) -> Dict[str, List[str]]:
    """What `plan` prints for each of `projects`: `LATER_PLAN`, each descriptor in `category`."""
    return {
        name: classed_plan_lines(plan=plan_with(plan=LATER_PLAN, category=category, paths=[c.path for c in cases]))
        for name, cases in projects.items()
    }


def tolerant_contents_failures() -> List[str]:
    """Each way the fixture departs from what the backup cases assume: both descriptors `tolerant` in either classed
    release, and `TOLERANT_CONTENTS` what the classed release installs and its successor installs too."""
    failures: List[str] = []
    installed = expected_files(tag=fx.NEWER_TAG, trees=DUAL, groups=GITHUB_GROUP)
    for path, content in TOLERANT_CONTENTS.items():
        classes = (fx.CLASSED_FILE_CLASSES.get(path), fx.CLASSED_LATER_FILE_CLASSES.get(path))
        if classes != (fx.CLASS_TOLERANT, fx.CLASS_TOLERANT):
            failures.append(f"{path} has the classes {classes}, not {fx.CLASS_TOLERANT} in both releases")
        if installed.get(path) != content or fx.CLASSED_LATER_INSTALLED.get(path) != content:
            failures.append(f"the classed releases do not both install {content!r} at {path}")
    return failures


def backup_failures(*, run: ClassedUpdate, cases: Sequence[BackupCase], restored: bool) -> List[str]:
    """Each way `run`'s `apply` departs from AC-6.1 (`restored`) or AC-6.2 for the descriptors of `cases`: its status;
    each descriptor's bytes, the target's when restored and as they were otherwise; every backup in the worktree and
    as it was (D8: never written or deleted); only the planned paths and the lock files changed; and the lock it
    wrote, which leaves each descriptor that is not restored to the merge (AC-2.1)."""
    failures = [] if run.applied.status == EXIT_SUCCESS else [f"apply: {run.applied.described()}"]
    paths = [case.path for case in cases]
    expected = {path: fx.CLASSED_LATER_INSTALLED[path] if restored else run.before.get(path) for path in paths}
    held = {path: run.after.get(path) for path in paths}
    if held != expected:
        failures.append(f"the descriptors hold {held}, not {expected}")
    backups = backup_paths(cases=cases)
    absent = [path for path in backups if not isinstance(run.before.get(path), bytes)]
    if absent:
        failures.append(f"the update worktree holds no backup {absent}")
    changed = [path for path in backups if run.after.get(path) != run.before.get(path)]
    if changed:
        failures.append(f"apply wrote or deleted the backups {changed} (D8)")
    failures.extend(
        apply_failures(
            before=run.before,
            after=run.after,
            plan=printed_plan(outcome=run.planned),
            target=fx.CLASSED_LATER_INSTALLED,
        )
    )
    failures.extend(
        later_lock_failures(
            after=run.after,
            files=fx.CLASSED_LATER_INSTALLED,
            classes=fx.CLASSED_LATER_FILE_CLASSES,
            left_to_merge=() if restored else paths,
        )
    )
    return failures


def test_apply_restores_a_kiro_rewrite(tmp_path: Path) -> None:
    """Issue #170 AC-6.1, D8: a tolerant Kiro descriptor that Kiro's upgrade rewrote, whose newest backup (the highest
    numbered `<path>.bak.<n>`, else `<path>.bak`) matches its recorded digest with each CR LF read as LF, is `replace`,
    and `apply` writes the target's bytes to it, leaving every backup as it was and the descriptor out of
    `left_to_merge`: for a matching `<path>.bak`, a CR LF backup, a stale `<path>.bak` beside a matching
    `<path>.bak.1`, and a stale `<path>.bak.1` and `<path>.bak.9` beside a matching `<path>.bak.10`."""
    assert tolerant_contents_failures() == [], tolerant_contents_failures()
    framework = fx.make_framework(tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE, fx.CLASSED_LATER_RELEASE))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        runs = backup_updates(engine=engine, tmp_path=tmp_path, framework=framework, projects=RESTORED_PROJECTS)
    planned = {name: run.planned.lines() for name, run in runs.items()}
    expected = backup_plans(projects=RESTORED_PROJECTS, category=REPLACE)
    assert planned == expected, (
        f"plan does not name each restored descriptor {REPLACE} (AC-6.1): {planned_outcomes(runs=runs)}"
    )
    failures = {
        name: backup_failures(run=runs[name], cases=cases, restored=True) for name, cases in RESTORED_PROJECTS.items()
    }
    assert failures == dict.fromkeys(RESTORED_PROJECTS, []), f"apply does not restore the descriptors: {failures}"


def test_tolerant_without_matching_backup_is_managed(tmp_path: Path) -> None:
    """Issue #170 AC-6.2, UB-7, D8: a tolerant Kiro descriptor that Kiro's upgrade rewrote, whose newest backup is
    missing or does not match its recorded digest, is planned and applied as a managed file: `changed since install`,
    left byte for byte and recorded in `left_to_merge`, every backup as it was. The cases: no backup, a stale
    `<path>.bak`, a matching `<path>.bak` beside a stale `<path>.bak.1`, and a matching `<path>.bak.1` and
    `<path>.bak.9` beside a stale `<path>.bak.10` (the highest number, not the last name in text order)."""
    assert tolerant_contents_failures() == [], tolerant_contents_failures()
    framework = fx.make_framework(tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE, fx.CLASSED_LATER_RELEASE))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        runs = backup_updates(engine=engine, tmp_path=tmp_path, framework=framework, projects=UNRESTORED_PROJECTS)
    planned = {name: run.planned.lines() for name, run in runs.items()}
    expected = backup_plans(projects=UNRESTORED_PROJECTS, category=CHANGED_SINCE_INSTALL)
    assert planned == expected, (
        f"plan does not name each descriptor {CHANGED_SINCE_INSTALL} (AC-6.2, UB-7): {planned_outcomes(runs=runs)}"
    )
    failures = {
        name: backup_failures(run=runs[name], cases=cases, restored=False)
        for name, cases in UNRESTORED_PROJECTS.items()
    }
    assert failures == dict.fromkeys(UNRESTORED_PROJECTS, []), f"apply does not treat them as managed: {failures}"


# --- AC-7.2, AC-7.3: overlays ---------------------------------------------------------------------------------------


def test_apply_applies_overlays(tmp_path: Path) -> None:
    """Issue #170 AC-7.2, D7 "Application", D10: overlays recorded in the lock apply to the target's content in the
    lock's order and after the row's rewrite: two replacements of `hooks.py`, the second replacing the text the first
    writes; one of the Kiro guide's text that only its rewrite writes; and an exclusion of `github_tool.py`. `plan`
    names the overlaid files `replace` and the excluded one `remove`; `apply` writes the overlaid literal bytes,
    deletes the excluded file, and writes a lock of the overlaid digests that keeps the overlays as they were; then
    `verify` with the source exits 0 and names no path."""
    assert fx.HOOKS_LATER == b"HOOKS = 'later'\n", f"the later release's hooks.py is {fx.HOOKS_LATER!r}"
    assert fx.GUIDE_LATER_KIRO == b"Read .kiro/steering/house rules.md last.\n", repr(fx.GUIDE_LATER_KIRO)
    rewritten_only = GUIDE_REWRITTEN_TEXT.encode(encoding=TEXT_ENCODING) not in fx.GUIDE_LATER
    assert rewritten_only, f"the guide's source holds {GUIDE_REWRITTEN_TEXT}, which only its rewrite should write"
    framework = fx.make_framework(tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE, fx.CLASSED_LATER_RELEASE))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        run = classed_update(
            engine=engine,
            tmp_path=tmp_path,
            framework=framework,
            name="applied-overlays",
            owned=(),
            edits=(),
            overlays=APPLIED_OVERLAYS,
        )
        verified = engine.run(root=run.worktree, arguments=verify_arguments(offline=False, source=framework.url))
    expected = classed_plan_lines(plan=APPLIED_OVERLAYS_PLAN)
    assert run.planned.status == EXIT_SUCCESS, f"plan: {run.planned.described()}"
    assert run.planned.lines() == expected, f"plan does not print {expected} (AC-7.2): {run.planned.described()}"
    assert run.applied.status == EXIT_SUCCESS, f"apply: {run.applied.described()}"
    written = {path: run.after.get(path) for path in (fx.HOOKS_TARGET, fx.GUIDE_TARGET, fx.GITHUB_TOOL_TARGET)}
    overlaid = {fx.HOOKS_TARGET: OVERLAID_HOOKS, fx.GUIDE_TARGET: OVERLAID_GUIDE, fx.GITHUB_TOOL_TARGET: None}
    assert written == overlaid, f"apply did not write the overlaid bytes (AC-7.2): {written}"
    target = overlaid_later_files()
    failures = apply_failures(before=run.before, after=run.after, plan=printed_plan(outcome=run.planned), target=target)
    failures.extend(
        later_lock_failures(
            after=run.after, files=target, classes=fx.CLASSED_LATER_FILE_CLASSES, overlays=APPLIED_OVERLAYS
        )
    )
    assert failures == [], f"apply departs from the overlaid plan or its lock (AC-7.2, D10): {failures}"
    assert verified.status == EXIT_SUCCESS, f"verify with the source after apply: {verified.described()}"
    assert verified.lines() == [], f"verify names paths after apply (AC-7.2): {verified.described()}"


def test_overlay_that_does_not_apply_leaves_the_path(tmp_path: Path) -> None:
    """Issue #170 AC-7.3, D5 "Precedence", D10: a replacement whose text the target's `hooks.py` lacks, a parameter
    whose placeholder the Kiro guide lacks, and a front-matter line for `tool.py`, which has no front matter, each name
    its path `changed since install`, whatever its class (the lock records `tool.py` `merged`); `apply` leaves the
    three byte for byte and lists them in `left_to_merge`, keeping the overlays. A front-matter line for the present
    seeded house rules, which have no front matter either, leaves them unnamed and as they were (AC-5.1)."""
    placeholder = f"{PLACEHOLDER_OPEN}{ABSENT_PARAMETER}{PLACEHOLDER_CLOSE}".encode(encoding=TEXT_ENCODING)
    held = {
        "replace text": ABSENT_TEXT.encode(encoding=TEXT_ENCODING) in fx.HOOKS_LATER,
        "placeholder": placeholder in fx.GUIDE_LATER_KIRO,
        "tool.py front matter": fx.TOOL_LATER.startswith(FRONT_MATTER_OPENER),
        "house rules front matter": fx.HOUSE_RULES_LATER.startswith(FRONT_MATTER_OPENER),
    }
    assert held == dict.fromkeys(held, False), f"the later release's content holds what the overlays need: {held}"
    seeded = (fx.CLASSED_FILE_CLASSES[fx.HOUSE_RULES_TARGET], fx.CLASSED_LATER_FILE_CLASSES[fx.HOUSE_RULES_TARGET])
    assert seeded == (fx.CLASS_SEEDED, fx.CLASS_SEEDED), f"the house rules have the classes {seeded}"
    framework = fx.make_framework(tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE, fx.CLASSED_LATER_RELEASE))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        run = classed_update(
            engine=engine,
            tmp_path=tmp_path,
            framework=framework,
            name="unapplied-overlays",
            owned=(),
            edits=(),
            overlays=UNAPPLIED_OVERLAYS,
        )
    expected = classed_plan_lines(plan=UNAPPLIED_PLAN)
    assert run.planned.status == EXIT_SUCCESS, f"plan: {run.planned.described()}"
    assert run.planned.lines() == expected, f"plan does not print {expected} (AC-7.3): {run.planned.described()}"
    assert run.applied.status == EXIT_SUCCESS, f"apply: {run.applied.described()}"
    left = (*UNAPPLIED_PATHS, fx.HOUSE_RULES_TARGET)
    kept = {path: run.after.get(path) for path in left}
    assert kept == {path: run.before.get(path) for path in left}, f"apply changed a path it leaves (AC-7.3): {kept}"
    failures = apply_failures(
        before=run.before, after=run.after, plan=printed_plan(outcome=run.planned), target=fx.CLASSED_LATER_INSTALLED
    )
    failures.extend(
        later_lock_failures(
            after=run.after,
            files=fx.CLASSED_LATER_INSTALLED,
            classes=fx.CLASSED_LATER_FILE_CLASSES,
            left_to_merge=UNAPPLIED_PATHS,
            overlays=UNAPPLIED_OVERLAYS,
        )
    )
    assert failures == [], f"apply departs from the plan or its lock (AC-7.3, D10): {failures}"


# ====================================================================================================================
# Issue #170 task 5.1: the three-way merge and the structured union (design D4, D6, D10)
# ====================================================================================================================

# --- What `apply` prints and runs for a merge (design D6 "The call", "A conflict"; § Data flow `apply` step 5) ------
CONFLICT = "conflict"
MERGE_FILE_COMMAND = "merge-file"

# --- The merged file (design D6 "Inputs"; the releases are `fx.MERGING_RELEASE` and its successor) ------------------
MERGING_RELEASES: Tuple[Any, ...] = (fx.MERGING_RELEASE, fx.MERGING_LATER_RELEASE)
#: `fx.MERGING_TOOL` as the project words its first line: the current copy of a clean merge.
PROJECT_FIRST_TOOL = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the project words it'\n"
    b"\n"
    b"MIDDLE = 'as the release words it'\n"
    b"\n"
    b"LAST = 'as the release words it'\n"
)
#: The clean merge of that copy, its base `fx.MERGING_TOOL` and the successor's `fx.MERGING_TOOL_LATER`: the project's
#: first line and the successor's last line (AC-3.2).
MERGED_TOOL = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the project words it'\n"
    b"\n"
    b"MIDDLE = 'as the release words it'\n"
    b"\n"
    b"LAST = 'as the later release words it'\n"
)
#: `fx.MERGING_TOOL` as the project words its last line, which the successor changes too: a conflict (AC-3.3).
PROJECT_LAST_TOOL = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the release words it'\n"
    b"\n"
    b"MIDDLE = 'as the release words it'\n"
    b"\n"
    b"LAST = 'as the project words it'\n"
)
#: A `replace` overlay of the merged file's middle line, which neither the project nor the successor changes.
MIDDLE_TEXT = "MIDDLE = 'as the release words it'"
MIDDLE_REPLACEMENT = "MIDDLE = 'as the overlay words it'"
MIDDLE_OVERLAY = replace_overlay(path=fx.TOOL_TARGET, text=MIDDLE_TEXT, replacement=MIDDLE_REPLACEMENT)
#: `fx.MERGING_TOOL` with that overlay: the lock release's installed content with the recorded overlay, the base of the
#: merge (D6 "Inputs", AC-3.2).
OVERLAID_TOOL = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the release words it'\n"
    b"\n"
    b"MIDDLE = 'as the overlay words it'\n"
    b"\n"
    b"LAST = 'as the release words it'\n"
)
#: The overlaid base as the project words its first line.
OVERLAID_PROJECT_TOOL = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the project words it'\n"
    b"\n"
    b"MIDDLE = 'as the overlay words it'\n"
    b"\n"
    b"LAST = 'as the release words it'\n"
)
#: `fx.MERGING_TOOL_LATER` with the overlay: the target's installed content (D7 "Application").
OVERLAID_TOOL_LATER = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the release words it'\n"
    b"\n"
    b"MIDDLE = 'as the overlay words it'\n"
    b"\n"
    b"LAST = 'as the later release words it'\n"
)
#: The clean merge of those three: the project's first line, the overlay's middle line and the successor's last line.
MERGED_OVERLAID_TOOL = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the project words it'\n"
    b"\n"
    b"MIDDLE = 'as the overlay words it'\n"
    b"\n"
    b"LAST = 'as the later release words it'\n"
)
#: What `plan` prints for a changed merged file the successor changes too, whatever the merge gives (D5 row "merged":
#: `plan` decides `merge` from digests alone, D6 "A conflict").
MERGING_PLAN: Mapping[str, Tuple[str, ...]] = MappingProxyType({MERGE: (fx.TOOL_TARGET,)})

# --- The structured union (design D4 "The union", AC-4.1, AC-4.3) ---------------------------------------------------
#: The classed release, its later successor, whose layout has no `structured` member, and its structured successor.
STRUCTURED_RELEASES: Tuple[Any, ...] = (fx.CLASSED_RELEASE, fx.CLASSED_LATER_RELEASE, fx.STRUCTURED_LATER_RELEASE)
#: The project's `.claude/settings.json`: of the classed release's entries, the `Bash(git status:*)` rule, the deny
#: rule and the `PreToolUse` dispatcher group as that release ships them, beside the project's own `Bash(npm test:*)`
#: rule, its `permissions.defaultMode` and its `env`.
COPY_SETTINGS = (
    b"{\n"
    b'  "permissions": {\n'
    b'    "allow": [\n'
    b'      "Bash(git status:*)",\n'
    b'      "Bash(npm test:*)"\n'
    b"    ],\n"
    b'    "deny": [\n'
    b'      "Bash(git push --force:*)"\n'
    b"    ],\n"
    b'    "defaultMode": "acceptEdits"\n'
    b"  },\n"
    b'  "hooks": {\n'
    b'    "PreToolUse": [\n'
    b"      {\n"
    b'        "matcher": "Bash",\n'
    b'        "hooks": [\n'
    b"          {\n"
    b'            "type": "command",\n'
    b'            "command": "python .claude/hooks/hooks.py"\n'
    b"          }\n"
    b"        ]\n"
    b"      }\n"
    b"    ]\n"
    b"  },\n"
    b'  "env": {\n'
    b'    "PROJECT_NAME": "fixture"\n'
    b"  }\n"
    b"}\n"
)
#: The project's `CLAUDE.md`: its preamble, the classed release's two sections as it ships them, and between them the
#: project's own section.
COPY_CLAUDE_MD = (
    b"# The project\n"
    b"\n"
    b"A preamble the project wrote.\n"
    b"\n"
    b"## Always\n"
    b"- Run the affected tests.\n"
    b"\n"
    b"## This project\n"
    b"- The project's own section.\n"
    b"\n"
    b"## Fleet conventions (all agents and the main session)\n"
    b"- Work until the work is finished.\n"
)
#: The project's `.gitignore`: a comment, the classed release's two lines and the project's own `local/`.
COPY_GITIGNORE = b"# Python\n__pycache__/\ntmp/\nlocal/\n"
#: The project's edits that write those three copies.
COPY_EDITS: Tuple[Edit, ...] = (
    Edit(path=fx.SETTINGS_TARGET, data=COPY_SETTINGS),
    Edit(path=fx.CLAUDE_MD_TARGET, data=COPY_CLAUDE_MD),
    Edit(path=fx.GITIGNORE, data=COPY_GITIGNORE),
)
#: The union of each copy, the classed release's identities (`CLASSED_IDENTITIES`, the lock's own entries) and the
#: structured successor's entries (D4 "The union"): every own entry the successor drops is gone (the deny rule, the
#: `## Fleet conventions ...` section, `tmp/`), every project entry and project text is kept in its place, every own
#: entry the successor carries stays, and each of the successor's entries the copy lacks is appended in the
#: successor's order (`Bash(git diff:*)` at the end of `allow`, `Stop` a new event at the end of `hooks`; `## Delivery`
#: after the copy's last section, which ends in a blank line; `reports/` after one blank line). Settings are
#: `json.dumps(indent=2, ensure_ascii=False)` and LF, keys in their order; the text files keep the copy's bytes.
UNION_SETTINGS = (
    b"{\n"
    b'  "permissions": {\n'
    b'    "allow": [\n'
    b'      "Bash(git status:*)",\n'
    b'      "Bash(npm test:*)",\n'
    b'      "Bash(git diff:*)"\n'
    b"    ],\n"
    b'    "deny": [],\n'
    b'    "defaultMode": "acceptEdits"\n'
    b"  },\n"
    b'  "hooks": {\n'
    b'    "PreToolUse": [\n'
    b"      {\n"
    b'        "matcher": "Bash",\n'
    b'        "hooks": [\n'
    b"          {\n"
    b'            "type": "command",\n'
    b'            "command": "python .claude/hooks/hooks.py"\n'
    b"          }\n"
    b"        ]\n"
    b"      }\n"
    b"    ],\n"
    b'    "Stop": [\n'
    b"      {\n"
    b'        "hooks": [\n'
    b"          {\n"
    b'            "type": "command",\n'
    b'            "command": "python .claude/hooks/hooks.py stop"\n'
    b"          }\n"
    b"        ]\n"
    b"      }\n"
    b"    ]\n"
    b"  },\n"
    b'  "env": {\n'
    b'    "PROJECT_NAME": "fixture"\n'
    b"  }\n"
    b"}\n"
)
UNION_CLAUDE_MD = (
    b"# The project\n"
    b"\n"
    b"A preamble the project wrote.\n"
    b"\n"
    b"## Always\n"
    b"- Run the affected tests.\n"
    b"\n"
    b"## This project\n"
    b"- The project's own section.\n"
    b"\n"
    b"## Delivery\n"
    b"- Push once.\n"
)
UNION_GITIGNORE = b"# Python\n__pycache__/\nlocal/\n\nreports/\n"
UNION_FILES: Mapping[str, bytes] = MappingProxyType(
    {fx.SETTINGS_TARGET: UNION_SETTINGS, fx.CLAUDE_MD_TARGET: UNION_CLAUDE_MD, fx.GITIGNORE: UNION_GITIGNORE}
)
#: The union of each copy and the same own entries with no target entries, as for the later classed release, whose
#: layout names no structured file (D4 "Paths judged": a path only the lock records): every own entry is gone, and
#: every project entry and project text is kept in its place.
DROPPED_SETTINGS = (
    b"{\n"
    b'  "permissions": {\n'
    b'    "allow": [\n'
    b'      "Bash(npm test:*)"\n'
    b"    ],\n"
    b'    "deny": [],\n'
    b'    "defaultMode": "acceptEdits"\n'
    b"  },\n"
    b'  "hooks": {\n'
    b'    "PreToolUse": []\n'
    b"  },\n"
    b'  "env": {\n'
    b'    "PROJECT_NAME": "fixture"\n'
    b"  }\n"
    b"}\n"
)
DROPPED_CLAUDE_MD = (
    b"# The project\n\nA preamble the project wrote.\n\n## This project\n- The project's own section.\n\n"
)
DROPPED_GITIGNORE = b"# Python\nlocal/\n"
DROPPED_FILES: Mapping[str, bytes] = MappingProxyType(
    {fx.SETTINGS_TARGET: DROPPED_SETTINGS, fx.CLAUDE_MD_TARGET: DROPPED_CLAUDE_MD, fx.GITIGNORE: DROPPED_GITIGNORE}
)

# --- A customised structured file (design D4 "A customised framework entry", AC-4.2) --------------------------------
#: A `CLAUDE.md` whose `## Always` section the project tailored: it holds the identity of the structured successor's
#: `## Always` section otherwise than as that entry.
TAILORED_CLAUDE_MD = b"# The project\n\n## Always\n- Run the affected tests.\n- Run the project's own checks too.\n"
#: A `.claude/settings.json` its format cannot parse.
UNPARSABLE_SETTINGS = b'{"permissions": {\n'
#: The two customised copies, and a `.gitignore` equal to the successor's entries, which `plan` leaves unnamed.
CUSTOMISED_EDITS: Tuple[Edit, ...] = (
    Edit(path=fx.SETTINGS_TARGET, data=UNPARSABLE_SETTINGS),
    Edit(path=fx.CLAUDE_MD_TARGET, data=TAILORED_CLAUDE_MD),
    Edit(path=fx.GITIGNORE, data=fx.STRUCTURED_LATER_GITIGNORE),
)
CUSTOMISED_PATHS: Tuple[str, ...] = (fx.SETTINGS_TARGET, fx.CLAUDE_MD_TARGET)

# --- A missing structured copy (AC-4.2 "A missing structured file counts as a copy that holds no entry") ------------
NAME_PROJECT_COPY = "project_copy"
#: The projects `project_copy` reads, by name: one with no structured file, one with `COPY_EDITS`' copies and one
#: whose three copies are empty, so a missing copy is told apart from an empty one.
NO_COPY_PROJECT = "no-copy"
COPIES_PROJECT = "copies"
EMPTY_COPIES_PROJECT = "empty-copies"
EMPTY_COPY = b""


# --- Judging a merge and a union ------------------------------------------------------------------------------------


def conflict_lines(*, paths: Sequence[str]) -> List[str]:
    """What `apply` prints for the conflict paths `paths`: `conflict`, a TAB and the path, one line each, sorted
    (design D6 "A conflict")."""
    return [f"{CONFLICT}{PLAN_SEPARATOR}{path}" for path in sorted(paths)]


def verb_failures(*, run: ClassedUpdate, plan: Mapping[str, Sequence[str]], conflicts: Sequence[str] = ()) -> List[str]:
    """Each way `run`'s verbs depart from their literal outcome: `plan` exits 0 and prints `plan` in D5's print order;
    `apply` exits 0, a conflict being an outcome and not an error, and prints the line of each of `conflicts` and
    nothing else (design D6 "A conflict", § Data flow `apply` step 5)."""
    failures: List[str] = []
    expected = classed_plan_lines(plan=plan)
    if run.planned.status != EXIT_SUCCESS or run.planned.lines() != expected:
        failures.append(f"plan does not print {expected}: {run.planned.described()}")
    printed = conflict_lines(paths=conflicts)
    if run.applied.status != EXIT_SUCCESS or run.applied.lines() != printed:
        failures.append(f"apply does not exit {EXIT_SUCCESS} printing {printed}: {run.applied.described()}")
    return failures


def merge_apply_failures(
    *, run: ClassedUpdate, target: Mapping[str, bytes], merged: Mapping[str, bytes], conflicts: Sequence[str] = ()
) -> List[str]:
    """Each way `run`'s `apply` departs from the plan it printed (§ Data flow `apply` step 4; D4, D6): the `merge`
    paths are those of `merged` and `conflicts`; each path of `merged` holds its bytes (AC-3.2, AC-4.1); each of
    `conflicts` is byte for byte as it was (AC-3.3); and every other path but the lock files is as `apply_failures`
    judges it for the target's files `target`, so nothing else changed. The lock files are left to the row's lock
    check, which judges their bytes: a checksum file keeps one line per `files` key and none for a structured file
    (design D1 "The checksum file is unchanged"), so a target whose files are those installed leaves it as it was."""
    plan = printed_plan(outcome=run.planned)
    named = sorted(plan.get(MERGE, ()))
    expected = sorted({*merged, *conflicts})
    failures = [] if named == expected else [f"plan names {named} {MERGE}, not {expected}"]
    failures.extend(
        f"the {MERGE} path {path} holds {run.after.get(path)!r}, not {data!r}"
        for path, data in merged.items()
        if run.after.get(path) != data
    )
    failures.extend(
        f"the conflict path {path} went from {run.before.get(path)!r} to {run.after.get(path)!r}"
        for path in conflicts
        if run.after.get(path) != run.before.get(path)
    )
    rest = {category: paths for category, paths in plan.items() if category != MERGE}
    masked = {*expected, *LOCK_FILES}
    before = {path: data for path, data in run.before.items() if path not in masked}
    after = {path: data for path, data in run.after.items() if path not in masked}
    failures.extend(apply_failures(before=before, after=after, plan=rest, target=target, lock_files=()))
    return failures


def merging_update(
    *,
    engine: Engine,
    tmp_path: Path,
    framework: Any,
    name: str,
    edits: Sequence[Edit],
    overlays: Sequence[Mapping[str, str]] = (),
    rerecorded: Mapping[str, bytes] = NO_RECORDS,
) -> ClassedUpdate:
    """`classed_update` from the merging release to its successor, no path recorded `project`."""
    return classed_update(
        engine=engine,
        tmp_path=tmp_path,
        framework=framework,
        name=name,
        owned=(),
        edits=edits,
        overlays=overlays,
        rerecorded=rerecorded,
        installed_tag=fx.MERGING_TAG,
        target_tag=fx.MERGING_LATER_TAG,
    )


def overlaid_merging_files() -> Dict[str, bytes]:
    """The merging successor's installed content with `MIDDLE_OVERLAY`: its overlaid `tool.py` (D7 "Application")."""
    files = dict(fx.MERGING_LATER_INSTALLED)
    files[fx.TOOL_TARGET] = OVERLAID_TOOL_LATER
    return files


def merging_lock_failures(
    *,
    run: ClassedUpdate,
    files: Mapping[str, bytes],
    left_to_merge: Sequence[str] = (),
    overlays: Sequence[Mapping[str, str]] = (),
) -> List[str]:
    """`later_lock_failures` of the lock `run`'s `apply` of the merging successor wrote, for its overlaid files
    `files`, each with its class of `fx.MERGING_FILE_CLASSES` (design D10)."""
    return later_lock_failures(
        after=run.after,
        files=files,
        classes=fx.MERGING_FILE_CLASSES,
        left_to_merge=left_to_merge,
        overlays=overlays,
        tag=fx.MERGING_LATER_TAG,
    )


def merging_fixture_failures() -> List[str]:
    """Each way the fixture departs from what the merge rows assume: `tool.py` `merged`, installed as
    `fx.MERGING_TOOL` and then as `fx.MERGING_TOOL_LATER`, and `MIDDLE_TEXT` in both, so `MIDDLE_OVERLAY` applies to
    both (D7 "Application")."""
    failures: List[str] = []
    if fx.MERGING_FILE_CLASSES.get(fx.TOOL_TARGET) != fx.CLASS_MERGED:
        failures.append(f"{fx.TOOL_TARGET} is {fx.MERGING_FILE_CLASSES.get(fx.TOOL_TARGET)!r}, not merged")
    installed = (fx.MERGING_INSTALLED.get(fx.TOOL_TARGET), fx.MERGING_LATER_INSTALLED.get(fx.TOOL_TARGET))
    if installed != (fx.MERGING_TOOL, fx.MERGING_TOOL_LATER):
        failures.append(f"the merging releases install {installed} at {fx.TOOL_TARGET}")
    middle = MIDDLE_TEXT.encode(encoding=TEXT_ENCODING)
    if middle not in fx.MERGING_TOOL or middle not in fx.MERGING_TOOL_LATER:
        failures.append(f"{MIDDLE_TEXT!r} is not in both releases' {fx.TOOL_TARGET}")
    return failures


def structured_lock_failures(
    *,
    run: ClassedUpdate,
    left_to_merge: Sequence[str] = (),
) -> List[str]:
    """`later_lock_failures` of the lock `run`'s `apply` of the structured successor wrote (design D10): its files,
    the classed release's, each with its class of `fx.CLASSED_FILE_CLASSES`; each of D3's three paths `structured`,
    with the successor's identities as its `framework_entries` record (AC-4.3); and `left_to_merge`."""
    return later_lock_failures(
        after=run.after,
        files=expected_files(tag=fx.NEWER_TAG, trees=DUAL, groups=GITHUB_GROUP),
        classes={**fx.CLASSED_FILE_CLASSES, **dict.fromkeys(STRUCTURED_PATHS, fx.CLASS_STRUCTURED)},
        left_to_merge=left_to_merge,
        framework_entries=STRUCTURED_LATER_IDENTITIES,
        tag=fx.STRUCTURED_LATER_TAG,
    )


# --- AC-3.2, D6: apply merges a merged file -------------------------------------------------------------------------


def test_apply_merges_a_merged_file(tmp_path: Path) -> None:
    """Issue #170 AC-3.2, D6, D10: a merged file the project changed in its first line, which the target changes in
    its last, is `merge`; `apply` writes the literal three-way merge of the project copy, the lock release's installed
    content and the target's, prints nothing, and writes a lock of the target's digests that leaves nothing to the
    merge. A merged file whose recorded digest includes a `replace` overlay (the state an earlier `apply` with that
    overlay leaves), changed on both sides, holds both changes and the replacement, and the lock keeps the overlay."""
    assert merging_fixture_failures() == [], merging_fixture_failures()
    framework = fx.make_framework(tmp_path=tmp_path, releases=MERGING_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        runs = {
            "merged": merging_update(
                engine=engine,
                tmp_path=tmp_path,
                framework=framework,
                name="merged",
                edits=(Edit(path=fx.TOOL_TARGET, data=PROJECT_FIRST_TOOL),),
            ),
            "merged-overlay": merging_update(
                engine=engine,
                tmp_path=tmp_path,
                framework=framework,
                name="merged-overlay",
                edits=(Edit(path=fx.TOOL_TARGET, data=OVERLAID_PROJECT_TOOL),),
                overlays=(MIDDLE_OVERLAY,),
                rerecorded={fx.TOOL_TARGET: OVERLAID_TOOL},
            ),
        }
    targets = {"merged": dict(fx.MERGING_LATER_INSTALLED), "merged-overlay": overlaid_merging_files()}
    merged = {"merged": MERGED_TOOL, "merged-overlay": MERGED_OVERLAID_TOOL}
    overlays: Dict[str, Tuple[Mapping[str, str], ...]] = {"merged": (), "merged-overlay": (MIDDLE_OVERLAY,)}
    failures = {
        name: [
            *verb_failures(run=run, plan=MERGING_PLAN),
            *merge_apply_failures(run=run, target=targets[name], merged={fx.TOOL_TARGET: merged[name]}),
            *merging_lock_failures(run=run, files=targets[name], overlays=overlays[name]),
        ]
        for name, run in runs.items()
    }
    assert failures == dict.fromkeys(runs, []), f"apply does not merge the merged file (AC-3.2, D6): {failures}"


# --- AC-3.3, D6: a conflict is left as it was -----------------------------------------------------------------------


def test_apply_leaves_a_conflict(tmp_path: Path) -> None:
    """Issue #170 AC-3.3, D6 "A conflict", D10: a merged file the project changed in the line the target changes too
    is `merge`; its three-way merge has a conflict, so `apply` exits 0, leaves the file byte for byte as it was, prints
    `conflict`, a TAB and the path and nothing else, and writes a lock of the target's digests that lists the path in
    `left_to_merge`."""
    assert merging_fixture_failures() == [], merging_fixture_failures()
    framework = fx.make_framework(tmp_path=tmp_path, releases=MERGING_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        run = merging_update(
            engine=engine,
            tmp_path=tmp_path,
            framework=framework,
            name="conflict",
            edits=(Edit(path=fx.TOOL_TARGET, data=PROJECT_LAST_TOOL),),
        )
    assert run.before.get(fx.TOOL_TARGET) == PROJECT_LAST_TOOL, f"the update worktree's {fx.TOOL_TARGET} is not edited"
    conflicts = (fx.TOOL_TARGET,)
    failures = [
        *verb_failures(run=run, plan=MERGING_PLAN, conflicts=conflicts),
        *merge_apply_failures(run=run, target=fx.MERGING_LATER_INSTALLED, merged={}, conflicts=conflicts),
        *merging_lock_failures(run=run, files=fx.MERGING_LATER_INSTALLED, left_to_merge=conflicts),
    ]
    assert failures == [], f"apply does not leave the conflict to the merge (AC-3.3, D6): {failures}"


def test_apply_conflict_when_base_is_not_recorded(tmp_path: Path) -> None:
    """Issue #170 AC-3.3, D6 "A base that is not the recorded one is a conflict": a `replace` overlay recorded for a
    merged file the project had already changed, so its recorded digest is the release's content without the overlay;
    the overlay applies to the target, so `plan` names the file `merge`, but the overlaid base's digest is not the
    recorded one. `apply` exits 0, leaves the file byte for byte, prints its `conflict` line and nothing else, and
    writes a lock of the target's overlaid digests that lists the path in `left_to_merge` and keeps the overlay."""
    assert merging_fixture_failures() == [], merging_fixture_failures()
    framework = fx.make_framework(tmp_path=tmp_path, releases=MERGING_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        run = merging_update(
            engine=engine,
            tmp_path=tmp_path,
            framework=framework,
            name="unrecorded-base",
            edits=(Edit(path=fx.TOOL_TARGET, data=PROJECT_FIRST_TOOL),),
            overlays=(MIDDLE_OVERLAY,),
        )
    recorded = CHECKSUM_LINE.format(digest=sha256_hex(data=fx.MERGING_TOOL), path=fx.TOOL_TARGET)
    checksums = run.before.get(CHECKSUM_PATH) or b""
    assert recorded.encode(encoding=TEXT_ENCODING) in checksums, (
        f"the recorded digest of {fx.TOOL_TARGET} is not the release's without the overlay: {checksums!r}"
    )
    conflicts = (fx.TOOL_TARGET,)
    target = overlaid_merging_files()
    failures = [
        *verb_failures(run=run, plan=MERGING_PLAN, conflicts=conflicts),
        *merge_apply_failures(run=run, target=target, merged={}, conflicts=conflicts),
        *merging_lock_failures(run=run, files=target, left_to_merge=conflicts, overlays=(MIDDLE_OVERLAY,)),
    ]
    assert failures == [], f"apply merges over a base that is not the recorded one (AC-3.3, D6): {failures}"


# --- AC-4.1, AC-4.2, AC-4.3, D4, D10: apply unions the structured files ---------------------------------------------


def test_apply_unions_structured_files(tmp_path: Path) -> None:
    """Issue #170 AC-4.1, AC-4.2, AC-4.3, D4 "The union", "Paths judged", D10: with the lock recording the classed
    release's entries of D3's three files as the framework's own, `plan` names each changed copy `merge` and `apply`
    writes the literal union of each, prints nothing and records each `structured` with the structured successor's
    identities in `framework_entries`; an entry is removed only when the lock records it as own and the target drops
    it, and every project entry and project text stays in its place. Updated to the later classed release, whose
    layout names no structured file, each copy loses every own entry, and the lock keeps no record of the three."""
    unnamed = fx.FIELD_STRUCTURED not in fx.classed_later_layout()
    assert unnamed, "the later classed release's layout names structured files"
    framework = fx.make_framework(tmp_path=tmp_path, releases=STRUCTURED_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        runs = {
            target_tag: classed_update(
                engine=engine,
                tmp_path=tmp_path,
                framework=framework,
                name=name,
                owned=(),
                edits=COPY_EDITS,
                recorded=CLASSED_IDENTITIES,
                target_tag=target_tag,
            )
            for name, target_tag in (("unions", fx.STRUCTURED_LATER_TAG), ("dropped", fx.CLASSED_LATER_TAG))
        }
    union = runs[fx.STRUCTURED_LATER_TAG]
    dropped = runs[fx.CLASSED_LATER_TAG]
    failures = {
        "unions": [
            *verb_failures(run=union, plan={MERGE: STRUCTURED_PATHS}),
            *merge_apply_failures(
                run=union, target=expected_files(tag=fx.NEWER_TAG, trees=DUAL, groups=GITHUB_GROUP), merged=UNION_FILES
            ),
            *structured_lock_failures(run=union),
        ],
        "dropped": [
            *verb_failures(run=dropped, plan=plan_with(plan=LATER_PLAN, category=MERGE, paths=STRUCTURED_PATHS)),
            *merge_apply_failures(run=dropped, target=fx.CLASSED_LATER_INSTALLED, merged=DROPPED_FILES),
            *later_lock_failures(
                after=dropped.after, files=fx.CLASSED_LATER_INSTALLED, classes=fx.CLASSED_LATER_FILE_CLASSES
            ),
        ],
    }
    assert failures == dict.fromkeys(failures, []), f"apply does not union the structured files (AC-4.1): {failures}"


# --- AC-4.2, D4: apply leaves a customised structured file ----------------------------------------------------------


def test_apply_leaves_a_customised_structured_file(tmp_path: Path) -> None:
    """Issue #170 AC-4.2, D4 "A customised framework entry", D10: a `CLAUDE.md` whose `## Always` section the project
    tailored and a `.claude/settings.json` that is not JSON are each `changed since install`; `apply` exits 0, prints
    nothing, leaves both byte for byte, and writes a lock that lists both in `left_to_merge`, with each of D3's three
    paths `structured` and the target's identities in `framework_entries` (AC-4.3)."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=(fx.CLASSED_RELEASE, fx.STRUCTURED_LATER_RELEASE))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        run = classed_update(
            engine=engine,
            tmp_path=tmp_path,
            framework=framework,
            name="customised",
            owned=(),
            edits=CUSTOMISED_EDITS,
            target_tag=fx.STRUCTURED_LATER_TAG,
        )
    kept = {path: run.after.get(path) for path in STRUCTURED_PATHS}
    assert kept == {path: run.before.get(path) for path in STRUCTURED_PATHS}, f"apply wrote {kept} (AC-4.2)"
    failures = [
        *verb_failures(run=run, plan={CHANGED_SINCE_INSTALL: CUSTOMISED_PATHS}),
        *merge_apply_failures(
            run=run, target=expected_files(tag=fx.NEWER_TAG, trees=DUAL, groups=GITHUB_GROUP), merged={}
        ),
        *structured_lock_failures(run=run, left_to_merge=CUSTOMISED_PATHS),
    ]
    assert failures == [], f"apply does not leave the customised structured files to the merge (AC-4.2): {failures}"


# --- AC-4.2, D4: a missing structured copy is no copy ---------------------------------------------------------------


def test_project_copy_of_a_missing_structured_file_is_none(tmp_path: Path) -> None:
    """verify-01 F-2, mutant K1; issue #170 AC-4.2 ("A missing structured file counts as a copy that holds no entry"),
    design D4: in process, `commands.project_copy` gives None for each of D3's three structured paths that has no file
    in the project, the copy's bytes for each that has one, and `b""` for each empty one, so a missing copy is told
    apart from an empty one. Mutant K1 gives `b""` for a missing copy."""
    roots = {name: tmp_path / name for name in (NO_COPY_PROJECT, COPIES_PROJECT, EMPTY_COPIES_PROJECT)}
    for root in roots.values():
        root.mkdir()
    for edit in COPY_EDITS:
        fx.write_bytes(path=roots[COPIES_PROJECT] / edit.path, data=edit.data)
        fx.write_bytes(path=roots[EMPTY_COPIES_PROJECT] / edit.path, data=EMPTY_COPY)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        commands = engine.module(name=COMMANDS_MODULE, names=(NAME_PROJECT_COPY,))
        read = {
            name: {path: commands.project_copy(root=root, path=path) for path in STRUCTURED_PATHS}
            for name, root in roots.items()
        }
    expected = {
        NO_COPY_PROJECT: dict.fromkeys(STRUCTURED_PATHS, None),
        COPIES_PROJECT: {edit.path: edit.data for edit in COPY_EDITS},
        EMPTY_COPIES_PROJECT: dict.fromkeys(STRUCTURED_PATHS, EMPTY_COPY),
    }
    assert read == expected, f"project_copy read {read}, not {expected} (AC-4.2: a missing copy is None)"


# --- UB-8: the merge's git calls are isolated -----------------------------------------------------------------------


def test_merge_git_calls_are_isolated(tmp_path: Path) -> None:
    """Issue #170 UB-8, D6 "The call": an `apply` that merges a merged file starts `git merge-file`, and every git
    process it starts is an isolated call (§ Git calls' prefix, the child mapping of `listing_env()`, the root as its
    directory, no shell, standard input closed but for `cat-file --batch`); none commits, pushes or reaches a remote,
    none names the project's `origin`, nothing under `credentials/` is opened, and HEAD, every ref and the index stay
    as they were."""
    assert merging_fixture_failures() == [], merging_fixture_failures()
    framework = fx.make_framework(tmp_path=tmp_path, releases=MERGING_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        project, worktree = prepared_update(
            engine=engine,
            tmp_path=tmp_path,
            framework=framework,
            name="merge-isolated",
            owned=(),
            edits=(Edit(path=fx.TOOL_TARGET, data=PROJECT_FIRST_TOOL),),
            installed_tag=fx.MERGING_TAG,
            target_tag=fx.MERGING_LATER_TAG,
        )
        ignore_credentials(project=project)
        fx.write_bytes(path=worktree / CREDENTIALS_FILE, data=FAKE_TOKEN)
        unclean = project.git(args=ENGINE_STATUS, cwd=worktree)
        before = repository_state(project=project, worktree=worktree)
        for variable in ASKPASS_VARIABLES:
            patch.setenv(name=variable, value=ASKPASS_PROGRAM)
        patch.setenv(name=TERMINAL_PROMPT_VARIABLE, value=TERMINAL_PROMPT_ON)
        expected_env = check.listing_env()
        patch.chdir(path=worktree)
        with fx.recording_opens() as opened, fx.recording_processes() as record:
            outcome = engine.run(
                root=worktree, arguments=apply_arguments(tag=fx.MERGING_LATER_TAG, source=framework.url)
            )
        processes = [call.argv for call in record.git_processes()]
        merges = [call.argv for call in record.git_commands(command=MERGE_FILE_COMMAND)]
        isolation = fx.isolation_failures(record=record, root=worktree, env=expected_env)
        remote = [call.argv for call in record.git_processes() if call.git and call.git.command in REMOTE_COMMANDS]
        origins = origin_uses(record=record, origin=project.origin)
        credentials = opened.with_part(name=CREDENTIALS_DIR)
    after = repository_state(project=project, worktree=worktree)
    assert unclean == "", f"the update worktree is not clean before apply: {unclean!r}"
    assert outcome.status == EXIT_SUCCESS, f"apply: {outcome.described()}"
    assert merges, f"apply started no git {MERGE_FILE_COMMAND} for the merged file (D6, UB-8): {processes}"
    assert isolation == [], f"git calls of a merging apply that are not isolated (UB-8): {isolation}"
    assert remote == [], f"a merging apply committed, pushed or reached a remote (UB-8): {remote}"
    assert origins == [], f"git calls of a merging apply that name the project's remote (UB-8): {origins}"
    assert credentials == [], f"a merging apply opened paths under credentials/ (UB-8): {credentials}"
    assert after == before, f"a merging apply changed the repository (UB-8): before {before}, after {after}"


# ====================================================================================================================
# Issue #171 task 3.2: `plan` and `apply` with `--rollback` (design D1, D5 and D6)
# ====================================================================================================================

# --- The option and what it adds (D1, D5) ---------------------------------------------------------------------------
OPTION_ROLLBACK = "--rollback"
#: The word of the line `plan --rollback` prints after the plan (AC-3.2).
WORD_HOLD = "hold"
#: That line: `hold`, a TAB and the lock's release tag.
HOLD_LINE = f"{WORD_HOLD}{PLAN_SEPARATOR}{{tag}}"
#: The lock JSON's member of the holds (D1).
FIELD_HELD_RELEASES = "held_releases"
#: The branch `apply --rollback` runs on: the hand-run form, which D2 accepts for any release.
ROLLBACK_BRANCH = HAND_RUN_BRANCH
HOLD_COMMIT = "Hold releases in the lock"
#: AC-5.2's holds around the newer release: a tag before it, the tag itself and a tag after it (none a fixture release
#: but the newer one; a hold is a tag, not a release the source must hold).
HOLDS_AROUND_NEWER: Tuple[str, ...] = (EARLIER_TAG, fx.NEWER_TAG, fx.ABSENT_TAG)
#: Of those, the holds newer than the newer release, which the lock `apply` of it writes keeps (D6, `held_after`).
HOLDS_AFTER_NEWER: Tuple[str, ...] = (fx.ABSENT_TAG,)
#: AC-5.2 with `--rollback`: holds of the newer release's lock, a tag before the older release and a tag after the
#: newer one.
HOLDS_AROUND_ROLLBACK: Tuple[str, ...] = (EARLIER_TAG, fx.ABSENT_TAG)
#: What the lock `apply --release <older> --rollback` writes holds: the lock's own tag, and of its holds the one newer
#: than the older release, in tag order (D5, D6).
HOLDS_AFTER_ROLLBACK: Tuple[str, ...] = (fx.NEWER_TAG, fx.ABSENT_TAG)


# --- The rollback projects and plans --------------------------------------------------------------------------------


def rollback_arguments(*, arguments: Sequence[str]) -> List[str]:
    """`arguments`, a `plan` or `apply` command line, with `--rollback` (D5)."""
    return [*arguments, OPTION_ROLLBACK]


def unedited_update_plan(*, locked: str, target: str) -> Dict[str, Tuple[str, ...]]:
    """The plan from an untouched dual install of `locked` with the `github` group to the release `target`, built from
    `fx.INSTALLED` by `make_plan`'s rules (§ Data flow ``plan``): `replace` a path both hold with other bytes, `add` a
    path the target alone holds, `remove` a path the lock alone holds, nothing `changed since install`."""
    old = target_files(tag=locked)
    new = target_files(tag=target)
    return {
        REPLACE: tuple(sorted(path for path in new if path in old and new[path] != old[path])),
        ADD: tuple(sorted(set(new) - set(old))),
        REMOVE: tuple(sorted(set(old) - set(new))),
        CHANGED_SINCE_INSTALL: (),
    }


def project_at(*, engine: Engine, tmp_path: Path, framework: Any, name: str, tag: str) -> Any:
    """A dual project `name` with the release `tag` installed in process with the `github` group, the install
    committed."""
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL, name=name)
    installed = engine.run(
        root=project.root, arguments=install_arguments(tag=tag, source=framework.url, groups=GITHUB_GROUP)
    )
    assert installed.status == EXIT_SUCCESS, f"install of {tag} in {name}: {installed.described()}"
    project.commit_all(message=INSTALL_COMMIT)
    return project


def hold_in_lock(*, project: Any, holds: Sequence[str]) -> None:
    """`holds` written as the `held_releases` member of `project`'s lock JSON, as a pull request writes a hold (D6),
    the checksum file untouched, and committed."""
    document, problem = lock_document(data=(project.root / LOCK_PATH).read_bytes())
    assert document is not None, problem
    document[FIELD_HELD_RELEASES] = list(holds)
    text = json.dumps(obj=document, sort_keys=True, indent=fx.JSON_INDENT) + LINE_FEED
    fx.write_bytes(path=project.root / LOCK_PATH, data=text.encode(encoding=TEXT_ENCODING))
    project.commit_all(message=HOLD_COMMIT)


def held_releases(*, after: Mapping[str, Optional[bytes]]) -> object:
    """The `held_releases` member of the lock JSON in the `snapshot` `after`, None where the lock has none; a lock JSON
    that is not a JSON object fails on an assertion."""
    document, problem = lock_document(data=after.get(LOCK_PATH))
    assert document is not None, problem
    return document.get(FIELD_HELD_RELEASES)


@dataclass(frozen=True)
class RollbackRefusalCase(RefusalCase):
    """A refusal of AC-3.4: `RefusalCase`'s command line with `--rollback`, judged by `refused_run`."""

    def arguments(self, *, source: str) -> List[str]:
        return rollback_arguments(arguments=super().arguments(source=source))


# --- AC-3.2: plan --rollback names the hold -------------------------------------------------------------------------


def test_plan_rollback_names_hold(tmp_path: Path) -> None:
    """AC-3.2, D5: with the newer release locked, `plan --release <older> --rollback`, in process and through the
    entry script, prints the plan from the newer release to the older one built from `fx.INSTALLED`, then `hold`, a
    TAB and the newer tag, and leaves the project's `snapshot` unchanged (#168 AC-4.7)."""
    forward = unedited_update_plan(locked=fx.OLDER_TAG, target=fx.NEWER_TAG)
    literal = {category: tuple(sorted(UNEDITED_PLAN[category])) for category in PLAN_CATEGORIES}
    assert forward == literal, f"the plan built from fx.INSTALLED is not the fixture's literal {literal}: {forward}"
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    arguments = rollback_arguments(arguments=plan_arguments(tag=fx.OLDER_TAG, source=framework.url))
    runs: Dict[str, Tuple[Outcome, List[str]]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = project_at(engine=engine, tmp_path=tmp_path, framework=framework, name="project", tag=fx.NEWER_TAG)
        before = fx.snapshot(root=project.root)
        for name, child in (("in process", False), ("entry script", True)):
            outcome = engine.run(root=project.root, arguments=arguments, child=child)
            runs[name] = (outcome, changed_paths(before=before, after=fx.snapshot(root=project.root)))
    expected = [
        *plan_lines(plan=unedited_update_plan(locked=fx.NEWER_TAG, target=fx.OLDER_TAG)),
        HOLD_LINE.format(tag=fx.NEWER_TAG),
    ]
    details = {name: outcome.described() for name, (outcome, _) in runs.items()}
    statuses = {name: outcome.status for name, (outcome, _) in runs.items()}
    assert statuses == dict.fromkeys(runs, EXIT_SUCCESS), f"plan --rollback (AC-3.2): {details}"
    printed = {name: outcome.lines() for name, (outcome, _) in runs.items()}
    assert printed == dict.fromkeys(runs, expected), f"plan --rollback does not print {expected}: {details}"
    changed = {name: paths for name, (_, paths) in runs.items()}
    assert changed == dict.fromkeys(runs, []), f"plan --rollback changed project paths (#168 AC-4.7): {changed}"


# --- AC-3.2: apply --rollback writes the hold -----------------------------------------------------------------------


def test_apply_rollback_writes_hold(tmp_path: Path) -> None:
    """AC-3.2, D5, UB-5: with the newer release locked, `apply --release <older> --rollback`, through the entry script
    in a clean worktree on a hand-run branch, follows the plan from the newer release to the older one and writes the
    older release's lock (#168 AC-5.2), whose `held_releases` is the newer tag alone and whose checksum file has one
    line per framework file and none for the hold."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    arguments = rollback_arguments(arguments=apply_arguments(tag=fx.OLDER_TAG, source=framework.url))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = project_at(engine=engine, tmp_path=tmp_path, framework=framework, name="project", tag=fx.NEWER_TAG)
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="rollback", branch=ROLLBACK_BRANCH)
        before = fx.snapshot(root=worktree)
        outcome = engine.run(root=worktree, arguments=arguments, child=True)
        after = fx.snapshot(root=worktree)
    target = target_files(tag=fx.OLDER_TAG)
    plan = unedited_update_plan(locked=fx.NEWER_TAG, target=fx.OLDER_TAG)
    assert outcome.status == EXIT_SUCCESS, f"apply --rollback (AC-3.2): {outcome.described()}"
    failures = apply_failures(before=before, after=after, plan=plan, target=target)
    failures.extend(update_lock_failures(after=after, tag=fx.OLDER_TAG, files=target, left_to_merge=()))
    assert failures == [], f"apply --rollback departs from the plan or from the lock apply writes (AC-3.2): {failures}"
    held = held_releases(after=after)
    assert held == [fx.NEWER_TAG], f"the lock apply --rollback wrote holds {held!r}, not [{fx.NEWER_TAG!r}] (AC-3.2)"


# --- AC-3.4: --rollback refuses a tag that is not older -------------------------------------------------------------


def test_rollback_option_refuses_a_tag_not_older(tmp_path: Path) -> None:
    """AC-3.4, UB-4: with the older release locked, `plan --rollback` and `apply --rollback` (the latter in a clean
    worktree on a hand-run branch) of the lock's own tag and of the newer tag each exit 22 with a reason and leave the
    `snapshot`, both lock files and every marker of their root as they were; `plan` of both tags without
    `--rollback` is not refused (#168 AC-4.3)."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        clean = add_worktree(project=project, tmp_path=tmp_path, name="rollback", branch=ROLLBACK_BRANCH)
        rows: Tuple[Tuple[str, Path, str, bool], ...] = (
            (VERB_PLAN, project.root, fx.OLDER_TAG, False),
            (VERB_PLAN, project.root, fx.NEWER_TAG, True),
            (VERB_APPLY, clean, fx.OLDER_TAG, True),
            (VERB_APPLY, clean, fx.NEWER_TAG, False),
        )
        cases = [
            RollbackRefusalCase(name=f"{verb} {OPTION_ROLLBACK} of {tag}", root=root, verb=verb, tag=tag, child=child)
            for verb, root, tag, child in rows
        ]
        results = {case.name: refused_run(engine=engine, case=case, source=framework.url) for case in cases}
        unrefused = {
            tag: engine.run(root=project.root, arguments=plan_arguments(tag=tag, source=framework.url))
            for tag in (fx.OLDER_TAG, fx.NEWER_TAG)
        }
    failures = {name: problems for name, problems in results.items() if problems}
    assert failures == {}, f"{OPTION_ROLLBACK} of a tag that does not order before the lock's (AC-3.4): {failures}"
    planned = {tag: outcome.described() for tag, outcome in unrefused.items() if outcome.status != EXIT_SUCCESS}
    assert planned == {}, f"plan without {OPTION_ROLLBACK} refused a tag not before the lock's (UB-4): {planned}"


# --- AC-5.2: apply keeps the holds newer than its release -----------------------------------------------------------


def test_apply_keeps_newer_holds_only(tmp_path: Path) -> None:
    """AC-5.2, D6: over a lock of the older release holding a tag before the newer release, the newer tag itself and a
    tag after it, its checksum file untouched (so `verify --offline` exits 0), `apply` of the newer release without
    `--rollback` writes the lock #168 AC-5.2 records, holding the tag after the newer release alone."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        hold_in_lock(project=project, holds=HOLDS_AROUND_NEWER)
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="update", branch=UPDATE_BRANCH)
        verified = engine.run(root=worktree, arguments=verify_arguments(offline=True))
        outcome = engine.run(root=worktree, arguments=apply_arguments(tag=fx.NEWER_TAG, source=framework.url))
        after = fx.snapshot(root=worktree)
    target = target_files(tag=fx.NEWER_TAG)
    assert verified.status == EXIT_SUCCESS, f"verify --offline over the holds: {verified.described()}"
    assert outcome.status == EXIT_SUCCESS, f"apply of {fx.NEWER_TAG} over the holds: {outcome.described()}"
    failures = update_lock_failures(after=after, tag=fx.NEWER_TAG, files=target, left_to_merge=())
    assert failures == [], f"the lock apply wrote departs from #168 AC-5.2: {failures}"
    held = held_releases(after=after)
    expected = list(HOLDS_AFTER_NEWER)
    assert held == expected, f"the lock apply of {fx.NEWER_TAG} wrote holds {held!r}, not {expected!r} (AC-5.2)"


# --- AC-5.2 with --rollback: apply keeps the newer holds and holds the lock's own tag -------------------------------


def test_apply_rollback_keeps_newer_holds(tmp_path: Path) -> None:
    """AC-5.2, AC-3.2, D5, D6: over a lock of the newer release holding a tag before the older release and a tag after
    the newer one, its checksum file untouched (so `verify --offline` exits 0), `apply --release <older> --rollback`
    in a clean worktree on a hand-run branch writes the lock #168 AC-5.2 records, holding the newer tag and the tag
    after it in tag order, and not the tag before the older release."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    arguments = rollback_arguments(arguments=apply_arguments(tag=fx.OLDER_TAG, source=framework.url))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = project_at(engine=engine, tmp_path=tmp_path, framework=framework, name="project", tag=fx.NEWER_TAG)
        hold_in_lock(project=project, holds=HOLDS_AROUND_ROLLBACK)
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="rollback", branch=ROLLBACK_BRANCH)
        verified = engine.run(root=worktree, arguments=verify_arguments(offline=True))
        outcome = engine.run(root=worktree, arguments=arguments)
        after = fx.snapshot(root=worktree)
    target = target_files(tag=fx.OLDER_TAG)
    assert verified.status == EXIT_SUCCESS, f"verify --offline over the holds: {verified.described()}"
    assert outcome.status == EXIT_SUCCESS, f"apply --rollback over the holds (AC-5.2): {outcome.described()}"
    failures = update_lock_failures(after=after, tag=fx.OLDER_TAG, files=target, left_to_merge=())
    assert failures == [], f"the lock apply --rollback wrote departs from #168 AC-5.2: {failures}"
    held = held_releases(after=after)
    expected = list(HOLDS_AFTER_ROLLBACK)
    assert held == expected, f"the lock apply --rollback wrote holds {held!r}, not {expected!r} (AC-5.2, AC-3.2)"


# ====================================================================================================================
# Issue #171 task 4.1: the rollback verb (design D4; AC-3.1, AC-3.3, UB-3)
# ====================================================================================================================

# --- The verb, what it prints and what it commits (D4) --------------------------------------------------------------
NAME_ROLLBACK_COMMAND = "RollbackCommand"
VERB_ROLLBACK = "rollback"
OPTION_MERGE = "--merge"
#: What `rollback` prints once it has committed (AC-3.1): the merge's tag, the branch and the new commit in full.
ROLLED_BACK_LINE = "rolled back {tag} on {branch} at {commit}"
#: The rollback commit's message (D4 "The message"): its subject, and the two sentences its body holds.
ROLLBACK_SUBJECT = "Roll back framework release {tag}"
ROLLBACK_REVERTS = "This reverts commit {merge}, reversing changes made to {parent}."
ROLLBACK_HOLDS = "The lock holds {tag}."
#: The git subcommands that push or reach a remote; the verb's own `commit` is not one of them (AC-3.1).
PUSH_OR_REMOTE_COMMANDS: FrozenSet[str] = frozenset({"push", "fetch", "pull", "remote", "ls-remote"})
#: The command that discards an unfinished revert, `head` the `HEAD` before the verb, written in full (D4).
RESTORE_COMMAND = "git reset --hard --quiet {head} --"

# --- The fixture's own git calls of the rollback rows ---------------------------------------------------------------
HEAD_REVISION = "HEAD"
CONFIG_COMMAND = "config"
HOOKS_PATH_KEY = "core.hooksPath"
CONFIG_SEPARATOR = "="
MERGE_NO_FF: Tuple[str, ...] = ("merge", "--no-ff", "--quiet", "-m")
WORKTREE_REMOVE: Tuple[str, ...] = ("worktree", "remove")
BRANCH_DELETE: Tuple[str, ...] = ("branch", "-D")
#: `git revert -m 1` of a merge, left uncommitted: the tree AC-3.1 compares with, and the conflict AC-3.3 provokes.
REVERT_NO_COMMIT: Tuple[str, ...] = ("revert", "--no-commit", "-m", "1")
#: A revert of a merge committed by hand, as an operator who does not run the verb makes one.
REVERT_BY_HAND: Tuple[str, ...] = ("revert", "--no-edit", "-m", "1")
WRITE_TREE: Tuple[str, ...] = ("write-tree",)
UNMERGED_PATHS: Tuple[str, ...] = ("diff", "--name-only", "--diff-filter=U", "-z")
LS_TREE_ALL: Tuple[str, ...] = ("ls-tree", "-r", "-z", "--full-tree")
CAT_FILE_BLOB: Tuple[str, ...] = ("cat-file", "blob")
PARENTS_OF: Tuple[str, ...] = ("rev-list", "--parents", "--max-count=1")
SUBJECT_OF: Tuple[str, ...] = ("log", "--max-count=1", "--format=%s")
BODY_OF: Tuple[str, ...] = ("log", "--max-count=1", "--format=%b")
REVERT_HEAD_PATH: Tuple[str, ...] = ("rev-parse", "--git-path", "REVERT_HEAD")
EVERY_TAG: Tuple[str, ...] = ("for-each-ref", "--format=%(refname) %(objectname)", "refs/tags")
LIGHTWEIGHT_TAG: Tuple[str, ...] = ("tag",)
PROBE_COMMIT: Tuple[str, ...] = ("commit", "--quiet", "--allow-empty", "-m", "A commit the refusing hook refuses")
OBJECT_SEPARATOR = ":"
RECORD_END = "\x00"
TREE_SEPARATOR = "\t"
BRANCH_REF = "refs/heads/{branch}"
UPDATE_COMMIT = "Update the framework to {tag}"
MERGE_COMMIT = "Merge {branch}"
ELSEWHERE_COMMIT = "Merge the update on no branch"
PROJECT_TAG_MESSAGE = "the project's own tag of {tag}"
#: A fourth hand-run branch, which D2 accepts for any release, for the fourth worktree of the failure row.
FOURTH_HAND_RUN_BRANCH = f"{BRANCH_PREFIX}20261227-4"

# --- The first parent's own holds (AC-3.1, D4 step 8) ---------------------------------------------------------------
#: A hold between the older and the newer release (the `.N` form): newer than the update merge's first parent's
#: release, so a rollback keeps it, and not newer than the newer release, so the update's `apply` leaves it out of the
#: merge's lock (AC-5.2) and `HEAD`'s lock does not hold it.
HOLD_BETWEEN = "v2000.01.02.1"
#: The holds of the older release's lock on `main` before the update: a tag before it, which no rollback keeps, and
#: `HOLD_BETWEEN`.
FIRST_PARENT_HOLDS: Tuple[str, ...] = (EARLIER_TAG, HOLD_BETWEEN)
#: What the rollback of that update merge holds, in tag order: the first parent's hold newer than its release and the
#: merge's tag.
FIRST_PARENT_ROLLBACK_HOLDS: Tuple[str, ...] = (HOLD_BETWEEN, fx.NEWER_TAG)

# --- The project changes the refusals and the conflict need (AC-3.3) ------------------------------------------------
#: A branch that adds a project file and leaves the lock as it is: merged into `main`, a merge that is no update merge.
NOTES_BRANCH = "project-notes"
NOTES_PATH = "docs/notes.md"
NOTES_BYTES = b"# The project's notes\n"
NOTES_COMMIT = "Add the project's notes"
#: What a commit after the update merge writes over the newer release's `tool.py`, so that reverting the merge
#: conflicts there.
TOOL_AFTER_UPDATE = b"TOOL = 'edited after the update'\n"
EDIT_AFTER_UPDATE = f"Edit {fx.TOOL_TARGET} after the update"
#: A `--merge` value of lower-case hexadecimal digits that names no object.
NO_SUCH_COMMIT = "0" * 40

# --- The merges that hold no lock or record no release, and a HEAD that names no commit (AC-3.3, D4 steps 4, 5) -----
#: A branch off the project's first commit that adds a project file: merged into `main` before the install, a merge
#: whose tree holds no lock.
LOCKLESS_BRANCH = "project-readme"
LOCKLESS_PATH = "docs/readme.md"
LOCKLESS_BYTES = b"# The project's readme\n"
LOCKLESS_COMMIT = "Add the project's readme"
#: The branch the older release is installed on and merged into `main` from: a merge whose first parent holds no lock.
INSTALL_BRANCH = "install-the-framework"
#: The branch whose one commit records `NO_CALENDAR_DATE` as the lock's release tag, merged into `main`.
NO_RELEASE_BRANCH = "lock-without-a-release"
#: The branch a worktree is put on with `checkout --orphan`, so that its `HEAD` names no commit.
UNBORN_BRANCH = "no-commit-yet"
#: The ref `HEAD` names, read where `HEAD` names no commit (git-scm.com git-symbolic-ref).
SYMBOLIC_HEAD: Tuple[str, ...] = ("symbolic-ref", "HEAD")

# --- The refusals before the revert and their own reasons (Correctness Properties AC-3.3) ---------------------------
REFUSED_NOT_HEX = "not lower-case hexadecimal"
REFUSED_NO_LOCK = "no lock"
REFUSED_NO_COMMIT = "no such commit"
REFUSED_NOT_MERGE = "not a merge"
REFUSED_NOT_CONTAINED = "not contained in HEAD"
REFUSED_NOT_UPDATE = "not an update merge"
REFUSED_OTHER_RELEASE = "a release other than the lock's"
REFUSED_BRANCH = "the branch"
REFUSED_NOT_CLEAN = "the status entries"
#: The refusals Correctness Properties AC-3.3 lists, each with a reason of its own; `no such commit` is not one of them.
OWN_REASONS: FrozenSet[str] = frozenset(
    {
        REFUSED_NOT_HEX,
        REFUSED_NO_LOCK,
        REFUSED_NOT_MERGE,
        REFUSED_NOT_CONTAINED,
        REFUSED_NOT_UPDATE,
        REFUSED_OTHER_RELEASE,
        REFUSED_BRANCH,
        REFUSED_NOT_CLEAN,
    }
)
REFUSED_MERGE_NO_LOCK = "a merge that holds no lock"
REFUSED_PARENT_NO_LOCK = "a merge whose first parent holds no lock"
REFUSED_MERGE_NO_RELEASE = "a merge whose lock records no release tag"
REFUSED_NO_HEAD = "a HEAD that names no commit"
#: The refusals of `test_rollback_refuses_merges_without_lock_or_release`, each with a reason of its own: no lock at
#: the merge or at its first parent, no release tag, no `HEAD`, and its one merge that is no update merge for its tag.
UNREADABLE_MERGE_REASONS: FrozenSet[str] = frozenset(
    {REFUSED_MERGE_NO_LOCK, REFUSED_PARENT_NO_LOCK, REFUSED_MERGE_NO_RELEASE, REFUSED_NO_HEAD, REFUSED_NOT_UPDATE}
)
#: What a reason's wording is read without: a commit as given or in full, and a release tag.
COMMIT_TEXT_RE = re.compile(pattern=r"\b[0-9a-fA-F]{7,}\b")
RELEASE_TAG_TEXT_RE = re.compile(pattern=r"v[0-9]{4}\.[0-9]{2}\.[0-9]{2}(?:\.[0-9]+)?")
COMMIT_PLACEHOLDER = "<commit>"
TAG_PLACEHOLDER = "<tag>"

# --- The failures after the revert began (Correctness Properties AC-3.3) --------------------------------------------
FAILING_ADD = "a failing git add"
OUTLASTING_COMMIT = "a commit that outlasts its bound"
FAILING_RESTORE = "a failing git add and a failing restore"
REFUSING_HOOK_CASE = "a refusing pre-commit hook"
GIT_ADD = "add"
GIT_RESET = "reset"
GIT_COMMIT = "commit"
#: The exit status and the standard error the stand-in gives a git call it fails.
INJECTED_GIT_STATUS = 128
INJECTED_GIT_FAILURE = "fatal: git {command} fails here: a failure the test injects (AC-3.3)"
KWARG_STDERR = "stderr"
KWARG_TIMEOUT = "timeout"
ATTRIBUTE_WRITE = "write"
REFUSING_HOOKS_DIR_NAME = "refusing-hooks"
PRE_COMMIT_HOOK = "pre-commit"
HOOK_REFUSAL = "the test's pre-commit hook refuses this commit (AC-3.3)"
REFUSING_HOOK = f'#!/bin/sh\necho "{HOOK_REFUSAL}" >&2\nexit 1\n'.encode(encoding=TEXT_ENCODING)
HOOK_MODE = 0o755
#: The member of `repository_state` a restore rewrites, and the one `restored_state` adds.
INDEX_FILE_MEMBER = "the index file"
REVERT_HEAD_MEMBER = "REVERT_HEAD exists"


# --- Running the verb and reading its commit ------------------------------------------------------------------------


def rollback_verb(*, merge: str) -> List[str]:
    """`rollback --merge <merge>` (D4)."""
    return [VERB_ROLLBACK, OPTION_MERGE, merge]


def assert_rollback_verb(*, engine: Engine) -> None:
    """`commands.RollbackCommand` defined (design § Components): until task 4.3 builds the verb, each rollback row
    fails on this assertion, which it makes once its fixtures are built."""
    engine.module(name=COMMANDS_MODULE, names=(NAME_ROLLBACK_COMMAND,))


def configure_project_git(*, project: Any) -> None:
    """Each value `fx.GitFixture.identity` names written into `project`'s own config with `git config` (design
    § Testing Strategy): the engine's revert, reset and commit then run with the fixture's committer, no signing, no
    newline conversion and the fixture's empty hooks directory, whatever this host's settings are."""
    options = project.identity()
    for flag, option in zip(options[::2], options[1::2]):  # zip takes its iterables positionally
        assert flag == fx.COMMAND_FLAG, f"fx.GitFixture.identity gives {flag!r} where a -c belongs: {options}"
        name, _, value = option.partition(CONFIG_SEPARATOR)  # str.partition takes its separator positionally
        use_setting(project=project, name=name, value=value)


def use_setting(*, project: Any, name: str, value: str) -> None:
    """`git config <name> <value>` in `project`'s own config, which its linked worktrees share."""
    project.git(args=[CONFIG_COMMAND, name, value])


def head_of(*, project: Any, root: Path) -> str:
    """The commit `HEAD` names in the worktree `root`."""
    return project.git(args=REV_PARSE_HEAD, cwd=root).strip()


def parents_of(*, project: Any, revision: str) -> List[str]:
    """The parents of the commit `revision` names, in order."""
    return project.git(args=[*PARENTS_OF, revision]).split()[1:]


def merge_update(*, engine: Engine, project: Any, tmp_path: Path, framework: Any, tag: str) -> str:
    """The update merge of `tag` into `project`'s `main`: `apply --release <tag>` in a new worktree on
    `framework-update-<tag>`, committed and merged into `main` with `--no-ff` (its first parent `main`'s tip before it,
    its second the update), then that worktree and its branch removed. Returns the merge's commit."""
    branch = f"{BRANCH_PREFIX}{tag}"
    name = f"{project.root.name}-update-{tag}"
    worktree = add_worktree(project=project, tmp_path=tmp_path, name=name, branch=branch)
    applied = engine.run(root=worktree, arguments=apply_arguments(tag=tag, source=framework.url))
    assert applied.status == EXIT_SUCCESS, f"apply of {tag} for the update merge: {applied.described()}"
    project.git(args=fx.ADD_ALL, cwd=worktree)
    project.git(args=[*fx.COMMIT, UPDATE_COMMIT.format(tag=tag)], cwd=worktree)
    project.git(args=[*MERGE_NO_FF, MERGE_COMMIT.format(branch=branch), branch])
    project.git(args=[*WORKTREE_REMOVE, worktree.as_posix()])
    project.git(args=[*BRANCH_DELETE, branch])
    return project.commit_of(revision=HEAD_REVISION)


def merge_elsewhere(*, project: Any, tmp_path: Path, base: str, other: str) -> str:
    """A merge of the commit `other` into the commit `base` with `--no-ff`, made in a worktree of its own detached at
    `base`, so that no branch holds it. Returns the merge's commit."""
    path = tmp_path / "elsewhere"
    project.git(args=[*WORKTREE_ADD, DETACH_FLAG, path.as_posix(), base])
    project.git(args=[*MERGE_NO_FF, ELSEWHERE_COMMIT, other], cwd=path)
    return head_of(project=project, root=path)


def merge_side_file(*, project: Any, tmp_path: Path, branch: str, path: str, data: bytes, message: str) -> str:
    """A merge into `main`, with `--no-ff`, of the new branch `branch`, whose one commit, made in a worktree of its
    own off `main`'s tip, writes `data` at `path` with `message`. Returns the merge's commit."""
    worktree = add_worktree(project=project, tmp_path=tmp_path, name=branch, branch=branch)
    fx.write_bytes(path=worktree / path, data=data)
    project.git(args=fx.ADD_ALL, cwd=worktree)
    project.git(args=[*fx.COMMIT, message], cwd=worktree)
    project.git(args=[*MERGE_NO_FF, MERGE_COMMIT.format(branch=branch), branch])
    return project.commit_of(revision=HEAD_REVISION)


def merge_project_change(*, project: Any, tmp_path: Path) -> str:
    """A merge into `main`, with `--no-ff`, of a branch that adds a project file and leaves the lock as it is: a merge
    that is no update merge. Returns the merge's commit."""
    return merge_side_file(
        project=project, tmp_path=tmp_path, branch=NOTES_BRANCH, path=NOTES_PATH, data=NOTES_BYTES, message=NOTES_COMMIT
    )


def merge_install(*, engine: Engine, project: Any, tmp_path: Path, framework: Any) -> str:
    """The older release installed in process with the `github` group in a worktree on `INSTALL_BRANCH` off `main`'s
    tip, committed and merged into `main` with `--no-ff`: a merge whose lock records the older release and whose first
    parent is `main`'s tip before it. Returns the merge's commit."""
    worktree = add_worktree(project=project, tmp_path=tmp_path, name=INSTALL_BRANCH, branch=INSTALL_BRANCH)
    installed = engine.run(
        root=worktree, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
    )
    assert installed.status == EXIT_SUCCESS, f"install on {INSTALL_BRANCH}: {installed.described()}"
    project.git(args=fx.ADD_ALL, cwd=worktree)
    project.git(args=[*fx.COMMIT, INSTALL_COMMIT], cwd=worktree)
    project.git(args=[*MERGE_NO_FF, MERGE_COMMIT.format(branch=INSTALL_BRANCH), INSTALL_BRANCH])
    return project.commit_of(revision=HEAD_REVISION)


def lock_recording(*, data: bytes, tag: str) -> bytes:
    """The lock JSON `data` with `tag` as its `release_tag`, written as `hold_in_lock` writes a lock."""
    document, problem = lock_document(data=data)
    assert document is not None, problem
    document[FIELD_RELEASE_TAG] = tag
    text = json.dumps(obj=document, sort_keys=True, indent=fx.JSON_INDENT) + LINE_FEED
    return text.encode(encoding=TEXT_ENCODING)


def merge_no_release(*, project: Any, tmp_path: Path) -> str:
    """A merge into `main`, with `--no-ff`, of `NO_RELEASE_BRANCH`, whose one commit records `NO_CALENDAR_DATE` as the
    lock's release tag, a text the check's guarded reading refuses; then a commit on `main` that writes the lock back,
    so the working tree's lock is the install's again. Returns the merge's commit."""
    installed = (project.root / LOCK_PATH).read_bytes()
    merge = merge_side_file(
        project=project,
        tmp_path=tmp_path,
        branch=NO_RELEASE_BRANCH,
        path=LOCK_PATH,
        data=lock_recording(data=installed, tag=NO_CALENDAR_DATE),
        message=NO_RELEASE_TAG_COMMIT,
    )
    fx.write_bytes(path=project.root / LOCK_PATH, data=installed)
    project.commit_all(message=RESTORE_LOCK_COMMIT)
    return merge


def unborn_worktree(*, project: Any, tmp_path: Path) -> Path:
    """A worktree of `project` on `UNBORN_BRANCH`, a branch with no commit (`checkout --orphan` over a worktree
    detached at `main`'s tip, whose index and files it keeps): its `HEAD` names no commit, and its lock files are
    there."""
    worktree = add_worktree(project=project, tmp_path=tmp_path, name=UNBORN_BRANCH, branch=None)
    project.git(args=[*ORPHAN_CHECKOUT, UNBORN_BRANCH], cwd=worktree)
    probe = fx.run_bounded(argv=[fx.GIT_PROGRAM, *fx.REV_PARSE_VERIFY, HEAD_REVISION], cwd=worktree)
    assert probe.returncode != fx.GIT_SUCCESS, f"HEAD names a commit in {worktree}: {fx.outcome(completed=probe)}"
    return worktree


def unborn_state(*, project: Any, worktree: Path) -> Dict[str, str]:
    """`repository_state` of the worktree `worktree`, whose `HEAD` names no commit, so `rev-parse HEAD` has none to
    give: the ref `HEAD` names (`symbolic-ref HEAD`), the main checkout's HEAD, every ref, the staged entries and the
    index file's digest."""
    return {
        "the ref HEAD names": project.git(args=SYMBOLIC_HEAD, cwd=worktree),
        "the main checkout's HEAD": project.git(args=REV_PARSE_HEAD),
        "every ref": project.git(args=EVERY_REF, cwd=worktree),
        "the staged entries": project.git(args=STAGED_ENTRIES, cwd=worktree),
        "the index file": index_digest(project=project, worktree=worktree),
    }


def revert_tree(*, project: Any, tmp_path: Path, merge: str) -> str:
    """The tree that the fixture's own `git revert --no-commit -m 1 <merge>` gives on `main`'s tip, in a worktree of
    its own detached there (Correctness Properties AC-3.1)."""
    scratch = add_worktree(project=project, tmp_path=tmp_path, name="revert-by-git", branch=None)
    project.git(args=[*REVERT_NO_COMMIT, merge], cwd=scratch)
    return project.git(args=WRITE_TREE, cwd=scratch).strip()


def tree_entries(*, project: Any, revision: str) -> Dict[str, str]:
    """Each path of the tree `revision` names, but the two lock files, mapped to its `<mode> <type> <object>`."""
    entries: Dict[str, str] = {}
    for record in project.git(args=[*LS_TREE_ALL, revision]).split(sep=RECORD_END):
        meta, _, path = record.partition(TREE_SEPARATOR)  # str.partition takes its separator positionally
        if record and path not in LOCK_FILES:
            entries[path] = meta
    return entries


def committed_lock(*, project: Any, revision: str, path: str) -> str:
    """The lock file `path` of the commit `revision` names, as committed."""
    return project.git(args=[*CAT_FILE_BLOB, f"{revision}{OBJECT_SEPARATOR}{path}"])


def rollback_lock_failures(*, project: Any, commit: str, parent: str, holds: Sequence[str]) -> List[str]:
    """Each way the lock files of `commit` are not those of `parent` holding `holds` (AC-3.1, D4 step 8): the checksum
    file as `parent`'s byte for byte, and the lock JSON as `parent`'s with `held_releases` the tags of `holds`, in
    their order."""
    failures: List[str] = []
    checksums = committed_lock(project=project, revision=commit, path=CHECKSUM_PATH)
    expected_checksums = committed_lock(project=project, revision=parent, path=CHECKSUM_PATH)
    if checksums != expected_checksums:
        failures.append(f"{CHECKSUM_PATH} of {commit} is {checksums!r}, not {parent}'s {expected_checksums!r}")
    parent_lock = committed_lock(project=project, revision=parent, path=LOCK_PATH)
    expected, problem = lock_document(data=parent_lock.encode(encoding=TEXT_ENCODING))
    assert expected is not None, f"the lock of {parent}: {problem}"
    expected[FIELD_HELD_RELEASES] = list(holds)
    written = committed_lock(project=project, revision=commit, path=LOCK_PATH)
    document, problem = lock_document(data=written.encode(encoding=TEXT_ENCODING))
    if document != expected:
        failures.append(f"{LOCK_PATH} of {commit} is {document!r}{problem}, not {parent}'s with the holds {expected!r}")
    return failures


def message_failures(*, project: Any, commit: str, merge: str, parent: str, tag: str) -> List[str]:
    """Each way the message of `commit` departs from D4 "The message": its subject, and the two sentences of its
    body."""
    subject = project.git(args=[*SUBJECT_OF, commit]).strip()
    expected = ROLLBACK_SUBJECT.format(tag=tag)
    failures = [] if subject == expected else [f"the subject is {subject!r}, not {expected!r}"]
    body = project.git(args=[*BODY_OF, commit])
    sentences = (ROLLBACK_REVERTS.format(merge=merge, parent=parent), ROLLBACK_HOLDS.format(tag=tag))
    failures.extend(f"the body {body!r} does not hold {sentence!r}" for sentence in sentences if sentence not in body)
    return failures


def rollback_failures(
    *,
    project: Any,
    outcome: Outcome,
    commit: str,
    head: str,
    branch: str,
    merge: str,
    tag: str,
    holds: Sequence[str],
    tree: Mapping[str, str],
) -> List[str]:
    """Each way the `rollback --merge <merge>` that `outcome` reports, run on `branch` at `head`, departs from AC-3.1
    for the commit `commit` it made: an exit other than 0; a printed line other than `rolled back <tag> on <branch>
    at <commit>`; a parent other than `head` alone; a tree other than `tree` but for the lock files; the lock files of
    the merge's first parent holding other tags than `holds`; and D4's message."""
    if outcome.status != EXIT_SUCCESS:
        return [f"rollback --merge {merge} (AC-3.1): {outcome.described()}"]
    failures: List[str] = []
    line = ROLLED_BACK_LINE.format(tag=tag, branch=branch, commit=commit)
    if outcome.lines() != [line]:
        failures.append(f"rollback printed {outcome.lines()}, not [{line!r}]")
    parents = parents_of(project=project, revision=commit)
    if parents != [head]:
        failures.append(f"the commit {commit} has the parents {parents}, not the one commit {head}")
    entries = tree_entries(project=project, revision=commit)
    differing = sorted(path for path in {*entries, *tree} if entries.get(path) != tree.get(path))
    if differing:
        failures.append(f"the commit's tree departs from the revert's at {differing}, not only at the lock files")
    parent = parents_of(project=project, revision=merge)[0]
    failures.extend(rollback_lock_failures(project=project, commit=commit, parent=parent, holds=holds))
    failures.extend(message_failures(project=project, commit=commit, merge=merge, parent=parent, tag=tag))
    return failures


def worktree_failures(*, project: Any, root: Path, branch: str) -> List[str]:
    """Each way the worktree `root` is not on `branch` with a clean tree once the verb has committed."""
    failures: List[str] = []
    named = project.git(args=HEAD_REF_NAME, cwd=root).strip()
    if named != BRANCH_REF.format(branch=branch):
        failures.append(f"HEAD names {named!r}, not the branch {branch}")
    status = project.git(args=ENGINE_STATUS, cwd=root)
    if status:
        failures.append(f"the tree is not clean after the commit: {status!r}")
    return failures


# --- The refusals before the revert ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class RollbackRefusal:
    """One refusal of AC-3.3 before the revert: the reason it is refused for, the project and the root it runs from,
    the `--merge` value, the texts its reasons name, whether it starts no git process (D4 steps 1 and 2), and whether
    the entry script runs it."""

    reason: str
    project: Any
    root: Path
    merge: str
    named: Tuple[str, ...]
    git_free: bool = False
    child: bool = False

    def label(self) -> str:
        return f"{self.reason}: --merge {self.merge} in {self.root.name}"

    def state(self) -> Dict[str, str]:
        """What the refusal keeps of the repository: `repository_state` of its root."""
        return repository_state(project=self.project, worktree=self.root)


@dataclass(frozen=True)
class UnbornHeadRefusal(RollbackRefusal):
    """A refusal of AC-3.3 run from a worktree whose `HEAD` names no commit (`unborn_worktree`), whose state is
    `unborn_state`, since `repository_state` reads `rev-parse HEAD`."""

    def state(self) -> Dict[str, str]:
        return unborn_state(project=self.project, worktree=self.root)


def refused_rollback(*, engine: Engine, case: RollbackRefusal) -> Tuple[Outcome, List[str]]:
    """`case` run once: its outcome, and each way it departs from AC-3.3: an exit other than 22, no reason line, a
    reason that does not name what it refuses, a change to the root's `snapshot` or to the case's `state`, and a git
    process where the case starts none."""
    before = fx.snapshot(root=case.root)
    state = case.state()
    with fx.recording_processes() as record:
        outcome = engine.run(root=case.root, arguments=rollback_verb(merge=case.merge), child=case.child)
    started = [call.argv for call in record.git_processes()]
    changed = changed_paths(before=before, after=fx.snapshot(root=case.root))
    problems = refusal_problems(outcome=outcome, changed=changed)
    unnamed = [text for text in case.named if not names_text(outcome=outcome, text=text)]
    if unnamed:
        problems.append(f"its reasons do not name {unnamed}")
    after = case.state()
    if after != state:
        problems.append(f"the repository changed: before {state}, after {after}")
    if case.git_free and started:
        problems.append(f"it started git before the checks that start none (D4 steps 1 and 2): {started}")
    return outcome, ([*problems, outcome.described()] if problems else [])


def reason_shape(*, outcome: Outcome) -> str:
    """`outcome`'s reasons on one line, each release tag and each run of seven or more hexadecimal digits (a commit, as
    given or in full) replaced by a placeholder: the wording that is the refusal's own."""
    text = " ".join(reason_lines(outcome=outcome))
    text = RELEASE_TAG_TEXT_RE.sub(repl=TAG_PLACEHOLDER, string=text)
    return COMMIT_TEXT_RE.sub(repl=COMMIT_PLACEHOLDER, string=text)


def shared_reasons(
    *, outcomes: Sequence[Tuple[str, Outcome]], own: FrozenSet[str] = OWN_REASONS
) -> Dict[str, List[str]]:
    """Each reason shape that refusals for different reasons of `own` (`OWN_REASONS` unless given) share, mapped to
    those reasons."""
    by_shape: Dict[str, Set[str]] = {}
    for reason, outcome in outcomes:
        if reason in own:
            by_shape.setdefault(reason_shape(outcome=outcome), set()).add(reason)  # both take their values positionally
    return {shape: sorted(reasons) for shape, reasons in by_shape.items() if len(reasons) > 1}


# --- The failures after the revert began ----------------------------------------------------------------------------


def restored_state(*, project: Any, worktree: Path) -> Dict[str, str]:
    """What the restore keeps (Correctness Properties AC-3.3): every member of `repository_state` but the index file,
    which the reset rewrites, and whether the worktree's `REVERT_HEAD` exists, which a reset deletes."""
    state = repository_state(project=project, worktree=worktree)
    del state[INDEX_FILE_MEMBER]
    named = Path(project.git(args=REVERT_HEAD_PATH, cwd=worktree).strip())
    revert_head = named if named.is_absolute() else worktree / named
    state[REVERT_HEAD_MEMBER] = str(revert_head.exists())
    return state


class FailingGit:
    """A stand-in for `subprocess.run` (Correctness Properties AC-3.3), as `FailingWrites` stands in for one write: a
    git call whose `fx.git_call_of` command is one of `failing` is not run and exits `INJECTED_GIT_STATUS`, with
    `INJECTED_GIT_FAILURE` on its standard error; one whose command is one of `outlasting` runs for real and then
    raises `subprocess.TimeoutExpired`, so what it did stays done; every other call goes to `fx.REAL_RUN`. `stood_in`
    lists the commands it failed or outlasted, in order."""

    def __init__(self, *, failing: FrozenSet[str] = frozenset(), outlasting: FrozenSet[str] = frozenset()) -> None:
        self.failing = failing
        self.outlasting = outlasting
        self.stood_in: List[str] = []

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        argv = fx.argv_of(args=args, kwargs=kwargs)
        call = fx.git_call_of(argv=argv)
        command = call.command if call is not None else ""
        if command in self.failing:
            self.stood_in.append(command)
            return self.failed(argv=argv, command=command, kwargs=kwargs)
        completed = fx.REAL_RUN(*args, **kwargs)
        if command in self.outlasting:
            self.stood_in.append(command)
            raise subprocess.TimeoutExpired(cmd=argv, timeout=kwargs.get(KWARG_TIMEOUT, 0))
        return completed

    @staticmethod
    def failed(*, argv: List[str], command: str, kwargs: Mapping[str, Any]) -> subprocess.CompletedProcess[bytes]:
        """The failed call's result, its message written to the standard error file the call was given, if any."""
        message = INJECTED_GIT_FAILURE.format(command=command).encode(encoding=TEXT_ENCODING)
        target: Any = kwargs.get(KWARG_STDERR)
        if hasattr(target, ATTRIBUTE_WRITE):
            target.write(message)  # a file object's write takes its data positionally
        return subprocess.CompletedProcess(args=argv, returncode=INJECTED_GIT_STATUS, stdout=b"", stderr=message)


@dataclass(frozen=True)
class FailedRollback:
    """One `rollback` that fails after its revert began: its outcome, the commands the stand-in stood in for, and the
    worktree's `snapshot` and `restored_state` before and after."""

    outcome: Outcome
    stood_in: Tuple[str, ...]
    before: Mapping[str, Optional[bytes]]
    after: Mapping[str, Optional[bytes]]
    state_before: Mapping[str, str]
    state_after: Mapping[str, str]

    def restore_problems(self) -> List[str]:
        """Each way the restore did not leave the worktree as it was (AC-3.3)."""
        problems: List[str] = []
        changed = changed_paths(before=self.before, after=self.after)
        if changed:
            problems.append(f"the restore left {changed} changed")
        if self.state_after != self.state_before:
            problems.append(f"the repository changed: before {self.state_before}, after {self.state_after}")
        return problems


def failed_rollback(
    *, engine: Engine, project: Any, root: Path, merge: str, seam: Optional[FailingGit]
) -> FailedRollback:
    """`rollback --merge <merge>` in process from the worktree `root`, with `subprocess.run` replaced by `seam` for
    the run when it is given."""
    before = fx.snapshot(root=root)
    state = restored_state(project=project, worktree=root)
    with pytest.MonkeyPatch.context() as patch:
        if seam is not None:
            patch.setattr(target=subprocess, name=fx.ATTRIBUTE_RUN, value=seam)
        outcome = engine.run(root=root, arguments=rollback_verb(merge=merge))
    return FailedRollback(
        outcome=outcome,
        stood_in=tuple(seam.stood_in) if seam is not None else (),
        before=before,
        after=fx.snapshot(root=root),
        state_before=state,
        state_after=restored_state(project=project, worktree=root),
    )


# --- UB-3: the tags -------------------------------------------------------------------------------------------------


def tag_refs(*, project: Any, cache: Path) -> Dict[str, str]:
    """Every ref under `refs/tags` of `project` and of its bare cache `cache`, each with the object it names."""
    return {
        "the project's tags": project.git(args=EVERY_TAG),
        "the cache's tags": project.git(args=[GIT_DIR_FLAG.format(path=cache.as_posix()), *EVERY_TAG]),
    }


# --- AC-3.1: the revert and the hold in one commit ------------------------------------------------------------------


def test_rollback_commits_revert_and_hold(tmp_path: Path) -> None:
    """AC-3.1, D4: in a clean worktree on a hand-run branch at an update merge from the older release to the newer one,
    `rollback --merge <merge>` exits 0 and makes one commit on the branch, its parent the old `HEAD`, its tree the
    fixture's own `git revert --no-commit -m 1` of the merge but for the lock files, and its lock files the merge's
    first parent's holding the newer tag; its message is D4's, the line names the tag, the branch and the commit, the
    tree is clean, and every git call is isolated, none pushes or reaches a remote and none names `origin`."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        configure_project_git(project=project)
        merge = merge_update(engine=engine, project=project, tmp_path=tmp_path, framework=framework, tag=fx.NEWER_TAG)
        reverted = tree_entries(project=project, revision=revert_tree(project=project, tmp_path=tmp_path, merge=merge))
        merged = tree_entries(project=project, revision=merge)
        assert reverted != merged, "the fixture's revert of the update merge changes no file but the lock files"
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="rollback", branch=ROLLBACK_BRANCH)
        head = head_of(project=project, root=worktree)
        assert head == merge, f"the rollback worktree is at {head}, not at the update merge {merge}"
        assert_rollback_verb(engine=engine)
        expected_env = check.listing_env()
        with fx.recording_processes() as record:
            outcome = engine.run(root=worktree, arguments=rollback_verb(merge=merge))
        processes = [call.argv for call in record.git_processes()]
        isolation = fx.isolation_failures(record=record, root=worktree, env=expected_env)
        remote = [
            call.argv
            for call in record.git_processes()
            if call.git is not None and call.git.command in PUSH_OR_REMOTE_COMMANDS
        ]
        origins = origin_uses(record=record, origin=project.origin)
    failures = rollback_failures(
        project=project,
        outcome=outcome,
        commit=head_of(project=project, root=worktree),
        head=head,
        branch=ROLLBACK_BRANCH,
        merge=merge,
        tag=fx.NEWER_TAG,
        holds=(fx.NEWER_TAG,),
        tree=reverted,
    )
    failures.extend(worktree_failures(project=project, root=worktree, branch=ROLLBACK_BRANCH))
    assert failures == [], f"rollback departs from AC-3.1: {failures}"
    assert processes, "rollback started no git process"
    assert isolation == [], f"git calls of rollback that are not isolated (D4): {isolation}"
    assert remote == [], f"rollback pushed or reached a remote (AC-3.1): {remote}"
    assert origins == [], f"git calls of rollback that name the project's remote (AC-3.1): {origins}"
    main_head = project.commit_of(revision=HEAD_REVISION)
    assert main_head == merge, f"the main checkout moved from {merge} to {main_head}"


# --- AC-3.1: a second rollback keeps the first one's hold -----------------------------------------------------------


def test_rollback_after_rollback_keeps_both_holds(tmp_path: Path) -> None:
    """AC-3.1, D4 step 8: over a framework of the older, the newer and a third release, a project updated to the
    newer release and then to the third by two update merges rolls back the later merge, then, through the entry
    script, the earlier one, in one worktree on a hand-run branch. Each exits 0 with one commit on the one before it;
    the first commit's lock files are the earlier merge's holding the third tag, the second's are the earlier merge's
    first parent's holding the newer and the third tag, and each tree is that first parent's but for the lock
    files."""
    third = fx.THIRD_RELEASE.tag
    framework = fx.make_framework(tmp_path=tmp_path, releases=(*fx.FIXTURE_RELEASES, fx.THIRD_RELEASE))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        configure_project_git(project=project)
        earlier = merge_update(engine=engine, project=project, tmp_path=tmp_path, framework=framework, tag=fx.NEWER_TAG)
        later = merge_update(engine=engine, project=project, tmp_path=tmp_path, framework=framework, tag=third)
        installed = parents_of(project=project, revision=earlier)[0]
        assert parents_of(project=project, revision=later)[0] == earlier, "the later merge is not on the earlier one"
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="rollback", branch=ROLLBACK_BRANCH)
        assert_rollback_verb(engine=engine)
        first = engine.run(root=worktree, arguments=rollback_verb(merge=later))
        between = head_of(project=project, root=worktree)
        second = engine.run(root=worktree, arguments=rollback_verb(merge=earlier), child=True)
    failures = {
        "the first rollback": rollback_failures(
            project=project,
            outcome=first,
            commit=between,
            head=later,
            branch=ROLLBACK_BRANCH,
            merge=later,
            tag=third,
            holds=(third,),
            tree=tree_entries(project=project, revision=earlier),
        ),
        "the second rollback": rollback_failures(
            project=project,
            outcome=second,
            commit=head_of(project=project, root=worktree),
            head=between,
            branch=ROLLBACK_BRANCH,
            merge=earlier,
            tag=fx.NEWER_TAG,
            holds=(fx.NEWER_TAG, third),
            tree=tree_entries(project=project, revision=installed),
        ),
        "the worktree": worktree_failures(project=project, root=worktree, branch=ROLLBACK_BRANCH),
    }
    assert failures == {name: [] for name in failures}, f"a rollback after a rollback (AC-3.1): {failures}"


# --- AC-3.1: the rollback keeps the first parent's own holds --------------------------------------------------------


def test_rollback_keeps_first_parent_holds(tmp_path: Path) -> None:
    """AC-3.1, D4 step 8: over a lock of the older release holding a tag before it and `v2000.01.02.1`, committed on
    `main`, the update merge of the newer release has a lock that holds neither; `rollback --merge <merge>` in a clean
    worktree on a hand-run branch exits 0 with one commit whose lock files are the merge's first parent's holding
    `v2000.01.02.1` and the newer tag in tag order, and whose tree is that first parent's but for the lock files."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        configure_project_git(project=project)
        hold_in_lock(project=project, holds=FIRST_PARENT_HOLDS)
        merge = merge_update(engine=engine, project=project, tmp_path=tmp_path, framework=framework, tag=fx.NEWER_TAG)
        parent = parents_of(project=project, revision=merge)[0]
        merged_lock = committed_lock(project=project, revision=merge, path=LOCK_PATH).encode(encoding=TEXT_ENCODING)
        merged, problem = lock_document(data=merged_lock)
        assert merged is not None, f"the lock of the update merge {merge}: {problem}"
        carried = merged.get(FIELD_HELD_RELEASES)
        assert carried is None, f"the update merge's lock holds {carried!r}, so HEAD's lock carries a first-parent hold"
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="rollback", branch=ROLLBACK_BRANCH)
        assert_rollback_verb(engine=engine)
        outcome = engine.run(root=worktree, arguments=rollback_verb(merge=merge))
    failures = rollback_failures(
        project=project,
        outcome=outcome,
        commit=head_of(project=project, root=worktree),
        head=merge,
        branch=ROLLBACK_BRANCH,
        merge=merge,
        tag=fx.NEWER_TAG,
        holds=FIRST_PARENT_ROLLBACK_HOLDS,
        tree=tree_entries(project=project, revision=parent),
    )
    failures.extend(worktree_failures(project=project, root=worktree, branch=ROLLBACK_BRANCH))
    assert failures == [], f"a rollback over a first parent's holds departs from AC-3.1: {failures}"


# --- AC-3.3: the refusals before the revert -------------------------------------------------------------------------


def test_rollback_refusals_leave_the_tree(tmp_path: Path) -> None:
    """AC-3.3, D4 steps 1 to 6: each refusal before the revert exits 22 with a reason that names what it refuses and
    leaves its root's `snapshot` and `repository_state` as they were: an upper-case id of the update merge and `HEAD`
    (no git process), a project without a lock (no git process, `read_lock`'s message), an id that names no commit, a
    commit that is no merge, an update merge `HEAD` does not contain, a merge that is no update merge, a release other
    than the lock's (both tags named), `main`, the merge's own release branch, a detached `HEAD`, and a tree with a
    modified and an untracked file (both named). The refusals Correctness Properties AC-3.3 lists each have a wording
    of their own."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    lockless = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="lockless")
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        lock_module = engine.module(name=LOCK_MODULE, names=(NAME_READ_LOCK,))
        errors = engine.module(name=ERRORS_MODULE, names=(NAME_NO_LOCK_ERROR,))
        with pytest.raises(expected_exception=errors.NoLockError) as caught:
            lock_module.read_lock(root=lockless.root)
        no_lock = caught.value.message
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        configure_project_git(project=project)
        merge = merge_update(engine=engine, project=project, tmp_path=tmp_path, framework=framework, tag=fx.NEWER_TAG)
        installed, update = parents_of(project=project, revision=merge)
        elsewhere = merge_elsewhere(project=project, tmp_path=tmp_path, base=installed, other=update)
        unrelated = merge_project_change(project=project, tmp_path=tmp_path)
        clean = add_worktree(project=project, tmp_path=tmp_path, name="rollback", branch=ROLLBACK_BRANCH)
        reverted = add_worktree(project=project, tmp_path=tmp_path, name="reverted", branch=SECOND_HAND_RUN_BRANCH)
        project.git(args=[*REVERT_BY_HAND, merge], cwd=reverted)
        release_branch = add_worktree(project=project, tmp_path=tmp_path, name="release-branch", branch=UPDATE_BRANCH)
        detached = add_worktree(project=project, tmp_path=tmp_path, name="detached", branch=None)
        dirty = add_worktree(project=project, tmp_path=tmp_path, name="dirty", branch=THIRD_HAND_RUN_BRANCH)
        fx.write_bytes(path=dirty / fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT)
        fx.write_bytes(path=dirty / UNTRACKED_NOTE, data=UNTRACKED_BYTES)
        upper = merge.upper()
        assert upper != merge, f"the update merge's id {merge} holds no letter to write in upper case"
        cases = (
            RollbackRefusal(
                reason=REFUSED_NOT_HEX, project=project, root=clean, merge=upper, named=(upper,), git_free=True
            ),
            RollbackRefusal(
                reason=REFUSED_NOT_HEX,
                project=project,
                root=clean,
                merge=HEAD_REVISION,
                named=(HEAD_REVISION,),
                git_free=True,
            ),
            RollbackRefusal(
                reason=REFUSED_NO_LOCK,
                project=lockless,
                root=lockless.root,
                merge=lockless.commit_of(revision=HEAD_REVISION),
                named=(no_lock,),
                git_free=True,
            ),
            RollbackRefusal(
                reason=REFUSED_NO_COMMIT, project=project, root=clean, merge=NO_SUCH_COMMIT, named=(NO_SUCH_COMMIT,)
            ),
            RollbackRefusal(reason=REFUSED_NOT_MERGE, project=project, root=clean, merge=installed, named=(installed,)),
            RollbackRefusal(
                reason=REFUSED_NOT_CONTAINED,
                project=project,
                root=clean,
                merge=elsewhere,
                named=(elsewhere,),
                child=True,
            ),
            RollbackRefusal(
                reason=REFUSED_NOT_UPDATE, project=project, root=clean, merge=unrelated, named=(unrelated,)
            ),
            RollbackRefusal(
                reason=REFUSED_OTHER_RELEASE,
                project=project,
                root=reverted,
                merge=merge,
                named=(merge, fx.NEWER_TAG, fx.OLDER_TAG),
            ),
            RollbackRefusal(
                reason=REFUSED_BRANCH, project=project, root=project.root, merge=merge, named=(fx.TRUNK,), child=True
            ),
            RollbackRefusal(
                reason=REFUSED_BRANCH, project=project, root=release_branch, merge=merge, named=(UPDATE_BRANCH,)
            ),
            RollbackRefusal(reason=REFUSED_BRANCH, project=project, root=detached, merge=merge, named=()),
            RollbackRefusal(
                reason=REFUSED_NOT_CLEAN,
                project=project,
                root=dirty,
                merge=merge,
                named=(fx.HOUSE_RULES_TARGET, UNTRACKED_NOTE),
                child=True,
            ),
        )
        assert_rollback_verb(engine=engine)
        outcomes: List[Tuple[str, Outcome]] = []
        failures: Dict[str, List[str]] = {}
        for case in cases:
            outcome, problems = refused_rollback(engine=engine, case=case)
            outcomes.append((case.reason, outcome))
            if problems:
                failures[case.label()] = problems
    assert failures == {}, (
        f"rollback refusals that exit otherwise, name nothing or change the tree (AC-3.3): {failures}"
    )
    shared = shared_reasons(outcomes=outcomes)
    assert shared == {}, f"refusals for different reasons with one wording (Correctness Properties AC-3.3): {shared}"


# --- AC-3.3: merges without a lock or a release, and a HEAD that names no commit ------------------------------------


def test_rollback_refuses_merges_without_lock_or_release(tmp_path: Path) -> None:
    """AC-3.3, D4 steps 4 and 5: over a project whose `main` merged, with `--no-ff`, a branch adding a project file
    before any install, then the branch the older release was installed on, then a branch whose lock records
    `v2026.13.01`, then wrote the install's lock back and merged a project change, each refusal exits 22 with a reason
    that names what it refuses and leaves its root's `snapshot` and repository state as they were: the first merge,
    which holds no lock; the install's merge, whose first parent holds none (both commits named); the merge whose lock
    records no release tag (through the entry script); the project change's merge, no update merge; and the install's
    merge from a worktree on a branch with no commit, whose `HEAD` names none (through the entry script). Each of the
    five has a wording of its own."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="project")
        lockless = merge_side_file(
            project=project,
            tmp_path=tmp_path,
            branch=LOCKLESS_BRANCH,
            path=LOCKLESS_PATH,
            data=LOCKLESS_BYTES,
            message=LOCKLESS_COMMIT,
        )
        install = merge_install(engine=engine, project=project, tmp_path=tmp_path, framework=framework)
        no_release = merge_no_release(project=project, tmp_path=tmp_path)
        unrelated = merge_project_change(project=project, tmp_path=tmp_path)
        assert LOCK_PATH not in tree_paths(project=project, revision=lockless), f"{lockless} holds {LOCK_PATH}"
        first_parent = parents_of(project=project, revision=install)[0]
        assert first_parent == lockless, f"the install's merge {install} has the first parent {first_parent}"
        recorded, problem = lock_document(
            data=committed_lock(project=project, revision=no_release, path=LOCK_PATH).encode(encoding=TEXT_ENCODING)
        )
        assert recorded is not None, problem
        assert recorded.get(FIELD_RELEASE_TAG) == NO_CALENDAR_DATE, f"the lock of {no_release} records {recorded}"
        clean = add_worktree(project=project, tmp_path=tmp_path, name="rollback", branch=ROLLBACK_BRANCH)
        unborn = unborn_worktree(project=project, tmp_path=tmp_path)
        cases = (
            RollbackRefusal(
                reason=REFUSED_MERGE_NO_LOCK, project=project, root=clean, merge=lockless, named=(lockless,)
            ),
            RollbackRefusal(
                reason=REFUSED_PARENT_NO_LOCK, project=project, root=clean, merge=install, named=(install, lockless)
            ),
            RollbackRefusal(
                reason=REFUSED_MERGE_NO_RELEASE,
                project=project,
                root=clean,
                merge=no_release,
                named=(no_release,),
                child=True,
            ),
            RollbackRefusal(
                reason=REFUSED_NOT_UPDATE, project=project, root=clean, merge=unrelated, named=(unrelated,)
            ),
            UnbornHeadRefusal(
                reason=REFUSED_NO_HEAD,
                project=project,
                root=unborn,
                merge=install,
                named=(HEAD_REVISION,),
                child=True,
            ),
        )
        assert_rollback_verb(engine=engine)
        outcomes: List[Tuple[str, Outcome]] = []
        failures: Dict[str, List[str]] = {}
        for case in cases:
            outcome, problems = refused_rollback(engine=engine, case=case)
            outcomes.append((case.reason, outcome))
            if problems:
                failures[case.label()] = problems
    assert failures == {}, (
        f"rollback refusals that exit otherwise, name nothing or change the tree (AC-3.3): {failures}"
    )
    shared = shared_reasons(outcomes=outcomes, own=UNREADABLE_MERGE_REASONS)
    assert shared == {}, f"refusals for different reasons with one wording (Correctness Properties AC-3.3): {shared}"


# --- AC-3.3: a revert that conflicts outside the lock files ---------------------------------------------------------


def test_rollback_conflict_restores(tmp_path: Path) -> None:
    """AC-3.3, D4 step 7: when a commit after the update merge edits `scripts/tool.py`, which the merge changed, so
    that the fixture's own `git revert --no-commit -m 1` leaves that path unmerged, `rollback --merge <merge>` exits
    22 naming the path, and the restore leaves the worktree's `snapshot`, `REVERT_HEAD` and every member of
    `repository_state` but the index file as they were."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        configure_project_git(project=project)
        merge = merge_update(engine=engine, project=project, tmp_path=tmp_path, framework=framework, tag=fx.NEWER_TAG)
        fx.write_bytes(path=project.root / fx.TOOL_TARGET, data=TOOL_AFTER_UPDATE)
        project.commit_all(message=EDIT_AFTER_UPDATE)
        scratch = add_worktree(project=project, tmp_path=tmp_path, name="revert-by-git", branch=None)
        by_git = fx.run_bounded(argv=[fx.GIT_PROGRAM, *project.identity(), *REVERT_NO_COMMIT, merge], cwd=scratch)
        unmerged = [path for path in project.git(args=UNMERGED_PATHS, cwd=scratch).split(sep=RECORD_END) if path]
        assert by_git.returncode != fx.GIT_SUCCESS and fx.TOOL_TARGET in unmerged, (
            f"the fixture's revert leaves {unmerged} unmerged, not {fx.TOOL_TARGET}: {fx.outcome(completed=by_git)}"
        )
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="rollback", branch=ROLLBACK_BRANCH)
        before = fx.snapshot(root=worktree)
        state = restored_state(project=project, worktree=worktree)
        assert_rollback_verb(engine=engine)
        outcome = engine.run(root=worktree, arguments=rollback_verb(merge=merge))
        changed = changed_paths(before=before, after=fx.snapshot(root=worktree))
        state_after = restored_state(project=project, worktree=worktree)
    assert outcome.status == EXIT_REFUSED, f"rollback over a conflict outside the locks (AC-3.3): {outcome.described()}"
    named = names_text(outcome=outcome, text=fx.TOOL_TARGET)
    assert named, f"the refusal does not name {fx.TOOL_TARGET}: {outcome.described()}"
    assert changed == [], f"the restore after the conflict left {changed} changed (AC-3.3)"
    assert state_after == state, f"the restore changed the repository: before {state}, after {state_after}"


# --- AC-3.3: a failure after the revert began -----------------------------------------------------------------------


def test_rollback_failure_after_revert_restores(tmp_path: Path) -> None:
    """AC-3.3, D4 "A failure in steps 7 to 9": a `git add` that fails after a clean revert, a `git commit` that moved
    `HEAD` and then outlasts its bound, and a `pre-commit` hook that refuses the commit each exit 1, the restore
    leaving the worktree's `snapshot`, `REVERT_HEAD` and every member of `repository_state` but the index file as they
    were, the hook's message in the reasons; a failing `git add` whose restore fails too exits 1 with reasons that name
    both failures and `git reset --hard --quiet <HEAD> --`, `HEAD` in full. The `subprocess.run` stand-in provokes all
    but the hook, which the project's `core.hooksPath` names for the last run only."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    refusing = tmp_path / REFUSING_HOOKS_DIR_NAME
    fx.write_bytes(path=refusing / PRE_COMMIT_HOOK, data=REFUSING_HOOK)
    (refusing / PRE_COMMIT_HOOK).chmod(mode=HOOK_MODE)
    seams = {
        FAILING_ADD: FailingGit(failing=frozenset({GIT_ADD})),
        OUTLASTING_COMMIT: FailingGit(outlasting=frozenset({GIT_COMMIT})),
        FAILING_RESTORE: FailingGit(failing=frozenset({GIT_ADD, GIT_RESET})),
    }
    worktrees = (
        (FAILING_ADD, "failing-add", ROLLBACK_BRANCH),
        (OUTLASTING_COMMIT, "outlasting-commit", SECOND_HAND_RUN_BRANCH),
        (FAILING_RESTORE, "failing-restore", THIRD_HAND_RUN_BRANCH),
        (REFUSING_HOOK_CASE, "refusing-hook", FOURTH_HAND_RUN_BRANCH),
    )
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        configure_project_git(project=project)
        merge = merge_update(engine=engine, project=project, tmp_path=tmp_path, framework=framework, tag=fx.NEWER_TAG)
        roots = {
            case: add_worktree(project=project, tmp_path=tmp_path, name=name, branch=branch)
            for case, name, branch in worktrees
        }
        hooked = [fx.COMMAND_FLAG, f"{HOOKS_PATH_KEY}={refusing.as_posix()}", *PROBE_COMMIT]
        probe = fx.run_bounded(argv=[fx.GIT_PROGRAM, *hooked], cwd=roots[REFUSING_HOOK_CASE])
        assert probe.returncode != fx.GIT_SUCCESS and HOOK_REFUSAL in probe.stderr, (
            f"the refusing pre-commit hook does not refuse a commit: {fx.outcome(completed=probe)}"
        )
        heads = {case: head_of(project=project, root=root) for case, root in roots.items()}
        assert set(heads.values()) == {merge}, f"the worktrees are not at the update merge {merge}: {heads}"
        assert_rollback_verb(engine=engine)
        runs = {
            case: failed_rollback(engine=engine, project=project, root=roots[case], merge=merge, seam=seam)
            for case, seam in seams.items()
        }
        use_setting(project=project, name=HOOKS_PATH_KEY, value=refusing.as_posix())
        runs[REFUSING_HOOK_CASE] = failed_rollback(
            engine=engine, project=project, root=roots[REFUSING_HOOK_CASE], merge=merge, seam=None
        )
    details = {case: run.outcome.described() for case, run in runs.items()}
    statuses = {case: run.outcome.status for case, run in runs.items()}
    assert statuses == dict.fromkeys(runs, EXIT_ERROR), f"rollback failures after the revert (AC-3.3): {details}"
    stood_in = {case: run.stood_in for case, run in runs.items() if case in seams}
    expected_stand_ins = {
        FAILING_ADD: (GIT_ADD,),
        OUTLASTING_COMMIT: (GIT_COMMIT,),
        FAILING_RESTORE: (GIT_ADD, GIT_RESET),
    }
    assert stood_in == expected_stand_ins, f"the stand-in stood in for {stood_in}: {details}"
    restored = {case: run.restore_problems() for case, run in runs.items() if case != FAILING_RESTORE}
    assert restored == {case: [] for case in restored}, f"the restore left the worktree changed (AC-3.3): {restored}"
    hook = runs[REFUSING_HOOK_CASE].outcome
    assert HOOK_REFUSAL in hook.text(), f"the reasons do not carry the hook's message: {hook.described()}"
    both = runs[FAILING_RESTORE].outcome
    texts = (
        INJECTED_GIT_FAILURE.format(command=GIT_ADD),
        INJECTED_GIT_FAILURE.format(command=GIT_RESET),
        RESTORE_COMMAND.format(head=heads[FAILING_RESTORE]),
    )
    unnamed = [text for text in texts if text not in both.text()]
    assert unnamed == [], f"a failed restore's reasons do not name {unnamed} (AC-3.3, D4): {both.described()}"


# --- UB-3: no tag deleted or moved ----------------------------------------------------------------------------------


def test_rollback_moves_no_tag(tmp_path: Path) -> None:
    """UB-3: over a project that tags the update merge and its first parent with the two releases' tags, and whose
    bare cache holds the framework's tags, `rollback --merge <merge>` through the entry script and
    `apply --release <older> --rollback` in process, each in a clean worktree on a hand-run branch, both exit 0; then
    every ref under `refs/tags` of the project and of the cache lists the object it listed before."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        configure_project_git(project=project)
        merge = merge_update(engine=engine, project=project, tmp_path=tmp_path, framework=framework, tag=fx.NEWER_TAG)
        installed = parents_of(project=project, revision=merge)[0]
        project.git(args=[*fx.TAG_ANNOTATED, PROJECT_TAG_MESSAGE.format(tag=fx.NEWER_TAG), fx.NEWER_TAG, merge])
        project.git(args=[*LIGHTWEIGHT_TAG, fx.OLDER_TAG, installed])
        rolling_back = add_worktree(project=project, tmp_path=tmp_path, name="rollback", branch=ROLLBACK_BRANCH)
        applying = add_worktree(project=project, tmp_path=tmp_path, name="apply", branch=SECOND_HAND_RUN_BRANCH)
        cache = fx.cache_dir_for(common_dir=project.root / fx.GIT_DIR_NAME, source=framework.url)
        assert cache.is_dir(), f"the install left no bare cache at {cache}"
        before = tag_refs(project=project, cache=cache)
        assert all(before.values()), f"a tag listing is empty before the verbs: {before}"
        assert_rollback_verb(engine=engine)
        rollback_apply = rollback_arguments(arguments=apply_arguments(tag=fx.OLDER_TAG, source=framework.url))
        outcomes = {
            VERB_ROLLBACK: engine.run(root=rolling_back, arguments=rollback_verb(merge=merge), child=True),
            f"{VERB_APPLY} {OPTION_ROLLBACK}": engine.run(root=applying, arguments=rollback_apply),
        }
        after = tag_refs(project=project, cache=cache)
    details = {name: outcome.described() for name, outcome in outcomes.items()}
    statuses = {name: outcome.status for name, outcome in outcomes.items()}
    assert statuses == dict.fromkeys(outcomes, EXIT_SUCCESS), f"UB-3 needs both verbs to run to their end: {details}"
    assert after == before, f"a verb deleted or moved a tag (UB-3): before {before}, after {after}"


# ====================================================================================================================
# Issue #171 task 5.1: verify's history read (design D7; AC-4.1 to AC-4.3, UB-6)
# ====================================================================================================================

# --- The read and its line (D7) -------------------------------------------------------------------------------------
NAME_VERIFY_COMMAND = "VerifyCommand"
NAME_PREVIOUS_RELEASE = "previous_release"
MISSING_HISTORY_READ = (
    f"commands.{NAME_VERIFY_COMMAND} defines no {NAME_PREVIOUS_RELEASE}: verify's history read is not written yet "
    "(issue #171, design D7, § Components)"
)
#: The word of the line `verify` prints for a release tag that moved back without a hold (AC-4.1).
WORD_UNHELD_ROLLBACK = "unheld rollback"
#: That line: the word, a TAB and the release tag the lock of the previous commit records.
UNHELD_ROLLBACK_LINE = f"{WORD_UNHELD_ROLLBACK}{PLAN_SEPARATOR}{{tag}}"
#: A commit's first parent (git-scm.com gitrevisions, `<rev>^<n>`): the previous commit of AC-4.1.
FIRST_PARENT = "^1"
#: The object the history read feeds `cat-file --batch` on its standard input (D7).
HISTORY_OBJECT = f"{HEAD_REVISION}{FIRST_PARENT}{OBJECT_SEPARATOR}{LOCK_PATH}"
#: The arguments of `cat-file` after its subcommand, for the history read (D7).
BATCH_ARGUMENTS: Tuple[str, ...] = ("--batch",)

# --- The cases of AC-4.1 --------------------------------------------------------------------------------------------
BY_HAND = "a hand revert"
BY_VERB = "the rollback verb's commit"
BY_HAND_NO_SOURCE = "a hand revert, its framework source missing"

# --- The histories with nothing to compare (AC-4.2) -----------------------------------------------------------------
HISTORY_ROOT_COMMIT = "HEAD is a root commit"
HISTORY_NO_LOCK = "HEAD^1 holds no lock"
HISTORY_NO_RELEASE_TAG = "HEAD^1's lock records no release tag"
ORPHAN_CHECKOUT: Tuple[str, ...] = ("checkout", "--quiet", "--orphan")
ROOT_COMMIT_BRANCH = "install-as-root-commit"
ROOT_COMMIT = "Hold the install in a root commit"
NO_RELEASE_TAG_COMMIT = f"Record {NO_CALENDAR_DATE}, which is no release tag, as the lock's release"
RESTORE_LOCK_COMMIT = "Restore the installed lock"
HISTORY_UNPARSED = "HEAD^1's lock does not parse"
HISTORY_NOT_OBJECT = "HEAD^1's lock is no JSON object"
#: A lock JSON cut short after a release tag newer than the install's: a document that does not parse.
UNPARSED_PREVIOUS_LOCK = f'{{"{FIELD_RELEASE_TAG}": "{fx.NEWER_TAG}",\n'.encode(encoding=TEXT_ENCODING)
#: A JSON array holding an object that records the newer tag: a document that parses and is no JSON object.
ARRAY_PREVIOUS_LOCK = (json.dumps(obj=[{FIELD_RELEASE_TAG: fx.NEWER_TAG}]) + LINE_FEED).encode(encoding=TEXT_ENCODING)
UNREADABLE_LOCK_COMMIT = "Commit a lock JSON that holds no lock"


# --- The history projects -------------------------------------------------------------------------------------------


def assert_history_read(*, engine: Engine) -> Any:
    """`commands.VerifyCommand.previous_release` defined (design D7, § Components): until task 5.3 builds the history
    read, each history row fails on this assertion, which it makes once its fixtures are built. Returns the class."""
    commands = engine.module(name=COMMANDS_MODULE, names=(NAME_VERIFY_COMMAND,))
    verify_command = commands.VerifyCommand
    assert callable(getattr(verify_command, NAME_PREVIOUS_RELEASE, None)), MISSING_HISTORY_READ
    return verify_command


@dataclass(frozen=True)
class HandRevert:
    """A project whose update merge `merge` from the older release to the newer was reverted by hand, committed, in
    the worktree `worktree`."""

    project: Any
    merge: str
    worktree: Path


def hand_reverted(*, engine: Engine, tmp_path: Path, framework: Any) -> HandRevert:
    """The older release installed and committed, the project's config set as the rollback rows set it, the update
    merge of the newer release into `main`, and a worktree on a hand-run branch at that merge in which the fixture's
    own `git revert --no-edit -m 1` committed its revert, as an operator who does not run the verb makes one: `HEAD^1`
    is the merge, and the lock records the older release and holds nothing."""
    project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
    configure_project_git(project=project)
    merge = merge_update(engine=engine, project=project, tmp_path=tmp_path, framework=framework, tag=fx.NEWER_TAG)
    worktree = add_worktree(project=project, tmp_path=tmp_path, name="hand-revert", branch=HAND_RUN_BRANCH)
    project.git(args=[*REVERT_BY_HAND, merge], cwd=worktree)
    parents = parents_of(project=project, revision=head_of(project=project, root=worktree))
    assert parents == [merge], f"the hand revert's parents are {parents}, not the update merge {merge}"
    document, problem = lock_document(data=(worktree / LOCK_PATH).read_bytes())
    assert document is not None, problem
    recorded = (document.get(FIELD_RELEASE_TAG), document.get(FIELD_HELD_RELEASES))
    assert recorded == (fx.OLDER_TAG, None), f"the hand revert's lock records and holds {recorded}, not the older tag"
    return HandRevert(project=project, merge=merge, worktree=worktree)


def tree_paths(*, project: Any, revision: str) -> List[str]:
    """Every path of the tree the commit `revision` names."""
    records = project.git(args=[*LS_TREE_ALL, revision]).split(sep=RECORD_END)
    return [record.partition(TREE_SEPARATOR)[2] for record in records if record]  # partition takes it positionally


def commit_file(*, project: Any, worktree: Path, path: str, data: bytes, message: str) -> None:
    """`data` written at `path` in the worktree `worktree` of `project`, and committed there."""
    fx.write_bytes(path=worktree / path, data=data)
    project.git(args=fx.ADD_ALL, cwd=worktree)
    project.git(args=[*fx.COMMIT, message], cwd=worktree)


def root_commit_worktree(*, project: Any, tmp_path: Path) -> Path:
    """A worktree of `project` whose `HEAD` is a root commit holding the install: a new orphan branch, committed with
    the index the checkout of `main`'s tip left."""
    worktree = add_worktree(project=project, tmp_path=tmp_path, name="root-commit", branch=None)
    project.git(args=[*ORPHAN_CHECKOUT, ROOT_COMMIT_BRANCH], cwd=worktree)
    project.git(args=[*fx.COMMIT, ROOT_COMMIT], cwd=worktree)
    head = head_of(project=project, root=worktree)
    assert parents_of(project=project, revision=head) == [], f"{head} has a parent, so it is no root commit"
    return worktree


def no_release_tag_worktree(*, project: Any, tmp_path: Path) -> Path:
    """A worktree of `project` on a hand-run branch whose `HEAD` restores the installed lock over a commit whose lock
    JSON records `NO_CALENDAR_DATE` as its release tag, a text the check's guarded reading refuses though it orders
    after the installed tag as text: `HEAD`'s files are the install's, and `HEAD^1`'s lock records no release tag."""
    worktree = add_worktree(project=project, tmp_path=tmp_path, name="no-release-tag", branch=HAND_RUN_BRANCH)
    installed = (worktree / LOCK_PATH).read_bytes()
    document, problem = lock_document(data=installed)
    assert document is not None, problem
    document[FIELD_RELEASE_TAG] = NO_CALENDAR_DATE
    text = json.dumps(obj=document, sort_keys=True, indent=fx.JSON_INDENT) + LINE_FEED
    data = text.encode(encoding=TEXT_ENCODING)
    commit_file(project=project, worktree=worktree, path=LOCK_PATH, data=data, message=NO_RELEASE_TAG_COMMIT)
    commit_file(project=project, worktree=worktree, path=LOCK_PATH, data=installed, message=RESTORE_LOCK_COMMIT)
    parent = f"{head_of(project=project, root=worktree)}{FIRST_PARENT}"
    previous = committed_lock(project=project, revision=parent, path=LOCK_PATH).encode(encoding=TEXT_ENCODING)
    recorded, problem = lock_document(data=previous)
    assert recorded is not None, problem
    tag = recorded.get(FIELD_RELEASE_TAG)
    assert tag == NO_CALENDAR_DATE, f"the lock of {parent} records {tag!r}, not {NO_CALENDAR_DATE!r}"
    return worktree


def previous_lock_worktree(*, project: Any, tmp_path: Path, name: str, branch: str, data: bytes) -> Path:
    """A worktree `name` of `project` on `branch` whose `HEAD` writes the installed lock back over a commit whose lock
    JSON is `data`: `HEAD`'s files are the install's, and `HEAD^1`'s lock JSON is `data`."""
    worktree = add_worktree(project=project, tmp_path=tmp_path, name=name, branch=branch)
    installed = (worktree / LOCK_PATH).read_bytes()
    commit_file(project=project, worktree=worktree, path=LOCK_PATH, data=data, message=UNREADABLE_LOCK_COMMIT)
    commit_file(project=project, worktree=worktree, path=LOCK_PATH, data=installed, message=RESTORE_LOCK_COMMIT)
    parent = f"{head_of(project=project, root=worktree)}{FIRST_PARENT}"
    previous = committed_lock(project=project, revision=parent, path=LOCK_PATH)
    expected = data.decode(encoding=TEXT_ENCODING)
    assert previous == expected, f"the lock of {parent} is {previous!r}, not {expected!r}"
    return worktree


# --- The history read and its stand-in ------------------------------------------------------------------------------


def names_history_object(*, call: Any) -> bool:
    """The recorded `call` carries `HISTORY_OBJECT` as one line of its standard input."""
    given: bytes = call.stdin or b""
    return HISTORY_OBJECT.encode(encoding=TEXT_ENCODING) in given.split(sep=LINE_FEED_BYTES)


def history_read_failures(*, call: Any, root: Path, framework: Any) -> List[str]:
    """Each way the recorded history read `call` departs from AC-4.3 (Correctness Properties): not `cat-file --batch`,
    not started with the isolation prefix, run outside the project root `root`, given a `--git-dir=`, or naming a form
    of the framework source or the bare cache's directory in its argv or on its standard input."""
    failures: List[str] = []
    git = call.git
    if git is None or git.arguments != BATCH_ARGUMENTS:
        failures.append(f"{call.argv} is not git {fx.CAT_FILE} {' '.join(BATCH_ARGUMENTS)}")
    if tuple(call.argv[1 : 1 + len(fx.ISOLATION_PREFIX)]) != fx.ISOLATION_PREFIX:
        failures.append(f"{call.argv} does not start with git {' '.join(fx.ISOLATION_PREFIX)}")
    directory = call.kwargs.get(fx.KWARG_CWD)
    if directory is None or Path(directory).resolve() != root.resolve():
        failures.append(f"{call.argv} runs in {directory!r}, not in the project root {root}")
    if git is not None and git.option_value(prefix=fx.GIT_DIR_OPTION) is not None:
        failures.append(f"{call.argv} names {fx.GIT_DIR_OPTION}, so it does not read the project's own repository")
    given: bytes = call.stdin or b""
    texts = [*call.argv, given.decode(encoding=TEXT_ENCODING, errors=fx.DECODE_ERRORS)]
    forbidden = (*source_forms(framework=framework), fx.CACHE_DIR_NAME)
    named = sorted({form for form in forbidden if any(form in text for text in texts)})
    if named:
        failures.append(f"{call.argv} names the framework source or the bare cache: {named}")
    return failures


def recording_history_read(*, reads: List[str]) -> Callable[..., Optional[str]]:
    """A stand-in for `VerifyCommand.previous_release` that records each call in `reads` and answers None, nothing to
    compare (D7), so a history read under `--offline` shows in `reads` and not as a refused process."""

    def previous_release(*args: Any, **kwargs: Any) -> Optional[str]:
        reads.append(f"{NAME_PREVIOUS_RELEASE}(**{kwargs!r})")
        return None

    return previous_release


# --- AC-4.1: verify names a release that moved back without a hold --------------------------------------------------


def test_verify_names_unheld_rollback(tmp_path: Path) -> None:
    """AC-4.1, D7: over an update merge from the older release to the newer, `verify` on the fixture's own hand
    `git revert -m 1` commit of it exits 20 with one line, `unheld rollback`, a TAB and the newer tag; on the rollback
    verb's commit of the same merge, whose lock holds the newer tag, it exits 0 and prints nothing; on the hand revert
    with `--source` naming a missing framework, through the entry script, it exits 1 and its output still holds the
    `unheld rollback` line, which prints before the release half fails."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    missing = (tmp_path / MISSING_SOURCE_NAME).as_uri()
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        reverted = hand_reverted(engine=engine, tmp_path=tmp_path, framework=framework)
        by_verb = add_worktree(
            project=reverted.project, tmp_path=tmp_path, name="verb-rollback", branch=SECOND_HAND_RUN_BRANCH
        )
        assert_rollback_verb(engine=engine)
        rolled = engine.run(root=by_verb, arguments=rollback_verb(merge=reverted.merge))
        assert rolled.status == EXIT_SUCCESS, f"rollback --merge {reverted.merge}: {rolled.described()}"
        held = held_releases(after={LOCK_PATH: (by_verb / LOCK_PATH).read_bytes()})
        assert held == [fx.NEWER_TAG], f"the rollback verb's lock holds {held!r}, not [{fx.NEWER_TAG!r}]"
        assert_history_read(engine=engine)
        online = verify_arguments(offline=False, source=framework.url)
        outcomes = {
            BY_HAND: engine.run(root=reverted.worktree, arguments=online),
            BY_VERB: engine.run(root=by_verb, arguments=online),
            BY_HAND_NO_SOURCE: engine.run(
                root=reverted.worktree, arguments=verify_arguments(offline=False, source=missing), child=True
            ),
        }
    line = UNHELD_ROLLBACK_LINE.format(tag=fx.NEWER_TAG)
    details = {name: outcome.described() for name, outcome in outcomes.items()}
    statuses = {name: outcome.status for name, outcome in outcomes.items()}
    expected = {BY_HAND: EXIT_DRIFT, BY_VERB: EXIT_SUCCESS, BY_HAND_NO_SOURCE: EXIT_ERROR}
    assert statuses == expected, f"verify's statuses over a rolled-back release (AC-4.1): {details}"
    assert outcomes[BY_HAND].lines() == [line], f"verify on {BY_HAND} does not print [{line!r}]: {details[BY_HAND]}"
    assert outcomes[BY_VERB].lines() == [], f"verify names a line on {BY_VERB} (AC-4.1): {details[BY_VERB]}"
    no_source = outcomes[BY_HAND_NO_SOURCE]
    assert line in no_source.lines(), f"verify on {BY_HAND_NO_SOURCE} does not print {line!r}: {no_source.described()}"


# --- AC-4.2: nothing to compare -------------------------------------------------------------------------------------


def test_verify_history_without_parent_or_lock(tmp_path: Path) -> None:
    """AC-4.2, D7 "Nothing to compare": on an untouched install whose `HEAD` is a root commit (through the entry
    script), whose `HEAD^1` holds no lock, or whose `HEAD^1`'s lock records `v2026.13.01`, which is no release tag,
    `verify` exits 0 and prints nothing."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        parent = f"{project.commit_of(revision=HEAD_REVISION)}{FIRST_PARENT}"
        assert LOCK_PATH not in tree_paths(project=project, revision=parent), f"{parent} holds {LOCK_PATH}"
        roots = {
            HISTORY_ROOT_COMMIT: root_commit_worktree(project=project, tmp_path=tmp_path),
            HISTORY_NO_LOCK: project.root,
            HISTORY_NO_RELEASE_TAG: no_release_tag_worktree(project=project, tmp_path=tmp_path),
        }
        assert_history_read(engine=engine)
        online = verify_arguments(offline=False, source=framework.url)
        outcomes = {
            name: engine.run(root=root, arguments=online, child=name == HISTORY_ROOT_COMMIT)
            for name, root in roots.items()
        }
    details = {name: outcome.described() for name, outcome in outcomes.items()}
    reached = {name: (outcome.status, outcome.lines()) for name, outcome in outcomes.items()}
    expected: Dict[str, Tuple[int, List[str]]] = {name: (EXIT_SUCCESS, []) for name in outcomes}
    assert reached == expected, f"verify with nothing to compare exits otherwise or prints a line (AC-4.2): {details}"


# --- AC-4.2: a previous lock that does not parse or is no object ----------------------------------------------------


def test_verify_history_with_unreadable_previous_lock(tmp_path: Path) -> None:
    """AC-4.2, D7 "Nothing to compare": on an untouched install whose `HEAD^1`'s lock JSON is cut short after the
    newer tag, so it does not parse, or is a JSON array holding an object that records the newer tag (through the entry
    script), so it is no JSON object, `verify` exits 0 and prints nothing: neither holds a lock whose `release_tag` is
    a release tag."""
    with pytest.raises(expected_exception=json.JSONDecodeError):
        json.loads(s=UNPARSED_PREVIOUS_LOCK.decode(encoding=TEXT_ENCODING))
    parsed = json.loads(s=ARRAY_PREVIOUS_LOCK.decode(encoding=TEXT_ENCODING))
    assert isinstance(parsed, list) and parsed, f"{ARRAY_PREVIOUS_LOCK!r} is not a JSON array that holds an object"
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        rows = (
            (HISTORY_UNPARSED, "unparsed-lock", HAND_RUN_BRANCH, UNPARSED_PREVIOUS_LOCK),
            (HISTORY_NOT_OBJECT, "array-lock", SECOND_HAND_RUN_BRANCH, ARRAY_PREVIOUS_LOCK),
        )
        roots = {
            history: previous_lock_worktree(project=project, tmp_path=tmp_path, name=name, branch=branch, data=data)
            for history, name, branch, data in rows
        }
        assert_history_read(engine=engine)
        online = verify_arguments(offline=False, source=framework.url)
        outcomes = {
            history: engine.run(root=root, arguments=online, child=history == HISTORY_NOT_OBJECT)
            for history, root in roots.items()
        }
    details = {history: outcome.described() for history, outcome in outcomes.items()}
    reached = {history: (outcome.status, outcome.lines()) for history, outcome in outcomes.items()}
    expected: Dict[str, Tuple[int, List[str]]] = {history: (EXIT_SUCCESS, []) for history in outcomes}
    assert reached == expected, f"verify over an unreadable HEAD^1 lock exits otherwise or prints a line: {details}"


# --- AC-4.3: the read stays in the project's own repository ---------------------------------------------------------


def test_verify_history_is_isolated(tmp_path: Path) -> None:
    """AC-4.3, D7: on the hand revert of an update merge, `verify` exits 20 naming the unheld rollback, and exactly
    one recorded `cat-file` carries `HEAD^1:config/framework-lock.json` on its standard input: `cat-file --batch`,
    started with the isolation prefix, run in the project root, with no `--git-dir=`, naming neither the framework
    source nor the bare cache. Every git call of `verify` is isolated as AC-1.7's row judges `install`'s, none pushes,
    fetches or reaches a remote, and none names the project's `origin`."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        reverted = hand_reverted(engine=engine, tmp_path=tmp_path, framework=framework)
        root = reverted.worktree
        assert_history_read(engine=engine)
        expected_env = check.listing_env()
        with fx.recording_processes() as record:
            outcome = engine.run(root=root, arguments=verify_arguments(offline=False, source=framework.url))
        reads = [call for call in record.git_commands(command=fx.CAT_FILE) if names_history_object(call=call)]
        read_failures = [
            failure for call in reads for failure in history_read_failures(call=call, root=root, framework=framework)
        ]
        isolation = fx.isolation_failures(record=record, root=root, env=expected_env)
        remote = [
            call.argv
            for call in record.git_processes()
            if call.git is not None and call.git.command in PUSH_OR_REMOTE_COMMANDS
        ]
        origins = origin_uses(record=record, origin=reverted.project.origin)
    line = UNHELD_ROLLBACK_LINE.format(tag=fx.NEWER_TAG)
    assert outcome.status == EXIT_DRIFT, f"verify on {BY_HAND} (AC-4.1): {outcome.described()}"
    assert outcome.lines() == [line], f"verify on {BY_HAND} does not print [{line!r}]: {outcome.described()}"
    read_argvs = [call.argv for call in reads]
    assert len(reads) == 1, f"{len(reads)} cat-file calls carry {HISTORY_OBJECT!r}, not one (AC-4.3): {read_argvs}"
    assert read_failures == [], f"the history read departs from AC-4.3: {read_failures}"
    assert isolation == [], f"git calls of verify that are not isolated (AC-4.3): {isolation}"
    assert remote == [], f"verify pushed, fetched or reached a remote (AC-4.3): {remote}"
    assert origins == [], f"git calls of verify that name the project's remote (AC-4.3): {origins}"


# --- UB-6: verify --offline reads no history ------------------------------------------------------------------------


def test_verify_offline_reads_no_history(tmp_path: Path) -> None:
    """UB-6, D7 "Not under --offline": on the hand revert of an update merge, whose history moved the tag back, with
    every process start and socket refused and `VerifyCommand.previous_release` replaced by a recorder, `verify
    --offline` exits 0, prints nothing, never calls the history read, and opens only the lock files and the recorded
    paths (#168 AC-6.2)."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    recorded = expected_files(tag=fx.OLDER_TAG, trees=DUAL, groups=GITHUB_GROUP)
    reads: List[str] = []
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        reverted = hand_reverted(engine=engine, tmp_path=tmp_path, framework=framework)
        root = reverted.worktree
        allowed = resolved(root=root, paths=(*LOCK_FILES, *recorded))
        verify_command = assert_history_read(engine=engine)
        patch.setattr(target=verify_command, name=NAME_PREVIOUS_RELEASE, value=recording_history_read(reads=reads))
        patch.chdir(path=root)
        with fx.recording_opens() as opened, no_process_no_socket() as attempts:
            outcome = engine.run(root=root, arguments=verify_arguments(offline=True))
        seen = opened_paths(record=opened)
    assert attempts == [], f"verify --offline started a process or opened a socket (UB-6): {attempts}"
    assert reads == [], f"verify --offline called the history read (UB-6, D7): {reads}"
    assert outcome.status == EXIT_SUCCESS, f"verify --offline over a moved-back history: {outcome.described()}"
    assert outcome.lines() == [], f"verify --offline printed a line (UB-6): {outcome.described()}"
    assert sorted(seen - allowed) == [], "verify --offline opened files other than the lock and the recorded paths"
    assert (root / LOCK_PATH).resolve() in seen, "verify --offline did not read the lock"


# ====================================================================================================================
# Issue #169 task 2.2: `marker_commit` and `with_bases` (design D3 "The markers", D5 "Reading a base")
# ====================================================================================================================

# --- The engine's names of task 2.4 (design § Components) -----------------------------------------------------------
GIT_MODULE = "git"
RELEASE_MODULE = "release"
NAME_MARKER_COMMIT = "marker_commit"
NAME_WITH_BASES = "with_bases"
NAME_MERGE_ID_RE = "MERGE_ID_RE"
NAME_CACHE_GIT = "CacheGit"
NAME_READ_TARGET = "read_target"
NAME_RELEASE_FILE = "ReleaseFile"
NAME_LOCK = "Lock"
NAME_BASE = "Base"
NAME_REFUSED_ERROR = "RefusedError"
#: The field of `release.ReleaseFile` (D5) and the field of `lock.Lock` (D2) that issue #169 adds.
FIELD_REWRITE = "rewrite"
FIELD_BASES = "bases"
#: D3's keywords of `commands.marker_commit`, and D5's of `commands.with_bases`.
MARKER_COMMIT_KEYWORDS: Tuple[str, ...] = ("cache", "root", "marker", "release")
WITH_BASES_KEYWORDS: Tuple[str, ...] = ("cache", "lock", "files", "root")

# --- The markers and the cache (D3 "The markers") -------------------------------------------------------------------
CLAUDE_MARKER = fx.MARKER_TARGETS[fx.TREE_CLAUDE]
KIRO_MARKER = fx.MARKER_TARGETS[fx.TREE_KIRO]
#: The directory outside the project that the linked `.claude/` points to.
OUTSIDE_TREE_NAME = "outside-claude-tree"
#: The fixture's own read-only checks of the cache: an object is there, and one commit contains another.
CAT_FILE_EXISTS: Tuple[str, ...] = ("cat-file", "-e")
IS_ANCESTOR: Tuple[str, ...] = ("merge-base", "--is-ancestor")
#: The cases of `test_marker_commit_gives_none_for_each_failure`, each a marker `marker_commit` gives None for.
MARKER_ABSENT = "an absent marker"
MARKER_UPPER_CASE = "the untagged commit in upper case"
MARKER_RELEASE_TAG = "a release tag as the first field"
MARKER_NOT_IN_CACHE = "a commit the cache does not hold"
MARKER_SIDE_COMMIT = "the side-branch commit the target does not contain"
MARKER_LATER_COMMIT = "the later release's commit the target does not contain"
MARKER_FAILURES: Tuple[str, ...] = (
    MARKER_ABSENT,
    MARKER_UPPER_CASE,
    MARKER_RELEASE_TAG,
    MARKER_NOT_IN_CACHE,
    MARKER_SIDE_COMMIT,
    MARKER_LATER_COMMIT,
)
#: The cases whose first field `MERGE_ID_RE` refuses; it accepts the first field of every other present marker.
REFUSED_FIELDS: FrozenSet[str] = frozenset({MARKER_UPPER_CASE, MARKER_RELEASE_TAG})


class BaseCase(NamedTuple):
    """One based path of `test_with_bases_reads_each_base`: its install path, its `lock.Base` (a release tag or a
    marker, the other ""), the source path the lock records for it, and the content `with_bases` gives it (None: no
    file)."""

    path: str
    release: str
    marker: str
    source: str
    content: Optional[bytes]


#: D5's bases, over the target's files of a dual project whose Claude marker names the untagged commit and whose Kiro
#: marker names the side-branch commit.
BASE_CASES: Tuple[BaseCase, ...] = (
    # A tag base at the moved source path: the older release's `tool.py`, which the newer release words otherwise.
    BaseCase(
        path=fx.TOOL_TARGET,
        release=fx.ADOPTION_OLDER_TAG,
        marker="",
        source=fx.MOVED_TOOL_SOURCE,
        content=fx.ADOPTION_TOOL_OLDER,
    ),
    # A tag base under the Kiro rewrite: the guide as the releases before the target word it, rewritten.
    BaseCase(
        path=fx.GUIDE_TARGET,
        release=fx.ADOPTION_NEWER_TAG,
        marker="",
        source=fx.GUIDE_SOURCE,
        content=fx.GUIDE_OLDER_KIRO,
    ),
    # A marker base: the hook as the untagged commit the Claude marker names words it.
    BaseCase(
        path=fx.ADOPTION_UNTAGGED_HOOK_TARGET,
        release="",
        marker=CLAUDE_MARKER,
        source=fx.ADOPTION_UNTAGGED_HOOK_SOURCE,
        content=fx.ADOPTION_UNTAGGED_HOOK_AT_UNTAGGED,
    ),
    # Unreadable: the Kiro marker names the side-branch commit, whose `marker_commit` against the target is None.
    BaseCase(
        path=fx.ADOPTION_SHARED_HOOK_TARGET,
        release="",
        marker=KIRO_MARKER,
        source=fx.ADOPTION_SHARED_HOOK_SOURCE,
        content=None,
    ),
    # Unreadable: the newer release before the target holds no blob at the recorded source, the added rule.
    BaseCase(
        path=fx.ADDED_RULE_TARGET,
        release=fx.ADOPTION_NEWER_TAG,
        marker="",
        source=fx.ADDED_RULE_SOURCE,
        content=None,
    ),
)


# --- Reading the bases ----------------------------------------------------------------------------------------------


def require_keywords(*, function: Any, names: Sequence[str]) -> None:
    """Each of `names` is a parameter of `function`, so a call that passes it by name reaches it (design D3, D5)."""
    parameters = inspect.signature(obj=function).parameters
    missing = [name for name in names if name not in parameters]
    assert missing == [], f"{function.__qualname__} takes no parameter {missing} (design D3, D5)"


def require_fields(*, cls: Any, names: Sequence[str]) -> None:
    """Each of `names` is a field of the dataclass `cls` (issue #169 D2, D5)."""
    present = {field.name for field in dataclasses.fields(class_or_instance=cls)}
    missing = [name for name in names if name not in present]
    assert missing == [], f"{cls.__qualname__} has no field {missing} (issue #169 D2, D5)"


def marker_commit_of(*, engine: Engine) -> ModuleType:
    """`commands`, with `marker_commit` and `MERGE_ID_RE` asserted defined and `marker_commit` taking D3's keywords."""
    commands = engine.module(name=COMMANDS_MODULE, names=(NAME_MARKER_COMMIT, NAME_MERGE_ID_RE))
    require_keywords(function=commands.marker_commit, names=MARKER_COMMIT_KEYWORDS)
    return commands


def adoption_cache(*, engine: Engine, project: Any, framework: Any) -> Any:
    """The bare cache of the adoption framework for `project` (`CacheGit.ensure`, its git common directory
    `<root>/.git`), holding the target release and so, after its one fetch, every `v*` tag and `main` of the source."""
    git = engine.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
    cache = git.CacheGit.ensure(root=project.root, common_dir=project.root / fx.GIT_DIR_NAME, source=framework.url)
    cache.ensure_release(tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
    return cache


def write_marker(*, root: Path, marker: str, first_field: Optional[str]) -> None:
    """The marker at the install path `marker` below `root` naming `first_field` and no release tag, or no marker at
    all for None."""
    path = root / marker
    if first_field is None:
        path.unlink(missing_ok=True)
        return
    fx.write_bytes(path=path, data=fx.adoption_marker(commit=first_field))


def marker_case_field(*, case: str, framework: Any, project: Any) -> Optional[str]:
    """The first field the marker of the case `case` holds, None for an absent marker."""
    fields: Dict[str, Optional[str]] = {
        MARKER_ABSENT: None,
        MARKER_UPPER_CASE: framework.untagged_commit.upper(),
        MARKER_RELEASE_TAG: fx.ADOPTION_NEWER_TAG,
        MARKER_NOT_IN_CACHE: project.commit_of(revision=fx.HEAD),
        MARKER_SIDE_COMMIT: framework.commits[fx.ADOPTION_SIDE_TAG],
        MARKER_LATER_COMMIT: framework.commits[fx.ADOPTION_LATER_TAG],
    }
    return fields[case]


def cache_status(*, cache_dir: Path, arguments: Sequence[str], cwd: Path) -> int:
    """The exit status of the fixture's own read-only `git --git-dir=<cache_dir> <arguments>`."""
    argv = [fx.GIT_PROGRAM, GIT_DIR_FLAG.format(path=cache_dir.as_posix()), *arguments]
    return fx.run_bounded(argv=argv, cwd=cwd).returncode


def marker_fixture_failures(*, cache_dir: Path, cwd: Path, framework: Any, project: Any) -> List[str]:
    """Each way the cache departs from what the marker cases take, judged by the fixture's own git: it holds the
    untagged commit, which the target's commit contains, and the side-branch and the later release's commits, which
    that commit does not contain; it does not hold the project's own commit."""
    target = framework.commits[fx.ADOPTION_TARGET_TAG]
    expected: Dict[str, Tuple[bool, bool]] = {
        framework.untagged_commit: (True, True),
        framework.commits[fx.ADOPTION_SIDE_TAG]: (True, False),
        framework.commits[fx.ADOPTION_LATER_TAG]: (True, False),
        project.commit_of(revision=fx.HEAD): (False, False),
    }
    failures: List[str] = []
    for commit, wanted in expected.items():
        exists = (*CAT_FILE_EXISTS, f"{commit}{fx.PEEL_TO_COMMIT}")
        held = cache_status(cache_dir=cache_dir, arguments=exists, cwd=cwd) == fx.GIT_SUCCESS
        ancestry = (*IS_ANCESTOR, commit, target)
        contained = held and cache_status(cache_dir=cache_dir, arguments=ancestry, cwd=cwd) == fx.GIT_SUCCESS
        if (held, contained) != wanted:
            failures.append(f"{commit}: held and contained {(held, contained)}, not {wanted}")
    return failures


def directory_link(*, link: Path, target: Path) -> None:
    """A directory link at `link` to `target`, which `paths.target_on_disk` refuses: a junction on Windows, which needs
    no privilege, and a symlink elsewhere (`test_framework_installer_project.py`'s `make_directory_link`)."""
    link.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":  # not os.name: mypy narrows on sys.platform, and CreateJunction is Windows-only
        import _winapi

        _winapi.CreateJunction(str(target), str(link))  # its parameters are positional-only
        return
    link.symlink_to(target=target, target_is_directory=True)


def based_lock(*, lock_module: ModuleType, target: Sequence[Any]) -> Any:
    """The lock at the target release of the files `target`: each path at its source path, class and digest in the
    target, but each path of `BASE_CASES` `merged` with its base, recorded at its source path in that base and at the
    digest of the content it gives (the target's for an unreadable base)."""
    cases = {case.path: case for case in BASE_CASES}
    files = {
        file.install_path: cases[file.install_path].source if file.install_path in cases else file.source_path
        for file in target
    }
    contents = {file.install_path: file.content for file in target}
    contents.update({path: case.content for path, case in cases.items() if case.content is not None})
    classes = {file.install_path: file.file_class for file in target}
    classes.update(dict.fromkeys(cases, fx.CLASS_MERGED))
    return lock_module.Lock(
        release_tag=fx.ADOPTION_TARGET_TAG,
        groups=NO_GROUP,
        files=files,
        digests={path: sha256_hex(data=content) for path, content in contents.items()},
        left_to_merge=(),
        classes=classes,
        bases={path: lock_module.Base(release=case.release, marker=case.marker) for path, case in cases.items()},
    )


def expected_with_bases(*, target: Sequence[Any]) -> Dict[str, Any]:
    """What `with_bases` gives for `target` under `based_lock`, by install path (D5): each readable base's file the
    target's with the base's content and source path, no file for an unreadable base, every other file the target's."""
    expected = {file.install_path: file for file in target}
    for case in BASE_CASES:
        if case.content is None:
            del expected[case.path]
        else:
            # dataclasses.replace takes the instance positionally only
            expected[case.path] = dataclasses.replace(
                expected[case.path], content=case.content, source_path=case.source
            )
    return expected


def with_bases_failures(*, given: Sequence[Any], expected: Mapping[str, Any]) -> List[str]:
    """Each way the files `with_bases` gave depart from `expected`: a path given twice, a path missing or given where
    no file is due, and a file other than the expected one."""
    by_path = {file.install_path: file for file in given}
    failures = (
        [f"{len(given)} files for {len(by_path)} paths: a path is given twice"] if len(by_path) != len(given) else []
    )
    failures.extend(f"{path}: no file, not {expected[path]}" for path in sorted(set(expected) - set(by_path)))
    failures.extend(f"{path}: {by_path[path]}, not no file" for path in sorted(set(by_path) - set(expected)))
    failures.extend(
        f"{path}: {by_path[path]}, not {expected[path]}"
        for path in sorted(set(by_path) & set(expected))
        if by_path[path] != expected[path]
    )
    return failures


# --- AC-2, D3: a marker's commit ------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="case_name", argvalues=MARKER_FAILURES)
def test_marker_commit_gives_none_for_each_failure(tmp_path: Path, case_name: str) -> None:
    """Issue #169 AC-2, D3 "The markers", one case per failure: in process, against the target release, the Claude
    marker naming the untagged commit gives that commit in full; the same marker rewritten as the case words it gives
    None. A first field the case says `MERGE_ID_RE` refuses is refused by it, and every other present first field is
    accepted, so the None of those cases is the cache's or the target's; the fixture's own git confirms which commits
    the cache holds and the target's commit contains."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = fx.make_adoption_project(tmp_path=tmp_path, trees=CLAUDE_ONLY, marker_commit=framework.untagged_commit)
    first_field = marker_case_field(case=case_name, framework=framework, project=project)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        commands = marker_commit_of(engine=engine)
        cache = adoption_cache(engine=engine, project=project, framework=framework)
        valid = commands.marker_commit(
            cache=cache, root=project.root, marker=CLAUDE_MARKER, release=fx.ADOPTION_TARGET_TAG
        )
        write_marker(root=project.root, marker=CLAUDE_MARKER, first_field=first_field)
        given = commands.marker_commit(
            cache=cache, root=project.root, marker=CLAUDE_MARKER, release=fx.ADOPTION_TARGET_TAG
        )
        accepted = first_field is not None and commands.MERGE_ID_RE.fullmatch(string=first_field) is not None
    cache_dir = fx.cache_dir_for(common_dir=project.root / fx.GIT_DIR_NAME, source=framework.url)
    fixture = marker_fixture_failures(cache_dir=cache_dir, cwd=tmp_path, framework=framework, project=project)
    assert fixture == [], f"the adoption cache does not hold what the marker cases take: {fixture}"
    assert valid == framework.untagged_commit, f"a marker naming {framework.untagged_commit} gave {valid!r} (D3)"
    if first_field is not None:
        refused = case_name in REFUSED_FIELDS
        assert accepted != refused, f"MERGE_ID_RE accepts {first_field!r}: {accepted}, not {not refused}"
    assert given is None, f"{case_name}: marker_commit gave {given!r}, not None (D3)"


def test_marker_commit_refuses_a_linked_marker(tmp_path: Path) -> None:
    """Issue #169 D3 "The markers": the marker is read with `commands.project_copy`, which `target_on_disk` judges, so
    with `.claude/` a link (a junction on Windows, a symlink elsewhere) to a directory outside the project whose marker
    names the untagged commit, `marker_commit` of the Claude marker raises `project_copy`'s `RefusedError` naming the
    marker, while the Kiro marker of the same project, a real directory, gives that commit."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = fx.make_adoption_project(tmp_path=tmp_path, trees=KIRO_ONLY, marker_commit=framework.untagged_commit)
    outside = tmp_path / OUTSIDE_TREE_NAME
    fx.write_bytes(path=outside / fx.MARKER_FILENAME, data=fx.adoption_marker(commit=framework.untagged_commit))
    directory_link(link=project.root / fx.TREE_DIRS[fx.TREE_CLAUDE], target=outside)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        commands = marker_commit_of(engine=engine)
        errors = engine.module(name=ERRORS_MODULE, names=(NAME_REFUSED_ERROR,))
        cache = adoption_cache(engine=engine, project=project, framework=framework)
        kiro = commands.marker_commit(
            cache=cache, root=project.root, marker=KIRO_MARKER, release=fx.ADOPTION_TARGET_TAG
        )
        with pytest.raises(expected_exception=errors.RefusedError) as caught:
            commands.marker_commit(cache=cache, root=project.root, marker=CLAUDE_MARKER, release=fx.ADOPTION_TARGET_TAG)
        message = caught.value.message
    assert kiro == framework.untagged_commit, f"the Kiro marker naming {framework.untagged_commit} gave {kiro!r} (D3)"
    assert CLAUDE_MARKER in message, f"the refusal of the linked marker does not name {CLAUDE_MARKER}: {message!r}"


# --- AC-5, D5: reading a base ---------------------------------------------------------------------------------------


def test_with_bases_reads_each_base(tmp_path: Path) -> None:
    """Issue #169 AC-5, D5 "Reading a base": in process, over the target's files of a dual project and a lock whose
    `bases` are `BASE_CASES`, `with_bases` gives the tag base of `tool.py` at its moved source path with the older
    release's content, the tag base of the Kiro guide with the Kiro rewrite applied and the marker base with the
    untagged commit's content, each with the recorded source path and otherwise the target's file; no file for the
    marker base whose marker names a commit the target does not contain, nor for the tag base whose release holds no
    blob at the recorded source; and every other file as the target gives it."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = fx.make_adoption_project(tmp_path=tmp_path, trees=DUAL, marker_commit=framework.untagged_commit)
    write_marker(root=project.root, marker=KIRO_MARKER, first_field=framework.commits[fx.ADOPTION_SIDE_TAG])
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        commands = engine.module(name=COMMANDS_MODULE, names=(NAME_WITH_BASES,))
        require_keywords(function=commands.with_bases, names=WITH_BASES_KEYWORDS)
        release_module = engine.module(name=RELEASE_MODULE, names=(NAME_READ_TARGET, NAME_RELEASE_FILE))
        lock_module = engine.module(name=LOCK_MODULE, names=(NAME_LOCK, NAME_BASE))
        require_fields(cls=release_module.ReleaseFile, names=(FIELD_REWRITE,))
        require_fields(cls=lock_module.Lock, names=(FIELD_BASES,))
        cache = adoption_cache(engine=engine, project=project, framework=framework)
        target = release_module.read_target(cache=cache, tag=fx.ADOPTION_TARGET_TAG, trees=DUAL, groups=NO_GROUP).files
        lock = based_lock(lock_module=lock_module, target=target)
        given = list(commands.with_bases(cache=cache, lock=lock, files=target, root=project.root))
    unread = sorted({case.path for case in BASE_CASES} - {file.install_path for file in target})
    assert unread == [], f"the target installs no file at the based paths {unread} in a dual project"
    failures = with_bases_failures(given=given, expected=expected_with_bases(target=target))
    assert failures == [], "with_bases (D5):\n" + "\n".join(failures)


# ====================================================================================================================
# Issue #209 task 2.6: the installer runs the setup step (design C3, § Operability; AC-1.1, AC-1.2, AC-4.3, UB-12)
# ====================================================================================================================

# --- The setup step (design C2, C3) ---------------------------------------------------------------------------------
SETUP_HOOKS_MODULE = "setup_hooks"
SETUP_HOOKS_SCRIPT = fx.SCRIPTS_DIR / f"{SETUP_HOOKS_MODULE}{fx.SCRIPT_SUFFIX}"
MISSING_SETUP_HOOKS = f"{SETUP_HOOKS_SCRIPT} is not a file: the setup step is not written yet (issue #209, design C2)"
#: The setup step's command line exits 0 when it is done or skipped (design C2, "The command line").
SETUP_DONE = 0
#: This checkout's root, whose hooks template directory holds the hooks AC-4.3's newer release ships.
CHECKOUT_ROOT = fx.PAYLOAD_ROOT.parents[1]

# --- The git configuration a row owns (issue #209 design § Testing Strategy) ----------------------------------------
VARIABLE_CONFIG_SYSTEM = "GIT_CONFIG_SYSTEM"
VARIABLE_CONFIG_GLOBAL = "GIT_CONFIG_GLOBAL"
VARIABLE_CEILING_DIRECTORIES = "GIT_CEILING_DIRECTORIES"
SYSTEM_CONFIG_NAME = "owned-system.gitconfig"
GLOBAL_CONFIG_NAME = "owned-global.gitconfig"
#: The directory the foreign global `core.hooksPath` names, outside every repository of the row.
FOREIGN_HOOKS_NAME = "foreign-hooks"
EMPTY = b""

# --- core.hooksPath (git-scm.com git-config); `HOOKS_PATH_KEY` and `CONFIG_COMMAND` are the rollback rows' ------------
TRACKED_HOOKS = ".githooks"
SCOPE_GLOBAL = "global"
SCOPE_LOCAL = "local"
#: What `--show-scope` prints between an entry's scope and its value.
SCOPE_SEPARATOR = "\t"
#: The listing: every value of `core.hooksPath` git reads, with its scope, in git's order.
LISTING: Tuple[str, ...] = (CONFIG_COMMAND, "--show-scope", "--get-all", HOOKS_PATH_KEY)
SET_IN_FILE: Tuple[str, ...] = (CONFIG_COMMAND, "--file")
UNSET_LOCAL: Tuple[str, ...] = (CONFIG_COMMAND, "--local", "--unset", HOOKS_PATH_KEY)
UNSET_ALL_LOCAL: Tuple[str, ...] = (CONFIG_COMMAND, "--local", "--unset-all", HOOKS_PATH_KEY)
#: `git config --get-all` for a key that is not set: "Returns error code 1 if key is not present".
CONFIG_KEY_ABSENT = 1
#: `git config --unset-all` for a key that is not set: "you try to unset an option which does not exist (ret=5)".
CONFIG_UNSET_ABSENT = 5
#: The arguments by which a recorded `git config` reads; a `git config` that names none of them writes (UB-12).
CONFIG_READ_FORMS: FrozenSet[str] = frozenset(
    {"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--list", "-l", "get", "list"}
)
CONFIG_FILE_NAME = "config"
#: The lock git takes on `<common>/config` to write it; present, it fails the setup step's write (AC-1.1, AC-1.2).
CONFIG_LOCK_NAME = "config.lock"
#: The copies of `<common>/config` the setup step makes before a write (issue #229 design § Data "The copy"); `plan`
#: and `install --plan-only` make none (issue #229 UB-5).
CONFIG_COPY_PATTERN = "config.framework-backup-*"

# --- The projects of these rows -------------------------------------------------------------------------------------
ENABLED = "enabled"
CONFIG_LOCKED = "config-locked"
PLAN_ONLY_PROJECT = "plan-only"
PLANNED_PROJECT = "planned"
TWIN_PROJECT = "installed-twin"
RUN_PLAN_ONLY = "install --plan-only"
RUN_PLAN = "plan"
RUN_TWIN_INSTALL = "install in the twin project"
#: The runs UB-12 holds to no git config write, and the control run that makes one (AC-1.1).
QUIET_RUNS: Tuple[str, ...] = (RUN_PLAN_ONLY, RUN_PLAN)

# --- AC-4.3's releases (issue #209 design § Operability, "a lock project") ------------------------------------------
BASH_FRAMEWORK_NAME = "bash-hooks-framework"
BASH_PROJECT_NAME = "bash-hooks"
PRE_PUSH_NAME = "pre-push"
PRE_PUSH_SOURCE = f"{fx.GITHOOKS_PREFIX}{PRE_PUSH_NAME}"
#: The hooks every release of these rows ships, by file name.
HOOK_NAMES: FrozenSet[str] = frozenset({Path(fx.PRE_COMMIT_SOURCE).name, PRE_PUSH_NAME})
#: An earlier release's setup script and its source, joined from parts as `framework_installer_fixtures.py` joins its
#: names: `test/test_layout.py` checks every framework path a live file names literally, and issue #209 deletes the
#: template (design C6).
TEMPLATES_PREFIX = "templates/"
SETUP_SCRIPT_NAME = "setup-hooks.sh"
TEMPLATE_SUFFIX = ".template"
SETUP_SCRIPT_SOURCE = f"{TEMPLATES_PREFIX}{SETUP_SCRIPT_NAME}{TEMPLATE_SUFFIX}"
SETUP_SCRIPT_TARGET = f"scripts/{SETUP_SCRIPT_NAME}"
BASH_PRE_COMMIT = b"#!/usr/bin/env bash\n# the bash pre-commit hook of an earlier release\nexit 0\n"
BASH_PRE_PUSH = b"#!/usr/bin/env bash\n# the bash pre-push hook of an earlier release\nexit 0\n"
BASH_SETUP_SCRIPT = b"#!/usr/bin/env bash\ngit config --local core.hooksPath .githooks\n"
CRLF = b"\r\n"


class OwnedGitConfig:
    """The git configuration of one row (issue #209 design § Testing Strategy): `GIT_CONFIG_SYSTEM` and
    `GIT_CONFIG_GLOBAL` at files of its own under `tmp_path`, the global one setting `core.hooksPath` to the absolute
    path, in forward slashes, of a directory outside every repository, and `GIT_CEILING_DIRECTORIES` at
    `tmp_path.parent`, so git never leaves `tmp_path`. `isolate` sets the three for the engine run in process; the
    row's own git calls get them as their child mapping, with no other `GIT_` variable."""

    def __init__(self, *, tmp_path: Path) -> None:
        self.directory = tmp_path
        self.system = tmp_path / SYSTEM_CONFIG_NAME
        self.global_config = tmp_path / GLOBAL_CONFIG_NAME
        self.foreign_hooks = tmp_path / FOREIGN_HOOKS_NAME
        self.foreign = self.foreign_hooks.as_posix()

    def build(self) -> OwnedGitConfig:
        """Both files written empty, the foreign directory made, and the foreign value set in the global file."""
        fx.assert_git_on_path()
        fx.write_bytes(path=self.system, data=EMPTY)
        fx.write_bytes(path=self.global_config, data=EMPTY)
        self.foreign_hooks.mkdir(parents=True, exist_ok=True)
        arguments = [*SET_IN_FILE, str(self.global_config), HOOKS_PATH_KEY, self.foreign]
        completed = self.git(args=arguments, cwd=self.directory)
        assert completed.returncode == fx.GIT_SUCCESS, fx.outcome(completed=completed)
        return self

    def variables(self) -> Dict[str, str]:
        """The three variables, name to value."""
        return {
            VARIABLE_CONFIG_SYSTEM: str(self.system),
            VARIABLE_CONFIG_GLOBAL: str(self.global_config),
            VARIABLE_CEILING_DIRECTORIES: str(self.directory.parent),
        }

    def isolate(self, *, patch: pytest.MonkeyPatch) -> None:
        """The three variables set in this process until `patch` is undone, for the engine run in process."""
        for name, value in self.variables().items():
            patch.setenv(name=name, value=value)

    def run(self, *, argv: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        """`argv` from `cwd` through the real `subprocess.run`: bounded, no input, both streams captured as text, this
        process's environment less every `GIT_` variable plus the three; an overrun fails the test on an assertion."""
        try:
            return fx.REAL_RUN(
                args=list(argv),
                cwd=str(cwd),
                env={**fx.environment_without_git_variables(), **self.variables()},
                capture_output=True,
                encoding=fx.TEXT_ENCODING,
                errors=fx.DECODE_ERRORS,
                stdin=subprocess.DEVNULL,
                timeout=fx.CHILD_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as expired:
            raise AssertionError(f"{list(argv)} in {cwd} did not end within {fx.CHILD_TIMEOUT_SECONDS} s") from expired

    def git(self, *, args: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        """One git command of the row in `cwd`, with no `-c` of the fixtures; its status is the caller's to judge."""
        return self.run(argv=[fx.GIT_PROGRAM, *args], cwd=cwd)

    def listing(self, *, cwd: Path) -> List[Tuple[str, str]]:
        """Each `core.hooksPath` git reads in `cwd` as its scope and its value, in git's order; [] when none is set."""
        completed = self.git(args=LISTING, cwd=cwd)
        if completed.returncode == CONFIG_KEY_ABSENT and not completed.stdout:
            return []
        assert completed.returncode == fx.GIT_SUCCESS, fx.outcome(completed=completed)
        entries: List[Tuple[str, str]] = []
        for line in completed.stdout.splitlines():
            scope, separator, value = line.partition(SCOPE_SEPARATOR)  # str.partition takes its separator positionally
            assert separator, f"{line!r} is not <scope> TAB <value>; {fx.outcome(completed=completed)}"
            entries.append((scope, value))
        return entries

    def foreign_listing(self) -> List[Tuple[str, str]]:
        """The listing of a work tree with no local value: the foreign global value alone."""
        return [(SCOPE_GLOBAL, self.foreign)]

    def enabled_listing(self) -> List[Tuple[str, str]]:
        """The listing after the setup step: the foreign global value still listed, `local .githooks` last."""
        return [*self.foreign_listing(), (SCOPE_LOCAL, TRACKED_HOOKS)]


def common_config(*, project: Any) -> Path:
    """`<common>/config` of `project`, whose git common directory is its `.git` (its linked worktrees share it)."""
    return project.root / fx.GIT_DIR_NAME / CONFIG_FILE_NAME


def lock_common_config(*, project: Any) -> None:
    """`<common>/config.lock` of `project` made, the lock a concurrent writer of its configuration holds, so the next
    write of its local configuration fails."""
    fx.write_bytes(path=project.root / fx.GIT_DIR_NAME / CONFIG_LOCK_NAME, data=EMPTY)


def enabled_problems(*, outcome: Outcome, listing: Sequence[Tuple[str, str]], world: OwnedGitConfig) -> List[str]:
    """Each way a run that wrote a release departs from design C3: an exit other than 0, and a listing that is not the
    foreign global value with `local .githooks` last."""
    problems = [] if outcome.status == EXIT_SUCCESS else [f"exit {outcome.status}, not {EXIT_SUCCESS}"]
    if list(listing) != world.enabled_listing():
        problems.append(f"the listing is {list(listing)}, not {world.enabled_listing()}: no setup step ran")
    return [*problems, outcome.described()] if problems else []


def setup_failure_problems(*, outcome: Outcome, written: Sequence[str], expected: Sequence[str]) -> List[str]:
    """Each way a run whose setup step meets `<common>/config.lock` departs from design C3 "Failure": an exit other
    than 1, written files other than `expected`, which stand, and a written path its reasons do not name."""
    problems = [] if outcome.status == EXIT_ERROR else [f"exit {outcome.status}, not {EXIT_ERROR}"]
    if list(written) != list(expected):
        problems.append(f"the files written are {list(written)}, not {list(expected)}")
    unnamed = [path for path in expected if path not in outcome.log]
    if unnamed:
        problems.append(f"the reasons do not name the written paths {unnamed}")
    return [*problems, outcome.described()] if problems else []


# --- AC-1.1: install runs the setup step ----------------------------------------------------------------------------


def test_install_enables_the_tracked_hooks(tmp_path: Path) -> None:
    """AC-1.1, issue #209 design C3: with a foreign global `core.hooksPath`, `install` exits 0 and the listing ends with
    `local .githooks`, the foreign value still listed; with `<common>/config.lock` present, the setup step's write fails
    after the file writes, so `install` exits 1, the files it wrote standing and its reasons naming every one."""
    world = OwnedGitConfig(tmp_path=tmp_path).build()
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    projects = {name: fx.make_project(tmp_path=tmp_path, trees=DUAL, name=name) for name in (ENABLED, CONFIG_LOCKED)}
    locked = projects[CONFIG_LOCKED]
    lock_common_config(project=locked)
    listed = {name: world.listing(cwd=project.root) for name, project in projects.items()}
    assert listed == dict.fromkeys(projects, world.foreign_listing()), f"the listing before install: {listed}"
    before = fx.snapshot(root=locked.root)
    arguments = install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        engine = load_engine(patch=patch)
        outcomes = {name: engine.run(root=project.root, arguments=arguments) for name, project in projects.items()}
    files = expected_files(tag=fx.OLDER_TAG, trees=DUAL, groups=GITHUB_GROUP)
    failures = {
        ENABLED: enabled_problems(
            outcome=outcomes[ENABLED], listing=world.listing(cwd=projects[ENABLED].root), world=world
        ),
        CONFIG_LOCKED: setup_failure_problems(
            outcome=outcomes[CONFIG_LOCKED],
            written=written_paths(before=before, after=fx.snapshot(root=locked.root)),
            expected=sorted({*files, *LOCK_FILES, *marker_paths(trees=DUAL)}),
        ),
    }
    assert failures == {ENABLED: [], CONFIG_LOCKED: []}, f"install does not run the setup step (AC-1.1): {failures}"


# --- AC-1.2: apply runs the setup step ------------------------------------------------------------------------------


def update_worktree_without_local_value(
    *, engine: Engine, world: OwnedGitConfig, tmp_path: Path, framework: Any, name: str
) -> Tuple[Any, Path]:
    """`installed_project`'s project `name` with its local `core.hooksPath` unset where it holds one, and its new
    worktree on `framework-update-<newer tag>`."""
    project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name=name)
    unset = world.git(args=UNSET_ALL_LOCAL, cwd=project.root)
    assert unset.returncode in (fx.GIT_SUCCESS, CONFIG_UNSET_ABSENT), fx.outcome(completed=unset)
    worktree = add_worktree(project=project, tmp_path=tmp_path, name=f"{name}-update", branch=UPDATE_BRANCH)
    return project, worktree


def test_apply_enables_the_tracked_hooks(tmp_path: Path) -> None:
    """AC-1.2, issue #209 design C3: in an update worktree of a project whose local `core.hooksPath` is unset, with a
    foreign global value, `apply` exits 0 and the listing ends with `local .githooks`, the foreign value still listed;
    with `<common>/config.lock` present, `apply` exits 1, the files it wrote standing and its reasons naming every
    one."""
    world = OwnedGitConfig(tmp_path=tmp_path).build()
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    arguments = apply_arguments(tag=fx.NEWER_TAG, source=framework.url)
    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        engine = load_update_engine(patch=patch)
        prepared = {
            name: update_worktree_without_local_value(
                engine=engine, world=world, tmp_path=tmp_path, framework=framework, name=name
            )
            for name in (ENABLED, CONFIG_LOCKED)
        }
        worktrees = {name: worktree for name, (_, worktree) in prepared.items()}
        lock_common_config(project=prepared[CONFIG_LOCKED][0])
        listed = {name: world.listing(cwd=worktree) for name, worktree in worktrees.items()}
        assert listed == dict.fromkeys(worktrees, world.foreign_listing()), f"the listing before apply: {listed}"
        before = fx.snapshot(root=worktrees[CONFIG_LOCKED])
        outcomes = {name: engine.run(root=worktree, arguments=arguments) for name, worktree in worktrees.items()}
    failures = {
        ENABLED: enabled_problems(
            outcome=outcomes[ENABLED], listing=world.listing(cwd=worktrees[ENABLED]), world=world
        ),
        CONFIG_LOCKED: setup_failure_problems(
            outcome=outcomes[CONFIG_LOCKED],
            written=written_paths(before=before, after=fx.snapshot(root=worktrees[CONFIG_LOCKED])),
            expected=sorted({*UNEDITED_PLAN[REPLACE], *UNEDITED_PLAN[ADD], *LOCK_FILES}),
        ),
    }
    assert failures == {ENABLED: [], CONFIG_LOCKED: []}, f"apply does not run the setup step (AC-1.2): {failures}"


# --- AC-4.3: the update of a project installed with the bash hooks --------------------------------------------------

BASH_WORKTREE_NAME = f"{BASH_PROJECT_NAME}-update"


def files_by_name(*, directory: Path) -> Dict[str, bytes]:
    """Each file directly in `directory`, by its name, to its bytes; {} when `directory` is not a directory."""
    if not directory.is_dir():
        return {}
    return {path.name: path.read_bytes() for path in sorted(directory.iterdir()) if path.is_file()}


def checkout_hooks() -> Dict[str, bytes]:
    """This checkout's hooks template directory, file name to bytes: both hooks, neither holding CR LF, which a release
    refuses (issue #168 design D11)."""
    directory = CHECKOUT_ROOT / fx.GITHOOKS_PREFIX
    hooks = files_by_name(directory=directory)
    assert HOOK_NAMES <= set(hooks), f"{directory} holds {sorted(hooks)}, not every one of {sorted(HOOK_NAMES)}"
    with_crlf = sorted(name for name, data in hooks.items() if CRLF in data)
    assert with_crlf == [], f"{with_crlf} in {directory} hold CR LF, which a release refuses (design D11)"
    return hooks


def bash_hooks_release() -> Any:
    """The older release as an earlier framework release shipped it: bash hooks in the hooks template directory and a
    shared row that installs the setup script from its template."""
    layout = fx.fixture_layout()
    layout[fx.FIELD_ROWS].append(
        {fx.FIELD_SOURCE: SETUP_SCRIPT_SOURCE, fx.FIELD_TARGET: SETUP_SCRIPT_TARGET, fx.FIELD_TREE: fx.TREE_SHARED}
    )
    files = {
        **fx.OLDER_RELEASE.files,
        fx.LAYOUT_PATH: fx.layout_bytes(layout=layout),
        fx.PRE_COMMIT_SOURCE: BASH_PRE_COMMIT,
        PRE_PUSH_SOURCE: BASH_PRE_PUSH,
        SETUP_SCRIPT_SOURCE: BASH_SETUP_SCRIPT,
    }
    return fx.Release(tag=fx.OLDER_TAG, files=MappingProxyType(files), executable=fx.EXECUTABLE_SOURCES)


def checkout_hooks_release(*, hooks: Mapping[str, bytes]) -> Any:
    """The newer release, shipping `hooks` (file name to bytes) in the hooks template directory, with the fixture
    layout, which has no row for the setup script."""
    shipped = {f"{fx.GITHOOKS_PREFIX}{name}": data for name, data in hooks.items()}
    files = {**fx.NEWER_RELEASE.files, **shipped}
    return fx.Release(tag=fx.NEWER_TAG, files=MappingProxyType(files), executable=fx.EXECUTABLE_SOURCES)


def test_update_replaces_the_bash_hooks(tmp_path: Path) -> None:
    """AC-4.3, issue #209 design § Operability "Release and promotion": a project installed from a release with bash
    hooks and a setup-script row, and committed, lists no `local` entry once the local value `install` set is unset;
    `python <checkout>/src/payload/scripts/setup_hooks.py`, run in the update worktree as `prompts/update.txt` step 3
    runs it, ends the listing with `local .githooks`; `apply` of a release with this checkout's hooks then leaves their
    bytes in `.githooks/`, no `scripts/setup-hooks.sh`, and the listing still ending with `local .githooks`."""
    hooks = checkout_hooks()
    world = OwnedGitConfig(tmp_path=tmp_path).build()
    releases = (bash_hooks_release(), checkout_hooks_release(hooks=hooks))
    framework = fx.make_framework(tmp_path=tmp_path, releases=releases, name=BASH_FRAMEWORK_NAME)
    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name=BASH_PROJECT_NAME)
        assert (project.root / SETUP_SCRIPT_TARGET).is_file(), f"the earlier release installed no {SETUP_SCRIPT_TARGET}"
        unset = world.git(args=UNSET_LOCAL, cwd=project.root)
        assert unset.returncode == fx.GIT_SUCCESS, (
            f"install set no local {HOOKS_PATH_KEY} to unset (AC-1.1): {fx.outcome(completed=unset)}"
        )
        unset_listing = world.listing(cwd=project.root)
        assert [entry for entry in unset_listing if entry[0] == SCOPE_LOCAL] == [], f"after the unset: {unset_listing}"
        worktree = add_worktree(project=project, tmp_path=tmp_path, name=BASH_WORKTREE_NAME, branch=UPDATE_BRANCH)
        assert SETUP_HOOKS_SCRIPT.is_file(), MISSING_SETUP_HOOKS
        setup = world.run(argv=[sys.executable, str(SETUP_HOOKS_SCRIPT)], cwd=worktree)
        set_listing = world.listing(cwd=worktree)
        applied = engine.run(root=worktree, arguments=apply_arguments(tag=fx.NEWER_TAG, source=framework.url))
    assert setup.returncode == SETUP_DONE, f"update.txt step 3's setup step: {fx.outcome(completed=setup)}"
    assert set_listing == world.enabled_listing(), f"the listing after the setup step: {set_listing}"
    assert applied.status == EXIT_SUCCESS, f"apply: {applied.described()}"
    installed = files_by_name(directory=worktree / fx.GITHOOKS_TARGET)
    different = sorted(name for name in {*installed, *hooks} if installed.get(name) != hooks.get(name))
    assert different == [], f".githooks/ does not hold this checkout's hooks with their bytes: {different} differ"
    assert not (worktree / SETUP_SCRIPT_TARGET).exists(), f"apply left {SETUP_SCRIPT_TARGET} in the worktree (AC-4.3)"
    final = world.listing(cwd=worktree)
    assert final == world.enabled_listing(), f"the listing after apply: {final}"


# --- UB-12: plan and install --plan-only write no git config --------------------------------------------------------


def config_writes(*, record: Any) -> List[List[str]]:
    """Every recorded git process of the subcommand `config` that names none of `CONFIG_READ_FORMS`: a write."""
    return [
        call.argv
        for call in record.git_commands(command=CONFIG_COMMAND)
        if CONFIG_READ_FORMS.isdisjoint(call.git.arguments)
    ]


@dataclass(frozen=True)
class ConfigRun:
    """One run of UB-12's row: its outcome, whether it changed `<common>/config`, each `config` write it started,
    and the name of every `CONFIG_COPY_PATTERN` file in the common directory after it."""

    outcome: Outcome
    changed: bool
    writes: Tuple[Tuple[str, ...], ...]
    copies: Tuple[str, ...]


def config_copies(*, config: Path) -> Tuple[str, ...]:
    """The sorted names of the `CONFIG_COPY_PATTERN` files beside `config`, in the git common directory."""
    return tuple(sorted(path.name for path in config.parent.glob(pattern=CONFIG_COPY_PATTERN)))


def config_run(*, engine: Engine, project: Any, arguments: Sequence[str]) -> ConfigRun:
    """`arguments` run in process from `project`'s root, under the process recorder."""
    config = common_config(project=project)
    before = config.read_bytes()
    with fx.recording_processes() as record:
        outcome = engine.run(root=project.root, arguments=arguments)
    writes = tuple(tuple(argv) for argv in config_writes(record=record))
    return ConfigRun(
        outcome=outcome,
        changed=config.read_bytes() != before,
        writes=writes,
        copies=config_copies(config=config),
    )


def test_plan_and_plan_only_write_no_git_config(tmp_path: Path) -> None:
    """UB-12, issue #209 design C3 "What stays clean": `install --plan-only` and `plan` leave `<common>/config`
    unchanged and start no `git config` that writes; a real `install` in a twin project, the control, shows that the
    same oracle sees the write the setup step makes (AC-1.1), so its silence for the other two is no blind spot.
    Issue #229 UB-5: neither leaves a `config.framework-backup-*` copy in the common directory."""
    world = OwnedGitConfig(tmp_path=tmp_path).build()
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    fresh = {
        name: fx.make_project(tmp_path=tmp_path, trees=DUAL, name=name) for name in (PLAN_ONLY_PROJECT, TWIN_PROJECT)
    }
    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        engine = load_update_engine(patch=patch)
        planned = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name=PLANNED_PROJECT)
        install = install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
        runs = (
            (RUN_PLAN_ONLY, fresh[PLAN_ONLY_PROJECT], [*install, OPTION_PLAN_ONLY]),
            (RUN_PLAN, planned, plan_arguments(tag=fx.NEWER_TAG, source=framework.url)),
            (RUN_TWIN_INSTALL, fresh[TWIN_PROJECT], install),
        )
        observed = {
            name: config_run(engine=engine, project=project, arguments=arguments) for name, project, arguments in runs
        }
    details = {name: run.outcome.described() for name, run in observed.items()}
    statuses = {name: run.outcome.status for name, run in observed.items()}
    assert statuses == dict.fromkeys(observed, EXIT_SUCCESS), f"runs that did not succeed: {details}"
    quiet = {name: (observed[name].changed, observed[name].writes) for name in QUIET_RUNS}
    assert quiet == dict.fromkeys(QUIET_RUNS, (False, ())), f"git config written (UB-12), (changed, writes): {quiet}"
    copies = {name: observed[name].copies for name in QUIET_RUNS}
    assert copies == dict.fromkeys(QUIET_RUNS, ()), (
        f"{CONFIG_COPY_PATTERN} in the common directory (#229 UB-5): {copies}"
    )
    control = observed[RUN_TWIN_INSTALL]
    assert control.changed and control.writes, (
        "install in the twin project wrote no git config, so this oracle is not shown to see a write (AC-1.1): "
        f"<common>/config changed {control.changed}, writes {list(control.writes)}"
    )


# ====================================================================================================================
# Issue #229 task 2.2: install fails where no candidate works (design § Testing Strategy AC-3.1, C2, C4)
# ====================================================================================================================

# --- The selection's seams and candidates (issue #229 design C2) ---------------------------------------------------
NAME_LOOKUP_COMMAND = "lookup_command"
NAME_RUN_PROBE = "run_probe"
NAME_HOOK_COMMANDS = "HOOK_COMMANDS"
#: The names of `setup_hooks` the row reads: the two seams it replaces, then the candidates they answer for.
SELECTION_NAMES: Tuple[str, ...] = (NAME_LOOKUP_COMMAND, NAME_RUN_PROBE, NAME_HOOK_COMMANDS)
#: The keywords each seam takes (design C2: `lookup_command` is bound to `find_command(*, name, search_path, windows)`,
#: and `run_probe(*, program)`), so the fakes are called as the real seams are.
SEAM_KEYWORDS: Mapping[str, Tuple[str, ...]] = {
    NAME_LOOKUP_COMMAND: ("name", "search_path", "windows"),
    NAME_RUN_PROBE: ("program",),
}
NO_CANDIDATE_PROJECT = "no-candidate"
FAKE_COMMANDS_NAME = "fake-commands"
#: The only argument of the `OSError` the fake `run_probe` raises: its `strerror` is None, so its reason is this text.
FAKE_START_REASON = "this fake candidate cannot start"
#: The `did` of the fakes' two outcomes in design C2's `probe` table, and a candidate's reason (§ Error handling).
DID_NOT_FOUND = "not found on PATH"
DID_COULD_NOT_START = "{path} could not start: {reason}"
CANDIDATE_REASON = "{name}: {did}"


class UnworkingCandidates:
    """Fakes of `setup_hooks.lookup_command` and `setup_hooks.run_probe` under which no candidate is working (issue #229
    design C2), answering per name with no process started and no Python of this host asked: the candidates at even
    positions of `HOOK_COMMANDS` are found nowhere, those at odd positions at a path of their own under `directory`,
    which `run_probe` cannot start, so the reasons hold both of the fakes' `did` texts."""

    def __init__(self, *, candidates: Sequence[str], directory: Path) -> None:
        self.paths: Dict[str, Optional[str]] = {
            name: None if position % 2 == 0 else str(directory / name) for position, name in enumerate(candidates)
        }

    def lookup_command(self, *, name: str, search_path: str, windows: bool) -> Optional[str]:
        """The fake path of `name`, or None where it is found nowhere."""
        return self.paths.get(name)

    def run_probe(self, *, program: Any) -> NoReturn:
        """A start that fails as a program that cannot start fails: an `OSError`."""
        raise OSError(FAKE_START_REASON)

    def did(self, *, name: str) -> str:
        """What the `probe` table says candidate `name` did under these fakes."""
        path = self.paths[name]
        return DID_NOT_FOUND if path is None else DID_COULD_NOT_START.format(path=path, reason=FAKE_START_REASON)

    def reasons(self) -> List[str]:
        """`<name>: <did>` for each candidate, in the order of `HOOK_COMMANDS`."""
        return [CANDIDATE_REASON.format(name=name, did=self.did(name=name)) for name in self.paths]


def no_candidate_problems(*, outcome: Outcome, reasons: Sequence[str], before: bytes, config: Path) -> List[str]:
    """Each way an `install` whose selection finds no working candidate departs from issue #229 AC-3.1: an exit other
    than 1, a candidate's `<name>: <did>` its reasons do not name, a `<common>/config` other than `before`, and a
    `config.framework-backup-*` copy beside it, either of which is a write before the selection failed."""
    problems = [] if outcome.status == EXIT_ERROR else [f"exit {outcome.status}, not {EXIT_ERROR}"]
    unnamed = [reason for reason in reasons if reason not in outcome.log]
    if unnamed:
        problems.append(f"the reasons do not name {unnamed}")
    if config.read_bytes() != before:
        problems.append(f"{config} changed: a write ran before the selection failed")
    copies = config_copies(config=config)
    if copies:
        problems.append(f"{list(copies)} beside {config}: a write was prepared before the selection failed")
    return [*problems, outcome.described()] if problems else []


def test_install_fails_where_no_candidate_works(tmp_path: Path) -> None:
    """Issue #229 AC-3.1, design § Testing Strategy and C4: with the sibling `setup_hooks`'s `lookup_command` and
    `run_probe` replaced by `UnworkingCandidates`, `install` in process exits 1, its reasons naming each candidate of
    `HOOK_COMMANDS` and what it did, `<name>: <did>` in the `probe` table's words for the fakes' outcomes;
    `<common>/config` keeps its bytes and no copy is beside it, because `enable` selects before any write of the config
    file or the record. `install` runs the setup step inside `naming_written`, so its reasons are the error's message,
    which joins the candidates' reasons, then one `written:` line per path; each reason is judged within them. `apply`
    runs the same `enable_tracked_hooks`, whose failure `test_apply_enables_the_tracked_hooks`'s locked case shows
    failing `apply`."""
    world = OwnedGitConfig(tmp_path=tmp_path).build()
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL, name=NO_CANDIDATE_PROJECT)
    config = common_config(project=project)
    before = config.read_bytes()
    arguments = install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        engine = load_engine(patch=patch)
        setup = engine.sibling(name=SETUP_HOOKS_MODULE)
        missing = [name for name in SELECTION_NAMES if not hasattr(setup, name)]
        assert missing == [], f"setup_hooks defines no {missing}: issue #229 design C2's seams are not written yet"
        for seam, keywords in SEAM_KEYWORDS.items():
            require_keywords(function=getattr(setup, seam), names=keywords)
        candidates = tuple(setup.HOOK_COMMANDS)
        assert candidates, "setup_hooks.HOOK_COMMANDS is empty: there is no candidate to try (issue #229 design C2)"
        fakes = UnworkingCandidates(candidates=candidates, directory=tmp_path / FAKE_COMMANDS_NAME)
        patch.setattr(target=setup, name=NAME_LOOKUP_COMMAND, value=fakes.lookup_command)
        patch.setattr(target=setup, name=NAME_RUN_PROBE, value=fakes.run_probe)
        outcome = engine.run(root=project.root, arguments=arguments)
    failures = no_candidate_problems(outcome=outcome, reasons=fakes.reasons(), before=before, config=config)
    assert failures == [], f"install where no candidate works (issue #229 AC-3.1): {failures}"
