# Decision Log

## DL-001 — 2026-12-23T23:10:05Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: a new payload script, three settings keys plus a URL key, one session-start line, caller text in both clients and the setup prompts, one design choice per open question.
**Driver:** the issue's ask and its "Tier: M" line; proportionality.md tier table (several components, a design choice).
**Alternatives considered:** S: rejected, a new script with a lock, a network call and a result-file contract is a new interface.
**Evidence:** issue #90 body "Where" and "Work items".
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-002 — 2026-12-23T23:10:05Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The framework URL is a project-scoped settings key `update.source_url` (string, default empty) that the setup and update prompts record from the framework clone's `origin`; an empty value means the check is not configured: no network, no write, its own exit status.
**Driver:** issue #90 open question 1 and work item "Record the framework's URL at install and update".
**Alternatives considered:** A `source` field in `config/toolchain.json`: rejected, that file is this repository's own manifest (no product file writes or names it), so no other project has it. A schema default naming the public repository: rejected, a mirror or fork install would silently check the wrong remote.
**Evidence:** report coordination-2026-12-20 §4 "What" ("a settings key or the lock's proposed source field (open, issue 90)"); Grep of `prompts/ clients/ src/ templates/` for `toolchain.json`: no file; `prompts/update.txt` step 1 (`git -C <framework> ls-remote --tags origin`).
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-003 — 2026-12-23T23:10:05Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The check decides only current, available `<tag>`, and held `<tag>` for the cooldown; the result file's format also carries "update in progress, issue N" and "held" for a skipped release or a hold, which the update steps of #93 write, and the check keeps such a state while the newest tag is the one it names.
**Driver:** issue #90 open question 2; AC-4 lists all four states.
**Alternatives considered:** The check reads the forge for issues and the hold label: rejected, the check is credential-free (AC-3) and the report puts those reads in the update steps.
**Evidence:** report §5 step 1 "record "update in progress, issue N" in the local result file"; §5 "Skipping a release"; §3 "The hold".
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-004 — 2026-12-23T23:10:05Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** `update.minimum_release_age_days` defaults to 2 in the schema, counted from the date in the tag's name (`vYYYY.MM.DD[.N]`); this change writes no settings file for this repository.
**Driver:** issue #90 open question 3; `ls-remote` returns no dates.
**Alternatives considered:** Default 0: rejected for the shipped schema, the report's "2 elsewhere" is the value for installed projects. Tagger date: rejected, it needs a fetch of the tag object.
**Evidence:** report §4 "Cooldown" ("default proposal: 0 here, 2 elsewhere ... counted from the tag's date"); `git ls-files config` lists no `config/framework.json` here.
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-005 — 2026-12-23T23:10:05Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The per-machine offset is deterministic: derived from a hash of the host name, between zero and one hour, added to the interval.
**Driver:** AC-2 "a per-machine random offset"; a test must be able to state the exact threshold.
**Alternatives considered:** A fresh random draw per check: rejected, it makes AC-2 untestable without seeding and lets one machine check twice in a short span.
**Evidence:** report §4 "Throttle" ("A random offset of up to an hour").
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-006 — 2026-12-23T23:35:07Z — issue-work-orchestrator — phase:DESIGN

**Decision:** `update.mode` defaults to `ask`; a project brought current by `prompts/update.txt` is never asked, so the default is the issue's recommended mode.
**Driver:** issue #90 work item "the setup prompts asking the mode once (`ask` recommended)".
**Alternatives considered:** Default `off`: rejected, an updated project would never learn of a release. Default `auto`: rejected, it applies updates nobody chose.
**Evidence:** report §9 answer 1; §3 "At install".
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-007 — 2026-12-23T23:35:07Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The check carries its own release-tag parser (with a calendar-date check), its own raising `common_git_dir` and its own atomic writer, rather than importing `hooklib`, `ci_outage_mode.git_common_dir` or `framework_settings._replace`; a payload test holds the parser to `hooklib`'s order.
**Driver:** a payload script cannot import `hooklib` (installed under the hooks directory); `git_common_dir` calls `sys.exit`; `_replace` is private and names a settings file in its error.
**Alternatives considered:** Path-load `hooklib` from the script: rejected, it binds a shipped script to the hooks directory's layout.
**Evidence:** `ci_outage_mode.git_common_dir`; `framework_settings._write_atomically`; `hooklib.RELEASE_TAG_RE`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-008 — 2026-12-23T23:35:07Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Exit statuses 0 current, 10 available, 11 held or in progress, 12 busy, 13 off, 14 not configured, 1 error, 2 usage; a throttled call exits with its recorded state's status, so a keeper tick sees "available" on every tick.
**Driver:** issue #90 work item "state the keeper tick's call contract".
**Alternatives considered:** A throttled call exiting 0: rejected, the tick could not tell a throttled "available" from "current".
**Evidence:** framework-self-update-2026-11-29 §5.3 (0/10/1/2 precedent).
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-009 — 2026-12-23T23:35:07Z — issue-work-orchestrator — phase:DESIGN

**Decision:** "Waits for approval" is a boolean `waiting_for_approval` on the `in-progress` record, written by the update steps; the session-start hook reads only the result file and the marker and loads no settings.
**Driver:** issue AC-5 (no network, no block); only the update steps know an approval is pending.
**Alternatives considered:** The hook reads `update.mode` through `hooklib._settings_module`: rejected, more hook work for a value the record can carry.
**Evidence:** issue #95 AC-1/AC-2 (the approval label); `gate_reinject.run`.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-010 — 2026-12-23T23:35:07Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The listing refuses a URL that starts with `-` or contains `::`, and sets `GIT_TERMINAL_PROMPT=0` only in that one child's environment dict; no `CONTRACT_VERSION` bump is owed.
**Driver:** `<transport>::` starts a remote helper (`ext::` runs a command); `no-environment-vars.md` clarification 2 permits a per-invocation scope; the hook gains only an information line.
**Alternatives considered:** `-c protocol.allow=` allow-list: left to review. A bump: rejected, no state field, verdict or acknowledgement key changes.
**Evidence:** gitremote-helpers, git-remote-ext; `framework_settings.isolated_git_env`; `src/hooks/MIGRATION.md` §3.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-011 — 2026-12-24T00:02:10Z — issue-work-orchestrator — phase:DESIGN

**Decision:** All 12 distinct B findings of design iteration 1 accepted, none rejected: the check reuses `framework_settings.write_atomically` (made public), adds `-c core.askPass=` and drops `GIT_ASKPASS`/`SSH_ASKPASS` from the child, sends git's output to temporary files in the shared git directory instead of pipes, refuses an `http(s)` URL carrying user information, and re-decides a throttled record against the caller's installed tag.
**Driver:** review/*/iteration-01.md: ST1-1; SR1-2=SE1-2=BP1-2; SE1-3=BP1-1; SE1-1; DO1-1=SR1-1; TA1-1..7; SR1-3.
**Alternatives considered:** `GIT_ASKPASS` set to empty instead of removed (SE1-2): equivalent under `git_prompt`; removal plus `core.askPass=` chosen as the two lanes' common form. `-c protocol.allow=` pin (SE1-4 residual): adds a mechanism, left as a residual.
**Evidence:** git `prompt.c` `git_prompt`; CPython `subprocess.run` post-kill `communicate`, bpo-43346; git-config `transfer.credentialsInUrl`; `framework_settings._write_atomically`.
**Supersedes:** DL-007 (its atomic-writer part only); DL-010 (its environment part, extended)
**Artifacts touched:** requirements.md, design.md

## DL-012 — 2026-12-24T00:10:16Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The framework URL is recorded by a second form of the check, `framework_update_check.py record-source --framework <path>`, which reads `remote get-url origin` captured, strips an `http(s)` URL's user information (scheme in any case) and stores it with `framework_settings.set_value`, printing no URL; the prompts run that one command.
**Driver:** SE2-1 (B): an agent running `remote get-url origin` itself puts a token in the session, against `update.txt` "Settings" item 1 and setup-kiro's "NEVER echo credential contents".
**Alternatives considered:** The review's `sed` pipeline inside `$(...)`: rejected, the Kiro setup may run under PowerShell, which has no `sed`, and a prompt-side regex is untested. A `python -c` one-liner: rejected, untestable text in a prompt.
**Evidence:** review/security/iteration-02.md#SE2-1; Grep of `prompts/` for `sed -`: only in the forbidden-pattern lists.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-013 — 2026-12-24T00:10:16Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A project updated with `prompts/update.txt` meets the mode question too (update step 1 puts the setup prompt's global rules in force) unless `config/framework.json` sets `update.mode`; the default `ask` stands when unanswered.
**Driver:** SR1-5 (C), SR2-4 (D): DL-006's "never asked" was wrong on the facts.
**Alternatives considered:** none
**Evidence:** `prompts/update.txt` step 1; setup-claude Rule 7 under `## GLOBAL EXECUTION RULES`.
**Supersedes:** DL-006 (its "never asked" clause; the default `ask` stands)
**Artifacts touched:** design.md

## DL-014 — 2026-12-24T00:39:59Z — issue-work-orchestrator — phase:TASKS

**Decision:** Design approved at iteration 4 (all six lanes READY, remaining C findings applied in the final pass); tasks approved after iteration 1 once the one B (a test name missing from T2, raised by two lanes) is present in `tasks.md`, checked by the orchestrator, with no second tasks review.
**Driver:** review/*/iteration-03.md and iteration-04.md verdicts; SRT1-1 = TT1-1 is a missing name with no design choice.
**Alternatives considered:** A tasks iteration 2: rejected as disproportionate for one name the orchestrator can verify by search.
**Evidence:** review/test-architect/iteration-04.md "Verdict: READY"; review/security/iteration-04.md "Verdict: READY"; review/spec-review-agent/tasks-iteration-01.md#SRT1-1.
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-015 — 2026-12-24T03:04:46Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Rework round 1 takes all three refutations: the hook requires a calendar date in the record tag (D7 step 3 restated; the security sentence "the same way" becomes true), and rows cover every record-source failure branch and an invalid until; lane notes STV-1 fixed, SE-V1 a ledger row, STV-2, STV-3 and SE-V2 no change.
**Driver:** evidence/verify/verifier-report.md F-1 (v2026.13.45 printed), F-2 (get-url timeout and empty-output mutants survive), F-3 (_is_until mutant survives); review/standards/verify-01.md STV-1; review/security/verify-01.md SE-V1.
**Alternatives considered:** make hooklib.release_tag_key check the date (changes the #92 freshness check, rejected); restate AC-5.3 to drop the calendar date (weakens the glossary, rejected).
**Evidence:** evidence/verify/verifier-report.md section 5; gate_reinject.update_line; framework_update_check._origin_text, _origin_url, _is_until.
**Supersedes:** none
**Artifacts touched:** design.md (D7 step 3), src/hooks/gate_reinject.py, src/hooks/tests/test_framework_update_line.py, src/payload/test/test_framework_update_check.py, docs/findings-ledger.md
