# Security review — issue #168 installer engine — iteration 03 (delta, b1c8cb4 against a2c6c0d)

Iteration-02 A/B ids: none (iteration 02 was CLEAN).

Iteration-02 C1: applied. Operability, "The cache", now names a fetch that exits 1 with no git message as the sign of
a re-pointed tag, and says to check the source before deleting the cache. It agrees with Security Considerations,
"The cache", and with D8 "Fetch": a re-run proceeds on the cached commit.

These changed regions need no finding:
- Process, the widened `<source>` replacement. The three forms cover every form git can print for the source:
  - D8 passes a directory source only as `Path.resolve().as_uri()`. Git prints the decoded path, which is
    `as_posix()` of the same resolved path (best-practice iteration-02 BP2-1 probe, git 2.53.0.windows.1).
  - A URL, or a path that names no directory, reaches git as given.
  - No form can carry a credential: `url_refusals` refuses user information before any git call
    (`framework_update_check.strip_user_information`).
  - A timeout follows the `GitRunner` precedent: the `TimeoutExpired` branch of `framework_update_issue.GitRunner.run`
    names the step and no argv.
- `target_on_disk`, the junction clause. The cited facts hold (docs.python.org, read 2026-12-27):
  - `os.stat_result.st_reparse_tag` was "Added in version 3.8".
  - The `stat` module's `IO_REPARSE_TAG_MOUNT_POINT` was "Added in version 3.8".
  - `os.lstat`, "Changed in version 3.8": "On Windows, now opens reparse points that represent another path (name
    surrogates), including symbolic links and directory junctions."

  So a per-component `os.lstat` reports the junction itself, not its target. That closes the escape that BP2-2
  measured, within the 3.9 floor. `write_atomically` replaces the directory entry, so a hard-linked target is not
  written through either.
- AC-2.2 `read_lock` refusing `../x`, AC-5.3's untracked file under `status.showUntrackedFiles=no`, the AC-1.4
  snapshot with `.git/` and the end-to-end commits with hooks off: each adds an oracle to a control that is already in
  place, or runs fewer foreign hooks.
- The AC-10.1 wording, AC-11.5's test name, the `logging.basicConfig` quote, the `GitRunner.check` citation and the
  `shared` row oracle: none of these touches a trust boundary.

### C1 — AC-10.1's example never reaches the `as_posix()` form the delta adds
Severity: C
Location: design.md § Correctness Properties, AC-10.1; § Git calls, "Process"
Defect: The example fetches "from a source path that does not exist". D8 converts only a source "that names an
existing directory" to a `file:` URL. A missing path therefore reaches git as given, and git prints it as given. The
`Path.resolve().as_posix()` replacement, which this revision adds, runs in no test. On Windows that form is the only one
that matches git's message for a directory source, because the given form holds `\`.
Proposed-edit: in AC-10.1, replace "(a fetch from a source path that does not exist, whose standard error names that
path)" with "(a fetch from an existing directory, whose name holds a space, that is not a git repository: D8 passes it
as a `file:` URL, and git's standard error names its decoded path)".

### C2 — The symlink and junction refusal of `target_on_disk` has no example
Severity: C
Location: design.md § Security Considerations, "Paths from tree listings and the lock"; § Testing Strategy, "Unit and
component"
Defect: The Testing Strategy's Hypothesis list covers "the path rule" (`checked_path`). No example covers
`target_on_disk`, so no test pins either clause of the claim "no write, delete or read of a framework file leaves the
root". The junction clause runs only on Windows, and every existing `ci.yml` job uses `ubuntu-latest`. A mistake in
that clause would therefore ship with green CI.
Proposed-edit: in "Unit and component", after the `test_framework_installer_{paths,...}.py (pure)` item, add
"`test_framework_installer_paths.py` refuses a target whose ancestor below the root is a directory link of the host's
kind (a `mklink /J` junction on Windows, an `os.symlink` link elsewhere)". If the conductor reads this as new scope,
record it under Residuals instead.

CLEAN
