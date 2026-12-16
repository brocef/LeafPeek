## Capability changes

Two records change (capabilities.yaml):

- `tools/development-reports`: when a sample cannot be written, LeafPeek says so once and keeps no more of those samples
  until it starts again. The record also now names the stat value samples (`samples/bold12/`), which it left out.
- `tools/description-font`: a source that is not found, or holds nothing it can read, stops the run and is named.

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
2. description-font stops with a plain message, and writes nothing, when one of its sources gives nothing at all:
   - not found: no such file or folder, and no recording by that name;
   - a recording range with no frame in it;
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
   frame are each refused with their message; one of the task's results is read without refusal. The command's message
   ends "nothing was written". These tests fail on today's code.
3. The whole suite passes; `tcw validate` and `leafpeek check-rules leafpeek/` exit 0.

## Windows

The read-only folder test uses `chmod`, which Windows ignores for a folder's ability to hold new files (and root ignores
everywhere); it is skipped there with that reason. The "file in its place" form runs on every system, so the behaviour is
tested on Windows too.

## Risks

A run that passes a samples folder that exists but is still empty now stops where it used to go on with the committed
lines alone. That is the point of the request: the message says the folder holds nothing.
