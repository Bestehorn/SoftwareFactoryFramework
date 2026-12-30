# Security review — issue #99 client-contract suite — iteration 01 (whole artefacts)

### C1 — The trigger surface counts the `if:` as a control and leaves out the fork-approval policy, which is not set as plan §11 requires
Severity: C
Location: design.md § Security Considerations, "Trigger surface"
Defect: The bullet lists the fork-skip `if:` as a control, but plan §11 "The job" calls it "convenience, not
protection". It also leaves out the repository's fork-approval policy, which plan §11 "Who gets a runner" item 2 and
`docs/aws-runner.md` "What stays outside CDK" name as one of the settings that keep other people's jobs off the runner.
The wrapper (`call actions/get-fork-pr-contributor-approval-permissions-repository`, 2026-12-29) answers
`{"approval_policy": "first_time_contributors"}`, not all external contributors. That is the same value plan §11
recorded on 2026-12-25, and operator step 4 was to change it before the deploy.
Why C: `git log origin/main` names the owner as the only author, so today every external user is a first-time
contributor and needs approval. The sender filter in `FILTER_GROUP` also refuses that user's job. The gap opens with the
first merged external commit: from then on, that author's fork runs need no approval, and GitHub warns that on a
self-hosted runner such code "will execute automatically" (docs.github.com, "Managing GitHub Actions settings for a
repository").
Proposed-edit: Replace the bullet with: "**Trigger surface.** The webhook's `ACTOR_ACCOUNT_ID` and `WORKFLOW_NAME`
filters (`cdk/settings.py` `FILTER_GROUP`, unchanged) and the repository's fork-approval policy, which plan §11 "Who
gets a runner" item 2 sets to all external contributors (an operator setting outside this change; Residuals). The
fork-skip `if:` is convenience, not protection (plan §11 "The job"). No `workflow_dispatch`; `permissions: contents:
read`." Add to design § Residuals: "The fork-approval policy read `first_time_contributors` on 2026-12-29. Plan §11
operator step 4 sets all external contributors; the operator sets it."

### C2 — The Secrets bullet understates what a session can read
Severity: C
Location: design.md § Security Considerations, "Secrets"
Defect: The bullet cites the clone credential's mode `0o600` and says that no call needing approval runs. But every
session runs as root, the owner of that file, with the clone as its working directory. There, file reads and the
read-only Bash set (`cat`, `grep`, `find`) need no approval (code.claude.com/docs/en/permissions: "Read-only | File
reads, Grep | No, within the working directory and additional directories"). So any session can read the test token in
`<clone>/credentials/github-pat.txt`. That includes the Stop-gate session, which the gate tells to keep working. The
mode protects nothing against the file's own owner.
Proposed-edit: Replace "`provision` writes a clone-local `credentials/github-pat.txt`, mode `0o600`, inside the
session's working tree." with: "`provision` writes the test token to the clone's `credentials/github-pat.txt`, inside
the sessions' working directory. The sessions run as its owner, and file reads and read-only Bash commands there need no
approval, so a session can read it. No approved tool reaches the network, and no log line carries a tool result (the
only session text logged is the broken-credentials result). The token can therefore leave the build only inside a
session's Bedrock request." The deny rule that would close this is listed under Residuals.

### C3 — The job that holds the role installs the whole development extra
Severity: C
Location: design.md § The workflow (AC-8.1 to AC-8.7), step `pip install -e ".[dev]"`
Defect: The step installs all of `pyproject.toml`'s `dev` extra by version range: ruff, mypy, bandit, detect-secrets,
pre-commit and, through `software-factory-framework[cdk]`, aws-cdk-lib, constructs and boto3. Every process of this job
holds the Bedrock role, and every later Python process can read the test token. The suite loads its modules by path and
needs only pytest and pytest-xdist (the conftest's `worker_id` fixture is xdist's). Plan §11 bars caches from this job
for the same reason: code that a restored cache brings in runs with the role.
Proposed-edit: Replace `- run: pip install -e ".[dev]"` with `- run: pip install pytest pytest-xdist`, and add to §
The workflow's bullets: "The job installs only the suite's runner, pytest and pytest-xdist: every package it installs
runs with the role (plan §11 "The job", the reason for no cache)."

## Residuals

- C1: set the repository's fork-approval policy to all external contributors (plan §11 operator step 4). This is an
  operator setting outside this change.
- C2: a `permissions.deny` rule for `Read(./credentials/**)` in every session's settings file. That would be a mechanism
  the frozen criteria do not hold.

CLEAN
