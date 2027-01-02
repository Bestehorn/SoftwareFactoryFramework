# Standards review — iteration 01 — issue #186 (tier M)

Lane: standards. Subject: `requirements.md`, `design.md` (DL-001 to DL-007). Conforming, no finding: every § Files
path is product or project test, none a `config/toolchain.json` entry; standard library only, Python 3.9 spellings;
keyword-only signatures in `install_mode.py`; `CompanionOriginError` under `CompanionError` (`details=None` from
`InstallModeError`); refusals as `GitHubAPIError` / `GitLabNoCommitRefusedError` with `_REFUSAL` / `_LINE` constants
as #191's; the hook twin `companion_mode` named and held by `test/test_install_mode_agreement.py`; one shared
`_compare_with_target` on GitHub; the AC-6.1 sentence held by one test constant; no environment variable; no line
number or measurement in either spec; the map under its cap.

### B1 — C9 leaves docs and docstrings the change makes false
Severity: B
Location: design.md § C9; § Files
Defect: C3 to C6 falsify text C9 does not update: the map's `install_mode.py` bullet ("A no-commit work session
  ... the wrappers refuse the tracker writes", and its forge-job and Designs lists, which name only
  `forge_no_commit_session.py` and end at #191); `gate_claim.py`'s module and `run` docstrings ("a no-commit clone
  with no claims place is allowed without a wrapper call"); `gate_filing.py`'s module docstring ("every create call
  found above is blocked whatever its body"); the "Team mode" paragraph of `github_api/commands/claim.py`'s module
  docstring and the claims paragraph of `gitlab_api/commands/issue.py`'s (a recorded place makes team mode), neither
  file in § Files.
Material-because: unmaintainable-by-rule `post-activity.md` items 3 and 4 (docs current, deviations flagged); the
  same class as the #191 standards review's B1.
Proposed-edit: C9's first two sentences become "`docs/forLLMConsumption.md`: the `install_mode.py` bullet
  (`bound_companion`, `companion_location`; its no-commit work-session sentence names the companion route; the
  `forge` and `forge-gitlab` jobs also run `forge_companion_session.py`; the Designs list gains this design), the
  `src/hooks/` bullet (`companion_mode`, both gates' companion branch), and the `github_api/` and `gitlab_api/`
  bullets (the companion route), kept under its cap. Each wrapper's "The no-commit install" docstring paragraph and
  `main`/`_run` docstring name the companion route; the module and `run` docstrings of `gate_claim.py` and the module
  docstring of `gate_filing.py` name the companion branch; the team-mode paragraphs of `github_api/commands/claim.py`
  and `gitlab_api/commands/issue.py` hold only while no companion is bound;" and § Files gains
  `src/payload/scripts/github_api/commands/claim.py` and `src/payload/scripts/gitlab_api/commands/issue.py`.

### B2 — A third remote-URL reader, neither composed on the existing ones nor declared
Severity: B
Location: design.md § C1 `remote_location`; § Data "The origin grammar"; § Deviations flagged
Defect: `remote_location` re-implements what `merge_steward.host_and_path` (host and project path of an https, ssh
  or scp-like URL, credentials dropped) and `github_wrapper._detect_repo` (`GITHUB_REPOSITORY_PATTERN`) already do,
  and C3 step 6 compares a companion read by the new grammar with a target read by `_detect_repo`; the design names,
  reuses or declares neither existing reader.
Material-because: unmaintainable-by-rule `design-principles.md` item 2 ("reuse before adding new abstractions"):
  three readers of one input with no stated reason drift apart unnoticed.
Proposed-edit: add to § Deviations flagged: "`install_mode.remote_location` is a third reader of a remote URL
  beside `merge_steward.host_and_path` and `github_wrapper._detect_repo`. It is not composed on `host_and_path`,
  which answers a drive-letter path and an empty, `.` or `..` part, and the target stays named by `_detect_repo`
  (UB-1); where the two GitHub readers differ in text, C3 step 6's `id` reads decide."

### B3 — The companion's context managers copy the claims place's
Severity: B
Location: design.md § C8, the `companion_repository` bullet and the `companion_project` sentence
Defect: `companion_repository` is specified as `claims_repository`'s body under another name (`create_ephemeral`
  of the name, `_kept_record` of a refused creation, the yield, `_delete_owned` with `own` that name), and
  `companion_project` "as `claims_project`", so each support module holds two copies of its second-resource
  teardown guard.
Material-because: unmaintainable-by-rule `design-principles.md` item 2 and `coding-standards.md` item 10 (reusable
  units): the guard that keeps a run from deleting anything but its own repository is then kept equal in two places
  per forge.
Proposed-edit: "`companion_repository(*, repository)`: `claims_repository`'s body moves into
  `_run_repository(*, repository, name)`, which `claims_repository` and `companion_repository` call with
  `claims_name` and `companion_name` of the run id"; GitLab: "`companion_project(*, project)`, `claims_project`'s
  body moved into `_run_project(*, project, path)`, which both call".

### C1 — "Patterns followed" calls the target comparison shared on both forges
Severity: C
Location: design.md § Patterns followed, second bullet; § C4 step 6
Defect: On GitLab #191's comparison is `issue._refuse_the_target_as_claims` (one read, mixed forms only); C4 step 6
  is a new two-read `id` comparison in `gitlab_wrapper.py`.
Proposed-edit: "the target comparison is #191's on GitHub (`_compare_with_target`, shared by both callers); on
  GitLab, C4 step 6 is its own two-read `id` comparison and `issue._refuse_the_target_as_claims` is unchanged."

### C2 — Positional `Route(...)` in C3
Severity: C
Location: design.md § C3 `_route` steps 1 and 7
Defect: `Route(owner, repo, _refuse_no_commit(…))` and `Route(companion owner, companion repo, None)` are
  positional; `coding-standards.md` item 4 names every argument, as C4 step 7 does.
Proposed-edit: "`Route(owner=owner, repo=repo, claims_place=_refuse_no_commit(…))`" and
  "`Route(owner=<companion owner>, repo=<companion repo>, claims_place=None)`".

### C3 — The `Target:` line sits beside an instruction to follow the template exactly
Severity: C
Location: design.md § C7, the `issue-intake-agent.md` bullet
Defect: The Drafting Phase says to follow `.claude/docs/issue-draft-template.md` "exactly", and that template
  (`clients/claude/docs/issue-draft-template.md`) holds the provenance lines and their checklist; the `Target:` line
  is stated in the Drafting Phase only.
Proposed-edit: "Drafting Phase: in companion mode the body carries `Target: <target item URL>` directly after the
  template's provenance lines, the one line the template does not show (AC-4.1)."

### D1 — `companion_location` is a third copy of the origin read
Severity: D
Location: design.md § C1 `companion_location`
Defect: `_origin_url` and `_target_origin` already run `GET_ORIGIN_URL` and refuse an empty first line.
Proposed-edit: "`run_git(directory=checkout, args=GET_ORIGIN_URL)`, as `_origin_url` reads it, then ...".

NOT-CLEAN (0 A, 3 B)

Verdict: NOT-READY (0 A, 3 B)
