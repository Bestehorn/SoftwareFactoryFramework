# Q&A log — issue #79

The interview was skipped: the prompt is derived from issue #79. One question was put to the operator at the start of
the backlog run; the other two were settled without asking (reversible).

## Q1 (asked 2026-12-04, issue comment 7420811770; refinement comment 7420983606)

Should `call` refuse the destructive records outright, or allow an override?
1. Refuse outright; the forge tests delete their throwaway repositories through the wrapper's Python package, not the
   command line (Recommended): no command-line path can delete a repository.
2. Refuse unless `--allow-destructive <reason>` is given: the tests pass the flag, but any agent can write it too.
3. Refuse outright and add a verb that deletes only `sff-test-*` repositories: ships a test-only delete to every
   project.

Refinement (comment 7420983606): option 1 keeps the teardown unchanged — `call` refuses the class outright, except a
wrapper started with the test marker may send a class record whose target repository (GitHub `--path owner/repo`,
GitLab `--path id`) is an `sff-test-*` one.

Answer (operator, 2026-12-07, relayed by the session that started the run; issue comment 7478618234):

> Refuse outright (Recommended)

## Q2, Q3 — decided, not asked (comment 7420811770)

Q2: refused per member. Q3: `git/delete-ref` in the class; GitLab token revoke/rotate records out.
