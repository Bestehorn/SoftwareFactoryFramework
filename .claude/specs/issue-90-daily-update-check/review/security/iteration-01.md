# Security review — design iteration 01 — issue #90

### SE1-1 — A credential in the framework clone's `origin` URL is committed and sent by the listing
Severity: B
Location: requirements.md AC-1.5, AC-7.2, AC-7.3; design.md § D5 "The URL"; § D8, the Part 5.3, Part 6.2 and update step 7 rows; § Security Considerations, "No credential"
Defect: AC-7.2 and AC-7.3 copy what `git -C <framework> remote get-url origin` prints into the committed `config/framework.json`. That command prints the configured URL ("Retrieves the URLs for a remote", git-scm.com `git-remote`). A configured URL "can contain plaintext credentials in the form <protocol>://<user>:<password>@<domain>/<path>", and git allows this by default (git-scm.com `git-config`, `transfer.credentialsInUrl`). A token there is therefore committed and offered by every listing, because `-c credential.helper=` empties the helper list but leaves the password the URL carries. A user's `transfer.credentialsInUrl=die` does not catch it either: it "is currently limited to detecting credentials in `remote.<name>.url` configuration", and the check passes the URL on its command line. D2 step 4 also leaves open whether the refusal quotes the value, and the `_ref_part` precedent does (`{value!r}`).
Material-because: security — a token in the framework clone's URL reaches the project's repository and is offered by the listing that issue AC-3 calls credential-free.
Proposed-edit:
- AC-1.5: replace "or `update.source_url` starts with `-` or holds `::`" with "or `update.source_url` starts with `-`, holds `::` or is an `http://` or `https://` URL holding user information (`<user>[:<password>]@`)", and "naming the file or key" with "naming the file or key, never the URL".
- AC-7.2, AC-7.3 and those D8 rows: after "`remote get-url origin` prints", add ", with the user information of an `http://` or `https://` URL removed".
- D5 "The URL": add "An `http://` or `https://` URL holding user information is refused too: git would send it as the credential."
- Correctness Properties AC-1.5: also refuse `https://user:token@example.invalid/r.git`, and standard error must not hold `token`. <!-- pragma: allowlist secret -->

### SE1-2 — `GIT_TERMINAL_PROMPT=0` leaves the askpass programs running
Severity: B
Location: requirements.md AC-3.1; design.md § D5, second bullet; § Correctness Properties AC-3.1; § Security Considerations, "No credential"
Defect: When no credential helper is defined, git tries `GIT_ASKPASS`, then `core.askPass`, then `SSH_ASKPASS`, and only "Otherwise, the user is prompted on the terminal" (git-scm.com `gitcredentials`, REQUESTING CREDENTIALS). In `prompt.c`, `git_prompt` reads `GIT_TERMINAL_PROMPT` only after no askpass program has answered. `isolated_git_env()` passes `GIT_ASKPASS` and `SSH_ASKPASS` through, and `core.askPass` comes from the user's config. So, wherever one is set, a remote that asks for authentication gets what that program supplies, or the operator gets a prompt from an unattended step.
Material-because: security — wherever an askpass program is configured, the listing that issue AC-3 calls credential-free offers a credential or prompts the operator.
Proposed-edit:
- AC-3.1: after "with `GIT_TERMINAL_PROMPT` set to `0`", add "and `GIT_ASKPASS` set to the empty string".
- D5, second bullet, append: "`GIT_ASKPASS` is `""` in the same dictionary: git falls back to `core.askPass` and `SSH_ASKPASS` only while it is unset, and runs no program for an empty value (git `prompt.c`, `git_prompt`, `if (askpass && *askpass)`)."
- Correctness Properties AC-3.1: "`GIT_TERMINAL_PROMPT` `"0"` and `GIT_ASKPASS` `""` in `env`".
- Security Considerations: "No credential helper runs" becomes "No credential helper and no askpass program runs".

### SE1-3 — On Windows the timeout does not bound the listing
Severity: B
Location: requirements.md AC-3.1 ("bounded by"); design.md § D5, the argv paragraph (`capture_output=True`) and second bullet ("it never waits"); § Security Considerations ("the timeout bounds a passphrase prompt")
Defect: When the timeout expires, CPython's `subprocess.run` kills git. On Windows it then calls `process.communicate()` with no timeout ("communicate() _after_ kill() is required", `Lib/subprocess.py`, `run`), and that call returns only when the pipes close. Git runs the transport as a separate process, `git remote-<transport>` (`git remote-https` for an `https` URL), with `helper->err = 0`. That is git's own standard error, the check's pipe (`transport-helper.c`, `get_helper`), and killing git does not end that process. A remote that stalls after it connects thus holds the check, its lock and the caller's step for as long as the helper lives. Windows is this repository's platform (`tech-stack.md`).
Material-because: AC-3.1 — the bound does not hold on Windows; security — a stalled remote holds the lock and the calling agent step with no limit.
Proposed-edit:
- D5 argv paragraph: replace "`capture_output=True`" with "standard output and standard error each sent to a `tempfile.TemporaryFile(dir=<shared git directory>)` and read after the call returns, never to pipes: a helper git started holds git's standard error open, so after the kill a pipe would keep `run` waiting on Windows".
- Correctness Properties AC-3.1: append "and the child's `stdout` and `stderr` are files, not `subprocess.PIPE`".

### SE1-4 — "nor start a remote helper" overstates the `::` refusal
Severity: C
Location: design.md § Security Considerations, "The URL"
Defect: Git "automatically invokes git remote-<transport>" for "<transport>://<address>, where <transport> is a protocol that it cannot handle natively" (git-scm.com `gitremote-helpers`). Only the protocol policy stands in front of that. `ext` defaults to `never`, but a `protocol.allow` in the user's config replaces that default, and every other helper defaults to `user` (git-scm.com `git-config`, `protocol.allow`). The `::` and leading `-` refusals are sound; the claim about helpers is not.
Proposed-edit: replace "nor start a remote helper such as `ext::`" with "nor name a helper with `<transport>::`. A `<transport>://` URL git does not handle natively still starts `git remote-<transport>`, under git's `protocol.<name>.allow` policy, so the URL is trusted as far as the committed scripts that read it".

### SE1-5 — The cooldown date arithmetic can end the check with a traceback
Severity: C
Location: design.md § D6 step 3; § D2, `main`
Defect: `tag_date + timedelta(days=minimum_age_days)` raises `OverflowError`, and `main` does not catch it. Measured: `date(9999, 12, 31) + timedelta(days=2)` raises "date value out of range", and `timedelta(days=10**9)` raises "must have magnitude <= 999999999". One listed tag such as `v9999.12.31` thus gives every clone a traceback and no stamp, so every caller lists again.
Proposed-edit: D6 step 3, append "An `OverflowError` of that sum raises `UpdateCheckError` naming the tag and `update.minimum_release_age_days`."

### SE1-6 — The hook's parse catches only `ValueError`
Severity: C
Location: design.md § D7 step 2; requirements.md AC-5.4
Defect: `json.loads` of a deeply nested array raises `RecursionError`, which is not a `ValueError` (measured). `hooks.py` `dispatch` then skips the whole `continuous-work-reinject` gate "after an internal error", so session start loses the contract and the recorded place. AC-5.4 says such a file "SHALL read as no line".
Proposed-edit: D7 step 2: "`ValueError` (a decode error included) or `RecursionError` gives `""`".

## Residuals

- C: SE1-4's helper route closes if the listing's argv pins git's protocol policy (`-c protocol.allow=never`, `always` for `https`, `ssh` and `file`). That adds a mechanism, so it belongs in a findings-ledger row.

NOT-CLEAN (0 A, 3 B)

Verdict: NOT-READY
