# Review — latest (design iteration 02, delta over a2c6c0d, issue #168)

Panel (6 lanes, one dispatch): spec-review-agent CLEAN; test-architect NOT-CLEAN (0 A, 1 B), NOT-TEST-READY (54 OK,
1 GAP: AC-1.1); standards-reviewer CLEAN; best-practice-reviewer CLEAN; security-reviewer CLEAN; devops-iac-reviewer
CLEAN. Every iteration-01 A/B (F1–F7) is confirmed fixed by the lane that raised it.

Combined A+B: 1 (0 A, 1 B).

## A/B to fix (the lane file is the text)

| id | lane source | site | defect |
|---|---|---|---|
| G1 (B) | test-architect B4 | Testing Strategy "Shipped layout"; AC-1.1 | the `shared` row set, its `group` and `executable` values have no oracle |

## C/D to apply in the same pass (restate, tighten, delete; never add a requirement)

Deduplicated: security C1 = devops C1 = spec-review C2; best-practice BP2-1 = spec-review C1 (with test-architect C8);
best-practice BP2-3 = spec-review C4 second half; spec-review C3 = test-architect C9; spec-review C4 first half =
test-architect C10.

- Rejected-fetch contradiction (Operability vs Security, The cache): take devops C1's replacement sentence.
- `<source>` replacement also covers `Path.resolve().as_posix()` (BP2-1); AC-10.1's check uses a failure that prints
  the source — a fetch from a source path that does not exist (test-architect C8).
- Directory junctions (BP2-2): the existing symlink refusal also refuses a path part whose reparse tag is
  `stat.IO_REPARSE_TAG_MOUNT_POINT`; no new verb or requirement.
- End-to-end commits reuse the commit options of the helper in `test_framework_update_check_e2e.py` (BP2-3); the
  Claude-only project commits `config/framework.json` before `git worktree add` (C10); `sha256sum --check` runs right
  after `install` (C9).
- standards C1 (quote the full `logging.basicConfig(level=logging.INFO, format="%(message)s")`), C2 (cite
  `framework_update_issue.GitRunner.check`).
- test-architect C11 (an AC-5.3 example with an untracked file), C12 (a `read_lock` refusal example), D1, D2.

## Rejections

None.

## Coverage (test-architect)

54 OK, 1 GAP: AC-1.1 (G1).
