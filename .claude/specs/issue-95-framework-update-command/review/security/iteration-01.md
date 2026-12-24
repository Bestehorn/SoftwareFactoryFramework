# Security review — iteration 01

### B1 — B — design.md § Security Considerations, § Residuals (D11 items 3, 4, 7)
Severity: B
Location: design.md § Security Considerations; § Residuals
Defect: The section leaves out the trust boundary this change opens. An unattended worker clones `update.source_url`, follows `prompts/update.txt` of `<tag>`, installs `<tag>`'s files and lands the PR. No artefact states the remaining risk: nothing proves `<tag>` is the operator's release.
Evidence: D11 item 3 (the clone of the URL `framework_settings.py get update.source_url --trunk` prints), item 4 (`git -C <framework> show <tag>:prompts/update.txt`, steps 1 to 9 followed), item 7 (landing per `delivery.merge`; `github_api/commands/pulls.py` docstring: `merge-pr` "serves `"merge": "direct"` projects"). AC-1.3: `auto` is "ordinary backlog at once". requirements § Out of scope excludes release signing but states no risk left behind. `docs/reports/framework-self-update-coordination-2026-12-20.md` § 9 Answers: "Still open from the November report: how a release is proven to be the operator's (signed tags, its decision 2)".
Material-because: security — in `auto` mode, a tag pushed to the source by anyone with write access there is followed as agent instructions, installed as hooks and scripts, and merged with no person in the loop, and approving the design as it stands accepts that risk without saying so.
Proposed-edit: Security Considerations, add the bullet "- Fetched code: the update run follows `prompts/update.txt` of `<tag>` and installs `<tag>`'s files from `update.source_url`; no step verifies that `<tag>` is the operator's release (signing is out of scope). In `auto` under `delivery.merge` `direct` such a tag is applied and merged with no person in the loop; `ask`, the hold and the release-age delay (`update.minimum_release_age_days`) are the only brakes." Residuals, add "- Release authenticity: no step proves `<tag>` at `update.source_url` is the operator's release; the November report's decision 2 (signed tags), out of scope (requirements § Out of scope)."

### B2 — B — design.md § D11 item 8 (AC-5.2)
Severity: B
Location: design.md § D11 item 8
Defect: The update run's `fail` command puts the reason in double quotes on a shell command line. Inside double quotes a backtick or `$(` is command substitution, so a reason that names a file or command in backticks runs that text as a command. D6 step 3 sizes its fence for exactly that kind of reason.
Evidence: D11 item 8: `--reason "<one line>"`. D6 step 3: "a fenced code block whose fence is longer than its longest backtick run". GNU Bash manual, "Double Quotes": "The characters '$' and '`' retain their special meaning within double quotes". The Bash tool runs Git Bash. The reason summarises why update.txt stopped, so it is text taken from the fetched `<tag>` and from git or CI output.
Material-because: security — text taken from fetched release content and tool output is executed by the shell on the machine that runs the update.
Proposed-edit: in D11 item 8 (both twins), replace `--reason "<one line>"` with `--reason '<one line>'` and add: "(in single quotes, the line holding no `'`: Bash keeps every character inside single quotes literal)".

### C1 — C — design.md § D11 item 3
Severity: C
Location: design.md § D11 item 3
Defect: The update run clones `update.source_url` without the checks the other code paths that use the URL apply: `url_refusals` (no option-like start, no `::` remote-helper form, no user information) and #93's credential-free options. It also prints the value into the transcript before the clone. The daily check and `file` both refuse such a URL, but the trunk's value can change after the issue is filed.
Evidence: `framework_update_check.url_refusals`; `framework_update_issue.Filing._body` applies it before `crossed_tags` and `release_notes`; `release_notes` fetches with `CREDENTIAL_FREE_OPTIONS` (`-c credential.helper= -c core.askPass=`).
Proposed-edit: D11 item 3: "... of that URL, run as `git -c credential.helper= -c core.askPass= clone -- '<url>' <framework>`; a URL that starts with `-`, holds `::` or holds user information is item 8's case."

### C2 — C — design.md § D5 step 2 (AC-2.4), GitLab column
Severity: C
Location: design.md § D5 step 2
Defect: On GitLab, `skip` closes every open merge request whose source branch is named `framework-update-<tag>`, including one opened from a fork. On GitHub it closes only this repository's own branch.
Evidence: `gitlab_api/commands/mr.py` `list_mrs` sends `source_branch` and `state` only. `docs/api-reference/gitlab/rest/ai-coding.md` "List project merge requests" returns `source_project_id` separately from `project_id`. `github_api/commands/list_prs.py` `head_filter` sends `<owner>:<branch>`.
Proposed-edit: D5 step 2: "close each listed PR whose source is this repository (GitLab: `source_project_id` equal to `project_id`)". If that filter counts as added scope, record the gap under D5 as a known limit instead (a closed MR can be reopened).

### C3 — C — design.md § D3 (AC-1.2)
Severity: C
Location: design.md § D3, the `<span>` sentence
Defect: "The first line of `<tag>`'s tag message" names no line boundary. CommonMark counts a bare carriage return as a line ending. If the script cuts the first line at line feeds only, the question can contain a Markdown line that starts with `/`, which AC-1.2 forbids.
Evidence: CommonMark 0.31.2 § 2.1: "A line ending is a line feed (U+000A), a carriage return (U+000D) not followed by a line feed, or a carriage return and a following line feed." `framework_update_issue._notes_of` only applies `rstrip()` to the message.
Proposed-edit: D3: "`<span>` is the text before the first line boundary that `str.splitlines` recognises in the tag message, set as an inline code span: ...".

### C4 — C — requirements.md § Glossary "Hold issue" vs design.md § D7 `release`
Severity: C
Location: requirements.md § Glossary; design.md § D7
Defect: The glossary defines a hold issue as one labelled `framework-update-hold` "alone", and AC-3.5 removes the label from every other issue. D7's `release` closes by title alone, so it closes an issue with that title and further labels where AC-3.5 would only remove the label.
Proposed-edit: Glossary: "Hold issue: an open issue titled exactly `Framework updates held` that carries `framework-update-hold` (`hold` creates it with that label alone)."

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B); C: 4, D: 0
