# Standards review — VERIFY iteration 02 (delta) — issue #100

Scope: part 1 `d602260..fccc90b` (0be27b4, fccc90b); part 2 `44a59b8..563b40a -- docs/` (563b40a; 6ddbdbd is the
merge of part 1). The code was judged from `git show fccc90b:<path>`, not from the working copy.

## Earlier findings

- **STD-V-B1: resolved.** Every site in the proposed edit now names its arguments at fccc90b:
  - `land` passes `number=`/`url=` to `after_red_train`.
  - `after_red_train` calls `self.s.label(key="retried_label")`.
  - `overlap_exempt` and `_refuse_exempt_paths` make three `split(sep=PATH_SEPARATOR)` calls.
  - The `report.say(text=...)` calls are in `_finish_solo` (one), `_judge_solo` (four) and `_choose` (four).
  - `batch_and_index` calls `rsplit(sep=TRAIN_INDEX_SEPARATOR, maxsplit=2)`.

  The positional `report.say(f...)` and `self.s.label("...")` calls left in the module at fccc90b all blame to commits
  outside `16bc11a..fccc90b` (5a18930, 71fb48d, 5822fe4). Blame does put the `_return_issue(...)` and `_do(...)` lines
  of `after_red_train` on 157738a. Their text is the same as the base 16bc11a, so this change did not edit those calls:
  git only realigned the hunk. The `_do` varargs stay as the proposed edit allowed.
- **STD-V-C1: resolved.** DL-012 follows DL-011 and has the §2 schema. Its evidence cites
  `GitHubAPI.queued_prs` and `Steward.eligibility`, both present at fccc90b. A later row with the same subject,
  'merge_steward queue list', names `#100 DL-012; review/devops/verify-01.md OPS-V1-C1`.

## The delta against the project rules

- **Named parameters (coding-standards rule 4).** All new calls in the test rows name their arguments:
  - `load_refusal`, `ms.load_settings`, `make_world`, `world.pr`, `listed_prs`, `world.trailer`
  - `world.host.labels_of`, `on_its_retry`, `world.set_train`, `SteppingClock(start=)`
  - `dt.timedelta(seconds=/minutes=)`, `monkeypatch.setattr`

  The only positional calls are to builtins that take no keywords (`isinstance`, `str`, `float`).
  `SteppingClock.__init__` is keyword-only.
- **Constants (rule 1).** The steward settings key goes through the new `PARALLEL_TRAINS`, and the refusal texts
  through `ACCESSOR_LIST_REFUSAL`, `STEWARD_LIST_REFUSAL` and `NO_LIST_REFUSALS`. The other new constants are
  `BARE_STRING_EXEMPT_SET` and `SECONDS_PER_MINUTE`. `world.host.issues[101]` is the module's own convention: 31 uses
  at d602260.
- **120 columns and lint.** `ruff check` and `ruff format --check`, run from stdin with no cache on both files at
  fccc90b, print "All checks passed!" and exit 0. The test module's widest line is 120. The steward module's one line
  over 120 is `verdict` (5e4b614), outside this change. The delta rewrapped its two longer `say` calls to stay within
  120.
- **Ledger.** The two new rows are 207 and 229 bytes. Each has the six cells `| date | subject | finding | evidence |
  why | status |` that `ledger_add` in `scripts/memory_compile.py` writes, and each has status `open`.
- **Placement.** The delivery sentence is in the product file `clients/common/docs/delivery.md`, not in
  `.claude/docs/`. `docs/forge-suite.md` is a project doc. 563b40a touches only that file and its evidence capture.
  Between fccc90b and 563b40a, `src/`, `clients/`, the ledger and the decision log are identical.
- **Attribution.** The commits of `d602260..fccc90b` and `44a59b8..563b40a` carry no trailer and no tool name. Their
  subjects are imperative and at most 72 characters; 6ddbdbd is the default merge subject.

CLEAN

A: 0, B: 0, C: 0, D: 0
Verdict: READY
