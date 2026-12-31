# Review — issue #169, design iteration 01 (commit ae96cbe)

| Lane | Verdict | A | B |
|---|---|---|---|
| spec-review | NOT-READY | 0 | 1 |
| test-architect | NOT-READY | 0 | 4 |
| standards | NOT-READY | 0 | 3 |
| devops | NOT-READY | 0 | 2 |
| best-practice | READY | 0 | 0 |
| security | READY | 0 | 0 |

The ten A/B findings come from seven root causes:

1. **D7 error mapping.** `UpdateCheckError` and `SettingsError` are not `InstallerError`s, and `set_value` does not write through `FileWriter`. Findings: standards B1; spec-review C2, C3; security SEC-C4.
2. **D1 step 4 copies a private check.** It should reuse a public `refuse_beside_old_files`. Finding: standards B2.
3. **D5 placement.** `with_bases` in `release.py` creates a circular import, and the marker-commit rule is written twice. Findings: standards B3; spec-review C1; security SEC-C2 (the `required_commit` output).
4. **D12 step 3 records an overlay by hand.** That breaks offline verify and PR B. Finding: spec-review B1.
5. **Test oracles and fixtures are too weak.** Findings: test-architect B1 (seeded and tolerant differ), B2 (side tag ordered before the target), B3 (the key is written, mode `off`), B4 (literal E2E oracles), and C1, C2.
6. **The E2E misses the real path.** It does not run the engine from the checkout on a project without engine files, and it does not cover a PR B at the same release. Findings: devops B1, C1.
7. **The undo order after PR B.** Finding: devops B2.

The revision takes every A/B finding and the cheap C/D ones. It restates or removes text and adds no requirement. The scope is frozen at the issue's ACs.
