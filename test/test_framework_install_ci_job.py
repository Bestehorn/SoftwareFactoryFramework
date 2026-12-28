"""The installer's end-to-end CI job and the report's verdict on it, read from the repository (issue #168, design.md
D15, § Testing Strategy "The CI job"; AC-11.4).

``.github/workflows/ci.yml`` runs ``test/e2e_installer/`` in a job ``installer-e2e`` of its own (DL-011), on an
Ubuntu and a Windows runner for every pull request, and its ``report`` job fails the pipeline unless that job
succeeded. These tests read the workflow with no network and no credential, through L,
``test/test_forge_suite_layout.py``, loaded by path from inside the test body (``_layout``) and registered in
``sys.modules`` under its own key before it runs, as ``test/test_forge_gitlab_layout.py`` does, so this file collects
whatever L holds. L's ``read_workflow``, ``job_named``, ``steps_of``, ``needs_of``, ``run_commands`` and
``condition_of`` read the ``installer-e2e`` job's matrix ``os: [ubuntu-latest, windows-latest]``, its ``fail-fast:
false``, its ``runs-on``, its checkout and Python steps and its one check command ``python scripts/run_tests.py
--workers 1 test/e2e_installer -o addopts=``; and the ``report`` job's ``needs`` and the two lines its verdict script
gains before ``cat verdict.txt``.

Run: ``python scripts/run_tests.py test/test_framework_install_ci_job.py``.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
LAYOUT_PATH = ROOT / "test" / "test_forge_suite_layout.py"
#: The fixed ``sys.modules`` key of L's by-path load; its dataclasses resolve their module through it.
LAYOUT_MODULE = "forge_suite_layout"
LAYOUT_DESCRIPTION = "the forge suite's layout test"

# The `e2e` job's keys (docs.github.com "Workflow syntax for GitHub Actions").
KEY_STRATEGY = "strategy"
KEY_FAIL_FAST = "fail-fast"
KEY_MATRIX = "matrix"
KEY_OS = "os"
KEY_RUNS_ON = "runs-on"
KEY_PYTHON_VERSION = "python-version"

# § Testing Strategy "The CI job": the matrix, the runner it selects, the two actions and the job's two commands.
E2E_MATRIX = {KEY_OS: ["ubuntu-latest", "windows-latest"]}
MATRIX_RUNNER = re.compile(pattern=r"^\$\{\{\s*matrix\.os\s*\}\}$")
CHECKOUT_STEP = "actions/checkout@v4"
SETUP_PYTHON_ACTION = "actions/setup-python@"
SETUP_PYTHON_STEP = "actions/setup-python@v5"
PYTHON_VERSION = "3.10"
DEV_INSTALL_COMMAND = 'pip install -e ".[dev]"'
E2E_COMMAND = "python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts="

E2E_RESULT_EXPRESSION = r"\$\{\{\s*needs\.installer-e2e\.result\s*\}\}"
E2E_RESULT = r"\"?" + E2E_RESULT_EXPRESSION + r"\"?"
SUCCESS = r"\"?success\"?"
FAILING_STATUS = r"status=[1-9][0-9]*"
# `if [ "<result>" != "success" ]; then status=N; fi`, or `[ "<result>" = "success" ] || status=N`.
E2E_GUARDS = (
    re.compile(
        pattern=r"^if\s+\[\[?\s*"
        + E2E_RESULT
        + r"\s*!=\s*"
        + SUCCESS
        + r"\s*\]\]?\s*;\s*then\s+"
        + FAILING_STATUS
        + r"\s*;\s*fi$"
    ),
    re.compile(
        pattern=r"^\[\[?\s*" + E2E_RESULT + r"\s*==?\s*" + SUCCESS + r"\s*\]\]?\s*\|\|\s*" + FAILING_STATUS + r"$"
    ),
)
# `echo "installer-e2e job: ${{ needs.installer-e2e.result }}" | tee -a verdict.txt`.
E2E_RECORD = re.compile(
    pattern=r"^echo\s+\"installer-e2e job:\s*" + E2E_RESULT_EXPRESSION + r"\"\s*\|\s*tee\s+-a\s+verdict\.txt$"
)
# `cat verdict.txt >> "$GITHUB_STEP_SUMMARY"`, which publishes the verdict.
VERDICT_PUBLICATION = re.compile(pattern=r"^cat\s+verdict\.txt(?:\s|$)")


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, so its dataclasses resolve their module.

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"{description} {path.relative_to(ROOT).as_posix()} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _layout() -> ModuleType:
    """L, ``test/test_forge_suite_layout.py``, the forge suite's layout test, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=LAYOUT_PATH, name=LAYOUT_MODULE, description=LAYOUT_DESCRIPTION)


def steps_using(*, steps: list[dict[str, Any]], action: str, layout: ModuleType) -> list[int]:
    """The indexes of the steps whose ``uses:`` names ``action`` at any version (``actions/checkout@``)."""
    return [index for index, step in enumerate(steps) if str(step.get(layout.KEY_USES, "")).startswith(action)]


def step_input(*, step: dict[str, Any], name: str, layout: ModuleType) -> str:
    """The ``with:`` input ``name`` of ``step``, as written; empty when the step does not give it."""
    inputs = step.get(layout.KEY_WITH)
    return str(inputs.get(name, "")) if isinstance(inputs, dict) else ""


def action_problems(*, steps: list[dict[str, Any]], layout: ModuleType) -> list[str]:
    """The ``e2e`` job checks out once with ``actions/checkout@v4`` without keeping the token, then sets up Python 3.10
    once with ``actions/setup-python@v5``."""
    job = layout.JOB_E2E
    problems = []
    checkouts = steps_using(steps=steps, action=layout.CHECKOUT_ACTION, layout=layout)
    setups = steps_using(steps=steps, action=SETUP_PYTHON_ACTION, layout=layout)
    if [steps[index].get(layout.KEY_USES) for index in checkouts] != [CHECKOUT_STEP]:
        problems.append(f"the job `{job}` does not check out with exactly one `{CHECKOUT_STEP}` step: {steps}")
    else:
        persisted = step_input(step=steps[checkouts[0]], name=layout.KEY_PERSIST_CREDENTIALS, layout=layout)
        if persisted.lower() != layout.YAML_FALSE:
            problems.append(f"the checkout of `{job}` keeps the token: {steps[checkouts[0]]}")
    if [steps[index].get(layout.KEY_USES) for index in setups] != [SETUP_PYTHON_STEP]:
        problems.append(f"the job `{job}` does not set up Python with exactly one `{SETUP_PYTHON_STEP}` step: {steps}")
    elif step_input(step=steps[setups[0]], name=KEY_PYTHON_VERSION, layout=layout) != PYTHON_VERSION:
        problems.append(f"the job `{job}` does not set up Python {PYTHON_VERSION}: {steps[setups[0]]}")
    if checkouts and setups and checkouts[0] > setups[0]:
        problems.append(f"the job `{job}` sets up Python before it checks out")
    return problems


def command_problems(*, steps: list[dict[str, Any]], layout: ModuleType) -> list[str]:
    """The ``e2e`` job runs exactly the dev install and its one check command, the check command last, and no step
    lets its failure pass."""
    job = layout.JOB_E2E
    problems = []
    commands = layout.run_commands(steps=steps)
    if commands != [DEV_INSTALL_COMMAND, E2E_COMMAND]:
        problems.append(f"the commands of `{job}` are {commands}, expected [{DEV_INSTALL_COMMAND}, {E2E_COMMAND}]")
    if layout.run_of(step=steps[-1]) != E2E_COMMAND:
        problems.append(f"the last step of `{job}` is {steps[-1]}, not `run: {E2E_COMMAND}`")
    muted = [step for step in steps if layout.KEY_CONTINUE_ON_ERROR in step]
    if muted:
        problems.append(f"steps of `{job}` have `{layout.KEY_CONTINUE_ON_ERROR}:`, so their failure passes: {muted}")
    return problems


def e2e_job_problems(*, workflow: dict[str, Any], layout: ModuleType) -> list[str]:
    """AC-11.4: the ``e2e`` job runs for every pull request, on an Ubuntu and a Windows runner with ``fail-fast:
    false``, and nothing in it lets a failure pass."""
    name = layout.JOB_E2E
    job = layout.job_named(workflow=workflow, name=name)
    problems = []
    triggers = workflow.get(layout.KEY_ON)
    if not isinstance(triggers, dict) or layout.TRIGGER_PULL_REQUEST not in triggers:
        problems.append(f"{layout.WORKFLOW_NAME} does not run on `{layout.TRIGGER_PULL_REQUEST}`: {triggers}")
    if layout.KEY_IF in job:
        problems.append(f"the job `{name}` runs only `{layout.KEY_IF}: {job.get(layout.KEY_IF)}`")
    if layout.KEY_CONTINUE_ON_ERROR in job:
        problems.append(f"the job `{name}` has `{layout.KEY_CONTINUE_ON_ERROR}:`; it hides a failure")
    strategy = job.get(KEY_STRATEGY)
    fail_fast = strategy.get(KEY_FAIL_FAST, "") if isinstance(strategy, dict) else ""
    if str(fail_fast).lower() != layout.YAML_FALSE:
        problems.append(f"the job `{name}` has `{KEY_STRATEGY}: {strategy}`, not `{KEY_FAIL_FAST}: false`")
    matrix = strategy.get(KEY_MATRIX) if isinstance(strategy, dict) else None
    if matrix != E2E_MATRIX:
        problems.append(f"the matrix of `{name}` is {matrix}, not {E2E_MATRIX}")
    runner = str(job.get(KEY_RUNS_ON, ""))
    if MATRIX_RUNNER.match(string=runner) is None:
        problems.append(f"the job `{name}` has `{KEY_RUNS_ON}: {runner}`, not the matrix's `{KEY_OS}`")
    steps = layout.steps_of(job=job, name=name)
    return problems + action_problems(steps=steps, layout=layout) + command_problems(steps=steps, layout=layout)


def verdict_problems(*, script: str, layout: ModuleType) -> list[str]:
    """The verdict records the ``e2e`` job's result and sets a failing status unless it succeeded, both before ``cat
    verdict.txt``; nothing assigns the status after that guard, and the script exits with it."""
    lines = [line.strip() for line in script.splitlines() if line.strip()]
    publications = [index for index, line in enumerate(lines) if VERDICT_PUBLICATION.match(string=line)]
    if len(publications) != 1:
        return [f"{len(publications)} lines of the verdict publish `verdict.txt` with `cat`, not one:\n{script}"]
    before = lines[: publications[0]]
    records = [line for line in before if E2E_RECORD.match(string=line)]
    guards = [index for index, line in enumerate(before) if any(guard.match(string=line) for guard in E2E_GUARDS)]
    job = layout.JOB_E2E
    problems = []
    if not records:
        problems.append(f"no line of the verdict records the `{job}` job's result before `cat verdict.txt`")
    if not guards:
        problems.append(
            f"no line of the verdict sets a failing status unless the `{job}` job's result is success, before "
            "`cat verdict.txt`"
        )
    else:
        overwrites = [line for line in lines[guards[-1] + 1 :] if layout.STATUS_ASSIGNMENT.match(string=line)]
        if overwrites:
            problems.append(f"the verdict overwrites the `{job}` job's failing status afterwards: {overwrites}")
    if not layout.STATUS_EXIT.match(string=lines[-1]):
        problems.append(f'the verdict ends with `{lines[-1]}`, not with `exit "$status"`')
    return [f"{problem}\n{script}" for problem in problems]


def report_problems(*, workflow: dict[str, Any], layout: ModuleType) -> list[str]:
    """AC-11.4: ``report`` waits for ``e2e``, always runs, and its one verdict step judges the ``e2e`` job."""
    name = layout.JOB_REPORT
    report = layout.job_named(workflow=workflow, name=name)
    problems = []
    needs = layout.needs_of(job=report)
    if layout.JOB_E2E not in needs:
        problems.append(f"`{name}` needs {needs}, not `{layout.JOB_E2E}`")
    if layout.condition_of(job=report) != layout.ALWAYS:
        problems.append(f"`{name}` runs `{layout.KEY_IF}: {report.get(layout.KEY_IF)}`, not {layout.ALWAYS}")
    commands = layout.run_commands(steps=layout.steps_of(job=report, name=name))
    verdicts = [command for command in commands if layout.SUMMARY_COMMAND in command]
    if len(verdicts) != 1:
        return problems + [f"{len(verdicts)} steps of `{name}` run `{layout.SUMMARY_COMMAND}`, not one"]
    return problems + verdict_problems(script=verdicts[0], layout=layout)


def test_e2e_job_and_report() -> None:
    layout = _layout()
    workflow = layout.read_workflow()
    problems = e2e_job_problems(workflow=workflow, layout=layout)
    problems += report_problems(workflow=workflow, layout=layout)
    assert not problems, f"{layout.WORKFLOW_NAME} does not run and judge the `{layout.JOB_E2E}` job:\n" + "\n".join(
        problems
    )
