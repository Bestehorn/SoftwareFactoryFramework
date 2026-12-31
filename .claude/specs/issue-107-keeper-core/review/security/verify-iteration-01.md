# Security review — issue #107 keeper core — verify iteration 01 (implementation at 44324e3)

No A or B finding: CLEAN. The design review's C2 to C4 are implemented as proposed: `paths.HostPaths.create_directories`
makes each missing level with one `mkdir(mode=0o700)` before `registry.register` writes; `forges.github.parsed_answer`
and `state.CacheReader` refuse with kinds, indices and field names, their JSON and decode errors unchained; and
`PosixAdapter.terminate` polls before `os.killpg`. Every child process gets an argv list with no shell and no `env=`
(`release.delegate`, `GitHubForgeClient.list_output`, `PosixAdapter.spawn`), so each `# nosec B404/B603` pair holds.
`fleet.py` and `fleet_keeper/` read no environment variable and no credential. Every JSON read is `json.loads`. The host
lock is a dedicated `0o600` file whose descriptor is non-inheritable, and it is taken only after the delegation
decision. `client-contract.yml` keeps its same-repository `if:`, so a fork's pull request that touches the keeper runs
no job holding `SFF_TEST_TOKEN`. `e2e_keeper.py` names no credential and gives the keeper the test marker.

### C1 — Before Python 3.13 on Windows, the host directories are not owner-only
Severity: C
Location: src/payload/scripts/fleet_keeper/paths.py § module docstring and `HostPaths.create_directories`
Defect: The `os.mkdir` docs say: "On Windows, a mode of `0o700` is specifically handled to apply access control …
  Changed in version 3.13: Windows now handles a mode of `0o700`". On an earlier interpreter the mode is ignored, so
  each new level inherits its parent's access list. The default root, `~\.sff`, inherits the profile's owner-only
  list. A `--host-root` outside the profile does not: `icacls C:\` on this host shows
  `NT AUTHORITY\Authenticated Users:(OI)(CI)(IO)(M)`, so a `C:\sff\fleet\projects` created there can be written by
  every local account. A record one of those accounts adds names a tree whose `scripts/` the keeper then runs (design
  § Security Considerations, "Trust of the registered projects"). The docstring says owner-only without that
  condition.
Proposed-edit: in the paths.py docstring, after "each with ``mode=0o700``", insert "(owner-only on POSIX, and on
  Windows from Python 3.13, docs.python.org/3/library/os.html#os.mkdir; under an earlier Windows interpreter a level
  inherits its parent's access list, so a host root outside the user profile is as writable as its parent)". Add the
  same parenthesis to the Security Considerations "Trust of the registered projects" bullet, after "the user's own files
  under the host root (D4)".

### C2 — A leg's stream file is created with the umask's mode
Severity: C
Location: src/payload/scripts/fleet_keeper/adapters/posix.py § `PosixAdapter.spawn`
Defect: `command.stream_path.open(mode="wb")` creates the file with `0o666` masked by the umask, which is `0o644` under
  the common `022`. Every other file the keeper creates is owner-only: `hooklib.write_json_atomic` writes through
  `tempfile.NamedTemporaryFile`, and `host_lock` uses `LOCK_FILE_MODE`. A leg's stream holds the worker session's
  whole output. K1 starts no leg (legs.py docstring: "K2 #110 and K3 #112 call ``tick.legs.start``"), so nothing is
  exposed today. Once legs run, the exposure depends on the directory those issues choose for `stream_path`.
Proposed-edit: open the stream the way `host_lock` opens the lock:
  `os.fdopen(os.open(str(command.stream_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb")` used as the
  `with` target. In the module docstring, replace "opens ``command.stream_path`` for binary writing" with "opens
  ``command.stream_path`` for binary writing, creating it owner-only (``0o600``)".

## Residuals

### C3 — A registry record outlives its checkout
Severity: C
Location: src/payload/scripts/fleet_keeper/registry.py § `project_of`; design.md § Security Considerations "Trust of the
  registered projects"
Defect: No record is ever removed. `project_of` accepts any absolute path that is a directory holding `.git`. Suppose
  a checkout was registered under a shared parent such as `/tmp` and is then deleted. Any account that creates a
  directory at that path with `.git`, `scripts/fleet.py` and a `.claude/FRAMEWORK_COMMIT` naming a higher tag gets two
  things. First, the keeper delegates to that tree at its next start (`_start.newer_copy`, `release.highest`). Second,
  the keeper's process executes its `scripts/framework_settings.py` (`forge.select_forge` → `hooklib.project_wrapper`
  → `hooklib._settings_module`). So the design's "every account … that can write its directory" covers every
  account that can write the directory's parent once the checkout is removed. Refusing a project directory the
  running user does not own (`st_uid`) would be a new guard, which is outside the ask.
Proposed-edit: none in this change. Widen the open findings-ledger row "fleet keeper host dirs" to "… nor of who owns
  a registry record or the project directory it names (a record outlives its checkout)", or add one row saying that.

Findings: 0A, 0B, 3C, 0D
Verdict: READY
