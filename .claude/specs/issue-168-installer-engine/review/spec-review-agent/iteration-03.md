# spec-review-agent — design review iteration 03 (delta a2c6c0d..b1c8cb4, issue #168)

## Iteration-02 A/B

None (iteration 02 was CLEAN).

## New findings

### C1 — AC-2.2's `../x` example can pass without `checked_path` being consulted
Severity: C
Location: design.md § Correctness Properties AC-2.2; § Lock and checksum file (`read_lock`)
Defect: `read_lock` refuses both a key mismatch and a `checked_path` refusal. The example says only "a lock whose
`files` key is `../x`". A fixture whose checksum file has no `../x` line is refused by the mismatch rule, so the
example passes even when the `checked_path` rule is missing.
Proposed-edit: "`read_lock` refuses an extra or a missing line, and a lock whose `files` key and checksum line are
both `../x`."

### D1 — `snapshot` sentence reads as one map with an unclear "or"
Severity: D
Location: design.md § Testing Strategy, `framework_installer_fixtures.py` `snapshot(root)`
Defect: "mapping each path outside `.git/` to its bytes, or with `.git/`, except `.git/framework-cache.git/`" names
two variants without saying how a test picks one.
Proposed-edit: "`snapshot(root)`, mapping each path outside `.git/` to its bytes, and a variant that also maps
`.git/` except `.git/framework-cache.git/` (AC-1.4);"

### D2 — D6's steward row gives bare file names, and D6 is now the literal oracle
Severity: D
Location: design.md § D6 table, row `shared, group steward`; § Testing Strategy "Shipped layout"
Defect: every other `shared` row names full release paths, but this row gives `merge_steward.py`,
`test_merge_steward.py` and `test_wrapper_delivery.py`. G1's check makes "exactly D6's `shared` rows" the test's
literal.
Proposed-edit: "`src/payload/scripts/merge_steward.py` → `scripts/`; `src/payload/test/{test_merge_steward,
test_wrapper_delivery}.py` → `test/`".

CLEAN
