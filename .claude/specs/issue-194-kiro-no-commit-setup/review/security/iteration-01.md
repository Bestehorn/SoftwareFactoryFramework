# Security review — issue #194 design, iteration 01

### B1 — The no-commit search bullet directs a shell search that reads `credentials/`
Severity: B
Location: design.md § D5 "The search bullet" (AC-4.2); design.md § Security Considerations "Search"
Defect: The bullet says that every path the clone's exclude file hides is searched with
`git grep --untracked --no-exclude-standard -n -e <pattern> -- <path>`. Rule 8 hides `/credentials`, and
`--no-exclude-standard` "Also search[es] in ignored files by not honoring the .gitignore mechanism"
(git-scm.com/docs/git-grep). `prompts/setup-kiro.txt` has no read deny for `credentials/`, where setup-claude has
`Read(./credentials/**)`. So a search with a `<path>` of `.` or `credentials` prints every token line the pattern
matches into the session. `-e github` is one such search: a fine-grained PAT starts with `github_pat_`
(docs.github.com, about-authentication-to-github, "GitHub's token formats").
Material-because: security — this change adds the only instructed search that reaches the token files Kiro's own grep
and glob skip in both modes, and a match writes the secret into the session transcript, against
`use-git-wrapper-scripts.md` ("NEVER echo credential contents into chat, logs").
Proposed-edit: in D5's fenced search bullet, replace "Read such a path by its path with the read tool, and search it
with the shell, the one search this rule leaves to the shell:
`git grep --untracked --no-exclude-standard -n -e <pattern> -- <path>`." with "Read such a path by its path with the
read tool. Search a framework path the install wrote (`.kiro`, a file under `scripts/`) with the shell, the one search
this rule leaves to the shell, naming that path, never `.` and never `credentials/`:
`git grep --untracked --no-exclude-standard -n -e <pattern> -- <framework path>`." In § Security Considerations, change
"Search." to read "The shell search is a fixed `git grep` form naming a framework path, never `.` or `credentials/`,
its pattern passed with `-e`; no shell variable is set."

### C1 — Rule 8 leaves out the guard's stated limits
Severity: C
Location: design.md § D5 (Rule 8 text after the table)
Defect: setup-claude Rule 8 states what the pre-push guard does not cover, and D5's Rule 8 does not. An operator of
a Kiro no-commit install is not told that `git push --no-verify`, a push from another clone, a changed
`core.hooksPath` and a file hidden only by an unanchored or glob line pass the guard.
Proposed-edit: after the table, before "The no-commit mode also lacks capabilities", carry setup-claude Rule 8's
sentence: "The pre-push hook's guard does not cover a person's `git push --no-verify`, a push from another clone, a
`core.hooksPath` that no longer names the framework hook directory, or a file hidden only by an unanchored or glob
line, such as `scripts/__pycache__/`."

## Residuals

- C: `framework_settings.write_atomically` creates and replaces the file under `path.parent`, reached through any
  symlink. A target that tracks `.kiro` as a symlink therefore gets every `.kiro/` write outside its tree, the
  marker's included, as a tracked `.claude` symlink does today. → ledger.
- C: With the disclosure answer `required`, the wrappers refuse only `create-pr`, `mr create` and the matching
  `call`. 9.4 Step E, installed untracked only by R20, still pushes the branch, and a GitLab
  `git push -o merge_request.create` opens a merge request with no wrapper call (docs.gitlab.com/topics/git/commit,
  push options for merge requests). → #196.

NOT-CLEAN (0 A, 1 B)
