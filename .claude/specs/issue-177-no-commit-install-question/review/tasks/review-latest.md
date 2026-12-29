# Tasks review — latest consolidation

Iteration 01 (tasks commit 002f809). The lane files are `standards-iteration-01.md` and `test-architect-iteration-01.md`.

| Lane | A | B | C | D | Verdict |
|---|---|---|---|---|---|
| standards | 0 | 0 | 3 | 0 | CLEAN |
| test-architect | 0 | 1 | 3 | 0 | NOT-READY |

The conductor applied every finding using each lane's own proposed text.

Test-architect:
- **B1:** T1 registers the by-path module under a name of its own in `sys.modules` for each test (`Clone` is a dataclass), as `load_by_path` does.
- **C1:** AC-5.3's outside-git directory uses `GIT_CEILING_DIRECTORIES`.
- **C2:** the property runs with `@settings(deadline=None)`.
- **C3:** wave 2's green run follows `git add` and also reads `test_setup_prompts_gitignore.py`.

Standards:
- **C1:** T9 covers `post-activity.md` items 4 and 5.
- **C2:** wave 1's green run adds `test/cdk/test_boundaries.py`, and wave 2's adds the gitignore reader.
- **C3:** T9 posts the disclosure residual on #172.

**Tasks APPROVED as reviewed at iteration 01.** The only material finding, B1, was fixed with the text its lane proposed, and the edit adds no task, file or criterion. A second iteration would only re-read that sentence, so implementation starts with wave 1.
