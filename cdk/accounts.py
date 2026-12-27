"""The accounts loader (issue #99, design.md D2; requirements AC-1.1 to AC-1.4).

``load_accounts`` reads the accounts file and returns its entries in file order, or refuses the file before anything
is synthesized or deployed: every name, account id, region and profile that becomes a physical name, a stack
environment or a CLI argument has passed its pattern here. A refusal is an ``AccountsFileError`` whose message reads
``<path>: entry '<env>': field '<field>': <reason>`` (the parts that apply) and whose ``details`` holds ``path``,
``entry`` and ``field``, ``None`` for a part that does not apply.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from cdk.errors import AccountsFileError
from cdk.settings import (
    ACCOUNT_ID_KEY,
    ACCOUNT_ID_PATTERN,
    ACCOUNTS_KEY,
    DETAIL_ENTRY,
    DETAIL_FIELD,
    DETAIL_PATH,
    ENTRY_NAME_PATTERN,
    NAME_FIELD,
    PROFILE_KEY,
    PROFILE_PATTERN,
    REGION_KEY,
    REGION_PATTERN,
    REPOSITORY_ROOT,
    TEXT_ENCODING,
)

#: The repository's accounts file, the loader's default (D2).
ACCOUNTS_FILE = REPOSITORY_ROOT / "config" / "aws_accounts.json"

#: An entry's fields in the order they are checked, each with the pattern it must full-match (D2 step 2).
_FIELD_PATTERNS = (
    (ACCOUNT_ID_KEY, ACCOUNT_ID_PATTERN),
    (REGION_KEY, REGION_PATTERN),
    (PROFILE_KEY, PROFILE_PATTERN),
)


@dataclass(frozen=True)
class AccountEntry:
    """One entry of the accounts file: its name (the key in ``accounts``) and its three fields."""

    name: str
    account_id: str
    profile: str
    region: str


class _JsonObject(dict[str, Any]):
    """A JSON object with its keys in file order, recording each key that occurs in it more than once (D2 step 1)."""

    def __init__(self, pairs: list[tuple[str, Any]]) -> None:
        super().__init__(pairs)
        seen: set[str] = set()
        repeated: list[str] = []
        for key, _value in pairs:
            if key in seen and key not in repeated:
                repeated.append(key)
            seen.add(key)
        self.repeated_keys = tuple(repeated)


def load_accounts(*, path: Path = ACCOUNTS_FILE) -> tuple[AccountEntry, ...]:
    """The entries of the accounts file at ``path`` in file order, after D2's three checks."""
    accounts = _accounts_object(path=path, document=_read_document(path=path))
    entries = tuple(_account_entry(path=path, name=name, value=value) for name, value in accounts.items())
    _refuse_shared_account_and_region(path=path, entries=entries)
    return entries


def _refusal(*, path: Path, reason: str, entry: Optional[str] = None, field: Optional[str] = None) -> AccountsFileError:
    """The ``AccountsFileError`` naming the file, the entry and the field where they apply, and the reason."""
    parts = [str(path)]
    if entry is not None:
        parts.append(f"entry {entry!r}")
    if field is not None:
        parts.append(f"field {field!r}")
    parts.append(reason)
    return AccountsFileError(
        message=": ".join(parts), details={DETAIL_PATH: str(path), DETAIL_ENTRY: entry, DETAIL_FIELD: field}
    )


def _read_document(*, path: Path) -> Any:
    """The file's UTF-8 JSON, every object a ``_JsonObject``; refuses a missing file and a file that is not JSON."""
    try:
        text = path.read_text(encoding=TEXT_ENCODING)
    except FileNotFoundError as error:
        raise _refusal(path=path, reason="the accounts file is missing") from error
    except UnicodeDecodeError as error:
        raise _refusal(path=path, reason=f"not UTF-8 JSON: {error.reason}") from error
    try:
        return json.loads(s=text, object_pairs_hook=_JsonObject)
    except json.JSONDecodeError as error:
        reason = f"not valid JSON: {error.msg} at line {error.lineno}, column {error.colno}"
        raise _refusal(path=path, reason=reason) from error


def _accounts_object(*, path: Path, document: Any) -> _JsonObject:
    """The document's non-empty ``accounts`` object, each name in it once (AC-1.2)."""
    if not isinstance(document, _JsonObject):
        raise _refusal(path=path, reason="the top level is not an object")
    if ACCOUNTS_KEY not in document:
        raise _refusal(path=path, reason=f"{ACCOUNTS_KEY!r} is absent")
    accounts = document[ACCOUNTS_KEY]
    if not isinstance(accounts, _JsonObject):
        raise _refusal(path=path, reason=f"{ACCOUNTS_KEY!r} is not an object")
    if not accounts:
        raise _refusal(path=path, reason=f"{ACCOUNTS_KEY!r} is empty")
    if accounts.repeated_keys:
        reason = f"the name occurs twice in {ACCOUNTS_KEY!r}"
        raise _refusal(path=path, entry=accounts.repeated_keys[0], reason=reason)
    return accounts


def _account_entry(*, path: Path, name: str, value: Any) -> AccountEntry:
    """The entry ``name`` with its object ``value``, once the name and each field full-match their patterns
    (AC-1.3)."""
    if ENTRY_NAME_PATTERN.fullmatch(string=name) is None:
        reason = f"does not match {ENTRY_NAME_PATTERN.pattern} in full"
        raise _refusal(path=path, entry=name, field=NAME_FIELD, reason=reason)
    if not isinstance(value, _JsonObject):
        raise _refusal(path=path, entry=name, reason="the entry is not an object")
    fields = {
        key: _field_value(path=path, name=name, fields=value, key=key, pattern=pattern)
        for key, pattern in _FIELD_PATTERNS
    }
    return AccountEntry(
        name=name, account_id=fields[ACCOUNT_ID_KEY], profile=fields[PROFILE_KEY], region=fields[REGION_KEY]
    )


def _field_value(*, path: Path, name: str, fields: _JsonObject, key: str, pattern: re.Pattern[str]) -> str:
    """The entry's field ``key``: a string that full-matches ``pattern``."""
    if key not in fields:
        raise _refusal(path=path, entry=name, field=key, reason="the field is absent")
    value = fields[key]
    if not isinstance(value, str):
        raise _refusal(path=path, entry=name, field=key, reason=f"{value!r} is not a string")
    if pattern.fullmatch(string=value) is None:
        reason = f"{value!r} does not match {pattern.pattern} in full"
        raise _refusal(path=path, entry=name, field=key, reason=reason)
    return value


def _refuse_shared_account_and_region(*, path: Path, entries: tuple[AccountEntry, ...]) -> None:
    """Refuse a second entry in the account and region of an earlier one, naming both (AC-1.4): CodeBuild holds one
    GitHub credential per account and region (design.md D0.4)."""
    first_names: dict[tuple[str, str], str] = {}
    for entry in entries:
        environment = (entry.account_id, entry.region)
        if environment in first_names:
            earlier = first_names[environment]
            reason = f"shares account {entry.account_id} and region {entry.region} with entry {earlier!r}"
            raise _refusal(path=path, entry=entry.name, reason=reason)
        first_names[environment] = entry.name
