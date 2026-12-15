# Measurement: NPC-shop rows before and after (2026-12-14, Mac)

`measure.py` (beside this file) was run on every frame of the 77 recordings in `~/LeafPeekData/recordings` (6,841 frames),
once on main before the change (ad4327b) and once with the change (branch b-npcnames), writing its JSON to the session's
scratch folder. NPC shops are open in 744 frames: auto-session-20261204-105026 511, sizes-lg-2026-12-03 125, sweatbottom-shop 108.

Rows read: 7,017 in both runs (counted once per frame), in the same places. Compared row by row on (name, ID):

| Shown (before) | After | ID after | Rows |
|---|---|---|---|
| Return Scroll - Nearest To... | Return Scroll - Nearest Town | none (two IDs, 2030000 and 2030011) | 110 |
| Return Scroll to Forgotten... | Return Scroll to Forgotten Hollow | 2030007 | 26 |
| Dagger Attack Scroll: Grea... | Dagger Attack Scroll: Greater | 2043302 | 14 |

Every one of the 150 shortened rows changed, to these names; no other row changed; no row is left shortened. Each new name
agrees with the row's picture: `pictures.json` names the two Return Scrolls' pictures the same, and the Dagger rows' picture,
cut by `shop.TIER_CUT`, is the Greater tier's.
