# Review — design iteration 02 (delta) — consolidated

Lanes: spec-review READY, standards READY, best-practice READY, security READY, devops READY, test-architect
NOT-READY (0 A, 1 B) (`review/<lane>/iteration-02.md`). Iteration 01's R1–R7 are FIXED in every lane that owned
them. Verdict: NOT-READY (1 B).

## The one B and its accepted edit

- **R8 — `test_both_path_lookups_agree` cannot fail for a drifted copy** (test-architect B1). Accepted: its edit — the
  two lookups give the same answer, from that row's working directory, for each member of `HOOK_COMMANDS` and for
  `sh`, `only-cmd`, `only-relative` and `only-cwd`.

## C/D findings accepted (restatements only)

- test-architect C1: `test_a_damaging_write_is_restored_and_fails` also asserts, outside Windows, the restored file's
  `stat.S_IMODE` equals its mode before the write; the planted `config.lock` still exists afterwards.
- test-architect D1 and devops D1: "that directory (on Windows the venv's `Scripts/`)".
- security S2-C1 (best-practice's C is the same case): `_restore` step 4 gives the lock step 1 created mode `0o600`
  before removing it, so a read-only config on Windows leaves no read-only lock behind. best-practice's alternative
  (no chmod on Windows) is not taken: the restored file would lose its read-only flag.
- security S2-D1: "left unnamed only where the process is killed, or where removing the copy fails".
- standards C1: the mode is read and set through `Path.stat` and `Path.chmod`, as `_add_execute_bits` does.
- standards C2: the template's `path_lookup` docstring names its copy `find_command` and `test_both_path_lookups_agree`,
  as `chained_directory` names its copy.
- spec-review C1: `_write_config` step 1 removes a copy it created but could not fill, as `_write_atomically` does.
- spec-review C2: `_restore` step 4 closes the lock's descriptor before it removes the lock.
- spec-review D1: C4 names hooklib's `HOOK_INTERPRETERS`, of which `HOOK_COMMANDS` is the setup step's copy.

## Iteration 03

Delta review by the test-architect lane only: every other lane is READY and the edits above are test rows and
wording (DL-010).
