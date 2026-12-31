# Codebase research — issue #174

Product paths only; symbols, never line numbers.

## What N9 (#182) provides

- **The root record.** `<git common directory>/framework-root.json`, text `json.dumps({"root": <absolute path>})`.
  Readers: `hooks.LAUNCHER` (starts `<root>/.claude/hooks/hooks.py`, exit 0 when absent, exit 1 on an unusable
  record), `hooklib.framework_root` and `Context.framework_root` (never raises), `framework_settings.framework_roots`
  (returns `FrameworkRoots(framework, target, record)`, raises `FrameworkRootError`), the git hooks in
  `templates/githooks/`. Grammar: `hooklib._root_record_value`, `_is_usable_root`; `framework_settings._record_value`,
  `_is_usable_root`. Held equal by `test/test_framework_root_agreement.py`.
- **Under the root when configured.** Agent state (`Context.state_base`), the settings accessor and wrapper
  (`delivery_settings`, `project_wrapper`, `python_interpreter` called with `ctx.framework_root`), the marker
  (`framework_stale(marker_dir=…)`, `gate_reinject.update_report`), `framework_update_check` and
  `framework_update_issue` (the root's own clone), `memory_compile` `FOR_LLM`, `LESSONS`, `LEDGER`, `ARCHIVE`
  (`_bind_roots`, called from `main`), the wrappers' credentials, `run_checks.py`'s `scripts/run_tests.py` and
  `reports/`, `merge_steward.py`'s config.
- **Stays in the project directory.** Every git call, the harness files (`.claude/settings.local.json`, `CLAUDE.md`,
  `.claude/rules/`), and the spec directories `gate_tdd._resolve_spec_dir` and `gate_spec_stop._resolve_spec_root`
  read (candidates: project directory, the run's `WORKTREE`, the value as given).
- **Nothing writes the record** (N9 design D2); the writer, and refusing a path outside D1's printable ASCII, were
  routed here (N9 `requirements.md` § Residuals).

## What N1, N2, N3 built (stage 1)

- `src/payload/scripts/install_mode.py` (shipped Always, `templates/README.md` "Shipped Python"): `get`/`set` the
  mode record `framework-install-mode.json`; `exclude` appends to the clone's `info/exclude` and never removes a line
  (`add_excludes`); `marker` writes the untracked `.claude/FRAMEWORK_COMMIT` (`write_marker`); `instructions --from`
  writes `CLAUDE.local.md` (`write_local_instructions`); `hidden_paths` lists the hidden install's paths. `Clone.at`
  finds the common directory through `framework_update_check.common_git_dir`. It imports `framework_settings` and
  `framework_update_check` from its own directory.
- `prompts/setup-claude.txt` Rule 6 (the install-mode question), Rule 7 (pin the newest release into `<staging>`),
  Rule 8 (the no-commit branches; Part 9's docs, Part 5.3's `config/framework.json` and Part 11's marker are
  "untracked only"), Part 11 item 16 (`git status --porcelain --untracked-files=all` prints nothing). Rule 6 and
  Rule 7 are pinned verbatim by `test/test_install_mode_texts.py` `test_rules_6_and_7_keep_their_reviewed_text`; Rule
  8's table by `test_every_row_of_rule_8_takes_one_branch`.
- `hooks.py registration --local --no-commit` (N2) writes the launcher into the target's local settings;
  `hooks.installed_project_dir` names the project a dispatcher copy serves.
- `run_checks.py` / `run_tests.py` in no-commit mode (N3) read `install_mode.hidden_paths`.

## What the work products are today

| Work product | Path | Writer today |
|---|---|---|
| Spec | `.claude/specs/<feature>/` | agents; `work-issue.md` Step 5 `git -C <worktree> add .claude/specs/<slug>`, commit, push; `issue-work-orchestrator.md` SPEC PUSH |
| Ledger, lessons, archive | `docs/findings-ledger.md`, `docs/lessons-learned.md`, `docs/archive/` | `memory_compile.py ledger add`, `lesson add` |
| Map | `docs/forLLMConsumption.md` | agents (Edit), `post-activity.md` |
| Delivery settings | `config/framework.json`, fallback `config/delivery.json` (`framework_settings._Files`) | `framework_settings.py set` |
| Marker | `.claude/FRAMEWORK_COMMIT` (`hooklib.MARKER_FILENAME`, `local_marker`) | Part 11; `install_mode.py marker` |

Committed mode: Part 12.4 "do NOT ignore `.claude/specs/`"; Part 9 writes `merge=union` lines for the ledger, the
lessons and `docs/archive/*.md`. Stage 1: all of them untracked under `info/exclude` entries (`/.claude` whole, the
rest one entry per file).

## Reusable pieces

- `framework_update_check.strip_user_information` (a URL without user information), `_origin_url`, `open_lock`;
  `suite_semaphore.try_lock`/`unlock` (the cross-platform lock); `framework_settings.write_atomically`,
  `isolated_git_env`.
- The forge suites already create private repositories through the product wrapper's `call` and assert privacy on
  the answer: `test/forge/ephemeral.py` (`repos/create-in-org`, `-F private=true`, `FIELD_PRIVATE`) and
  `test/forge_gitlab/ephemeral.py` (`tenant-scale#create-a-project`, `visibility=private`). GitHub's
  `repos/create-for-authenticated-user` takes the same `private` field (`docs/api-reference/github/rest/repos.md`);
  GitLab "Create a project" and "Retrieve a project" (`docs/api-reference/gitlab/rest/tenant-scale.md`).
- `test/e2e_installer/` (job `installer-e2e`, Ubuntu and Windows, local repositories, no token):
  `e2e_install_mode.py` (a stage-1 install by its command line, `FixtureGit`, an empty `core.excludesFile`),
  `e2e_framework_root.py` (a gate through the real launcher under a root).

## Gaps this child fills

1. No writer of the root record, no companion create or bind, no record of the binding.
2. The spec directory, its commit and its push are in the target (`work-issue.md` Steps 3 to 6,
   `issue-work-orchestrator.md` FIX step 4, "Worktree path discipline", SPEC PUSH, step 1; `spec-conductor.md`
   "Spec:"; `auto-work.md` "Commit the reviewed spec artifacts on the issue branch").
3. The spec gates do not look under the framework root for a relative `CURRENT_SPEC`.
4. Nothing commits a ledger row, lesson, map edit or settings change in another repository; nothing records which
   target and target ref a spec belongs to.
5. No move of a stage-1 install's hidden work products; the companion would also need the hook runtime and scripts
   N9's readers take from the root, or the launcher exits 0 and no gate runs.
6. The agents' texts name the work products relative to the session's directory; in a bound clone those paths are
   absent.

## Contradictions found

- The issue's "Where" is right that `hooklib.DELIVERY_CONFIG` no longer exists; the report's §3.2 still names it.
- N9 DL-003 says the target "keeps only what Claude Code itself looks for"; the agent texts run `python scripts/…`
  from the session's directory and `hooks.installed_project_dir` registers the copy's own project, so the stage-1
  hidden scripts and hooks stay in the target here (design D3).
- `docs/forLLMConsumption.md` "Nothing writes the record yet (#174)" becomes stale with this change.
