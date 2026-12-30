# Best-practice review — iteration 03 (delta 60401ab..6b61a24)

No documentation MCP server for Claude Code, GitHub Actions, CPython or pytest is installed; official web documentation
and the CPython 3.10 source were read on 2026-12-29.

## Iteration-02 findings

- B2 RESOLVED. The `H` precondition now counts only "`tool_use` blocks named `Bash`", and "Only these blocks count as
  waits"; the AC-7.3 oracle reads "after the last `Bash` wait". A Monitor watch (which "still run[s] in the
  background" under the switch, https://code.claude.com/docs/en/env-vars) no longer satisfies it: a session that waits
  through Monitor lacks the CHUNKS `Bash` blocks and fails the precondition with no verdict, as AC-7.3 needs.
- B3 RESOLVED. AC-1.3 and UB-3 now patch `builtins.open`, `io.open`, `os.open` and `pathlib.Path.open`.
  - Python 3.10 (the CI version, `client-contract.yml` `python-version: '3.10'`): CPython `Lib/pathlib.py` on branch
    3.10 (https://raw.githubusercontent.com/python/cpython/3.10/Lib/pathlib.py) has `read_bytes` as
    "with self.open(mode='rb') as f:" and `read_text` as "with self.open(mode='r', encoding=encoding,
    errors=errors)"; `write_bytes` and `write_text` also go through `self.open`. The class attribute patch on
    `pathlib.Path` is what they reach, so the `_NormalAccessor.open = io.open` binding no longer matters.
  - Measured on the worktree venv (CPython 3.14.2) and on CPython 3.13.12, with the four targets refusing any path
    containing `credentials`: `open`, `io.open`, `os.open`, `Path.open`, `Path.read_bytes`, `Path.read_text`,
    `Path.write_text` and `codecs.open` were all refused.
  - `io.FileIO` and `io.open_code` get past all four (measured, both versions). No module under `src/` or `test/`
    calls either (Grep `FileIO|open_code|os\.read\(|fdopen`: no matches), and `test/forge/ephemeral.py`
    `read_test_token` reads through `path.read_bytes()`. So no criterion is left untested. No finding.
  - The cited set is accurate: `test/test_forge_support.py` `OPEN_TARGETS` is `((builtins, "open"), (io, "open"),
    (os, "open"))`.
- C3 RESOLVED. Secrets now reads "except WebFetch to Claude Code's preapproved documentation domains (permissions)" and
  "or such a fetch". That matches the permissions table (iteration-02 C3 quote, same date).
- D2 RESOLVED. The residual now says "cancelled", which matches the limits page's "before it is automatically
  cancelled" (https://docs.github.com/en/actions/reference/limits). See C4 for the clause it now carries.

## New findings

### C4 — A cancelled run notifies no one when the owner chose failed-run notifications only
Severity: C
Location: requirements.md § Residuals, the plan §11 "Not verified" bullet
Defect: GitHub sends notifications for "successful, failed, neutral, and canceled runs", but a user "can also choose to
  receive a notification only when a workflow run has failed". A scheduled workflow's notification goes to "the user
  who initially created the workflow" or to whoever last changed its cron syntax
  (https://docs.github.com/en/actions/concepts/workflows-and-actions/notifications-for-workflow-runs). So once the run
  is cancelled rather than failed, the "owner's notification" depends on a setting, and the cancelled run may be the
  only signal.
Proposed-edit: Replace "the cancelled run and the owner's notification the only signals" with "the cancelled run the
  only signal, plus a notification to the cron's last editor unless that user receives failed-run notifications only".

## Delta claims that match their documentation

- AC-1.3's `sys.modules` removal "(monkeypatch, restored after)": `MonkeyPatch.delitem` deletes "``name`` from dict" and
  "Raises ``KeyError`` if it doesn't exist, unless ``raising`` is set to False". "All modifications will be undone
  after the requesting test function or fixture has finished" (`_pytest/monkeypatch.py` in the worktree venv). With
  the entries gone, the by-path load (which reuses an entry only while its `__file__` matches) runs those modules again
  under the guard.
- "`cdk.accounts`, `cdk.settings` and `cdk.errors` import only the standard library and each other". The module-level
  and nested imports are `json`, `re`, `dataclasses`, `pathlib`, `typing`, `collections.abc`, `cdk.errors`, and
  `cdk.settings`, plus `cdk.accounts` under `TYPE_CHECKING` only. `cdk/__init__.py` imports nothing.
- Deviations, "Both are in the dev extra": `pyproject.toml` `[project.optional-dependencies]` `dev` lists `pytest` and
  `pytest-xdist`.
- Red causes: `repos/list-webhook-deliveries` is `GET /repos/{owner}/{repo}/hooks/{hook_id}/deliveries` and
  `repos/list-webhooks` returns an array of `hook`, which has a `config.url` (`docs/api-reference/github/rest/repos.md`).
  The id from the hook's Settings page and "Never copy the webhook's URL anywhere: it carries a secret" are what
  `docs/aws-runner.md` "Verify" says.
- AC-2.4's process rule matches the design: `install_framework` starts only `hook_files`' `git ls-files` and
  `[sys.executable, "-I", ".../hooks.py", "registration"]`.
- `session_problem(*, run)`: a stream with no `result` event makes `SessionRun.result` raise `ContractSessionError`
  (Session builder). So the default oracle's "a stream with no `result` event" case is reachable on synthetic input.

Verdict: CLEAN
