# Standards review — issue #92 follow a landed update — verify 02

Lane: standards-reviewer. Delta mode: the rework commit `fa8e07f` ("Cover the follow check's error paths and end its
diff with --") and the closure of `verify-01.md` ST-V1-B1 and ST-V1-C1.

No A or B finding.

Closure and delta, checked and conforming:
- ST-V1-B1 is resolved at every listed site. The commit names the arguments at all 24 sites. That is 15
  `pytest.mark.parametrize(argnames=…, argvalues=…)`, one for each listed name: `case` ×7, `verdict_name` ×4,
  `case_name`, `dirty_touched_path`, `remote_count` and `failed_call`. The `ids=` arguments are kept. The rest are
  2 `monkeypatch.setattr(target=lib, name="subprocess", value=recording)` (fixture `recorder`,
  `no_verdict_call_in_a_fresh_checkout`), 3 `json.loads(s=…)` (`StateTree.register`,
  `test_a_moved_marker_or_an_old_cache_entry_misses` ×2), 2 `subprocess.run(args=[GIT, …])` (`Checkout.git`,
  `test_follow_when_strictly_behind_and_touched_paths_clean`) and 2 `shutil.which(cmd=GIT)` (`Checkout.init`,
  `Machine.assert_git_ready`). A Grep for positional
  `parametrize("`, `setattr(lib|Path,`, `json.loads(` without `s=`, `shutil.which(GIT` and `subprocess.run([` in
  `test_framework_follow*.py` finds nothing.
- The new rows follow rule 4 too: 5 `parametrize(argnames=…, argvalues=…)`, `monkeypatch.setattr(target=Path, …)`
  ×2, `json.loads(s=…)` ×3, `json.dumps(obj=…)`, `subprocess.TimeoutExpired(cmd=…, timeout=…)`,
  `pytest.raises(expected_exception=…)`, `re.escape(pattern=…)`, `os.stat(path=…)`, and every project helper
  called by keyword (`failure(argv=…)`, `cut(stdout=…)`, `seed_signs(tree=…, case=…)`, `heartbeat_value(kind=…,
  now=…)`, `malformed_cache(entry=…, case=…)`, `lib._git_bytes(args=…, cwd=…)`). The only positional calls left go
  to positional-only built-ins (`OSError`/`FileNotFoundError`/`PermissionError`, `os.strerror`, `bytes.index`,
  `dict.get`, `dict.fromkeys`, `time.strftime`/`time.gmtime`, `str.join`). Those are the exclusion verify-01 named.
- The `utc_stamp`/`contract_version` part of ST-V1-C1 is applied with no behaviour change.
  `strftime(HEARTBEAT_FORMAT)`, `host.hooks_dir / CONTRACT_FILENAME` and `or UNVERSIONED` read module constants whose
  values equal the replaced literals (`hooklib` § `HEARTBEAT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"`,
  `CONTRACT_FILENAME = "CONTRACT_VERSION"`, `UNVERSIONED = "unversioned"`). No module-level statement calls either
  function, so it does not matter that `HEARTBEAT_FORMAT` is defined after `utc_stamp`. DL-015 records which part of
  C1 was applied. The rest of C1 is not re-raised, because a C finding does not gate.
- The `--` that ends `_changed_touched_paths`'s `diff` argv matches design D3 as revised in this commit and the
  docstring of `test_a_file_named_like_a_revision_leaves_the_verdict_follow`. No other copy of the old argv exists
  outside review files and evidence.
- JSON members are reached through constants (`CACHE_KEY`, `CACHE_RESULT`, `ENTRY_HEARTBEAT`, `REF`,
  `CONTRACT_CHANGE`, `EXTRA_FIELD`, `LOCAL_TAG`). New values are named constants (`PATH_LIMIT`, `HEAD_NAME`,
  `BATCH_HEADER_FIELDS`, `HEARTBEAT_*`, `UNKNOWN_VERDICT`). Paths are `pathlib.Path`, and no line adds `print` or
  `os.path`.
- The only new import is `errno`, which is standard library, and `field` joins the `dataclasses` import. Shipped
  code adds no import.
- `ruff check` reports "All checks passed!" and `ruff format --check` reports "3 files already formatted" on
  `hooklib.py`, `test_framework_follow.py` and `test_framework_follow_e2e.py`. `mypy src` reports "Success: no issues
  found in 277 source files". `evidence/green/verify-rework-1.txt` records "1232 passed" for `src/hooks/tests`.
- The 3 new ledger rows are 236, 224 and 221 bytes, all ≤ 240, and each one names its review source.
- The commit message is attribution-free. Its subject is imperative and 61 characters, the longest body line is 71
  characters, there is no trailer, and the author is human.

READY — CLEAN
