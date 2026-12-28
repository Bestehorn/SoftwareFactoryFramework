"""The CDK app tests' shared setup (issue #99, design.md D0.10 and Testing Strategy).

Importing this file puts the repository root at the start of ``sys.path``, so ``import cdk`` finds the repository's
``cdk/`` package: ``[tool.setuptools] packages = []`` installs none, and under ``--import-mode=importlib`` a test
directory is not put on ``sys.path`` (D0.10). ``test/cdk/`` holds no ``__init__.py`` (Testing Strategy "Layout").

``synthesized_apps`` (session scope) writes a one-entry accounts file and a two-entry one, the second being the first
with one entry appended (AC-2.4), under ``tmp_path_factory``; loads each with ``cdk.accounts.load_accounts``; builds
each app with ``cdk.app.build_app`` and one fixed, UUID-shaped fake version id per entry; and returns, per app, its
entries, version ids, stacks and ``aws_cdk.assertions.Template``s by stack id, so each worker synthesizes once.
``aws_cdk``, ``cdk.accounts`` and ``cdk.app`` are imported inside the fixture's body: at module level this file
imports only the standard library and pytest, so collecting a module that does not use the fixture needs neither the
CDK libraries nor ``cdk/app.py``.

Run: ``python scripts/run_tests.py test/cdk``.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from aws_cdk import App, Stack
    from aws_cdk.assertions import Template

    from cdk.accounts import AccountEntry

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

#: The accounts file's keys the fixture writes (``config/aws_accounts.json``'s shape).
ACCOUNTS_KEY = "accounts"
ACCOUNT_ID_KEY = "account_id"
PROFILE_KEY = "profile"
REGION_KEY = "region"
DESCRIPTION_KEY = "description"
COMMENT_KEY = "_comment"
ACCOUNTS_FILE_NAME = "aws_accounts.json"
TEXT_ENCODING = "utf-8"
JSON_INDENT = 2

#: The two apps the fixture builds, and the ``tmp_path_factory`` directory each one's accounts file is written in.
ONE_ENTRY_APP = "one-entry"
TWO_ENTRY_APP = "two-entry"


@dataclass(frozen=True)
class FixtureEntry:
    """One entry the fixture writes into an accounts file, with the fake version id it passes ``build_app`` for it."""

    name: str
    account_id: str
    profile: str
    region: str
    version_id: str


#: The one-entry file holds the first; the two-entry file appends the second (AC-2.4). Every version id is UUID-shaped
#: (Testing Strategy "Fakes").
FIXTURE_ENTRIES = (
    FixtureEntry(
        name="dev",
        account_id="111111111111",
        profile="sff-dev",
        region="eu-central-1",
        version_id="3f2b8c1e-5d4a-4e7b-9c6f-1a2b3c4d5e6f",
    ),
    FixtureEntry(
        name="staging",
        account_id="222222222222",
        profile="sff-staging",
        region="us-west-2",
        version_id="8a7d6e5f-4c3b-4a29-8b1c-0d9e8f7a6b5c",
    ),
)


@dataclass(frozen=True)
class SynthesizedApp:
    """One app the fixture built: its accounts file, the entries ``load_accounts`` returned for it, the version ids
    passed to ``build_app`` (by entry name), the ``App``, and its stacks and templates by stack id."""

    accounts_file: Path
    accounts: tuple[AccountEntry, ...]
    token_versions: dict[str, str]
    app: App
    stacks: dict[str, Stack]
    templates: dict[str, Template]

    def stack(self, *, stack_id: str) -> Stack:
        """The stack ``stack_id``; an app without it fails the calling test on an assertion."""
        assert stack_id in self.stacks, f"the app holds no stack {stack_id!r}; its stacks: {sorted(self.stacks)}"
        return self.stacks[stack_id]

    def template(self, *, stack_id: str) -> Template:
        """The template of stack ``stack_id``; an app without it fails the calling test on an assertion."""
        assert stack_id in self.templates, f"the app holds no stack {stack_id!r}; its stacks: {sorted(self.templates)}"
        return self.templates[stack_id]


@dataclass(frozen=True)
class SynthesizedApps:
    """The fixture's two apps: from the one-entry file, and from the same file with a second entry appended."""

    one_entry: SynthesizedApp
    two_entry: SynthesizedApp


def accounts_document(*, entries: tuple[FixtureEntry, ...]) -> dict[str, Any]:
    """The accounts file's object for ``entries``, in their order, with the real file's ``_comment`` and
    ``description`` keys beside the fields the loader reads."""
    return {
        COMMENT_KEY: "The CDK app tests' accounts file.",
        ACCOUNTS_KEY: {
            entry.name: {
                ACCOUNT_ID_KEY: entry.account_id,
                PROFILE_KEY: entry.profile,
                REGION_KEY: entry.region,
                DESCRIPTION_KEY: f"The {entry.name} test entry",
            }
            for entry in entries
        },
    }


def write_accounts_file(*, directory: Path, entries: tuple[FixtureEntry, ...]) -> Path:
    """Write ``entries`` as ``directory/aws_accounts.json`` and return its path, asserting the file exists."""
    path = directory / ACCOUNTS_FILE_NAME
    path.write_text(data=json.dumps(obj=accounts_document(entries=entries), indent=JSON_INDENT), encoding=TEXT_ENCODING)
    assert path.is_file(), f"the fixture's accounts file {path} was not written"
    return path


@pytest.fixture(scope="session")
def synthesized_apps(tmp_path_factory: pytest.TempPathFactory) -> SynthesizedApps:
    """The one-entry and the two-entry app, each built once per worker (Testing Strategy)."""
    from aws_cdk import Stack
    from aws_cdk.assertions import Template

    from cdk import app as cdk_app
    from cdk.accounts import load_accounts

    built: dict[str, SynthesizedApp] = {}
    for label, entries in ((ONE_ENTRY_APP, FIXTURE_ENTRIES[:1]), (TWO_ENTRY_APP, FIXTURE_ENTRIES)):
        path = write_accounts_file(directory=tmp_path_factory.mktemp(basename=label), entries=entries)
        accounts = load_accounts(path=path)
        token_versions = {entry.name: entry.version_id for entry in entries}
        app = cdk_app.build_app(accounts=accounts, token_versions=token_versions)
        stacks = {child.node.id: child for child in app.node.children if isinstance(child, Stack)}
        built[label] = SynthesizedApp(
            accounts_file=path,
            accounts=accounts,
            token_versions=token_versions,
            app=app,
            stacks=stacks,
            templates={stack_id: Template.from_stack(stack=stack) for stack_id, stack in stacks.items()},
        )
    return SynthesizedApps(one_entry=built[ONE_ENTRY_APP], two_entry=built[TWO_ENTRY_APP])
