# Implement, round 3: 14 more letters from pictures and samples already kept

On the Windows PC, 2026-12-22. The learner and the readers are unchanged; only what they were given is new.

## What was read

- 1,888 exact Windows pictures: `browser-check/player-shops-20261219` (`-own.png`), `debug/`, `recordings/` and `tasks/` (of a recording with 60 frames or more, every fifth frame).
- The 188 samples kept in play in `samples/bold12/`, all from 2026-12-21.

Since names with a "(+N)" read (2026-12-19), more descriptions name their own Type. That settled the words that fitted several ways.

## Learned

- 14 letters: `- A E O P W b d f h i n u x`. The set has 43 letters now (29 before), besides the pair `ve` and the space. `b` and `x` come only from the samples: a second Crossbow (Heckler) and a one-handed axe (Green Paint Brush).
- No letter was lost and no letter's ink changed. The space after `0 9 w` is one column wider than guessed before: their spacing was marked predicted, and is measured now.
- Every Type of the game reads. Of the speeds, Average and Slow read; Fast, Very Fast and Very Slow do not (F, V, y).

## Before and after, on the 1,888 pictures

| | Before | Now |
|---|---|---|
| Different pieces read in full, name included | 23 of 66 | 53 of 67 |
| Pictures that give at least one of them | 42 | 125 |
| Stat lines read, of 951 | 797 | 934 |
| Descriptions that give a Type | 62 | 178 |
| Names read | 326 | 326 |

- **Wrong or changed: none.** Every value that read before reads the same. All 253 changed stats whose base and change read add up. Every word or total agrees with its label from the tables, where it has one.
- By eye: the words of all 68 Type and speed samples, the Type and speed of 24 descriptions, and every value of the six new whole descriptions.
- Of the 14 pieces not read in full, 10 are weapons with the speed Fast or Very Fast, and 4 have a name that does not read.

## Fixtures and tests

- 114 more value lines (white ink only): one of each new number, and one per item for words. Alone, the committed lines teach exactly the overlay.
- Six more whole descriptions (`29.png` to `34.png`), the reader's exact colours only: Ascetic Path (+1), Pan Lid, Blade of Harmony, Cat's Eye (+4), Maroon Jangoon Shoes (+3), and Steel Slain, which must stay unread (speed Fast). No player's or seller's name.
- The tests were changed first and failed. `READ_IN_FULL` gains 11 names; `ONE_WITNESS` is only Fast.
- **A wrong expectation was corrected:** `01.png` (Sapphire Fitted Mail) said 80 STR. The picture shows 60, and so does another one from the shops. Nothing compared it while the description did not read.
- Two sample tests used Blue Calaf as a description that does not read; it reads now, so they use Iron Truncheon. The shoes in one of them also get an unreadable Type, as its case needs.

## What is left: F, V and y

**More pictures alone will not teach them.** I put a made "Very Slow" line beside the real "Fast" and "Very Fast" ones: nothing new was learned.

- F needs a second text, which only "Very Fast" has. But that line also fits "Fast", with a very wide F that swallows "Very F".
- That wide F contradicts the F of the line "Fast", which is already taken. If a grouping that contradicts a taken line did not count, "Very Fast" would fit exactly one way, and F would be learned from today's pictures. Claws and other Fast weapons would then read.
- V and y would still need a Very Slow weapon.

This is a rule of the learner, so it is not changed here. It is what `2026-12-16-bold12-reads-at-least-9-of-the-surveyed-windows-equipment-descriptions-in-full-once-more-value-lines-are` asks about. Its goal, 9 of the 19 surveyed descriptions, is reached.

## Not done

- The 495 pictures from Chrome that docs/compatibility.md counts are not on this PC, so its numbers there were not measured again.
- `tasks/win-item-descriptions.yaml` no longer asks for a Staff, a Crossbow or an axe.
- The q of Aquamarine is kept in the data folder for the item about Z, Y, Q, j and q: `recordings/crops/2026-12-22-letter-q/`.

## Checks

On Windows, based on main 5c4fedbb: `tools/test.py` exit 0 (10507 passed, 480 skipped, 2 warnings in 579.36s (0:09:39);139 passed, 5 skipped, 10986 deselected in 48.50s); `check-rules leafpeek/` exit 0; `tcw validate` 0 errors.
