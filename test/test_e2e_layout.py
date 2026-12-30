"""L: the end-to-end check's separation from the default run, read from the repository (issue #99, design.md D9;
requirements AC-7.4; DL-007).

The end-to-end check (``test/e2e/``) reads the deployed AWS accounts and runs only through
``python scripts/run_checks.py --group e2e``, whose ``e2e_argv`` hands ``scripts/run_tests.py`` the arguments
``test/e2e -o addopts=``. These tests run in the default collection with no network and no AWS call, as
``test/test_forge_suite_layout.py`` does for ``test/forge``: they run ``pytest --collect-only`` on ``test/e2e`` under
the default configuration (``pyproject.toml`` sets no ``python_files``, so only ``test_*.py`` modules are collected),
which collects no test, and with the e2e group's arguments under the suite's own ``test/e2e/pytest.ini``, which
collects the one test of ``e2e_runner_deployed.py`` once per entry of ``config/aws_accounts.json``, its id the
entry's name; and they read that ini with ``configparser``: exactly ``[pytest]`` and its one key
``python_files = e2e_*.py``. A collection imports the e2e module and runs none of its tests. Every oracle is a literal
written here; the entry names are read from the accounts file with ``json``, never through ``cdk``.

Issue #103 (design.md D11, D12; AC-5.1 to AC-5.3, UB-6): the job ``e2e`` of ``.github/workflows/ci.yml`` and
``report``'s verdict on it, read with no network and no credential through L, ``test/test_forge_suite_layout.py``,
loaded by path from inside each test body (``_layout``) and registered in ``sys.modules`` under its own key before it
runs, as ``test/test_framework_install_ci_job.py`` does. L's ``read_workflow``, ``job_named``, ``steps_of``,
``needs_of``, ``run_of``, ``run_commands``, ``scalars_of`` and ``condition_of`` read the ``e2e`` job's runner, keys,
checkouts, credential writers, commands and AWS names, and ``report``'s ``needs``, ``if:`` and the lines its verdict
script holds before ``cat verdict.txt``; L's ``secret_step_problems`` holds each test secret to its forge job's and the
``e2e`` job's credential step. The job names, commands, secrets and verdict lines are literals written here.

Run: ``python scripts/run_tests.py test/test_e2e_layout.py``.
"""

from __future__ import annotations

import configparser
import importlib.util
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Optional, Sequence

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ENCODING = "utf-8"
COLLECTION_TIMEOUT_SECONDS = 300
DEFAULT_CONFIGURATION = "pyproject.toml"

# The end-to-end check's layout (D9).
E2E_SUITE = "test/e2e"
E2E_DIRECTORY = ROOT / E2E_SUITE
E2E_CONFIGURATION_NAME = "test/e2e/pytest.ini"
E2E_CONFIGURATION = ROOT / E2E_CONFIGURATION_NAME
CONFTEST_NAME = "test/e2e/conftest.py"
CONFTEST = ROOT / CONFTEST_NAME
# The module's path from test/e2e, the rootdir the suite's own configfile makes.
E2E_MODULE = "e2e_runner_deployed.py"
E2E_MODULE_NAME = "test/e2e/e2e_runner_deployed.py"
E2E_MODULE_PATH = ROOT / E2E_MODULE_NAME
CONFIGURATION_SECTION = "pytest"
# D9: `[pytest]` with its one key.
EXPECTED_E2E_CONFIGURATION = {"python_files": "e2e_*.py"}
# The arguments `scripts/run_checks.py` `e2e_argv` hands `scripts/run_tests.py`, written here as read there.
E2E_GROUP_ARGUMENTS = (E2E_SUITE, "-o", "addopts=")

# The accounts file the e2e test is parametrized over (D9: one id per entry, the entry's name).
ACCOUNTS_FILE_NAME = "config/aws_accounts.json"
ACCOUNTS_FILE = ROOT / ACCOUNTS_FILE_NAME
ACCOUNTS_KEY = "accounts"

NO_TESTS_COLLECTED = "no tests collected"
COLLECTION_ERROR_MARKERS = ("ERROR collecting", "ImportError", "ModuleNotFoundError")
# One line of `--collect-only -q`: a node id `<module>::<test>`, a parametrized test's id with its `[...]` parameter.
COLLECTED_ITEM = re.compile(r"^(?P<module>[^\s:][^:]*\.py)::(?P<test>[^\s\[]+)(?:\[(?P<parameter>.*)\])?$")

# L, the forge suite's layout test, whose workflow reader the workflow rows use (issue #103 D12).
LAYOUT_PATH = ROOT / "test" / "test_forge_suite_layout.py"
#: The fixed ``sys.modules`` key of L's by-path load; its dataclasses resolve their module through it.
LAYOUT_MODULE = "forge_suite_layout"
LAYOUT_DESCRIPTION = "the forge suite's layout test"

# The `e2e` job and `report` (D11; AC-5.1, AC-5.2), keys as docs.github.com "Workflow syntax for GitHub Actions" spells
# them.
JOB_E2E = "e2e"
JOB_REPORT = "report"
REPORT_NEEDS = ("verify", "forge", "forge-gitlab", "installer-e2e", JOB_E2E)
KEY_RUNS_ON = "runs-on"
KEY_PERMISSIONS = "permissions"
RUNNER = "ubuntu-latest"
DEV_INSTALL_COMMAND = 'pip install -e ".[dev]"'
E2E_GROUP_COMMAND = "python scripts/run_checks.py --group e2e"
# What configures an AWS credential: the action, or a variable named `AWS_...`.
AWS_ACTION = "configure-aws-credentials"
AWS_VARIABLE = re.compile(pattern=r"\bAWS_")

# The verdict's lines on the `e2e` job (D11): `echo "e2e job: ${{ needs.e2e.result }}" | tee -a verdict.txt`, then
# `if [ "<result>" != "success" ]; then status=N; fi`, or `[ "<result>" = "success" ] || status=N`, before
# `cat verdict.txt >> "$GITHUB_STEP_SUMMARY"`.
E2E_RESULT_EXPRESSION = r"\$\{\{\s*needs\.e2e\.result\s*\}\}"
E2E_RESULT = r"\"?" + E2E_RESULT_EXPRESSION + r"\"?"
SUCCESS = r"\"?success\"?"
FAILING_STATUS = r"status=[1-9][0-9]*"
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
E2E_RECORD = re.compile(
    pattern=r"^echo\s+\"e2e job:\s*" + E2E_RESULT_EXPRESSION + r"\"\s*\|\s*tee\s+-a\s+verdict\.txt$"
)
VERDICT_PUBLICATION = re.compile(pattern=r"^cat\s+verdict\.txt(?:\s|$)")


@dataclass(frozen=True)
class CredentialWriter:
    """A step of the ``e2e`` job that writes a test credential file from a secret (AC-5.1), and the forge job whose own
    credential step takes the same secret (AC-5.4)."""

    secret: str
    command: str
    forge_job: str

    def reference(self) -> re.Pattern[str]:
        """Both expression spellings of the secret: the property (``secrets.NAME``) and the index
        (``secrets['NAME']``)."""
        return re.compile(
            pattern=r"\bsecrets\s*(?:\.\s*" + self.secret + r"\b|\[\s*['\"]" + self.secret + r"['\"]\s*\])"
        )

    def expression(self) -> re.Pattern[str]:
        """The secret expression a step's ``env:`` hands the secret: ``${{ secrets.NAME }}``."""
        return re.compile(pattern=r"^\$\{\{\s*secrets\." + self.secret + r"\s*\}\}$")


CREDENTIAL_WRITERS = (
    CredentialWriter(
        secret="SFF_TEST_TOKEN",  # pragma: allowlist secret
        command="python test/forge/write_credential.py",
        forge_job="forge",
    ),
    CredentialWriter(
        secret="SFF_GITLAB_TEST_TOKEN",  # pragma: allowlist secret
        command="python test/forge_gitlab/write_credential.py",
        forge_job="forge-gitlab",
    ),
)


class CaseKeepingParser(configparser.ConfigParser):
    """An INI reader that keeps each key as written, as pytest reads its ``pytest.ini``."""

    def optionxform(self, optionstr: str) -> str:
        return optionstr


def read_document(*, path: Path) -> str:
    return path.read_text(encoding=SOURCE_ENCODING)


def collect_only(*, arguments: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """``python -m pytest --collect-only -q -p no:cacheprovider`` with ``arguments``, from the repository root."""
    return subprocess.run(
        args=[sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *arguments],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=COLLECTION_TIMEOUT_SECONDS,
        check=False,
    )


def collection_errors(*, output: str) -> list[str]:
    return [marker for marker in COLLECTION_ERROR_MARKERS if marker in output]


def collected_items(*, output: str) -> list[tuple[str, str, Optional[str]]]:
    """Each test ``--collect-only -q`` lists: its module's path from the rootdir, its name, and its parameter id
    (``None`` for a test that is not parametrized)."""
    items = (COLLECTED_ITEM.match(line.strip()) for line in output.splitlines())
    return [(item.group("module"), item.group("test"), item.group("parameter")) for item in items if item]


def entry_names() -> list[str]:
    """The names of the accounts file's entries: the keys of its ``accounts`` object."""
    document = json.loads(s=read_document(path=ACCOUNTS_FILE))
    accounts = document.get(ACCOUNTS_KEY) if isinstance(document, dict) else None
    assert isinstance(accounts, dict) and accounts, f"{ACCOUNTS_FILE_NAME} holds no non-empty `{ACCOUNTS_KEY}` object"
    return list(accounts)


def configuration_problems() -> list[str]:
    """D9: ``test/e2e/pytest.ini`` holds the one section ``[pytest]`` with exactly its one key."""
    parser = CaseKeepingParser(interpolation=None)
    try:
        parser.read_string(string=read_document(path=E2E_CONFIGURATION), source=E2E_CONFIGURATION_NAME)
    except configparser.Error as exc:
        return [f"{E2E_CONFIGURATION_NAME} is not an INI file configparser reads: {exc}"]
    sections = parser.sections()
    if sections != [CONFIGURATION_SECTION]:
        return [f"{E2E_CONFIGURATION_NAME} holds the sections {sections}, not exactly [{CONFIGURATION_SECTION}]"]
    keys = dict(parser[CONFIGURATION_SECTION])
    if keys != EXPECTED_E2E_CONFIGURATION:
        return [f"{E2E_CONFIGURATION_NAME} holds {keys}, not exactly {EXPECTED_E2E_CONFIGURATION}"]
    return []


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


def checkout_problems(*, steps: list[dict[str, Any]], layout: ModuleType) -> list[str]:
    """AC-5.1: the ``e2e`` job checks out, and no checkout keeps the token (``persist-credentials: false``)."""
    checkouts = [step for step in steps if str(step.get(layout.KEY_USES, "")).startswith(layout.CHECKOUT_ACTION)]
    if not checkouts:
        return [f"the job `{JOB_E2E}` has no `{layout.CHECKOUT_ACTION}` step"]
    problems = []
    for checkout in checkouts:
        inputs = checkout.get(layout.KEY_WITH)
        persisted = str(inputs.get(layout.KEY_PERSIST_CREDENTIALS, "")) if isinstance(inputs, dict) else ""
        if persisted.lower() != layout.YAML_FALSE:
            problems.append(f"the checkout of `{JOB_E2E}` keeps the token: {checkout}")
    return problems


def writer_problems(*, steps: list[dict[str, Any]], layout: ModuleType) -> list[str]:
    """AC-5.1: one step per credential writer, whose ``env:`` is exactly its secret handed the secret expression."""
    problems = []
    for writer in CREDENTIAL_WRITERS:
        writers = [step for step in steps if layout.run_of(step=step) == writer.command]
        if len(writers) != 1:
            problems.append(f"{len(writers)} steps of `{JOB_E2E}` run `{writer.command}`, not one")
            continue
        environment = writers[0].get(layout.KEY_ENV)
        keys = list(environment) if isinstance(environment, dict) else []
        value = environment.get(writer.secret) if isinstance(environment, dict) else None
        if keys != [writer.secret] or not (isinstance(value, str) and writer.expression().match(string=value)):
            problems.append(
                f"the `{writer.command}` step's `{layout.KEY_ENV}:` is {environment}, not exactly {writer.secret} "
                "handed the secret"
            )
    return problems


def command_problems(*, steps: list[dict[str, Any]], layout: ModuleType) -> list[str]:
    """AC-5.1's command list: the ``e2e`` job runs one dev install, one step per credential writer and, last, the e2e
    group, and no other command."""
    commands = layout.run_commands(steps=steps)
    expected = [DEV_INSTALL_COMMAND, *(writer.command for writer in CREDENTIAL_WRITERS), E2E_GROUP_COMMAND]
    problems = []
    if sorted(commands) != sorted(expected):
        problems.append(f"the commands of `{JOB_E2E}` are {commands}, not {expected} in any order")
    if layout.run_of(step=steps[-1]) != E2E_GROUP_COMMAND:
        problems.append(f"the last step of `{JOB_E2E}` is {steps[-1]}, not `run: {E2E_GROUP_COMMAND}`")
    return problems


def e2e_job_problems(*, workflow: dict[str, Any], layout: ModuleType) -> list[str]:
    """AC-5.1: the ``e2e`` job runs on ``ubuntu-latest`` beside the others, with no ``permissions`` of its own, lets no
    failure pass, keeps no token, writes both credentials, runs the e2e group last and configures no AWS credential."""
    job = layout.job_named(workflow=workflow, name=JOB_E2E)
    problems = []
    runner = job.get(KEY_RUNS_ON)
    if runner != RUNNER:
        problems.append(f"the job `{JOB_E2E}` has `{KEY_RUNS_ON}: {runner}`, not `{RUNNER}`")
    problems += [
        f"the job `{JOB_E2E}` has `{key}: {job.get(key)}`"
        for key in (layout.KEY_NEEDS, KEY_PERMISSIONS, layout.KEY_CONTINUE_ON_ERROR)
        if key in job
    ]
    steps = layout.steps_of(job=job, name=JOB_E2E)
    muted = [step for step in steps if layout.KEY_CONTINUE_ON_ERROR in step]
    if muted:
        problems.append(f"steps of `{JOB_E2E}` have `{layout.KEY_CONTINUE_ON_ERROR}:`, so a failure passes: {muted}")
    aws = [text for text in layout.scalars_of(node=job) if AWS_ACTION in text or AWS_VARIABLE.search(string=text)]
    if aws:
        problems.append(f"the job `{JOB_E2E}` configures an AWS credential: {aws}")
    problems += checkout_problems(steps=steps, layout=layout)
    problems += writer_problems(steps=steps, layout=layout)
    return problems + command_problems(steps=steps, layout=layout)


def verdict_problems(*, script: str, layout: ModuleType) -> list[str]:
    """AC-5.2: before ``cat verdict.txt``, the verdict records the ``e2e`` job's result and sets a failing status
    unless it succeeded; nothing assigns the status after that guard, and the script exits with it."""
    lines = [line.strip() for line in script.splitlines() if line.strip()]
    publications = [index for index, line in enumerate(lines) if VERDICT_PUBLICATION.match(string=line)]
    if len(publications) != 1:
        return [f"{len(publications)} lines of the verdict publish `verdict.txt` with `cat`, not one:\n{script}"]
    before = lines[: publications[0]]
    problems = []
    if not any(E2E_RECORD.match(string=line) for line in before):
        problems.append(f"no line of the verdict records the `{JOB_E2E}` job's result before `cat verdict.txt`")
    guards = [index for index, line in enumerate(before) if any(guard.match(string=line) for guard in E2E_GUARDS)]
    if not guards:
        problems.append(
            f"no line of the verdict sets a failing status unless the `{JOB_E2E}` job's result is success, before "
            "`cat verdict.txt`"
        )
    else:
        overwrites = [line for line in lines[guards[-1] + 1 :] if layout.STATUS_ASSIGNMENT.match(string=line)]
        if overwrites:
            problems.append(f"the verdict overwrites the `{JOB_E2E}` job's failing status afterwards: {overwrites}")
    if not layout.STATUS_EXIT.match(string=lines[-1]):
        problems.append(f'the verdict ends with `{lines[-1]}`, not with `exit "$status"`')
    return [f"{problem}\n{script}" for problem in problems]


def report_problems(*, workflow: dict[str, Any], layout: ModuleType) -> list[str]:
    """AC-5.2: ``report`` waits for exactly the five jobs, always runs, and its one verdict step judges ``e2e``."""
    report = layout.job_named(workflow=workflow, name=JOB_REPORT)
    problems = []
    needs = layout.needs_of(job=report)
    if sorted(needs) != sorted(REPORT_NEEDS):
        problems.append(f"`{JOB_REPORT}` needs {needs}, not {list(REPORT_NEEDS)}")
    if layout.condition_of(job=report) != layout.ALWAYS:
        problems.append(f"`{JOB_REPORT}` runs `{layout.KEY_IF}: {report.get(layout.KEY_IF)}`, not {layout.ALWAYS}")
    commands = layout.run_commands(steps=layout.steps_of(job=report, name=JOB_REPORT))
    verdicts = [command for command in commands if layout.SUMMARY_COMMAND in command]
    if len(verdicts) != 1:
        return problems + [f"{len(verdicts)} steps of `{JOB_REPORT}` run `{layout.SUMMARY_COMMAND}`, not one"]
    return problems + verdict_problems(script=verdicts[0], layout=layout)


def test_the_default_configuration_collects_no_e2e_test() -> None:
    """AC-7.4: the default configuration collects no test under ``test/e2e/``, its module there to be left out."""
    assert E2E_DIRECTORY.is_dir(), f"the end-to-end check's directory {E2E_SUITE} does not exist"
    assert E2E_MODULE_PATH.is_file(), f"the end-to-end module {E2E_MODULE_NAME} does not exist"
    completed = collect_only(arguments=["-c", DEFAULT_CONFIGURATION, E2E_SUITE])
    output = completed.stdout + completed.stderr
    expected = int(pytest.ExitCode.NO_TESTS_COLLECTED)
    assert completed.returncode == expected, f"the collection exited {completed.returncode}, not {expected}:\n{output}"
    assert NO_TESTS_COLLECTED in output, f"the collection does not say `{NO_TESTS_COLLECTED}`:\n{output}"
    errors = collection_errors(output=output)
    assert not errors, f"the collection reports {errors}:\n{output}"


def test_the_e2e_group_collects_one_test_per_entry() -> None:
    """AC-7.4: with the e2e group's arguments, ``test/e2e/pytest.ini`` collects the one test of
    ``e2e_runner_deployed.py`` once per entry of the accounts file, each id the entry's name."""
    for path, name in (
        (E2E_CONFIGURATION, E2E_CONFIGURATION_NAME),
        (CONFTEST, CONFTEST_NAME),
        (E2E_MODULE_PATH, E2E_MODULE_NAME),
        (ACCOUNTS_FILE, ACCOUNTS_FILE_NAME),
    ):
        assert path.is_file(), f"{name} does not exist"
    names = entry_names()
    completed = collect_only(arguments=E2E_GROUP_ARGUMENTS)
    output = completed.stdout + completed.stderr
    succeeded = int(pytest.ExitCode.OK)
    assert completed.returncode == succeeded, (
        f"the collection exited {completed.returncode}, not {succeeded}:\n{output}"
    )
    errors = collection_errors(output=output)
    assert not errors, f"the collection reports {errors}:\n{output}"
    items = collected_items(output=completed.stdout)
    tests = sorted({(module, test) for module, test, _parameter in items})
    assert len(tests) == 1 and tests[0][0] == E2E_MODULE, (
        f"the collection of {E2E_SUITE} lists the tests {tests}, not one test of {E2E_MODULE}:\n{output}"
    )
    parameters = [parameter for _module, _test, parameter in items]
    assert sorted(parameters, key=str) == sorted(names), (
        f"the collection of {E2E_SUITE} lists the ids {parameters}, not one per entry of {ACCOUNTS_FILE_NAME} "
        f"{names}:\n{output}"
    )


def test_the_e2e_configuration_holds_only_its_python_files() -> None:
    """AC-7.4: ``test/e2e/pytest.ini`` is ``[pytest]`` with its one key ``python_files = e2e_*.py``."""
    assert E2E_CONFIGURATION.is_file(), f"{E2E_CONFIGURATION_NAME}, the end-to-end check's configfile, does not exist"
    problems = configuration_problems()
    assert not problems, "\n".join(problems)


def test_the_e2e_job_runs_the_e2e_group() -> None:
    """AC-5.1, AC-5.3: the job ``e2e``, read through L, holds D11's runner, keys, checkout, writers and commands, and
    configures no AWS credential."""
    layout = _layout()
    problems = e2e_job_problems(workflow=layout.read_workflow(), layout=layout)
    assert not problems, f"{layout.WORKFLOW_NAME} does not run the e2e group as D11 writes it:\n" + "\n".join(problems)


def test_the_report_judges_the_e2e_job() -> None:
    """AC-5.2, AC-5.3: ``report`` needs exactly the five jobs, keeps ``if: always()``, and its verdict records the
    ``e2e`` job's result and fails unless it is ``success``."""
    layout = _layout()
    problems = report_problems(workflow=layout.read_workflow(), layout=layout)
    assert not problems, f"{layout.WORKFLOW_NAME} does not judge the `{JOB_E2E}` job:\n" + "\n".join(problems)


def test_each_secret_reaches_only_its_credential_steps() -> None:
    """UB-6, AC-5.4's secret oracle: L's ``secret_step_problems`` finds nothing for either test secret over its forge
    job and ``e2e``."""
    layout = _layout()
    text = layout.WORKFLOW.read_text(encoding=layout.SOURCE_ENCODING)
    workflow = layout.WorkflowReader(text=text).read()
    layout.job_named(workflow=workflow, name=JOB_E2E)
    problems = [
        problem
        for writer in CREDENTIAL_WRITERS
        for problem in layout.secret_step_problems(
            text=text,
            workflow=workflow,
            reference=writer.reference(),
            expression=writer.expression(),
            secret=writer.secret,
            command=writer.command,
            jobs=(writer.forge_job, JOB_E2E),
        )
    ]
    assert not problems, "a test secret reaches more than its credential steps:\n" + "\n".join(problems)


def test_the_e2e_job_runs_only_its_listed_commands() -> None:
    """UB-6, AC-5.1's command list: the ``e2e`` job runs the dev install, the two credential writers and, last, the
    e2e group, and nothing else that could print a secret or a credential file."""
    layout = _layout()
    job = layout.job_named(workflow=layout.read_workflow(), name=JOB_E2E)
    problems = command_problems(steps=layout.steps_of(job=job, name=JOB_E2E), layout=layout)
    assert not problems, "\n".join(problems)
