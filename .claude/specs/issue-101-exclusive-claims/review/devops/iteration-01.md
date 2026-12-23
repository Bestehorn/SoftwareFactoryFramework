# DevOps / IaC review — design iteration 01

Clean, one line each: no IaC, CDK or AWS touched. Credentials: the GitHub test token's Issues write covers label
create/get/delete (docs.github.com "Permissions required for fine-grained personal access tokens", Issues section;
`forge_subcommands.py` already runs `call issues/create-label`), the GitLab service account's Owner + `api` covers
project labels; no operator item. Steward: `issues: write` covers `DELETE .../labels/{name}` for an installation token
(docs.github.com "Permissions required for GitHub Apps", Issues write, IAT); GitLab `STEWARD_TOKEN` is Maintainer.
CI: `forge_claim_race.py` matches `FORGE_MODULES` (`test/test_forge_suite_layout.py`) and both jobs run their whole
directory. Cleanup: labels, issues and comments are repository/project-scoped and go with the ephemeral one; GitLab
`call` defaults `:id` to the configured project. No shipped workflow triggers on label events. E2E has no human step.

### B1 — The rollout story omits that a pre-change wrapper ignores a post-change claim
Severity: B
Location: design.md § Operability (Rollout)
Defect: The bullet says only that a new start refuses a pre-change claim; a host still on a pre-change release reads a
post-change claim (in-progress label, the shared login assigned) as its own and claims it — GitHub
`_claim_is_held_by_another` answers false (golden `start-issue/exit-0/already-yours-writes-nothing`), GitLab
`start_issue` refuses only a foreign assignee — and its release (`cmd_release_issue`, `release_issue`) clears the issue
but leaves `sff-claim-<N>` live. Hosts do lag: the orchestrator claims in SELECT step 4 before `git worktree add`, from
the main checkout, which SELECT 1b fast-forwards only when `.claude/hooks/CONTRACT_VERSION` differs.
Material-because: unmaintainable-by-rule `design-principles.md` ("Avoid breaking changes. If unavoidable, flag
explicitly.") — the cross-version incompatibility is unflagged, and in operation two hosts hold one issue.
Proposed-edit: replace the Rollout bullet with "- Rollout: exclusivity holds once every host that claims from the
backlog runs a release with this change. A pre-change wrapper reads a post-change claim as its own and claims it
(`_claim_is_held_by_another`; GitLab `start_issue`), and its release clears the issue but leaves `sff-claim-<N>` live,
so the issue is refused to every other claimer until a retire-by-host. A claim a pre-change wrapper made is a legacy
claim (D6). A rollback to a pre-change release leaves every claim label in place, inert to that release and live
again after the next roll-forward."

### B2 — The takeover and stuck-claim commands are no-ops for a legacy claim and an unreadable label
Severity: B
Location: design.md § D10 (work-issue Step 2 takeover), § Operability (stuck claim)
Defect: Both name `release-issue <X> --claim-host <host>` as the way to free a held issue, but AC-3.5 makes it write
nothing when the issue has no claim label or its label names no readable claimer, and the start that follows is then
refused (AC-2.1, AC-2.2). Legacy claims are every issue held at rollout, and also arise later: a release interrupted
between D4's retire and its issue step, or a steward release whose `PUT` fails after D7's label deletion. D6's own
legacy path (`--force` on GitHub, a plain release on GitLab) is not what the text runs.
Material-because: wrong-behaviour — an operator-approved takeover of such an issue fails at the start, and Operability
names a clearing command that clears nothing in those cases.
Proposed-edit: in D10 replace "a takeover first runs `release-issue <X> --claim-host <host>`, still only on the
explicit go-ahead" with "a takeover, still only on the explicit go-ahead, of a claim label first runs `release-issue
<X> --claim-host <host>`; of a legacy claim, GitHub runs `start-issue <X> --force --run-id <run id>`, GitLab `issue
release <X> --run-id <run id>` and then the start (D6)"; replace the Operability stuck-claim bullet with "- A stuck
claim is cleared with `release-issue N --claim-host H` / `issue release N --claim-host H`, H the host its label names;
a legacy claim as D6 says; a label whose description names no claimer only by deleting it (`call issues/delete-label`,
`call plan#delete-a-project-label`; neither is in `DESTRUCTIVE_OPERATIONS`)."

### C1 — `run_together` states no bound and no reaping
Severity: C
Location: design.md § D9 (Concurrency)
Defect: `_invoke`'s bound comes from `subprocess.run`, which kills on timeout; `Popen.communicate` does not ("The
child process is not killed if the timeout expires", docs.python.org subprocess). A start that fails after earlier
ones began leaves them writing to the repository the teardown deletes, and the `forge` / `forge-gitlab` jobs set no
`timeout-minutes` (`.github/workflows/ci.yml`).
Proposed-edit: append to the Concurrency bullet "`_invoke_together` gives each process `SUBPROCESS_TIMEOUT_SECONDS`;
when one cannot start or outlives it, it kills and reaps every process it started, then raises `ForgeCommandError`.
The GitLab runner keeps its bytes capture and decoding. `test/test_forge_support.py` proves it with a double, as it
proves `SubprocessWrapperRunner.run`."

### C2 — A rate-limited claimer passes as a lost race
Severity: C
Location: design.md § D9 (`test_concurrent_claimers_leave_one_holder`)
Defect: The race sends concurrent content-creating requests from one token; GitHub's secondary limits cap them
("no more than 80 content-generating requests per minute"; a limited answer "may include a `retry-after` header",
docs.github.com "Rate limits for the REST API"), and `transport._rate_limit_of` retries only with `retry-after` or
`x-ratelimit-remaining` 0, so a limited claimer exits 1 and is counted as a loser.
Proposed-edit: append "Each refused claimer's error is a claim refusal (it names the holder or the claim label), so a
claimer refused for another reason, a rate limit included, fails the test naming it; the race's issues and claimers
stay within GitHub's documented secondary limits."

### C3 — Residual: the contract version at promotion
Severity: C
Location: design.md § Residuals
Defect: B1's lag ends for a running loop only when `.claude/hooks/CONTRACT_VERSION` changes (orchestrator SELECT 1b).
Proposed-edit: add "R7: whether the promotion carrying this change bumps `src/hooks/CONTRACT_VERSION`, so SELECT 1b
fast-forwards lagging main checkouts, is the promotion's decision (`prompts/update.txt`)."

### D1 — The steward's 404 is not a `HostError`
Severity: D
Location: design.md § D7
Defect: `http_json` answers a `DELETE` `404` with `{}` and raises nothing, so no `HostError.status` is ever seen.
Proposed-edit: replace "a `404` (`HostError.status`) meaning there was none" with "a `404`, which `http_json` already
answers as success for a `DELETE`, meaning there was none".

NOT-CLEAN (0 A, 2 B)

Verdict: NOT-READY
A: 0 B: 2 C: 3 D: 1
