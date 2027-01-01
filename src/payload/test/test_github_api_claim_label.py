"""The claimer and the claim label's texts of issue #101: ``claim_label.py``, shipped as one text in both wrapper
packages (design.md D2, D7; AC-1.5, AC-3.6, UB-5, UB-6).

What is pinned, on each copy, ``github_api/claim_label.py`` and ``gitlab_api/claim_label.py``:

- the two copies are byte-identical, and neither imports either wrapper package or anything relative (D2, as
  ``test_github_api_comment_marker.py`` pins ``comment_marker.py``);
- ``CLAIM_LABEL_PREFIX`` is ``sff-claim-``, the literal the steward's own copy is pinned to as well (AC-3.6), and
  ``CLAIM_RUN_DEFAULT`` is ``unnamed``, a run id ``claimer_run`` accepts (D2);
- ``Claimer`` is a frozen dataclass of ``host`` and ``run_id``; ``description_of(claimer=...)`` is the literal
  ``host=<host> run=<run>``, ``claimer_of(description=...)`` reads each literal description back as the claimer it
  names, and ``claimer_of(description=description_of(claimer=c)) == c`` for every example claimer (D2);
- the host cap is Linux's ``HOST_NAME_MAX``, 64 ("On Linux, HOST_NAME_MAX is defined with the value 64",
  man7.org/linux/man-pages/man2/gethostname.2.html), the run cap what remains of GitHub's limit on a label description
  ("Must be 100 characters or fewer.", docs.github.com/en/rest/issues/labels) after ``host=``, `` run=`` and the host
  cap, 26; a description at both caps is at most 100 characters (D2);
- ``claimer_of`` answers ``None`` for a description outside ``CLAIM_DESCRIPTION_RE`` and for one naming an id over its
  cap (D2);
- ``claimer_host`` and ``claimer_run`` give back an id they accept as given, and raise ``argparse.ArgumentTypeError``
  for a value outside ``[A-Za-z0-9][A-Za-z0-9._-]*`` (ASCII only) or past their option's cap, so the parser exits 2
  naming the option (AC-1.5, UB-6); each is called as argparse calls a ``type`` function (``_as_argparse_calls``);
- ``CLAIM_RECORD_FORMAT`` is ``Claimed for host {host}, run {run}; claim label {label}.``; a record formatted from it
  is the literal record, one line, which the steward's ``CLAIM_STARTED_RE`` does not match (UB-5) while it matches the
  steward's own ``claim-started`` line, and which its package's ``comment_marker.marked_text`` marks with the comment
  marker once (UB-6);
- ``issue_of_label(name=...)`` is the issue number of a whole claim label's name, ``sff-claim-`` then a number in ASCII
  digits without a leading zero, as an ``int``, and ``None`` for every other name (issue #191 design.md C3, UB-4).

Each copy, its package's ``comment_marker.py`` and the steward are loaded by path from inside each test body
(``_load_by_path``), registered in ``sys.modules`` under this module's own keys before they run, as
``test_github_api_comment_marker.py`` loads its copies, so while a copy is not written every test fails on the
assertion naming it, never the collection; every member is read after an ``assert hasattr`` naming it. Every expected
value is this module's own literal, never computed by the code under test. Like every suite under
``src/payload/test/``, this module is pytest-only; the Hypothesis property of the same functions (P4) is
``test/test_github_api_claim_label_properties.py``'s.

Run: ``python scripts/run_tests.py src/payload/test/test_github_api_claim_label.py`` (no network).
"""

from __future__ import annotations

import argparse
import ast
import dataclasses
import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, List, Optional

import pytest

PAYLOAD_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PAYLOAD_DIR / "scripts"
GITHUB_PACKAGE = "github_api"
GITLAB_PACKAGE = "gitlab_api"
#: The two wrapper packages, neither of which the claim label module may import (D2): each project installs one.
OWN_PACKAGES = (GITHUB_PACKAGE, GITLAB_PACKAGE)
CLAIM_LABEL_FILE = "claim_label.py"
MARKER_FILE = "comment_marker.py"
MODULE_SEPARATOR = "."
SOURCE_ENCODING = "utf-8"
COPY_DESCRIPTION = "the claim label copy"
MARKER_DESCRIPTION = "the comment marker copy"
STEWARD_FILE = SCRIPTS_DIR / "merge_steward.py"
STEWARD_MODULE = "merge_steward_claim_label_under_test"
STEWARD_DESCRIPTION = "the merge steward"


@dataclass(frozen=True)
class ClaimLabelCopy:
    """One copy of ``claim_label.py`` and its package's ``comment_marker.py``: each file and the fixed ``sys.modules``
    key it is loaded under by path."""

    path: Path
    module: str
    marker_path: Path
    marker_module: str


GITHUB_COPY = ClaimLabelCopy(
    path=SCRIPTS_DIR / GITHUB_PACKAGE / CLAIM_LABEL_FILE,
    module="github_claim_label_under_test",
    marker_path=SCRIPTS_DIR / GITHUB_PACKAGE / MARKER_FILE,
    marker_module="github_comment_marker_for_claim_label_under_test",
)
GITLAB_COPY = ClaimLabelCopy(
    path=SCRIPTS_DIR / GITLAB_PACKAGE / CLAIM_LABEL_FILE,
    module="gitlab_claim_label_under_test",
    marker_path=SCRIPTS_DIR / GITLAB_PACKAGE / MARKER_FILE,
    marker_module="gitlab_comment_marker_for_claim_label_under_test",
)
CLAIM_LABEL_COPIES = (GITHUB_COPY, GITLAB_COPY)
ON_EACH_COPY = pytest.mark.parametrize(argnames="label_copy", argvalues=CLAIM_LABEL_COPIES, ids=OWN_PACKAGES)

# The names D2 gives the module's members, and the members of the steward and the comment marker this module reads.
MEMBER_CLAIM_LABEL_PREFIX = "CLAIM_LABEL_PREFIX"
MEMBER_CLAIM_RUN_DEFAULT = "CLAIM_RUN_DEFAULT"
MEMBER_CLAIM_RECORD_FORMAT = "CLAIM_RECORD_FORMAT"
MEMBER_HOST_MAX_LENGTH = "CLAIMER_HOST_MAX_LENGTH"
MEMBER_RUN_MAX_LENGTH = "CLAIMER_RUN_MAX_LENGTH"
MEMBER_CLAIMER = "Claimer"
MEMBER_DESCRIPTION_OF = "description_of"
MEMBER_CLAIMER_OF = "claimer_of"
MEMBER_CLAIMER_HOST = "claimer_host"
MEMBER_CLAIMER_RUN = "claimer_run"
#: The claim label's name reader issue #191 adds (design.md C3).
MEMBER_ISSUE_OF_LABEL = "issue_of_label"
MEMBER_CLAIM_STARTED_RE = "CLAIM_STARTED_RE"
MEMBER_MARKED_TEXT = "marked_text"
#: The fields of ``Claimer``, in their order (D2).
CLAIMER_FIELDS = ("host", "run_id")
FIELD_HOST = "host"

# The texts D2 fixes, as this module writes them.
CLAIM_LABEL_PREFIX_LITERAL = "sff-claim-"
CLAIM_RUN_DEFAULT_LITERAL = "unnamed"
CLAIM_RECORD_FORMAT_LITERAL = "Claimed for host {host}, run {run}; claim label {label}."
MARKER_LITERAL = "<!-- software-factory-framework -->"
#: What ``marked_text`` puts between a text and the comment marker (issue #97 D1): two line feeds.
MARKED_SEPARATOR = "\n\n"
LINE_FEED = "\n"
#: GitHub's limit on a label description: "Must be 100 characters or fewer." (docs.github.com/en/rest/issues/labels).
GITHUB_LABEL_DESCRIPTION_LIMIT = 100
#: Linux's ``HOST_NAME_MAX``: "On Linux, HOST_NAME_MAX is defined with the value 64" (gethostname(2)).
HOST_CAP = 64
#: What remains of GitHub's 100 after ``host=`` (5), `` run=`` (5) and the host cap (64): 26 (D2).
RUN_CAP = 26
#: The steward's own claim-started line, as ``test_merge_steward.py`` writes it, which ``CLAIM_STARTED_RE`` matches.
STEWARD_CLAIM_STARTED_LINE = "merge-steward: claim-started 2026-10-26T08:00:00Z"

# Ids of the examples: a host as ``socket.gethostname`` gives one, a registry run id (``sid[:8]``), the ids at and
# one past each cap, and the steward's own words.
HOST = "ci-host-1"
RUN = "a1b2c3d4"
DOTTED_HOST = "build.example.internal"
STEWARD_HOST = "merge-steward"
STEWARD_RUN = "claim-started"
HOST_AT_CAP = "h" * HOST_CAP
HOST_OVER_CAP = "h" * (HOST_CAP + 1)
RUN_AT_CAP = "r" * RUN_CAP
RUN_OVER_CAP = "r" * (RUN_CAP + 1)


@dataclass(frozen=True)
class TextExample:
    """A text an example hands the module: an id or a label description."""

    label: str
    text: str


@dataclass(frozen=True)
class DescriptionExample:
    """A claimer, by its host and run id, and its literal label description ``host=<host> run=<run>``."""

    label: str
    host: str
    run_id: str
    description: str


@dataclass(frozen=True)
class RecordExample:
    """A claimer, the claim label's name and the literal claim record comment ``CLAIM_RECORD_FORMAT`` makes of them."""

    label: str
    host: str
    run: str
    claim_label: str
    record: str


@dataclass(frozen=True)
class LabelNameExample:
    """A label's name and the issue number ``issue_of_label`` reads from it: ``None`` for a name that is no claim
    label's."""

    label: str
    name: str
    number: Optional[int]


#: The claimers whose descriptions are longest, at the host cap, the run cap or both: GitHub's limit holds for each
#: (D2).
AT_THE_CAPS = (
    DescriptionExample(
        label="both-at-their-caps",
        host=HOST_AT_CAP,
        run_id=RUN_AT_CAP,
        description=f"host={HOST_AT_CAP} run={RUN_AT_CAP}",
    ),
    DescriptionExample(
        label="the-host-at-its-cap", host=HOST_AT_CAP, run_id="1", description=f"host={HOST_AT_CAP} run=1"
    ),
    DescriptionExample(label="the-run-at-its-cap", host="1", run_id=RUN_AT_CAP, description=f"host=1 run={RUN_AT_CAP}"),
)

#: Claimers and their literal descriptions (D2), those at the caps among them.
DESCRIBED = (
    DescriptionExample(
        label="a-host-and-a-registry-run-id", host=HOST, run_id=RUN, description="host=ci-host-1 run=a1b2c3d4"
    ),
    DescriptionExample(
        label="a-dotted-host-and-the-default-run",
        host=DOTTED_HOST,
        run_id=CLAIM_RUN_DEFAULT_LITERAL,
        description="host=build.example.internal run=unnamed",
    ),
    DescriptionExample(label="the-shortest-ids", host="h", run_id="0", description="host=h run=0"),
    DescriptionExample(
        label="upper-case-an-underscore-and-hyphens",
        host="WIN_BUILD-07",
        run_id="forge-run-3",
        description="host=WIN_BUILD-07 run=forge-run-3",
    ),
    DescriptionExample(label="ids-ending-in-a-dot-and-a-hyphen", host="x.", run_id="y-", description="host=x. run=y-"),
    DescriptionExample(
        label="the-steward-s-words",
        host=STEWARD_HOST,
        run_id=STEWARD_RUN,
        description="host=merge-steward run=claim-started",
    ),
    *AT_THE_CAPS,
)

#: Descriptions outside ``CLAIM_DESCRIPTION_RE``, or naming an id over its cap: no claimer (D2).
NOT_DESCRIPTIONS = (
    TextExample(label="empty", text=""),
    TextExample(label="a-plain-sentence", text="Claimed by the fleet."),
    TextExample(label="no-run", text="host=ci-host-1"),
    TextExample(label="no-host", text="run=a1b2c3d4"),
    TextExample(label="run-before-host", text="run=a1b2c3d4 host=ci-host-1"),
    TextExample(label="a-leading-space", text=" host=ci-host-1 run=a1b2c3d4"),
    TextExample(label="a-trailing-space", text="host=ci-host-1 run=a1b2c3d4 "),
    TextExample(label="two-spaces", text="host=ci-host-1  run=a1b2c3d4"),
    TextExample(label="a-tab-between", text="host=ci-host-1\trun=a1b2c3d4"),
    TextExample(label="a-no-break-space-between", text="host=ci-host-1\u00a0run=a1b2c3d4"),
    TextExample(label="a-line-feed-between", text="host=ci-host-1\nrun=a1b2c3d4"),
    TextExample(label="a-trailing-line-feed", text="host=ci-host-1 run=a1b2c3d4\n"),
    TextExample(label="an-empty-host", text="host= run=a1b2c3d4"),
    TextExample(label="an-empty-run", text="host=ci-host-1 run="),
    TextExample(label="a-space-in-the-host", text="host=ci host run=a1b2c3d4"),
    TextExample(label="a-space-in-the-run", text="host=ci-host-1 run=a1 b2"),
    TextExample(label="an-equals-sign-in-the-host", text="host=ci=host run=a1b2c3d4"),
    TextExample(label="a-host-leading-with-a-dot", text="host=.ci run=a1b2c3d4"),
    TextExample(label="a-host-leading-with-an-underscore", text="host=_ci run=a1b2c3d4"),
    TextExample(label="a-run-leading-with-a-hyphen", text="host=ci-host-1 run=-a1"),
    TextExample(label="a-non-ascii-host", text="host=Gr\u00fc\u00dfe run=a1b2c3d4"),
    TextExample(label="an-arabic-indic-run", text="host=ci-host-1 run=\u0661\u0662"),
    TextExample(label="a-capitalised-key", text="Host=ci-host-1 run=a1b2c3d4"),
    TextExample(label="text-after-the-run", text="host=ci-host-1 run=a1b2c3d4 extra"),
    TextExample(label="a-second-run", text="host=ci-host-1 run=a1b2c3d4 run=b2"),
    TextExample(label="a-host-over-its-cap", text=f"host={HOST_OVER_CAP} run=a1b2c3d4"),
    TextExample(label="a-run-over-its-cap", text=f"host=ci-host-1 run={RUN_OVER_CAP}"),
    TextExample(label="a-host-at-its-cap-and-a-run-over-its-cap", text=f"host={HOST_AT_CAP} run={RUN_OVER_CAP}"),
)

#: Values outside ``[A-Za-z0-9][A-Za-z0-9._-]*`` (ASCII only), which neither ``--host`` nor ``--run-id`` takes (D2).
NOT_IDS = (
    TextExample(label="empty", text=""),
    TextExample(label="a-space", text=" "),
    TextExample(label="a-leading-space", text=" ci"),
    TextExample(label="a-trailing-space", text="ci "),
    TextExample(label="an-inner-space", text="ci host"),
    TextExample(label="an-equals-sign", text="ci=host"),
    TextExample(label="an-inner-line-feed", text="ci\nhost"),
    TextExample(label="a-trailing-line-feed", text="ci-host\n"),
    TextExample(label="a-trailing-carriage-return", text="ci-host\r"),
    TextExample(label="a-tab", text="ci\thost"),
    TextExample(label="a-no-break-space", text="ci\u00a0host"),
    TextExample(label="a-leading-dot", text=".ci"),
    TextExample(label="a-leading-underscore", text="_ci"),
    TextExample(label="a-leading-hyphen", text="-ci"),
    TextExample(label="a-colon", text="ci:host"),
    TextExample(label="a-slash", text="ci/host"),
    TextExample(label="a-comma", text="ci,host"),
    TextExample(label="a-semicolon", text="ci;host"),
    TextExample(label="non-ascii-letters", text="Gr\u00fc\u00dfe"),
    TextExample(label="arabic-indic-digits", text="\u0661\u0662"),
    TextExample(label="the-kelvin-sign", text="\u212a"),
    TextExample(label="fullwidth-letters", text="\uff21\uff22"),
    TextExample(label="a-steward-line", text="merge-steward: claim-started"),
    TextExample(label="an-html-comment", text="<!--x-->"),
)

#: Hosts ``--host`` and ``--claim-host`` take, the host cap's longest among them (D2).
HOSTS = (
    TextExample(label="a-host", text=HOST),
    TextExample(label="one-letter", text="h"),
    TextExample(label="one-digit", text="0"),
    TextExample(label="dotted", text=DOTTED_HOST),
    TextExample(label="upper-case-and-an-underscore", text="WIN_BUILD-07"),
    TextExample(label="a-trailing-dot", text="x."),
    TextExample(label="two-dots", text="a..b"),
    TextExample(label="the-steward-s-name", text=STEWARD_HOST),
    TextExample(label="at-the-host-cap", text=HOST_AT_CAP),
    TextExample(label="past-the-run-cap", text=RUN_OVER_CAP),
)

#: Run ids ``--run-id`` takes, the run cap's longest among them (D2).
RUNS = (
    TextExample(label="a-registry-run-id", text=RUN),
    TextExample(label="the-default-run", text=CLAIM_RUN_DEFAULT_LITERAL),
    TextExample(label="one-digit", text="0"),
    TextExample(label="hyphens", text="forge-run-3"),
    TextExample(label="a-trailing-hyphen", text="y-"),
    TextExample(label="dots", text="1.2.3"),
    TextExample(label="the-steward-s-word", text=STEWARD_RUN),
    TextExample(label="at-the-run-cap", text=RUN_AT_CAP),
)

#: Values ``--host`` refuses: every non-id and a host past its cap (D2).
NOT_HOSTS = (*NOT_IDS, TextExample(label="past-the-host-cap", text=HOST_OVER_CAP))

#: Values ``--run-id`` refuses: every non-id, a run past its cap and a host at the host cap (D2).
NOT_RUNS = (
    *NOT_IDS,
    TextExample(label="past-the-run-cap", text=RUN_OVER_CAP),
    TextExample(label="at-the-host-cap", text=HOST_AT_CAP),
)

#: Claim record comments: the claimer, the claim label's name and the literal record (D2).
RECORDS = (
    RecordExample(
        label="a-host-and-a-registry-run-id",
        host=HOST,
        run=RUN,
        claim_label="sff-claim-101",
        record="Claimed for host ci-host-1, run a1b2c3d4; claim label sff-claim-101.",
    ),
    RecordExample(
        label="the-default-run",
        host=DOTTED_HOST,
        run=CLAIM_RUN_DEFAULT_LITERAL,
        claim_label="sff-claim-7",
        record="Claimed for host build.example.internal, run unnamed; claim label sff-claim-7.",
    ),
    RecordExample(
        label="the-steward-s-words",
        host=STEWARD_HOST,
        run=STEWARD_RUN,
        claim_label="sff-claim-12",
        record="Claimed for host merge-steward, run claim-started; claim label sff-claim-12.",
    ),
    RecordExample(
        label="both-at-their-caps",
        host=HOST_AT_CAP,
        run=RUN_AT_CAP,
        claim_label="sff-claim-4096",
        record=f"Claimed for host {HOST_AT_CAP}, run {RUN_AT_CAP}; claim label sff-claim-4096.",
    ),
)

#: Label names and the issue number ``issue_of_label`` reads from each: the whole name is ``sff-claim-`` then a number
#: in ASCII digits without a leading zero; every other name reads as ``None`` (issue #191 design.md C3, UB-4).
LABEL_NAMES = (
    LabelNameExample(label="issue-1", name="sff-claim-1", number=1),
    LabelNameExample(label="issue-42", name="sff-claim-42", number=42),
    LabelNameExample(label="issue-0", name="sff-claim-0", number=None),
    LabelNameExample(label="a-leading-zero", name="sff-claim-01", number=None),
    LabelNameExample(label="the-prefix-alone", name="sff-claim-", number=None),
    LabelNameExample(label="a-letter-after-the-number", name="sff-claim-4a", number=None),
    LabelNameExample(label="a-letter-before-the-prefix", name="xsff-claim-4", number=None),
    LabelNameExample(label="a-trailing-space", name="sff-claim-4 ", number=None),
    LabelNameExample(label="a-trailing-line-feed", name="sff-claim-4\n", number=None),
    LabelNameExample(label="another-label", name="in-progress", number=None),
    LabelNameExample(label="a-slash-and-a-second-number", name="sff-claim-4/5", number=None),
    LabelNameExample(label="an-arabic-indic-digit", name="sff-claim-\u0664", number=None),
)


def _labels(*, examples: Any) -> List[str]:
    """The ``label`` of each of ``examples``: their parametrize ids."""
    return [example.label for example in examples]


def _relative(*, path: Path) -> str:
    """``path`` relative to ``src/payload/``, as a failure message names it."""
    return path.relative_to(PAYLOAD_DIR).as_posix()


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, so its dataclasses resolve their module.

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"{description} {_relative(path=path)} does not exist"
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


def _claim_label(*, label_copy: ClaimLabelCopy) -> ModuleType:
    """The claim label copy ``label_copy``, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=label_copy.path, name=label_copy.module, description=COPY_DESCRIPTION)


def _comment_marker(*, label_copy: ClaimLabelCopy) -> ModuleType:
    """The comment marker copy of ``label_copy``'s package, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=label_copy.marker_path, name=label_copy.marker_module, description=MARKER_DESCRIPTION)


def _steward() -> ModuleType:
    """``src/payload/scripts/merge_steward.py``, loaded by path under this module's own key (``_load_by_path``)."""
    return _load_by_path(path=STEWARD_FILE, name=STEWARD_MODULE, description=STEWARD_DESCRIPTION)


def _named(*, module: ModuleType, name: str) -> Any:
    """The member ``name`` of ``module``; one it does not define fails the calling test on this assertion."""
    assert hasattr(module, name), f"{_relative(path=Path(str(module.__file__)))} defines no {name}"
    return getattr(module, name)


def _function(*, module: ModuleType, name: str) -> Callable[..., Any]:
    """The function ``name`` of ``module``."""
    member = _named(module=module, name=name)
    assert callable(member), f"{_relative(path=Path(str(module.__file__)))} {name} is {member!r}, not a function"
    return member


def _claimer(*, label_copy: ClaimLabelCopy, host: str, run_id: str) -> Any:
    """The ``Claimer`` of ``label_copy`` naming ``host`` and ``run_id``."""
    return _function(module=_claim_label(label_copy=label_copy), name=MEMBER_CLAIMER)(host=host, run_id=run_id)


def _as_argparse_calls(*, type_function: Callable[..., Any], text: str) -> Any:
    """``type_function`` called as argparse calls a ``type`` function: with the argument string, positionally
    (``argparse.ArgumentParser._get_value``: ``result = type_func(arg_string)``). D2 names the function, not its
    parameter, so this is the one call in this module that passes an argument by position."""
    return type_function(text)


def _own_package_imports(*, tree: ast.Module) -> List[str]:
    """Each import in ``tree`` of ``github_api`` or ``gitlab_api`` (as the first dotted part), and each relative
    import, by its line."""
    found = []
    for node in ast.walk(node=tree):
        if isinstance(node, ast.ImportFrom) and node.level:
            found.append(f"line {node.lineno}: a relative import")
            continue
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module or ""]
        else:
            continue
        found += [
            f"line {node.lineno}: {module}"
            for module in modules
            if module.split(sep=MODULE_SEPARATOR)[0] in OWN_PACKAGES
        ]
    return found


# --- the module, both copies (D2) ------------------------------------------------------------------------------------


def test_the_two_claim_label_copies_are_one_text() -> None:
    """D2: both packages ship ``claim_label.py``, byte for byte the same file."""
    for label_copy in CLAIM_LABEL_COPIES:
        assert label_copy.path.is_file(), f"{COPY_DESCRIPTION} {_relative(path=label_copy.path)} does not exist"
    assert GITHUB_COPY.path.read_bytes() == GITLAB_COPY.path.read_bytes(), (
        f"{_relative(path=GITHUB_COPY.path)} and {_relative(path=GITLAB_COPY.path)} differ; they are one text"
    )


@ON_EACH_COPY
def test_a_claim_label_copy_imports_neither_package(label_copy: ClaimLabelCopy) -> None:
    """D2: ``claim_label.py`` imports only the standard library and nothing of its own package, so one text serves
    both packages, of which a project installs only one."""
    assert label_copy.path.is_file(), f"{COPY_DESCRIPTION} {_relative(path=label_copy.path)} does not exist"
    tree = ast.parse(source=label_copy.path.read_text(encoding=SOURCE_ENCODING), filename=str(label_copy.path))
    found = _own_package_imports(tree=tree)
    assert not found, f"{_relative(path=label_copy.path)} imports a wrapper package: {found}"


# --- the fixed texts (D2; AC-3.6) ------------------------------------------------------------------------------------


@ON_EACH_COPY
def test_the_claim_label_prefix_is_sff_claim(label_copy: ClaimLabelCopy) -> None:
    """AC-3.6 (D2): ``CLAIM_LABEL_PREFIX`` is ``sff-claim-``, the literal the steward's own copy is pinned to."""
    prefix = _named(module=_claim_label(label_copy=label_copy), name=MEMBER_CLAIM_LABEL_PREFIX)
    assert prefix == CLAIM_LABEL_PREFIX_LITERAL, (
        f"{MEMBER_CLAIM_LABEL_PREFIX} is {prefix!r}, not {CLAIM_LABEL_PREFIX_LITERAL!r}"
    )


@ON_EACH_COPY
def test_the_default_run_is_unnamed_and_a_run_id_the_option_takes(label_copy: ClaimLabelCopy) -> None:
    """D2, UB-2: ``CLAIM_RUN_DEFAULT`` is ``unnamed``, and ``claimer_run`` gives it back as given, so a caller that
    passes no ``--run-id`` still claims."""
    module = _claim_label(label_copy=label_copy)
    default = _named(module=module, name=MEMBER_CLAIM_RUN_DEFAULT)
    assert default == CLAIM_RUN_DEFAULT_LITERAL, (
        f"{MEMBER_CLAIM_RUN_DEFAULT} is {default!r}, not {CLAIM_RUN_DEFAULT_LITERAL!r}"
    )
    claimer_run = _function(module=module, name=MEMBER_CLAIMER_RUN)
    taken = _as_argparse_calls(type_function=claimer_run, text=default)
    assert taken == CLAIM_RUN_DEFAULT_LITERAL, f"{MEMBER_CLAIMER_RUN} of {default!r} is {taken!r}"


@ON_EACH_COPY
def test_the_claim_record_format_is_the_literal(label_copy: ClaimLabelCopy) -> None:
    """D2: ``CLAIM_RECORD_FORMAT`` is ``Claimed for host {host}, run {run}; claim label {label}.``."""
    record_format = _named(module=_claim_label(label_copy=label_copy), name=MEMBER_CLAIM_RECORD_FORMAT)
    assert record_format == CLAIM_RECORD_FORMAT_LITERAL, (
        f"{MEMBER_CLAIM_RECORD_FORMAT} is {record_format!r}, not {CLAIM_RECORD_FORMAT_LITERAL!r}"
    )


@ON_EACH_COPY
def test_the_caps_are_host_name_max_and_what_remains_of_github_s_limit(label_copy: ClaimLabelCopy) -> None:
    """D2: ``CLAIMER_HOST_MAX_LENGTH`` is Linux's ``HOST_NAME_MAX``, 64, and ``CLAIMER_RUN_MAX_LENGTH`` what remains of
    GitHub's 100 after ``host=``, `` run=`` and the host cap, 26."""
    module = _claim_label(label_copy=label_copy)
    host_cap = _named(module=module, name=MEMBER_HOST_MAX_LENGTH)
    run_cap = _named(module=module, name=MEMBER_RUN_MAX_LENGTH)
    assert host_cap == HOST_CAP, f"{MEMBER_HOST_MAX_LENGTH} is {host_cap!r}, not {HOST_CAP}"
    assert run_cap == RUN_CAP, f"{MEMBER_RUN_MAX_LENGTH} is {run_cap!r}, not {RUN_CAP}"


# --- the claimer and its description (D2) ----------------------------------------------------------------------------


@ON_EACH_COPY
def test_the_claimer_is_a_frozen_pair_of_host_and_run_id(label_copy: ClaimLabelCopy) -> None:
    """D2: ``Claimer`` is a dataclass of ``host`` and ``run_id``, in that order, and a claimer cannot be changed."""
    claimer = _claimer(label_copy=label_copy, host=HOST, run_id=RUN)
    assert (claimer.host, claimer.run_id) == (HOST, RUN), f"{claimer!r} does not name {HOST!r} and {RUN!r}"
    assert dataclasses.is_dataclass(claimer), f"{MEMBER_CLAIMER} is not a dataclass"
    names = tuple(field.name for field in dataclasses.fields(claimer))
    assert names == CLAIMER_FIELDS, f"{MEMBER_CLAIMER}'s fields are {names}, not {CLAIMER_FIELDS}"
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(claimer, FIELD_HOST, DOTTED_HOST)


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=DESCRIBED, ids=_labels(examples=DESCRIBED))
def test_description_of_is_host_then_run(label_copy: ClaimLabelCopy, example: DescriptionExample) -> None:
    """D2: ``description_of`` of a claimer is the literal ``host=<host> run=<run>``."""
    description_of = _function(module=_claim_label(label_copy=label_copy), name=MEMBER_DESCRIPTION_OF)
    claimer = _claimer(label_copy=label_copy, host=example.host, run_id=example.run_id)
    description = description_of(claimer=claimer)
    assert description == example.description, (
        f"{MEMBER_DESCRIPTION_OF} of {claimer!r} is {description!r}, not {example.description!r}"
    )


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=DESCRIBED, ids=_labels(examples=DESCRIBED))
def test_claimer_of_reads_a_description_back(label_copy: ClaimLabelCopy, example: DescriptionExample) -> None:
    """D2: ``claimer_of`` of a literal description is the claimer it names, the host and the run id as written."""
    claimer_of = _function(module=_claim_label(label_copy=label_copy), name=MEMBER_CLAIMER_OF)
    claimer = claimer_of(description=example.description)
    assert claimer is not None, f"{MEMBER_CLAIMER_OF} of {example.description!r} is no claimer"
    assert (claimer.host, claimer.run_id) == (example.host, example.run_id), (
        f"{MEMBER_CLAIMER_OF} of {example.description!r} names {claimer!r}, not {example.host!r} and {example.run_id!r}"
    )
    expected = _claimer(label_copy=label_copy, host=example.host, run_id=example.run_id)
    assert claimer == expected, f"{MEMBER_CLAIMER_OF} of {example.description!r} is {claimer!r}, not {expected!r}"


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=DESCRIBED, ids=_labels(examples=DESCRIBED))
def test_a_claimer_s_description_reads_back_as_the_claimer(
    label_copy: ClaimLabelCopy, example: DescriptionExample
) -> None:
    """D2: ``claimer_of(description=description_of(claimer=c)) == c``."""
    module = _claim_label(label_copy=label_copy)
    description_of = _function(module=module, name=MEMBER_DESCRIPTION_OF)
    claimer_of = _function(module=module, name=MEMBER_CLAIMER_OF)
    claimer = _claimer(label_copy=label_copy, host=example.host, run_id=example.run_id)
    description = description_of(claimer=claimer)
    read_back = claimer_of(description=description)
    assert read_back == claimer, f"{claimer!r} is described as {description!r}, which reads back as {read_back!r}"


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=AT_THE_CAPS, ids=_labels(examples=AT_THE_CAPS))
def test_a_description_at_the_caps_fits_github_s_limit(label_copy: ClaimLabelCopy, example: DescriptionExample) -> None:
    """D2: the description of a claimer at the host cap, the run cap or both is at most GitHub's 100 characters for a
    label description."""
    description_of = _function(module=_claim_label(label_copy=label_copy), name=MEMBER_DESCRIPTION_OF)
    description = description_of(claimer=_claimer(label_copy=label_copy, host=example.host, run_id=example.run_id))
    assert len(description) <= GITHUB_LABEL_DESCRIPTION_LIMIT, (
        f"{description!r} is {len(description)} characters, over GitHub's {GITHUB_LABEL_DESCRIPTION_LIMIT}"
    )


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=NOT_DESCRIPTIONS, ids=_labels(examples=NOT_DESCRIPTIONS))
def test_claimer_of_reads_no_claimer_from_another_description(label_copy: ClaimLabelCopy, example: TextExample) -> None:
    """D2: a description outside ``CLAIM_DESCRIPTION_RE``, or naming a host or a run id over its cap, names no
    claimer: ``claimer_of`` answers ``None``."""
    claimer_of = _function(module=_claim_label(label_copy=label_copy), name=MEMBER_CLAIMER_OF)
    claimer = claimer_of(description=example.text)
    assert claimer is None, f"{MEMBER_CLAIMER_OF} of {example.text!r} is {claimer!r}, not None"


# --- the option types (D2; AC-1.5, UB-6) -----------------------------------------------------------------------------


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=HOSTS, ids=_labels(examples=HOSTS))
def test_claimer_host_gives_back_a_host(label_copy: ClaimLabelCopy, example: TextExample) -> None:
    """D2: ``claimer_host`` (``--host``, ``--claim-host``) gives back a host within ``CLAIMER_ID_RE`` and its cap as
    given."""
    claimer_host = _function(module=_claim_label(label_copy=label_copy), name=MEMBER_CLAIMER_HOST)
    taken = _as_argparse_calls(type_function=claimer_host, text=example.text)
    assert taken == example.text, f"{MEMBER_CLAIMER_HOST} of {example.text!r} is {taken!r}, not the host as given"


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=RUNS, ids=_labels(examples=RUNS))
def test_claimer_run_gives_back_a_run_id(label_copy: ClaimLabelCopy, example: TextExample) -> None:
    """D2: ``claimer_run`` (``--run-id``) gives back a run id within ``CLAIMER_ID_RE`` and its cap as given."""
    claimer_run = _function(module=_claim_label(label_copy=label_copy), name=MEMBER_CLAIMER_RUN)
    taken = _as_argparse_calls(type_function=claimer_run, text=example.text)
    assert taken == example.text, f"{MEMBER_CLAIMER_RUN} of {example.text!r} is {taken!r}, not the run id as given"


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=NOT_HOSTS, ids=_labels(examples=NOT_HOSTS))
def test_claimer_host_refuses_a_value_outside_the_pattern_or_its_cap(
    label_copy: ClaimLabelCopy, example: TextExample
) -> None:
    """AC-1.5, UB-6 (D2): ``claimer_host`` raises ``argparse.ArgumentTypeError`` for a value outside
    ``CLAIMER_ID_RE`` or past the host cap, so the parser exits 2 naming the option."""
    claimer_host = _function(module=_claim_label(label_copy=label_copy), name=MEMBER_CLAIMER_HOST)
    with pytest.raises(argparse.ArgumentTypeError):
        _as_argparse_calls(type_function=claimer_host, text=example.text)


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=NOT_RUNS, ids=_labels(examples=NOT_RUNS))
def test_claimer_run_refuses_a_value_outside_the_pattern_or_its_cap(
    label_copy: ClaimLabelCopy, example: TextExample
) -> None:
    """AC-1.5, UB-6 (D2): ``claimer_run`` raises ``argparse.ArgumentTypeError`` for a value outside
    ``CLAIMER_ID_RE`` or past the run cap, a host at the host cap included, so the parser exits 2 naming the option."""
    claimer_run = _function(module=_claim_label(label_copy=label_copy), name=MEMBER_CLAIMER_RUN)
    with pytest.raises(argparse.ArgumentTypeError):
        _as_argparse_calls(type_function=claimer_run, text=example.text)


# --- the claim record comment (D2; UB-5, UB-6) -----------------------------------------------------------------------


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=RECORDS, ids=_labels(examples=RECORDS))
def test_a_claim_record_is_no_steward_line_and_is_marked_once(
    label_copy: ClaimLabelCopy, example: RecordExample
) -> None:
    """UB-5, UB-6 (D2): ``CLAIM_RECORD_FORMAT`` formatted with a host, a run id and a claim label is the literal
    record, one line; the steward's ``CLAIM_STARTED_RE`` matches its own ``claim-started`` line but neither the record
    nor the record as its package's ``comment_marker.marked_text`` marks it, which is the record, two line feeds and
    the comment marker, the marker in it once."""
    record_format = _named(module=_claim_label(label_copy=label_copy), name=MEMBER_CLAIM_RECORD_FORMAT)
    try:
        record = record_format.format(host=example.host, run=example.run, label=example.claim_label)
    except (KeyError, IndexError, ValueError) as exc:
        raise AssertionError(f"{record_format!r} does not format with a host, a run and a label: {exc!r}") from exc
    assert record == example.record, f"the claim record is {record!r}, not {example.record!r}"
    assert LINE_FEED not in record, f"the claim record {record!r} is more than one line"
    claim_started_re = _named(module=_steward(), name=MEMBER_CLAIM_STARTED_RE)
    assert claim_started_re.search(string=STEWARD_CLAIM_STARTED_LINE) is not None, (
        f"the steward's {MEMBER_CLAIM_STARTED_RE} does not match its own line {STEWARD_CLAIM_STARTED_LINE!r}"
    )
    assert claim_started_re.search(string=record) is None, (
        f"the steward's {MEMBER_CLAIM_STARTED_RE} matches the claim record {record!r}"
    )
    marked_text = _function(module=_comment_marker(label_copy=label_copy), name=MEMBER_MARKED_TEXT)
    marked = marked_text(text=record)
    expected = f"{example.record}{MARKED_SEPARATOR}{MARKER_LITERAL}"
    assert marked == expected, f"the marked claim record is {marked!r}, not {expected!r}"
    assert marked.count(MARKER_LITERAL) == 1, f"{MARKER_LITERAL} occurs {marked.count(MARKER_LITERAL)} times"
    assert claim_started_re.search(string=marked) is None, (
        f"the steward's {MEMBER_CLAIM_STARTED_RE} matches the marked claim record {marked!r}"
    )


# --- the claim label's name (issue #191 design.md C3; UB-4) ----------------------------------------------------------


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="example", argvalues=LABEL_NAMES, ids=_labels(examples=LABEL_NAMES))
def test_issue_of_label_reads_only_claim_label_names(label_copy: ClaimLabelCopy, example: LabelNameExample) -> None:
    """UB-4 (issue #191 design.md C3): ``issue_of_label`` of a whole claim label's name, ``sff-claim-`` then a number
    in ASCII digits without a leading zero, is that number as an ``int``; of any other name (a zero, a leading zero, no
    number, text before the prefix or after the number, a non-ASCII digit, another label) it is ``None``."""
    issue_of_label = _function(module=_claim_label(label_copy=label_copy), name=MEMBER_ISSUE_OF_LABEL)
    number = issue_of_label(name=example.name)
    assert type(number) is type(example.number) and number == example.number, (
        f"{MEMBER_ISSUE_OF_LABEL} of {example.name!r} is {number!r}, not {example.number!r}"
    )
