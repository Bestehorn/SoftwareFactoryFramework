# Security review — issue #178 design, iteration 02 (delta 070620f..d045b4b)

## Iteration-01 findings

- C1 — CLOSED. R5 now refuses a carried source whose relative path holds a `..` part or whose resolved path is not
  `<main checkout resolved>/<relative>`, and D5 no longer claims a `CheckoutWalk` path holds no `..`. Against
  `src/payload/scripts/install_mode.py`: an exclude line `/scripts/../credentials` is still kept by `_named_path`,
  `_is_under` and `_runtime_roots` (prefix `scripts/`), and `CheckoutWalk.add` names each child
  `f"{relative}/{name}"`, so every walked path keeps the literal `..` part and R5's first clause refuses it. A link
  inside `.claude/hooks/` or `.claude/rules/` that resolves into `credentials/` or `.claude/agent-state/` is not
  `escaped`, but its resolved path differs from its plain path, so R5's second clause refuses it. A link that resolves
  out of the checkout stays `escaped` and is named under R5. A tracked link in the worktree on a destination's path
  (`scripts` → `src`, a linked `.claude`) makes the nearest existing parent's resolved path differ from its own path,
  so R8 refuses it. A destination already present behind such a link is refused by R8's "anything exists".
- C2 — CLOSED. R8 adds `git -C <worktree> check-ignore --stdin -z` over every planned destination. `CHECK_IGNORE` is
  `("check-ignore", "--stdin", "-z")` without `--verbose`, so a path whose deciding match is a tracked `.gitignore`
  negation is not printed and is refused, and `ignore_problems` reads exit 1 (`GIT_ANSWER_NO`) as an answer, not a
  failure. The paths go to standard input NUL-separated, so no path can be read as an option. git-scm.com/docs/gitignore
  (order of precedence; "It is not possible to re-include a file if a parent directory of that file is excluded")
  governs `check-ignore` and the `status` of AC-2.2 alike, so the refusal and AC-2.2 give the same judgement. D6 now
  rests on R8's confirmation instead of the anchored entry alone.
- C3 — CLOSED. design.md § Residuals: "On Windows the copied `./`-relative `Read` deny rules (Part 5.1) anchor at the
  worktree: a findings-ledger row."

## New findings

### C4 — U5 tests only R5's out-of-checkout branch, not the two clauses that closed C1
Severity: C
Location: design.md § Testing Strategy, Unit, U5; § Error handling R5
Defect: U5's one R5 example, a directory link inside `.claude/hooks/` pointing out of the main checkout, is the case
  `CheckoutWalk` already sets aside as `escaped`. The `..` exclude-line clause and the in-checkout-link clause, which
  keep `credentials/` and `.claude/agent-state/` out of the worktree for those inputs (AC-6.3, AC-6.4), have no
  example, and P-2.3's generated layouts hold no link. The threat is graded as iteration-01 C1 was (it needs a crafted
  line or link in the operator's own install), so this is C.
Proposed-edit: in U5, replace "(R5's source a directory link inside `.claude/hooks/` pointing out of the main checkout,
  made with `test_install_mode_companion.py` `make_directory_link`, a junction on Windows, which needs no privilege;"
  with "(R5 three examples: a directory link inside `.claude/hooks/` pointing out of the main checkout, one pointing at
  the main checkout's `credentials/`, both made with `test_install_mode_companion.py` `make_directory_link`, a junction
  on Windows, which needs no privilege, and an exclude entry `/scripts/../credentials` over a `credentials/` file;".

### D1 — step 2 reads every source before the judgement that R5 says comes first
Severity: D
Location: design.md § D1 Behaviour step 2; § Error handling R5
Defect: step 2 says it "reads every source's bytes into memory (`_read_bytes`), and judges each destination ... (R4 to
  R9)", but R5 says a refused source is "named and never read". No byte leaves the process either way, so this is
  wording only.
Proposed-edit: in step 2, replace "reads every source's bytes into memory (`_read_bytes`), and judges each destination
  under the worktree (R4 to R9)" with "judges each source (R4 to R6), reads the bytes of each source it keeps into
  memory (`_read_bytes`), and judges each destination under the worktree (R7 to R9)".

No other delta text crosses a trust boundary. The owner-only write matches `framework_settings.write_atomically`
(`tempfile.mkstemp`, no mode copied). E7's quoted status lists fixture paths only. The new `check-ignore` row runs
under `isolated_git_env` like the other git reads.

Verdict: READY — CLEAN (0 A, 0 B)
