# Prompt — issue #170: ownership classes, three-way merge and the framework paths gate

Tier: L. The ask is cross-cutting: a class per installed file in the lock, `plan`/`apply` rules per class (replace,
three-way merge, per-entry union, seed, skip), overlays as recorded data and `own`, and a shipped paths gate for both
clients. It is kept as one issue: the issue rates itself L, and each part needs the class record the first part adds.

Kind: FEATURE. Today an update leaves every locked file that changed since install to the agent's prose merge
(`prompts/update.txt` step 5; #168 UB-3 "The engine merges nothing"), and no shipped gate keeps issue work out of
framework files.

## Goal (the ask, issue #170)

An update must keep a project's customisations, and issue work must stay out of framework files. The lock records a
class per installed file, `plan`/`apply` act per class, and a shipped gate guards managed files.

Classes (November report §5.5), the same for `.claude/` and `.kiro/`:

- **managed**: replaced when unchanged since install; otherwise a conflict for the worker.
- **merged**: three-way merge of the old release (with its recorded overlays), the new release and the project copy,
  with `git merge-file`.
- **structured**: per-entry union for the settings hook and permission entries, `CLAUDE.md` and the `.gitignore`
  blocks.
- **seeded**: written only when absent.
- **project**: never touched.

Overlays are recorded data: a parameter, an added front-matter line, an exclusion, a literal replacement.
`own <path> --reason` moves a file to class project.

The issue's acceptance criteria are drafts. The spec restates them and must not widen them:

- AC-1 WHEN a managed file changed since install, `plan` SHALL report a conflict and not replace it; an unchanged one
  SHALL be replaced.
- AC-2 WHEN `apply` updates a merged file, it SHALL three-way merge the old release (with recorded overlays), the new
  release and the project copy, and report conflicts.
- AC-3 WHEN `apply` updates a structured file, it SHALL keep every project entry and remove only the entries the lock
  records as the framework's own.
- AC-4 The engine SHALL write a seeded file only when absent and never write a project file; `own <path> --reason`
  SHALL record the file as project in the lock.
- AC-5 WHEN a Write or Edit targets a managed file in a worktree whose branch is not `framework-update-*`, the shipped
  gate SHALL judge it by that worktree's lock and name the overlay route and `own`.

Unchanged behaviour (draft):

- UB-1 Edits on a `framework-update-*` branch SHALL CONTINUE TO pass the gate.
- UB-2 A project's own gates and `hooks.config.json` SHALL CONTINUE TO survive an update unchanged.

Work items on the issue:

- Record a class per installed file in the lock, for `.claude/` and `.kiro/`.
- `plan`/`apply` rules per class: replace, three-way merge, per-entry union, seed, skip.
- Overlays as recorded data; `own <path> --reason`.
- Ship the paths gate in `src/hooks/`, resolving the containing worktree. It replaces `gate_toolchain_paths` here.
- Set the ledger row `update paths gate` to `promoted #170`.
- E2E: update a temporary project with one file of each class.

## Out of scope

- The engine and the lock themselves (#168, closed).
- Adopting existing projects (#169, which this issue blocks).
- The November report's capability check (§6).
- Converting the Kiro agents to V3 (#131).

## Open questions of the issue

1. **Refuse or warn: a product decision, asked.** Does the gate refuse, or only warn, for the local corrections projects
   make today? This is Q-001 in `qa_log.md`. Until it is answered, the spec is written for the recommended answer:
   refuse, naming the overlay route and `own`, which is how a project makes its correction sanctioned. A different
   answer changes AC-5's wording and the gate's decision only.
2. **Is the "tolerant" class for Kiro agents still needed? Settled as a recorded design choice: yes, as long as the
   shipped Kiro agents are V2.**
   - Kiro 2.37+ rewrites V2 agents in place and leaves a `.json.bak` (November report §4.2).
   - `clients/kiro/agents/*.json` are still V2: they use `toolsSettings` and `"matcher": "execute_bash"`.
   - #131, which converts them, is open.
   - The tolerant rule (§5.5): Kiro's rewrite is undone only when the `.json.bak` equals the committed file.

## Facts the design must work with (verified on `origin/main` d27dd6c)

- **The lock** (`framework_installer/lock.py`).
  - `LOCK_FORMAT = 1`, and `_check_format` refuses any other value.
  - `render_lock` writes exactly `format`, `release_tag`, `groups`, `files` and `left_to_merge`. The digests go to
    `config/framework-lock.sha256`, never into the JSON (`test_lock_holds_no_url_or_hex`).
  - An extra member under format 1 is read past by an older engine and dropped when that engine rewrites the lock.
  - The first update that brings classes is run by the old installed engine.
  - #171, not yet merged, adds the optional member `held_releases` under format 1.
  - The design chooses how the class, overlay and owned-entry records evolve the lock, and says why.
- **The file set** comes from the target release's `layout.json` (`layout.LayoutRow`: `source`, `target`, `tree`,
  `group`, `exclude`, `rewrite`, `executable`). `_row` reads past unknown keys. A row-level class is the natural source.
  The release-level `exclude`/`rewrite` (#168 D5) are the mechanics an overlay reuses per project.
- **Planning.** `planning.locked_category` and `added_category` sort each path into `REPLACE`, `ADD`, `REMOVE` or
  `CHANGED_SINCE_INSTALL`.
  - `UpdatePlan.writes` writes only `REPLACE` and `ADD`.
  - Changed paths go into `left_to_merge`, and their digest is the base the next update merges from (#168 DL-002).
- **The old release** is readable from the bare cache (`release.read_release` at `lock.release_tag`;
  `CacheGit.ensure_release` keeps every tag). No `git merge-file` call exists yet. Every git call goes through
  `IsolatedGit.run`.
- **Structured files are not in any release.** #168 D6 excludes `CLAUDE.md`, settings, CI, Kiro steering and the
  `.kiro.hook` files from the layout; they come from prompt text (`prompts/setup-claude.txt` Rule 1, PART 3, Part 5.1,
  Part 8.1) and from `hooks.py registration`. The design says where a release carries the framework's own entries.
- **Gates.**
  - No `src/hooks/gate_*path*.py` exists. `.claude/hooks/gate_toolchain_paths.py` is this repository's own gate:
    - it resolves against `ctx.project_dir`, so a worktree file never matches;
    - `_branch` reads the main checkout's HEAD;
    - it refuses with `lib.block`;
    - it fails open with no manifest.
  - Hook code cannot import `scripts/framework_installer`, so a shipped gate reads the lock JSON itself.
  - The gate needs a `Write`/`Edit` matcher, which no framework gate declares. Adding one changes the pins in
    `src/hooks/tests/test_dispatcher.py` (`test_registration_matcher_is_the_union_of_the_gates_tools`,
    `test_framework_gates_are_discovered_in_order`).
  - Kiro's write tools are `fs_write` and `write`. Every `clients/kiro/agents/*.json` `preToolUse` entry matches
    `execute_bash` only.
  - No pre-tool-use gate warns today: `hooklib` has `allow` and `block` only.
- **This repository has no `config/framework-lock.json`.** The gate replaces `gate_toolchain_paths` here only once #169
  adopts this repository. Until then `gate_toolchain_paths` stays, and #168 UB-4 keeps it refusing. That work item is
  deferred to #169 with this reason, recorded on the issue when it was decided.
- **E2E.** `test/e2e_installer/` collects every `e2e_*.py` file (its `pytest.ini`). The `installer-e2e` job of
  `.github/workflows/ci.yml` runs it on Ubuntu and on Windows, and the `report` job requires it.

## What the spec must include

- Tests written test-first, pinning each acceptance criterion and each unchanged-behaviour clause.
- The end-to-end check: an automated update of a temporary project carrying one file of each class, through the real
  scripts, run by the `installer-e2e` job.
- Standard library only, Python 3.9+, in everything shipped.
