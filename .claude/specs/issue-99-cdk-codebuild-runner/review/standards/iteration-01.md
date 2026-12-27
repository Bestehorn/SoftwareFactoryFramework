# Standards review — design iteration 01 (issue #99, tier M)

The product/toolchain boundary holds: `.claude/rules/file-organization.md`, `test/test_layout.py` and
`docs/forLLMConsumption.md` are not in `config/toolchain.json`, and D10 "Not edited" keeps `scripts/`,
`.github/workflows/` and every listed file out of the change.

## Framework CDK conventions (setup-kiro §8.8, §8.9, §8.10, §8.17, §8.31)

- §8.8 rule 1, prefer L2: D4's `CfnSecret` and D5 item 5's `Triggers.FilterGroups` override are L1. D0.1 and D0.5 show
  the L2 cannot express either, so the departure is forced and no DL entry is owed.
- §8.8 rule 2 and §8.9 rule 1, values from `src/aws_config.py`: the design departs, and DL-004 records why. §8.9
  rules 2 to 4 (no hardcoded AWS values, `boto3.Session(profile_name, region_name)`, an environment is one file
  edit): conform (D2, D6, AC-2.4).
- §8.8 rule 3, one stack per file: conforms (D1).
- §8.17 rule 1, no mutating call outside CDK: D6's `put_secret_value` writes a secret value outside CDK. DL-002
  records why, and UB-3 bounds it. §8.17 rule 3, diff, synth, then deploy through the deploy script: conforms (D7).
- §8.10's `cdk` extra and §8.31's `.[dev,cdk]`: conform (D10, DL-006). `dev` includes `cdk`.
- §8.8, §8.9 and §8.17 are not installed here. C1 covers that.

## Findings

### C1 — Residuals omit rules that this change makes applicable or stale
Severity: C
Location: requirements.md § Residuals, design.md § Residuals (the `cdk-rules.md` line)
Defect: setup-claude installs `aws-config.md` in an AWS project, and with `cdk/` this repository is one. That rule's
rule 1 ("ALL AWS account IDs, profiles, and regions come from" `src/aws_config.py`) would contradict DL-004.
`tech-stack.md` "Not shipped" names only `scripts/api_reference/`. `dependencies.md` rule 2 has no `cdk` location,
although the framework's §8.10 has `CDK / infra -> [project.optional-dependencies.cdk]`. No residual names any of
these (post-activity.md rule 4).
Proposed-edit: in both files, replace the line with "`cdk-rules.md`, `cdk-deployment-only.md` and `aws-config.md`,
which setup-claude installs where a project has `cdk/` or AWS accounts, are not installed here, and neither
`tech-stack.md` "Not shipped" nor `dependencies.md` rule 2 names `cdk/` or its extra yet; the next promotion decides
them (DL-004 for `aws-config.md`)."

### C2 — The coverage gate also misses `cdk/`
Severity: C
Location: requirements.md and design.md § Residuals (the bandit/mypy line)
Defect: `scripts/run_tests.py` `COVERAGE_SOURCE = "src"` puts `cdk/` outside testing.md rule 2's 80% gate. The
residual names only bandit and mypy.
Proposed-edit: "`cdk/` is covered by none of bandit (...), mypy (`mypy src`) and the coverage gate
(`scripts/run_tests.py` `COVERAGE_SOURCE`)."

### C3 — The code shapes contradict D1's stated conventions
Severity: C
Location: design.md § D3, § D5 items 2 and 5, § D7 "Every CDK argv"; requirements.md AC-6.6
Defect: D1 says JSON field names are constants and every call site names its arguments (coding-standards.md rules 1
and 4). The repository names even standard-library arguments (`test/test_forge_suite_layout.py`
`ast.parse(source=..., filename=...)`). Yet the shapes use literal keys (`{"StringEquals": ...}`,
`{"Type": t, "Pattern": p}`) and positional calls (`cast(codebuild.CfnProject, ...)`,
`try_get_context(context_key(env))`, `project_name(env)`, `list2cmdline([...])`, `shutil.which("cdk")`). jsii's
variadic `FilterGroup.in_event_of` and `node.add_dependency` accept no keyword.
Proposed-edit: append to D1's first paragraph: "The shapes in D3 to D8 are shorthand: their keys are
`cdk/settings.py` constants, and every call names its arguments except the variadic `FilterGroup.in_event_of` and
`node.add_dependency`."

### C4 — `DeployStepError` is declared but never raised
Severity: C
Location: design.md § D1 (the `cdk/errors.py` row), § D7 "A non-zero exit or a `RunnerAppError`"
Defect: In D7 a non-zero exit ends the entry with a log line and raises no `DeployStepError`, so D1 declares a class
nothing uses (design-principles.md rule 2).
Proposed-edit: delete `DeployStepError` from D1's row, or write in D7 "a non-zero exit raises `DeployStepError`
naming the step and the exit code".

### C5 — The e2e ini's `addopts` has no effect in the run that uses the ini
Severity: C
Location: design.md § D9, § Testing Strategy "Layout"; requirements.md AC-7.4
Defect: `scripts/run_checks.py` `e2e_argv` passes `-o addopts=`, which replaces the `addopts` of the configfile
pytest uses, here `test/e2e/pytest.ini`. So `-p no:cacheprovider` never takes effect under `--group e2e`. The cache
is written to `test/e2e/.pytest_cache/`, which `.gitignore` `.pytest_cache/` ignores.
Proposed-edit: delete "`addopts = -p no:cacheprovider`" from D9 and AC-7.4, and change the layout test's "two keys"
to "one key".

### C6 — `cdk.json` depends on an activated environment
Severity: C
Location: design.md § D1 (the `cdk.json` paragraph)
Defect: `"app": "python -m cdk.app"` finds `python` through `PATH`. `per-worktree-venv.md` rule 2, which is scoped to
`**/cdk.json`, says never to rely on that. D7 conforms because it always passes `--app` with `sys.executable`. A
by-hand call does not.
Proposed-edit: replace "serves a by-hand `cdk` call from an activated venv" with "gives every CLI call its `output`
and `versionReporting`; an agent runs only `python -m cdk.deploy`, using the venv's absolute interpreter
(`per-worktree-venv.md` rule 2)".

### C7 — The default suite's new prerequisites are not flagged where developers read
Severity: C
Location: design.md § D10 (the map's "Testing gains `test/cdk/` and `test/e2e/`"), § Testing Strategy "Runtime"
Defect: `test/cdk/` makes Python 3.10+ and Node.js 22+ prerequisites of the default suite on every machine that runs
it, including the CI-outage pre-push run, while `requires-python` stays `>=3.9`. The design states this only as
something CI provides (design-principles.md rule 3 says to flag such a change).
Proposed-edit: in D10, write "'Testing' gains `test/cdk/` (needs Python 3.10+ and Node.js 22+, DL-006) and
`test/e2e/`".

### C8 — `prompts.md` stops when the spec opened
Severity: C
Location: prompts.md
Defect: document-user-prompts.md rule 2 asks for the full chronological conversation. The assistant's answers on #99
appear only as pointers, and nothing after the spec opened is recorded: not the research bursts, not DL-002 to
DL-007, not the dispatch to the author. Issue-105's "Exchanges in this spec" section does record such exchanges.
Proposed-edit: append an "Exchanges in this spec" section that lists those exchanges with their timestamps and DL ids.

### D1 — Stale test name
Severity: D
Location: requirements.md AC-8.3
`test_python_lives_only_in_src_test_and_scripts` already leaves out `.claude/hooks/` and will also leave out `cdk/`.
Renaming it is optional.

CLEAN

Verdict: READY (A+B: 0)
