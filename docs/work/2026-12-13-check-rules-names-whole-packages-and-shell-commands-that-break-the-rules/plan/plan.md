# Plan: check-rules names whole packages and shell commands that break the rules

Spec: `../spec/spec.md`. Every Python file keeps `from __future__ import annotations` (rules.py and test_rules.py already
have it). `tests/fixtures/rules/forbidden_example.py` is not touched: `test_a_forbidden_name_is_found_with_its_file_and_line`
checks that its one match is on line 1.

## Order with the boundary-test item

This item lands first. The boundary-test item
(leafpeek.work/2026-12-13-the-boundary-test-finds-the-system-specific-forms-it-still-misses) changes only
tests/test_os_boundary.py, which no step here touches, so the two can be built on separate branches at the same time and
merged in either order without a conflict. Before committing, step 4 checks that this change's diff holds no
tests/test_os_boundary.py. No blocker is recorded: neither item needs the other's code. Because no file is shared, a
combined review of the two changes is not needed.

## Steps

1. **The new names and their tests** (spec goals 1-3; criteria 1-3).
   - Change `leafpeek/tools/rules.py`, `FORBIDDEN_NAMES`:
     - under "reading or writing another process's memory, or attaching to it": `"pymem"`, `"ReadWriteMemory"`, `"frida"`,
       with a comment that these are packages made to read and write another program's memory (frida attaches to it);
     - under "asking the operating system about another process": `"tasklist"`, `"Get-Process"`, `"pgrep"`, `"wmic"`
       (commands that list processes, run through `subprocess` or PowerShell) and `"Win32_Process"` (the WMI class the
       `wmi` package and `Get-CimInstance` ask for);
     - under "asking about another process's network connections", whose heading becomes "asking about another process's
       network connections, or reading network traffic": `"netstat"`, `"lsof"`, `"nettop"`, `"Get-NetTCPConnection"`
       (commands), `"tshark"`, `"tcpdump"`, `"dumpcap"` (commands that capture traffic) and `"scapy"`, `"pyshark"`,
       `"pydivert"` (packages that capture or divert traffic);
     - under "sending input or messages to other programs": `"pyautogui"`, `"pynput"`, `"pydirectinput"`, `"pywinauto"`,
       with a comment that they send input through `SendInput` or `CGEventPost` (pynput's listener also watches all input
       through `SetWindowsHookEx`).
     Nothing else in the file changes in this step.
   - Change `tests/test_rules.py`: add
     `test_packages_and_commands_that_break_the_rules_are_found`, parametrized over (line, expected) pairs, one per word:
     `("import pymem", ["pymem"])`, `("from ReadWriteMemory import ReadWriteMemory", ["ReadWriteMemory", "ReadWriteMemory"])`,
     `('session = frida.attach("x")', ["frida"])`, `("import pyautogui", ["pyautogui"])`,
     `("from pynput.keyboard import Controller", ["pynput"])`, `("import pydirectinput", ["pydirectinput"])`,
     `("from pywinauto import Application", ["pywinauto"])`, `("from scapy.all import sniff", ["scapy"])`,
     `("import pyshark", ["pyshark"])`, `("import pydivert", ["pydivert"])`,
     `('subprocess.run(["netstat", "-an"], timeout=5)', ["netstat"])`, `('["lsof", "-i"]', ["lsof"])`,
     `('["tasklist", "/FO", "CSV"]', ["tasklist"])`, `('"powershell -Command Get-NetTCPConnection"', ["Get-NetTCPConnection"])`,
     `('"Get-Process -Name x"', ["Get-Process"])`, `('["pgrep", "x"]', ["pgrep"])`,
     `('wmi.WMI().Win32_Process(name="x")', ["Win32_Process"])`, `('["wmic", "process", "list"]', ["wmic"])`,
     `('["nettop", "-P", "-L", "1"]', ["nettop"])`, `('["tshark", "-i", "en0"]', ["tshark"])`,
     `('"tcpdump -i any port 8484"', ["tcpdump"])`, `('["dumpcap", "-w", "x.pcap"]', ["dumpcap"])`; and in the same test or a second one, assert that each of
     the twenty-two words is in `rules.FORBIDDEN_NAMES`.
   - Add `test_longer_words_holding_a_package_or_command_are_not_found`, parametrized over `"pynput_helper = 1"`,
     `"Get-ProcessMitigation"`, `"self.frida_count"`, each giving `[]`.
   - Done when: `.venv/bin/pytest tests/test_rules.py` passes (the existing tests included, unchanged, among them
     `test_every_forbidden_name_is_found_plain_and_in_its_a_and_w_forms` and `test_leafpeek_names_no_forbidden_function`),
     and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

2. **What the check says about itself, in the code** (spec goals 4-5; criterion 5, the code half).
   - Change `leafpeek/tools/rules.py`:
     - the docstring's first paragraph (lines 3-7): after the kinds of function, "It also names packages made to do these
       things (pymem, pyautogui, scapy and others) and the system commands that list processes or network connections
       (tasklist, netstat, lsof and others), wherever they appear, strings included." Then the limits: it reads only the `.py`
       files in the folder it is given, not packages installed outside it; a package or command not on the list, or a name
       built while the program runs, slips past; packages and commands with ordinary names (keyboard, mouse, ps) are left
       off, since a whole word matched anywhere would report harmless code; names are matched with their capitals as
       written (`NETSTAT`, `get-process` are not found).
     - `COMMAND` (line 153): the help text becomes "scan Python files for the system functions, packages and commands
       LeafPeek's rules forbid".
   - Done when: `.venv/bin/pytest tests/test_rules.py` passes; `.venv/bin/leafpeek check-rules --help` shows the new text.

3. **Documentation Sync** (spec goals 4-5; criterion 5, the documents half). One block, at the end, since none of these
   affects a test.
   - `docs/design.md` section 2, the first bullet of "How the rules are checked" (lines 128-137): after the list of
     functions, a sentence naming the packages and commands by kind, with examples: packages made to read memory (pymem,
     frida), send input (pyautogui, pynput) or read network traffic (scapy, pydivert), and commands that list processes or
     connections or capture traffic (tasklist, Get-Process, pgrep, wmic, netstat, lsof, nettop, Get-NetTCPConnection,
     tshark, tcpdump, dumpcap). The last sentence of the bullet
     replaces "nor the commands they run" with the limits of step 2 (a package or command not on the list, one with an
     ordinary name such as keyboard, mouse or ps, a name built at run time, or a word in other capitals slips past). No other line of design.md changes.
   - `docs/plugins.md:24`: "finds system functions that break them" becomes "finds system functions, packages and commands
     that break them", and the limits sentence the same as design.md.
   - `README.md:89`: "scans Python files for system functions, packages and commands the project's rules forbid."
   - `docs/capabilities/tools/check-rules/description.md`: names packages and commands, with the same limits (keep it to
     three or four lines).
   - `docs/taxonomy/rules-check/description.md`: "Scanning code for forbidden system functions, packages and commands, for
     the framework and for authors of plugins and extensions."
   - Done when: `grep -n "nor the commands" leafpeek/tools/rules.py docs/design.md docs/plugins.md
     docs/capabilities/tools/check-rules/description.md` prints nothing, and each of those four files names packages,
     commands, and the capitals limit; `tcw validate` reports no errors.

4. **Checks before committing** (criterion 6).
   - `.venv/bin/pytest` (whole suite) passes; `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports no
     errors.
   - `git diff --name-only` lists only: leafpeek/tools/rules.py, tests/test_rules.py, docs/design.md, docs/plugins.md,
     README.md, docs/capabilities/tools/check-rules/description.md, docs/taxonomy/rules-check/description.md, and this item's
     own records. In particular not tests/test_os_boundary.py and not tests/fixtures/rules/forbidden_example.py.

## Verification (what the tests cannot check)

- QA scenario 1 by hand: a folder with one file holding `import pyautogui`, `from pynput.keyboard import Controller`,
  `subprocess.run(["netstat", "-an"], timeout=5)`, `subprocess.run(["Get-Process"], timeout=5)`; `leafpeek check-rules` on
  it prints four lines and exits 1. (The tests cover `find_names` and the exit codes, not this exact printed report.)
- Reading the four documents of step 3 side by side: they say the same thing about the limits. No test compares them.
- Not verifiable here: a word whose false alarm only shows in some author's plugin. The measurement in the spec (the Mac
  virtual environment's packages: only pytest's own `lsof`) is the evidence; the Windows virtual environment was not
  scanned. *If the implementer is on the Windows PC, scanning its site-packages with the new list is a cheap extra check;
  the result goes in the implement round, and no step depends on it.*
