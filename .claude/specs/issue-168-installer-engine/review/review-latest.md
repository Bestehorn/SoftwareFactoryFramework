# Review — latest (tasks iteration 01, over 5b8a97f, issue #168)

The design review closed at iteration 03 (A+B 0, TEST-READY; history in git and the lane `iteration-03.md` files).

Light panel (one dispatch): spec-review-agent NOT-CLEAN (0 A, 2 B); test-architect NOT-CLEAN (0 A, 1 B) —
NOT-TASKS-READY, coverage complete (55 criteria, 0 GAP). Deduplicated: spec-review B1 = test-architect B1.

Combined A+B after dedupe: 2.

Conductor notes, both upheld by both lanes: F.1 is the test of Requirement 11 (AC-11.1, AC-11.2, AC-11.3, AC-11.5);
the design's "depend on `errors.py` only" sentence is restated (spec-review C1).

## A/B to fix (the lane file is the text)

| id | lane source | site | defect |
|---|---|---|---|
| T1 (B) | spec-review B1 + test-architect B1 | task 1.5 | no task creates the empty `framework_installer/__init__.py`; `mypy src` fails |
| T2 (B) | spec-review B2 | tasks 1.4, 1.8; `## Final` | the `e2e` job, its test and `test/e2e/pytest.ini` belong to the final wave |

## C/D to apply in the same pass

- spec-review C1 (the design sentence, as proposed), C2 (the side-branch tag in `make_framework`), C3 (Wave 1 reruns
  D14's existing text test modules), C4 (accepted as written: no edit).
- test-architect C1 (each test loads the engine inside its own body, so a missing module is an assertion-level
  `FAILED`, and no `monkeypatch` argument on a `@given` test) and C2–C5, D1.

## Rejections

None.
