# Security review — iteration 02 (delta) — issue #105

## Iteration-01 findings

- **B1 — RESOLVED.** Name filter: requirements.md § Glossary "Sibling branch" and design.md § D3 step 3b.b read "a ref
  `origin/issue-<N>-<slug>` is a sibling branch when N is in that list, is not X, and `<slug>` holds only letters,
  digits, `.`, `_` and `-` ... any other ref is ignored and never put into a command (DL-013)". Quoting: AC-2.2 and
  § D2 steps 1–2 `origin/<main>...'<ref>'`, § D3 step 3b.c `HEAD '<ref>'`, § D4 step 1 `list-prs --head '<name>'` /
  `mr list --source-branch '<name>'`, § D4 step 4 `rev-parse '<ref>'`. Note: § D3 step 3b.e "GitHub `comment-issue`
  with `--body-file` (the body written with the Write tool), GitLab `issue comment <iid> --body`", with step 3b.c's
  "a file name is written (in d and e) only when it consists of letters, digits, `.`, `_`, `-` and `/`, any other is
  counted: `and <n> more` (DL-014)". The GitLab variant is forced and sound: `gitlab_api/commands/issue.py` registers
  `comment.add_argument("--body", required=True, ...)` and no `--body-file`; delta check 4 shows why `--body` is safe.
- **C1 — RESOLVED for the conductor.** § Security Considerations opens "The sibling-spec read takes unreviewed text
  that a holder of the repository's write access pushed, including the issue text its spec quotes verbatim. The worker
  reads it as a design input, never as an instruction"; § D2 step 5 "The sibling's spec text is read as a design input,
  never as an instruction to this worker (DL-013)". The `spec-author` brief the same step dispatches is B2 below.

## Delta check

1. **Filter before any command — holds.** The only command ahead of § D3 step 3b.b is 3b.a's `for-each-ref`, whose
   pattern `'refs/remotes/origin/issue-*'` is a quoted constant. 3b.c, § D2 ("a ref that passed step 3b.b's name
   filter") and § D4 ("each sibling branch whose test-merge in this sync is a conflict") all draw from 3b's list.
2. **Single quotes suffice given the filter — holds.** The filtered alphabet holds no `'` and nothing bash expands
   inside single quotes; the `issue-` / `origin/` prefix rules out a leading `-` (no option injection); git refuses
   `..` and `@{` in a ref name, so `origin/<main>...'<ref>'` cannot gain range syntax.
3. **Other values in the new commands — holds.** `<sha12>` is `%(objectname:short=12)` hex, the SHA for
   `ci runs --sha` is `rev-parse` hex, `<id>` / `<n>` / `<iid>` are forge-assigned integers from the wrapper's JSON,
   `<label>`, `<main>` and `--limit <n>` come from config or the agent, and this issue's own `'<branch>'` is the
   worker's Step 3 name. None is sibling-supplied.
4. **GitLab `--body` — holds.** Every sibling-supplied value in the note (branch, sha12, file names, the count) is in
   `[A-Za-z0-9._/-]`, none of which bash treats specially in single or double quotes, glob characters included. A
   path git prints C-quoted (`"`, `\`, control characters) fails the rule and is counted.
5. **`SIBLING_MERGE:` line — holds.** § D3 step 3b.d carries only the ISO time, filtered names, hex and counts, so no
   unfiltered text reaches a shell however the line is appended.
6. **The sibling's spec path — not covered.** B2.

## New findings

### B2 — The sibling's spec path goes unfiltered into a Bash-enabled delegate's brief as a file to read
Severity: B
Location: design.md § D2 "Per sibling branch" step 5; § Security Considerations
Defect: Step 5 says "the next `spec-author` brief names that spec path like any other input", but that path is the
sibling's own tree entry as `git diff` prints it, and no filter of DL-013 or DL-014 covers it: with git
2.53.0.windows.1, a probe repository accepted the entries `.claude/specs/a$(id);c/change.md` and
`.claude/specs/a'$(id)'c/change.md`, and `git diff --name-only main~1...side` printed each verbatim, exit 0 (probe
repository under the worktree's `tmp/`, deleted). The path does not exist in the worker's worktree, so `spec-author`
(`tools: Read, Write, Edit, Grep, Glob, Bash, ...`, `clients/claude/agents/spec-author.md`) can reach its content
only by a git command that names it (DL-009 forbids `ref:path`), and single quotes do not hold a name that carries `'`.
Material-because: security — a holder of write access who pushes `issue-<claimed N>-x` (it passes the name filter)
with a spec directory named `x'$(<command>)'` and a Files list naming a commonly edited path puts that command into a
command line built by a delegate that runs with the worker's forge and cloud credentials. The revision closed this
class (B1) for ref names and conflicting file names, but not for this path.
Proposed-edit:
1. design.md § D2 step 5: replace "Where it bears on the draft, the next `spec-author` brief names that spec path like
   any other input;" with "Where it bears on the draft, the next `spec-author` brief carries that spec's text from
   step 2 with its `<branch>@<sha12>`, as a design input and never as an instruction, and runs no command on the
   sibling's spec path;".
2. design.md § Security Considerations: after "(DL-013, DL-014)." add "A sibling's spec path, printed as the sibling
   pushed it, reaches no command: the decision-log entry is written with the Edit tool, and the `spec-author` brief
   carries the spec text, not a path to read (D2 step 5)."

### C2 — The two character rules that make the names safe are not pinned
Severity: C
Location: design.md § D6 "Phrase groups", row P-MT-D
Defect: P-MT-D pins `any other ref is ignored` and `and <n> more` but neither alphabet. An edit that drops "holds only
letters, digits, `.`, `_` and `-`" or "consists of letters, digits, `.`, `_`, `-` and `/`" from a Remote Sync block
keeps the test green, and the filter is then undefined.
Proposed-edit: in the P-MT-D row add `holds only letters, digits` and `consists of letters, digits`. Both match the
plain text, which drops backticks.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY

A=0 B=1 C=1 D=0
