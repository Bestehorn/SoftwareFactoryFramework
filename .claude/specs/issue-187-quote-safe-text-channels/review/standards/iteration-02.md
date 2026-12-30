# Standards review — issue #187 design — iteration 02 (delta 65c1f93..d20f6dc)

Iteration-01 findings: B1 resolved (D4 `read_text_file(text=path)`; D6 `read_text: TextReader`, a `typing.Protocol` as
`merge_steward.HostAPI` and `memory_compile.Dated` are, called `read_text(text=path)`; the AC-2.2 sketch calls
`mktemp(basename=...)`, `write_bytes(data=...)`, `sampled_from(elements=...)`, `.filter(condition=...)` (Hypothesis
`SearchStrategy.filter(self, condition)`) and `reader(text=...)`, and the positional comment is gone). B2 resolved (the
modules are `src/payload/test/test_github_api_text_file.py`, matched by `config/toolchain.json` `not_installed`
`src/payload/test/test_github_api_*.py`, and `test/test_github_api_text_file_properties.py`, in every section; no
`test_text_file` name remains in either artefact). C1 resolved (GitHub `METAVAR_PATH = "NAME=PATH"`, GitLab's
existing constant reused). C2 resolved (`STEWARD_REASON_FILE` beside `STEWARD_REASON`). D1 resolved
(`exclude_categories`).

New text checked against the rules: the `refuse_both_bodies` pins it cites exist (`test_github_api_graphql_only.py`
`BOTH_BODIES_REFUSED`, `test_gitlab_api_call.py` `BOTH_BODIES_REFUSED`); `test_framework_install_layout.py`
`test_layout_matches_setup_prompts`, `test_gitlab_wrapper_compat.py` `test_a_bad_claimer_value_is_a_usage_error`,
`test_wrapper_delivery.py` `WRAPPERS` and the `no-query` row of `REFUSALS` exist as named; the `no-query` row's move is
documented by D6 and the contract row, as `tests-must-not-fail.md` requires; `## Residuals` stays within the
`proportionality.md` ten-line bound; requirements AC-2.4 is narrowed by restatement, adding no criterion.

### C1 — Operability names one argparse refusal where an earlier parser gives two
Severity: C
Location: design.md § Operability
Defect: "exits 2 with argparse's `unrecognized arguments`" holds only where the earlier parser's inline option is
optional; argparse's `_SubParsersAction.__call__` runs `subparser.parse_known_args`, whose `_parse_known_args` raises
"the following arguments are required" before the leftover arguments reach `parse_args`'s "unrecognized arguments",
and `github_wrapper.py` registers `dequeue-pr`'s `STEWARD_REASON` with `required=True`, as `create-issue --title` and
GitLab `issue create --title` are required today (D2, D3), so those three report the missing inline option instead.
Material-because: none at B — the exit code and "before any request" hold either way; a claim stated beyond its
evidence (`no-guessing.md`).
Proposed-edit: replace "exits 2 with argparse's `unrecognized arguments` before any request." with "exits 2 before
any request: argparse reports `unrecognized arguments`, or first `the following arguments are required` where the
inline option is required there (`create-issue --title`, `dequeue-pr --reason`, GitLab `issue create --title`)."

CLEAN
