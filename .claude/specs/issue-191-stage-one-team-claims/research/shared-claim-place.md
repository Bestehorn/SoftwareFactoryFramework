# Research: the shared claim place for #191 (read-only, trunk 397ac99)

Saved verbatim by the orchestrator from the spec-researcher's reply; the researcher has no write tool.

## Recommendation (smallest change first)

1. **(a) The claim label on a second repository: recommended.** It reuses the claim primitives of #101, already proven exclusive. Those helpers already take the owner and repo (GitHub) or the project (GitLab) as parameters:
   - GitHub, `claim.py`: `_acquire_claim_label`, `_read_claim_label`, `_retire_claim_label`, `ClaimLabel.holder`.
   - GitLab, `gitlab_api/commands/issue.py`: `_acquire`, `_read_claim_label`, `_retire_claim_label`.

   What has to be added:
   - a setting that names the claims repository or project;
   - a no-commit branch in start, release and claim-check that skips the in-progress label, the assignee and the claim record comment on the target;
   - an exemption for that branch from `_refuse_no_commit`;
   - the test-marker check extended to the claims repository;
   - a list read for AC-2;
   - `gate_claim.run`'s early no-commit allow replaced by the claim-check run.

   The gate's exit-3 contract stays as it is. Stale claims are retired with the existing `release-issue N --claim-host H`. If the claims repository is the repository that `companion bind` later binds, the claims carry over to #186 with nothing to migrate.
2. **(c) A compare-and-swap git ref.** Exclusivity is sound (receive-pack checks the old value), but no claim code exists for it. Pushing from the no-commit target clone runs its pre-push full checks. It is not verified that the forges accept a custom ref namespace. #101 D1 already rejected claim refs. It needs the same second-repository prerequisite as (a), plus git push credentials on every machine.
3. **(b) `mkdir` locks on a shared filesystem.** It needs a mount that every machine shares. Lock atomicity on a network filesystem is not guaranteed. Reclaiming a stale lock needs evidence from the holder's machine. CI cannot exercise two machines, and it does not carry over to #186.

**The one product question:** may stage 1 require the operator to create a second forge repository that every contributor can write (in effect the companion's repository, before it is bound)?
- If yes, choose (a).
- If no, only (b) remains, and it only works where every machine shares a filesystem.

Open question (2), claims only or also notes, is already settled by precedent: #172 DL-004 ("Before #186 exists, the notes and questions … are written to the spec directory (`qa_log.md`) and the run's state"). So #191 covers claims only.

## 1. How the claim works today

- **GitHub** (`src/payload/scripts/github_api/commands/claim.py`):
  - `cmd_start_issue` runs `issues/get` (refused if the issue is not open), `resolve_claimer`, then `_refuse_another_assignee` and `_read_claim_label`.
  - With no claim label it runs `_refuse_legacy_claim`, then `_acquire_claim_label`, which creates the repository label `sff-claim-<N>` (`issues/create-label`) and never applies it to an issue. Then `_post_claim_record` comments on the issue.
  - It then adds `in-progress`, assigns the login, and `_verify_claim` re-reads everything.
  - `cmd_release_issue` retires the label with `issues/delete-label`, then `_clear_issue`. `--claim-host H` retires host H's claim.
  - `cmd_claim_check` is read-only. It exits 3 when the issue is open and has no claim label, no `in-progress` label and no assignee.
- **What makes a second claim fail:** the forge refuses to create a second label of the same name. GitHub answers 422 `already_exists` (`_names_taken`; `.claude/specs/issue-101-exclusive-claims/design.md` D1). GitLab answers 409 and has a unique (project, title) index (same D1).
  - On any create error, `_acquire_claim_label` re-reads the label. If it names this claimer, the claim was acquired. If it names another claimer, the start is refused naming the holder. If it is absent after a 422, the start is refused naming the label.
- **The claimer** (`claim_label.py`, `Claimer`): the label's description is `host=<host> run=<run>` (`CLAIM_DESCRIPTION_FORMAT`). The host defaults to `socket.gethostname()`, the run id to `unnamed` (`CLAIM_RUN_DEFAULT`). `--run-id` passes the registry-derived run id. The claim record comment is `CLAIM_RECORD_FORMAT`, "Claimed for host {host}, run {run}; claim label {label}.", posted on the target issue, which AC-3 forbids.
- **GitLab** (`gitlab_api/commands/issue.py`, module docstring): the same design with a project label. It is read with `include_ancestor_groups=false`, and the claim is one `PUT` of the in-progress label and the assignee.
- **What #172 added** (`src/hooks/gate_claim.py` `run`): once the issue number is matched, `lib.no_commit_install(project_dir=ctx.project_dir)` returns True, the gate logs `ALLOW` "issue=N no-commit install: no tracker claim" and returns `lib.allow()` without running the wrapper.
  - `hooklib.no_commit_install` means `recorded_install_mode` equals `no-commit`, read from `framework-install-mode.json` in the git common directory. No process is started and it never raises.
  - The work texts already say that a no-commit session claims with the local lock only (`clients/claude/commands/work-issue.md`, "No-commit install", Step 2).

## 2. Mode detection and existing config

- The mode record is `framework-install-mode.json` in the clone's git common directory (`install_mode.py` `RECORD_FILENAME`, `read_mode`, `record_mode`). It is read in two places:
  - the hooks: `hooklib.recorded_install_mode`;
  - the wrappers: `github_wrapper._refuse_no_commit`, through `install_mode.Clone.at(root=Path.cwd())`.
- No claims key exists. `framework_settings.py` has only the `delivery.*`, `gitlab.*` and `update.*` keys (`KEY_*`). There is no `companion`, `claims_repo` or `claim_store` key in `config/` or `templates/config` JSON.
- The companion exists only as stage-2 code:
  - `install_mode.py companion bind|show|commit` (#174) and the root record `framework-root.json` (#182, `framework_settings.framework_roots`);
  - `NO_COMMIT_EXEMPT_OPERATIONS` = `repos/create-for-authenticated-user`, `repos/create-in-org`, which lets a no-commit clone create the companion repository.

## 3. The report, #186, and the ledger

- `docs/reports/no-commit-install-research-2026-12-19.md`:
  - §6 option A: "nothing is shared with a second developer".
  - §6 table, row "Issue claims and labels": A "no", C "on the companion's tracker".
  - §7 item 9: "Claim, labels and comments either off, or pointed at the companion's tracker."
  - §8 item 7, "Solo or team" (the #166 comments' fifth decision): "**Decided:** a team from stage 1. Stage 1 therefore needs a shared place for claims before a companion exists, which this report did not foresee (#191); where it lives is that issue's design choice."
- #186 has no design text in the repository. It is mentioned only in #172 DL-004 ("#186 (N12) moves them to the companion's tracker in stage 2") and in the report's §8.1 table.
- The ledger (Grep only) has no "no-commit work session" row about claims. Row 223 is about the wrapper and a companion checkout: the GitLab wrapper run from a companion checkout reads the companion's mode but sends refused verbs to the target project. The design for #191 has to keep that in mind.

## 4. The candidates

**(a) The label in a repository that is not the target**
- **Supported today:** the primitives above, and read access through `call` (`--path owner=.. repo=..` overrides the origin; a GET passes `_call_kind`). `issues/list-labels-for-repo` and `plan#list-all-project-labels` exist for AC-2.
- **Not supported:**
  - `start-issue` reads issue N on the claims repository, which has no such issue;
  - `_refuse_no_commit` refuses `cmd_start_issue` and `cmd_release_issue` by handler, whatever the repository;
  - a `call` write is refused in no-commit mode, so `call issues/create-label` on another repository is refused too.
- **Exclusivity:** #101 D1 citations; `test/forge/forge_claim_race.py` `test_concurrent_claimers_leave_one_holder`.
- **Operator prerequisite:**
  - A repository every contributor can write, with Issues write (GitHub) or Planner-or-above (GitLab) (#101 D1 "Permissions").
  - On GitHub, one token (`credentials/github-pat.txt`) covers both the target and the claims repository. A fine-grained PAT "is limited to access resources owned by a single user or organization" and has only read access to public repositories (https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens). A target and a claims repository with different owners therefore need a classic token or two credential files. This is an operator-facing choice.
- **Is it already a companion?** No. A companion in §6 C holds the work products and the CI and is bound by `companion bind`. A claims-only repository has the same forge prerequisite, though.

**(c) A git ref on a repository that is not the target**
- **Exclusivity:**
  - `git push --force-with-lease=<ref>:` with an empty expect: "the named ref must not already exist" (https://git-scm.com/docs/git-push).
  - The server will "validate each reference that is being updated that it hasn't changed while the request was being processed (the obj-id is still the same as the old-id)" (https://git-scm.com/docs/gitprotocol-pack).
  - `--atomic` applies only to several refs in one push.
- **Reads:** `git ls-remote <url> 'refs/sff-claims/*'` lists the claimed issues. The holder has to be encoded in the commit it points at, which means a fetch.
- **Drawbacks:**
  - A push from the target clone runs the no-commit pre-push: the leak guard, then the full `run_checks.py` and `run_tests.py` (`templates/githooks/pre-push`, "THE NO-COMMIT MODE"). The push would have to come from a separate clone.
  - GitLab refuses writes to its hidden namespaces (https://gitlab.com/gitlab-org/gitlab/-/issues/396305, https://github.com/rtyley/bfg-repo-cleaner/issues/482). It is not verified that either forge accepts `refs/sff-claims/*`.
  - #101 D1 "Rejected" already turned down claim refs: they need Contents write and the holder encoded in an object.
  - Reusable code: `install_mode.run_git` with `remote=True`. There is no claim logic.

**(b) `mkdir` on a shared path**
- Today `.locks/issue-<N>.lock` is a directory created with `mkdir`, with an owner record inside. It lives per clone under `.claude/agent-state/issue-work-orchestrator/` (`clients/claude/agents/issue-work-orchestrator.md` "Run registry & locks"; `run-identity.md` §1). It is agent text, not a script.
- Stale reclaim needs the heartbeat, the worktree pointer and the holder's `resume_state`, which another machine cannot see.
- Atomicity on a network filesystem: not verified for `mkdir`. The analogous O_EXCL is reliable on NFS only with NFSv3 or later, and "programs that rely on it for performing locking tasks will contain a race condition" without it (https://man7.org/linux/man-pages/man2/open.2.html).
- **Prerequisite:** a mount shared by every machine.

**The E2E jobs**
- The fixtures provision one repository or project per session:
  - `test/forge/conftest.py` `ephemeral_repository`, through `ephemeral.py` `provision` and `repos/create-in-org`;
  - the GitLab `ephemeral_project`.
- `forge_no_commit_session.py` adds a no-commit clone beside the fixture's clone (`_no_commit_clone`: `prepare_clone`, `fetch_seed`, `_set_mode`). Neither suite has a second repository today; a search for "companion" or "second repository" under `test/forge*` found nothing.
- For (a) or (c) the test would create a second repository: `sff-test-*` via `call repos/create-in-org` on GitHub, `tenant-scale#create-a-project` on GitLab, both exempt from the no-commit refusal. It would also need its own teardown.
- The two machines are simulated as `forge_claim_race.py` does it: `--host forge-host-<i>` started together with `run_together`.
- AC-3 can be checked with the `IssueRead` before/after comparison of `forge_no_commit_session.py`, plus the target's labels and `git ls-remote`.
- For (b), CI cannot share a filesystem across machines, so the test reduces to a local directory.

## 5. Pointing the wrapper at another repository

- **GitHub** (`src/payload/scripts/github_wrapper.py`):
  - There is no `--repo` option. `_detect_repo` parses the origin in `Path(".git")/"config"` of the working directory ("The owner/repo are auto-detected from .git/config — do NOT hardcode them").
  - Only `call --path owner=.. --path repo=..` overrides it, per call.
  - The token is `FRAMEWORK_ROOT / CREDENTIALS_RELATIVE`, the root record's framework root or else the working directory.
  - Running the wrapper in a clone of another repository would switch the repository, the mode record and the root record together.
- **GitLab** (`src/payload/scripts/gitlab_wrapper.py`):
  - The project is the `gitlab.project_id` setting (`config/framework.json` at the framework root, `REQUIRED_SETTINGS`), not the origin.
  - `call --path id=..` overrides it per call.
  - The token is `credentials/gitlab-pat.txt`.
  - No second project key exists.

---

All code citations are read from the worktree at `D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-191`. The main files are:
- `src/payload/scripts/github_api/commands/claim.py`
- `src/payload/scripts/gitlab_api/commands/issue.py`
- `src/hooks/gate_claim.py`
- `src/payload/scripts/github_wrapper.py`
- `src/payload/scripts/gitlab_wrapper.py`
- `src/payload/scripts/install_mode.py`
- `test/forge/forge_no_commit_session.py`
- `test/forge/forge_claim_race.py`
- `.claude/specs/issue-101-exclusive-claims/design.md`
