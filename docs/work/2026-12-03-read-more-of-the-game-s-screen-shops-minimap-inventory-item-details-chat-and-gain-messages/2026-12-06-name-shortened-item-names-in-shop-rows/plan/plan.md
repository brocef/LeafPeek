# Plan: Name shortened item names in NPC shop rows

Each step leaves the suite passing. Tests are written first and seen to fail.

## 1. Real crops (criterion 3)

Create, with a scratch script that reads the owner's recordings in place and writes only into the worktree:

- `tests/fixtures/tier-icons/npc-own-dagger-greater.png`: auto-session-20261204-105026 frame 000351, the NPC shop's own
  row 5 (index 4): `shop.slot` and the row's text, from the row's corner, 36 pixels high and to the row's end
  (`ShopItem.place`), so the slot and "Dagger Attack Scroll: Grea..." with its price. No player name is in it (checked by eye).
- `tests/fixtures/tier-icons/inventory-intermediate.png`: capture-20261208-122122, the inventory slot whose picture at the
  shifted cut is the Intermediate crop: 36 x 36 from 2 pixels above and left of the slot's place, as `shop.slot` is cut.

Write `tests/test_shop_shortened.py` with criterion 3: `slots.fingerprint(crop[TIER_CUT])` gives the Greater
(`300c00f90de4636f`) and Intermediate (`3cb8aa807af1b781`) fingerprints. Red until step 2 (no `TIER_CUT`).

Done when: both crops exist, are checked by eye, and the test fails for the missing name only.

## 2. The reader (criteria 1, 2, 5, 7)

Tests first in `tests/test_shop_shortened.py`, on made pictures built with `tests/test_shop.py`'s helpers (`empty_shop`,
`write`, `read`; imported from it):

- criterion 1: stock "Return Scroll - Nearest To..." gives "Return Scroll - Nearest Town", id None; own (tab forced to
  "use" by monkeypatching `_own_tab`) "Return Scroll to Forgotten..." gives the full name and 2030007;
- criterion 2: own "Dagger Attack Scroll:..." with each tier crop of `leafpeek/tables/tier-icons` pasted into the slot at
  rows 6-21, columns 12-29 gives that tier's name and ID (looked up with `items.named`); no icon, or the icon one pixel
  right or down, gives the shown text and None;
- criterion 3 through the reader: the real Dagger row crop pasted into an empty shop's own row 0 on the use tab reads
  "Dagger Attack Scroll: Greater", 2043302;
- criterion 5: tab "etc", "Return Scroll to Forgotten..." keeps its text, None;
- criterion 7: stock "Return Scroll to ..." keeps its text, None.

Then change `leafpeek/builtin/shop.py` as the spec's Design says: `TIER_CUT`, `_named`, `_rows` using it, `ShopItem.name`'s
comment, the module docstring's last line if needed.

Done when: the new tests pass and `tests/test_shop.py`, `tests/test_shop_covers.py`, `tests/test_windows_fonts.py` pass.

## 3. The recording (criterion 4)

`tests/test_shop_recording.py`: `STOCK`'s "Return Scroll - Nearest To..." becomes "Return Scroll - Nearest Town".

Done when: that file passes (it reads the owner's recordings; skipped without them) with `read == 771`.

## 4. Measurement again (criterion 8)

Copy the measurement script into the item folder as `resources/measure.py` (reads the owner's recordings, writes its JSON where it is
told). Run it on the change's parent commit (in a scratch worktree) and on the change, compare row by row, and write the
summary to `resources/measurement.md`: only the 150 shortened rows change, to the spec's names and IDs.

## 5. Records (Documentation Sync)

The project's guide has no Documentation Sync section; `CLAUDE.md` asks that `docs/design.md` stays up to date. Change:

- `docs/design.md` section 6.5, NPC shop line: a shortened name is given in full when the tables leave one name, a scroll's
  tier by its picture; section 11's tier sentence: the NPC shop too.
- `docs/items.md`, "The pictures of the scroll tiers": the NPC shop names such rows too, with the shifted cut and its evidence
  (Greater and Intermediate seen).
- `docs/capabilities/reading/shops/description.md`: the ID is none when a shortened name could be several items, not when it
  is shortened; full names for shortened rows. Gaps in `tcw-capability.yaml`: Lesser and Chaos scrolls' NPC pictures not seen.

## Verification

- Full suite, `leafpeek check-rules leafpeek/`, `tcw validate`.
- What tests cannot check: Lesser and Chaos tiers at the NPC cut on real pixels (none recorded); qa scenario 3 covers it.
