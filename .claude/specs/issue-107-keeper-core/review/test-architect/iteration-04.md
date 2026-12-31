# Test architect - design iteration 04 (delta af6efb5..ecddf47) - issue #107

## Iteration-03 findings, re-judged
- B1 resolved. The mutation P-4.1 now catches is the in-place truncate-and-rewrite keeper. On the first tick it opens `events.jsonl` for writing in step 6 and gets `PermissionError`. It writes no `rebuilt` record, and the next tick finds the test's lines readable and rebuilds nothing. So "the `rebuilt` record's `cause`" and "exactly the one `rebuilt` record and none of the lines the test wrote" both fail. The DL-020 appender fails the same way. D10's technique passes because its temporary file is another path and `os.replace` renames without opening the destination.
- C1 applied as proposed. A loader that checks only `supervisor.py` picks the `.claude/hooks` that lacks `hooklib.py`. Its `hooklib` then resolves elsewhere on `sys.path` and is reported foreign, so it fails "loads from `.kiro/hooks-bin`".
- C2 applied as proposed, through its `monkeypatch` branch.

## Spec-review edits
- P-2.6 observe stages: no gap. D9 never holds an observe stage, so the second stage's `not-started` comes from the abandonment alone, as AC-2.6 requires.
- D9 "present and readable": restates D10 step 3. No criterion or oracle changes.
- D10 step 6 "as one line": no gap. C1 tightens the oracle that covers it.

### C
- C1: P-4.1's "holds exactly the one `rebuilt` record" lets a test parse the whole file as one JSON document. Such a test accepts the indented record that D10 step 6 now excludes. Restate the oracle as: "`events.jsonl` holds exactly one line, the `rebuilt` record, and none of the lines the test wrote".
- C2: P-5.2's "restore `sys.modules` ... through `monkeypatch`" is not met by `monkeypatch.delitem` for a name that is not cached. That call records nothing for an absent name (`_pytest/monkeypatch.py` `delitem`: `if name not in dic: if raising: raise KeyError(name)`). So if `supervisor` is not cached before the case, the copy's module stays cached. A later product-layout `installed_hooks.load` in the same worker then sees its `__file__` under that `tmp_path` and raises `HooksImportError`: a red run with no defect. Restate it as: "restore `sys.modules`, a name absent before included, and `sys.path` through `monkeypatch`".

## Coverage
| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | P-1.1 | COVERED |
| AC-1.2 | P-1.2, P-2.8 | COVERED |
| AC-1.3 | P-1.3 | COVERED |
| AC-1.4 | P-1.4 | COVERED |
| AC-1.5 | P-1.4, P-1.5 | COVERED |
| AC-2.1 | P-2.1 | COVERED |
| AC-2.2 | P-2.2 | COVERED |
| AC-2.3 | P-2.3 | COVERED |
| AC-2.4 | P-2.4 | COVERED |
| AC-2.5 | P-2.5 | COVERED |
| AC-2.6 | P-2.6 | COVERED |
| AC-2.7 | P-2.7, e2e | COVERED |
| AC-2.8 | P-2.8, e2e | COVERED |
| AC-2.9 | P-2.9 | COVERED |
| AC-3.1 | P-3.1/3.3, P-3.2 | COVERED |
| AC-3.2 | P-3.2 | COVERED |
| AC-3.3 | P-3.1/3.3 | COVERED |
| AC-3.4 | P-3.4 | COVERED |
| AC-4.1 | P-4.1 | COVERED |
| AC-4.2 | P-4.2, P-5.5 | COVERED |
| AC-4.3 | P-4.3 | COVERED |
| AC-4.4 | P-4.4 | COVERED |
| AC-5.1 | P-5.1 | COVERED |
| AC-5.2 | P-5.2 | COVERED |
| AC-5.3 | P-5.3 | COVERED |
| AC-5.4 | P-5.4 | COVERED |
| AC-5.5 | P-5.5, P-5.1 | COVERED |
| AC-5.6 | P-5.6 | COVERED |
| AC-5.7 | `e2e_keeper.py`, ci.yml job `e2e` | COVERED |
| AC-5.8 | P-5.8 | COVERED |
| UB-1 | P-UB-1..3 | COVERED |
| UB-2 | P-UB-1..3 | COVERED |
| UB-3 | P-UB-1..3 | COVERED |
| UB-4 | P-UB-4 | COVERED |
| UB-5 | P-UB-5 | COVERED |
| UB-6 | P-UB-6 | COVERED |

Counts: 0 A, 0 B, 2 C, 0 D; 36 COVERED, 0 GAP.
Verdict: READY
