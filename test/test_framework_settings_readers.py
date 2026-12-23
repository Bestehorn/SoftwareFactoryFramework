"""Scans of the framework settings accessor and of the code that reads it (issue #91).

AC-2.6: the accessor `src/payload/scripts/framework_settings.py` uses only the standard library.
`test_the_accessor_imports_only_the_standard_library` reads the module as text, so it imports nothing it scans, walks
its AST for every `import` and `from … import`, top-level and nested, and compares each imported top-level module with
`sys.stdlib_module_names` (Python 3.10+, https://docs.python.org/3.10/library/sys.html#sys.stdlib_module_names), as
`test/test_gitlab_api_properties.py` `test_standard_library_only` does for the GitLab wrapper. This framework-only
suite runs on CI's Python 3.10 and may use that name; the shipped suites stay Python 3.9.

AC-7.5: no reader opens `config/delivery.json` or `config/gitlab.json` itself or names either file in a path constant.
`test_no_reader_opens_an_old_file` parses each reader the design names (design § Testing Strategy, § Correctness
Properties AC-7.5) and walks its AST for every string constant outside a docstring, f-string parts included, that holds
`delivery.json` or `gitlab.json`; a comment is no AST node, so comments are exempt, and so are the module, class and
function docstrings. It also finds every use of a path constant design D9 removes. The accessor, which owns the
one-release fallback to the old files, is not a reader and is not scanned.

Run: ``python scripts/run_tests.py test/test_framework_settings_readers.py``
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ACCESSOR_RELATIVE = "src/payload/scripts/framework_settings.py"
ACCESSOR = REPO_ROOT / ACCESSOR_RELATIVE
STDLIB_MODULE_NAMES = "stdlib_module_names"
MODULE_SEPARATOR = "."

# AC-7.5: each reader, relative to the repository root, with the path constants design D9 removes from it.
READERS: dict[str, tuple[str, ...]] = {
    "src/hooks/hooklib.py": ("DELIVERY_CONFIG",),
    "src/hooks/gate_merge_steward.py": (),
    "src/payload/scripts/github_wrapper.py": ("DELIVERY_CONFIG",),
    "src/payload/scripts/gitlab_wrapper.py": ("CONFIG_FILE", "DELIVERY_CONFIG"),
    "src/payload/scripts/gitlab_api/transport.py": (),
    "src/payload/scripts/merge_steward.py": (),
}
OLD_FILE_NAMES = ("delivery.json", "gitlab.json")
DOCSTRING_OWNERS = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
SOURCE_ENCODING = "utf-8"


def imported_names(*, source: str) -> list[str]:
    """The module every `import` and `from … import` of `source` names, top-level and nested; a relative import keeps
    its leading dots, so it is never a standard-library name."""
    names: list[str] = []
    for node in ast.walk(ast.parse(source=source)):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.append(MODULE_SEPARATOR * node.level + (node.module or ""))
    return names


def is_standard_library(*, name: str, standard_library: frozenset[str]) -> bool:
    """`name` is a module of a standard-library top-level package."""
    return name.split(sep=MODULE_SEPARATOR)[0] in standard_library


def test_the_accessor_imports_only_the_standard_library() -> None:
    """AC-2.6: every module `framework_settings.py` imports, top-level or nested, is in the standard library."""
    assert ACCESSOR.is_file(), f"the accessor {ACCESSOR_RELATIVE} does not exist"
    assert hasattr(sys, STDLIB_MODULE_NAMES), f"sys.stdlib_module_names needs Python 3.10+; this is {sys.version}"
    standard_library = frozenset(sys.stdlib_module_names)

    names = imported_names(source=ACCESSOR.read_text(encoding="utf-8"))
    foreign = [name for name in names if not is_standard_library(name=name, standard_library=standard_library)]

    assert foreign == [], f"{ACCESSOR_RELATIVE} imports outside the standard library: {foreign}"


def is_text(*, node: ast.AST) -> bool:
    """`node` is a string constant."""
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def docstring_constants(*, tree: ast.Module) -> set[int]:
    """The `id` of each docstring's constant node in `tree`: the leading string statement of the module, of each class
    and of each function, the statement `ast.get_docstring` reads."""
    found: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, DOCSTRING_OWNERS) or not node.body:
            continue
        leading = node.body[0]
        if isinstance(leading, ast.Expr) and is_text(node=leading.value):
            found.add(id(leading.value))
    return found


def old_file_names_outside_docstrings(*, source: str) -> list[str]:
    """Every string constant of `source` outside a docstring, an f-string's literal parts included, that holds an old
    settings file's name, as `line N: 'text'`."""
    tree = ast.parse(source=source)
    docstrings = docstring_constants(tree=tree)
    found: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str) or id(node) in docstrings:
            continue
        text = node.value
        if any(name in text for name in OLD_FILE_NAMES):
            found.append(f"line {node.lineno}: {text!r}")
    return found


def uses_of_names(*, source: str, names: tuple[str, ...]) -> list[str]:
    """Every binding or read of one of `names` as a plain name in `source`, as `line N: NAME`."""
    return [
        f"line {node.lineno}: {node.id}"
        for node in ast.walk(ast.parse(source=source))
        if isinstance(node, ast.Name) and node.id in names
    ]


def test_no_reader_opens_an_old_file() -> None:
    """AC-7.5: no reader holds `delivery.json` or `gitlab.json` in a string constant outside its docstrings, f-string
    parts included, and none keeps a path constant design D9 removes. Comments are exempt, and the accessor is not
    a reader."""
    findings: list[str] = []
    for relative, removed in READERS.items():
        path = REPO_ROOT / relative
        assert path.is_file(), f"the reader {relative} does not exist"
        source = path.read_text(encoding=SOURCE_ENCODING)
        findings.extend(f"{relative} {found}" for found in old_file_names_outside_docstrings(source=source))
        findings.extend(
            f"{relative} {found} (a path constant design D9 removes)"
            for found in uses_of_names(source=source, names=removed)
        )

    assert findings == [], "a reader names an old settings file outside a docstring:\n" + "\n".join(findings)
