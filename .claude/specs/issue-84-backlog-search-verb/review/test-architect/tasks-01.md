# Test architect — tasks review, iteration 01 (tasks.md at eb66ed0)

### C1 — Wave 3's base failure is stated for both forges but holds for GitLab only
Severity: C
Location: tasks.md § Wave 3, the "Run:" paragraph
Defect: "(on the base each fails at once on the verb's argparse exit 2, an assertion)" holds only for 3.2. 3.1's
module fixture calls `push_branch` on the `forge_ephemeral` module, and `test/forge/ephemeral.py` lacks it until 3.3,
so on the base the GitHub cases error at fixture setup. After wave 2 the verb exists, so neither suite can be red.
Proposed-edit: replace the parenthesis with "(on the base the GitLab cases fail at once on the verb's argparse exit 2,
an assertion, and the GitHub fixture on the `push_branch` 3.3 adds; after wave 2 neither can be red)".

### C2 — The docstring test's red depends on a guard the tasks do not name
Severity: C
Location: tasks.md § 2.1 and § 2.2, "D9's docstring test"
Defect: The test walks the entry "from the line naming `issue search`". No usage line on the base names it, so a
walk written with `next(...)` or `.index(...)` fails with StopIteration or ValueError, not an assertion. The Rules'
guards cover only a missing file, module or method. Reading "every option string of the verb's parser" from the
parser has the same hazard: `claim.py`'s `issue` group has no `search` choice. 2.4 guards its own parser read
("each first asserted to hold the verb"), but 2.1 does not.
Proposed-edit: in 2.1, after "D9's docstring test (" insert "first asserting that a usage line names `issue search`
and, before reading the verb's parser, that the parser holds the verb, as 2.4 does; ". In 2.2, replace "D9's docstring
test." with "D9's docstring test, guarded as in 2.1.".

### C3 — 1.4's red sentence leaves out a row that is green on the base
Severity: C
Location: tasks.md § 1.4, "Red:"
Defect: The PRESENT row "open AND closed" at `RUNG_2_SETUP_KIRO` is also green on the base:
`prompts/setup-kiro.txt` "## Rung 2 —" already says "Search open AND closed issues through the wrapper". The
Section's "issue search" and "the same spelling on" rows and its two ABSENT rows are red, so AC-7.1's Rung 2 site is
still tested, but the sentence names only the UB-4 rows as green.
Proposed-edit: replace "the UB-4 rows are green on the base by design" with "the UB-4 rows and the `open AND closed`
row at `RUNG_2_SETUP_KIRO` are green on the base by design".

### D1 — The marker modules' "every request is served" sentence goes stale with the new row
Severity: D
Location: tasks.md § 2.5
Defect: Each marker module says its fake answers every request that a wrapper without the guard sends for
`REFUSED_ARGV`: the module docstrings, `served_routes` and `script_served_answers`. The fake serves no search, so
that sentence is no longer true for `issue search xx`. A wrapper without the guard still fails the row, because its
search request is unrouted (GitHub `pytest.fail`) or unscripted (GitLab `AssertionError`).
Proposed-edit: append to 2.5 "; each module's sentence that the fake answers every `REFUSED_ARGV` request names
`issue search xx` as the row whose search is not served".

## Judged as asked

Red on the base, per TEST task, checked against the files:
- 1.1, 1.2, 2.3: the new modules are reached only inside a test body, after `assert path.is_file()`, so the red is
  an assertion (a Hypothesis falsification for PR). `test/test_forge_gitlab_layout.py` `_load_by_path` is the
  stated precedent.
- 1.3: an `assert` that `page_responses` is callable.
- 1.4: Section text is read at test time (`Section._span`), and row ids use only path and label, so collection is
  clean. The G.4 starts occur once in each file, and every branch phrase lies before the first blank line.
- 2.1, 2.4: `main` raises argparse's `SystemExit(2)`, which the cases must convert anyway for the AC-2.5 refusals
  (`fx.exit_code_of`, as `test_github_wrapper_compat.run_main` does). 2.4 asserts that each parser holds the verb.
- 2.2: `gitlab_wrapper_fixtures.run_main` returns the `SystemExit` code.
- 2.5: checked on both modules. On the base, `run_main` catches the exit 2. The exit, request, steward and stdout
  assertions pass, and the single log record naming `sff_test_marker` is absent, so the failure is an assertion.
  GitLab's no-config row expects 1 and gets 2, also an assertion.

The AC-2.5 `main` refusals pass on the base, and that is acceptable. AC-2.5 has red tests in wave 1 (1.1's
refusal examples and `refuse_usage`, and 1.2's properties). After the implementation, each `main` case still fails
when a request is sent or the code differs. The handler-side "filter with `--kind commit`" case discriminates on
GitHub, because the default `Project` carries the credential: without it, `_load_token` would also give exit 2 and
send no request.

UB-4's branch rows pass on the base, and that is acceptable. They are unchanged-behaviour rows, and they fail if 1.7
or 1.8 drops a branch sentence.

## Coverage

GH `test_github_api_issue_search.py`, GL `test_gitlab_api_issue_search.py`, CC `test_github_api_search_contract.py`,
PR `test/test_github_api_issue_search_properties.py`, TR `test_github_api_transport.py`, VI
`test/test_wrapper_verb_instructions.py`, FG both `forge_issue_search.py` (F.1: CI jobs `forge`, `forge-gitlab`).

| Criterion | TEST task(s) | Status |
|---|---|---|
| AC-1.1 | 2.1, 2.2 | COVERED |
| AC-1.2 | 2.1, 2.2 | COVERED |
| AC-1.3 | 2.1, 2.2, 2.3 | COVERED |
| AC-1.4 | 1.2, 2.1, 2.2 | COVERED |
| AC-2.1 | 1.1, 2.4 | COVERED |
| AC-2.2 | 2.1, 2.2, 2.4 | COVERED |
| AC-2.3 | 2.1, 2.2 | COVERED |
| AC-2.4 | 2.1, 2.2 | COVERED |
| AC-2.5 | 1.1, 1.2, 2.1, 2.2 | COVERED |
| AC-2.6 | 2.1, 2.2 | COVERED |
| AC-2.7 | 1.1, 2.1, 2.2, 2.4 | COVERED |
| AC-3.1 | 1.2, 1.3, 2.1, 2.2 | COVERED |
| AC-3.2 | 2.1, 2.2 | COVERED |
| AC-3.3 | 2.1, 2.2 | COVERED |
| AC-4.1 | 2.1, 2.2 | COVERED |
| AC-4.2 | 2.1, 2.2 | COVERED |
| AC-5.1 | 2.1, 2.2 | COVERED |
| AC-5.2 | 2.4 | COVERED |
| AC-6.1 | 3.1, 3.2 (verdict F.1) | COVERED |
| AC-6.2 | 3.1, 3.2 (verdict F.1) | COVERED |
| AC-7.1 | 1.4 | COVERED |
| AC-7.2 | 1.4 | COVERED |
| AC-7.3 | 2.1, 2.2 | COVERED |
| AC-7.4 | 1.4, 2.1, 2.2 | COVERED |
| UB-1 | 1.3, F.2 | COVERED |
| UB-2 | F.2 | COVERED |
| UB-3 | 2.5 | COVERED |
| UB-4 | 1.4 | COVERED |
| UB-5 | F.2 | COVERED |

TEST-READY (29 COVERED, 0 GAP)

CLEAN
