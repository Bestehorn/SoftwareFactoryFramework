# Test architect — design review, iteration 02 (delta, issue #90)

## Iteration 1 findings

| Id | State | Evidence |
|---|---|---|
| TA1-1 | RESOLVED | AC-1.5 is gated "WHERE `update.mode` is not `off` and `update.source_url` is not empty"; property AC-1.3, AC-1.4: "`off` with an interval of -1 returns 13, and an empty URL with an interval of -1 returns 14"; `framework_settings._is_integer` accepts a negative, so -1 reaches D2 step 4 |
| TA1-2 | RESOLVED | property AC-2.1: `main([])`, `socket.gethostname` stubbed, a recorder on `run_check`; mapping `test_main_passes_this_hosts_name` |
| TA1-3 | RESOLVED | property AC-2.2: "starts no process but D3's `git rev-parse --git-common-dir`, runs no `ls-remote`" |
| TA1-4 | RESOLVED | property AC-3.1: a sentinel mapping holding `GIT_ASKPASS` and `SSH_ASKPASS`; `framework_settings.isolated_git_env` drops only `GIT_LOCAL_ENV` and `GIT_CONFIG_KEY_`/`GIT_CONFIG_VALUE_`, so the case tests the check's own removal |
| TA1-5 | RESOLVED | property AC-4.2 (`installed_tag`, five cases); scenario 8: the `.kiro` marker at `v2026.01.06` exits 0, where a `.claude`-only read gives `""` and 10 |
| TA1-6 | RESOLVED | `decide` bullet: "equal also beside an `in-progress`, a `held` `skipped` and a `held` `hold` record for that tag" |
| TA1-7 | RESOLVED | hook bullet: a fetched `refs/remotes/origin/main` with a newer marker; `hooklib.framework_stale` reads that ref's marker through `cat-file --batch` and reports the newer tag; scenario 1 no longer names `FRAMEWORK STALE` |

TA1-8 to TA1-16 (C) are applied (AC-2.3, AC-2.5, AC-3.2, AC-3.5, AC-5.x, AC-6.x bullets, scenario 6, the fixtures, UB-3); not re-reviewed.

## Findings

### TA2-1 — Nothing tests the far side of the user-information refusal
Severity: B
Location: design.md § Correctness Properties, AC-1.5
Defect: The only user-information case is `https://user:token@example.invalid/r.git`, and no other listed case or E2E fixture (a local path) holds an `@`. A check that refuses user information whatever the scheme (`urlsplit(url).username` with no scheme test, or `"@" in url`) therefore passes every listed test. <!-- pragma: allowlist secret -->
Material-because: AC-3.1 (one `ls-remote` of `update.source_url` whenever the stamp is stale): AC-1.5 refuses user information only in an `http://` or `https://` URL, so such a check exits 1 on every call for an `ssh://git@…` or `git@host:path` origin and never lists it (wrong behaviour).
Proposed-edit: Append to the AC-1.5 bullet: "; with a stale stamp, `https://example.invalid/r.git`, `ssh://git@example.invalid/r.git` and `git@example.invalid:r.git` are not refused: the recorder sees one `ls-remote` naming each."

### C findings
- TA2-2 (C) AC-1.5, the overlap order: only the negative interval pins the WHERE gate. Add "`off` with the URL `ext::sh -c true` returns 13". For the `http://` scheme, add "`http://user@example.invalid/r.git` returns 1".
- TA2-3 (C) AC-2.2: only AC-4.2 pins the re-decision. Add "a fresh `held` `cooldown` record whose `until` has passed returns 10 without listing and writes nothing".
- TA2-4 (C) AC-3.1: add "the recorder writes its listing into the `stdout` file it is handed and returns no `stdout`". A check that reads `CompletedProcess.stdout` then fails the unit tests, not only scenario 1.
- TA2-5 (C) AC-3.5: add "every `os.replace` of the result file raising `PermissionError` returns 1 and leaves the stamp as it was". `framework_settings._replace` re-raises the last attempt's error, and `_write_atomically` maps it to `SettingsError`.
- TA2-6 (C) AC-2.3, AC-5.4: the deeply nested array case first asserts that `json.loads` of its text raises `RecursionError`. A nesting under the limit parses as an array and passes through the "not an object" path instead.
- TA2-7 (C) AC-2.3: add "a result file holding a byte that is not UTF-8" (D3: "a `ValueError` (a decode error included)"). The "not JSON" case still passes a `read_record` that catches only `json.JSONDecodeError`.

The other changed oracles hold. The AC-3.5 leftover pattern `.framework-settings-*.tmp` is `TEMPORARY_PREFIX` plus `TEMPORARY_SUFFIX` of `framework_settings`. `_replace` retries a `PermissionError`. The `_write_atomically` rename has callers only inside the accessor; no test names it. Wave order waits for `tasks.md`.

## Coverage

U `test_framework_update_check.py`; S `test_framework_settings.py`; H `test_framework_update_line.py`; X `test/test_framework_update_check_texts.py`; sN E2E scenario N of `src/payload/test/test_framework_update_check_e2e.py`, run by `.github/workflows/ci.yml` `verify` (`ubuntu-latest`), `tests` leg.

| Criterion | Tests | Falsifiable by | State |
|---|---|---|---|
| AC-1.1 | S | key set, order, default, kind, scope | COVERED |
| AC-1.2 | S | machine file raises | COVERED |
| AC-1.3 | U; s4 | no process, no file, 13; `off` beside -1 | COVERED |
| AC-1.4 | U; s4 | same, 14; empty URL beside -1 | COVERED |
| AC-1.5 | U; s6 | 1, key named, no `token`, no process | GAP (TA2-1) |
| AC-2.1 | U | range, formula, hash seeds, `main` passes the host name | COVERED |
| AC-2.2 | U; s1 | rev-parse only; record re-decided against the installed tag; same bytes | COVERED |
| AC-2.3 | U | each stale form lists | COVERED |
| AC-2.4 | U; s5 | held lock, 12 | COVERED |
| AC-2.5 | U | stamp refreshed in `try_lock`; lock free after | COVERED |
| AC-3.1 | U | argv with `core.askPass=`, sentinel env minus askpass, files not `PIPE`, timeout | COVERED |
| AC-3.2 | U | argv and `open` recorders, GitLab root | COVERED |
| AC-3.3 | U | order vs hooklib, mixed listing | COVERED |
| AC-3.4 | U; s6 | four failures, files kept | COVERED |
| AC-3.5 | U; s3 | `os.replace` order, no temp file left, retry, stamp is `now` | COVERED |
| AC-4.1 | U | exact members, hooklib names | COVERED |
| AC-4.2 | U; s1, s8 | `installed_tag` cases; `current` beside kept records; `.kiro` marker | COVERED |
| AC-4.3 | U; s3 | record bytes kept | COVERED |
| AC-4.4 | U; s2 | ages 0, 2, day reached | COVERED |
| AC-4.5 | U; s1 | line and exit per state, listed and recorded | COVERED |
| AC-5.1 | H; s1, s7, s8 | exact line | COVERED |
| AC-5.2 | H; s3 | waiting vs in progress | COVERED |
| AC-5.3 | H; s1 | after `FRAMEWORK STALE`, before the place header; no-line cases | COVERED |
| AC-5.4 | H | no process, stubs uncalled, nested array reads as no line | COVERED |
| AC-6.1 | X | once, after the network phrase | COVERED |
| AC-6.2 | X | exits, files, states, writers | COVERED |
| AC-7.1 | X | option order, skip | COVERED |
| AC-7.2 | X | copy-step phrases, `user information` | COVERED |
| AC-7.3 | X | step 7 phrases | COVERED |
| AC-7.4 | X | list entry, `get` checks | COVERED |
| AC-7.5 | X | map names both | COVERED |
| AC-8.1 | s1 to s8 | child processes, bare repository | COVERED |
| UB-1 | H; X | no process; network phrase | COVERED |
| UB-2 | `test_release_install_instructions.py` | `ls-remote --tags origin` | COVERED |
| UB-3 | S; H; `test_delivery_gates.py` | defaults, kinds, scopes; `steward` beside a broken GitLab file | COVERED |

NOT-CLEAN (0 A, 1 B); 34 COVERED, 1 GAP.

Verdict: NOT-READY
