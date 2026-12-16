## Capability changes

Two records change (capabilities.yaml):

- `tools/development-reports`: when a sample cannot be written, LeafPeek says so once and keeps no more of those samples
  until it starts again. The record also now names the stat value samples (`samples/bold12/`), which it left out.
- `tools/description-font`: a source that is not found, or holds nothing it can read, is named with why, and the run goes
  on with the other sources; it stops, writing nothing, only when every source gave nothing, or at a task's folder
  (review round 1).

## Problem

Found in review round 1 of the bold12 item.

1. **Samples.** `_Kept._start` in `leafpeek/engine/samples.py` starts a new writing thread for every frame that has a new
   line, and only checks whether the previous thread is still running. When the data folder cannot be written, the folder's
   keys are never read (`_kept` fails on `mkdir`), so every line looks new, and every frame with one starts a thread that
   fails again. `_failed` only stops the log message from repeating; it stops nothing else.
2. **description-font.** A source path that does not exist gives no frames (`minimap_font.frames` globs a missing folder),
   and a folder with no samples, pictures or `frames/` gives no samples, so the run goes on with only the committed lines
   and never says the source gave nothing. A task's folder (`tasks/<id>/`) is the easy mistake: its results are each a
   recording in a folder of its own.

## Goals

1. After the first sample that cannot be written, a keeper starts no more threads for the rest of the run. Each keeper
   (bold14 names, bold12 values) says so once in the log, with "no more are tried".
2. description-font says plainly, by the source's name, when one of its sources gives nothing at all, and why (review
   round 1 changed when it stops; see "Review round 1" below):
   - not found: no such file or folder, and no recording by that name; for a missing `samples/bold12` or `samples/bold14`,
     that LeafPeek has kept no samples of those letters yet (it makes the folder at the first one);
   - a recording range with no frame in it;
   - for bold14, a single picture or a folder of pictures: the bold14 letters are not learned from those;
   - a folder holding only recordings in folders of their own (a task's folder): those are named, up to three;
   - any other folder with nothing to read.
3. A `--letters bold12` source whose pictures show no equipment description says so once for the source, so such a
   recording is not mistaken for an empty one.

## Non-goals

- Trying again later in the same run (the folder might become writable). A restart tries again; the request asks to stop.
- Reading a task's results by themselves when given its folder. The request asks only to say so.
- The engine's own `_samples_failed` flags in `loop.py` (errors raised by `keep` itself on the reading thread): unchanged.

## Design

- `_Kept._start` returns False without starting a thread when `_failed` is set. `_failed` is set on the writing thread
  before it ends, so a frame that arrives while that thread runs is dropped as before, and every frame after it is dropped
  by the new check. The log message is said once because only one write ever fails.
- `lines_of` and `value_lines_from` note how many lines and "said" entries each source added; when a source adds neither,
  they raise `SystemExit` with `_nothing_in(source)`'s reason. The bold12 per-source reading moves into a helper,
  `_value_lines_of_source`, which also adds the "no equipment description in its N pictures" entry.

## Acceptance criteria

1. Through the engine, with the samples folder made impossible to write (a file in its place; and a read-only folder),
   four frames of one unread name start one bold14 writing thread, the log says "could not be kept" once with "no more
   are tried", and nothing is kept. The same for bold12 value lines (Blue Calaf). These tests fail on today's code.
2. For both `--letters`: a missing source, a task's folder (its two results named), an empty folder and a range with no
   frame are each refused with their message when given alone; one of the task's results is read without refusal. The
   command's message ends "nothing was written". These tests fail on today's code. (Review round 1:) an empty source and a
   missing samples folder followed by a good source are noted and the good one is read; when every source gives nothing
   the run stops with each reason; bold14 given pictures says it does not read them; a keeper's unexpected error leaves it
   keeping samples.
3. The whole suite passes; `tcw validate` and `leafpeek check-rules leafpeek/` exit 0.

## Windows

The read-only folder test uses `chmod`, which Windows ignores for a folder's ability to hold new files (and root ignores
everywhere); it is skipped there with that reason. The "file in its place" form runs on every system, so the behaviour is
tested on Windows too.

## Review round 1

Decided in review round 1 (the first version stopped at any source that gave nothing, which broke the two commands
docs/recordings.md gives whenever the samples folder was empty or not made yet):

- A source that gives nothing (a missing or empty folder, a samples folder not made yet, a range with no frame, pictures
  bold14 does not read) is printed with the other outcomes, by its name, with why; the run goes on with the other sources.
  A missing `samples/<size>` folder is normal on a fresh install and is said plainly as that.
- The run stops, writing nothing, only when sources were given and every one of them gave nothing; the message gives each
  reason.
- A task's folder (`tasks/<id>/`) still stops the run at once, naming its results: giving it is almost always a mistake for
  giving one of them.
- For bold14, a single picture or a folder of pictures is not told "no pictures": it is told that the bold14 letters are not
  learned from those.
- A sample keeper switches itself off only for an error writing the files (OSError). Any other error is a defect in
  LeafPeek: it is logged in full the first time (briefly after that), and samples go on being kept.
- design.md section 12.5 (the host) says that one failed write stops keeping samples of that size until LeafPeek starts again.

## Risks

A source given by mistake (a mistyped path next to a good one) no longer stops the run; it is named in the output with the
other outcomes, which an agent reads anyway. A task's folder, the likeliest mistake, still stops it.
