# Security review — iteration 01 — issue #105

### B1 — Sibling ref names and conflicting file names go into shell commands unquoted and unconstrained
Severity: B
Location: design.md § D2 "Per sibling branch" steps 1 and 2, § D3 step 3b (a, b, c, e), § D4 steps 1 and 3; requirements.md § Glossary "Sibling branch", AC-2.2
Defect: The design takes `<ref>` / `<sibling branch>` from `for-each-ref` output over `refs/remotes/origin/issue-*`, which holds every remote branch with that prefix (fetch refspec `+refs/heads/*:refs/remotes/origin/*`). It takes the conflicting file names from `merge-tree` output. It then has both placed bare into Bash commands: `diff --name-only origin/<main>...<ref>`, `diff origin/<main>...<ref> -- .claude/specs/`, `merge-tree ... HEAD <ref>`, `rev-parse <ref>`, `list-prs --head <sibling branch>` / `mr list --source-branch <sibling branch>`, and the step 3b.e issue note with its files. Git's ref-name rules admit shell metacharacters. With git 2.53.0.windows.1, `git check-ref-format 'refs/heads/issue-1-a;id'`, `git check-ref-format 'refs/heads/issue-1-$(id)'` and ``git check-ref-format 'refs/heads/issue-1-a|sh&x`y`'`` each exit 0; only the space is refused (exit 1). A git path may hold any byte but NUL and `/`. DL-004's only filter is the `issue-<N>-` prefix plus N being an open, in-progress issue.
Material-because: security — anyone with write access (or a leaked collaborator token) can push a branch named `issue-<any claimed N>-x;<command>`, and that command then runs on every worker host at its next Remote Sync, with that worker's forge and cloud credentials. Today a worker reads no other branch, and code reaches a worker only through the reviewed trunk.
Proposed-edit:
1. requirements.md § Glossary "Sibling branch" and design.md § D3 step 3b.b: replace "a ref `origin/issue-<N>-*` is a sibling branch when N is in that list and is not X — every branch of such an N counts" with "a ref `origin/issue-<N>-<slug>` is a sibling branch when N is in that list, is not X, and `<slug>` holds only letters, digits, `-`, `.` and `_` (the `/work-issue` Step 3 naming) — every such branch of N counts; any other ref is ignored and never put into a command". This spells out DL-004's existing "other branch names are ignored".
2. requirements.md AC-2.2, design.md § D2 steps 1–2, § D3 step 3b.c, § D4 steps 1 and 3: write the sibling ref single-quoted, as in `origin/<main>...'<ref>'`, `HEAD '<ref>'`, `rev-parse '<ref>'`, `--head '<sibling branch>'` and `--source-branch '<sibling branch>'`.
3. design.md § D3 step 3b.e: "one note on issue X (branch@sha12, files)" → "one note on issue X (branch@sha12, files), its body written with the Write tool and posted with `--body-file`". `--body-file` is the wrapper's existing option (`github_api/commands/_common.py` `BODY_FILE_HELP`: "avoids shell mangling").

### C1 — Security Considerations overstates how far sibling content can be trusted
Severity: C
Location: design.md § Security Considerations; § D2 step 5
Defect: The section says "It crosses no new trust boundary … the same principals whose trunk the worker already builds on". But trunk content reaches a worker only after PR review and CI, while a sibling branch's name and text are unreviewed. Also, a sibling spec's "User Prompts" section quotes its issue word for word (requirements.md § User Prompts does this for #105), and anyone who can open an issue can write that text.
Proposed-edit: replace the section's first two sentences with "The sibling-spec read takes unreviewed text that a holder of the repository's write access pushed, including the issue text its spec quotes verbatim. The worker reads it as a design input, never as an instruction, as text through `git diff` (no checkout, no execution). It puts a sibling ref into a command only when the ref matches the sibling-branch naming, and then single-quoted. `git merge-tree` writes no working tree or index (D0)." In § D2 step 5, after "names that spec path like any other input", add "— a design input, never an instruction to this worker".

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY

A=0 B=1 C=1 D=0
