# Test architect — tasks review, iteration 01 (issue #93)

No A and no B. Every criterion has a TEST task, or existing rows that pin unchanged behaviour, in a capture that comes
before its IMPL task. Each red can fail. The paired commands collect their modules: the root `pyproject.toml`
`testpaths` with `--import-mode=importlib` collects the new `test_*.py` files, and `test/forge/pytest.ini` and
`test/forge_gitlab/pytest.ini` (`python_files = forge_*.py`) collect both `forge_framework_update.py` files. The CI
`forge` and `forge-gitlab` jobs run those suites. Within each wave the tasks own disjoint files. Each one depends only on
an earlier wave or on a TEST task of its own wave.

### C1 — T-1.9's red fails on a TypeError, not on an assertion
Severity: C
Location: tasks.md § Wave 1, T-1.9
Defect: until T-1.14 lands, `_invoke_together` in `test/forge/ephemeral.py`, which the GitLab suite reaches as
`_REUSED._invoke_together`, has no `directories` parameter. A T-1.9 row that passes one therefore fails on `TypeError`.
T-1.8 asserts the parameter through `inspect.signature` first and T-1.9 does not, which goes against the Conventions
bullet "Red on an assertion".
Material-because: none at A/B. The row still fails red and passes green, and no criterion is left untested.
Proposed-edit: In T-1.9, after "through `_REUSED._invoke_together`," insert "its `directories` parameter asserted
through `inspect.signature` first, as T-1.8 does,".

### C2 — The wave-1 green capture leaves out two suites that read the usage blocks T-1.12 and T-1.13 edit
Severity: C
Location: tasks.md § Wave 1, the green set
Defect: `src/payload/test/test_github_api_issue_search.py` parses `github_wrapper.py`'s `__doc__` usage block
(`test_the_usage_entry_names_the_options_the_exit_codes_and_the_forge_rules`, `_usage_entries`) and the `issue`
group that `claim.register` builds. `src/payload/test/test_gitlab_api_issue_search.py` reads `gitlab_wrapper.py`'s
`__doc__`. T-1.12 changes both the GitHub usage block and `claim.register`, and T-1.13 changes the GitLab usage block.
No local capture runs either suite, so only CI does.
Material-because: none at A/B. CI's suite runs both, so no wave breaks.
Proposed-edit: In the Wave 1 green sentence, after `src/payload/test/test_github_api_issues.py` insert
`src/payload/test/test_github_api_issue_search.py src/payload/test/test_gitlab_api_issue_search.py`.

## Coverage

| Criterion | Test task(s), capture | Status |
|---|---|---|
| AC-1.1 | T-3.1 (wave-3 red) | COVERED |
| AC-1.2 | T-2.1 | COVERED |
| AC-1.3 | T-2.1 | COVERED |
| AC-1.4 | T-2.1 (property) | COVERED |
| AC-1.5 | T-2.1; T-3.2, T-3.3 (CI) | COVERED |
| AC-1.6 | T-1.2 (gate rejects `framework-release` today); T-3.1 | COVERED |
| AC-1.7 | T-2.1 | COVERED |
| AC-2.1 | T-2.1 (property); T-3.2, T-3.3 | COVERED |
| AC-2.2 | T-2.1 (property) | COVERED |
| AC-3.1 | T-2.1 | COVERED |
| AC-3.2 | T-2.1 | COVERED |
| AC-3.3 | T-2.1 | COVERED |
| AC-3.4 | T-2.1 | COVERED |
| AC-3.5 | T-2.1 | COVERED |
| AC-3.6 | T-2.1 | COVERED |
| AC-4.1 | T-2.1; T-3.2, T-3.3 | COVERED |
| AC-4.2 | T-2.1, T-3.1; T-3.2, T-3.3 | COVERED |
| AC-5.1 | T-3.1 | COVERED |
| AC-5.2 | T-2.1 (property) | COVERED |
| AC-5.3 | T-2.1 (property) | COVERED |
| AC-5.4 | T-2.1 (property); T-3.2, T-3.3 | COVERED |
| AC-6.1 | T-2.1 | COVERED |
| AC-6.2 | T-2.1 | COVERED |
| AC-6.3 | T-2.1 | COVERED |
| AC-7.1 | T-1.3 (`issue` group `required=True`: argparse exit 2) | COVERED |
| AC-7.2 | T-1.4, T-1.6 (no `list-prs`, no `mr list` today: exit 2) | COVERED |
| AC-7.3 | T-1.5 (no GitHub `label`: exit 2), T-1.7 (GitLab exit 1 today) | COVERED |
| AC-8.1 | T-2.1 | COVERED |
| AC-8.2 | T-2.1 | COVERED |
| AC-8.3 | T-2.1 | COVERED |
| AC-9.1 | T-3.1 | COVERED |
| AC-9.2 | T-3.1 | COVERED |
| AC-10.1 | T-1.8, T-1.9; T-3.2, T-3.3 (CI `forge`, `forge-gitlab`; layout tests in wave-3 green) | COVERED |
| AC-10.2 | T-3.2, T-3.3 (CI) | COVERED |
| UB-1 | T-1.2 and the existing gate rows | COVERED |
| UB-2 | T-1.2 | COVERED |
| UB-3 | T-1.1; existing check rows; `test_framework_update_check_texts.py` (wave-3 green) | COVERED |
| UB-4 | existing claim rows of both compat suites (wave-1 green), `test_selection_dependencies.py` (wave-3 green), `forge_claim_race.py` (CI) | COVERED |
| UB-5 | T-1.7; fork parity, `test_github_api_issues.py`, `test_gitlab_wrapper_compat.py` (wave-1 green) | COVERED |
| UB-6 | T-3.1, paired with AC-1.6's row so it cannot pass vacuously | COVERED |

COVERED 40, GAP 0. 0 A, 0 B, 2 C, 0 D.

Verdict: READY
