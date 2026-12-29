# Security review — issue #99 client-contract suite — iteration 02 (delta 12a8516..60401ab)

## Iteration-01 findings

- C1 — RESOLVED. The design's "Trigger surface" bullet now names the `FILTER_GROUP` filters and the fork-approval policy
  as the controls, and calls the fork-skip `if:` convenience. The `first_time_contributors` reading is a requirements
  Residual.
- C2 — RESOLVED. The "Secrets" bullet now says a session can read the clone's `credentials/github-pat.txt`, that the
  logged session text is the broken-credentials result plus, on a failure, stderr (`require` names the stderr text),
  and that the token can leave only inside a Bedrock request. The deny rule is a requirements Residual.
- C3 — RESOLVED. The workflow now runs `pip install pytest pytest-xdist`, after the probe and before the credential
  step, so no installed package runs while the token file exists before the suite step. The reason is stated in the
  bullets.

## New findings

### B1 — The narrowed credential guard no longer refuses a read through `open()`, or through `pathlib` on CI's Python 3.10
Severity: B
Location: design.md § Correctness Properties, UB-3 and AC-1.3
Defect: The guard now patches only `io.open` and `os.open`. `builtins.open` is a separate binding, so a patched
`io.open` does not refuse `open(path)`. On CPython 3.10, the `verify` job's interpreter (`ci.yml`
`python-version: '3.10'`), `pathlib._NormalAccessor` binds `open = io.open` at import, and `Path.open`,
`Path.read_text` and `Path.read_bytes` call `self._accessor.open`, so no read through `pathlib` reaches the patched
name either.
Evidence: on 3.14.2 in the venv, with `io.open` and `os.open` replaced by a raiser, `builtins.open` on a
`credentials/github-pat.txt` was "NOT refused". CPython 3.10 `Lib/pathlib.py`: `class _NormalAccessor` holds
`open = io.open`, `Path.open` returns `self._accessor.open(...)`, and `read_text` reads through `self.open(...)`. The
project's own guard, `test/test_forge_support.py` `OPEN_TARGETS`, patches
`(builtins, "open"), (io, "open"), (os, "open")`. The iteration-01 text said "every open under `credentials/`".
Material-because: security — UB-3's "reads a credential file" clause has this guard as its only oracle. The default
collection runs in every developer checkout, where `credentials/github-pat.txt` holds the operator's real PAT, and a
subject that reads that file with `open()`, or with `Path.read_text()` on 3.10, passes the guard.
Proposed-edit: In AC-1.3 and in UB-3, replace "`io.open` and `os.open` of any path under `credentials/`" with
"`builtins.open`, `io.open` and `os.open` (the `test/test_forge_support.py` `OPEN_TARGETS` set) and
`pathlib.Path.open`, each refusing any path under `credentials/`".

### C1 — AC-2.4's "no wrapper or forge call" cites a guard that no longer refuses a wrapper process
Severity: C
Location: design.md § Correctness Properties, AC-2.4
Defect: The UB-3 guard now refuses only a process whose program is `claude`. A subject that started
`python scripts/github_wrapper.py …` would read `credentials/github-pat.txt` and connect to GitHub in its own process,
outside every in-process patch. So "(the UB-3 guard is active)" no longer proves "no wrapper or forge call".
Why C: no designed subject starts the wrapper. `install_framework(*, checkout, clone)` takes no wrapper runner, and the
only processes it starts are `git ls-files -z -- src/hooks/` and `hooks.py registration`.
Proposed-edit: Replace AC-2.4's "with no wrapper or forge call (the UB-3 guard is active)" with "with no wrapper or
forge call: under the UB-3 guard, the only processes the subject starts are `git ls-files -z -- src/hooks/` and
`hooks.py registration`".

## Delta checked, no finding

- `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` is set only in the held session's settings file. It narrows that session's
  tools.
- `shell: bash` adds `pipefail` to the installer step, so a failed download fails the step. The `$GITHUB_PATH` line
  applies to this job only.
- The probe runs before any package install and before the credential step, so the token file is absent while the probe
  holds the role.
- `capture_hook.py` runs with `-I` and loads `payload_shapes.py` by path, so it imports nothing from the clone's working
  directory.
- `dev_entry()` goes through `cdk.accounts.load_accounts`, which reads only `config/aws_accounts.json`.
- The webhook-delivery reads in Operability go through the wrapper's `call` and are reads only.

Verdict: NOT-CLEAN (0 A, 1 B)
