---
verdict: rejected
judges: 1
---

# Review round 1: commands, ordinary-named packages and two more comparisons

**Who reviewed:** two read-only reviewers that did not write the code, each checking against the code: Codex (read-only),
verdict REJECT; and the adversarial code reviewer on the Mac, verdict ACCEPT with notes. The orchestrating session checked
every finding against the repository and accepted all of them. One judge (the orchestrating session) records the verdict:
rejected, because Codex's three findings are defects in what the spec asked for.

## Acceptance criteria

Criteria 1 to 7 are met for the forms they list, but the forms below, which the spec's rules cover, are missed or wrongly
reported.

## Findings (Codex)

1. **Accepted, fix now.** tests/test_os_boundary.py, `_comprehension` and `visit_NamedExpr`: a `:=` inside a comprehension
   assigns the name of the scope around the comprehension (Python's rule), but the visit restores the names when the
   comprehension ends, so the assignment is lost. `command = ["git"]; [(command := ["open"]) for _ in [0]];
   subprocess.run(command, timeout=5)` gives nothing; swapped (`["open"]` first, `["git"]` in the comprehension) it is
   reported though `git` runs. Fix: a comprehension's `:=` assignments are made again in the scope around it.
2. **Accepted, fix now.** tests/test_os_boundary.py, `visit_Compare`: a chained comparison is read as one, pairing operands
   that are never compared. `mp.get_start_method() == "spawn" in ("spawn", "fork")` (that is `== "spawn" and "spawn" in
   (...)`) is reported, and so is `os.sep == sep in ("/", "\\")`. Fix: compare only neighbouring operands.
3. **Accepted, fix now.** leafpeek/tools/rules.py, `_IMPORTER` and `_COMMAND_ONLY`: `__import__ ("keyboard")`,
   `importlib.import_module ("wmi")`, `subprocess.run ("ps")`, `__import__(r"ahk")` and `subprocess.run(r"ps")` are missed.
   Fix: allow spaces before `(` and a string prefix (`r`, `R`, `b`, `u` and their pairs; not `f`, whose text is built while
   the program runs).

## Findings (adversarial code reviewer)

4. **Accepted, fix now.** rules.py `_RUNS` lacks `getoutput`, `getstatusoutput`, `create_subprocess_exec` and
   `create_subprocess_shell`, which the boundary test's `RUN_FUNCTIONS` has, and `args=`. Fix: add them, with the boundary
   test's other keywords (`command`, `cmd`, `program`).
5. **Accepted, add tests.** Nothing pins that a name an import made is never read as a command: a mutation reading any name
   whose text is in `COMMANDS` passed every test. Add `from webbrowser import open` then `subprocess.run([open, p], timeout=5)`,
   and `import cmd` then `subprocess.run([cmd.x], ...)`, as must-not-report cases.
6. **Accepted, fix now.** `create_subprocess_exec`'s first argument, and `program=`, is a program's whole path, not a command
   line: `"C:\\Program Files\\PowerShell\\7\\pwsh.exe"` is missed because only its first word is read. Fix: read it whole.
7. **Accepted, fix now.** rules.py `_PATH` is `(?:/usr)?(?:/bin/)?`, so `"/usrps"` is read as `ps`. Fix:
   `(?:(?:/usr)?/bin/)?`.

## Left for other items

- Filed at low priority, with no parent: the boundary test does not find a command in a conditional expression at the call
  (`subprocess.run(["open", p] if mac else ["explorer", p])`), text built with `%` or `.format` (`"open %s" % p`,
  `"open {}".format(p)`), a `:=` written at the call (`subprocess.run((c := ["open", p]))`), or a dictionary held in a name
  and then subscripted (`d = {...: ["open", p]}; subprocess.run(d[k])`).
- Accepted risks, not changed: check-rules' `gps` in any capitals also matches Python names spelled `gps` or `GPS`; and an
  `import mouse` after a colon in prose (a comment or docstring such as `Note: import mouse`) is reported. Both name the word
  found, and neither was measured in LeafPeek, its examples or its tools.

## What implement must do

Findings 1 to 7, each with a test seen to fail before its fix (finding 5's tests are seen to fail against the mutation
instead, since they pin behaviour that is already right); then the before/after comparisons of round 1 again.
