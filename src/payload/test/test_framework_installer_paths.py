"""Tests of the installer engine's path checks, ``framework_installer.paths`` (issue #168, ``tasks.md`` task 2.1;
AC-2.2, AC-2.3; design § Security Considerations "Paths from tree listings and the lock").

Why these criteria: no path that ``checked_path`` accepts holds a line break or a backslash, so the checksum file
needs no ``sha256sum`` escaping and holds one plain line per file (AC-2.2, design § Lock and checksum file); and no
accepted path, and no target ``target_on_disk`` accepts, leaves the project root, so ``sha256sum --check`` at the root
reads the files the lock records (AC-2.3).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as
``test_framework_installer_git.py`` loads it. The engine is loaded by ``load_installer(monkeypatch=...)`` in each test's
own body, inside its ``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a ``@given``
function (the ``tasks.md`` preamble). A missing ``paths.py`` therefore fails each test on that assertion.

What the tests read of ``framework_installer.paths`` (design § Components names the functions; the call shapes are
these):

* ``checked_path(*, text, what)``: returns for a path the rule accepts, and raises an ``errors.InstallerError`` (the
  base of the engine's exceptions, design § Components) for a path it refuses. ``text`` is a ``str``: a name that is
  not UTF-8 reaches it as the ``surrogateescape`` decoding of its bytes, so it holds a lone surrogate. ``what`` says
  which path it is.
* ``target_on_disk(*, root, path)``: ``root`` is a ``Path`` and ``path`` an install path (``/``-separated text). It
  returns when no component of ``path`` below ``root`` is a link, and raises an ``errors.InstallerError`` when one is.

The rule, as the oracle ``refused_by_rule`` writes it, refuses exactly these paths (design § Security):

* empty, absolute (a leading ``/``), or holding a ``\\``;
* a component that is empty, ``.`` or ``..`` (so a leading, doubled or trailing ``/`` is refused);
* a ``:``, a control character or a non-UTF-8 name. A control character is one of Unicode general category ``Cc``
  (U+0000 to U+001F and U+007F to U+009F);
* a component that is ``.git`` or ``git~1`` in any case of its letters (git ``path.c`` ``is_ntfs_dotgit``); no other
  character case-folds to one of those letters;
* a component that ends in a space (U+0020) or a period (U+002E), the two characters Windows trims from a name's end,
  so a component that ends in a no-break space is accepted.

Rows:

* ``test_checked_path_refuses_exactly_the_rule``: Hypothesis over path texts built from components that sit on each
  side of every clause, from the rule's characters and from any text. ``checked_path`` refuses a text exactly when
  ``refused_by_rule`` does. Example paths, one or more per clause and accepted look-alikes of each, are judged the
  same way, so every clause is exercised on every run.
* ``test_target_on_disk_refuses_links``: in a root that holds directory links to a directory outside it, made with
  the host's kind of directory link (a junction on Windows, which needs no privilege; a symlink wherever the host can
  make one), ``target_on_disk`` refuses a target that is a directory link, a target whose parent below the
  root is one, a target with a link deeper below the root among its ancestors and, for symlinks, a target that is a
  file symlink. It accepts an existing and a missing target in a real directory beside the links, a target whose
  directories do not exist yet, and a target below a root that is itself reached through a link: only the components
  below the root are judged. At least one kind of link is made on every host, so the refusals are asserted on each.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_paths.py`` (no git, no network).
"""

from __future__ import annotations

import importlib.util
import sys
import unicodedata
from pathlib import Path
from types import ModuleType
from typing import List, Tuple, Type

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
PATHS_MODULE = "paths"
ERRORS_MODULE = "errors"
NAME_CHECKED_PATH = "checked_path"
NAME_TARGET_ON_DISK = "target_on_disk"
NAME_INSTALLER_ERROR = "InstallerError"
#: The `what` every `checked_path` call of these tests passes.
WHAT = "install path"

# --- The path rule (design § Security, "Paths from tree listings and the lock") -------------------------------------
TEXT_ENCODING = "utf-8"
SURROGATE_ESCAPE = "surrogateescape"
SEPARATOR = "/"
CONTROL_CATEGORY = "Cc"
#: The characters the rule refuses anywhere in a path.
REFUSED_CHARACTERS = frozenset({"\\", ":"})
#: The components the rule refuses: empty, `.` and `..`.
DOT_COMPONENTS = frozenset({"", ".", ".."})
#: The names the rule refuses in any case (git `path.c` `is_ntfs_dotgit`), lower case.
GIT_NAMES = frozenset({".git", "git~1"})
#: The characters a refused component ends in: a space and a period.
TRIMMED_ENDINGS = (" ", ".")
#: A component whose name is not UTF-8: the `surrogateescape` decoding of its bytes.
NON_UTF8_COMPONENT = b"t\xffol.py".decode(encoding=TEXT_ENCODING, errors=SURROGATE_ESCAPE)
PROPERTY_EXAMPLES = 400
COMPONENT_MAX_SIZE = 8
PATH_MAX_COMPONENTS = 5

#: One or more paths per clause of the rule, each named by the clause it breaks.
REFUSED_EXAMPLES: Tuple[Tuple[str, str], ...] = (
    ("empty", ""),
    ("absolute", "/scripts/tool.py"),
    ("absolute-double-separator", "//server/share/tool.py"),
    ("backslash", "scripts\\tool.py"),
    ("backslash-only", "\\"),
    ("empty-component", "scripts//tool.py"),
    ("trailing-separator", ".claude/hooks/"),
    ("dot-component", "./scripts/tool.py"),
    ("dot-component-inside", "scripts/./tool.py"),
    ("dot-dot-component", "../x"),
    ("dot-dot-inside", "scripts/../../x"),
    ("dot-dot-last", "scripts/.."),
    ("colon", "scripts/tool.py:stream"),
    ("drive-letter", "C:/scripts/tool.py"),
    ("alternate-data-stream", ".git::$INDEX_ALLOCATION/config"),
    ("control-nul", "scripts/to\x00ol.py"),
    ("control-tab", "scripts/tool\t.py"),
    ("control-line-feed", "scripts/tool\n.py"),
    ("control-carriage-return", "scripts/tool.py\r"),
    ("control-unit-separator", "scripts/\x1ftool.py"),
    ("control-delete", "scripts/tool\x7f.py"),
    ("control-c1-first", "scripts/tool\x80.py"),
    ("control-next-line", "scripts/tool\x85.py"),
    ("control-c1-last", "scripts/tool\x9f.py"),
    ("non-utf-8", f"scripts/{NON_UTF8_COMPONENT}"),
    ("lone-high-surrogate", "scripts/\ud800.py"),
    ("dot-git", ".git"),
    ("dot-git-parent", ".git/config"),
    ("dot-git-upper", "a/.GIT/hooks/pre-commit"),
    ("dot-git-mixed", "a/.gIt"),
    ("git-short-name", "git~1/config"),
    ("git-short-name-upper", "a/GIT~1"),
    ("git-short-name-mixed", "Git~1/HEAD"),
    ("dot-git-trailing-period", ".git./config"),
    ("dot-git-trailing-space", ".git /config"),
    ("git-short-name-trailing-period", "git~1./config"),
    ("trailing-space-directory", "scripts /tool.py"),
    ("trailing-space-file", "scripts/tool.py "),
    ("trailing-period-directory", "scripts./tool.py"),
    ("trailing-period-file", "scripts/tool."),
    ("three-periods", "scripts/.../tool.py"),
)
#: Paths that look like a refused one and break no clause.
ACCEPTED_EXAMPLES: Tuple[str, ...] = (
    "scripts/tool.py",
    ".claude/rules/house rules.md",
    ".kiro/steering/product.md",
    ".githooks/pre-commit",
    ".gitignore",
    "a/.gitattributes",
    "a/.git-x/b",
    "a/x.git",
    "a/.git~1",
    "git~10/x",
    "git~2",
    "agit~1",
    "git~1a/b",
    "a..b/c",
    ".a/b",
    " a/b",
    "a/ b",
    "~/x",
    "é/ü.md",
    "a\u00a0/b",
    "a\u200b",
)

#: Components that sit on each side of a clause of the rule.
EDGE_COMPONENTS: Tuple[str, ...] = (
    "",
    ".",
    "..",
    "...",
    ".git",
    ".GIT",
    ".gIt",
    "git~1",
    "GIT~1",
    "gIt~1",
    ".git.",
    ".git ",
    "git~1.",
    "git~1 ",
    ".gitignore",
    ".githooks",
    ".git~1",
    "git~10",
    "git~2",
    "agit~1",
    "a.",
    "a ",
    " a",
    ".a",
    "a..b",
    "~",
    "house rules.md",
    "tool.py",
    "C:",
    "x:y",
    "a\\b",
    "é",
    "a\u00a0",
    NON_UTF8_COMPONENT,
)
#: The characters of every clause: letters of `.git` and `git~1` in both cases, `.`, `~`, `1`, a space, `\` and `:`,
#: `Cc` controls at each end of C0 and C1, characters that are neither (a no-break space, a zero-width space, a letter
#: outside ASCII), and lone surrogates.
RULE_CHARACTERS: Tuple[str, ...] = (
    "a",
    "g",
    "i",
    "t",
    "G",
    "I",
    "T",
    ".",
    "~",
    "1",
    " ",
    "\\",
    ":",
    "\x00",
    "\t",
    "\n",
    "\r",
    "\x1f",
    "\x7f",
    "\x80",
    "\x85",
    "\x9f",
    "\u00a0",
    "\u200b",
    "é",
    "\udc80",
    "\udcff",
)
COMPONENTS = st.one_of(
    st.sampled_from(EDGE_COMPONENTS),
    st.text(alphabet=st.sampled_from(RULE_CHARACTERS), max_size=COMPONENT_MAX_SIZE),
    st.text(max_size=COMPONENT_MAX_SIZE),
)
PATH_TEXTS = st.lists(elements=COMPONENTS, min_size=1, max_size=PATH_MAX_COMPONENTS).map(SEPARATOR.join)

# --- The link tree of `test_target_on_disk_refuses_links` -----------------------------------------------------------
OUTSIDE_DIR = "outside"
ROOT_DIR = "root"
REAL_DIR = "real"
DEEPER_DIR = "deeper"
EXISTING_NAME = "file.txt"
MISSING_NAME = "new.txt"
FILE_LINK_NAME = "file-link.txt"
NEW_DIRS = "new/dir"
OUTSIDE_BYTES = b"outside the root\n"
INSIDE_BYTES = b"inside the root\n"
KIND_JUNCTION = "junction"
KIND_SYMLINK = "symlink"
LINK_SUFFIX = "-link"
LINKED_ROOT_SUFFIX = "-root"
NO_LINK_MADE = (
    "this host made neither a junction nor a directory symlink, so no link refusal of target_on_disk was asserted"
)


# --- The oracle of the path rule ------------------------------------------------------------------------------------


def is_control(*, character: str) -> bool:
    """A control character: Unicode general category `Cc`."""
    return unicodedata.category(character) == CONTROL_CATEGORY


def is_utf8(*, text: str) -> bool:
    """`text` encodes as UTF-8: it holds no lone surrogate."""
    try:
        text.encode(encoding=TEXT_ENCODING)
    except UnicodeEncodeError:
        return False
    return True


def component_refused(*, component: str) -> bool:
    """The rule's clauses on one component: empty, `.` or `..`; `.git` or `git~1` in any case; a trailing space or
    period."""
    if component in DOT_COMPONENTS or component.lower() in GIT_NAMES:
        return True
    return component.endswith(TRIMMED_ENDINGS)


def refused_by_rule(*, text: str) -> bool:
    """The rule of design § Security "Paths from tree listings and the lock" refuses `text`."""
    if not text or text.startswith(SEPARATOR):
        return True
    if any(character in REFUSED_CHARACTERS or is_control(character=character) for character in text):
        return True
    if not is_utf8(text=text):
        return True
    return any(component_refused(component=component) for component in text.split(sep=SEPARATOR))


def oracle_disagreements() -> List[str]:
    """The examples the oracle itself judges against their list: the examples and the oracle state one rule."""
    accepted = [case for case, text in REFUSED_EXAMPLES if not refused_by_rule(text=text)]
    refused = [text for text in ACCEPTED_EXAMPLES if refused_by_rule(text=text)]
    return [*(f"refused example {case} passes the oracle" for case in accepted), *(f"{text!r}" for text in refused)]


def is_refused(*, paths: ModuleType, refusal: Type[BaseException], text: str) -> bool:
    """`checked_path` refuses `text` with the engine's error; any other exception fails the calling test."""
    try:
        paths.checked_path(text=text, what=WHAT)
    except refusal:
        return True
    return False


def verdict(*, refused: bool) -> str:
    return "refuses" if refused else "accepts"


# --- The path rule --------------------------------------------------------------------------------------------------


def test_checked_path_refuses_exactly_the_rule() -> None:
    """Design § Security "Paths from tree listings and the lock" (AC-2.2, AC-2.3): `checked_path` refuses a path
    exactly when the rule does, over generated paths and over one or more examples per clause."""
    assert oracle_disagreements() == [], "the examples and the test's oracle state different rules"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        paths = installer.module(name=PATHS_MODULE, names=(NAME_CHECKED_PATH,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
        refusal = errors.InstallerError

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(text=PATH_TEXTS)
        def the_path_rule(text: str) -> None:
            expected = refused_by_rule(text=text)
            judged = is_refused(paths=paths, refusal=refusal, text=text)
            assert judged == expected, (
                f"checked_path {verdict(refused=judged)} {text!r}; the rule {verdict(refused=expected)} it"
            )

        the_path_rule()
        wrongly_accepted = [
            (case, text) for case, text in REFUSED_EXAMPLES if not is_refused(paths=paths, refusal=refusal, text=text)
        ]
        wrongly_refused = [text for text in ACCEPTED_EXAMPLES if is_refused(paths=paths, refusal=refusal, text=text)]
    assert wrongly_accepted == [], f"checked_path accepted paths the rule refuses: {wrongly_accepted}"
    assert wrongly_refused == [], f"checked_path refused paths that break no clause of the rule: {wrongly_refused}"


# --- Links below the root -------------------------------------------------------------------------------------------


def make_junction(*, link: Path, target: Path) -> bool:
    """A junction at `link` to the directory `target`: made on Windows, where it needs no privilege; elsewhere there
    are none, and the answer is False."""
    if sys.platform == "win32":  # not os.name: mypy narrows on sys.platform, and CreateJunction is Windows-only
        import _winapi

        _winapi.CreateJunction(str(target), str(link))  # its parameters are positional-only
        return True
    return False


def symlinks_allowed(*, probe: Path, target: Path) -> bool:
    """A directory symlink at `probe` to `target`, made when the host allows it (a Windows host without the symlink
    privilege or developer mode refuses it)."""
    try:
        probe.symlink_to(target=target, target_is_directory=True)
    except (OSError, NotImplementedError):
        return False
    return True


def link_names(*, kind: str) -> Tuple[str, str]:
    """The link of `kind` at the top below the root, and the one inside its real directory."""
    link = f"{kind}{LINK_SUFFIX}"
    return link, f"{REAL_DIR}/{link}"


def make_link_tree(*, tmp_path: Path) -> Tuple[Path, Path, List[str]]:
    """The root, the directory outside it and the kinds of directory link this host made. Each kind gets a link at
    the top below the root and one inside its real directory, both to the outside directory, and a second root that
    is a link to the root; a symlink kind also gets a file symlink to a file outside."""
    outside = tmp_path / OUTSIDE_DIR
    root = tmp_path / ROOT_DIR
    fx.write_bytes(path=outside / EXISTING_NAME, data=OUTSIDE_BYTES)
    fx.write_bytes(path=outside / DEEPER_DIR / EXISTING_NAME, data=OUTSIDE_BYTES)
    fx.write_bytes(path=root / REAL_DIR / EXISTING_NAME, data=INSIDE_BYTES)
    kinds: List[str] = []
    top_junction, inner_junction = link_names(kind=KIND_JUNCTION)
    if make_junction(link=root / top_junction, target=outside):
        make_junction(link=root / inner_junction, target=outside)
        make_junction(link=tmp_path / f"{KIND_JUNCTION}{LINKED_ROOT_SUFFIX}", target=root)
        kinds.append(KIND_JUNCTION)
    top_symlink, inner_symlink = link_names(kind=KIND_SYMLINK)
    if symlinks_allowed(probe=root / top_symlink, target=outside):
        (root / inner_symlink).symlink_to(target=outside, target_is_directory=True)
        (tmp_path / f"{KIND_SYMLINK}{LINKED_ROOT_SUFFIX}").symlink_to(target=root, target_is_directory=True)
        (root / REAL_DIR / FILE_LINK_NAME).symlink_to(target=outside / EXISTING_NAME)
        kinds.append(KIND_SYMLINK)
    return root, outside, kinds


def accepted_targets(*, root: Path, tmp_path: Path, kinds: List[str]) -> List[Tuple[Path, str]]:
    """Targets with no link below their root: an existing and a missing file in the real directory beside the links,
    a file whose directories do not exist yet, and the real files below each root that is reached through a link."""
    targets = [
        (root, f"{REAL_DIR}/{EXISTING_NAME}"),
        (root, f"{REAL_DIR}/{MISSING_NAME}"),
        (root, f"{NEW_DIRS}/{MISSING_NAME}"),
    ]
    for kind in kinds:
        linked_root = tmp_path / f"{kind}{LINKED_ROOT_SUFFIX}"
        targets.append((linked_root, f"{REAL_DIR}/{EXISTING_NAME}"))
        targets.append((linked_root, f"{REAL_DIR}/{MISSING_NAME}"))
    return targets


def refused_targets(*, root: Path, tmp_path: Path, kinds: List[str]) -> List[Tuple[Path, str]]:
    """Targets with a link below their root: the link itself, a file through it as the parent, a file deeper below a
    link among its ancestors, the same below a root reached through a link, and a file symlink."""
    targets: List[Tuple[Path, str]] = []
    for kind in kinds:
        top, inner = link_names(kind=kind)
        targets.extend(
            [
                (root, top),
                (root, inner),
                (root, f"{top}/{EXISTING_NAME}"),
                (root, f"{top}/{MISSING_NAME}"),
                (root, f"{inner}/{DEEPER_DIR}/{EXISTING_NAME}"),
                (tmp_path / f"{kind}{LINKED_ROOT_SUFFIX}", f"{top}/{EXISTING_NAME}"),
            ]
        )
    if KIND_SYMLINK in kinds:
        targets.append((root, f"{REAL_DIR}/{FILE_LINK_NAME}"))
    return targets


def test_target_on_disk_refuses_links(tmp_path: Path) -> None:
    """Design § Security "Paths from tree listings and the lock" (AC-2.3): `target_on_disk` refuses a target that is a
    directory link or has one among its ancestors below the root, with the host's kind of directory link, and accepts
    every target with none."""
    root, outside, kinds = make_link_tree(tmp_path=tmp_path)
    assert kinds, NO_LINK_MADE
    outside_before = fx.snapshot(root=outside)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        paths = installer.module(name=PATHS_MODULE, names=(NAME_TARGET_ON_DISK,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
        refusal = errors.InstallerError
        wrongly_refused: List[Tuple[str, str, str]] = []
        for target_root, path in accepted_targets(root=root, tmp_path=tmp_path, kinds=kinds):
            try:
                paths.target_on_disk(root=target_root, path=path)
            except refusal as error:
                wrongly_refused.append((target_root.name, path, str(error)))
        wrongly_accepted: List[Tuple[str, str]] = []
        for target_root, path in refused_targets(root=root, tmp_path=tmp_path, kinds=kinds):
            try:
                paths.target_on_disk(root=target_root, path=path)
            except refusal:
                continue
            wrongly_accepted.append((target_root.name, path))
    assert wrongly_refused == [], f"target_on_disk refused targets with no link below their root: {wrongly_refused}"
    assert wrongly_accepted == [], f"target_on_disk accepted targets through a link (kinds {kinds}): {wrongly_accepted}"
    assert fx.snapshot(root=outside) == outside_before, "a target_on_disk call changed the directory outside the root"
