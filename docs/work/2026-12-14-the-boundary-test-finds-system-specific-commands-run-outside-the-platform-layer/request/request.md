# Request: check-rules and the boundary test find commands, ordinary-named packages, and two more "is this Windows?" forms

Three small follow-ups were joined into this item on 2026-12-14 (see its comments): this one, the separators and start-method
item (leafpeek.work/2026-12-14-the-boundary-test-finds-separators-compared-with-a-tuple-of-text-and-a-start-method-compared-with-text),
and the check-rules item (leafpeek.work/2026-12-14-check-rules-finds-ordinary-named-packages-on-import-lines-and-command-words-in-any-capitals).
The requester is the project's orchestrator, filing on the owner's behalf; there is nobody to ask during this autonomous run,
so the text below is written from the three original requests, and the places where it goes beyond them are marked
*(assumption)*.

## What and why

Two checks guard LeafPeek's code. Each misses forms that the reviews of earlier items found.

1. **The boundary test** (tests/test_os_boundary.py) fails when code outside leafpeek/platform/ asks which system it runs
   on or uses something only one system has. It does not look at which program a subprocess runs, so
   `subprocess.run(["open", "-R", path], timeout=5)` passes it; leafpeek/desktop.py did exactly that before commit 96aee2e.
   It should report a system-specific command word (at least `open`, `explorer`, `xdg-open`, `osascript`, `cmd`,
   `powershell`, `start`, and their `.exe` forms) given as the first item of the argument list of `subprocess.run`, `Popen`,
   `call`, `check_call`, `check_output` and `processes().start`, and the first word of a command given as one string.
2. **The same test** misses two more ways of asking "is this Windows?": a separator compared with a tuple, list or set of
   text (`os.sep in ("\\",)`), and multiprocessing's start method read back and compared with text
   (`multiprocessing.get_start_method() == "fork"`, `multiprocessing.get_context().get_start_method()`).
3. **`leafpeek check-rules`** (leafpeek/tools/rules.py), which plugin authors run on their own code, matches each forbidden
   word as a whole word with its capitals as written. So it leaves out packages and commands with ordinary names
   (`keyboard`, `mouse`, `wmi`, `ahk`, `ps`), and misses Windows and PowerShell command words written in other capitals
   (`NETSTAT`, `Tasklist`, `get-process`, `get-nettcpconnection`, and PowerShell's short name `gps`). It should find the
   packages only as module names on import lines (and in `__import__("keyboard")` / `importlib.import_module("keyboard")`),
   `ps` only as the first item of a command list or the start of a command string, and the command words in any capitals,
   while Python module names stay case-sensitive.

## Product changes

- `leafpeek check-rules` reports more: the four ordinary-named packages where they are imported, `ps` where it is run, and
  the command words in any capitals. A plugin that does one of these and passed the check before now fails it.
- The boundary test is a test of LeafPeek's own code, not something users run: no product change from parts 1 and 2.

## Out of scope

- Following a command built elsewhere (`command = ["open", path]` and later `subprocess.run(command)`), or a name built
  while the program runs. Both checks stay early warnings.
- Scanning installed packages, or tests/ with check-rules.
- New interfaces in leafpeek/platform/; nothing outside it is known to need one.

## Constraints

- Neither check may start reporting LeafPeek's own legitimate code: `leafpeek check-rules leafpeek/` exits 0 and the boundary
  test passes on leafpeek/ outside platform/, with `ALLOWED` and `STARTS_ALLOWED` still empty.
- The boundary test's name tracking went through three review rounds (aliases scoped to functions and classes, class bodies,
  `with`/`except`/`match` names, `global` imports, `:=`). None of that may be weakened: every case found before is still found.
- False alarms are measured before choosing how to match (the check-rules request asks for this): on 2026-12-14 the Mac
  virtual environment held one case-insensitive hit, `get-process` in Pygments' Lisp lexer.

## References

- The three original requests, kept in this item's comments: what each asks for and its done-when.
- docs/work/2026-12-13-the-boundary-test-finds-the-system-specific-forms-it-still-misses (spec and review rounds 1-3): the
  holes already closed in the name tracking; its review round 1, finding 5, is where part 2 came from.
- docs/work/2026-12-13-check-rules-names-whole-packages-and-shell-commands-that-break-the-rules (spec): why the ordinary
  names and other capitals were left out, and the measured false alarms.
- docs/design.md section 2 ("How the rules are checked") and section 14's "Boundary test" line: where the two checks are
  described.
- Commit 96aee2e: the `["open", "-R", ...]` call in leafpeek/desktop.py that part 1 would have caught.
