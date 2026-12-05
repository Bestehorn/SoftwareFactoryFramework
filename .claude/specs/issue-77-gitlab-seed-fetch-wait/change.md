# Change: the GitLab forge fixture waits for a new project's repository before its first fetch

Tier: S. Kind: BUGFIX (trunk repair for issue #77). E2E: the `forge-gitlab` CI job, which runs the fixture against
gitlab.com.

## User Prompts

> Task of this backlog run: "every workable issue merged and closed with its checklist complete, trunk CI green on
> each merge". The trunk run after issue #77's merge (PR #81) failed in `forge-gitlab`.

## Ask

Trunk run 47447680931 on b1d8875 (the #77 merge) failed: every `forge-gitlab` test errored at setup because
`fetch_seed`'s `git fetch origin` answered `HTTP 404` ("expected flush after ref listing") about one second after
`create_ephemeral` created the project. GitLab creates a new project's repository asynchronously; the fixture fetches
once. The same fixture passed on PR #81's run minutes earlier, and #77 changed no GitLab code.

## Acceptance criteria

- AC-1: WHEN `fetch_seed`'s `git fetch origin` exits non-zero with `HTTP 404` in its standard error, `fetch_seed`
  SHALL run it again, `SEED_FETCH_PAUSE_SECONDS` apart (`time.sleep`), until it exits 0, and then continue as today.
- AC-2: IF it still answers `HTTP 404` `SEED_FETCH_DEADLINE_SECONDS` after the first fetch began (`time.monotonic`),
  THEN `fetch_seed` SHALL raise `ForgeCommandError` naming the deadline and git's standard error.
- AC-3: A fetch failing with anything but `HTTP 404` SHALL raise `ForgeCommandError` at once, as today.

## Unchanged behaviour

- UB-1: The checkout, `rev-parse` and `ls-tree` steps of `fetch_seed`, and every other step of `provision`, SHALL
  CONTINUE TO run as they do; the GitHub suite (`test/forge/`) is not changed.

## Tests

`test/test_forge_gitlab_support.py`, with the module's `ScriptedGitRunner` and `time.sleep`/`time.monotonic`
monkeypatched on the loaded module (no real wait):
- AC-1: a fetch answering `HTTP 404` twice, then 0: three fetches, two pauses of `SEED_FETCH_PAUSE_SECONDS`, the seed
  revisions answered.
- AC-2: a fetch answering `HTTP 404` past the deadline: `ForgeCommandError` naming the deadline and the 404.
- AC-3: a fetch answering exit 128 with another error: `ForgeCommandError` after one fetch, no pause.

## Tasks

Wave 1 (red: T1, then green: T2; one commit).

- [x] T1 TEST: the three cases. Files: `test/test_forge_gitlab_support.py`. Validates: AC-1, AC-2, AC-3.
- [x] T2 IMPL: the bounded wait in `fetch_seed`. Files: `test/forge_gitlab/ephemeral.py`. Validates: AC-1 to AC-3,
  UB-1.

## Residuals

- The GitHub suite's `fetch_seed` (`test/forge/ephemeral.py`) fetches once too; no GitHub failure of that kind is
  recorded, so it is a findings-ledger row, not a change here.
