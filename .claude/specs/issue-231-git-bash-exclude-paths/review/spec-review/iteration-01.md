# Spec review — issue #231 `change.md`, iteration 01 (tier S, combined pass)

### B1 — AC-1.1's decoding clause has no test
Severity: B
Location: change.md § Tests, "AC-1.1, examples" (AC-1.1)
Defect: No row gives FILE a line that is not UTF-8: `exclude_cases()` draws from `PRINTABLE`
(`st.characters(codec=TEXT_ENCODING, …)`, UTF-8-encodable text only) and the examples are CRLF, no final line feed and
a byte-order mark, so a reader decoding with `errors="replace"` (it writes `/caf\ufffd`, a line FILE does not hold) or
strictly (a `UnicodeDecodeError`, which `main` does not catch: a traceback) passes every row.
Material-because: AC-1.1 ("each decoded as UTF-8 with `surrogateescape`, judge each exactly as a positional `ENTRY`")
is not tested (wrong-behaviour).
Proposed-edit: replace "and one that starts with a byte-order mark (its first entry appended without it)." with "one
that starts with a byte-order mark (its first entry appended without it), and one holding the bytes `/caf\xe9`: exit
1, nothing written, the log naming it not valid Unicode text."

### B2 — AC-1.2's usage-error rows are green on today's script
Severity: B
Location: change.md § Tests, "AC-1.2" (AC-1.2)
Defect: The unchanged script already exits 2 and writes nothing for both shapes (run in the worktree: `exclude` →
"error: the following arguments are required: ENTRY", exit 2; `exclude /a --entries-file entries.txt` → "error:
unrecognized arguments: --entries-file entries.txt", exit 2), so "both channels, and neither, exit 2" cannot be red,
which `.claude/agents/spec-implementer.md` § TEST task item 3 demands ("MUST be red for the right reason").
Material-because: AC-1.2's exit-2 clause has no test that fails before the change; the TEST task cannot be delivered
as written.
Proposed-edit: replace "both channels, and neither, exit 2; nothing written." with "both channels, and neither, exit
2, the error line naming `ENTRY` and `--entries-file` (today's names one); nothing written."

### C1 — FILE's path is stated as relative only
Severity: C
Location: change.md § AC-1.1
Defect: "(relative to the working directory)", while AC-1.3 puts FILE under `<staging>`, which Rule 7 of
`prompts/setup-claude.txt` places "outside the target's working tree and git directory" (an absolute path).
Proposed-edit: replace "(relative to the working directory)" with "(as given: relative to the working directory, or
absolute)", the words of `clients/common/docs/wrapper-text.md` § 1.

### C2 — AC-3's message is false on the file channel
Severity: C
Location: change.md § AC-3
Defect: A drive-path line read from FILE was rewritten by no shell, yet the one message says "a shell rewrote an
argument"; and "a drive path: an ASCII letter, `:`, then `/`" does not say where in the entry.
Proposed-edit: replace "(a drive path: an ASCII letter, `:`, then `/`)" with "(a drive path: it starts with an ASCII
letter, `:` and `/`)", and "saying a shell rewrote an argument that started with `/`" with "saying a drive path is
what Git Bash makes of an argument that starts with `/`".

### C3 — which `bin/bash.exe`
Severity: C
Location: change.md § Tests, E2E "AC-1, AC-2"
Defect: "found from `git --exec-path`" names no ancestor. On this host `git --exec-path` prints
`C:/Program Files/Git/mingw64/libexec/git-core` and `bin/bash.exe` exists only three directories above it;
`shutil.which("bash")` here names `usr\bin\bash.EXE`, and `src/hooks/MIGRATION.md` records `WindowsApps\bash.exe`.
Proposed-edit: replace "found from `git --exec-path`" with "three directories above `git --exec-path`".

### C4 — an inherited opt-out flips the Windows oracle
Severity: C
Location: change.md § Tests, E2E "AC-3, UB-1"
Defect: `run_bounded` passes the inherited environment less the `GIT_` variables (`child_environment`);
`MSYS2_ARG_CONV_EXCL` (msys2.org/docs/filesystem-paths/) or `MSYS_NO_PATHCONV` (Git for Windows ReleaseNotes, Known
issues) there turns the conversion off, and the row's "exit 1" fails on a correct script. Leaving a variable out of a
child's environment sets none (`no-environment-vars.md`).
Proposed-edit: after "through the same bash in B" insert ", its environment without `MSYS2_ARG_CONV_EXCL` and
`MSYS_NO_PATHCONV`".

### D1 — room under the cap
Severity: D
Location: change.md (7,921 of 8,000 bytes)
Defect: B1, B2 and C1 to C4 add text.
Proposed-edit: delete "(`excluded <entry>` per appended entry)" in AC-1.1 (the positional form's print covers it);
in § Ask delete the quotation `"all the arguments … converted to Windows", ` and keep the URL; in § Residuals replace
"`clients/claude/commands/close-session.md` and `clients/claude/rules/keep-git-clean.md` name `exclude <entry>`;"
with "The two texts § Unchanged behaviour names keep `exclude <entry>`;"; in § Tests delete ", beside
`test_exclude_appends_each_missing_entry_once_and_keeps_every_byte`".

### D2 — a hedge in AC-4
Severity: D
Location: change.md § AC-4
Proposed-edit: "Kiro's default terminal may be Git Bash" → "Kiro's default terminal can be Git Bash".

## Lenses

- Intent and consistency: clean. AC-1.1 to AC-4 make AC-1 and AC-2 true: probed in this session through the E2E's own
  form (`bin/bash.exe -c 'exec "$0" "$@"' <python> …`), `/venv` arrived as `C:/Program Files/Git/venv`, `/c` as
  `C:/`, `/tmp` as the user's temp drive path (all refused by AC-3), `__pycache__/`, `venv/`, `*.py[cod]` and
  `--entries-file C:/Users/t/e.txt` intact. The drive-path refusal refuses no line setup writes: no line of `prompts/`
  or `templates/` starts with an ASCII letter, `:` and `/`. Every other caller of `exclude` (`e2e_companion.py`,
  `e2e_worktree_install.py`, `e2e_no_commit_git_hooks.py`, `e2e_kiro_no_commit.py`,
  `test_run_checks_no_commit_e2e.py`) passes positional entries with no drive path; `close-session.md` and
  `keep-git-clean.md` are the recorded residual. Every symbol change.md cites exists.
- Test coverage: B1, B2. Every other AC/UB row is red on an assertion before the change (`--entries-file` is an
  unknown option today; the drive path is accepted today) and property-based only for AC-1.1.
- Project standards: clean — exit 1/2 as the module's EXIT CODES and DL-003; tier S under cap; no line number or
  figure; User Prompts present; no environment variable set (DL-001).
- Best practice: clean — conversion as msys2.org/docs/filesystem-paths/ describes, confirmed by the probe; the usage
  error is argparse's exit 2.
- Security: clean — both channels meet one `_entry_problem` (negation, comment, whitespace, line break, backslash,
  undecodable text, drive path) before any write; FILE is read with the operator's own rights and only its path is
  named on failure.
- Operability: `installer-e2e` runs `test/e2e_installer` on `ubuntu-latest` and `windows-latest` (`ci.yml`), no human
  step; C3, C4. Observed in the probe: starting `bash.exe` from Python globbed the unquoted `credentials/*` into the
  files of `credentials/`, so the harness keeps wildcard entries out of argv — as specified, it passes only `/venv`
  and `--entries-file <file>`.

NOT-CLEAN (0 A, 2 B)

Verdict: NOT-READY
