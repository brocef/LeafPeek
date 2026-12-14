# Spec: check-rules names whole packages and shell commands that break the rules

## Capability changes

- `leafpeek.capabilities/tools/check-rules` (changed): the scan also reports packages whose whole purpose breaks a rule of
  design section 2, and system commands that ask about other processes or their network connections; its description says
  which kinds still slip past.
- `leafpeek.taxonomy/rules-check` (changed): its description says the check looks for forbidden packages and commands as
  well as system functions.

## Problem

- `leafpeek/tools/rules.py:23-107` (`FORBIDDEN_NAMES`) holds only system functions and the `psutil` module. None of the
  request's fifteen words is on it, so `rules.find_names("import pyautogui")` and `find_names('["netstat", "-an"]')` return
  `[]` today.
- The scan already reads every line of every `.py` file as text, strings and comments included
  (`rules.py:127-135`, `find_names` at 122-124), and matches whole words, with an optional `A` or `W` after each
  (`_PATTERN`, rules.py:111). A module name in an `import` line and a command in a string are therefore found the same way
  a function name is, once the word is on the list: no change to the scan is needed.
- What the check says it cannot see (rules.py:6-7, docs/design.md:136-137, docs/plugins.md:24,
  docs/capabilities/tools/check-rules/description.md) says "nor the commands they run"; after this change that is only
  partly true.
- The command's help text (rules.py:153, "scan Python files for system functions LeafPeek's rules forbid") and README.md:89
  name only functions.
- Measured on 2026-12-14 (a copy of `_PATTERN` with the new words, over the folders named):
  - leafpeek/, examples/ and tools/: no word found.
  - tests/: `tasklist` at tests/system_help.py:23 and :26 (the Windows test helper asks whether a Python program it started
    is still running). tests/ is not scanned by `test_rules.py` (only leafpeek/ is, `test_rules.py:17`), so nothing fails.
  - The Mac virtual environment's site-packages: `lsof` eleven times in pytest's `_pytest/pytester.py` (its `--lsof`
    option, which lists pytest's own open files). No other word. Case-insensitive matching would add only `get-process`, a
    word in Pygments' Lisp lexer.
- Measured on 2026-12-14 by reading the packages' source (pynput 1.8.2 and PyAutoGUI 0.9.54, downloaded, not installed):
  pyautogui sends input through `SendInput`, `keybd_event` and `mouse_event` on Windows and `CGEventPost` on the Mac;
  pynput sends through `SendInput` and `CGEventPost`, and its listener watches all input through `SetWindowsHookEx` on
  Windows. Each of those is already forbidden by name; the packages hide the name from the scan.
- Measured on 2026-12-14 after review (grep for whole words over leafpeek/, examples/, tools/, tests/ and the Mac virtual
  environment's site-packages): `wmic`, `nettop`, `tshark`, `tcpdump` and `dumpcap` are found nowhere.

## Goals

1. `check-rules` reports these words, as whole words, under the existing headings of `FORBIDDEN_NAMES`:
   - reading or writing another process's memory, or attaching to it: `pymem`, `ReadWriteMemory`, `frida`;
   - asking about another process: the commands `tasklist`, `Get-Process`, `pgrep` and `wmic`, and `Win32_Process`;
   - asking about network connections or reading traffic: the commands `netstat`, `lsof`, `nettop` (the Mac's per-process
     network command) and `Get-NetTCPConnection`, the traffic-capture commands `tshark`, `tcpdump` and `dumpcap`, and the
     packages `scapy`, `pyshark`, `pydivert`;
   - sending input: `pyautogui`, `pynput`, `pydirectinput`, `pywinauto`.
2. The report for each is the one used today: `<file>:<line>: names <word>, which LeafPeek's rules forbid`, and the command
   exits 1 when anything is found.
3. Nothing allowed today is reported: leafpeek/ stays clean, and a word that only contains one of these (`pynput_helper`,
   `Get-ProcessMitigation`, `self.frida_count`) is not reported.
4. What the check can and cannot see is stated the same way in rules.py's docstring, design.md section 2, docs/plugins.md,
   and the capability description: it names some packages and commands made to break the rules; a package installed
   outside the folder is not read, a command or package not on the list or built while the program runs slips past, packages
   and commands with ordinary names (keyboard, mouse, ps) are left off, and the words are matched with their case as written.
5. The help text and README.md say the check looks for system functions, packages and commands.

## Non-goals

- Packages and commands with ordinary names: `keyboard` and `mouse` (boppreh's input packages), `ps`, `ss`, `ahk`, `wmi`.
  Each is a word ordinary code uses, and the check matches whole words anywhere in a line, so reporting it would report
  harmless code. Leaving them out is a limit of whole-word matching, not a judgment that they are allowed: matching the
  packages only as imported module names (on import lines) would find them without the false alarms. The distinctive
  word each leads to is covered where one exists: `Win32_Process` is the class name a program asks the `wmi` package (or
  `Get-CimInstance`) for to list processes. It does not cover `wmic`, whose usual form (`wmic process list`) never names
  `Win32_Process`, so `wmic` is on the list itself.
- Case-insensitive matching. Python module names are matched as written; Windows commands and PowerShell names are not
  case-sensitive, so `NETSTAT`, lower-case PowerShell (`get-process`) and PowerShell's short name `gps` slip past. This is
  also a limit of the present matching. *The measured case-insensitive hit (Pygments' `get-process`) shows that matching
  without regard to capitals needs care.*
- Both limits above are left to one follow-up item,
  leafpeek.work/2026-12-14-check-rules-finds-ordinary-named-packages-on-import-lines-and-command-words-in-any-capitals:
  matching ordinary-named packages only on import lines, and matching the command words without regard to capitals.
- Reading installed packages or following what a command runs. The check still reads only the folder it is given.
- Changing the scan's pattern, the `A`/`W` forms (every name keeps them, so `lsofA` is matched too, harmless as for
  `psutilA` today), or the exit codes.
- LeafPeek's tests: `tests/system_help.py` runs `tasklist` about a program it started itself, which section 2 does not
  forbid (it asks about LeafPeek's own child, not the game). tests/ is not scanned, and this item does not start scanning
  it.
- The boundary test: leafpeek.work/2026-12-13-the-boundary-test-finds-the-system-specific-forms-it-still-misses (see
  "Order with the boundary-test item" below).

## Design

- **rules.py** `FORBIDDEN_NAMES`: the twenty-two words of goal 1 (the request's fifteen, `pgrep`, `Win32_Process`, `wmic`,
  `nettop`, `tshark`, `tcpdump` and `dumpcap`), each
  under its heading with a short comment naming what it is (a package, a command, the WMI class). The pattern, the
  sorting and the scan are unchanged; `re.escape` already handles the hyphen in `Get-Process` and `Get-NetTCPConnection`,
  and the word-boundary checks treat `-` as a boundary on both sides.
- **rules.py** docstring (lines 3-7) and `COMMAND` help (line 153): goal 4 and goal 5.
- **tests/test_rules.py**: one parametrized test with a realistic line per word (for example `import pymem`,
  `from pynput.keyboard import Controller`, `subprocess.run(["netstat", "-an"], timeout=5)`,
  `wmi.WMI().Win32_Process(name="x")`, `"powershell -Command Get-NetTCPConnection"`) and its expected matches; one
  parametrized negative test for goal 3's words. The existing
  `test_every_forbidden_name_is_found_plain_and_in_its_a_and_w_forms` covers the new words without change.
  `tests/fixtures/rules/forbidden_example.py` is not touched (a test checks its line numbers).
- **docs/design.md section 2** (the "How the rules are checked" bullet, lines 128-137): names the packages and commands by
  kind with a few examples, and the limits of goal 4. **docs/plugins.md:24**, **README.md:89**, the capability description
  and the taxonomy description: the same, briefly.

### Order with the boundary-test item

The two items touch no file in common. This item changes leafpeek/tools/rules.py, tests/test_rules.py, docs/design.md
section 2 (lines 128-137 only), docs/plugins.md, README.md, the check-rules capability description and the rules-check
taxonomy description. The boundary-test item changes only tests/test_os_boundary.py. This item lands first, because it is
the one plugin authors see; the boundary-test item does not depend on it and may be built at the same time. No blocker is
recorded, since neither needs the other's code.

## Acceptance criteria

1. Each of the twenty-two words of goal 1 is in `rules.FORBIDDEN_NAMES`, and `rules.find_names` returns exactly the expected
   words for each line of the new parametrized test (a test per line).
2. `rules.find_names` returns `[]` for `pynput_helper = 1`, `Get-ProcessMitigation`, and `self.frida_count` (test).
3. `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and the existing tests in tests/test_rules.py pass unchanged.
4. A folder holding one file with the lines `import pyautogui` and `subprocess.run(["netstat", "-an"], timeout=5)`:
   `leafpeek check-rules <folder>` prints one line for each, with the file, the line number and the word, and exits 1
   (checked by hand in QA; the same path is covered by `find_names` and `test_command_exit_codes`).
5. rules.py's docstring, design.md section 2, docs/plugins.md and the capability description each say that the check names
   some packages and commands, that installed packages are not read, that a command or package not on the list or built at
   run time slips past, and that words are matched with their case as written. The help text and README.md:89 say
   "system functions, packages and commands". The taxonomy description says the same in its one line.
6. `.venv/bin/pytest` passes on the Mac; `tcw validate` reports no errors; `leafpeek check-rules leafpeek/` exits 0.

## Risks

- A plugin that uses `lsof` or `tasklist` about its own process, as pytest and LeafPeek's tests do, is reported. That is
  advice to the author, who can read the report and decide; the alternative, leaving these commands off, misses the common
  way to ask about the game's connections (`lsof -i`, `netstat -anb`).
- `frida` is also a given name; a plugin that writes it in lower case as a word is reported. Accepted: the report names the
  word, and the cost is one look.
- pynput can be used only to listen for hotkeys, which section 2 allows. Its listener does so through `SetWindowsHookEx` on
  Windows, which the list already forbids, so reporting the package is consistent with the list.

## Autonomous decisions

- `pgrep` and `Win32_Process` added beyond the request: `pgrep` is the Mac's command for finding a process by name (the
  request named only Windows ones, and `ps` is too common a word); `Win32_Process` is what the Python `wmi` package and
  PowerShell's `Get-CimInstance` ask for to list processes.
- Case-sensitive matching kept (non-goal, with the measurement).
- No blocker between this item and the boundary-test item; this one first.
- After review (Codex: ACCEPT; the adversarial spec reviewer: READY with fixes), decided by the orchestrator on 2026-12-14:
  - `wmic` added: the spec had wrongly said `Win32_Process` covers it, but `wmic process list` never names that class.
  - `nettop` (the Mac's per-process network command) and the traffic-capture commands `tshark`, `tcpdump` and `dumpcap`
    added, after checking that none of them appears in leafpeek/, examples/, tools/, tests/ or the installed packages.
  - Leaving out keyboard, mouse, wmi, ahk and ps, and missing lower-case PowerShell and `gps`, are stated as limits of the
    present matching, and both go to one low-priority follow-up item (named in the non-goals).
