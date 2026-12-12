---
verdict: rejected
judges: 1
---

# Review, round 1

Multi review of 8738734 against main: an adversarial code reviewer (NOT DONE: merge after small fixes, then a check that they
landed) and Codex, read-only (sandbox confirmed read-only, HEAD and status unchanged; four defects). Decided by the orchestrator,
who checked each finding against the code. Both agree nothing opens or asks about a process LeafPeek did not start. Mac suite on
774d893 with the branch's own code (PYTHONPATH set, so started programs load it too): 2118 passed, 22 skipped; check-rules 0;
tcw validate clean. Windows: 1892 passed, 231 skipped, three runs.

## Fixes (all belong to this change)

1. Wording (AGENTS.md:37-39, design.md §5 and §14.4): "no test sends a console control event" is wrong, since Child.ask_to_stop
   sends Ctrl+Break to a stoppable child's own group and tests use it. Say what the rule enforces: no Ctrl+C, no os.kill outside
   system_help, no send_signal; a test stops a program it started with stoppable=True through Child.ask_to_stop.
2. cli.py:47-52: reconfigure(encoding="utf-8") resets the error handler to strict, so standard error loses backslashreplace
   (checked by the reviewer: printing "\udcff" then raises). Keep the handler: errors=stream.errors. Test it; list it.
3. browser-share's new stop path (tools/browser_share.py:226-241) runs in no test, though round-1 says test_browser_share covers
   it. Add a test: start it stoppable with BROWSER set to a program that does nothing, ask_to_stop, expect exit 0.
4. conftest.py:216-251: each Windows run deletes everything in C:\Temp\leafpeek-tests but pytest-of-*, so a second run started
   during a first deletes the first's live files. Give each run its own folder (mkdtemp) and delete only folders older than a
   few hours.
5. Signal handlers call Event.set() (host/process.py:183-186 stop_asked, browser_app.py:36-42, browser_share.py:227-230). A
   signal arriving while the main thread holds that Event's lock in _ended.wait(STEP) deadlocks it (Event's condition lock is
   not re-entrant; Codex 5). A handler must take no lock: set a plain flag the waiting loop checks each step, or hand set() to
   a new thread. Apply to every StopRequests handler and say so in base.py's docstring for handle().
6. The nesting check's regex is quadratic on an unclosed string full of \" pairs (checked: 2000 pairs 0.04 s, 4000 0.16 s,
   8000 0.64 s; Codex 6), and it runs before json.loads on every message. Replace it with one linear pass (a small state
   machine: in-string, escape, depth), with a test that a large unclosed string is refused within a short time.
7. win/processes.py:92-102: the cleanup after a failed AssignProcessToJobObject is not in a finally, so a raise from kill(),
   wait() or a pipe close leaks the job and hides the first error. Close the job in a finally and raise the first error.
   _jobs.py:85-90: TerminateJobObject's result is ignored and end_all reports success anyway; check it and report a failure.
8. Nesting limit is a protocol change: add one line to docs/displays.md (more than 100 levels is refused with E).
9. tools/info.py:59: the f-string with double quotes inside double quotes parses only on 3.12+; use single quotes.
10. Tests for step 8's file closing, on the Mac too: make os.fsync raise and check close() closes the file; make _write raise
    in RecordingWriter.__init__ and check the opened file is closed.
11. test_host_process.py, test_it_ends_with_2_when_nobody_reads_its_output: its 30-second limit limits nothing because
    read_message blocks. Read through a collector with a timeout, so a broken keep-alive fails rather than hangs.
12. QuietServer: one copy, in a small module that imports neither Host nor the share (for example leafpeek/host/quiet_server.py),
    used by both.
13. The picture rule (test_os_boundary.py:430-438): exempt only leafpeek/frames/pictures.py by full path, and use _Finder's
    import resolution so `import cv2 as cv` and `from cv2 import imwrite` are caught.
14. Documentation wording: design §5's job bullet ("started with no console window" is true only of children that are not
    stoppable); plugins.md:134 ("(on Windows, one started with CREATE_BREAKAWAY_FROM_JOB)"); host/process capability and
    displays.md: "when its output is closed", not "when nobody reads its output any more".
15. Records: spec decision 4 says the handling-timeout test checks host.stop() ran, but it checks only the warning and exit
    code; correct the spec or the test. Round-1's step 10 list of deliberate Mac changes adds: both HTTP servers quiet about
    ConnectionError, browser-share ignoring repeat stops, and the stderr error handler (fix 2).
16. host/host.py:150: Host.stop's self._thread.join() has no limit, against spec goal 4. Give it one (say what happens when it
    runs out) or record why it needs none.

## Not accepted

- Codex 3, the daemon threads' reads (host/process.py:50,58; plugins.py:294-341; browser_share.py:106) have no limit: they are
  daemon threads, and no shutdown path waits on them without a limit (the reviewer confirms plugin end() is bounded). Spec goal 4
  is about waits that hold up stopping.
- Codex 3, Share.stop() before start() hangs: not reachable; main() always starts before it can stop (browser_share.py:219-240).
- Codex 4 could not compare with the old code from the files it was allowed; the adversarial reviewer checked it against main.

## Separate changes

- tools/browser_check.py:51 (on main) parses only on 3.12+, so no leafpeek command runs on 3.11: filed as its own item.
- tests/test_capture_names.py mine() gives "linux" on Linux; Linux is a non-goal here.
- Further boundary-rule forms (getattr(os, "kill"), aliases by assignment) go to the rules-checks item.

## Next

Fixes 1-16 on the branch, each with its test where one applies, Windows and Mac runs as before. Round 2 is a check that the fixes
landed, not another full review.
