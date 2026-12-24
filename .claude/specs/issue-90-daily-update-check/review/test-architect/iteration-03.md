# Test architect — design review, iteration 03 (delta, issue #90)

## Iteration 2 findings

| Id | State | Evidence |
|---|---|---|
| TA2-1 | RESOLVED | property AC-1.5: "With a stale stamp, `https://example.invalid/r.git`, `ssh://git@example.invalid/r.git` and `git@example.invalid:r.git` are not refused: the recorder sees exactly one `ls-remote` naming each"; mapping `test_urls_without_http_user_information_are_listed`. A scheme-blind `username` test or an `"@" in url` test now fails on both `git@` URLs |
| TA2-2 | APPLIED (C) | AC-1.3, AC-1.4: "`off` with the URL `ext::sh -c true`, return 13"; AC-1.5 lists `http://user@example.invalid/r.git` |
| TA2-3 | APPLIED (C) | AC-2.2: "a fresh `held` `cooldown` record whose `until` has passed returns 10 without listing and writes nothing" |
| TA2-4 | APPLIED (C) | AC-3.1: "the recorder writes its listing into the `stdout` file it is handed and returns no `stdout`" |
| TA2-5 | APPLIED (C) | AC-3.5: "every `os.replace` of the result file raising `PermissionError` returns 1 and leaves the stamp as it was" |
| TA2-6 | APPLIED (C) | AC-2.3 and the AC-5.1 to AC-5.4 bullet: the `RecursionError` assertion comes first |
| TA2-7 | APPLIED (C) | AC-2.3: "one holding a byte that is not UTF-8" |

## Findings

### TA3-1 — The `record-source` command the prompts run is never tested on its success path
Severity: B
Location: design.md § Correctness Properties, AC-7.2, AC-7.3; § Acceptance Criteria Mapping, AC-7.2, AC-7.3
Defect: Every success case calls `record_source` directly, no case keeps the project root apart from the framework clone, and the only `main` case for this form is `record-source` without `--framework` exiting 2. So a `main` that passes `framework=Path.cwd()`, or a `record_source` that runs `get-url` in `root`, passes every listed test.
Material-because: AC-7.2 ("run `git -C <framework> remote get-url origin`"; the prompts run `python scripts/framework_update_check.py record-source --framework <framework>` from the project root): such a script records the project's own `origin` as `update.source_url`, and every later listing names the wrong remote (wrong behaviour).
Proposed-edit: Append to the AC-7.2, AC-7.3 bullet: "The script also runs as a child process, `record-source --framework <clone>`, the clone's `origin` being `https://user:token@example.invalid/r.git` and `cwd` a `git init` project whose own `origin` is `https://example.invalid/project.git`: it exits 0, its standard output is `SOURCE_RECORDED_LINE` alone, neither output holds `token`, and the project's `config/framework.json` holds `update.source_url` `https://example.invalid/r.git`." Add `test_the_record_source_command_reads_the_named_clone` to the mapping row AC-7.2, AC-7.3. <!-- pragma: allowlist secret -->

### C findings
- TA3-2 (C) AC-7.2, "its message naming the step": the failed-`get-url` case asserts exit 1, no file and no `token`, never the step. A `record_source` that logs nothing when it fails passes. Add "and standard error holds `get-url`".
- TA3-3 (C) AC-7.2, AC-7.3 texts: the phrase tests check only that phrases are present. A copy step or step 7 that still tells the agent to run `set update.source_url "$(git -C <framework> remote get-url origin)"` holds every listed phrase, `remote get-url origin` and `never run on its own` included. Add "and no `set update.source_url`" to the copy-step case and the step 7 case. `set update.mode` stays allowed.
- TA3-4 (C) `strip_user_information`, "up to and including the last `@` before the next `/`": no listed URL has a second `@`, so no case tells this rule apart from "the first `@`" or "the last `@` anywhere". Add "`https://a@b:token@example.invalid/r.git` is stored as `https://example.invalid/r.git`, and `https://example.invalid/a@b/r.git` is stored unchanged". A first-`@` strip writes `b:token@` into the committed `config/framework.json`.

The other fix sites hold. `HTTPS://user:token@example.invalid/r.git` pins the case-blind scheme in both AC-1.5 and AC-7.2. `prompts/update.txt` step 5 applies the setup prompt, whose Part 5.3 installs the script, before step 7 runs `record-source`. The record-source form adds no exit status to D9's table (`EXIT_RECORDED` is 0), so the AC-6.2 test stays as written. <!-- pragma: allowlist secret -->

## Coverage

U `test_framework_update_check.py`; S `test_framework_settings.py`; H `test_framework_update_line.py`; X `test/test_framework_update_check_texts.py`; sN E2E scenario N of `src/payload/test/test_framework_update_check_e2e.py`, run by `.github/workflows/ci.yml` `verify` (`ubuntu-latest`), `tests` leg.

| Criterion | Tests | Falsifiable by | State |
|---|---|---|---|
| AC-1.1 | S | key set, order, default, kind, scope | COVERED |
| AC-1.2 | S | machine file raises | COVERED |
| AC-1.3 | U; s4 | no process, no file, 13; `off` beside -1 and beside `ext::` | COVERED |
| AC-1.4 | U; s4 | same, 14; empty URL beside -1 | COVERED |
| AC-1.5 | U; s6 | 1, key named, no `token`, no process; `HTTPS://`, `http://user@`; three URLs listed once | COVERED |
| AC-2.1 | U | range, formula, hash seeds, `main` passes the host name | COVERED |
| AC-2.2 | U; s1 | rev-parse only; re-decided record incl. a passed `cooldown`; same bytes | COVERED |
| AC-2.3 | U | each stale form lists, non-UTF-8 and `RecursionError` cases included | COVERED |
| AC-2.4 | U; s5 | held lock, 12 | COVERED |
| AC-2.5 | U | stamp refreshed in `try_lock`; lock free after | COVERED |
| AC-3.1 | U | argv with `core.askPass=`, sentinel env minus askpass, files not `PIPE`, listing read from the file, timeout | COVERED |
| AC-3.2 | U | argv and `open` recorders, GitLab root | COVERED |
| AC-3.3 | U | order vs hooklib, mixed listing | COVERED |
| AC-3.4 | U; s6 | four failures, files kept | COVERED |
| AC-3.5 | U; s3 | `os.replace` order, no temp file left, retry, failed replace keeps the stamp, stamp is `now` | COVERED |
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
| AC-7.2 | X; U | copy-step phrases incl. `record-source --framework`; `record_source` stored values, no `token`, 1, 2; the CLI form and `-C <framework>` unpinned | GAP (TA3-1) |
| AC-7.3 | X | step 7 phrases incl. `record-source --framework`, `never run on its own` | COVERED |
| AC-7.4 | X | list entry, `get` checks, `no user information` | COVERED |
| AC-7.5 | X | map names both | COVERED |
| AC-8.1 | s1 to s8 | child processes, bare repository | COVERED |
| UB-1 | H; X | no process; network phrase | COVERED |
| UB-2 | `test_release_install_instructions.py` | `ls-remote --tags origin` | COVERED |
| UB-3 | S; H; `test_delivery_gates.py` | defaults, kinds, scopes; `steward` beside a broken GitLab file | COVERED |

NOT-CLEAN (0 A, 1 B); 34 COVERED, 1 GAP.

Verdict: NOT-READY
