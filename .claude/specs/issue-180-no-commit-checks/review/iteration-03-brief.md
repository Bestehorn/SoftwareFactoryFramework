# Design review iteration 03 — delta brief (issue #180)

At iteration 02, standards was READY. Five lanes raised 12 B findings with 8 root causes between them: spec-review, test-architect, best-practice, security and devops.

1. `bandit[toml]` was unquoted.
2. An empty `.bandit` `exclude` made bandit exclude every file.
3. Exit 3 was mapped across batches, not per command.
4. The committed install's exit 3 had no test.
5. There was no exact argv for the `--coverage` form.
6. `DIVERGING_STEPS` did not check `addopts`.
7. The planted secret's kind was open (a network-verified detector), the baseline version had no lower bound, and the fixture tripped this repository's scan.
8. mypy follows a target's import into a hidden framework module.

The revision restates each one in place:

1. `"bandit[toml]"` is quoted in the Part 4 row, in the SKIP reason and in the test.
2. D3 uses only a non-empty `exclude`, and there is a test case with an empty `exclude =`.
3. D5 maps exit 3 to 0 per command, before the first non-zero code is kept. A test over `long_file_list()` where batches answer 3 then 1 gives FAIL.
4. A test in the UB-2 row checks that the committed install's exit 3 gives FAIL.
5. The argv with `--coverage` equals the argv without it.
6. The Part 11 step checks `addopts`.
7. A `password = <value>` line, found by `KeywordDetector`, which sends no request. The baseline version is at least 1.1.0 and below the installed one, and the hash is computed at run time.
8. Per DL-013, AC-2.3 reads "SHALL be run on no framework file", D4 states mypy's import-following, and a Residuals line records it.

The C items applied include one change for the security lane to judge: D2 now leaves a tracked file the operator marked hidden out of the secret scan, to match the Glossary's "target's source" and the restated AC-2.3 (spec-review C2 as revised by the author).

`run_tests.py` and the coverage note now write through a module logger's `warning`.

Re-dispatched: spec-review, test-architect, best-practice, security, devops.
