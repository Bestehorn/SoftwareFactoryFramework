# Test architect — design review, iteration 03 (issue #173, delta 7f81659..83a3cca)

## Iteration-02 finding

- **T11 RESOLVED (corrected form, DL-021).** design.md § Testing Strategy, `test/test_framework_release.py`, the token
  bullet: "`main` with `publish --token-stdin`, `publish_release` and `token_file` monkeypatched and recording (so no
  file is written): an empty standard input exits 1 and calls neither, a token runs `publish_release` inside
  `token_file` given `main`'s `root` and that token." Each wrong `main` fails:
  - It skips the empty-line refusal: the fake `token_file` records a call.
  - It writes its own file instead of calling `token_file`: no enter is recorded.
  - It calls `publish_release` outside the block: the recorded order is not enter, publish, exit.
  - It passes another root or token: the recorded arguments differ.

  DL-021's "calls neither" in place of "before any git call" is correct. With `publish_release` faked, D6 makes no
  git call to observe, and D4 makes `main` a thin layer that runs no git before D6. Restating "every case" as "every
  file written" under `tmp_path` keeps the bullet consistent with `main`'s real `root`: no file is written there.

## The corrected draft line

"`main` with `notes`, its `sys.stdout` a `cp1252` text stream with `\r\n` line ends over a byte buffer … leaves in that
buffer exactly the draft's UTF-8 bytes, a subject holding `—` included."

- **It fails on every text-layer write.** Measured with `io.TextIOWrapper(io.BytesIO(), encoding='cp1252',
  newline='\r\n')` and a draft holding `—`:
  - `write` without a flush leaves the buffer `b''`.
  - `write` with a flush gives `\x97` and `\r\n`.
  - `reconfigure(encoding='utf-8', errors='replace')`, the `github_wrapper._force_utf8_output` form DL-020 rejects,
    gives UTF-8 but keeps `\r\n`.
  - Only `buffer.write` of the UTF-8 bytes is equal.

  The oracle is equality, so all three wrong forms fail. DL-021's premise holds too: `_pytest/capture.py`
  `CaptureIO` is `encoding="UTF-8", newline=""`, so `capsysbinary` could not tell these forms apart.
- **It runs in CI's `verify` job on `ubuntu-latest`.** The stream is an in-memory object whose newline is explicit, so
  `os.linesep` is not involved. `cp1252` is a standard-library codec on every platform. `test/` is in `pyproject.toml`
  `testpaths`. The `tests` leg runs `scripts/run_tests.py` over the whole suite (`scripts/run_checks.py` `CHECKS`).
- **Which draft it compares against is not stated.** See T12.

## New findings

### T12 — The draft test of `main` gives `main` no way to reach a repository the test controls
Severity: C
Location: design.md § Testing Strategy, `test/test_framework_release.py`, "The draft" bullet
Defect: D4 fixes `main`'s `root` to `Path(__file__).resolve().parents[1]`, and `framework_update_issue.GitRunner`
runs git with `cwd=root`. Unlike the token case, the bullet names no monkeypatch. So `main notes`, as written, runs
`ls-remote --tags origin` and `git log` in the tool's own checkout, where the test can create no commit whose subject
holds `—`. The oracle still holds once `draft_notes` is faked, so this is a clarification, not a gap.
Proposed-edit: replace "`main` with `notes`, its `sys.stdout`" with "`main` with `notes` and `draft_notes`
monkeypatched to answer a draft whose change item holds `—`, its `sys.stdout`". Replace "exactly the draft's UTF-8
bytes, a subject holding `—` included" with "exactly that draft's UTF-8 bytes".

The rest of the delta changes no oracle:
- `token_file` now uses `Path.touch(mode=0o600, exist_ok=False)` and then `write_bytes`, as `test/forge/ephemeral.py`
  `_write_clone_credential` does. A `finally` that wraps the `touch` still deletes an existing file, so "its bytes are
  unchanged" still fails it.
- `release_tags(listing=listing)` matches `framework_update_check.release_tags(*, listing: bytes)`.
- The dispatch-ref sentence and "not yet `completed`" touch no test: the AC-1.4 table refuses any listed run without a
  `success`.

## Coverage

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | `test_release_workflow.py`: `v**`, dispatch input, permissions, exact `RELEASE_TAG` env | COVERED |
| AC-1.2 | unit property and example; forge misnamed tag | COVERED |
| AC-1.3 | unit off-trunk, tip, ancestor; forge published once | COVERED |
| AC-1.4 | unit fake-forge cases; forge published once; forge `test_a_tag_without_trunk_ci_publishes_nothing` | COVERED |
| AC-2.1 | unit success path; forge published once | COVERED |
| AC-2.2 | unit published and draft; forge second publish | COVERED |
| AC-2.3 | unit steps 4 and 9, same-commit re-tag | COVERED |
| AC-3.1 | unit lightweight tag | COVERED |
| AC-3.2 | unit table (changes rows split); `previous_release_tag` property; draft round trip; `main notes` bytes | COVERED |
| AC-3.3 | unit table (operator rows split) | COVERED |
| AC-3.4 | `contract_line` table; `check_notes` contract rows; `CONTRACT_CASES` | COVERED |
| AC-3.5 | unit table, out of order | COVERED |
| AC-3.6 | unit table, `details` entry names the part | COVERED |
| AC-4.1 | `NOTES_CASES`; retarget test via `assert_update_body` | COVERED |
| AC-4.2 | `CONTRACT_CASES` with contradicting-notes and GitLab rows; forge update tests, both forges | COVERED |
| UB-1 | `framework_update_check.py` unedited; its existing suite | COVERED |
| UB-2 | `NOTES_CASES`, retarget test, unshaped `SOURCE_TAGS` | COVERED |
| UB-3 | `CONTRACT_CASES` record of the git commands naming the framework URL | COVERED |
| UB-4 | `assert_question_body`, forge `_assert_question` twins, `assert_ask_body` unedited; `assert_update_body` | COVERED |
| UB-5 | the four tests unedited; `test_release_workflow.py` `ci.yml` permissions and concurrency | COVERED |
| UB-6 | `test_toolchain_integrity.py`; `test_release_workflow.py` manifest check | COVERED |

COVERED 21, GAP 0. D8's `--token-stdin` path in `main` is now tested (T11).

Verdict: READY
A=0 B=0 C=1 D=0
