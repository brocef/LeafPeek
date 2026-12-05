# Implement round 1: measuring tolerant reading offline

## What was done

1. `tools/measure_tolerant_reading.py`: simulates NV12 (BT.709 limited range, colour once per 2 × 2 block, lined up
   or one pixel off). It repairs pictures by finding the doubled pixels by brightness, and tries brightness lettering
   for the numbers and level tiles by patching `status_bar` inside the script only.
2. Run on 5 recordings at 2560 × 1440, every fifth frame: 308 pictures with something read.
3. `docs/findings-browser-pictures.md`: the method, the table, what it means, what the other readers test exactly,
   and a conclusion for the owner. It is linked from the epic's `spec/browser-capture-findings.md`.

## Test result

`.venv/bin/pytest -q`, run just now: 575 passed, 4 skipped. The script has no tests of its own. It was checked by
running it, and its phase search by running it on synthetic pictures of 80 and 81 rows. No file in `leafpeek/`
changed for this item.

## What the plan or spec got wrong

- The simulation is kinder than Chrome: lined up, it reads almost everything, where real Chrome pictures read
  nothing. The report now says so first.
- Plan step 2 asked for a pointer from design question 13. The pointer is in the epic's findings, which question 13
  already names, so the design was not changed.

## Rejections answered

None (first round).
