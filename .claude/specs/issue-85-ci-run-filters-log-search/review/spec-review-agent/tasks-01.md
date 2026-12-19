# spec-review-agent — tasks review, iteration 1

### B1 — The ledger row is written into the shared main checkout, outside this change
Severity: B
Location: tasks.md § Wave 3, task 3.3
Defect: 3.3 writes the row "from the main checkout", but `scripts/memory_compile.py` derives the ledger from its own
location (`ROOT = Path(__file__).resolve().parents[1]`, `LEDGER = ROOT / "docs" / "findings-ledger.md"`). Run from the
main checkout, the row lands in that checkout's `docs/findings-ledger.md` on `main`. It does not land in this branch,
although the task's own `Files:` names this change's `docs/findings-ledger.md`. Every precedent spec writes the row in
the change itself: issue-40 and issue-63 `tasks.md`, issue-14 DL "in this change", and this spec's
`review/devops-iac-reviewer/iteration-03.md` ("written with `memory_compile.py ledger add` in this change").
Material-because: unmaintainable-by-rule `issue-filing-discipline.md` § The findings ledger (rows are "committed in the
change they came from, before its push, never as a ledger-only PR"), and `keep-git-clean.md` (a run asserts
cleanliness on its own working area and never moves or dirties the shared main checkout).
Proposed-edit: replace "written from the main checkout with `python scripts/memory_compile.py ledger add --subject …
--finding … --evidence … --why …`" with "written in this change's worktree with `python scripts/memory_compile.py
ledger add --subject … --finding … --evidence … --why …` and committed in wave 3's commit, before the push".

### C1 — Wave 1's green run leaves out the existing suites that read what wave 1 writes
Severity: C
Location: tasks.md § Wave 1 (its run line); § Final, F.2 ("green on every wave's green run")
Defect: 1.3 adds `_ci_contract.py` to both packages. `test/test_github_wrapper_coverage.py`
`test_the_wrapper_imports_only_the_standard_library`, `test/test_gitlab_api_properties.py` `test_standard_library_only`
(both `rglob` the package) and `test/test_mypy_baseline.py` all scan that module. 1.4 to 1.6 edit Part 5.3, Part 6.2
and the Claude orchestrator. `test/test_setup_prompts_github_wrapper.py`, `test/test_setup_prompts_gitlab_wrapper.py`
(their copy steps are those Parts) and `test/test_session_title.py` (it reads
`clients/claude/agents/issue-work-orchestrator.md` and `prompts/setup-claude.txt`) read those files. Wave 1's command
runs none of these suites, so F.2's claim is not true for wave 1, and the setup-prompt and session-title suites are
never run locally before the push (`post-activity.md` 1: the AFFECTED tests). In the same way, 2.8 edits the map, which
`test/test_github_wrapper_contract.py` `test_the_map_names_the_class_call_refuses` and
`test/test_gitlab_wrapper_contract.py` `test_the_map_names_the_request_forms` /
`test_the_map_names_the_destructive_class` read. Wave 2's green run leaves those out too.
Proposed-edit: Wave 1, after the red/green command: "Green: the same, plus `test/test_mypy_baseline.py`,
`test/test_github_wrapper_coverage.py`, `test/test_gitlab_api_properties.py`, `test/test_setup_prompts_github_wrapper.py`,
`test/test_setup_prompts_gitlab_wrapper.py` and `test/test_session_title.py`." Wave 2's green list: add "and the map
checks `-k test_the_map_names` of `test/test_github_wrapper_contract.py` and `test/test_gitlab_wrapper_contract.py`".

### C2 — The by-path load recipe omits the `sys.modules` registration that D2's dataclasses need
Severity: C
Location: tasks.md § Rules for every task, second bullet ("a contract copy loaded by path …")
Defect: the recipe is "`assert path.is_file()`, then `importlib.util.spec_from_file_location`". D2 puts the
dataclasses `Job`, `LogRead` and `LogLine` in `_ci_contract.py`, and the package's modules use
`from __future__ import annotations` (`github_api/commands/call.py`, `claim.py`, `ci.py`). The repository's by-path
loaders register a module in `sys.modules` before `exec_module` for exactly this reason:
`test/test_forge_gitlab_layout.py` `_load_by_path` ("registered there before it runs, so its dataclasses resolve their
module") and `test_github_wrapper_marker.py` `_load_fixtures` ("`sys.modules` holds it for its dataclasses"). If
1.1 follows the recipe as written, the green run fails at `exec_module`, not on an assertion.
Proposed-edit: "a contract copy loaded by path (`assert path.is_file()`, then `importlib.util.spec_from_file_location`,
the module registered in `sys.modules` before `exec_module` as `test/test_forge_gitlab_layout.py` `_load_by_path`
does)".

NOT-CLEAN (0 A, 1 B)
