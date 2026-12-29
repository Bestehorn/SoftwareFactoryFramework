# DevOps / IaC review — issue #187, design iteration 01

No IaC, CDK or AWS resource is touched (§ Files changed names none); the AWS IaC and documentation checks do not apply.

### C1 — `src/payload/test/test_text_file.py` enters the toolchain manifest at promotion, and nothing installs it
Severity: C
Location: design.md § Testing Strategy (row `src/payload/test/test_text_file.py`); § Acceptance Criteria Mapping
Defect: `scripts/toolchain_manifest.py` maps every release file under `src/payload/` to its path without that prefix
(`LAYOUT` row `("src/payload/", "")`) unless a `not_installed` entry names it. No entry or pattern of
`config/toolchain.json` names `test_text_file.py` (the patterns are `test_github_api_*.py`, `test_gitlab_api_*.py`,
`test_github_wrapper_*.py` and `test_gitlab_wrapper_*.py`), and no `layout.json` row or setup copy list installs it. So
the promotion of this release lists `test/test_text_file.py` under `files`, and
`test/test_toolchain_integrity.py` `test_an_installed_file_equals_its_source_at_the_release` then fails with "toolchain
file test/test_text_file.py is missing" until the promoter adds an entry by hand.
Proposed-edit: wherever the design names `test_text_file.py` (§ Testing Strategy table, § Acceptance Criteria Mapping
rows AC-2.2, AC-2.4/AC-2.5, AC-2.6, AC-3.1 to AC-3.4), name it `src/payload/test/test_github_api_text_file.py`. That
follows `test_github_api_comment_marker.py`, which pins both package copies and the steward's twin under a name that the
existing `not_installed` pattern already covers. `test/test_text_file_properties.py` keeps its name, because `test/`
is not one of the manifest's `INSTALLABLE_TREES`.

### C2 — The end-to-end title does not say the two role words stand side by side
Severity: C
Location: design.md § End-to-end check, steps 1 and 4
Defect: Step 1 gives the title `"`, `'`, a backtick, `$`, a backslash and two role words. Step 4 then waits for the
issue's hit on the phrase `<role word> <role word>`. D6 relies on each forge reading a quoted term as one phrase, so
that hit can exist only if the title (or the body or description) holds the two words next to each other, one space
apart, in the phrase's order. Step 1 does not say this. A title that puts a special character between the two words
gives no hit, and the case fails at its search deadline in both forge jobs.
Proposed-edit: in step 1, replace "and two fixed letter-only role words no other role's text holds" with "and the
phrase `<first role word> <second role word>`: two fixed letter-only role words that no other role's text holds,
adjacent and one space apart".

### C3 — The new `test_wrapper_delivery.py` rows ship into projects that have only one wrapper
Severity: C
Location: design.md § Testing Strategy (row `src/payload/test/test_wrapper_delivery.py`)
Defect: `layout.json` installs this module at a project's `test/test_wrapper_delivery.py` with the `steward` group,
whatever wrapper group the project has. Its existing rows run over `WRAPPERS`, which holds only the wrappers present
(`p.is_file()`). The row describes a GitHub case and a GitLab case without saying that they select from `WRAPPERS`. A
case that names `scripts/gitlab_wrapper.py` or `scripts/github_wrapper.py` directly fails in a steward project that
has only the other wrapper.
Proposed-edit: append to the row's text: "each case is parametrized over the module's `WRAPPERS` and selected by host,
as its existing rows are: the module ships with the `steward` group into projects that hold one wrapper".

### C4 — The collision guard the design cites checks synthetic paths, not the tree
Severity: C
Location: design.md § Testing Strategy, the paragraph after the table
Defect: `test/test_toolchain_manifest.py` `COLLISIONS` holds placeholder paths (`clients/claude/docs/<same>.md`) that
it passes to `derive`. It never lists the tracked tree, so it cannot meet `wrapper-text.md`. The guard that covers the
tracked files is `test/test_framework_install_layout.py` `test_layout_matches_setup_prompts` (`tracked_problems`: no
two layout rows install tracked files at one path).
Proposed-edit: replace "and `test/test_toolchain_manifest.py`'s `COLLISIONS` check, which `wrapper-text.md` does not
meet (no `clients/claude/docs/` file carries that name)" with "and `test/test_framework_install_layout.py`
`test_layout_matches_setup_prompts`, whose tracked-file check finds no second source for `.claude/docs/wrapper-text.md`
(no `clients/claude/docs/` file carries that name)".

### C5 — Operability does not say what happens when a text meets an older wrapper
Severity: C
Location: design.md § Operability
Defect: A project whose wrapper or steward is older than its texts can receive `--title-file`, `--phrase`,
`--raw-field-file` or `--reason-file`. This happens, for example, when an update merges a locally customised wrapper
(`prompts/update.txt` step 4). Both entry scripts and the steward parse with `parse_args`, and neither package uses
`parse_known_args`. The GitHub wrapper parses before `_load_token`, and the steward parses before `read_token`. No new
name is the start of an option that the earlier parser defines on that verb. So argparse exits 2 with "unrecognized
arguments" before any request is sent. The failure is closed, but the design does not say so where an operator would
look.
Proposed-edit: append to § Operability: "A text that names a new option and runs against a wrapper or steward of an
earlier release exits 2 with argparse's `unrecognized arguments` before any request. No new option name is an
abbreviation that the earlier parser accepts."

CLEAN
