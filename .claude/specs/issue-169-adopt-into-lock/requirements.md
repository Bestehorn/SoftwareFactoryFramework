# Requirements — Adopt an existing project into the installer's lock (issue #169)

Tier M (DL-001). Siblings: #168 (the engine), #170 (ownership classes, merge, gate), #171 (rollback and hold).

## Overview

A project installed before the installer engine existed holds framework files but no `config/framework-lock.json`,
so `plan` and `apply` refuse it and every update is an inventory by hand (`prompts/update.txt` step 4). This change
adds one engine verb, `adopt`, that writes the lock for such a project from what its files already hold, and changes
none of them. Adoption is two pull requests per project, one project at a time: PR A runs `adopt` and commits the
lock; PR B is the project's next normal update, which runs from that lock. An operator document shipped to every
project describes both, and the update and setup prompts name `adopt` for a project without a lock.

Out of scope (issue #169): running the adoption in this repository or in any other project; the engine, the classes
and the hold themselves (#168, #170, #171); moving a project's local fixes into the framework, a precondition the
operator owns (the operator document's Step 0a).

## Glossary

- **Target release** — the release tag `adopt --release` names; the lock `adopt` writes is a lock at that release. It
  ships `src/payload/scripts/framework_installer/layout.json`.
- **Candidate** — a framework version a project file may have been installed from: each release tag of the framework
  source that orders before the target release and that the target's commit contains, and the commit a marker names
  (DL-003, narrowed by DL-006).
- **Marker** — `.claude/FRAMEWORK_COMMIT` or `.kiro/FRAMEWORK_COMMIT` (`framework_update_check.MARKER_PATHS`), the
  line `<framework sha> <YYYY-MM-DD> <release tag>` an update writes.
- **Base** — the candidate whose content a `merged` file equals at adoption, recorded per file in the lock (DL-002);
  the first update merges against it.
- **Recorded class** — a path's ownership class in the lock (#170): `managed`, `merged`, `seeded`, `tolerant`,
  `project`.
- **PR A / PR B** — the adoption pull request, and the first normal update after it.

## Requirements

### Requirement 1 — the lock `adopt` writes

**User story:** As an operator of a project installed by hand, I want the installer to record what my files already
are, so that the next update can run from a lock without my re-installing anything.

- **AC-1** WHEN `adopt` runs in a project that holds no lock, the installer SHALL write `config/framework-lock.json`
  and `config/framework-lock.sha256` for the target release and SHALL change no installed file. For each path the
  target release installs, it SHALL record a file whose content equals the target release's file as `managed` at that
  release (the class its layout row names, where the row names one, as `install` records it); a file whose content
  equals a candidate's file as `merged`, with that candidate recorded as its base; and any other file as `project`.
  A file at a path whose layout row names `seeded` or `tolerant` SHALL be recorded with that class, as `install`
  records it, a differing `tolerant` file listed as left to the update run's merge.

### Requirement 2 — finding the base

**User story:** As an operator, I want to see which framework version each of my files came from, so that I can
check the adoption before I merge it.

- **AC-2** WHEN the project holds no marker, `adopt` SHALL find the base of each file it records `merged` by comparing
  the file's content with the content of the release tags among the candidates, and SHALL print, for each such file,
  the release tag or the marker it chose. WHEN the project holds a marker, the commit the marker names SHALL be a
  candidate beside those release tags.

### Requirement 3 — the update settings

**User story:** As an operator, I want an adopted project to carry the update settings a new install asks for, so that
the daily update check and the update run know where the framework is.

- **AC-3** WHEN the project's settings leave `update.mode` or `update.source_url` at its default, `adopt` SHALL
  record `update.mode` as `ask` and `update.source_url` as the framework source's URL, a directory's `origin` URL,
  and SHALL keep each of the two values the project's settings already set.

### Requirement 4 — every client tree, and overlays proposed

**User story:** As an operator of a Claude Code, a Kiro or a dual project, I want adoption to work in my project and
to show me which of my local changes recur, so that I can record them as overlays instead of owning whole files.

- **AC-4** `adopt` SHALL complete in a Claude-only, a dual and a Kiro-only project, and SHALL print each recurring
  line replacement across the files it records `project`, whose text the target's file holds, as a proposed overlay,
  without recording it.

### Requirement 5 — the first update after adoption

**User story:** As an operator, I want the update after adoption to be an ordinary update, so that adoption is a
one-time step.

- **AC-5** WHEN `adopt` has finished and its lock is committed, the next update SHALL run from that lock with `plan`
  and `apply` and no further adoption step, and the lock that `apply` writes SHALL hold no base record.

## Unchanged behaviour

- **UB-1** A project that already has a lock SHALL CONTINUE TO update with `plan` and `apply` without `adopt`, and a
  lock without base records SHALL CONTINUE TO render and read as it does today.
- **UB-2** Forge-facing tests SHALL CONTINUE TO use ephemeral `sff-test-*` repositories only.

## Residuals

- Releases `v2026.11.09` to `v2026.12.26` ship no `layout.json`, so the first target release is the first one that
  ships `adopt` (research `codebase.md`).
- `config/gitlab.json` is gitignored: in a linked worktree `adopt`'s migrate-first refusal (DL-004) does not see the
  main checkout's copy; the operator document's precondition covers it.
- A project that holds the lock and no `scripts/framework_install.py` fails `run_checks.py`'s `framework-verify` only
  where its `run_checks.py` already names that check; PR B installs the engine.
- An installed engine older than `adopt` reads a lock with base records without them: an edited `merged` file becomes
  a conflict and `verify` names it `release differs`.
- Overlay proposals pair differing lines only; a difference that changes the number of lines is not proposed.

## User Prompts

2026-12-30, the operator, via `/auto-work`:

> /auto-work

The run selected issue #169. The issue's own prompt, quoted in its body (filed at the operator's request on
2026-12-27):

> use the issue intake agent to file the issues that are open and not on the backlog
