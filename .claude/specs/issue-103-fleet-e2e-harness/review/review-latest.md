# Review — issue #103 design, iteration 02 (commit 54477be, delta review)

Verdict: NOT-READY. Lanes: spec-review READY (C3, D2); test-architect NOT-READY B2 (C1); standards READY (C3, D1);
best-practice NOT-READY B1 (C3); security READY. Every iteration-01 B is CLOSED in every lane. 3 B findings → 3 root
causes. None is rejected or downgraded. Scope stays frozen: every fix restates or removes text, an oracle row included.

## Material fixes (all must land in iteration 03)

- **R9 (best-practice B1, spec-review C1):** D1's parser is built with `add_help=False` and `allow_abbrev=False`, so `-h`
  and `--help` are refused through the overridden `error` like any other argument outside the set (argparse's default
  help action prints usage to stdout and exits 0 — AC-1.1, AC-1.2).
- **R10 (test-architect B5, spec-review C3):** the AC-1.2 oracle requires each SessionStart entry's `hook_started` and
  `hook_response` before `system/init`, both with and without `--include-hook-events`; with the flag it also requires
  the PreToolUse and Stop hook events of the steps that fire them. "Only SessionStart events before `system/init`" alone
  is satisfied by an empty prefix.
- **R11 (test-architect B6, spec-review C2):** the AC-1.7 oracle names checks that fail a wrong fake, each with a Stop
  hook that always blocks unless stated: steps `finish`, `tool`, `finish` give `CONTINUATION_CAP` + 2 Stop records (the
  count resets on the tool call); the same with `say` in place of `tool` give `CONTINUATION_CAP` + 1; the always-blocking
  `--max-turns` case uses `--max-turns 1` and ends in `error_max_turns`; a one-step `finish` under a `--max-turns` equal
  to its assistant-event count, with a Stop that allows, succeeds (no off-by-one).

## Non-material items to apply in the same pass

- Define `CONTINUATION_CAP` where AC-1.7 uses it and list it in the Components row; its value is the client's cap as
  the hooks reference "Stop" states it, and the AC-1.7 oracle compares against that documented value, not only the
  fake's own constant (spec-review D1, test-architect C1).
- D4: `main` exits 2 on every `FakeClientError`, a settings-source `FakeInputError` included (spec-review D2).
- D9's timeout path decodes `TimeoutExpired.stdout`/`.stderr`, which are bytes or `None` whatever `text=True` says
  (best-practice C1). D6: each assistant event carries a fresh `message.id`; a Residuals line notes that a `say` step
  counts as a turn of its own (best-practice C2). The UTF-8 sentence names `errors="replace"` for decoding hook output,
  as `session_builder.DECODE_ERRORS` does, and keeps `json.dumps`' default `ensure_ascii` so the stream is ASCII
  (best-practice C3).
- D8 and D12 also rewrite the docstrings that name `e2e_runner_deployed.py`: the e2e conftest's module docstring and
  `test/test_e2e_layout.py`'s module and test docstrings (standards C1). D10 REWRITES `docs/forge-suite.md`'s "Only a
  machine that runs the forge suite locally needs the file" sentence instead of adding to it (standards C2).
- Rename the `SHELL` constant `SHELL_PROGRAM` (standards D1).

## Residuals

- Drop the residual that calls for a new findings-ledger row on the Node 20 action pins: `docs/findings-ledger.md`
  already holds three open rows on them (2026-11-22, #168, #173); the residual points at those rows instead (standards
  C3).

## Decision log

DL-006 records this consolidation.
