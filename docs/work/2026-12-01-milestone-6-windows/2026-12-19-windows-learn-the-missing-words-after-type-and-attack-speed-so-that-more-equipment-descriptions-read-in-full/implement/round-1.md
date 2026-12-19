# Implement, round 1

## Learned

- 11 letters and one touching pair: `B C G S T l m o p s w` and `ve`. No letter was lost or changed. The set has 29 letters now (18 before).
- Types that read now: Bottom, Bow, Cape, Claw, Gloves, Spear, Top (and Hat, Dagger before). Attack Speed: Slow.
- One witness only, so not learned and read as nothing: Shoes (h), Crossbow (b), Average (A), Fast (F).
- Fits several ways, so not learned: every Outfit, the Shields (Pan Lid, Stolen Fence), the sword Types (Scimitar, Blade of Harmony, Titan), one Attack Speed whose item's name did not read, and the Type of Blue Kitty Hood.

## Result over the 169 pictures

| | Before | Now |
|---|---|---|
| Different descriptions with stats whose box reads in full, of 51 | 10 | 19 |
| Of these, with the name read too, so given to plugins | 8 | 16 |

- The 51 are told apart by their numbers too; the request's count of 48 was not.
- 771 stat lines were read with the old and the new letters: none that read before changed, 51 words are new. In all 205 changed stats the total is the base plus the change.
- By eye, 24 different descriptions were compared with their pictures (these 19, and 5 of the earlier survey), changed stats included: Type, speed, every stat, its base and change, the enhancements left, requirements and jobs. All are right.

## What else stops a description

- **The digit 9 in the requirements** has no picture in the shared set (a known gap of the capability). "90" stops 6 descriptions; Green Sonata, Ivory Shouldermail and Blue China Pants are stopped by it alone. All six show the same shape, so it can be learned from these pictures. Not done here.
- **The 15 names that do not read:** 13 are orange names with "(+N)"; the windows name letters hold no digit and no "+". One has a hyphen (Pink-Flowered Earrings), which is not learned either. One (Dark Guiltian) is touched by the mouse pointer's hand.

## Fixtures

61 value lines and 6 whole descriptions (the reader's exact colours only). Checked by eye: no player's name. The committed lines alone teach exactly the letters written.

## The collection task

`tasks/win-bold12-equipment.yaml` is still needed. It now asks only for what today's pictures do not settle. Outfit and Shield may need lines solved together (2026-12-16-bold12-reads-at-least-9-of-the-surveyed-windows-equipment-descriptions-in-full-once-more-value-lines-are) rather than more pictures.

## Checks

- Related test files: 1285 passed, 115 skipped. With the old letters 4 tests of `tests/test_windows_bold12.py` fail.
- `check-rules leafpeek/`: exit 0. `tcw validate`: only the known errors about `capabilities-start.yaml`.
- Not run: the full suite, since the game is open.
