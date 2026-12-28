# Requirements — installer engine (issue #168)

## Overview

Today an agent installs and updates the framework by following `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`
and `prompts/update.txt` `## Task`, copying files out of an export of a framework clone. This change adds the
installer engine: a standard-library command under `src/payload/scripts/` with the verbs `install`, `plan`, `apply`,
`verify` and `status`. It installs a release into a project and records it in a committed lock, checks the project's
framework files against the lock, and plans an update to a newer release and applies it in the update worktree.
Project CI runs `verify --offline`. The update run (`prompts/update.txt`, the orchestrator's `## UPDATE`) calls `plan`
and `apply`. An end-to-end check that CI runs on Ubuntu and Windows covers install and update.

Out of scope: ownership classes, three-way merge, overlays and the paths gate itself (#170); adoption of an existing
installation (#169); the rollback hold (#171); signature checks and rings (not built, per the operator's answers in
`docs/reports/framework-self-update-coordination-2026-12-20.md`, "The remaining questions"); retiring the setup and
update prompts.

## Glossary

- **Engine**: the command this change adds. The criteria refer to it by its verbs.
- **Framework source**: the framework repository a project installs from, named by a URL or a local path. For a
  project that has recorded it, this is the `update.source_url` setting (`KEY_UPDATE_SOURCE_URL` in
  `src/payload/scripts/framework_settings.py`).
- **Release tag**: a tag name that `RELEASE_TAG_RE` in `src/payload/scripts/framework_update_check.py` matches in
  full (`vYYYY.MM.DD[.N]`). Release tags are ordered by `release_tag_key`.
- **Release**: the framework tree at the commit of a release tag that is an ancestor of the framework source's `main`.
- **Bare cache**: a bare repository with no working tree. It holds objects fetched from the framework source and is
  never checked out.
- **Isolated git call**: a git process the engine starts with `-c credential.helper=`. The engine reads no
  environment variable and nothing under `credentials/` for it, and it never contacts the project's remote.
- **Client tree**: `.claude/` (Claude) or `.kiro/` (Kiro) at the project root. A client tree is present when that
  directory exists.
- **Claude layout**: the release files `prompts/setup-claude.txt` installs under `.claude/`, at the paths the `.claude/`
  rows of `LAYOUT` in `scripts/toolchain_manifest.py` map them to.
- **Kiro layout**: the release files `prompts/setup-kiro.txt` PART 8A installs under `.kiro/`:
  - `clients/kiro/agents/` into `.kiro/agents/`
  - `src/hooks/` into `.kiro/hooks-bin/`
  - `clients/kiro/prompts/` into `.kiro/prompts/`
  - the `clients/common/` phase fragments and docs into `.kiro/specs/_workflow/phases/` and `.kiro/docs/`, with that
    part's `.claude/` to `.kiro/` path rewrite applied
- **Shared files**: the release files the setup prompts install outside the client trees (the project scripts,
  `.githooks/`, `docs/`), at the paths the rows of `LAYOUT` that do not target `.claude/` map them to.
- **Framework file**: a project file the engine installs from a release. It is either a shared file or a file of the
  layout of a present client tree.
- **Installed content**: the bytes the engine writes at a framework file's path. For a Kiro file that is installed
  through the path rewrite, these are the rewritten bytes.
- **Lock**: the engine's committed record of a project's installation. It holds the release tag, each framework file's
  install path and its source path in the release, the paths left to the update run's merge (AC-5.2), and the checksum
  file.
- **Checksum file**: a text file in the untagged `sha256sum` format, with one line per framework file. Each line holds
  the SHA-256 digest of the file's installed content, a space, a mode flag, and the file's install path (GNU coreutils,
  "cksum output modes", https://www.gnu.org/software/coreutils/manual/html_node/cksum-output-modes.html). The digest is
  taken over the content with each CRLF read as LF, the reading `normalised` in `test/test_toolchain_integrity.py`
  makes.
- **Differs**: a file's content, with each CRLF read as LF, does not match its digest in the checksum file.
- **Marker**: `.claude/FRAMEWORK_COMMIT` or `.kiro/FRAMEWORK_COMMIT` (`MARKER_PATHS` in `framework_update_check.py`).
- **Update worktree**: the git worktree in which `prompts/update.txt` `## Task` step 3 isolates an update. In an update
  run, it is on the branch `framework-update-<tag>` that `framework_update_issue.py take` pushed.
- **Clean**: `git status --porcelain` prints nothing for the working tree: no path is modified, staged or untracked.

## Requirement 1 — Install a release into a project

**User story:** As an operator, I want one command to install a framework release into a Claude, Kiro or dual
project, so that the installation is recorded and checkable from the first commit.

- AC-1.1 WHEN `install` runs for a release in a project with no lock and at least one present client tree, the engine
  SHALL write:
  - the shared files;
  - the Claude layout, where `.claude/` is present;
  - the Kiro layout, where `.kiro/` is present;
  - the lock for that release.

  Each file holds its installed content.
- AC-1.2 WHERE `.kiro/` is present and `.claude/` is not, `install` SHALL write no path under `.claude/`. WHERE
  `.claude/` is present and `.kiro/` is not, it SHALL write no path under `.kiro/`.
- AC-1.3 WHEN `install` writes the lock, the engine SHALL write the marker of each present client tree. The marker is
  one line `<sha> <date> <tag>` (UB-2) whose `<sha>` is the release's commit and whose `<tag>` is its release tag.
- AC-1.4 WHEN `install --plan-only` runs, the engine SHALL print every path that `install` would write, and SHALL leave
  every path outside the bare cache unchanged: it writes no file, no lock and no marker.
- AC-1.5 IF a lock exists, or no client tree is present, THEN `install` SHALL refuse and write nothing.
- AC-1.6 IF the tag that `install` is given does not name a release, THEN `install` SHALL refuse for the same reasons
  `plan` refuses (AC-4.1, AC-4.2), and SHALL write nothing.
- AC-1.7 WHEN `install` reads the framework source's tags or fetches a release into the bare cache, every git process
  it starts SHALL be an isolated git call: `-c credential.helper=`, no environment variable, nothing read from
  `credentials/`, never the project's remote.

## Requirement 2 — The lock

**User story:** As a maintainer, I want the lock to record exactly what was installed, so that a script can tell an
untouched framework file from a changed one.

- AC-2.1 The lock SHALL record the release tag, and for each framework file its install path and its source path in
  the release.
- AC-2.2 The checksum file SHALL hold exactly one line per framework file the lock records, and no other line.
- AC-2.3 WHEN `sha256sum --check` reads the checksum file at the project root of an LF checkout in which no framework
  file is missing or differs, it SHALL report every line `OK`.
- AC-2.4 The lock and the checksum file SHALL be text files that the project commits. They SHALL hold no credential
  and no URL user information.

## Requirement 3 — Framework objects come only from the bare cache

**User story:** As a maintainer, I want the engine to read the framework only from a bare cache through stdin object
names, so that it behaves the same under Git Bash on Windows as on POSIX and never depends on a checkout.

- AC-3.1 The engine SHALL read every framework object (file content and tree listing) from the bare cache. It SHALL
  pass each `<tag>:<path>` object name on the standard input of the git process and never as a command-line
  argument.
- AC-3.2 The engine SHALL never create a working tree of the bare cache, and SHALL never read framework content from
  a checkout or a working tree of the framework.
- AC-3.3 WHEN the bare cache lacks a release the engine needs, the engine SHALL fetch that release's tag into the
  bare cache from the framework source only.
- AC-3.4 Every git process the engine starts SHALL be an isolated git call: `-c credential.helper=`, no environment
  variable read, nothing read from `credentials/`, never the project's remote. A git-redirecting variable in the
  engine's own environment (one that `isolated_git_env()` in `framework_settings.py` removes) SHALL NOT change which
  repository a git call reads.
- AC-3.5 For the same release and the same client trees, the engine SHALL install the same installed content and
  write the same checksum file on Windows and on POSIX.

## Requirement 4 — Plan an update

**User story:** As the update run, I want a per-file plan for a target release, so that untouched files are replaced by
a script and only changed files are left to the merge.

- AC-4.1 IF the tag that `plan --release <tag>` is given is not a release tag, THEN the engine SHALL refuse, naming the
  tag.
- AC-4.2 IF the tag's commit is not an ancestor of the framework source's `main` as fetched into the bare cache, THEN
  the engine SHALL refuse, naming the tag.
- AC-4.3 IF the tag orders before the lock's release tag by `release_tag_key`, THEN the engine SHALL refuse, naming
  both tags. An equal tag SHALL NOT be refused.
- AC-4.4 IF the project has no lock, THEN `plan` SHALL refuse.
- AC-4.5 WHEN `plan` does not refuse, the engine SHALL print every path it names, each with exactly one of these
  categories:
  - `replace`: the lock records the path, the file does not differ, and the target release's installed content for
    the path is different.
  - `add`: the target release has a framework file at a path the lock does not record, and the project has no file
    at that path.
  - `remove`: the lock records the path, the file does not differ, and the target release has no framework file at
    the path.
  - `changed since install`: the lock records the path and the file differs or is missing; or the target release adds
    the path and the project already holds a file there. This applies whatever the target release holds for the path.
- AC-4.6 A path whose file does not differ and whose installed content the target release keeps SHALL appear in no
  category.
- AC-4.7 `plan` SHALL write no project file, no lock and no marker.
- AC-4.8 Every git process `plan` starts SHALL be an isolated git call: `-c credential.helper=`, no environment
  variable, nothing read from `credentials/`, never the project's remote.

## Requirement 5 — Apply a plan in the update worktree

**User story:** As the update run, I want the planned files written for me in the update worktree, so that the commit,
the push and the merge stay with the run that owns them.

- AC-5.1 WHEN `apply` runs for a release in a clean working tree on the branch `framework-update-<tag>` of that
  release, the engine SHALL:
  - write every `replace` and `add` path with the target release's installed content;
  - delete every `remove` path;
  - leave every `changed since install` path byte-for-byte as it was;
  - write the lock for the target release.

  These are the paths `plan --release <tag>` names for the same project state.
- AC-5.2 The lock that `apply` writes SHALL record every framework file of the target release with the digest of the
  target release's installed content. It SHALL record each of these files that `plan` named `changed since install` as
  left to the update run's merge; its recorded digest is the base the next update merges from.
- AC-5.3 IF the working tree is not clean, or its branch is the default branch, or its branch is a
  `framework-update-<tag>` branch of another release, THEN `apply` SHALL refuse and write nothing. The design decides
  whether `apply` also accepts the branch of a hand run (`framework-update-<YYYYMMDD>[-N]`, `prompts/update.txt`
  `## Task` step 3); either answer satisfies this requirement.
- AC-5.4 `apply` SHALL NOT commit, push, or contact the project's remote. Every git process it starts SHALL be an
  isolated git call: `-c credential.helper=`, no environment variable, nothing read from `credentials/`, never the
  project's remote.
- AC-5.5 IF `apply` meets an error after it has started writing, THEN the engine SHALL exit with the error status and
  name every path it has already written.

## Requirement 6 — Verify a project against its lock

**User story:** As a project's CI, I want an offline check that names every framework file that has drifted, so that a
hand edit or a lost file is caught before merge, while the files an update left to its merge are not.

- AC-6.1 WHEN `verify --offline` runs in a project with a lock, the engine SHALL check every framework file the lock
  records:
  - It SHALL list every path the lock records as left to the update run's merge that is missing or differs, apart from
    drift. Such a path alone SHALL NOT cause the drift status.
  - It SHALL exit with the drift status, naming every other path that is missing or differs, or with the success
    status when no other path is missing or differs.
- AC-6.2 `verify --offline` SHALL open no network connection, and SHALL read neither the bare cache nor the framework
  source. It reads only the lock and the project's files.
- AC-6.3 A file that matches its digest except for CRLF line endings SHALL NOT be named.
- AC-6.4 WHEN `verify` runs without `--offline`, the engine SHALL also check each lock entry against its source at the
  lock's release, read from the bare cache, and SHALL name every entry whose recorded digest is not the digest of that
  release's installed content. Every git process it starts SHALL be an isolated git call: `-c credential.helper=`, no
  environment variable, nothing read from `credentials/`, never the project's remote.
- AC-6.5 IF the project has no lock, THEN `verify` SHALL report that no lock exists, with the no-lock status.

## Requirement 7 — Report the installed release and its files

**User story:** As the paths gate (#170) and as an operator, I want the installed release and the list of framework
files, so that a gate can tell a framework file from a project file without parsing the lock itself.

- AC-7.1 WHEN `status` runs in a project with a lock, the engine SHALL print the lock's release tag and every install
  path the lock records, one path per line.
- AC-7.2 `status` SHALL read only the lock. It starts no git process and opens no network connection.
- AC-7.3 IF the project has no lock, THEN `status` SHALL report that no lock exists, with the no-lock status.

## Requirement 8 — Project CI runs `verify --offline`

**User story:** As a maintainer, I want every project's pre-merge pipeline to check its framework files, so that drift
is visible on the change that causes it.

- AC-8.1 The pre-merge pipeline the framework ships to projects SHALL run `verify --offline` on every pipeline run for a
  pull request or merge request, in the no-fail-fast shape that PART 7 requires. This pipeline is:
  - the GitHub Actions and GitLab CI that PART 7 of `prompts/setup-claude.txt` and of `prompts/setup-kiro.txt` writes;
  - any `templates/ci/` template that runs a project's pre-merge checks.
- AC-8.2 WHEN `verify --offline` exits with the drift status, the pipeline SHALL fail, and its log SHALL name the
  paths. WHEN `verify --offline` exits with the success status while it lists paths left to the update run's merge, or
  with the no-lock status, the pipeline SHALL NOT fail on that alone.

## Requirement 9 — The update run calls `plan` and `apply`

**User story:** As the update run, I want the prompt and the orchestrator to drive the engine, so that only files
changed since install reach the prose merge.

- AC-9.1 WHERE the project has a lock, `prompts/update.txt` `## Task` SHALL direct the update run as follows:
  - run `plan --release <tag>` for the release step 1 pinned, in place of step 4's inventory;
  - use the plan's output as the delta table that goes into the PR;
  - run `apply` in the update worktree in place of copying the paths the plan names `replace`, `add` and `remove`.
- AC-9.2 WHERE the project has a lock, `prompts/update.txt` `## Task` SHALL direct the update run to merge each path the
  plan names `changed since install` per step 5.
- AC-9.3 WHERE the project has no lock, `prompts/update.txt` `## Task` steps 4 and 5 SHALL direct the update run as they
  do today.
- AC-9.4 The `## UPDATE` section of `clients/claude/agents/issue-work-orchestrator.md` and of
  `clients/kiro/agents/issue-work-orchestrator.md` SHALL name the `plan --release <tag>` and `apply` calls in the update
  worktree for a project with a lock.

## Requirement 10 — Exit statuses

**User story:** As a caller (CI, the update run, a gate), I want each outcome to have its own exit status, so that I
can branch on the status without parsing text.

- AC-10.1 Each verb SHALL exit with the success status when it completes, except that `verify` SHALL exit with the
  status AC-6.1 and AC-10.2 give its result. It SHALL exit with a non-zero status and print the reason when it refuses
  or meets an error.
- AC-10.2 `verify` SHALL use these statuses, each distinct from the others: success, drift, no lock, error.
- AC-10.3 A refusal SHALL leave every project file, the lock and every marker as they were.

## Requirement 11 — End-to-end check

**User story:** As a maintainer, I want CI to install and update real temporary projects on Ubuntu and Windows, so that
the engine is proven through its command line on both platforms without a person.

- AC-11.1 A script under `test/e2e_installer/` (path amended by DL-011) SHALL create, inside a temporary directory,
  these repositories:
  - a local bare framework repository whose `main` carries an older and a newer release tag;
  - a Claude-only, a Kiro-only and a dual temporary project, each with an `origin` remote that any contact would
    fail on.
- AC-11.2 For each temporary project, the script SHALL run, and assert the exit status and the output of each step:
  - `install` of the older release;
  - `verify --offline`;
  - `status`;
  - `plan --release` of the newer release;
  - `apply` in a clean worktree on `framework-update-<newer tag>`;
  - `verify --offline` again.
- AC-11.3 The script SHALL assert, for the cases below, the effect the matching criterion defines:
  - a framework file edited after install: `verify --offline` names it, `plan` names it `changed since install`, and
    `apply` leaves it unchanged (AC-4.5, AC-5.1, AC-6.1);
  - a Kiro-only install: no path is written under `.claude/` (AC-1.2);
  - a refused tag (AC-4.1 to AC-4.3);
  - `apply` outside a clean update worktree (AC-5.3).
- AC-11.4 A job of `.github/workflows/ci.yml` SHALL run the script through
  `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` (amended by DL-011) on an Ubuntu runner and
  on a Windows runner for every pull request. A failure of that job SHALL fail the pipeline.
- AC-11.5 The script SHALL need no human step, no credential and no network. It SHALL create every repository and
  project inside its temporary directory, and SHALL leave this repository's `.claude/`, `.kiro/` and `config/`
  unchanged.

## Unchanged behaviour

- UB-1 The update check, the update issue with its branch lock, and the hold SHALL CONTINUE TO work as they do. These
  are `src/payload/scripts/framework_update_check.py` and its exit statuses, and `framework_update_issue.py` `take`,
  `hold-check` and the label `framework-update-hold`. `src/payload/test/test_framework_update_check.py`,
  `test_framework_update_check_e2e.py` and `test_framework_update_issue.py` SHALL CONTINUE TO pass, with their
  assertions unchanged.
- UB-2 The marker SHALL CONTINUE TO read one line `<sha> <date> <tag>`, which `installed_tag` and `marker_text_tag`
  in `framework_update_check.py` read.
- UB-3 A file changed since install SHALL CONTINUE TO be merged by the update run per `prompts/update.txt` `## Task`
  step 5:
  - the migration-aware merge;
  - the Kiro agent descriptors taken verbatim;
  - the Kiro steering three-way merged, with its front matter taken from the export.

  The engine merges nothing.
- UB-4 This repository's promotion SHALL CONTINUE TO work, whether or not the lock shares `config/toolchain.json`:
  - `python scripts/toolchain_manifest.py --release <tag>` regenerates `config/toolchain.json`, and the sections it
    reads today stay string-valued (`string_section`);
  - `test/test_toolchain_integrity.py` passes on the promoted tree;
  - the `toolchain-paths` gate (`.claude/hooks/gate_toolchain_paths.py`, `test/test_gate_toolchain_paths.py`) refuses
    a hand edit of a listed file outside a `framework-update-*` branch.

## Residuals

- A hand edit of a path the lock records as left to the update run's merge is not caught by `verify --offline` until
  ownership classes give that path a recorded owner (#170). A framework file a project customizes outside an update is
  drift, and the project's CI fails on it until then. An update run at the installed release moves such a drifted
  path into that list.
- `prompts/setup-kiro.txt` writes the Kiro steering files (PART 8) and hook descriptors (PART 9) from its own text, not
  from release files. The engine does not install them, so they stay with the setup prompt.
- `install` in a project that holds a prompt-installed framework (a marker but no lock) is adoption (#169). This spec
  does not cover how install treats files such a project already holds.

## User Prompts

2026-12-27, the operator:

> `/auto-work` — "Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
> `.claude/agents/issue-work-orchestrator.md` exactly."

The run selected issue #168. The issue's own prompt, quoted in its body: "use the issue intake agent to file the
issues that are open and not on the backlog".
