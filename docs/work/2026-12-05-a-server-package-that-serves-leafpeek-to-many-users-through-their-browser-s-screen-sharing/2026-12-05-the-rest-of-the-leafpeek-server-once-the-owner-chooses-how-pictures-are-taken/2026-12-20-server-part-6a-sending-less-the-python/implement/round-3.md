# Implement, round 3

Branch `server-part-6a`, built on the Windows PC. Steps 5, 6 and 7 of the plan. Steps 8 (the owner's real pictures, on the Mac) and 9 (documents and records) are not begun.

## What was built

1. **Main was merged first** (0b174597). One conflict, in `docs/design.md`; both paragraphs are kept.
2. **Step 5, what to ask for** (385f63e6). `leafpeek/engine/asking.py`: `Asking` holds what `W` says: the size, the scale, the bar, the places and the wish. The time is passed in. The engine tells it
   what it found and lost in each picture; `Engine` and `Host` take it as `asking`.
3. **Step 6, the process** (1618d7ee, e76c960b). `leafpeek host-process --less` takes `H` and writes `W`: the first before any picture is read, the rest before the view, when something changed.
4. **Step 7, the check strip** (9f11d3bd, a commit of its own). `decided_start` in `analysis.py` is the one copy of the decision, used for whole pictures and for the strip. `check_strip` in
   `asking.py` compares. The strip's PNG is checked before the picture is taken. The check takes about 8 ms at 2560 × 1440.

Without `--less` the process has no `Asking`, `H` is an unknown kind as before, and `tests/test_host_process.py` and `tests/test_host_process_server.py` pass unedited.

## Departures from the spec and the plan

- **A strip that disagrees refuses its `H`**, with an `E`. The spec left open whether that picture is read. It is known to be wrong, so it is not. Changed in the spec (sections 3 and 8, criterion 7).
- **`Process(…, asking=None)`** and not `less=False`: the host's engine and the process must share one `Asking`.
- **Handing a picture over and noting that it was taken is one step** (`Asking.still`), since the engine could read it in between. While a full-size picture is unpacked in that step, the engine's report of the one before it waits.
- **A part asked for with an older place does not unname a panel** that a whole has shown elsewhere since.
- **Only the rows above the strip are checked** for what `_spread` measures. Its columns always lie in the strip, since the bar is only looked for in the middle.

## Tests

- Each new test file was seen failing before its code existed; most then failed together, for the missing module. Tests added later, for rules that turned out not to be watched, were seen failing by breaking the rule.
- **Rules broken one at a time:** 28 in `asking.py` for step 5, 16 in `process.py` for step 6, and for step 7 8 in `check_strip`, 5 in `process.py` and 3 in `decided_start`. Fourteen were not noticed at first: thirteen now have a test, and one was code that
  could never matter, which is gone. All were broken again
  where a test was added, and are noticed.
- **Through the process** run once more: criterion 8 with the Market Analyzer's store, 9 for every panel at both sizes, 10 with a verdict drawn for a real description's crops, 12 with 500 pictures.
- **The full run on the Windows PC**, at e76c960b: 10,194 passed, 470 skipped, **1 failed**; the timing tests, in one process: 134 passed, 5 skipped. The failure was `test_no_fixed_sleeps.py`: `tests/test_parts.py`, from step 3, threw away
  the result of a `join`. It is checked now. After that only the files of these steps and those two were run again, not the whole suite.
- `check-rules leafpeek/`: no forbidden names. Nothing under `leafpeek/platform/` and no dependency changed.

## What is left

- Step 8: criterion 19 on the owner's kept share, and the rest of criterion 18's times in a file of their own (`tests/test_parts_timing.py`; the 60 ms for one `H` is tested in `tests/test_host_process_less.py`).
- Step 9: `docs/displays.md` (`H`, `W`, `--less` and the worked example), `docs/design.md` for steps 5 to 7, and the records. No document names `--less` yet.
