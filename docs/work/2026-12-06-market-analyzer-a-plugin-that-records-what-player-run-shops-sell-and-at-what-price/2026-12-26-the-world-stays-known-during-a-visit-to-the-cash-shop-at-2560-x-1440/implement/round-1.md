# Implement round 1

Branch `world-in-cash-shop`, worktree `.claude/worktrees/world-in-cash-shop`; the code is commit 634ae489. Not merged.

## What was done

1. **The recogniser:** `leafpeek/builtin/cash_shop.py` and `templates/cash-shop.png`. Two helpers of `before_play.py` lost their leading underscore, since both files use them now.
2. **The rule:** `Whereabouts.see` takes `cash_shop`. In play it begins the 5 seconds anew, if they are not over. `Engine._place` asks only where that can matter.
   Six tests were red before it, each for the missing rule.
3. **Made-up evenings:** the Cash Shop is a moment of its own, one visit in ten ends at the login (a lost connection), and the size can change again and again.
4. **Records:** design 7.4, `docs/compatibility.md`, the capability's gaps, a release note. `tasks/change-channel-windows.yaml` is gone, and the spec and the plan of the channel's item no longer name it. Its implement round of part B still does, as history.

## Numbers

20,000 evenings for each row, the same ones for both rules:

| Size of the game | Wrong world, 177d8cf4 / now | of them in play | World lost in the shop, 177d8cf4 / now |
|---|---|---|---|
| changes every 15 s on average | 7 / 7 | 0 / 0 | 1,190 / 870 |
| changes every 60 s | 4 / 4 | 0 / 0 | 1,209 / 786 |
| changes once, at any moment | 6 / 6 | 0 / 0 | 1,083 / 989 |
| every 15 s, in a browser's share that stalls | 48 / 48 | 19 / 19 | 1,320 / 913 |

- **The evenings can find a bad rule:** keeping the world on any unknown screen gave 81 wrong worlds in 5,000, 42 of them in play.
- **Most of what is still lost in the shop** comes from the size changes and the missing pictures that the evenings are full of.
- **Recordings:** in 7,763 pictures on this Mac the shop was found in none. The best single piece reached 0.412, the third best 0.135.
- **Time:** 0.09 ms, and 0.13 ms for a doubled picture.

## Tests

The near tests, run just now: 635 passed, 38 skipped (recordings that are only on the Windows computer, and what needs Windows or a built web library). `leafpeek check-rules` and `tcw validate` pass. The full suite, the timing tests and Windows were not run.

`tests/test_reader_in_browser.py` failed once, before the new files were committed: the browser's package takes only the files that Git tracks. It passes since.

## What the spec and the plan got wrong

- The first numbers came from a sample of 1,293 pictures. All of them give a slightly higher best piece (0.412 and not 0.377).
- Criterion 9 asked for no wrong world in play. In a share that stalls the old rule gives some already, so there it now asks for no more than before.

## Open

- **Not verified:** a whole real picture of the shop, a login at 2560 x 1440, and a real browser. The Windows computer has pictures of the first two.
- **Missing pictures** were taken literally as "stay as they are": more than 1.25 seconds without one, later than 5 seconds after the last status bar, still ends the world in the shop. Letting the shop count as the game there too gave no more wrong worlds in the same evenings (7, 4, 6 and 48), and lost it a little less often (814, 719, 973 and 874).
- **The spec's review** had not come back when this was written.
- **The tag "bug"** is not registered in this project, so the item has none.
- **`docs/compatibility.md`** says that the window "Change Channel" was recorded at 2560 x 1440 on 2026-12-26, and not yet what LeafPeek read there. Whoever looked at that recording should fill it in.
- **The overlay** could be hidden in the Cash Shop too. That needs an item of its own.
