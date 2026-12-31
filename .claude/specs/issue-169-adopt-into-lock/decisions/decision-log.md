# Decision Log

## DL-001 — 2026-12-31T02:34:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one new engine verb (`adopt`) across the lock, the classes and the settings, with a design choice in how the base is found; plus the operator document and the prompt lines.
**Driver:** issue #169 body, "Tier: M" line and its Ask; `proportionality.md` tier table (several components, a design choice).
**Alternatives considered:** S — rejected, a new verb with a new lock member is a new interface.
**Evidence:** `research/codebase.md` §1 (verbs, `Lock`), §4.
**Artifacts touched:** decisions/decision-log.md

## DL-002 — 2026-12-31T02:34:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 1: the base is recorded PER FILE, in a new optional member of the format-1 lock, for each file `adopt` classes merged; the lock's `release_tag` stays the one release the project is adopted at.
**Driver:** AC-1 "merged with that version as its base"; with one base per project, `merge_bases` would merge an older file against the lock release's content, so base equals theirs and the update would keep the old content.
**Alternatives considered:** one release per project — rejected for the reason above; record such a file as managed with its installed digest — rejected, AC-1 names merged, and online `verify` would report it `release differs`.
**Evidence:** `framework_installer/lock.py` `Lock` (one `release_tag`); `commands.py` `merge_bases`, `merged_content`; `verifying.py` `check_release`; #170 design D1 (optional members, no format bump).
**Artifacts touched:** decisions/decision-log.md

## DL-003 — 2026-12-31T02:34:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The candidate earlier versions are every release tag the cache holds plus the commit a marker names; a file's base is found by CONTENT, not by the target layout's source path, because the four projects' install commits predate today's source tree.
**Driver:** AC-2; `git ls-tree` of 5a18930, b5ccd93 and 510b377 shows `claude-agents/`, `claude-commands/`, `kiro-prompts/` and no `clients/`, which first appears at `v2026.11.09`; a base equal to the installed content merges to the target whatever path it came from.
**Alternatives considered:** match only at the target row's source path — rejected, no October install would match anything.
**Evidence:** `git ls-tree --name-only` of those three commits and of `v2026.11.09` (run 2026-12-31T02:34Z); `research/codebase.md` §3 (markers).
**Artifacts touched:** decisions/decision-log.md

## DL-004 — 2026-12-31T02:34:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 2: `adopt` runs AFTER `framework_settings.py migrate`; where an old settings file exists without `config/framework.json`, it refuses with the settings module's migrate-first message and changes nothing.
**Driver:** AC-3 writes `update.mode` and `update.source_url`; `set_value` refuses every project key in that state.
**Alternatives considered:** run migrate inside adopt — rejected, migrate deletes the old files and is its own reviewed step.
**Evidence:** `framework_settings.py` `_refuse_beside_old_files`, `MESSAGE_MIGRATE_FIRST`, `migrate`.
**Artifacts touched:** decisions/decision-log.md

## DL-005 — 2026-12-31T02:34:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 3: the operator document ships, under `templates/docs/` with an exact `layout.json` row, written project-agnostic.
**Driver:** the Ask "the framework also ships the document"; `templates/docs/README.md` admits only project-agnostic documents and ships them through a layout row.
**Alternatives considered:** keep it in `docs/` — rejected, `docs/README.md` says `docs/` is never installed into a project.
**Evidence:** `templates/docs/README.md`; `docs/README.md`; `layout.json` row of `codebuild-ci-backup-mechanism.md`.
**Artifacts touched:** decisions/decision-log.md

## DL-006 — 2026-12-31T03:01:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept design D2/D3. A per-file base names either a release tag or a marker PATH; the commit is read from the marker file whenever the base is read, never stored. The candidate tags are only those that order before the target and whose commit the target's commit contains, which narrows DL-003's "every release tag".
**Driver:** `lock.py` module docstring: the lock holds "no URL, no commit and no digest" (#168 AC-2.4, detect-secrets on quoted hex). D2's validation needs each base to order before the lock's release.
**Alternatives considered:** store the commit in `bases` (rejected: breaks #168 AC-2.4); keep every tag (rejected: a side-branch or newer tag is not a version the project installed).
**Evidence:** `framework_installer/lock.py` docstring; `design.md` D2, D3.
**Supersedes:** DL-003 (its candidate set only; the content matching stands)
**Artifacts touched:** design.md

## DL-007 — 2026-12-31T03:01:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept the remaining design choices as written: D1 (verb, refusal order, `BranchRule`, shared checks on `ReleaseCommand`, no `--group`/`--plan-only`), D4 (classification; a project path takes the target's digest; a differing tolerant file goes to `left_to_merge`), D5 (an unreadable base is a conflict in apply and `release differs` in verify), D6, D7, D8 (groups inferred), D9 to D13. The design review panel tests them.
**Driver:** the spec author's report; each choice lists its alternative in design.md.
**Alternatives considered:** per design.md, one per decision.
**Evidence:** `design.md` D1 to D13.
**Artifacts touched:** none
