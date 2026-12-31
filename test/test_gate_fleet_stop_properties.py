"""The Hypothesis properties of the fleet stop gate's drain grammar (issue #106, ``tasks.md`` task 2.2; AC-3.2, AC-3.3;
design D5 and § Correctness Properties P-AC3).

``src/hooks/gate_fleet_stop.py`` lets a stopped live fleet leg run one shell command made only of ``git add``,
``git commit`` and a ``git push`` of the run's recorded BRANCH, each as ``git`` or ``git -C <dir>``
(``is_drain_command``). Its scanner reads bash quoting in three states and refuses a backslash, a backtick and ``$``
anywhere and an unquoted ``<``, ``>``, ``(``, ``)``, ``#``, ``{``, ``}``, ``*``, ``?`` or ``[`` (D5
``simple_commands``). The two properties, on ``is_drain_command`` with this module's ``BRANCH``:

- ``test_drain_commands_are_allowed`` (AC-3.2): every command drawn from ``DRAIN`` — one to four invocations of
  ``INVOCATION`` joined by ``&&``, ``;``, a line break or ``||`` — is a drain command. A commit message is drawn from
  ``MESSAGE``, whose characters are inert inside double quotes; a ``git add`` path and a ``-C`` directory from
  ``WORD``.
- ``test_one_poison_refuses_a_drain_command`` (AC-3.3): every such command with one ``POISON`` appended — another
  command, a push of ``OTHER_BRANCH`` or a forced push, a command or parameter substitution, a redirection, a
  subshell, a comment, an open quote, a backslash, a brace or pathname expansion — is not.

The gate is loaded by path in the test body, as ``test/test_gate_framework_paths_contract.py`` loads its gate:
``src/hooks/`` goes first on ``sys.path``, and the ``gate_fleet_stop``, ``hooks`` and ``hooklib`` entries of
``sys.modules`` are taken out for the load and put back after it, so the gate and its ``hooklib`` are the product
copies and an installed copy another test loaded is neither used here nor replaced. The loaded gate is kept for the
process (``_gate``), so an example costs one scan and no load; until the gate exists, every example fails on the
assertion that names its file, never the collection.

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project. The shipped
tests of the gate are in ``src/hooks/tests/test_fleet_gates.py``.

Run: ``python scripts/run_tests.py test/test_gate_fleet_stop_properties.py`` (no git process, no network).
"""

from __future__ import annotations

import functools
import importlib
import importlib.util
import string
import sys
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from typing import Iterator, List

from hypothesis import given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
HOOKS_DIR = ROOT / "src" / "hooks"

# --- The gate, loaded by path (§ Testing Strategy) ------------------------------------------------------------------
GATE_MODULE = "gate_fleet_stop"
GATE_PATH = HOOKS_DIR / f"{GATE_MODULE}.py"
GATE_NAME = GATE_PATH.relative_to(ROOT).as_posix()
GATE_MISSING = f"{GATE_NAME} does not exist: the fleet stop gate is not written yet (issue #106, task 0.2)"
HOOKLIB_MODULE = "hooklib"
HOOKLIB_PATH = HOOKS_DIR / f"{HOOKLIB_MODULE}.py"
#: The modules loading the gate brings into sys.modules, swapped out for the load and restored after it.
HOOK_MODULES = (GATE_MODULE, "hooks", HOOKLIB_MODULE)
NAME_IS_DRAIN_COMMAND = "is_drain_command"
ATTRIBUTE_FILE = "__file__"

# --- The run's recorded BRANCH and a branch that is not it ------------------------------------------------------------
BRANCH = "issue-106-fleet-gate-branches"
OTHER_BRANCH = "main"

# --- The strategies (§ Correctness Properties P-AC3) ----------------------------------------------------------------
#: A `git add` path or a `-C` directory: no character the scanner refuses, no blank, no quote.
WORD_ALPHABET = string.ascii_letters + string.digits + "-_./:"
WORD_MAX = 12
#: A commit message, written inside double quotes: separators, redirections, parentheses, `#` and `'` are inert
#: there; no `$`, backtick, backslash or `"`.
MESSAGE_ALPHABET = string.ascii_letters + " ;&|<>()#'"
MESSAGE_MAX = 20
#: The pushes of the run's BRANCH a drain command may hold.
PUSHES = (f"git push origin {BRANCH}", f"git push -u origin HEAD:{BRANCH}")
INVOCATIONS_MAX = 4
#: What joins the invocations of a drain command.
JOINERS = (" && ", "; ", "\n", " || ")
#: What one appended poison adds: a command that is no drain invocation, a push the grammar refuses, or a character
#: the scanner refuses.
POISONS = (
    "; rm -rf x",
    " && git status",
    " $(id)",
    " `id`",
    " > out",
    " < in",
    " (x)",
    " )",
    " {",
    " # c",
    ' "open',
    " 'open",
    " \\x",
    f" && git push origin {OTHER_BRANCH}",
    " && git push --force origin x",
    " ${ id; }",
    " $x",
    " {-f,x}",
    " {a,b}",
    " *",
)
#: Examples per property: each scans one short command, with no process.
DRAIN_EXAMPLES = 100


def _added(word: str) -> str:
    """``git add <word>``."""
    return f"git add {word}"


def _committed(text: str) -> str:
    """``git commit -m "<text>"``."""
    return f'git commit -m "{text}"'


def _added_in(word: str) -> str:
    """``git -C <word> add -A``."""
    return f"git -C {word} add -A"


def _drain(*, invocations: List[str], joiner: str) -> str:
    """The invocations, in order, joined by ``joiner``."""
    return joiner.join(invocations)


WORD = st.text(alphabet=WORD_ALPHABET, min_size=1, max_size=WORD_MAX)
MESSAGE = st.text(alphabet=MESSAGE_ALPHABET, min_size=1, max_size=MESSAGE_MAX)
INVOCATION = (
    WORD.map(pack=_added) | MESSAGE.map(pack=_committed) | st.sampled_from(elements=PUSHES) | WORD.map(pack=_added_in)
)
DRAIN = st.builds(
    _drain,  # positional-only: `builds(target, /, ...)`
    invocations=st.lists(elements=INVOCATION, min_size=1, max_size=INVOCATIONS_MAX),
    joiner=st.sampled_from(elements=JOINERS),
)
POISON = st.sampled_from(elements=POISONS)


# --- The gate -------------------------------------------------------------------------------------------------------


@contextmanager
def _loaded_gate() -> Iterator[ModuleType]:
    """``src/hooks/gate_fleet_stop.py``, loaded by path as a fresh module with ``src/hooks/`` first on ``sys.path``,
    after asserting it imports ``src/hooks/hooklib.py`` and defines ``is_drain_command``. ``sys.path`` and the
    ``gate_fleet_stop``, ``hooks`` and ``hooklib`` entries of ``sys.modules`` are restored on exit."""
    assert GATE_PATH.is_file(), GATE_MISSING
    saved_path = list(sys.path)
    saved_modules = {name: sys.modules.pop(name) for name in HOOK_MODULES if name in sys.modules}
    sys.path.insert(0, str(HOOKS_DIR))
    try:
        spec = importlib.util.spec_from_file_location(name=GATE_MODULE, location=GATE_PATH)
        assert spec is not None and spec.loader is not None, f"cannot load {GATE_PATH}"
        gate = importlib.util.module_from_spec(spec=spec)
        sys.modules[GATE_MODULE] = gate
        spec.loader.exec_module(module=gate)
        lib = importlib.import_module(name=HOOKLIB_MODULE)
        assert Path(str(getattr(lib, ATTRIBUTE_FILE, ""))).resolve() == HOOKLIB_PATH.resolve(), (
            f"{GATE_NAME} imports a {HOOKLIB_MODULE} other than {HOOKLIB_PATH}"
        )
        assert hasattr(gate, NAME_IS_DRAIN_COMMAND), f"{GATE_NAME} defines no {NAME_IS_DRAIN_COMMAND}"
        yield gate
    finally:
        for name in HOOK_MODULES:
            sys.modules.pop(name, None)
        sys.modules.update(saved_modules)
        sys.path[:] = saved_path


@functools.lru_cache(maxsize=None)
def _gate() -> ModuleType:
    """The gate, loaded by ``_loaded_gate`` on the first call of a process and kept: its functions read the
    ``hooklib`` it was loaded with through their own globals after ``sys.modules`` is restored. A load that fails
    raises, and is retried by the next call."""
    with _loaded_gate() as gate:
        return gate


def _is_drain_command(*, command: str) -> bool:
    """The gate's ``is_drain_command`` on ``command`` for a run whose BRANCH is ``BRANCH``."""
    return bool(_gate().is_drain_command(command=command, branch=BRANCH))


# --- P-AC3: drain commands are allowed, one poison refuses them -----------------------------------------------------


# The first example of a process loads the gate; a deadline would time that one-time cost against the later examples
# and report it as unreliable timing, which is not what the property states.
@settings(deadline=None, max_examples=DRAIN_EXAMPLES)
@given(command=DRAIN)
def test_drain_commands_are_allowed(command: str) -> None:
    """AC-3.2 (P-AC3): one to four ``git add``, ``git commit -m "…"``, ``git -C <dir> add -A`` and pushes of the
    run's BRANCH, joined by ``&&``, ``;``, a line break or ``||``, are a drain command."""
    assert _is_drain_command(command=command), (
        f"{GATE_NAME}.{NAME_IS_DRAIN_COMMAND} refused {command!r} for the BRANCH {BRANCH!r}: every simple command "
        "of it is a git add, a git commit or a push of that BRANCH, which a stopped leg may run (AC-3.2, design D5)"
    )


@settings(deadline=None, max_examples=DRAIN_EXAMPLES)
@given(command=DRAIN, poison=POISON)
def test_one_poison_refuses_a_drain_command(command: str, poison: str) -> None:
    """AC-3.3 (P-AC3): a drain command with one poison appended is not a drain command."""
    poisoned = command + poison
    assert not _is_drain_command(command=poisoned), (
        f"{GATE_NAME}.{NAME_IS_DRAIN_COMMAND} allowed {poisoned!r} for the BRANCH {BRANCH!r}: the appended "
        f"{poison!r} is no drain invocation or holds a character the scanner refuses (AC-3.3, design D5)"
    )
