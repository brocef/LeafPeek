# Implement, round 1 (Mac, 2026-12-14)

All four plan steps are done. The spec and plan were first changed by the orchestrator's review decisions (comment
20261214T172121Z), so this round builds twenty-two words, not seventeen.

## What was done, step by step

### Step 1: the new names and their tests

- `tests/test_rules.py`, written first: `PACKAGES_AND_COMMANDS` (one realistic line per word, 22 lines),
  `test_packages_and_commands_that_break_the_rules_are_found` (parametrized over it),
  `test_every_package_and_command_is_on_the_list` (the 22 words are all in `FORBIDDEN_NAMES`), and
  `test_longer_words_holding_a_package_or_command_are_not_found` (`pynput_helper = 1`, `Get-ProcessMitigation`,
  `self.frida_count`).
- `leafpeek/tools/rules.py`, `FORBIDDEN_NAMES`, under the existing headings:
  - memory: `pymem`, `ReadWriteMemory`, `frida`;
  - other processes: `tasklist`, `Get-Process`, `pgrep`, `wmic`, `Win32_Process`;
  - network (heading now "asking about another process's network connections, or reading network traffic"): `netstat`,
    `lsof`, `nettop`, `Get-NetTCPConnection`, `tshark`, `tcpdump`, `dumpcap`, `scapy`, `pyshark`, `pydivert`;
  - input: `pyautogui`, `pynput`, `pydirectinput`, `pywinauto`.
  The pattern, the sorting and the scan are unchanged.

**Red before green.** Before the list changed: 23 failed, 24 passed in tests/test_rules.py (all 22 lines of the new
parametrized test, and the on-the-list test). The three negative cases passed before the change, as negative cases must,
so I removed the pattern's trailing whole-word check (`(?![A-Za-z0-9_])`) by hand: all three went red
(`3 failed`), and I restored the file from a copy.

### Step 2: what the check says about itself, in the code

- rules.py's docstring: names the packages and commands with examples, then the limits: only the folder's `.py` files are
  read, not installed packages; a package or command not on the list, or a name built at run time, slips past; ordinary
  names (keyboard, mouse, ps) are left off because a whole word matched anywhere would report harmless code; capitals are
  matched as written (`NETSTAT`, `get-process` are not found).
- `COMMAND`: "scan Python files for the system functions, packages and commands LeafPeek's rules forbid"
  (`leafpeek check-rules --help` shows it).

### Step 3: Documentation Sync

- docs/design.md section 2, the first bullet of "How the rules are checked": the packages and commands by kind with
  examples (all eleven commands named), and the limits as in rules.py. No other line of design.md changed.
- docs/plugins.md (the check-rules paragraph), README.md (the check-rules line), the check-rules capability description and
  the rules-check taxonomy description: the same, briefly.
- `grep -n "nor the commands"` over rules.py, design.md, plugins.md and the capability description prints nothing.
- The project declares no documentation entries (`tcw work docs`: none; CLAUDE.md has no Documentation Sync section), so
  no other document fires.

### Step 4: checks

See "Test result".

QA scenarios 1 and 3 were also run by hand, in a scratch folder outside the repository:
- scenario 1: four lines (`p.py:1: names pyautogui`, `:2: pynput`, `:3: netstat`, `:4: Get-Process`), then
  "4 forbidden name(s) found; see docs/design.md section 2.", exit 1;
- scenario 3: "No forbidden names found.", exit 0.

## Test result

Run just now from the worktree, on the Mac, with this item's change and before the boundary-test item's:
- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`: **2925 passed, 46 skipped** in 13 min 30 s
  (the skips are the tests that need the game, the owner's data folder or Windows).
- `.venv/bin/python -m pytest tests/test_rules.py`: 47 passed.
- `PYTHONPATH=$PWD .venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- The spec said `Win32_Process` covers `wmic`; it does not (`wmic process list` never names the class). Fixed before
  building, by decision A1.
- The plan's commands use `.venv/bin/leafpeek`, which in a git worktree runs the main checkout's code, not the worktree's
  (the virtual environment's installed `leafpeek` points at the main checkout). Run from a worktree, `leafpeek check-rules
  leafpeek/` therefore reported rules.py itself 86 times, because its "skip this one file" check compares against the main
  checkout's rules.py. With `PYTHONPATH=$PWD` it prints "No forbidden names found." and exits 0. Not a defect of the
  change; it matters only for anyone checking from a worktree.
- The Windows virtual environment's packages were not scanned with the new list (built on the Mac); the plan made this
  optional.

## Records changed

- `docs/capabilities/tools/check-rules/description.md` (leafpeek.capabilities/tools/check-rules, changed) and
  `docs/taxonomy/rules-check/description.md` (leafpeek.taxonomy/rules-check, changed), as `capabilities.yaml` declares.
  Checked against the standing records: no other capability or taxonomy entry describes what check-rules finds.
- Follow-up item filed: leafpeek.work/2026-12-14-check-rules-finds-ordinary-named-packages-on-import-lines-and-command-words-in-any-capitals
  (low priority).

## Rejections answered

None: this is the first round. It answers the plan review recorded in comment 20261214T172121Z.

## Autonomous decisions

The orchestrator's decisions after the plan review (Codex: ACCEPT; the adversarial spec reviewer: READY with fixes),
applied to the spec and plan before building:
- A1 (accepted): `wmic` added; the spec wrongly claimed `Win32_Process` covers it.
- A2 (accepted): `nettop`, `tshark`, `tcpdump` and `dumpcap` added, after checking that none appears as a whole word in
  leafpeek/, examples/, tools/, tests/ or the Mac virtual environment's site-packages.
- A3/A4 (not in this item): leaving out keyboard, mouse, wmi, ahk and ps is stated as a limit of whole-word matching, and
  case-sensitive matching as missing lower-case PowerShell and `gps`; both go to the one low-priority follow-up item above.

Mine, while building:
- The documents name the ordinary-named packages left off (keyboard, mouse, ps) among the limits, since the decision says
  leaving them out is a limit and not a judgment that they are allowed.
- The taxonomy description stays one line.
