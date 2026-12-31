# Decision Log

## DL-001 — 2026-12-29T08:30:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, kind FEATURE; the issue's three open questions are settled as design choices, not operator questions.
**Driver:** the ask keeps AC-3 (rollback verb) and AC-4 (backwards-tag integrity check) beside AC-1/AC-2, so the issue's own "S if only AC-1 and AC-2" does not apply; each open question is reversible and the issue body proposes an answer (option (a); UB-1 keeps the skip).
**Alternatives considered:** tier S with AC-1/AC-2 only (drops two work items the issue lists); asking the operator (reversible choices are never asked, `continuous-work.md`).
**Evidence:** issue #171 body "Tier: M — … S if only AC-1 and AC-2 are kept", "Work items", "Open questions"; #168 closed (`get-issue 168` state closed).
**Artifacts touched:** `prompt.md`, `qa_log.md`

## DL-002 — 2026-12-29T09:45:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The hold is an optional `held_releases` member of the installer lock `config/framework-lock.json`, `LOCK_FORMAT` stays 1; a project without a lock reads no hold.
**Driver:** prompt open question "where the hold lives"; the ask names the lock; an older engine reads only the members it names (`framework_installer/lock.py` `read_lock`, `_check_format`), so a format bump would make a rolled-back engine refuse the lock.
**Alternatives considered:** a separate `config/framework-hold.json` (a second record kept in step); a member of `config/toolchain.json` (this repository's promotion manifest, absent in projects); a format bump.
**Evidence:** `design.md` D1; `framework_installer/lock.py` `_check_format`, `_text`, `_names`, `_files`.
**Artifacts touched:** `requirements.md`, `design.md`

## DL-003 — 2026-12-29T09:45:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The check reads the working tree's lock with a lenient standard-library reader in `framework_update_check` (`lock_holds`); `file` reads the trunk's lock with `git show <trunk ref>:config/framework-lock.json` after its own fetch; a `rolled-back` record is never kept.
**Driver:** AC-1.3 (no forge call, no process) and AC-2.1 (a working tree lagging the trunk); `framework_update_check.py` and `framework_update_issue.py` are installed where the engine package is not.
**Alternatives considered:** `file` reading the working tree's lock (misses AC-2.1's case); keeping the record as `skipped` is kept (outlives a deleted hold).
**Evidence:** `design.md` D2, D3; precedents `installed_tag`/`_marker_tag` and `trunk_installed_tag`.
**Artifacts touched:** `design.md`

## DL-004 — 2026-12-29T09:45:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The rollback verb is the engine's `framework_install.py rollback --merge <commit>` (revert `-m 1` plus the hold in one commit, never pushes); `plan --rollback` names the hold and `apply --rollback` writes it; `verify` checks the backwards tag against `HEAD^1` only without `--offline`; a hold ends by a newer release or a PR deleting it.
**Driver:** prompt open question 3 and the issue's work items; `plan` writes nothing (#168 AC-4.7); `verify --offline` starts no process (#168 AC-6.2, pinned by `test_verify_offline_no_process_no_socket`).
**Alternatives considered:** a verb in `framework_update_issue.py` (cannot import the engine); a `release-hold` verb (outside the ask); the history check under `--offline` (breaks UB-6).
**Evidence:** `design.md` D4–D7 and its flagged deviations.
**Artifacts touched:** `design.md`

## DL-005 — 2026-12-29T09:36:20Z — spec-author — phase:DESIGN

**Decision:** AC-3.3's outlasting post-commit case is provoked by the `subprocess.run` stand-in running the real `commit` and then raising `subprocess.TimeoutExpired`; `COMMIT_TIMEOUT_SECONDS` is not lowered.
**Driver:** review iteration 03 test-architect C11, spec-review C1, devops C1 (the case named no seam for the hooked commit's bound).
**Alternatives considered:** a real hook with `git.COMMIT_TIMEOUT_SECONDS` lowered by `monkeypatch` (devops C1): the commit can time out before it moves `HEAD`, so a restore to `HEAD` would pass the case (test-architect C11).
**Evidence:** `framework_installer/git.py` `IsolatedGit.run` (`except subprocess.TimeoutExpired` raises `GitCallError`), `IsolatedGit._spawned` (calls `subprocess.run`); review/test-architect/iteration-03.md#C11.
**Artifacts touched:** `design.md`

## DL-006 — 2026-12-29T10:05:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** At the tier-M cap (iteration 04, A+B = 1) the design is approved as reviewed; the one open B (standards B1, requirements Residuals one line over the ten-line cap) is applied by its own proposed edit and checked by a line count, not by a fifth round.
**Driver:** `spec-phase-review.md` § Cap, recommended option 1; review/standards-reviewer/iteration-04.md#B1 (a mechanical restatement adding nothing); test-architect iteration 04 TEST-READY, 20 COVERED, 0 GAP.
**Alternatives considered:** one more full round (nothing but a line count to re-check); recording B1 as a residual (it would itself overflow the Residuals cap).
**Evidence:** review/review-latest.md (iteration-04 aggregate); review/<lane>/iteration-04.md verdicts.
**Artifacts touched:** `requirements.md`, `design.md`, `review/review-latest.md`

## DL-007 — 2026-12-29T11:20:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The check's guarded tag reading is the public `framework_update_check.is_release_tag(*, value)`, which every later caller in D2's list uses; `commands.MESSAGE_NO_COMMIT` keeps `release_commit`'s exit-1 message unchanged after it moves onto `resolve_commit`.
**Driver:** design D2 names the reading but not its symbol (IMPL 1.3 report); UB-7 pins `release_commit`'s behaviour (IMPL 1.4 report).
**Alternatives considered:** a private name (`lock.py` and `commands.py` import it, so it must be public); raising `MESSAGE_NOT_COMMIT` on exit 1 (changes the `install` error text).
**Evidence:** `src/payload/scripts/framework_update_check.py` `is_release_tag`; `src/payload/scripts/framework_installer/commands.py` `release_commit`.
**Artifacts touched:** `src/payload/scripts/framework_update_check.py`, `src/payload/scripts/framework_installer/commands.py`

## DL-008 — 2026-12-29T11:35:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** `read_record`'s unguarded `_is_release_tag` (a result-file tag whose counter passes the integer digit limit raises `ValueError`) is left as is and recorded as a findings-ledger row, not fixed in this change.
**Driver:** `issue-filing-discipline.md` branch 4: no observed failure (the result file is the check's own output), and UB-4 keeps `read_record`'s behaviour; the IMPL 1.3 report named it.
**Alternatives considered:** point `_is_release_tag` at `is_release_tag` now (changes an existing reader no criterion covers).
**Evidence:** `src/payload/scripts/framework_update_check.py` `read_record`, `_is_release_tag`; `docs/findings-ledger.md` row "update check read_record".
**Artifacts touched:** `docs/findings-ledger.md`

## DL-009 — 2026-12-29T15:40:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The leak of a missing `file:` source's path form into a fetch failure's reason (#168 code) is recorded as a findings-ledger row, not fixed here.
**Driver:** `issue-filing-discipline.md` branch 4: seen only in a TEST 5.1 probe, outside every criterion of #171; which forms of a `file:` URI to scrub is a design choice of #168 D8.
**Alternatives considered:** add the URI's path form to `FrameworkSource.forms` now (changes #168's source handling, no criterion here covers it).
**Evidence:** `src/payload/scripts/framework_installer/git.py` `FrameworkSource.of` (a source that is not a directory keeps only `(source,)`); TEST 5.1 report quoting `fatal: '<path>/no-framework.git' does not appear to be a git repository`.
**Artifacts touched:** `docs/findings-ledger.md`

## DL-010 — 2026-12-29T20:05:00Z — issue-work-orchestrator — phase:PR

**Decision:** The rebase onto `origin/main` (`369a602`, then `fcbda63`) keeps both sides of every conflict: #173's and #171's docstring clauses, fixture notes and `NAME_` constants in `test_framework_update_issue.py`, and both appended tests in `test_framework_installer_git.py`.
**Driver:** `git rebase origin/main` stopped twice with a content conflict (`b3efd78`, then `9e4114f`); both sides added independent text at one anchor.
**Alternatives considered:** Either side wholesale (drops #173's contract-line rows or #171's hold rows, and a CI regression test or AC-3.3's test).
**Evidence:** `.claude/agent-state/code-merge-reviewer/decision-log.md` DL-001, DL-002; affected tests "486 passed" after the first rebase, "67 passed" (installer git, commands, verifying, lock) after the second.
**Artifacts touched:** `src/payload/test/test_framework_update_issue.py`, `src/payload/test/test_framework_installer_git.py`

## DL-011 — 2026-12-29T20:06:05Z — issue-work-orchestrator — phase:PR

**Decision:** The six detect-secrets hits in `evidence/verify/iteration-2-r3-merge-no-release.txt` and `evidence/verify/mutant-wave-4.txt` are recorded in `.secrets.baseline` as audited false positives; the captures are not edited and no path is excluded from the scan.
**Driver:** `run_checks.py --group security` failed `security/detect-secrets` with "Hex High Entropy String" at those six locations, each a quoted git object id in captured pytest output.
**Alternatives considered:** An inline `pragma: allowlist secret` (edits a capture, which then no longer is the run's output); excluding `evidence/` in the baseline's `should_exclude_file` (stops scanning every future capture, where a real token could land).
**Evidence:** `detect_secrets scan --baseline .secrets.baseline` added exactly those six entries; `detect_secrets.pre_commit_hook --baseline .secrets.baseline` over the two files then exited 0; `detect_secrets/util/path.py` `convert_local_os_path` turns the baseline's `\` paths into `/` on Linux, so CI matches them.
**Artifacts touched:** `.secrets.baseline`

## DL-012 — 2026-12-30T13:48:32Z — code-merge-reviewer — phase:PR

**Decision:** `origin/main` (`f6ff05b`, #182's framework root) is merged with `--no-ff` as `4545e7e`; the one conflict hunk, both sides' sections appended after `test_the_public_helpers_answer_as_their_private_forms` in `test_framework_update_check.py`, keeps #171's hold section and then #182's framework-root section, and #182 asks no change of #171's lock reads.
**Driver:** PR #208 is pushed, so a merge, not a rebase; #182 design D9 puts the update scripts' installed tag, settings, git and trunk read under the framework root, and D11 leaves `framework_installer` at its working directory (#174, #185).
**Alternatives considered:** Either side of the hunk wholesale (drops #171's AC-1.1 to AC-1.3 and AC-5.1 rows, or #182's AC-2.1, AC-2.3 and AC-3.1 rows); re-pointing `working_tree_holds` and `trunk_holds` at the root by hand (#182's `main` already gives both the root through `run_check(root=roots.framework)` and `Project(root=roots.framework)`).
**Evidence:** `framework_update_check.working_tree_holds(root=clone.root)` beside `installed_tag(root=clone.root)`; `framework_update_issue.trunk_holds` through `Project.git`; affected tests "467 passed" and "235 passed"; a discarded probe from a configured target answered `held <tag>: rolled-back` from the root's lock and `available` with the lock in the target only ("2 passed").
**Artifacts touched:** `src/payload/test/test_framework_update_check.py`

## DL-013 — 2026-12-30T14:15:15Z — code-merge-reviewer — phase:PR

**Decision:** `origin/main` (`cc6d09e`: #188, #177) is merged with `--no-ff` as `f2ae569`; the one hunk in `docs/forLLMConsumption.md` keeps #171's rewritten installer-engine bullet and then #177's new `install_mode.py` bullet; DL-012's probe becomes the committed test `test_the_hold_from_a_configured_target_is_read_from_the_framework_roots_lock` (`5eceb40`).
**Driver:** PR #208 is pushed, so a merge, not a rebase; #177's side of the hunk carries the installer bullet unchanged from the merge base, so only #171 edited it and only #177 added the new bullet; the coordinator asked for the probe as a test.
**Alternatives considered:** Either side wholesale (drops #171's rollback and `held_releases` text, or #177's install-mode entry).
**Evidence:** `git diff HEAD` and `git diff MERGE_HEAD` of the map each show only the other side's change; the map is 22,431 bytes; with `main` mutated to `run_check(root=working)` the new test failed both cases ("2 failed"); `test_framework_update_check.py` "249 passed"; installer commands, git, lock, verifying "67 passed".
**Artifacts touched:** `docs/forLLMConsumption.md`, `src/payload/test/test_framework_update_check.py`
