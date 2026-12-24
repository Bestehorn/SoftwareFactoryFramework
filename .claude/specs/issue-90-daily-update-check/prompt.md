# Issue #90 — Daily framework update check per machine

Source: https://github.com/Bestehorn/SoftwareFactoryFramework/issues/90 (Origin: human-request; Subject: product;
Tier M). Depends on #91 (framework settings, closed). Blocks #93 (the update issue and its lock) and #95 (the command
and the update run). Design and decisions: `docs/reports/framework-self-update-coordination-2026-12-20.md` sections 4,
6 and 9 (answers 1 and 5).

## Ask (verbatim from the issue)

A project learns of a new framework release only when someone runs `prompts/update.txt`. Each machine shall check for
a newer release tag about once a day, deterministically and without model tokens, and record the result locally for
every session of the clone.

> Use the issue intake agent to file the issues for the update mechanism

## Draft acceptance criteria (from the issue)

- AC-1 The settings schema SHALL define `update.mode` (`auto` | `ask` | `off`), `update.check_interval_hours`
  (default 24) and `update.minimum_release_age_days`; WHERE the mode is `off`, the check SHALL make no network call and
  write nothing.
- AC-2 WHEN the stamp in the clone's shared git directory is younger than the interval plus a per-machine random
  offset, the check SHALL exit without network use; WHEN another process holds the check lock, it SHALL skip without
  waiting.
- AC-3 WHEN the stamp is stale, the check SHALL run one credential-free `git ls-remote --tags` against the framework
  URL, compare the newest release tag with the marker's tag, and write the stamp only on success.
- AC-4 The check SHALL write a result file beside the stamp with exactly one state: current; available `<tag>`;
  available but held (cooldown, skipped release, hold); update in progress, issue N.
- AC-5 WHEN the result file says available, in progress or (mode `ask`) waiting for approval, the session-start hook
  SHALL print one line and SHALL NOT use the network or block.

## Unchanged behaviour (from the issue)

- UB-1 Hooks SHALL CONTINUE TO make no network call; the check runs only from steps that already use the network.
- UB-2 `prompts/update.txt` SHALL CONTINUE TO install the newest release tag (#77, predecessor).

## Work items (the issue's checklist)

Settings keys; the check script (callable by a later fleet-keeper tick); the session-start line; the calls from Remote
Sync, `/continue-work` and `/close-session` (Claude and Kiro); the setup prompts asking the mode once (`ask`
recommended); unit tests and the automated end-to-end check; `docs/forLLMConsumption.md` and the topic docs; record
the framework URL at install and update; state the keeper tick's call contract in the topic doc.

## Out of scope (from the issue)

Creating the update issue and its claim, and applying the update (#93, #95); the fleet keeper's tick calling the check.

## Open questions (from the issue) — settled at CLASSIFY from the report and the code, recorded in the decision log

1. Where the check reads the framework URL.
2. Which component writes "held" and "in progress, issue N".
3. The cooldown default.
