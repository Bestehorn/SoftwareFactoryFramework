# Best-practice review — issue #101 design, iteration 01

No forge or Python documentation server is installed. Sources are the official web pages and the forge sources linked
below, fetched 2026-12-23.

### BP-B1 — One claimer-id cap refuses host names `socket.gethostname()` can return as the `--host` default
Severity: B
Location: design.md § D2 (`CLAIMER_ID_MAX_LENGTH`, `resolve_claimer`); requirements.md AC-1.5, AC-5.1
Defect: D2 has one cap for both ids, sized so that `host=<host> run=<run>` stays within GitHub's 100 characters. That
  leaves each id at most 45 characters. But `socket.gethostname()` returns the OS host name as it is, and that can be
  longer. On Linux a host name can be 64 bytes ("On Linux, HOST_NAME_MAX is defined with the value 64",
  https://man7.org/linux/man-pages/man2/gethostname.2.html). The name may also be fully qualified ("gethostname()
  doesn't always return the fully qualified domain name", https://docs.python.org/3/library/socket.html). For example,
  an EC2 guest OS host name in the documented resource-name format `<ec2-instance-id.region>.compute.internal`
  (https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/hostname-types.html "Resource name"; `hostname` prints it) is
  51 characters for `i-0123456789abcdef0.ap-southeast-2.compute.internal`.
Material-because: wrong-behaviour. The D10 texts pass no `--host` (AC-5.1), so on such a host every start and release
  they run exits 1 for an invalid defaulted host, and that host can never claim an issue.
Proposed-edit: in D2, replace the `CLAIMER_ID_RE` bullet's "and `CLAIMER_ID_MAX_LENGTH`, set so the description stays
  within GitHub's "100 characters or fewer" for a label description (docs.github.com/en/rest/issues/labels)" with "and
  two caps. `CLAIMER_HOST_MAX_LENGTH` is Linux's `HOST_NAME_MAX` (man 2 gethostname), so every host name
  `socket.gethostname()` returns fits. `CLAIMER_RUN_MAX_LENGTH` is what remains of GitHub's "100 characters or fewer"
  for a label description (docs.github.com/en/rest/issues/labels) after `host=`, ` run=` and the host cap, and the
  registry's run id (`gate_session_register.py`) fits within it". In `resolve_claimer`, replace "outside
  `CLAIMER_ID_RE` or its length" with "outside `CLAIMER_ID_RE` or its option's cap". In Security Considerations,
  replace "and its length" with "and their caps".

### BP-C1 — GitHub runs workflows when a label is created or deleted
Severity: C
Location: design.md § D1 "Side effects"
Defect: The sentence "a label is not a git ref, so it starts no pipeline" is not true on GitHub. Its `label` event
  "Runs your workflow when a label in your workflow's repository is created or modified", with activity types
  `created`, `edited` and `deleted`
  (https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#label). The
  wrapper writes with a personal access token, and only `GITHUB_TOKEN` events are exempt from starting runs. GitLab
  has no label pipeline source (the `CI_PIPELINE_SOURCE` values, https://docs.gitlab.com/ci/jobs/job_rules/). The
  design is right that `templates/ci/` declares no `on: label`.
Material-because: In a project with an `on: label` workflow, every claim and every retire starts a run.
Proposed-edit: replace that sentence with "Side effects: a label is not a git ref, so no push pipeline starts and no
  clone fetches it. GitHub runs a workflow that declares `on: label` when the claim label is created or deleted; no
  shipped workflow declares one (`templates/ci/`). GitLab has no label pipeline source."

### BP-C2 — `--claim-host` is matched exactly, but host names are case-insensitive
Severity: C
Location: design.md § D4 (`--claim-host H` rows), § Operability
Defect: The design compares host ids as exact strings, but "Domain Name System (DNS) names are "case insensitive""
  (https://www.rfc-editor.org/rfc/rfc4343, Abstract). A `--claim-host` that differs only in case from the label's host
  therefore matches nothing. By AC-3.5 that case writes nothing and still exits 0, so the release fails silently.
Material-because: An operator retiring a stuck claim gets exit 0 while the claim stays live.
Proposed-edit: in Operability, replace "A stuck claim is cleared with `release-issue N --claim-host H` / `issue release
  N --claim-host H`." with "A stuck claim is cleared with `release-issue N --claim-host H` / `issue release N
  --claim-host H`, where H is the host exactly as the label's description and a refusal message spell it; a host
  spelled differently matches nothing, and the command exits 0 having written nothing."

### BP-C3 — The cited source for GitLab's 409 is weaker than the code, and the code shows a race loser may get another status
Severity: C
Location: design.md § D1 "Evidence that the create is exclusive", GitLab bullet
Defect: D1 quotes the `409` from client logs. GitLab's own code is a stronger source: `create_label` runs
  `conflict!('Label already exists') if label` after a title lookup
  (https://gitlab.com/gitlab-org/gitlab/-/raw/master/lib/api/helpers/label_helpers.rb). A concurrent loser that
  passes that lookup is refused instead by the model's uniqueness validation (`render_validation_error!`) or by the
  unique index of MR 21384 (`index_labels_on_project_id_and_title_unique`, `WHERE group_id IS NULL`). Neither of those
  returns the 409. This supports D3's re-read on any error, and DL-005's rejection of keying on the status.
Material-because: An implementer who keys on 409 would read a lost race as a hard failure.
Proposed-edit: replace "The `409` is quoted from client logs (dependabot-gitlab issue 282, gitlabform issue 1006)" with
  "The `409` is `create_label`'s `conflict!('Label already exists')` after a title lookup (gitlab-org/gitlab
  `lib/api/helpers/label_helpers.rb`). A concurrent loser that passes the lookup is refused by the model's uniqueness
  validation or the index, with another status".

Checked, no finding. GitHub: label description "100 characters or fewer"; create 201/404/422, get 200/404, delete
204; labels need Issues write and refs need Contents write (fine-grained permissions page). GitLab: `label_id` takes
"The ID or title"; `delete_label` uses `include_ancestor_groups: false` (D7's delete by title cannot hit a group
label); description cap 512 KB (`app/models/label.rb`); roles Planner to Owner (docs.gitlab.com/user/project/labels/).
MR 274391 confirms that a project label and a group label can share a title. The rejection reasons hold: a GitLab
branch needs Developer and starts `push` pipelines; GitLab has `tags_create_limit` (docs.gitlab.com/rate_limits/);
`lock_version` works only from GitLab 19.7 and older servers ignore it without an error (glab MR 4700). The run id is
the first eight characters of the session id (`gate_session_register.py`), within `CLAIMER_ID_RE`.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
A: 0 B: 1 C: 3 D: 0
