# Verifier report: issue #187 (PR 201)

Worktree `.claude/worktrees/issue-187`, branch `issue-187-quote-safe-text-channels`, HEAD
`d4df2b6a0d0ffd1d4f75c772324fc1383899e3b3`, change `7c1f32f..HEAD`. Every capture named below is under `evidence/verify/`.  # pragma: allowlist secret

## 1. Whole-suite verdict

CI run 52462812269 (`wait-run` exit 0) is `completed` / `success`. Its `head_sha` is `d4df2b6a…`, the worktree HEAD.
Job summaries: verify (tests) 8485 passed and 1273 passed; forge 53 passed; forge-gitlab 50 passed; installer-e2e
8 passed on Windows and 8 passed on Ubuntu. No job reports a skip. The E2E case
`test_quote_bearing_text_and_a_phrase_cross_no_argv` shows `PASSED [ 86%]` in forge and `PASSED [ 80%]` in
forge-gitlab. Capture: `full-suite.txt`.

## 2. Mutants

Each mutant was undone with `git checkout -- <file>`, and the tracked diff was empty after each one.

| Id | Mutation | Tests run | Result | Capture |
|---|---|---|---|---|
| W1-a | `LINE_ENDS = ("\n", "\r\n")` in both `text_file.py` | text_file + properties | 16 failed | mutant-wave-1a.txt |
| W1-b | steward `REASON_FILE_ENCODING = "utf-8"` (BOM kept) | text_file, properties, steward row | 7 failed | mutant-wave-1b.txt |
| W1-c | steward `--reason-file` outside the `--reason` group | 4 steward reason rows | 2 failed | mutant-wave-1c.txt |
| W1-d | not-UTF-8 refusal without `from None`, both copies | text_file + properties | 2 failed | mutant-wave-1d.txt |
| W2-a | `search_text` drops the phrase's `"`, both copies | contract, both adapters, properties | 27 failed | mutant-wave-2a.txt |
| W2-b | GitHub `--field-file` `type=raw_file_member` | both GitHub call suites | 5 failed | mutant-wave-2b.txt |
| W2-c | `_steward_arguments` hands `--reason <path>` | test_wrapper_delivery.py | 1 failed | mutant-wave-2c.txt |
| W2-d | GitLab `--raw-field-file` dest outside `ARG_FIELDS` | both GitLab call suites | 7 failed, 3 of them destructive-gate rows | mutant-wave-2d.txt |
| W2-e | `checklist --tick` pair under dest `untick` | golden compat, fork parity | 11 failed | mutant-wave-2e.txt |
| W2-f | GitLab `mr create` title group not required | test_gitlab_api_mr.py | 1 failed | mutant-wave-2f.txt |
| W2-g | GitLab `issue comment` body group not required | test_gitlab_wrapper_compat.py | 1 failed | mutant-wave-2g.txt |
| W2-h | GitHub `from_args` outside the refusal `try` | test_github_api_issue_search.py | 2 failed | mutant-wave-2h.txt |
| W2-i | `from_args` accepts `QUERY` with `--query-file`, both copies | contract, both adapters | 6 failed | mutant-wave-2i.txt |
| W2-j | GitLab `--description` pair in the `--name` group | test_gitlab_api_label.py | 9 failed | mutant-wave-2j.txt |
| W2-k | `searchable_phrase` accepts `"`, both copies | contract, adapters, properties | 18 failed | mutant-wave-2k.txt |
| W3-a | `wrapper-text.md` says "Windows PowerShell" without 5.1 | verb instructions, remote sync | 1 failed | mutant-wave-3a.txt |
| W3-b | Kiro orchestrator 3b e back to `--body '<note>'` | verb instructions, remote sync | 3 failed | mutant-wave-3b.txt |
| W3-c | `setup-kiro.txt` loop without `wrapper-text` | verb instructions, remote sync, install layout | 1 failed | mutant-wave-3c.txt |

Green on the restored tree: `restored-green.txt` shows 2105 passed (every file above, with the four reason-file node ids
of `test_merge_steward.py`). `restored-green-2.txt` shows 497 passed after W2-k and W1-d.

## 3. Vacuity scan

- The test diff adds no `skip`, `skipif`, `xfail`, `importorskip`, deselect or `collect_ignore`. The only marks it adds
  besides `parametrize` are three `pytest.mark.usefixtures("scripts_on_path")`. The diff does not touch
  `pyproject.toml`, `pytest.ini` or any `conftest.py`.
- The diff removes five `assert` lines, and the same hunk replaces each with a stricter one: `_named` now checks with
  `hasattr`; the adapter document checks now take `query`; the key check now uses `DOCUMENT_KEYS`, which includes
  `query`; and GitLab's forge no-hit checks moved into `_assert_no_hit`, which still asserts exit 10 and the exact
  document.
- Lines removed from the golden fixtures, fork parity, GitLab compat and the four `call` suites are comments or
  docstrings only. The UB-2 golden rows `body-file`, `body-file-crlf` and `exit-1/body-and-body-file` are still present.
- Twelve new or changed tests have no `assert` of their own. Each one delegates to a helper that asserts: `run_form`
  (exit code, exact requests, output), `_assert_no_hit`, `judge`, `assert_search`, `_judge_logged`, `run_refusal` or
  `assert_class_refusal`. Each of the twelve failed in a red capture or under a mutant.

## 4. Red for the right reason

| Capture | Result | Failure lines |
|---|---|---|
| red-wave-1.txt | 91 failed, 247 passed | 91 `AssertionError` |
| red-wave-2.txt | 307 failed, 1312 passed | 307 `AssertionError` |
| red-wave-3.txt | 86 failed, 318 passed | 86 `AssertionError` |

None of the three captures shows a collection error or any other exception type (a grep for ImportError, TypeError,
SystemExit and the other exception names found 0 lines). Some wave-1
rows fail on the `assert path.is_file()` guard from tasks.md, which turns a missing module into an assertion failure.
Mutants W1-a to W1-d test those rows' behaviour separately.

## 5. Criteria → falsifying test → evidence

| Criterion | Test | Evidence | Result |
|---|---|---|---|
| AC-1.1, AC-1.2 | phrase property; adapter phrase rows; forge E2E | W2-a; CI E2E | FAILED-TO-REFUTE |
| AC-1.3 | `search_text` and request rows | W2-a | FAILED-TO-REFUTE |
| AC-1.4 | `searchable_phrase` rows, property, adapter exit 2 naming `--phrase` | W2-k | FAILED-TO-REFUTE |
| AC-1.5 | E2E argv-has-no-`"` assert; adapter rows; text rows | CI E2E; W3-a | FAILED-TO-REFUTE |
| AC-2.1 | golden `c_only` rows, compat, label, call, steward, delivery, E2E | W2-e, W2-d, W2-j, W1-b, W2-c; pulls.py and GitHub label rows red→green | FAILED-TO-REFUTE |
| AC-2.2 | reader rows, read-back property, E2E read-back | W1-a, W1-b | FAILED-TO-REFUTE |
| AC-2.3 | `call` member-order rows | W2-b, W2-d | FAILED-TO-REFUTE |
| AC-2.4 | both-given rows | W1-c, W2-i, W2-j | FAILED-TO-REFUTE |
| AC-2.5 | neither-given and no-source rows | W2-f, W2-g, W2-h | FAILED-TO-REFUTE |
| AC-2.6 | relative-path and `-` rows | W1-a (dash rows) | FAILED-TO-REFUTE |
| AC-3.1, AC-3.2 | missing, directory, non-UTF-8 rows | red-wave-1/2 falsifications | FAILED-TO-REFUTE |
| AC-3.3 | not-JSON field-file rows | W2-b | FAILED-TO-REFUTE |
| AC-3.4 | content-sentinel and `from None` rows | W1-d | FAILED-TO-REFUTE |
| AC-4.1 to AC-4.3 | `query` document rows (exit 0 and 10), equivalent fakes, E2E | W2-a; red-wave-2 | FAILED-TO-REFUTE |
| AC-5.1 | `wrapper-text.md` presence rows | W3-a | FAILED-TO-REFUTE |
| AC-5.2 | site rows and inline-body absence rows | W3-b | FAILED-TO-REFUTE |
| AC-5.3 | setup-prompt install rows | W3-c | FAILED-TO-REFUTE |
| UB-1 | existing golden, compat, call and parity rows; steward default reason | W2-e failed 8 existing checklist rows; CI green | FAILED-TO-REFUTE |
| UB-2 | golden `body-file` rows, unchanged | not among removed lines; CI green | FAILED-TO-REFUTE |
| UB-3 | `QUERY`-only request row; `hits`/`cut` rows | red-wave-2 → green; CI green | FAILED-TO-REFUTE |

Changed lines: tests exercise every changed implementation module. In `gitlab_wrapper.py` only the module docstring
changed: the ASTs of both versions, without the docstring, are equal when both are decoded as UTF-8. The two copies of
`text_file.py` are byte-identical (`cmp`), and so are the two copies of `_search_contract.py`.

## Tree

The tracked tree is restored: `git diff --quiet` and `git diff --cached --quiet` passed after every mutant and at the
end, and HEAD is still d4df2b6. Untracked paths: this report and `evidence/verify/`, both written by the verifier, and
`evidence/ci-verdict.txt`, which appeared during the run and which the verifier did not write or touch.

VERIFIED
