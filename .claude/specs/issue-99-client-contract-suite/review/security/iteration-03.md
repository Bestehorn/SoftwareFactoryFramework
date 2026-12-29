# Security review — issue #99 client-contract suite — iteration 03 (delta 60401ab..6b61a24)

## Iteration-02 findings

- B1 — RESOLVED. AC-1.3 and UB-3 now name `builtins.open`, `io.open`, `os.open` (the `test/test_forge_support.py`
  `OPEN_TARGETS` set, confirmed there as `((builtins, "open"), (io, "open"), (os, "open"))`) and `pathlib.Path.open`,
  each refusing any path under `credentials/`. Checked on 3.14.2 in the venv with those four targets replaced by a
  refusing wrapper: `open`, `io.open`, `os.open`, `Path.open`, `Path.read_text` and `Path.read_bytes` of
  `x/credentials/github-pat.txt` were all refused before reaching the filesystem. On the `verify` job's 3.10,
  `Path.read_text` and `Path.read_bytes` read through `self.open(...)` (iteration-02 evidence), so the patched
  `Path.open` covers them.
- C1 — RESOLVED. AC-2.4's oracle now reads "under the UB-3 guard, every process the subject starts runs `git ls-files`
  or `hooks.py registration`". That rules out a wrapper process, which the old wording did not.

## New findings

None.

## Delta checked, no finding

- Secrets: "No approved tool reaches the network except WebFetch to Claude Code's preapproved documentation domains" is
  accurate. code.claude.com/docs/en/permissions gives the WebFetch row as "Yes, except a built-in set of preapproved
  documentation domains", and WebSearch as "Yes". tools-reference "WebFetch tool behavior" says "Claude Code skips the
  prompt for a built-in set of preapproved documentation domains". For a host change it says "WebFetch returns the new
  URL and no page content", so a redirect off a preapproved host fetches nothing without approval. The design now names
  the fetch as the second path the token could leave by, and routes it to the existing deny-rule Residual. The
  sessions' prompts stay fixed.
- Operability no longer calls `repos/list-webhooks`. GitHub's REST docs list `config.url` and `config.secret` in that
  response. `list-webhook-deliveries` items hold summary fields only (no URL, headers or payload). The step matches
  `docs/aws-runner.md` "Verify", which also says "Never copy the webhook's URL anywhere: it carries a secret". This
  removes a way for a secret to reach a log or chat. Reading the hook id from the Settings, Webhooks page is a
  diagnosis step, not a test.
- AC-1.3 takes `fleet_installed_clone`, `forge_ephemeral` and the `framework_installer` entries off `sys.modules`
  (monkeypatch, restored after). Their import-time code then runs under the socket, process and open guard instead of
  being reused from an earlier import. This strengthens the guard.
- The rationale for `pip install pytest pytest-xdist` by name moved to Deviations. The install's order and package set
  are unchanged from iteration 02 (C3 resolved there).
- `session_problem(*, run)`, the `Bash`-named wait blocks, the precondition rewording, the `cdk.errors` import line,
  the `Verdict` and `SessionRun` field prose and the requirements queue-limit Residual touch no trust boundary,
  credential or input.

Verdict: CLEAN
