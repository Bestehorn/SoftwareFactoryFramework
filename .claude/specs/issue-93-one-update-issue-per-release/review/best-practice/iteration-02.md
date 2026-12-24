# Best-practice review — issue #93, design iteration 2 (delta)

No documentation MCP server covers git, GitHub, GitLab, CommonMark or the Python command line, so the official pages
cited below were fetched on 2026-12-24. The probes ran git 2.53.0.windows.1 and the venv's CPython against throwaway
bare repositories under `tmp/issue-93-bp2/`, which have since been deleted.

## The iteration-01 findings

- B1 is resolved. D6 step 8 accepts only `*` on the create push and ` ` or `=` on the takeover. A create push
  answered `=` counts as refused. E2E step 5, AC-10.2, the AC-3.3 cases and the Testing Strategy now say the same.
  Probe: a create push with `--force-with-lease=<ref>:` printed `*` `[new branch]` (exit 0) when the branch was
  absent, `=` `[up to date]` (exit 0) when the branch was already at T, and `!` `[rejected] (stale info)` (exit 1)
  for another commit onto the existing branch. git-scm.com/docs/git-push OUTPUT defines `*` as "a successfully pushed
  new ref" and `=` as "a ref that was up to date and did not need pushing".
- B2 is resolved. D6 step 4 fetches `refs/heads/framework-update-<tag>` after `ls-remote`, and step 7 maps the
  `merge-base --is-ancestor` exits 0, 1 and any other. Probe: `ls-remote --exit-code` of an absent branch exited 2.
  The branch fetch exited 0 (`fu -> FETCH_HEAD`). The ancestry test then answered 1 for a holder's own commit and 0
  for an ancestor of T.
- C1 is applied: D8 sends `#<digits>` to GitLab and the digits alone to GitHub. C2 is applied: D5's fetch carries the
  listing's `-c` options, and Security Considerations says so. C3 is under Residuals.

## The technical choices of the fix pass

- Porcelain flags. Each accepted takeover push gives a flag D6 step 8 accepts. A push of T onto X, with X an
  ancestor of T and the lease on X, printed ` ` and `56e22de..92e26b5` (exit 0). git documents that flag as "a
  successfully pushed fast-forward", and the push did not answer `+`. A push of X onto X with the lease on X printed
  `=` (exit 0). After the holder moved the branch, the same push printed `!` `[rejected] (stale info)` (exit 1).
  `--porcelain` sends each ref's status line "to stdout instead of stderr" (git-push OPTIONS), and `GitRunner`
  captures that stream.
- The branch fetch. `git fetch --no-auto-gc <remote> refs/heads/<branch>` names no destination. It wrote FETCH_HEAD
  and brought in the objects the ancestry test needs (probe above).
- `-c credential.helper= -c core.askPass=`. git-scm.com/docs/gitcredentials: "If `credential.helper` is configured
  to the empty string, this resets the helper list to empty". The probe ran D5's form: a fresh bare repository,
  `--depth=1 --no-tags` and explicit `refs/tags/<t>:refs/tags/<t>` refspecs. It fetched both annotated tags, and
  `for-each-ref` `%(contents)` returned each message, including one with an inner three-backtick fence. The E2E
  clones' two local helper entries (empty, then the clone's own helper) are the form the same sentence describes:
  the empty helper "followed by whatever set of helpers you would like".
- The fences. CommonMark 0.31.2 section 4.5 requires at least three backticks for a fence and a closing fence "at
  least as long as the opening fence". So a fence longer than the message's longest backtick run cannot be closed
  by any line of the message. GitLab's `lib/gitlab/quick_actions/extractor.rb` `perform_regex` (on `master`, fetched
  today) has the comment the design quotes: a markdown pipeline picks the possible paragraphs, and "This ensures they
  are not in HTML blocks, quote blocks, or code blocks."
- Label before retitle. GitHub `update-issue` sends `labels` only when `--labels` is given
  (`github_api/commands/issues.py` `cmd_update_issue`). GitLab's update-an-issue changes labels only through `labels`,
  `add_labels` or `remove_labels` (`docs/api-reference/gitlab/rest/plan.md` "Update an issue"), and the D2 `call`
  sends `issue_iid`, `title` and `description` only. So the retitle cannot drop the label added before it.
- The race helper's working directory per process. `subprocess.Popen` takes `cwd` on each call, and the first argv
  element is `sys.executable`, an absolute path. So `_invoke_together` can give each argv its own directory. C1
  covers the script path inside that argv.

### C1 — The end-to-end command gives the script a path relative to the clone
Severity: C
Location: design.md § End-to-end check, paragraph "Setup once for the module"
Defect: The script runs "as `python -X sff_test_marker src/payload/scripts/framework_update_issue.py ...` with its
clone as working directory". Python takes the script as "a filesystem path (absolute or relative)"
(docs.python.org/3/using/cmdline.html) and resolves a relative one against the child's working directory, but the
clone has no `src/payload/`. Probe: that argv, run in a directory without the file, exited 2 with "can't open file
'<dir>\src\payload\scripts\framework_update_issue.py': [Errno 2] No such file or directory".
Material-because: AC-10.1. As worded, neither machine's step starts. The suite already starts the wrapper by an
absolute path (`test/forge/ephemeral.py` `PRODUCT_WRAPPER`, `SubprocessWrapperRunner._argv`).
Proposed-edit: replace "`python -X sff_test_marker src/payload/scripts/framework_update_issue.py ...` with its clone
as working directory" with "`sys.executable -X sff_test_marker <checkout>/src/payload/scripts/framework_update_issue.py
...`, the script given by its absolute path as `PRODUCT_WRAPPER` gives the wrapper, with its clone as working
directory".

CLEAN: 0 A, 0 B.

Verdict: READY
