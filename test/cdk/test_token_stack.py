"""The token stack (issue #99, design.md D4; requirements AC-3.1 and UB-4).

The session fixture ``synthesized_apps`` (``test/cdk/conftest.py``) builds the two-entry app, ``dev`` (111111111111,
eu-central-1) and ``staging`` (222222222222, us-west-2), and every test reads one entry's ``SffRunnerToken-<env>``
from it. Proven per entry: the stack's template holds one resource, an ``AWS::SecretsManager::Secret``, and its
construct tree declares exactly that CloudFormation resource (AC-3.1); the resource holds neither ``SecretString`` nor
``GenerateSecretString``, so it starts empty (D0.1), its properties are exactly ``Name``, ``Description`` and
``Tags``, its name is ``sff/codebuild/github-token`` and its description a non-empty string, and its tags are exactly
``sff:component`` = ``codebuild-runner``, the app's tag (AC-2.2), as AC-3.1's Correctness Property spells them; and
the stack declares no other resource type, so no identity provider, IAM user or access key (UB-4).

Oracles (Testing Strategy "Oracles"): the stack ids, the fixture's entries, the resource's type, name and properties
and the tag are written here as the criteria and the glossary spell them; nothing comes from ``cdk/settings.py``.
Every test first reads its stack through the fixture's ``template`` or ``stack`` helper, which fails on an assertion
when the app lacks the stack, and asserts that the fixture built the app from the entry written here.

Run: ``python scripts/run_tests.py test/cdk/test_token_stack.py``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import pytest
from aws_cdk import CfnResource
from constructs import Construct

# The template's keys.
RESOURCES = "Resources"
TYPE = "Type"
PROPERTIES = "Properties"

# AC-3.1: the one resource, its properties, and the two that would give it a value (D0.1).
TOKEN_RESOURCE_TYPE = "AWS::SecretsManager::Secret"
NAME = "Name"
DESCRIPTION = "Description"
TAGS = "Tags"
TOKEN_RESOURCE_PROPERTIES = frozenset({NAME, DESCRIPTION, TAGS})
VALUE_PROPERTY = "SecretString"
GENERATED_VALUE_PROPERTY = "GenerateSecretString"
#: The glossary's "Token secret".
TOKEN_RESOURCE_NAME = "sff/codebuild/github-token"
#: AC-2.2's tag, the one tag AC-3.1's Correctness Property allows.
TAG_KEY_FIELD = "Key"
TAG_VALUE_FIELD = "Value"
EXPECTED_TAGS = [{TAG_KEY_FIELD: "sff:component", TAG_VALUE_FIELD: "codebuild-runner"}]

# UB-4: D4's one resource type, and the identity resources the criterion names; any type outside D4's set fails.
TOKEN_STACK_TYPES = frozenset({TOKEN_RESOURCE_TYPE})
IDENTITY_TYPES = frozenset(
    {"AWS::IAM::OIDCProvider", "AWS::IAM::SAMLProvider", "AWS::IAM::User", "AWS::IAM::AccessKey"}
)


@dataclass(frozen=True)
class ExpectedTokenStack:
    """One fixture entry and the id of its token stack (glossary "Token stack")."""

    entry: str
    account_id: str
    region: str
    stack_id: str


TOKEN_STACKS = [
    pytest.param(
        ExpectedTokenStack(
            entry="dev", account_id="111111111111", region="eu-central-1", stack_id="SffRunnerToken-dev"
        ),
        id="dev",
    ),
    pytest.param(
        ExpectedTokenStack(
            entry="staging", account_id="222222222222", region="us-west-2", stack_id="SffRunnerToken-staging"
        ),
        id="staging",
    ),
]


def assert_built_from_the_entry(*, apps: Any, expected: ExpectedTokenStack) -> None:
    """The fixture built its two-entry app from ``expected``'s entry, with its account and region."""
    entries = {entry.name: (entry.account_id, entry.region) for entry in apps.two_entry.accounts}
    assert entries.get(expected.entry) == (expected.account_id, expected.region), (
        f"the fixture's entries are {entries}, not {expected.entry!r} in {expected.account_id} {expected.region}"
    )


def token_template(*, apps: Any, expected: ExpectedTokenStack) -> Mapping[str, Any]:
    """The JSON template of ``expected``'s token stack in the two-entry app; the fixture's helper fails first on an app
    without the stack."""
    template = apps.two_entry.template(stack_id=expected.stack_id)
    assert_built_from_the_entry(apps=apps, expected=expected)
    document = template.to_json()
    assert isinstance(document, Mapping) and isinstance(document.get(RESOURCES), Mapping), (
        f"{expected.stack_id}'s template holds no {RESOURCES} object"
    )
    return document


def the_token_resource(*, document: Mapping[str, Any], expected: ExpectedTokenStack) -> Mapping[str, Any]:
    """The template's one resource, asserting that it is the only one and of the token's type."""
    found = {logical_id: resource.get(TYPE) for logical_id, resource in document[RESOURCES].items()}
    assert list(found.values()) == [TOKEN_RESOURCE_TYPE], (
        f"{expected.stack_id} declares {found}, not one {TOKEN_RESOURCE_TYPE}"
    )
    return next(iter(document[RESOURCES].values()))


def properties_of(*, resource: Mapping[str, Any], expected: ExpectedTokenStack) -> Mapping[str, Any]:
    properties = resource.get(PROPERTIES, {})
    assert isinstance(properties, Mapping), f"{expected.stack_id}'s resource has {PROPERTIES} {properties!r}"
    return properties


def cloudformation_resources(*, scope: Construct) -> list[CfnResource]:
    """Every CloudFormation resource in the construct tree under ``scope``."""
    return [construct for construct in scope.node.find_all() if isinstance(construct, CfnResource)]


# AC-3.1


@pytest.mark.parametrize(argnames="expected", argvalues=TOKEN_STACKS)
def test_the_token_stack_holds_one_resource_a_secrets_manager_secret(
    synthesized_apps: Any, expected: ExpectedTokenStack
) -> None:
    document = token_template(apps=synthesized_apps, expected=expected)
    the_token_resource(document=document, expected=expected)


@pytest.mark.parametrize(argnames="expected", argvalues=TOKEN_STACKS)
def test_the_construct_tree_declares_exactly_the_template_s_one_resource(
    synthesized_apps: Any, expected: ExpectedTokenStack
) -> None:
    """The stack's CloudFormation resources, by logical id and type, are the template's: the one secret."""
    stack = synthesized_apps.two_entry.stack(stack_id=expected.stack_id)
    document = token_template(apps=synthesized_apps, expected=expected)
    declared = sorted(
        (stack.get_logical_id(element=resource), resource.cfn_resource_type)
        for resource in cloudformation_resources(scope=stack)
    )
    in_template = sorted((logical_id, resource.get(TYPE)) for logical_id, resource in document[RESOURCES].items())
    assert declared == in_template, (
        f"{expected.stack_id}'s construct tree declares {declared}, its template {in_template}"
    )
    assert [resource_type for _logical_id, resource_type in declared] == [TOKEN_RESOURCE_TYPE], (
        f"{expected.stack_id}'s construct tree declares {declared}, not one {TOKEN_RESOURCE_TYPE}"
    )


@pytest.mark.parametrize(argnames="expected", argvalues=TOKEN_STACKS)
def test_the_secret_holds_no_value(synthesized_apps: Any, expected: ExpectedTokenStack) -> None:
    """Neither ``SecretString`` nor ``GenerateSecretString``: CloudFormation creates an empty secret (D0.1)."""
    document = token_template(apps=synthesized_apps, expected=expected)
    properties = properties_of(resource=the_token_resource(document=document, expected=expected), expected=expected)
    present = sorted(key for key in (VALUE_PROPERTY, GENERATED_VALUE_PROPERTY) if key in properties)
    assert not present, f"{expected.stack_id}'s {TOKEN_RESOURCE_TYPE} declares {present}, so it is not empty"


@pytest.mark.parametrize(argnames="expected", argvalues=TOKEN_STACKS)
def test_the_secret_s_properties_are_exactly_its_name_description_and_tags(
    synthesized_apps: Any, expected: ExpectedTokenStack
) -> None:
    document = token_template(apps=synthesized_apps, expected=expected)
    properties = properties_of(resource=the_token_resource(document=document, expected=expected), expected=expected)
    assert set(properties) == TOKEN_RESOURCE_PROPERTIES, (
        f"{expected.stack_id}'s {TOKEN_RESOURCE_TYPE} has the properties {sorted(properties)}, not "
        f"{sorted(TOKEN_RESOURCE_PROPERTIES)}"
    )


@pytest.mark.parametrize(argnames="expected", argvalues=TOKEN_STACKS)
def test_the_secret_is_named_for_the_token_and_described(synthesized_apps: Any, expected: ExpectedTokenStack) -> None:
    document = token_template(apps=synthesized_apps, expected=expected)
    properties = properties_of(resource=the_token_resource(document=document, expected=expected), expected=expected)
    assert properties.get(NAME) == TOKEN_RESOURCE_NAME, (
        f"{expected.stack_id}'s {TOKEN_RESOURCE_TYPE} is named {properties.get(NAME)!r}, not {TOKEN_RESOURCE_NAME!r}"
    )
    description = properties.get(DESCRIPTION)
    assert isinstance(description, str) and description.strip(), (
        f"{expected.stack_id}'s {TOKEN_RESOURCE_TYPE} has the description {description!r}, not a non-empty string"
    )


@pytest.mark.parametrize(argnames="expected", argvalues=TOKEN_STACKS)
def test_the_secret_s_tags_are_exactly_the_component_tag(synthesized_apps: Any, expected: ExpectedTokenStack) -> None:
    document = token_template(apps=synthesized_apps, expected=expected)
    properties = properties_of(resource=the_token_resource(document=document, expected=expected), expected=expected)
    assert properties.get(TAGS) == EXPECTED_TAGS, (
        f"{expected.stack_id}'s {TOKEN_RESOURCE_TYPE} has the tags {properties.get(TAGS)!r}, not {EXPECTED_TAGS!r}"
    )


# UB-4


@pytest.mark.parametrize(argnames="expected", argvalues=TOKEN_STACKS)
def test_the_token_stack_declares_no_identity_provider_iam_user_or_access_key(
    synthesized_apps: Any, expected: ExpectedTokenStack
) -> None:
    """The stack's resource types are exactly D4's set, so none of UB-4's identity resources."""
    document = token_template(apps=synthesized_apps, expected=expected)
    types = {resource.get(TYPE) for resource in document[RESOURCES].values()}
    identities = sorted(types & IDENTITY_TYPES)
    assert not identities, f"{expected.stack_id} declares the identity resources {identities} (UB-4)"
    assert types == TOKEN_STACK_TYPES, (
        f"{expected.stack_id} declares the resource types {sorted(map(str, types))}, not {sorted(TOKEN_STACK_TYPES)}"
    )
