# Prompt — issue #171: hold a rolled-back or skipped release in the lock

Tier: M — a new committed record with two readers (the update check and the update steps) plus a rollback verb and an integrity check, one design choice (where and how the hold is recorded and released); not S because AC-3 and AC-4 are kept.

Kind: FEATURE (it closes an observed gap: after `git revert -m 1 <update merge>` of an update applied by hand with `prompts/update.txt`, no closed update issue of the tag exists, `framework_update_check.decide` answers `available <tag>` again and `framework_update_issue.Filing._create` files the update issue again).

## Goal (the ask, issue #171)

A rolled-back release must stay unapplied on every machine, recorded in the commit that rolls it back. Today the only record of "do not apply this tag" is a closed update issue on the forge.

Acceptance criteria of the issue (draft, to be restated by the spec, not widened):

- AC-1 WHEN the committed lock records a hold for a release tag, the check SHALL answer `held <tag>` with its own reason and exit 11, without a forge call.
- AC-2 WHEN the check's record is `available <tag>` and the trunk's lock holds that tag, `file` SHALL create no issue and record the hold.
- AC-3 WHEN a rollback is prepared with the rollback verb, the hold for the reverted tag SHALL be written in the same commit as the revert.
- AC-4 IF the lock's release tag is older than the one in the previous trunk commit and the lock holds no hold for the newer tag, THEN the integrity check SHALL fail.
- AC-5 WHEN a release newer than the held tag is listed, the check SHALL treat it as any release.

Unchanged behaviour (draft):

- UB-1 A closed update issue of a tag SHALL CONTINUE TO read as `held <tag>: skipped`.
- UB-2 The label hold SHALL CONTINUE TO work as today.
- UB-3 Tags SHALL CONTINUE TO be never deleted or moved.

Work items on the issue (all in scope; #168, the installer engine and lock, is closed, so the second group is no longer waiting):

- Add the hold member to the lock and its reader
- The check and `file` honour it, with a test of the reverted merge
- A verb that writes the hold into a revert commit on a branch (AC-3 for `git revert -m 1`)
- `/framework-update` (both clients) and the check's doc describe the route
- `plan --release <previous> --rollback` writes the same hold
- The backwards-tag integrity check (AC-4) in `verify`

E2E: `src/payload/test/test_framework_update_check_e2e.py` gains "merge reverted, lock holds the tag: exit 11, no issue filed"; CI's test job runs it.

## Out of scope

Side effects already taken by an applied release; rules loaded in running sessions; the forge hold label (built, UB-2); withdrawing a release for every project (the issue's first open question: option (a), nothing new — a fix release is tagged and `update.minimum_release_age_days` limits the spread; the signed yank message is dropped); release notes and the release workflow (#173).

## Open questions of the issue — settled here as design choices (reversible; the design records each in the decision log)

1. Withdrawing a release for every project → option (a), out of scope (above).
2. The lock hold stays BESIDE the closed-issue skip (UB-1 requires the skip to keep working); it does not replace it.
3. How a held tag is released — by a pull request that deletes the hold, or by a verb — is the design's choice; AC-5 already releases it implicitly once a newer release is listed.

The design must also state where the hold lives for a project that has no installer lock (`config/framework-lock.json` absent), and say what the check does there (at least: behaves as today, UB).

## Integration points (verified on `origin/main` 1f6b0b6)

- `src/payload/scripts/framework_update_check.py` — `decide`, `_is_kept`, `exit_status`, `_line`, the result-file record states (`STATE_HELD`, `UPDATE_STEPS_REASONS`, `REASON_COOLDOWN`), the call-contract docstring; the installed tag comes from `.claude/FRAMEWORK_COMMIT` / `.kiro/FRAMEWORK_COMMIT`.
- `src/payload/scripts/framework_update_issue.py` — `file_step`, `Filing` (`_skipped`, `_create`), `held_record`, `REASON_SKIPPED`, `REASON_HOLD`, `LINE_HELD`.
- `src/payload/scripts/framework_installer/lock.py` — `Lock`, `render_lock`, `read_lock`, `read_lock_listing`, `LOCK_FORMAT`, the five members; `framework_installer/planning.py` (`plan`), `framework_installer/verifying.py` (`verify`), `framework_installer/cli.py`, `framework_installer/commands.py`.
- `scripts/toolchain_manifest.py` — `REQUIRED_KEYS` (this repository's own manifest, `config/toolchain.json`).
- `clients/claude/commands/framework-update.md`, the Kiro counterpart under `clients/kiro/`, `docs/framework-update-check.md`.
- Suites: `src/payload/test/test_framework_update_check*.py`, `src/payload/test/test_framework_update_issue*.py`, `src/payload/test/test_framework_install*.py` (or the installer's suite names), `test/e2e_installer/`.
- Reports: `docs/reports/framework-self-update-2026-11-29.md` ("5.8 Rollback", Appendix A), `docs/reports/framework-self-update-coordination-2026-12-20.md` (sections 3, 5, 9).

## What the spec must include

Tests that pin each acceptance criterion and each unchanged-behaviour clause, written test-first; the end-to-end check named above (the reverted-merge case through the real scripts against temporary git repositories), run by CI's test job. Standard library only, Python 3.9+, in everything shipped.
