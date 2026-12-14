"""The rules scan (design section 2).

Looks through Python source for the names of system functions LeafPeek must never use: functions that read or
write another process's memory or attach to it, that ask about another process or its network connections, that
send keystrokes, mouse input or messages to another program, or that watch its input. It also names packages made to do
these things (pymem, pyautogui, scapy and others) and the system commands that list processes or network connections or
capture network traffic (tasklist, netstat, lsof, tcpdump and others), wherever they appear, strings included.

It is an early warning, not proof. It reads only the `.py` files in the folder it is given, not packages installed outside
that folder. A package or command not on the list, or a name built while the program runs, slips past it. Packages and
commands with ordinary names (keyboard, mouse, ps) are left off, since a whole word matched anywhere in a line would report
harmless code. Names are matched with their capitals as written, so `NETSTAT` and `get-process` are not found.

Windows functions that take text come in two forms whose names end in `A` or `W` (`PostMessageW`), and a program
calling them through ctypes must name one of them, so each name also matches with one `A` or `W` after it, and a
match reports the form found.

This file holds the list itself, so the scan skips this one file and nothing else.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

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

# Longest names first, so that of two names where one begins the other the longer is tried first.
_NAMES = sorted(FORBIDDEN_NAMES, key=len, reverse=True)
_PATTERN = re.compile(r"(?<![A-Za-z0-9_])((?:" + "|".join(map(re.escape, _NAMES)) + r")[AW]?)(?![A-Za-z0-9_])")
_THIS_FILE = Path(__file__).resolve()


@dataclass(frozen=True)
class Match:
    path: Path
    line: int
    name: str


def find_names(text: str) -> list[str]:
    """The forbidden names in one line of text, as whole words, each in the form found (with its `A` or `W`, if any)."""
    return _PATTERN.findall(text)


def scan(folder: Path) -> list[Match]:
    """Every forbidden name in every Python file under `folder`, in file and line order."""
    matches = []
    for path in sorted(Path(folder).rglob("*.py")):
        if path.resolve() == _THIS_FILE:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            matches.extend(Match(path, number, name) for name in find_names(line))
    return matches


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("folder", type=Path, help="the folder to scan")


def _run(args: argparse.Namespace) -> int:
    matches = scan(args.folder)
    for match in matches:
        print(f"{match.path}:{match.line}: names {match.name}, which LeafPeek's rules forbid")
    if matches:
        print(f"{len(matches)} forbidden name(s) found; see docs/design.md section 2.")
        return 1
    print("No forbidden names found.")
    return 0


COMMAND = ("check-rules", "scan Python files for the system functions, packages and commands LeafPeek's rules forbid",
           _add_arguments, _run)
