# Standards review — issue #90 design, iteration 03 (delta)

## Iteration-02 finding

- **ST2-1 (C) — RESOLVED.** design.md § D5 "Failure" now reads "its whitespace folded to single spaces by the check
  itself, as `framework_settings._stderr_text` folds it; the check calls no private name of the accessor", which is
  the proposed edit word for word. The new § D2 text (the `record_source` bullet, the `main` bullet) names only public
  accessor names: `set_value`, `KEY_UPDATE_SOURCE_URL`, `SettingsError`. § D3 names `_write_atomically` only to say it
  becomes the public `write_atomically`.

## The checks asked for (no violation found)

- **Argument parsing.** § D2 adds `COMMAND_RECORD_SOURCE`, `OPTION_FRAMEWORK`, `SOURCE_RECORDED_LINE` and
  `EXIT_RECORDED` as module constants, and the keyword-only `strip_user_information(*, url)` and
  `record_source(*, root, framework)` (coding-standards 1, 4). `main(argv=None)` with argparse's own exit 2 for a
  usage error matches the shape of `framework_settings.main` ("2 a usage error (argparse's own exit)").
- **Logging and exit handling.** § D2 `main` logs a `SettingsError` or an `UpdateCheckError` one detail per line and
  returns `EXIT_ERROR` with no traceback, as `framework_settings.main` does with `logger.error("%s", detail)`, and it
  configures logging as `framework_settings.py` does (`logging.basicConfig(level=logging.INFO, format="%(message)s")`).
  `SOURCE_RECORDED_LINE` is written as D6 writes its line, with `sys.stdout.write` as `framework_settings._emit` does.
  The `get-url` output is captured and never printed or logged (coding-standards 3).
- **Exceptions.** `UpdateCheckError(message, details=None)` has the same shape as `SettingsError` (coding-standards 5).
  Catching the accessor's `SettingsError` beside the module's own error is the established pattern:
  `github_wrapper.py`, `gitlab_wrapper.py` and `merge_steward.py` each have `except framework_settings.SettingsError`
  beside their own `GitHubAPIError`, `GitLabAPIError` or `ConfigError`, and none of those subclasses `SettingsError`.
  The module's single error class is its own base (coding-standards 6).
- **The `set_value` call.** `framework_settings.set_value(*, root: Path, key: str, text: str) -> Path` is
  keyword-only. The design's `set_value(root=root, key=framework_settings.KEY_UPDATE_SOURCE_URL, text=...)` matches it,
  with named parameters and the key constant. `set_value` writes nothing to standard output and logs nothing; only
  `_command_set` emits `key = value`, and `record_source` does not go through it. For a `KIND_STRING` key,
  `_parse_string` returns the text unchanged. `update.source_url` has no `allowed` values (§ D1 table), so
  `_value_problems` never quotes the value. `_refuse_beside_old_files` (`MESSAGE_MIGRATE_FIRST`), `_with_value` and
  `_write_atomically` name only the file and the key. So "no message holds the URL" (AC-7.2) also holds for errors
  raised inside the accessor. The refusal beside old files is the § D1 bullet that places update step 7 after
  `migrate`.
- **Duplication.** Two userinfo strippers already exist: `github_wrapper._without_userinfo` (private) and
  `merge_steward.redact`. Both remove the user from every URL form. `redact` strips `^[^@/:]+@` from an scp-like URL
  and the user from any `scheme://` URL. `_without_userinfo` removes the authority's text up to its last `@`, with or
  without a scheme (`URL_AUTHORITY_PATTERN`). § D2 keeps `ssh://git@...` and `git@host:path` unchanged (Correctness
  Properties AC-7.2, AC-7.3), so reusing either function would store an ssh URL without its user. Neither one can be
  reused here. Inside the module, § D5's refusal reuses `strip_user_information` ("one that `strip_user_information`
  changes") instead of carrying a second test.

## Findings

### ST3-1 — The subcommand constant does not follow the `CMD_` naming
Severity: D
Location: design.md § D2 constants
Defect: `COMMAND_RECORD_SOURCE` names a subcommand, but the payload scripts name subcommands `CMD_*`
(`framework_settings.CMD_SET`, `github_wrapper.CMD_ENQUEUE_PR`, `github_api.commands.ci.CMD_GET_RUN`).
`gitlab_wrapper.COMMAND_DEST` is an argparse `dest`, not a subcommand name.
Proposed-edit: Replace `COMMAND_RECORD_SOURCE = "record-source"` with `CMD_RECORD_SOURCE = "record-source"`.

CLEAN

Verdict: READY
