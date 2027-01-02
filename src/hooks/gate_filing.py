"""issue-filing-gate — PreToolUse(Bash) gate for issue CREATION.

Enforces issue-filing-discipline at the one moment that matters: the attempt to create a tracker issue. The command
is split as bash splits it — into words (quotes removed; `#` comments, redirections and heredoc bodies dropped) and
into simple commands at `;`, `&`, `&&`, `||`, `|`, `(`, `)` and unquoted newlines (a redirection's `&` and a `$(...)`
or `<(...)` separate nothing). A CREATE call is a simple command whose program — after leading `NAME=value` words,
reserved words and a leading `env`, `exec`, `command`, `nohup` or `time` with their options (`env -u NAME`) — is
`gh` or `glab` followed by the words `issue create`, or one holding a `github_wrapper.py` / `gitlab_wrapper.py` word
wherever it stands (so `timeout 60 python ...` and `py -3 ...` count) whose following words begin `create-issue` or
`issue create`. A create word anywhere else — a search phrase, a comment body, a commit message, a text tool's
argument — creates nothing. A command inside another is judged as a command, to a nesting depth of 3: the one a
`$(...)`, `<(...)`, `>(...)` or backtick runs, also inside a `${...}` (read by a lexer of its own, so its quotes,
heredocs and `case` patterns end where the shell ends them; `$((...))` is arithmetic and runs none), and the string a
`bash`/`sh`/`zsh`/`dash -c`, `eval`, `powershell`/`pwsh -Command` or `cmd /c` runs; a deeper one is judged on its
raw text, as below.
Every create call is blocked when a required provenance line is provably absent from ITS body — the last inline body
argument (`--body`, `-b`, `--description`, `-d`) together with the text of the last body file (`--body-file`, `-F`,
`--description-file`), each as `flag value` or `flag=value`, the last occurrence deciding as argparse and pflag keep
it; a relative body file is read in the directory a preceding `cd` names:
    Origin:            human-request | spawned-discovery | spawned-residual | agent-sweep | framework-release
    Subject:           product | process
    Spawned-from:      #<N>   (only when Origin is spawned-*)
    Filing-rationale:  RESEARCH | DESIGN-OPTIONS | OUT-OF-SCOPE | HUMAN-REQUEST
Fail-open, with a note: a body file this gate cannot read (missing, a substitution or variable, after a `cd` whose
directory expands); an inline body that expands (a substitution, a variable or a backtick outside single quotes). A
command that cannot be split into words (an unclosed quote, substitution or backtick) is judged on its raw text, as
before this lexer: a create word anywhere, the body file by pattern, provenance from the command plus that file, any
`$`, backtick or `<<` an indirection.
In a no-commit install (issue #172 AC-1.3: `hooklib.no_commit_install` of the project directory) nothing is filed on
the target's tracker: every create call found above is blocked whatever its body, and so is a command that cannot be
split whose raw text holds a create word outside a leading text tool; the refusal names the two routes left, fixing
the defect now or one findings-ledger row through `memory_compile.py ledger add`. In companion mode (issue #186:
`hooklib.companion_mode`, a no-commit install whose root record binds a companion checkout) the wrapper files on the
companion's tracker, so a command whose every create call is a wrapper script's is judged by its provenance lines as in
a committed install; a `gh` or `glab` create call, which files on the clone's remote, the target, and a command that
cannot be split whose raw text holds a create word, whose program is unknown, keep the no-commit refusal. With no mode
record, or one that records `committed`, every judgement above is unchanged (UB-1).
Declared residuals: bodies assembled indirectly; create calls from inside `python -c` or `python -m` code, an
`env -S` string or a heredoc body, and `gh`/`glab` behind any other launcher; the wrapper's `call` verb; API calls via
`gh api` or curl; PowerShell quoting (read as POSIX); and untruthful lines are RULE-only by design.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Tuple, Union

import hooklib as lib

HOOK = "issue-filing-gate"
# DELIBERATE DIFFERENCES from the bash predecessor, so a reader does not take them for porting slips:
#   * the create call is found among the command's SIMPLE COMMANDS, as bash splits them, not by a textual match: a
#     create word inside a quoted argument, a search phrase or a commit message creates nothing, and a leading text
#     tool exempts nothing — the bash predecessor exempted any command whose first word was `grep`, `echo`, ...;
#   * a backslash-newline continuation is removed outside single quotes, as bash removes it, so `gh issue \` +
#     newline + `create ...` is a create call;
#   * CRLF in the command is normalised by `Payload.command`, so a carriage return cannot flip a decision;
#   * a non-string `command` reads as empty and is allowed: fail open on an unknown payload shape;
#   * provenance is read from the create call's own body only — never from its title, another argument or a chained
#     command — and the indirection test reads that body only;
#   * a command this lexer cannot split keeps the predecessor's text judgement (`_raw_text_decision`).
EVENT = "pre-tool-use"  # the dispatcher runs this gate on this event
ORDER = 40  # framework gates 10..90; a project gate takes >100 (or <10 to run first)
SHELL_TOOLS = {"Bash", "shell", "execute_bash", "execute_cmd", "executeBash"}
TOOLS = SHELL_TOOLS  # PreToolUse only: the tool names this gate judges

BODYFILE_FLAGS = ("--body-file", "--description-file", "-F")
INLINE_BODY_FLAGS = ("--body", "-b", "--description", "-d")
FLAG_VALUE_SEPARATOR = "="

# ---- the lexer: bash's word and operator syntax, no expansion performed ----
BLANKS = " \t\r"
NEWLINE = "\n"
BACKSLASH = "\\"
SINGLE_QUOTE = "'"
DOUBLE_QUOTE = '"'
BACKTICK = "`"
DOLLAR = "$"
COMMENT = "#"
OPEN_PAREN = "("
CLOSE_PAREN = ")"
OPEN_BRACE = "{"
CLOSE_BRACE = "}"
CONTINUATION = BACKSLASH + NEWLINE
# control operators, longest first; a redirection's `&` (`2>&1`, `&>log`) is read with its redirection instead
CONTROL_OPERATORS = ("&&", "||", "|&", ";;", ";", "|", "&", OPEN_PAREN, CLOSE_PAREN)
# redirection operators, longest first; each takes the next word as its target, and neither is an argument
REDIRECTIONS = ("<<<", "<<-", "<<", "<>", "<&", "<", "&>>", "&>", ">>", ">&", ">|", ">")
HEREDOC_STRIPS_TABS = {"<<": False, "<<-": True}
PROCESS_SUBSTITUTIONS = ("<(", ">(")
WORD_BREAKS = BLANKS + NEWLINE + ";|&()<>"
# inside double quotes a backslash escapes only these; elsewhere it stays a backslash
DOUBLE_QUOTE_ESCAPES = '"\\$`' + NEWLINE
# `$` followed by one of these starts a parameter expansion: a name, a digit or a special parameter
PARAMETER_START_RE = re.compile(r"[A-Za-z0-9_@*#?$!-]")
ANSI_C_ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", "'": "'", '"': '"'}
# inside backticks a backslash escapes only these; the shell removes it before running the command
BACKTICK_ESCAPE_RE = re.compile(r"\\([\\`$])")
ARITHMETIC_OPEN = "$(("
ARITHMETIC_CLOSE = "))"
# a `case` at a command's start opens a case statement, `esac` closes it; a pattern's unmatched `)` ends the pattern,
# read as this separator
CASE_WORD = "case"
ESAC_WORD = "esac"
PATTERN_END = ";"
MAX_NESTING = 3  # substitutions and command strings judged inside one another

# ---- simple commands and create calls ----
ASSIGNMENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
PREFIX_COMMANDS = frozenset({"env", "exec", "command", "nohup", "time"})
# the options of a prefix command that take the next word as their value: `env -u NAME`, `env -C DIR`, `env -S
# STRING`, `exec -a NAME`, `time -f FORMAT`, `time -o FILE`
PREFIX_OPTIONS_WITH_VALUE = frozenset(
    {"-u", "--unset", "-C", "--chdir", "-S", "--split-string", "-a", "-f", "--format", "-o", "--output"}
)
RESERVED_WORDS = frozenset({"!", OPEN_BRACE, CLOSE_BRACE, "if", "then", "elif", "else", "do", "while", "until"})
OPTION_PREFIX = "-"
SHELL_OPTION_PREFIXES = ("-", "+")
SHELL_OPTIONS_WITH_VALUE = frozenset({"-o", "+o", "-O", "+O"})
SHELL_COMMAND_STRING_OPTION = "c"
LONG_OPTION_PREFIX = "--"
FORGE_CLIS = frozenset({"gh", "glab"})
WRAPPER_SCRIPTS = frozenset({"github_wrapper.py", "gitlab_wrapper.py"})
SHELLS = frozenset({"bash", "sh", "zsh", "dash"})
EVAL_WORD = "eval"
# a program that runs the words after one of its options as a command string
COMMAND_STRING_OPTIONS = {"powershell": ("-command", "-c"), "pwsh": ("-command", "-c"), "cmd": ("/c", "/k")}
PYTHON_RE = re.compile(r"^(?:python[0-9.]*|pythonw|py)$")
EXECUTABLE_SUFFIX = ".exe"
PATH_SEPARATORS_RE = re.compile(r"[/\\]")
PATH_SEPARATORS = "/\\"
QUOTE_REMOVAL = str.maketrans("", "", "\"'")
WORD_JOINER = " "
CREATE_ISSUE_WORD = "create-issue"
ISSUE_WORD = "issue"
CREATE_WORD = "create"
CD_WORD = "cd"
PREVIOUS_DIRECTORY_WORD = "-"

# ---- the raw-text judgement, kept for a command the lexer cannot split ----
TEXT_TOOL_RE = re.compile(
    r"^\s*(grep|rg|ag|echo|printf|cat|sed|awk|less|more|head|tail|Select-String|Get-Content|"
    r"Write-Output|git\s+grep)\s"
)
# a create word counts only where it stands on its own: a word character, `/`, `.` or `-` directly before or after
# it (`call issues/create-issue-artifact`, `my-create-issue-tool.py`) makes it part of a longer name.
CREATE_RE = re.compile(r"(?<![\w/.-])(?:create-issue|issue\s+create)(?![\w/.-])")
# bash removes an unquoted backslash-newline pair (a line continuation)
CONTINUATION_RE = re.compile(r"\\\r?\n")
# a standalone flag and its unquoted value, or the bare flag
BODYFILE_RE = re.compile(r"(?:^|\s)(?:--body-file|--description-file|-F)(?:\s+|=)([^\s\"']+)")
BODYFILE_FLAG_RE = re.compile(r"(?:^|\s)(?:--body-file|--description-file|-F)(?=[\s=]|$)")
INDIRECT_RE = re.compile(r"\$\(|`|<<|\$[A-Za-z_{]")

ORIGIN_RE = re.compile(
    r"Origin:\s*(human-request|spawned-discovery|spawned-residual|agent-sweep|framework-release)",
    re.IGNORECASE,
)
SUBJECT_RE = re.compile(r"Subject:\s*(product|process)", re.IGNORECASE)
RATIONALE_RE = re.compile(
    r"Filing-rationale:\s*(RESEARCH|DESIGN-OPTIONS|OUT-OF-SCOPE|HUMAN-REQUEST)",
    re.IGNORECASE,
)
SPAWNED_RE = re.compile(r"Origin:\s*spawned-(discovery|residual)", re.IGNORECASE)
SPAWNED_FROM_RE = re.compile(r"Spawned-from:\s*#?[0-9]+", re.IGNORECASE)


class UnsplittableCommandError(ValueError):
    """The command cannot be split into shell words: an unclosed quote, substitution or backtick."""

    def __init__(self, message: str, details: Optional[str] = None) -> None:
        super().__init__(message)
        self.details = details


@dataclass(frozen=True)
class Word:
    """One shell word as the shell passes it: `text` with its quotes removed. `expands` when a substitution, a
    parameter or a backtick outside single quotes leaves its value unknown to this gate; `quoted` when any part of it
    was quoted or escaped (a quoted `2` before `>` is an argument, not a file descriptor); `source` the word as
    written, so a PowerShell path's backslashes, which bash would remove, still separate its parts."""

    text: str
    expands: bool = False
    quoted: bool = False
    source: str = ""


@dataclass(frozen=True)
class Operator:
    """A control operator between simple commands: `;`, `&`, `&&`, `||`, `|`, `(`, `)` or an unquoted newline."""

    text: str


@dataclass(frozen=True)
class Substitution:
    """The command a `$(...)`, `<(...)`, `>(...)` or backtick in the word or redirection before it runs."""

    text: str


Token = Union[Word, Operator, Substitution]


@dataclass(frozen=True)
class SimpleCommand:
    """One simple command's words, the directories a relative path in it resolves in (None: unknown), and the
    commands its substitutions run."""

    words: Tuple[Word, ...]
    directories: Optional[Tuple[Path, ...]]
    substitutions: Tuple[str, ...] = ()


@dataclass(frozen=True)
class Body:
    """A create call's body: its last inline body argument and its last body-file argument, each None when absent."""

    inline: Optional[Word]
    file: Optional[Word]


class ShellLexer:
    """Splits a command into the words and control operators bash reads, performing no expansion. A lexer with a
    `depth` reads the command of a substitution, from `start` up to the `)` that closes it, which ends its reading;
    each substitution's command follows the token it stands in as a `Substitution`."""

    def __init__(self, *, text: str, start: int = 0, depth: int = 0) -> None:
        self.text = text
        self.index = start
        self.depth = depth
        self.open_parentheses = 0
        self.closed = False
        self.command_position = True
        self.case_levels: List[int] = []  # the open parentheses each open case statement started at
        self.parameter_depth = 0
        self.tokens: List[Token] = []
        self.heredocs: List[Tuple[str, bool]] = []
        self.substitutions: List[str] = []

    def tokenize(self) -> List[Token]:
        while self.index < len(self.text) and not self.closed:
            self._read_token()
            self.tokens.extend(Substitution(text=text) for text in self.substitutions)
            self.substitutions = []
        if self.depth and not self.closed:
            raise UnsplittableCommandError("an unclosed substitution")
        if self.heredocs:
            raise UnsplittableCommandError("a heredoc with no body", details=self.heredocs[0][0])
        return self.tokens

    # -- the token loop --

    def _read_token(self) -> None:
        char = self.text[self.index]
        if char in BLANKS:
            self.index += 1
        elif self.text.startswith(CONTINUATION, self.index):
            self.index += len(CONTINUATION)
        elif char == NEWLINE:
            self.tokens.append(Operator(text=NEWLINE))
            self.index += 1
            self.command_position = True
            self._skip_heredoc_bodies()
        elif char == COMMENT:
            end = self.text.find(NEWLINE, self.index)
            self.index = len(self.text) if end < 0 else end
        elif self.text.startswith(PROCESS_SUBSTITUTIONS, self.index):
            self._read_word_or_descriptor()
        elif self._redirection_here():
            self._read_redirection()
        else:
            self._read_operator_or_word()

    def _read_operator_or_word(self) -> None:
        operator = next((op for op in CONTROL_OPERATORS if self.text.startswith(op, self.index)), "")
        if not operator:
            self._read_word_or_descriptor()
            return
        self.index += len(operator)
        self.command_position = True
        if operator == OPEN_PAREN:
            self.open_parentheses += 1
        elif operator == CLOSE_PAREN:
            operator = self._close_parenthesis()
        if operator:
            self.tokens.append(Operator(text=operator))

    def _close_parenthesis(self) -> str:
        """What a `)` is: the end of a case pattern (read as `;`), the end of this substitution (""), or the end of a
        subshell."""
        if self.case_levels and self.case_levels[-1] == self.open_parentheses:
            return PATTERN_END
        if self.depth and not self.open_parentheses:
            self.closed = True
            return ""
        self.open_parentheses = max(0, self.open_parentheses - 1)
        return CLOSE_PAREN

    def _read_word_or_descriptor(self) -> None:
        """A word; an unquoted run of digits directly before `<` or `>` is that redirection's file descriptor. An
        unquoted `case` or `esac` at a command's start opens or closes a case statement."""
        word = self._read_word()
        if word.text.isdigit() and not word.quoted and self._redirection_here():
            self._read_redirection()
            return
        self.tokens.append(word)
        if self.command_position and not word.quoted and word.text == CASE_WORD:
            self.case_levels.append(self.open_parentheses)
        elif self.command_position and not word.quoted and word.text == ESAC_WORD and self.case_levels:
            self.case_levels.pop()
        self.command_position = not word.quoted and word.text in RESERVED_WORDS

    # -- redirections and heredocs --

    def _redirection_here(self) -> str:
        if self.text.startswith(PROCESS_SUBSTITUTIONS, self.index):
            return ""
        return next((op for op in REDIRECTIONS if self.text.startswith(op, self.index)), "")

    def _read_redirection(self) -> None:
        """Drop a redirection and its target word; a heredoc's delimiter is kept until the next newline."""
        operator = self._redirection_here()
        self.index += len(operator)
        while self.index < len(self.text) and self.text[self.index] in BLANKS:
            self.index += 1
        at_end = self.index >= len(self.text)
        if at_end or (
            self.text[self.index] in WORD_BREAKS and not self.text.startswith(PROCESS_SUBSTITUTIONS, self.index)
        ):
            raise UnsplittableCommandError("a redirection without a target", details=operator)
        target = self._read_word()
        if operator in HEREDOC_STRIPS_TABS:
            self.heredocs.append((target.text, HEREDOC_STRIPS_TABS[operator]))

    def _skip_heredoc_bodies(self) -> None:
        """After a newline, skip the body of every heredoc started on the line before, up to its delimiter line
        (`<<-` strips leading tabs first). A heredoc with no delimiter line makes the command unsplittable."""
        for delimiter, strips_tabs in self.heredocs:
            closed = False
            while self.index < len(self.text) and not closed:
                end = self.text.find(NEWLINE, self.index)
                line = self.text[self.index :] if end < 0 else self.text[self.index : end]
                self.index = len(self.text) if end < 0 else end + 1
                closed = (line.lstrip("\t") if strips_tabs else line) == delimiter
            if not closed:
                raise UnsplittableCommandError("a heredoc with no delimiter line", details=delimiter)
        self.heredocs = []

    # -- words --

    def _read_word(self) -> Word:
        start = self.index
        parts: List[str] = []
        expands = False
        quoted = False
        while self.index < len(self.text):
            char = self.text[self.index]
            if self.text.startswith(CONTINUATION, self.index):
                self.index += len(CONTINUATION)
            elif self.text.startswith(PROCESS_SUBSTITUTIONS, self.index):
                parts.append(self._skip_expansion())
                expands = True
            elif char in WORD_BREAKS:
                break
            elif char == BACKSLASH:
                parts.append(self.text[self.index + 1 : self.index + 2])
                self.index += 2
                quoted = True
            elif char == SINGLE_QUOTE:
                parts.append(self._read_single_quoted())
                quoted = True
            elif char == DOUBLE_QUOTE:
                text, segment_expands = self._read_double_quoted()
                parts.append(text)
                expands = expands or segment_expands
                quoted = True
            elif char in (DOLLAR, BACKTICK):
                text, segment_expands, segment_quoted = self._read_dollar_or_backtick(in_double_quotes=False)
                parts.append(text)
                expands = expands or segment_expands
                quoted = quoted or segment_quoted
            else:
                parts.append(char)
                self.index += 1
        return Word(text="".join(parts), expands=expands, quoted=quoted, source=self.text[start : self.index])

    def _read_single_quoted(self) -> str:
        end = self.text.find(SINGLE_QUOTE, self.index + 1)
        if end < 0:
            raise UnsplittableCommandError("an unclosed single quote")
        text = self.text[self.index + 1 : end]
        self.index = end + 1
        return text

    def _read_double_quoted(self) -> Tuple[str, bool]:
        """A double-quoted segment, its quotes removed, and whether it expands."""
        self.index += 1
        parts: List[str] = []
        expands = False
        while self.index < len(self.text):
            char = self.text[self.index]
            following = self.text[self.index + 1 : self.index + 2]
            if char == DOUBLE_QUOTE:
                self.index += 1
                return "".join(parts), expands
            if char == BACKSLASH and following and following in DOUBLE_QUOTE_ESCAPES:
                parts.append("" if following == NEWLINE else following)
                self.index += 2
            elif char in (DOLLAR, BACKTICK):
                text, segment_expands, _ = self._read_dollar_or_backtick(in_double_quotes=True)
                parts.append(text)
                expands = expands or segment_expands
            else:
                parts.append(char)
                self.index += 1
        raise UnsplittableCommandError("an unclosed double quote")

    def _read_dollar_or_backtick(self, *, in_double_quotes: bool) -> Tuple[str, bool, bool]:
        """The text of a `$` or backtick construct as written, whether it expands, and whether it was quoting."""
        char = self.text[self.index]
        following = self.text[self.index + 1 : self.index + 2]
        if char == BACKTICK or following in (OPEN_PAREN, OPEN_BRACE):
            return self._skip_expansion(), True, False
        if following == SINGLE_QUOTE and not in_double_quotes:
            return self._read_ansi_c_quoted(), False, True
        if following == DOUBLE_QUOTE and not in_double_quotes:
            self.index += 1  # `$"..."`: a translated string, read as a double-quoted one
            return "", False, True
        self.index += 1
        return DOLLAR, bool(following) and PARAMETER_START_RE.match(following) is not None, False

    def _read_ansi_c_quoted(self) -> str:
        """`$'...'`: the common backslash escapes decoded, every other one kept as written."""
        self.index += 2
        parts: List[str] = []
        while self.index < len(self.text):
            char = self.text[self.index]
            if char == SINGLE_QUOTE:
                self.index += 1
                return "".join(parts)
            if char == BACKSLASH and self.index + 1 < len(self.text):
                escaped = self.text[self.index + 1]
                parts.append(ANSI_C_ESCAPES.get(escaped, BACKSLASH + escaped))
                self.index += 2
            else:
                parts.append(char)
                self.index += 1
        raise UnsplittableCommandError("an unclosed $' quote")

    # -- expansions, skipped whole --

    def _skip_expansion(self) -> str:
        """A `$(...)`, `$((...))`, `${...}`, `<(...)`, `>(...)` or backtick construct, returned as written; the
        command a substitution or backtick runs is recorded."""
        start = self.index
        if self.text[self.index] == BACKTICK:
            self.index = self._end_of_backtick(index=self.index + 1)
            self.substitutions.append(BACKTICK_ESCAPE_RE.sub(r"\1", self.text[start + 1 : self.index - 1]))
        elif self.text.startswith(DOLLAR + OPEN_BRACE, self.index):
            self._skip_parameter()
        else:
            arithmetic_end = (
                self._end_of_arithmetic(index=start + len(ARITHMETIC_OPEN))
                if self.text.startswith(ARITHMETIC_OPEN, start)
                else None
            )
            self.index = arithmetic_end or self._end_of_substitution(index=start + 2)
        return self.text[start : self.index]

    def _end_of_arithmetic(self, *, index: int) -> Optional[int]:
        """The index after the `))` that closes an arithmetic expansion whose expression starts at `index`. The
        expression runs no command of its own, so its `<<` is a shift and its parentheses only nest; a substitution,
        backtick or `${...}` inside it is read as it is anywhere else. None when a `)` closes the `$((`'s inner `(`
        first: as bash reads it, that is a substitution whose command opens with a subshell, and what the scan
        recorded is dropped for the reading as one."""
        recorded = len(self.substitutions)
        open_parentheses = 0
        while index < len(self.text) and open_parentheses >= 0:
            if not open_parentheses and self.text.startswith(ARITHMETIC_CLOSE, index):
                return index + len(ARITHMETIC_CLOSE)
            if self._expansion_inside_arithmetic(index=index):
                self.index = index
                self._skip_expansion()
                index = self.index
                continue
            open_parentheses += {OPEN_PAREN: 1, CLOSE_PAREN: -1}.get(self.text[index], 0)
            index += 1
        if open_parentheses < 0:
            del self.substitutions[recorded:]
            return None
        raise UnsplittableCommandError("an unclosed $((")

    def _expansion_inside_arithmetic(self, *, index: int) -> bool:
        """Whether a backtick, `$(` or `${` starts at `index`; a nested `$((` only nests, its parentheses counted."""
        if self.text.startswith(ARITHMETIC_OPEN, index):
            return False
        return self.text[index] == BACKTICK or self.text.startswith((DOLLAR + OPEN_PAREN, DOLLAR + OPEN_BRACE), index)

    def _skip_parameter(self) -> None:
        """A `${...}` up to its closing `}`: a nested `${` is counted, a double-quoted part read as one, and a
        substitution or backtick inside it read as the command it is. Double quotes nesting parameters deeper than
        `MAX_NESTING` make the command unsplittable."""
        if self.parameter_depth >= MAX_NESTING:
            raise UnsplittableCommandError("parameter expansions nested deeper than this gate follows")
        self.parameter_depth += 1
        self.index += 2
        open_braces = 1
        while self.index < len(self.text) and open_braces:
            char = self.text[self.index]
            following = self.text[self.index + 1 : self.index + 2]
            if char == BACKSLASH or (char == DOLLAR and following == OPEN_BRACE):
                open_braces += char == DOLLAR
                self.index += 2
            elif char == CLOSE_BRACE:
                open_braces -= 1
                self.index += 1
            elif char == DOUBLE_QUOTE:
                self._read_double_quoted()
            elif char == BACKTICK or (char == DOLLAR and following == OPEN_PAREN):
                self._skip_expansion()
            else:
                self.index += 1
        self.parameter_depth -= 1
        if open_braces:
            raise UnsplittableCommandError("an unclosed ${")

    def _end_of_backtick(self, *, index: int) -> int:
        while index < len(self.text):
            if self.text[index] == BACKSLASH:
                index += 2
            elif self.text[index] == BACKTICK:
                return index + 1
            else:
                index += 1
        raise UnsplittableCommandError("an unclosed backtick")

    def _end_of_substitution(self, *, index: int) -> int:
        """The index after the `)` that closes the substitution whose command starts at `index`. The command is read
        by a lexer of its own, so its quotes, comments, heredocs and substitutions end where the shell ends them;
        it is recorded as written. Substitutions nested deeper than `MAX_NESTING` make the command unsplittable."""
        if self.depth >= MAX_NESTING:
            raise UnsplittableCommandError("substitutions nested deeper than this gate follows")
        inner = ShellLexer(text=self.text, start=index, depth=self.depth + 1)
        inner.tokenize()
        self.substitutions.append(self.text[index : inner.index - 1])
        return inner.index


# ---------------------------------------------------------------------------------------------------------
# simple commands, create calls and their bodies
# ---------------------------------------------------------------------------------------------------------


def _simple_commands(*, tokens: Sequence[Token], directories: Optional[Tuple[Path, ...]]) -> List[SimpleCommand]:
    """The simple commands in order, each with the directories a `cd` before it in the same subshell left and the
    commands its substitutions run."""
    commands: List[SimpleCommand] = []
    saved: List[Optional[Tuple[Path, ...]]] = []
    words: List[Word] = []
    substitutions: List[str] = []
    current = directories
    for token in [*tokens, Operator(text=NEWLINE)]:
        if isinstance(token, Word):
            words.append(token)
            continue
        if isinstance(token, Substitution):
            substitutions.append(token.text)
            continue
        if words or substitutions:
            command = SimpleCommand(words=tuple(words), directories=current, substitutions=tuple(substitutions))
            commands.append(command)
            current = _directories_after(command=command)
            words = []
            substitutions = []
        if token.text == OPEN_PAREN:
            saved.append(current)
        elif token.text == CLOSE_PAREN and saved:
            current = saved.pop()
    return commands


def _argv(*, words: Sequence[Word]) -> Sequence[Word]:
    """The words from the program on: leading assignments, reserved words and prefix commands (with their options
    and those options' values) skipped."""
    index = 0
    while index < len(words):
        text = words[index].text
        if ASSIGNMENT_RE.match(text) or text in RESERVED_WORDS:
            index += 1
        elif text in PREFIX_COMMANDS:
            index += 1
            while index < len(words) and words[index].text.startswith(OPTION_PREFIX):
                index += 2 if words[index].text in PREFIX_OPTIONS_WITH_VALUE else 1
        else:
            break
    return words[index:]


def _basename(*, path: str) -> str:
    """A path's last component, `/` and `\\` both separating, lower-cased, without `.exe`."""
    name = PATH_SEPARATORS_RE.split(path.rstrip(PATH_SEPARATORS))[-1].lower()
    return name[: -len(EXECUTABLE_SUFFIX)] if name.endswith(EXECUTABLE_SUFFIX) else name


def _program(*, word: Word) -> str:
    """A program word's name: its last path component, lower-cased, without `.exe`."""
    return _basename(path=word.text)


def _is_wrapper_script(*, word: Word, after_interpreter: bool) -> bool:
    """Whether `word` names a forge wrapper script: its last path component, as the shell passes it or as written (a
    PowerShell path keeps its backslashes there), is `github_wrapper.py` or `gitlab_wrapper.py`. A word holding
    whitespace counts only after a Python interpreter, so a message that names the script is none."""
    if any(char.isspace() for char in word.text) and not after_interpreter:
        return False
    written = word.source.translate(QUOTE_REMOVAL)
    return _basename(path=word.text) in WRAPPER_SCRIPTS or _basename(path=written) in WRAPPER_SCRIPTS


def _directories_after(*, command: SimpleCommand) -> Optional[Tuple[Path, ...]]:
    """The directories after `command`: a `cd <dir>` moves them to `<dir>`; one this gate cannot follow (no
    target, `-`, a target that expands) makes them unknown."""
    argv = _argv(words=command.words)
    if not argv or argv[0].text != CD_WORD:
        return command.directories
    targets = [word for word in argv[1:] if not word.text.startswith(OPTION_PREFIX)]
    if not targets or targets[0].expands or targets[0].text == PREVIOUS_DIRECTORY_WORD:
        return None
    target = Path(targets[0].text)
    if target.is_absolute():
        return (target,)
    if command.directories is None:
        return None
    return tuple(base / target for base in command.directories)


def _after_create_words(*, words: Sequence[Word]) -> Optional[Sequence[Word]]:
    """The arguments after a `create-issue` or `issue create` subcommand, or None when the subcommand is another."""
    positional = [index for index, word in enumerate(words) if not word.text.startswith(OPTION_PREFIX)]
    if not positional:
        return None
    first = positional[0]
    if words[first].text == CREATE_ISSUE_WORD:
        return words[first + 1 :]
    if words[first].text == ISSUE_WORD and first + 1 < len(words) and words[first + 1].text == CREATE_WORD:
        return words[first + 2 :]
    return None


def _forge_cli_program(*, words: Sequence[Word]) -> bool:
    """Whether a simple command's program, after its leading assignments, reserved words and prefix commands, is `gh`
    or `glab`."""
    argv = _argv(words=words)
    return bool(argv) and _program(word=argv[0]) in FORGE_CLIS


def _create_arguments(*, words: Sequence[Word]) -> Optional[Sequence[Word]]:
    """A create call's arguments after its create words, or None when the simple command is no create call: `gh` or
    `glab` as its program, or a wrapper script wherever it stands (as `gate_merge_steward.script_call` finds the
    wrapper), so `timeout 60 python ...` and `py -3 ...` are create calls too."""
    if _forge_cli_program(words=words):
        return _after_create_words(words=_argv(words=words)[1:])
    after_interpreter = False
    for index, word in enumerate(words):
        if _is_wrapper_script(word=word, after_interpreter=after_interpreter):
            arguments = _after_create_words(words=words[index + 1 :])
            if arguments is not None:
                return arguments
        after_interpreter = after_interpreter or PYTHON_RE.match(_program(word=word)) is not None
    return None


def _shell_string(*, argv: Sequence[Word]) -> Optional[Word]:
    """The command string of a `bash`/`sh`/`zsh`/`dash -c <string>` call, or None."""
    if not argv or _program(word=argv[0]) not in SHELLS:
        return None
    reads_string = False
    index = 1
    while index < len(argv):
        text = argv[index].text
        if text.startswith(LONG_OPTION_PREFIX):
            index += 1
        elif text.startswith(SHELL_OPTION_PREFIXES) and len(text) > 1:
            reads_string = reads_string or (text[0] == OPTION_PREFIX and SHELL_COMMAND_STRING_OPTION in text[1:])
            index += 2 if text in SHELL_OPTIONS_WITH_VALUE else 1
        else:
            return argv[index] if reads_string else None
    return None


def _command_string(*, argv: Sequence[Word]) -> Optional[str]:
    """The command a program is handed as a string — `bash`/`sh`/`zsh`/`dash -c S`, `eval W...`, `powershell`/`pwsh
    -Command S...`, `cmd /c S...` — or None for any other simple command."""
    if not argv:
        return None
    program = _program(word=argv[0])
    if program in SHELLS:
        string = _shell_string(argv=argv)
        return None if string is None else string.text
    if program == EVAL_WORD:
        return WORD_JOINER.join(word.text for word in argv[1:])
    options = COMMAND_STRING_OPTIONS.get(program)
    if options is None:
        return None
    for index, word in enumerate(argv[1:], start=1):
        if word.text.lower() in options:
            return WORD_JOINER.join(rest.text for rest in argv[index + 1 :])
    return None


def _body_of(*, arguments: Sequence[Word]) -> Body:
    """The last inline body and the last body file among a create call's arguments; a last flag with no value
    leaves its kind absent."""
    inline: Optional[Word] = None
    bodyfile: Optional[Word] = None
    index = 0
    while index < len(arguments):
        word = arguments[index]
        flag, separator, value = word.text.partition(FLAG_VALUE_SEPARATOR)
        if flag not in INLINE_BODY_FLAGS and flag not in BODYFILE_FLAGS:
            index += 1
            continue
        found: Optional[Word] = None
        if separator:
            found = Word(text=value, expands=word.expands, quoted=word.quoted)
            index += 1
        elif index + 1 < len(arguments):
            found = arguments[index + 1]
            index += 2
        else:
            index += 1
        if flag in INLINE_BODY_FLAGS:
            inline = found
        else:
            bodyfile = found
    return Body(inline=inline, file=bodyfile)


@dataclass(frozen=True)
class CreateCall:
    """One create call: its body, the directories a relative body file resolves in (None: unknown), and whether its
    program is a wrapper script (`WRAPPER_SCRIPTS`) rather than `gh` or `glab` (`FORGE_CLIS`), which companion mode
    tells apart (issue #186 design C6)."""

    body: Body
    directories: Optional[Tuple[Path, ...]]
    wrapper: bool


def _nested_commands(*, simple: SimpleCommand) -> List[str]:
    """The commands a simple command runs inside itself: those of its substitutions, then the command string it
    hands a shell, `eval`, PowerShell or cmd — a create call's too, so `eval <create call> ';' <create call>` has
    both judged."""
    string = _command_string(argv=_argv(words=simple.words))
    return [*simple.substitutions, *([] if string is None else [string])]


def _create_calls(*, command: str, directories: Optional[Tuple[Path, ...]], depth: int = 0) -> List[CreateCall]:
    """Every create call of `command`, those in its substitutions and command strings included. Raises
    UnsplittableCommandError for a command the lexer cannot split, and for commands nested deeper than
    `MAX_NESTING`."""
    calls: List[CreateCall] = []
    tokens = ShellLexer(text=command).tokenize()
    for simple in _simple_commands(tokens=tokens, directories=directories):
        arguments = _create_arguments(words=simple.words)
        if arguments is not None:
            body = _body_of(arguments=arguments)
            wrapper = not _forge_cli_program(words=simple.words)
            calls.append(CreateCall(body=body, directories=simple.directories, wrapper=wrapper))
        for nested in _nested_commands(simple=simple):
            if depth >= MAX_NESTING:
                raise UnsplittableCommandError("commands nested deeper than this gate follows", details=nested)
            calls.extend(_create_calls(command=nested, directories=simple.directories, depth=depth + 1))
    return calls


def _bodyfile_argument(command: str) -> Tuple[bool, str]:
    """Whether the first create call passes a body file, and that argument as the shell passes it ("" if unknown).

    The last body-file flag of the first create call decides, as argparse and pflag keep the last occurrence; a
    flag with no value passes none, and a command with no create call passes none. A command the lexer cannot
    split falls back to the last unquoted value after a flag, and a flag with no such value counts as a body file
    whose argument is unknown.
    """
    try:
        calls = _create_calls(command=command, directories=None)
    except UnsplittableCommandError:
        values = BODYFILE_RE.findall(command)
        if values:
            return True, values[-1]
        return BODYFILE_FLAG_RE.search(command) is not None, ""
    if not calls or calls[0].body.file is None:
        return False, ""
    return True, calls[0].body.file.text


# ---------------------------------------------------------------------------------------------------------
# the judgement
# ---------------------------------------------------------------------------------------------------------


def _missing_lines(*, text: str) -> List[str]:
    missing = []
    if not ORIGIN_RE.search(text):
        missing.append("Origin:")
    if not SUBJECT_RE.search(text):
        missing.append("Subject:")
    if not RATIONALE_RE.search(text):
        missing.append("Filing-rationale:")
    if SPAWNED_RE.search(text) and not SPAWNED_FROM_RE.search(text):
        missing.append("Spawned-from:")
    return missing


def _read_body_file(*, word: Word, directories: Optional[Tuple[Path, ...]]) -> Optional[str]:
    """The text of a body file, or None when this gate cannot read it."""
    if word.expands or not word.text:
        return None
    path = Path(word.text)
    candidates = [path] if path.is_absolute() else [base / path for base in directories or ()]
    for candidate in candidates:
        if candidate.is_file():
            return lib.read_text(candidate)
    return None


def _not_readable(*, bodyfile: str, rule: str) -> lib.Decision:
    return lib.allow(
        stderr=(
            f"{HOOK}: --body-file '{bodyfile}' is not readable from here; provenance not verified. Allowing.\n"
            f"  The four Origin/Subject/Spawned-from/Filing-rationale lines are still required by {rule}.\n"
        )
    )


def _indirect(*, rule: str) -> lib.Decision:
    return lib.allow(
        stderr=(
            f"{HOOK}: the issue body is assembled from a source this hook cannot read (command substitution,\n"
            f"  heredoc, or a variable); provenance not verified. Allowing. The four provenance lines are still\n"
            f"  required by {rule}.\n"
        )
    )


def _refusal(*, missing: Sequence[str], rule: str) -> lib.Decision:
    return lib.block(
        f"BLOCKED by {HOOK}: this issue body is missing required provenance line(s): {' '.join(missing)}\n\n"
        f"First re-run the fix-first evaluation ({rule}):\n"
        "  1. Blocking the current task?  -> fix it in the current change, do not file.\n"
        "  2. Small and clear (a few lines, no design choice, no new dependency)?\n"
        "     -> FIX IT NOW and do not file. This is the expected outcome for most\n"
        "        defects noticed in passing.\n"
        "  3. Needs extensive RESEARCH, an evaluation of DESIGN-OPTIONS, or is\n"
        "     OUT-OF-SCOPE for the current task (or a human asked: HUMAN-REQUEST)?\n"
        "     -> file it, and say which one.\n"
        "  4. None of the above? -> one line in docs/findings-ledger.md, then move on.\n"
        "     Filing nothing is a valid and expected outcome.\n\n"
        "If the evaluation still says FILE, put these lines in the issue body (prefer\n"
        "delegating the filing to the issue-intake agent, which emits them):\n"
        "  Origin: human-request|spawned-discovery|spawned-residual|agent-sweep|framework-release\n"
        "  Subject: product|process\n"
        "  Spawned-from: #<N>            (only when Origin is spawned-*)\n"
        "  Filing-rationale: RESEARCH|DESIGN-OPTIONS|OUT-OF-SCOPE|HUMAN-REQUEST — <why>"
    )


def _no_commit_refusal(*, rule: str) -> lib.Decision:
    """The block of every create call in a no-commit install, whatever its provenance lines (issue #172 AC-1.3); `run`
    does not return it for a command whose create calls all file on the companion (`_files_on_the_companion`, issue
    #186 AC-4.2)."""
    return lib.block(
        f"BLOCKED by {HOOK}: this clone is a no-commit install, so nothing is filed on the target's tracker.\n"
        f"Of the fix-first evaluation ({rule}) two routes are left:\n"
        "  - a small and clear defect: fix it now, in the current change;\n"
        "  - anything else: one findings-ledger row, written with\n"
        "      python scripts/memory_compile.py ledger add --subject S --finding F --evidence E --why W"
    )


def _files_on_the_companion(*, ctx: lib.Context, calls: Sequence[CreateCall]) -> bool:
    """Whether these create calls file on the companion (issue #186 design C6): every one is a wrapper script's and
    the project directory is in companion mode, where the wrapper sends a create to the companion. A `gh` or `glab`
    create call files on the clone's remote, the target, so one among them keeps the no-commit refusal."""
    return all(call.wrapper for call in calls) and lib.companion_mode(project_dir=ctx.project_dir, host=ctx.host)


def _judge_call(*, call: CreateCall, rule: str) -> Optional[lib.Decision]:
    """None when the call's body carries every provenance line; else its refusal or its fail-open note."""
    texts: List[str] = []
    unreadable: Optional[str] = None
    if call.body.inline is not None:
        texts.append(call.body.inline.text)
    if call.body.file is not None:
        content = _read_body_file(word=call.body.file, directories=call.directories)
        if content is None:
            unreadable = call.body.file.text
        else:
            texts.append(content)
    missing = _missing_lines(text=NEWLINE.join(texts))
    if not missing:
        return None
    if unreadable is not None:
        return _not_readable(bodyfile=unreadable, rule=rule)
    if call.body.inline is not None and call.body.inline.expands:
        return _indirect(rule=rule)
    return _refusal(missing=missing, rule=rule)


def _raw_text_creates(*, command: str) -> bool:
    """Whether the raw text of a command the lexer cannot split holds a create word (continuations removed) and no
    text tool leads it."""
    return TEXT_TOOL_RE.match(command) is None and CREATE_RE.search(CONTINUATION_RE.sub("", command)) is not None


def _raw_text_decision(*, ctx: lib.Context, command: str, rule: str) -> lib.Decision:
    """The judgement of a command the lexer cannot split, on its raw text as before the lexer."""
    if not _raw_text_creates(command=command):
        return lib.allow()
    haystack = command
    present, bodyfile = _bodyfile_argument(command=command)
    if present:
        resolved = None
        if bodyfile:
            resolved = next((c for c in (Path(bodyfile), ctx.project_dir / bodyfile) if c.is_file()), None)
        if resolved is None:
            if _missing_lines(text=haystack):
                return _not_readable(bodyfile=bodyfile, rule=rule)
            return lib.allow()
        haystack = haystack + NEWLINE + lib.read_text(resolved)
    missing = _missing_lines(text=haystack)
    if not missing:
        return lib.allow()
    if INDIRECT_RE.search(command):
        return _indirect(rule=rule)
    return _refusal(missing=missing, rule=rule)


def run(ctx: lib.Context) -> lib.Decision:
    command = ctx.payload.command
    if not command:
        return lib.allow()
    rule = f"{ctx.host.rules_dir}/issue-filing-discipline.md"
    directories = tuple(dict.fromkeys((ctx.process_cwd, ctx.project_dir)))
    try:
        calls = _create_calls(command=command, directories=directories)
    except UnsplittableCommandError:
        if _raw_text_creates(command=command) and lib.no_commit_install(project_dir=ctx.project_dir):
            return _no_commit_refusal(rule=rule)
        return _raw_text_decision(ctx=ctx, command=command, rule=rule)
    if (
        calls
        and lib.no_commit_install(project_dir=ctx.project_dir)
        and not _files_on_the_companion(ctx=ctx, calls=calls)
    ):
        return _no_commit_refusal(rule=rule)
    judged = [decision for decision in (_judge_call(call=call, rule=rule) for call in calls) if decision is not None]
    refusal = next((decision for decision in judged if decision.blocked), None)
    if refusal is not None:
        return refusal
    return judged[0] if judged else lib.allow()
