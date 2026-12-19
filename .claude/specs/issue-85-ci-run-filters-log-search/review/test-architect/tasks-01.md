# Test architect — tasks review, iteration 01

## Findings

### B1 — 3.3 writes the ledger row outside this change
Severity: B
Location: tasks.md § Wave 3, 3.3
Defect: "written from the main checkout with `python scripts/memory_compile.py ledger add …`" puts the row in the
shared main checkout's `docs/findings-ledger.md`, not in this branch: `scripts/memory_compile.py` sets
`ROOT = Path(__file__).resolve().parents[1]` and `LEDGER = ROOT / "docs" / "findings-ledger.md"`, so the tool writes the
ledger of the checkout it is run from.
Material-because: unmaintainable-by-rule `issue-filing-discipline.md`. Its rows are "committed in the change they came
from, before its push", and `.claude/commands/work-issue.md` Step 3 says "never against the main checkout". The
precedent (issue-30 and issue-44 F.3) expects the rows in the branch's diff.
Proposed-edit: replace "written from the main checkout with `python scripts/memory_compile.py ledger add --subject …
--finding … --evidence … --why …`" with "written in this worktree with its `python scripts/memory_compile.py ledger
add --subject … --finding … --evidence … --why …` and committed with wave 3".

### C1 — The rule "a case through `main` needs nothing more" is false for the exit-2 refusal cases
Severity: C
Location: tasks.md § Rules for every task, "Red for the right reason"; 2.1, 2.2
Defect: on the base, argparse exits 2 for every `ci …` argv and sends nothing. So the cases whose oracle is "no
request, exit 2" pass on the base: AC-2.3's value outside the vocabulary, and AC-2.4's unknown option, rejected time,
limit or bound of 0, uncompilable `PATTERN` / `--job` / `--step`, and run ids given with a filter. They still fail on
a wrong implementation, because an accepted refusal sends a request. But they are not red, and the text says they are.
Proposed-edit: after "the case's exit-code and request assertions fail." add "The cases whose oracle is exit 2 with no
request (AC-2.3's value outside the vocabulary, AC-2.4's usage refusals) pass on the base by design."

### C2 — Wave 3 cannot produce a red capture
Severity: C
Location: tasks.md § Wave 3
Defect: 3.1 and 3.2 are "green by design after wave 2", the layout run is green before and after them, and 3.3 pairs
with no test. Step 1 of `spec-phase-implement.md` treats a red capture with no failure as "green → re-dispatch", and
the Run line does not say this wave has no red capture.
Proposed-edit: after the Run line's parenthesis add "No red capture: 3.1 and 3.2 are green by design (their verdict is
F.1) and no IMPL of this wave pairs with them; one green capture declares 3.1, 3.2 and 3.3."

### C3 — Wave 1's run leaves out the suites that read the files 1.4 to 1.6 edit
Severity: C
Location: tasks.md § Wave 1, the run line
Defect: 1.4 to 1.6 edit `prompts/setup-kiro.txt`, `prompts/setup-claude.txt` and both orchestrators. Several existing
test modules name those files, and wave 1's green run (CC, VI) and wave 2's (F.2's suites) do not include them:
`test/test_setup_prompts_github_wrapper.py`, `test/test_setup_prompts_gitlab_wrapper.py`,
`test/test_agent_rule_references.py`, `test/test_post_activity_prompts.py`, `test/test_session_title.py`,
`test/test_release_install_instructions.py` and `test/test_no_ai_attribution_rule.py`. A break in one of them would
show only in CI.
Proposed-edit: after the wave 1 run command add "; green also runs `test/test_setup_prompts_github_wrapper.py
test/test_setup_prompts_gitlab_wrapper.py test/test_agent_rule_references.py test/test_post_activity_prompts.py
test/test_session_title.py test/test_release_install_instructions.py test/test_no_ai_attribution_rule.py`".

## Checks with no finding

- File ownership is disjoint inside each wave, and in each wave the TEST tasks come before the IMPL tasks. Every task
  names its `Files:` and `Validates:`.
- Red claims hold on the base:
  - 1.1: both contract files are absent, so `assert path.is_file()` fails.
  - 1.2: the base has no `ci runs` or `ci grep`, and both Rung 0 copies still say `runner_name=… labels=… steps=N`.
    The UB-6 phrases are present at Step F, the `git-push.md` bullet and both PR sections.
  - 2.3: neither parser has `ci`.
  - 2.4: both `main`s parse before the guard. On the base no record names `sff_test_marker`, and GitLab's no-config
    case exits 2, not the expected 1.
- Everything the tasks name exists: the fixture helpers (`FakeGitHub` and its routes, `job_log_routes`, `redirect`,
  `assert_every_request_routed`; `FakeGitLab.script`, `write_config`, `run_main`); VI's `Section`, `PRESENT_ROWS`,
  `ABSENT_ROWS`, `SUBCOMMANDS_*`, `PR_*` and `MERGE_CLEANUP_*`; both `REFUSED_ARGV`; and the layout tests, which
  rglob every forge module.
- The F.2 targets exist: `test_pipeline_wait_exit_codes`, the `wait-run` golden cases, `test_no_workflow_has_run`,
  `test_no_pipeline_has_run`, the `fetch_seed` seed-tree refusals, and the two standard-library scans, which rglob
  the package directories.
- Adding `ci` breaks no unedited test:
  - Fork parity compares only its listed spellings.
  - Both discoveries skip `_`-prefixed modules.
  - `hypothesis` is in `pyproject.toml`.
- F.1 names the scripts and the `forge` and `forge-gitlab` jobs.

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

NOT-TEST-READY

NOT-CLEAN (0 A, 1 B)
