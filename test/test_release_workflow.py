"""The release workflow ``.github/workflows/release.yml`` and what stays as it is beside it, read from the repository
(issue #173, design.md D8, D9, § Testing Strategy "``test/test_release_workflow.py``"; AC-1.1, UB-5, UB-6).

A ``v``-tag push or a dispatch naming a tag runs the one ``publish`` job, holding exactly ``contents: write`` and
``actions: read`` (AC-1.1). These tests read the workflow with no network and no credential, through L,
``test/test_forge_suite_layout.py``, loaded by path from inside each test body (``_layout``) and registered in
``sys.modules`` under its own key before it runs, as ``test/test_framework_install_ci_job.py`` does, so this file
collects whatever L holds. L's ``WorkflowReader`` reads ``release.yml``: its triggers, its top-level permissions and
the jobs' lack of their own, its concurrency, and its one job's checkout, Python setup and D8's ``run`` command with
its one ``env`` entry; no expression names ``secrets``. L's ``read_workflow`` reads ``ci.yml``, whose permissions and
concurrency stay as they are (UB-5). ``config/toolchain.json`` installs neither the workflow nor
``scripts/framework_release.py`` (UB-6), and L's ``ForgeModule`` and ``own_repository_problems`` find that
``test/forge/forge_framework_release.py`` keeps to a repository of its own.

Run: ``python scripts/run_tests.py test/test_release_workflow.py``.
"""

from __future__ import annotations

import ast
import importlib.util
import json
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
SOURCE_ENCODING = "utf-8"

RELEASE_WORKFLOW_NAME = ".github/workflows/release.yml"
RELEASE_WORKFLOW = ROOT / RELEASE_WORKFLOW_NAME
RELEASE_TOOL_NAME = "scripts/framework_release.py"
MANIFEST_NAME = "config/toolchain.json"
MANIFEST = ROOT / MANIFEST_NAME
FIELD_FILES = "files"
RELEASE_FORGE_TEST_NAME = "test/forge/forge_framework_release.py"
RELEASE_FORGE_TEST = ROOT / RELEASE_FORGE_TEST_NAME

# The workflow's keys that L does not name (docs.github.com "Workflow syntax for GitHub Actions").
KEY_PERMISSIONS = "permissions"
KEY_CONCURRENCY = "concurrency"
KEY_GROUP = "group"
KEY_CANCEL_IN_PROGRESS = "cancel-in-progress"
KEY_TAGS = "tags"
KEY_INPUTS = "inputs"
KEY_DESCRIPTION = "description"
KEY_REQUIRED = "required"
KEY_TYPE = "type"
KEY_REF = "ref"
KEY_FETCH_DEPTH = "fetch-depth"
KEY_PYTHON_VERSION = "python-version"
TRIGGER_PULL_REQUEST_TARGET = "pull_request_target"

# D9: the triggers, the permissions, the concurrency and the one job, as written there.
RELEASE_TAG_PATTERN = "v**"
TAG_INPUT = "tag"
YAML_TRUE = "true"
INPUT_TYPE_STRING = "string"
EXPECTED_PUSH = {KEY_TAGS: [RELEASE_TAG_PATTERN]}
EXPECTED_TAG_INPUT = {KEY_REQUIRED: YAML_TRUE, KEY_TYPE: INPUT_TYPE_STRING}
PERMISSION_CONTENTS = "contents"
PERMISSION_ACTIONS = "actions"
ACCESS_READ = "read"
ACCESS_WRITE = "write"
EXPECTED_PERMISSIONS = {PERMISSION_CONTENTS: ACCESS_WRITE, PERMISSION_ACTIONS: ACCESS_READ}
TAG_EXPRESSION = "${{ inputs.tag || github.ref_name }}"
EXPECTED_CONCURRENCY = {KEY_GROUP: "release-" + TAG_EXPRESSION, KEY_CANCEL_IN_PROGRESS: "false"}
JOB_PUBLISH = "publish"
CHECKOUT_STEP = "actions/checkout@v4"
EXPECTED_CHECKOUT_INPUTS = {KEY_REF: "${{ github.event.repository.default_branch }}", KEY_FETCH_DEPTH: "0"}
SETUP_PYTHON_STEP = "actions/setup-python@v5"
EXPECTED_SETUP_INPUTS = {KEY_PYTHON_VERSION: "3.10"}
# D8: the job's token on standard input, the tag through the step's one `env` entry.
PUBLISH_COMMAND = (
    r"printf '%s\n' '${{ github.token }}' | python scripts/framework_release.py publish"
    r' --tag="$RELEASE_TAG" --token-stdin'
)
RELEASE_TAG_VARIABLE = "RELEASE_TAG"
EXPECTED_PUBLISH_ENV = {RELEASE_TAG_VARIABLE: TAG_EXPRESSION}
# Both expression spellings of a secret: the property (`secrets.NAME`) and the index (`secrets['NAME']`).
SECRET_REFERENCE = re.compile(pattern=r"\bsecrets\s*[.\[]")

# UB-5: ci.yml's permissions and concurrency, as they are today.
CI_PERMISSIONS = {PERMISSION_CONTENTS: ACCESS_READ}
CI_CONCURRENCY = {
    KEY_GROUP: "ci-${{ github.ref }}",
    KEY_CANCEL_IN_PROGRESS: "${{ github.event_name == 'pull_request' }}",
}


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


def release_workflow_text() -> str:
    """The text of ``release.yml``; a missing file fails the calling test on this assertion."""
    assert RELEASE_WORKFLOW.is_file(), f"the release workflow {RELEASE_WORKFLOW_NAME} does not exist"
    return RELEASE_WORKFLOW.read_text(encoding=SOURCE_ENCODING)


def read_release_workflow(*, layout: ModuleType) -> dict[str, Any]:
    """``release.yml``, read by L's ``WorkflowReader``."""
    workflow = layout.WorkflowReader(text=release_workflow_text(), name=RELEASE_WORKFLOW_NAME).read()
    assert isinstance(workflow, dict), f"{RELEASE_WORKFLOW_NAME} is not a mapping: {workflow}"
    return workflow


def jobs_of(*, workflow: dict[str, Any], layout: ModuleType) -> dict[str, Any]:
    jobs = workflow.get(layout.KEY_JOBS)
    assert isinstance(jobs, dict), f"{RELEASE_WORKFLOW_NAME} has no `{layout.KEY_JOBS}:` mapping: {jobs}"
    return jobs


def test_a_v_tag_push_or_a_dispatch_starts_the_release() -> None:
    """AC-1.1: ``on:`` is exactly a ``v**`` tag push and a dispatch with one required string input ``tag`` (its
    free-text ``description`` aside); no ``pull_request`` or ``pull_request_target`` trigger, so the write token never
    meets a fork's code."""
    layout = _layout()
    triggers = read_release_workflow(layout=layout).get(layout.KEY_ON)
    assert isinstance(triggers, dict), f"{RELEASE_WORKFLOW_NAME} has no `{layout.KEY_ON}:` mapping: {triggers}"
    forbidden = [name for name in (layout.TRIGGER_PULL_REQUEST, TRIGGER_PULL_REQUEST_TARGET) if name in triggers]
    assert not forbidden, f"{RELEASE_WORKFLOW_NAME} runs on {forbidden}"
    expected_names = [layout.TRIGGER_PUSH, layout.TRIGGER_WORKFLOW_DISPATCH]
    assert sorted(triggers) == sorted(expected_names), f"`{layout.KEY_ON}:` is {triggers}, not exactly {expected_names}"
    push = triggers[layout.TRIGGER_PUSH]
    assert push == EXPECTED_PUSH, f"`{layout.TRIGGER_PUSH}:` is {push}, expected exactly {EXPECTED_PUSH}"
    dispatch = triggers[layout.TRIGGER_WORKFLOW_DISPATCH]
    inputs = dispatch.get(KEY_INPUTS) if isinstance(dispatch, dict) else None
    assert isinstance(dispatch, dict) and list(dispatch) == [KEY_INPUTS] and isinstance(inputs, dict), (
        f"`{layout.TRIGGER_WORKFLOW_DISPATCH}:` is {dispatch}, not exactly an `{KEY_INPUTS}:` mapping"
    )
    assert list(inputs) == [TAG_INPUT], f"the dispatch's inputs are {sorted(inputs)}, not exactly [{TAG_INPUT}]"
    tag_input = inputs[TAG_INPUT]
    assert isinstance(tag_input, dict), f"the dispatch input `{TAG_INPUT}` is {tag_input}, not a mapping"
    structure = {key: value for key, value in tag_input.items() if key != KEY_DESCRIPTION}
    assert structure == EXPECTED_TAG_INPUT, (
        f"the dispatch input `{TAG_INPUT}` is {tag_input}, expected exactly {EXPECTED_TAG_INPUT} beside its "
        f"`{KEY_DESCRIPTION}`"
    )


def test_the_release_holds_only_its_two_permissions() -> None:
    """AC-1.1: top-level ``permissions:`` exactly ``contents: write`` and ``actions: read``; no job widens them."""
    layout = _layout()
    workflow = read_release_workflow(layout=layout)
    permissions = workflow.get(KEY_PERMISSIONS)
    assert permissions == EXPECTED_PERMISSIONS, (
        f"`{KEY_PERMISSIONS}:` of {RELEASE_WORKFLOW_NAME} is {permissions}, expected exactly {EXPECTED_PERMISSIONS}"
    )
    jobs = jobs_of(workflow=workflow, layout=layout)
    own = {
        name: job.get(KEY_PERMISSIONS) for name, job in jobs.items() if isinstance(job, dict) and KEY_PERMISSIONS in job
    }
    assert not own, f"jobs of {RELEASE_WORKFLOW_NAME} set `{KEY_PERMISSIONS}:` of their own: {own}"


def test_the_runs_of_one_tag_queue_and_never_cancel() -> None:
    """D9: one concurrency group per tag, ``cancel-in-progress: false``."""
    layout = _layout()
    concurrency = read_release_workflow(layout=layout).get(KEY_CONCURRENCY)
    assert concurrency == EXPECTED_CONCURRENCY, (
        f"`{KEY_CONCURRENCY}:` of {RELEASE_WORKFLOW_NAME} is {concurrency}, expected exactly {EXPECTED_CONCURRENCY}"
    )


def test_the_one_job_checks_out_the_trunk_sets_up_python_and_publishes() -> None:
    """AC-1.1, D8, D9: the one job ``publish`` checks out the default branch with full history, sets up Python 3.10
    and runs D8's command, whose only ``env`` entry hands it the tag."""
    layout = _layout()
    jobs = jobs_of(workflow=read_release_workflow(layout=layout), layout=layout)
    assert list(jobs) == [JOB_PUBLISH], f"the jobs of {RELEASE_WORKFLOW_NAME} are {sorted(jobs)}, not [{JOB_PUBLISH}]"
    steps = layout.steps_of(job=jobs[JOB_PUBLISH], name=JOB_PUBLISH)
    assert len(steps) == 3, f"the job `{JOB_PUBLISH}` has {len(steps)} steps, not the checkout, Python and publish"
    checkout, setup, publish = steps
    assert checkout.get(layout.KEY_USES) == CHECKOUT_STEP, f"the first step is {checkout}, not `{CHECKOUT_STEP}`"
    assert checkout.get(layout.KEY_WITH) == EXPECTED_CHECKOUT_INPUTS, (
        f"the checkout's `{layout.KEY_WITH}:` is {checkout.get(layout.KEY_WITH)}, expected {EXPECTED_CHECKOUT_INPUTS}"
    )
    assert setup.get(layout.KEY_USES) == SETUP_PYTHON_STEP, f"the second step is {setup}, not `{SETUP_PYTHON_STEP}`"
    assert setup.get(layout.KEY_WITH) == EXPECTED_SETUP_INPUTS, (
        f"the Python setup's `{layout.KEY_WITH}:` is {setup.get(layout.KEY_WITH)}, expected {EXPECTED_SETUP_INPUTS}"
    )
    assert layout.KEY_USES not in publish, f"the publish step uses an action: {publish}"
    commands = layout.run_commands(steps=steps)
    assert commands == [PUBLISH_COMMAND], f"the commands of `{JOB_PUBLISH}` are {commands}, not [{PUBLISH_COMMAND}]"
    assert layout.run_of(step=publish) == PUBLISH_COMMAND, f"the last step is {publish}, not `run: {PUBLISH_COMMAND}`"
    assert publish.get(layout.KEY_ENV) == EXPECTED_PUBLISH_ENV, (
        f"the publish step's `{layout.KEY_ENV}:` is {publish.get(layout.KEY_ENV)}, expected exactly "
        f"{EXPECTED_PUBLISH_ENV}"
    )


def test_the_release_names_no_secret() -> None:
    """D8, D9: the workflow uses the job's own token; nothing in it reads a repository secret."""
    references = [line for line in release_workflow_text().splitlines() if SECRET_REFERENCE.search(line)]
    assert not references, f"{RELEASE_WORKFLOW_NAME} names a secret: {references}"


def test_the_manifest_installs_neither_new_file() -> None:
    """UB-6, D4, D9: ``release.yml`` and ``scripts/framework_release.py`` are this repository's own files, so the
    manifest's ``files`` names neither."""
    manifest = json.loads(s=MANIFEST.read_text(encoding=SOURCE_ENCODING))
    files = manifest.get(FIELD_FILES)
    assert isinstance(files, dict), f"{MANIFEST_NAME} has no `{FIELD_FILES}` mapping"
    installed = [name for name in (RELEASE_WORKFLOW_NAME, RELEASE_TOOL_NAME) if name in files]
    assert not installed, f"{MANIFEST_NAME} `{FIELD_FILES}` installs {installed}"


def test_the_release_forge_test_owns_its_repository() -> None:
    """D12: the release tool's forge test creates a repository of its own with ``provision`` and takes no session
    fixture ``ephemeral_repository``."""
    layout = _layout()
    assert RELEASE_FORGE_TEST.is_file(), f"{RELEASE_FORGE_TEST_NAME}, the release tool's forge test, does not exist"
    source = RELEASE_FORGE_TEST.read_text(encoding=SOURCE_ENCODING)
    module = layout.ForgeModule(
        name=RELEASE_FORGE_TEST_NAME,
        tree=ast.parse(source=source, filename=str(RELEASE_FORGE_TEST)),
        is_support=False,
    )
    problems = layout.own_repository_problems(module=module)
    assert not problems, "the release tool's forge test does not keep to a repository of its own:\n" + "\n".join(
        problems
    )


def test_ci_keeps_its_permissions_and_concurrency() -> None:
    """UB-5: ``ci.yml``, read by the same reader, keeps ``permissions`` and ``concurrency`` as they are."""
    layout = _layout()
    workflow = layout.read_workflow()
    permissions = workflow.get(KEY_PERMISSIONS)
    assert permissions == CI_PERMISSIONS, (
        f"`{KEY_PERMISSIONS}:` of {layout.WORKFLOW_NAME} is {permissions}, expected exactly {CI_PERMISSIONS}"
    )
    concurrency = workflow.get(KEY_CONCURRENCY)
    assert concurrency == CI_CONCURRENCY, (
        f"`{KEY_CONCURRENCY}:` of {layout.WORKFLOW_NAME} is {concurrency}, expected exactly {CI_CONCURRENCY}"
    )
