# Security review — issue #100 design, iteration 01

Lane: security. Reviewed: `requirements.md`, `design.md` (D1, D4 to D7, D12, Security Considerations),
`decisions/decision-log.md`, against `merge_steward.py`, `framework_settings.py`, `test/forge/ephemeral.py`,
`docs/forge-suite.md` and the two steward CI templates.

### SEC-C1 — PR comment marks are read from any author; Security Considerations does not list them as external input
Severity: C
Location: design.md § Security Considerations ("External input"); § D4 (`SOLO_PASSED_MARK`); § D7 (the culprit mark
reused for the solo drop)
Defect: The bullet lists PR paths as the only external input. The steward also reads PR comments as state, and it does
not check who wrote them. `GitHubAPI.pr_comment_texts` returns the body of every `/issues/{n}/comments` entry, and
`GitLabAPI.pr_comment_texts` returns every non-system note. `Steward.after_red_train` returns at once when any of them
holds the judged train's `CULPRIT_MARK`. So anyone who may comment on the PR can read the solo train's SHA once the
train is pushed and post that mark. The solo drop (AC-3.1, AC-3.2) is then skipped and `Steward.land` deletes the train.
The PR keeps `queue` and `queue-retried`, and the next `plan` gives it the round's one solo train again (AC-2.3), so
other retried PRs wait. A forged `SOLO_PASSED_MARK` only suppresses `_end_retry`'s comment, because the label is
removed anyway (D6). No forged mark or trailer lands anything:
- `land` pushes only a green train's SHA, after `is_ancestor(trunk, target.sha)`.
- `_still_landable` still checks the solo PR's head.
- Every trailer, `Steward-Solo` included, comes from the merge commit `Steward.build` writes. That message holds only
  numbers, the batch id and the trunk SHA. `Git.trailers` reads the tip commit only, and `--no-ff` makes the tip the
  steward's commit.
Evidence: `merge_steward.py` `GitHubAPI.pr_comment_texts`, `GitLabAPI.pr_comment_texts`, `Steward.after_red_train`
(the `mark in text` early return), `Steward.land` (`delete_trains` after the blame), `Steward.build` (the message),
`Git.trailers`. The same forgery today skips the culprit judgement of an ordinary train and leaves the PR at the head
of every next batch. This change narrows that effect, because the batch beside it keeps landing. It does not widen it.
Material-because: not A/B. The trust in mark text was there before this change, and the change reuses it unchanged.
Checking a mark's author would be a new mechanism, outside the ask.
Proposed-edit: restate the "External input" bullet as: "**External input.** PR paths are data compared with
`fnmatchcase`; no pattern comes from a PR, nothing runs a shell. The steward reads PR comments for its marks
(`CULPRIT_MARK`, `SOLO_PASSED_MARK`) and, as today, does not check who wrote them. A forged mark can stop a judgement's
records from being written. It can never land a commit, because only a green train lands (UB-2)." Add to § Residuals:
"The steward trusts a comment mark from any commenter (`pr_comment_texts`), so a forged culprit mark keeps a failing PR
on its solo retry. Reading marks only from the steward's own comments is not in this ask."

### SEC-D1 — the default-branch claim cites only the GitHub template
Severity: D
Location: design.md § Security Considerations ("The setting is trusted configuration")
Defect: The claim holds on both hosts, but it cites only `templates/ci/github-merge-steward.yml.template`. The GitLab
`merge-steward` job also runs only on the default branch: its first rule is `when: never` for any other branch.
Evidence: `templates/ci/gitlab-delivery.gitlab-ci.yml.template`, the job `merge-steward`, its `rules:`.
Proposed-edit: after "checks out the default branch" insert ", and the GitLab `merge-steward` job
(`templates/ci/gitlab-delivery.gitlab-ci.yml.template`) runs only on the default branch".

CLEAN

A: 0, B: 0, C: 1, D: 1
Verdict: READY
