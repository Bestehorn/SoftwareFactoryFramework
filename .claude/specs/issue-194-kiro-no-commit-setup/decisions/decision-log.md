# Decision Log

## DL-001 — 2027-01-01T06:22:55Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one prompt (`prompts/setup-kiro.txt`) gains the install question and a no-commit branch across several Parts, with one design choice open (what the install does if Kiro does not load or search an excluded `.kiro/`).
**Driver:** the issue body's "Tier: M" line and its Open questions; `proportionality.md` (a feature across several parts of one component with a design choice).
**Alternatives considered:** S — rejected, the ask has an open design choice and a new end-to-end check.
**Evidence:** research/issue-194.json `body` ("Tier: M", "Open questions")
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, prompts.md

## DL-002 — 2027-01-01T06:34:24Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The no-commit Kiro install keeps `.kiro/` in the tree, listed in `.git/info/exclude` (never the global excludes file); it loads and is read by path, and because Kiro's grep and glob skip excluded paths, the setup tells a Kiro session to read an excluded framework file by path or search it with the shell; draft AC-4's "search tools SHALL find a file under it" is restated accordingly.
**Driver:** the issue's Open questions (which design if excluded files are not searchable); research/kiro-behaviour.md sections 1 and 2; the operator's answer on #166 (Kiro in scope).
**Alternatives considered:** the global `~/.kiro/` — shared by every project on the machine and no global location for specs; no hidden mode for Kiro — contradicts the operator's answer.
**Evidence:** research/kiro-behaviour.md (kirodotdev/Kiro issue 8472; the IDE `grep_search` ripgrep call; the kiroignore page's read sources)
**Supersedes:** none
**Artifacts touched:** research/kiro-behaviour.md, decisions/decision-log.md

## DL-003 — 2027-01-01T06:34:24Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The probe work item cannot be automated: a headless Kiro session needs the `KIRO_API_KEY` environment variable or the operator's stored login; the end-to-end check stops at the file system (AC-2, AC-3, AC-5 and the loadable layout), as the issue's E2E item allows, and the probe's routing is a findings-ledger row at close.
**Driver:** research/kiro-behaviour.md section 3; `no-environment-vars.md`; `always-test-e2e.md` (no human step).
**Alternatives considered:** a one-off local probe on the operator's stored login — not a reproducible test, and it sends a prompt on the operator's account.
**Evidence:** research/kiro-behaviour.md section 3 (`kiro-cli chat --help`; the authentication page)
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-004 — 2027-01-01T06:42:39Z — spec-author — phase:REQUIREMENTS

**Decision:** The Kiro no-commit mode skips Parts 7.0 to 7.5 (the CI jobs and the merge steward) naming #196, and Part 6.2's `framework_update_issue.py labels` naming #195 (AC-2.8).
**Driver:** the Claude rows these mirror (`skipped: #172`, `skipped: #183`) name the Claude Code children of #166; the plan gives Kiro its own, #196 (working an issue) and #195 (update).
**Alternatives considered:** naming #172 and #183 as Claude's Rule 8 does — they are the Claude Code column of the plan, not the Kiro one.
**Evidence:** docs/reports/no-commit-install-research-2026-12-19.md §8.1 (the stage table's Kiro column); prompts/setup-claude.txt Rule 8 table; test/test_install_mode_texts.py `SKIP_ISSUES`
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-005 — 2027-01-01T06:42:39Z — spec-author — phase:REQUIREMENTS

**Decision:** A target with `.kiro/FRAMEWORK_COMMIT` and no mode record reads as the committed install (UB-2), and the no-commit Kiro marker is written untracked (AC-3.1); both are stated as behaviour, and whether `install_mode.py` learns `.kiro` or the prompt checks the marker itself is the design's choice.
**Driver:** issue UB-2 and AC-3; `read_mode` falls back only to `.claude/FRAMEWORK_COMMIT`, so a committed Kiro install with no record reads `not-installed` today, and `write_marker` writes only that path.
**Alternatives considered:** fixing the mechanism in the requirements — a choice between two mechanisms, not a behaviour.
**Evidence:** src/payload/scripts/install_mode.py `read_mode`, `write_marker`, `MARKER_RELATIVE`; src/payload/scripts/framework_update_check.py `MARKER_PATHS`
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-006 — 2027-01-01T06:42:39Z — spec-author — phase:REQUIREMENTS

**Decision:** The Kiro setup asks the disclosure question with a `no-commit` answer, and where the record holds `no-commit` with the answer `unasked`, and records it with `set --mode no-commit --disclosure <answer>` (AC-6.1, AC-6.2).
**Driver:** #166 decision 5 ("the install only records that the target requires a disclosure"); the wrappers refuse `create-pr` and `mr create` in every no-commit clone whose answer is `unasked`, whichever client runs them (#172 AC-6.4).
**Alternatives considered:** leaving it to #196, as #177 left it to #172 — that was before the record had a `disclosure` member; here every Kiro no-commit install would be refused at `create-pr` until the operator ran `set` by hand.
**Evidence:** docs/reports/no-commit-install-research-2026-12-19.md §8 decision 5; src/payload/scripts/github_wrapper.py `_refuse_no_commit`, `DISCLOSURE_UNASKED_REFUSAL`; .claude/specs/issue-177-no-commit-install-question/requirements.md § Residuals
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-007 — 2027-01-01T06:42:39Z — spec-author — phase:REQUIREMENTS

**Decision:** The install rules are added after Rule 6 as Rules 7 and 8, Rule 8 the no-commit mode; Rule 6 keeps its number and heading (UB-3).
**Driver:** test/test_framework_update_check_texts.py cuts Rule 6's section from `RULE_6_KIRO = "### Rule 6:"` to the next heading or `---` line.
**Alternatives considered:** Claude's layout (the install state in a situation rule before the pin rule) — it renumbers Rule 6 and every text and test that names it.
**Evidence:** test/test_framework_update_check_texts.py `RULE_6_KIRO`, `SUBSECTION_END_RE`; research/codebase.md §4
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-008 — 2027-01-01T06:42:39Z — spec-author — phase:REQUIREMENTS

**Decision:** Part 6.2 copies `install_mode.py` to `scripts/` in both modes (AC-2.7, UB-1).
**Driver:** `run_checks.py` and `run_tests.py` read the no-commit mode only through an `install_mode.py` beside them and take its absence as the committed install; PART 9's Step A remedy runs `scripts/install_mode.py exclude`.
**Alternatives considered:** copying it in the no-commit mode only — the committed Claude install copies it too (#177 UB-1), and one copy list serves both modes.
**Evidence:** src/payload/scripts/run_checks.py `main` docstring; research/codebase.md §3; prompts/setup-claude.txt Rule 8 (the Part 5.3 row)
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-009 — 2027-01-01T06:46:22Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** The Kiro report's "not yet available" line names #196 and #195 only, not #178.
**Driver:** the requirements author's open question; #178's worktree install is called only from the Claude flow texts, and the Kiro session that would create worktrees is #196.
**Alternatives considered:** name #178 as well — nothing in the evidence has #178 cover a Kiro session.
**Evidence:** docs/reports/no-commit-install-research-2026-12-19.md section 8.1 (the Claude and Kiro columns)
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md
