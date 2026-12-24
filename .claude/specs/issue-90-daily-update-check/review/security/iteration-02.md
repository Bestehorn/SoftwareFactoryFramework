# Security review — design iteration 02 (delta) — issue #90

## Iteration 1 findings

- **SE1-1 RESOLVED.** AC-1.5 refuses an `http(s)` URL holding user information, the message naming the key and never
  the URL; D2 step 4 and D5 agree. AC-7.2, AC-7.3 and the D8 rows remove the user information before the value is
  set, and Correctness Properties AC-1.5 adds `https://user:token@example.invalid/r.git` with standard error never <!-- pragma: allowlist secret -->
  holding `token`. The fix sites raise SE2-1.
- **SE1-2 RESOLVED.** It differs from my edit but has the same effect. git `prompt.c` `git_prompt` takes `GIT_ASKPASS`,
  else `askpass_program`, else `SSH_ASKPASS`, and runs one only `if (askpass && *askpass)`. `environment.c` sets
  `askpass_program` from `core.askpass` through `git_config_string`, which (`config.c`) refuses only NULL and stores
  `""`. So with both variables removed, `-c core.askPass=` yields `""`, `SSH_ASKPASS` is never reached and no program
  runs. The `-c` value reaches the https helper as `-c credential.helper=` does. AC-3.1's sentinel-mapping test pins
  this.
- **SE1-3 RESOLVED.** D5 now sends output to `TemporaryFile`s, never pipes, and Correctness Properties AC-3.1 asserts
  it. CPython 3.14 `Lib/subprocess.py`: on Windows, `_communicate` starts reader threads only for `self.stdout` and
  `self.stderr`, which exist only for `PIPE`. `communicate` then calls `self.wait(timeout=...)`. After `run`'s
  `process.kill()`, `process.communicate()` waits for git alone, not for a helper that holds the files.
- **SE1-4 RESOLVED.** Security Considerations "The URL" now uses the proposed wording.
- **SE1-5 RESOLVED.** D6 step 3 maps `OverflowError` to `UpdateCheckError`.
- **SE1-6 RESOLVED.** D3 `read_record` and D7 step 2 catch `RecursionError`, and both test lists hold a deeply nested
  array.
- **Residual** (`protocol.allow` pin) is recorded in design § Residuals ("Ledger:").

## Delta areas checked with no finding

- **Askpass:** as SE1-2 above.
- **Temporary files in the shared git directory.** On Windows `TemporaryFile` is `NamedTemporaryFile` with
  `O_TEMPORARY` ("causes the OS to delete the file when it is closed", `Lib/tempfile.py`). On POSIX it is
  `O_TMPFILE` or unlinked. In both cases it has a random `O_EXCL` name and mode `0o600`, and it goes away with its
  last handle, a crashed check included. `write_atomically`'s `mkstemp` file is `0o600` and is removed on failure
  (`_write_atomically`, `_remove_quietly`).
- **Throttled re-decision:** it reads only a valid record (release tag, typed members), prints fixed forms and
  writes nothing. A forged future-dated tag decides `held` `cooldown`, and its overflow ends in `EXIT_ERROR`.

### SE2-1 — The prompts print the `origin` URL, credential included, before they remove it
Severity: B
Location: requirements.md AC-7.2, AC-7.3; design.md § D8, the Part 5.3, Part 6.2, update step 7, Part 11 and PART 13 rows
Defect: The removal works on what `git -C <framework> remote get-url origin` prints, so the agent runs it and reads
the output first. For a URL holding `<user>:<password>@` (SE1-1's evidence), the token enters the session's tool
output and transcript. The Part 11 row then holds `get update.source_url` to "the framework's `origin` URL". For such
a URL that is the unstripped value AC-7.2 removes, and checking it prints the origin again. The product already keeps
tokens out of the session. `prompts/update.txt` "Settings" item 1 copies `config/gitlab.json` with "one shell `cp`,
never a Read and a Write: the file holds the token, which must not enter the session". `prompts/setup-kiro.txt`
installs "NEVER echo credential contents into chat, logs, or commit messages."
Material-because: security — a credential in the framework clone's URL is echoed into the agent session by the step
written to remove it, against the rule the setup prompt installs.
Proposed-edit:
- AC-7.2: replace "set `update.source_url` to what `git -C <framework> remote get-url origin` prints, with the user
  information of an `http://` or `https://` URL removed," with "set `update.source_url` to the URL
  `git -C <framework> remote get-url origin` prints, the user information of an `http://` or `https://` URL removed
  inside the same shell command so that nothing prints it,". AC-7.3's "the same way" then carries it.
- D8 Part 5.3 row: replace "`python scripts/framework_settings.py set update.source_url <url>`, `<url>` being what
  `git -C <framework> remote get-url origin` prints, with the user information (`<user>[:<password>]@`) of an
  `http://` or `https://` URL removed" with "the one command
  `python scripts/framework_settings.py set update.source_url "$(git -C <framework> remote get-url origin | sed -E 's#^([Hh][Tt][Tt][Pp][Ss]?://)[^/]*@#\1#')"`,
  which removes the user information (`<user>[:<password>]@`) of an `http://` or `https://` URL before anything
  prints the URL; `remote get-url origin` is never run on its own".
- D8 update step 7 row: replace "with what `git -C <framework> remote get-url origin` prints, its user information
  removed as in Part 5.3" with "with Part 5.3's one command, which removes the user information".
- D8 Part 11 row (PART 13 "the same"): replace "`get update.source_url` the framework's `origin` URL" with
  "`get update.source_url` a URL holding no user information".
Measured in Git Bash: the expression turns `https://user:tok@…`, `HTTPS://tok@…`, `http://u@…:8080/…` and <!-- pragma: allowlist secret -->
`https://u:p@ss@…` into their host-only forms. It leaves `https://example.invalid/o/r@x.git`, `ssh://git@…`,
`git@…:o/r.git` and a drive path unchanged. The text tests' phrases `remote get-url origin` and `user information`
still match.

### SE2-2 — The user-information refusal does not say the scheme is matched without regard to case
Severity: C
Location: design.md § D5 "The URL"; § Correctness Properties AC-1.5
Defect: Git 2.53.0.windows.1 hands `HTTPS://` and `Https://` to its https helper. Measured:
`git -c credential.helper= ls-remote "HTTPS://127.0.0.1:9/x.git"` prints "fatal: unable to access
'HTTPS://127.0.0.1:9/x.git/': Failed to connect to 127.0.0.1 port 9", the curl helper's message. URL schemes are
case-insensitive (RFC 3986 §3.1). A literal `startswith("https://")` therefore lets `HTTPS://user:token@…` reach git. <!-- pragma: allowlist secret -->
Proposed-edit: D5 "The URL": after "is refused too" insert ", its scheme matched without regard to case (git hands
`HTTPS://` to its https helper)". Correctness Properties AC-1.5: add `HTTPS://user:token@example.invalid/r.git` to the <!-- pragma: allowlist secret -->
refused URLs.

### SE2-3 — "nor carry a credential" holds for the configured value, not for git's URL rewriting
Severity: C
Location: design.md § Security Considerations, "The URL" and "No credential"
Defect: The listing reads the user's and the project clone's git config. So `url.<base>.insteadOf` ("Any URL that
starts with this value will be rewritten to start, instead, with <base>", git-scm.com `git-config`) and
`http.<url>.extraHeader` still apply. A `url."https://<token>@host/".insteadOf "https://host/"` in the user's config
puts a credential back into the URL git uses. That credential goes only to the host the operator configured it for.
Proposed-edit: append to "No credential": "Git's own URL rewriting (`url.<base>.insteadOf`) and
`http.<url>.extraHeader` from the user's and the project's config still apply, as to any fetch of that URL, so what
the operator configured git to send to the framework's host is sent to it."

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
