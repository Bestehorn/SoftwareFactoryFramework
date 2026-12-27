# Best-practice review — design iteration 02, delta (issue #105)

Sources: official documentation fetched 2026-12-27 (git-scm.com, docs.github.com, docs.gitlab.com); no MCP documentation
server covers git or the forges. Shell forms reproduced in a scratch repository (git 2.53.0.windows.1, Git Bash),
deleted after use.

## Iteration-01 findings

- **B1 — RESOLVED.** design.md § D4 step 1: "`list-prs --head '<name>' --state open` (GitLab `mr list --source-branch
  '<name>' --state opened`), `<name>` being the sibling ref less its `origin/` prefix, the branch name the forge knows".
- **C1 — disposed, not re-raised.** review-latest.md records it NOT APPLIED (the own-PR wait uses the same lookup); no
  new evidence.
- **C2 — RESOLVED.** § D5.4 delivery §2 bullet: "with none it does (branch pipelines run by default,
  docs.gitlab.com/ci/pipelines/pipeline_types)". Its wording is refined by D1 below.
- **C3 — RESOLVED.** § D3 step 2: "-> with every change committed, `git -C <target> merge --no-edit origin/<main>`;
  never a rebase of it, never a force push;".

## Delta check

- **Single-quoted three-dot diff** (§ D2 steps 1, 2). `git diff --name-only origin/main...'origin/issue-7-demo'` printed
  `.claude/specs/s/change.md` and `f.txt`, exit 0. With `-- .claude/specs/` it printed the added spec whole: `new file
  mode`, every line `+`. The shell joins the quoted and unquoted parts into one word. git-diff: `A...B` shows "the
  changes on the branch containing and up to the second <commit>, starting at a common ancestor of both". No defect.
- **Quoted test-merge** (§ D3 3b.c). `git merge-tree --write-tree --name-only --no-messages HEAD 'origin/issue-7-demo'`
  printed the tree OID and then `f.txt`, exit 1. With a clean ref it printed the OID alone, exit 0. git-merge-tree says
  file names are "quoted as explained for the configuration variable core.quotePath". A quoted name starts with `"`,
  fails DL-014's character filter and is counted, which is consistent. No defect.
- **PR lookups by bare name** (§ D4 steps 1, 4). GitHub `head` is "user:ref-name" (docs.github.com/en/rest/pulls/pulls),
  and the wrapper sends `<owner>:<branch>` (`list_prs.py` `head_filter`). GitLab `--source-branch` with `--state opened`
  is one of `mr.py` `MR_STATES` (docs.gitlab.com/api/merge_requests). `get-pr` echoes `pulls/get` (which carries
  `merged`). `mr get` prints the MR. No defect.
- **for-each-ref parsing with the name filter** (§ D3 3b.a, 3b.b). The `refs/remotes/origin/issue-*` pattern lists
  `origin/issue-7-demo 0afdcc462270`. Git's ref-name rules forbid `..`, so a filtered slug cannot form a range inside
  `...'<ref>'`. One overstated fact is recorded as C4.
- **"with every change committed" before `git merge --no-edit`** (§ D3 step 2). git-merge: "always commit or stash your
  changes before running `git merge`". Reproduced: with a dirty file that the merge touches, git printed "error: Your
  local changes to the following files would be overwritten by merge" and exited 2. That is a refusal, not a conflict.
  The precondition therefore keeps step 3's "a conflict in step 2 -> code-merge-reviewer" true. No hook runs on the
  merge commit, because `.githooks/` and `templates/githooks/` hold `pre-commit` and `pre-push` only. `gate_merge_steward`
  refuses trunk writes and merge verbs only. No defect.
- **GitLab default branch-pipeline sentence** (§ D5.4 delivery §2). The GitLab default is quoted correctly. The sentence
  says more than the trigger rules support on both forges: D1.

### C4 — D0 states `%(refname:short)` as always `origin/<name>`
Severity: C
Location: design.md § D0 (the `ref:path` / for-each-ref bullet), read by § D3 step 3b.b
Defect: git-for-each-ref (git-scm.com/docs/git-for-each-ref) defines `:short` as "a non-ambiguous short name of the
ref". When a local branch named `origin/issue-7-demo` exists, the same command prints `remotes/origin/issue-7-demo
0afdcc462270` (reproduced). 3b.b's `origin/issue-<N>-<slug>` form does not match that output, so the sibling is
ignored. Ignoring it is the safe reading: `git rev-parse 'origin/issue-7-demo'` then warns "refname
'origin/issue-7-demo' is ambiguous" and returns the local branch's tip, because gitrevisions tries `refs/heads/<refname>`
before `refs/remotes/<refname>`. D0's "is its non-ambiguous short name, `origin/<name>`" states it unconditionally.
Proposed-edit: § D0 → "`%(refname:short)` of a remote-tracking ref is its non-ambiguous short name: `origin/<name>`, or
`remotes/origin/<name>` when a local ref makes the shorter form ambiguous, a form step 3b.b's filter ignores
(git-scm.com/docs/git-for-each-ref)."

### D1 — The delivery §2 sentence claims a pipeline wherever no filter is named
Severity: D
Location: design.md § D5.4, the `clients/common/docs/delivery.md` §2 bullet ("with none it does …, and on GitHub a CI
workflow `on: push` without a branch filter does the same")
Defect: GitHub: "If you define only `tags`/`tags-ignore` or only `branches`/`branches-ignore`, the workflow won't run
for events affecting the undefined Git ref". Where `paths` is also defined, "the workflow will only run when both
filters are satisfied" (docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax). A tags-only or
path-filtered workflow therefore has no branch filter and still does not run. On GitLab, with no `workflow:rules`, job
`rules` still decide: "no rules match, so the job is not added" (docs.gitlab.com/ci/jobs/job_rules). A project whose
jobs admit only `merge_request_event` gets no branch pipeline.
Proposed-edit: "…the project's `workflow:rules` (docs.gitlab.com/ci/yaml/workflow); branch pipelines run by default
(docs.gitlab.com/ci/pipelines/pipeline_types), and on GitHub a workflow whose `on: push` filters admit the branch does
the same. Nobody waits for it." The P-DELIV phrases are unaffected.

Verdict: READY
A=0 B=0 C=1 D=1
