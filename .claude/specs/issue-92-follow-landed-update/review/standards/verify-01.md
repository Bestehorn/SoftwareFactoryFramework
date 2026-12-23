# Standards review — issue #92 follow a landed update — verify 01

Lane: standards-reviewer. Scope: the implemented diff `git diff origin/main...HEAD` (PR 152).

### ST-V1-B1 — Added test call sites pass keyword-capable arguments positionally
Severity: B
Location: `src/hooks/tests/test_framework_follow.py` § the `parametrize` decorators, fixture `recorder`,
  `no_verdict_call_in_a_fresh_checkout`, `StateTree.register`, `test_a_moved_marker_or_an_old_cache_entry_misses`,
  `Checkout.git`, `Checkout.init`, `test_follow_when_strictly_behind_and_touched_paths_clean`;
  `src/hooks/tests/test_framework_follow_e2e.py` § `Machine.assert_git_ready`
Defect: This change adds 24 call sites that pass positional arguments to callees that accept keywords:
  - 15 `@pytest.mark.parametrize("<name>", <values>, …)`: `case` ×7, `verdict_name` ×4, `case_name`,
    `dirty_touched_path`, `remote_count` and `failed_call`;
  - 2 `monkeypatch.setattr(lib, "subprocess", recording)`;
  - 3 `json.loads(<path>.read_text(…))`;
  - 2 `subprocess.run([GIT, …], …)`;
  - 2 `shutil.which(GIT)`, one in each file.
  The same change names these arguments elsewhere: `pytest.mark.parametrize(argnames=…, argvalues=…)` in
  `test/test_framework_follow_texts.py`, `json.loads(s=…)` in `hooklib.framework_stale_cached`,
  `hooklib._registry_entries` and the e2e test, and `subprocess.run(args=…)` in `hooklib._git_bytes` and the e2e test.
  The `target=`/`argnames=` forms have 307 precedents under `src/payload/test/` and `test/`.
Material-because: unmaintainable-by-rule `coding-standards.md`, rule 4 "Named parameters at all call sites" (the
  file is headed "NO EXCEPTIONS"). The rule outranks the positional style of the other hook test modules.
  Precedent: issue 97 standards verify-01 ST-B1, applied in commit 284c82e "Name the arguments at the call sites the
  steward tests added".
Proposed-edit: in the added lines only:
  - each `@pytest.mark.parametrize("<name>", <values>, ids=…)` →
    `@pytest.mark.parametrize(argnames="<name>", argvalues=<values>, ids=…)`; keep `ids=` where it is given now;
  - `monkeypatch.setattr(lib, "subprocess", recording)` →
    `monkeypatch.setattr(target=lib, name="subprocess", value=recording)` (both sites);
  - `json.loads(registry.read_text(encoding="utf-8"))` → `json.loads(s=registry.read_text(encoding="utf-8"))`, and
    likewise `json.loads(s=cache.read_text(encoding="utf-8"))` at both cache sites;
  - `subprocess.run(\n    [GIT, …],` → `subprocess.run(\n    args=[GIT, …],` in `Checkout.git` and in
    `test_follow_when_strictly_behind_and_touched_paths_clean`;
  - `shutil.which(GIT)` → `shutil.which(cmd=GIT)` in `Checkout.init` and `Machine.assert_git_ready`.
  Leave the calls whose arguments must be positional as they are: the varargs helper `Checkout.git(*args)`,
  `time.strftime`/`time.gmtime`, `dict.fromkeys`, and the built-ins.

### ST-V1-C1 — New constants sit beside unchanged literals of the same values
Severity: C
Location: `src/hooks/hooklib.py` § `HEARTBEAT_FORMAT`, `UNVERSIONED`, `CONTRACT_FILENAME`, `REVISION_NOTICE_FILENAME`,
  `REGISTRY_FILENAME`, `RUNS_DIRNAME`, `AGENT_STATE_DIRNAME`
Defect: The constants this change adds are right. But the functions whose values they must match keep their own
  literals: `utc_stamp` (`"%Y-%m-%dT%H:%M:%SZ"`, which `gate_session_register` writes as `last_heartbeat`),
  `contract_version` (`"CONTRACT_VERSION"`, `"unversioned"`), `revision_notice` (`"REVISION_NOTICE.md"`),
  `resolve_run_dir` and `find_run_dir_by_session` (`"registry.json"`, `"runs"`), and `Context.state_base`
  (`"agent-state"`). If one side changes alone, the freshness check reads something other than what is written.
Proposed-edit: replace those literals with the constants: `strftime(HEARTBEAT_FORMAT)`,
  `host.hooks_dir / CONTRACT_FILENAME` and `or UNVERSIONED`, `hooks_dir / REVISION_NOTICE_FILENAME`,
  `orch / REGISTRY_FILENAME`, `orch / RUNS_DIRNAME`, and `… / self.host.config_dir / AGENT_STATE_DIRNAME`. This
  changes no behaviour.

### ST-V1-C2 — Positional calls on modified lines and in stdlib method calls
Severity: C
Location: `src/hooks/gate_reinject.py` § `run` (the four `ctx.log(HOOK, …)` whose detail gained
  `{framework.log}`); `src/hooks/gate_issue_loop.py` § `run` (`_handoff_message`, `_landed_message`, the brake
  message, where `_wrapper_text` became `lib.wrapper_text`); `hooklib.declared_run_dir` (`RUNS_RELATIVE_RE.match`);
  e2e `FOLLOW_COMMAND_RE`
Defect: These lines keep the positional style of the calls they modify, or they call `re`, `str.split` and
  `Path.glob` positionally. The open findings-ledger row "named-parameter rule scope" (2026-11-22, issue-11 standards
  verify-01 C1) already records this as codebase-wide practice. No new row is needed.
Proposed-edit: none required. Name them only if the line is touched again (`ctx.log(hook=…, decision=…, detail=…)`,
  as this change already does in the FRAMEWORK FRESHNESS block).

Checked and conforming, no finding:
- `ruff check` and `ruff format --check` pass on all 7 changed `.py` files. `mypy src` reports "Success: no issues
  found in 277 source files". The ruff profile (`E` selected, `line-length = 120`) holds every added line within 120
  columns.
- Shipped code adds only the standard-library modules `socket` and `time`. No added line calls `print` or
  `os.path`, and nothing uses 3.10+ syntax at runtime.
- `GitCallError` takes `details: Optional[…] = None`, is the only new exception, and belongs to no existing family.
- The cache entry, the stale fields and the registry members are read through constants (`CACHE_*`, `STALE_*`,
  `REGISTRY_*`).
- `FrameworkStale`, `FollowVerdict` and `FrameworkReport` are `NamedTuple`, as design D1 and D3 state.
- Every path comes from `Host` (`config_dir`, `hooks_dir`, `HOSTS = (CLAUDE, KIRO)`).
- `_wrapper_text` moved to `hooklib.wrapper_text` and no copy is left behind.
- No toolchain path changed: `.claude/specs/issue-92-…` is not listed in `config/toolchain.json`. The e2e module
  follows the `_e2e.py` convention of `src/payload/test/test_framework_settings_e2e.py`.
- Every copy of the sanctioned-move text is updated. In `clients/`, `prompts/`, `templates/` and `src/`, the only
  other `merge --ff-only` lines are the working-branch merges of two unrelated agents.
- The edited texts are plain rules with no hedge words and no attribution. The Kiro "loop gate enforces this" claim
  is backed by `test_kiro_host_follows_through_kiro_hooks`.
- The three ledger rows are 198, 226 and 230 bytes, all under 240.
- The five commits have imperative subjects of at most 72 characters, a human author and no trailer.

NOT-READY — NOT-CLEAN (0 A, 1 B)
