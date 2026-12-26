# Best-practice review — issue #102, design iteration 02 (delta)

Sources re-read 2026-12-26: no MCP documentation server covers git, GitHub or GitLab, so the vendor pages below were
used, plus `templates/ci/gitlab-delivery.gitlab-ci.yml.template` (its DEPLOY SUPERSESSION and `delivery-verdict`
comments).

Iteration-01 findings, checked against the fix sites:

- B1 resolved. AC-2.6 now reads "dispatch at most one deploy (`trigger_deploy`)". D9's last bullet and D13's GitLab
  THE TRAINS bullet say that each trunk push starts its own trunk pipeline, and that DEPLOY SUPERSESSION serializes
  their deploys. Both claims match docs.gitlab.com/ci/environments/deployment_safety/: "You can ensure only one
  deployment job runs at a time with the `resource_group` keyword", and an older job that tries to run once a newer one
  has started "fails and is labeled: `failed outdated deployment job`". The claim "verification by ancestry losing no
  verdict" matches the template, whose `delivery-verdict` comment maps "an outdated (superseded) deployment job" to "no
  verdict at all", and whose DEPLOY SUPERSESSION comment already says "the dropped deploy loses no verdict".
- C1 resolved. The quote in D13's GitHub paragraph is the start of the vendor sentence, word for word: "By default, any
  existing `pending` job or workflow in the same concurrency group will be canceled and the new queued job or workflow
  will take its place". "lets one train run at a time" matches "there can be at most one running job or workflow in a
  concurrency group at any time". "with `queue: max` they wait instead" matches "`max`: Up to 100 jobs or workflow runs
  can be `pending` in the concurrency group" (docs.github.com "Control the concurrency of workflows and jobs",
  docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency).
- C2 resolved. D1's meaning, D13's `delivery.md` §3 sentence and Operability "CI cost" say that an abandoned batch's runs
  are not cancelled, and design § Residuals lists cancelling them. I found no vendor page that documents run
  cancellation on branch deletion. GitHub's cancellation pages name the UI and `actions/cancel-workflow-run` only.
  GitLab's documented branch-deletion action is to stop environments (`on_stop`), not to cancel pipelines. Its "Auto-cancel
  redundant pipelines" setting acts only on a new pipeline for the same branch, and a rebuild's trains get fresh batch
  ids (`_fresh_batch`), so their branch names differ.

No new vendor claim in the changed text is wrong or a documented anti-pattern. The devops clause added to D13 ("a train
run takes one per job of the CI workflow it runs at once") matches "Total concurrent jobs" in "Actions limits", which
counts jobs.

Verdict: READY — CLEAN
A=0 B=0 C=0 D=0
