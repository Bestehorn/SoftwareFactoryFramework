# Security review — issue #107 keeper core — design iteration 01 (spec at 7cf23f8)

No A or B finding. The keeper reads no credential (the wrapper's refusals name the file, never its contents:
`github_wrapper.py` `_load_token`, `_without_userinfo`), every process is an argv list with no shell, the test marker
reaches the wrapper and the delegated copy, `issues.json` keeps no issue text, and the JSON files go through
`hooklib.write_json_atomic`, which writes through `tempfile.NamedTemporaryFile` (owner-only on POSIX).

### C1 — The trust statement is about the host root, but the code the keeper runs comes from the project trees
Severity: C
Location: design.md § Security Considerations, "Trust of the host root"; § D6; § D11
Defect: The bullet argues only from the host root. With no operator action, the keeper runs tracked working-tree
  code of every registered project: `scripts/github_wrapper.py` on each forge pass (D11), `scripts/framework_settings.py`
  inside the keeper's own process (`hooklib.project_wrapper` → `delivery_settings` → `_settings_module` →
  `exec_module`), and, at a start, the `scripts/fleet.py` of whichever tree's `.claude/FRAMEWORK_COMMIT` names the
  highest tag (D6). That file is tracked (`git ls-files`), it is read "from the WORKING TREE (not HEAD)"
  (`hooklib.local_marker`), and its tag is tied to no release content. So whatever branch is checked out or pulled in
  any registered main checkout becomes the host's keeper code within one forge pass, or at the next start.
Material-because: security — the design grants a wider boundary than the one it states, and K9 registration and A3
  autostart build on the stated one.
Proposed-edit: replace the bullet with "Trust of the registered projects. A registered project's working tree is code
  the keeper runs unattended: its wrapper on every forge pass, its `scripts/framework_settings.py` inside the keeper's
  process (`hooklib.project_wrapper`), and, at a start, the `scripts/fleet.py` of the tree whose `FRAMEWORK_COMMIT`
  names the highest release, whatever branch is checked out. Registering a project therefore trusts every account and
  every branch that can write its directory, as running its hooks in a session already does. The registry, the config
  and the condition files are the user's own files under the host root (D4); a record must name an absolute path, and
  a candidate copy must be a checkout's framework root holding `scripts/fleet.py`."

### C2 — The host directories that decide which code runs get the umask's mode
Severity: C
Location: design.md § D4 "Registry", § D5, § D14 step 3
Defect: The first write under the host root is the registry record (D14 step 3), made with `hooklib.write_json_atomic`.
  That call's `path.parent.mkdir(parents=True, exist_ok=True)` creates `<host root>`, `fleet/` and `fleet/projects/`
  with the umask's default mode. No module of `src/hooks/` writes under the host root first: its `write_json_atomic`
  callers write project state only. With a umask of 002 and a primary group shared with other accounts,
  `fleet/projects/` is writable by those accounts. A record one of them adds names a directory whose `scripts/` the
  operator's keeper then runs (C1). The "Trust of the host root" bullet assumes this cannot happen.
Material-because: security — on such a host, another account gets code execution as the operator through the
  registry.
Proposed-edit: in D4, after "written with `hooklib.write_json_atomic` only when absent", add "once `paths.HostPaths`
  has created each missing directory from the host root down to `fleet/projects/` and `fleet/host/`, one level at a
  time, with `mode=0o700` (`Path.mkdir` creates the parents 'with the default permissions without taking mode into
  account', pathlib docs)". In D5, replace "it creates the parent directory" with "its parent directory exists (D4)".

### C3 — Nothing keeps issue text out of forge errors, and those errors go to the status snapshot and the log
Severity: C
Location: design.md § D11; § D15 `last_tick.errors`, `projects.reason`; § Security Considerations, first bullet
Defect: The wrapper prints each issue "as answered" (`_issue_list.py` `cmd_issue_list`), titles and bodies included.
  D11 does not say what a `ForgeAnswerError` carries, while D15 and Operability send tick errors to `status.json` and to
  the WARNING log. A message that quotes the offending entry puts issue text in both places, and "no title, body or
  comment is stored" covers only the cache.
Material-because: security — a private tracker's issue text would leak into a host file and a log.
Proposed-edit: in D11, replace "anything else raises `ForgeAnswerError`" with "anything else raises `ForgeAnswerError`
  naming the entry's index and the field, never a value of the answer". In Security Considerations, replace "no title,
  body or comment is stored" with "no title, body or comment is stored, logged or written to the status snapshot".

### C4 — `terminate` can signal the pid of a leader that has already been reaped
Severity: C
Location: design.md § D12, `adapters/posix.py` `terminate` and `legs.LegTable`
Defect: The watcher thread's `wait()` reaps the leader before the watcher removes the table entry. `terminate` calls
  `os.killpg(process.pid, ...)` without polling first, so a `terminate` inside that window signals a pid the kernel
  is free to recycle. CPython's `Popen.send_signal` polls first for exactly this two-thread case ("bpo-38630: Polling
  reduces the risk of sending a signal to the wrong process", `subprocess.py`). K1 calls no `terminate`; this is the
  contract K3 inherits.
Material-because: security — a recycled pid would put the kill outside the leg's group, which AC-5.4 excludes.
Proposed-edit: in D12, replace "`terminate` calls `os.killpg(process.pid, signal.SIGKILL)`" with "`terminate` calls
  `process.poll()` and, only while it answers None, `os.killpg(process.pid, signal.SIGKILL)` (the poll
  `Popen.send_signal` makes, bpo-38630)". In the Security Considerations "Kill scope" bullet, replace "started in a new
  session" with "started in a new session and has not yet reaped".

## Residuals

- Checking the mode of a host directory that already exists (C2), and checking who owns a registry record, are
  outside the Ask: these go to a findings-ledger row.

Findings: 0 A, 0 B, 4 C, 0 D — CLEAN.

Verdict: READY
