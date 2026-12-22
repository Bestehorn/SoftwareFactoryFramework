# DevOps / IaC review — issue #97, VERIFY delta a90e595..6f9d55d

The diff changes no workflow, IaC or deploy step: `git diff --stat a90e595..6f9d55d -- .github` is empty, and
`.github/workflows/ci.yml` still runs `forge` and `forge-gitlab` on `pull_request` with one `run_tests.py --workers 1`
command each. Both forge `pytest.ini` files collect `forge_*.py`, which covers all five changed forge modules. The
`pull_request` run 51176154050 on head 6f9d55d28fc81c7d3cfe1e2811fd006c96eb42ae is `success` (`github_wrapper.py ci
runs --sha`). In its logs (`ci grep`), `forge` reports `30 passed` with `test_an_issue_round_trip` and the
`forge_issue_search.py` comment-hit cases PASSED. `forge-gitlab` reports `30 passed` with
`test_an_issue_and_label_round_trip`, `test_the_issue_and_note_records` and the comment-hit cases PASSED. F.1 is
therefore an automated pipeline check on the PR head, with no human step.

Operability. The rendering checks (`markdown/render`, `plan#render-markdown-content`) and the read-back checks
(`get-issue-comments`, `plan#retrieve-an-issue-note`) pass on both live forges. So neither forge shows the marker or
strips it. No steward reader changed. All comment writes of the steward are `GitHubAPI.pr_comment`,
`GitLabAPI.pr_comment` and `GitLabAPI.issue_comment`. Their new keyword call matches `_call(self, method, path,
payload=None)`, so a previous-release steward reads marked comments unchanged, and rollback is a revert plus a
release.

Release path. `scripts/toolchain_manifest.py` derives `files` from `git ls-tree` of the tag. `src/payload/` maps to
the root, so the GitHub `comment_marker.py` installs as `scripts/github_api/comment_marker.py`. The GitLab copy and
the two new unit modules match existing `not_installed` patterns (`src/payload/scripts/gitlab_api/*`,
`test_github_api_*.py`, `test_gitlab_api_*.py`). `test/test_toolchain_integrity.py` checks only files already
installed. The setup prompts copy each package directory whole (`setup-claude.txt` Part 5.3, `setup-kiro.txt`). No
other file lists the packages' files.

No findings.

CLEAN
