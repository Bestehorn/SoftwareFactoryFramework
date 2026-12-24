# Test architect — design review, iteration 01 (issue #90)

## Findings

### TA1-1 — AC-1.5 contradicts AC-1.3 and AC-1.4; no case pins the order
Severity: B
Location: requirements.md § AC-1.5; design.md § Correctness Properties, AC-1.3 to AC-1.5
Defect: `off` with an interval of -1 is 13 by AC-1.3 and 1 by AC-1.5; an empty URL with an interval of -1 is 14 by AC-1.4 and 1 by AC-1.5; D2 gives 13 and 14, and no case has either input.
Material-because: AC-1.5 is contradicted, so its oracle for those inputs is undefined.
Proposed-edit: AC-1.5: "IF a settings file is refused, THEN …; WHERE `update.mode` is not `off` and `update.source_url` is not empty, IF an interval or minimum age is negative, or the URL starts with `-` or holds `::`, THEN …". Property AC-1.3, AC-1.4 adds: "`off` with an interval of -1 returns 13; an empty URL with an interval of -1 returns 14."

### TA1-2 — Nothing ties the offset to `socket.gethostname()`
Severity: B
Location: design.md § Correctness Properties, AC-2.1
Defect: Only `machine_offset_seconds` is tested; a `main` passing a fixed name to `run_check` passes every listed test.
Material-because: AC-2.1 ("derived from the SHA-256 digest of `socket.gethostname()`").
Proposed-edit: Add: "`main([])` in-process, `socket.gethostname` stubbed, a recorder on `run_check`: `host_name` is the stub's name."

### TA1-3 — The throttle case says "starts no process"; D2 runs git first
Severity: B
Location: design.md § Correctness Properties, AC-2.2, AC-2.3
Defect: D2 step 5 (`git rev-parse --git-common-dir`) precedes the throttle, so a conformant fresh-stamp call starts one process and fails the case.
Material-because: AC-2.2: the oracle contradicts the design; the criterion is "no network call".
Proposed-edit: "… starts no process but `git rev-parse --git-common-dir`, writes nothing and returns the record's status …".

### TA1-4 — "No inherited `GIT_DIR`" cannot fail
Severity: B
Location: design.md § Correctness Properties, AC-3.1
Defect: Nothing puts a `GIT_` variable into the test's environment, so a listing given `os.environ` unchanged passes.
Material-because: AC-3.1 (the environment is `framework_settings.isolated_git_env()` with `GIT_TERMINAL_PROMPT` `0`).
Proposed-edit: "… `env` is what `framework_settings.isolated_git_env` returns (stubbed to a sentinel mapping) plus `GIT_TERMINAL_PROMPT` `"0"` …".

### TA1-5 — The installed tag is never read from `.kiro` or from two markers
Severity: B
Location: design.md § Correctness Properties; § End-to-end check, scenario 8
Defect: No case calls `installed_tag`, and scenario 8 passes when the check reads `.claude/FRAMEWORK_COMMIT` alone (installed `""` gives `available`; the hook compares its own marker).
Material-because: AC-4.2 (Glossary "Installed tag"): a current Kiro project exits 10 every day instead of 0.
Proposed-edit: Add: "`installed_tag`: `.claude` only, `.kiro` only, both differing (the greater), no release tag in the third field, neither (`""`)." Scenario 8: "with `.kiro/FRAMEWORK_COMMIT` naming `v2026.01.06` the check exits 0, `current`."

### TA1-6 — AC-4.2 is not tested beside a kept record
Severity: B
Location: design.md § Correctness Properties, AC-4.2 to AC-4.4
Defect: The `current` cases carry no record, so a `decide` applying D6 step 2 before step 1 keeps `in-progress` after the update is installed and passes.
Material-because: AC-4.2 holds whatever the record says.
Proposed-edit: "… newest equal to installed gives `current` also beside an `in-progress`, a `held` `skipped` and a `held` `hold` record for that tag".

### TA1-7 — "Follows the framework report" has no stale fixture
Severity: B
Location: design.md § Correctness Properties, AC-5.1 to AC-5.4, fourth bullet; § End-to-end check, scenario 1
Defect: No fixture has a fetched remote, so `framework_report` prints nothing and a line placed before it passes.
Material-because: AC-5.3 ("SHALL follow the framework report").
Proposed-edit: Fourth bullet: "with a fetched `refs/remotes/origin/main` carrying a newer marker, `run` prints `FRAMEWORK STALE`, the line, then `## Your recorded place in the work`". Scenario 1: delete "after any `FRAMEWORK STALE` text and".

### C findings
- TA1-8 (C) AC-2.3: add "a result file that is not JSON; state `bogus` with a release tag".
- TA1-9 (C) AC-2.5: add "the lock is free after a listing and after each AC-3.4 failure".
- TA1-10 (C) AC-3.5: add "the stamp's line is the `now` passed in, in `STAMP_FORMAT`".
- TA1-11 (C) AC-3.2: the `credentials/` check fails only if a gitlab-namespace read finds a file; add "that root holds `config/gitlab.json` with `token_type` and `credentials/gitlab-pat.txt`".
- TA1-12 (C) AC-5.2, AC-5.4: add to print-nothing: `in-progress` for the marker's own tag; a `tag` of `7` (`RELEASE_TAG_RE.fullmatch` raises `TypeError`); no `tag`.
- TA1-13 (C) AC-6.1, AC-6.2 test presence only: "the command occurs once, after the network step's phrase"; AC-6.2 adds `no argument`, `project root`, both writers.
- TA1-14 (C) Scenario 6: git refuses `ext::` itself (`fatal: transport 'ext' not allowed`, exit 128, run here), so the case passes without D5. Edit: "stderr holds D5's refusal, no `not allowed`".
- TA1-15 (C) `git worktree add` (scenario 7, the hook test) needs a commit: "The project commits its fixture once."
- TA1-16 (C) UB-3: no test fails if `delivery_settings` reads every namespace; add "legacy `config/delivery.json` naming `steward` beside a broken `config/gitlab.json`: `lib.delivery_settings` answers `steward`".

Wave order waits for `tasks.md`.

## Coverage

U `test_framework_update_check.py`; S `test_framework_settings.py`; H `test_framework_update_line.py`; X `test/test_framework_update_check_texts.py`; sN E2E scenario N, run by `ci.yml` `verify`, `tests` leg.

| Criterion | Tests | Falsifiable by | State |
|---|---|---|---|
| AC-1.1 | S | key set, order, default, kind, scope | COVERED |
| AC-1.2 | S | machine file raises | COVERED |
| AC-1.3 | U; s4 | no process, no file, 13 | COVERED |
| AC-1.4 | U; s4 | same, 14 | COVERED |
| AC-1.5 | U; s6 | 1, key named | GAP (TA1-1) |
| AC-2.1 | U | range, formula, hash seeds | GAP (TA1-2) |
| AC-2.2 | U; s1 | remote gone, `(recorded`, same bytes | GAP (TA1-3) |
| AC-2.3 | U | each stale form lists | COVERED |
| AC-2.4 | U; s5 | held lock, 12 | COVERED |
| AC-2.5 | U | stamp refreshed in `try_lock` | COVERED |
| AC-3.1 | U | argv, stdin, prompt, timeout | GAP (TA1-4) |
| AC-3.2 | U | argv and `open` recorders | COVERED |
| AC-3.3 | U | order vs hooklib, mixed listing | COVERED |
| AC-3.4 | U; s6 | four failures, files kept | COVERED |
| AC-3.5 | U; s3 | `os.replace` order, retry | COVERED |
| AC-4.1 | U | exact members | COVERED |
| AC-4.2 | U; s1 | `current` after the marker moves | GAP (TA1-5, TA1-6) |
| AC-4.3 | U; s3 | record bytes kept | COVERED |
| AC-4.4 | U; s2 | ages 0, 2, day reached | COVERED |
| AC-4.5 | U; s1 | line and exit per state | COVERED |
| AC-5.1 | H; s1, s7, s8 | exact line | COVERED |
| AC-5.2 | H; s3 | waiting vs in progress | COVERED |
| AC-5.3 | H; s1 | no-line cases | GAP (TA1-7) |
| AC-5.4 | H | no process, stubs uncalled | COVERED |
| AC-6.1 | X | caller phrases | COVERED |
| AC-6.2 | X | exits, files, states | COVERED |
| AC-7.1 | X | option order, skip | COVERED |
| AC-7.2 | X | copy-step phrases | COVERED |
| AC-7.3 | X | step 7 phrases | COVERED |
| AC-7.4 | X | list entry, `get` checks | COVERED |
| AC-7.5 | X | map names both | COVERED |
| AC-8.1 | s1 to s8 | child processes, bare repo | COVERED |
| UB-1 | H; X | no process; network phrase | COVERED |
| UB-2 | `test_release_install_instructions.py` | `ls-remote --tags origin` | COVERED |
| UB-3 | S; `test_delivery_gates.py` | defaults, kinds, scopes | COVERED |

NOT-CLEAN (0 A, 7 B); 29 COVERED, 6 GAP.

Verdict: NOT-READY
