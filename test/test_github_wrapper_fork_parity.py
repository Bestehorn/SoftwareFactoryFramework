"""Fork parity of the GitHub wrapper's golden cases (UB-1.1): the copy at ``v2026.11.10.1`` produces every golden value.

The golden table ``CASES`` of ``src/payload/test/github_wrapper_fixtures.py`` is what the product's entry script must
reproduce (``src/payload/test/test_github_wrapper_compat.py``). Its oracle is the fork, the copy release
``v2026.11.26`` replaced with the product: ``scripts/github_wrapper.py`` at the tag ``v2026.11.10.1`` (DL-003 of the
issue-72 spec), which ``git show`` writes once per session into a pytest temporary directory under its own file name;
a failing ``git show`` fails every test that needs it. The fork's credential path is relative to the working
directory, and its one path relative to its own file, ``MERGE_STEWARD_SCRIPT``, serves only the delivery verbs, which
are left out. Each case that is neither ``c_only`` (a deviation UB-1.1 makes on purpose) nor a delivery verb's runs
against the fork in the temporary project and with the fixture token the compatibility test builds, through the same
fake GitHub host, comparing standard output, exit code and the requests other than ``GET``. The fork's ``main()``
takes no ``argv``, so ``sys.argv`` is set.

Oracle pin (DL-003, AC-7): the file the ``fork_script`` fixture yields is ``FORK_REVISION`` byte for byte, as the
test's own ``git show`` prints it; it lies outside the repository's ``scripts/`` and ``src/``; and neither its source
nor the module it loads as reaches the product's ``github_api`` package, which ``scripts/github_wrapper.py`` imports
since ``v2026.11.26``. However the fixture is built, the product is never its own oracle.

Parser parity (P, UB-1.1): for each caller-used subcommand of the fork's parser and each nested ``issue …`` spelling,
the subparser the fork's ``_build_parser()`` builds and the one the product's entry script,
``src/payload/scripts/github_wrapper.py``, builds take the same arguments, option by option and positional by
positional: the option strings, and each argument's action kind, ``dest``, ``nargs``, ``const``, ``default``, ``type``,
``choices``, ``required`` and mutually exclusive group, and the parser's ``allow_abbrev``. The fork's ``--token-stdin``
is left out of the fork's side only, so the product carrying it would still be a difference (UB-2.1). The deviations
are named in ``PARSER_DEVIATIONS``: issue #78's AC-5 sets ``wait-run``'s ``--timeout-seconds`` default to 540 where the
fork's is 3600, so for that one attribute the test asserts the product's value is 540 instead of the fork's, and it
still compares that argument's other attributes and every other argument as before (issue #78's UB-1). Issue #187's D2
and D5 put each inline free-text option of ``create-issue``, ``update-issue``, ``checklist``, ``create-pr``,
``approve-pr``, ``merge-pr`` and ``dequeue-pr`` in one mutually exclusive group with its file option (``TEXT_GROUPS``),
so the test asserts each such option's group at the product's shape and, for ``create-issue --title`` and
``dequeue-pr --reason``, whose group is the required one, ``required`` at ``False`` (AC-2.4, AC-2.5). The arguments the
product adds on purpose are named in ``PARSER_ADDITIONS``: issue #101's D8 gives ``--host`` and ``--run-id`` to both
start spellings and both release spellings (AC-1.5) and ``--claim-host`` to both release spellings, and issue #187 gives
each of those verbs its file options (AC-2.1), so the test asserts the product carries each and the fork does not, sets
it aside, and compares every other argument as before (UB-2; issue #187's UB-1).

Both the tag and the fixtures exist only in this repository, so this module lives in ``test/`` and is never installed
into a project. No test opens a connection.

Run: ``python scripts/run_tests.py test/test_github_wrapper_fork_parity.py`` (no network; the clone holds the tag).
"""

from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Tuple

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES_PATH = ROOT / "src" / "payload" / "test" / "github_wrapper_fixtures.py"
FIXTURES_MODULE = "github_wrapper_fixtures"


def _load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process; ``sys.modules`` holds it for its dataclasses."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == FIXTURES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = _load_fixtures()

#: The fork (DL-003): the file at the tag release ``v2026.11.26`` replaced, written under its own name into a temporary
#: directory, so its parser's ``prog`` is the one it had where it was installed.
FORK_TAG = "v2026.11.10.1"
FORK_SOURCE = "scripts/github_wrapper.py"
FORK_REVISION = f"{FORK_TAG}:{FORK_SOURCE}"
FORK_DIRECTORY = "fork"
FORK_FILE_NAME = "github_wrapper.py"
GIT = "git"
GIT_SHOW = "show"
FORK_MODULE = "github_wrapper_fork"
#: Every golden case the fork can produce: the C-only deviations and the delivery verbs (the steward's) left out.
FORK_CASES = tuple(case for case in fx.CASES if not case.c_only and case.argv[0] not in fx.DELIVERY_SUBCOMMANDS)

PRODUCT_SCRIPT = ROOT / "src" / "payload" / "scripts" / "github_wrapper.py"
PRODUCT_MODULE = "github_wrapper_product"
FORK_NAME = "the fork"
PRODUCT_NAME = "the product"
#: The product's package, which the entry script that replaced the fork imports and the fork never did: an oracle that
#: reaches it is the product compared with itself (DL-003).
PRODUCT_PACKAGE = "github_api"
PRODUCT_PACKAGE_BYTES = PRODUCT_PACKAGE.encode(encoding="ascii")
MODULE_SEPARATOR = "."
#: Where the repository keeps the wrappers' code: the installed toolchain and the product. The fork is in neither.
REPOSITORY_CODE_DIRECTORIES = (ROOT / "scripts", ROOT / "src")
NAME_SEPARATOR = ", "

#: The fork's option no caller passes, which the product does not carry (UB-1.1, UB-2.1): left out of the fork's side.
FORK_ONLY_OPTIONS = frozenset({"--token-stdin"})
NO_OPTIONS: FrozenSet[str] = frozenset()

# UB-1.1's caller-used subcommands of the fork's parser, by group. The delivery verbs only the steward's parser defines
# (`wait-landed`, `check-handoff`, `check-landed`; DL-001) are not in the fork's parser, so they are not compared.
ISSUES_SUBCOMMANDS = (
    "list-issues",
    "get-issue",
    "get-issue-comments",
    "comment-issue",
    "create-issue",
    "update-issue",
    "reopen-issue",
    "checklist",
)
CLAIM_SUBCOMMANDS = ("start-issue", "release-issue", "claim-check", "label-add", "label-remove", "assign")
PULL_REQUEST_SUBCOMMANDS = ("create-pr", "get-pr", "get-pr-checks", "approve-pr", "merge-pr", "delete-remote-branch")
CI_SUBCOMMANDS = ("list-workflows", "list-runs", "get-run", "get-logs", "wait-run", "get-jobs", "rerun", "cancel")
PARSED_DELIVERY_SUBCOMMANDS = ("enqueue-pr", "dequeue-pr", "queue-status")
#: The fork's nested group and its verbs (`_register_issue_group_subcommands`, routed by `ISSUE_GROUP_DISPATCH`).
ISSUE_GROUP = "issue"
NESTED_ISSUE_VERBS = ("start", "release", "claim-check", "label-add", "label-remove", "assign")
#: Each spelling compared: a flat subcommand, or the `issue` group and one of its verbs.
PARSER_SPELLINGS: Tuple[Tuple[str, ...], ...] = (
    *((name,) for name in ISSUES_SUBCOMMANDS),
    *((name,) for name in CLAIM_SUBCOMMANDS),
    *((name,) for name in PULL_REQUEST_SUBCOMMANDS),
    *((name,) for name in CI_SUBCOMMANDS),
    *((name,) for name in PARSED_DELIVERY_SUBCOMMANDS),
    *((ISSUE_GROUP, verb) for verb in NESTED_ISSUE_VERBS),
)
SPELLING_SEPARATOR = " "
OPTION_SEPARATOR = ", "
POSITIONAL = "positional"
DIFFERENCE_SEPARATOR = "; "
ABSENT = "absent"


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


@pytest.fixture(scope="session")
def fork_script(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The fork's file, ``FORK_REVISION`` as ``git show`` prints it in the repository root, written once per session
    into a temporary directory; a ``git show`` that fails fails every test that needs the fork."""
    result = subprocess.run(args=[GIT, GIT_SHOW, FORK_REVISION], cwd=ROOT, capture_output=True, check=False)
    assert result.returncode == 0, (
        f"cannot read the fork {FORK_REVISION}: {result.stderr.decode(errors='replace').strip()} "
        f"(a shallow clone or one without the tag lacks it: fetch the full history and the tags)"
    )
    script = tmp_path_factory.mktemp(basename=FORK_DIRECTORY) / FORK_FILE_NAME
    script.write_bytes(data=result.stdout)
    return script


def run_fork(*, script: Path, argv: Any, monkeypatch: pytest.MonkeyPatch) -> int:
    """The exit code of the fork's ``main()``, loaded from ``script``, with ``sys.argv`` set to ``argv``: its return
    value, or the code of the ``SystemExit`` it raises."""
    fork = fx.load_script(path=script, name=FORK_MODULE, monkeypatch=monkeypatch)
    monkeypatch.setattr(target=sys, name="argv", value=[str(script), *argv])
    try:
        result = fork.main()
    except SystemExit as exc:
        return fx.exit_code_of(exc=exc)
    assert isinstance(result, int), f"the fork's main returned {result!r}, not an exit code"
    return result


def _module_name_of(*, value: Any) -> Optional[str]:
    """The name of the module ``value`` is, or of the one it was defined in; ``None`` for a value naming none."""
    name = value.__name__ if isinstance(value, ModuleType) else getattr(value, "__module__", None)
    return name if isinstance(name, str) else None


def _is_in_package(*, module_name: Optional[str], package: str) -> bool:
    """Whether ``module_name`` is ``package`` or one of its submodules."""
    if module_name is None:
        return False
    return module_name == package or module_name.startswith(f"{package}{MODULE_SEPARATOR}")


def test_the_oracle_is_the_replaced_copy(fork_script: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """DL-003, AC-7: the file every parity test runs as the fork lies outside the repository's ``scripts/`` and
    ``src/``, is ``FORK_REVISION`` byte for byte as this test's own ``git show`` prints it, and neither its source nor
    any global of the module it loads as reaches the product's ``github_api`` package."""
    location = fork_script.resolve()
    inside = [str(directory) for directory in REPOSITORY_CODE_DIRECTORIES if location.is_relative_to(directory)]
    assert not inside, f"the fork {location} is under {NAME_SEPARATOR.join(inside)}, where the wrappers' code lives"
    shown = subprocess.run(args=[GIT, GIT_SHOW, FORK_REVISION], cwd=ROOT, capture_output=True, check=False)
    assert shown.returncode == 0, f"cannot read {FORK_REVISION}: {shown.stderr.decode(errors='replace').strip()}"
    source = fork_script.read_bytes()
    assert source == shown.stdout, f"the fork {location} is not {FORK_REVISION} byte for byte"
    assert PRODUCT_PACKAGE_BYTES not in source, f"the fork's source names the product's package {PRODUCT_PACKAGE!r}"
    fork = fx.load_script(path=fork_script, name=FORK_MODULE, monkeypatch=monkeypatch)
    reached = sorted(
        name
        for name, value in vars(fork).items()
        if _is_in_package(module_name=_module_name_of(value=value), package=PRODUCT_PACKAGE)
    )
    assert not reached, f"the fork reaches the product's {PRODUCT_PACKAGE!r} through {NAME_SEPARATOR.join(reached)}"


@pytest.mark.parametrize(argnames="case", argvalues=FORK_CASES, ids=fx.case_name)
def test_the_fork_produces_the_golden_case(
    case: Any, fork_script: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-1.1's oracle: the fork, run on the case's project and host, writes the golden standard output, exits with the
    golden code and sends the golden requests other than ``GET``."""
    host = fx.enter_project(project=case.project, root=tmp_path, monkeypatch=monkeypatch, routes=case.routes)
    exit_code = run_fork(script=fork_script, argv=case.argv, monkeypatch=monkeypatch)
    captured = capsys.readouterr()
    fx.assert_outcome(
        case=case, outcome=fx.Outcome(stdout=captured.out, exit_code=exit_code, requests=tuple(host.requests))
    )
    host.assert_every_request_routed()


@dataclass(frozen=True)
class ExclusiveGroupShape:
    """A mutually exclusive group an argument belongs to: whether one member is required, and its members' keys."""

    required: bool
    members: Tuple[str, ...]


@dataclass(frozen=True)
class ArgumentShape:
    """What argparse does with one argument: its action kind, where it stores, how many values it takes, its constant,
    default, type (by name), choices, whether it is required, and its mutually exclusive group."""

    action: str
    dest: str
    nargs: Any
    const: Any
    default: Any
    value_type: Optional[str]
    choices: Optional[Tuple[Any, ...]]
    required: bool
    exclusive_group: Optional[ExclusiveGroupShape]


@dataclass(frozen=True)
class ParserShape:
    """The arguments one subparser takes, keyed by their option strings (an option) or by their place (a positional),
    and whether it accepts an unambiguous prefix of an option."""

    allow_abbrev: bool
    arguments: Mapping[str, ArgumentShape]


@dataclass(frozen=True)
class ParserDeviation:
    """One attribute of one argument the product's subparser changes on purpose: the spelling, the argument's key as
    ``_parser_shape`` keys it, the ``ArgumentShape`` attribute, the value the product must carry instead of the fork's,
    and the issue and acceptance criterion that make the change."""

    spelling: Tuple[str, ...]
    argument: str
    attribute: str
    product_value: Any
    reason: str


WAIT_RUN_SPELLING = ("wait-run",)
TIMEOUT_SECONDS_OPTION = "--timeout-seconds"
DEFAULT_ATTRIBUTE = "default"
#: Issue #78's AC-5: ``wait-run`` waits one bounded foreground call by default, not the fork's hour.
WAIT_RUN_TIMEOUT_SECONDS_DEFAULT = 540
WAIT_RUN_TIMEOUT_REASON = "issue #78 AC-5: wait-run's --timeout-seconds defaults to 540"


@dataclass(frozen=True)
class TextGroup:
    """A mutually exclusive group issue #187 gives a fork verb (design D2, D5): the spelling, each inline free-text
    option with its file option, and whether one member is required, as the inline option is required today (AC-2.5)."""

    spelling: Tuple[str, ...]
    pairs: Tuple[Tuple[str, str], ...]
    required: bool

    def shape(self) -> ExclusiveGroupShape:
        """The group as ``_parser_shape`` gives it to each member: its ``required`` and every member's key, sorted."""
        return ExclusiveGroupShape(
            required=self.required, members=tuple(sorted(option for pair in self.pairs for option in pair))
        )


EXCLUSIVE_GROUP_ATTRIBUTE = "exclusive_group"
REQUIRED_ATTRIBUTE = "required"
TITLE_OPTION = "--title"
TITLE_FILE_OPTION = "--title-file"
BODY_OPTION = "--body"
BODY_FILE_OPTION = "--body-file"
COMMIT_MESSAGE_OPTION = "--commit-message"
COMMIT_MESSAGE_FILE_OPTION = "--commit-message-file"
TICK_OPTION = "--tick"
TICK_FILE_OPTION = "--tick-file"
UNTICK_OPTION = "--untick"
UNTICK_FILE_OPTION = "--untick-file"
REASON_OPTION = "--reason"
REASON_FILE_OPTION = "--reason-file"
#: Issue #187's groups of the fork verbs: ``create-issue``'s and ``dequeue-pr``'s are required, as ``--title`` and
#: ``--reason`` are today; ``checklist``'s existing ``--tick``/``--untick`` group takes both file options.
TEXT_GROUPS: Tuple[TextGroup, ...] = (
    TextGroup(spelling=("create-issue",), pairs=((TITLE_OPTION, TITLE_FILE_OPTION),), required=True),
    TextGroup(spelling=("update-issue",), pairs=((TITLE_OPTION, TITLE_FILE_OPTION),), required=False),
    TextGroup(
        spelling=("checklist",),
        pairs=((TICK_OPTION, TICK_FILE_OPTION), (UNTICK_OPTION, UNTICK_FILE_OPTION)),
        required=False,
    ),
    TextGroup(spelling=("create-pr",), pairs=((TITLE_OPTION, TITLE_FILE_OPTION),), required=False),
    TextGroup(spelling=("approve-pr",), pairs=((BODY_OPTION, BODY_FILE_OPTION),), required=False),
    TextGroup(spelling=("merge-pr",), pairs=((COMMIT_MESSAGE_OPTION, COMMIT_MESSAGE_FILE_OPTION),), required=False),
    TextGroup(spelling=("dequeue-pr",), pairs=((REASON_OPTION, REASON_FILE_OPTION),), required=True),
)
TEXT_GROUP_REASON = "issue #187 AC-2.4: an inline option and its file option exclude each other"
TEXT_REQUIRED_REASON = "issue #187 AC-2.5: the group, not the inline option, requires one of the two"
TEXT_FILE_REASON = "issue #187 AC-2.1: a file option beside the inline free-text option"
#: Every attribute the product carries at its own value; each other attribute of the same argument, and every other
#: argument, is still compared with the fork's (issue #78's UB-1, issue #187's UB-1). Issue #187's: each inline option
#: of a ``TEXT_GROUPS`` group at the group's shape, and the inline option of a required group (``create-issue --title``,
#: ``dequeue-pr --reason``) not required itself, since argparse refuses a required member of an exclusive group.
PARSER_DEVIATIONS: Tuple[ParserDeviation, ...] = (
    ParserDeviation(
        spelling=WAIT_RUN_SPELLING,
        argument=TIMEOUT_SECONDS_OPTION,
        attribute=DEFAULT_ATTRIBUTE,
        product_value=WAIT_RUN_TIMEOUT_SECONDS_DEFAULT,
        reason=WAIT_RUN_TIMEOUT_REASON,
    ),
    *(
        ParserDeviation(
            spelling=group.spelling,
            argument=inline_option,
            attribute=EXCLUSIVE_GROUP_ATTRIBUTE,
            product_value=group.shape(),
            reason=TEXT_GROUP_REASON,
        )
        for group in TEXT_GROUPS
        for inline_option, _ in group.pairs
    ),
    *(
        ParserDeviation(
            spelling=group.spelling,
            argument=inline_option,
            attribute=REQUIRED_ATTRIBUTE,
            product_value=False,
            reason=TEXT_REQUIRED_REASON,
        )
        for group in TEXT_GROUPS
        if group.required
        for inline_option, _ in group.pairs
    ),
)


@dataclass(frozen=True)
class ParserAddition:
    """One argument the product's subparser adds on purpose and the fork's lacks: the spelling, the argument's key as
    ``_parser_shape`` keys it, and the issue and acceptance criterion that add it."""

    spelling: Tuple[str, ...]
    argument: str
    reason: str


START_ISSUE_SPELLING = ("start-issue",)
NESTED_START_SPELLING = (ISSUE_GROUP, "start")
RELEASE_ISSUE_SPELLING = ("release-issue",)
NESTED_RELEASE_SPELLING = (ISSUE_GROUP, "release")
START_SPELLINGS: Tuple[Tuple[str, ...], ...] = (START_ISSUE_SPELLING, NESTED_START_SPELLING)
RELEASE_SPELLINGS: Tuple[Tuple[str, ...], ...] = (RELEASE_ISSUE_SPELLING, NESTED_RELEASE_SPELLING)
HOST_OPTION = "--host"
RUN_ID_OPTION = "--run-id"
CLAIM_HOST_OPTION = "--claim-host"
CLAIMER_OPTIONS = (HOST_OPTION, RUN_ID_OPTION)
CLAIMER_OPTIONS_REASON = "issue #101 AC-1.5: the start and release verbs take --host and --run-id"
CLAIM_HOST_REASON = "issue #101 D8: the release verb takes --claim-host (AC-3.4, AC-3.5)"
#: Every argument the product adds on purpose (issue #101's D8; issue #187's D2 and D5, each file option of
#: ``TEXT_GROUPS``); every other argument of the same subparser is still compared with the fork's (UB-2).
PARSER_ADDITIONS: Tuple[ParserAddition, ...] = (
    *(
        ParserAddition(spelling=spelling, argument=option, reason=CLAIMER_OPTIONS_REASON)
        for spelling in (*START_SPELLINGS, *RELEASE_SPELLINGS)
        for option in CLAIMER_OPTIONS
    ),
    *(
        ParserAddition(spelling=spelling, argument=CLAIM_HOST_OPTION, reason=CLAIM_HOST_REASON)
        for spelling in RELEASE_SPELLINGS
    ),
    *(
        ParserAddition(spelling=group.spelling, argument=file_option, reason=TEXT_FILE_REASON)
        for group in TEXT_GROUPS
        for _, file_option in group.pairs
    ),
)


def _subcommands(*, parser: argparse.ArgumentParser, wrapper: str, reached: str) -> Mapping[str, Any]:
    """The subparsers of ``parser``'s one subcommand set, by name."""
    found = [action for action in parser._actions if isinstance(action, argparse._SubParsersAction)]
    assert len(found) == 1, f"{wrapper}: the parser of {reached!r} has {len(found)} subcommand sets, not one"
    return found[0].choices


def _subparser(*, parser: argparse.ArgumentParser, spelling: Tuple[str, ...], wrapper: str) -> argparse.ArgumentParser:
    """The subparser ``spelling`` names, one subcommand set at a time from ``parser``."""
    current = parser
    for depth, name in enumerate(spelling):
        reached = SPELLING_SEPARATOR.join(spelling[:depth]) or current.prog
        choices = _subcommands(parser=current, wrapper=wrapper, reached=reached)
        named = SPELLING_SEPARATOR.join(spelling[: depth + 1])
        assert name in choices, f"{wrapper}'s parser has no subcommand {named!r}"
        current = choices[name]
    return current


def _type_name(*, value_type: Any) -> Optional[str]:
    """An argument's ``type`` by name, so the same converter defined in two modules compares equal."""
    if value_type is None:
        return None
    return str(getattr(value_type, "__qualname__", repr(value_type)))


def _argument_shape(*, action: argparse.Action, group: Optional[ExclusiveGroupShape]) -> ArgumentShape:
    """The shape of ``action``, in ``group`` when it belongs to one."""
    return ArgumentShape(
        action=type(action).__name__,
        dest=action.dest,
        nargs=action.nargs,
        const=action.const,
        default=action.default,
        value_type=_type_name(value_type=action.type),
        choices=None if action.choices is None else tuple(action.choices),
        required=action.required,
        exclusive_group=group,
    )


def _parser_shape(*, parser: argparse.ArgumentParser, excluded: FrozenSet[str]) -> ParserShape:
    """The shape of every argument of ``parser`` except those carrying an option string in ``excluded``."""
    kept = [action for action in parser._actions if not excluded.intersection(action.option_strings)]
    keys: Dict[argparse.Action, str] = {}
    positionals = 0
    for action in kept:
        if action.option_strings:
            keys[action] = OPTION_SEPARATOR.join(action.option_strings)
        else:
            positionals += 1
            keys[action] = f"{POSITIONAL} {positionals}"
    groups: Dict[argparse.Action, ExclusiveGroupShape] = {}
    for group in parser._mutually_exclusive_groups:
        members = [action for action in group._group_actions if action in keys]
        shape = ExclusiveGroupShape(required=group.required, members=tuple(sorted(keys[action] for action in members)))
        for action in members:
            groups[action] = shape
    return ParserShape(
        allow_abbrev=parser.allow_abbrev,
        arguments={keys[action]: _argument_shape(action=action, group=groups.get(action)) for action in kept},
    )


def _shown(*, shape: Optional[ArgumentShape]) -> str:
    """An argument's shape as a failure message names it; an argument one side lacks is ``absent``."""
    return ABSENT if shape is None else repr(shape)


def _differences(*, fork: ParserShape, product: ParserShape) -> List[str]:
    """One line per way ``product`` differs from ``fork``: the parser's ``allow_abbrev``, then each argument, in the
    fork's order and then the product's extra ones."""
    found = []
    if fork.allow_abbrev != product.allow_abbrev:
        found.append(f"allow_abbrev: {FORK_NAME} {fork.allow_abbrev}, {PRODUCT_NAME} {product.allow_abbrev}")
    keys = [*fork.arguments, *(key for key in product.arguments if key not in fork.arguments)]
    for key in keys:
        theirs, ours = fork.arguments.get(key), product.arguments.get(key)
        if theirs != ours:
            found.append(f"{key}: {FORK_NAME} {_shown(shape=theirs)}, {PRODUCT_NAME} {_shown(shape=ours)}")
    return found


def _deviations_of(*, spelling: Tuple[str, ...]) -> Tuple[ParserDeviation, ...]:
    """The ``PARSER_DEVIATIONS`` of ``spelling``."""
    return tuple(deviation for deviation in PARSER_DEVIATIONS if deviation.spelling == spelling)


def _set_deviations_aside(*, spelling: Tuple[str, ...], fork: ParserShape, product: ParserShape) -> ParserShape:
    """``product`` with each deviation of ``spelling`` asserted and then set aside: the product's argument carries the
    deviation's value, and the copy returned carries the fork's value for that one attribute, so the comparison that
    follows still covers every other attribute of the argument and every other argument (issue #78's UB-1)."""
    arguments = dict(product.arguments)
    for deviation in _deviations_of(spelling=spelling):
        named = SPELLING_SEPARATOR.join((*spelling, deviation.argument, deviation.attribute))
        theirs, ours = fork.arguments.get(deviation.argument), arguments.get(deviation.argument)
        assert theirs is not None, f"{named}: the deviation names an argument {FORK_NAME} lacks"
        assert ours is not None, f"{named}: the deviation names an argument {PRODUCT_NAME} lacks"
        value = getattr(ours, deviation.attribute)
        assert value == deviation.product_value, (
            f"{named}: {PRODUCT_NAME} has {value!r}, not {deviation.product_value!r} ({deviation.reason})"
        )
        # positional: replace takes its object positional-only
        arguments[deviation.argument] = replace(ours, **{deviation.attribute: getattr(theirs, deviation.attribute)})
    return ParserShape(allow_abbrev=product.allow_abbrev, arguments=arguments)


def _additions_of(*, spelling: Tuple[str, ...]) -> Tuple[ParserAddition, ...]:
    """The ``PARSER_ADDITIONS`` of ``spelling``."""
    return tuple(addition for addition in PARSER_ADDITIONS if addition.spelling == spelling)


def _set_additions_aside(*, spelling: Tuple[str, ...], fork: ParserShape, product: ParserShape) -> ParserShape:
    """``product`` with each addition of ``spelling`` asserted and then set aside: the product's subparser carries the
    argument and the fork's does not, and the copy returned lacks it, so the comparison that follows still covers every
    other argument (issue #101's D8, the pattern of ``_set_deviations_aside``)."""
    arguments = dict(product.arguments)
    for addition in _additions_of(spelling=spelling):
        named = SPELLING_SEPARATOR.join((*spelling, addition.argument))
        assert addition.argument in arguments, f"{named}: {PRODUCT_NAME} lacks the argument it adds ({addition.reason})"
        assert addition.argument not in fork.arguments, (
            f"{named}: {FORK_NAME} already has the argument the addition names ({addition.reason})"
        )
        del arguments[addition.argument]
    return ParserShape(allow_abbrev=product.allow_abbrev, arguments=arguments)


@pytest.mark.parametrize(argnames="spelling", argvalues=PARSER_SPELLINGS, ids=SPELLING_SEPARATOR.join)
def test_the_parsers_match_option_by_option(
    spelling: Tuple[str, ...], fork_script: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """UB-1.1 (P): the product's subparser for a caller-used subcommand or nested spelling takes the arguments the
    fork's takes, option by option and positional by positional, the fork's ``--token-stdin`` aside. Each
    ``PARSER_DEVIATIONS`` attribute is asserted at the product's own value instead (issue #78's AC-5: ``wait-run``'s
    ``--timeout-seconds`` default is 540), and the rest of the argument is compared as before (issue #78's UB-1). Each
    ``PARSER_ADDITIONS`` argument is asserted present in the product's subparser and absent from the fork's, then set
    aside (issue #101's AC-1.5: ``--host``, ``--run-id`` and release's ``--claim-host``; issue #187's AC-2.1: each file
    option of ``TEXT_GROUPS``), and every other argument is compared as before (issue #101's UB-2, issue #187's UB-1);
    issue #187's group and ``required`` deviations are asserted the same way (AC-2.4, AC-2.5)."""
    fork = fx.load_script(path=fork_script, name=FORK_MODULE, monkeypatch=monkeypatch)
    product = fx.load_script(path=PRODUCT_SCRIPT, name=PRODUCT_MODULE, monkeypatch=monkeypatch)
    fork_parser = _subparser(parser=fork._build_parser(), spelling=spelling, wrapper=FORK_NAME)
    product_parser = _subparser(parser=product._build_parser(), spelling=spelling, wrapper=PRODUCT_NAME)
    fork_shape = _parser_shape(parser=fork_parser, excluded=FORK_ONLY_OPTIONS)
    product_shape = _set_additions_aside(
        spelling=spelling,
        fork=fork_shape,
        product=_set_deviations_aside(
            spelling=spelling, fork=fork_shape, product=_parser_shape(parser=product_parser, excluded=NO_OPTIONS)
        ),
    )
    differences = _differences(fork=fork_shape, product=product_shape)
    named = SPELLING_SEPARATOR.join(spelling)
    listed = DIFFERENCE_SEPARATOR.join(differences)
    assert not differences, f"{named}: the product's arguments differ from the fork's: {listed}"
