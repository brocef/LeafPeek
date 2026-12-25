# Implement round 3

This answers the review of round 2, which came as a message and not as a review round. Branch and worktree: `report-pictures`, `.claude/worktrees/report-pictures`. Nothing was deployed or pushed, and nothing touched the live site or its database.

## What was done

0. **`read-needed-small` is merged.** Its criterion 13 has a test: what may be shown is the same with the Market Analyzer on and off, and the shop is not read when it is off.
1. **No name in the covered picture.** The rule is turned round (`leafpeek/host/plain_view.py`): a piece is shown only when its own pixels prove that nothing lies over it. The proof for each piece stands in `docs/design.md`, section 12.5.
2. **Pictures go after 25 days,** so that the 28 hold when two daily looks fail.
3. **The old paragraphs** in the web app's design document are gone.
4. **`docs/privacy.md`** names the two exceptions to the 28 days.
5. **A report has one picture.** The report's row remembers it (`had_picture`, migration 0005), and the page says so before a player deletes a picture. The notice names what is kept.
6. **Whose report it is** and whether it may have a picture is asked before the file is unpacked.
7. **Small ones:**
   - The operator's command says how many old pictures it deleted, and how many of them a daily look should have found.
   - `official-site.md` says what a rollback needs.
   - While a player chooses another frame in the place of one that is there, the report waits, and the page offers to keep the first.

## How point 1 was tried

- **Made-up overlaps:** 5,896 with the final code, at places drawn by chance, in three rounds. 20 kinds of windows and plates with names lay over all panels, over four of the owner's real panels, and over windows cut by the picture's edge; sent as from both systems, at both sizes.
- **What was left:** in 2 of them a name of a made-up kind that no window of the game known to us has: letters without a border, on a row's exact colour, just where the row has its text. In the other 5,894 no pixel.
- **The review's case:** 384 places at double size from Windows. The old rule left names in all of them, the new one in none. A test holds three places in all ways of sending; with the old rule it fails.
- **The owner's pictures** (read only, no name kept): 545 of Chrome's and 354 made of captures, in both systems' ways. No name reads in a covered picture, and no value reads differently.

**What the covered picture loses,** of what reads in the whole one:

| Piece | Chrome's pictures | Captures, normal and double size |
|---|---|---|
| Rows of a player's shop | 438 of 1,701 | none of 108 |
| Slots of the inventory | 59 of 3,400 | 60 of 824 |
| The player's own rows in the game's shop | 3 of 96 | none |
| Mesos, HP, tab, scroll bar | 1 to 3 each | none |

- **Rows:** 332 lie below a description, the mouse, or a name that is covered. Of the other 106 we looked at 36: about two thirds lie below another window. The rest are in plain view, and their item's picture reaches far over the border: wings, a staff, a scythe.
- **Slots:** 59 lie below a description or the mouse. Of the other 60, nearly all of the 15 that we looked at are in plain view, with an item that reaches over the border: two scrolls and a glowing crystal.
- **So a few items are covered although nothing lies over them.** Allowing more would let a name's plate through.

## Tests, run on the final code

| Command | Result |
|---|---|
| `pytest -n 3 -rs` on 11 files near the change, with the owner's pictures | 941 passed, 34 skipped |
| `npm test` at the root | 1,048 and 14 passed |
| `npm test` in `official-web-app` | 874 passed |
| Its project `browser`, whole | 118 passed |
| Its project `build` | 102 passed |
| Its project `database`, 11 files near the change | 225 passed |
| `check-rules leafpeek/`, `tcw validate` | nothing found; 0 errors, 0 warnings |

33 of the 34 are tests for recordings of the other system or way, and one is for Windows alone. **Not run:** the full Python suite, the other files of `database`, and anything on Windows.

**Seen failing without the change:** the review's case, criterion 13's test, the pieces below a description, the waiting report, the one picture, the 25 days, the count, and the check before unpacking. The overlaps in `tests/test_plain_view.py` ask `plain_view.py` itself, which the old rule does not have.

## What the spec and the earlier rounds got wrong

- "The covered picture does not show it" and "never in the covered one" were untrue. Both are corrected where they stand.
- "Over a player's shop it stays covered": only parts do, and names beside it can be missed in a frame. The page says that now.
- 26 days did not hold the 28 when two looks fail, since a picture can be due just after a look.
- Leaving a picture out could come before the picture itself, which was then kept. The report's mark ends that too.

## Records

Changed: the capabilities `feedback` and `read-feedback`, the release note, the spec's last section, `docs/design.md`, `docs/privacy.md`, and the web app's `design.md` and `official-site.md`. The browser tests' made picture `game.png` has the borders that the game draws. No package was added, and nothing changed in `web/library/src/share/` or `leafpeek/platform/`.
