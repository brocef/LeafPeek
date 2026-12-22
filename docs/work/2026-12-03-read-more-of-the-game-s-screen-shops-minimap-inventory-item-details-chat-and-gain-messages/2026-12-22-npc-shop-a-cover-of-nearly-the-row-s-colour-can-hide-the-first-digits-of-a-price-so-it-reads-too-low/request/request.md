In the NPC shop, a flat cover of the row's own colour over the start of a price passes as background: "24,500 Mesos" can read "500 Mesos". From a browser's pictures any cover up to 24 off in each channel passes (`NEAR_BACKGROUND`), so strips 20 darker do it too. Seen only in made pictures.

These prices are shown and not recorded, so the harm is small.

**A likely fix:** the lines always begin at one column (all 7,545 names and 7,269 prices read in the real pictures), and `_text` in `leafpeek/builtin/shop.py` does not say where the text begins. Reading a line only when it begins there would close it, as for player shops.

**To look at as well:** the mesos totals (`shop.py`, `inventory.py`) do not check where the number begins either. Not measured.

Origin: the spec of the item of 2026-12-22 on player shops' hidden digits, "Other readers".
