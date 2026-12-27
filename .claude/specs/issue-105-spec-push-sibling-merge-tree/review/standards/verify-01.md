# Standards review — issue #105, VERIFY pass 01 (implemented diff 48c7035..HEAD)

Checked and clean, with no finding:

- Product/toolchain boundary. `git diff --name-status 48c7035..HEAD` names only `clients/`, `prompts/`,
  `docs/design/agents/issue-work-orchestrator.md`, `test/test_remote_sync_texts.py` and the spec directory. None of
  them is a key of `config/toolchain.json`, and no `.claude/rules`, `.claude/docs`, `.claude/agents`, `scripts/`,
  `CLAUDE.md` or `.githooks/` path is in the diff.
- Parity with the design's § Files. Both orchestrators, both `auto-work` texts, ci-owns plus setup-kiro 8.34, 8.25,
  8A.5 and 9.4a, and setup-claude 6.1, 8.2, 13.1b, 13.1c and 13.3 are all edited. Kiro has no `work-issue` or
  `issues-work` prompt (`clients/kiro/prompts/*.md`), so `clients/README.md` "made in both folders" is met.
- Design conformance. The texts follow D1 to D6 and the superseding entries:
  - DL-011: push only on exit 1; any other exit skips.
  - DL-012: the hold applies only under `merge: direct`.
  - DL-013: the slug filter, single-quoted refs and `<name>` less `origin/`.
  - DL-014: the file-name filter, plus `--body-file` on GitHub and `--body` on GitLab.
  - DL-009: the three-dot diff with no `ref:path`.
  - DL-003: a merge once the branch is pushed, a rebase before that, never a force push.
  - `agent-state-convention.md` §2 rule 4: a sync owes no `DL-NNN` entry.
  - `file-organization.md` rule 4: the note body goes under the worktree's `tmp/`.
- `test/test_remote_sync_texts.py`:
  - Every path, heading and phrase is a module constant.
  - Every call that accepts keywords gets them. Only positional-only builtins (`str.count`, `str.index`,
    `str.replace`, `str.join`, `Path.relative_to`) take positional arguments.
  - It uses `pathlib`, has no `print`, and has absolute imports only.
  - It is Python 3.9-safe under `from __future__ import annotations`.
  - `evidence/green/checks.txt` shows ruff-check, ruff-format, mypy, bandit and detect-secrets passing (5/5).
- Attribution. Neither the added lines nor the commit messages contain an attribution term. "every Claude and Kiro
  text" in 12471ae names the product clients as the subject of the work, which `no-ai-attribution.md` allows.
- Caps. `requirements.md`, `design.md` and `tasks.md` are within the tier-M caps. The product
  `ci-owns-the-test-suite.md` stays under `RULE_FILE_CAP_BYTES` (12,000).

### B1 — The code-merge-reviewer design doc still calls the PR step "the PR rebase step"
Severity: B
Location: `docs/design/agents/code-merge-reviewer.md` § "How it's used (mandatory delegation)"; design.md § D5.6, § Files
Defect: DL-003 removed "the PR rebase" from the Claude README and from both orchestrators' "# Merging" sections,
because the PR step now merges `origin/<main>` into a pushed branch. This doc still says the orchestrator delegates
"in its Remote Sync sub-procedure and in the PR rebase step". The phrase breaks across a line, which is why the
single-line old-phrase search missed it.
Material-because: unmaintainable-by-rule `post-activity.md` (rule 3 "Update docs in `docs/` for any changes", rule 4
"Flag deviations between docs and implementation"). This change made the doc's sentence false.
Proposed-edit: In `docs/design/agents/code-merge-reviewer.md`, replace "in its Remote Sync sub-procedure and in the PR
rebase step;" with "in its Remote Sync sub-procedure and in the PR step's integration;". In design.md § D5.6 and
§ Files, add "`docs/design/agents/code-merge-reviewer.md` — "How it's used": "the PR rebase step" → "the PR step's
integration"".

### C1 — The Kiro twin's GitLab note command differs from the Claude twins'
Severity: C
Location: `clients/kiro/agents/issue-work-orchestrator.md` Remote Sync step 3b.e; `clients/claude/agents/issue-work-orchestrator.md` Remote Sync step 3b.e; `clients/claude/commands/work-issue.md` Step 6
Defect: The Kiro text prescribes "`issue comment <iid> --body '<note>'` (single quotes, the note holding no `'`)". The
two Claude texts say "`issue comment <iid> --body`, the note as its value" and "(GitLab `issue comment <iid>
--body`)". D3 step 3b.e, which both twins share, names neither form.
Proposed-edit: Use one wording in all three. Either carry the Kiro clause "(single quotes, the note holding no `'`)"
into both Claude texts, or drop it from the Kiro text.

### C2 — Wave 1 landed as two commits
Severity: C
Location: commits 12471ae (test + red capture) and 1815bf6 (texts + green capture); tasks.md § Conventions "One commit for the wave"
Defect: The wave was committed twice. `spec-phase-implement.md` IMPLEMENT step 3 ("one commit"),
`parallel-by-default.md` ("One commit per wave") and tasks.md all ask for one. However, `ci-owns-the-test-suite.md`
names "a test written" as a commit boundary, so the rules point both ways.
Proposed-edit: none to the texts. If the conductor wants tasks.md conformance, squash 1815bf6 into 12471ae before the
batch push. The branch is unpushed: `rev-parse --verify --quiet 'refs/remotes/origin/issue-105-…'` exits 1.

### C3 — The orchestrator design doc's FIX line omits the two new FIX steps
Severity: C
Location: `docs/design/agents/issue-work-orchestrator.md` lifecycle block, `FIX` line
Defect: The edited `PR` line says "origin/main merged into the pushed branch". The `FIX` chain names neither the
sibling-spec read nor the spec push, so the doc never says when the branch was pushed.
Proposed-edit: In the M/L chain, "DESIGN (byte-capped) → parallel panel" → "DESIGN (byte-capped) → sibling specs →
parallel panel", and "tasks loop → IMPLEMENT (TDD)" → "tasks loop → spec push → IMPLEMENT (TDD)". In the S chain,
"change.md (one page) → one combined review → one wave" → "change.md (one page) → sibling specs → one combined review
→ spec push → one wave".

### D1 — The Kiro SPEC PUSH cites a different rule for the five-line ask
Severity: D
Location: `clients/kiro/agents/issue-work-orchestrator.md` FIX "SPEC PUSH at spec approval"
Defect: The Kiro text says "in the five-line shape of `continuous-work.md`". D1 item 3 and the Claude twin cite
`ci-owns-the-test-suite.md` "Waiting for a run", which setup-kiro 8.34 carries as "## Waiting for a run — never
sleep-poll", including its credential-lapse paragraph.
Proposed-edit: "in the five-line shape of `continuous-work.md`" → "in the five-line shape of
`ci-owns-the-test-suite.md` "Waiting for a run"".

### D2 — Only the Kiro PR step 1 has D4's loop-run sentence
Severity: D
Location: `clients/claude/agents/issue-work-orchestrator.md` PR step 1
Defect: The Kiro twin ends the reaction with "A loop run waits the same way and does not set the issue aside" (D4,
DL-010). The Claude twin does not have that sentence.
Proposed-edit: In the Claude PR step 1, after "…names it.", add "A loop run waits the same way and does not set the
issue aside."

### D3 — `_order_gaps` docstring describes a boolean
Severity: D
Location: `test/test_remote_sync_texts.py` `_order_gaps`
Defect: The docstring starts "Whether the plain `text` holds `phrases` in their order". The function returns the
gap lines.
Proposed-edit: "The gap lines, empty when the plain `text` holds `phrases` in their order, each searched from the end
of the one before."

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
