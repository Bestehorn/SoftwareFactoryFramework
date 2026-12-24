# Standards review — issue #93 one update issue per release — verify 01

Lane: standards-reviewer. Scope: the implemented diff `git diff 37995cd..073e2c3` (base origin/main 37995cd), DL-023.

### ST-V1-B1 — Four added call sites pass keyword-capable arguments positionally
Severity: B
Location: `src/payload/test/test_gitlab_api_label.py` § fixture `project`; `src/payload/test/test_gitlab_api_mr.py`
  § fixture `project`; `test/forge/forge_framework_update.py` § module `logger`;
  `test/forge_gitlab/forge_framework_update.py` § module `logger`
Defect: `monkeypatch.chdir(tmp_path)` (both GitLab command tests) and `logging.getLogger(__name__)` (both forge
  modules) pass a positional argument to a callee that takes it by keyword: `MonkeyPatch.chdir(self, path)` and
  `logging.getLogger(name=None)` (`inspect.signature` in this venv). The same change names these arguments elsewhere:
  `monkeypatch.chdir(path=world.project)` in `test_framework_update_issue.py`, and
  `logging.getLogger(name=LOGGER_NAME)` in `framework_update_issue.py`. The base has the named forms too
  (`test_gitlab_api_graphql_only.py`, `github_api/commands/claim.py`).
Material-because: unmaintainable-by-rule `coding-standards.md` rule 4, "Named parameters at all call sites" (the
  file is headed "NO EXCEPTIONS"). This lane graded the same class B in issue 92 verify-01 ST-V1-B1 and issue 97
  verify-01 ST-B1, and both fixes were applied.
Proposed-edit: `monkeypatch.chdir(tmp_path)` → `monkeypatch.chdir(path=tmp_path)` in the `project` fixture of both
  GitLab test files; `logger = logging.getLogger(__name__)` → `logger = logging.getLogger(name=__name__)` in both
  `forge_framework_update.py` modules.

### ST-V1-B2 — A commit subject over the 72-character limit
Severity: B
Location: commit `3d0b893` § subject line
Defect: "Add the wrapper verbs, public check helpers and filing value for update issues" is 78 characters (measured
  with `git log --format=%s 37995cd..073e2c3`). The other three subjects are 62, 63 and 68 characters.
Material-because: unmaintainable-by-rule `no-ai-attribution.md` ("commit subjects imperative, ≤72 chars, describing
  the change"). Issue-101 standards verify B2 and issue-96 verify-01 B3 graded the same defect B.
Proposed-edit: reword `3d0b893` to "Add the update-issue wrapper verbs, check helpers and filing value" (66
  characters). `git ls-remote` shows `refs/heads/issue-93-one-update-issue-per-release` at `073e2c3` on the origin,
  so the reword means rebasing the issue branch and then `git push --force-with-lease` of that branch alone. That
  push is the conductor's decision under `continuous-work.md` Exception 1.

### ST-V1-C1 — Positional `re.escape` and `str.split` in the new tests
Severity: C
Location: `src/payload/test/test_framework_update_issue.py` § `fenced_position`, `assert_update_body`;
  `test/test_framework_update_issue_texts.py` § `_origin_line`, `DraftTemplateText.intake_gaps`
Defect: `re.escape(...)` (two sites), `body.split(LINE_FEED)` and `raw.split(LINE_FEED)` (two sites) are positional.
  The open ledger row "named-parameter rule scope" (2026-11-22) already covers positional `re` calls, and issue 92
  verify-01 C2 graded `str.split` C. No new row is needed.
Proposed-edit: `re.escape(pattern=...)` and `.split(sep=LINE_FEED)` at the five sites. This changes no behaviour.

### ST-V1-C2 — The spec names a GitLab support-module edit the change does not make
Severity: C
Location: `design.md` § Files, the row of `test/forge/ephemeral.py` and `test/forge_gitlab/ephemeral.py`;
  `tasks.md` § T-1.14 (ticked)
Defect: Only `test/forge/ephemeral.py` changed. The GitLab suite reaches `directories` unchanged through
  `_REUSED._invoke_together`, which is the GitHub module's function. The behaviour holds. The text names an edit
  that does not exist, and DL-023 does not record the difference (`post-activity.md` rule 4).
Proposed-edit: in the § Files row, replace "`test/forge/ephemeral.py`, `test/forge_gitlab/ephemeral.py`" with
  "`test/forge/ephemeral.py` (the GitLab suite reaches it unchanged through `_REUSED`)". In T-1.14, change "Files:"
  to list `test/forge/ephemeral.py` alone.

### ST-V1-D1 — Host literals as dictionary keys
Severity: D
Location: `src/payload/scripts/framework_update_issue.py` § `HOST_WRAPPERS`
Defect: The keys are the literals `"github"` and `"gitlab"`. The sibling modules name these values (`HOST_GITHUB` in
  `github_wrapper.py`, `merge_steward.py`).
Proposed-edit: optional: `HOST_GITHUB`/`HOST_GITLAB` constants used as the keys.

Checked, no finding:
- The toolchain-path diff the task names printed nothing.
- `ruff check` passes on all 25 changed `.py` files ("All checks passed!"), and so does `ruff format --check`
  ("25 files already formatted"). The shipped modules parse with `feature_version=(3, 9)`. No added line calls
  `print` or `os.path`, uses a relative import, reads JSON through a literal key, or sets an environment variable.
  Shipped code imports only the standard library and its sibling scripts, and `hypothesis` is a declared dev
  dependency.
- An AST scan of the added calls finds no other positional argument to a keyword-capable callee.
- `UpdateIssueError(message, details=None)` groups the four step errors, and `UpdateForge` has GitHub and GitLab
  subclasses (design D2). The constructor, `_emit`, `main` and the logging calls follow `framework_update_check.py`.
- The wrapper verbs keep the command-module layout: `register(subparsers)`, the private `_issue_list.py` added by
  `claim.register` as `_issue_search.py` is, and the GitLab verbs in their group modules. Each package's own 404 form
  and per-module constants are used, and both usage docstrings name the new verbs.
- The Claude and Kiro twins match: SELECT and Remote Sync 1c, `continue-work`, `close-session`, the filing rule and
  its `setup-kiro.txt` copy, and both draft templates. Both setup prompts copy the script and run `labels`.
- No skip or xfail was added and no assertion was removed. Forge tests use ephemeral `sff-test-*` repositories. The
  ledger rows are under 240 bytes, the spec is within the M caps, and the map is under its cap. Commits carry a human
  author and no trailer, and no name carries an attribution word.

Verdict: NOT-READY (0 A, 2 B)
