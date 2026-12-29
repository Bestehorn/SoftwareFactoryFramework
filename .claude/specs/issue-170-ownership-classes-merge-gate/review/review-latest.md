# Review — design iteration 02 (delta aggregate)

Six lanes, delta review, dispatched in parallel on `requirements.md` (21,306 B) and `design.md` (66,641 B). Every
iteration-01 A and B finding is closed in every lane. Verdict: NOT-READY.

| Lane | A | B | Verdict |
|---|---|---|---|
| spec-review-agent | 0 | 1 | NOT-READY |
| test-architect | 0 | 2 | NOT-READY |
| standards-reviewer | 0 | 2 | NOT-READY |
| best-practice-reviewer | 0 | 0 | READY |
| security-reviewer | 0 | 0 | READY |
| devops-iac-reviewer | 0 | 0 | READY |

The lanes raise A+B = 5. They come down to 4 distinct defects, because spec-review NB1 is test-architect N1.

## Distinct material defects

1. **AC-4.2's `apply` clause has no test** (spec NB1, test N1). Add `test_apply_leaves_a_customised_structured_file`:
   a tailored `## Always` section in `CLAUDE.md` and a non-JSON `.claude/settings.json`, both left byte-for-byte and
   listed in `left_to_merge`.
2. **No case tells the highest-numbered Kiro backup apart** (test N2). The tolerant tests use `.bak.1` only. Add
   cases with `.bak.1`, `.bak.9` and `.bak.10` to both tolerant tests, so a text sort or a fixed `.bak.1` fails.
3. **The gate's reftable HEAD read re-implements `hooklib._git_bytes`** (standards N1). Call the library helper and
   read its exit status, instead of the gate's own `subprocess.run`.
4. **`structured.py` copies the dispatcher recognition from `hooks.py`, unpinned** (standards N2). Add a pin test in
   `test/test_framework_entries.py` that the copy equals `hooks.LAUNCHER` / `hooks.DISPATCHER_PATHS`, or import them.

## C findings to apply in the same pass (restate or remove; never add scope)

- Drop `--short` from the `git symbolic-ref` call (best-practice N-C1).
- AC-1.2 still reclasses an owned structured file as `structured`; restate it (spec NC1).
- The `native-tools-over-shell.md` sentence this change makes false: restate its route (standards N3).
- Load the contract test's engine with `fx.load_installer(monkeypatch=...)` (test N3).
- `test_category_table_per_class`'s oracle restates D5's precedence as well as its table (test N4).
- The AC-4.1/4.2 property draws some copy entries from the target's, equal and altered (test N5).
- The shipped gate test loads from its own hooks directory, as `test_dispatcher.py` does (devops N1).
- The Rollback bullet: restate it for #171's `apply --rollback`, and fold the "a rollback across this release
  removes the recorded framework entries" note into the existing #171 Residual line (devops N2).
- The Deployment bullet names the dispatcher's start on every write-tool call (devops C1, partial).
