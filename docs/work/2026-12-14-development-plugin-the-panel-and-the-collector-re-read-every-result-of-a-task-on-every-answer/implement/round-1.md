# Implement round 1: the panel and the collector re-read every result of a task on every answer

Branch `b-reread`, commits c72863a (request, spec, QA plan, plan, measuring tool), 2a48737 (first version of the code),
64d9caf (the design narrowed after the spec review, with its tests and documents).

## What was done, step by step

1. **Measuring tool** (`tools/measure_recount.py`, new): makes a task folder of generated recordings in a new temporary folder
   and prints the first `count` plus `newest`, then the counts made each after one more result is added. The "before"
   numbers are in the spec's two tables.
2. **Keep the counted results** (`leafpeek/host/collecting.py`): `_stat`, `_signature`, the module-level `_verdicts` with
   `_verdicts_lock`, and `_count_in` reading a result only when it is not kept with the same signature (modification time,
   change time, size and file number of `recording.jsonl` and `about.json`, taken before the read). Only results that
   counted are kept. `count`, `newest`, `_counts`, `_note`, the discard and `leafpeek/devtools/development/tasks.py` are
   unchanged.
   Tests in `tests/test_collecting.py`: `test_a_second_count_reads_no_result_again`, `test_a_new_result_is_the_only_one_read`,
   `test_a_count_sees_every_change_to_a_result` (header only then a picture, `about.json` replaced, discarded, moved back,
   made again with no picture, `recording.jsonl` replaced by one of the same size and time), `test_a_result_that_could_not_be_read_is_read_again`,
   `test_a_counted_result_made_unreadable_is_no_longer_counted` (skipped on Windows).
   Seen red: the first three on the code before the item (c72863a, with an empty `_verdicts` added so the tests could
   import it): 3 failed. The two of criterion 3a on the first version of the code (2a48737): 2 failed. Mutations of the final
   code also checked: ignoring the signature, dropping `about.json` from it, dropping the file number, and dropping the change
   time each make one of these tests fail.
3. **Documents**: docs/design.md 12.5, one sentence after "is named with its folder in the core's log." No change to
   docs/recordings.md (what is counted, and when, is unchanged).

## Measurements (Mac, Apple silicon, 2026-12-14; each count after one more result is added)

| Results | Picture lines each | Before | After |
|---|---|---|---|
| 50 | 1 | 2.5 to 3.3 ms | 0.9 to 1.2 ms |
| 300 | 1 | 14.8 to 15.9 ms | 5.3 to 5.9 ms |
| 50 | 1800 | 15.1 to 19.1 ms | 1.4 to 1.9 ms |
| 300 | 1800 | 93.6 to 98.8 ms | 7.1 to 7.3 ms |

Under the load of other builders earlier the same day, before: 300 x 1800 took 134 to 232 ms per count. The Windows numbers
are not measured (QA plan scenario 3).

## Test results (run just now)

- Five runs each: `tests/test_tasks.py` 6 passed; `tests/test_development*.py` 119 passed; `tests/test_collecting.py` 124
  passed, 1 skipped; `tests/test_collect.py` 5 passed; `tests/test_task_folders.py` 19 passed. Every run passed.
- The whole suite: 3079 passed, 46 skipped.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.
- Before any change, one run of the collecting tests on `main` (fed8933) failed once in
  `test_a_capture_of_a_task_being_discarded_is_refused` and passed on the next three runs: that test asks for the capture
  right after starting the discard's thread, without waiting for the thread to mark its task, so under load the capture
  can come first. It is a timing gap in that test, not in this change (which makes the discard thread's count faster, not
  slower); it did not recur in the 5 + 5 runs after the change.

## What the plan or spec got wrong

- The spec's first design kept "does not count" as well as "counts". The spec review showed that `_counts` turns every
  exception into "does not count", so a read that failed for a moment would have left a finished recording uncounted until
  the process restarted, and that a `chmod` changes none of time, size or file number. Fixed in the spec (decision 1
  narrowed, change time added), the plan and the code.
- The tool first measured counts with nothing added, which are all kept results and pass by construction; it now adds one
  result before each count, as a real answer does.
- The spec did not say how realistic the large rows were: 300 recordings of 600 seconds is about 900 GB. Added, with the
  decision to make the change anyway (below).
- The plan said the third new test passes on the old code; it fails there on its check of the kept entries.

## Records

No capability or taxonomy record changes (`capabilities.yaml` declares nothing). docs/design.md 12.5 changed.

## Rejections answered

None: no review round yet. The spec review (adversarial spec reviewer, NOT READY) is answered in the spec and below.

## The spec review (adversarial spec reviewer, one round): what was accepted, narrowed or rejected

1. **The premise: the measurements say close the item.** Accepted as a fact, narrowed as a decision. On the Mac every
   realistic case is under 20 ms before the change. Kept the change because of the Windows file-opening cost, the
   collector's lock, its small size, and the brief; recorded in the spec, with the Windows numbers to decide at review.
2. **A failed read kept as "does not count" for the rest of the process.** Accepted: only results that count are kept
   (the reviewer's "keep only true verdicts" alternative).
3. **A `chmod` missed.** Accepted for the Mac and Linux (change time added); on Windows recorded as a limit.
4. **No test of the file number; no test of a failed read.** Accepted: both added, each seen red.
5. **Criterion 6 measured counts with nothing changed.** Accepted: the tool and the criterion now add one result first.
- Rejected: streaming `read_entries` line by line. It changes a reader used across the code base, and still opens every
  result on every answer; not needed once only counted results are kept.
- Rejected: measuring on Windows before building. This session has no Windows computer; the numbers are asked for in the QA
  plan, and the change is small enough to drop at review if they say so.

## Autonomous decisions

- Made the change although the Mac numbers alone would close the item by the request's rule (spec, "How realistic the
  large rows are"), and left the choice to drop it to review once Windows numbers exist.
- Keep only results that counted, with modification time, change time, size and file number of both files as the
  signature.
- Put the measuring tool in `tools/` so the Windows session can run it.
- The timing gap in `test_a_capture_of_a_task_being_discarded_is_refused` is reported, not fixed: it is outside this item.
