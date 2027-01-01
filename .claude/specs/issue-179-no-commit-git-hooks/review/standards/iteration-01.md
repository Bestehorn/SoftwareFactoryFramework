# Standards review — iteration 01 — issue #179 (`requirements.md`, `design.md` at 3e8301c)

### B1 — A failed hook copy or chain-record write escapes the module's error class, so session start fails silently
Severity: B
Location: design.md § C4 step 3.2 and the `write_chain` paragraph; § C5 step 3.3
Defect: The design names no error class for a failure of the `framework-hooks` directory, the `shutil.copyfile` copies
or `write_chain`, while `setup_hooks.py` maps every OS failure to `SetupHooksError` (`_add_execute_bits`,
`baseline_missing`, `recorded_mode`, `LocalGit.run`) and both of its forms catch `SetupHooksError` only.
Material-because: wrong-behaviour — a bare `OSError` from `write_chain` in `_repair_no_commit` escapes `session_start`'s
`except SetupHooksError`, the child exits 1 with a traceback on standard error only, and `gate_git_hooks.run` hands on
just the child's standard output for status 1, so the session starts with the framework hooks off and no line (AC-5.3's
one failure line); also unmaintainable-by-rule `coding-standards.md` (rules 5 and 6).
Proposed-edit: In § C4 step 3.2 replace "A copy that fails raises, naming the path." with "A directory or copy that
fails raises `SetupHooksError` naming the path and `_reason(error=error)`, as `_add_execute_bits` does." At the end of
the `write_chain` paragraph add: "An `OSError` of the write or the move raises `SetupHooksError` naming the record, so
the command line writes the reason on standard error and `--session-start` prints `SESSION_FAILED` (AC-5.3)."

### C1 — `_enable_no_commit` is called with positional arguments
Severity: C
Location: design.md § C4 step 3
Defect: "`_enable_no_commit(root, common, git, source)`" is the one call of the design without named parameters
(`coding-standards.md` rule 4), and its `source` is the `hook_source` of `enable`.
Proposed-edit: "`_enable_no_commit(root=root, common=common, git=git, source=hook_source)`".

### C2 — `write_chain` states less than the write it says it follows
Severity: C
Location: design.md § C4, the `write_chain` paragraph
Defect: It writes "as `install_mode` writes its record", and `install_mode.record_mode` writes through
`framework_settings.write_atomically`: a `tempfile.mkstemp` file beside the target, removed when the write fails, and an
`os.replace` retried on `PermissionError` because Windows refuses the replace while another process holds the target
open (`framework_settings._replace`, CPython issue 90161). Every framework hook of every worktree opens the chain
record, and `setup_hooks.py` cannot import the helper (its docstring: no sibling import). The design states neither the
clean-up nor the retry.
Proposed-edit: Replace "It writes a temporary file in `common` and moves it into place with `os.replace`
(docs.python.org, `os.replace`)." with "It writes as `framework_settings.write_atomically` writes, in its own copy: a
`tempfile.mkstemp` file in `common`, removed when the write or the move fails, moved into place with `os.replace`,
which is retried on `PermissionError` as `framework_settings._replace` retries it."

### C3 — Docstring and help texts that the change makes false are missing from the edit list
Severity: C
Location: design.md § C4 (the module docstring sentence); § C5 (`gate_git_hooks.py`)
Defect: The design lists the docstring edits but leaves these texts, each false for a no-commit install after the
change: in `setup_hooks.py`, the USAGE clause "on a no-commit install it writes nothing and says so" (AC-1.7 contradicts
it), the FILES entry "a "mode" of "no-commit" leaves core.hooksPath untouched at every scope", and the module's first
line and `_parser`'s description ("the tracked hooks in .githooks"); in `gate_git_hooks.py`, the first sentence ("at
the tracked hooks in ``.githooks``").
Proposed-edit: § C4: "In the module docstring, the first line and `_parser`'s description name `.githooks` or, in a
no-commit install, the framework hook directory. USAGE gains the option and loses "on a no-commit install it writes
nothing and says so". FILES gains `framework-hooks/` and `framework-hooks-chain.json`, and its install-mode entry says
that a no-commit install takes the framework hook directory. EXIT CODES says that `--session-start` exits 3 only outside
the top level." § C5: "Its docstring's first sentence names the framework hook directory of a no-commit install, and it
now says that the child's exit 3 means only "not the top level"."

### C4 — `HOOK_NAMES` is a copy that no test holds equal
Severity: C
Location: design.md § C4 (the new constants); § Correctness Properties, AC-2.6
Defect: `setup_hooks.HOOK_NAMES` repeats the names that the template's `HOOKS` serves. § Patterns followed says that
copied constants are held equal by a test, and the AC-2.6 row holds only the record constants.
Proposed-edit: In AC-2.6, after "reads `install_mode.py`, `setup_hooks.py` and the template with `ast`", add "and holds
`setup_hooks.HOOK_NAMES` equal to the keys of the template's `HOOKS`".

### C5 — § Residuals is longer than its cap
Severity: C
Location: design.md § Residuals
Defect: The section runs to eleven lines. The `proportionality.md` § Scope freeze cap for `## Residuals` is ten.
Proposed-edit: Replace the bullets "The update of a no-commit install …" and "The per-issue worktree's install …" with
"- Other issues: the no-commit update #183, the leak guard on these hooks #176, the per-issue worktree's install #178,
the companion CI #175, the Kiro setup prompt #194."

### D1 — One directory, two placeholders
Severity: D
Location: requirements.md AC-7.1; design.md § C4 and § C5 line tables, § C7
Defect: `<staging>/templates/githooks` (AC-7.1, C7) and `<release export>/templates/githooks` (C4, C5 lines) name the
same directory.
Proposed-edit: Use `<staging>` in the printed lines too, as Rule 8 does.

### D2 — The `gate_tdd` refusal text drops the gate's prefix
Severity: D
Location: design.md § C6
Defect: The quoted refusal starts at the backtick. Every `lib.block` text of `gate_tdd.run` starts with `{HOOK}: `.
Proposed-edit: "The refusal in `run` becomes: `` spec-tdd-gate: `<bypass>` points git at hooks other than … ``".

### D3 — The interpreter line says "tracked hooks" for an install that tracks none
Severity: D
Location: design.md § C5, `gate_git_hooks.py`; requirements.md AC-5.4
Defect: AC-5.4 now prints `gate_git_hooks.INTERPRETER_LINE` for a no-commit install. That line reads "the tracked
hooks start with …", and `src/hooks/tests/test_gate_git_hooks.py` pins the text.
Proposed-edit: Leave the text as it is, or say "the git hooks" in both the constant and its test pin (the author
chooses; wording only).

NOT-CLEAN (0 A, 1 B)
