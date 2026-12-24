# Security verify — implemented diff 189a43d..fe66359 — issue #90

Scope: `src/payload/scripts/framework_update_check.py`, `framework_settings.isolated_git_env` / `write_atomically`,
`src/hooks/gate_reinject.py` `update_report` / `update_line`, `src/hooks/hooklib.py` `UPDATE_*`, and the caller,
setup and update texts that send agents to `record-source`. Named tests run:
`python scripts/run_tests.py src/payload/test/test_framework_update_check.py src/hooks/tests/test_framework_update_line.py src/payload/test/test_framework_update_check_e2e.py`
gave `162 passed in 50.64s`.

## Design promises checked against the code, no finding

- **Listing argv.** `LISTING_OPTIONS` + url + `LISTING_PATTERN` is exactly D5's
  `git -c credential.helper= -c core.askPass= ls-remote --tags --refs <url> refs/tags/v*`, a list, no shell,
  `stdin=DEVNULL`, `timeout=GIT_TIMEOUT_SECONDS`, `cwd=root`.
- **Child environment.** `_listing_env` is `isolated_git_env()` (which already drops `GIT_CONFIG_PARAMETERS`,
  `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_*`/`VALUE_*`) minus `GIT_ASKPASS`/`SSH_ASKPASS`, plus `GIT_TERMINAL_PROMPT=0`,
  a dict passed to that one child; no shell variable is set. `test_one_credential_free_listing` asserts the exact env.
- **URL refusal before any process.** `_refusals` runs in `run_check` before `common_git_dir`; leading `-`, any `::`,
  and any http/https/ftp/ftps URL whose authority holds `@` are refused, each message naming the key only.
  Probe of `_refusals`/`strip_user_information`: an https URL with user info and no path is stripped to the bare host
  and refused; `HtTpS` with a user before `?` and ftp with user info before `#` are stripped and refused.
  Measured on git 2.53.0.windows.1 against a closed local port:
  a URL with one leading space before an https URL with user info gives `fatal: protocol ' https' is not supported`
  (exit 128, no request), so the unanchored-scheme gap carries no credential;
  `ext://echo hi` gives `fatal: transport 'ext' not allowed` (exit 128, default protocol policy).
- **Failure text.** The listing error carries git's folded stderr. Measured: an `insteadOf` rewrite to an https URL
  with user and password prints `unable to access 'https://127.0.0.1:9/x.git/'` with the user information removed, so
  the check's stderr holds no credential even under the accepted `insteadOf` residual.
- **record-source never prints the URL.** `_origin_url` captures output, raises naming `GET_URL_COMMAND`, the exit
  status and `MESSAGE_NOTHING_RECORDED` only; `_origin_text` refuses non-UTF-8 without quoting; `set_value` quotes a
  value only for keys with `allowed`, and `update.source_url` has `allowed=None` (`_value_problems`); stdout is
  `SOURCE_RECORDED_LINE` alone. `test_a_failed_get_url_records_nothing` feeds the credential on both git streams.
  `update.source_url` is `SCOPE_PROJECT`, so a machine file cannot set it (`_value_problems` scope check).
- **Temp-file output.** Both streams go to `tempfile.TemporaryFile(dir=<shared git dir>)` (owner-only, deleted on
  close), read after `seek(0)`; no pipe, so the post-kill wait cannot hang on a surviving remote helper.
- **Lock.** `os.open(O_RDWR|O_CREAT, 0o600)` on the dedicated lock file, one `suite_semaphore.try_lock`, `unlock` and
  `os.close` in `finally`; the result file the hook reads is never locked.
- **Atomic writes.** Result then stamp through `framework_settings.write_atomically` (mkstemp beside the target,
  fsync, `os.replace` retried on `PermissionError`, temp removed on failure).
- **Untrusted listing and record.** `newest_tag` keeps only `RELEASE_TAG_RE.fullmatch` names with a calendar date
  (`re.ASCII`, `[0-9]`); `_valid_record` checks every member of its D3 row, so the check's stdout line is fixed-form.
- **Hook.** `update_report` reads `.git`/`commondir`/the result file/the marker through `lib.read_text` and
  `_git_common_dir_noexec` only, starts no process, catches `OSError`, `ValueError`, `RecursionError`; `tag` passes
  `hooklib.release_tag_key` (`fullmatch`), `issue` is a non-bool positive int, `local` comes from `lib.marker_tag`
  (validated). A record from any local process adds at most one fixed-form line, as Security Considerations states.
- **Texts.** Setup Part 5.3 / Kiro Part 6.2 and `prompts/update.txt` step 7 run `record-source` and say
  `remote get-url origin` is never run on its own; checklist item 15 / Kiro 13 prints `update.source_url` only after
  the strip. The session callers run the check once and continue on any exit.
- **E2E.** `test_framework_update_check_e2e.py` names no network host (only `example.invalid` in a git identity).

### SE-V1 — A pre-existing Kiro instruction still prints the project's own `origin` URL
Severity: C
Location: prompts/setup-kiro.txt § Step F: Monitor CI (not in this diff)
Defect: "Determine host from `git remote get-url origin`" brings the project's origin URL, user information
included where an origin carries a token, into the session; this change's "`remote get-url origin` is never run on
its own" covers the framework clone only, so the two sentences read differently in one prompt.
Proposed-edit: none in this change (outside the ask); one findings-ledger row pointing at Step F.

### SE-V2 — "The hook checks the tag the same way" is looser than the check
Severity: D
Location: design.md § Security Considerations, "Untrusted listing"
Defect: `hooklib.release_tag_key` does not require a calendar date, the check's does; the line stays fixed-form
digits either way, so only the wording differs.
Proposed-edit: replace "The hook checks the tag the same way" with "The hook checks the tag against the same
pattern".

CLEAN

Verdict: READY (0 A, 0 B)
