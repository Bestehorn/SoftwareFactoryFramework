# Best-practice review — issue #90 design, iteration 03 (delta)

Sources read 2026-12-24: git-scm.com `git-remote` (2.98.0, `get-url`) and `git` (OPTIONS `-C`); the installed Git for
Windows `git-config.html` (`url.<base>.insteadOf`, `url.<base>.pushInsteadOf`); git `Documentation/urls.adoc` and
`credential.c` `credential_from_url_1` (master); RFC 3986 §2.4, §3.2, §3.2.1, §3.2.2 (rfc-editor.org);
`src/payload/scripts/framework_settings.py` `isolated_git_env`, `GIT_LOCAL_ENV`. No documentation MCP server covers
git or URL syntax.

## Iteration 2

- **BP2-1 — RESOLVED.** D5 now reads both files "from its start (`seek(0)`) after the call returns, since git's
  inherited handle shares the file position (Win32 `DuplicateHandle`, Remarks)", and the AC-3.1 property's recorder
  writes into the file it is handed, so the rewind is exercised.

## The new form, checked

- **`remote get-url origin`.** "Retrieves the URLs for a remote. Configurations for `insteadOf` and `pushInsteadOf`
  are expanded here. By default, only the first URL is listed. With `--push`, push URLs are queried rather than fetch
  URLs." Without `--push` the output is the first fetch URL: `remote.origin.pushurl` does not reach it, nor does
  `pushInsteadOf`, which rewrites only what "will be pushed to" (`git-config`); D2's "first line" matches the
  default. `insteadOf` is applied: BP3-1.
- **Capture.** `get-url` reads configuration and starts no transport or helper, so capturing it "as D3 runs
  `rev-parse`" carries none of D5's pipe hazard. No finding.
- **`git -C`.** "Run as if git was started in <path> instead of the current working directory"; a relative
  `<framework>` resolves against `cwd=root`. `isolated_git_env()` removes `GIT_DIR`, `GIT_WORK_TREE` and
  `GIT_CONFIG_PARAMETERS` (`GIT_LOCAL_ENV`), so neither an inherited repository nor a parent's `-c` overrides the
  discovery from `<framework>`. It keeps the user's and the system configuration, which is where BP3-1 comes from.
  No finding.
- **`@` in the path.** The strip ends at the next `/`, which ends the authority (RFC 3986 §3.2), so
  `https://host/a@b/r.git` is unchanged. No finding.
- **Several `@`.** git ends the userinfo at the FIRST `@` before the end of the host (`credential_from_url_1`:
  `at = strchr(cp, '@')`). D2 removes text through the LAST one, which covers git's userinfo, so no part of a
  password with an unencoded `@` is left under git's parse. No finding.
- **IPv6.** `IP-literal = "[" ( IPv6address / IPvFuture  ) "]"` (§3.2.2) holds no `@`, `/`, `?` or `#`, so
  `https://u:t@[2001:db8::1]:8443/r.git` becomes `https://[2001:db8::1]:8443/r.git`. D5 then refuses its `::`, which
  is already a residual in the design. No finding.
- **Percent-encoding.** Components "must be parsed and separated before the percent-encoded octets within those
  components can be safely decoded" (§2.4). git also splits first and decodes afterwards (`url_decode_mem`). D2
  splits on the literal `@` and `/` and decodes nothing, so a `%40` or `%2F` in the userinfo is not a delimiter and
  is removed along with it. No finding.
- **The end of the authority:** BP3-2.

### BP3-1 — `get-url` records this user's `insteadOf` rewrite in a project-scoped key
Severity: C
Location: design.md § Residuals (the line on an `origin` that is a path); § D2 `record_source`
Defect: the value stored in the committed `config/framework.json` is the `origin` URL after the recording user's
`url.<base>.insteadOf` rewrite. It is not the clone's configured URL, so another machine can fail to list where the
configured URL would work.
Evidence: `get-url` "Configurations for `insteadOf` ... are expanded here" (git-remote). `insteadOf` rewrites "to the
best alternative for the particular user" (git-config). D5's `ls-remote` applies the same rewrite on each machine
(design § Security Considerations, "Git's own URL rewriting ... still apply"), because `isolated_git_env` keeps the
global configuration. Example: one user's `~/.gitconfig` sets `url."git@github.com:".insteadOf https://github.com/`.
The key then holds `git@github.com:<owner>/<repo>.git`, and a machine without that user's ssh access lists over
ssh and exits 1 on every call. Storing the configured value instead (`remote.origin.url` read with `git config`)
would avoid that, but it would leave an alias-only `origin` (`gh:<repo>`) unresolved on other machines. Neither
choice is right for every setup, and AC-7.2 fixes `get-url`, so this calls for a residual sentence, not a change.
Proposed-edit: in design.md § Residuals replace "An `origin` that is a path on one machine is recorded as it is; on
another machine the listing then exits 1." with "An `origin` that is a path on one machine, or that this user's
`url.<base>.insteadOf` rewrites (`get-url` expands it, git-remote), is recorded as this machine resolves it; on
another machine the listing then exits 1."

### BP3-2 — The strip ends the authority at `/` only
Severity: C
Location: design.md § D2 `strip_user_information`
Defect: RFC 3986 §3.2 ends the authority at "the next slash ("/"), question mark ("?"), or number sign ("#")
character, or by the end of the URI", and git does the same (`credential_from_url_1`:
`slash = cp + strcspn(cp, "/?#")`). D2 stops at `/` alone, so it takes an `@` that comes after a `?` or `#` and
before any `/` (`https://host?a@b`) for userinfo: `record-source` then stores `https://b`, and D5 refuses the URL.
It never removes less than git's userinfo, so nothing leaks.
Proposed-edit: in D2 replace "up to and including the last `@` before the next `/`" with "up to and including the
last `@` before the next `/`, `?` or `#` (RFC 3986 §3.2; git `credential.c` `credential_from_url_1`)".

CLEAN

Verdict: READY
