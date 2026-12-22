# Plan: server part 6a, sending less, the Python half

**Do not begin before the owner has answered assumption 1 of the spec.**

Each step begins with tests that fail for lack of the thing, and ends with those tests and the files' older tests passing. "C3" is criterion 3 of the spec.
Pictures in tests are generated (`tests/chrome_like.py`, `tests/test_status_bar.py`'s `frame_with` and `doubled_over_a_map`, and the shop and inventory fixtures in `tests/fixtures/`).

**Size:** about 480 lines of code and 750 of tests (an estimate; the first version of this plan: 700 and 1,000). **Cut it in two after step 4.** Round 1 is the engine and `leafpeek/frames`; nothing sends parts yet, so it can be merged alone.
Round 2 is what to ask for, the host process, the strip and the documents.

## Round 1: the engine takes parts

1. **Read a picture whose start is told, and only named panels.** `leafpeek/engine/analysis.py`, `tests/test_parts_reading.py` (new).
   - Tests first: C6 on `analyse` alone, with a rebuilding helper in the test; then the reading half of C9 and C10: each panel open, then wiped; a reader that lies partly outside its place does not run; a panel without a place is not looked for.
   - Add the frozen dataclass `Parts(start, exact, places)`: `start` is `None` at normal size, `places` a mapping from panel to rectangle in interface pixels, or `None` for all of the picture.
   - `analyse` and `_analyse` take `parts=None`. With it: no `_scale` and no `_doubled`; the interface is `pixels[down::2, across::2]` cut to whole blocks, or the picture itself.
   - The readers that did not run are given through a set passed in, as `areas` is, so that the return value stays.

2. **Values that were not looked for stay.** `leafpeek/engine/state.py`, `tests/test_parts_state.py` (new).
   - Tests first: with `unseen` names, value, `read_at` and `visible` stay, and nothing held is confirmed or dropped; a name that was looked for and read as none is not visible, as today.
   - `GameState.observe(…, unseen=frozenset())`: `_visible` is what was read, with the unseen names that were visible before.

3. **Check, hold, lay and rebuild.** `leafpeek/frames/parts.py` (new), `tests/test_parts.py` (new).
   - Tests first: C1 and C2 as tables of cases against functions; rebuilding and halving back for 3 sizes and 4 starts; differences that add up to the true picture; black outside the places; a refusal empties what is held.
   - `Head.read(content)`; `pixels_of(png, width, height)`, which walks the chunks, unpacks `IDAT` with `zlib.decompressobj` and a limit, and gives OpenCV the three needed chunks; `Held` with `full(pixels)` and `take(head, png, places)`, giving the engine's pixels and `Parts`,
     or raising `Refused` with a sentence.
   - `Parts` is imported by `analysis.py` from here, so that `leafpeek/frames` needs nothing of the engine. Step 1 puts it in this file from the start.

4. **Parts through the input and the engine.** `leafpeek/engine/inputs.py`, `leafpeek/engine/loop.py`, `tests/test_parts_engine.py` and `tests/parts_sender.py` (new).
   - Tests first: C4's engine half, C5's events, C12 with a stopped engine and five pictures, C13; then **C8** with a sender that is given its places by the test for now.
   - `Observation.parts` and `PushInput.submit(…, parts=None)`, carried in the queue. `Engine.process` passes them to `analyse`, passes the unread names to `observe`, and keeps the last `ReadArea` of a reader that did not run.
   - C17: run the test files of the engine, status bar, inventory, shops, minimap, descriptions and gain messages, unedited.

**The cut.** Round 1 ends here, with the documents of what the engine now does.

## Round 2: the host process asks and takes

5. **What to ask for.** `leafpeek/engine/asking.py` (new), `tests/test_asking.py` (new).
   - Tests first: C14, and C11's wish, on the class alone with the time passed in.
   - `Asking.seen(…)` after each observation, `refused(kind)`, `taken(kind)`, `disagreed()`, `undecided()`, `current()` (what `W` says) and `named(number)` (the last 8, with size and scale). A lock: the engine's thread writes, the process's threads read.
   - `Engine(asking=None)` calls `seen` at the end of `process`; `Host(…, asking=None)` passes it on.

6. **`--less`, `H` and `W`.** `leafpeek/host/process.py`, `tests/test_host_process_less.py` (new).
   - Tests first: C16, then C1 to C5, C11 and C15 through `Process.handle`, and one session with a real process.
   - `Process(…, less=False)` holds a `Held` and an `Asking`. `self._last` becomes the last pixels with their `Parts`; every refused `P` or `H` empties it. `views` writes `W` before the view when its content changed.
   - The sender of step 4 now follows `W`; C8 (with the Market Analyzer's store), C9 and C10 run once more through the process.

7. **The check strip.** `leafpeek/engine/analysis.py` (one function, `decided_start(pixels, panel)`, which `_analyse` uses too, so that there is one copy of the decision), `leafpeek/engine/asking.py`, `leafpeek/host/process.py`, `tests/test_check_strip.py` (new).
   - Tests first: C7, a right strip at each start, and `decided_start` equal to `_analyse`'s start on the pictures of step 1.
   - This changes code every picture passes through, so it has a commit of its own.

8. **Limits and the real pictures.** `tests/test_parts_timing.py` (new, with the timing tests), a script in the scratch folder.
   - C18; then C19, with two processes, about a minute. Its numbers go in the implement round. No picture is written.

9. **Records and documents.** The block below; C20.

## Documentation Sync

- `docs/displays.md` [Public-Display-API]: `H` and `W` in the table; a section "Sending less" with the head, the order rule, what an `E` means for the sender, when a whole goes, and a worked example of `P`, `W`, a first whole and a part; `--less` among what a server passes. Round 2.
- `docs/design.md` [Design-Decision]: section 5.5, "Sending less" (from a browser: built, with differences and why; the capture agent's half still planned); section 6 (named places, black outside them); 7.2 (values not looked for). Round 1 writes what the engine does, round 2 the rest.
- `README.md` [Public-CLI-API]: `--less` only if the "Commands" section lists the options of `host-process`; checked in round 2.
- `README.md` and `examples/` [Public-Engine-API]: `PushInput.submit` and `Observation` get an optional argument that no example uses. One line in "Using LeafPeek from Python" only if it lists `submit`'s arguments.
- `docs/capabilities/host/process`, `frames/areas-only` (Partial) and `docs/taxonomy/host-process`: round 2.
- Not fired: `docs/compatibility.md` (nothing arrives this way until 6b), `docs/plugins.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `CONTRIBUTING.md`, `AGENTS.md`, the release notes (nobody notices it yet).

## Verification

- **A real browser and upload** cannot be tested here. Part 6b does.
- **Criterion 19** is read by the reviewer from the implement round, against its pass mark.
- **Part 6b's item** needs the changes of the spec's section 12 in its request, and the parent's criteria 38, 39 and 42 changed. The orchestrator does both; this item only names them.

## Criteria and steps

C1: 3, 6. C2: 3, 6. C3: 5, 6. C4: 4, 6. C5: 4, 6. C6: 1. C7: 7. C8: 4, 6. C9: 1, 6. C10: 1, 3, 6. C11: 5, 6. C12: 4. C13: 4. C14: 5. C15: 6. C16: 6. C17: 4. C18: 8. C19: 8. C20: 9.
