# Design review iteration 04 — delta brief (issue #180)

At iteration 03, spec-review, best-practice and devops were READY, as standards had been at iteration 02. Two B findings remained:

- Security B1: the secret scan left out a tracked non-framework file that the exclude file names.
- Test-architect N5: nothing exercised the "below a hidden directory" branch.

The revision applies security's proposed edit. The secret scan now leaves out only a tracked framework file, and scans a tracked hidden file of any other kind, as the committed install does. The edit covers D2, the D5 `detect-secrets` row, the Glossary's "Target's source" and the Residuals line.

`test_target_halves_exclude_every_hidden_path_under_their_paths` now asserts that a hidden `.py` file and a `.py` below a hidden directory are left out of the detect-secrets list, and a hidden `.env` is in it.

The C and D items applied:

- test-architect C1: the warning is read from `streams.err + caplog.text`, its level is asserted, and the refusal reason comes from `SystemExit.code`.
- test-architect C2: the Part 4 step names the quoted `"bandit[toml]"`.
- spec-review D1–D3 and best-practice D1: Requirement 3's story, and D4's `follow_imports` condition.

This is the last design iteration the tier allows. Re-dispatched: security and test-architect.
