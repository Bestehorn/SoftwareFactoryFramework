# Spec review — issue #231 `change.md`, iteration 02 (tier S, combined pass, delta)

Scope: the iteration-01 fix sites and the D1 cuts in `change.md` (7,996 of 8,000 bytes), all six lenses, security
included. Text iteration 01 passed is not re-opened.

## Iteration-01 findings

- B1: resolved. § Tests "AC-1.1, examples" now ends "and one holding the bytes `/caf\xe9`: exit 1, nothing written,
  the log naming it not valid Unicode text." The row can pass after the change and fails before it. `/caf\xe9`
  decoded with `surrogateescape` is `/caf\udce9`. Its strict `encode` fails in `_entry_problem`
  (`src/payload/scripts/install_mode.py`), which returns `f"{entry!r}: not valid Unicode text"`. Today
  `--entries-file` is an unrecognized argument, so the row is red for the right reason.
- B2: resolved. § Tests "AC-1.2" now reads "both channels, and neither, exit 2, the error line naming `ENTRY` and
  `--entries-file` (today's names one); nothing written." Today's `_parser` gives `ENTRY` `nargs="+"`. The
  neither-case error names only `ENTRY`, and the both-case error names only `--entries-file`. That is what
  iteration 01 ran, so the row is red before the change and can pass after it.
- C1: resolved. AC-1.1 now says "(as given: relative to the working directory, or absolute)". This matches
  `clients/common/docs/wrapper-text.md` § 1: "The path is read as given, relative to the working directory or
  absolute."
- C2: resolved. AC-3 now says "(a drive path: it starts with an ASCII letter, `:` and `/`)" and "saying a drive path
  is what Git Bash makes of an argument that starts with `/` and that the entries go in `--entries-file`". The
  message is true on both channels. The AC-3 unit row ("the log naming the entry and `--entries-file`") and the E2E
  row ("standard error naming a drive path") agree with it.
- C3: resolved. E2E "AC-1, AC-2" now says "on Windows Git for Windows' `bin/bash.exe`, three directories above `git
  --exec-path`, never `shutil.which("bash")`".
- C4: resolved. E2E "AC-3, UB-1" now says "through the same bash in B, its environment without
  `MSYS2_ARG_CONV_EXCL` and `MSYS_NO_PATHCONV`".
- D1: resolved.
  - AC-1.1 now ends "append and print exactly what the positional form does for the same entries." The
    parenthetical is gone.
  - § Ask keeps only "(msys2.org/docs/filesystem-paths/)".
  - § Residuals now opens "The two texts § Unchanged behaviour names keep `exclude <entry>`;". That resolves to the
    third bullet's two files, because they are the ones that "keep `exclude <entry>`".
  - The property row no longer names the neighbouring test.
  - `change.md` is under its cap.
- D2: resolved. AC-4 now says "Kiro's default terminal can be Git Bash".

## New defects introduced by the edits

None.

- The new AC-1.1 example and DL-003 agree. An undecodable line sits in a FILE that can be read and is not empty.
  It therefore reaches the entry refusal (exit 1) through `_refuse_entries`, before any write, and not AC-1.2's
  "cannot be read or holds no line".
- B2's "the error line naming `ENTRY` and `--entries-file`" prescribes no mechanism. Both of argparse's
  mutually-exclusive errors ("not allowed with argument", "one of the arguments ... is required") name both
  arguments, and so would the module's own `parser.error`.
- No edit added an acceptance-criterion id, a requirement, a line number or a figure. No edit added a hedge: "can"
  in AC-4 and the E2E row states a capability.

## Lenses (delta)

- Intent and consistency: clean. AC-3's restated message, its unit row and its E2E oracle say the same thing.
- Test coverage: clean. B1 and B2 now fail before the change on an assertion. No property test was added for a
  single-value criterion.
- Project standards: clean. It is under the tier-S cap. The environment exclusion sets no variable
  (`no-environment-vars.md`).
- Best practice: clean. The C3 and C4 restatements follow msys2.org/docs/filesystem-paths/ and iteration 01's probe.
- Security: clean. The undecodable entry is logged through `!r`, which is ASCII-safe. FILE reading is unchanged, and
  only FILE's path is named on a read failure.
- Operability: clean. The Windows oracle of the `installer-e2e` row no longer depends on the inherited environment.

CLEAN

Verdict: READY
