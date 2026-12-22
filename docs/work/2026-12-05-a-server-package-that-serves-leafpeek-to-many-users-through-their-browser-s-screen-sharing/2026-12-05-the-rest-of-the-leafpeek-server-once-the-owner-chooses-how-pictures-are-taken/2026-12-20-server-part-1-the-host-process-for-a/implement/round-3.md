# Implement, round 3

Branch `server-part-1`, worktree `.claude/worktrees/server-part-1`. It answers `review/round-2.md`: its two points and nothing more.

## What was done

1. **Whatever goes wrong while a plugin's page is found or read is answered**, and logged once for the operator until the reason changes.
   - `Process._page` now finds the page inside its `try`, and catches every error, not only a file's.
   - Whether the plugin exists is asked first (`Host.knows`). An unknown one is refused as before: a short text, not cleaned, no warning.
2. **A known folder is found after `/System/Volumes/Preboot/Cryptexes/OS`**, also with `/private` after it. The room allowed before a folder is 80 letters
   (40 before), enough for the longest way of writing this.

**Other forms in that error's text:** the real error was read for a library that is damaged, one that is missing, one behind a link, and one given by a relative path. It holds
the path as given, the path with its links followed, and each of the two after the prefix. A relative path stands right after `OS` with no slash, and holds no known folder.
No other form was added.

## The timing tests

They take 6.7 seconds (29.6 before): 46 texts for `Hide`, and the 9 cases of the largest messages, which did not change.

- **Left out:** texts longer than LeafPeek ever reads. The test compared 60,000 and 120,000 letters; it now compares 20,000 and 40,000, the most that is read.
- **Left out:** repeats of the longer text when the first try is fast enough. It is tried up to three times.
- **Kept:** all 46 texts. The limit is 1 second for four searches (2 seconds before, at three times the length).
- **Checked with slow versions of the code:** one that searches from the start of the text each time is caught by the old and the new test. The old test failed for two
  texts and the new one for one: the other stays within the limits at 40,000 letters. A second slow version is caught by the new test; the old one was stopped after 200 seconds. Two more changes
  to the patterns were caught by neither.

## Test results

- `test_hide.py`, `test_host_process_server.py`, `test_host_process.py`, `test_host.py`, `test_logs.py`, `test_web_page.py` (`-n 2`): 776 passed.
- Timing tests of `test_hide.py` and `test_host_process_server.py` (`-n 0`): 55 passed.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- The reviewer's scripts again: with a real process, the plugin's log shows `<plugins>/broken/fast.so` in all three places; the error of Python 3.13 is answered; the slowest of
  3,108 hostile texts took 0.10 s.
- `tests/test_host_process.py` and `tests/test_logs.py` are as on main. Nothing under `leafpeek/platform/` and no dependency changed.

**Seen failing first:** the new tests of both points, before the change. The test of the room at the cut was also seen failing with the new prefix but the old room.

## What the plan or spec got wrong

- The spec did not know the third place that macOS names, and spoke only of a page that cannot be read. Both are corrected, and criterion 18 has the new lengths.
- `docs/displays.md` says "found or read". The capability, the term and the release note stay true and did not change.

## Not done, or still open

- **On Python 3.13 the views have the same trouble**, on main too: `Host.view` asks `Host.page` for each plugin, so a `web` folder that cannot be opened raises there. Seen
  by calling `view()` with 3.13's behaviour put in place. `Process.views` does not catch it, so by the code no more views would be written. It needs an item of its own.
- Not run: the full suite, a real Python 3.13, Windows, Linux.
