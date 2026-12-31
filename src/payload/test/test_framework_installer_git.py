"""Tests of the installer engine's git runner, ``framework_installer.git`` (issue #168, ``tasks.md`` tasks 1.1 and 5.2;
AC-3.1, AC-3.4; design D9 and § Git calls).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as the wrapper suites load
``github_wrapper_fixtures.py``. The engine is loaded by ``load_installer(monkeypatch=...)`` in each test's own body,
inside its ``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a ``@given`` function
(the ``tasks.md`` preamble). A missing engine therefore fails each test on that assertion, and each name a test reads
is asserted defined before it is read.

What the tests read of ``framework_installer.git`` (design § Components names the classes; the signatures are these):

* ``parse_batch(*, names, output)``: the answers of one ``git cat-file --batch`` output to the object names fed to it,
  by position. Each answer is the object's contents (``bytes``), or None for ``<name> missing``. An output that does
  not answer every name in D9's shapes raises an ``errors.InstallerError``.
* ``ProjectGit(*, root)``: ``top_level()`` and ``common_dir()`` (paths), ``branch()`` (the branch name), ``status()``
  (what ``status --porcelain --untracked-files=normal`` printed, ``""`` for a clean tree).
* ``CacheGit(*, root, cache)``: ``read_blobs(*, tag, paths)``, the contents of ``refs/tags/<tag>:<path>`` for each path,
  by position, None for a path the tag does not hold.
* ``ProjectGit.merge_file(*, current, base, other)`` (issue #170, design D6 "The call"): the standard output of ``git
  merge-file -p -q <current> <base> <other>`` over the three contents (``bytes``) for exit status 0, None for 1 to 127
  (a conflict), and ``errors.GitCallError`` naming the step for any other status.
* ``parse_tree(*, output)`` (issue #169, design D3 "Reading"): the ``TreeEntry`` of each record of one ``ls-tree -z``
  output, with ``mode``, ``kind``, ``path`` and ``object_id``, the record's object id as git printed it.

What ``test_redirecting_variables_ignored`` reads of ``framework_installer.cli`` (``tasks.md`` task 5.3): ``main(*,
argv)``, run in-process from the project root, returning the exit status (design D10: 0 for success). Its argv is
``install --release <tag> --source <framework>`` (design § Operability "Running it"); the trees are the project's
present ``.claude``/``.kiro`` directories, and no ``--group`` is given.

Rows:

* ``test_parse_batch_by_position`` (AC-3.1, D9): Hypothesis over name lists whose names hold spaces and whose answers
  are objects of each type or missing. ``parse_batch`` returns the answers by position; it refuses the output without
  its trailing line feed and an output that ends before the last name's answer. Example outputs that break D9's header
  pattern, its size or its trailing line feed, or that answer ``missing`` for another name, are refused too.
* ``test_parse_tree_keeps_the_object_id`` (issue #169 task 2.1; AC-2; design D3 "Reading"): ``parse_tree`` of a
  literal ``ls-tree -r -z --full-tree`` output, a SHA-1 blob, an executable SHA-256 blob whose path holds a space and a
  submodule's commit, gives each record's mode, type, object id and path. It asserts ``TreeEntry``'s field
  ``object_id`` (``dataclasses.fields``) before it reads one, so before task 2.3 it fails on that assertion.
* ``test_names_only_on_stdin`` (AC-3.1): ``CacheGit.read_blobs`` over the fixture framework's bare repository, through
  the process seam. It answers by position, a name with a space and a missing name among them. No argv holds a
  ``:<path>`` object name, and every ``cat-file --batch`` call reads exactly those names, one per line, from stdin.
* ``test_every_call_is_isolated`` (AC-3.4): every git process of ``ProjectGit``'s four calls and of ``CacheGit``'s read
  starts with § Git calls' prefix, its ``env`` equal to ``framework_update_check.listing_env()`` under an askpass
  program and a terminal prompt set in this process. It runs in the project root, with no shell and no input but the
  batch names. The cache read names its ``--git-dir``, and ``status`` turns the file-system monitor and the optional
  locks off. The project's ``origin`` never appears, and no path under a ``credentials`` directory is opened, though
  the project holds one.
* ``test_redirecting_variables_ignored`` (AC-3.4, task 5.2): ``GIT_DIR`` and ``GIT_WORK_TREE``, two of the variables
  ``framework_settings.isolated_git_env()`` removes, are set to a decoy repository in this process for the one test
  (``monkeypatch.setenv``). ``install`` of the older release into a Claude project then exits 0, having asked the
  project's top level and common directory, fetched and read the batch. It writes the fixture's shared and Claude files
  with their installed content and the lock, and makes the cache in the project's git directory. The decoy, its
  ``.git/`` included with nothing set aside, is unchanged. Every git process starts with § Git calls' prefix, runs in
  the project root with the child mapping of ``listing_env()``, holds neither variable and never names the project's
  ``origin``.
* ``test_merge_file_clean_and_conflict`` (issue #170 task 1.4; AC-3.2, AC-3.3, UB-8; design D6 "The call" and "No
  labels"): in a real git project, a clean merge of literal contents gives the literal merged bytes and a conflicting
  one gives None. Each ``merge-file`` process starts with § Git calls' prefix and is an isolated call (the child
  mapping of ``listing_env()``, the project root, no shell, standard input closed). Its arguments are ``-p -q`` and
  three absolute file operands in one directory, with no ``-L`` label and no ``--object-id``; the operands hold
  current, base and other in that order, each call's directory is its own and gone after it, and the project is
  unchanged.
* ``test_merge_file_error_raises`` (issue #170 task 1.4; UB-8; design D6 "The call"): a ``subprocess.run`` stand-in
  ends the one ``merge-file`` call with a status outside 0 to 127 (negative, 128, 255), and ``merge_file`` raises
  ``GitCallError`` naming the step.
* ``test_revert_merge_raises_on_other_exits`` (issue #171 AC-3.3, design D4 step 7): with ``subprocess.run`` replaced by
  a stand-in that answers the one ``revert`` call with a given exit and runs no git for it, ``ProjectGit.revert_merge``
  returns for exits 0 and 1 and raises ``errors.GitCallError`` for 2 and 128, its message naming the revert's step with
  the merge, the exit and the stand-in's standard error.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_git.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import contextlib
import importlib.util
import inspect
import subprocess
import sys
from dataclasses import dataclass, fields
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "framework_installer_fixtures.py"
FIXTURES_MODULE = "framework_installer_fixtures"


def _load_fixtures() -> ModuleType:
    """The shared fixtures, loaded by path once per process; ``sys.modules`` holds them for their dataclasses."""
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

# --- The engine's names (design § Components) -----------------------------------------------------------------------
GIT_MODULE = "git"
ERRORS_MODULE = "errors"
CHECK_MODULE = "framework_update_check"
NAME_PARSE_BATCH = "parse_batch"
NAME_PROJECT_GIT = "ProjectGit"
NAME_CACHE_GIT = "CacheGit"
NAME_INSTALLER_ERROR = "InstallerError"
NAME_LISTING_ENV = "listing_env"
METHOD_TOP_LEVEL = "top_level"
METHOD_COMMON_DIR = "common_dir"
METHOD_BRANCH = "branch"
METHOD_STATUS = "status"
METHOD_READ_BLOBS = "read_blobs"
PROJECT_GIT_METHODS = (METHOD_TOP_LEVEL, METHOD_COMMON_DIR, METHOD_BRANCH, METHOD_STATUS)

# --- The batch (git-scm.com git-cat-file, OUTPUT; design D9) --------------------------------------------------------
TEXT_ENCODING = "utf-8"
LINE_FEED = "\n"
LINE_FEED_BYTES = b"\n"
MISSING_WORD = b" missing"
TAGS_PREFIX = "refs/tags/"
OBJECT_SEPARATOR = ":"
BATCH_TAG = "v2000.01.02"
OBJECT_TYPES = ("blob", "tree", "commit", "tag")
#: D9's object id: SHA-1, or SHA-256 in a repository that uses it.
OBJECT_ID_PATTERN = r"[0-9a-f]{40}(?:[0-9a-f]{24})?"
#: A commit name of one repeated digit: forty hexadecimal digits of high entropy read as a secret to the scan.
OBJECT_ID = "1" * 40
OBJECT_ID_BYTES = OBJECT_ID.encode(encoding=TEXT_ENCODING)
PROPERTY_EXAMPLES = 200
NAME_LIST_MAX_SIZE = 8
PATH_MAX_SIZE = 24
CONTENT_MAX_SIZE = 48
#: Contents that look like a batch answer, so only the size can tell where an object ends.
LOOKALIKE_CONTENTS = (
    b"",
    LINE_FEED_BYTES,
    LINE_FEED_BYTES * 2,
    f"{TAGS_PREFIX}{BATCH_TAG}:a missing\n".encode(encoding=TEXT_ENCODING),
    OBJECT_ID_BYTES + b" blob 2\nab\n",
    MISSING_WORD + LINE_FEED_BYTES,
)
#: A name the property's outputs never answer: their output ends before it.
UNANSWERED_NAME = f"{TAGS_PREFIX}{BATCH_TAG}:unanswered.md"
#: One name, and outputs that do not answer it in D9's shapes.
ONE_NAME = f"{TAGS_PREFIX}{BATCH_TAG}:a b.md"
MALFORMED_OUTPUTS: Tuple[Tuple[str, bytes], ...] = (
    ("another-names-missing-line", f"{TAGS_PREFIX}{BATCH_TAG}:other.md missing\n".encode(encoding=TEXT_ENCODING)),
    ("upper-case-object-id", b"A" * 40 + b" blob 3\nabc\n"),
    ("short-object-id", b"1" * 39 + b" blob 3\nabc\n"),
    ("long-object-id", b"1" * 41 + b" blob 3\nabc\n"),
    ("unknown-type", OBJECT_ID_BYTES + b" blobs 3\nabc\n"),
    ("signed-size", OBJECT_ID_BYTES + b" blob +3\nabc\n"),
    ("no-size", OBJECT_ID_BYTES + b" blob\nabc\n"),
    ("size-past-the-end", OBJECT_ID_BYTES + b" blob 9\nabc\n"),
    ("no-trailing-line-feed", OBJECT_ID_BYTES + b" blob 3\nabc"),
    ("another-byte-after-the-object", OBJECT_ID_BYTES + b" blob 3\nabcX"),
    ("empty", b""),
)

# --- The real-git rows ----------------------------------------------------------------------------------------------
#: A path the older release does not hold; its name holds a space.
ABSENT_RULE_SOURCE = f"{fx.RULES_PREFIX}no such rule.md"
READ_PATHS = (fx.HOUSE_RULES_SOURCE, fx.TOOL_SOURCE, ABSENT_RULE_SOURCE)
READ_ANSWERS: List[Optional[bytes]] = [fx.HOUSE_RULES, fx.TOOL_OLDER, None]
BATCH_OPTION = "--batch"
#: The calls `test_every_call_is_isolated` makes: the subcommand and one argument each must carry.
EXPECTED_CALLS: Tuple[Tuple[str, str], ...] = (
    ("rev-parse", "--show-toplevel"),
    ("rev-parse", "--git-common-dir"),
    ("symbolic-ref", "HEAD"),
    (fx.STATUS, "--porcelain"),
    (fx.CAT_FILE, BATCH_OPTION),
)
TRUNK = "main"
CLEAN_STATUS = ""
CREDENTIALS_DIR = "credentials"
CREDENTIALS_FILE = f"{CREDENTIALS_DIR}/github-pat.txt"
FAKE_TOKEN = b"not-a-real-token\n"
INFO_EXCLUDE = Path(".git") / "info" / "exclude"
EXCLUDE_CREDENTIALS = f"{CREDENTIALS_DIR}/\n".encode(encoding=TEXT_ENCODING)
ASKPASS_VARIABLES = ("GIT_ASKPASS", "SSH_ASKPASS")
ASKPASS_PROGRAM = "an-askpass-that-must-not-run"
TERMINAL_PROMPT_VARIABLE = "GIT_TERMINAL_PROMPT"
TERMINAL_PROMPT_ON = "1"

# --- `install` under git-redirecting variables (AC-3.4, task 5.2) ---------------------------------------------------
CLI_MODULE = "cli"
NAME_MAIN = "main"
#: Design D10: the exit status of a successful verb.
EXIT_SUCCESS = 0
INSTALL_VERB = "install"
RELEASE_OPTION = "--release"
SOURCE_OPTION = "--source"
DECOY_NAME = "decoy"
GIT_DIR_VARIABLE = "GIT_DIR"
GIT_WORK_TREE_VARIABLE = "GIT_WORK_TREE"
#: Two of `framework_settings.GIT_LOCAL_ENV`, the variables `isolated_git_env()` removes: each would point a git call
#: of the engine at the decoy.
REDIRECTING_VARIABLES = (GIT_DIR_VARIABLE, GIT_WORK_TREE_VARIABLE)
#: Design D1: the lock JSON, which `install` writes last.
LOCK_PATH = "config/framework-lock.json"
#: What an `install` into a Claude project with no `--group` writes: the shared rows and the `claude` rows.
INSTALL_PARTS = (fx.TREE_SHARED, fx.TREE_CLAUDE)
#: The calls of `install` a redirecting variable would point at the decoy: the project's top level and its common
#: directory, where the cache lives, then the fetch into the cache and the batch read (§ Git calls "Calls", D8).
INSTALL_CALLS: Tuple[Tuple[str, str], ...] = (
    ("rev-parse", "--show-toplevel"),
    ("rev-parse", "--git-common-dir"),
    ("fetch", "--no-tags"),
    (fx.CAT_FILE, BATCH_OPTION),
)

# --- The rollback's revert (issue #171, design D4 step 7) -----------------------------------------------------------
NAME_GIT_CALL_ERROR = "GitCallError"
METHOD_REVERT_MERGE = "revert_merge"
REVERT_COMMAND = "revert"
#: The revert's step as a `GitCallError` names it (git and the subcommand with its arguments, the merge in full).
REVERT_STEP = "git revert --no-commit --no-rerere-autoupdate -m 1 {merge}"
#: The exits `revert_merge` returns on: a clean revert and one that left conflicts (D4 step 7).
REVERT_ACCEPTED_EXITS: Tuple[int, ...] = (0, 1)
#: Exits that are neither: git's usage status and its fatal status, a failure after the revert began (AC-3.3).
REVERT_FAILED_EXITS: Tuple[int, ...] = (2, 128)
REVERT_FAILURE = "fatal: git revert fails here with exit {status}: the status the test's stand-in gives"
REVERT_EXITED = "exited {status}"
KWARG_STDERR = "stderr"
ATTRIBUTE_WRITE = "write"


# --- Values the tests compute themselves ----------------------------------------------------------------------------


def object_name(*, tag: str, path: str) -> str:
    """The object name of `path` at the tag `tag`, `refs/tags/<tag>:<path>` (AC-3.1)."""
    return f"{TAGS_PREFIX}{tag}{OBJECT_SEPARATOR}{path}"


def batch_answer(*, name: str, content: Optional[bytes], object_id: str, kind: str) -> bytes:
    """What `cat-file --batch` prints for `name`: `<name> SP missing LF`, or `<oid> SP <type> SP <size> LF <contents>
    LF` (git-scm.com git-cat-file, OUTPUT)."""
    if content is None:
        return name.encode(encoding=TEXT_ENCODING) + MISSING_WORD + LINE_FEED_BYTES
    header = f"{object_id} {kind} {len(content)}".encode(encoding=TEXT_ENCODING)
    return header + LINE_FEED_BYTES + content + LINE_FEED_BYTES


def require_methods(*, owner: Any, names: Sequence[str]) -> None:
    for name in names:
        assert callable(getattr(owner, name, None)), f"{owner.__name__} defines no method {name} (design § Components)"


def fed_lines(*, inputs: Sequence[bytes]) -> List[str]:
    """The object names `cat-file --batch` was fed, one per line, each input ending in a line feed."""
    lines: List[str] = []
    for data in inputs:
        assert data.endswith(LINE_FEED_BYTES), f"the batch input {data!r} does not end in a line feed"
        lines.extend(data.decode(encoding=TEXT_ENCODING).split(sep=LINE_FEED)[:-1])
    return lines


def argv_with_object_names(*, record: Any, names: Sequence[str], paths: Sequence[str]) -> List[List[str]]:
    """Every recorded git argv that holds one of the object names, or a `:<path>` of one of the paths."""
    marks = [*names, *(f"{OBJECT_SEPARATOR}{path}" for path in paths)]
    return [
        call.argv for call in record.git_processes() if any(mark in element for element in call.argv for mark in marks)
    ]


#: Path texts with spaces among them, each name one line of the batch input: no line break, no NUL, UTF-8 only.
PATH_TEXTS = st.text(
    alphabet=st.one_of(
        st.just(" "),
        st.characters(codec=TEXT_ENCODING, exclude_characters=f"{LINE_FEED}\r\x00"),
    ),
    min_size=1,
    max_size=PATH_MAX_SIZE,
)
CONTENTS = st.one_of(st.none(), st.binary(max_size=CONTENT_MAX_SIZE), st.sampled_from(LOOKALIKE_CONTENTS))
BATCH_ENTRIES = st.lists(
    elements=st.tuples(
        PATH_TEXTS,
        CONTENTS,
        st.from_regex(regex=OBJECT_ID_PATTERN, fullmatch=True),
        st.sampled_from(OBJECT_TYPES),
    ),
    max_size=NAME_LIST_MAX_SIZE,
)


# --- AC-3.1: the batch parser ---------------------------------------------------------------------------------------


def test_parse_batch_by_position() -> None:
    """AC-3.1, design D9: `parse_batch` returns each name's answer by position, `name + b" missing"` read as absent,
    the header matched against D9's pattern, `size` bytes sliced and a trailing line feed required."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_PARSE_BATCH,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
        refused = errors.InstallerError

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(entries=BATCH_ENTRIES)
        def the_position_property(entries: List[Tuple[str, Optional[bytes], str, str]]) -> None:
            names = [object_name(tag=BATCH_TAG, path=path) for path, _, _, _ in entries]
            output = b"".join(
                batch_answer(name=name, content=content, object_id=object_id, kind=kind)
                for name, (_, content, object_id, kind) in zip(names, entries)
            )
            expected = [content for _, content, _, _ in entries]
            answered = git.parse_batch(names=names, output=output)
            assert list(answered) == expected, f"names {names!r}, output {output!r}"
            if entries:
                with pytest.raises(expected_exception=refused):
                    git.parse_batch(names=names, output=output[:-1])
            with pytest.raises(expected_exception=refused):
                git.parse_batch(names=[*names, UNANSWERED_NAME], output=output)

        the_position_property()
        accepted = []
        for case, output in MALFORMED_OUTPUTS:
            try:
                git.parse_batch(names=[ONE_NAME], output=output)
            except refused:
                continue
            accepted.append(case)
    assert accepted == [], f"parse_batch accepted the outputs {accepted} for the one name {ONE_NAME!r} (design D9)"


# --- Issue #169 AC-2: the tree listing keeps each object id (design D3 "Reading") -----------------------------------
NAME_PARSE_TREE = "parse_tree"
NAME_TREE_ENTRY = "TreeEntry"
FIELD_OBJECT_ID = "object_id"
#: Object ids of one repeated digit, as `OBJECT_ID`: a SHA-256 id, and the commit a submodule's entry names.
SHA256_OBJECT_ID = "2" * 64
SUBMODULE_OBJECT_ID = "3" * 40
#: A literal `ls-tree -r -z --full-tree` output (git-scm.com git-ls-tree, OUTPUT FORMAT): `<mode> SP <type> SP
#: <object> TAB <path>`, each record ending in NUL and its path not quoted.
LS_TREE_OUTPUT = (
    b"100644 blob 1111111111111111111111111111111111111111\tlib/tool.py\x00"
    b"100755 blob 2222222222222222222222222222222222222222222222222222222222222222\tbin/run me\x00"
    b"160000 commit 3333333333333333333333333333333333333333\tvendor/module\x00"
)
#: Each record of `LS_TREE_OUTPUT` as mode, type, object id and path.
PARSED_RECORDS: Tuple[Tuple[str, str, str, str], ...] = (
    ("100644", "blob", OBJECT_ID, "lib/tool.py"),
    ("100755", "blob", SHA256_OBJECT_ID, "bin/run me"),
    ("160000", "commit", SUBMODULE_OBJECT_ID, "vendor/module"),
)


def test_parse_tree_keeps_the_object_id() -> None:
    """Issue #169 AC-2, design D3 "Reading": `TREE_RECORD_RE` keeps a record's object id, so each `TreeEntry` of
    `parse_tree` carries it with its mode, type and path."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_PARSE_TREE, NAME_TREE_ENTRY))
        names = {field.name for field in fields(class_or_instance=git.TreeEntry)}
        assert FIELD_OBJECT_ID in names, f"TreeEntry has no field {FIELD_OBJECT_ID}, only {sorted(names)} (design D3)"
        entries = git.parse_tree(output=LS_TREE_OUTPUT)
    parsed = [(entry.mode, entry.kind, entry.object_id, entry.path) for entry in entries]
    assert parsed == list(PARSED_RECORDS), f"parse_tree read {parsed} from {LS_TREE_OUTPUT!r}"


# --- AC-3.1: the object names go to stdin ---------------------------------------------------------------------------


def test_names_only_on_stdin(tmp_path: Path) -> None:
    """AC-3.1: the cache read passes each `refs/tags/<tag>:<path>` name on the standard input of `cat-file --batch`,
    never as an argument, and answers by position."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        require_methods(owner=git.CacheGit, names=(METHOD_READ_BLOBS,))
        with fx.recording_processes() as record:
            cache = git.CacheGit(root=project.root, cache=framework.bare)
            answers = cache.read_blobs(tag=fx.OLDER_TAG, paths=READ_PATHS)
    assert list(answers) == READ_ANSWERS, f"read_blobs answered {answers!r} for {READ_PATHS}"
    names = [object_name(tag=fx.OLDER_TAG, path=path) for path in READ_PATHS]
    leaking = argv_with_object_names(record=record, names=names, paths=READ_PATHS)
    assert leaking == [], f"an object name is a command-line argument (AC-3.1): {leaking}"
    batches = record.git_commands(command=fx.CAT_FILE)
    assert batches, f"no git cat-file process read the objects: {[call.argv for call in record.git_processes()]}"
    for call in batches:
        assert BATCH_OPTION in call.git.arguments, f"{call.argv} is not cat-file {BATCH_OPTION}"
        operands = [argument for argument in call.git.arguments if not argument.startswith(fx.OPTION_PREFIX)]
        assert operands == [], f"{call.argv} names objects on its command line: {operands}"
    fed = fed_lines(inputs=record.inputs(command=fx.CAT_FILE))
    assert sorted(set(fed)) == sorted(set(names)), f"cat-file --batch read {fed!r} from stdin, not {names!r}"


# --- AC-3.4: every git call is isolated -----------------------------------------------------------------------------


def missing_calls(*, record: Any, expected: Sequence[Tuple[str, str]] = EXPECTED_CALLS) -> List[Tuple[str, str]]:
    """The calls of `expected` (`EXPECTED_CALLS` unless given) that no recorded git process made."""
    made = [call.git for call in record.git_processes() if call.git is not None]
    return [
        (command, argument)
        for command, argument in expected
        if not any(call.command == command and argument in call.arguments for call in made)
    ]


def call_option_failures(*, record: Any, cache: Path) -> List[str]:
    """§ Git calls' additions to the prefix: `--git-dir=<cache>` on the cache read, and the monitor and the optional
    locks off on `status`."""
    failures: List[str] = []
    for call in record.git_commands(command=fx.CAT_FILE):
        named = call.git.option_value(prefix=fx.GIT_DIR_OPTION)
        if named is None or Path(named).resolve() != cache.resolve():
            failures.append(f"{call.argv} does not name {fx.GIT_DIR_OPTION}{cache}")
    for call in record.git_commands(command=fx.STATUS):
        if fx.FSMONITOR_OFF not in call.git.configs() or fx.NO_OPTIONAL_LOCKS not in call.git.options:
            failures.append(f"{call.argv} lacks -c {fx.FSMONITOR_OFF} or {fx.NO_OPTIONAL_LOCKS} before status")
    return failures


def origin_uses(*, record: Any, origin: Path) -> List[List[str]]:
    """Every recorded git argv that names the project's `origin`, as a remote or by its path."""
    forms = (str(origin), origin.as_posix())
    return [
        call.argv
        for call in record.git_processes()
        if any(element == fx.ORIGIN or any(form in element for form in forms) for element in call.argv)
    ]


def test_every_call_is_isolated(tmp_path: Path) -> None:
    """AC-3.4: every git process the runner starts is an isolated git call: § Git calls' prefix, the child mapping of
    `listing_env()`, nothing read from `credentials/` and never the project's remote."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    fx.write_bytes(path=project.root / CREDENTIALS_FILE, data=FAKE_TOKEN)
    exclude = project.root / INFO_EXCLUDE
    fx.write_bytes(path=exclude, data=(exclude.read_bytes() if exclude.is_file() else b"") + EXCLUDE_CREDENTIALS)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_PROJECT_GIT, NAME_CACHE_GIT))
        check = installer.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        require_methods(owner=git.ProjectGit, names=PROJECT_GIT_METHODS)
        require_methods(owner=git.CacheGit, names=(METHOD_READ_BLOBS,))
        for variable in ASKPASS_VARIABLES:
            patch.setenv(name=variable, value=ASKPASS_PROGRAM)
        patch.setenv(name=TERMINAL_PROMPT_VARIABLE, value=TERMINAL_PROMPT_ON)
        expected_env = check.listing_env()
        with fx.recording_opens() as opened, fx.recording_processes() as record:
            project_git = git.ProjectGit(root=project.root)
            top_level = project_git.top_level()
            common_dir = project_git.common_dir()
            branch = project_git.branch()
            status = project_git.status()
            answers = git.CacheGit(root=project.root, cache=framework.bare).read_blobs(
                tag=fx.OLDER_TAG, paths=(fx.TOOL_SOURCE,)
            )
    assert missing_calls(record=record) == [], f"git calls not made: {[call.argv for call in record.git_processes()]}"
    assert fx.isolation_failures(record=record, root=project.root, env=expected_env) == []
    assert call_option_failures(record=record, cache=framework.bare) == []
    assert origin_uses(record=record, origin=project.origin) == [], "a git call names the project's remote (AC-3.4)"
    assert opened.with_part(name=CREDENTIALS_DIR) == [], "a path under credentials/ was opened (AC-3.4)"
    assert Path(top_level).resolve() == project.root.resolve(), top_level
    assert Path(common_dir).resolve() == (project.root / fx.GIT_DIR_NAME).resolve(), common_dir
    assert branch == TRUNK, branch
    assert status == CLEAN_STATUS, status
    assert list(answers) == [fx.TOOL_OLDER], answers


# --- AC-3.4: a git-redirecting variable changes no call -------------------------------------------------------------


def nothing_excluded(*, key: str) -> bool:
    """`fx.collect`'s exclusion for a whole snapshot: it keeps every path, `.git/` and all of it included."""
    return False


def whole_snapshot(*, root: Path) -> Dict[str, Optional[bytes]]:
    """Each path under `root`, `.git/` included with nothing set aside: a cache made in the decoy's git directory
    changes it, which `snapshot_with_git` would not show."""
    return fx.collect(root=root, excluded=nothing_excluded)


def install_argv(*, source: str) -> List[str]:
    """`install` of the older release from `source` (design § Operability "Running it"): the trees are the project's
    present ones, and no group is chosen."""
    return [INSTALL_VERB, RELEASE_OPTION, fx.OLDER_TAG, SOURCE_OPTION, source]


def files_at(*, root: Path, paths: Sequence[str]) -> Dict[str, Optional[bytes]]:
    """Each of `paths` mapped to the bytes of its file under `root`, None where no file is."""
    return {path: (root / path).read_bytes() if (root / path).is_file() else None for path in paths}


def redirected_children(*, record: Any) -> List[List[str]]:
    """Every recorded git process given a redirecting variable: its child mapping holds one, or it has no mapping and
    so inherits this process's environment, which holds both."""
    redirected: List[List[str]] = []
    for call in record.git_processes():
        env = call.kwargs.get(fx.KWARG_ENV)
        names = {str(name).upper() for name in env} if isinstance(env, Mapping) else None
        if names is None or any(variable in names for variable in REDIRECTING_VARIABLES):
            redirected.append(call.argv)
    return redirected


def test_redirecting_variables_ignored(tmp_path: Path) -> None:
    """AC-3.4: with `GIT_DIR` and `GIT_WORK_TREE` naming a decoy repository in the engine's own environment, `install`
    reads the fixture framework and writes the project, the decoy is unchanged, and every git process carries § Git
    calls' prefix and a child mapping without either variable."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    decoy = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,), name=DECOY_NAME)
    decoy_before = whole_snapshot(root=decoy.root)
    expected = fx.installed_files(tag=fx.OLDER_TAG, parts=INSTALL_PARTS)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        cli = installer.module(name=CLI_MODULE, names=(NAME_MAIN,))
        check = installer.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        patch.setenv(name=GIT_DIR_VARIABLE, value=str(decoy.root / fx.GIT_DIR_NAME))
        patch.setenv(name=GIT_WORK_TREE_VARIABLE, value=str(decoy.root))
        patch.chdir(path=project.root)
        expected_env = check.listing_env()
        with fx.recording_processes() as record:
            exit_status = cli.main(argv=install_argv(source=framework.url))
    calls = [call.argv for call in record.git_processes()]
    assert exit_status == EXIT_SUCCESS, f"install exited {exit_status} with {REDIRECTING_VARIABLES} on a decoy: {calls}"
    assert missing_calls(record=record, expected=INSTALL_CALLS) == [], f"install did not make these calls: {calls}"
    assert fx.isolation_failures(record=record, root=project.root, env=expected_env) == []
    assert redirected_children(record=record) == [], f"a git process got {REDIRECTING_VARIABLES} (AC-3.4)"
    assert origin_uses(record=record, origin=project.origin) == [], "a git call names the project's remote (AC-3.4)"
    assert files_at(root=project.root, paths=sorted(expected)) == expected, "install did not write the fixture's files"
    assert (project.root / LOCK_PATH).is_file(), f"install wrote no {LOCK_PATH}"
    cache = fx.cache_dir_for(common_dir=project.root / fx.GIT_DIR_NAME, source=framework.url)
    assert cache.is_dir(), f"{cache} is not a directory: the source's cache is not in the project's git common dir (D8)"
    assert whole_snapshot(root=decoy.root) == decoy_before, "install changed the decoy repository (AC-3.4)"


#: What `git config --get` prints for the two settings with which a fixture's git starts no automatic maintenance.
NO_AUTOMATIC_MAINTENANCE_VALUES = {"maintenance.auto": "false", "gc.auto": "0"}


def test_a_fixture_repository_starts_no_automatic_maintenance(tmp_path: Path) -> None:
    """Every git command of a fixture repository sees `maintenance.auto` false and `gc.auto` 0, so a fixture's `git
    commit` starts no detached `git maintenance run --auto` that could still hold `.git/objects/maintenance.lock` when
    a test snapshots the repository: CI run 52579297226 failed `test_redirecting_variables_ignored` so, its decoy
    snapshot before the install holding the lock and the one after it not."""
    decoy = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,), name=DECOY_NAME)
    seen = {name: decoy.git(args=["config", "--get", name]).strip() for name in NO_AUTOMATIC_MAINTENANCE_VALUES}
    assert seen == NO_AUTOMATIC_MAINTENANCE_VALUES, (
        f"a fixture's git sees {seen}, not {NO_AUTOMATIC_MAINTENANCE_VALUES}"
    )


# --- Issue #170: the three-way merge (design D6 "The call", "No labels") --------------------------------------------
METHOD_MERGE_FILE = "merge_file"
#: D6 "The call": `ProjectGit.merge_file(current, base, other)`, each passed by name.
MERGE_FILE_PARAMETERS = ("current", "base", "other")
MERGE_FILE_COMMAND = "merge-file"
#: D6 "The call": `-p` sends the result to standard output and `-q` prints no conflict warning (git-scm.com
#: git-merge-file, OPTIONS); the three file operands follow them.
MERGE_FILE_OPTIONS: Tuple[str, ...] = ("-p", "-q")
MERGE_FILE_OPERANDS = 3
#: D6 "No labels, no `--object-id`".
LABEL_OPTION = "-L"
OBJECT_ID_OPTION = "--object-id"
MERGE_BASE = b"one\ntwo\nthree\nfour\nfive\n"
#: The project changed the first line and the release the last: no two changes touch, so the merge is clean.
MERGE_CURRENT = b"ONE\ntwo\nthree\nfour\nfive\n"
MERGE_OTHER = b"one\ntwo\nthree\nfour\nFIVE\n"
#: `<current>` with "all changes that lead from `<base>` to `<other>`" (git-scm.com git-merge-file, DESCRIPTION).
MERGED = b"ONE\ntwo\nthree\nfour\nFIVE\n"
#: Both sides changed the third line, each its own way: one conflict, exit status 1 (git-scm.com git-merge-file, EXIT
#: STATUS).
CONFLICT_CURRENT = b"one\ntwo\nthree (project)\nfour\nfive\n"
CONFLICT_OTHER = b"one\ntwo\nthree (release)\nfour\nfive\n"
#: What each `merge-file` process of `test_merge_file_clean_and_conflict` must find in its operands, in its order.
MERGE_OPERAND_CONTENTS: Tuple[Tuple[bytes, bytes, bytes], ...] = (
    (MERGE_CURRENT, MERGE_BASE, MERGE_OTHER),
    (CONFLICT_CURRENT, MERGE_BASE, CONFLICT_OTHER),
)
#: D6: an exit status that is neither 0 (clean) nor 1 to 127 (the number of conflicts, truncated to 127) is an error;
#: git's "negative on error" reaches the engine as a negative or a large status.
ERROR_STATUSES = (-1, 128, 255)


def require_parameters(*, method: Any, names: Sequence[str]) -> None:
    """Each of `names` is a parameter of `method`, so a call that passes it by name reaches it."""
    parameters = inspect.signature(obj=method).parameters
    missing = [name for name in names if name not in parameters]
    assert missing == [], f"{method.__qualname__} takes no parameter {missing} (design D6 'The call')"


@dataclass(frozen=True)
class MergeOperands:
    """The file operands of one `git merge-file` process as it started, and each one's bytes then (None for an operand
    that was not a file)."""

    paths: Tuple[str, ...]
    contents: Tuple[Optional[bytes], ...]


def file_operands(*, call: Any) -> Tuple[str, ...]:
    """The arguments of one git call (`fx.GitCall`) that are not options: a `merge-file` call's file operands."""
    return tuple(argument for argument in call.arguments if not argument.startswith(fx.OPTION_PREFIX))


@contextlib.contextmanager
def reading_merge_operands() -> Iterator[List[MergeOperands]]:
    """Record the file operands of every `git merge-file` process one block starts, with their bytes as it starts (the
    engine removes them after the call); each start is delegated to the `subprocess.Popen` in place."""
    seen: List[MergeOperands] = []
    delegate = subprocess.Popen

    def reading_popen(*args: Any, **kwargs: Any) -> Any:
        call = fx.git_call_of(argv=fx.argv_of(args=args, kwargs=kwargs))
        if call is not None and call.command == MERGE_FILE_COMMAND:
            paths = file_operands(call=call)
            contents = tuple(Path(path).read_bytes() if Path(path).is_file() else None for path in paths)
            seen.append(MergeOperands(paths=paths, contents=contents))
        return delegate(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=subprocess, name=fx.ATTRIBUTE_POPEN, value=reading_popen)
        yield seen


def merge_argument_failures(*, calls: Sequence[Any]) -> List[str]:
    """Each way a recorded `merge-file` process breaks D6: `-p -q`, then three absolute file operands in one directory,
    and never a `-L` label or `--object-id`."""
    failures: List[str] = []
    for call in calls:
        arguments = call.git.arguments
        operands = arguments[len(MERGE_FILE_OPTIONS) :]
        if arguments[: len(MERGE_FILE_OPTIONS)] != MERGE_FILE_OPTIONS:
            failures.append(f"{call.argv}: merge-file's arguments do not start with {' '.join(MERGE_FILE_OPTIONS)}")
        if len(operands) != MERGE_FILE_OPERANDS or not all(Path(operand).is_absolute() for operand in operands):
            failures.append(f"{call.argv}: merge-file does not take three absolute file operands after its options")
        if LABEL_OPTION in arguments or any(argument.startswith(OBJECT_ID_OPTION) for argument in arguments):
            failures.append(f"{call.argv} names a {LABEL_OPTION} label or {OBJECT_ID_OPTION} (design D6 'No labels')")
        if len({Path(operand).parent for operand in operands}) != 1:
            failures.append(f"{call.argv}: its file operands are not in one directory (design D6 'The call')")
    return failures


def test_merge_file_clean_and_conflict(tmp_path: Path) -> None:
    """AC-3.2, AC-3.3, UB-8, design D6 "The call" and "No labels": `ProjectGit.merge_file` gives a clean merge's literal
    bytes and None for a conflict, each through one isolated `git merge-file -p -q <current> <base> <other>` over files
    in a fresh temporary directory, never in the project."""
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    before = fx.snapshot(root=project.root)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_PROJECT_GIT,))
        check = installer.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        require_methods(owner=git.ProjectGit, names=(METHOD_MERGE_FILE,))
        require_parameters(method=git.ProjectGit.merge_file, names=MERGE_FILE_PARAMETERS)
        expected_env = check.listing_env()
        project_git = git.ProjectGit(root=project.root)
        with fx.recording_processes() as record, reading_merge_operands() as operands:
            clean = project_git.merge_file(current=MERGE_CURRENT, base=MERGE_BASE, other=MERGE_OTHER)
            conflict = project_git.merge_file(current=CONFLICT_CURRENT, base=MERGE_BASE, other=CONFLICT_OTHER)
    calls = record.git_commands(command=MERGE_FILE_COMMAND)
    argvs = [call.argv for call in record.git_processes()]
    assert clean == MERGED, f"the clean merge gave {clean!r}, not {MERGED!r} (AC-3.2): {argvs}"
    assert conflict is None, f"the conflicting merge gave {conflict!r}, not None (AC-3.3): {argvs}"
    assert len(calls) == len(MERGE_OPERAND_CONTENTS), f"not one git merge-file process per merge_file call: {argvs}"
    prefix = fx.ISOLATION_PREFIX
    unprefixed = [call.argv for call in calls if tuple(call.argv[1 : 1 + len(prefix)]) != prefix]
    assert unprefixed == [], f"these merge-file calls do not start with git {' '.join(prefix)} (UB-8): {unprefixed}"
    assert fx.isolation_failures(record=record, root=project.root, env=expected_env) == []
    assert merge_argument_failures(calls=calls) == []
    given = tuple(operand.contents for operand in operands)
    assert given == MERGE_OPERAND_CONTENTS, f"the operands held {given!r}, not current, base and other in order (D6)"
    directories = [Path(operand.paths[0]).parent for operand in operands]
    assert len(set(directories)) == len(directories), f"two merge_file calls shared one directory: {directories}"
    left = [str(directory) for directory in directories if directory.exists()]
    assert left == [], f"merge_file left its temporary directories behind: {left}"
    assert fx.snapshot(root=project.root) == before, "merge_file changed the project"


class ExitingRun:
    """A `subprocess.run` stand-in that starts no process: it records each call's argv and ends it with `status`."""

    def __init__(self, *, status: int) -> None:
        self.status = status
        self.argvs: List[List[str]] = []

    def __call__(self, *args: Any, **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        argv = fx.argv_of(args=args, kwargs=kwargs)
        self.argvs.append(argv)
        return subprocess.CompletedProcess(args=argv, returncode=self.status)

    def commands(self) -> List[str]:
        """The git subcommand of each recorded call, "" for a call that does not start git."""
        calls = [fx.git_call_of(argv=argv) for argv in self.argvs]
        return [call.command if call is not None else "" for call in calls]


@pytest.mark.parametrize(argnames="status", argvalues=ERROR_STATUSES)
def test_merge_file_error_raises(tmp_path: Path, status: int) -> None:
    """UB-8, design D6 "The call": a `merge-file` exit status outside 0 (clean) and 1 to 127 (conflicts) is an error,
    so `merge_file` raises `GitCallError` naming the step, rather than giving a result or None."""
    stand_in = ExitingRun(status=status)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_PROJECT_GIT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_GIT_CALL_ERROR,))
        require_methods(owner=git.ProjectGit, names=(METHOD_MERGE_FILE,))
        require_parameters(method=git.ProjectGit.merge_file, names=MERGE_FILE_PARAMETERS)
        project_git = git.ProjectGit(root=tmp_path)
        patch.setattr(target=subprocess, name=fx.ATTRIBUTE_RUN, value=stand_in)
        with pytest.raises(expected_exception=errors.GitCallError) as raised:
            project_git.merge_file(current=CONFLICT_CURRENT, base=MERGE_BASE, other=CONFLICT_OTHER)
    assert stand_in.commands() == [MERGE_FILE_COMMAND], f"merge_file ran {stand_in.argvs}, not one git merge-file"
    message = raised.value.message
    assert MERGE_FILE_COMMAND in message, f"the GitCallError {message!r} of status {status} does not name the step"


# --- #171 AC-3.3: a revert that exits otherwise than 0 or 1 ---------------------------------------------------------


class RevertExits:
    """A stand-in for `subprocess.run`, as `test_framework_installer_commands.FailingGit` stands in for one: a git call
    whose `fx.git_call_of` subcommand is `revert` is not run and exits `status`, `REVERT_FAILURE` written to the
    standard error file it was given; every other call goes to `fx.REAL_RUN`. `reverts` lists the argv of each revert
    call it answered."""

    def __init__(self, *, status: int) -> None:
        self.status = status
        self.reverts: List[List[str]] = []

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        argv = fx.argv_of(args=args, kwargs=kwargs)
        call = fx.git_call_of(argv=argv)
        if call is None or call.command != REVERT_COMMAND:
            return fx.REAL_RUN(*args, **kwargs)
        self.reverts.append(argv)
        message = REVERT_FAILURE.format(status=self.status).encode(encoding=TEXT_ENCODING)
        target: Any = kwargs.get(KWARG_STDERR)
        if hasattr(target, ATTRIBUTE_WRITE):
            target.write(message)  # a file object's write takes its data positionally
        return subprocess.CompletedProcess(args=argv, returncode=self.status, stdout=b"", stderr=message)


def test_revert_merge_raises_on_other_exits(tmp_path: Path) -> None:
    """#171 AC-3.3, design D4 step 7: with `subprocess.run` replaced by `RevertExits` for each exit in turn,
    `ProjectGit.revert_merge` returns for exits 0 and 1, and for 2 and 128 raises `errors.GitCallError` whose message
    names the revert's step with the merge, the exit and the stand-in's standard error; each exit's call is exactly one
    revert, whose last argument is the merge."""
    merge = OBJECT_ID
    raised: Dict[int, Optional[str]] = {}
    reverts: Dict[int, List[List[str]]] = {}
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_PROJECT_GIT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_GIT_CALL_ERROR,))
        require_methods(owner=git.ProjectGit, names=(METHOD_REVERT_MERGE,))
        project_git = git.ProjectGit(root=tmp_path)
        for status in (*REVERT_ACCEPTED_EXITS, *REVERT_FAILED_EXITS):
            seam = RevertExits(status=status)
            with pytest.MonkeyPatch.context() as seam_patch:
                seam_patch.setattr(target=subprocess, name=fx.ATTRIBUTE_RUN, value=seam)
                try:
                    project_git.revert_merge(merge=merge)
                except errors.GitCallError as error:
                    raised[status] = error.message
                else:
                    raised[status] = None
            reverts[status] = seam.reverts
    unanswered = {status: calls for status, calls in reverts.items() if len(calls) != 1 or calls[0][-1] != merge}
    assert unanswered == {}, f"the stand-in did not answer exactly one revert of {merge} for these exits: {unanswered}"
    refused = {status: raised[status] for status in REVERT_ACCEPTED_EXITS if raised[status] is not None}
    assert refused == {}, f"revert_merge raised for an exit design D4 step 7 accepts: {refused}"
    step = REVERT_STEP.format(merge=merge)
    unnamed: Dict[int, object] = {}
    for status in REVERT_FAILED_EXITS:
        message = raised[status]
        texts = (step, REVERT_EXITED.format(status=status), REVERT_FAILURE.format(status=status))
        if message is None or any(text not in message for text in texts):
            unnamed[status] = message
    assert unnamed == {}, f"revert_merge did not raise GitCallError naming the step, exit and error: {unnamed}"
