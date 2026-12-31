# Standards review — issue #174 design, iteration 02 (delta a5a72e9..e53e94d)

## Iteration-01 findings at their fix sites

- B-01 resolved. D7 step 6 now reads `git -C P fetch --no-auto-gc origin`, and D6 step 6 reuses it. The flag is also
  the first entry of `framework_installer/git.py` `FETCH_OPTIONS`. The design has no other fetch.
- C-01 resolved: D3 `json.dumps(obj={ROOT_MEMBER: root.as_posix()})` (`framework_settings.ROOT_MEMBER` exists).
- C-02 resolved. D3 adds the public `refuse_root(*, root: Path) -> None`, D6 step 2 calls `refuse_root(root=P)`, and the
  Components row names it.
- C-03 resolved: D7 step 6 `commit -F -`, the message on standard input. D6 step 5 is that commit.
- C-04 resolved: D6 step 2 refuses a non-absolute `--path` before `resolve()` (DL-019).
- C-05 resolved: the error-class bullet in D5.
- C-06 resolved. Documentation names both "Shipped Python" entries and the docstring's import sentence. Those two
  entries are the only text in the repository that reads "Rules 6 and 8": `templates/README.md` and
  `prompts/setup-claude.txt`.
- C-07 resolved. DL-022 supersedes DL-013 and cites the real headings. DL-014 to DL-022 are monotonic and append-only,
  with one line per field.

## Revision checks with no finding

- Credential prompt off. D7 step 6 and Security "Input" use `framework_update_check.listing_env()`. This public
  function returns a mapping passed to one child's `env=` ("never a shell variable", its docstring). It builds on
  `framework_settings.isolated_git_env()`, removes `ASKPASS_VARIABLES`, sets `GIT_TERMINAL_PROMPT` only in that mapping,
  and runs with standard input closed, which is how `_run_listing` runs `ls-remote`. The spec contains no `export`, no
  `setx` and no `GIT_*` assignment. This conforms to `no-environment-vars.md`.
- Product paths only. Every Components path is a product or project file, including the added `templates/README.md`,
  which is a `not_installed` entry of `config/toolchain.json`. None of them is an install path keyed under `files`.
- Standard library, Python 3.9. The new calls go to `framework_settings` and `framework_update_check`, which
  `install_mode.py` already imports, and to `suite_semaphore`, which ships Always. The revision adds no import.
- De-facto conventions:
  - The move row's raising `write_root_record` follows the `test_install_mode.py` replacement of `add_excludes`
    (`NAME_ADD_EXCLUDES`).
  - `RULE_8_TEXT` follows `test_install_mode_texts.py` `REVIEWED_RULES`.

## Findings

### C-08 — D8 does not say where the ssh and scp-like `<user>@` is removed
Severity: C
Location: design.md § D8, the `target` row
Defect: The row chains "`framework_update_check.strip_user_information` of … and the `<user>@` before the host
removed from an `ssh://` or scp-like … URL" without saying where the second removal happens. That matters for three
reasons:
- By its docstring, `strip_user_information` returns "any other text … as it is".
- `framework_update_check.url_refusals` refuses a URL whenever `strip_user_information(url=url) != url`.
- `url_refusals` runs for the installer's source (`framework_installer/git.py`), the update check (`_refusals`) and the
  update issue (`framework_update_issue.py`).

So an implementation that widened the shared function would refuse every scp-like `git@host:owner/repo.git` source
that these three accept today.
Material-because: regression (`design-principles.md` rule 3) if the row is implemented by widening the shared function.
Proposed-edit: append to the row "; the second removal is a step of `install_mode`'s own, and
`framework_update_check.strip_user_information` is unchanged".

CLEAN

Verdict: READY
