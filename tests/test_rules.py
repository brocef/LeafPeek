"""The rules scan (design section 2): LeafPeek's own code must name no forbidden system function."""

from __future__ import annotations

from pathlib import Path

import pytest

from leafpeek import cli
from leafpeek.tools import rules

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "rules"


def test_leafpeek_names_no_forbidden_function():
    assert rules.scan(ROOT / "leafpeek") == []


def test_a_forbidden_name_is_found_with_its_file_and_line():
    matches = rules.scan(FIXTURES)
    assert [(m.path.name, m.line, m.name) for m in matches] == [("forbidden_example.py", 1, "CGEventPost")]


def test_names_match_as_whole_words_only():
    assert rules.find_names("my_CGEventPostLater = 1") == []
    assert rules.find_names("Quartz.CGEventPost(x)") == ["CGEventPost"]


def test_windows_names_are_found_in_their_a_and_w_forms_and_reported_as_found():
    assert rules.find_names("user32.PostMessageW(hwnd, 0, 0, 0)") == ["PostMessageW"]
    assert rules.find_names("SendMessageA(x)") == ["SendMessageA"]
    assert rules.find_names("SetWindowsHookExW(13, proc, None, 0)") == ["SetWindowsHookExW"]
    assert rules.find_names("SendMessageTimeoutW(h)") == ["SendMessageTimeoutW"]
    assert rules.find_names("PostMessageWx = 1") == []
    assert rules.find_names("my_CGEventPostLater = 1") == []


def test_the_windows_names_of_the_spec_are_forbidden():
    added = """NtOpenProcess ZwOpenProcess VirtualQueryEx VirtualAllocEx VirtualProtectEx CreateRemoteThread NtReadVirtualMemory
    ZwReadVirtualMemory NtWriteVirtualMemory Toolhelp32ReadProcessMemory DebugActiveProcess QueryFullProcessImageName
    GetProcessImageFileName K32GetProcessImageFileName EnumProcesses K32EnumProcesses EnumProcessModules EnumProcessModulesEx
    K32EnumProcessModules GetModuleFileNameEx K32GetModuleFileNameEx CreateToolhelp32Snapshot Process32First Process32Next
    NtQueryInformationProcess NtQuerySystemInformation GetWindowThreadProcessId ProcessDiagnosticInfo GetExtendedTcpTable
    GetExtendedUdpTable GetTcpTable GetTcpTable2 GetTcp6Table GetTcp6Table2 GetUdpTable GetUdp6Table PostThreadMessage
    SendMessageTimeout SendNotifyMessage SendMessageCallback AttachThreadInput PrintWindow InputInjector inject_keyboard_input
    inject_mouse_input SetCursorPos BlockInput SetWindowsHookEx""".split()
    for name in added:
        assert name in rules.FORBIDDEN_NAMES
        assert rules.find_names(f"x.{name}(1)") == [name]


@pytest.mark.parametrize("line, found", [
    ("import psutil", ["psutil"]),
    ("for p in psutil.process_iter():", ["psutil", "process_iter"]),
    ("p.net_connections()", ["net_connections"]),
    ("p.memory_maps()", ["memory_maps"]),
    ("AppDiagnosticInfo.request_info_async()", ["AppDiagnosticInfo"]),
    ("w = AppDiagnosticInfoWatcher", ["AppDiagnosticInfoWatcher"]),
    ("x.request_info_for_app_async('id')", ["request_info_for_app_async"]),
    ("x.request_info_for_package_async('id')", ["request_info_for_package_async"]),
    ("n = user32.GetWindowTextLengthW(h)", ["GetWindowTextLengthW"]),
])
def test_psutil_the_app_diagnostics_and_the_window_text_length_are_found(line, found):
    assert rules.find_names(line) == found


@pytest.mark.parametrize("line", ["multiprocessing.Process(target=f)", "# the connections are closed", "self.process_iterator",
                                  "user32.SetForegroundWindow(h)", "self.text.SetFocus()"])
def test_ordinary_words_and_the_focus_functions_are_not_found(line):
    assert rules.find_names(line) == []


def test_every_forbidden_name_is_found_plain_and_in_its_a_and_w_forms():
    for name in rules.FORBIDDEN_NAMES:
        for form in (name, name + "A", name + "W"):
            assert rules.find_names(f"call({form}, 1)") == [form], form


def test_command_exit_codes(capsys):
    assert cli.main(["check-rules", str(ROOT / "leafpeek")]) == 0
    assert cli.main(["check-rules", str(FIXTURES)]) == 1
    assert "forbidden_example.py:1" in capsys.readouterr().out


# Packages made to break the rules, and system commands that list processes or connections or capture traffic
# (leafpeek.work/2026-12-13-check-rules-names-whole-packages-and-shell-commands-that-break-the-rules).
PACKAGES_AND_COMMANDS = [
    ("import pymem", ["pymem"]),
    ("from ReadWriteMemory import ReadWriteMemory", ["ReadWriteMemory", "ReadWriteMemory"]),
    ('session = frida.attach("x")', ["frida"]),
    ("import pyautogui", ["pyautogui"]),
    ("from pynput.keyboard import Controller", ["pynput"]),
    ("import pydirectinput", ["pydirectinput"]),
    ("from pywinauto import Application", ["pywinauto"]),
    ("from scapy.all import sniff", ["scapy"]),
    ("import pyshark", ["pyshark"]),
    ("import pydivert", ["pydivert"]),
    ('subprocess.run(["netstat", "-an"], timeout=5)', ["netstat"]),
    ('["lsof", "-i"]', ["lsof"]),
    ('["nettop", "-P", "-L", "1"]', ["nettop"]),
    ('["tasklist", "/FO", "CSV"]', ["tasklist"]),
    ('"powershell -Command Get-NetTCPConnection"', ["Get-NetTCPConnection"]),
    ('"Get-Process -Name x"', ["Get-Process"]),
    ('["pgrep", "x"]', ["pgrep"]),
    ('["wmic", "process", "list"]', ["wmic"]),
    ('wmi.WMI().Win32_Process(name="x")', ["Win32_Process"]),
    ('["tshark", "-i", "en0"]', ["tshark"]),
    ('"tcpdump -i any port 8484"', ["tcpdump"]),
    ('["dumpcap", "-w", "x.pcap"]', ["dumpcap"]),
]


@pytest.mark.parametrize("line, found", PACKAGES_AND_COMMANDS)
def test_packages_and_commands_that_break_the_rules_are_found(line, found):
    assert rules.find_names(line) == found


def test_every_package_and_command_is_on_the_list():
    words = {word for _, found in PACKAGES_AND_COMMANDS for word in found}
    assert len(words) == 22
    assert words <= set(rules.FORBIDDEN_NAMES)


@pytest.mark.parametrize("line", ["pynput_helper = 1", "Get-ProcessMitigation", "self.frida_count"])
def test_longer_words_holding_a_package_or_command_are_not_found(line):
    assert rules.find_names(line) == []


# Packages with ordinary names where they are imported, `ps` where it is run, and the command words in any capitals
# (leafpeek.work/2026-12-14-the-boundary-test-finds-system-specific-commands-run-outside-the-platform-layer).
@pytest.mark.parametrize("line, found", [
    ("import keyboard", ["keyboard"]),
    ("import os, keyboard as kb", ["keyboard"]),
    ("try: import keyboard", ["keyboard"]),
    ("x = 1; import keyboard", ["keyboard"]),
    ("    import keyboard.mouse", ["keyboard"]),
    ("        import mouse", ["mouse"]),
    ("from mouse import click", ["mouse"]),
    ("import wmi", ["wmi"]),
    ('importlib.import_module("wmi")', ["wmi"]),
    ('import_module(name="wmi")', ["wmi"]),
    ('__import__("ahk")', ["ahk"]),
    ("from ahk import AHK", ["ahk"]),
    ('subprocess.run(["ps", "-A"], timeout=5)', ["ps"]),
    ('["/bin/ps"]', ["ps"]),
    ('subprocess.run("ps")', ["ps"]),
    ('os.system("ps aux | grep x")', ["ps"]),
    ('"NETSTAT -an"', ["NETSTAT"]),
    ('["Tasklist"]', ["Tasklist"]),
    ('"get-process"', ["get-process"]),
    ('"powershell -c get-nettcpconnection"', ["get-nettcpconnection"]),
    ('"powershell -c gps"', ["gps"]),
    ('"GPS"', ["GPS"]),
    ("select * from win32_process", ["win32_process"]),
    ('import keyboard; subprocess.run(["Netstat"])', ["keyboard", "Netstat"]),
    ('subprocess.run(["ps"]); import psutil', ["ps", "psutil"]),
    # Review round 1: spaces before `(`, a string prefix, the other run functions and `args=`.
    ('__import__ ("keyboard")', ["keyboard"]),
    ('importlib.import_module ("wmi")', ["wmi"]),
    ('__import__(r"ahk")', ["ahk"]),
    ("import_module(R'mouse')", ["mouse"]),
    ('subprocess.run ("ps")', ["ps"]),
    ('subprocess.run(r"ps")', ["ps"]),
    ('subprocess.run([r"ps", "-A"])', ["ps"]),
    ('subprocess.getoutput("ps")', ["ps"]),
    ('subprocess.getstatusoutput("ps")', ["ps"]),
    ('asyncio.create_subprocess_exec("ps")', ["ps"]),
    ('asyncio.create_subprocess_shell("ps")', ["ps"]),
    ('subprocess.run(args="ps")', ["ps"]),
    ('asyncio.create_subprocess_exec(program="/usr/bin/ps")', ["ps"]),
])
def test_ordinary_named_packages_ps_and_commands_in_any_capitals_are_found(line, found):
    assert rules.find_names(line) == found


@pytest.mark.parametrize("line, found", [
    ("keyboard = Keyboard()", []),
    ("self.mouse.x = 2", []),
    ("from pynput import mouse", ["pynput"]),
    ("from .keyboard import layout", []),
    ("# import keyboard to type", []),
    ('unit = "ps"', []),
    ('("ps", "ns")', []),
    ('x.endswith("ps")', []),
    ('units["ps"]', []),
    ('d[ "ps" ] = 1', []),
    ('"apps -A"', []),
    ('["psx"]', []),
    ("import Psutil", []),
    ('"gpsd"', []),
    ("PSUTIL = 1", []),
    ("Pymem = 1", []),
    # Review round 1: a path ends in `/bin/` before the command; an f-string's text is not a constant.
    ('["/usrps"]', []),
    ('subprocess.run("/usrps")', []),
    ('subprocess.run(f"ps")', []),
])
def test_ordinary_uses_of_those_words_and_python_names_in_other_capitals_are_not_found(line, found):
    assert rules.find_names(line) == found


def test_the_command_words_are_on_the_list_and_python_names_are_not_among_them():
    assert set(rules.COMMAND_WORDS) <= set(rules.FORBIDDEN_NAMES)
    assert "gps" in rules.COMMAND_WORDS
    assert not {"psutil", "pymem", "pynput", "scapy", "frida"} & set(rules.COMMAND_WORDS)
    for word in rules.COMMAND_WORDS:
        assert rules.find_names(f"call({word.upper()}, 1)") == [word.upper()], word
        assert rules.find_names(f"call({word.lower()}, 1)") == [word.lower()], word


# The list file is recognised in the tree being checked, not by the running program's own path, so a copy of LeafPeek in
# another folder (a Git worktree, a second clone) gives the same answer as the main tree
# (leafpeek.work/2026-12-15-check-rules-run-from-the-main-tree-s-program-inside-a-git-worktree-flags-the-worktree-s-own-copy-of-the).
LIST_FILE = ROOT / "leafpeek" / "tools" / "rules.py"


def _copy_of_leafpeek(folder: Path) -> Path:
    """Every `.py` file of this tree's `leafpeek/`, copied with its folders to `folder/leafpeek`: a copy whose list file sits
    at a different path from the running program's own."""
    copy = folder / "leafpeek"
    for path in (ROOT / "leafpeek").rglob("*.py"):
        target = copy / path.relative_to(ROOT / "leafpeek")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(path.read_bytes())
    return copy


def test_a_copy_of_leafpeek_in_another_folder_passes(tmp_path):
    copy = _copy_of_leafpeek(tmp_path / "copy")
    assert (copy / "tools" / "rules.py").resolve() != Path(rules.__file__).resolve()
    assert cli.main(["check-rules", str(copy)]) == 0
    assert rules.scan(copy / "tools") == []


def _plant(copy: Path, place: str) -> Path:
    """Puts something that must be caught at `place` in the copy, and returns the file it is in."""
    if place == "ordinary file":
        target, text = copy / "tools" / "helper.py", "import pyautogui\n"
    elif place == "another rules.py":
        target, text = copy / "plugins" / "rules.py", "import pyautogui\n"
    elif place == "a copy of the list":
        target, text = copy / "host" / "rules.py", LIST_FILE.read_text(encoding="utf-8")
    else:  # a nested fake package holding the list where LeafPeek's own sits
        (copy / "vendor" / "leafpeek" / "tools").mkdir(parents=True)
        (copy / "vendor" / "leafpeek" / "__init__.py").write_text("", encoding="utf-8")
        target, text = copy / "vendor" / "leafpeek" / "tools" / "rules.py", LIST_FILE.read_text(encoding="utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


@pytest.mark.parametrize("place", ["ordinary file", "another rules.py", "a copy of the list", "nested package"])
def test_a_copy_of_leafpeek_still_catches_real_uses(tmp_path, capsys, place):
    copy = _copy_of_leafpeek(tmp_path / "copy")
    planted = _plant(copy, place)
    starts = [copy, planted.parent] + ([copy / "vendor" / "leafpeek"] if place == "nested package" else [])
    for start in starts:
        matches = rules.scan(start)
        assert matches, start
        assert {match.path.resolve() for match in matches} == {planted.resolve()}, start
        if place in ("ordinary file", "another rules.py"):
            assert [(match.line, match.name) for match in matches] == [(1, "pyautogui")]
        else:
            assert "ReadProcessMemory" in {match.name for match in matches}
    assert cli.main(["check-rules", str(copy)]) == 1
    assert f"{planted}:" in capsys.readouterr().out


def test_nothing_is_skipped_outside_a_leafpeek_package(tmp_path):
    plugin = tmp_path / "myplugin"
    (plugin / "leafpeek" / "tools").mkdir(parents=True)
    (plugin / "leafpeek" / "__init__.py").write_text("", encoding="utf-8")
    hidden = plugin / "leafpeek" / "tools" / "rules.py"
    hidden.write_text("import pymem\n", encoding="utf-8")
    assert [(match.path.resolve(), match.line, match.name) for match in rules.scan(plugin)] == [(hidden.resolve(), 1, "pymem")]
