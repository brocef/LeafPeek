# Implement, round 1

Built on the Mac, branch `b-npcnames` from main (ad4327b), in an autonomous run.

## What was done, by plan step

1. **Real crops.** `tests/fixtures/tier-icons/npc-own-dagger-greater.png` (199 x 36: auto-session-20261204-105026 frame
   000351, the NPC shop's own row 5, slot, "Dagger Attack Scroll: Grea..." and "1 Mesos"; no player name) and
   `tests/fixtures/tier-icons/inventory-intermediate.png` (36 x 36: capture-20261208-122122 frame 000001, the inventory's Use
   slot at (72, 214), cut as `shop.slot` is). Both checked by eye.
2. **Reader.** `leafpeek/builtin/shop.py`: `TIER_CUT`, `_named`, `_rows` using it, `ShopItem.name`'s comment.
   `tests/test_shop_shortened.py` (15 tests) was written first: 8 failed (the new behaviour), 7 regression guards passed
   (criteria 5, 7, the icon moved or missing), then all passed with the change.
3. **Recording.** `tests/test_shop_recording.py` `STOCK`: "Return Scroll - Nearest Town"; the read count stays 771.
4. **Measurement.** `resources/measure.py` run before (ad4327b) and after: 7,017 rows read in both, the 150 shortened rows
   all named as the spec's table says, no other row changed (`resources/measurement.md`).
5. **Records.** `docs/design.md` (NPC shop line in 6.5; the tier sentence in section 11), `docs/items.md` ("The pictures of
   the scroll tiers"), `docs/capabilities/reading/shops/description.md` and its `tcw-capability.yaml` Gaps (Lesser and Chaos
   not seen at the NPC cut). The project's guide has no Documentation Sync section; nothing else names the NPC shop's lookup.

`leafpeek/tables/` is unchanged (no table file, no `items.py`).

## Test results (run just now)

- `tests/test_shop_shortened.py tests/test_shop_recording.py`: 19 passed.
- `tests/test_shop.py tests/test_shop_covers.py tests/test_shop_shortened.py`: 116 passed.
- Full suite: 3209 passed, 46 skipped (13 min 27 s, under the load of other builders), exit 0.
- `leafpeek check-rules leafpeek/` (PYTHONPATH set to the worktree): exit 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- The spec's criterion 7 example "Return Scroll to ..." and a first try "Return Scroll to El..." are not readable texts
  (the second is refused as a word that could hold a capital I or a small l); the test uses "Return Scroll to..." (ten names).
- The measurement script had to live in the item's `resources/` folder (`tcw validate` refuses other files there).
- Otherwise none found: the design was built as written.

## Records changed

`docs/design.md`, `docs/items.md`, `docs/capabilities/reading/shops/{description.md,tcw-capability.yaml}`; this item's
request, spec, plan, `capabilities.yaml`, QA plan comment and `resources/`.

## Rejections answered

None (first round). The adversarial spec reviewer's notes are answered in the spec's last section.

## Autonomous decisions

- Read the request as the owner's, from the item and its comment; the owner was not asked.
- `ShopItem.name` becomes the full name for a named shortened row, as the player shop gives, with no field for the shown
  text (no consumer needs it).
- On the player's side, `items.identify` within the tab's category first, then `items.shown_anywhere` with the picture,
  whose name must be in the tab's category; on the stock side `shown_anywhere` alone.
- The tier icons are reused through a shifted cut (`TIER_CUT`), not new NPC fingerprints in `tier-icons.json`, to leave the
  table files alone; Lesser and Chaos are expected, not seen, and fail safe.
- Committed two real crops (an NPC row and an inventory slot) as evidence; neither shows a player.
- Kept the measurement script and its summary in the item's `resources/` (reviewer's point on repeatability).

## For the orchestrator

- The capital-I item for NPC shops (b-capitali's request) can decide a row's text by the item table before `_named`:
  this change takes the text as `_line` gives it (after `with_capital_i`) and does not touch that path.

- The item-table refresh runs at the same time. Whichever of the two merges second should re-run
  `tests/test_shop_shortened.py`, `tests/test_shop_recording.py` and `resources/measure.py`: a new name that begins like
  one of the three measured names would leave that row shortened again (safe, but the expectations would change).
- Seen in passing, not this item's: the owner's learned pictures (`~/LeafPeekData/items/seen.json`) name the Greater
  scroll's inventory picture `405f01a9636901f0` "Blackbull's Deed to the Land". Either the deed shares that picture or the
  learner named it wrongly; worth a look by whoever owns learning.
