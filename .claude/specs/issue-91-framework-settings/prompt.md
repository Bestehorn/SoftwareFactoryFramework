# Prompt — issue #91: framework settings, one committed file, a shipped schema and one accessor

Derived from issue #91 (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/91); no interview.

Type: FEATURE
Tier: L. The ask adds a new subsystem (a schema shipped with each release, a committed project file, a gitignored
machine file, one standard-library accessor) and makes a breaking change across it: the keys of
`config/delivery.json` and `config/gitlab.json` move into the new file in the same change, so both wrappers, the
merge steward, the hooks, the CI templates and both clients' texts move to the accessor together.

## Goal

Each settings topic has its own JSON file and its own reader, and agents learn the values from prose or by reading
the file. The update mechanism (#90, #93, #95) and the fleet keeper add more settings. One mechanism replaces the
per-topic readers: every script, hook and agent reads a value through the accessor, and an agent runs the command
instead of parsing a file. Operator decision 7 (`docs/reports/framework-self-update-coordination-2026-12-20.md`
§9): "One file for everything now".

## Scope (the ask)

- A schema shipped with the release: per key its type, default, allowed values, meaning and scope (`project` or
  `machine`), holding the `delivery.*` and `gitlab.*` keys.
- `config/framework.json` (committed, only the values the project changed) and `config/framework.local.json`
  (gitignored, machine-scoped keys only).
- One accessor with an importable function and a CLI: `get <key>` (value and origin), `list --json`,
  `set <key> <value>`, `check`, and `--trunk` (project keys from the fetched trunk copy).
- Every reader moves to the accessor: `hooklib.delivery_settings` and its gates, both wrappers,
  `gitlab_api/transport.py`, `merge_steward.py`, the CI templates, and the client texts of Claude and Kiro.
- Migration: a step in `prompts/update.txt` writes the new file from the old ones; the setup prompts write the new
  file; for one release the accessor answers `delivery.*` and `gitlab.*` from the old files when the new one is absent.
- The GitLab token gets a home outside the committed file; only the other `gitlab.*` keys move.
- The automated end-to-end check: a script the pipeline runs that drives the accessor's commands and one migrated
  reader.

## Out of scope (the issue says so)

The behaviour of the update keys (#90, #93, #95), `config/toolchain.json`, `credentials/` beyond the GitLab token's
new home.

## Acceptance criteria (draft, from the issue)

- AC-1 The release SHALL ship a schema naming per key its type, default, allowed values, meaning and scope.
- AC-2 The accessor SHALL resolve a value as default < `config/framework.json` < `config/framework.local.json`;
  `get <key>` SHALL print the value and its origin, `list --json` all keys.
- AC-3 IF a file carries an unknown key, a value the schema refuses, or a project-scoped key in the machine file,
  THEN `check` and `set <key> <value>` SHALL fail and write nothing.
- AC-4 WHEN called with `--trunk`, the accessor SHALL read project-scoped keys from the fetched trunk copy.
- AC-5 WHEN `config/framework.json` is absent and the old files exist, the accessor SHALL answer `delivery.*` and
  `gitlab.*` from them for one release; the migration step SHALL write the new file from the old ones.
- UB-1 A project with no settings file SHALL CONTINUE TO run with `merge: direct`, `verification: session`.
- UB-2 Every delivery and GitLab key SHALL CONTINUE TO have its current default and meaning.

## Open questions in the issue, and where they are settled

The issue's three open questions are decided in `decisions/decision-log.md`, from the report's proposals and
precedent, not asked: `config/aws_accounts.json` stays; the GitLab token's new home follows the GitHub PAT's
`credentials/` precedent; the fallback lasts one release.
