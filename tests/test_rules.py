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
