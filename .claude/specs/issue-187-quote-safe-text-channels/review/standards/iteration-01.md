# Standards review — issue #187 design — iteration 01

### B1 — The design prescribes positional arguments at call sites
Severity: B
Location: design.md § D4 (`raw_file_member`); § D6 (`add_search_arguments`); § Correctness Properties AC-2.2
Defect: D4 writes `Assignment(name=name, value=read_text_file(path))`; D6 types the injected reader
`Callable[[str], str]`, which mypy accepts only as a positional call (`read_text(path)`); the AC-2.2 sketch calls
`tmp_path_factory.mktemp("text")` and `reader(str(path))`. Every existing `mktemp` call under `test/` passes
`basename=`, and the contract calls its own type functions by name (`Filters._admits_created`:
`start_instant(text=created_at)`).
Material-because: unmaintainable-by-rule coding-standards.md — rule 4, "Named parameters at all call sites", no
exceptions; the one positional precedent (`github_api/transport.py`, `self._sleep(seconds)`) is commented as forced by
`time.sleep`'s positional-only parameter, which `read_text_file(text: str)` does not have.
Proposed-edit: D4: replace `read_text_file(path)` with `read_text_file(text=path)`. D6: replace
`read_text: Callable[[str], str]` with `read_text: TextReader` (a `typing.Protocol` of the contract whose
`__call__(self, text: str) -> str` `read_text_file` satisfies), and replace `searchable_query(text=read_text(path))`
with `searchable_query(text=read_text(text=path))`. Sketch: `tmp_path_factory.mktemp(basename="text")` and
`assert reader(text=str(path)) == text`; delete the comment `# a `type` function: argparse passes the path
positionally`.

### B2 — The reader's test modules leave the package naming convention; the product one escapes `not_installed`
Severity: B
Location: design.md § Testing Strategy (rows `src/payload/test/test_text_file.py`, `test/test_text_file_properties.py`);
§ Correctness Properties AC-2.2; § Acceptance Criteria Mapping (AC-2.2, AC-2.4 to AC-2.6, AC-3.1 to AC-3.4)
Defect: every test of a wrapper-package module is named `test_<package>_<module>.py`, the one-text modules included
(`src/payload/test/test_github_api_comment_marker.py`, `test_github_api_search_contract.py`,
`test_github_api_ci_contract.py`; `test/test_github_api_comment_marker_properties.py`), and `config/toolchain.json`
`not_installed` leaves the product ones out by exactly that shape (`src/payload/test/test_github_api_*.py`,
`src/payload/test/test_gitlab_api_*.py`); `test_text_file.py` matches no entry.
Material-because: regression — `scripts/toolchain_manifest.py` `LAYOUT` row `("src/payload/", "")` maps an unnamed
`src/payload/test/` file to `test/<name>`, so the next promotion installs `test/test_text_file.py` into the root suite
(`pyproject.toml` `testpaths`), where the copies it loads by path as `test_github_api_comment_marker.py` does
(`PAYLOAD_DIR = Path(__file__).resolve().parents[1]`) are absent: `src/payload/scripts/gitlab_api/*` and
`src/payload/scripts/merge_steward.py` are `not_installed`.
Proposed-edit: replace `src/payload/test/test_text_file.py` / `test_text_file.py` with
`src/payload/test/test_github_api_text_file.py` / `test_github_api_text_file.py`, and `test/test_text_file_properties.py`
/ `test_text_file_properties.py` with `test/test_github_api_text_file_properties.py` /
`test_github_api_text_file_properties.py`, wherever the design names them (Testing Strategy, Correctness Properties
AC-2.2, Acceptance Criteria Mapping).

### C1 — D4 adds a second constant for GitLab `call.py`'s existing `NAME=PATH` metavar
Severity: C
Location: design.md § D4
Defect: D4 gives each `call.py` `METAVAR_PATH_MEMBER = "NAME=PATH"`; `gitlab_api/commands/call.py` already defines
`METAVAR_PATH = "NAME=PATH"` (the metavar of `--file`).
Material-because: unmaintainable-by-rule design-principles.md (reuse before adding) — two names for one value in one
module.
Proposed-edit: replace "`METAVAR_PATH_MEMBER = "NAME=PATH"`" with "on GitHub `METAVAR_PATH = "NAME=PATH"`, the
constant GitLab's `call.py` already holds for `--file` and reuses here".

### C2 — D5 spells the forwarded steward option as a literal beside the module's `STEWARD_*` constants
Severity: C
Location: design.md § D5 (`github_wrapper.py`)
Defect: `_steward_arguments` is specified to return `[str(args.pr_number), "--reason-file", args.reason_file]`;
`github_wrapper.py` names every steward option it registers and forwards as one constant (`STEWARD_REASON`,
`STEWARD_JSON`), used by both `_register_delivery_subcommands` and `_steward_arguments`.
Material-because: unmaintainable-by-rule coding-standards.md (rule 1's constants-not-literals, as the module applies it
to option strings) — the group's option and the forwarded option can drift apart.
Proposed-edit: replace `"--reason-file"` with `STEWARD_REASON_FILE` and add "(`STEWARD_REASON_FILE = "--reason-file"`
beside `STEWARD_REASON`; the group registers the same constant)".

### D1 — The AC-2.2 sketch spells Hypothesis's category filter unlike the suites
Severity: D
Location: design.md § Correctness Properties AC-2.2
Defect: the sketch uses `st.characters(blacklist_categories=("Cs",))`; the existing properties spell it
`exclude_categories` (`test/test_gitlab_api_properties.py` `TEXT_ALPHABET`,
`src/payload/test/test_framework_installer_checksums.py`).
Proposed-edit: replace `blacklist_categories` with `exclude_categories`.

NOT-CLEAN (0 A, 2 B)
