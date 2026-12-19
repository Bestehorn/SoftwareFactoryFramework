# spec-review-agent — tasks review, iteration 2 (delta dd43c84..HEAD)

## Disposition of tasks-01

- B1 (ledger row written from the main checkout): RESOLVED. 3.3 now writes the row "in this worktree with its
  `python scripts/memory_compile.py ledger add …` and committed with wave 3, before the push". The worktree's
  `scripts/memory_compile.py` derives `ROOT = Path(__file__).resolve().parents[1]` and `LEDGER = ROOT / "docs" /
  "findings-ledger.md"`, so the row lands in this branch's `docs/findings-ledger.md`, which is the task's `Files:`.
- C1 (green runs leave out the suites that read what the wave writes): RESOLVED for wave 1. All eight `test/` modules
  that name `ci-capacity-ladder`, `issue-work-orchestrator`, `setup-kiro.txt` or `setup-claude.txt` are now in wave 1's
  green list, with the two standard-library scans and `test/test_mypy_baseline.py`. Wave 2 now names the two wrapper
  contract tests. F.2 now says "wave 2's green run", which matches wave 2's "plus F.2's suites". One map reader is still
  missing (C1 below).
- C2 (by-path load without the `sys.modules` registration): RESOLVED. The rule now names the registration before
  `exec_module`, as `test/test_forge_gitlab_layout.py` `_load_by_path` does (`sys.modules[name] = module`, then
  `spec.loader.exec_module`).

## Delta checks with no finding

- The new rule sentence says the exit-2, no-request cases of AC-2.3 and AC-2.4 pass on the base by design. design.md
  § Correctness Properties gives those cases the oracle "sends nothing and exits 2" / "no request, exit 2". 2.4 records
  that each wrapper parses before its guard. On the base, argparse rejects `ci` with exit 2 before any request, so the
  sentence is accurate.
- Wave 3 has no red capture, and one green capture declares 3.1, 3.2 and 3.3. `gate_tdd.py` `_judge_push` accepts a
  green or a red capture for each `[x]` id. `spec-phase-implement.md` says "The Stop and push gates accept a wave
  capture for every task id its `# tasks:` line declares". The arrangement therefore passes the push gate.

### C1 — Wave 2's green list leaves out the two GraphQL map checks, which read the bullets 2.8 edits
Severity: C
Location: tasks.md § Wave 2 (its Green list)
Defect: 2.8 edits the map's two wrapper-package bullets. `test/test_gitlab_graphql_contract.py`
`test_the_map_names_the_graphql_call` reads the `src/payload/scripts/gitlab_api/` bullet through `_map_bullet` (its
first line, the indent of its continuation lines). `test/test_github_graphql_contract.py`
`test_the_map_names_the_graphql_call` reads the map for `call graphql/`. The new Green text names only the two wrapper
contract tests as the map's readers, so a 2.8 edit that breaks the bullet's shape is first caught in CI.
Material-because: none at A/B; `post-activity.md` 1 (the AFFECTED tests), a risk worth one sentence.
Proposed-edit: replace "the two wrapper contract tests (`test/test_github_wrapper_contract.py`,
`test/test_gitlab_wrapper_contract.py`, whose" with "the four contract tests (`test/test_github_wrapper_contract.py`,
`test/test_gitlab_wrapper_contract.py`, `test/test_github_graphql_contract.py`, `test/test_gitlab_graphql_contract.py`,
whose".

CLEAN
