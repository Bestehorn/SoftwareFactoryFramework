# Test architect — tasks review, iteration 02 (delta dd43c84..HEAD)

## Iteration 1 findings

- B1 (3.3 writes the ledger outside this change): RESOLVED. 3.3 now writes the row "in this worktree with its
  `python scripts/memory_compile.py ledger add …`" and commits it "with wave 3, before the push". The worktree's
  `scripts/memory_compile.py` sets `ROOT = Path(__file__).resolve().parents[1]` and `LEDGER = ROOT / "docs" /
  "findings-ledger.md"`, so the row lands in this branch's `docs/findings-ledger.md`.
- C1 (exit-2 refusal cases are not red on the base): RESOLVED. The proposed sentence is in the rules as written.
- C2 (wave 3 has no red capture): RESOLVED. The proposed sentence is in the wave 3 Run line as written.
- C3 (wave 1 leaves out the suites that read the files 1.4 to 1.6 edit): RESOLVED. All seven modules are in wave 1's
  green run.

## Findings

### C1 — Wave 2's green run leaves out the two GraphQL contract tests that also read the bullets 2.8 edits
Severity: C
Location: tasks.md § Wave 2, the run line
Defect: the new text adds the two wrapper contract tests because their `test_the_map_names_*` read the map 2.8 edits.
Two other modules do the same and are in no wave's run: `test/test_github_graphql_contract.py`
`test_the_map_names_the_graphql_call` (it checks for `call graphql/` in the map; that text sits inside the
`src/payload/scripts/github_api/` bullet) and `test/test_gitlab_graphql_contract.py`
`test_the_map_names_the_graphql_call` (it reads the `src/payload/scripts/gitlab_api/` bullet for `call graphql#`). If
2.8 drops text from either bullet, only CI would show it. The forge layout tests, which also read the map, are in wave
3's run.
Proposed-edit: replace "and the two wrapper contract tests (`test/test_github_wrapper_contract.py`,
`test/test_gitlab_wrapper_contract.py`, whose `test_the_map_names_*` read the map 2.8 edits)" with "and the four
contract tests whose `test_the_map_names_*` read the map 2.8 edits (`test/test_github_wrapper_contract.py`,
`test/test_gitlab_wrapper_contract.py`, `test/test_github_graphql_contract.py`, `test/test_gitlab_graphql_contract.py`)".

## Checks on the delta with no finding

- The by-path load rule: `test/test_forge_gitlab_layout.py` `_load_by_path` asserts `path.is_file()` first, then puts
  the module in `sys.modules` before `exec_module` and pops it again on failure. A missing contract copy still fails
  1.1 with an assertion, not an import error.
- The modules added to wave 1's green run all exist. Nothing in them depends on wave 2:
  - The `test/test_github_wrapper_coverage.py` registry and family tests read `github_api/families/`, which this
    change does not touch.
  - Both standard-library scans rglob the package directories, so they cover the new `_ci_contract.py` copies.
  - The two copies get distinct module names under mypy, because both `commands/` directories have an
    `__init__.py`.
- The two wrapper contract tests added to wave 2's green run exist, as does `test_the_map_names_*` in each. Neither
  module holds a fixed list of subcommands or a docstring golden that adding `ci` would break.
- F.2 now says "wave 2's green run" where it said "every wave's green run". This is consistent with the run lines
  and weakens nothing:
  - Wave 2's green run includes F.2's suites.
  - Wave 1's green run includes F.2's UB-7 scans.
  - Wave 1 adds only modules that start with `_` and that nothing imports, so it cannot reach UB-1 to UB-3.
  - CI's `tests` leg still runs everything.

## Coverage

| Criterion | TEST task(s) | Status |
|---|---|---|
| AC-1.1 | 2.1, 2.2 | COVERED |
| AC-1.2 | 2.1, 2.2 | COVERED |
| AC-1.3 | 2.1, 2.2 | COVERED |
| AC-1.4 | 2.1, 2.2 | COVERED |
| AC-1.5 | 2.1, 2.2 | COVERED |
| AC-2.1 | 1.1, 2.3 | COVERED |
| AC-2.2 | 2.1, 2.2, 2.3 | COVERED |
| AC-2.3 | 2.1, 2.2 | COVERED |
| AC-2.4 | 1.1, 2.1, 2.2 | COVERED |
| AC-3.1 | 1.1, 2.1, 2.2 | COVERED |
| AC-3.2 | 2.1, 2.2 | COVERED |
| AC-3.3 | 2.1, 2.2 | COVERED |
| AC-3.4 | 1.1, 2.1, 2.2 | COVERED |
| AC-3.5 | 1.1, 2.1, 2.2 | COVERED |
| AC-4.1 | 1.1, 2.3 | COVERED |
| AC-4.2 | 2.1, 2.2 | COVERED |
| AC-4.3 | 2.1, 2.2 | COVERED |
| AC-4.4 | 2.1, 2.2 | COVERED |
| AC-4.5 | 2.1, 2.2 | COVERED |
| AC-4.6 | 2.1, 2.2 | COVERED |
| AC-5.1 | 2.1, 2.2 | COVERED |
| AC-5.2 | 2.3 | COVERED |
| AC-6.1 | 3.1, 3.2 (run by F.1) | COVERED |
| AC-7.1 | 1.2 | COVERED |
| AC-7.2 | 2.1, 2.2 | COVERED |
| UB-1 | F.2 | COVERED |
| UB-2 | F.2 | COVERED |
| UB-3 | F.2 | COVERED |
| UB-4 | 2.4 | COVERED |
| UB-5 | 3.1, 3.2, F.2 | COVERED |
| UB-6 | 1.2 | COVERED |
| UB-7 | F.2 | COVERED |

32 COVERED, 0 GAP.

TEST-READY

CLEAN
