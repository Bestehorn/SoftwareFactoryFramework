# Standards review — issue #105, VERIFY pass 02 (delta: fix commit aa11203)

## verify-01 findings

- B1 — RESOLVED. `docs/design/agents/code-merge-reviewer.md` "How it's used" now reads "in its Remote Sync
  sub-procedure and in the PR step's integration". design.md § D5.6 names the edit, and § Files lists the file.
- C1 — RESOLVED. The GitLab note command now has the same wording in all three twins:
  - Claude orchestrator Remote Sync 3b.e: "`issue comment <iid> --body '<note>'` (single quotes, the note holding
    no `'`)".
  - `work-issue.md` Step 6: "(GitLab `issue comment <iid> --body '<note>'`, single quotes, the note holding no `'`)".
  - The Kiro text is unchanged.
  - The `issue comment <iid> --body` pin still matches all three (it ends in a word character followed by a space).
- C2 — DECLINED by the conductor (DL-017, with its reason recorded). It was a C, so it does not gate and is not
  re-raised.
- C3 — RESOLVED. The orchestrator design doc's FIX chains now read "DESIGN (byte-capped) → sibling specs → parallel
  panel … tasks loop → spec push → IMPLEMENT (TDD)" and "change.md (one page) → sibling specs → one combined review →
  spec push → one wave".
- D1 — RESOLVED. The Kiro SPEC PUSH cites "(`ci-owns-the-test-suite.md`, "Waiting for a run")".
- D2 — RESOLVED. The Claude PR step 1 says "A loop run waits the same way and does not set the issue aside."
- D3 — RESOLVED. The `_order_gaps` docstring now reads "The gap lines, empty when the plain ``text`` holds
  ``phrases`` in their order …".

## The fix commit against the project rules

Clean on all of these:
- **Test module:** the three new pins are module constants (`SPEC_APPROVED_NOTE`, `DECISION_ENTRY_EVIDENCE`,
  `NONE_OPEN`), and each phrase occurs in every section its group cuts. No assertion is relaxed. `ruff check` and
  `ruff format --check` on the module both pass ("All checks passed!", "1 file already formatted").
- **Tests:** `evidence/green/verify-fixes-01.txt` shows 1055 passed with exit=0 over the module and its neighbours.
- **Scope freeze:** design.md changes only in the D5.6 text, the D6 phrase table, § Files and two Correctness
  Properties lines. No AC or UB id is added, and design.md stays within the tier-M cap.
- **Findings ledger:** two rows of 217 and 215 bytes (≤ 240), with Status `open`, committed in the change they came
  from.
- **DL-017:** appended at the next id, and it records the declined finding as rule 4 requires.
- **Attribution and boundary:** the commit message has no attribution term, and no toolchain path is in the commit.
- **Evidence:** `evidence/green/checks.txt` is a `run_checks.py` capture, as the issue-95 spec's
  `evidence/green/rework-1-checks.txt` is.

### B2 — The fix commit's subject is over the 72-character limit
Severity: B
Location: commit aa11203, subject line
Defect: The subject "Pin the sibling-spec entry, the spec-approved note and the none-open branch" is 75 characters
(`git log --format=%s | awk '{print length($0)}'`). `no-ai-attribution.md` sets the limit for commit subjects at
"imperative, ≤72 chars". The three earlier commits of the branch are 72, 65 and 72.
Material-because: unmaintainable-by-rule `no-ai-attribution.md` ("commit subjects imperative, ≤72 chars, describing
the change"). Direct merge lands the subject on the trunk as written.
Proposed-edit: Reword the unpushed HEAD commit's subject (`rev-parse --verify --quiet
'refs/remotes/origin/issue-105-spec-push-sibling-merge-tree'` exits 1) to "Pin the sibling-spec entry, spec-approved
note and none-open branch" (67 characters). Keep the body unchanged, with no trailer.

### D4 — DL-017's Decision is four sentences
Severity: D
Location: decisions/decision-log.md § DL-017, `Decision:`
Defect: The schema in `agent-state-convention.md` §2 asks for "<one sentence: what was decided>". Under rule 4, the
applied batch owes no entry; only the declined C2 does.
Proposed-edit: none to DL-017, because the log is append-only. In a later entry, keep `Decision:` to the one call
the entry exists for.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
