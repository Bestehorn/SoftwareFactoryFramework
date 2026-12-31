"""L: the end-to-end suite's separation from the default run, its fixtures, its one-process run and its CI job, read
from the repository (issue #99, design.md D9, requirements AC-7.4, DL-007; issue #103, design.md D8 and D10 to D12,
requirements AC-3.1, AC-3.2, AC-4.1 to AC-4.5, AC-5.1 to AC-5.3, UB-1, UB-6).

``test/e2e/`` holds the fleet harness: the fake client ``fake_claude.py``, the scenarios ``e2e_*.py`` and the conftest
that gives each scenario its own installed clone and makes every e2e run one process. The scenarios run only through
``python scripts/run_checks.py --group e2e``, whose ``e2e_argv`` hands ``scripts/run_tests.py`` the arguments
``test/e2e -o addopts=``. The deployed-runner verifier ``verify_deployed_runner.py``, which reads the deployed AWS
accounts, has a name no ``python_files`` pattern matches and runs only through its one documented command,
``python scripts/run_tests.py test/e2e/verify_deployed_runner.py -o addopts=``: pytest collects a file named on the
command line whatever ``python_files`` says. These tests run in the default collection with no network and no AWS
call, as ``test/test_forge_suite_layout.py`` does for ``test/forge``. They run ``pytest --collect-only``, which imports
the modules and runs none of their tests: on ``test/e2e`` under the default configuration (``pyproject.toml`` sets no
``python_files``, so only ``test_*.py`` modules are collected), which collects no test; with the e2e group's arguments
under the suite's own ``test/e2e/pytest.ini``, which collects exactly the ``test_`` functions an AST walk finds in the
``e2e_*.py`` modules, a non-empty set holding no test of the verifier; and with the verifier's command, which collects
its one test once per entry of ``config/aws_accounts.json``, its id the entry's name. They read that ini with
``configparser``: exactly ``[pytest]`` and its one key ``python_files = e2e_*.py``. Every oracle is a literal written
here; the entry names are read from the accounts file with ``json``, never through ``cdk``.

Issue #103 D8 and D12 also hold, through X1 (``test/test_client_contract_layout.py``, loaded by path under
``client_contract_layout`` as ``test/test_fake_claude.py`` does) and L:

- UB-1: with ``fake_claude``, ``fleet_installed_clone``, ``forge_ephemeral`` and every ``framework_installer`` entry
  first taken off ``sys.modules``, as X1's ``_load_conftest_offline`` does, the conftest loads by path inside X1's
  ``offline_guard`` and ``_no_process_start`` (no connection, no credential open, no process start) and leaves
  ``installed_clone.py``, ``ephemeral.py`` and ``fake_claude.py`` loaded under those three keys.
- AC-4.2 (a stub check): the conftest's ``pytest_cmdline_main`` carries ``tryfirst`` as pluggy parses
  ``pytest.hookimpl``, turns a stub config's ``numprocesses`` of 4 into 0 and returns ``None``; ``E2E_COMMAND``, which
  a distributed run is refused with, is the one-process command. Its place before xdist's own hook rests on D8's
  registration order.
- AC-3.1, AC-3.2 (AST): the conftest's ``installed_clone`` meets X1's fixture rules (``_fixture_problems``: a
  ``pytest.fixture`` with no ``scope`` that calls ``refuse_distributed_run`` before its one ``with``, whose one item
  calls ``installed_clone`` on the module loaded under ``fleet_installed_clone``, and yields once inside it), takes
  ``worker_id`` and passes exactly ``worker_id=worker_id`` and ``command=E2E_COMMAND`` to the refusal; ``fake_client``
  is a ``pytest.fixture`` with no ``scope`` that takes ``installed_clone``; no ``e2e_*.py`` calls ``provision`` or
  ``installed_clone``.
- AC-4.4 (AST): in every ``.py`` under ``test/e2e/``, L's ``skipping_outcomes`` finds nothing and ``collection_hooks``
  finds only the conftest's one ``pytest_cmdline_main``; no ``test_`` function of a scenario or of the verifier holds
  a ``return`` of its own; the ini is pinned.
- AC-4.3: a fenced code block of ``docs/aws-runner.md`` "Verify" holds the verifier's command as a line of its own.
- AC-4.1: no path under ``test/e2e/`` is named, case folded, ``test_*.py`` or ``*_test.py``.
- UB-6 (AST): no ``.py`` under ``test/e2e/`` holds a string constant but a docstring naming ``credentials`` (L's
  ``string_constants``), the rule first shown to find the one in a sample.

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

import ast
import configparser
import fnmatch
import importlib.util
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any, Optional, Sequence

import pluggy
import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ENCODING = "utf-8"
COLLECTION_TIMEOUT_SECONDS = 300
DEFAULT_CONFIGURATION = "pyproject.toml"
ATTRIBUTE_FILE = "__file__"
MODULE_SEPARATOR = "."
SYS_PATH = "path"

# The end-to-end suite's layout (issue #99 D9; issue #103 D8).
E2E_SUITE = "test/e2e"
E2E_DIRECTORY = ROOT / E2E_SUITE
E2E_CONFIGURATION_NAME = "test/e2e/pytest.ini"
E2E_CONFIGURATION = ROOT / E2E_CONFIGURATION_NAME
CONFTEST_NAME = "test/e2e/conftest.py"
CONFTEST = ROOT / CONFTEST_NAME
CONFIGURATION_SECTION = "pytest"
PYTHON_FILES_KEY = "python_files"
#: The scenarios' modules, the suite's one ``python_files`` pattern (D8: the ini is unchanged).
SCENARIO_FILES = "e2e_*.py"
# D9: `[pytest]` with its one key.
EXPECTED_E2E_CONFIGURATION = {PYTHON_FILES_KEY: SCENARIO_FILES}
# The arguments `scripts/run_checks.py` `e2e_argv` hands `scripts/run_tests.py`, written here as read there.
E2E_GROUP_ARGUMENTS = (E2E_SUITE, "-o", "addopts=")
#: The names pytest's default ``python_files`` collects, which no path under ``test/e2e/`` may have (AC-4.1).
DEFAULT_TEST_FILES = ("test_*.py", "*_test.py")
EVERY_PATH = "*"
PYTHON_FILES = "*.py"
TEST_PREFIX = "test_"
FUNCTION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)
#: The scopes whose ``return`` is not the enclosing function's own (AC-4.4).
NESTED_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)

# The deployed-runner verifier (D10): its path from test/e2e, the rootdir the suite's own configfile makes, its one
# test, and its one documented command, which names the file so pytest collects it whatever `python_files` says.
VERIFIER_MODULE = "verify_deployed_runner.py"
VERIFIER_NAME = "test/e2e/verify_deployed_runner.py"
VERIFIER_PATH = ROOT / VERIFIER_NAME
VERIFIER_TEST = "test_the_deployed_runner_matches_the_settings"
VERIFIER_ARGUMENTS = (VERIFIER_NAME, "-o", "addopts=")
VERIFIER_COMMAND = "python scripts/run_tests.py test/e2e/verify_deployed_runner.py -o addopts="
# AC-4.3: the runner guide's section that names the command, in one of its fenced code blocks.
RUNNER_GUIDE_NAME = "docs/aws-runner.md"
RUNNER_GUIDE = ROOT / RUNNER_GUIDE_NAME
VERIFY_HEADING = "## Verify"
#: A heading of level one or two, which ends the section; ``###`` does not.
SECTION_HEADING = re.compile(pattern=r"^#{1,2}\s")
FENCE = "```"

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

# X1, the client-contract layout test: its offline guard and process-start refusal guard the conftest's load (UB-1),
# and its fixture rules judge the conftest's `installed_clone` (AC-3.1). Loaded under `test/test_fake_claude.py`'s key.
GUARD_PATH = ROOT / "test" / "test_client_contract_layout.py"
GUARD_MODULE = "client_contract_layout"
GUARD_DESCRIPTION = "the client-contract layout test, which holds the offline guard,"

# D8: the modules the conftest loads by path, each under its fixed `sys.modules` key, and the key it is loaded under
# here; all are taken off `sys.modules` before each guarded load, with every `framework_installer` entry.
FAKE_NAME = "test/e2e/fake_claude.py"
FAKE_PATH = ROOT / FAKE_NAME
FAKE_MODULE = "fake_claude"
INSTALLED_CLONE_PATH = ROOT / "test" / "fleet_support" / "installed_clone.py"
INSTALLED_CLONE_MODULE = "fleet_installed_clone"
EPHEMERAL_PATH = ROOT / "test" / "forge" / "ephemeral.py"
EPHEMERAL_MODULE = "forge_ephemeral"
CONFTEST_LOADS = (
    (INSTALLED_CLONE_MODULE, INSTALLED_CLONE_PATH),
    (EPHEMERAL_MODULE, EPHEMERAL_PATH),
    (FAKE_MODULE, FAKE_PATH),
)
INSTALLER_PACKAGE = "framework_installer"
CONFTEST_MODULE = "e2e_conftest"
CONFTEST_DESCRIPTION = "the e2e suite's conftest"
RELOADED_MODULES = frozenset({CONFTEST_MODULE, INSTALLED_CLONE_MODULE, EPHEMERAL_MODULE, FAKE_MODULE})
CONFTEST_IMPORT = f"{CONFTEST_NAME} was imported"

# D8's one-process hook (AC-4.2): pluggy's option key, a stub config's worker count, and the one-process values.
ONE_PROCESS_HOOK = "pytest_cmdline_main"
TRYFIRST = "tryfirst"
STUB_WORKERS = 4
ONE_PROCESS = 0
REFUSAL_COMMAND_NAME = "E2E_COMMAND"
ONE_PROCESS_COMMAND = "python scripts/run_tests.py --workers 1 test/e2e -o addopts="

# D8's fixtures (AC-3.1, AC-3.2) and the keywords of the refusal `installed_clone` makes first.
FIXTURE_NAME = "installed_clone"
CLIENT_FIXTURE_NAME = "fake_client"
WORKER_ID = "worker_id"
COMMAND_KEYWORD = "command"
EXPECTED_REFUSAL = {WORKER_ID: WORKER_ID, COMMAND_KEYWORD: REFUSAL_COMMAND_NAME}

# UB-6: what no string constant of a `test/e2e/` module but a docstring names, and the rule's sample, whose line 2
# names it and whose docstring does too.
CREDENTIALS_WORD = "credentials"
CREDENTIAL_SAMPLE = (
    '"""Names credentials in its docstring, which the rule leaves alone."""\nTOKEN_FILE = "credentials/example.txt"\n'
)
CREDENTIAL_SAMPLE_LINES = [2]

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


def _guard() -> ModuleType:
    """X1, ``test/test_client_contract_layout.py``, loaded by path (``_load_by_path``) under the key
    ``test/test_fake_claude.py`` loads it under; it holds ``offline_guard``, ``_no_process_start`` and the fixture
    rules."""
    return _load_by_path(path=GUARD_PATH, name=GUARD_MODULE, description=GUARD_DESCRIPTION)


def _relative(*, path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _parsed(*, path: Path) -> ast.Module:
    return ast.parse(source=read_document(path=path), filename=str(path))


def _is_loaded_from(*, module: Optional[ModuleType], path: Path) -> bool:
    """``module`` is a module whose ``__file__`` resolves to ``path``."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    return location is not None and Path(str(location)).resolve() == path.resolve()


@dataclass(frozen=True)
class GuardedLoad:
    """The conftest as loaded under UB-1's guard, and the module each of D8's keys held right after the load."""

    conftest: ModuleType
    loads: dict[str, Optional[ModuleType]]


def _is_reloaded(*, key: str) -> bool:
    """``key`` is a ``sys.modules`` entry a guarded conftest load makes afresh."""
    return key in RELOADED_MODULES or key == INSTALLER_PACKAGE or key.startswith(INSTALLER_PACKAGE + MODULE_SEPARATOR)


def _reloaded_keys() -> list[str]:
    return [key for key in sys.modules if _is_reloaded(key=key)]


def _load_conftest_offline(*, patch: pytest.MonkeyPatch) -> GuardedLoad:
    """UB-1: the conftest, loaded by path inside X1's ``offline_guard()`` and ``_no_process_start()``, as X1's
    ``_load_conftest_offline`` loads its own suite's.

    Through ``patch`` (undone after the test), the conftest's key, ``fake_claude``, ``fleet_installed_clone``,
    ``forge_ephemeral`` and every ``framework_installer`` entry are first taken off ``sys.modules``, so the whole chain
    the conftest loads runs under the guard, and ``sys.path`` is a copy, so the root the conftest puts first is gone
    after the test. The entries the load made are taken off again before this returns.
    """
    guard = _guard()
    for key in _reloaded_keys():
        patch.delitem(dic=sys.modules, name=key)
    patch.setattr(target=sys, name=SYS_PATH, value=list(sys.path))
    try:
        with guard.offline_guard(), guard._no_process_start(during=CONFTEST_IMPORT):
            conftest = _load_by_path(path=CONFTEST, name=CONFTEST_MODULE, description=CONFTEST_DESCRIPTION)
        return GuardedLoad(conftest=conftest, loads={key: sys.modules.get(key) for key, _path in CONFTEST_LOADS})
    finally:
        for key in _reloaded_keys():
            sys.modules.pop(key, None)


def _clone_bindings(*, loaded: GuardedLoad) -> frozenset[str]:
    """The conftest's module-level names bound to the module it loaded under ``fleet_installed_clone``."""
    clone = loaded.loads.get(INSTALLED_CLONE_MODULE)
    if clone is None:
        return frozenset()
    return frozenset(name for name, value in vars(loaded.conftest).items() if value is clone)


@dataclass(frozen=True)
class CollectionRun:
    """One ``--collect-only -q`` run that exited 0 and reported no collection error: each test it lists (its module's
    path from the rootdir, its name and its parameter id) and its whole output."""

    items: list[tuple[str, str, Optional[str]]]
    output: str

    def tests(self) -> set[tuple[str, str]]:
        """The (module, test) pairs it lists, parameters left out."""
        return {(module, test) for module, test, _parameter in self.items}


def successful_collection(*, arguments: Sequence[str]) -> CollectionRun:
    """``collect_only`` with ``arguments``, after asserting it exited 0 and reported no collection error."""
    completed = collect_only(arguments=arguments)
    output = completed.stdout + completed.stderr
    succeeded = int(pytest.ExitCode.OK)
    assert completed.returncode == succeeded, (
        f"the collection with {list(arguments)} exited {completed.returncode}, not {succeeded}:\n{output}"
    )
    errors = collection_errors(output=output)
    assert not errors, f"the collection with {list(arguments)} reports {errors}:\n{output}"
    return CollectionRun(items=collected_items(output=completed.stdout), output=output)


def module_tests(*, tree: ast.Module) -> list[Any]:
    """The module-level ``test_`` functions of ``tree``."""
    return [node for node in tree.body if isinstance(node, FUNCTION_NODES) and node.name.startswith(TEST_PREFIX)]


def scenario_modules() -> list[Path]:
    """Every ``test/e2e/e2e_*.py``, the modules the suite's ``python_files`` takes."""
    return sorted(E2E_DIRECTORY.glob(pattern=SCENARIO_FILES))


def scenario_tests() -> set[tuple[str, str]]:
    """AC-4.2's AST set: each module-level ``test_`` function of every ``e2e_*.py``, with its module's path from
    ``test/e2e``, the rootdir the suite's configfile makes."""
    return {
        (path.relative_to(E2E_DIRECTORY).as_posix(), function.name)
        for path in scenario_modules()
        for function in module_tests(tree=_parsed(path=path))
    }


def e2e_python_files() -> list[Path]:
    """Every ``.py`` file under ``test/e2e/``."""
    return sorted(E2E_DIRECTORY.rglob(pattern=PYTHON_FILES))


def module_function(*, tree: ast.Module, name: str) -> Optional[Any]:
    """The one module-level function of ``tree`` named ``name``; ``None`` unless there is exactly one."""
    found = [node for node in tree.body if isinstance(node, FUNCTION_NODES) and node.name == name]
    return found[0] if len(found) == 1 else None


def refusal_keyword_problems(*, function: Any, layout: ModuleType) -> list[str]:
    """AC-3.1: the fixture takes ``worker_id``, and its one refusal passes exactly ``worker_id=worker_id`` and
    ``command=E2E_COMMAND`` by name (D8); a refusal that is missing or not a statement of its own is X1's rules' to
    report."""
    problems = []
    parameters = layout.parameter_names(function=function)
    if WORKER_ID not in parameters:
        problems.append(f"it takes no `{WORKER_ID}` parameter; its parameters are {parameters}")
    refusal = layout.the_refusal(function=function, nodes=layout.body_nodes(function=function))
    if refusal is None:
        return problems
    passed = {keyword.arg: ast.unparse(ast_obj=keyword.value) for keyword in refusal.keywords}
    if refusal.args or passed != EXPECTED_REFUSAL:
        positional = [ast.unparse(ast_obj=argument) for argument in refusal.args]
        problems.append(
            f"its `{layout.DISTRIBUTED_RUN_REFUSAL}` call passes {positional} by position and {passed} by name, not "
            f"exactly {EXPECTED_REFUSAL} by name"
        )
    return problems


def client_fixture_problems(*, function: Any, tree: ast.Module, guard: ModuleType, layout: ModuleType) -> list[str]:
    """AC-3.1: ``fake_client`` is a ``pytest.fixture`` with no ``scope`` (X1's rule) that takes ``installed_clone``."""
    bindings = layout.pytest_bindings(tree=tree)
    problems = []
    decorators = function.decorator_list
    if not any(guard._is_function_fixture(decorator=item, bindings=bindings, layout=layout) for item in decorators):
        problems.append("it is not decorated `pytest.fixture` with no `scope`")
    parameters = layout.parameter_names(function=function)
    if FIXTURE_NAME not in parameters:
        problems.append(f"it does not take `{FIXTURE_NAME}`; its parameters are {parameters}")
    return problems


def scenario_call_problems(*, layout: ModuleType) -> list[str]:
    """AC-3.1: no ``e2e_*.py`` calls ``provision`` or ``installed_clone``; a scenario takes its clone from the
    fixture."""
    problems = []
    for path in scenario_modules():
        nodes = list(ast.walk(node=_parsed(path=path)))
        for name in (layout.PROVISION, FIXTURE_NAME):
            calls = layout.calls_named(nodes=nodes, name=name)
            problems += [f"{_relative(path=path)}:{call.lineno}: calls `{name}`" for call in calls]
    return problems


def hook_lines_allowed(*, path: Path, tree: ast.Module) -> list[int]:
    """AC-4.4: the one line ``collection_hooks`` may report: the conftest's one module-level ``pytest_cmdline_main``."""
    hook = module_function(tree=tree, name=ONE_PROCESS_HOOK) if path == CONFTEST else None
    return [] if hook is None else [hook.lineno]


def running_problems(*, path: Path, layout: ModuleType) -> list[str]:
    """AC-4.4: ``path`` reaches nothing that skips, xfails or ends a test or the run (L's ``skipping_outcomes``), and
    defines no pytest hook and names no ``collect_ignore`` (L's ``collection_hooks``) but the conftest's one
    ``pytest_cmdline_main``."""
    tree = _parsed(path=path)
    name = _relative(path=path)
    outcomes = layout.skipping_outcomes(tree=tree)
    problems = [f"{name}:{line}: skips, xfails or ends a test or the run" for line in outcomes]
    allowed = hook_lines_allowed(path=path, tree=tree)
    hooks = [line for line in layout.collection_hooks(tree=tree) if line not in allowed]
    return problems + [f"{name}:{line}: defines a pytest hook or names `collect_ignore`" for line in hooks]


def own_returns(*, function: Any) -> list[int]:
    """The lines of the ``return`` statements of ``function`` itself; those of the functions, classes and lambdas it
    defines are left out."""
    found = []
    pending: list[ast.AST] = list(function.body)
    while pending:
        node = pending.pop()
        if isinstance(node, ast.Return):
            found.append(node.lineno)
        if not isinstance(node, NESTED_SCOPES):
            pending.extend(ast.iter_child_nodes(node=node))
    return sorted(found)


def return_problems() -> list[str]:
    """AC-4.4: no ``test_`` function of a scenario or of the verifier holds a ``return`` of its own, so none ends
    before its checks."""
    return [
        f"{_relative(path=path)}:{line}: `{function.name}` returns before its checks end"
        for path in [*scenario_modules(), VERIFIER_PATH]
        for function in module_tests(tree=_parsed(path=path))
        for line in own_returns(function=function)
    ]


def section_of(*, text: str, heading: str) -> Optional[list[str]]:
    """The lines under the line ``heading`` (compared stripped), up to the next heading of level one or two outside a
    fenced code block; ``None`` when no such line exists."""
    section: Optional[list[str]] = None
    fenced = False
    for line in text.splitlines():
        if not fenced and SECTION_HEADING.match(string=line):
            if section is not None:
                break
            section = [] if line.strip() == heading else None
            continue
        if line.strip().startswith(FENCE):
            fenced = not fenced
        if section is not None:
            section.append(line)
    return section


def code_blocks(*, lines: Sequence[str]) -> list[list[str]]:
    """The fenced code blocks of ``lines``, each the stripped lines between its fences."""
    blocks: list[list[str]] = []
    current: Optional[list[str]] = None
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(FENCE):
            if current is None:
                current = []
            else:
                blocks.append(current)
                current = None
        elif current is not None:
            current.append(stripped)
    return blocks


def is_default_test_name(*, name: str) -> bool:
    """``name``, case folded, matches a pattern of pytest's default ``python_files`` (X1's rule)."""
    folded = name.casefold()
    return any(fnmatch.fnmatchcase(name=folded, pat=pattern) for pattern in DEFAULT_TEST_FILES)


def credential_string_lines(*, tree: ast.Module, layout: ModuleType) -> list[int]:
    """UB-6: the lines of the string constants but docstrings that name ``credentials``, case folded (L's
    ``string_constants``, as ``test/test_fake_claude.py`` applies it to the fake)."""
    return sorted({line for line, text in layout.string_constants(tree=tree) if CREDENTIALS_WORD in text.casefold()})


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
    publications = [index for index, line in enumerate(iterable=lines) if VERDICT_PUBLICATION.match(string=line)]
    if len(publications) != 1:
        return [f"{len(publications)} lines of the verdict publish `verdict.txt` with `cat`, not one:\n{script}"]
    before = lines[: publications[0]]
    problems = []
    if not any(E2E_RECORD.match(string=line) for line in before):
        problems.append(f"no line of the verdict records the `{JOB_E2E}` job's result before `cat verdict.txt`")
    guards = [
        index for index, line in enumerate(iterable=before) if any(guard.match(string=line) for guard in E2E_GUARDS)
    ]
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
    """AC-7.4, AC-4.1, UB-1: the default configuration collects no test under ``test/e2e/``, with no collection error;
    the deployed-runner verifier ``verify_deployed_runner.py`` is there to be left out."""
    assert E2E_DIRECTORY.is_dir(), f"the end-to-end check's directory {E2E_SUITE} does not exist"
    assert VERIFIER_PATH.is_file(), f"the deployed-runner verifier {VERIFIER_NAME} does not exist"
    completed = collect_only(arguments=["-c", DEFAULT_CONFIGURATION, E2E_SUITE])
    output = completed.stdout + completed.stderr
    expected = int(pytest.ExitCode.NO_TESTS_COLLECTED)
    assert completed.returncode == expected, f"the collection exited {completed.returncode}, not {expected}:\n{output}"
    assert NO_TESTS_COLLECTED in output, f"the collection does not say `{NO_TESTS_COLLECTED}`:\n{output}"
    errors = collection_errors(output=output)
    assert not errors, f"the collection reports {errors}:\n{output}"


def test_the_e2e_group_collects_one_test_per_entry() -> None:
    """AC-4.2, AC-4.3, AC-4.5: with the e2e group's arguments, ``test/e2e/pytest.ini`` collects exactly the ``test_``
    functions of every ``test/e2e/e2e_*.py``, a non-empty set holding no test of ``verify_deployed_runner.py``; the
    verifier's documented command collects that module's one test once per entry of the accounts file, each id the
    entry's name. Both are set equalities, so a missing scenario and an extra test fail them."""
    for path, name in (
        (E2E_CONFIGURATION, E2E_CONFIGURATION_NAME),
        (CONFTEST, CONFTEST_NAME),
        (VERIFIER_PATH, VERIFIER_NAME),
        (ACCOUNTS_FILE, ACCOUNTS_FILE_NAME),
    ):
        assert path.is_file(), f"{name} does not exist"
    expected = scenario_tests()
    assert expected, f"no {E2E_SUITE}/{SCENARIO_FILES} defines a module-level `{TEST_PREFIX}` function"
    group = successful_collection(arguments=E2E_GROUP_ARGUMENTS)
    assert group.tests() == expected, (
        f"the e2e group collects {sorted(group.tests())}, not exactly the `{TEST_PREFIX}` functions of "
        f"{E2E_SUITE}/{SCENARIO_FILES} {sorted(expected)}:\n{group.output}"
    )
    verifier_tests = sorted(
        (module, name) for module, name in group.tests() if module == VERIFIER_MODULE or name == VERIFIER_TEST
    )
    assert not verifier_tests, f"the e2e group collects the verifier's {verifier_tests}:\n{group.output}"
    names = entry_names()
    verifier = successful_collection(arguments=VERIFIER_ARGUMENTS)
    assert sorted(verifier.tests()) == [(VERIFIER_MODULE, VERIFIER_TEST)], (
        f"`{VERIFIER_COMMAND}` collects {sorted(verifier.tests())}, not the one test `{VERIFIER_TEST}` of "
        f"{VERIFIER_MODULE}:\n{verifier.output}"
    )
    parameters = [parameter for _module, _test, parameter in verifier.items]
    assert sorted(parameters, key=str) == sorted(names), (
        f"`{VERIFIER_COMMAND}` collects the ids {parameters}, not one per entry of {ACCOUNTS_FILE_NAME} "
        f"{names}:\n{verifier.output}"
    )


def test_the_e2e_configuration_holds_only_its_python_files() -> None:
    """AC-7.4: ``test/e2e/pytest.ini`` is ``[pytest]`` with its one key ``python_files = e2e_*.py``."""
    assert E2E_CONFIGURATION.is_file(), f"{E2E_CONFIGURATION_NAME}, the end-to-end check's configfile, does not exist"
    problems = configuration_problems()
    assert not problems, "\n".join(problems)


def test_the_conftest_imports_with_no_network_credential_or_process(monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-1: with what it loads first taken off ``sys.modules``, the conftest loads by path inside X1's
    ``offline_guard`` and ``_no_process_start``, so with no connection, no credential open and no process start, and
    leaves ``installed_clone.py``, ``ephemeral.py`` and ``fake_claude.py`` loaded under their keys (D8)."""
    loaded = _load_conftest_offline(patch=monkeypatch)
    wrong = [
        f"`{key}` holds {loaded.loads.get(key)!r}, not {_relative(path=path)}"
        for key, path in CONFTEST_LOADS
        if not _is_loaded_from(module=loaded.loads.get(key), path=path)
    ]
    assert not wrong, f"{CONFTEST_NAME} did not load its modules by path as it was imported:\n" + "\n".join(wrong)


def test_an_e2e_run_is_one_process(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-4.2 (D8's stub check): the conftest, loaded under UB-1's guard, defines ``pytest_cmdline_main``, which
    carries ``tryfirst`` as pluggy parses ``pytest.hookimpl``, turns a stub config's ``numprocesses`` of 4 into 0 and
    returns ``None``, so pytest goes on in one process; ``E2E_COMMAND``, which a distributed run is refused with, is
    the one-process command."""
    conftest = _load_conftest_offline(patch=monkeypatch).conftest
    hook = getattr(conftest, ONE_PROCESS_HOOK, None)
    assert callable(hook), f"{CONFTEST_NAME} defines no `{ONE_PROCESS_HOOK}`"
    manager = pluggy.PluginManager(project_name=pytest.hookimpl.project_name)
    options = manager.parse_hookimpl_opts(plugin=conftest, name=ONE_PROCESS_HOOK)
    config = SimpleNamespace(option=SimpleNamespace(numprocesses=STUB_WORKERS))
    returned = hook(config=config)
    command = getattr(conftest, REFUSAL_COMMAND_NAME, None)
    problems = []
    if not (options and options.get(TRYFIRST)):
        problems.append(f"`{ONE_PROCESS_HOOK}` carries the hook options {options}, not `{TRYFIRST}=True`")
    if config.option.numprocesses != ONE_PROCESS:
        problems.append(
            f"`{ONE_PROCESS_HOOK}` leaves a stub config's `numprocesses` of {STUB_WORKERS} at "
            f"{config.option.numprocesses}, not {ONE_PROCESS}"
        )
    if returned is not None:
        problems.append(f"`{ONE_PROCESS_HOOK}` returns {returned!r}, not None, so pytest would not go on")
    if command != ONE_PROCESS_COMMAND:
        problems.append(f"`{REFUSAL_COMMAND_NAME}` is {command!r}, not the one-process command `{ONE_PROCESS_COMMAND}`")
    assert not problems, f"{CONFTEST_NAME} does not make an e2e run one process:\n" + "\n".join(problems)


def test_the_fixtures_give_each_scenario_its_own_clone_and_client(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.1, AC-3.2 (AST): the conftest's ``installed_clone`` meets X1's fixture rules (a ``pytest.fixture`` with no
    ``scope`` that calls ``refuse_distributed_run`` before its one ``with``, whose one item calls ``installed_clone`` on
    the module loaded under ``fleet_installed_clone``, and yields once inside it), takes ``worker_id`` and passes the
    refusal exactly ``worker_id=worker_id`` and ``command=E2E_COMMAND``; ``fake_client`` is a ``pytest.fixture`` with
    no ``scope`` that takes ``installed_clone``; no ``e2e_*.py`` calls ``provision`` or ``installed_clone``."""
    bindings = _clone_bindings(loaded=_load_conftest_offline(patch=monkeypatch))
    assert bindings, f"no module-level name of {CONFTEST_NAME} is bound to its `{INSTALLED_CLONE_MODULE}` module"
    tree = _parsed(path=CONFTEST)
    fixtures = {name: module_function(tree=tree, name=name) for name in (FIXTURE_NAME, CLIENT_FIXTURE_NAME)}
    missing = [name for name, function in fixtures.items() if function is None]
    assert not missing, f"{CONFTEST_NAME} does not define {missing} exactly once at module level"
    layout = _layout()
    guard = _guard()
    clone = fixtures[FIXTURE_NAME]
    clone_problems = guard._fixture_problems(function=clone, tree=tree, bindings=bindings, layout=layout)
    clone_problems += refusal_keyword_problems(function=clone, layout=layout)
    client = fixtures[CLIENT_FIXTURE_NAME]
    client_problems = client_fixture_problems(function=client, tree=tree, guard=guard, layout=layout)
    problems = [f"`{FIXTURE_NAME}`: {problem}" for problem in clone_problems]
    problems += [f"`{CLIENT_FIXTURE_NAME}`: {problem}" for problem in client_problems]
    problems += scenario_call_problems(layout=layout)
    assert not problems, f"{CONFTEST_NAME} does not give each scenario its own clone:\n" + "\n".join(problems)


def test_nothing_keeps_an_e2e_test_from_running() -> None:
    """AC-4.4 (AST): no ``.py`` under ``test/e2e/`` skips, xfails or ends a test or the run, or defines a pytest hook or
    names ``collect_ignore``, but the conftest's one ``pytest_cmdline_main``; no ``test_`` function of a scenario or of
    the verifier holds a ``return`` of its own; the ini is pinned. The scanned files include the conftest, the fake and
    the verifier."""
    modules = e2e_python_files()
    missing = [_relative(path=path) for path in (CONFTEST, FAKE_PATH, VERIFIER_PATH) if path not in modules]
    assert not missing, f"the scanned tree lacks {missing}; it holds {[_relative(path=path) for path in modules]}"
    layout = _layout()
    problems = [problem for path in modules for problem in running_problems(path=path, layout=layout)]
    problems += return_problems()
    problems += configuration_problems()
    assert not problems, "something keeps an e2e test from running:\n" + "\n".join(problems)


def test_the_runner_guide_names_the_verifier_command() -> None:
    """AC-4.3: a fenced code block of ``docs/aws-runner.md`` "Verify" holds the verifier's one documented command,
    ``python scripts/run_tests.py test/e2e/verify_deployed_runner.py -o addopts=``, as a line of its own."""
    assert RUNNER_GUIDE.is_file(), f"{RUNNER_GUIDE_NAME} does not exist"
    section = section_of(text=read_document(path=RUNNER_GUIDE), heading=VERIFY_HEADING)
    assert section is not None, f"{RUNNER_GUIDE_NAME} has no line `{VERIFY_HEADING}`"
    blocks = code_blocks(lines=section)
    assert any(VERIFIER_COMMAND in block for block in blocks), (
        f'no fenced code block of {RUNNER_GUIDE_NAME} "Verify" holds the line `{VERIFIER_COMMAND}`; its blocks are '
        f"{blocks}"
    )


def test_no_path_under_the_e2e_suite_is_named_for_the_default_collection() -> None:
    """AC-4.1: no path under ``test/e2e/`` is named, case folded, ``test_*.py`` or ``*_test.py``, the names the default
    collection's ``python_files`` takes; the scanned paths include the conftest, the ini and the fake."""
    paths = sorted(E2E_DIRECTORY.rglob(pattern=EVERY_PATH))
    missing = [_relative(path=path) for path in (CONFTEST, E2E_CONFIGURATION, FAKE_PATH) if path not in paths]
    assert not missing, f"the scanned tree lacks {missing}; it holds {[_relative(path=path) for path in paths]}"
    named = [_relative(path=path) for path in paths if is_default_test_name(name=path.name)]
    assert not named, f"the default collection's `{PYTHON_FILES_KEY}` would take {named}"


def test_no_e2e_module_names_credentials_in_a_string() -> None:
    """UB-6 (AST): no ``.py`` under ``test/e2e/`` holds a string constant but a docstring naming ``credentials`` (L's
    ``string_constants``); the rule first finds the one in its sample, and the scanned files include the conftest and
    the fake."""
    layout = _layout()
    sample = credential_string_lines(tree=ast.parse(source=CREDENTIAL_SAMPLE), layout=layout)
    assert sample == CREDENTIAL_SAMPLE_LINES, (
        f"the rule finds lines {sample} of its sample, not {CREDENTIAL_SAMPLE_LINES}"
    )
    modules = e2e_python_files()
    missing = [_relative(path=path) for path in (CONFTEST, FAKE_PATH) if path not in modules]
    assert not missing, f"the scanned tree lacks {missing}; it holds {[_relative(path=path) for path in modules]}"
    problems = [
        f"{_relative(path=path)}:{line}: a string names `{CREDENTIALS_WORD}`"
        for path in modules
        for line in credential_string_lines(tree=_parsed(path=path), layout=layout)
    ]
    assert not problems, "a module of the e2e suite names a credential file:\n" + "\n".join(problems)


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
