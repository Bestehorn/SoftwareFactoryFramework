# Spec review — issue-97-comment-marker — design iteration 04 (spec-review-agent, report-only, delta 78dba56..4fe8de2)

No findings.

The delta's only artefact change is requirements.md `## Residuals`. It is the replacement block from
review/standards/iteration-03.md#B1, verbatim: a line-by-line comparison of the two blocks, with the proposal's fence
indent removed, is equal. The section has 10 non-blank lines and no line is wider than 120 columns. It is still the
last section of the file. requirements.md is within the tier-M cap.

The cut keeps every residual item:
- the unmarked writes (review bodies, review-request comments, draft notes, commit, gist, advisory, snippet and epic
  comments, `graphql/addDiscussionComment`, descriptions), each still routed to `issue-filing-discipline.md`;
- the quick-action-only note, with `/spend` and its source `clients/claude/rules/issue-tracking.md`;
- the unclosed fence;
- the non-string `-F body`;
- pre-release comments;
- the writer scan of `src/` and `templates/`.

The dropped quotes, the "marker line is not a quick action" citation and the `add_spent_time` aside are in DL-005. The
DL numbering follows on from DL-004. The aside is still accurate: `src/payload/scripts/gitlab_wrapper.py` records time
through `POST /issues/{iid}/add_spent_time`, and `gitlab_api/families/plan.py` registers that path.

Nothing in the delta contradicts text that passed earlier:
- design.md § Security still ends with "that consumer's spec (`requirements.md` `## Residuals`)", and the restated
  pre-release bullet still says that.
- design.md `## Residuals` still points to the requirements section as a whole.
- The delta adds no acceptance criterion and no requirement, and changes no oracle.

CLEAN
