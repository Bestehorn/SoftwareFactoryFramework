# Best-practice review — iteration 02 (delta 12a8516..60401ab)

No documentation MCP server for Claude Code, GitHub Actions or CodeBuild is installed; official web documentation was
read on 2026-12-29.

## Iteration-01 findings

- B1 RESOLVED. env-vars: the variable "remove[s] the `run_in_background` parameter from the Bash, PowerShell, and
  subagent tools"; settings `env` values "take effect no matter how `claude` was launched"
  (https://code.claude.com/docs/en/env-vars). The precondition now excludes `run_in_background`. See B2 for the one
  path the switch leaves open.
- C1 RESOLVED. The qualifier is in place. The upper bound holds: result `usage` "Counts only the top-level agent loop",
  each result "covers only its own turn" (https://code.claude.com/docs/en/agent-sdk/cost-tracking).
- C2 RESOLVED (requirements Residuals). D1 RESOLVED.

## New findings

### B2 — The held session's precondition passes for a wait run as a Monitor watch
Severity: B
Location: design.md § Scenario: `contract_cold_resume.py` (AC-7.3), the `H` precondition
Defect: Under `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`, "MCP tasks and the Monitor tool still run in the background"
  (https://code.claude.com/docs/en/env-vars), and the allow rule covers Monitor: the rule format `Bash(npm run *)`
  applies to "Bash, Monitor", and Monitor "uses the same permission rules as Bash"
  (https://code.claude.com/docs/en/tools-reference). A Monitor `tool_use` running `wait_for.py` has a `command`, has no
  `run_in_background`, gets its `tool_result` when the watch starts and records no denial. So the precondition holds
  for waits that ran "in the background ... without pausing the conversation".
Material-because: AC-7.3. As in iteration-01 B1, the `§6.5` verdict that G2 #108 reads can come from a run that held no
  wait inside its turn.
Proposed-edit: Replace "CHUNKS `tool_use` blocks whose command runs `wait_for.py` and whose input" with "CHUNKS
  `tool_use` blocks named `Bash` whose command runs `wait_for.py` and whose input".

### B3 — Patching `io.open` and `os.open` does not intercept the credential reads the guard is there to catch
Severity: B
Location: design.md § Correctness Properties, AC-1.3 and UB-3 (the `credentials/` guard)
Defect: Rebinding `io.open` does not rebind `builtins.open`. With `io.open` and `os.open` patched to raise, a builtin
  `open('pyproject.toml', 'rb')` went through (measured on CPython 3.14.2). CI runs Python 3.10 (`ci.yml`
  `python-version: '3.10'`), and there CPython `Lib/pathlib.py` binds `_NormalAccessor.open = io.open` at import, with
  `Path.open` returning `self._accessor.open(...)`. So `Path.read_bytes()`, the read `test/forge/ephemeral.py`
  `read_test_token` uses, bypasses the patch too. unittest.mock: "you must ensure that you patch the name used by the
  system under test" (https://docs.python.org/3/library/unittest.mock.html, "Where to patch").
Material-because: AC-1.3 ("no ... credential read") and UB-3 ("reads a credential file"): the oracle passes even when the
  code reads `credentials/` through `open()` or `Path.read_bytes()`, so neither criterion is tested.
Proposed-edit: In both oracles, replace "`io.open` and `os.open` of any path under `credentials/`" with "`builtins.open`,
  `io.open`, `os.open` and `pathlib.Path.open` of any path under `credentials/`". Measured: with all four patched, the
  builtin `open` and `Path.read_bytes` are both refused.

### C3 — "No approved tool reaches the network" overlooks the preapproved WebFetch domains
Severity: C
Location: design.md § Security Considerations, "Secrets"
Defect: In the permissions table, WebFetch needs approval "Yes, except a built-in set of preapproved documentation
  domains", and tools-reference says Claude Code "skips the prompt for a built-in set of preapproved documentation
  domains" (https://code.claude.com/docs/en/permissions, https://code.claude.com/docs/en/tools-reference). So
  "only inside a session's Bedrock request" overstates the containment.
Proposed-edit: Replace "No approved tool reaches the network" with "No approved tool reaches the network except
  WebFetch to Claude Code's preapproved documentation domains", and "only inside a session's Bedrock request" with "only
  inside a session's Bedrock request or such a fetch".

### D2 — A job queued past the self-hosted limit is cancelled, not failed
Severity: D
Location: requirements.md § Residuals, the plan §11 "Not verified" bullet
Defect: The limits page says the job waits 24 hours "before it is automatically cancelled"
  (https://docs.github.com/en/actions/reference/limits, "Self-hosted runners").
Proposed-edit: Replace "fails once queued past GitHub's limit, its failed run" with "is cancelled once queued past
  GitHub's limit, its cancelled run".

## Delta claims that match their documentation

- `shell: bash` runs "bash --noprofile --norc -eo pipefail {0}" (docs.github.com workflow-syntax).
- `$GITHUB_PATH`: the path is available "to all subsequent actions in the current job" (docs.github.com
  workflow-commands). CodeBuild: once the job completes, "the runner and the associated build process will be
  immediately terminated", and it "stops the build when the workflow run is canceled" (CodeBuild action-runner.html).
- Re-run: `run_attempt` "increments with each re-run" (docs.github.com contexts), and the CodeBuild label carries
  `github.run_attempt`.
- `pytest pytest-xdist` alone is enough. With xdist disabled, "`worker_id` will return "master"" (pytest-xdist how-to).
  `run_tests.py` adds no `-n` for `--workers 1`, and the forge ini keys are core pytest.
- The probe runs before any install. `cdk/__init__.py`, `accounts.py`, `settings.py` and `errors.py` import only the
  standard library.
- `-I`: "sys.path contains neither the script's directory nor the user's site-packages" (Python 3.10 cmdline).
- `CHUNK_SECONDS` stays below `BASH_DEFAULT_TIMEOUT_MS`, which is "120000, or 2 minutes" (env-vars).
- File reads and read-only Bash commands need no approval "within the working directory" (permissions).

Verdict: NOT-CLEAN (0 A, 2 B)
