# Spec: check-rules and the boundary test find commands, ordinary-named packages, and two more "is this Windows?" forms

## Capability changes

- `leafpeek.capabilities/tools/check-rules` (changed): the scan also reports `keyboard`, `mouse`, `wmi` and `ahk` where they
  are imported, `ps` where it is run, and the command words (`tasklist`, `netstat`, `Get-Process`, ...) in any capitals,
  with PowerShell's short name `gps`. Its description's list of what slips past changes to match.
- No taxonomy change: `leafpeek.taxonomy/rules-check` already says the check looks for "forbidden system functions, packages
  and commands" (docs/taxonomy/rules-check/description.md).
- The boundary test (parts A and B below) is a test of LeafPeek's own code: no capability.

## Problem

### A. The boundary test does not look at the program a subprocess runs

- tests/test_os_boundary.py:392-408 (`_Finder.visit_Call`) looks at a call's function, its `getattr`/`hasattr` probes, its
  importers, its start method and its keywords. It never looks at the arguments of `subprocess.run` and the others. The start
  rule (`_Starts`, lines 616-623) asks only whether `Popen` is used and whether a run has `timeout=`. So
  `subprocess.run(["open", "-R", path], timeout=5)` outside leafpeek/platform/ passes every check today (checked:
  `sites_in` and `starts_in` both give an empty `Counter` for it).
- The request says leafpeek/desktop.py "did exactly this" before commit 96aee2e. Not quite: `git show 96aee2e^:leafpeek/desktop.py`
  lines 94-95 and 46-48 show the command built from a dictionary into a variable (`command = {"show": ["open", "-R", where],
  ...}[target.kind]`), passed to `_run(command, ...)`, and from there through a parameter to `subprocess.Popen(command, ...)`.
  No check that reads one function at a time can follow a list through a parameter of another function. **This check would
  not have caught that incident**: `_run` is not a function that runs a program, so even the dictionary assigned in the same
  function is not read there. (That file was caught anyway, by three existing kinds: commit 96aee2e removed its `ALLOWED`
  entries `os.startfile`, `probe of os` and `sys.platform`.) What this item finds is a command written at the call, or held
  in a name the call can see (Design A1).
- Measured on 2026-12-14 (tests/ and leafpeek/, every list or tuple whose first item's first word is one of the command words
  of Design A1): outside leafpeek/platform/ the only hits are `("Open logs", ...)` tuples in leafpeek/host/settings_window.py
  (menu items); tests/ holds many (`("open", "pointing", "closed")`, the pointer's states, tests/test_pointer_hand.py:178;
  `("open", 104, 148)`, tests/test_inventory.py:213; `["Start session"]`). `open` and `start` are ordinary words, so a list
  or string is a command only where it is given to a function that runs one.

### B. Two more ways of asking "is this Windows?"

- tests/test_os_boundary.py:367-371 (`visit_Compare`) reports a separator comparison only when another side is itself a text
  constant (`_text_constant`, line 772). `os.sep in ("\\",)` and `os.linesep in ["\r\n"]` give nothing today.
- `START_METHODS` (line 54) holds `set_start_method` and `get_context`; reading the method back
  (`multiprocessing.get_start_method() == "fork"`, `multiprocessing.get_context().get_start_method() == "fork"`) gives nothing.
- Neither form is in leafpeek/ today (the review's probe, 2026-12-14; `grep -rn "get_start_method\|os.sep\|linesep\|pathsep"
  leafpeek/` outside platform/ finds nothing).

### C. check-rules misses ordinary-named packages and other capitals

- leafpeek/tools/rules.py:111 builds one case-sensitive pattern of whole words from `FORBIDDEN_NAMES` (lines 23-107), each
  with an optional `A` or `W`; `find_names` (122-124) returns its matches in a line. Its docstring (lines 9-12) says
  `keyboard`, `mouse` and `ps` are left out and that `NETSTAT` and `get-process` are not found. docs/design.md:139-141,
  docs/plugins.md:24 and docs/capabilities/tools/check-rules/description.md say the same.
- Measured on 2026-12-14, over leafpeek/, examples/, tools/, tests/, the Mac virtual environment's site-packages and the
  Python 3.14 standard library (scripts in the implement round):
  - The command words of Design C2 matched in any capitals, where the capitals differ from the list's, plus `gps`, `gcim` and
    `gwmi`: three hits, all in Pygments: `get-process` in its Lisp lexer (lisp.py:1882, a list of Emacs Lisp names) and `gps`
    and `gwmi` in its PowerShell lexer (shell.py:687, PowerShell's own list of short names). And rules.py's own docstring,
    which the scan skips.
  - `keyboard`, `mouse`, `wmi` and `ahk` as imported modules (Design C1): no hit.
  - `ps` as Design C3 finds it: no hit. A looser first try (any `("ps"` or `["ps"`) found two picosecond units, numpy's
    `("ps"),` (tests/test_datetime.py:405) and Pygments' `('ps','psearch')` (_vim_builtins.py:692), which is why tuples and
    bare parentheses are left out.

## Goals

1. The boundary test reports, outside leafpeek/platform/, a system-specific command word that a call runs (Design A1), as
   the kind `"<word> command"`.
2. It reports a separator compared with a tuple, list or set holding a text constant, as the existing kind
   `"separator comparison"`.
3. It reports the start method read back and compared with text other than `"spawn"`, as the existing kind
   `"start method other than spawn"`.
4. `check-rules` reports `keyboard`, `mouse`, `wmi` and `ahk` as imported module names, `ps` as a command, and the command
   words in any capitals (with `gps`), each reported in the form found, in the existing report format.
5. Nothing legitimate is reported: leafpeek/ outside platform/ has no site, `ALLOWED` and `STARTS_ALLOWED` stay empty, and
   `leafpeek check-rules leafpeek/` exits 0. Every source the boundary test's visit found something in before is found the
   same way after, apart from the new kinds.
6. The documents that state what each check finds say so: rules.py's docstring, docs/design.md section 2 and section 14's
   "Boundary test" line, docs/plugins.md, the check-rules capability description, and the boundary test's own docstring.

## Non-goals

- A command passed through a parameter, held in a name assigned in another function, built by a function call
  (`shlex.split("open x")`, `list(...)`), or named by text built at run time. The 96aee2e form (a parameter) is one of these.
- Lists and strings that hold a command word but are not given to a function that runs a program (Problem A, measured).
- `os.exec*`, `os.spawn*` and `pty.spawn` (the last already reported: `pty` is a system module). A program started that way
  outside leafpeek/platform/ is already unusual; adding them is a follow-up if one appears.
- The start method held in a name (`method = mp.get_start_method()` then `method == "fork"`): a call's result is not
  followed by the name table.
- A `processes()` reached through a relative import (`from . import platform`), which the visit does not resolve; every
  use in leafpeek/ imports it absolutely.
- A `processes()` object held in a name (`p = platform.processes()` then `p.start([...])`): only `processes().start(...)`
  written as one expression is read. Every use in leafpeek/ today is written that way (desktop.py:61, host/plugins.py:246).
- check-rules: `ps` as the first item of a tuple, or as a one-word string given to a function that is not a run function;
  a module imported over a line break (`import os, \` / `keyboard`); a relative import (`from .keyboard import x`, a
  plugin's own module) or a name imported from another package (`from pynput import keyboard`, already reported as
  `pynput`). PowerShell's `gcim` and `gwmi` (short names for asking WMI anything): the process query they make names
  `Win32_Process`, which is now found in any capitals.
- Python module names in any capitals: Python's imports are case-sensitive, so `import Psutil` is not psutil.
- Scanning tests/ with check-rules, or installed packages.

## Design

### A1. Command words the boundary test reports

- **Words**: `open`, `explorer`, `xdg-open`, `osascript`, `cmd`, `powershell`, `start` (the request's), and `pwsh`
  (PowerShell 7's program), `rundll32`, `cscript`, `wscript`, `taskkill`, `launchctl` and `sw_vers` *(assumption: further
  programs of one system only; each is a whole program name, matched only where a program is run)*. Kept in a new set
  `COMMANDS` in tests/test_os_boundary.py.
- **A word of a command**: the text's first word (up to the first space; or, when the text starts with a quotation mark, up
  to the closing one: `"\"C:\\Windows\\System32\\cmd.exe\" /c dir"`), its last path part (`/usr/bin/open`, `C:\...\cmd.exe`
  both count), in lower case (Windows and the Mac's usual disk ignore capitals), with one `.exe` taken off the end.
- **What holds a command** (`_command_word(expression)`, returning a word of `COMMANDS` or None):
  - a text constant: its word;
  - an f-string whose first part is text with a space in it: the word before the space (`f"open {path}"`);
  - a list or tuple literal: its first item. Written as text, the whole item is the program's path (spaces and all:
    `["C:\\Program Files\\PowerShell\\7\\pwsh.exe", ...]`); a first item `*x` is read as `x`, anything else as above;
  - `a + b`: `a`, read the same way (`["open"] + rest`);
  - a dictionary literal: the first of its values that holds a command; a subscript of a dictionary literal written there
    (`{"show": ["open", "-R", p]}[kind]`), and no other subscript (`command[1:]` runs `p`, not `open`);
  - a plain name the same scope (or a scope around it) assigned one of the above to, read only when its value in the name
    table starts with `command:` (so `import cmd` or `from webbrowser import open` are never read as commands) (`command = ["open", p]`): the visit's name table
    (`_Finder.names`) records it with the value `"command:<word>"`, through `_stands_for`, so the scoping rules of the
    earlier item apply unchanged (a later assignment, a parameter, a loop variable, `with ... as`, `except ... as`, a `case`
    name and `:=` replace or forget it; a function's assignment stays in that function; a `:=` inside a comprehension is
  made in the scope around it, as in Python, review round 1). A name an import made is kept, as
    before. No module path starts with `command:`, so the value never turns into a site of another kind (`_kind` of it is
    None).
  - anything else (a call, `sys.executable`, an attribute, a parameter): nothing.
- **Which calls**: the first positional argument, or the keyword `args`, `command`, `cmd` or `program`
  (`create_subprocess_exec`'s), of: `subprocess.run`, `Popen`,
  `call`, `check_call`, `check_output`, `getoutput`, `getstatusoutput`; `os.system`, `os.popen`;
  `asyncio.create_subprocess_exec`, `asyncio.create_subprocess_shell` (all through the visit's imports and aliases, as every
  name in the test is); and a method named `start` called directly on the result of `leafpeek.platform.processes()`
  however imported (`platform.processes().start([...])` with `from leafpeek import platform`). `shell=True` makes no
  difference: a string's first word is the program either way. `create_subprocess_exec`'s first argument (or `program=`)
  is a program's whole path, not a command, so text there is read whole (`"C:\\Program Files\\...\\pwsh.exe"`) (review round 1).
- **Kind**: `"<word> command"` (`"open command"`, `"explorer command"` for `explorer.exe`), one per line as every kind is.
  Found by `_Finder.visit_Call`, so it is part of `sites_in`, and `ALLOWED` stays empty.

### B. The two comparisons

- `visit_Compare` looks at each pair of neighbouring operands by itself: a chained comparison `a == b in c` is
  `a == b and b in c` (review round 1).
- `visit_Compare`: a side counts as text if it is a text constant (as today) or a tuple, list or set literal with at least
  one text-constant item. `os.sep in parts` (a name) and `c == os.sep` stay unreported.
- `visit_Compare` also reports `"start method other than spawn"` when one side is the start method read back and another side
  is text, or a tuple/list/set holding text, with at least one text other than `"spawn"` (so `in ("spawn",)` is not a site). The start method read back: a call of
  `multiprocessing.get_start_method` (any import form), or a call of any method named `get_start_method`
  (`multiprocessing.get_context().get_start_method()`, `ctx.get_start_method()`) *(assumption: no other library LeafPeek
  uses has a method of that name; it was checked over site-packages in the implement round)*. `== "spawn"` and
  `!= "spawn"` are not sites: both ask the same thing, and choosing spawn is what `set_start_method` already allows.

### C. check-rules (leafpeek/tools/rules.py)

The scan stays line by line over the text of each `.py` file (strings and comments included, as today); `find_names(line)`
returns every word it finds in the order it appears in the line, and `scan`, the report and the exit codes are unchanged.

1. **Packages with ordinary names**: `IMPORTED_PACKAGES = ("keyboard", "mouse", "wmi", "ahk")`, reported when one is the top
   module of an import statement: `import keyboard`, `import os, keyboard as kb`, `import keyboard.mouse`,
   `from mouse import click`, `from wmi.x import y`, at the start of a line or after `;` or `:` (`try: import wmi`); and the
   constant first argument of `__import__` or `import_module` (spaces before `(` and a string prefix such as `r` allowed;
   not `f`) (`importlib.import_module("ahk")`, `import_module(name="wmi")`).
   Case-sensitive, as Python is.
2. **Command words in any capitals**: a tuple `COMMAND_WORDS`, the commands already on the list (`tasklist`, `Get-Process`,
   `pgrep`, `wmic`, `Win32_Process`, `netstat`, `lsof`, `nettop`, `Get-NetTCPConnection`, `tshark`, `tcpdump`, `dumpcap`) and
   the new `gps`, all kept in `FORBIDDEN_NAMES` as well (so the existing test that every name is found with `A` and `W` still
   covers them). These are matched without regard to capitals, as whole words; every other name stays case-sensitive.
   `Win32_Process` is in the set because WMI's queries ignore capitals (`select * from win32_process`).
3. **`ps`** (`COMMAND_ONLY = ("ps",)`), case-sensitive, optionally as `/bin/ps` or `/usr/bin/ps`, only:
   - as the whole first item of a list (`["ps", "-A"]`, `["/bin/ps"]`),
   - as the whole one-word string first argument of `run`, `Popen`, `call`, `check_call`, `check_output`, `getoutput`,
     `getstatusoutput`, `system`, `popen`, `create_subprocess_exec`, `create_subprocess_shell` or `start`
     (`subprocess.run("ps")`), or of the keyword `args`, `command`, `cmd` or `program` given first, with spaces before
     `(` allowed (review round 1),
   - or at the start of a string followed by a space and more (`"ps -A"`, `"ps aux | grep x"`).
4. The docstring, design.md, plugins.md and the capability description list what is still left out (the non-goals above):
   tuples and one-word strings for `ps`, imports split over lines, Python names in other capitals, and anything not on the
   list or built at run time.

## Acceptance criteria

1. `NEW_SITES` holds one entry, with its exact `Counter`, for each of: the seven request words given to `subprocess.run`
   with `timeout=` (`open`, `explorer`, `xdg-open`, `osascript`, `cmd`, `powershell`, `start`) and each `.exe` form
   (`explorer.exe`, `cmd.exe`, `powershell.exe`); `Popen`, `call`, `check_call`, `check_output`; `args=`; a string with
   `shell=True`; `os.system`; a quoted path to `cmd.exe` in capitals; `/usr/bin/open`; an f-string; `["open"] + rest`;
   `[*base, p]` where `base = ["open"]`; a dictionary subscript at the call; a name assigned a list in the same function;
   `platform.processes().start([...])` with `from leafpeek import platform`; `os.sep in ("\\",)`; `os.linesep in ["\r\n"]`;
   `os.sep in {"\\", "/"}`; `multiprocessing.get_start_method() == "fork"`;
   `multiprocessing.get_context().get_start_method() == "fork"`; `from multiprocessing import get_start_method` then
   `get_start_method() in ("fork", "forkserver")`.
2. `sites_in` gives an empty `Counter` for each of: `subprocess.run([sys.executable, "-m", "x"], timeout=5)`;
   `subprocess.run([program, "x"], timeout=5)` (a variable first); `subprocess.run(command, timeout=5)` where `command` is a
   parameter; `command = ["open", p]` in one function and `subprocess.run(command, timeout=5)` in another that receives
   `command` as a parameter; `command = ["open"]` then `command = make()` then `subprocess.run(command, timeout=5)`;
   `states = ("open", "pointing", "closed")` (not run); `print("open the file")`; `thread.start()`;
   `other.start(["open"])` where `other` is not `processes()`; `os.sep in parts`; `c == os.sep`;
   `multiprocessing.get_start_method() == "spawn"`; `... != "spawn"`; `multiprocessing.get_start_method()` not compared.
3. Every source in `NEW_SITES` and every assertion in `test_what_is_not_system_specific_is_not_a_site` and the other tests of
   tests/test_os_boundary.py passes unchanged; a comparison script run over every `.py` file in leafpeek/ (platform included)
   and tests/, and every source in both copies' `NEW_SITES`, gives, for `sites_in`, `starts_in`, `console_events_in` and
   `picture_calls_in`, nothing lost against origin/main's copy of the test, and as additions only `"<word> command"` kinds
   and new lines of the two widened kinds (`separator comparison`, `start method other than spawn`), each listed in the
   implement round with its file or source.
4. `rules.find_names` returns: `["keyboard"]` for `import keyboard`, `import os, keyboard as kb`, `try: import keyboard`,
   `x = 1; import keyboard`; `["mouse"]` for `from mouse import click`; `["wmi"]` for `import wmi` and
   `importlib.import_module("wmi")`; `["ahk"]` for `__import__("ahk")` and `from ahk import AHK`; `["ps"]` for
   `subprocess.run(["ps", "-A"], timeout=5)`, `["/bin/ps"]`, `subprocess.run("ps")` and `os.system("ps aux")`; and the form
   found for `NETSTAT -an`, `["Tasklist"]`, `"get-process"`, `"get-nettcpconnection"`, `"gps"`, `"GPS"`,
   `select * from win32_process`.
5. `rules.find_names` returns `[]` for: `keyboard = Keyboard()`, `self.mouse.x`, `from pynput import mouse` beyond
   `["pynput"]` (it returns exactly `["pynput"]`), `from .keyboard import layout`, `unit = "ps"`, `("ps", "ns")`,
   `x.endswith("ps")`, `"apps -A"`, `import Psutil`, `"gpsd"`, `PSUTIL`.
6. `leafpeek check-rules leafpeek/` exits 0 (run with `PYTHONPATH` set to the worktree), every existing test in
   tests/test_rules.py passes unchanged, and the implement round reports the count of `scan` results over leafpeek/,
   examples/, tools/, tests/, the virtual environment's site-packages and the standard library with origin/main's rules.py and
   with the new one, listing every added result. Pass: no result lost; no result added in leafpeek/, examples/ or tools/;
   in tests/ only lines of tests/test_rules.py (the test's own example lines); elsewhere only Pygments' lists of names
   (expected two: `get-process` in lisp.py and `gps` in shell.py).
7. The full suite passes on the Mac; `tcw validate` reports no errors; the documents of goal 6 say what each check finds and
   what it leaves out, in the same words.

## Risks

- **`gps` in any capitals** reports a plugin that writes "GPS" as a word, in a comment or string. Measured: only Pygments'
  PowerShell lexer has it. Accepted: the report names the word, and MapleStory has no GPS; the alternative leaves
  PowerShell's common short name for Get-Process unfound.
- **Import lines in strings or docstrings** (`"""` then a line `import keyboard`) are reported, as every word in a string is
  today. Accepted, as for every other name.
- **The name table now holds `command:<word>` values.** Every check that reads names (`_kind`, `_dotted`, the start, console,
  picture and encoding checks) must give the same result as before for any source without a command; criterion 3's comparison
  is the guard. A name assigned a command, then used as a module (`command.killpg`), resolves to `command:open.killpg`, which
  `_kind` does not know: the same result as before, when the name was forgotten.
- **`ps` in a list of units** (`["ps", "ns", "us"]`) is reported; only tuples are left out. And a plugin's own top-level
  module named `mouse` or `keyboard`, imported absolutely, is reported. Both accepted: none was measured, and the report
  names the word.
- **More words could be in `COMMANDS`**, and each one is a word a future LeafPeek list could hold. They are read only where
  a program is run, so a word there is a program name.

## Spec review (adversarial spec reviewer, one round, 2026-12-14): READY WITH FIXES

Accepted and fixed: criterion 3 contradicted goals 2-3 (now allows new lines of the two widened kinds); criterion 6 had no
pass rule (now has one); the 96aee2e incident is stated plainly as one this check would not have caught; a list's first item
is read whole (a path with spaces); `program=` added; the subscript rule is limited to a dictionary written at the call
(`command[1:]`); a name is read only through its `command:` value; `in ("spawn",)`, `ch in (os.sep, "/")`, `units["ps"]`
and an indented import are pinned by tests; the start method held in a name and a relative `processes()` import are
non-goals; `["ps", "ns"]` and a plugin's own `mouse` module are risks. The `A`/`W` ending is kept for the command words
(it also matches lower-case `a` and `w`, which does no harm), and words found are ordered by position, never merged by word.
Not changed: the reviewer's point 3 on criterion 2's "a variable first" is answered by the test source itself (an unbound
name); its point on criterion 4's `NETSTAT -an` the same (the test line is quoted text).
