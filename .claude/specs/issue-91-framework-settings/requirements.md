# Requirements — issue #91: framework settings, one committed file, a shipped schema and one accessor

Tier: L (DL-001). Kind: FEATURE. The issue's open questions are settled in DL-002; the design brief is DL-003, cited
as B1 to B9 in `design.md`.

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## 2026-12-22 — the operator
>
> `/auto-work` (2026-12-22): work the entire open backlog autonomously, end to end, per
> `.claude/agents/issue-work-orchestrator.md`. The run selected issue #91
> (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/91) after #94 closed. The issue body is the ask.
>
> ## 2026-12-23 — the orchestrator
>
> Selected #91 from a fresh snapshot. It has no open blocked-by edge, and the bodies of #90, #93 and #95 name it as
> their dependency, so it unblocks the most work. #92 is independent and smaller; #99 needs the operator's CodeBuild
> runner role and #100 a token scope. I claimed it, classified it tier L as its body states, and derived the spec from
> the issue body, the coordination report §3 and §9, and the current readers.

## Overview

Today `config/delivery.json` has three readers, each with its own defaults and failure stance:
`hooklib.delivery_settings`, the wrappers' `steward_delegate` and `merge_steward.load_settings`. The gitignored
`config/gitlab.json`, which also holds the token, has two: `gitlab_wrapper._load_config` and
`merge_steward.read_token`. Agents read the files themselves or learn the values from prose.

After this change one standard-library module, `src/payload/scripts/framework_settings.py` (installed as
`scripts/framework_settings.py`), defines a schema of the `delivery.*` and `gitlab.*` keys. It resolves each value
from the default, the committed `config/framework.json` and the gitignored `config/framework.local.json`, and offers
that resolution as a function and as a CLI. Every reader goes through it, and every agent runs its CLI. The GitLab
token moves to `credentials/gitlab-pat.txt`. For one release the accessor answers from the old files when the new one
is absent. A `migrate` command writes the new files from the old ones.

## Glossary

- **Accessor** — `framework_settings.py`, imported (`read_settings`, `gitlab_token`) or run as a CLI.
- **Key** — a dotted path such as `delivery.merge` or `delivery.steward.batch_size`. Its first part is its
  **namespace**: `delivery` or `gitlab`.
- **Schema** — the accessor's definition of every key: type, default, allowed values, meaning and scope.
- **Scope** — `project` (one value for every machine) or `machine` (may differ per machine).
- **Project file** — `config/framework.json`, committed. **Machine file** — `config/framework.local.json`,
  gitignored. **The new files** — both of them.
- **Old files** — `config/delivery.json` and `config/gitlab.json`. **Legacy mode** — the project file is absent and
  the old files answer in its place.
- **Token file** — `credentials/gitlab-pat.txt`.
- **Origin** — where a value came from: `default`, the path of a file relative to the project root, or
  `<ref>:<path>` for a trunk blob.
- **Trunk copy** — a file as committed at `refs/remotes/<delivery.remote>/<delivery.trunk>`.
- **Settings error** — `framework_settings.SettingsError`.
- **Project root** — the hooks' `project_dir`, the working directory of both wrappers and of the CLI, and
  `merge_steward.ROOT`.
- **Reader** — `hooklib.delivery_settings` and `hooklib.project_wrapper` with their gates, both wrappers,
  `gitlab_api/transport.py`, and `merge_steward.py`.

## Requirements

### Requirement 1 — the schema ships with the release (issue AC-1)

As a framework maintainer, I want every setting defined once, with its type, default, allowed values, meaning and
scope, so that readers and agents never disagree about a key.

- **AC-1.1** THE accessor SHALL hold the schema as data: one entry per key with its type, default, allowed values
  (or none), one-line meaning and scope.
- **AC-1.2** THE schema SHALL hold exactly these keys: `delivery.merge`, `delivery.verification`, `delivery.trunk`,
  `delivery.host`, `delivery.remote`; `delivery.steward.<name>` for every name of today's
  `merge_steward.STEWARD_DEFAULTS`; and `gitlab.hostname`, `gitlab.project_id`, `gitlab.in_progress_label`,
  `gitlab.token_type`. The GitLab token SHALL NOT be a key.
- **AC-1.3** `gitlab.token_type` SHALL have scope `machine`. Every other key SHALL have scope `project`.
- **AC-1.4** WHEN run as `schema --json`, THE CLI SHALL print one JSON array with one object per key in schema
  order. Each object SHALL hold `key`, `type`, `default`, `allowed`, `meaning` and `scope`. THE CLI SHALL then exit 0.

### Requirement 2 — one resolution, a function and a CLI (issue AC-2)

As a script, a hook or an agent, I want one place that answers a setting and says where the answer came from.

- **AC-2.1** THE accessor SHALL resolve every key in this order, each later source winning: the schema default, the
  project file, the machine file.
- **AC-2.2** Each new file SHALL be a JSON object nested by key path, for example
  `{"delivery": {"steward": {"batch_size": 2}}}`. A member named `_comment` SHALL be accepted and ignored at every
  object level. A file MAY hold any subset of the keys.
- **AC-2.3** WHEN run as `get <key>`, THE CLI SHALL print one line, the value as JSON followed by its origin in
  parentheses, and exit 0.
- **AC-2.4** WHEN run as `list --json`, THE CLI SHALL print one JSON object that maps every key, in schema order, to
  `{"value": <value>, "origin": <origin>}`, and exit 0.
- **AC-2.5** `read_settings` SHALL return the resolution of AC-2.1, a value and an origin per key, for the project
  root its caller names. A script SHALL be able to import the module from its own directory, and a hook SHALL be able
  to load it by path without a `sys.modules` entry.
- **AC-2.6** THE accessor SHALL use only the Python 3.9 standard library and SHALL define no dataclass.

### Requirement 3 — validation, `check` and `set` (issue AC-3)

As an operator, I want a wrong setting refused by name, so that a typo never silently becomes a default.

- **AC-3.1** IF a new file is not a readable JSON object, or carries a key the schema does not know, or a value the
  schema refuses (the wrong type, or a value outside the key's allowed values), or, in the machine file, a
  project-scoped key, THEN reading it SHALL raise a settings error. The error SHALL name the file and each key at
  fault. A non-object where the schema expects an object is refused the same way, and so is an object where it
  expects a value. An unreadable file SHALL be reported by position only, never by quoting it.
- **AC-3.2** WHEN run as `check`, THE CLI SHALL validate the files in effect: the new files, or in legacy mode the
  old files and the machine file. They are judged by the rules of AC-3.1 and, for the old files, of AC-5.9. IF any
  problem is found, THEN `check` SHALL list every problem on standard error, write nothing and exit 1. Otherwise it
  SHALL name the files it checked and exit 0.
- **AC-3.3** WHEN run as `set <key> <value>`, THE CLI SHALL parse `<value>` by the key's type and write it into the
  current checkout's project file for a project-scoped key, or into its machine file for a machine-scoped key. It
  SHALL create the file and the enclosing objects where they are missing, keep every other member (`_comment`
  included), and exit 0.
- **AC-3.4** IF the key is unknown, the value is refused, or either new file would carry a problem of AC-3.1 after
  the write, THEN `set` SHALL name the problem, exit 1 and leave both new files byte-for-byte unchanged.
- **AC-3.5** WHILE the project file is absent and `config/delivery.json` or `config/gitlab.json` exists, `set` of a
  project-scoped key SHALL name `migrate`, exit 1 and write nothing.
- **AC-3.6** `set` SHALL replace the file atomically. It SHALL NOT commit, push or open a pull request.
- **AC-3.7** THE CLI SHALL exit 0 when it succeeds, 1 on a settings error and 2 on a usage error. A refusal SHALL
  print no traceback.

### Requirement 4 — `--trunk` (issue AC-4)

As the updater (#95), I want the project's settings as the fetched trunk holds them, so that a machine whose
checkout is behind still acts on the current value.

- **AC-4.1** WHEN `get`, `list` or `check` runs with `--trunk`, or `read_settings` with `trunk=True`, THE accessor
  SHALL take the project layer from the trunk copy of `config/framework.json`. The ref is built from `delivery.remote`
  and `delivery.trunk` as they resolve without `--trunk`. The machine file SHALL still be read from the checkout. A
  trunk value's origin SHALL be `<ref>:config/framework.json`.
- **AC-4.2** IF the ref does not exist, THEN the accessor SHALL raise a settings error that names the ref. It SHALL
  NOT fall back to the checkout's files.
- **AC-4.3** IF the trunk copy has no `config/framework.json`, THEN the accessor SHALL read `delivery.*` from the
  trunk copy of `config/delivery.json` and `gitlab.*` from the checkout's `config/gitlab.json`, by the rules of
  Requirement 5. Where neither exists, the defaults SHALL apply.
- **AC-4.4** THE accessor SHALL read the trunk blobs with one `git cat-file --batch` process, the object names on its
  standard input and no shell. It SHALL fetch nothing. IF `delivery.remote` or `delivery.trunk` holds whitespace, a
  control character, one of `:`, `~`, `^`, `?`, `*`, `[` or `\`, or the sequence `..` or `@{`, THEN it SHALL raise a
  settings error that names the key.

### Requirement 5 — the old files for one release, and their migration (issue AC-5)

As a project on today's files, I want every run that works today to keep working until the files are migrated.

- **AC-5.1** WHILE the project file is absent, THE accessor SHALL take the project layer from the old files: the
  `delivery.*` keys from `config/delivery.json` and the project-scoped `gitlab.*` keys from `config/gitlab.json`.
  The defaults SHALL apply where they hold nothing, and the machine file SHALL still override them.
- **AC-5.2** In legacy mode, THE accessor SHALL pass a value from an old file to its reader as the file holds it,
  without the checks of AC-3.1. It SHALL ignore a member the schema does not know, and a `steward` member that is
  not an object, and SHALL list each of them in `Settings.ignored`. `_comment`, and `token` in `config/gitlab.json`,
  SHALL be skipped without being listed.
- **AC-5.3** IF an old file is not readable JSON or is not an object, THEN a read of its namespace SHALL raise a
  settings error that names the file and reports the position only.
- **AC-5.4** A read of one namespace SHALL NOT open the old file of the other namespace.
- **AC-5.5** IF `config/gitlab.json` exists and the token file holds no token (AC-6.1), THEN its `token_type` SHALL
  override the project layer and SHALL be overridden by the machine file. This holds whether or not the project file
  exists.
- **AC-5.6** WHILE legacy mode holds, every reader SHALL accept the old files it accepts today and read the same
  values from them, so that a run that succeeds today succeeds with the same result. The one exception is the token
  of a `config/gitlab.json` that git does not ignore (AC-6.2).
- **AC-5.7** WHEN run as `migrate`, THE CLI SHALL write the new files and the token file from the old files, then
  delete the old files. IF the project file is absent, THEN it SHALL be written with `config/delivery.json`'s object
  as `delivery` and the project-scoped members of `config/gitlab.json` as `gitlab`, each without `_comment`. A
  `token_type` SHALL go into the machine file unless that file already sets one. A `token` SHALL go into the token
  file unless that file already holds a token.
- **AC-5.8** `migrate` SHALL delete an old file only after the files it wrote read back valid, and only when every
  key and the GitLab token resolve to the same values after the run as before it.
- **AC-5.9** IF an old file holds a key the schema does not know (other than `_comment` and `token`) or a value the
  schema refuses, or the run would change a resolved value, THEN `migrate` SHALL name the key, exit 1, and write and
  delete nothing.
- **AC-5.10** `migrate` SHALL create the token file owner-only where the operating system honours a file mode, and
  SHALL never print or log the token.
- **AC-5.11** WHEN no old file exists, `migrate` SHALL write nothing and exit 0.
- **AC-5.12** `prompts/update.txt` SHALL run `migrate` in the update worktree, in a commit that also holds the
  accessor and its readers, before the step that writes the marker. Where an old file exists, the update SHALL write
  no `config/framework.json` and no token file before `migrate` runs. It SHALL run `migrate` again in the main
  checkout after that checkout's fast-forward.
- **AC-5.13** `prompts/setup-claude.txt` and `prompts/setup-kiro.txt` SHALL install the accessor, whether or not they
  install a wrapper, and write `config/framework.json` from `templates/config/framework.json.template`. For a GitLab
  project they SHALL stub `credentials/gitlab-pat.txt` and `credentials/gitlab-pat.txt.template`. Their `.gitignore`
  blocks SHALL ignore `config/framework.local.json` and keep ignoring `config/gitlab.json`.
- **AC-5.14** `templates/config/delivery.json.template` and `templates/config/gitlab.json.template` SHALL no longer
  exist, and no live file SHALL name them.

### Requirement 6 — the GitLab token's home (issue scope)

As a GitLab project, I want the token in `credentials/`, beside the GitHub PAT, and never in a committed file.

- **AC-6.1** `gitlab_token` SHALL return the token and the file it came from. It SHALL take the token file when that
  file holds a token: not empty once stripped, and not starting with `PASTE_`. Otherwise it SHALL take the `token` of
  `config/gitlab.json` WHILE `git check-ignore` reports that file ignored. Both rules hold whether or not the project
  file exists.
- **AC-6.2** IF `config/gitlab.json` holds a token and git does not ignore the file, THEN `gitlab_token` SHALL raise
  a settings error that names the file, and SHALL NOT return that token. IF no source holds a token, THEN it SHALL
  raise a settings error that names the token file.
- **AC-6.3** `gitlab_wrapper.py`, and `merge_steward.read_token` for host gitlab without `--token-stdin` or
  `--token-file`, SHALL take the GitLab token from `gitlab_token` only. The wrapper SHALL refuse a token holding a
  character outside `!` to `~`. The refusal SHALL name the token's file and never its value.

### Requirement 7 — every reader goes through the accessor (issue scope)

As a framework maintainer, I want one reader of the settings files, so that a new key needs no second parser.

- **AC-7.1** `hooklib.delivery_settings` SHALL load `<project_dir>/scripts/framework_settings.py` by path, without
  registering it. It SHALL return `merge`, `verification`, `trunk` and `host` from a `read_settings` of the `delivery`
  namespace: the value stripped when it is a non-blank string, else the built-in `DELIVERY_DEFAULTS` value.
- **AC-7.2** `steward_delegate` in both wrappers SHALL read `delivery.host` through the accessor, an unset host
  meaning github. IF the read raises a settings error, THEN the wrapper SHALL log it and return its
  configuration-error exit (GitHub 2, GitLab 1), with no traceback and without running the steward.
- **AC-7.3** `gitlab_wrapper._load_config` SHALL build the mapping that `Transport.from_config` reads (`hostname`,
  `project_id`, `token`, `token_type`, `in_progress_label`) from a `read_settings` of the `gitlab` namespace and from
  `gitlab_token`. A settings error SHALL exit 1, as a refused `config/gitlab.json` does today. A refusal SHALL name
  the key and its origin. `gitlab_api/transport.py` SHALL keep its field names and `Transport.from_config`.
- **AC-7.4** `merge_steward.load_settings(path)` SHALL resolve through `read_settings`, with `path` as the project
  file. `path` defaults to `ROOT/config/framework.json`, and `--config` names it. The machine file and the old files
  are looked up beside it. `load_settings` SHALL refuse a `delivery.steward` entry of `Settings.ignored` and every
  entry under it, and SHALL keep its own value checks. `merge_steward.STEWARD_DEFAULTS` SHALL equal the schema's
  `delivery.steward.*` defaults.
- **AC-7.5** No reader SHALL open `config/delivery.json` or `config/gitlab.json` itself, or name either file in a
  path constant.
- **AC-7.6** The comments of `templates/ci/github-merge-steward.yml.template`,
  `templates/ci/github-steward-wake.yml.template` and `templates/ci/gitlab-delivery.gitlab-ci.yml.template` SHALL
  name the settings instead of the old files. No CI template SHALL gain or lose a step.

### Requirement 8 — agents run the accessor (issue scope)

As an agent, I want one command that answers a setting, so that I never parse a file.

- **AC-8.1** Every text under `clients/claude/`, `clients/kiro/` and `clients/common/` that tells an agent to read
  the delivery mode SHALL instead tell it to run `python scripts/framework_settings.py get <key>`, with the key it
  needs. A text that depends on a mode SHALL name the key and its value, for example `delivery.verification` is
  `watcher`.
- **AC-8.2** `clients/common/docs/delivery.md` SHALL name each setting it describes by its key, and SHALL point at
  `python scripts/framework_settings.py schema --json` for all of them.
- **AC-8.3** No live file under `clients/`, `prompts/` or `templates/` SHALL name `config/delivery.json` or
  `config/gitlab.json`. The exceptions are the migration text of `prompts/update.txt` and the `config/gitlab.json`
  line of the setup prompts' `.gitignore` blocks.

### Requirement 9 — the end-to-end proof (issue scope)

As a reviewer, I want the accessor and a migrated reader proven through their real command lines in CI.

- **AC-9.1** Committed tests in CI's `verify` job SHALL run the accessor's CLI as a child process in a temporary git
  repository whose remote is a local bare repository. Together they SHALL drive `get`, `list --json`, `set`, `check`,
  `--trunk` and `migrate`.
- **AC-9.2** A committed test in the same job SHALL run `scripts/merge_steward.py deploy-guard` as a child process in
  such a repository. It SHALL show that the steward reads `delivery.trunk` and `delivery.remote` from
  `config/framework.json`.

## Unchanged behaviour

- **UB-1** A project with neither the new files nor the old files SHALL CONTINUE TO run with `merge: direct` and
  `verification: session` in the hooks, both wrappers and the steward.
- **UB-2** Every key SHALL CONTINUE TO have today's default and meaning:
  - `delivery.merge` is `direct`, `delivery.verification` `session`, `delivery.trunk` `main` and `delivery.remote`
    `origin`;
  - `delivery.host` is unset (`""`). The hooks SHALL CONTINUE TO read an unset host as the old wrapper order, and the
    wrappers and the steward SHALL CONTINUE TO read it as github;
  - each `delivery.steward.<name>` is today's `STEWARD_DEFAULTS[name]`;
  - `gitlab.hostname` and `gitlab.project_id` are unset, and the GitLab wrapper refuses them as incomplete;
    `gitlab.in_progress_label` is `in-progress` and `gitlab.token_type` `private`.
- **UB-3** The hooks SHALL CONTINUE TO fail open. IF the accessor file is absent, cannot be loaded or raises, or a
  settings file is broken, THEN `delivery_settings` SHALL return `DELIVERY_DEFAULTS`. The gates SHALL CONTINUE TO
  decide as they do today for each setting. `hooks.py selftest`, whose scratch project has no `scripts/`, SHALL
  CONTINUE TO pass.
- **UB-4** `merge_steward.py` SHALL CONTINUE TO exit 2 on a configuration it refuses, now including a settings
  error. It SHALL CONTINUE TO refuse what `load_settings` refuses today, apart from an empty `host`, or a null one in
  `config/delivery.json`, which it now reads as github (UB-2). It SHALL CONTINUE TO offer its subcommands, its options
  (`--config` included) and its other exit codes.
- **UB-5** Both wrappers SHALL CONTINUE TO offer the same subcommands, options, exit codes and outputs, apart from
  the clean refusal of AC-7.2, the token refusal of AC-6.2 and refusal texts that name the new files.
  `steward_delegate` SHALL CONTINUE TO take `(verb, args, token, host)`, pass the token on standard input only, and
  return the steward's exit code. The GitHub wrapper's other verbs SHALL CONTINUE TO read no setting.

## Residuals

Out of scope per `prompt.md`: the update keys (#90, #93, #95), `config/toolchain.json`, `config/aws_accounts.json`
and `credentials/` beyond the token file. Further residuals are listed in `design.md` § Residuals.
