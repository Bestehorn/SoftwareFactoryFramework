# Test Architect — tasks review, iteration 01

## Findings

### C1 — the `MarkingHost` re-runs name no oracle of their own
Severity: C
Location: tasks.md § 1.3 (AC-3.3, UB-5)
Defect: "ending as on `FakeHost`" can be read as a differential comparison of two hosts' end states, whose comment
texts differ by the marker, so it does not say which assertion the re-run makes.
Material-because: clarification only; the scenarios' existing assertions (substring and count checks in
`test_merge_steward.py`) are the oracle and hold on marked texts.
Proposed-edit: replace "ending as on `FakeHost`" with "each scenario's own assertions holding unchanged".

### C2 — one changed-marker example cannot reject both partial readers
Severity: C
Location: tasks.md § 1.1 (AC-1.1)
Defect: a single "marker with one character changed" example rejects either a reader that checks only `<!--`/`-->`
or one that checks only the name, never both; 1.2's "drawn without `<`" property rejects neither in practice.
Material-because: clarification of an existing example; no criterion or test is added.
Proposed-edit: replace "the marker with one character changed" with "the marker with one character of its `<!--`
changed and the marker with one character of its name changed".

### D1 — a DOCS task carries `Validates:`
Severity: D
Location: tasks.md § F.2
Defect: F.2 lists `Validates: AC-1.1, AC-2.1`, but it holds no oracle; 1.1, 1.2 and 2.1 to 2.3 validate those ids.
Proposed-edit: replace "Validates: AC-1.1, AC-2.1 (documented, design D2)" with "Documents: design D2".

## Coverage

Red column: what makes the TEST task fail before its IMPL. "Green both" marks an unchanged-behaviour or invariance
assertion, which the tasks preamble expects green before and after.

| Criterion | TEST task(s) | Kind | Red before IMPL | Verdict |
|---|---|---|---|---|
| AC-1.1 | 1.1, 1.2 | example + property | by-path helper asserts the missing `comment_marker.py` | COVERED |
| AC-1.2 | 1.1 | example | same | COVERED |
| AC-1.3 | 1.1 | example | same; `hasattr(ms, "COMMENT_MARKER")` | COVERED |
| AC-2.1 | 1.1, 1.2, 2.1, 2.2, 2.3 | example + property | unmarked body sent vs literal marked text | COVERED |
| AC-2.1 white space | 1.1, 1.2, 2.1, 2.2 | example + property | 1.1/1.2 missing module; wrapper `" "` green both | COVERED |
| AC-2.2 | 2.1, 2.2 | example | `hasattr` on `COMMENT_WRITE_OPERATIONS`; unmarked `call` body | COVERED |
| AC-2.3 | 1.1, 1.2, 2.1, 2.2 | example + property | missing module; marked `call` body green both | COVERED |
| AC-3.1 | 1.3 | example | recorded `_call` payload is the given text | COVERED |
| AC-3.2 | 1.3 | example | green both | COVERED |
| AC-3.3 | 1.2, 1.3 | property + example | `hasattr(ms, "marked_text")` in `MarkingHost` | COVERED |
| AC-4.1 | 3.1 | forge integration | written green; fails on an unmarked wrapper | COVERED |
| AC-4.2 | 3.2 | forge integration | same | COVERED |
| AC-4.3 | 3.1, 3.2 | forge integration | fails if the rendering shows the marker text | COVERED |
| AC-4.4 | 3.1, 3.2, F.1 | CI job | `forge`, `forge-gitlab` jobs on `pull_request` | COVERED |
| UB-1 | 1.3, 2.1, 2.2, 2.3 (unchanged golden cases) | example | green both | COVERED |
| UB-2 | 1.1, 2.1, 2.2 | example | green both | COVERED |
| UB-3 | 2.1, 2.2, 2.3 | example | green both | COVERED |
| UB-4 | 2.2; wave 2 runs of `test_*_api_call*.py` | example | green both | COVERED |
| UB-5 | 1.3 | example | `MarkingHost` `hasattr` | COVERED |
| UB-6 | 3.1, 3.2 | forge integration | green both | COVERED |

Structure: in each of waves 1 and 2 every TEST task precedes the IMPL tasks, and the tasks of a wave own disjoint
files. Wave 3 has no IMPL by design, and its forge modules match `python_files = forge_*.py` in `test/forge/pytest.ini`
and `test/forge_gitlab/pytest.ini`. F.1 names the `forge` and `forge-gitlab` jobs of `.github/workflows/ci.yml`. The
completeness scans of 2.1 and 2.2 can pass. Scanned over `github_api/families/issues.py` and `pulls.py`, the 2.1 rule
finds exactly D2's five ids. Over the GitLab families, the 2.2 rule finds exactly D2's ten: the `draft_notes` paths,
the emoji `award_emoji` records and `create#resolve-a-merge-request-thread`, which declares no `body`, all fall
outside it. Neither wrapper's `GATED_OPERATIONS` or `DESTRUCTIVE_OPERATIONS` refuses a comment write that 2.1 or 2.2
sends. Outside the files these tasks name, no test pins a posted comment body.

CLEAN
TEST-READY
