# Implement round 1

## What was done

Plan step 1: the tests were written first, and all 11 new test cases failed on today's code (code changes set aside, test
files kept): both forms of the bold14 test, both of the bold12 test, and the seven description-font cases.

- tests/test_samples.py: `blocked_samples_folder` (a file in the folder's place on every system, or a read-only folder made
  with `chmod 0o555`, skipped on Windows, which ignores a folder's read-only attribute, and as root; permissions restored
  by a finalizer) and `counted_threads` (wraps the samples module's `threading.Thread` to record which keeper started
  each thread). `test_a_folder_that_cannot_be_written_is_tried_once_and_said_once`: four pairs of frames, one thread,
  one message.
- tests/test_windows_bold12.py: `test_value_samples_in_a_folder_that_cannot_be_written_are_tried_once_and_said_once`, the
  same for the Blue Calaf value lines.
- tests/test_description_font.py: for bold14 and bold12, a missing source, a task's folder (its two results named; one
  result read without refusal), an empty folder and a range with no frame; and the command's whole message.

Plan step 2: `_Kept._start` returns False once `_failed` is set; the one log message adds "no more are tried until
LeafPeek starts again".

Plan step 3: `lines_of` and `value_lines_from` refuse a source that adds no line and nothing said, with the reason from
`_nothing_in`. The bold12 per-source reading is now `_value_lines_of_source`, which says once per source when its
pictures show no equipment description (spec goal 3): without it a recording of plain frames would have been called
"holds nothing that can be read", which is wrong.

Plan step 4: the two capability descriptions and docs/recordings.md.

No fixed sleeps: the tests wait on the keepers' own `wait()`, which joins the writing thread.

## Test results (run just now)

- Full suite `.venv/bin/pytest -q -p no:cacheprovider` in the worktree: 4092 passed, 112 skipped, 0 failed (693 s).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved. `.venv/bin/leafpeek check-rules leafpeek/`: exit 0.
- Windows not run here. The "file in its place" form runs there; the read-only folder form is skipped with its reason.

## What the plan or spec got wrong

Nothing beyond goal 3, which was added to the spec while implementing (see step 3 above).

## Records changed

- `tools/description-font`: a source that is not found or holds nothing it can read stops the run, named.
- `tools/development-reports`: names the bold12 samples, and says a failed write is said once and no more are tried.

## Rejections answered

None. This is the first round.
