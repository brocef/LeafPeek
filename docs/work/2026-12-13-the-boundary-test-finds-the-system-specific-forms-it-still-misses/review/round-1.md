---
verdict: rejected
judges: 1
---

# Review round 1: the boundary test finds the system-specific forms it still misses

**Who reviewed:** the adversarial code reviewer, a separate read-only agent that did not write the code. It ran probe
scripts against implement round 1's tests/test_os_boundary.py and compared each with origin/main's copy of the file. The
orchestrator checked its findings and decided on each (below).

## Acceptance criteria

- 1 (each new form a `NEW_SITES` entry with its count): met for every form listed.
- 2 (each form of goal 10 reports nothing, the two-function `sep` example among them): met as written, but close variants
  of the same example still report (finding 2).
- 2a (the other checks follow assignments): met for the cases listed.
- 3 (every existing case passes; leafpeek/ outside platform/ clean): met for the cases in the file, but the shared visit now
  misses real uses that origin/main's copy found (finding 1), which the spirit of this criterion forbids.
- 4 (suite and `tcw validate`): met on the Mac; the Windows run was not done.

## Findings

1. **Accepted, fix now.** `visit_Assign` lets an assignment whose right-hand side resolves replace a name an import made,
   for the rest of the file, whatever scope the assignment is in. So the shared visit now misses real uses that origin/main
   found. Example: `from subprocess import run` / `def parse(t): run = shlex.split` / `def go(): run(['x'])`: `starts_in`
   gives nothing, where origin/main gave the call in `go`. The same happens in `picture_calls_in`, `console_events_in` and
   `sites_in`.
2. **Accepted, decided: scope the names.** Following assignments without scopes reports portable code in close variants of
   the two-function `sep` example: a from-import in one function and `sep = ','` compared with `';'` in another; a `sep`
   parameter; a for-loop target; `sep: str = ','`; a comprehension variable; `sep, end = ',', ';'`.
3. **Accepted, decided with 2.** The other direction: an unresolved assignment in one function forgets a name a module-level
   assignment made, so later uses outside that function are missed (`run = subprocess.run` at module level /
   `def helper(): run = make_runner()` / `def go(): run(['x'])`; `s = signal` / `def f(): s = None` / module-level
   `s.SIGTERM`). The spec's sentence "this errs towards reporting" is not true of these.
4. **Accepted, add tests.** Mutation testing found five rules that no test pins: the bare `__import__` rule taking the
   `fromlist` into account, the `_win32` prefix, `assigned.discard` on an import, the dictionary key's own line, and
   `import_module("os.path")` standing for `os.path`. Breaking any one of them failed no test.
5. **Follow-up.** Two more forms are missed: `os.sep in ("\\",)` (a separator compared with a tuple of text constants) and
   `multiprocessing.get_start_method() == "fork"`.

## Decisions (the orchestrator's)

1. Fix finding 1 so that every forbidden use origin/main found is found again.
2. and 3. Scope the alias table: save and restore the names around a function, an async function, a lambda, a
   comprehension and a class. On entering a function or lambda its parameters shadow outer aliases. Loop targets,
   comprehension variables, annotated assignments with a value and tuple targets are assignments (an unresolved one
   forgets the name in that scope). A from-import inside a function is local to it. Must report nothing: the from-import
   variant, a `sep` parameter compared with `';'`, a for-loop target, `sep: str = ','`, a comprehension variable,
   `sep, end = ',', ';'`. Must still report: a module-level alias used in a function that does not rebind it, and both
   examples of finding 3. The spec's assumption sentence says honestly what is still missed.
4. One test entry for each of the five rules, each shown to fail when its rule is broken.
5. Record the two forms as follow-up work.

## What implement must do

Decisions 1 to 5, with tests, and a comparison with origin/main's copy on every case the reviewer used.
