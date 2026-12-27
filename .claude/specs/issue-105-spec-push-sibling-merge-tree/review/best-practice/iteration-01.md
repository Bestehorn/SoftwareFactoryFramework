# Best-practice review — design iteration 01 (issue #105)

Sources: official documentation fetched 2026-12-27 (git-scm.com, docs.github.com, docs.gitlab.com); no MCP documentation
server covers git or the forges.

### B1 — The PR/MR lookup is given the remote-tracking name, so it never finds the sibling's PR
Severity: B
Location: design.md § D4 step 1 (with § D3 step 3b.a and 3b.b, requirements.md § Glossary "Sibling branch")
Defect: A sibling branch is "a ref `origin/issue-<N>-*`" listed by `for-each-ref --format='%(refname:short) …'`, which
prints `origin/issue-7-demo e887ed8fd177` for a pushed `issue-7-demo` (reproduced, git 2.53.0.windows.1; git-for-each-ref:
`:short` is "a non-ambiguous short name of the ref"). D4 step 1 passes that `<sibling branch>` to `list-prs --head` and
`mr list --source-branch`. The wrapper sends GitHub's `head` as `<owner>:<branch>` (`github_api/commands/list_prs.py`
`head_filter`). GitHub requires "branch name in the format of `user:ref-name`"
(docs.github.com/en/rest/pulls/pulls#list-pull-requests), and GitLab's `source_branch` is the branch name, so
`<owner>:origin/issue-7-demo` names no branch. Every lookup therefore returns an empty list, and step 2's "None open → … Go
on" fires for every conflict.
Material-because: AC-3.5 — the batch push is never held for a conflicting sibling whose PR or MR is open.
Proposed-edit: D4 step 1 → "**Its PR or MR:** `list-prs --head <name> --state open` (GitLab
`mr list --source-branch <name> --state opened`), `<name>` being the sibling ref without its `origin/` prefix — the branch
name the forge knows."

### C1 — On GitLab with merged results pipelines, the SHA lookup lists no run to wait for
Severity: C
Location: design.md § D4 step 3 ("`ci runs --sha <full SHA>` with the SHA from `git -C <target> rev-parse <ref>` … no run
listed means nothing to wait for")
Defect: A merged results pipeline tests "a temporary merged commit that combines code from the source and target branches.
This commit doesn't exist in either branch" (docs.gitlab.com/ci/pipelines/merged_results_pipelines). GitLab's
`ci runs --sha` filters on the pipeline's `sha` (`_ci_contract.py` `HELP_SHA`: "GitHub head_sha, GitLab sha"). The GitLab
delivery template steers projects to merged results ("PREFER GitLab's own merge trains … Enable merged results
pipelines"). On such a project no pipeline is listed for the sibling's branch tip, so the hold ends at once. This is C
because the own-PR wait (orchestrator PR step 6, "`ci runs --sha <head sha>`") uses the same lookup. A better-supported
source is `mr checks <iid>`, an existing wrapper verb that wraps "List all pipelines for a merge request"
(docs.gitlab.com/api/merge_requests).
Proposed-edit: D4 step 3, the GitLab half → "GitLab: the newest pipeline of `mr checks <iid>` (every pipeline of the MR, a
merged results pipeline included), then `pipeline wait <id> --timeout-seconds 540`".

### C2 — The delivery §2 bullet leaves GitLab's default unsaid
Severity: C
Location: design.md § D5.4, the `clients/common/docs/delivery.md` §2 bullet
Defect: GitLab branch pipelines "Run when you push a new commit to a branch" and "This pipeline runs by default. No
configuration is required." (docs.gitlab.com/ci/pipelines/pipeline_types). The documented branch/MR switch rules also run
"the branch pipeline" for a branch with no open MR (docs.gitlab.com/ci/yaml/workflow). Unless a project's rules exclude it,
every spec push therefore runs the full branch pipeline, which counts against the compute quota on gitlab.com shared runners
(the GitLab delivery template's own note). "A per-project setting" is correct but does not name that default.
Proposed-edit: append to the bullet "; unless the project's `workflow:rules` exclude it, it does — branch pipelines run by
default (docs.gitlab.com/ci/pipelines/pipeline_types)".

### C3 — The merge that replaces the rebase no longer refuses a dirty worktree
Severity: C
Location: design.md § D3 step 2 (the pushed-branch bullet) and § D5.1 Step 7 sync bullet
Defect: git-merge says "Running `git merge` with non-trivial uncommitted changes is discouraged" and "`git merge --abort`
will in some cases be unable to reconstruct these changes. It is therefore recommended to always commit or stash your
changes before running `git merge`" (git-scm.com/docs/git-merge). Today's rebase refuses outright ("error: cannot rebase:
You have unstaged changes.", exit 1, reproduced). The test-merge that follows reads committed `HEAD` only: it "does not read
from or write to either the working tree or index" (git-scm.com/docs/git-merge-tree). `/work-issue` Step 7 puts the sync
bullet before "Ensure everything that belongs is committed", so a change committed at that point is neither guarded nor
test-merged. This is C because DOCUMENT commits just before the sync in both flows.
Proposed-edit: D3 step 2, the pushed bullet → "-> on a committed worktree, `git -C <target> merge --no-edit origin/<main>`;
never a rebase of it, never a force push;".

Verdict: NOT-READY (0 A, 1 B)
A=0 B=1 C=3 D=0
