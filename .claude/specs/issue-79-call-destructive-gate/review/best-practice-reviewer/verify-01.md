# Best-practice review — issue #79, VERIFY, iteration 01

Scope: `git diff 3186d59 9d184dd -- src docs` (commit 9d184dd). No MCP documentation server covers the Python
standard library or the GitHub/GitLab REST APIs. The vendor facts below were checked against the official web
documentation on 2026-12-07: docs.python.org/3/library/sys.html `sys._xoptions`, docs.github.com "Update an issue"
`labels` and "Delete a workflow run", docs.gitlab.com/api/issues "Update an issue" `labels`, and
docs.gitlab.com/api/branches "Delete all merged branches". The wrapper contract was checked against
`docs/api-reference/` in the worktree.

## Findings

### D1 — GitLab `_common.py` docstring says the entry script imports `PROJECT_PATH_SEPARATOR`
Severity: D
Location: `src/payload/scripts/gitlab_api/commands/_common.py` § module docstring, the test-marker bullet
Defect: The bullet lists `PROJECT_PATH_SEPARATOR` with the other names and then says "`gitlab_wrapper.py` imports
  them". `gitlab_wrapper.py` imports only `EPHEMERAL_PROJECT_PREFIX`, `TEST_MARKER_OPTION`, `is_ephemeral_project` and
  `marker_set`, and design D3 says it "no longer defines or imports `PROJECT_PATH_SEPARATOR`".
Material-because: wording only. No behaviour depends on it.
Proposed-edit: replace "``gitlab_wrapper.py`` imports them and binds" with "``gitlab_wrapper.py`` imports all of them
  but ``PROJECT_PATH_SEPARATOR`` and binds".

## Checked, no defect

- The `sys._xoptions` read (`marker_set`, both packages): the Python docs say options "are either mapped to their
  values, if given explicitly, or to `True`", and the attribute is a CPython implementation detail. That matches the
  docstrings ("CPython maps to `True`"). `getattr(sys, "_xoptions", {})` handles an interpreter that lacks the
  attribute. The membership test also accepts `-X sff_test_marker=<value>`, as the code it replaces did. The tests
  use `monkeypatch.setitem`/`delitem` on the real dict, which pytest restores.
- `@dataclass(frozen=True) Destructive` with `members: FrozenSet[str] = frozenset()`: the default is immutable and
  hashable, so dataclasses accepts it on 3.9 and later, and no mutable default is shared between instances.
- `DESTRUCTIVE_OPERATIONS = MappingProxyType({...})`: the dict literal has no other reference, so the read-only proxy
  makes the table immutable. The values are frozen dataclasses.
- Logging: `cmd_call` and `call_operation` keep the `logger.error("%s", refusal)` they already had (lazy formatting,
  module logger). The refusal text is built only from constants, the looked-up ID, and the intersection of the
  entry's constant members with the given names, each passed through `json.dumps`. No user value can reach the log.
- argparse: on GitHub, `-f` and `-F` share `ARG_MEMBERS`, so `body_names` covers both. `-f labels[]=x` stays an
  undocumented body name (`registry._documented_name` takes a body name as given) and `check_call` refuses it. On
  GitLab, `given_members` reads `--query`, `-f`/`-F` and `--file` through `registry.attribute_name`, so `labels[]`
  counts as `labels`. `--input` cannot carry a gated member, because `refuse_raw_body` runs first and none of the
  member records has a `content_type`.
- Target predicates: GitHub's `repo` is a single-segment path value that `registry._encode_path_value` percent-encodes
  (`/` included, `DOT_SEGMENTS` handled), so a `repo` of `sff-test-x/../victim` cannot reach another repository.
  GitLab's `takes_project` keeps out `tenant-scale#transfer-a-project-to-a-group` (`/groups/:id/...`), whose `id` is
  a group.
- Vendor statements in the docstrings and usage text:
  - GitHub `issues/update` `labels`: "Pass one or more labels to replace the set of labels on this issue".
  - GitLab `plan#update-an-issue` `labels`: "Set to an empty string to unassign all labels", with `add_labels` and
    `remove_labels` as the additive forms.
  - `update-issue --labels` sends `issues/update` with `labels` (`commands/claim.py` `LABEL_ADD_HELP`).
  - `delete-remote-branch` sends `git/delete-ref` (`commands/pulls.py`).
  - GitLab `delete-branch` sends `create#delete-repository-branch` (`commands/branch.py` `OP_DELETE_BRANCH`).
  - `visibility` is a documented body attribute of both `tenant-scale#update-a-project` and
    `tenant-scale#upload-a-project-avatar`.
  - `repos/update` documents `private`, `visibility` and `archived` (`rest/repos.md` "Update a repository").
  - Every GitHub entry's path names `{repo}` (`rest/actions.md`, `issues.md`, `git.md`, `repos.md`, `agents.md`,
    `codespaces.md`, `dependabot.md`), so the marker exception always has a target to judge.
- Python 3.9: the diff adds no construct newer than 3.9 and no import from outside the standard library.

CLEAN
