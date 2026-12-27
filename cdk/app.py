"""The CDK app (issue #99, design.md D3; requirements AC-2.1 to AC-2.4).

Per entry of the accounts file, in file order, the app adds the entry's token stack, and its runner stack only when the
entry's version context key holds the token secret's version id (AC-2.1). The deploy command passes that id with the
CLI's ``-c`` once the token store has written a version (D7). Both stacks get the entry's account and region and the
tag ``sff:component`` = ``codebuild-runner`` (AC-2.2), and no termination protection (DL-009). The runner stack names
the secret by string, so the two stacks have no CDK dependency; nothing here names an entry, so a second entry's
stacks come from the accounts file alone and leave the first entry's templates as they were (AC-2.4).

Run by the CDK CLI as ``python -m cdk.app`` (``cdk.json``; D1, D7).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from aws_cdk import App, Environment, Stack, Tags

from cdk.accounts import AccountEntry, load_accounts
from cdk.errors import AppContextError
from cdk.runner_stack import SffRunnerStack
from cdk.settings import (
    DETAIL_ENTRY,
    DETAIL_REASON,
    TAG_KEY,
    TAG_VALUE,
    context_key,
    runner_stack_id,
    token_stack_id,
)
from cdk.token_stack import SffRunnerTokenStack

#: The key of an ``AppContextError``'s ``details`` that names the refused context key (AC-2.3).
DETAIL_CONTEXT_KEY = "context_key"


def _refused_value_reason(*, value: Any) -> str:
    """Why a context value is not a version id, naming its type and never echoing the value."""
    if isinstance(value, str):
        return "the value is an empty string"
    return f"the value is a {type(value).__name__}, not a string"


def read_token_versions(*, app: App, accounts: tuple[AccountEntry, ...]) -> dict[str, str]:
    """The version id each entry's context key holds, by entry name; an unset key leaves its entry out, and a key set
    to anything but a non-empty string is refused naming the key (AC-2.3)."""
    versions: dict[str, str] = {}
    for entry in accounts:
        key = context_key(env=entry.name)
        value = app.node.try_get_context(key=key)
        if value is None:
            continue
        if not isinstance(value, str) or not value:
            reason = _refused_value_reason(value=value)
            raise AppContextError(
                message=f"context key {key!r}: {reason}; it must hold the token secret's version id",
                details={DETAIL_ENTRY: entry.name, DETAIL_CONTEXT_KEY: key, DETAIL_REASON: reason},
            )
        versions[entry.name] = value
    return versions


def _entry_stacks(*, app: App, entry: AccountEntry, token_version_id: Optional[str]) -> tuple[Stack, ...]:
    """The entry's token stack, and its runner stack when ``token_version_id`` is given, in its account and region."""
    environment = Environment(account=entry.account_id, region=entry.region)
    token_stack = SffRunnerTokenStack(
        scope=app, construct_id=token_stack_id(env=entry.name), entry=entry, env=environment
    )
    if token_version_id is None:
        return (token_stack,)
    runner_stack = SffRunnerStack(
        scope=app,
        construct_id=runner_stack_id(env=entry.name),
        entry=entry,
        token_version_id=token_version_id,
        env=environment,
    )
    return (token_stack, runner_stack)


def build_app(
    *, accounts: tuple[AccountEntry, ...], token_versions: Mapping[str, str], app: Optional[App] = None
) -> App:
    """``app`` (a new ``App()`` when ``None``) with every entry's stacks in order, each tagged (AC-2.1, AC-2.2)."""
    target = app if app is not None else App()
    for entry in accounts:
        for stack in _entry_stacks(app=target, entry=entry, token_version_id=token_versions.get(entry.name)):
            Tags.of(scope=stack).add(key=TAG_KEY, value=TAG_VALUE)
    return target


def main() -> None:
    """Synthesize every entry's stacks, the version ids read from the context the CLI's ``-c`` sets (D3, D7)."""
    app = App()
    accounts = load_accounts()
    build_app(accounts=accounts, token_versions=read_token_versions(app=app, accounts=accounts), app=app)
    app.synth()


if __name__ == "__main__":
    main()
