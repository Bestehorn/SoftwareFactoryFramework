# Decision Log

## DL-001 — 2026-12-23T03:02:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, kind FEATURE: the Claude exec-form registration, the Kiro descriptor strings and both setup
prompts, with one design choice (where the per-host interpreter is recorded).
**Driver:** issue #96 `Tier:` line and Ask; `proportionality.md` (several components, a design choice).
**Alternatives considered:** tier S — rejected, the ask names a design choice the spec must settle.
**Evidence:** issue #96 body; `docs/reports/fleet-implementation-plan-2026-12-20.md` §5 F4.
**Supersedes:** none
**Artifacts touched:** prompt.md, prompts.md, qa_log.md

## DL-002 — 2026-12-23T03:20:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The shared `.claude/settings.json` keeps naming `python`; a host whose resolver answer is another
interpreter records per-host framework entries naming it in `.claude/settings.local.json`, written by
`hooks.py registration --local`, and those entries step aside whenever `python` resolves.
**Driver:** issue AC-1/AC-2; Claude Code hooks "merge across files rather than replacing each other", have no
per-platform field, and a command that fails to start is a non-blocking error (code.claude.com hooks,
settings-reference `hooks`).
**Alternatives considered:** `python3` in the shared file — fails on this Windows host, whose only `python3` is the
Store alias (`where python3` → `WindowsApps\python3.exe`); both names in the shared file — a failing entry and its
notice on every host; framework entries only in the local file — Windows worktree sessions read the worktree's own
local file, absent in a fresh worktree, so they would run ungated; an absolute path or a shebang script —
host-specific, or not runnable in exec form on Windows (`.exe` required).
**Evidence:** code.claude.com/docs/en/hooks (Exec form; Exit code output; Hook handler fields), /settings (local file
in a worktree, v2.1.211), /settings-reference (`hooks`); `where python3` output on this host, 2026-12-23.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-003 — 2026-12-23T03:22:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The Kiro descriptor strings are built by the same builder from the same shared interpreter and keep
`python`; a Kiro host must resolve `python`, which `setup-kiro.txt` checks through the one resolver before installing.
**Driver:** issue AC-3/AC-4; Kiro has no per-host layer for an agent's hooks (workspace agent wins whole-file; hook
files merge across all agents and carry no agent or platform field), commands are shell strings with no argv form,
and a non-zero `preToolUse` exit blocks the tool in V3.
**Alternatives considered:** a global `~/.kiro/hooks/` file — runs for every agent and cannot silence the failing
inline entry, which would block; `python3 … || python …` — loses a block's exit 2 when the second name is missing; a
shim script per OS in `.kiro/hooks-bin/` — a shell script in the hook path and an unverified Windows shell.
**Evidence:** kiro.dev/docs/cli/hooks (action schema, PreToolUse "the tool invocation is blocked"),
/docs/configuration (agents: project wins; hooks: all scopes merged), /docs/custom-agents/configuration-reference (no
`args`).
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-004 — 2026-12-23T03:43:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Design iteration 01 resolved: the per-host record and its checks target the local settings file Claude
Code reads (the main checkout's in a macOS/Linux linked worktree); the Store-alias predicate stays today's; the Kiro
text drops the claim that a failing `preToolUse` blocks, and DL-003 stands on agent scoping alone.
**Driver:** review/best-practice/iteration-01.md#B1 #B2, review/spec-review/iteration-01.md#B1 #C4,
review/devops/iteration-01.md#C1.
**Alternatives considered:** spec-review B1's "act on the checkout the command runs in" — on macOS/Linux a worktree's
own local file is not the one Claude Code reads, so a record written there starts nothing; best-practice B1's
install-manager refinement of the alias test — downgraded to a residual: it changes `selftest`'s verdict on a host
kind no evidence here covers, and today's `selftest` already fails on that host, so the change adds no regression.
**Evidence:** code.claude.com/docs/en/settings ("In a worktree, it uses the file at the main checkout's root");
`src/hooks/hooks.py` `_probe_interpreter`; kiro.dev/docs/cli/2x-reference ("Other exit codes: Hook failed").
**Supersedes:** DL-003 (its blocking claim only)
**Artifacts touched:** requirements.md, design.md

## DL-005 — 2026-12-23T03:59:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Design iteration 02 resolved: `local_settings_file` builds on `_git_common_dir_noexec` and takes the main
checkout only when the common dir is named `.git`; update.txt runs `--local` at step 9 in the main checkout; the Kiro
install check runs on macOS and Linux only; a failed write exits 2; removal is per hook; the exceptions are
`HookInterpreterError` / `HookInterpreterNotFoundError`; the selftest labels carry the name.
**Driver:** review/standards/iteration-02.md#B1 #C2, review/devops/iteration-02.md#B1,
review/best-practice/iteration-02.md#B1 #C3, review/security/iteration-02.md#B1 #C1 #C2,
review/spec-review/iteration-02.md#B1-B3, review/test-architect/iteration-02.md#B2 #B6-B10.
**Alternatives considered:** run the Kiro check on Windows with an install-manager exception — changes UB-3's
predicate, outside the ask; DL-004's "starts nothing" restated: the worktree's own file is not the primary location
Claude Code reads on macOS/Linux (spec-review C4).
**Evidence:** `src/hooks/hooklib.py` `_git_common_dir_noexec`, `write_json_atomic`; `prompts/update.txt` step 9;
code.claude.com/docs/en/settings ("When edits take effect"); docs.python.org/3/using/windows.html.
**Supersedes:** DL-004 (the reason of its first alternative only)
**Artifacts touched:** requirements.md, design.md

## DL-006 — 2026-12-23T04:11:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Design iteration 03 resolved: in the update worktree the per-host FAIL and `--check` exit 1 are expected
and their remedy waits for step 9, which runs on every machine after its fast-forward; the step-aside's file list
leaves out `__pycache__`; `local_settings_file` also refuses a separate git dir named `.git`; setup-claude Part 12.1
gains the command; AC-1.5's write-failure clause is withdrawn (scope freeze), the exit 2 stays a D3 detail of AC-1.1.
**Driver:** review/devops/iteration-03.md#B1 #B2, review/spec-review/iteration-03.md#B1 #B2 #C1 #C2,
review/test-architect/iteration-03.md#B1, review/security/iteration-03.md#C1.
**Alternatives considered:** best-practice iteration-03 C1 (lead with `python`) applied in D7 wording only.
**Evidence:** `prompts/update.txt` steps 8-9; docs.python.org/3/using/cmdline.html (`-I`); `src/hooks/hooklib.py`
`_git_common_dir_noexec`.
**Supersedes:** DL-005 (its AC-1.5 clause only)
**Artifacts touched:** requirements.md, design.md, tasks.md

## DL-007 — 2026-12-23T04:26:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Design approved as reviewed at the tier-M cap (iteration 04: five lanes CLEAN, devops 1 B); the B is
fixed by restatement (D7: `registration --local` and `selftest` run without the venv activated) with the lanes' Cs
(resolved git dir, anchors, `refs_fingerprint` and `--separate-git-dir` cases, scan rationale), unreviewed by a fifth
pass; tasks iteration 01 findings applied (T4/T6 to wave 3, docstrings with their test, T11 names AC-5.3 and E2E).
**Driver:** review/devops/iteration-04.md#B1; review/tasks-spec-review/iteration-01.md#B1;
review/tasks-test-architect/iteration-01.md#B1 #B2; proportionality.md (cap 4, then approve-as-reviewed).
**Alternatives considered:** record the venv defect as a residual — rejected: the prompts' own procedure would report
PASS on the host the change targets; a resolver that strips a venv from PATH — a new mechanism, outside the ask.
**Evidence:** CPython `Lib/venv/__init__.py` `setup_python`; code.claude.com/docs/en/hooks ("Claude Code's
environment"); `prompts/setup-claude.txt` Part 12.1 bash block.
**Supersedes:** none
**Artifacts touched:** design.md, tasks.md

## DL-008 — 2026-12-23T05:58:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** VERIFY panel on dce489d answered in one rework (79c2515): test cases for the five criterion-level and two
design-level surviving mutants, the self-test test asserting no FAIL line on both PATHs, named json/copy arguments and
FIELD_* reads in hooks.py, and the venv-not-active condition on the --check checklist item and the Kiro host check.
**Driver:** evidence/verify/refutation-report.md (REFUTED AC-1.3 AC-1.4 AC-1.5 AC-4.2: M2.8 M2.12 M2.23 M2.24 M3.18);
review/test-architect/verify-01.md#B1; review/standards-reviewer/verify-01.md#B1 #B2 #C2;
review/devops-iac-reviewer/verify-01.md#B1 #B2 #C1; security and best-practice CLEAN.
**Alternatives considered:** grade M2.32 and M2.36 as test gaps too — rejected: design wording only, no criterion moves.
**Evidence:** evidence/green/rework-1.txt (111 passed); CI run 51255355982 success on dce489d.
**Supersedes:** none
**Artifacts touched:** src/hooks/hooks.py, src/hooks/tests/test_dispatcher.py, test/test_setup_prompts_hook_interpreter.py,
prompts/setup-claude.txt, prompts/setup-kiro.txt

## DL-009 — 2026-12-23T05:58:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The two commit subjects over 72 characters (standards B3) are reworded by cutting the same series onto
a new branch, issue-96-start-gates-on-python3-hosts, and a new pull request; PR 148 is closed as superseded.
**Driver:** review/standards-reviewer/verify-01.md#B3; no-ai-attribution.md (subjects of 72 characters or fewer);
continuous-work.md Exception 1 (a force-push needs proof that no reversible path exists, and one does).
**Alternatives considered:** force-push the reworded series to the same branch — an Exception 1 action with a
reversible alternative; squash-merge — loses the spec-before-code commit history the orchestrator keeps.
**Evidence:** git log --format=%s f975a98..dce489d (88 and 86 characters).
**Supersedes:** none
**Artifacts touched:** the branch and pull request only

## DL-010 — 2026-12-23T06:27:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Fix inside this change the claim race CI run 51264321515 surfaced: a start whose create answers 422
already_exists while the re-read still finds no label is a claim refusal naming the claim label, not the raw error.
**Driver:** CI run 51264321515, job forge: test/forge/forge_claim_race.py::test_concurrent_claimers_leave_one_holder
(1 failed, 33 passed; the report job fails on that conclusion alone); issue-filing-discipline.md branch 1 (blocking).
**Alternatives considered:** a bounded re-read loop until the label shows — a sleep in the claim path, with no
documented bound on GitHub's lag; the same change to the GitLab twin — not observed there, a findings-ledger row.
**Evidence:** evidence/red/rework-2.txt (2 failed: the transport's HTTP 422 logged); evidence/green/rework-2.txt
(412 passed); src/payload/scripts/github_api/commands/claim.py _acquire_claim_label, _names_taken.
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/github_api/commands/claim.py, src/payload/test/github_wrapper_fixtures.py,
docs/findings-ledger.md
