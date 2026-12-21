---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec, all of the code and the tests. No second reviewer.
- **Full test suite** on the Mac at c7507d9a, with main merged in: 8061 passed, 156 skipped, exit code 0.
- **The Mac's recordings,** read with the old and the new limit: in 7,028 pictures with 563 item lines nothing differs. 26 of the lines have a name that ends a longer one (Snail Shell 18, Dexterity Potion 8). The orchestrator looked at all 26: each is right, with nothing over its beginning. So the fault did not happen there.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Accepted:**

- **A solid window or the pointer** over the beginning of a name can still leave a shorter item: 23 of the made lines, as before. The strict rule against it would lose 298 right lines of 11,160.
- **A scrap that is no item,** such as "eaf", can still be told as an item that is not in the table. It is never counted.
- **One test failed in the related run on Windows,** `test_misbehaving_plugins_do_not_disturb_the_others`, on a loaded computer. It passed alone three times, and it passed in the Mac's full run.

## Acceptance criteria

All met, by the builder's figures: wrong names behind a see-through window went from 21 to 0 in the made lines, no right line is lost, no recorded line changes, and the time is the same.

## Autonomous decisions

- **15 % of the line's strength,** half of what a see-through window leaves. 10 % and 20 % give the same counts.
- **The strict rule for solid windows is not built.** It would lose more right items than it saves wrong ones.
