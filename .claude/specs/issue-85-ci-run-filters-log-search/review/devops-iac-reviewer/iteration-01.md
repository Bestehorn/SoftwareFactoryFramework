# DevOps / IaC review — design iteration 01 (issue #85)

### B1 — The next promotion installs the three new product test modules into `test/`, where they cannot load
Severity: B
Location: design.md § Testing Strategy (rows "contract", "GitHub through `main`", "GitLab through `main`", and the
paragraph after the table); § D2 ("`test_ci_contract.py` asserts the two files are identical"); § Acceptance Criteria
Mapping
Defect: `src/payload/test/test_ci_contract.py`, `src/payload/test/test_github_ci_group.py` and
`src/payload/test/test_gitlab_ci.py` match no `config/toolchain.json` `not_installed` entry (the patterns are
`test_github_api_*.py`, `test_github_wrapper_*.py`, `test_gitlab_api_*.py`, `test_gitlab_wrapper_*.py`, plus named
files), so `scripts/toolchain_manifest.py --release <tag>` maps them through the `("src/payload/", "")` `LAYOUT` row to
`test/test_ci_contract.py`, `test/test_github_ci_group.py` and `test/test_gitlab_ci.py` and lists them under `files`
(`installed_files` refuses only unmapped sources, and these are mapped); installed there, they load their fake host as
`Path(__file__).resolve().parent / "github_wrapper_fixtures.py"` (`gitlab_wrapper_fixtures.py`) and the GitLab package
under `parents[1] / "scripts"`, as `test_github_wrapper_marker.py` and `test_gitlab_wrapper_compat.py` do, and neither
`test/` nor this repository's `scripts/` holds them (both fixtures and `src/payload/scripts/gitlab_api/*` are
`not_installed`); left uninstalled, `test/test_toolchain_integrity.py`
`test_an_installed_file_equals_its_source_at_the_release` fails on each missing file.
Material-because: regression — the promotion that carries this change into the toolchain (CLAUDE.md "This project",
`prompts/update.txt` step 7) goes red in the `tests` group for files this design names.
Proposed-edit: at every mention in design.md, rename `test_ci_contract.py` → `test_github_wrapper_ci_contract.py`,
`test_github_ci_group.py` → `test_github_wrapper_ci_group.py`, `test_gitlab_ci.py` → `test_gitlab_wrapper_ci.py`
(all under `src/payload/test/`), and after the Testing Strategy table add: "The three module names match
`config/toolchain.json` `not_installed` patterns, so a promotion's manifest regeneration keeps them in the product
suite."

### C1 — The real-forge claim is wider than AC-6.1's cases
Severity: C
Location: requirements.md § Requirement 6 (user story) and § E2E line; design.md § Testing Strategy, E2E line
Defect: the story says "the filters and the log fetch are proven on the real APIs", but AC-6.1 runs every case on a
repository or project that holds no run (UB-5), so an empty list holds whether or not a filter reached the forge, and
`ci grep` with no run lists no job, so D6 step 3 (the GitHub `302` download, the GitLab trace) never runs against
github.com or gitlab.com; DL-003 defers the case that would.
Proposed-edit: story's "so that" → "so that every run filter and the run selection are accepted by the real APIs";
both E2E lines append "; the log download is proven on the fakes only until the deferred red-run case (Residuals)" —
the `always-test-e2e.md` "stops at the API boundary" form.

### C2 — The orchestrator calls its list "mandated by the setup prompt"; the setup prompts' minimum set stays as is
Severity: C
Location: design.md § D9, third bullet
Defect: `clients/claude/agents/issue-work-orchestrator.md` introduces "Subcommands you rely on" as "the setup prompt
mandates these; if a listed subcommand is missing, STOP", and D9 adds `ci runs` and `ci grep` there, but neither
`prompts/setup-claude.txt` Part 5.3 "Required wrapper subcommands" nor `prompts/setup-kiro.txt`'s "Required minimum
subcommands" names them, so a setup or update that checks the minimum set does not check the two verbs the
orchestrator then stops on.
Proposed-edit: D9 third bullet adds "and both setup prompts' minimum wrapper subcommand lists (`setup-claude.txt`
Part 5.3, `setup-kiro.txt` Part 6.2) gain `ci runs` and `ci grep` on both hosts"; if the conductor reads that as a
new site, record it under Residuals instead.

### C3 — This repository's own `git-push` keeps picking a run by a head SHA its listing does not print
Severity: C
Location: design.md § Residuals, the `.claude/commands/git-push.md` line
Defect: `.claude/commands/git-push.md` Step F.1 picks "the run whose head SHA is `git rev-parse HEAD`" from
`list-runs --limit 5`, whose `_run_line` prints no head SHA (requirements.md § Overview), and the residual leaves
that until promotion; the installed toolchain wrapper already sends `call actions/list-workflow-runs-for-repo
--query head_sha=<sha>` (`scripts/github_api/families/actions.py` declares `head_sha`), and `git-push.md` is a
project file outside `config/toolchain.json`, so the toolchain-paths gate does not refuse an edit.
Proposed-edit: the residual line names its routing per `issue-filing-discipline.md`: fixed in this change (branch 2:
Step F.1 → `call actions/list-workflow-runs-for-repo --query head_sha=<git rev-parse HEAD>`, until the promoted
release lets it say `ci runs --sha`), or one findings-ledger row.

NOT-CLEAN (0 A, 1 B)
