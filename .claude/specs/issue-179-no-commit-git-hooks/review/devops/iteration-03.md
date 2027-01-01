# Design review — devops lane — iteration 03 (issue #179, commit 1217470, delta from 23b0a64)

No CDK or AWS resource is touched, so there is nothing to synth or diff.

Iteration 02, resolved:

- C1: design.md § Operability "Rollback" now acts only "where `git config --local --get core.hooksPath` still prints
  `<git common dir>/framework-hooks`", and says "Any other local value is the target's own and stays". This covers
  both cases (a failed record write that kept the target's value, and a husky rewrite after the last repair). The
  record-less case reaches the "otherwise" unset only while the value still names `framework-hooks`. `--get` and
  `--unset` are deprecated modes that git still accepts (git-scm git-config, DEPRECATED MODES: "Replaced by
  `git config get ...`").
- C2: the Rollback bullet ends with the sentence as proposed. It matches C5's failure row
  (`GIT HOOKS NOT ENABLED: <reason>. Run: <setup command> --hook-source ...`) and step 3.1 (`NoFrameworkHooksError`
  before any write).
- C3: § Residuals' findings-ledger bullet now names the push refusal ("pytest's exit 5", "no-commit checks", #180).

Delta, no finding:

- `WorktreeValueError` (DL-016): the failure still goes through C5's `SESSION_FAILED` path, and the gate passes the line
  on (AC-5.5 row, C5 failure table), so the new class makes no failure silent.
- The empty-value rule (DL-017) only removes a lookup of `/<name>`, and it adds no write and no line. Its AC-2.4 row and
  `test_both_chained_directory_rules_agree` live in `test/`, which runs on Linux in CI. The `PureWindowsPath` rows of
  AC-2.5 run there too, so Windows path handling gets coverage without a new job.
- The recorder's `python <script file name>` status key is used only by AC-4.2's `test/` rows. The e2e and
  `installer-e2e` are unchanged on both OSes. No row starts a real suite.
- The #178 residual restatement and the `command`-scope residual add no deploy or CI step.

### D1 — The rollback compares the local value with a path that git prints in another form
Severity: D
Location: design.md § Operability "Rollback"
Defect: The setup step writes the local value as an absolute path in forward slashes (AC-1.3, its row). From the main
checkout's top, `git rev-parse --git-common-dir` prints `.git`, so the operator compares an absolute value with a
relative placeholder.
Proposed-edit: replace "still prints `<git common dir>/framework-hooks`:" with "still prints the absolute path of
`<git common dir>/framework-hooks`, in forward slashes (AC-1.3):".

CLEAN
