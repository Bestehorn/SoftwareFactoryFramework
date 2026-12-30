# Review — issue #103 design, iteration 01 (commit d249a04)

Verdict: NOT-READY. Lanes: spec-review B1 (C6, D3); test-architect B4 (C4, D1); standards B2 (C1, D2); best-practice
B1 (C7); security B1 (C3); devops READY (C3, D1). 10 B findings → 8 root causes. No finding is rejected; none is
downgraded. The scope stays frozen: every fix below restates or removes text.

## Material fixes (all must land in iteration 02)

- **R1 (spec-review B1):** restate AC-1.7's two IF clauses to D3's rule: a Stop exit 2 continues the session unless
  `CONTINUATION_CAP` consecutive blocks have already continued it (the hooks reference's cap, reset by a tool call);
  the max-turns end is reached when an assistant event is needed beyond `--max-turns`. Delete D3's sentence that
  explains its reading of "reaches".
- **R2 (test-architect B1, spec-review C2, best-practice C2/C6):** D1 takes the token after `-p` as the prompt
  verbatim before argparse parses the rest, so a prompt starting with `-` is accepted; argparse errors reach
  `FakeArgumentError` through an overridden `ArgumentParser.error` (Python 3.10's `exit_on_error=False` still exits on
  unrecognised and missing arguments, cpython gh-121018). The AC-1.1 property's prompts include a leading `-`. Say
  that only `session_builder`'s argument order is accepted (the client's `-p` is a flag with a positional prompt).
- **R3 (best-practice B1):** SessionStart's `hook_started`/`hook_response` events precede `system/init` whether or not
  `--include-hook-events` is given (cli-reference: "SessionStart and Setup hook events are always included"); the flag
  adds the hook events of the other events. Restate AC-1.2, D4's last paragraph, D6 item 1 and the AC-1.2 oracle.
- **R4 (test-architect B2):** the AC-1.2 oracle also requires D6's keys for each event kind (`system/init`,
  `assistant`, `user`, `result`, the hook events) and checks how each `say`, `finish` and `tool` step appears in the
  stream.
- **R5 (test-architect B3, devops C2):** the AC-2.5 oracle: after the stream shows the events before `hang`, a bounded
  `wait(timeout=…)` raises `TimeoutExpired`; then `terminate`. In D9, a `TimeoutExpired` of the fake is caught and
  recorded as a problem, so the one assertion still lists the stream, the stderr and the decision lines (devops D1:
  name the stream in D9 and Operability too).
- **R6 (test-architect B4, security B1):** the `credentials` string check covers string constants other than
  docstrings, as `test/test_forge_suite_layout.py` `string_constants` does (UB-6, AC-1.8).
- **R7 (standards B1, devops C1, spec-review D1/D2, test-architect D1):** D10 also rewrites the verifier's docstring
  sentence that says `test/e2e/pytest.ini` collects it, the `test/e2e_installer/` bullet of `docs/forLLMConsumption.md`
  that says the e2e group needs AWS access, and `docs/forge-suite.md`'s statement that only the forge jobs write the
  test credential files. Add them to Files.
- **R8 (standards B2):** D9 builds the script from constants `fake_claude.py` exports (`KEY_STEPS`, `KEY_ACTION`,
  `KEY_TEXT`, `ACTION_FINISH` or the names the design picks), not literal JSON keys.

## Non-material items to apply in the same pass

- Session ids equal their canonical form `str(uuid.UUID(value))`, in the fake and in `write_script` (security C1,
  best-practice C3). "Single-line" for `event`/`question` means `str.splitlines()` gives exactly one element
  (security C2). AC-5.1's oracle adds: the `e2e` job has no `permissions` key, and no step has `continue-on-error`
  (security C3, test-architect C2).
- Named arguments for `shutil.which(cmd=...)` (standards C1). Settings-source and state-file errors get their own
  subclass of `FakeClientError` instead of `FakeScriptError` (standards D1). UB-2's diff list also allows the report
  job's `if: always()` comment (standards D2).
- List matchers strip white space around each name (best-practice C1). The fake reads and writes hook stdio, the
  transcript and `resume_state.md` as UTF-8 (best-practice C4).
- AC-4.2's one-process oracle says how the order is shown (the conftest's impl runs before xdist's), or states the
  stub check as what it is (test-architect C1). AC-1.4 says how `transcript_tool_calls_since`'s offset is seeded
  (test-architect C3). Delete AC-1.8's "every path it makes is under `tmp_path`" (test-architect C4).
- UB-1 cites both the collection test and the guarded-load test (spec-review C1). AC-1.2's "one `result` last"
  excepts the fake's exit-2 refusals (spec-review C3). AC-2.3's events include `drain` (spec-review C4). AC-4.5's
  "each SHALL still fail…" applies to the collection test only (spec-review C5). D3 of the residuals: the Stop
  example of the hooks reference shows `background_tasks`/`session_crons` — use its shapes or say empty lists are the
  example's (spec-review D3).

## To Residuals (≤ 10 lines in total)

- Not modelled: Stop's missing-script rule; the user and local settings sources (best-practice C5).
- The `e2e` job sets no `timeout-minutes`, as no other `ci.yml` job does; a later `hang` scenario needs its own bound
  (devops C3).
- `actions/checkout@v4` and `setup-python@v5` run on Node 20 in every job of `ci.yml`, unchanged here
  (best-practice C7) — a findings-ledger row.

## Decision log

spec-review C6: the orchestrator records the design's choices as one entry (DL-004).
