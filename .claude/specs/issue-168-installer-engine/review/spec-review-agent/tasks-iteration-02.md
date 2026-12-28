# spec-review-agent — tasks review, iteration 02 (delta 97c3187..30e7d7b)

## Iteration-01 A/B

- B1 — fixed. 1.5 writes `__init__.py` ("empty, as `github_api/__init__.py` is"), and its `Files:` names
  `src/payload/scripts/framework_installer/__init__.py` (three files).
- B2 — fixed. The old 1.4 is now `F.1 TEST` and the old 1.8 is `F.3 IMPL: (for F.1)`. The old F.1 is `F.2 E2E`, and it
  names "(task F.3)". The Wave 1 heading is renamed. No task still names 1.4 or 1.8. The Final tasks own disjoint
  files, and Wave 1 touches neither `test/e2e/` nor `.github/workflows/ci.yml`.

## New findings

### D1 — `load_installer()` is written with no argument but needs the test's `MonkeyPatch`
Severity: D
Location: tasks.md § preamble; § Wave 1, task 1.1 (`load_installer()`)
Defect: The preamble opens the `pytest.MonkeyPatch.context()` in the test body. 1.1 then runs `syspath_prepend` on
"the preamble's" context, so the helper has to receive that object, but both sites write the call with empty
parentheses. `test_framework_update_check.py` already has a helper of this kind, `load_hooklib(*, monkeypatch:
pytest.MonkeyPatch)`, which takes it by keyword.
Proposed-edit: in the preamble and in 1.1, write `load_installer(monkeypatch=<the context's MonkeyPatch>)`. In 1.1,
add "keyword-only, as `load_hooklib` takes it".

### D2 — The design's mapping row for AC-6.4 does not list the new `test_release_report`
Severity: D
Location: design.md § Testing Strategy, mapping table, row AC-6.4
Defect: Task 4.2 now validates AC-6.4 with `test_framework_installer_verifying.py::test_release_report`, but the
design's row still lists only `…commands.py::test_verify_online_names_release_mismatch`.
Proposed-edit: the AC-6.4 cell becomes "`…verifying.py::test_release_report`;
`…commands.py::test_verify_online_names_release_mismatch`".

CLEAN
