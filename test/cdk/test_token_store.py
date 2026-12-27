"""The token store (issue #99, design.md D6; requirements AC-5.1 to AC-5.4 and AC-8.6).

``cdk/token_store.py`` is given token files this module writes under pytest's temporary directories, git repositories
it creates there, and fake boto3 sessions. Proven: a token file that is missing, empty, more than one line, the
placeholder or not token-shaped is refused with a ``TokenFileError`` whose message is ``<path>: <reason>`` and whose
``details`` hold exactly that path and reason, nothing of the file's content in either, one example per refusal and
five distinct reasons; as a property over generated contents, a file is accepted exactly when its stripped content
full-matches the token pattern, the stripped token coming back, and a refused content occurs in neither the message
nor the details (AC-5.1). ``find_token_file`` prefers the checkout's own file, finds the main working tree's from a
linked worktree, returns the main working tree's path when neither tree holds one, and returns the checkout's own path
when git exits non-zero or cannot run (AC-5.1; DL-011, DL-012). ``store_token`` reads its token file before any AWS
call, refuses another account's identity before any Secrets Manager call (AC-5.2), writes nothing for an equal stored
value and puts the stripped token once for a different or absent one, returning the version id (AC-5.3), and raises
``TokenStoreError`` naming the code for any other error of the get or the put; neither the token nor the stored value
is in an error it raises or in a log record captured at DEBUG (AC-5.3, AC-5.4). The tracked template holds, as its one
line, the placeholder the store refuses (AC-8.6).

The two refusals of a file that cannot be decoded or read (AC-5.1, AC-5.4): a file that is not UTF-8 (a marker, then a
byte that starts no UTF-8 sequence) is refused with that reason, its bytes in no text of the refusal or of the store's
error, which carries no cause and no context, in no record captured at DEBUG, and with no AWS call; a directory at the
token file's path, which ``Path.read_text`` cannot open on POSIX or on Windows, is refused as a file that cannot be
read, naming the path and the OS's message and nothing the directory holds. No criterion words these two reasons, so
they are written here as ``cdk/token_store.py`` words them.

Oracles (Testing Strategy "Oracles"): the token pattern, the secret name, the token file's path within a working tree
and the template's path are written here as the criteria and the glossary spell them; nothing comes from
``cdk/settings.py``. A refusal names its reason when the reason holds the criterion's own word for it (``missing``,
``empty``, ``line``, ``placeholder``, ``match``). The one value read from the module under test is
``TOKEN_PLACEHOLDER``, whose phrase D6 leaves to the implementation: it must be one line, not token-shaped, and the
template's line.

Fakes (Testing Strategy "Fakes"): a fake session whose ``client(service_name=...)`` gives clients that note every
operation, in order, in one journal and answer from the test's script with a canned response or a
``botocore.exceptions.ClientError`` (never a client's modeled exception class, so the store reads the code from
``response["Error"]["Code"]``); every ``VersionId`` is UUID-shaped, and an operation the script holds no answer for
fails the test. The two git-failure examples replace ``subprocess.run`` on the ``subprocess`` module for the one call,
so D6's git call must look ``subprocess.run`` up when it runs. The token and the stored value are token-shaped
sentinels, no real token. No network, CLI or jsii; only local git runs, in repositories under ``tmp_path``. Nothing
here reads, writes or lists the repository's ``credentials/`` but its tracked template.

The property's files come from ``tmp_path_factory``: pytest gives a function-scoped ``tmp_path`` once per test, not
once per Hypothesis example. Its contents are drawn to occur in neither the path nor a reason: an example whose
content occurs in a message the file's path and the five example refusals' reasons could form is discarded, so a
content found in a refusal is the store's echo of it. Every test asserts that the file it hands the store exists, or,
for the missing-file refusal, that it does not.

Run: ``python scripts/run_tests.py test/cdk/test_token_store.py`` (needs git on PATH).
"""

from __future__ import annotations

import copy
import logging
import re
import string
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Union

import pytest
from botocore.exceptions import ClientError
from hypothesis import assume, given, settings
from hypothesis import strategies as st

from cdk.accounts import AccountEntry
from cdk.errors import AccountMismatchError, RunnerAppError, TokenFileError, TokenStoreError
from cdk.token_store import TOKEN_PLACEHOLDER, find_token_file, read_token, store_token

ROOT = Path(__file__).resolve().parents[2]
#: AC-8.6: the tracked template, the one file under the repository's ``credentials/`` this module reads.
TEMPLATE_FILE = ROOT / "credentials" / "codebuild-github-token.txt.template"

# Glossary "Token file": ``credentials/codebuild-github-token.txt`` of a working tree.
CREDENTIALS_DIRECTORY = "credentials"
TOKEN_FILE_BASENAME = "codebuild-github-token.txt"
TEXT_ENCODING = "utf-8"
LINE_END = "\n"
WINDOWS_LINE_END = "\r\n"

#: AC-5.1's token pattern, as the criterion writes it, and its two prefixes.
TOKEN_PATTERN = re.compile(r"^(github_pat_|ghp_)[A-Za-z0-9_]+$")
TOKEN_PREFIXES = ("github_pat_", "ghp_")

# D6: what a refusal's ``details`` hold.
DETAILS_ATTRIBUTE = "details"
PATH_DETAIL = "path"
REASON_DETAIL = "reason"
DETAIL_KEYS = frozenset((PATH_DETAIL, REASON_DETAIL))

# AC-5.1's refusals, and the criterion's own word for each, which the refusal's reason holds (case aside).
MISSING = "missing"
EMPTY = "empty"
MORE_THAN_ONE_LINE = "more than one line"
PLACEHOLDER = "the placeholder"
NOT_TOKEN_SHAPED = "not token-shaped"
REASON_WORDS = {
    MISSING: "missing",
    EMPTY: "empty",
    MORE_THAN_ONE_LINE: "line",
    PLACEHOLDER: "placeholder",
    NOT_TOKEN_SHAPED: "match",
}

#: Glossary "Token secret".
SECRET_NAME = "sff/codebuild/github-token"  # pragma: allowlist secret

# The AWS services and operations the store calls (D6), their parameters and response fields (D0.2), and the error
# codes the fakes answer with.
STS = "sts"
SECRETS_MANAGER = "secretsmanager"  # pragma: allowlist secret
GET_CALLER_IDENTITY = "get_caller_identity"
GET_SECRET_VALUE = "get_secret_value"  # pragma: allowlist secret
PUT_SECRET_VALUE = "put_secret_value"  # pragma: allowlist secret
GET_OPERATION_NAME = "GetSecretValue"
PUT_OPERATION_NAME = "PutSecretValue"
SECRET_ID = "SecretId"  # pragma: allowlist secret
SECRET_STRING = "SecretString"  # pragma: allowlist secret
FIELD_USER_ID = "UserId"
FIELD_ACCOUNT = "Account"
FIELD_ARN = "Arn"
FIELD_NAME = "Name"
FIELD_VERSION_ID = "VersionId"
FIELD_VERSION_STAGES = "VersionStages"
FIELD_ERROR = "Error"
FIELD_CODE = "Code"
FIELD_MESSAGE = "Message"
CURRENT_STAGE = "AWSCURRENT"
NOT_FOUND = "ResourceNotFoundException"
ACCESS_DENIED = "AccessDeniedException"
ENCRYPTION_FAILURE = "EncryptionFailure"

#: The entry the store runs for; its name and profile hold neither each other nor an account id.
ENTRY = AccountEntry(name="sandbox", account_id="123456789012", profile="factory-admin", region="eu-central-1")
OTHER_ACCOUNT_ID = "999999999999"

#: UUID-shaped version ids (Testing Strategy "Fakes"): the stored value's, and the one a put answers with.
STORED_VERSION_ID = "6f1c2d3e-4b5a-4c7d-8e9f-0a1b2c3d4e5f"
PUT_VERSION_ID = "9e8d7c6b-5a4f-4e3d-9c2b-1a0f9e8d7c6b"

#: AC-5.4's sentinels, token-shaped (``read_token`` accepts them) and no real token: the token file's token, and a
#: stored ``SecretString`` that differs from it.
TOKEN_SENTINEL = "github_pat_TokenFileSentinel_0000000000000000000000"
STORED_SENTINEL = "github_pat_StoredValueSentinel_00000000000000000000"
SENTINELS = (TOKEN_SENTINEL, STORED_SENTINEL)
#: The two tokens of the two-line refusal.
FIRST_LINE_TOKEN = "github_pat_FirstLineSentinel_000000000000000000000"
SECOND_LINE_TOKEN = "ghp_SecondLineSentinel_00000000"

# Local git, run as ``test/test_forge_support.py`` runs it: commits under a fixed identity, unsigned.
GIT = "git"
GIT_EXIT_OK = 0
GIT_TIMEOUT_SECONDS = 60
COMMIT_IDENTITY = (
    "-c",
    "user.name=Token Store Test",
    "-c",
    "user.email=token-store-test@example.invalid",
    "-c",
    "commit.gpgSign=false",
)
#: D6's git call: the common directory, whose parent is the main working tree.
GIT_COMMON_DIR_ARGUMENTS = ("rev-parse", "--path-format=absolute", "--git-common-dir")
GIT_NOT_A_REPOSITORY = 128
GIT_NOT_A_REPOSITORY_MESSAGE = "fatal: not a git repository (or any of the parent directories): .git\n"
# What the replaced ``subprocess.run`` reads of its call.
ARGV_KEYWORD = "args"
TEXT_KEYWORDS = ("text", "universal_newlines", "encoding", "errors")
RUN_ATTRIBUTE = "run"

# AC-5.1's property: its examples and its directory.
PROPERTY_EXAMPLES = 100
PROPERTY_DIRECTORY = "token-property"
EXAMPLES_DIRECTORY = "examples"


@dataclass(frozen=True)
class _Example:
    """One token file of AC-5.1's examples: the refusal it meets, and its text (``None``: no file)."""

    refusal: str
    text: Optional[str]


#: One example of each refusal, in D6's order; their reasons are the five a refusal may name.
MISSING_EXAMPLE = _Example(refusal=MISSING, text=None)
EMPTY_EXAMPLE = _Example(refusal=EMPTY, text="")
TWO_LINES_EXAMPLE = _Example(
    refusal=MORE_THAN_ONE_LINE, text=FIRST_LINE_TOKEN + LINE_END + SECOND_LINE_TOKEN + LINE_END
)
PLACEHOLDER_EXAMPLE = _Example(refusal=PLACEHOLDER, text=TOKEN_PLACEHOLDER + LINE_END)
OTHER_PREFIX_EXAMPLE = _Example(refusal=NOT_TOKEN_SHAPED, text="gho_OAuthAppTokenNotAccepted0" + LINE_END)
REPRESENTATIVE_EXAMPLES = (MISSING_EXAMPLE, EMPTY_EXAMPLE, TWO_LINES_EXAMPLE, PLACEHOLDER_EXAMPLE, OTHER_PREFIX_EXAMPLE)
#: A not-token-shaped file the store must refuse before any AWS call.
HYPHEN_TEXT = "github_pat_Holds-A-Hyphen" + LINE_END
EXAMPLES = (
    pytest.param(MISSING_EXAMPLE, id="missing"),
    pytest.param(EMPTY_EXAMPLE, id="empty"),
    pytest.param(_Example(refusal=EMPTY, text=" \t\r\n \n"), id="whitespace-only"),
    pytest.param(TWO_LINES_EXAMPLE, id="two-tokens-on-two-lines"),
    pytest.param(
        _Example(refusal=MORE_THAN_ONE_LINE, text=f"\n  {FIRST_LINE_TOKEN}\r\n\r\n{SECOND_LINE_TOKEN}  \n"),
        id="two-tokens-in-surrounding-whitespace",
    ),
    pytest.param(PLACEHOLDER_EXAMPLE, id="the-placeholder"),
    pytest.param(OTHER_PREFIX_EXAMPLE, id="another-prefix"),
    pytest.param(_Example(refusal=NOT_TOKEN_SHAPED, text=HYPHEN_TEXT), id="a-hyphen"),
    pytest.param(_Example(refusal=NOT_TOKEN_SHAPED, text="github_pat_Holds A_Space" + LINE_END), id="an-inner-space"),
    pytest.param(
        _Example(refusal=NOT_TOKEN_SHAPED, text="ghp_Holds\u00e9ANonAsciiLetter" + LINE_END), id="a-non-ascii-letter"
    ),
)

# The refusals of a file that cannot be decoded or read, whose reasons no criterion words: written here as
# ``cdk/token_store.py`` words them.
NOT_UTF8_REASON = "the file is not UTF-8 text"
UNREADABLE_REASON_PREFIX = "the file cannot be read: "
#: A token file that is not UTF-8: a marker a refusal must not echo, then a byte that starts no UTF-8 sequence.
NOT_UTF8_MARKER = "sentinel-not-a-token-"
ASCII = "ascii"
INVALID_UTF8_BYTE = b"\xff"
NOT_UTF8_BYTES = NOT_UTF8_MARKER.encode(encoding=ASCII) + INVALID_UTF8_BYTE
# The forms those bytes may take in a text: the marker, their ``repr``, and their decodings as Latin-1, as UTF-8 with
# replacement characters, and as UTF-8 with backslash escapes.
LATIN_1 = "latin-1"
REPLACE_ERRORS = "replace"
BACKSLASH_REPLACE_ERRORS = "backslashreplace"
NOT_UTF8_FORMS = (
    NOT_UTF8_MARKER,
    repr(NOT_UTF8_BYTES),
    NOT_UTF8_BYTES.decode(encoding=LATIN_1),
    NOT_UTF8_BYTES.decode(encoding=TEXT_ENCODING, errors=REPLACE_ERRORS),
    NOT_UTF8_BYTES.decode(encoding=TEXT_ENCODING, errors=BACKSLASH_REPLACE_ERRORS),
)
#: The file a directory at the token file's path holds; it holds the token-shaped ``TOKEN_SENTINEL``.
HELD_FILE_NAME = "held-by-the-directory.txt"

# AC-5.1's generated contents: up to three lines in surrounding whitespace. A line is a token (a prefix and token
# characters), a near miss (a token with one character no token holds inside it), another prefix's value, or any text
# without a line break; whether the content is token-shaped is decided by ``TOKEN_PATTERN`` alone, never by the line's
# kind. Every drawn line is at least six characters before stripping, so that a refused content rarely occurs in a
# path or a reason by chance.
TOKEN_CHARACTERS = string.ascii_letters + string.digits + "_"
#: Characters no token holds: punctuation, blanks inside a line, and non-ASCII letters and digits.
FOREIGN_CHARACTERS = "-.+/=:%&\"' \t\u00a0\u00e9\u0663\uff11"
#: Prefixes near the two a token starts with, and none.
NEAR_PREFIXES = ("gho_", "ghs_", "ghu_", "GHP_", "Github_pat_", "github-pat-", "github_pat", "ghp", "pat_", "")
#: The characters ``str.splitlines`` breaks a line at: a drawn line holds none, and lines are joined by one of
#: ``LINE_SEPARATORS``.
LINE_BREAKS = "\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"
LINE_SEPARATORS = ("\n", "\r\n", "\r")
SURROUNDING_WHITESPACE = " \t\r\n"
MAX_LINES = 3

TOKEN_TAILS = st.text(alphabet=TOKEN_CHARACTERS, min_size=6, max_size=40)
TOKEN_LINES = st.tuples(st.sampled_from(elements=TOKEN_PREFIXES), TOKEN_TAILS).map(pack="".join)
NEAR_MISS_LINES = st.tuples(
    st.sampled_from(elements=TOKEN_PREFIXES),
    TOKEN_TAILS,
    st.sampled_from(elements=FOREIGN_CHARACTERS),
    st.text(alphabet=TOKEN_CHARACTERS, min_size=1, max_size=20),
).map(pack="".join)
OTHER_PREFIX_LINES = st.tuples(st.sampled_from(elements=NEAR_PREFIXES), TOKEN_TAILS).map(pack="".join)
TEXT_LINES = st.text(
    alphabet=st.characters(codec=TEXT_ENCODING, exclude_characters=LINE_BREAKS), min_size=6, max_size=60
)
LINES = st.one_of(TOKEN_LINES, NEAR_MISS_LINES, OTHER_PREFIX_LINES, TEXT_LINES)


def _file_text(*, leading: str, lines: Sequence[str], separator: str, trailing: str) -> str:
    """A token file's text: ``lines`` joined by ``separator``, between ``leading`` and ``trailing`` whitespace."""
    return leading + separator.join(lines) + trailing


CONTENTS = st.builds(
    _file_text,
    leading=st.text(alphabet=SURROUNDING_WHITESPACE, max_size=3),
    lines=st.lists(elements=LINES, max_size=MAX_LINES),
    separator=st.sampled_from(elements=LINE_SEPARATORS),
    trailing=st.text(alphabet=SURROUNDING_WHITESPACE, max_size=3),
)


# ---------------------------------------------------------------------------------------------------------------------
# Token files and refusals (AC-5.1)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Refusal:
    """A ``read_token`` refusal: its message, and its details' path (as text) and reason."""

    message: str
    path_detail: str
    reason: str

    def texts(self) -> tuple[str, ...]:
        """Every text the refusal carries: its message and its details' two values."""
        return (self.message, self.path_detail, self.reason)


def _token_file(*, tree: Path, text: Optional[str]) -> Path:
    """``tree``'s token file, ``credentials/codebuild-github-token.txt``, holding ``text`` (``None``: no file); asserts
    that it exists, or, for ``None``, that it does not."""
    path = tree / CREDENTIALS_DIRECTORY / TOKEN_FILE_BASENAME
    if text is None:
        assert not path.exists(), f"{path} exists before the test"
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding=TEXT_ENCODING))
    assert path.is_file(), f"the test's token file {path} was not written"
    return path


def _spellings(*, path: Path) -> tuple[str, ...]:
    """The two ways a message may write ``path``: native and forward-slash."""
    return (str(path), path.as_posix())


def _refusal(*, path: Path) -> _Refusal:
    """``read_token(path=path)``'s refusal, asserting D6's form: a ``TokenFileError`` whose ``details`` hold exactly
    the path and a reason, and whose message is ``<path>: <reason>``."""
    with pytest.raises(expected_exception=TokenFileError) as refused:
        read_token(path=path)
    details = getattr(refused.value, DETAILS_ATTRIBUTE, None)
    assert isinstance(details, Mapping) and set(details) == DETAIL_KEYS, (
        f"the refusal's details are {details!r}, not exactly {sorted(DETAIL_KEYS)}"
    )
    path_detail = str(details[PATH_DETAIL])
    assert path_detail in _spellings(path=path), f"the refusal's details name the path {path_detail!r}, not {path}"
    reason = details[REASON_DETAIL]
    assert isinstance(reason, str) and reason.strip(), f"the refusal's details give the reason {reason!r}"
    message = str(refused.value)
    assert message == f"{path_detail}: {reason}", f"the refusal's message {message!r} is not '<path>: <reason>'"
    return _Refusal(message=message, path_detail=path_detail, reason=reason)


def _assert_a_phrase(*, placeholder: object) -> None:
    """D6: ``TOKEN_PLACEHOLDER`` is a plain phrase on one line, with no surrounding whitespace, and not token-shaped."""
    assert isinstance(placeholder, str) and placeholder.strip(), f"TOKEN_PLACEHOLDER is {placeholder!r}, no phrase"
    assert placeholder == placeholder.strip() and len(placeholder.splitlines()) == 1, (
        f"TOKEN_PLACEHOLDER {placeholder!r} is not one line without surrounding whitespace"
    )
    assert TOKEN_PATTERN.fullmatch(string=placeholder) is None, f"TOKEN_PLACEHOLDER {placeholder!r} is token-shaped"


def _representative_reasons(*, root: Path) -> dict[str, str]:
    """The reason of each refusal's representative example, each file in its own directory under ``root``."""
    _assert_a_phrase(placeholder=TOKEN_PLACEHOLDER)
    reasons: dict[str, str] = {}
    for index, example in enumerate(REPRESENTATIVE_EXAMPLES):
        path = _token_file(tree=root / f"example-{index}", text=example.text)
        reasons[example.refusal] = _refusal(path=path).reason
    return reasons


def _fragments(*, text: str) -> list[str]:
    """A file's content as a refusal could echo it: the stripped content and each of its stripped lines, empty ones
    aside."""
    stripped = text.strip()
    pieces = (stripped, *(line.strip() for line in stripped.splitlines()))
    return sorted({piece for piece in pieces if piece})


def _forms(*, fragment: str) -> tuple[str, str]:
    """``fragment`` as written, and as its ``repr`` writes it between the quotes."""
    return (fragment, repr(fragment)[1:-1])


def _leaked(*, fragments: Sequence[str], texts: Sequence[str]) -> list[str]:
    """The fragments one of ``texts`` holds, in either form."""
    return sorted(
        {
            fragment
            for fragment in fragments
            if any(form in text for form in _forms(fragment=fragment) for text in texts)
        }
    )


def _possible_messages(*, path: Path, reasons: Sequence[str]) -> list[str]:
    """Every ``<path>: <reason>`` message ``path`` and ``reasons`` form."""
    return [f"{spelling}: {reason}" for spelling in _spellings(path=path) for reason in reasons]


# AC-5.1


@pytest.mark.parametrize(argnames="example", argvalues=EXAMPLES)
def test_each_refusal_names_only_the_path_and_its_reason(example: _Example, tmp_path: Path) -> None:
    """A missing, empty or whitespace-only file, two tokens on two lines, the placeholder, and a value that is not
    token-shaped are each refused with a ``TokenFileError`` whose message is ``<path>: <reason>`` and whose details
    hold exactly that path and reason; the reason holds the criterion's word for the refusal, and nothing of the
    file's content is in the message or the details."""
    assert issubclass(TokenFileError, RunnerAppError), "TokenFileError is not a RunnerAppError (D1)"
    if example.refusal == PLACEHOLDER:
        _assert_a_phrase(placeholder=TOKEN_PLACEHOLDER)
    refusal = _refusal(path=_token_file(tree=tmp_path, text=example.text))
    word = REASON_WORDS[example.refusal]
    assert word in refusal.reason.lower(), f"the refusal's reason {refusal.reason!r} does not say {word!r}"
    leaked = _leaked(fragments=_fragments(text=example.text or ""), texts=refusal.texts())
    assert leaked == [], f"the refusal holds the file's content {leaked}: {refusal.texts()}"


def test_the_five_refusals_give_five_reasons(tmp_path: Path) -> None:
    """D6's five refusals, one example each, give five distinct reasons."""
    reasons = _representative_reasons(root=tmp_path)
    assert len(set(reasons.values())) == len(REPRESENTATIVE_EXAMPLES), f"the refusals share a reason: {reasons}"


@settings(deadline=None, max_examples=PROPERTY_EXAMPLES)
@given(text=CONTENTS)
def test_a_token_file_is_accepted_exactly_when_it_holds_one_token(
    text: str, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """A file whose stripped content full-matches the token pattern gives that stripped token; any other is refused in
    D6's form, and its content, drawn to occur in neither the path nor a reason, is in neither message nor details."""
    directory = tmp_path_factory.mktemp(basename=PROPERTY_DIRECTORY)
    path = _token_file(tree=directory, text=text)
    stripped = text.strip()
    if TOKEN_PATTERN.fullmatch(string=stripped) is not None:
        assert read_token(path=path) == stripped, f"read_token did not give the stripped token of {text!r}"
        return
    reasons = _representative_reasons(root=directory / EXAMPLES_DIRECTORY)
    fragments = _fragments(text=text)
    assume(not _leaked(fragments=fragments, texts=_possible_messages(path=path, reasons=list(reasons.values()))))
    refusal = _refusal(path=path)
    leaked = _leaked(fragments=fragments, texts=refusal.texts())
    assert leaked == [], f"the refusal of {text!r} holds its content {leaked}: {refusal.texts()}"


# AC-5.1, AC-5.4: a file that cannot be decoded or read


def _byte_token_file(*, tree: Path, data: bytes) -> Path:
    """``tree``'s token file, ``credentials/codebuild-github-token.txt``, holding the bytes ``data``; asserts that it
    did not exist before and holds ``data`` now."""
    path = tree / CREDENTIALS_DIRECTORY / TOKEN_FILE_BASENAME
    assert not path.exists(), f"{path} exists before the test"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)
    assert path.is_file() and path.read_bytes() == data, f"the test's token file {path} was not written"
    return path


def _error_texts(*, error: BaseException) -> list[str]:
    """Every text ``error`` carries: its message, its ``repr``, its details' ``repr``, and each key and value of its
    details."""
    details = getattr(error, DETAILS_ATTRIBUTE, None)
    texts = [str(error), repr(error), repr(details)]
    if isinstance(details, Mapping):
        texts.extend(str(part) for item in details.items() for part in item)
    return texts


def _record_texts(*, caplog: pytest.LogCaptureFixture) -> list[str]:
    """Every captured record's message, and the whole captured log text."""
    return [*(record.getMessage() for record in caplog.records), caplog.text]


def test_a_file_that_is_not_utf_8_is_refused_holding_none_of_its_bytes(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.1, AC-5.4: a token file whose bytes are a marker and then a byte that starts no UTF-8 sequence is refused
    in D6's form with the reason ``the file is not UTF-8 text``, by ``read_token`` and by ``store_token`` before any
    AWS call; the store's error carries no cause and no context (a ``UnicodeDecodeError`` holds the file's bytes), and
    neither the marker nor the bytes, in their ``repr`` or a decoding, are in a refusal's message, ``repr`` or
    details (every key and value), nor in any record captured at DEBUG."""
    caplog.set_level(level=logging.DEBUG)
    with pytest.raises(expected_exception=UnicodeDecodeError):
        NOT_UTF8_BYTES.decode(encoding=TEXT_ENCODING)
    path = _byte_token_file(tree=tmp_path, data=NOT_UTF8_BYTES)
    in_the_path = _leaked(fragments=NOT_UTF8_FORMS, texts=_spellings(path=path))
    assert in_the_path == [], f"the test's path {path} holds the file's bytes {in_the_path}"
    refusal = _refusal(path=path)
    session, journal = _fake_session(script=_script(get=_stored(value=STORED_SENTINEL), put=PUT_RESPONSE))
    with pytest.raises(expected_exception=TokenFileError) as refused:
        store_token(session=session, entry=ENTRY, token_path=path)
    assert journal == [], f"the store called AWS before its token file was refused: {journal}"
    texts = [*refusal.texts(), *_error_texts(error=refused.value), *_record_texts(caplog=caplog)]
    leaked = _leaked(fragments=NOT_UTF8_FORMS, texts=texts)
    assert leaked == [], f"a refusal or a captured record holds the file's bytes {leaked}: {texts}"
    chained = (refused.value.__cause__, refused.value.__context__)
    assert chained == (None, None), f"the store's refusal carries the cause and context {chained!r}"
    assert refusal.reason == NOT_UTF8_REASON, f"the refusal's reason is {refusal.reason!r}, not {NOT_UTF8_REASON!r}"
    assert str(refused.value) == refusal.message, (
        f"the store's refusal {str(refused.value)!r} is not read_token's {refusal.message!r}"
    )


def test_a_token_path_that_cannot_be_read_is_refused_naming_the_os_message(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.1, AC-5.4: a directory at the token file's path, which ``Path.read_text`` cannot open (an ``OSError`` that
    is no ``FileNotFoundError``: ``IsADirectoryError`` on POSIX, ``PermissionError`` on Windows), is refused in D6's
    form, naming the path, with the reason ``the file cannot be read: <the OS's message>``; the token-shaped sentinel
    the directory holds is in neither the refusal nor any record captured at DEBUG."""
    caplog.set_level(level=logging.DEBUG)
    path = tmp_path / CREDENTIALS_DIRECTORY / TOKEN_FILE_BASENAME
    path.mkdir(parents=True)
    held = path / HELD_FILE_NAME
    held.write_bytes(data=(TOKEN_SENTINEL + LINE_END).encode(encoding=TEXT_ENCODING))
    assert path.is_dir() and held.is_file(), f"the test's directory {path} or its file {held} was not made"
    with pytest.raises(expected_exception=OSError) as observed:
        path.read_text(encoding=TEXT_ENCODING)
    os_message = observed.value.strerror
    assert not isinstance(observed.value, FileNotFoundError) and isinstance(os_message, str) and os_message, (
        f"reading the directory {path} raised {observed.value!r}, not an OSError with a message other than not found"
    )
    refusal = _refusal(path=path)
    assert refusal.reason.startswith(UNREADABLE_REASON_PREFIX), (
        f"the refusal's reason {refusal.reason!r} does not start with {UNREADABLE_REASON_PREFIX!r}"
    )
    expected_reason = UNREADABLE_REASON_PREFIX + os_message
    assert refusal.reason == expected_reason, f"the refusal's reason is {refusal.reason!r}, not {expected_reason!r}"
    holding = [text for text in (*refusal.texts(), *_record_texts(caplog=caplog)) if TOKEN_SENTINEL in text]
    assert holding == [], f"a refusal or a captured record holds what the directory holds: {holding}"


# ---------------------------------------------------------------------------------------------------------------------
# Finding the token file (AC-5.1; DL-011, DL-012)
# ---------------------------------------------------------------------------------------------------------------------


def _git(*, arguments: Sequence[str], cwd: Path) -> None:
    """Runs local git in ``cwd``; any exit but 0 fails the test with git's stderr."""
    result = subprocess.run(
        args=[GIT, *arguments],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding=TEXT_ENCODING,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert result.returncode == GIT_EXIT_OK, (
        f"`git {' '.join(arguments)}` exited {result.returncode}: {result.stderr.strip()}"
    )


def _main_tree_and_linked_worktree(*, root: Path) -> tuple[Path, Path]:
    """A ``git init`` repository at ``root/main tree`` with one empty commit, and a worktree of it linked at
    ``root/linked tree`` (``git worktree add --detach``), as ``test/test_forge_support.py`` builds them."""
    main_tree = root / "main tree"
    main_tree.mkdir()
    _git(arguments=["init", "--quiet"], cwd=main_tree)
    _git(arguments=[*COMMIT_IDENTITY, "commit", "--allow-empty", "--quiet", "--message", "seed"], cwd=main_tree)
    linked_tree = root / "linked tree"
    _git(arguments=["worktree", "add", "--detach", "--quiet", str(linked_tree)], cwd=main_tree)
    assert linked_tree.is_dir(), f"git worktree add made no {linked_tree}"
    return main_tree, linked_tree


def _assert_token_file_of(*, found: object, tree: Path) -> None:
    """``found`` is ``tree``'s ``credentials/codebuild-github-token.txt``, whether or not that file exists."""
    assert isinstance(found, Path), f"find_token_file returned {found!r}, not a Path"
    assert found.parts[-2:] == (CREDENTIALS_DIRECTORY, TOKEN_FILE_BASENAME), (
        f"find_token_file returned {found}, not a {CREDENTIALS_DIRECTORY}/{TOKEN_FILE_BASENAME}"
    )
    working_tree = found.parent.parent
    assert working_tree.is_dir() and working_tree.samefile(other_path=tree), (
        f"find_token_file returned {found}, not the token file of {tree}"
    )


def test_the_checkout_s_own_token_file_is_preferred(tmp_path: Path) -> None:
    """D6: the main working tree finds its own token file; a linked worktree holding one finds its own, though the
    main working tree holds one too."""
    main_tree, linked_tree = _main_tree_and_linked_worktree(root=tmp_path)
    _token_file(tree=main_tree, text=TOKEN_SENTINEL + LINE_END)
    _token_file(tree=linked_tree, text=STORED_SENTINEL + LINE_END)
    _assert_token_file_of(found=find_token_file(checkout=main_tree), tree=main_tree)
    _assert_token_file_of(found=find_token_file(checkout=linked_tree), tree=linked_tree)


def test_a_linked_worktree_finds_the_main_working_tree_s_token_file(tmp_path: Path) -> None:
    """D6, DL-011: a linked worktree holding no token file finds the main working tree's."""
    main_tree, linked_tree = _main_tree_and_linked_worktree(root=tmp_path)
    _token_file(tree=main_tree, text=TOKEN_SENTINEL + LINE_END)
    _token_file(tree=linked_tree, text=None)
    _assert_token_file_of(found=find_token_file(checkout=linked_tree), tree=main_tree)


def test_with_no_token_file_the_main_working_tree_s_path_is_returned(tmp_path: Path) -> None:
    """D6, DL-012: with neither tree holding a token file, the linked worktree and the main working tree are both
    given the main working tree's path, the file the "missing" refusal then names."""
    main_tree, linked_tree = _main_tree_and_linked_worktree(root=tmp_path)
    _token_file(tree=main_tree, text=None)
    _token_file(tree=linked_tree, text=None)
    _assert_token_file_of(found=find_token_file(checkout=linked_tree), tree=main_tree)
    _assert_token_file_of(found=find_token_file(checkout=main_tree), tree=main_tree)


def _argv_of(*, positional: tuple[Any, ...], keywords: Mapping[str, Any]) -> list[str]:
    """The argv a ``subprocess.run`` call starts, each part as text; a command string fails the test."""
    given_argv = keywords.get(ARGV_KEYWORD, positional[0] if positional else None)
    assert given_argv is not None, "subprocess.run received no argv"
    assert not isinstance(given_argv, (str, bytes)), f"subprocess.run received a command string: {given_argv!r}"
    return [str(part) for part in given_argv]


def _git_exiting_128(*, calls: list[list[str]]) -> Callable[..., subprocess.CompletedProcess[Any]]:
    """A ``subprocess.run`` noting each argv in ``calls`` and answering as git outside a repository does: exit 128."""

    def run(*positional: Any, **keywords: Any) -> subprocess.CompletedProcess[Any]:
        argv = _argv_of(positional=positional, keywords=keywords)
        calls.append(argv)
        text_mode = any(keywords.get(keyword) for keyword in TEXT_KEYWORDS)
        stderr: Any = (
            GIT_NOT_A_REPOSITORY_MESSAGE if text_mode else GIT_NOT_A_REPOSITORY_MESSAGE.encode(encoding=TEXT_ENCODING)
        )
        stdout: Any = "" if text_mode else b""
        return subprocess.CompletedProcess(args=argv, returncode=GIT_NOT_A_REPOSITORY, stdout=stdout, stderr=stderr)

    return run


def _git_that_cannot_run(*, calls: list[list[str]]) -> Callable[..., subprocess.CompletedProcess[Any]]:
    """A ``subprocess.run`` noting each argv in ``calls`` and raising ``FileNotFoundError``, as a missing git does."""

    def run(*positional: Any, **keywords: Any) -> subprocess.CompletedProcess[Any]:
        argv = _argv_of(positional=positional, keywords=keywords)
        calls.append(argv)
        raise FileNotFoundError(f"the test's git cannot run: {argv}")

    return run


@pytest.mark.parametrize(
    argnames="failing_git",
    argvalues=(
        pytest.param(_git_exiting_128, id="git-exits-128"),
        pytest.param(_git_that_cannot_run, id="git-cannot-run"),
    ),
)
def test_without_git_the_checkout_s_own_path_is_returned(
    failing_git: Callable[..., Callable[..., subprocess.CompletedProcess[Any]]], tmp_path: Path
) -> None:
    """D6, DL-012: a checkout holding no token file, whose git call (``subprocess.run`` replaced) exits 128 or raises
    ``FileNotFoundError``, is given its own path; the replaced call received D6's ``rev-parse`` as a list."""
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    _token_file(tree=checkout, text=None)
    calls: list[list[str]] = []
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=subprocess, name=RUN_ATTRIBUTE, value=failing_git(calls=calls))
        found = find_token_file(checkout=checkout)
    _assert_token_file_of(found=found, tree=checkout)
    assert calls, "find_token_file ran no git call though the checkout holds no token file"
    lacking = [argument for argument in GIT_COMMON_DIR_ARGUMENTS if argument not in calls[0]]
    assert lacking == [], f"the git call {calls[0]} lacks {lacking}"


# ---------------------------------------------------------------------------------------------------------------------
# Storing the token (AC-5.2 to AC-5.4)
# ---------------------------------------------------------------------------------------------------------------------

#: What a fake client answers an operation with: a response, or the error it raises.
Answer = Union[dict[str, Any], ClientError]


@dataclass(frozen=True)
class _Operation:
    """One AWS operation a fake client received: its service, its name and its parameters."""

    service: str
    operation: str
    parameters: dict[str, Any]


class _FakeClient:
    """A boto3 client of ``service``: each operation is noted in ``journal`` and answered from ``answers``, a response
    (copied) or a ``ClientError`` (raised); an operation ``answers`` holds nothing for fails the test."""

    def __init__(self, *, service: str, journal: list[_Operation], answers: Mapping[str, Answer]) -> None:
        self._service = service
        self._journal = journal
        self._answers = answers

    def __getattr__(self, name: str) -> Callable[..., dict[str, Any]]:
        if name.startswith("_"):
            raise AttributeError(name)

        def operation(**parameters: Any) -> dict[str, Any]:
            return self._answer(operation=name, parameters=parameters)

        return operation

    def _answer(self, *, operation: str, parameters: dict[str, Any]) -> dict[str, Any]:
        self._journal.append(_Operation(service=self._service, operation=operation, parameters=dict(parameters)))
        assert operation in self._answers, (
            f"the store called {self._service} {operation}, which the test never scripted"
        )
        answer = self._answers[operation]
        if isinstance(answer, ClientError):
            raise answer
        return copy.deepcopy(answer)


class _FakeSession:
    """A boto3 session of the entry's profile and region: ``client(service_name=...)`` gives a ``_FakeClient`` of that
    service answering from ``script[service]``, every client noting in the one ``journal``."""

    def __init__(self, *, script: Mapping[str, Mapping[str, Answer]], journal: list[_Operation]) -> None:
        self.profile_name = ENTRY.profile
        self.region_name = ENTRY.region
        self._script = script
        self._journal = journal

    def client(self, service_name: str, **options: Any) -> _FakeClient:
        return _FakeClient(service=service_name, journal=self._journal, answers=self._script.get(service_name, {}))


def _identity(*, account_id: str) -> dict[str, Any]:
    """``get_caller_identity``'s answer naming ``account_id``."""
    return {
        FIELD_USER_ID: "AROAEXAMPLEOPERATOR:operator",
        FIELD_ACCOUNT: account_id,
        FIELD_ARN: f"arn:aws:sts::{account_id}:assumed-role/{ENTRY.profile}/operator",
    }


def _stored(*, value: str) -> dict[str, Any]:
    """``get_secret_value``'s answer: the token secret's current version holding ``value``."""
    return {
        FIELD_NAME: SECRET_NAME,
        FIELD_VERSION_ID: STORED_VERSION_ID,
        SECRET_STRING: value,
        FIELD_VERSION_STAGES: [CURRENT_STAGE],
    }


#: ``put_secret_value``'s answer: the new version, now carrying ``AWSCURRENT`` (D0.2).
PUT_RESPONSE = {FIELD_NAME: SECRET_NAME, FIELD_VERSION_ID: PUT_VERSION_ID, FIELD_VERSION_STAGES: [CURRENT_STAGE]}


def _client_error(*, code: str, operation_name: str) -> ClientError:
    """The ``ClientError`` botocore raises for ``code`` answering ``operation_name``."""
    return ClientError(
        error_response={FIELD_ERROR: {FIELD_CODE: code, FIELD_MESSAGE: f"The test answers {code}"}},
        operation_name=operation_name,
    )


def _script(
    *, get: Answer, put: Optional[Answer] = None, account_id: str = ENTRY.account_id
) -> dict[str, dict[str, Answer]]:
    """The fake session's answers: the identity of ``account_id``, the get's ``get``, and the put's ``put`` (``None``:
    no put is scripted)."""
    secrets_manager: dict[str, Answer] = {GET_SECRET_VALUE: get}
    if put is not None:
        secrets_manager[PUT_SECRET_VALUE] = put
    return {STS: {GET_CALLER_IDENTITY: _identity(account_id=account_id)}, SECRETS_MANAGER: secrets_manager}


def _fake_session(*, script: Mapping[str, Mapping[str, Answer]]) -> tuple[_FakeSession, list[_Operation]]:
    """A fake session answering from ``script``, and the journal its clients note every operation in."""
    journal: list[_Operation] = []
    return _FakeSession(script=script, journal=journal), journal


IDENTITY_CHECK = _Operation(service=STS, operation=GET_CALLER_IDENTITY, parameters={})
STORED_VALUE_READ = _Operation(service=SECRETS_MANAGER, operation=GET_SECRET_VALUE, parameters={SECRET_ID: SECRET_NAME})


def _token_write(*, token: str) -> _Operation:
    """D6 step 4's one write: ``put_secret_value`` of ``token`` on the token secret."""
    return _Operation(
        service=SECRETS_MANAGER, operation=PUT_SECRET_VALUE, parameters={SECRET_ID: SECRET_NAME, SECRET_STRING: token}
    )


def _assert_the_error_holds_no_sentinel(*, error: BaseException) -> None:
    """AC-5.4: neither the token nor the stored value is in the error's text, its ``repr`` or its details."""
    details = getattr(error, DETAILS_ATTRIBUTE, None)
    texts = (str(error), repr(error), repr(details))
    holding = [sentinel for sentinel in SENTINELS if any(sentinel in text for text in texts)]
    assert holding == [], f"the error's text or details hold {holding}: {texts}"


def _assert_no_record_holds_a_sentinel(*, caplog: pytest.LogCaptureFixture) -> None:
    """AC-5.4: no log record captured at DEBUG holds the token or the stored value."""
    holding = [
        f"{record.name} {record.levelname}"
        for record in caplog.records
        if any(sentinel in record.getMessage() for sentinel in SENTINELS)
    ]
    assert holding == [] and not [sentinel for sentinel in SENTINELS if sentinel in caplog.text], (
        f"captured log records hold the token or the stored value: {holding}"
    )


# AC-5.1, AC-5.2


def test_a_refused_token_file_stops_the_store_before_any_aws_call(tmp_path: Path) -> None:
    """D6 step 1: ``store_token`` reads its token file first; a value that is not token-shaped raises
    ``TokenFileError``, holding none of it, with no AWS operation recorded."""
    token_path = _token_file(tree=tmp_path, text=HYPHEN_TEXT)
    session, journal = _fake_session(script=_script(get=_stored(value=STORED_SENTINEL), put=PUT_RESPONSE))
    with pytest.raises(expected_exception=TokenFileError) as refused:
        store_token(session=session, entry=ENTRY, token_path=token_path)
    assert journal == [], f"the store called AWS before its token file was refused: {journal}"
    leaked = _leaked(fragments=_fragments(text=HYPHEN_TEXT), texts=(str(refused.value),))
    assert leaked == [], f"the refusal holds the file's content {leaked}"


def test_another_account_s_identity_is_refused_before_any_secrets_manager_call(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.2: an identity naming another account raises ``AccountMismatchError`` naming the entry, its profile and
    both account ids (D6), with only the identity check recorded; it holds neither sentinel, nor does any record."""
    assert issubclass(AccountMismatchError, RunnerAppError), "AccountMismatchError is not a RunnerAppError (D1)"
    caplog.set_level(level=logging.DEBUG)
    token_path = _token_file(tree=tmp_path, text=TOKEN_SENTINEL + LINE_END)
    session, journal = _fake_session(
        script=_script(get=_stored(value=STORED_SENTINEL), put=PUT_RESPONSE, account_id=OTHER_ACCOUNT_ID)
    )
    with pytest.raises(expected_exception=AccountMismatchError) as refused:
        store_token(session=session, entry=ENTRY, token_path=token_path)
    assert journal == [IDENTITY_CHECK], f"the store called more than the identity check: {journal}"
    message = str(refused.value)
    unnamed = [part for part in (ENTRY.name, ENTRY.profile, ENTRY.account_id, OTHER_ACCOUNT_ID) if part not in message]
    assert unnamed == [], f"the refusal {message!r} does not name {unnamed}"
    _assert_the_error_holds_no_sentinel(error=refused.value)
    _assert_no_record_holds_a_sentinel(caplog=caplog)


# AC-5.3, AC-5.4


def test_an_equal_stored_value_writes_nothing_and_returns_its_version(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.3: a stored value equal to the file's stripped token gives the get's version id, with the identity check
    and the get recorded and no put; no record holds the token (AC-5.4)."""
    caplog.set_level(level=logging.DEBUG)
    token_path = _token_file(tree=tmp_path, text=TOKEN_SENTINEL + LINE_END)
    session, journal = _fake_session(script=_script(get=_stored(value=TOKEN_SENTINEL), put=PUT_RESPONSE))
    version_id = store_token(session=session, entry=ENTRY, token_path=token_path)
    assert version_id == STORED_VERSION_ID, f"the store returned {version_id!r}, not the stored {STORED_VERSION_ID}"
    assert journal == [IDENTITY_CHECK, STORED_VALUE_READ], f"the store recorded {journal}"
    _assert_no_record_holds_a_sentinel(caplog=caplog)


@pytest.mark.parametrize(
    argnames=("absent", "text"),
    argvalues=(
        pytest.param(False, TOKEN_SENTINEL + LINE_END, id="a-different-value"),
        pytest.param(True, "  " + TOKEN_SENTINEL + WINDOWS_LINE_END, id="no-value-yet"),
    ),
)
def test_a_different_or_absent_value_is_put_once_and_its_version_returned(
    absent: bool, text: str, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.3: a stored value differing from the file's token, or a get answering ``ResourceNotFoundException``, gives
    exactly one put whose ``SecretString`` is the stripped token of a file ending in a line end, and the put's
    version id; the token is in no other recorded operation, and in no record (AC-5.4)."""
    caplog.set_level(level=logging.DEBUG)
    token_path = _token_file(tree=tmp_path, text=text)
    get = _client_error(code=NOT_FOUND, operation_name=GET_OPERATION_NAME) if absent else _stored(value=STORED_SENTINEL)
    session, journal = _fake_session(script=_script(get=get, put=PUT_RESPONSE))
    version_id = store_token(session=session, entry=ENTRY, token_path=token_path)
    assert version_id == PUT_VERSION_ID, f"the store returned {version_id!r}, not the put's {PUT_VERSION_ID}"
    expected = [IDENTITY_CHECK, STORED_VALUE_READ, _token_write(token=TOKEN_SENTINEL)]
    assert journal == expected, f"the store recorded {journal}, not {expected}"
    _assert_no_record_holds_a_sentinel(caplog=caplog)


@dataclass(frozen=True)
class _Failure:
    """A failing Secrets Manager call: the API operation that fails, its error code, and whether the put is reached."""

    operation_name: str
    code: str
    reaches_the_put: bool


@pytest.mark.parametrize(
    argnames="failure",
    argvalues=(
        pytest.param(
            _Failure(operation_name=GET_OPERATION_NAME, code=ACCESS_DENIED, reaches_the_put=False), id="the-get-fails"
        ),
        pytest.param(
            _Failure(operation_name=PUT_OPERATION_NAME, code=ENCRYPTION_FAILURE, reaches_the_put=True),
            id="the-put-fails",
        ),
    ),
)
def test_a_failing_get_or_put_raises_naming_its_code_and_neither_value(
    failure: _Failure, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.3, AC-5.4: a get answering a code other than ``ResourceNotFoundException`` raises ``TokenStoreError`` with
    no put; a put answering a ``ClientError`` after a differing stored value raises it too. Each names the entry and
    the code (D6); neither the token nor the stored value is in its text or details, nor in any record at DEBUG."""
    assert issubclass(TokenStoreError, RunnerAppError), "TokenStoreError is not a RunnerAppError (D1)"
    caplog.set_level(level=logging.DEBUG)
    token_path = _token_file(tree=tmp_path, text=TOKEN_SENTINEL + LINE_END)
    error = _client_error(code=failure.code, operation_name=failure.operation_name)
    script = (
        _script(get=_stored(value=STORED_SENTINEL), put=error)
        if failure.reaches_the_put
        else _script(get=error, put=PUT_RESPONSE)
    )
    session, journal = _fake_session(script=script)
    with pytest.raises(expected_exception=TokenStoreError) as refused:
        store_token(session=session, entry=ENTRY, token_path=token_path)
    expected = [
        IDENTITY_CHECK,
        STORED_VALUE_READ,
        *([_token_write(token=TOKEN_SENTINEL)] if failure.reaches_the_put else []),
    ]
    assert journal == expected, f"the store recorded {journal}, not {expected}"
    message = str(refused.value)
    unnamed = [part for part in (ENTRY.name, failure.code) if part not in message]
    assert unnamed == [], f"the error {message!r} does not name {unnamed}"
    _assert_the_error_holds_no_sentinel(error=refused.value)
    _assert_no_record_holds_a_sentinel(caplog=caplog)


# ---------------------------------------------------------------------------------------------------------------------
# The template (AC-8.6)
# ---------------------------------------------------------------------------------------------------------------------


def test_the_template_holds_the_placeholder_the_store_refuses(tmp_path: Path) -> None:
    """AC-8.6 (D6): ``credentials/codebuild-github-token.txt.template`` holds ``TOKEN_PLACEHOLDER`` as its one line, a
    phrase that is not token-shaped, and a token file copied from it is refused as the placeholder."""
    assert TEMPLATE_FILE.is_file(), f"the template {TEMPLATE_FILE.relative_to(ROOT).as_posix()} does not exist"
    template_text = TEMPLATE_FILE.read_text(encoding=TEXT_ENCODING)
    assert template_text.splitlines() == [TOKEN_PLACEHOLDER], (
        f"the template holds {template_text!r}, not TOKEN_PLACEHOLDER {TOKEN_PLACEHOLDER!r} as its one line"
    )
    _assert_a_phrase(placeholder=TOKEN_PLACEHOLDER)
    refusal = _refusal(path=_token_file(tree=tmp_path, text=template_text))
    word = REASON_WORDS[PLACEHOLDER]
    assert word in refusal.reason.lower(), f"the template's copy is refused for {refusal.reason!r}, not the {word}"
