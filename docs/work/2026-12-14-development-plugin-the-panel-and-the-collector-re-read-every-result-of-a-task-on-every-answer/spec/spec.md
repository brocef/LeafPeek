# Spec: the panel and the collector re-read every result of a task on every answer

Written 2026-12-14 with the owner away; decisions were made here and are marked as such. Line numbers are of `origin/main`
at fed8933.

## Capability changes

None. The counts the panel shows, the `count` field of `tasks/events.jsonl` lines and `leafpeek recording task-folders` stay
the same; only the time one answer takes changes. `capabilities.yaml` declares nothing. No taxonomy term changes.

## Problem

`count(results, task)` (leafpeek/host/collecting.py:61-66) lists `results/<task>` and, through `_count_in` (:69-76), calls
`_counts` (:51-58) for every folder named `<task>-<n>`. `_counts` calls `read_entries` (leafpeek/frames/recording.py:144-168),
which reads the whole `recording.jsonl` into memory (`read_text`, :149) and merges `about.json` into the header (:166-167),
then stops at the first picture. So each count reads every byte of every result's `recording.jsonl`.

It runs on every answer:

- the panel, in the plugin's process: `Panel._recount` (leafpeek/devtools/development/tasks.py:282-285), called from
  `answered` for a `discard` answer (:378) and for every `saved` or `failed` (:397-398);
- the collector, in LeafPeek's process, under its lock: `_note` (collecting.py:259) for every result line, `_discard_line`
  (:523) for every refused or failed discard, `_discard` after a move (:499), and the first request of a task since LeafPeek
  started (`ask` :372, `_discard` :457, `setdefault`, so only once).

While `_note` counts, it holds `TaskCollector._lock`, which every other request, answer and discard of any task also takes.

### Measured before the change (2026-12-14, Mac, Apple silicon, files in the disk cache)

Generated in a temporary folder with `tools/measure_recount.py`, added by this item (one `count` and one `newest`, as `_recount` does; five
runs each). A picture's line is about 210 bytes; a recording of the longest time (600 seconds) at the 3 pictures a second
of the owner's own recordings (`recordings/auto-session-20261204-105026`: 955 pictures in 304 seconds) holds about 1800.

| Results | Pictures each | `recording.jsonl` in all | One recount |
|---|---|---|---|
| 50 | 1 (captures) | 0.03 MB | 3 to 7 ms |
| 300 | 1 | 0.1 MB | 20 to 39 ms |
| 50 (the most `amount` allows) | 1800 (600 s recordings) | 20 MB | 20 to 31 ms |
| 50 | 6000 (10 pictures a second) | 65 MB | 60 to 72 ms |
| 300 | 1800 | 117 MB | 134 to 174 ms |

A task can hold more results than its amount: the panel offers Capture and Start Recording after the amount is reached
(tasks.py:251-256 check nothing about the count). So a task of long recordings with a few hundred results passes the tenth
of a second the request names, on the Mac with every file in the disk cache, twice per answer (once in each process, the
collector's under its lock). Files not in the cache, a slower disk, or Windows (where opening a file is slower and an
antivirus program can read each file opened) make it slower **(assumption: not measured here; the Windows session measures
it, see Acceptance criterion 6)**.

**How realistic the large rows are (added after the spec review, 2026-12-14).** A 600-second recording's pictures take about
3 GB (`LONGEST`, collecting.py:31), so the 300 x 1800 row stands for about 900 GB in one task folder and the 50 x 1800 row for
about 150 GB; the task files in `tasks/` ask for 1 to 5 results each. On the Mac, then, every case anyone will make stays well
under a tenth of a second, and by the request's own rule the Mac numbers alone would close the item. **Decided 2026-12-14 to
make the change anyway**, because the cost it removes is per result opened (Windows opens files more slowly, and an
antivirus program may read each one), one of the two counts holds the collector's lock, the change is small and confined to
`_count_in`, and the orchestrator's brief asked for it. If the Windows numbers (criterion 6) also come in far below a tenth of
a second, the reviewer may reasonably discard the change and close the item with the measurements; that choice is left to
review.

Measured again on 2026-12-14 with the tool's final form (one more result added before each count, as a real answer does), on
the same Mac with less other work running, before and after the change:

| Results | Pictures each | Before: each count after one more result | After |
|---|---|---|---|
| 50 | 1 | 2.5 to 3.3 ms | 0.9 to 1.2 ms |
| 300 | 1 | 14.8 to 15.9 ms | 5.3 to 5.9 ms |
| 50 | 1800 | 15.1 to 19.1 ms | 1.4 to 1.9 ms |
| 300 | 1800 | 93.6 to 98.8 ms | 7.1 to 7.3 ms |

## Goals

- A count with no counted result changed since the last count, in the same process, opens no counted result's
  `recording.jsonl` or `about.json`.
- A count after one result was saved reads only that result (and any result that did not count, which is read every time,
  as now).
- Every count gives exactly what it gives today, whatever changed on disk between two counts.

## Non-goals

- Any change to `tasks.py`, to `_note`, `_counted`, `_writing`, `_discarding_task` or the discard's steps, or to the panel's
  waiting states. The change is inside `count`, so every caller keeps calling it as now.
- The panel's first count of every task when it starts (`Panel.__init__`, tasks.py:171), and `leafpeek recording
  task-folders`, which runs once: each reads every result once, as now.
- Reading `recording.jsonl` only up to its first picture (see "Alternatives").

## Design

### Decision 1: keep each counted result while its files are unchanged (decided 2026-12-14; narrowed after the spec review)

`collecting.py` keeps, for each process, the results that counted when last read, each with a signature of its two files taken
before they were read. A result that did not count, or could not be read, is not kept and is read at every count as today:
`_counts` turns every exception into "does not count" (collecting.py:51-58), including ones that pass (a moment's lock, too
many open files), and keeping that answer would leave a finished recording uncounted until the process restarts.

- The signature of a result folder `p` is the pair of `os.stat` of `p/recording.jsonl` and of `p/about.json`, each reduced to
  `(st_mtime_ns, st_ctime_ns, st_size, st_ino)`, or None when that `stat` raises `OSError` (no such file, not a folder, no permission).
  Those are the only two files `read_entries` reads to decide (recording.py:146-149, :171-173).
- `_count_in(folder, task)` lists `folder` as now; for each matching name it takes the signature, and when the kept entry for
  `(folder, task, name)` has the same signature (and `recording.jsonl`'s part is not None) the result counts with no read;
  otherwise it calls `_counts`, and keeps the result with the signature taken **before** the read only when it counts. A file that changes during or after the read therefore has another
  signature at the next count and is read again.
- The kept entries of `(folder, task)` are replaced, at each count, by the results counted in that count, so a result
  discarded or deleted is forgotten and memory stays bounded by the results on disk.
- The store is a module-level dictionary guarded by its own `threading.Lock`, held only to look up and to store, never while
  reading a file: `_count_in` runs on Clips' threads, the plugin's reading thread and the discard's thread, and `task_folders`
  calls it with no lock (collecting.py:151).

Why a signature and not "a saved result never changes": a result can change after it is saved. `leafpeek recording cut`
replaces `about.json` (leafpeek/frames/cutting.py:70-72), the owner can edit or remove results by hand while LeafPeek runs
(docs/recordings.md, "Collection tasks" step 3 says a discarded result can be moved back), and a recording still being
written grows. `stat` is a cheap call that opens no file's contents.

Why the inode number: a file replaced by another (`os.replace`, as cutting does, or a folder moved back from `discarded/`)
gets another inode even when its size and time are the same.

Why the change time (`st_ctime_ns`): on the Mac and Linux it changes when the file's permissions change, which leaves the other
three the same, so a counted result made unreadable by hand is no longer counted, as today. On Windows `st_ctime` is the
creation time, and a change of permissions there is not seen until the file changes or the process starts again **(accepted
limit)**.

### Decision 2: nothing else moves

`count`, `newest`, `_numbered`, `_count_in`'s signature and result, `_note`, the discard and the panel are unchanged in what
they do and when. `newest` already only lists names (collecting.py:89-95) and is not changed.

### Alternatives considered, not taken

- **Count only the result just saved** (the request's second example): `_note` would add one to `_counted[task]`. Rejected:
  it changes `_counted`, whose rules the discard item's spec decision 5 settled, and misses results discarded, moved back or
  removed by hand, so the `count` written to the events file could drift from what the panel shows.
- **Keep the verdict once saved, with no signature**: misses the changes listed under decision 1.
- **Keep both verdicts, "counts" and "does not count"** (this spec's first version): rejected after the spec review, since
  a read that fails for a moment would be kept as "does not count" for the rest of the process.
- **Read `recording.jsonl` only up to its first picture**: makes each read cost the same for a long recording as for a
  capture, but still opens every result's file on every answer (300 captures: 20 to 39 ms above), and would copy the checks
  of `read_entries` into a second reader that could drift from it.

### Windows

Nothing is specific to one system. `os.stat` gives `st_ino` (the file index) and `st_mtime_ns` on Windows too. **Checks that
wait for a Windows session**: `.venv\Scripts\pytest tests/test_collecting.py tests/test_development.py tests/test_tasks.py
tests/test_task_folders.py`, and the measurement of acceptance criterion 6.

### Sweep

Repository-wide, `grep -rn "read_entries\|_counts(\|count(" leafpeek/` (2026-12-14): the only code that reads every result of
a task again on each event is `count` (above). `keeping.counted_captures` (leafpeek/frames/keeping.py:174-181) reads each
capture's recording after each capture, but it is the screenshot limit's, bounded by its own limit, and outside this item;
none other was found.

## Acceptance criteria

1. With a task folder of three counted results and `collecting.read_entries` replaced by a wrapper that counts its calls, a
   first `count` reads each result once (3 calls); a second `count` with nothing changed makes no call and gives the same
   number.
2. After one more result is written, the next `count` makes exactly one call, and counts 4.
3. Each of these changes between two counts is seen, and the count equals what a fresh process would give (checked by a
   count with the kept verdicts cleared): a result holding only its header then gains a picture line (0 then 1); an
   `about.json` with other notes replaces one (`os.replace`, as cutting does: counted then not); a result is moved into
   `discarded/` (count drops by one, and its entry is no longer kept); a result folder is replaced by another of the same
   name with no picture (counted then not); `recording.jsonl` replaced by `os.replace` with a file of the same size and the
   same modification time but other notes, so that only its file number (and change time) differ (counted then not).
3a. A result whose read raises `PermissionError` once is not counted by that count and is counted by the next one; on the
   Mac and Linux, a counted result whose `recording.jsonl` is made unreadable with `chmod 0` is no longer counted, and is
   counted again once readable.
4. `tests/test_tasks.py`, `tests/test_development*.py`, `tests/test_collecting.py`, `tests/test_collect.py` and
   `tests/test_task_folders.py` pass unchanged, five runs each.
5. `pytest` (the whole suite), `leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (0 errors) pass.
6. Measured with `tools/measure_recount.py` after the change, on the Mac: the count after one more result is added, for 300
   results of 1800 picture lines, takes under a tenth of a second; the numbers before and after are recorded in the implement round. On Windows the Windows session runs
   the same script (`python tools/measure_recount.py 300 1800` and `50 1800`) and records both numbers in a comment.
7. docs/design.md 12.5 says in one sentence that each process reads a result's recording again only when its
   `recording.jsonl` or `about.json` has changed.

## Risks

- **A change the signature misses**: a file rewritten in place to the same size within the disk's time resolution (2 seconds
  on FAT; on NTFS times are stored to 100 nanoseconds but Windows stamps them from a clock that by default moves about every
  15.6 ms; finer on APFS), with the same file number and, on Windows, the same creation time, keeps its old verdict until its next change. Nothing in LeafPeek rewrites a result in
  place; only a hand edit could, and the panel's next start reads every result afresh.
- **A wrong verdict kept from a read that raced a write**: ruled out by taking the signature before the read (decision 1).
- **Memory**: one small entry per counted result on disk, per process; a few hundred at most. In the test run, entries for
  each test's temporary folder stay until the run ends; the paths are unique, so nothing passes between tests.
