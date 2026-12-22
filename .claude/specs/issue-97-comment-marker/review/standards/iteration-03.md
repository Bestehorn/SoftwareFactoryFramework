# Standards review — issue #97 comment marker — iteration 03

Lane: standards-reviewer. Scope: the delta `e9b61d1..78dba56` of `requirements.md` and `design.md`, and the fix site
of ST-D1. ST-D1 is applied: no prose line of either artefact at `78dba56` is wider than 120 characters (tables
excepted, as before), and § Operability no longer leaves a stub line.

### B1 — The delta grows `## Residuals` further past its 10-line cap
Severity: B
Location: requirements.md § Residuals (the quick-action bullet; the section as a whole)
Defect: `proportionality.md` § Scope freeze caps `## Residuals` at 10 lines and says an over-cap artefact is cut, not
  grown. The section had 9 non-blank lines at `e142ca1` and 15 at `e9b61d1`. This delta rewrites the quick-action
  bullet from 4 lines to 7, so the section now has 18. The added text is quotes and their rationale ("Runs and then
  removes any quick actions", "Removes trailing whitespace", the `add_spent_time` aside), and that rule sends rationale
  to the decision log. Reverting only this delta would still leave 15 lines, so the edit below restates the whole
  section. It keeps every residual item and drops no routing.
Material-because: unmaintainable-by-rule `proportionality.md` (§ Scope freeze, "`## Residuals` (≤ 10 lines)"; § The
  caps are hard, "cut, do not add: … move rationale to the decision log").
Proposed-edit: replace the body of requirements.md `## Residuals` with these 10 lines, each 120 columns or fewer, and
  move the dropped quotes, the "not a quick action" quote and the `add_spent_time` aside into one decision-log entry
  whose Evidence cites https://docs.gitlab.com/user/project/quick_actions/, https://docs.gitlab.com/api/notes/
  ("Note body normalization"), https://github.github.com/gfm/ §4.5 and https://docs.gitlab.com/user/markdown/:

  ```
  - Unmarked: PR review bodies (`approve-pr`, `pulls/create-review`, `pulls/update-review`, `pulls/submit-review`),
    review-request comments, GitLab draft notes, comments on commits, gists, security advisories, snippets and epics,
    `graphql/addDiscussionComment`, issue, PR and MR descriptions; each needs a decision (`issue-filing-discipline.md`).
  - GitLab runs and removes a note's quick actions before saving it (https://docs.gitlab.com/api/notes/), so a note of
    only quick actions (`/spend`, named in `clients/claude/rules/issue-tracking.md`) keeps only the comment marker;
    whether GitLab then saves and shows it is undocumented. No wrapper or steward code composes a quick action.
  - A body ending in an unclosed fenced code block shows the comment marker (GFM §4.5; docs.gitlab.com/user/markdown/).
  - A non-string `body` member given to `call` with `-F` is not a text and is sent as given.
  - Comments posted before this release have no comment marker; how a consumer treats them is that consumer's spec.
  - No comment writer outside the two wrappers and the steward was found in `src/` or `templates/`.
  ```

NOT-CLEAN (0 A, 1 B)
