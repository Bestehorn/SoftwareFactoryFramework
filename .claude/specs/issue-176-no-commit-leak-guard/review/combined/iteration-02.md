# Combined review — issue-176 `change.md`, iteration 02 (tier S, delta, all lenses)

Read from git objects at 3dc47f9: `change.md`, the diff d8ff4ba..3dc47f9, and the code and tests it names.

## Iteration-01 findings

| Id | Status | Evidence |
|---|---|---|
| A1 | resolved | Tests § AC-5 edits the pre-push cases of the two rows; UB-3 keeps "the other #179 rows, unedited". In `test/test_git_hooks.py`, `World.run_fed` starts a no-commit `pre-push` only in those two rows. Every other no-commit pre-push row is built by `World.no_commit_checkout`, whose `exclude` writes the anchored `EXCLUDED_ENTRIES` (`/venv/`, `/scripts/`), and pushes empty commits through git. The e2e world runs `install_mode.py exclude` with four anchored entries (`EXCLUDED_ENTRIES`) and its push carries `README.md` and `module.py`. AC-5's exclude clause and AC-1 turn none of them red. |
| B1 | resolved | Tests § AC-3 names the four rows through iteration-01 B1; AC-3 puts the new line after the `core.hooksPath` line. They are the only no-commit setup rows that count printed lines; the `--session-start` rows (e2e `STEP_SESSION_START` included) print nothing new (UB-1). |
| B2 | resolved | Files and T-6 name `RULE_8_TEXT`. `test/test_install_mode_texts.py` `DIVERGING_STEPS` checks the Part 2.3 and items 3, 5a rows by phrases that T-6's addition keeps. |
| C1 | resolved; see B1 below | Terms "(unset is false)"; AC-5's parenthetical. |
| C2 | resolved; see D2 | AC-3 names `remote.<name>.push` and the worktree scope. |
| C3 | resolved | Terms § Pushed line: last three fields, 40 or 64 lowercase hex. |
| C4 | resolved | AC-1 tests assert the remedy line. |
| C5 | resolved | The Tests preamble names `World.run_fed`. |
| C6 | resolved | T-1 owns `test/git_hook_stubs.py`. |
| C7 | resolved | Files: held to the answers of `whole_lines` and `_named_path`. |
| C8 | resolved | Tests § UB-3: V-A1 for a push. |
| C9 | resolved | Residuals: the unanchored or glob line. |
| D1 | n/a | No spec edit was owed. |

## New findings

### B1 — AC-5's "an absent object is an answer" exempts the local oid that AC-5's own test refuses
Severity: B
Location: change.md § AC-5; § Tests (AC-5); § Terms (New commit); § AC-2
Defect: The C1 restatement makes every absent object "an answer, not a failure". So a pushed line whose local oid the clone lacks is not a failed query, it reaches no new commit, and AC-2 sends it on to the chained hook. But Tests § AC-5 "a local oid the clone lacks" asserts exit 1, and no criterion requires that exit.
Material-because: AC-5 and AC-2 are contradicted by AC-5's test row, so either that row's oracle or the criteria as written must break.
Proposed-edit: AC-5: replace "(an absent object or path is an answer" with "(an absent remote oid or path is an answer".
Evidence: The only object whose absence is a normal answer is the remote oid, which Terms § Held and § New commit count "where the clone has it as a commit". Git writes only local oids it has (iteration-01 C5), so the edit changes no real push.

### C1 — the A1 edit leaves open whether the no-commit pre-push keeps its larger-than-a-pipe-buffer input
Location: change.md § Tests (AC-5, the sentence on the iteration-01 A1 rows)
Defect: `test_no_commit_hooks_pass_their_standard_input_byte_for_byte` feeds `pre-push` "an input larger than a pipe buffer" (`STDIN_BYTES`), and it is the only row that writes that much to a chained hook (`GitHook.chain`, `data`). The restated sentence fixes the content, pushed lines of held commits, but not the size. If the size goes, #179 AC-2.2's large input for the no-commit push goes untested. If it stays, the row feeds tens of thousands of pushed lines, so the guard's git starts per push decide whether the row ends within `wait_bounded`'s `CHILD_TIMEOUT_SECONDS`.
Proposed-edit: "… feed pushed lines of commits the checkout holds, the byte-for-byte row still over a pipe buffer of them; their pre-commit cases are unedited."

### D1 — UB-1's second clause reads as covering every `setup_hooks.py` run
Location: change.md § UB-1
Defect: "`setup_hooks.py`, and `--session-start` in either mode, SHALL CONTINUE TO leave `push.default` as it is" can be read as every `setup_hooks.py` run, which AC-3's no-commit write contradicts. The Tests line ("committed setup … rows") shows that the committed install is meant.
Proposed-edit: "`setup_hooks.py` there, and `--session-start` in either mode, SHALL CONTINUE TO leave `push.default` as it is."

### D2 — AC-3's exceptions omit `--all`, `--mirror` and `--tags`
Location: change.md § AC-3
Defect: git-scm git-push ranks "the <refspec> argument(s) … or the `--all`, `--mirror`, or `--tags` options" above `remote.<name>.push` and `push.default`. `git push --all` has no refspec and succeeds under `nothing`, yet the two exceptions AC-3 names read as the whole list. The test, a plain `git push`, is unaffected.
Proposed-edit: "A `git push` with no argument, where no `remote.<name>.push` or worktree-scope `push.default` applies, SHALL then fail."

Cap: these four edits add about 60 bytes to a file at 7,995 of 8,000, so the same pass cuts as much: delete "Decisions: DL-001 to DL-008." from the Ask and the line "Operator, this run.", and shorten "(review iteration-01 B1 names them)" to "(iteration-01 B1)".

Verdict: NOT-READY (0 A, 1 B)
