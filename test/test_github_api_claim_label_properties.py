"""The Hypothesis properties of the claimer (issue #101, design.md D2 and § Correctness Properties P4; AC-1.5, UB-6) on
both copies of ``claim_label.py``, ``github_api/claim_label.py`` and ``gitlab_api/claim_label.py``.

A claimer id is, by this module's own alphabet and caps (never by the module's ``CLAIMER_ID_RE``), an ASCII letter or
digit followed by ASCII letters, digits, ``.``, ``_`` and ``-``; a host id holds at most ``HOST_CAP`` characters
(Linux's ``HOST_NAME_MAX``), a run id at most ``RUN_CAP`` (what GitHub's "100 characters or fewer" for a label
description leaves after ``host=``, `` run=`` and the host cap). Each property holds on each copy:

- for any valid host and run id, ``description_of(claimer=Claimer(host=h, run_id=r))`` is ``host=<h> run=<r>``, within
  GitHub's limit, and ``claimer_of`` reads it back as that claimer (P4's round trip); ``claimer_host`` and
  ``claimer_run`` accept each id as given;
- for any id holding a space, ``=``, a line break or a non-ASCII letter, or starting with ``.``, ``_`` or ``-`` (the
  empty id among the examples), ``claimer_host`` and ``claimer_run`` raise ``argparse.ArgumentTypeError`` and
  ``claimer_of`` reads a description naming it, as host or as run, as no claimer (``None``);
- for any host one character past the host cap, and any run id one past the run cap, the option's function raises
  ``argparse.ArgumentTypeError`` and ``claimer_of`` reads the description naming it as no claimer; a run id one past
  the run cap is still a host within the host cap.

Each copy is loaded by path inside the test body (``_load_by_path``) under its own ``sys.modules`` key, as
``test/test_github_api_comment_marker_properties.py`` loads ``comment_marker.py``; so while a copy is not written every
test of it fails on the assertion that names the file, never the collection. Each member is read after an
``assert hasattr(...)`` that names it (``_named``). ``claim_label.py`` imports neither wrapper package, so no test puts
the scripts directory on ``sys.path``.

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project (cross-wrapper
decision X1); the examples of the same functions are ``src/payload/test/test_github_api_claim_label.py``'s.

Run: ``python scripts/run_tests.py test/test_github_api_claim_label_properties.py`` (no network).
"""

from __future__ import annotations

import argparse
import importlib.util
import string
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "src" / "payload" / "scripts"
CLAIM_LABEL_FILE = "claim_label.py"
GITHUB_PACKAGE = "github_api"
GITLAB_PACKAGE = "gitlab_api"
PACKAGES = (GITHUB_PACKAGE, GITLAB_PACKAGE)
COPY_DESCRIPTION = "the claim label copy"

# The names D2 gives the module's members.
CLAIMER = "Claimer"
DESCRIPTION_OF = "description_of"
CLAIMER_OF = "claimer_of"
CLAIMER_HOST = "claimer_host"
CLAIMER_RUN = "claimer_run"

#: The claim label's description as D2 states it, ``host=<host> run=<run>``; this module's own literals.
HOST_KEY = "host="
RUN_KEY = " run="
DESCRIPTION_FORMAT = HOST_KEY + "{host}" + RUN_KEY + "{run}"
#: GitHub's limit for a label description: "100 characters or fewer" (docs.github.com/en/rest/issues/labels).
GITHUB_DESCRIPTION_LIMIT = 100
#: The host cap, Linux's ``HOST_NAME_MAX``: "On Linux, HOST_NAME_MAX is defined with the value 64"
#: (man7.org/linux/man-pages/man2/gethostname.2.html).
HOST_CAP = 64
#: The run cap: what remains of GitHub's limit after ``host=``, `` run=`` and the host cap.
RUN_CAP = GITHUB_DESCRIPTION_LIMIT - len(HOST_KEY) - len(RUN_KEY) - HOST_CAP

#: The first character of an id, then the characters of the rest (D2: ``[A-Za-z0-9][A-Za-z0-9._-]*``, ASCII only).
FIRST_CHARACTERS = string.ascii_letters + string.digits
LEADING_PUNCTUATION = (".", "_", "-")
LATER_CHARACTERS = FIRST_CHARACTERS + "".join(LEADING_PUNCTUATION)

#: Examples per property: each runs in microseconds, so the module runs in seconds.
EXAMPLES = 100


@dataclass(frozen=True)
class ClaimLabelCopy:
    """One copy of ``claim_label.py``: its file, the fixed ``sys.modules`` key it is loaded under by path, and what
    the assertion that names a missing file calls it."""

    path: Path
    module: str
    description: str


GITHUB_COPY = ClaimLabelCopy(
    path=SCRIPTS_DIR / GITHUB_PACKAGE / CLAIM_LABEL_FILE,
    module="github_claim_label_properties",
    description=COPY_DESCRIPTION,
)
GITLAB_COPY = ClaimLabelCopy(
    path=SCRIPTS_DIR / GITLAB_PACKAGE / CLAIM_LABEL_FILE,
    module="gitlab_claim_label_properties",
    description=COPY_DESCRIPTION,
)
CLAIM_LABEL_COPIES = (GITHUB_COPY, GITLAB_COPY)
ON_EACH_COPY = pytest.mark.parametrize(argnames="claim_copy", argvalues=CLAIM_LABEL_COPIES, ids=PACKAGES)

# --- strategies of ids, from this module's own alphabet and caps -----------------------------------------------------


def _ids_of_length(*, length: int) -> SearchStrategy[str]:
    """Valid ids of exactly ``length`` characters: a first character, then ``length - 1`` later characters."""
    return st.tuples(  # positional: st.tuples takes *args
        st.sampled_from(elements=FIRST_CHARACTERS),
        st.text(alphabet=LATER_CHARACTERS, min_size=length - 1, max_size=length - 1),
    ).map(pack="".join)


def _valid_ids(*, cap: int) -> SearchStrategy[str]:
    """Valid ids of one to ``cap`` characters, the cap itself among the drawn lengths."""
    return st.integers(min_value=1, max_value=cap).flatmap(expand=lambda length: _ids_of_length(length=length))


VALID_HOSTS = _valid_ids(cap=HOST_CAP)
VALID_RUNS = _valid_ids(cap=RUN_CAP)
#: Ids of valid characters one past each cap.
OVER_CAP_HOSTS = _ids_of_length(length=HOST_CAP + 1)
OVER_CAP_RUNS = _ids_of_length(length=RUN_CAP + 1)

SPACE = " "
EQUALS = "="
#: The line boundaries of ``str.splitlines`` (docs.python.org/3/library/stdtypes.html#str.splitlines) and CR LF.
LINE_BREAKS = ("\n", "\r", "\r\n", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")
#: Non-ASCII letters a pattern can take for ASCII ones: the four that ``[a-z]`` or ``[A-Z]`` match with
#: ``re.IGNORECASE`` ("'İ' (U+0130), 'ı' (U+0131), 'ſ' (U+017F), and 'K' (U+212A)", docs.python.org/3/library/re.html),
#: a full-width letter, and letters of other scripts.
NON_ASCII_LETTER_PIECES = ("\u0130", "\u0131", "\u017f", "\u212a", "\uff21", "\u00e9", "\u00df", "\u03b1", "\u044f")
NON_ASCII_LETTERS = st.sampled_from(elements=NON_ASCII_LETTER_PIECES) | st.characters(
    min_codepoint=0x80, categories=("L",)
)
BAD_CHARACTERS = st.sampled_from(elements=(SPACE, EQUALS) + LINE_BREAKS) | NON_ASCII_LETTERS
#: Ids holding a bad character: an empty or valid head, the character, a tail of later characters; within both caps,
#: so only the pattern refuses them.
IDS_WITH_A_BAD_CHARACTER = st.tuples(  # positional: st.tuples takes *args
    st.just(value="") | _valid_ids(cap=8),
    BAD_CHARACTERS,
    st.text(alphabet=LATER_CHARACTERS, max_size=8),
).map(pack="".join)
#: Ids starting with ``.``, ``_`` or ``-``, within both caps.
IDS_WITH_A_BAD_LEAD = st.tuples(  # positional: st.tuples takes *args
    st.sampled_from(elements=LEADING_PUNCTUATION),
    st.text(alphabet=LATER_CHARACTERS, max_size=RUN_CAP - 1),
).map(pack="".join)
PATTERN_INVALID_IDS = IDS_WITH_A_BAD_CHARACTER | IDS_WITH_A_BAD_LEAD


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


def _named(*, claim_copy: ClaimLabelCopy, name: str) -> Any:
    """The member ``name`` of the copy ``claim_copy``, loaded by path (``_load_by_path``); one it does not define fails
    the calling test on this assertion."""
    module = _load_by_path(path=claim_copy.path, name=claim_copy.module, description=claim_copy.description)
    assert hasattr(module, name), f"{claim_copy.path.relative_to(ROOT).as_posix()} defines no {name}"
    return getattr(module, name)


def _description(*, host: str, run_id: str) -> str:
    """The description naming ``host`` and ``run_id`` as D2 states it, built by this module."""
    return DESCRIPTION_FORMAT.format(host=host, run=run_id)


# --- P4: the round trip of a valid claimer ---------------------------------------------------------------------------


@ON_EACH_COPY
# The first example loads the copy; a deadline would time that one-time cost against the later examples and report it
# as unreliable timing, which is not what the property states.
@settings(deadline=None, max_examples=EXAMPLES)
@given(host=VALID_HOSTS, run_id=VALID_RUNS)
@example(host="a", run_id="0")
@example(host="ip-10-0-0-7.ec2.internal", run_id="3f2a9c1e")
@example(host="h" * HOST_CAP, run_id="r" * RUN_CAP)
@example(host="Z" + "._-" * ((HOST_CAP - 1) // 3), run_id="9" + "-_." * ((RUN_CAP - 1) // 3))
def test_a_valid_claimer_reads_back_from_its_description(claim_copy: ClaimLabelCopy, host: str, run_id: str) -> None:
    """P4 property: for any valid host and run id, ``description_of`` gives ``host=<host> run=<run>`` within GitHub's
    limit, and ``claimer_of`` reads that description back as the same claimer."""
    claimer_type = _named(claim_copy=claim_copy, name=CLAIMER)
    description_of = _named(claim_copy=claim_copy, name=DESCRIPTION_OF)
    claimer_of = _named(claim_copy=claim_copy, name=CLAIMER_OF)
    claimer = claimer_type(host=host, run_id=run_id)
    description = description_of(claimer=claimer)
    assert description == _description(host=host, run_id=run_id), f"description_of({claimer!r}) is {description!r}"
    assert len(description) <= GITHUB_DESCRIPTION_LIMIT, f"{description!r} is longer than GitHub's limit"
    read = claimer_of(description=description)
    assert read == claimer, f"claimer_of({description!r}) is {read!r}, not {claimer!r}"


@ON_EACH_COPY
# As for the property above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=EXAMPLES)
@given(host=VALID_HOSTS, run_id=VALID_RUNS)
@example(host="a", run_id="0")
@example(host="h" * HOST_CAP, run_id="r" * RUN_CAP)
def test_claimer_host_and_claimer_run_accept_a_valid_id_as_given(
    claim_copy: ClaimLabelCopy, host: str, run_id: str
) -> None:
    """P4 property: ``claimer_host`` accepts any valid host and ``claimer_run`` any valid run id, each answering the
    id as given, so the claimer a verb records is the one it was given."""
    claimer_host = _named(claim_copy=claim_copy, name=CLAIMER_HOST)
    claimer_run = _named(claim_copy=claim_copy, name=CLAIMER_RUN)
    accepted_host = claimer_host(host)  # positional: argparse passes the text positionally
    assert accepted_host == host, f"claimer_host({host!r}) is {accepted_host!r}"
    accepted_run = claimer_run(run_id)  # positional: argparse passes the text positionally
    assert accepted_run == run_id, f"claimer_run({run_id!r}) is {accepted_run!r}"


# --- P4, AC-1.5, UB-6: an invalid id is refused and read as no claimer -----------------------------------------------


@ON_EACH_COPY
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=EXAMPLES)
@given(bad=PATTERN_INVALID_IDS, host=VALID_HOSTS, run_id=VALID_RUNS)
@example(bad="", host="a", run_id="0")
@example(bad="build agent", host="a", run_id="0")
@example(bad="host=a", host="a", run_id="0")
@example(bad="abc\n", host="a", run_id="0")
@example(bad="a\r\nb", host="a", run_id="0")
@example(bad=".", host="a", run_id="0")
@example(bad="_a", host="a", run_id="0")
@example(bad="-a", host="a", run_id="0")
@example(bad="\u212a", host="a", run_id="0")
@example(bad="caf\u00e9", host="a", run_id="0")
def test_an_id_outside_the_pattern_is_refused_and_read_as_no_claimer(
    claim_copy: ClaimLabelCopy, bad: str, host: str, run_id: str
) -> None:
    """P4 property: for any id holding a space, ``=``, a line break or a non-ASCII letter, or starting with ``.``,
    ``_`` or ``-``, ``claimer_host`` and ``claimer_run`` raise ``argparse.ArgumentTypeError``, and ``claimer_of`` reads
    a description naming it as host, or as run id, as no claimer."""
    claimer_host = _named(claim_copy=claim_copy, name=CLAIMER_HOST)
    claimer_run = _named(claim_copy=claim_copy, name=CLAIMER_RUN)
    claimer_of = _named(claim_copy=claim_copy, name=CLAIMER_OF)
    with pytest.raises(argparse.ArgumentTypeError):
        claimer_host(bad)  # positional: argparse passes the text positionally
    with pytest.raises(argparse.ArgumentTypeError):
        claimer_run(bad)  # positional: argparse passes the text positionally
    as_host = _description(host=bad, run_id=run_id)
    assert claimer_of(description=as_host) is None, f"claimer_of({as_host!r}) names a claimer"
    as_run = _description(host=host, run_id=bad)
    assert claimer_of(description=as_run) is None, f"claimer_of({as_run!r}) names a claimer"


@ON_EACH_COPY
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=EXAMPLES)
@given(host=OVER_CAP_HOSTS, run_id=VALID_RUNS)
@example(host="h" * (HOST_CAP + 1), run_id="0")
def test_a_host_one_past_its_cap_is_refused_and_read_as_no_claimer(
    claim_copy: ClaimLabelCopy, host: str, run_id: str
) -> None:
    """P4 property: for any host of valid characters one past the host cap, ``claimer_host`` raises
    ``argparse.ArgumentTypeError`` and ``claimer_of`` reads a description naming it as no claimer."""
    claimer_host = _named(claim_copy=claim_copy, name=CLAIMER_HOST)
    claimer_of = _named(claim_copy=claim_copy, name=CLAIMER_OF)
    with pytest.raises(argparse.ArgumentTypeError):
        claimer_host(host)  # positional: argparse passes the text positionally
    description = _description(host=host, run_id=run_id)
    assert claimer_of(description=description) is None, f"claimer_of({description!r}) names a claimer"


@ON_EACH_COPY
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None, max_examples=EXAMPLES)
@given(host=VALID_HOSTS, run_id=OVER_CAP_RUNS)
@example(host="a", run_id="r" * (RUN_CAP + 1))
def test_a_run_id_one_past_its_cap_is_refused_and_read_as_no_claimer(
    claim_copy: ClaimLabelCopy, host: str, run_id: str
) -> None:
    """P4 property: for any run id of valid characters one past the run cap, ``claimer_run`` raises
    ``argparse.ArgumentTypeError`` and ``claimer_of`` reads a description naming it as no claimer; the same id is a
    host within the host cap, which ``claimer_host`` accepts as given."""
    claimer_run = _named(claim_copy=claim_copy, name=CLAIMER_RUN)
    claimer_host = _named(claim_copy=claim_copy, name=CLAIMER_HOST)
    claimer_of = _named(claim_copy=claim_copy, name=CLAIMER_OF)
    with pytest.raises(argparse.ArgumentTypeError):
        claimer_run(run_id)  # positional: argparse passes the text positionally
    description = _description(host=host, run_id=run_id)
    assert claimer_of(description=description) is None, f"claimer_of({description!r}) names a claimer"
    accepted_host = claimer_host(run_id)  # positional: argparse passes the text positionally
    assert accepted_host == run_id, f"claimer_host({run_id!r}) is {accepted_host!r}"
