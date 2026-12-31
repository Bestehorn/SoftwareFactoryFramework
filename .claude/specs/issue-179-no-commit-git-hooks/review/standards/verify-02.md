# Standards review — verify 02 — issue #179 (delta 2bcea0b..9f54de8)

Fix sites. Iteration-01 B2 is fixed: `NotAConstantError.__init__(self, message: str, details: Optional[Any] = None)`,
raised as `NotAConstantError(message=ast.dump(node=node))`. B3 is fixed at all five sites, and the keywords match the
parameters at 9f54de8 (`gate_tdd.run(ctx)`, `_ctx(tmp_path, command)`). D1 is fixed:
`HOOK_NAMES: Tuple[str, ...] = (HOOK_PRE_COMMIT, HOOK_PRE_PUSH)`. DL-025 moved B1 to the ledger row "commit subject
cap", so it is not raised again. The two new subjects are 61 and 56 characters long, and neither commit body has a tool
trailer.

### B1 — `write_marker_program` calls `shlex.quote` with positional arguments
Severity: B
Location: test/git_hook_stubs.py § `write_marker_program` (the non-Windows branch)
Defect: The new code calls `shlex.quote(MARKER_LINE)` and `shlex.quote(marker.as_posix())`. The signature of
`shlex.quote` is `(s)` (`inspect.signature(shlex.quote)`), and the repository's only other call uses the keyword form
`shlex.quote(s=bash_marker.as_posix())` (`test/test_fake_claude.py`).
Material-because: unmaintainable-by-rule `coding-standards.md` (rule 4: named parameters at all call sites). This is
the same class as iteration-01 B3, which DL-024 fixed.
Proposed-edit: `line=shlex.quote(s=MARKER_LINE), marker=shlex.quote(s=marker.as_posix()), status=int(status)`.

### C1 — The design's `run_child` keywords and full-check calls leave out `env`
Severity: C
Location: design.md § C2 step 5; § C3 step 5
Defect: C2 step 5 says `run_child` "gains the keywords `executable`, `data` and `retry_argv`", and C3 step 5 shows both
full checks as bare `run_child(argv=...)` calls. The template's `run_child` also takes `env`, and
`PrePushHook.full_checks` passes `env=environment`, the value of `checks_environment()`. C3's prose describes this
behaviour, so nothing contradicts it, but the keyword list and the calls differ from the code
(`post-activity.md` item 4).
Proposed-edit: C2 step 5: "`run_child` gains the keywords `executable`, `data`, `retry_argv` and `env`."; C3 step 5: add
`, env=checks_environment()` to both calls shown.

### C2 — DL-024 and DL-025 have earlier timestamps than the entries before them
Severity: C
Location: decisions/decision-log.md § DL-024, § DL-025
Defect: Both entries carry `2026-12-31T17:34:15Z`, which is earlier than DL-016 to DL-023 (`17:40:00Z` to `23:55:00Z`
on the same date). The order of the entries and their timestamps disagree. The log is append-only
(`agent-state-convention.md` §2 rule 1), so no existing entry is edited.
Proposed-edit: none in this change.

NOT-CLEAN (0 A, 1 B)
