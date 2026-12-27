"""The rules scan (design section 2).

Looks through Python source for the names of system functions LeafPeek must never use: functions that read or
write another process's memory or attach to it, that ask about another process or its network connections, that
send keystrokes, mouse input or messages to another program, or that watch its input. It also names packages made to do
these things (pymem, pyautogui, scapy and others) and the system commands that list processes or network connections or
capture network traffic (tasklist, netstat, lsof, tcpdump and others), wherever they appear, strings included.

Some of these have names ordinary code uses, so they are found only where they can mean nothing else: the packages
keyboard, mouse, wmi and ahk only as the module an import line imports (`import keyboard`, `from mouse import click`) or
`__import__` and `import_module` are given as text; the command `ps` only as the whole first item of a list (`["ps", "-A"]`),
as the text given alone to a function that runs a program (`subprocess.run("ps")`), or at the start of a command written as
text (`"ps aux"`). Windows and PowerShell commands ignore capitals, so the command words (COMMAND_WORDS, with PowerShell's
short name `gps`) are found in any capitals (`NETSTAT`, `get-process`); every other name is matched with its capitals as
written, as Python's names are.

Rust source is looked through for the same names, except those of Python's packages with ordinary names, and for what
`leafpeek.tools.rust_rules` adds: names of its own, use of the network, and packages that are not on the folder's list.

It is an early warning, not proof. It reads only the `.py` and Rust files in the folder it is given, not packages installed outside
that folder. A package or command not on the list, or a name built while the program runs, slips past it, and so do `ps` as
the first item of a tuple and an import split over two lines.

Windows functions that take text come in two forms whose names end in `A` or `W` (`PostMessageW`), and a program
calling them through ctypes must name one of them, so each name also matches with one `A` or `W` after it, and a
match reports the form found.

This file holds the list itself, so the scan skips one file and nothing else: `tools/rules.py` inside the `leafpeek` package
that holds the scanned folder, found from the folder itself (`_list_file`) rather than from where the running program is
installed, so a copy of LeafPeek in another folder, such as a Git worktree, is judged as the main tree is.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

from leafpeek.tools import rust_rules

FORBIDDEN_NAMES: tuple[str, ...] = (
    # reading or writing another process's memory, or attaching to it
    "task_for_pid",
    "mach_vm_read",
    "mach_vm_write",
    "vm_read",
    "vm_write",
    "ReadProcessMemory",
    "WriteProcessMemory",
    "OpenProcess",
    "ptrace",
    "NtOpenProcess",
    "ZwOpenProcess",
    "VirtualQueryEx",
    "VirtualAllocEx",
    "VirtualProtectEx",
    "CreateRemoteThread",
    "NtReadVirtualMemory",
    "ZwReadVirtualMemory",
    "NtWriteVirtualMemory",
    "Toolhelp32ReadProcessMemory",
    "DebugActiveProcess",
    "pymem",  # packages made to read and write another program's memory
    "ReadWriteMemory",
    "frida",  # attaches to another program and runs code inside it
    # asking the operating system about another process (only its windows may be asked about)
    "QueryFullProcessImageName",
    "GetProcessImageFileName",
    "K32GetProcessImageFileName",
    "EnumProcesses",
    "K32EnumProcesses",
    "EnumProcessModules",
    "EnumProcessModulesEx",
    "K32EnumProcessModules",
    "GetModuleFileNameEx",
    "K32GetModuleFileNameEx",
    "CreateToolhelp32Snapshot",
    "Process32First",
    "Process32Next",
    "NtQueryInformationProcess",
    "NtQuerySystemInformation",
    "GetWindowThreadProcessId",
    "ProcessDiagnosticInfo",
    "AppDiagnosticInfo",  # the Windows Runtime's Windows.System: every app's processes and their state
    "AppDiagnosticInfoWatcher",
    "request_info_for_app_async",  # its Python names (pywinrt)
    "request_info_for_package_async",
    "psutil",  # the module itself: every use through it (psutil.Process, psutil.pids) names it
    "process_iter",  # psutil's functions, imported on their own; its generic names (Process, pids) are left out
    "memory_maps",
    "tasklist",  # commands that list processes, run through subprocess or PowerShell
    "Get-Process",
    "gps",  # PowerShell's short name for Get-Process
    "pgrep",
    "wmic",
    "Win32_Process",  # the WMI class the wmi package and Get-CimInstance ask for to list processes
    # asking about another process's network connections, or reading network traffic
    "GetExtendedTcpTable",
    "GetExtendedUdpTable",
    "GetTcpTable",
    "GetTcpTable2",
    "GetTcp6Table",
    "GetTcp6Table2",
    "GetUdpTable",
    "GetUdp6Table",
    "net_connections",  # psutil's, for the whole computer or one process
    "netstat",  # commands that list network connections, with the program each belongs to
    "lsof",
    "nettop",  # the Mac's network use per program
    "Get-NetTCPConnection",
    "tshark",  # commands that capture network traffic
    "tcpdump",
    "dumpcap",
    "scapy",  # packages that capture or divert network traffic
    "pyshark",
    "pydivert",
    # sending input or messages to other programs
    "CGEventPost",
    "CGEventPostToPid",
    "CGEventPostToPSN",
    "CGEventCreateKeyboardEvent",
    "CGEventCreateMouseEvent",
    "CGEventCreateScrollWheelEvent",
    "SendInput",
    "keybd_event",
    "mouse_event",
    "PostMessage",
    "SendMessage",
    "PostThreadMessage",
    "SendMessageTimeout",
    "SendNotifyMessage",
    "SendMessageCallback",
    "AttachThreadInput",
    "PrintWindow",  # it asks the window to draw itself into another picture: a message to the game
    "GetWindowText",  # for another program's window it may send WM_GETTEXT; InternalGetWindowText reads the title instead
    "GetWindowTextLength",  # the same, WM_GETTEXTLENGTH
    "InputInjector",
    "inject_keyboard_input",
    "inject_mouse_input",
    "SetCursorPos",
    "BlockInput",
    "pyautogui",  # packages made to send input: through SendInput or CGEventPost (pynput's listener also watches all
    "pynput",  # input through SetWindowsHookEx)
    "pydirectinput",
    "pywinauto",
    # watching input meant for the game (listening for the user's own hotkeys uses RegisterHotKey, which is allowed)
    "SetWindowsHookEx",
)

# The commands among FORBIDDEN_NAMES: Windows and PowerShell ignore capitals, and so does WMI's query for Win32_Process, so these
# are found in any capitals.
COMMAND_WORDS: tuple[str, ...] = ("tasklist", "Get-Process", "gps", "pgrep", "wmic", "Win32_Process", "netstat", "lsof", "nettop",
                                  "Get-NetTCPConnection", "tshark", "tcpdump", "dumpcap")
# Packages whose names ordinary code uses as words: found only as the module an import imports. keyboard and mouse are
# boppreh's packages that send and watch input; wmi asks Windows Management Instrumentation about processes; ahk runs AutoHotkey.
IMPORTED_PACKAGES: tuple[str, ...] = ("keyboard", "mouse", "wmi", "ahk")
# Commands whose names ordinary text uses: found only where they are run (`_COMMAND_ONLY`).
COMMAND_ONLY: tuple[str, ...] = ("ps",)


def _words(names) -> str:
    """The pattern of one of `names` as a whole word, longest first, so that of two names where one begins the other the
    longer is tried first, with one `A` or `W` allowed after it."""
    longest_first = sorted(names, key=len, reverse=True)
    return r"(?<![A-Za-z0-9_])((?:" + "|".join(map(re.escape, longest_first)) + r")[AW]?)(?![A-Za-z0-9_])"


_PATTERN = re.compile(_words(name for name in FORBIDDEN_NAMES if name not in COMMAND_WORDS))
_COMMANDS = re.compile(_words(COMMAND_WORDS), re.IGNORECASE)
_MODULE = r"[A-Za-z_][\w.]*"
# An import statement at the start of a line or after `;` or `:` (`try: import x`): the modules it names.
_IMPORT = re.compile(r"(?:^|[;:])\s*(?:import\s+(?P<modules>" + _MODULE + r"(?:\s+as\s+\w+)?(?:\s*,\s*" + _MODULE
                     + r"(?:\s+as\s+\w+)?)*)|from\s+(?P<module>" + _MODULE + r")\s+import\b)")
# A string's prefix that leaves its text as written (`r"ps"`, `b"ps"`); not `f`, whose text is built while the program runs.
_PREFIX = r"(?:[rR][bB]?|[bB][rR]?|[uU])?"
# `__import__("x")` and `import_module("x")` (or `name="x"`), with spaces before `(` allowed.
_IMPORTER = re.compile(r"(?<!\w)(?:__import__|import_module)\s*\(\s*(?:name\s*=\s*)?" + _PREFIX
                       + r"(?P<q>[\"'])(?P<module>" + _MODULE + r")(?P=q)")
# The functions that run the program their first argument names (the boundary test's RUN_FUNCTIONS, and processes().start),
# and the keywords that name it there (its COMMAND_KEYWORDS).
_RUNS = (r"(?:run|Popen|call|check_call|check_output|getoutput|getstatusoutput|system|popen|create_subprocess_exec"
         r"|create_subprocess_shell|start)")
_RUN_KEYWORDS = r"(?:(?:args|command|cmd|program)\s*=\s*)?"
_PATH = r"(?:(?:/usr)?/bin/)?"
_COMMAND_ONLY = re.compile("|".join((
    # the whole first item of a list (not `d["ps"]`)
    r"(?<![\w\])])\[\s*" + _PREFIX + r"(?P<q1>[\"'])" + _PATH + r"(?P<w1>{0})(?P=q1)\s*[,\]]",
    r"(?<!\w)" + _RUNS + r"\s*\(\s*" + _RUN_KEYWORDS + _PREFIX + r"(?P<q2>[\"'])" + _PATH
    + r"(?P<w2>{0})(?P=q2)",  # the text given alone to a run function
    r"(?P<q3>[\"'])" + _PATH + r"(?P<w3>{0})\s+[^\s\"']",  # the start of a command written as text
)).format("|".join(map(re.escape, COMMAND_ONLY))))


@dataclass(frozen=True)
class Match:
    path: Path
    line: int
    name: str
    wrong: str = rust_rules.RULES


def find_names(text: str) -> list[str]:
    """The forbidden names in one line of text, in the order they appear in it, each in the form found (with its `A` or `W`,
    if any, and its capitals): names as whole words, the command words in any capitals, the packages with ordinary names
    where an import names them, and `ps` where it is run."""
    return _found(text, python=True)


def _found(text: str, python: bool) -> list[str]:
    """`find_names`; in Rust (`python` false) without the packages with ordinary names, which are Python's."""
    found = [(match.start(1), match.group(1)) for pattern in (_PATTERN, _COMMANDS) for match in pattern.finditer(text)]
    for match in _IMPORT.finditer(text) if python else ():
        modules = match.group("modules").split(",") if match.group("modules") else [match.group("module")]
        offset = match.start("modules") if match.group("modules") else match.start("module")
        found.extend((offset, top) for module in modules if (top := module.split()[0].split(".")[0]) in IMPORTED_PACKAGES)
    found.extend((match.start("module"), top) for match in (_IMPORTER.finditer(text) if python else ())
                 if (top := match.group("module").split(".")[0]) in IMPORTED_PACKAGES)
    for match in _COMMAND_ONLY.finditer(text):
        word = next(group for group in ("w1", "w2", "w3") if match.group(group) is not None)
        found.append((match.start(word), match.group(word)))
    return [name for _, name in sorted(found, key=lambda item: item[0])]


def _list_file(folder: Path) -> Path | None:
    """The one file a scan of `folder` skips: `tools/rules.py` of the outermost folder, among `folder` and its parents, named
    `leafpeek` and holding an `__init__.py`; None when there is no such folder. Only parents are looked at, so a folder below
    the scanned one cannot claim to be LeafPeek, and the outermost wins, so a fake package inside LeafPeek's own cannot."""
    package = None
    for candidate in (folder.resolve(), *folder.resolve().parents):
        if candidate.name == "leafpeek" and (candidate / "__init__.py").is_file():
            package = candidate
    return package / "tools" / "rules.py" if package is not None else None


def scan(folder: Path) -> list[Match]:
    """Everything forbidden in the Python and Rust files under `folder`, in file and line order, Python's first."""
    matches = []
    skipped = _list_file(Path(folder))
    for path in sorted(Path(folder).rglob("*.py")):
        if path.resolve() == skipped:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            matches.extend(Match(path, number, name) for name in find_names(line))
    for path in rust_rules.files(Path(folder)):
        found = [Match(path, *finding) for finding in rust_rules.findings(path)]
        if path.suffix == ".rs":
            lines = rust_rules.code(path.read_text(encoding="utf-8", errors="replace")).splitlines()
            found += [Match(path, number, name) for number, line in enumerate(lines, start=1) for name in _found(line, python=False)]
        matches.extend(sorted(found, key=lambda match: match.line))
    return matches


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("folder", type=Path, help="the folder to scan")


def _run(args: argparse.Namespace) -> int:
    matches = scan(args.folder)
    for match in matches:
        print(f"{match.path}:{match.line}: names {match.name}, {match.wrong}")
    if matches:
        print(f"{len(matches)} forbidden thing(s) found; see docs/design.md section 2.")
        return 1
    print("No forbidden names found.")
    return 0


COMMAND = ("check-rules", "scan Python and Rust files for the system functions, packages and commands LeafPeek's rules forbid",
           _add_arguments, _run)
