"""The accounts loader (issue #99, design.md D2; requirements AC-1.1 to AC-1.4).

``cdk/accounts.py`` ``load_accounts`` is given accounts files this module writes under pytest's temporary directories,
and the repository's own ``config/aws_accounts.json``, which it only reads. Proven: valid entries come back in file
order with their four values (AC-1.1); each file-level defect is refused naming the file and the defect, and a file
that is not UTF-8 (D2 step 1) naming the file and ``UTF-8`` without echoing its bytes (AC-1.2); a name, account id,
region or profile is accepted exactly when it full-matches AC-1.3's pattern, as a property over generated values,
beside the design's examples (AC-1.3); two entries sharing an account id and a region are refused naming both, and one
account in two regions is accepted (AC-1.4).

Oracles (Testing Strategy "Oracles"): AC-1.3's four patterns are written here as the criterion spells them and applied
with ``re.fullmatch``; nothing comes from ``cdk/settings.py``. A refusal names the file when its message holds the
path. It names a file-level defect when the rest of its message holds the criterion's own word for it (``missing``,
``JSON``, ``not an object``, ``absent``, ``empty``, ``twice``), plus ``accounts`` for a defect of that object. It names
an entry and a field in D2's message form, ``entry '<name>'`` and ``field '<field>'`` (or the ``repr`` of the value),
with the same entry, field and path in its ``details``. The field of a refused entry name is ``name``, after
``AccountEntry.name``.

The property's files come from ``tmp_path_factory``: pytest gives a function-scoped ``tmp_path`` once per test, not
once per Hypothesis example. Every test asserts that the file it hands the loader exists, or, for the missing-file
refusal, that it does not.

Run: ``python scripts/run_tests.py test/cdk/test_accounts.py``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from cdk.accounts import ACCOUNTS_FILE, AccountEntry, load_accounts
from cdk.errors import AccountsFileError

ROOT = Path(__file__).resolve().parents[2]
#: The repository's accounts file, the loader's default (D2).
REPOSITORY_ACCOUNTS_FILE = ROOT / "config" / "aws_accounts.json"

# The accounts file's keys (``config/aws_accounts.json``'s shape; glossary "Accounts file").
ACCOUNTS_KEY = "accounts"
ACCOUNT_ID_KEY = "account_id"
PROFILE_KEY = "profile"
REGION_KEY = "region"
DESCRIPTION_KEY = "description"
COMMENT_KEY = "_comment"
COMMENT = "Written by the accounts loader's tests."
DESCRIPTION = "A test entry"
ACCOUNTS_FILE_NAME = "aws_accounts.json"
TEXT_ENCODING = "utf-8"

# The field a refusal names (AC-1.3): an entry's name, and its three fields under their keys.
NAME_FIELD = "name"
FIELDS = (NAME_FIELD, ACCOUNT_ID_KEY, REGION_KEY, PROFILE_KEY)

# What a refusal's ``details`` holds (D2).
DETAILS_ATTRIBUTE = "details"
PATH_DETAIL = "path"
ENTRY_DETAIL = "entry"
FIELD_DETAIL = "field"

# AC-1.3's patterns, as the criterion writes them.
FIELD_PATTERNS = {
    NAME_FIELD: re.compile(r"^[a-z][a-z0-9-]{0,15}$"),
    ACCOUNT_ID_KEY: re.compile(r"^[0-9]{12}$"),
    REGION_KEY: re.compile(r"^([a-z]+-)+[0-9]+$"),
    PROFILE_KEY: re.compile(r"^[A-Za-z0-9._-]{1,64}$"),
}

# A valid entry, which a test changes in one field.
VALID_NAME = "dev"
VALID_ACCOUNT_ID = "123456789012"
VALID_PROFILE = "sff-dev"
VALID_REGION = "eu-central-1"

#: A field left out of the entry's object.
ABSENT = object()
#: Digits ``\d`` admits and ``[0-9]`` does not.
ARABIC_INDIC_THREE = "\u0663"
FULLWIDTH_ONE = "\uff11"
LATIN_E_ACUTE = "\u00e9"

#: The examples each field's property runs; every example writes one file (``deadline=None``).
PROPERTY_EXAMPLES = 200
PROPERTY_DIRECTORY = "accounts-property"

# Values a field may be given: matches of its pattern, near misses from a small alphabet holding the pattern's own
# characters, those AC-1.3's examples name and non-ASCII digits and letters, and, for the three fields (an entry's
# name is a JSON key, so always a string), JSON values that are not strings.
NON_STRINGS = st.one_of(st.integers(), st.none(), st.booleans(), st.lists(elements=st.integers(), max_size=2))
CANDIDATES = {
    NAME_FIELD: st.one_of(
        st.from_regex(regex=FIELD_PATTERNS[NAME_FIELD], fullmatch=True),
        st.text(alphabet='az09-A_.&" \n/' + ARABIC_INDIC_THREE + FULLWIDTH_ONE + LATIN_E_ACUTE, max_size=20),
    ),
    ACCOUNT_ID_KEY: st.one_of(
        st.from_regex(regex=FIELD_PATTERNS[ACCOUNT_ID_KEY], fullmatch=True),
        st.text(alphabet="0123456789a- \n" + ARABIC_INDIC_THREE + FULLWIDTH_ONE, min_size=10, max_size=14),
        NON_STRINGS,
    ),
    REGION_KEY: st.one_of(
        st.from_regex(regex=FIELD_PATTERNS[REGION_KEY], fullmatch=True),
        st.text(alphabet='aeuz019-A_.&" \n/' + ARABIC_INDIC_THREE + LATIN_E_ACUTE, max_size=20),
        NON_STRINGS,
    ),
    PROFILE_KEY: st.one_of(
        st.from_regex(regex=FIELD_PATTERNS[PROFILE_KEY], fullmatch=True),
        st.text(alphabet='aZ09._-&" \n/%|<>^' + ARABIC_INDIC_THREE + LATIN_E_ACUTE, max_size=70),
        st.text(alphabet="aZ09._-", min_size=60, max_size=70),
        NON_STRINGS,
    ),
}

# AC-1.3's examples (Correctness Properties), and the patterns' length bounds.
REFUSED_EXAMPLES = [
    # A trailing newline: ``$`` alone admits one before the end, a full match does not.
    pytest.param(NAME_FIELD, VALID_NAME + "\n", id="name-trailing-newline"),
    pytest.param(ACCOUNT_ID_KEY, VALID_ACCOUNT_ID + "\n", id="account-id-trailing-newline"),
    pytest.param(REGION_KEY, VALID_REGION + "\n", id="region-trailing-newline"),
    pytest.param(PROFILE_KEY, VALID_PROFILE + "\n", id="profile-trailing-newline"),
    # A non-ASCII digit.
    pytest.param(NAME_FIELD, VALID_NAME + ARABIC_INDIC_THREE, id="name-non-ascii-digit"),
    pytest.param(ACCOUNT_ID_KEY, VALID_ACCOUNT_ID[:-1] + ARABIC_INDIC_THREE, id="account-id-non-ascii-digit"),
    pytest.param(REGION_KEY, "eu-central-" + FULLWIDTH_ONE, id="region-non-ascii-digit"),
    pytest.param(PROFILE_KEY, VALID_PROFILE + ARABIC_INDIC_THREE, id="profile-non-ascii-digit"),
    # A character cmd.exe interprets, or a space, in a profile.
    pytest.param(PROFILE_KEY, "sff&dev", id="profile-ampersand"),
    pytest.param(PROFILE_KEY, 'sff"dev', id="profile-double-quote"),
    pytest.param(PROFILE_KEY, "sff dev", id="profile-space"),
    # A number where a string belongs.
    pytest.param(ACCOUNT_ID_KEY, int(VALID_ACCOUNT_ID), id="account-id-number"),
    pytest.param(REGION_KEY, 1, id="region-number"),
    pytest.param(PROFILE_KEY, 1, id="profile-number"),
    # An absent field is not a string either.
    pytest.param(ACCOUNT_ID_KEY, ABSENT, id="account-id-absent"),
    pytest.param(REGION_KEY, ABSENT, id="region-absent"),
    pytest.param(PROFILE_KEY, ABSENT, id="profile-absent"),
    # One character past a length bound.
    pytest.param(NAME_FIELD, "a" * 17, id="name-seventeen-characters"),
    pytest.param(ACCOUNT_ID_KEY, VALID_ACCOUNT_ID + "3", id="account-id-thirteen-digits"),
    pytest.param(PROFILE_KEY, "p" * 65, id="profile-sixty-five-characters"),
    pytest.param(PROFILE_KEY, "", id="profile-empty"),
]
ACCEPTED_EXAMPLES = [
    pytest.param(NAME_FIELD, "a", id="name-one-character"),
    pytest.param(NAME_FIELD, "a" + "-9" * 7 + "z", id="name-sixteen-characters"),
    pytest.param(REGION_KEY, "us-gov-west-1", id="region-three-words"),
    pytest.param(PROFILE_KEY, "p" * 64, id="profile-sixty-four-characters"),
    pytest.param(PROFILE_KEY, "Sff.dev_2-X", id="profile-every-character-class"),
]

# AC-1.2's file-level defects other than a missing file and a twice-occurring name: the file's text, and the words
# the refusal's message holds besides the path.
FILE_DEFECTS = [
    pytest.param("{not json", ("json",), id="not-json"),
    pytest.param("[]", ("not an object",), id="top-level-not-an-object"),
    pytest.param(json.dumps(obj={COMMENT_KEY: COMMENT}), (ACCOUNTS_KEY, "absent"), id="accounts-absent"),
    pytest.param(json.dumps(obj={ACCOUNTS_KEY: []}), (ACCOUNTS_KEY, "not an object"), id="accounts-not-an-object"),
    pytest.param(json.dumps(obj={ACCOUNTS_KEY: {}}), (ACCOUNTS_KEY, "empty"), id="accounts-empty"),
]

# D2 step 1 reads the file as UTF-8: a file that is not, and how its bytes would read if a refusal echoed them.
ASCII_ENCODING = "ascii"
#: Text the file holds, which its refusal must not repeat.
UNECHOED_TEXT = "sff-unechoed-4f9c"
#: A profile holding ``UNECHOED_TEXT`` then the byte 0xE9 (Latin-1's ``é``), which opens a three-byte UTF-8 sequence
#: that the closing quote does not continue.
NOT_UTF8_BYTES = b'{"accounts": {"dev": {"profile": "' + UNECHOED_TEXT.encode(encoding=ASCII_ENCODING) + b'\xe9"}}}'
#: The file's text, its invalid byte as Python's ``repr`` writes it, and that byte read as Latin-1.
ECHOES = (UNECHOED_TEXT, "\\xe9", LATIN_E_ACUTE)
#: The part of a refusal an echo is reported in, beside ``details``.
MESSAGE_PART = "message"


def entry_fields(
    *, account_id: Any = VALID_ACCOUNT_ID, profile: Any = VALID_PROFILE, region: Any = VALID_REGION
) -> dict[str, Any]:
    """An entry's object: the three fields (one left out when given ``ABSENT``) and a ``description``."""
    fields = {ACCOUNT_ID_KEY: account_id, PROFILE_KEY: profile, REGION_KEY: region, DESCRIPTION_KEY: DESCRIPTION}
    return {key: value for key, value in fields.items() if value is not ABSENT}


def accounts_text(*, entries: Sequence[tuple[str, Any]]) -> str:
    """The accounts file's JSON text: a ``_comment``, then ``accounts`` holding ``entries`` (name, value) in their
    order, written member by member so that a name may occur twice."""
    members = ", ".join(f"{json.dumps(obj=name)}: {json.dumps(obj=value)}" for name, value in entries)
    comment = f"{json.dumps(obj=COMMENT_KEY)}: {json.dumps(obj=COMMENT)}"
    accounts = f"{json.dumps(obj=ACCOUNTS_KEY)}: {{{members}}}"
    return f"{{{comment}, {accounts}}}"


def written_file(*, directory: Path, text: str) -> Path:
    """Write ``text`` as ``directory/aws_accounts.json`` and return its path, asserting the file exists."""
    path = directory / ACCOUNTS_FILE_NAME
    path.write_text(data=text, encoding=TEXT_ENCODING)
    assert path.is_file(), f"the test's accounts file {path} was not written"
    return path


def candidate_entry(*, field: str, value: Any) -> tuple[str, dict[str, Any]]:
    """The valid entry's name and object, with ``field`` set to ``value`` (for ``name``, the entry's key)."""
    if field == NAME_FIELD:
        return value, entry_fields()
    return VALID_NAME, entry_fields(**{field: value})


def expected_entry(*, name: str, fields: Mapping[str, Any]) -> AccountEntry:
    """The ``AccountEntry`` the loader returns for an accepted entry."""
    return AccountEntry(
        name=name, account_id=fields[ACCOUNT_ID_KEY], profile=fields[PROFILE_KEY], region=fields[REGION_KEY]
    )


def full_matches(*, field: str, value: Any) -> bool:
    """AC-1.3's acceptance: ``value`` is a string that full-matches the field's pattern."""
    return isinstance(value, str) and FIELD_PATTERNS[field].fullmatch(string=value) is not None


def message_without_path(*, error: BaseException, path: Path) -> str:
    """The refusal's message with the path taken out, asserting that the message names the path."""
    message = str(error)
    spellings = [spelling for spelling in (str(path), path.as_posix()) if spelling in message]
    assert spellings, f"the refusal {message!r} does not name the file {path}"
    return message.replace(spellings[0], "")


def assert_names(*, error: BaseException, remainder: str, label: str, value: str) -> None:
    """The message names ``value`` as D2's ``<label> '<value>'``, or with the value's ``repr``."""
    spellings = (f"{label} '{value}'", f"{label} {value!r}")
    assert any(spelling in remainder for spelling in spellings), (
        f"the refusal {str(error)!r} does not name the {label} {value!r}"
    )


def assert_names_defect(*, error: BaseException, path: Path, words: Sequence[str]) -> None:
    """AC-1.2: the message names the file and, besides the path, holds every one of ``words`` (case aside)."""
    remainder = message_without_path(error=error, path=path).lower()
    lacking = [word for word in words if word.lower() not in remainder]
    assert not lacking, f"the refusal {str(error)!r} does not name its defect: it lacks {lacking}"


def assert_names_entry_and_field(*, error: BaseException, path: Path, entry: str, field: str) -> None:
    """AC-1.3 and D2: the message names the file, the entry and the field, and the details hold all three."""
    remainder = message_without_path(error=error, path=path)
    assert_names(error=error, remainder=remainder, label="entry", value=entry)
    assert_names(error=error, remainder=remainder, label="field", value=field)
    details = getattr(error, DETAILS_ATTRIBUTE, None)
    assert isinstance(details, Mapping), f"the refusal's details are {details!r}, not a mapping"
    assert str(details.get(PATH_DETAIL)) in (str(path), path.as_posix()), f"details {details!r} lack the path {path}"
    assert details.get(ENTRY_DETAIL) == entry, f"details {details!r} lack the entry {entry!r}"
    assert details.get(FIELD_DETAIL) == field, f"details {details!r} lack the field {field!r}"


# AC-1.1


def test_valid_entries_come_back_in_file_order_with_their_values(tmp_path: Path) -> None:
    """Two entries, the second sorting first, come back as written; ``description`` and ``_comment`` are ignored."""
    text = accounts_text(
        entries=(
            ("zeta", entry_fields(account_id="111111111111", profile="Zeta.Profile_1", region="us-east-1")),
            ("alpha", entry_fields(account_id="222222222222", profile="alpha-profile", region="ap-southeast-2")),
        )
    )
    path = written_file(directory=tmp_path, text=text)
    assert load_accounts(path=path) == (
        AccountEntry(name="zeta", account_id="111111111111", profile="Zeta.Profile_1", region="us-east-1"),
        AccountEntry(name="alpha", account_id="222222222222", profile="alpha-profile", region="ap-southeast-2"),
    )


def test_the_default_file_is_the_repository_accounts_file() -> None:
    assert REPOSITORY_ACCOUNTS_FILE.is_file(), f"{REPOSITORY_ACCOUNTS_FILE} is missing"
    assert Path(ACCOUNTS_FILE).resolve() == REPOSITORY_ACCOUNTS_FILE, (
        f"ACCOUNTS_FILE is {ACCOUNTS_FILE}, not {REPOSITORY_ACCOUNTS_FILE}"
    )


def test_the_repository_accounts_file_loads_every_entry_in_file_order() -> None:
    """With no argument the loader reads ``config/aws_accounts.json``: one entry per key of its ``accounts``."""
    assert REPOSITORY_ACCOUNTS_FILE.is_file(), f"{REPOSITORY_ACCOUNTS_FILE} is missing"
    accounts = json.loads(s=REPOSITORY_ACCOUNTS_FILE.read_text(encoding=TEXT_ENCODING))[ACCOUNTS_KEY]
    assert accounts, f"{REPOSITORY_ACCOUNTS_FILE} holds no entry"
    assert load_accounts() == tuple(expected_entry(name=name, fields=fields) for name, fields in accounts.items())


# AC-1.2


def test_a_missing_file_is_refused_naming_it(tmp_path: Path) -> None:
    path = tmp_path / ACCOUNTS_FILE_NAME
    assert not path.exists(), f"{path} exists before the test"
    with pytest.raises(expected_exception=AccountsFileError) as refused:
        load_accounts(path=path)
    assert_names_defect(error=refused.value, path=path, words=("missing",))


@pytest.mark.parametrize(argnames=("text", "words"), argvalues=FILE_DEFECTS)
def test_a_file_level_defect_is_refused_naming_the_file_and_the_defect(
    text: str, words: Sequence[str], tmp_path: Path
) -> None:
    path = written_file(directory=tmp_path, text=text)
    with pytest.raises(expected_exception=AccountsFileError) as refused:
        load_accounts(path=path)
    assert_names_defect(error=refused.value, path=path, words=words)


def test_a_file_that_is_not_utf_8_is_refused_naming_it_without_echoing_its_bytes(tmp_path: Path) -> None:
    """The message names the file and ``UTF-8``, the details hold the path and no entry or field, and neither the
    message beside the path nor the details beside the path hold the file's text or its invalid byte."""
    with pytest.raises(expected_exception=UnicodeDecodeError):
        NOT_UTF8_BYTES.decode(encoding=TEXT_ENCODING)
    path = tmp_path / ACCOUNTS_FILE_NAME
    path.write_bytes(data=NOT_UTF8_BYTES)
    assert path.is_file(), f"the test's accounts file {path} was not written"
    with pytest.raises(expected_exception=AccountsFileError) as refused:
        load_accounts(path=path)
    assert_names_defect(error=refused.value, path=path, words=("utf-8",))
    details = getattr(refused.value, DETAILS_ATTRIBUTE, None)
    assert isinstance(details, Mapping), f"the refusal's details are {details!r}, not a mapping"
    assert str(details.get(PATH_DETAIL)) in (str(path), path.as_posix()), f"details {details!r} lack the path {path}"
    assert details.get(ENTRY_DETAIL) is None, f"details {details!r} name an entry"
    assert details.get(FIELD_DETAIL) is None, f"details {details!r} name a field"
    beside_the_path = {
        MESSAGE_PART: message_without_path(error=refused.value, path=path),
        DETAILS_ATTRIBUTE: repr({key: value for key, value in details.items() if key != PATH_DETAIL}),
    }
    echoed = [(where, echo) for where, text in beside_the_path.items() for echo in ECHOES if echo in text]
    assert not echoed, f"the refusal {str(refused.value)!r} with details {details!r} echoes the file: {echoed}"


def test_a_name_that_occurs_twice_is_refused_naming_it(tmp_path: Path) -> None:
    """The same name twice, apart and with different accounts, so that only the repetition is wrong."""
    text = accounts_text(
        entries=(
            (VALID_NAME, entry_fields(account_id="111111111111")),
            ("other", entry_fields(account_id="222222222222")),
            (VALID_NAME, entry_fields(account_id="333333333333")),
        )
    )
    path = written_file(directory=tmp_path, text=text)
    with pytest.raises(expected_exception=AccountsFileError) as refused:
        load_accounts(path=path)
    assert_names_defect(error=refused.value, path=path, words=("twice",))
    assert_names(
        error=refused.value,
        remainder=message_without_path(error=refused.value, path=path),
        label="entry",
        value=VALID_NAME,
    )


# AC-1.3


@pytest.mark.parametrize(argnames="field", argvalues=FIELDS)
@settings(deadline=None, max_examples=PROPERTY_EXAMPLES)
@given(data=st.data())
def test_a_field_is_accepted_exactly_when_it_full_matches_its_pattern(
    field: str, data: st.DataObject, tmp_path_factory: pytest.TempPathFactory
) -> None:
    value = data.draw(strategy=CANDIDATES[field], label=field)
    name, fields = candidate_entry(field=field, value=value)
    path = written_file(
        directory=tmp_path_factory.mktemp(basename=PROPERTY_DIRECTORY), text=accounts_text(entries=((name, fields),))
    )
    if full_matches(field=field, value=value):
        assert load_accounts(path=path) == (expected_entry(name=name, fields=fields),)
        return
    with pytest.raises(expected_exception=AccountsFileError) as refused:
        load_accounts(path=path)
    assert_names_entry_and_field(error=refused.value, path=path, entry=name, field=field)


@pytest.mark.parametrize(argnames=("field", "value"), argvalues=REFUSED_EXAMPLES)
def test_an_example_outside_its_pattern_is_refused_naming_entry_and_field(
    field: str, value: Any, tmp_path: Path
) -> None:
    assert not full_matches(field=field, value=value), f"the example {value!r} matches the {field} pattern"
    name, fields = candidate_entry(field=field, value=value)
    path = written_file(directory=tmp_path, text=accounts_text(entries=((name, fields),)))
    with pytest.raises(expected_exception=AccountsFileError) as refused:
        load_accounts(path=path)
    assert_names_entry_and_field(error=refused.value, path=path, entry=name, field=field)


@pytest.mark.parametrize(argnames=("field", "value"), argvalues=ACCEPTED_EXAMPLES)
def test_an_example_at_its_pattern_s_bounds_is_accepted(field: str, value: str, tmp_path: Path) -> None:
    assert full_matches(field=field, value=value), f"the example {value!r} does not match the {field} pattern"
    name, fields = candidate_entry(field=field, value=value)
    path = written_file(directory=tmp_path, text=accounts_text(entries=((name, fields),)))
    assert load_accounts(path=path) == (expected_entry(name=name, fields=fields),)


def test_an_entry_that_is_not_an_object_is_refused_naming_it(tmp_path: Path) -> None:
    """D2 step 2: an entry's value must be an object, else none of its fields is a string."""
    path = written_file(directory=tmp_path, text=accounts_text(entries=((VALID_NAME, "not an object"),)))
    with pytest.raises(expected_exception=AccountsFileError) as refused:
        load_accounts(path=path)
    assert_names(
        error=refused.value,
        remainder=message_without_path(error=refused.value, path=path),
        label="entry",
        value=VALID_NAME,
    )


# AC-1.4


def test_two_entries_sharing_an_account_and_a_region_are_refused_naming_both(tmp_path: Path) -> None:
    text = accounts_text(
        entries=(("build", entry_fields()), ("stage", entry_fields(profile="sff-stage"))),
    )
    path = written_file(directory=tmp_path, text=text)
    with pytest.raises(expected_exception=AccountsFileError) as refused:
        load_accounts(path=path)
    remainder = message_without_path(error=refused.value, path=path)
    for name in ("build", "stage"):
        assert f"'{name}'" in remainder, f"the refusal {str(refused.value)!r} does not name the entry {name!r}"


def test_one_account_in_two_regions_is_accepted(tmp_path: Path) -> None:
    text = accounts_text(
        entries=(("build", entry_fields(region="eu-central-1")), ("stage", entry_fields(region="us-east-1"))),
    )
    path = written_file(directory=tmp_path, text=text)
    assert load_accounts(path=path) == (
        AccountEntry(name="build", account_id=VALID_ACCOUNT_ID, profile=VALID_PROFILE, region="eu-central-1"),
        AccountEntry(name="stage", account_id=VALID_ACCOUNT_ID, profile=VALID_PROFILE, region="us-east-1"),
    )
