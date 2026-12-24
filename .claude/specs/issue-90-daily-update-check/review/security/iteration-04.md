# Security review — design iteration 04 (delta) — issue #90

## Iteration 3 findings

- **SE3-1 RESOLVED.** D2 `record_source` now reads "A failed `get-url` raises `UpdateCheckError`, before anything is
  written, naming that step and git's exit status where git exited, never git's output; no message holds the URL".
  AC-7.2 says the same ("its message naming the step and never the URL"). Correctness Properties AC-7.2, AC-7.3 has
  the recorder answer exit 2 with "its standard output and its standard error each holding
  `https://user:token@example.invalid/r.git`" and asserts that "neither output holds `token`". A `record_source` that <!-- pragma: allowlist secret -->
  copies D5's stderr folding now fails that test. A `TimeoutExpired` or `OSError` message carries no URL.
- **SE3-2 RESOLVED.** AC-1.5 and AC-7.2 name "`http://`, `https://`, `ftp://` or `ftps://`". D2
  `strip_user_information` names "`http`, `https`, `ftp` or `ftps`". D5 "The URL" refuses "one of D2's four schemes
  holding user information". Correctness Properties AC-1.5 refuses `ftps://user:token@example.invalid/r.git` and <!-- pragma: allowlist secret -->
  asserts that standard error never holds `token`. The AC-7.2 property still has no `ftp(s)` URL: SE4-1.

## Delta areas checked with no finding

- **BP3-2, the authority ending at `/`, `?` or `#`.** Measured on git 2.53.0.windows.1, each as
  `git -c credential.helper= -c core.askPass= ls-remote <url>` with standard input the null device:
  `https://u:pass@127.0.0.1:9/x.git` prints `Failed to connect to 127.0.0.1 port 9`, and <!-- pragma: allowlist secret -->
  `https://u:pa#ss@127.0.0.1:9/x.git` and `https://u:pa?ss@127.0.0.1:9/x.git` print
  `URL rejected: Port number was not a decimal number between 0 and 65535`.
  `https://tok#en@127.0.0.1:9/x.git` prints `Could not resolve host: tok`. All four exit 128. So git's HTTP
  transport ends the authority at `?` and `#`, as `credential_from_url_1` (`strcspn(cp, "/?#")`) does, and takes no
  userinfo from text after either one. D2 removes text through the last `@` before the first of the three. That covers
  every userinfo git or its transport takes, so every URL from which git sends a credential is still changed by the
  strip and refused by D5. A raw `?` or `#` in an origin's userinfo is now kept. Such an origin cannot reach the
  recorder, though: setup Rule 7 pins "the highest `vYYYY.MM.DD[.N]` tag the framework's `origin` lists", and update
  step 1 (UB-2) runs `git -C <framework> ls-remote --tags origin`. Both listings come before `record-source`, and the
  measurements above show that such a URL fails them.
- **BP3-1, the `insteadOf` residual.** `get-url` expands `insteadOf` (git-scm.com `git-remote`), so a
  token-injecting `url."https://user:token@host/".insteadOf` lands in the first line that D2 strips, and its user <!-- pragma: allowlist secret -->
  information is removed like the origin's own. The check's listing applies the rewrite again on each machine. That is
  already stated in Security Considerations ("what the operator configured git to send ... is sent to it").
- **AC-1.5's restructured text.** The refusal message names "the key and never the URL" for every listed case, and
  the AC-1.5 property asserts that `token` is never on standard error. No finding.

### SE4-1 — The AC-7.2 property stores no `ftp(s)` URL
Severity: C
Location: design.md § Correctness Properties AC-7.2, AC-7.3
Defect: AC-7.2 requires `record-source` to remove the user information of an `ftp://` or `ftps://` URL. The AC-7.2
property strips only `https`/`HTTPS` URLs. The `ftps` case appears only in AC-1.5, which proves that the strip changes
the URL, not what `record_source` stores.
Proposed-edit: in Correctness Properties AC-7.2, AC-7.3, after "`HTTPS://user:token@example.invalid/r.git` is stripped <!-- pragma: allowlist secret -->
too," insert "`ftps://user:token@example.invalid/r.git` is stored as `ftps://example.invalid/r.git`,". <!-- pragma: allowlist secret -->

### SE4-2 — The strip does not say where the authority ends when no `/`, `?` or `#` follows
Severity: C
Location: design.md § D2 `strip_user_information`
Defect: "the last `@` before the next `/`, `?` or `#`" names no end for a URL without any of the three, such as
`https://user:token@example.invalid`. RFC 3986 §3.2 (cited there) ends the authority "by the end of the URI". If an <!-- pragma: allowlist secret -->
implementation reads "the next" as absent, it strips nothing, and D5 then lets through a URL that carries a credential.
Proposed-edit: in D2 replace "before the next `/`, `?` or `#` (RFC 3986 §3.2;" with "before the next `/`, `?` or `#`,
or the end of the text (RFC 3986 §3.2;".

CLEAN

Verdict: READY
