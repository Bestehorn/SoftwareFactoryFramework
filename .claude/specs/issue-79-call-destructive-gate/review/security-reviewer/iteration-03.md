# Security review — issue #79 design, iteration 03 (delta)

Iteration 02: D1 applied (requirements.md § Overview, "write its secrets (GitHub)"); D2 applied (Overview "on GitHub
also archive it"; design.md § D6 GitHub bullet "moves, archives or changes the visibility").

Changed regions checked for a bypass, a leak or a false security claim. None found:
- E2E restatement (requirements.md § Unchanged behaviour, design.md § Testing Strategy, UB-3): it matches the unchanged
  helpers. `delete_ephemeral` of both `ephemeral.py` sends nothing when `created` is `None` and raises on any non-zero
  exit. GitHub `delete_leftover` lets through only exit 1 (`WRAPPER_API_FAILURE`) with `HTTP 404`. GitLab
  `_already_handled` lets through only exit 1 with `answered 404`, or `answered 400` with `ALREADY_MARKED`, and
  `sweep_leftovers` skips a `scheduled` record. GitLab's `LEFTOVER_AGE` is `_REUSED.LEFTOVER_AGE`. `EXIT_REFUSED` is 2 in
  both `_common.py`, so a refusal fails the job on both paths, and the E2E check catches a gate that wrongly refuses
  the throwaway target. The refusal text that `_failure` copies from stderr holds no value (AC-2.2).
- GitLab import list (design.md § D3): `gitlab_wrapper.py` reads `PROJECT_PATH_SEPARATOR` only inside
  `_is_ephemeral_project`, the body that moves. It still needs `TEST_MARKER_OPTION` and `EPHEMERAL_PROJECT_PREFIX` for
  the `_refuse_unless_ephemeral` message. No test reads `gitlab_wrapper.PROJECT_PATH_SEPARATOR`, because
  `test/forge_gitlab/*` and `test/test_forge_gitlab_support.py` define their own. The entry guard still reads one
  predicate.
- Docs sentences (D6, Overview): the GitHub "archives" claim is true. `archived` appears among the repository-level
  body members only in `repos/update`, and `github_api` declares no `archiveRepository` or `updateRepository` GraphQL
  record. "writes a repository secret" claims no delete, and `actions/delete-repo-secret` is not in the class, so the
  docs claim no refusal that `call` does not make.
- D4 "Not matched" adds `repos/remove-collaborator`. Its path is `/repos/{owner}/{repo}/collaborators/{username}`,
  whose last static segment is `collaborators`, so arm (a) does not match it. The statement is accurate and widens
  nothing.
- AC-1.2's oracle restatement and AC-5.2's per-forge wording: these test-strength edits move no data across a boundary.
- Residuals "Marker": `transport.py` `RESENT_METHODS` is `{PATCH, DELETE}` and re-sends a same-origin `307` once. That
  matches "follows a `307` from a renamed or transferred repository's old name" and design.md § Security
  Considerations.

CLEAN
