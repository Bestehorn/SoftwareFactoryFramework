# Standards review — design iteration 01 (issue #85)

### B1 — The three new product test modules are named outside the `not_installed` convention, so the next promotion installs them into this repository's `test/`
Severity: B
Location: design.md § Testing Strategy (rows "contract", "GitHub through `main`", "GitLab through `main`"); § D2 ("`test_ci_contract.py` asserts the two files are identical"); § Acceptance Criteria Mapping
Defect: `src/payload/test/test_ci_contract.py`, `test_github_ci_group.py` and `test_gitlab_ci.py` match no `config/toolchain.json` `not_installed` entry. Every existing wrapper test is named by one of `test_github_api_*.py`, `test_github_wrapper_*.py`, `test_gitlab_api_*.py` or `test_gitlab_wrapper_*.py`, with the reason "the product suite (src/payload/test/) runs it on every change". So at the next `--release` regeneration, `scripts/toolchain_manifest.py` `installed_files` sends these three through `install_path`, LAYOUT row `("src/payload/", "")`, and lists them as toolchain files `test/test_ci_contract.py`, `test/test_github_ci_group.py` and `test/test_gitlab_ci.py`. Under the established by-path fixture load (`test_github_wrapper_marker.py` `FIXTURES_PATH = HERE / "github_wrapper_fixtures.py"`, `test_gitlab_wrapper_marker.py` `FIXTURES_FILE`), each installed copy would then resolve `test/github_wrapper_fixtures.py` or `test/gitlab_wrapper_fixtures.py`. The manifest records both of those as not installed, along with `gitlab_wrapper.py` and `gitlab_api/*`.
Material-because: regression. The promotion that carries this change would install three toolchain tests that cannot load their fakes in this repository. Also unmaintainable-by-rule `testing.md` 3: a command module's test is named `test_<forge>_api_<module>.py`, as `test_github_api_call.py` and `test_gitlab_api_call.py` cover `commands/call.py`.
Proposed-edit: rename throughout design.md:
- `src/payload/test/test_github_ci_group.py` → `src/payload/test/test_github_api_ci_group.py`
- `src/payload/test/test_gitlab_ci.py` → `src/payload/test/test_gitlab_api_ci.py`
- `src/payload/test/test_ci_contract.py` → `src/payload/test/test_github_api_ci_contract.py` (it covers `github_api/commands/_ci_contract.py` and its GitLab twin)

### B2 — `print_document` duplicates both packages' `print_json`
Severity: B
Location: design.md § D2 (what `_ci_contract.py` holds; the "Handlers keep each package's signature" sentence); § D8 (first sentence)
Defect: `_ci_contract.py` gains `print_document`, which writes the same two-space-indented JSON and line end as `github_api/commands/_common.py` `print_json` and `gitlab_api/commands/_common.py` `print_json`; D8 itself states that equivalence. The drivers already return the document, and each handler lives in its own package, where it can import that package's `print_json`. The byte-identity constraint covers only the forge-neutral half and does not force a third printer.
Material-because: unmaintainable-by-rule `design-principles.md` 2 (reuse before adding new abstractions). A change to either package's printer would no longer reach the `ci` documents.
Proposed-edit: in D2, delete "; and `print_document`". Replace "each builds its `CiForge` and returns the driver's code." with "each builds its `CiForge`, writes the driver's document with its package's `_common.print_json`, and returns the driver's code."

### C1 — The D2 reuse list reads as complete but omits names the adapters read that already exist
Severity: C
Location: design.md § D2 "Reuse instead of copies inside each package"
Defect: The list imports the record ids, a few constants and three helpers, but none of the following, which the D5 to D7 adapters also read:
- GitHub, `ci.py`: `PATH_OWNER`, `PATH_REPO`, `PATH_RUN_ID`, `PATH_JOB_ID`, `PATH_WORKFLOW_ID`, `QUERY_PER_PAGE`, `QUERY_STATUS`, `QUERY_FILTER`, `FIELD_ID`, `FIELD_HTML_URL`, `FIELD_WORKFLOWS`, `FIELD_WORKFLOW_RUNS`, `FIELD_JOBS`, `FIELD_STEPS`, `FIELD_STARTED_AT`, `FIELD_COMPLETED_AT`, `_json_object`, `_listed`.
- GitHub, `_common.py`: `FIELD_NAME`, `FIELD_STATUS`, `FIELD_CONCLUSION`, `FIELD_NUMBER`.
- GitLab, `pipeline.py`: `FIELD_ORDER_BY`, `FIELD_SORT`, `FIELD_PER_PAGE`, `FIELD_SCOPE`, `FIELD_STATUS`, `FIELD_WEB_URL`, `FIELD_NAME`, `_json_object`, `_json_list`.
- GitLab, `_common.py`: `FIELD_ID`, `PATH_PROJECT`.

An implementer who follows the list as written would redefine them.
Proposed-edit: append to that paragraph: "Every other path, query or field name and JSON-shape helper the adapters read is imported from `ci.py`, `pipeline.py` or the package's `_common.py` where one is defined there, never redefined."

NOT-CLEAN (0 A, 2 B)
