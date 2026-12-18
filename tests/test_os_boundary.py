"""Operating-system-specific code lives in leafpeek/platform/ (the owner's rule, 2026-12-12; design section 5).

Everything outside leafpeek/platform/ reaches the operating system through the interfaces there, so that each system has
one implementation of each and no branches spread through the code. This test reads each file's syntax tree, follows its
imports (aliases and from-imports included) and plain assignments (`s = signal`), each in its own function or class
(`_Finder`), and fails when code outside leafpeek/platform/ asks which system it runs on or uses something only one system has,
including a program only one system has (`open`, `explorer`, `cmd`, ... in COMMANDS) given to a function that runs it. It also
fails when an allowed site below goes away, so that the list stays exact.

ALLOWED held the sites that existed when the rule was made. The parts of the Windows milestone that moved them behind
platform interfaces emptied it: leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-leafpeek-s-tests-pass-on-windows
(child processes, graceful stop, recording.py using platform.here()) and .../2026-12-12-overlay-and-leafpeek-run-on-windows
(opening a file, describing the system). It stays empty: add an interface in leafpeek/platform/ instead.

It is an early warning, like the rules check (design section 2): a name built at run time slips past it, and so does a command
that reaches the function running it through a parameter or a function's result.
"""

from __future__ import annotations

import ast
import re
from collections import Counter
from pathlib import Path

LEAFPEEK = Path(__file__).resolve().parent.parent / "leafpeek"
TESTS = Path(__file__).resolve().parent

# Modules that exist, or work, on one system only; importing them at all is a site.
SYSTEM_MODULES = {"ctypes", "_ctypes", "winreg", "msvcrt", "_winapi", "winsound", "fcntl", "termios", "tty", "pty", "pwd", "grp",
                  "resource", "objc", "AppKit", "Foundation", "Quartz", "ScreenCaptureKit", "winrt", "win32api", "pywintypes",
                  "posix", "nt", "curses", "_curses", "win32gui", "win32con", "win32process", "pythoncom", "comtypes",
                  "winerror", "servicemanager", "winxpgui"}
# pywin32's other modules all begin `win32` or `_win32` (`_system_module`). Its modules with ordinary names (timer, odbc, dde,
# perfmon, shell, ...) are left out: a top-level module of that name could be another package's.
# Names whose use is a site, as `module.name` (whatever the module is called locally).
SYSTEM_NAMES = {
    "sys.platform", "sys.getwindowsversion",
    "os.name", "os.uname", "os.killpg", "os.setsid", "os.setpgrp", "os.setpgid", "os.getpgid", "os.getpgrp", "os.startfile",
    "os.geteuid", "os.getuid", "os.fork", "os.forkpty", "os.kill", "os.lchmod", "os.chflags", "os.waitid", "os.add_dll_directory",
    "os.O_BINARY", "os.getloadavg", "sysconfig.get_platform", "sys.winver", "time.tzset",
    "os.altsep", "os.path.altsep",  # None on the Mac and "/" on Windows, so every use of it differs by system
}
# Separators that, compared with text, ask "is this Windows?" without naming the system: a "separator comparison".
SEPARATORS = {"os.sep", "os.pathsep", "os.linesep", "os.path.sep", "os.path.pathsep"}
# Modules a star import of which is a site: it brings in their system-specific names without naming them.
STARRED = {"os", "sys", "signal"}
# The functions that import a module named by a string.
IMPORTERS = {"__import__", "importlib.import_module"}
# Modules whose `hasattr`, or `getattr` with a default, asks what this system has: always a site, whatever the name.
PROBED = {"os", "sys", "signal"}
# Every use of these modules is a site.
WHOLE_MODULES = {"platform"}  # the standard library's, not leafpeek.platform
# Process settings that differ between systems.
KEYWORDS = {"preexec_fn", "start_new_session", "process_group", "creationflags", "startupinfo"}
# The functions that choose how multiprocessing starts a process. Windows has only "spawn"; any other method is a site.
START_METHODS = {"multiprocessing.set_start_method", "multiprocessing.get_context"}
# Programs of one system only. Running one outside the platform layer is a site (`_Finder._command_word`): written in lower case,
# as the last part of its path, without ".exe".
COMMANDS = {"open", "explorer", "xdg-open", "osascript", "cmd", "powershell", "start", "pwsh", "rundll32", "cscript", "wscript",
            "taskkill", "launchctl", "sw_vers"}
# The functions that run a program, given as their first argument or one of COMMAND_KEYWORDS; and `processes().start`.
RUN_FUNCTIONS = {"subprocess.run", "subprocess.Popen", "subprocess.call", "subprocess.check_call", "subprocess.check_output",
                 "subprocess.getoutput", "subprocess.getstatusoutput", "os.system", "os.popen",
                 "asyncio.create_subprocess_exec", "asyncio.create_subprocess_shell"}
COMMAND_KEYWORDS = ("args", "command", "cmd", "program")
PROCESSES = "leafpeek.platform.processes"
# What the name table holds for a name assigned a command (`command = ["open", p]`): no module's name starts with it.
HOLDS_COMMAND = "command:"
HOLDS_COMMANDS_BY_KEY = "commands by key:"  # a dictionary with a command among its values: `d[k]` may run it


def _system_module(top: str) -> bool:
    """Whether a top-level module name is a module of one system only."""
    return top in SYSTEM_MODULES or top.startswith(("win32", "_win32"))


def _signal_kind(name: str) -> str | None:
    """POSIX signals and the Windows console events (signal.SIGTERM, signal.Signals, signal.pthread_kill, signal.CTRL_C_EVENT)."""
    attribute = name.split(".", 1)[1] if "." in name else ""
    if attribute.startswith(("SIG", "CTRL_")) or attribute in ("Signals", "pthread_kill", "setitimer", "alarm", "pause", "siginterrupt"):
        return "signal.SIG*"
    return None


def _kind(name: str) -> str | None:
    """The kind of site a fully named thing is, or None. `name` is dotted, as imported: "os.killpg", "signal.SIGKILL"."""
    top = name.split(".")[0]
    if _system_module(top):
        return top
    if top in WHOLE_MODULES:
        return f"{top} module"
    if name in SYSTEM_NAMES:
        return name
    if top == "os" and re.fullmatch(r"os\.(P_[A-Z]+|W[A-Z]+)", name):  # the flags of os.waitid and os.waitpid
        return "os.P_*/os.W*"
    if top == "signal":
        return _signal_kind(name)
    parts = name.split(".")
    # WindowsSelectorEventLoopPolicy and the others, ProactorEventLoop, and the two modules that import only on Windows
    if top == "asyncio" and (parts[-1].startswith("Windows") or parts[-1] == "ProactorEventLoop"
                             or (len(parts) > 1 and parts[1] in ("windows_events", "windows_utils"))):
        return "asyncio Windows names"
    if top == "subprocess" and name.split(".")[-1].startswith(("CREATE_", "STARTF_", "STARTUPINFO", "SW_", "CTRL_")):
        return "subprocess Windows flags"
    return None


def _program(text: str, whole: bool = False) -> str | None:
    """The program a command runs, as COMMANDS writes it: the last part of its path, in lower case, without ".exe". `whole`:
    the text is a list's first item, the program's path itself (`C:\\Program Files\\...\\pwsh.exe`); otherwise it is a
    command written as text, whose program is its first word (or, when it starts with a quotation mark, what is inside the
    quotation marks)."""
    text = text.lstrip()
    if whole:
        word = text
    elif text[:1] in ("\"", "'"):
        end = text.find(text[0], 1)
        word = text[1:end] if end > 0 else text[1:]
    else:
        word = text.split()[0] if text.split() else ""
    word = re.split(r"[\\/]", word)[-1].lower()
    return word.removesuffix(".exe")


def _own_statements(nodes: list[ast.AST], kinds: tuple[type, ...]) -> list[ast.stmt]:
    """The statements of the given kinds in one scope, in the order they are written: those in `nodes` and in the blocks
    inside them (`if`, `try` and its `except` blocks, `with`, `match`, ...), but not those in a function or class written
    inside them, which have their own scope."""
    found = []
    for node in nodes:
        if isinstance(node, kinds):
            found.append(node)
        elif not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            found.extend(_own_statements([child for child in ast.iter_child_nodes(node) if not isinstance(child, ast.expr)],
                                         kinds))
    return found


def _own_imports(nodes: list[ast.AST]) -> list[ast.Import | ast.ImportFrom]:
    """The import statements of one scope (see `_own_statements`)."""
    return _own_statements(nodes, (ast.Import, ast.ImportFrom))


def _global_imports(tree: ast.Module) -> list[ast.Import | ast.ImportFrom]:
    """The imports that a function makes for the whole module, by declaring the name `global` first (`def setup(): global
    os; import os`), each cut down to the names so declared."""
    found = []
    for function in ast.walk(tree):
        if not isinstance(function, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        declared = {name for statement in _own_statements(function.body, (ast.Global,)) for name in statement.names}
        for statement in _own_imports(function.body):
            if aliases := [alias for alias in statement.names if _bound_by(alias, statement) in declared]:
                cut = ast.Import(names=aliases) if isinstance(statement, ast.Import) \
                    else ast.ImportFrom(module=statement.module, names=aliases, level=statement.level)
                found.append(ast.copy_location(cut, statement))
    return found


def _bound_by(alias: ast.alias, statement: ast.Import | ast.ImportFrom) -> str:
    """The local name an import binds: `import os.path` binds `os`, `import os as o` and `from os import sep as o` bind `o`."""
    if alias.asname:
        return alias.asname
    return alias.name.split(".")[0] if isinstance(statement, ast.Import) else alias.name


def _parameters(arguments: ast.arguments) -> list[str]:
    every = [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs, arguments.vararg, arguments.kwarg]
    return [argument.arg for argument in every if argument is not None]


class _Finder(ast.NodeVisitor):
    """Visits a file in order and knows, at each point, what each name stands for.

    Imports and plain assignments make names. Names are scoped: a function, a lambda, a comprehension and a class body each
    start from the names around them, and what they make is forgotten when they end. A name an import made is kept,
    whatever is assigned to it afterwards and in whatever scope, as the visit before assignments were followed did; so is
    one an import in an enclosing scope made. A name an assignment (or `:=`) made is replaced by a later assignment, and
    forgotten by an assignment of something unresolved, a parameter, a loop's or comprehension's variable, a tuple target,
    a `with ... as`, an `except ... as`, a `case` pattern's name, or a `def` or `class` of that name; only in that scope. A
    function written in a class body starts, as in Python, from the names around the class, not the class body's, except
    that it also knows the names the class body's own imports made."""

    def __init__(self) -> None:
        self.names: dict[str, str] = {}  # what each local name stands for: "p" -> "platform", "s" -> "platform.system"
        self.assigned: set[str] = set()  # the names in `names` that an assignment set, rather than an import
        self.sites: set[tuple[int, str]] = set()  # (line, kind): a line counts once for each kind
        self.found: set[tuple[int, str]] = set()  # what a subclass's own check finds, (line, kind)
        # Inside a class body: the names and assigned names around the class, and the names the class body's imports make.
        # A function written in the class body starts from these (`visit_FunctionDef`). None anywhere else.
        self.around_class: tuple[dict[str, str], set[str], set[str]] | None = None
        # Inside a comprehension: the `:=` assignments made in it, (name, what it stands for), in order. Python makes them
        # in the scope around the comprehension, so they are made there again when it ends (`_in_scope`). None elsewhere.
        self.walrus: list[tuple[str, str | None]] | None = None

    def _note(self, node: ast.AST, name: str | None) -> None:
        if name is not None and (kind := _kind(name)) is not None:
            self.sites.add((node.lineno, kind))

    def _imported_as(self, local: str, full: str) -> None:
        """An import makes `local` stand for `full`: from here on it is an import's name, which assignments do not change."""
        self.names[local] = full
        self.assigned.discard(local)

    def _bind(self, target: ast.expr, stands_for: str | None) -> None:
        """An assignment to `target` of something that stands for `stands_for` (None: something unresolved). Only a plain
        name is followed; each name in a tuple or list target is given something unresolved."""
        if isinstance(target, ast.Tuple | ast.List):
            for element in target.elts:
                self._bind(element, None)
        elif isinstance(target, ast.Starred):
            self._bind(target.value, None)
        elif isinstance(target, ast.Name):
            self._bind_name(target.id, stands_for)

    def _bind_name(self, name: str, stands_for: str | None) -> None:
        if name in self.names and name not in self.assigned:
            return  # an import made it: kept
        if stands_for is None:
            self.names.pop(name, None)
            self.assigned.discard(name)
        else:
            self.names[name] = stands_for
            self.assigned.add(name)

    def _in_scope(self, imports_of: list[ast.AST], parameters: list[str], visit_body, comprehension: bool = False) -> None:
        """Visits a new scope: from a copy of the names around it, with its parameters forgotten and its own imports known
        first (so that a use above an import in the same scope is resolved), and back to the names around it afterwards.
        A comprehension's `:=` assignments are then made again in the scope around it, where Python makes them."""
        saved = dict(self.names), set(self.assigned), self.around_class, self.walrus
        self.around_class = None  # a scope inside a class body is not the class body
        self.walrus = [] if comprehension else None  # a `:=` in a function or lambda stays in it
        try:
            for parameter in parameters:
                self._bind_name(parameter, None)
            for node in _own_imports(imports_of):
                self.visit(node)
            visit_body()
        finally:
            made = self.walrus or []
            self.names, self.assigned, self.around_class, self.walrus = saved
        for name, stands_for in made:
            self._may_bind(name, stands_for)
            if self.walrus is not None:  # a comprehension inside another: on out to the scope around both
                self.walrus.append((name, stands_for))

    def _may_bind(self, name: str, stands_for: str | None) -> None:
        """A `:=` in a comprehension assigns only if the comprehension runs it, which may never happen (an empty iterable, a
        generator never consumed), so the name may keep what it stood for or take the new value. A name holds one meaning, so
        the one more worth reporting is kept: a command, then something known, then the new value."""
        old = self.names.get(name) if name in self.assigned else None
        if stands_for is not None and stands_for.startswith((HOLDS_COMMAND, HOLDS_COMMANDS_BY_KEY)):
            self._bind_name(name, stands_for)
        elif old is not None and (old.startswith((HOLDS_COMMAND, HOLDS_COMMANDS_BY_KEY)) or stands_for is None):
            return  # it keeps the command, or what it stood for, which the new unresolved value need not replace
        else:
            self._bind_name(name, stands_for)

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        for decorator in node.decorator_list:
            self.visit(decorator)
        self.visit(node.args)  # defaults and annotations belong to the scope around the function
        if node.returns is not None:
            self.visit(node.returns)
        self._bind_name(node.name, None)
        if self.around_class is None:
            self._in_scope(node.body, _parameters(node.args), lambda: [self.visit(statement) for statement in node.body])
            return
        # A method: it does not see the class body's names (a class attribute or method named `run` does not hide the
        # module's `run`), only the names around the class and those the class body's own imports made.
        names, assigned, imported = self.around_class
        in_class = dict(self.names), set(self.assigned)
        own = {name: self.names[name] for name in imported if name in self.names and name not in self.assigned}
        self.names, self.assigned = {**names, **own}, assigned - own.keys()
        try:
            self._in_scope(node.body, _parameters(node.args), lambda: [self.visit(statement) for statement in node.body])
        finally:
            self.names, self.assigned = in_class

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self.visit(node.args)
        self._in_scope([], _parameters(node.args), lambda: self.visit(node.body))

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for outside in (*node.decorator_list, *node.bases, *node.keywords):
            self.visit(outside)
        self._bind_name(node.name, None)
        around = dict(self.names), set(self.assigned), {_bound_by(alias, imported) for imported in _own_imports(node.body)
                                                         for alias in imported.names}

        def visit_body() -> None:
            self.around_class = around  # set inside the scope, which puts back what was there before
            for statement in node.body:
                self.visit(statement)
        self._in_scope(node.body, [], visit_body)

    def _comprehension(self, node: ast.ListComp | ast.SetComp | ast.GeneratorExp | ast.DictComp, results: list[ast.expr]) -> None:
        def visit_body() -> None:
            for generator in node.generators:
                self.visit(generator.iter)
                self.visit(generator.target)
                self._bind(generator.target, None)
                for condition in generator.ifs:
                    self.visit(condition)
            for result in results:
                self.visit(result)
        self._in_scope([], [], visit_body, comprehension=True)

    def visit_ListComp(self, node: ast.ListComp | ast.SetComp | ast.GeneratorExp) -> None:
        self._comprehension(node, [node.elt])

    visit_SetComp = visit_GeneratorExp = visit_ListComp

    def visit_DictComp(self, node: ast.DictComp) -> None:
        self._comprehension(node, [node.key, node.value])

    def visit_For(self, node: ast.For | ast.AsyncFor) -> None:
        self.visit(node.iter)
        self.visit(node.target)
        self._bind(node.target, None)
        for statement in (*node.body, *node.orelse):
            self.visit(statement)

    visit_AsyncFor = visit_For

    def visit_withitem(self, node: ast.withitem) -> None:
        self.visit(node.context_expr)
        if node.optional_vars is not None:  # `with open(p) as sep`: what `as` names is something unresolved
            self.visit(node.optional_vars)
            self._bind(node.optional_vars, None)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is not None:
            self.visit(node.type)
        if node.name is not None:  # `except E as sep`
            self._bind_name(node.name, None)
        for statement in node.body:
            self.visit(statement)

    def visit_MatchAs(self, node: ast.MatchAs) -> None:
        self.generic_visit(node)
        if node.name is not None:  # `case sep:` and `case [x] as sep:` capture the value
            self._bind_name(node.name, None)

    def visit_MatchStar(self, node: ast.MatchStar) -> None:
        if node.name is not None:  # `case [*sep]`
            self._bind_name(node.name, None)

    def visit_MatchMapping(self, node: ast.MatchMapping) -> None:
        self.generic_visit(node)
        if node.rest is not None:  # `case {**sep}`
            self._bind_name(node.rest, None)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            top = alias.name.split(".")[0]
            self._imported_as(alias.asname or top, alias.name if alias.asname else top)
            if _system_module(top) or top == "asyncio":  # `import asyncio.windows_events` is a site; `import asyncio` is not
                self._note(node, alias.name)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.level or not node.module:
            return  # relative imports are LeafPeek's own
        if node.module in STARRED and any(alias.name == "*" for alias in node.names):
            self.sites.add((node.lineno, f"from {node.module} import *"))
        for alias in node.names:
            full = f"{node.module}.{alias.name}"
            self._imported_as(alias.asname or alias.name, full)
            self._note(node, full if not _system_module(node.module.split(".")[0]) else node.module)

    def _dotted(self, node: ast.AST) -> str | None:
        """`os.path.join` -> "os.path.join", with the first name resolved through the imports; None if it is not a name."""
        if isinstance(node, ast.Name):
            return self.names.get(node.id)
        if isinstance(node, ast.Attribute):
            base = self._dotted(node.value)
            return f"{base}.{node.attr}" if base else None
        return None

    def _imported(self, node: ast.AST) -> str | None:
        """The module a call imports when it is an importer given a constant name (`__import__("ctypes")` -> "ctypes")."""
        if not isinstance(node, ast.Call):
            return None
        called = "__import__" if isinstance(node.func, ast.Name) and node.func.id == "__import__" else self._dotted(node.func)
        if called not in IMPORTERS:
            return None
        return _text_constant(node.args[0] if node.args else _keyword(node, "name"))

    def _command_word(self, node: ast.expr | None, whole: bool = False) -> str | None:
        """The program of one system only (a word of COMMANDS) that a command, given to a function that runs one, runs; None
        if it is none of them or cannot be told. Read: text (its first word), an f-string whose first part is text with a
        space in it, a list or tuple (its first item, whole: a program's path; `*x` is read as `x`), `a + b` (`a`), a dictionary (the
        first of its values that holds such a program), `{...}[k]` (the dictionary written there, or a name this scope assigned
        one to), `a if c else b` (either), text built with `%` or `.format` (the text's first word), `(c := ...)` (what is
        assigned), and a name this scope assigned one of these to.
        `whole`: text is a program's whole path, not a command (create_subprocess_exec's first argument)."""
        word = None
        if (text := _text_constant(node)) is not None:
            word = _program(text, whole=whole)
        elif isinstance(node, ast.JoinedStr) and node.values and (first := _text_constant(node.values[0])) is not None \
                and re.match(r"\s*\S+\s", first):  # the first word ends inside the text, not in what follows it
            word = _program(first)
        elif isinstance(node, ast.List | ast.Tuple) and node.elts:
            first = node.elts[0]
            if (text := _text_constant(first)) is not None:
                word = _program(text, whole=True)
            else:
                return self._command_word(first.value if isinstance(first, ast.Starred) else first)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return self._command_word(node.left)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod) and (text := _text_constant(node.left)) is not None:
            word = _program(text)  # "open %s" % p
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format" \
                and (text := _text_constant(node.func.value)) is not None:
            word = _program(text)  # "open {}".format(p)
        elif isinstance(node, ast.IfExp):
            return self._command_word(node.body, whole) or self._command_word(node.orelse, whole)
        elif isinstance(node, ast.NamedExpr):
            return self._command_word(node.value, whole)
        elif isinstance(node, ast.Dict):
            return next((word for value in node.values if (word := self._command_word(value)) is not None), None)
        elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Dict):  # not `command[1:]`
            return self._command_word(node.value)
        elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) \
                and self.names.get(node.value.id, "").startswith(HOLDS_COMMANDS_BY_KEY):  # a dictionary's `d[k]`, not a list's
            return self.names[node.value.id].removeprefix(HOLDS_COMMANDS_BY_KEY)
        elif isinstance(node, ast.Name) and self.names.get(node.id, "").startswith((HOLDS_COMMAND, HOLDS_COMMANDS_BY_KEY)):
            return self.names[node.id].split(":", 1)[1]
        return word if word in COMMANDS else None

    def _runs(self, node: ast.Call) -> bool:
        """Whether a call runs the program its first argument (or COMMAND_KEYWORDS) names: a RUN_FUNCTIONS function, or
        `start` called on `processes()` of LeafPeek's platform layer."""
        if self._dotted(node.func) in RUN_FUNCTIONS:
            return True
        function = node.func
        return isinstance(function, ast.Attribute) and function.attr == "start" and isinstance(function.value, ast.Call) \
            and self._dotted(function.value.func) == PROCESSES

    def _stands_for(self, value: ast.expr) -> str | None:
        """What a name assigned from `value` stands for: a name the imports resolve, the module an importer returns, or a
        command of one system (HOLDS_COMMAND and the program)."""
        if (word := self._command_word(value)) is not None:
            return (HOLDS_COMMANDS_BY_KEY if isinstance(value, ast.Dict) else HOLDS_COMMAND) + word
        if (dotted := self._dotted(value)) is not None:
            return dotted
        module = self._imported(value)
        if module is not None and isinstance(value.func, ast.Name) and value.func.id == "__import__":
            fromlist = value.args[3] if len(value.args) > 3 else _keyword(value, "fromlist")
            empty = fromlist is None or (isinstance(fromlist, ast.List | ast.Tuple) and not fromlist.elts) \
                or (isinstance(fromlist, ast.Constant) and not fromlist.value)
            if empty:
                return module.split(".")[0]  # __import__("os.path") returns os itself
        return module

    def visit_Assign(self, node: ast.Assign) -> None:
        """`s = signal`: from here on, in this scope, `s` stands for signal (see `_Finder` and `_bind`)."""
        self.generic_visit(node)
        stands_for = self._stands_for(node.value)
        for target in node.targets:
            self._bind(target, stands_for)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self.generic_visit(node)
        if node.value is not None:  # `sep: str` with no value assigns nothing
            self._bind(node.target, self._stands_for(node.value))

    def visit_NamedExpr(self, node: ast.NamedExpr) -> None:
        """`(sep := ",")` is an assignment like `sep = ","`; in a comprehension, of the scope around it (`_in_scope`)."""
        self.generic_visit(node)
        stands_for = self._stands_for(node.value)
        self._bind(node.target, stands_for)
        if self.walrus is not None:
            self.walrus.append((node.target.id, stands_for))

    def _start_method_read(self, node: ast.expr) -> bool:
        """`multiprocessing.get_start_method()`, however imported, or any method of that name called
        (`multiprocessing.get_context().get_start_method()`, `ctx.get_start_method()`)."""
        return isinstance(node, ast.Call) and (self._dotted(node.func) == "multiprocessing.get_start_method" or (
            isinstance(node.func, ast.Attribute) and node.func.attr == "get_start_method"))

    def visit_Compare(self, node: ast.Compare) -> None:
        """A chained comparison compares each operand with the next only (`a == b in c` is `a == b and b in c`), so each
        pair of neighbours is looked at by itself."""
        sides = [node.left, *node.comparators]
        for pair in zip(sides, sides[1:]):
            texts = [text for side in pair for text in _texts(side)]
            if any(self._dotted(side) in SEPARATORS for side in pair) and texts:
                self.sites.add((node.lineno, "separator comparison"))
            if any(self._start_method_read(side) for side in pair) and any(text != "spawn" for text in texts):
                self.sites.add((node.lineno, "start method other than spawn"))
        self.generic_visit(node)

    def visit_Dict(self, node: ast.Dict) -> None:
        for key in node.keys:  # a key is None for `**other`
            if (setting := _text_constant(key)) in KEYWORDS:
                self.sites.add((key.lineno, f"{setting}="))
        self.generic_visit(node)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        if (setting := _text_constant(node.slice)) in KEYWORDS:
            self.sites.add((node.lineno, f"{setting}="))
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self._note(node, self._dotted(node))
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if node.id in self.names and isinstance(node.ctx, ast.Load):
            self._note(node, self.names[node.id])

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Name) and node.func.id in ("getattr", "hasattr") and len(node.args) >= 2:
            owner, attribute = self._dotted(node.args[0]), node.args[1]
            if owner and isinstance(attribute, ast.Constant) and isinstance(attribute.value, str):
                self._note(node, f"{owner}.{attribute.value}")
            probing = node.func.id == "hasattr" or len(node.args) >= 3 or any(k.arg == "default" for k in node.keywords)
            if owner in PROBED and probing:
                self.sites.add((node.lineno, f"probe of {owner}"))
        self._note(node, self._imported(node))  # importing a module named by a constant is importing it
        if self._dotted(node.func) in START_METHODS:
            method = _text_constant(node.args[0] if node.args else _keyword(node, "method"))
            if method is not None and method != "spawn":
                self.sites.add((node.lineno, "start method other than spawn"))
        if self._runs(node):
            command = node.args[0] if node.args else next((k.value for k in node.keywords if k.arg in COMMAND_KEYWORDS), None)
            whole = self._dotted(node.func) == "asyncio.create_subprocess_exec"  # its program is a path, not a command
            if (word := self._command_word(command, whole=whole)) is not None:
                self.sites.add((node.lineno, f"{word} command"))
        for keyword in node.keywords:
            if keyword.arg in KEYWORDS:
                self.sites.add((node.lineno, f"{keyword.arg}="))
        self.generic_visit(node)


def _visit(finder: _Finder, source: str) -> _Finder:
    """Visits a file with `finder`, the one way every check here resolves names: the module's own imports first, wherever
    they are in it, so that a name used in a function above its import is still known, and with them the imports a
    function makes of a name it declares `global` (a function's and a class's own imports are read first in the same way
    when the visit enters it); then the whole file in order, following assignments
    as the visit meets them. A site an import makes is noted twice, which a set of (line, kind) counts once."""
    tree = ast.parse(source)
    for node in (*_own_imports(tree.body), *_global_imports(tree)):
        finder.visit(node)
    finder.visit(tree)
    return finder


def sites_in(source: str) -> Counter:
    """How many lines of a file use each kind of system-specific thing."""
    return Counter(kind for _, kind in _visit(_Finder(), source).sites)


def sites(root=LEAFPEEK) -> Counter:
    found = Counter()
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        if relative.startswith("platform/"):
            continue
        for kind, count in sites_in(path.read_text(encoding="utf-8")).items():
            found[(relative, kind)] = count
    return found


# (file under leafpeek/, kind): how many lines use it.
ALLOWED: dict[tuple[str, str], int] = {}


def test_system_specific_code_is_only_in_the_platform_layer_or_on_the_list():
    found = sites()
    new = {site: count for site, count in found.items() if count > ALLOWED.get(site, 0)}
    assert not new, f"system-specific code outside leafpeek/platform/ (add an interface there instead): {new}"


def test_the_list_holds_only_sites_that_still_exist():
    found = sites()
    gone = {site: count for site, count in ALLOWED.items() if found.get(site, 0) < count}
    assert not gone, f"these sites were moved or removed; lower or remove them in ALLOWED: {gone}"


NEW_SITES = {
    "import platform as p\np.system()\n": {"platform module": 1},
    "from platform import system\nsystem()\n": {"platform module": 2},
    "from platform import mac_ver as m\n": {"platform module": 1},
    "import sys\nif sys.platform == 'win32':\n    pass\n": {"sys.platform": 1},
    "from sys import platform\n": {"sys.platform": 1},
    "from os import killpg\n": {"os.killpg": 1},
    "import os as o\no.killpg(1, 9)\n": {"os.killpg": 1},
    "import os\nos.setsid()\nos.uname()\nos.startfile('x')\n": {"os.setsid": 1, "os.uname": 1, "os.startfile": 1},
    "import os\nif os.name == 'nt':\n    pass\n": {"os.name": 1},
    "import os\nf = getattr(os, 'startfile', None)\n": {"os.startfile": 1, "probe of os": 1},
    "import os\nhasattr(os, 'killpg')\n": {"os.killpg": 1, "probe of os": 1},
    "from signal import SIGKILL\n": {"signal.SIG*": 1},
    "import signal\nsignal.Signals(2)\n": {"signal.SIG*": 1},
    "import signal as s\ns.pthread_kill(1, s.SIGINT)\n": {"signal.SIG*": 1},
    "import os, ctypes\n": {"ctypes": 1},
    "from ctypes import wintypes\n": {"ctypes": 1},
    "import winreg\n": {"winreg": 1},
    "import msvcrt, fcntl, termios, _winapi\n": {"msvcrt": 1, "fcntl": 1, "termios": 1, "_winapi": 1},
    "import objc\nimport AppKit\nimport Quartz\nimport ScreenCaptureKit\n": {"objc": 1, "AppKit": 1, "Quartz": 1, "ScreenCaptureKit": 1},
    "from winrt.windows.foundation import HResult\n": {"winrt": 1},
    "import subprocess\nsubprocess.Popen([], preexec_fn=None)\n": {"preexec_fn=": 1},
    "import subprocess\nsubprocess.Popen([], creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)\n":
        {"creationflags=": 1, "subprocess Windows flags": 1},
    "import subprocess\nsubprocess.Popen([], start_new_session=True)\n": {"start_new_session=": 1},
    "def f():\n    return os.getuid()\nimport os\n": {"os.getuid": 1},
    # Review round 2, fix 2:
    "import os\nos.waitid(os.P_PID, 1, os.WEXITED | os.WNOHANG)\n": {"os.waitid": 1, "os.P_*/os.W*": 1},
    "import os\nos.add_dll_directory(\"x\")\nos.O_BINARY\nos.getloadavg()\n":
        {"os.add_dll_directory": 1, "os.O_BINARY": 1, "os.getloadavg": 1},
    "import os\nhasattr(os, \"waitid\")\n": {"os.waitid": 1, "probe of os": 1},
    "import os\nhasattr(os, \"anything\")\n": {"probe of os": 1},
    "import sys\ngetattr(sys, \"anything\", None)\n": {"probe of sys": 1},
    "import signal\ngetattr(signal, \"anything\", default=None)\n": {"probe of signal": 1},
    # The check-rules item (leafpeek.work/2026-12-12-check-rules-forbids-psutil-...):
    "import posix, nt, curses, _curses\n": {"posix": 1, "nt": 1, "curses": 1, "_curses": 1},
    "import win32gui, win32con, win32process, pythoncom, comtypes\n":
        {"win32gui": 1, "win32con": 1, "win32process": 1, "pythoncom": 1, "comtypes": 1},
    "import sysconfig, sys, time\nsysconfig.get_platform()\nsys.winver\ntime.tzset()\n":
        {"sysconfig.get_platform": 1, "sys.winver": 1, "time.tzset": 1},
    "import asyncio\nasyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())\n": {"asyncio Windows names": 1},
    "from asyncio import WindowsProactorEventLoopPolicy\n": {"asyncio Windows names": 1},
    "m = __import__(\"ctypes\")\n": {"ctypes": 1},
    "import importlib\nimportlib.import_module(\"winreg\")\n": {"winreg": 1},
    "from importlib import import_module\nimport_module(name=\"msvcrt\")\n": {"msvcrt": 1},
    "import importlib as il\nil.import_module(\"platform\")\n": {"platform module": 1},
    "from os import *\n": {"from os import *": 1},
    "from sys import *\n": {"from sys import *": 1},
    "from signal import *\n": {"from signal import *": 1},
    # The boundary-test forms item (leafpeek.work/2026-12-13-the-boundary-test-finds-the-system-specific-forms-it-still-misses):
    "import win32com.client, win32file, win32event\n": {"win32com": 1, "win32file": 1, "win32event": 1},
    "from win32com.client import Dispatch\nimport winerror, servicemanager, winxpgui\n":
        {"win32com": 1, "winerror": 1, "servicemanager": 1, "winxpgui": 1},
    "from importlib import import_module\no = import_module(\"os\")\no.killpg(1, 9)\n": {"os.killpg": 1},
    "import signal\ns = signal\ns.SIGTERM\n": {"signal.SIG*": 1},
    "o = __import__(\"os.path\")\no.killpg(1, 9)\n": {"os.killpg": 1},  # the bare __import__ gives the top-level module
    "from os import killpg\nkillpg = None\nkillpg(1, 9)\n": {"os.killpg": 2},  # a name an import made is kept
    "import os\nif os.path.sep == \"\\\\\":\n    pass\n": {"separator comparison": 1},
    "from os import sep, linesep, pathsep\nsep != \"/\"\nlinesep == \"\\r\\n\"\n\";\" in pathsep\n": {"separator comparison": 3},
    "import os\nos.altsep\nos.path.altsep is None\n": {"os.altsep": 1, "os.path.altsep": 1},
    "kw = {}\nkw[\"creationflags\"] = 8\n": {"creationflags=": 1},
    "kw = {\"start_new_session\": True}\nf(**kw)\n": {"start_new_session=": 1},
    "import asyncio\nasyncio.ProactorEventLoop()\n": {"asyncio Windows names": 1},
    "import asyncio.windows_events\n": {"asyncio Windows names": 1},
    "from asyncio import windows_events\n": {"asyncio Windows names": 1},
    "from asyncio.windows_utils import pipe\n": {"asyncio Windows names": 1},
    "import multiprocessing\nmultiprocessing.set_start_method(\"fork\")\n": {"start method other than spawn": 1},
    "from multiprocessing import set_start_method\nset_start_method(method=\"forkserver\")\n": {"start method other than spawn": 1},
    "import multiprocessing as mp\nctx = mp.get_context(\"fork\")\n": {"start method other than spawn": 1},
    # Review round 1 of the boundary-test forms item. Rules that no test pinned (finding 4):
    "p = __import__(\"os.path\", fromlist=[\"sep\"])\np.altsep\n": {"os.path.altsep": 1},  # a fromlist gives os.path itself
    "import _win32sysloader\n": {"_win32sysloader": 1},
    "from importlib import import_module\np = import_module(\"os.path\")\np.altsep\n": {"os.path.altsep": 1},
    "f(creationflags=0, kw={\n    \"timeout\": 5,\n    \"creationflags\": 8,\n})\n": {"creationflags=": 2},  # the key's own line
    # an import makes a name an import's again, so an unresolved assignment after it keeps it
    "import signal\ns = signal\ndef f():\n    import os as s\n    s = None\n    s.killpg(1, 9)\n": {"os.killpg": 1},
    # An assignment never replaces a name an import made, in its own scope or an inner one (finding 1):
    "from os import killpg\nimport functools\ndef f():\n    killpg = functools.partial\ndef g():\n    killpg(1, 9)\n":
        {"os.killpg": 2},
    "from os import killpg\nimport functools\nkillpg = functools.partial\nkillpg(1, 9)\n": {"os.killpg": 2},
    # Names are scoped (findings 2 and 3): what a function assigns does not change the name outside it, a name the module
    # assigned is known in a function that does not assign it, and an import in a function is known in the functions inside
    # it, even above it.
    "import signal\ns = signal\ndef f():\n    s = None\ns.SIGTERM\n": {"signal.SIG*": 1},
    "import signal\ns = signal\ndef f():\n    return s.SIGTERM\n": {"signal.SIG*": 1},
    "def f():\n    from os import killpg\n    def g():\n        killpg(1, 9)\n": {"os.killpg": 2},
    "def f():\n    killpg(1, 9)\n    from os import killpg\n": {"os.killpg": 2},
    # Review round 2 of the boundary-test forms item. A method starts from the names around its class, so a class attribute
    # named `s` does not hide the module's `s` (fix 1); a class body's own import is known in its methods:
    "import signal\ns = signal\nclass T:\n    s = 1\n    def f(self):\n        return s.SIGTERM\n": {"signal.SIG*": 1},
    # The class body is a scope: what it assigns is forgotten after it.
    "import signal\ns = signal\nclass T:\n    s = None\ns.SIGTERM\n": {"signal.SIG*": 1},
    "class C:\n    import os\n    def f(self):\n        os.killpg(1, 9)\n": {"os.killpg": 1},
    # A comprehension's variable does not leak out of it, and a function's defaults are visited:
    "import signal\ns = signal\n[s for s in range(3)]\ns.SIGTERM\n": {"signal.SIG*": 1},
    "import os\ndef f(k=os.killpg):\n    pass\n": {"os.killpg": 1},
    # An import of a name a function declares `global` is the module's, as origin/main's copy found it (round 3):
    "def setup():\n    global os\n    import os, json\ndef go():\n    os.killpg(1, 9)\n": {"os.killpg": 1},
    # The commands item (leafpeek.work/2026-12-14-the-boundary-test-finds-system-specific-commands-run-outside-the-platform-layer).
    # A system-specific program run outside the platform layer, given at the call:
    "import subprocess\nsubprocess.run([\"open\", \"-R\", p], timeout=5)\n": {"open command": 1},
    "import subprocess\nsubprocess.run([\"explorer\", p], timeout=5)\n": {"explorer command": 1},
    "import subprocess\nsubprocess.run([\"explorer.exe\", p], timeout=5)\n": {"explorer command": 1},
    "import subprocess\nsubprocess.run([\"xdg-open\", p], timeout=5)\n": {"xdg-open command": 1},
    "import subprocess\nsubprocess.run([\"osascript\", \"-e\", s], timeout=5)\n": {"osascript command": 1},
    "import subprocess\nsubprocess.run([\"cmd\", \"/c\", \"dir\"], timeout=5)\n": {"cmd command": 1},
    "import subprocess\nsubprocess.run([\"cmd.exe\", \"/c\", \"dir\"], timeout=5)\n": {"cmd command": 1},
    "import subprocess\nsubprocess.run([\"powershell\", \"-c\", s], timeout=5)\n": {"powershell command": 1},
    "import subprocess\nsubprocess.run([\"powershell.exe\", \"-c\", s], timeout=5)\n": {"powershell command": 1},
    "import subprocess\nsubprocess.run(\"start notepad\", shell=True, timeout=5)\n": {"start command": 1},
    "from subprocess import Popen, call, check_call, check_output\nPopen([\"open\", p])\ncall([\"open\", p])\n"
    "check_call([\"open\", p])\ncheck_output([\"open\", p])\n": {"open command": 4},
    "import subprocess\nsubprocess.Popen(args=(\"open\", p))\n": {"open command": 1},
    "import os\nos.system(\"open \" + p)\n": {"open command": 1},
    "import subprocess\nsubprocess.run('\"C:\\\\Windows\\\\System32\\\\CMD.EXE\" /c dir', timeout=5)\n": {"cmd command": 1},
    "import subprocess\nsubprocess.run([\"/usr/bin/open\", p], timeout=5)\n": {"open command": 1},
    "import subprocess\nsubprocess.run(f\"open {p}\", shell=True, timeout=5)\n": {"open command": 1},
    "import subprocess\nsubprocess.run([\"open\"] + rest, timeout=5)\n": {"open command": 1},
    "import subprocess\nsubprocess.run({\"show\": [\"open\", \"-R\", p], \"web\": [\"open\", p]}[kind], timeout=5)\n":
        {"open command": 1},
    "from leafpeek import platform\nplatform.processes().start([\"osascript\", \"-e\", s])\n": {"osascript command": 1},
    # ... or held in a name of the same function:
    "import subprocess\ndef f(p):\n    command = [\"open\", p]\n    subprocess.run(command, timeout=5)\n": {"open command": 1},
    "import subprocess\nbase = [\"open\"]\nsubprocess.run([*base, p], timeout=5)\n": {"open command": 1},
    # Spec review: a list's first item is the program's whole path, spaces and all; create_subprocess_exec's `program=`.
    "import subprocess\nsubprocess.run([\"C:\\\\Program Files\\\\PowerShell\\\\7\\\\pwsh.exe\", \"-c\", s], timeout=5)\n":
        {"pwsh command": 1},
    "import asyncio\nasyncio.create_subprocess_exec(program=\"osascript\")\n": {"osascript command": 1},
    # A separator compared with a tuple, list or set of text, and the start method read back and compared with text:
    "import os\nif os.sep in (\"\\\\\",):\n    pass\n": {"separator comparison": 1},
    "import os\nos.linesep in [\"\\r\\n\"]\n": {"separator comparison": 1},
    "import os\nos.sep in {\"\\\\\", \"/\"}\n": {"separator comparison": 1},
    "import multiprocessing\nmultiprocessing.get_start_method() == \"fork\"\n": {"start method other than spawn": 1},
    "import multiprocessing\nmultiprocessing.get_context().get_start_method() == \"fork\"\n": {"start method other than spawn": 1},
    "from multiprocessing import get_start_method\nget_start_method() in (\"fork\", \"forkserver\")\n":
        {"start method other than spawn": 1},
    # Review round 1: a `:=` inside a comprehension assigns the name of the scope around it, which keeps it afterwards; and
    # create_subprocess_exec's first argument (or `program=`) is the program's whole path, spaces and all.
    "import subprocess\ncommand = [\"git\"]\n[(command := [\"open\"]) for _ in [0]]\nsubprocess.run(command, timeout=5)\n":
        {"open command": 1},
    # The conditional-expression item: four more forms at the call, and a `:=` in a comprehension that may never run, which
    # may assign: the name keeps what it held, and may hold the new value too, so a command either way is found.
    "import subprocess\nsubprocess.run([\"open\", p] if mac else [\"explorer\", p], timeout=5)\n": {"open command": 1},
    "import subprocess\nsubprocess.run([\"git\", p] if mac else [\"explorer\", p], timeout=5)\n": {"explorer command": 1},
    "import subprocess\nsubprocess.run(\"open %s\" % p, shell=True, timeout=5)\n": {"open command": 1},
    "import subprocess\nsubprocess.run(\"open {}\".format(p), shell=True, timeout=5)\n": {"open command": 1},
    "import subprocess\nsubprocess.run((c := [\"open\", p]), timeout=5)\n": {"open command": 1},
    "import subprocess\nd = {\"show\": [\"open\", p]}\nsubprocess.run(d[k], timeout=5)\n": {"open command": 1},
    "import subprocess\ncommand = [\"git\"]\npending = ((command := [\"open\"]) for _ in [0])\nsubprocess.run(command, timeout=5)\n":
        {"open command": 1},
    "import subprocess\ncommand = [\"open\"]\npending = ((command := [\"git\"]) for _ in [0])\nsubprocess.run(command, timeout=5)\n":
        {"open command": 1},
    "import subprocess\ncommand = [\"open\"]\npending = ((command := [\"git\"]) for _ in [])\nsubprocess.run(command, timeout=5)\n":
        {"open command": 1},
    "import subprocess\ncommand = [\"open\"]\n[(command := [\"git\"]) for _ in [0]]\nsubprocess.run(command, timeout=5)\n":
        {"open command": 1},
    "import subprocess\ndef f():\n    command = [\"git\"]\n    {k: [(command := [\"open\"]) for _ in k] for k in ks}\n"
    "    subprocess.run(command, timeout=5)\n": {"open command": 1},
    "import asyncio\nasyncio.create_subprocess_exec(\"C:\\\\Program Files\\\\PowerShell\\\\7\\\\pwsh.exe\", \"-c\", s)\n":
        {"pwsh command": 1},
    "import asyncio\nasyncio.create_subprocess_exec(program=\"C:\\\\Program Files\\\\PowerShell\\\\7\\\\pwsh.exe\")\n":
        {"pwsh command": 1},
}


def test_every_form_of_a_new_site_is_found():
    for source, expected in NEW_SITES.items():
        assert sites_in(source) == Counter(expected), source


def test_what_is_not_system_specific_is_not_a_site():
    assert sites_in("from leafpeek import platform\nplatform.current()\nplatform.here()\n") == Counter()
    assert sites_in("import os\nos.path.join('a', 'b')\nos.environ.get('X')\n") == Counter()
    assert sites_in("import signal\nsignal.signal\n") == Counter()
    assert sites_in("import os\ngetattr(os, \"path\")\n") == Counter()  # getattr without a default asks nothing of the system
    assert sites_in("from leafpeek.platform.base import Size\n") == Counter()
    assert sites_in("platform = 'mac'\nplatform.upper()\n") == Counter()
    assert sites_in("import importlib\nimportlib.import_module(name)\n") == Counter()  # a name built at run time
    assert sites_in("from importlib import import_module\n") == Counter()  # leafpeek/__init__.py loads its own modules so
    assert sites_in("from importlib import import_module\nimport_module(\"leafpeek.tools.rules\")\n") == Counter()
    assert sites_in("__import__(\"json\")\n") == Counter()
    assert sites_in("import asyncio\nasyncio.new_event_loop()\n") == Counter()
    assert sites_in("from json import *\n") == Counter()
    # The boundary-test forms item:
    assert sites_in("import os\nos.sep.join(parts)\n\"a\" + os.sep + \"b\"\ntext.split(os.linesep)\nc == os.sep\n") == Counter()
    assert sites_in("import multiprocessing\nmultiprocessing.get_context(\"spawn\")\nmultiprocessing.get_context(method=\"spawn\")\n"
                    "multiprocessing.set_start_method(\"spawn\")\nmultiprocessing.get_context()\n") == Counter()
    assert sites_in("import os\np = os.path\np.join(\"a\", \"b\")\n") == Counter()
    assert sites_in("{\"timeout\": 5}\nkw[\"env\"] = 1\nx = \"creationflags\"\n") == Counter()
    assert sites_in("import asyncio\nasyncio.SelectorEventLoop()\n") == Counter()
    assert sites_in("import asyncio.events\n") == Counter()
    # A name reused for ordinary text in another function is forgotten (review finding B1).
    assert sites_in("import os\ndef a(parts):\n    sep = os.sep\n    return sep.join(parts)\n"
                    "def b(line):\n    sep = \",\"\n    if sep == \";\":\n        pass\n") == Counter()
    # Its close variants (review round 1, finding 2): every other way a function makes its own `sep`. The module's `sep`
    # below is known in every function, so each form must forget it by itself.
    a = "import os\nsep = os.sep\nsep.join(parts)\n"
    for source in ("def a(parts):\n    from os import sep\n    return sep.join(parts)\n"
                   "def b(line):\n    sep = \",\"\n    if sep == \";\":\n        pass\n",  # an import in a function is its own
                   "import os\nsep = os.sep\ndef b(line, sep):\n    if sep == \";\":\n        pass\n",  # a parameter
                   "import os\nsep = os.sep\nf = lambda sep: sep == \";\"\n",  # a lambda's parameter
                   a + "def b():\n    for sep in \",;\":\n        if sep == \";\":\n            pass\n",  # a loop's target
                   a + "def b():\n    sep: str = \",\"\n    if sep == \";\":\n        pass\n",  # an annotated assignment
                   a + "def b(xs):\n    return [sep for sep in xs if sep == \";\"]\n",  # a comprehension's variable
                   a + "def b():\n    sep, end = \",\", \";\"\n    if sep == \";\":\n        pass\n",  # a tuple target
                   "import os\nsep = os.sep\nsep.join([])\ndef f():\n    def sep():\n        return \",\"\n    return sep() == \";\"\n",
                   # Review round 2: `with ... as`, `except ... as`, a `case` pattern's names and `:=` forget it too.
                   a + "def b():\n    with g() as sep:\n        if sep == \";\":\n            pass\n",
                   a + "def b():\n    try:\n        pass\n    except E as sep:\n        sep == \";\"\n",
                   a + "def b(x):\n    match x:\n        case sep:\n            sep == \";\"\n",
                   a + "def b(x):\n    match x:\n        case [*sep]:\n            sep == \";\"\n",
                   a + "def b(x):\n    match x:\n        case {**sep}:\n            sep == \";\"\n",
                   a + "def b():\n    if (sep := \",\") == \";\":\n        sep == \";\"\n"):
        assert sites_in(source) == Counter(), source


def test_a_program_that_is_not_a_system_command_or_is_not_run_is_not_a_site():
    """The commands item: only a command word that a call runs is a site, and only one written at the call or held in a name
    of the same function. A word in a list or string that is not run is ordinary text (the pointer's "open" state)."""
    for source in ("import subprocess, sys\nsubprocess.run([sys.executable, \"-m\", \"x\"], timeout=5)\n",
                   "import subprocess\nsubprocess.run([program, \"x\"], timeout=5)\n",
                   "import subprocess\ndef f(command):\n    subprocess.run(command, timeout=5)\n",
                   "import subprocess\ndef make(p):\n    command = [\"open\", p]\n    return command\n"
                   "def go(command):\n    subprocess.run(command, timeout=5)\n",
                   "import subprocess\ncommand = [\"open\"]\ncommand = make()\nsubprocess.run(command, timeout=5)\n",
                   "import subprocess\ncommand = [\"open\"]\ndef f(command):\n    subprocess.run(command, timeout=5)\n",
                   "import subprocess\nsubprocess.run([\"git\", \"status\"], timeout=5)\nsubprocess.run(\"git status\", shell=True, timeout=5)\n",
                   "states = (\"open\", \"pointing\", \"closed\")\nprint(\"open the file\")\n",
                   "import threading\nthread = threading.Thread(target=f)\nthread.start()\nother.start([\"open\"])\n",
                   "from leafpeek import platform\nplatform.processes().start([sys.executable, \"-m\", \"x\"])\n",
                   "import subprocess\nsubprocess.run([\"opener\", p], timeout=5)\nsubprocess.run(f\"{tool} open\", shell=True, timeout=5)\n",
                   "import subprocess\nsubprocess.run(f\"open{suffix} x\", shell=True, timeout=5)\n",  # the word goes on
                   "import os\nos.sep in parts\nc == os.sep\nch in (os.sep, \"/\")\n",
                   "import subprocess\ncommand = [\"open\", p]\nsubprocess.run(command[1:], timeout=5)\n",  # runs p, not open
                   "import multiprocessing\nmultiprocessing.get_start_method() == \"spawn\"\n"
                   "multiprocessing.get_start_method() != \"spawn\"\nmultiprocessing.get_start_method()\n"
                   "multiprocessing.get_start_method() in (\"spawn\",)\n",
                   # A lambda's `:=` stays in it. (A comprehension's may assign the name around it: NEW_SITES.)
                   "import subprocess\nsubprocess.run(\"git %s\" % p, shell=True, timeout=5)\nsubprocess.run(\"git {}\".format(p), timeout=5)\n",
                   "import subprocess\nsubprocess.run(\"%s open\" % tool, shell=True, timeout=5)\n",
                   "import subprocess\nd = [\"open\", p]\nsubprocess.run(d[1], timeout=5)\n",  # a list's item, not a dictionary's
                   "import subprocess\nsubprocess.run((c := [\"git\"]) if a else [\"hg\"], timeout=5)\n",
                   "import subprocess\ncommand = [\"git\"]\n[(lambda: (command := [\"open\"])) for _ in [0]]\n"
                   "subprocess.run(command, timeout=5)\n",
                   # A chained comparison compares each operand only with the next: `a == b in c` is `a == b and b in c`.
                   "import multiprocessing as mp\nmp.get_start_method() == \"spawn\" in (\"spawn\", \"fork\")\n",
                   "import os\nos.sep == sep in (\"/\", \"\\\\\")\n",
                   # A name an import made is never read as a command, whatever it is called.
                   "from webbrowser import open\nimport subprocess\nsubprocess.run([open, p], timeout=5)\n",
                   "import cmd\nimport subprocess\nsubprocess.run([cmd.x], timeout=5)\nsubprocess.run([cmd], timeout=5)\n"):
        assert sites_in(source) == Counter(), source


# The start rule (spec decision 2 of "LeafPeek's tests pass on Windows"): every program LeafPeek starts goes through the
# platform layer's `Child`, whose `wait` has no default, so nothing waits for a program without a limit.
RUNNERS = {"subprocess.run", "subprocess.call", "subprocess.check_call", "subprocess.check_output"}
# (file under leafpeek/, kind): how many lines. Empty since part 3 started the player's programs through processes().start;
# do not add to it.
STARTS_ALLOWED: dict[tuple[str, str], int] = {}


class _Starts(_Finder):
    def visit_Call(self, node: ast.Call) -> None:
        name = self._dotted(node.func)
        if name == "subprocess.Popen":
            self.found.add((node.lineno, name))
        elif name in RUNNERS and not any(keyword.arg == "timeout" for keyword in node.keywords):
            self.found.add((node.lineno, f"{name} without timeout="))
        super().visit_Call(node)


def starts_in(source: str) -> Counter:
    """How many lines of a file start a program with `subprocess.Popen`, or run one with no `timeout=`."""
    return Counter(kind for _, kind in _visit(_Starts(), source).found)


def starts(root=LEAFPEEK) -> Counter:
    found = Counter()
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        if relative.startswith("platform/"):
            continue
        for kind, count in starts_in(path.read_text(encoding="utf-8")).items():
            found[(relative, kind)] = count
    return found


def test_programs_are_started_only_through_the_platform_layer_and_waited_for_with_a_limit():
    assert starts() == Counter(STARTS_ALLOWED), "start programs with leafpeek.platform.processes().start, and give every run a timeout="


def test_every_form_of_a_start_is_found():
    assert starts_in("import subprocess\nsubprocess.Popen(['x'])\n") == Counter({"subprocess.Popen": 1})
    assert starts_in("from subprocess import Popen as P\nP(['x'])\n") == Counter({"subprocess.Popen": 1})
    assert starts_in("import subprocess\nsubprocess.run(['x'])\n") == Counter({"subprocess.run without timeout=": 1})
    assert starts_in("import subprocess as s\ns.check_output(['x'])\ns.call(['x'])\n") == \
        Counter({"subprocess.check_output without timeout=": 1, "subprocess.call without timeout=": 1})
    assert starts_in("import subprocess\nsubprocess.run(['x'], timeout=5)\n") == Counter()
    assert starts_in("import subprocess\nsubprocess.PIPE\n") == Counter()
    assert starts_in("import subprocess\nrun = subprocess.run\nrun(['x'])\n") == Counter({"subprocess.run without timeout=": 1})
    assert starts_in("import subprocess\nrun = subprocess.run\nrun(['x'], timeout=5)\n") == Counter()
    # Review round 1: an assignment in another function neither replaces an imported name nor forgets an assigned one.
    assert starts_in("from subprocess import run\nimport shlex\ndef parse(t):\n    run = shlex.split\n    return run(t)\n"
                     "def go():\n    run(['x'])\n") == Counter({"subprocess.run without timeout=": 2})
    assert starts_in("import subprocess\nrun = subprocess.run\ndef helper():\n    run = make_runner()\n    return run\n"
                     "def go():\n    run(['x'])\n") == Counter({"subprocess.run without timeout=": 1})
    assert starts_in("import subprocess\nrun = subprocess.run\ndef go():\n    def run(command):\n        return command\n"
                     "    run(['x'])\n") == Counter()  # a function's own `def run` hides the module's
    # Review round 2: a method named `run`, or a class attribute, does not hide the module's `run` from another method; a
    # class body's own import is known in its methods.
    assert starts_in("import subprocess\nrun = subprocess.run\nclass T:\n    def run(self):\n        pass\n"
                     "    def go(self):\n        run(['x'])\n") == Counter({"subprocess.run without timeout=": 1})
    assert starts_in("class T:\n    from subprocess import run\n    run = None\n    def go(self):\n        run(['x'])\n") \
        == Counter({"subprocess.run without timeout=": 1})


def test_starts_in_the_platform_layer_are_not_counted(tmp_path):
    (tmp_path / "host").mkdir()
    (tmp_path / "host" / "new.py").write_text("import subprocess\nsubprocess.Popen(['x'])\n", encoding="utf-8")
    (tmp_path / "platform").mkdir()
    (tmp_path / "platform" / "ok.py").write_text("import subprocess\nsubprocess.Popen(['x'])\n", encoding="utf-8")
    assert starts(tmp_path) == Counter({("host/new.py", "subprocess.Popen"): 1})


def test_files_in_the_platform_layer_are_not_counted(tmp_path):
    (tmp_path / "host").mkdir()
    (tmp_path / "host" / "new.py").write_text("import sys\nif sys.platform == 'win32':\n    import ctypes\n", encoding="utf-8")
    (tmp_path / "platform").mkdir()
    (tmp_path / "platform" / "ok.py").write_text("import ctypes\nimport sys\nsys.platform\n", encoding="utf-8")
    assert sites(tmp_path) == Counter({("host/new.py", "sys.platform"): 1, ("host/new.py", "ctypes"): 1})


# The tests rule (spec decision 3): no test may send a console control event to the console it runs in. On Windows signal 0 is
# CTRL_C_EVENT, so `os.kill(pid, 0)` sends Ctrl+C to every program on the console, pytest included. Tests legitimately differ
# by system, so tests/ is not scanned wholesale; only these three things are found, in the syntax tree (so not in a comment or
# a string): `os.kill` outside tests/system_help.py, the name CTRL_C_EVENT, and any call of a method named `send_signal`
# (tests stop a program with `Child.ask_to_stop`, or `kill`/`terminate`, which send no console event).
KILL_ALLOWED_IN = {"system_help.py"}


class _ConsoleEvents(_Finder):
    def __init__(self, allow_kill: bool) -> None:
        super().__init__()
        self.allow_kill = allow_kill

    def _check(self, node: ast.Name | ast.Attribute) -> None:
        if (node.id if isinstance(node, ast.Name) else node.attr) == "CTRL_C_EVENT":
            self.found.add((node.lineno, "CTRL_C_EVENT"))
        if not self.allow_kill and self._dotted(node) == "os.kill":
            self.found.add((node.lineno, "os.kill"))

    def visit_Name(self, node: ast.Name) -> None:
        self._check(node)
        super().visit_Name(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self._check(node)
        super().visit_Attribute(node)

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Attribute) and node.func.attr == "send_signal":
            self.found.add((node.lineno, "send_signal"))
        super().visit_Call(node)


def console_events_in(source: str, allow_kill: bool = False) -> Counter:
    return Counter(kind for _, kind in _visit(_ConsoleEvents(allow_kill), source).found)


def test_no_test_can_send_a_console_control_event():
    found = {}
    for path in sorted(TESTS.rglob("*.py")):
        relative = path.relative_to(TESTS).as_posix()
        if events := console_events_in(path.read_text(encoding="utf-8"), allow_kill=relative in KILL_ALLOWED_IN):
            found[relative] = dict(events)
    assert not found, f"use system_help.alive, Child.ask_to_stop, or kill/terminate instead: {found}"


def test_every_form_of_a_console_event_is_found_and_words_are_not():
    assert console_events_in("import os\nos.kill(1, 0)\n") == Counter({"os.kill": 1})
    assert console_events_in("from os import kill\nkill(1, 0)\n") == Counter({"os.kill": 1})
    assert console_events_in("import os as o\no.kill(1, 0)\n") == Counter({"os.kill": 1})
    assert console_events_in("import os\nos.kill(1, 0)\n", allow_kill=True) == Counter()
    assert console_events_in("import signal\nsignal.CTRL_C_EVENT\n") == Counter({"CTRL_C_EVENT": 1})
    assert console_events_in("from signal import CTRL_C_EVENT\nx = CTRL_C_EVENT\n") == Counter({"CTRL_C_EVENT": 1})
    assert console_events_in("program.send_signal(2)\n") == Counter({"send_signal": 1})
    assert console_events_in("# os.kill(1, 0), CTRL_C_EVENT and send_signal in a comment\nx = 'os.kill CTRL_C_EVENT send_signal'\n") \
        == Counter()
    assert console_events_in("import os\nos.killpg\nprogram.kill()\nprogram.terminate()\n") == Counter()
    assert console_events_in("import os\nk = os.kill\nk(1, 0)\n") == Counter({"os.kill": 2})
    # Review round 1: an assignment in another function does not replace an imported name.
    assert console_events_in("from os import kill\nimport signal\ndef f():\n    kill = signal.SIGTERM\n    return kill\n"
                             "def g():\n    kill(1, 0)\n") == Counter({"os.kill": 3})


# The encoding rule (spec decision 7): every text read or write in leafpeek/ and tests/ names its encoding, so that nothing
# depends on the system's default (cp1252 on a Windows PC) or on PYTHONUTF8 or PYTHONIOENCODING. Found, in the syntax tree:
# - a call of a method named `read_text` or `write_text` without `encoding=`;
# - a call of the built-in `open` whose mode (second positional argument, or `mode=`) is missing or a string without "b",
#   without `encoding=`;
# - a call of a method named `open` without `encoding=` whose first positional argument or `mode=` is a string made only of
#   the letters r, w, x, a, t and + (so `path.open("w")` is found, and `path.open("rb")`, `webbrowser.open("http://...")`,
#   `Image.open(path)` and `tarfile.open(name)` are not). A method `open` with no argument is not found: in this repository it is
#   always LeafPeek's own (a frame input's, a settings file's), never a file's (decision during the build, plan step 7);
# - a call with `text=True` or `universal_newlines=True` without `encoding=`;
# - in tests/ only, the string "PYTHONIOENCODING" anywhere.
# Not found: a mode held in a variable or built at run time; os.fdopen, io.TextIOWrapper and codecs.open;
# tempfile.TemporaryFile, NamedTemporaryFile and SpooledTemporaryFile in a text mode; gzip.open, bz2.open and lzma.open in "rt"
# or "wt". Those were looked for by hand once (plan step 7).
TEXT_MODE = re.compile(r"[rwxat+]+")
IO_SETTING = "PYTHON" + "IOENCODING"  # built from parts, so that this file does not hold the word it looks for


def _keyword(node: ast.Call, name: str) -> ast.expr | None:
    return next((k.value for k in node.keywords if k.arg == name), None)


def _text_constant(node: ast.expr | None) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _texts(node: ast.expr) -> list[str]:
    """The text one side of a comparison holds: a text constant, or the text constants in a tuple, list or set written out
    (`("\\\\",)`, `["\\r\\n"]`, `{"fork", "forkserver"}`)."""
    if (text := _text_constant(node)) is not None:
        return [text]
    if isinstance(node, ast.Tuple | ast.List | ast.Set):
        return [text for item in node.elts if (text := _text_constant(item)) is not None]
    return []


def encoding_sites_in(source: str, in_tests: bool = False) -> Counter:
    found = set()
    for node in ast.walk(ast.parse(source)):
        if in_tests and _text_constant(node) is not None and IO_SETTING in node.value:
            found.add((node.lineno, IO_SETTING))
        if not isinstance(node, ast.Call) or _keyword(node, "encoding") is not None:
            continue
        function = node.func
        if isinstance(function, ast.Attribute) and function.attr in ("read_text", "write_text"):
            found.add((node.lineno, function.attr))
        elif isinstance(function, ast.Name) and function.id == "open":
            mode = _keyword(node, "mode") or (node.args[1] if len(node.args) > 1 else None)
            if mode is None or (_text_constant(mode) is not None and "b" not in mode.value):
                found.add((node.lineno, "open"))
        elif isinstance(function, ast.Attribute) and function.attr == "open":
            mode = _keyword(node, "mode") or (node.args[0] if node.args else None)
            if _text_constant(mode) is not None and TEXT_MODE.fullmatch(mode.value):
                found.add((node.lineno, ".open"))
        for name in ("text", "universal_newlines"):
            value = _keyword(node, name)
            if isinstance(value, ast.Constant) and value.value is True:
                found.add((node.lineno, f"{name}=True"))
    return Counter(kind for _, kind in found)


def encoding_sites() -> dict:
    found = {}
    for root, in_tests in ((LEAFPEEK, False), (TESTS, True)):
        for path in sorted(root.rglob("*.py")):
            if sites := encoding_sites_in(path.read_text(encoding="utf-8"), in_tests):
                found[path.relative_to(root.parent).as_posix()] = dict(sites)
    return found


def test_every_text_read_and_write_names_its_encoding():
    assert encoding_sites() == {}, f"name encoding=\"utf-8\" (and no {IO_SETTING} in tests)"


def test_every_form_of_a_text_read_or_write_without_an_encoding_is_found():
    found = {
        "p.read_text()\n": "read_text",
        "p.write_text('x')\n": "write_text",
        "open('x')\n": "open",
        "open('x', 'w')\n": "open",
        "open('x', mode='a')\n": "open",
        "p.open('w')\n": ".open",
        "p.open(mode='r+')\n": ".open",
        "subprocess.run(['x'], text=True)\n": "text=True",
        "subprocess.run(['x'], universal_newlines=True)\n": "universal_newlines=True",
    }
    for source, kind in found.items():
        assert encoding_sites_in(source) == Counter({kind: 1}), source
    assert encoding_sites_in(f"env = {{'{IO_SETTING}': 'utf-8'}}\n", in_tests=True) == Counter({IO_SETTING: 1})


def test_what_names_its_encoding_or_is_binary_is_not_found():
    for source in ("p.read_text(encoding='utf-8')\n", "open(p, 'rb')\n", "open(p, mode='wb')\n", "open(p, 'w', encoding='utf-8')\n",
                   "p.open('wb')\n", "webbrowser.open('http://127.0.0.1')\n", "Image.open(path)\n", "tarfile.open(name)\n",
                   "subprocess.run(['x'], text=True, encoding='utf-8')\n", "open(p, mode)\n", "p.open(mode)\n",
                   "subprocess.run(['x'], text=False)\n", f"env = {{'{IO_SETTING}': 'utf-8'}}\n", "frames.open()\n"):
        assert encoding_sites_in(source) == Counter(), source


# The picture rule (spec decision 7, H; acceptance criterion 4): OpenCV's own file calls take the system's code page on Windows,
# so every picture file in leafpeek/ is read and written by leafpeek/frames/pictures.py.
PICTURE_CALLS = {"imread", "imwrite", "imreadmulti", "imwritemulti", "imcount"}


class _Pictures(_Finder):
    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module == "cv2" and any(alias.name in PICTURE_CALLS for alias in node.names):
            self.found.add((node.lineno, "picture"))
        super().visit_ImportFrom(node)

    def _check(self, node: ast.Name | ast.Attribute) -> None:
        name = self._dotted(node)
        if name and name.split(".")[0] == "cv2" and name.split(".")[-1] in PICTURE_CALLS:
            self.found.add((node.lineno, "picture"))

    def visit_Name(self, node: ast.Name) -> None:
        self._check(node)
        super().visit_Name(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self._check(node)
        super().visit_Attribute(node)


def picture_calls_in(source: str) -> list[int]:
    """The lines that read or write a picture file with OpenCV, however cv2 was imported (`import cv2 as cv`, `from cv2 import
    imwrite`) or named again (`w = cv2.imwrite`): names are resolved as `sites_in` resolves them."""
    return sorted({line for line, _ in _visit(_Pictures(), source).found})


PICTURES_MODULE = "leafpeek/frames/pictures.py"  # the one file that may, named by its whole path


def test_only_pictures_py_reads_or_writes_picture_files_with_opencv():
    found = {relative: lines for path in sorted(LEAFPEEK.rglob("*.py"))
             if (relative := path.relative_to(LEAFPEEK.parent).as_posix()) != PICTURES_MODULE
             and (lines := picture_calls_in(path.read_text(encoding="utf-8")))}
    assert found == {}, "use leafpeek.frames.pictures.read and write"


def test_the_picture_rule_finds_opencv_s_file_calls_however_imported_and_nothing_else():
    assert picture_calls_in("import cv2\ncv2.imread(p)\nx = cv2.imwrite\n") == [2, 3]
    assert picture_calls_in("import cv2 as cv\ncv.imwrite(p, x)\n") == [2]
    assert picture_calls_in("from cv2 import imwrite\nimwrite(p, x)\n") == [1, 2]
    assert picture_calls_in("from cv2 import imread as load\nload(p)\n") == [1, 2]
    assert picture_calls_in("import cv2\ncv2.imdecode(data, 1)\ncv2.imencode('.png', p)\npictures.read(p)\n") == []
    assert picture_calls_in("imread = None\nimread(p)\n") == []  # not OpenCV's
    assert picture_calls_in("import cv2\nw = cv2.imwrite\nw(p, x)\n") == [2, 3]
    # Review round 1: an assignment in another function does not replace an imported name.
    assert picture_calls_in("from cv2 import imwrite\nimport numpy as np\ndef f():\n    imwrite = np.save\n    return imwrite\n"
                            "def g(p, x):\n    imwrite(p, x)\n") == [1, 4, 5, 7]
