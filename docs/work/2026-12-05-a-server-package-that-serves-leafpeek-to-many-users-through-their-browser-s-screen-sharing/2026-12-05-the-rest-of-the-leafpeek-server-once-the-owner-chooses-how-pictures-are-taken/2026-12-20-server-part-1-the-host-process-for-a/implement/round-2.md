# Implement, round 2

Branch `server-part-1`, worktree `.claude/worktrees/server-part-1`. It answers `review/round-1.md`: its five points and nothing more.

## What was done

1. **A long text no longer freezes the process.**
   - A plugin that does not exist is refused with a text of at most 1,000 letters, which is not cleaned. Only a file's error is.
   - `Hide` itself reads only the start of a text, so no caller can forget it: 2,000 letters for a view, an event or an answer, 8,000 of a log's message, 40,000 of a
     traceback. What is left ends in `… (cut)`.
   - Standard error is as before: the log record is never changed.
2. **A known folder is found after a written-out line break, tab, space or emoji, after a colour code, and after `..`.** One rule, `AFTER_SIGN`, serves both steps.
3. **Python's version and the system's name** go from file names in every known folder, in a plugin's lines too: `<python>/…/x.cpython`.
4. **The operator gets a warning with the whole error** when a page cannot be read, once until the error changes: a display can ask again and again. A page that is not UTF-8 counts too.
5. **Criterion 13** has a second case, in which a plugin has started and drawn before the input closes.

## Every text that reaches `Hide`

| Text | Where it comes from | What bounds it now |
|---|---|---|
| a line of `core.log` | every log call: errors of files, OpenCV, YAML, plugins' crashes, a settings file's own values | 8,000 letters read |
| the traceback or stack after it | the error's own text, of any length, stands in it | 40,000 letters read, each |
| a plugin's own line | its standard error | 8,000 bytes as before, and its end left out |
| LeafPeek's lines in a plugin's log | why it crashed or could not start | 8,000 letters read |
| the view's notice | the engine's last error | 2,000 letters read, at each view |
| the view's other notices | problems with settings files, which can quote a value | the same |
| a plugin's `problem` in the view | why it could not start, failed, or its drawing was refused | the same |
| a `problem` event for a plugin | the engine's error | the same |
| the answer to a `G` | the error of a page's file | the same |

A player's words no longer reach it on purpose. The refusals in `D` and `E`, and of an unknown plugin, are cut and never cleaned.

## Found on the way

**The old cut left half a folder.** Round 1 dropped the last letters of a cut plugin line before cleaning it. A folder that crossed the new end was then cut in half itself.
Now such a folder is seen whole and left out. The letters allowed for a folder were also too few for names with accents or emoji written as bytes. A test puts the cut at many
places in a folder, in four ways of writing it.

## Times

On the owner's Mac, at the largest size of a message (64 MB). "Without a view" is the longest time another thread waited for one.

| Message | Handled in | Without a view |
|---|---|---|
| `G` with a name of 64 MB | 0.30 s | 0.23 s |
| `M`, asked `M`, `S`, broken `G` | 0.16 to 0.22 s | 0.17 s |
| `P`, `R` | under 0.01 s | under 0.01 s |
| `M` or `G` of 22 million empty lists | 4.7 s | 0.8 s |

- Cleaning the longest text ever read, 40,000 letters of the worst kind (only backslashes), takes 44 ms. Twice the text takes twice the time.
- The reviewer's script with a name of 10 MB: answered after 0.05 s (26 s before).

## Test results

After `origin/main` (683b9c06) was merged in:

- The files the change touches and their neighbours (9 files, `-n 2`): 860 passed.
- Timing tests of `test_hide.py`, `test_host_process.py` and `test_host_process_server.py` (`-n 0`): 56 passed.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- `tests/test_host_process.py` and `tests/test_logs.py` are as on main. Nothing under `leafpeek/platform/` and no dependency changed.

**Seen failing first:** the tests of points 1 to 4, by running them before the change. The timing test of the largest messages was run on round 1's code with 4 MB: 8 seconds without a view for
`G` and for an error in the logs. The new case of criterion 13 passes on today's code; it fails when `Plugins.close` is broken so that it does not say how a run ended.

**Made-up texts again** (`attack.py`, seeds 1 to 4 and 7, about 286,000 texts each): none got past. A variant with one or two line breaks, tabs, carriage returns, colour codes,
spaces or emoji before each path, escaped once and twice, inside quotes (seeds 1 to 5): no known folder got past. One unknown path did, with seed 1: a plugin title with a quote and a
backslash (`'\A/B`) before a path that has a quote in its name. Round 1's code lets the same part through, and step 2 promises nothing.

## What the plan or spec got wrong

- The spec cleaned a whole message before cutting it. It now says how much is read, and how the end is handled.
- It did not know that a letter before a path can be a written-out sign.
- Its criterion 18 timed 200,000 letters. It is now 120,000, three times what is ever read.
- `docs/displays.md` and `docs/design.md` say the same. The capability, the term and the release note stay true and did not change.

## Not done, or still open

- **Names that name a system in other ways** stay in a plugin's lines (`_sysconfigdata__darwin_darwin.py`); the spec says so.
- **A Windows path without a drive that begins like a written-out line break and goes on with `/`** (`\nas/x`) is not shortened, since it looks like `\nHP/MP`. Known folders are not affected.
- **The answer to a `G` says the name back whole**, as today. With a name of nearly 64 MB, the answer is a little longer than the largest message the process itself takes.
- **Reading JSON of 64 MB made of tiny lists** holds the views for 0.8 s, as before this item. Limits on what is sent are the session service's (part 4).
- Not run: the full suite, Windows, Linux.
