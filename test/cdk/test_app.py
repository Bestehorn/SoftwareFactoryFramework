"""The CDK app (issue #99, design.md D3; requirements AC-2.1 to AC-2.4) and the root ``cdk.json`` (D1; AC-8.2).

``cdk/app.py`` ``build_app`` is given account entries written here, and ``read_token_versions`` an ``App`` whose
context this module sets; the session fixture ``synthesized_apps`` (``test/cdk/conftest.py``) supplies the one-entry
and the two-entry app built from accounts files. Proven: an entry's runner stack is added exactly when its version id
is given, its token stack always, and a version id set in the app's context reaches the entry's runner stack (AC-2.1);
both stacks of every entry carry the entry's account and region and the tag ``sff:component`` = ``codebuild-runner``
(AC-2.2); a version context key set to anything but a non-empty string is refused naming the key, and a non-empty
string is returned (AC-2.3); appending a second entry adds exactly that entry's two stacks and leaves the first entry's
templates as they were (AC-2.4); ``cdk.json`` parses to exactly its three keys and values (AC-8.2); ``main``, called
in-process and run as ``python -m cdk.app`` runs it (``runpy``, ``run_name="__main__"``), synthesizes into the CLI's
output directory every entry's token stack and the runner stacks of exactly the entries whose version ids the context
holds: the first entry's, the second's alone, or both (AC-2.1, AC-8.2). There ``App`` is replaced by a callable
returning a new real ``App`` per call, with that context and a ``tmp_path`` output directory, and ``load_accounts`` by
one returning ``DEV`` and ``STAGING``.

Oracles (Testing Strategy "Oracles"): the stack ids, context keys, tag, account ids, regions and ``cdk.json``'s values
are written here as the criteria spell them; nothing comes from ``cdk/settings.py``. The fixture's two entries are
written here too, and each test that reads the fixture first asserts that its apps were built from them. Every test
asserts that what it reads exists: the fixture's ``stack`` and ``template`` helpers fail on a stack the app lacks, and
``cdk.json`` is asserted to be a file before it is parsed. Tags are aspects, applied when the app synthesizes, so the
tag test synthesizes the app (``App.synth`` returns the assembly the fixture's templates already made) before it reads
a stack's tags.

Run: ``python scripts/run_tests.py test/cdk/test_app.py``.
"""

from __future__ import annotations

import json
import runpy
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import aws_cdk
import pytest
from aws_cdk import App, Stack
from aws_cdk.assertions import Template
from aws_cdk.cx_api import CloudAssembly, CloudFormationStackArtifact

from cdk import accounts as cdk_accounts
from cdk import app as cdk_app
from cdk.accounts import AccountEntry
from cdk.app import build_app, read_token_versions
from cdk.errors import AppContextError

ROOT = Path(__file__).resolve().parents[2]
TEXT_ENCODING = "utf-8"

# The fixture's entries (``test/cdk/conftest.py`` ``FIXTURE_ENTRIES``), and the entries this module builds apps from.
DEV = AccountEntry(name="dev", account_id="111111111111", profile="sff-dev", region="eu-central-1")
STAGING = AccountEntry(name="staging", account_id="222222222222", profile="sff-staging", region="us-west-2")

# The glossary's stack ids and version context keys of the two entries.
DEV_TOKEN_STACK = "SffRunnerToken-dev"
DEV_RUNNER_STACK = "SffRunner-dev"
STAGING_TOKEN_STACK = "SffRunnerToken-staging"
STAGING_RUNNER_STACK = "SffRunner-staging"
DEV_CONTEXT_KEY = "sff:github-token-version-id:dev"
STAGING_CONTEXT_KEY = "sff:github-token-version-id:staging"

# AC-2.2: the tag on both stacks, and each stack's account and region.
TAG_KEY = "sff:component"
TAG_VALUE = "codebuild-runner"
EXPECTED_ENVIRONMENTS = {
    DEV_TOKEN_STACK: ("111111111111", "eu-central-1"),
    DEV_RUNNER_STACK: ("111111111111", "eu-central-1"),
    STAGING_TOKEN_STACK: ("222222222222", "us-west-2"),
    STAGING_RUNNER_STACK: ("222222222222", "us-west-2"),
}

#: UUID-shaped version ids (Testing Strategy "Fakes"), other than the fixture's.
DEV_VERSION_ID = "5e1f0c2a-7b3d-4c8e-9a6f-2d4b6e8f0a1c"
STAGING_VERSION_ID = "c4d3b2a1-9f8e-4d7c-8b6a-5f4e3d2c1b0a"

#: The accounts file's object of entries (glossary "Accounts file").
ACCOUNTS_KEY = "accounts"

# AC-8.2: the root ``cdk.json`` and the one document it holds.
CDK_JSON = ROOT / "cdk.json"
APP_KEY = "app"
OUTPUT_KEY = "output"
VERSION_REPORTING_KEY = "versionReporting"
EXPECTED_CDK_JSON = {APP_KEY: "python -m cdk.app", OUTPUT_KEY: "tmp/cdk.out", VERSION_REPORTING_KEY: False}

# AC-2.1 and AC-8.2 through ``main``: the module ``cdk.json``'s app runs, the names ``main`` reads that the tests
# replace, the cloud assembly's manifest, and the output directory under ``tmp_path``.
APP_MODULE = "cdk.app"
MAIN_RUN_NAME = "__main__"
APP_ATTRIBUTE = "App"
LOAD_ACCOUNTS_ATTRIBUTE = "load_accounts"
MANIFEST_FILE = "manifest.json"
OUTPUT_DIRECTORY = "cdk.out"
#: The contexts the CLI's ``-c`` sets for ``main``, the stacks the assembly then holds, and the version id each runner
#: stack's template holds. A version id on the second entry alone proves that ``main`` reads every entry's key.
MAIN_CASES = [
    pytest.param(
        {DEV_CONTEXT_KEY: DEV_VERSION_ID},
        {DEV_TOKEN_STACK, DEV_RUNNER_STACK, STAGING_TOKEN_STACK},
        {DEV_RUNNER_STACK: DEV_VERSION_ID},
        id="first-entry-version-id",
    ),
    pytest.param(
        {STAGING_CONTEXT_KEY: STAGING_VERSION_ID},
        {DEV_TOKEN_STACK, STAGING_TOKEN_STACK, STAGING_RUNNER_STACK},
        {STAGING_RUNNER_STACK: STAGING_VERSION_ID},
        id="second-entry-version-id",
    ),
    pytest.param(
        {DEV_CONTEXT_KEY: DEV_VERSION_ID, STAGING_CONTEXT_KEY: STAGING_VERSION_ID},
        {DEV_TOKEN_STACK, DEV_RUNNER_STACK, STAGING_TOKEN_STACK, STAGING_RUNNER_STACK},
        {DEV_RUNNER_STACK: DEV_VERSION_ID, STAGING_RUNNER_STACK: STAGING_VERSION_ID},
        id="both-version-ids",
    ),
]
MAIN_CASE_ARGUMENTS = ("context", "expected_stacks", "runner_version_ids")

# AC-2.1: the version ids ``build_app`` is given for the two entries, and the stacks the app then holds.
STACKS_PER_VERSION_IDS = [
    pytest.param(
        {DEV.name: DEV_VERSION_ID, STAGING.name: STAGING_VERSION_ID},
        {DEV_TOKEN_STACK, DEV_RUNNER_STACK, STAGING_TOKEN_STACK, STAGING_RUNNER_STACK},
        id="both-version-ids",
    ),
    pytest.param(
        {STAGING.name: STAGING_VERSION_ID},
        {DEV_TOKEN_STACK, STAGING_TOKEN_STACK, STAGING_RUNNER_STACK},
        id="second-version-id-only",
    ),
    pytest.param({}, {DEV_TOKEN_STACK, STAGING_TOKEN_STACK}, id="no-version-id"),
]

# AC-2.3: context values that are not a non-empty string (Correctness Properties: ``""`` and a number).
REFUSED_CONTEXT_VALUES = [
    pytest.param("", id="empty-string"),
    pytest.param(7, id="number"),
    pytest.param(True, id="boolean"),
]


def stacks_of(*, app: App) -> dict[str, Stack]:
    """The stacks ``app`` holds by construct id, read as the fixture reads them."""
    return {child.node.id: child for child in app.node.children if isinstance(child, Stack)}


def read_json(*, path: Path) -> Any:
    """The JSON document of ``path``, asserting that the file exists."""
    assert path.is_file(), f"{path} does not exist"
    return json.loads(s=path.read_text(encoding=TEXT_ENCODING))


def assert_built_from_the_fixture_entries(*, apps: Any) -> None:
    """The fixture's apps were built from ``DEV`` alone and from ``DEV`` then ``STAGING``, each with a version id."""
    assert apps.one_entry.accounts == (DEV,), f"the one-entry app holds {apps.one_entry.accounts}, not {(DEV,)}"
    assert apps.two_entry.accounts == (DEV, STAGING), (
        f"the two-entry app holds {apps.two_entry.accounts}, not {(DEV, STAGING)}"
    )
    assert set(apps.one_entry.token_versions) == {DEV.name}, f"{apps.one_entry.token_versions} lacks {DEV.name!r}"
    assert set(apps.two_entry.token_versions) == {DEV.name, STAGING.name}, (
        f"{apps.two_entry.token_versions} lacks {DEV.name!r} or {STAGING.name!r}"
    )


def cli_app_factory(*, context: Mapping[str, str], outdir: Path) -> Callable[[], App]:
    """A stand-in for ``App`` in ``cdk/app.py``: each call returns a new real ``App`` holding ``context`` and writing
    its assembly into ``outdir``, as the CLI's ``-c`` and ``output`` give it."""

    def cli_app() -> App:
        return App(context=dict(context), outdir=str(outdir))

    return cli_app


def fixture_accounts() -> tuple[AccountEntry, ...]:
    """A stand-in for ``load_accounts`` in ``cdk/app.py``: the fixture's entries, ``DEV`` then ``STAGING``."""
    return (DEV, STAGING)


def synthesized_stacks(*, outdir: Path) -> dict[str, CloudFormationStackArtifact]:
    """The stack artifacts of the cloud assembly in ``outdir`` by stack name, asserting that an assembly was written."""
    manifest = outdir / MANIFEST_FILE
    assert manifest.is_file(), f"no cloud assembly was synthesized into {outdir}: {manifest} does not exist"
    return {stack.stack_name: stack for stack in CloudAssembly(directory=str(outdir)).stacks}


def assert_main_synthesized_the_context_s_stacks(
    *, outdir: Path, expected_stacks: set[str], runner_version_ids: Mapping[str, str]
) -> None:
    """The assembly in ``outdir`` holds exactly ``expected_stacks``, and each runner stack's template holds its
    entry's version id from the context and no other entry's."""
    stacks = synthesized_stacks(outdir=outdir)
    assert set(stacks) == expected_stacks, (
        f"main synthesized the stacks {sorted(stacks)}, not {sorted(expected_stacks)}"
    )
    for runner_stack, version_id in runner_version_ids.items():
        template_text = json.dumps(obj=stacks[runner_stack].template)
        assert version_id in template_text, f"the version id {version_id} is not in {runner_stack}'s template"
        others = [other for other in runner_version_ids.values() if other != version_id and other in template_text]
        assert not others, f"{runner_stack}'s template holds another entry's version id: {others}"


def assert_second_entry_appended(*, apps: Any) -> None:
    """AC-2.4's premise: the two-entry file is the one-entry file with ``staging`` appended and nothing else changed,
    and both apps were given the same version id for ``dev``."""
    assert_built_from_the_fixture_entries(apps=apps)
    one_entry = read_json(path=apps.one_entry.accounts_file)
    two_entry = read_json(path=apps.two_entry.accounts_file)
    assert list(two_entry[ACCOUNTS_KEY]) == [DEV.name, STAGING.name], (
        f"the two-entry file's entries are {list(two_entry[ACCOUNTS_KEY])}, not {[DEV.name, STAGING.name]}"
    )
    without_appended = {**two_entry, ACCOUNTS_KEY: {DEV.name: two_entry[ACCOUNTS_KEY][DEV.name]}}
    assert without_appended == one_entry, "the two-entry file is not the one-entry file with one entry appended"
    assert apps.one_entry.token_versions[DEV.name] == apps.two_entry.token_versions[DEV.name], (
        f"the two apps were given different version ids for {DEV.name!r}"
    )


# AC-2.1


@pytest.mark.parametrize(argnames=("token_versions", "expected"), argvalues=STACKS_PER_VERSION_IDS)
def test_an_entry_s_runner_stack_is_added_exactly_when_its_version_id_is_given(
    token_versions: Mapping[str, str], expected: set[str]
) -> None:
    """Every entry's token stack, and the runner stack of each entry ``token_versions`` holds and of no other."""
    app = build_app(accounts=(DEV, STAGING), token_versions=token_versions)
    assert set(stacks_of(app=app)) == expected


def test_a_version_id_in_the_app_context_reaches_the_entry_s_runner_stack(tmp_path: Path) -> None:
    """``App(context=...)`` through ``read_token_versions`` into ``build_app``: the one entry whose key is set gets its
    runner stack, on the app given, and that stack's template holds the version id."""
    app = App(context={DEV_CONTEXT_KEY: DEV_VERSION_ID}, outdir=str(tmp_path))
    token_versions = read_token_versions(app=app, accounts=(DEV, STAGING))
    assert token_versions == {DEV.name: DEV_VERSION_ID}
    built = build_app(accounts=(DEV, STAGING), token_versions=token_versions, app=app)
    assert built is app, "build_app did not build on the app it was given"
    stacks = stacks_of(app=app)
    assert set(stacks) == {DEV_TOKEN_STACK, DEV_RUNNER_STACK, STAGING_TOKEN_STACK}
    template_text = json.dumps(obj=Template.from_stack(stack=stacks[DEV_RUNNER_STACK]).to_json())
    assert DEV_VERSION_ID in template_text, f"the version id {DEV_VERSION_ID} is not in {DEV_RUNNER_STACK}'s template"


# AC-2.2


def test_both_stacks_of_every_entry_have_its_account_and_region(synthesized_apps: Any) -> None:
    assert_built_from_the_fixture_entries(apps=synthesized_apps)
    two_entry = synthesized_apps.two_entry
    stacks = {stack_id: two_entry.stack(stack_id=stack_id) for stack_id in EXPECTED_ENVIRONMENTS}
    found = {stack_id: (stack.account, stack.region) for stack_id, stack in stacks.items()}
    assert found == EXPECTED_ENVIRONMENTS


def test_both_stacks_of_every_entry_carry_the_component_tag(synthesized_apps: Any) -> None:
    assert_built_from_the_fixture_entries(apps=synthesized_apps)
    two_entry = synthesized_apps.two_entry
    stacks = {stack_id: two_entry.stack(stack_id=stack_id) for stack_id in EXPECTED_ENVIRONMENTS}
    two_entry.app.synth()
    found = {stack_id: stack.tags.tag_values().get(TAG_KEY) for stack_id, stack in stacks.items()}
    assert found == {stack_id: TAG_VALUE for stack_id in EXPECTED_ENVIRONMENTS}


# AC-2.3


@pytest.mark.parametrize(argnames="value", argvalues=REFUSED_CONTEXT_VALUES)
def test_a_version_context_value_that_is_not_a_non_empty_string_is_refused_naming_its_key(
    value: Any, tmp_path: Path
) -> None:
    """The first entry's key holds a version id, the second's ``value``: the refusal names the second's key."""
    app = App(context={DEV_CONTEXT_KEY: DEV_VERSION_ID, STAGING_CONTEXT_KEY: value}, outdir=str(tmp_path))
    with pytest.raises(expected_exception=AppContextError) as refused:
        read_token_versions(app=app, accounts=(DEV, STAGING))
    assert STAGING_CONTEXT_KEY in str(refused.value), (
        f"the refusal {str(refused.value)!r} does not name the key {STAGING_CONTEXT_KEY!r}"
    )


def test_a_non_empty_string_version_id_is_returned_and_an_unset_key_leaves_its_entry_out(tmp_path: Path) -> None:
    """Both keys set gives both version ids as strings; one key set gives that entry alone; none set gives none."""
    contexts = (
        {DEV_CONTEXT_KEY: DEV_VERSION_ID, STAGING_CONTEXT_KEY: STAGING_VERSION_ID},
        {STAGING_CONTEXT_KEY: STAGING_VERSION_ID},
        {},
    )
    found = [
        read_token_versions(app=App(context=context, outdir=str(tmp_path / str(index))), accounts=(DEV, STAGING))
        for index, context in enumerate(contexts)
    ]
    assert found == [
        {DEV.name: DEV_VERSION_ID, STAGING.name: STAGING_VERSION_ID},
        {STAGING.name: STAGING_VERSION_ID},
        {},
    ]
    assert all(isinstance(version_id, str) for versions in found for version_id in versions.values()), (
        f"{found} holds a version id that is not a str"
    )


# AC-2.4


def test_a_second_entry_adds_exactly_its_two_stacks(synthesized_apps: Any) -> None:
    assert_second_entry_appended(apps=synthesized_apps)
    one_entry = set(synthesized_apps.one_entry.stacks)
    two_entry = set(synthesized_apps.two_entry.stacks)
    assert one_entry == {DEV_TOKEN_STACK, DEV_RUNNER_STACK}
    assert two_entry == one_entry | {STAGING_TOKEN_STACK, STAGING_RUNNER_STACK}
    assert len(two_entry) - len(one_entry) == 2


def test_the_first_entry_s_templates_stay_as_they_were(synthesized_apps: Any) -> None:
    assert_second_entry_appended(apps=synthesized_apps)
    changed = [
        stack_id
        for stack_id in (DEV_TOKEN_STACK, DEV_RUNNER_STACK)
        if synthesized_apps.one_entry.template(stack_id=stack_id).to_json()
        != synthesized_apps.two_entry.template(stack_id=stack_id).to_json()
    ]
    assert not changed, f"appending {STAGING.name!r} changed the templates of {changed}"


# AC-8.2


def test_cdk_json_holds_exactly_the_app_the_output_and_no_version_reporting() -> None:
    document = read_json(path=CDK_JSON)
    assert document == EXPECTED_CDK_JSON
    assert document[VERSION_REPORTING_KEY] is False, f"{VERSION_REPORTING_KEY} is {document[VERSION_REPORTING_KEY]!r}"


# AC-2.1 and AC-8.2: the app the CLI runs


@pytest.mark.parametrize(argnames=MAIN_CASE_ARGUMENTS, argvalues=MAIN_CASES)
def test_main_synthesizes_every_token_stack_and_the_runner_stack_its_context_names(
    context: Mapping[str, str],
    expected_stacks: set[str],
    runner_version_ids: Mapping[str, str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """``main`` reads every entry's key in the context of the ``App`` it creates, builds the stacks on that ``App``
    and synthesizes it."""
    outdir = tmp_path / OUTPUT_DIRECTORY
    monkeypatch.setattr(target=cdk_app, name=APP_ATTRIBUTE, value=cli_app_factory(context=context, outdir=outdir))
    monkeypatch.setattr(target=cdk_app, name=LOAD_ACCOUNTS_ATTRIBUTE, value=fixture_accounts)
    cdk_app.main()
    assert_main_synthesized_the_context_s_stacks(
        outdir=outdir, expected_stacks=expected_stacks, runner_version_ids=runner_version_ids
    )


@pytest.mark.parametrize(argnames=MAIN_CASE_ARGUMENTS, argvalues=MAIN_CASES)
def test_running_the_module_as_the_cli_does_synthesizes_the_same_stacks(
    context: Mapping[str, str],
    expected_stacks: set[str],
    runner_version_ids: Mapping[str, str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """``python -m cdk.app`` (``cdk.json``'s app): the module run as ``__main__`` calls ``main``. ``runpy`` runs the
    module's code in a new namespace whose imports read ``aws_cdk.App`` and ``cdk.accounts.load_accounts``, so those
    are the names replaced; ``cdk.app`` is taken out of ``sys.modules`` for the run, as in a fresh ``python -m``
    process (``runpy`` warns about a module already imported), and ``monkeypatch`` puts it back."""
    outdir = tmp_path / OUTPUT_DIRECTORY
    monkeypatch.setattr(target=aws_cdk, name=APP_ATTRIBUTE, value=cli_app_factory(context=context, outdir=outdir))
    monkeypatch.setattr(target=cdk_accounts, name=LOAD_ACCOUNTS_ATTRIBUTE, value=fixture_accounts)
    monkeypatch.delitem(dic=sys.modules, name=APP_MODULE)
    runpy.run_module(mod_name=APP_MODULE, run_name=MAIN_RUN_NAME)
    assert_main_synthesized_the_context_s_stacks(
        outdir=outdir, expected_stacks=expected_stacks, runner_version_ids=runner_version_ids
    )
