# Plan: server part 6a, sending less, the Python half

Each step begins with tests that fail for lack of the thing, and ends with those tests and the files' older tests passing. "C3" is criterion 3 of the spec.
Pictures in tests are generated (`tests/chrome_like.py`, `tests/test_status_bar.py`'s `frame_with` and `doubled_over_a_map`, and the shop and inventory fixtures already in `tests/fixtures/`).

**Size:** about 700 lines of code and 1,000 of tests. **Too large for one round: cut it after step 5.** Round 1 (steps 1 to 5) is the engine and `leafpeek/frames`; nothing sends parts yet, so it can be
merged alone. Round 2 (steps 6 to 10) is what to ask for, the host process, the strip and the documents.

## Round 1: the engine takes parts

1. **Read a halved picture whose start is told.** `leafpeek/engine/analysis.py`, `tests/test_parts_reading.py` (new).
   - Tests first: C6. For each start and system, `analyse(rebuilt, …, parts=Parts(start, exact, None))` against `analyse(full, …)`; a rebuilt picture with start (0, 0) keeps `exact` false though it passes `_scale`.
   - Add the frozen dataclass `Parts(start, exact, current)` to `analysis.py`; `analyse` and `_analyse` take `parts=None`. With a start: no `_scale`, no `_doubled`; the interface is `pixels[down::2, across::2]` cut to whole blocks.
   - The rebuild is a helper in the test until step 3.

2. **Read only current places.** The same files.
   - Tests first: the reader half of C9 and C10: a reader outside the current places does not run and is in the returned set of unread readers; one that looks beyond its area sees black; one across two current places does not run; panels are still found by
     what lies outside (the gain messages' `_right_edge` in a 16:10 picture on a 16:9 screen).
   - `analyse` gives the names not read through a set passed in, as `areas` is, so that its return value stays. The black copy is made only when `current` is given.

3. **Hold, lay and rebuild.** `leafpeek/frames/parts.py` (new), `tests/test_parts.py` (new).
   - Tests first: rebuild and halve back for 3 sizes and 4 starts; a difference and a plain area give the same; an `A` with one bad area leaves the held picture as it was (C2, first half); the checks of section 4 as a table of cases against functions (C1, C3).
   - `Held` with `whole(pixels)`, `halved(head, png)`, `areas(head, pngs, asked)`, each giving the rebuilt pixels and `Parts`, or raising `Refused` with a sentence. `Refused.harmless` marks a repeated `frame` and an `H` not asked for.
   - The unpacking check of `decode_png` (`leafpeek/engine/inputs.py:28`) gets an expected size; `inputs.py` imports `frames`, never the other way round, so the function moves to `leafpeek/frames/parts.py` and `inputs.py` keeps its name by import.

4. **Values that were not looked for stay.** `leafpeek/engine/state.py`, `tests/test_parts_state.py` (new).
   - Tests first: with `unseen` names, value, `read_at` and `visible` stay; nothing held is confirmed or dropped; no gap begins before 1 second; a name read as none is not visible, as today.
   - `GameState.observe(…, unseen=frozenset())`: `_visible` is what was read, with the unseen names that were visible before.

5. **Parts through the input and the engine.** `leafpeek/engine/inputs.py`, `leafpeek/engine/loop.py`, `tests/test_parts_engine.py` (new).
   - Tests first: C4's engine half, C11 with a stopped engine and five pictures, C12, C5's events; then **C8** with a sender in `tests/parts_sender.py` (new) that is given its areas by the test for now.
   - `Observation.parts` and `PushInput.submit(…, parts=None)`, carried in the queue; `Engine.process` passes them to `analyse`, passes the unread names to `observe`, and keeps the last `ReadArea` of a reader that did not run.
   - C16: run the engine's, status bar's, inventory's, shops', minimap's, descriptions' and gain messages' test files, unedited.

## Round 2: the host process asks and takes

6. **What to ask for.** `leafpeek/engine/asking.py` (new), `tests/test_asking.py` (new).
   - Tests first: C13 and C14 on the class alone, with the time passed in: areas on the grid, 16 at most, the wishes and their order, the waits of 10, 20, 40 and 60 seconds, once in 2 seconds for lost panels.
   - `Asking.seen(areas, unread, parts, size, now)` after each observation, `refused()`, `disagreed()`, `taken(how)`, `current()` (what `W` says) and `named(number)` (the last 8). A lock: the engine's thread writes, the process's threads read.
   - `Engine(asking=None)` calls `seen` at the end of `process`; `Host(…, asking=None)` passes it on.

7. **`--areas`, `H`, `A` and `W`.** `leafpeek/host/process.py`, `tests/test_host_process_areas.py` (new).
   - Tests first: C15, then C1 to C5 through `Process.handle`, and one session with a real process.
   - `Process(…, areas=False)` holds a `Held` and an `Asking`. `self._last` becomes the last pixels with their `Parts`; every refusal that is not harmless empties it. `views` writes `W` before the view when its content changed.
   - The sender of step 5 now follows `W`; C8 and C9 run once more through the process, C8 with the Market Analyzer's store.

8. **The check strip.** `leafpeek/engine/asking.py` (its place), `leafpeek/engine/analysis.py` (one function, `decided_start(pixels, panel)`, which `_analyse` uses too, so that there is one copy of the decision), `process.py`, `tests/test_check_strip.py` (new).
   - Tests first: C7, a right strip at each start, and `decided_start` equal to `_analyse`'s start on the pictures of step 1.
   - This changes code every picture passes through, so it has a commit of its own.

9. **Limits and the real frames.** `tests/test_parts_timing.py` (new, with the timing tests), a script in the scratch folder.
   - C17; then C18, with two processes, about a minute. Its numbers go in the implement round. Nothing cut from the frames is kept.

10. **Records and documents.** The block below; C19.

## Documentation Sync

- `docs/displays.md` [Public-Display-API]: `H`, `A`, `W` in the table; a section "Sending less" with the heads, the order rule, what each `E` means for the sender, and a worked example of one `P`, `W`, `H`, `A`; `--areas` among what a server passes. Round 2.
- `docs/design.md` [Design-Decision]: section 5.5, "Sending less" (from a browser: built, with differences and why; the capture agent's half still planned); section 6 (current places); 7.2 (values not looked for). Round 1 writes what the engine does, round 2 the rest.
- `README.md` [Public-CLI-API]: `--areas` only if the "Commands" section lists the options of `host-process`; checked in round 2.
- `README.md` and `examples/` [Public-Engine-API]: `PushInput.submit` and `Observation` get an optional argument that no example uses. One line in "Using LeafPeek from Python" only if it lists `submit`'s arguments.
- `docs/capabilities/host/process`, `frames/areas-only` (Partial) and `docs/taxonomy/host-process`: round 2.
- Not fired: `docs/compatibility.md` (nothing arrives this way until 6b), `docs/plugins.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `CONTRIBUTING.md`, `AGENTS.md`, the release notes (nobody notices it yet).

## Verification

- **Chrome's PNG sizes** cannot be tested here. Part 6b measures them; if the Claude browser is connected earlier, the script of C18 can write its difference pictures for Chrome to encode, on this computer only.
- **Criterion 18** is read by the reviewer from the implement round.
- **Part 6b's item** needs the changes of the spec's section 12 in its request. The orchestrator adds them; this item only names them.

## Criteria and steps

C1: 3, 7. C2: 3, 7. C3: 3, 7. C4: 5, 7. C5: 5, 7. C6: 1. C7: 8. C8: 5, 7. C9: 2, 7. C10: 2, 6. C11: 5. C12: 5. C13: 6. C14: 6, 7. C15: 7. C16: 5. C17: 9. C18: 9. C19: 10.
