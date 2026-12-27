# R1 — install layout per client, the update run today, reusable machinery (spec-researcher, 2026-12-27)

## 1. What an install puts into a target project

Claude Code (`scripts/toolchain_manifest.py` `LAYOUT`; `INSTALLABLE_TREES = clients/claude, clients/common, src/hooks,
src/payload, templates`): `clients/claude/{agents,commands,docs,rules}/` → `.claude/{agents,commands,docs,rules}/`;
`clients/common/docs/` → `.claude/docs/`; `clients/common/phases/` → `.claude/specs/_workflow/phases/`; `src/hooks/` →
`.claude/hooks/` (tests included); `src/payload/` → project root (`scripts/`, `test/`, `src/aws_config.py`);
`templates/githooks/` → `.githooks/`; `templates/docs/` → `docs/`; `templates/setup-hooks.sh.template` →
`scripts/setup-hooks.sh`. `config/toolchain.json` `not_installed` names what no row maps (`templates/ci/*`,
`templates/config/*`, `templates/pre-commit-config.yaml.template`, READMEs, `src/hooks/ruff.toml`) plus this repo's own
exclusions (steward, GitLab, product tests).

Kiro: `clients/kiro` is not in `INSTALLABLE_TREES`; `LAYOUT` has no Kiro rows. Paths come only from
`prompts/setup-kiro.txt`: agents (`### 8A.1`) `clients/kiro/agents/<name>.json` (+ `<name>.md`) → `.kiro/agents/` flat;
gate hooks (`### 8A.2`) `src/hooks/{hooklib,hooks,gate_*,red_for_right_reason,wait_for,supervisor,kiro_hooks}.py`,
`CONTRACT_VERSION`, `REVISION_NOTICE.md`, `tests/*.py`, `tests/pytest.ini` → `.kiro/hooks-bin/` (+`tests/`), no
`MIGRATION.md`; prompts (`### 8A.5`) `clients/kiro/prompts/*.md` → `.kiro/prompts/`; phases and docs (`### 8A.1`)
`clients/common/phases/*.md` → `.kiro/specs/_workflow/phases/`, `clients/common/docs/{review-contract,delivery}.md` →
`.kiro/docs/`, both through a fixed `sed` rewrite (`.claude/rules/`→`.kiro/steering/`, `.claude/hooks/`→
`.kiro/hooks-bin/`, `.claude/`→`.kiro/`); steering `.kiro/steering/*.md` from fenced blocks in `setup-kiro.txt`
`## PART 8` (no `clients/` source); IDE hooks `.kiro/hooks/*.kiro.hook` (`## PART 9`) from prompt text; shared
`scripts/`, `test/` are the same `src/payload` copies as Claude.

Mismatch: `LAYOUT` maps all of `src/hooks/` so `config/toolchain.json` lists `.claude/hooks/kiro_hooks.py`, while
`setup-claude.txt` `### Part 12.1` says copy hooks into `.claude/hooks/` "not kiro_hooks.py (Kiro only)".

Not plain copies (the engine cannot replace them mechanically):
- Claude agent-written or merged: `CLAUDE.md` (Part 8.1 template, merged); rules ported from Kiro text (Part 8.2) and
  `docs/ci-capacity-ladder.md`; slash commands written out in Part 6.1 (`run-ci`, `test-coverage`, `git-*` …);
  `.claude/settings.json` (permissions merged, Part 5.1; `hooks` block = `hooks.py registration`, Part 12.2);
  `.claude/settings.local.json`, `.mcp.json`, `.pre-commit-config.yaml`, `.gitignore`, `.gitattributes`,
  `pyproject.toml`, `.secrets.baseline`; `config/framework.json` (template, then `set`/`migrate`); credential stubs;
  AWS files; CI workflows (`templates/ci/*` carry `{{EVERY_OTHER_CI_JOB}}`, `{{STEWARD_WORKFLOW_FILE}}`,
  `{{STEWARD_RUNS_ON}}`, `{{DEPLOY_RUNS_ON}}`); project docs (`forLLMConsumption.md`, ledger, lessons); the marker.
- Claude copied but merge targets on update: `.claude/rules/*` kernel rules (`update.txt` step 5: three-way merged);
  `.githooks/*`, `scripts/setup-hooks.sh` (copied only when absent, Part 2.2 items 2c and 5); `scripts/run_tests.py`
  (worker policy kept); `scripts/reap_agent_temp.py` (residue-pattern line re-applied); project wrappers (blocking
  wait added if absent); `.claude/commands/close-session.md` (own-reaper projects replace step 5); a locally changed
  framework `gate_*.py` is merged; a project's own `gate_*.py` (`ORDER` > 100) and `hooks.config.json` never
  overwritten.
- Kiro: steering three-way merged (front matter from the export); `sed`-rendered phases/docs (a fixed transform the
  engine could reproduce); `.kiro.hook` files and `.kiro/settings/mcp.json`; agent descriptors taken VERBATIM.

## 2. The update run today (`prompts/update.txt` `## Task`)

1. Pin: highest `v*` tag from `git -C <framework> ls-remote --tags origin "refs/tags/v*"` (`^{}` skipped by hand);
   `fetch origin tag <tag> --no-auto-gc`; record `rev-parse "<tag>^{commit}"`; export once with
   `git archive <tag> | tar -x -C <staging>`.
2. Already current: read `.claude/FRAMEWORK_COMMIT` (Kiro `.kiro/FRAMEWORK_COMMIT`), format
   `<framework sha> <YYYY-MM-DD> <release tag>`, read by its first field; pinned commit + no delta → stop.
3. Isolate: by hand, branch `framework-update-<YYYYMMDD>` (`-2`, `-3` … when taken locally or on the remote) off the
   remote default branch; an update run uses `framework-update-<release tag>` that `take` pushed.
4. Inventory: up-to-date, missing, outdated, locally customized, relocated, obsolete; table into the PR.
5. Apply the setup prompt with the delta as worklist; merge rule base = last installed revision, ours = project,
   theirs = export (base via the staging export of the OLD commit in the marker).
6. Memory compile. 7. Marker written, toolchain manifest regenerated in the same commit,
   `framework_update_check.py record-source --framework <framework>`. 8. Verify, push, PR, merge (`hold-check` exit 0
   or 13). 9. Fast-forward main checkout; `migrate`, `hooks.py registration --local`, `selftest`.

Orchestrator `## UPDATE`: items 2–3 worktree + credential-free clone of `update.source_url` (`--trunk`); item 4 runs
steps 1–9 pinned. `plan` fits item 4 → steps 2 and 4; `apply` fits item 4 → steps 5 and 7; item 8 (`fail <N>`) takes the
engine's refusals; items 5–7 touch no files.

## 3. Reusable machinery in `src/payload/scripts/`

- `framework_update_check.py`: listing `git -c credential.helper= -c core.askPass= ls-remote --tags --refs <url>
  refs/tags/v*` under `listing_env()` (no askpass, `GIT_TERMINAL_PROMPT=0`) and `framework_settings.isolated_git_env()`;
  `RELEASE_TAG_RE = v([0-9]{4})\.([0-9]{2})\.([0-9]{2})(?:\.([0-9]+))?` with `fullmatch`; `release_tag_key` rejects
  non-calendar dates; `MARKER_PATHS = (.claude/FRAMEWORK_COMMIT, .kiro/FRAMEWORK_COMMIT)`, `MARKER_TAG_FIELD = 2`; exits
  0 current, 10 available, 11 held/in progress, 12 busy, 13 off, 14 not configured, 1 error, 2 usage. Helpers:
  `release_tag_key`, `release_tags`, `newest_tag`, `marker_text_tag`, `installed_tag(root)`, `common_git_dir`,
  `listing_env`, `url_refusals`, `strip_user_information`, `open_lock`, `record_bytes`.
- `framework_update_issue.py`: `file`; `take <N> --run-id` pushes trunk tip to `BRANCH_FORMAT =
  "framework-update-{tag}"` with `--force-with-lease=refs/heads/framework-update-<tag>:` (the branch lock); `under_lock`
  (`suite_semaphore.try_lock` on `framework-update.lock`). Helpers: `GitRunner.run`/`check` (fixed argv, temp-file
  streams, step name in errors, bounded time), `GitStepError`, `_object_name`, `read_trunk`, `trunk_installed_tag`,
  `trunk_tip`, `remote_branch_tip`, `crossed_tags`, `release_notes` (temporary bare repo + credential-free depth-1 tag
  fetch — the model for fetching a release without credentials).
- `framework_settings.py`: `read_settings(root, namespaces, trunk)` (`config/framework.json`,
  `config/framework.local.json`; `trunk=True` reads the trunk ref through `git cat-file --batch`, `_trunk_sources`);
  `KEY_UPDATE_MODE` (default `ask`, `UPDATE_MODES = auto, ask, off`), `KEY_UPDATE_SOURCE_URL` (default `""`);
  `set_value`, `write_atomically`, `isolated_git_env`, `GIT_TIMEOUT_SECONDS = 60`, `SettingsError`.
- Hook-side copies in `src/hooks/hooklib.py`: `RELEASE_TAG_RE`, `release_tag_key` (no calendar check), `marker_tag`,
  `local_marker`, `_git_bytes`.

## 4. This repository's integrity machinery

- `test/test_toolchain_integrity.py`: `test_the_pin_is_the_commit_of_the_release_tag`;
  `test_every_deviation_is_an_installed_file_with_a_reason`; `test_an_installed_file_equals_its_source_at_the_release`
  (every `files` key equals `git show <pinned sha>:<source>`, CRLF normalised to LF, unless a deviation).
- `toolchain-paths` gate: `.claude/hooks/gate_toolchain_paths.py` (project gate, `ORDER = 110`, not in `files`);
  `_manifest` reads only `files` keys; `_branch` allows any `framework-update-*` branch; fails open without a manifest;
  does not see Bash writes.
- `string_section` checks only `files`, `deviations`, `not_installed` (objects of non-empty strings); `derive` copies
  every other top-level key verbatim in place (`test/test_toolchain_manifest.py`
  `test_top_level_keys_keep_their_order_and_other_keys_are_verbatim`), so a new top-level key is unconstrained.
- Ledger row: `| 2026-12-26 | update paths gate | no gate keeps issue work out of framework files off a
  framework-update-* branch | #95 operator answer 2026-12-26 | deferred to installer work: needs a framework-file list
  | open |`.

## Open points for the design

Where the layout lives (shipped engine needs both clients' layout); the `kiro_hooks.py` mismatch; the engine owns only
the verbatim set, the rest stays agent work or is listed as merge/project-owned; tag listing with `--refs`.
