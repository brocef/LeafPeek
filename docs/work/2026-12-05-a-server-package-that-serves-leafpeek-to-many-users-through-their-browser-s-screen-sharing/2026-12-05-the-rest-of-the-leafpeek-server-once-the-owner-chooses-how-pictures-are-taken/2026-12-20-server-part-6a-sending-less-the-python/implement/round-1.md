# Implement, round 1

Branch `server-part-6a`, worktree `.claude/worktrees/server-part-6a`. **This round covers steps 1 to 4 of the plan only.** Nothing sends parts yet, so it can be merged alone. It answers no rejection: there is none.

## What was done

1. **Reading** (`leafpeek/engine/analysis.py`). `analyse(…, parts, unseen, lost)`: with `Parts` the interface's start is not searched for, only the named panels are looked for, and one that
   is not found wholly in its place is lost and not read.
2. **State** (`state.py`). `observe(…, unseen=…)`: what was not looked for keeps its value, `read_at` and `visible`, and is not judged.
3. **Checking and holding** (`leafpeek/frames/parts.py`, new). `Head.read`, `checksum`, `pixels_of`, and `Held` with `full`, `empty` and `take`.
4. **Input and engine** (`inputs.py`, `loop.py`). `PushInput.submit(…, parts=…)`, `Observation.parts`, and the areas of panels that were not looked for kept in `state.areas()` only.
5. **Documents:** `docs/design.md`, sections 5.5, 6.3, 7.3 and 15, and its review history.

## Test results

- 54 test files (the new ones, and those of the engine, state, inputs, status bar, inventory, shops, minimap, descriptions, gain messages, learning, host and host process), `-n 2`: **5,005 passed, 42 skipped**.
- Their 23 timing tests, `-n 0`: 22 passed, **1 failed**: `test_minimap.py::test_speed`, 5.5 ms against a limit of 5. The computer was heavily loaded (load average 315). Run four times each on the code before
  this item's changes and on this one, it failed twice on both. To be run again on a quiet computer.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors. Nothing under `leafpeek/platform/` and no dependency changed. **No existing test was edited** (C17).
- The full suite was not run: the orchestrator runs it.

The new tests are 255, in `test_parts.py`, `test_parts_reading.py`, `test_parts_state.py` and `test_parts_engine.py`. They were first seen failing for lack of the thing.

**Finished rules broken on purpose**, one at a time, each seen to fail a test:

- old pixels: shown outside the places; a panel out of its place read; an unnamed panel looked for; a lost panel's areas kept;
- order: the checksum not compared; something held after a refusal; another start or `exact` accepted; the start against the scale; unknown places;
- limits: the head's length, `true` as a number, the PNG's size, its bytes, its chunks, unpacking without a limit, bytes after the stream, feeding on after its end, other chunks to the decoder, its errors;
- state: values not looked for made visible or not kept, a group judged with one of them, kept areas put among the picture's own, `not_looked_for` told as `not_open`.

**Damaged messages at random:** 72,782 in two seeded runs of 10 seconds (changed bytes, wrong keys and values, damaged chunks with right checksums, random pixel data, cut messages). None raised anything but `Refused`; the
slowest took 4.3 ms, on pictures of up to 127 × 91. So no test came from them.

**Time**, on the same Mac: a halved 2560 × 1440 message takes 14 to 22 ms, and one of pure noise with four channels 42 ms. The timing test is step 8.

## What the plan or spec got wrong

Each is corrected in the spec or the plan, in the commit of its step.

- **`parse` cannot be used** for the head: the host process imports the engine, which imports `parts.py`. `json.loads` is used, and tested on a stack of 512 KB with 1,000 brackets.
- **`take` also gets the `scale`**, and `Held` has `empty()`: the second check needs the first, and a refused head or `P` the second.
- **A group with a value that was not looked for is not judged.** Else its rule for missing values would work the group out, and that value be told as read now. No built-in group spans two panels.
- **Values not looked for do have a reading**, `None` with the reason `not_looked_for`. The learner takes a missing reading of descriptions to mean that none can cover an item. So new pictures are learned from wholes, or
  parts that name a description. This matters only without `--browser`.
- **Bytes after a stream's end were costlier than the spec says:** Python joins them anew at each chunk, 22 seconds for 9,900 chunks of 4,500 bytes. Nothing is fed after the end now.

## What is left

- **Steps 5 to 9:** what to ask for (`Asking`), `--less`, `H` and `W`, the check strip, the timing test and the kept share (C18, C19), `docs/displays.md`, the capabilities and the taxonomy.
- **Criteria** met here on the classes and the engine, to be run once more through the process: 1, 2, 4, 5, 8 to 13. In 9 to 11 what `W` says is not built; in 10 neither is the Market Analyzer's verdict.
- **The strip's PNG** is cut off by `Head.read` and given back, not checked. Step 7 must check it before `take`, since a message is taken whole or not at all.
- Places that `take` is given must lie inside the picture: step 5's work.

## Records

None changed: `capabilities.yaml`'s belong to round 2, when a program can send parts.

## Not checked

A real browser, the owner's kept share, Windows.
