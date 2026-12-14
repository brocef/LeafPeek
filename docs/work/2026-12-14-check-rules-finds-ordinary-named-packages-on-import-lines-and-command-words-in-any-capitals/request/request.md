`leafpeek check-rules` (leafpeek/tools/rules.py) matches every forbidden word as a whole word, anywhere in a line, with its
capitals exactly as written. Two kinds of word slip past because of that, and the item
leafpeek.work/2026-12-13-check-rules-names-whole-packages-and-shell-commands-that-break-the-rules left them out on purpose:

1. Packages and commands with ordinary names. `keyboard` and `mouse` (boppreh's packages that send input), `wmi` (the
   Python package that asks Windows Management Instrumentation about processes), `ahk` (AutoHotkey from Python) and the
   command `ps` are words ordinary code uses, so whole-word matching anywhere in a line would report harmless code.
   Matching the packages only as module names on import lines (`import keyboard`, `from mouse import ...`,
   `import wmi`, `import ahk`, and `__import__("keyboard")` / `importlib.import_module("keyboard")` with a constant name)
   would find them without the false alarms. `ps` could be matched only as the first item of a command list
   (`["ps", ...]`) or at the start of a command string (`"ps -A"`).
2. Commands written in other capitals. Windows commands and PowerShell names are not case-sensitive, so `NETSTAT`,
   `Tasklist`, `get-process` and `get-nettcpconnection` slip past, as does PowerShell's short name `gps` for Get-Process
   (and `gcim`/`gwmi` if wanted). The command words (not the Python module names, which are case-sensitive) could be
   matched without regard to capitals. Measure first: on 2026-12-14 the Mac virtual environment's packages held one
   case-insensitive hit, `get-process` in Pygments' Lisp lexer.

Done when: both kinds are reported by `check-rules`, `leafpeek check-rules leafpeek/` stays clean, and the documents that
state the check's limits (rules.py's docstring, docs/design.md section 2, docs/plugins.md, the check-rules capability
description) are updated.
