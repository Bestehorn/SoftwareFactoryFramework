# Test architect — design review, iteration 04 (delta, issue #90)

## Iteration 3 findings

| Id | State | Evidence |
|---|---|---|
| TA3-1 | RESOLVED | Correctness AC-7.2, AC-7.3: "As a child process, `record-source --framework <clone>`, the clone's `origin` being `https://user:token@example.invalid/r.git` and `cwd` a `git init` project whose own `origin` is `https://example.invalid/project.git`, exits 0 … and the project's `config/framework.json` holds `update.source_url` `https://example.invalid/r.git`"; the mapping row AC-7.2, AC-7.3 names `test_the_record_source_command_reads_the_named_clone`. A `main` passing `framework=Path.cwd()` stores the project's URL and fails it |
| TA3-2 | RESOLVED | "returns 1 and writes no file; standard error holds `get-url`" |
| TA3-3 | RESOLVED | the copy-step and step 7 bullets: "… and no `set update.source_url`" |
| TA3-4 | RESOLVED | "`https://user:p@ss@example.invalid/a@b/r.git` is stored as `https://example.invalid/a@b/r.git`": a first-`@` strip keeps `ss@`, a last-`@`-anywhere strip gives `https://b/r.git`, so this one URL fails both wrong rules |

## Delta checked with no finding

- SE3-1: the failed-`get-url` recorder answer now holds the URL on both streams, so a `record_source` that folds git's
  standard error into its message, as D5 does, fails "neither output holds `token`".
- D9 "Writers" (SR3-1, DO3-1): the restated rule is `decide`'s, held by `test_the_decision` ("equal also beside an
  `in-progress`, a `held` `skipped` and a `held` `hold` record for that tag" give `current`; "for an older tag a new
  record") and E2E scenario 7; the AC-6.2 text row keeps "both writers".
- ST3-1 (`CMD_RECORD_SOURCE`) and the `insteadOf` residual change no oracle.

## Findings

### TA4-1 — `ftp://` has no case, and no case stores an `ftp(s)` URL
Severity: C
Location: design.md § Correctness Properties, AC-1.5; AC-7.2, AC-7.3
Defect: AC-1.5 and AC-7.2 now name four schemes. The AC-1.5 cases refuse `ftps://user:token@…`; no case holds <!-- pragma: allowlist secret -->
`ftp://`, and the AC-7.2 cases store no `ftp(s)` URL. A scheme set without `ftp` passes every listed test, and
`record-source` then commits an `ftp://user:token@` origin unchanged. <!-- pragma: allowlist secret -->
Proposed-edit: add `ftp://user:token@example.invalid/r.git` to the AC-1.5 refused URLs; in AC-7.2, AC-7.3 add <!-- pragma: allowlist secret -->
"`ftps://user:token@example.invalid/r.git` is stored as `ftps://example.invalid/r.git`". <!-- pragma: allowlist secret -->

### TA4-2 — The `?` and `#` ends of the authority have no case
Severity: C
Location: design.md § Correctness Properties, AC-7.2, AC-7.3; § D2 `strip_user_information`
Defect: D2 now ends the strip at "the next `/`, `?` or `#`" (BP3-2). Every listed URL holding an `@` has a `/` after
its host, so a strip that stops at `/` alone passes every case, and it stores `https://example.invalid?a@b` as
`https://b`.
Proposed-edit: in AC-7.2, AC-7.3 add "`https://example.invalid?a@b` and `https://example.invalid#a@b` are stored
unchanged".

## Coverage

U `test_framework_update_check.py`; S `test_framework_settings.py`; H `test_framework_update_line.py`; X
`test/test_framework_update_check_texts.py`; sN E2E scenario N, run by `.github/workflows/ci.yml` `verify`, `tests`
leg.

| Criterion | Tests | Falsifiable by | State |
|---|---|---|---|
| AC-1.1 | S | key set, order, default, kind, scope | COVERED |
| AC-1.2 | S | machine file raises | COVERED |
| AC-1.3 | U; s4 | no process, no file, 13; beside -1 and `ext::` | COVERED |
| AC-1.4 | U; s4 | same, 14; empty URL beside -1 | COVERED |
| AC-1.5 | U; s6 | 1, key named, no `token`, no process; `HTTPS://`, `ftps://`, `http://user@`; three URLs listed once | COVERED |
| AC-2.1 | U | range, formula, hash seeds, host name passed | COVERED |
| AC-2.2 | U; s1, s7 | rev-parse only; re-decided record; same bytes | COVERED |
| AC-2.3 | U | each stale form lists | COVERED |
| AC-2.4 | U; s5 | held lock, 12 | COVERED |
| AC-2.5 | U | judged again under the lock; lock free after | COVERED |
| AC-3.1 | U | argv, env, files not `PIPE`, listing read from the file, timeout | COVERED |
| AC-3.2 | U | argv and `open` recorders | COVERED |
| AC-3.3 | U | order vs hooklib, mixed listing | COVERED |
| AC-3.4 | U; s6 | four failures, files kept | COVERED |
| AC-3.5 | U; s3 | replace order, retry, failed replace keeps the stamp, stamp is `now` | COVERED |
| AC-4.1 | U | exact members, hooklib names | COVERED |
| AC-4.2 | U; s1, s8 | `installed_tag` cases; `current` beside kept records | COVERED |
| AC-4.3 | U; s3 | record bytes kept | COVERED |
| AC-4.4 | U; s2 | ages 0, 2, day reached | COVERED |
| AC-4.5 | U; s1 | line and exit per state, listed and recorded | COVERED |
| AC-5.1 | H; s1, s7, s8 | exact line | COVERED |
| AC-5.2 | H; s3 | waiting vs in progress | COVERED |
| AC-5.3 | H; s1 | after `FRAMEWORK STALE`, before the place header; no-line cases | COVERED |
| AC-5.4 | H | no process, stubs uncalled | COVERED |
| AC-6.1 | X | once, after the network phrase | COVERED |
| AC-6.2 | X | exits, files, states, writers | COVERED |
| AC-7.1 | X | option order, skip | COVERED |
| AC-7.2 | X; U | copy-step phrases, no `set update.source_url`; stored values, no `token`, 1 naming `get-url`, 2; the child run from a project with its own `origin` | COVERED |
| AC-7.3 | X; U | step 7 phrases, no `set update.source_url`; the same command | COVERED |
| AC-7.4 | X | list entry, `get` checks, `no user information` | COVERED |
| AC-7.5 | X | map names both | COVERED |
| AC-8.1 | s1 to s8 | child processes, bare repository | COVERED |
| UB-1 | H; X | no process; network phrase | COVERED |
| UB-2 | `test_release_install_instructions.py` | `ls-remote --tags origin` | COVERED |
| UB-3 | S; H; `test_delivery_gates.py` | defaults, kinds, scopes; `steward` beside a broken GitLab file | COVERED |

CLEAN (0 A, 0 B, 2 C); 35 COVERED, 0 GAP.

Verdict: READY
