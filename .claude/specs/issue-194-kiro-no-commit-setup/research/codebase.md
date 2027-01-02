# Codebase map — the Kiro setup prompt against the Claude no-commit install

Read-only research on the trunk at 397ac99, 2027-01-01. Paths are repository-relative.

## 1. How `prompts/setup-claude.txt` does the no-commit install

- **The question (Rule 6).** After Rule 7's pin and export, the discovery line "Install state?" runs
  `python <staging>/src/payload/scripts/install_mode.py get` from the target root: `committed`, `no-commit` or
  `not-installed`. Only `not-installed` asks the five-line question (`committed (Recommended)` / `no-commit`), in one
  message with Rule 7's update question; nothing is written in the target's working tree or git directory before the
  answer, and `install_mode.py set --mode <answer>` runs before any other write. No git repository: committed,
  unasked, no record. Any other non-zero exit of `get` stops setup. Rule 7 places `<staging>` outside the target's
  working tree and git directory.
- **The mode record** (`src/payload/scripts/install_mode.py`, docstring FILES): `framework-install-mode.json` in the
  git common directory (`Clone.record_path`), `{"mode": ...}` plus `disclosure`. `read_mode` with no record answers
  `committed` when `.claude/FRAMEWORK_COMMIT` exists (`MARKER_RELATIVE`), else `not-installed`. Exclude writes go
  through `install_mode.py exclude ENTRY...` (`add_excludes`): each entry appended once, existing bytes kept, `#`, `!`,
  backslash, whitespace and line breaks refused.
- **Rule 8, "The no-commit mode"**: governs every Part the way Rule 1 does, no Part's own text changes; each diverging
  step takes one branch: untracked only (written only where the target does not track the path, its entry excluded
  first), shipped command, or `skipped: #N`. Entries anchored with `/`: one per directory setup creates (`/.claude`,
  `/venv`, `/tmp`, `/credentials`), one per other file (so `scripts/`, `test/`, `docs/`, `config/`, `src/` are never
  hidden whole); Part 1 creates no empty directory; only `.gitignore` lines matching what setup writes go to the
  exclude file. Its table rows (as `test/test_install_mode_texts.py` `DIVERGING_STEPS` pins them): Rule 1 merge; Part
  0.1; Parts 0.2, 5.1; Part 2.2 items 1, 2, 4 (shipped command `setup_hooks.py --hook-source
  <staging>/templates/githooks`); Part 2.2 item 3; Part 2.3 (`core.hooksPath` to `<git common dir>/framework-hooks`,
  `push.default nothing`, chaining, the leak guard); Parts 3, 12.4, 13.1 (`install_mode.py exclude`); Part 4 (no
  `pyproject.toml`, tools installed by name, #180); Part 5.3 copies and `set update.mode`; Part 5.3 `labels` (skipped:
  #183); Part 5.4; Parts 6.2, 12.2 (`hooks.py registration --local --no-commit`); Part 7 CI and 7.1 steward (skipped:
  #172); Part 8.1 (`install_mode.py instructions --from` → `CLAUDE.local.md`); Parts 8.2, 8.3, 12.1, 13.1; Part 9;
  Part 10; Part 11 marker (`install_mode.py marker --line`); Part 11 items 3 to 7, 5a, 5b, 14. After the table: what
  the leak guard does not cover, capabilities not yet available, and the disclosure question (`set --mode no-commit
  --disclosure <answer>`). Rule 9 (companion) is stage 2; for Kiro that is #193.
- **Parts that name the mode**: Part 5.3 copies `install_mode.py` to `scripts/`; Part 11's opening sentence (marker via
  `install_mode.py marker`); Part 11 item 16 (`git status --porcelain --untracked-files=all` prints nothing; a missing
  entry is added, a file re-included by `.gitignore` deleted); the report's `- Install mode:` and `- Skipped in the
  no-commit mode:` lines.
- **The leak guard (#176)**: `templates/githooks/pre-push` `LeakGuard`, `framework_paths`. It has no path list of its
  own: the framework paths are every anchored, wildcard-free line of `<git common dir>/info/exclude`, so `/.kiro` in
  that file makes `.kiro/` guarded.

## 2. `prompts/setup-kiro.txt` today and the Claude counterpart

| setup-kiro section | Today | Counterpart |
|---|---|---|
| Rule 6 | pin, export, `update.mode` question; no install-state check; no outside-the-target staging clause | Claude Rules 6, 7 |
| Part 0.1 | `.kiro/settings/mcp.json` | under `/.kiro` |
| Part 1 (not in the issue) | empty directories; Cline/Amazon Q migration deletes tracked `.clinerules/`, `.amazonq/` | no empty directory; no delete |
| Part 2.1 | `pip install -e ".[dev,cdk]"` | Part 4 row (tools by name) |
| Part 2.2 | `.pre-commit-config.yaml`, `.githooks/`, `--chmod=+x`, `.gitattributes`, commits, `.secrets.baseline`, scripts copy, README.md (item 5) | items 1, 2, 4 and item 3 rows; README Rule 1 row |
| Part 2.3 | `setup_hooks.py` → `.githooks` | Part 2.3 row |
| Part 3 | `.gitignore` block | Parts 3 row |
| Part 4.1 (not in the issue) | migrates dependencies, deletes legacy files, edits README/CONTRIBUTING/docs/CI/Makefile/Dockerfiles | Part 4 row |
| Part 4.2 | `pyproject.toml` | Part 4 row |
| Part 5 (not in the issue) | `config/aws_accounts.json.template`, `src/aws_config.py` | Rule 1 row, entry rule |
| Part 6.2 | `scripts/` copies, credential stubs, `set update.mode`/`gitlab.*` into tracked `config/framework.json`, `record-source`, `labels`; does NOT copy `install_mode.py` | Part 5.3 rows |
| Part 6.4 | appends to README.md | Rule 1 row |
| PART 6.1 scoped temp (not in the issue) | reaper into `scripts/`, its test into `test/` | Part 5.4 row |
| Part 7.0 to 7.4; 7.5 (not in the issue) | CI files (7.3 edits `pyproject.toml`); 7.5 tracked `config/framework.json`, steward, workflows, labels | Part 7, 7.1 skipped |
| PART 8 | `.kiro/steering/`; 8.25 writes `docs/ci-capacity-ladder.md` | Parts 8.2, 9 rows |
| PART 8A | `.kiro/agents`, `.kiro/specs/_workflow`, `.kiro/docs`, `.kiro/hooks-bin`, `.kiro/prompts`; hooks inside the agent JSON | 8.3/12.1/13.1 row; no registration command needed |
| PART 9 | `.kiro/hooks/`; `.clinerules/workflows/` migration deletes; "Step A: .gitignore compliance" tells sessions to edit `.gitignore` | Claude's keep-git-clean: "an anchored entry in the clone's exclude file" |
| PART 11 | `.vscode/settings.json`, `.kiro/settings.json` | Part 10 row |
| PART 12 | docs, `test/test_instruction_corpus_budget.py`, `scripts/memory_compile.py`, `.gitattributes` union lines, two docs, `adopt` lock | Part 9 row |
| PART 13 | writes `.kiro/FRAMEWORK_COMMIT`; checklist 3 expects tracked `.githooks`, `.secrets.baseline`; 4, 5 `addopts`; 5a; 5b; 12; no status item; no install-mode report line | Part 11 opening, items 3 to 5b, 14, 16, Situation |

## 3. The shared Python

- Client-neutral: `install_mode.py` `get`/`set`/`exclude`, `hidden_paths`, the disclosure member; `setup_hooks.py`
  (no `.claude`, `--hook-source`, its `--session-start` repair `_repair_no_commit`, which `gate_git_hooks.py` runs on
  Kiro too); the pre-push leak guard; `run_checks.py`/`run_tests.py` no-commit paths (read the exclude file);
  `hooklib.no_commit_install`.
- Claude-specific: `install_mode.py` `CLAUDE_DIR_NAME`, `MARKER_RELATIVE` (used by `marker` and by `read_mode`'s
  fallback: a committed Kiro install with no record reads `not-installed`, which would ask the question and break
  UB-2), `LOCAL_INSTRUCTIONS`; `hooks.py registration --local --no-commit` (Claude settings);
  `run_checks.py` `HOOK_TESTS_DIR = .claude/hooks/tests`; the pre-push `MESSAGE_NO_COMMIT_VENV_REMEDY` names
  `prompts/setup-claude.txt`. `framework_update_check.MARKER_PATHS` already lists both markers.
- `run_checks.py` and `run_tests.py` read the mode only through an `install_mode.py` beside them; without it they treat
  the install as committed. `framework_installer/layout.json` ships `scripts/install_mode.py` as a shared row, but
  setup-kiro Part 6.2 never copies it.

## 4. Tests

- Claude-only pins: `test/test_install_mode_texts.py` (`DIVERGING_STEPS`, `SKIP_ISSUES`, `RULE_6_TEXT`,
  `RULE_7_TEXT`, item 16, Situation), `test/test_companion_texts.py`, `test/test_no_commit_work_texts.py`.
- Tests already reading setup-kiro sections this change touches: `test/test_framework_update_check_texts.py`
  (`RULE_6_KIRO = "### Rule 6:"`, Part 6.2, PART 13 checklist — adding the install rules as Rules 7 and 8 avoids
  renumbering), `test/test_framework_update_issue_texts.py` and `test/test_framework_settings_texts.py` (Part 6.2),
  `test/test_release_install_instructions.py` (PART 13), `test/test_git_hooks_texts.py` (Part 2.2, 2.3),
  `test/test_setup_prompts_gitignore.py` (Part 3, probed with git), `test/test_framework_install_layout.py` (8A.1).
- End-to-end pattern: `test/e2e_installer/e2e_install_mode.py` (collected by `test/e2e_installer/pytest.ini`, run by
  the `installer-e2e` job): local repositories with a seeded exclude line and a linked worktree; `get`, `set --mode
  no-commit`, `exclude`, copy scripts, `marker`, `instructions`, `get`; asserts status empty, tracked bytes and HEAD
  unchanged, each written path's `check-ignore -v` source the clone's exclude file, the marker untracked.
  `e2e_no_commit_git_hooks.py` covers hooks and the leak guard. `src/payload/test/test_framework_update_check_e2e.py`
  has `KIRO_CLIENT` (`.kiro`, `.kiro/hooks-bin`).

## 5. Docs

- `docs/forLLMConsumption.md`: the `install_mode.py` bullet under `## Layout` (Claude paths only).
- `docs/reports/no-commit-install-research-2026-12-19.md` §4.2 (the Kiro route is an ignored `.kiro/`), §8 (Kiro
  stage-1 children #194, #196, #195; stage 2 #193), §9 (unverified whether Kiro's search honours `.git/info/exclude`
  or an excluded `.kiro/` loads; no headless Kiro; "the Kiro end-to-end checks stop at the hook boundary").

## Open points

- AC-4 is unverified anywhere in the repository: it needs the probe.
- Marker and UB-2: extend `install_mode.py` (`read_mode`, `marker`) to know `.kiro`, or have the Kiro prompt check
  `.kiro/FRAMEWORK_COMMIT` itself.
- Skipped-row issue numbers for Kiro: #196 (the Kiro work session) and #195 (the Kiro update) in place of #172, #183.
- Disclosure question: asked at Kiro setup, or left to #196.
- A target that already tracks `.kiro/`: a whole `/.kiro` entry makes the leak guard refuse new target files under it.
- Both modes: 8.27 says `.kiro/agent-state/` is gitignored, but Part 3 writes no `.kiro` line.
