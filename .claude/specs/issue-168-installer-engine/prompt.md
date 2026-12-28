# Prompt — issue #168: installer engine (install, plan, apply, verify from a committed lock)

Type: FEATURE
Tier: L — a new subsystem (the engine, its lock and its bare cache) wired into the update run, the project CI
templates and both clients; the issue's three work-item groups (lock and verify; plan and apply; install) are the
split order if it outgrows L.
Source: GitHub issue #168, filed 2026-12-27 through issue intake at the operator's request; derived without an
interview (`qa_log.md`).

## Goal

Ship a standard-library installer engine that installs and updates a project from a framework release recorded in a
committed lock, so that files unchanged since install are replaced by a script instead of by the prose merge of
`prompts/update.txt`. The operator's words, quoted on the issue: "use the issue intake agent to file the issues that
are open and not on the backlog" — the batch #168 (this), #170 ownership classes, #169 adoption, #171 rollback hold,
#167 the keeper's daily check. This issue comes first and blocks #170, #169 and two work items of #171.

## Scope (the ask)

The issue's acceptance criteria, as drafted there, are the ask:

- AC-1 `install` in a project without a lock writes the release's files for each client tree present (Claude, Kiro
  or both) and the lock: release tag, each installed file's source, and one checksum per framework file in a
  `sha256sum`-format text file. `--plan-only` writes nothing.
- AC-2 `plan --release <tag>` refuses a tag that is not a release tag name, not an ancestor of the framework's main,
  or older than the installed release; otherwise it names per file: replace, add, remove, or changed since install
  (left to the update run).
- AC-3 `apply` acts only in a clean `framework-update-<tag>` worktree, writes the planned files and the lock, and
  never commits, pushes or contacts the project's remote.
- AC-4 `verify --offline` exits non-zero naming every framework file that is missing or differs from the lock, using
  neither network nor cache; project CI runs it. `status` prints the installed release and the project's framework
  files.
- AC-5 The engine reads framework objects only from a bare cache, with `<tag>:<path>` names on stdin, never from a
  checkout, on Windows and POSIX alike.

Unchanged behaviour: UB-1 the update check, the update issue with its branch lock, and the hold work as they do;
UB-2 the marker `.claude/FRAMEWORK_COMMIT` reads `<sha> <date> <tag>`; UB-3 a file changed since install is merged
by the update run per `prompts/update.txt`. Add one the self-hosting forces: this repository's own promotion
(`scripts/toolchain_manifest.py --release <tag>`, `test/test_toolchain_integrity.py`, the `toolchain-paths` gate)
keeps working.

Work items on the issue (each must map to criteria and tests): lock format and writer for the Claude and Kiro
layouts; `verify [--offline]` and `status` with the file list the paths gate needs (ledger row `update paths gate`);
the CI templates run `verify --offline`; bare cache, tag checks, `plan --release`; `apply` in the update worktree;
`prompts/update.txt` and the orchestrator's `## UPDATE` call `plan` / `apply`; `install [--plan-only]`, a Kiro-only
project included; the E2E check on Ubuntu and Windows.

## Out of scope (stated on the issue)

Ownership classes, three-way merge, overlays and the paths gate (#170); adopting existing projects (#169); the
rollback hold (#171); retiring the setup and update prompts. Not built, as decided by the operator
(`docs/reports/framework-self-update-coordination-2026-12-20.md`, "The remaining questions", answers 1 and 2):
signature checks, a "mechanical" classification, rings.

## Open questions the DESIGN must settle (implementation choices, decided and recorded, never asked)

1. Is the lock `config/toolchain.json` extended (November report 5.2), and does the engine take over
   `scripts/toolchain_manifest.py`?
2. Does `apply` accept the by-date branch of a hand run (`prompts/update.txt` step 3)?
3. Is the `RELEASE` file of November 5.2 still wanted, now that the marker carries the tag?

Each answer cites the code or report it rests on and gets a `DL-NNN` entry; where the November report and the
December coordination report differ, the December one wins (issue body, "Where").

## Integration points (by path and symbol)

- `docs/reports/framework-self-update-2026-11-29.md` — 5.1, 5.2, 5.4, 5.7, Appendix A ("Engine", "Lock fields").
- `docs/reports/framework-self-update-coordination-2026-12-20.md` — "The remaining questions".
- `scripts/toolchain_manifest.py` — `LAYOUT`, `INSTALLABLE_TREES`, `string_section`: this repository's manifest
  writer (a repository tool, not shipped; no Kiro row).
- `config/toolchain.json` — keys `release_tag`, `installed`, `files`, `deviations`, `not_installed`.
- `test/test_toolchain_integrity.py` — the integrity check against the pinned release.
- `prompts/update.txt` `## Task`; `clients/claude/agents/issue-work-orchestrator.md` `## UPDATE`.
- `src/payload/scripts/framework_update_check.py` (`MARKER_PATHS`), `src/payload/scripts/framework_update_issue.py`,
  `src/payload/scripts/framework_settings.py` (`update.source_url`).
- `prompts/setup-claude.txt`, `prompts/setup-kiro.txt` — the Kiro layout an install writes.
- `templates/ci/` — the project CI templates that gain `verify --offline`.
- `scripts/run_checks.py` `e2e_argv` — runs `test/e2e/` through `scripts/run_tests.py`.

## Constraints

Shipped code is Python 3.9+ standard library only under `src/payload/scripts/`, ruff at 120 columns, `mypy src`
clean, named parameters, constants for JSON fields, exceptions grouped under a base with `details=None`,
`pathlib.Path` (`.claude/rules/coding-standards.md`, `tech-stack.md`). Every git call on the framework adds
`-c credential.helper=` and reads no environment variable and nothing in `credentials/`. Product files only: no
toolchain file is edited by hand (`project-specific.md`). Tests never touch this repository's `.kiro/`; Kiro trees
exist only inside temporary test projects.

## Tests

The spec pins every acceptance criterion and unchanged-behaviour clause with a test, and runtime behaviour changes,
so it ships the automated end-to-end check (`always-test-e2e.md`): a script under `test/e2e/` that installs a
temporary project from a local bare framework repository and then updates it, run by a CI job on Ubuntu and on
Windows (`python scripts/run_checks.py --group e2e`). No human step is part of any test.
