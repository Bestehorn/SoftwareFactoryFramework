# Design review — latest consolidation

Iteration 01 (spec commit c37e723), five lanes. Lane files: `standards/iteration-01.md`,
`test-architect/iteration-01.md`, `best-practice/iteration-01.md`, `security/iteration-01.md`, `devops/iteration-01.md`.

| Lane | A | B | C | D | Verdict |
|---|---|---|---|---|---|
| standards | 0 | 1 | 3 | 0 | NOT-CLEAN |
| test-architect | 0 | 4 | 3 | 0 | NOT-READY |
| best-practice | 1 | 1 | 3 | 0 | NOT-CLEAN |
| security | 0 | 1 | 3 | 1 | NOT-CLEAN |
| devops | 0 | 0 | 2 | 0 | CLEAN |

Material findings: 1 A + 7 B across 4 lanes, which come down to 6 root causes.

1. **A `!` re-include in a tracked `.gitignore` beats `info/exclude`.** Best-practice A1 and security B1 are the same cause. The fix: a file setup created that `git status --porcelain` still lists once its entry is present is deleted and reported as skipped, the way a tracked path is. This applies to D4, D8 checklist item 16 and Security Considerations.
2. **Part 3's Kiro-standard lines hide the target's own directories** (best-practice B1). Write only the lines that match what setup and its tools create.
3. **Code is reimplemented instead of imported** (standards B1). Import `framework_update_check.common_git_dir` and `RELEASE_TAG_RE`. Drop the pinning-test property, and add the imported scripts to the files the end-to-end check places.
4. **Test oracles are weak or wrong** (test-architect B1, B2, B3):
   - add a Rule 7 export-location text test;
   - correct the AC-2.2 property oracle;
   - use `check-ignore -v` with the clone's exclude file as the source and an empty `core.excludesFile`, one path per call (best-practice C2).
5. **No text test pins Rule 8's `exclude`-before-write sentence or item 16's re-check** (test-architect B4).
6. **Restatements from the C findings, all applied with this batch because they are wording:**
   - Standards C1: use the module's own `_emit`.
   - Standards C2: the Kiro install gets the script, so add the D1 sentence.
   - Standards C3: Part 11 items 5a, 6 and 7 in the no-commit mode.
   - Devops C1: the fixture's git identity comes through `run_bounded` and `UpdateProject.identity`.
   - Devops C2: a non-zero exit from `get` stops setup before any write.
   - Security C1: name the merge into `CLAUDE.local.md` in D3.
   - Security C2: marker fields are matched with `fullmatch`.
   - Security C3: the staging export goes in a fresh private directory.
   - Security D1: `credentials/*`.
   - Best-practice C1: a whole line is defined with the CR before the LF dropped.
   - Best-practice C3: refuse a backslash, as part of the existing refusal list.
   - Test-architect C1, C2 and C3: a mixed-entry call; Rule 8 applies in the no-commit mode only; the end-to-end world is built inside the test bodies.

Moved to Residuals: devops C3. The first promotion maps `src/payload/test/test_install_mode.py` into `test/`, and the manifest is toolchain, so this belongs to the `framework-update-*` branch.

Next: the author applies all of the above in one pass. Iteration 02 is a delta review by the standards, test-architect, best-practice and security lanes. Devops is CLEAN and is not re-run.

## Iteration 02 (delta c37e723..a5e4ad0)

| Lane | A | B | C | D | Verdict |
|---|---|---|---|---|---|
| standards | 0 | 0 | 2 | 0 | CLEAN |
| test-architect | 0 | 1 | 6 | 0 | NOT-READY |
| best-practice | 0 | 0 | 3 | 1 | CLEAN |
| security | 0 | 0 | 1 | 0 | CLEAN |

Every iteration-01 finding is RESOLVED in every lane. There is 1 material finding, test-architect B1: no text test reads item 16's delete branch (DL-014). The fix is that AC-2.4's text test also requires item 16 to hold `.gitignore`, `re-included`, `deletes` and "Files preserved / merged".

These C and D findings are applied with it, because they are wording or tests of criteria the spec already has:
- **Item 16 and the AC-2.4 text** use `git status --porcelain --untracked-files=all`. Three lanes raised this: security C1, best-practice C4 and test-architect B1's context.
- **The staging directory.** `tempfile.mkdtemp` takes a `dir` outside the target's working tree, because `TMPDIR` may point inside an installed target. Standards C5 and best-practice C6 raised it.
- **The marker's date field** is the one `framework_update_check.CALENDAR_DATE_RE` fully matches (standards C4).
- **Test-architect C1:** Rule 8's Rule 1 row is restated to match item 16, which writes the file and then deletes it.
- **Test-architect C2:** D3's whole-line definition follows git (a final line without a line feed counts), and the AC-2.2 property's inputs include CRLF lines.
- **Test-architect C3:** a unit test makes the exclude write fail and checks that neither the marker nor `CLAUDE.local.md` is left behind.
- **Test-architect C4:** a test checks that the left-out Part 3 lines are absent.
- **Test-architect C5:** a trailing-character field is refused, and a refused line leaves the exclude file untouched.
- **Test-architect C6:** a text test reads the Part 8.1 merge wording.
- **Best-practice C5:** the end-to-end source check uses `check-ignore -v -z`, joins the source to the repository root, and compares with `Path.samefile`.
- **Best-practice D1:** Security Considerations says a file whose parent directory is excluded cannot be re-included.

Next: the author applies this batch. Iteration 03 re-runs the test-architect lane only. Every other lane is CLEAN, and a lane that is CLEAN is not re-run unless the revision touches its subject.

## Iteration 03 (delta a5e4ad0..a85338a), test-architect only

Test-architect: 0 A, 0 B, 2 C, 0 D, TEST-READY. Every iteration-02 finding is RESOLVED, and all 14 criteria are COVERED.

The conductor applied both C findings as the lane worded them:
- **C1:** AC-2.1 uses `git status --porcelain --untracked-files=all`, both in its precondition and in its E2E oracle, in requirements.md and design.md.
- **C2:** AC-1.1's Rule 7 text clause also names `tempfile.mkdtemp` and `gettempdir`.

**Design APPROVED at iteration 03.** All five lanes are CLEAN: standards, security and best-practice at 02, devops at 01, test-architect at 03. Next: tasks.md.
