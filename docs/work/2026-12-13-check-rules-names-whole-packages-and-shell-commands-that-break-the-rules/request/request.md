# check-rules names whole packages and shell commands that break the rules

(Written 2026-12-14 from the evidence, with the owner away. Each assumption is marked *Assumption*; nothing here was asked of
the owner.)

## What and why

`leafpeek check-rules <folder>` reports the names of forbidden system functions in a plugin's Python files (design section
2). A plugin author is far more likely to break a rule through a Python package made for the purpose, or by running a
system command, than by calling a system function by its own name, and the check is silent about both. It says so itself
today: it does not read "packages installed outside that folder, nor the commands they run".

The ask: report, by the word that names them in the source, the packages whose whole purpose breaks a rule of section 2 and
the system commands that ask about another process or its network connections:

- reading or writing another program's memory: the packages pymem, ReadWriteMemory and frida;
- sending input: pyautogui, pynput, pydirectinput and pywinauto;
- reading network traffic: scapy, pyshark and pydivert;
- asking about other processes or their connections: the commands netstat, lsof, tasklist, Get-NetTCPConnection and
  Get-Process.

The scan reads every line, strings included, so a command written as `["netstat", "-an"]` or an `import pyautogui` is
found the same way a function name is. The Mac session's reviewer checked on 2026-12-13 that pymem, pyautogui and netstat
are not reported today, and a scan on 2026-12-14 confirmed that none of the fifteen words is reported.

*Assumption: the list is meant as the common ways, not every way; the check stays an early warning, as it says.*

## Product changes

For plugin and extension authors (and LeafPeek's own code): `leafpeek check-rules` also reports these package and command
names, with the file and line, as it reports function names now. Its description and the documents that explain its limits
say that it now names some packages and commands, and which kinds still slip past. Nothing changes for players.

## Out of scope

- Reading packages that are installed elsewhere, or following what a command does: the check still reads only the `.py`
  files in the folder it is given.
- Packages and commands whose names are ordinary words (for example a package called `keyboard`, or the command `ps`): a
  check that reports ordinary words gets ignored. *Assumption: the owner would rather miss these than have every plugin
  reported.*
- Changing what LeafPeek itself does: none of these names is in leafpeek/ today.
- The boundary test (tests/test_os_boundary.py), which is about system-specific code, not the rules: it has its own item,
  leafpeek.work/2026-12-13-the-boundary-test-finds-the-system-specific-forms-it-still-misses.

## Constraints

- A word must not be reported where it is allowed: every name added should come from a real package or command that breaks
  a rule, and should be unlikely in ordinary code.
- The check's existing behavior (whole words, the `A`/`W` forms, the exit codes) stays as it is.
- `tests/fixtures/rules/forbidden_example.py` has line numbers a test checks.

## References

- leafpeek.work/2026-12-12-check-rules-forbids-psutil-s-process-and-connection-functions-and-winrt-appdiagnosticinfo: the
  item whose spec review produced this one; its spec's non-goals name it.
- leafpeek/tools/rules.py and tests/test_rules.py: the list, the scan and its tests.
- docs/design.md section 2: the rules this check backs, and the paragraph saying what the check cannot see.
- docs/plugins.md: the paragraph telling plugin authors to run the check.
- Asked; none provided beyond these (the owner is away).
