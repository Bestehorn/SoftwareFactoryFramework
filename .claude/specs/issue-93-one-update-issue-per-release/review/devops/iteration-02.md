# DevOps / IaC review — design iteration 02, delta (issue #93)

## Iteration-01 findings

- B1 resolved: AC-3.6, D6 step 2, D10 `SELECT` and the first Operability bullet now refuse an issue when a
  lower-numbered open update issue of its tag exists.
- B2 resolved: the bullet names the session's own close-out and `release-issue <N> --claim-host <host>`. Both the verb
  and the option exist (`github_api/commands/claim.py` `cmd_release_issue`, `OPTION_CLAIM_HOST`; the usage line of
  `gitlab_api/commands/issue.py` `issue release <iid> ... [--claim-host H]`), and `work-issue.md` Step 2 documents them.
- B3 resolved, by DL-018's order instead of my release edit. In D6 the hold (step 5) comes after the claim check
  (step 3) and the branch read (step 4). Step 2's `take` of an unclaimed issue therefore reaches the hold and exits 11
  with no claim and no branch, and step 3's race then meets a closed hold issue. The setup names the session fixtures
  (`scope="session"` in both `conftest.py`).
- B4 resolved: `credential_helper_arguments` (`test/forge/ephemeral.py`) gives `credential.helper=` followed by the
  keyed helper, and `CLONE_GIT_HELPER` binds the same helper for gitlab.com. Written into each clone's local
  configuration, the entries survive `framework_settings.isolated_git_env()`, which strips only the `GIT_CONFIG*` and
  repository variables (`GIT_LOCAL_ENV`). git reads the local file after the system file that names `manager`, so the
  empty entry resets it.
- C1 to C4 applied. D2 now states `GitRunner`'s bound and its closed standard input. D7 merges only on 0 or 13. Files
  names both `ephemeral.py` files and both support tests. The clones live under the fixture's `tempfile.mkdtemp`
  workspace (`EphemeralRepository.clone` is `<workspace>/clone`, and `provision`'s `finally` removes the workspace).
- The new D10 rule, that exit 1 keeps the local lock, is safe at close-out. `release-issue <N> --run-id <R>` refuses
  another claimer's claim label and writes nothing (`cmd_release_issue` docstring). A lock kept for an issue that
  another worker won therefore never releases that worker's claim.

## New findings

### C1 — Operability says a leftover duplicate is never taken; Residuals says it is
Location: design.md § Operability, first bullet; § Residuals, fourth bullet
"stays open and is never taken (AC-3.6)" contradicts "a leftover duplicate is taken once its survivor lands and
closes". AC-3.6 refuses the duplicate only while a lower-numbered update issue of its tag is open. The wrong sentence
is the one I proposed in iteration-01 B1. Restate it as: "A duplicate left open by a failure after the create stays
open; `take` refuses it while its survivor is open (AC-3.6) and can take it once the survivor closes (Residuals)."

### C2 — Which clone makes the setup commit
Location: design.md § End-to-end check, setup
The module now shares the session repository with every other forge module. Two GitHub modules that pytest collects
after `forge_framework_update.py` (name order) assert, after `push_branch`, that the fixture clone's checked-out
default branch is still at `seed_sha`: `forge_issue_search.py` `_pull_request` and `forge_subcommands.py`. A setup
commit made in `repository.clone` breaks both. The suites already tolerate the remote default branch moving
(`test/forge_gitlab/forge_records.py` docstring: "The default branch moves when F:subcommands merges its merge
request"). Add one clause: "the commit is made in clone A on the remote's current default-branch tip and pushed from
there; the fixture's clone stays at the seed."

### D1 — The script's path in the clones
Location: design.md § End-to-end check, setup
`src/payload/scripts/framework_update_issue.py` is a relative path. With the clone as the working directory it does
not resolve, because the clone holds only the test commit. Say "the product script's absolute path, as
`PRODUCT_WRAPPER` is".

### D2 — Overview order of `take`
Location: design.md § Overview, the `SELECT ──> take N` line
The line reads "issue, lowest, waiting". D6 step 2 checks the waiting label before it lists for a lower-numbered
issue. Write "issue, waiting, lowest".

## Residuals

None new.

CLEAN

Verdict: READY
