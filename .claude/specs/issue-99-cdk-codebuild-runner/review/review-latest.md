# Review — latest (design iterations 03–04, tasks iteration 01)

Design 03 (delta): security READY (1 C); devops NOT-READY, 1 B — with no token in either tree the refusal named the
run's worktree (DL-012). Design 04 (devops delta): DL-012 resolved; 1 new B — the non-repository example fails where
`tmp_path` lies inside a working tree (the scoped temp directory); applied as proposed, and the design is approved as
reviewed at the tier's cap (DL-013).

Tasks 01: test-architect NOT-READY (4 B), spec-review NOT-READY (1 B), 5 B → 5 causes, all applied as proposed:
T2.5's green run needs T2.6's `cdk.json`; T3.1's stub lacks the two names its `main` tests replace; T2.3's
`find_token_file` stub passed two of its own examples; T4.2's layout check reads only staged files; F.1 named a bare
`python`. Accepted C/D: one preamble rule "a test first asserts that what it reads exists"; Hypothesis files via
`tmp_path_factory`; T4.1 after T4.2–T4.5; wording of T1.2, T4.5; the wave-2 aws-cdk-lib note; security C1 (AC-6.6
replaces `find_token_file`). Not taken: spec-review C5 (moving `conftest.py` to T1.2 would make T1.1's tests depend on
a sibling task's file inside the wave). Residual (test-architect C4): AC-8.1's version markers are checked by
inspection only.

Next: tasks delta review 02 (test-architect) beside wave 1.
