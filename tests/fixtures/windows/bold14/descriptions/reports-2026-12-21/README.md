# Description boxes from the owner's reports (Windows)

Four item descriptions that LeafPeek did not read, from the owner's "unrecognized item" reports on Windows, each hovering a
row of another player's shop. Every crop is 1:1 from the report's frame. Places are in the crop's pixels: x, y, width, height.

## cromi-plus-5-report-155446.png

- **From:** `report-item-20261221-155446`, frame `000001.png`, 2560 × 1440, scale 2; cut at x 1110, y 615 of the frame, 548 × 525.
- **The box:** about (40, 40, 468, 445): about 40 pixels of the picture on every side, so the box finder has to find it. The
  pointer's hand is above its top left corner, and the box ends about 340 pixels above the frame's bottom.
- **What it says:** "Cromi (+5)" in orange; REQ LEV 50, REQ STR 0, REQ DEX 0, REQ INT 100 (red), REQ LUK 40, REQ FAM 0; the job
  row with MAGICIAN lit; Type: Wand; Attack Speed: Average; Weapon Attack: +56 (58 -2), the "-2" in pink; Magic Attack: +106
  (83 +23); Remaining Enhancements: 0.
- **What main reads (db58dd19):** no box. `descriptions` is empty, and `equipment_numbers` gives place (0, 0, 0, 14), `at_edge`
  True, everything else empty.
- **For:** `2026-12-21-windows-descriptions-read-the-name-of-an-improved-item-whose-n-is-a-number-not-learned-yet-starting-with-5`.
  It is also the case noted on the item about a description box the game moves up near the screen's bottom.
- **Blurred:** two players' name tags below the box's lower right corner, with a box blur from (450, 468) to the crop's corner.
  That blur also covers the box's last few pixels there.

## zard-plus-5-report-154800.png

- **From:** `report-item-20261221-154800`, frame `000001.png`, 2560 × 1440, scale 2; cut at x 1138, y 658 of the frame, 490 × 432.
  The report's frame was deleted after this crop was cut, so only this crop exists. Its margin is about 10 pixels on every side
  but the bottom, not 40.
- **The box:** about (10, 10, 467, 417). The pointer's hand is at its top left corner.
- **What it says:** "Zard (+5)" in orange; REQ LEV 40, REQ STR 85 (red), REQ DEX 40 (red), REQ INT 0, REQ LUK 0, REQ FAM 0; the job
  row with WARRIOR lit; Type: Two-handed Sword; Attack Speed: Fast; Weapon Attack: +74 (60 +14); Remaining Enhancements: 0.
- **What main read (e8fd7675, when the report was made; the same on db58dd19 and on `windows-descriptions` at c08f4a77, read from
  this crop pasted back at its place into a 2560 × 1440 frame of the same session):** `descriptions` unreadable; `equipment_numbers`
  read Weapon Attack 74 (14 added) and 0 enhancements, but no name, at place (0, 0, 224, 190). The "Z" is on the windows bold14
  letters' `left_out` list. Its name line alone, as the reader sees it, is `../../zard-5.png`.
- **For:** `2026-12-21-windows-descriptions-read-the-name-of-an-improved-item-whose-n-is-a-number-not-learned-yet-starting-with-5`.
- **Blurred:** nothing. No player's name is inside.

## black-red-lined-shoes-maker-line-report-153829.png

- **From:** `report-item-20261221-153829`, frame `000001.png`, 2560 × 1440, scale 2; cut at x 1125, y 648 of the frame, 495 × 547.
  The report's frame was deleted after this crop was cut, so only this crop exists. Its margin is about 11 pixels on the left
  and top, not 40.
- **The box:** about (11, 10, 471, 530). Its bottom edge is near the crop's bottom.
- **What it says:** the maker's line, a player's name with "'s", in orange (blurred); "Black Red-Lined Shoes"; REQ LEV 40,
  REQ STR 0, REQ DEX 30 (red), REQ INT 0, REQ LUK 70, REQ FAM 0; the job row with THIEF lit; Type: Shoes; DEX: +2; Weapon Def.:
  +22; Evasion: +4; Jump: +2; Remaining Enhancements: 4.
- **What main read (e8fd7675, when the report was made):** `descriptions` unreadable; `equipment_numbers` read the stats
  (DEX 2, Weapon Def. 22, Evasion 4, Jump 2, enhancements 4, none added) but no name, at place (0, 0, 224, 222).
- **For:** `2026-12-21-windows-descriptions-read-an-item-whose-description-starts-with-the-maker-s-line-name-s-in-orange-above-its`.
- **Blurred:** the maker's line across the box's width (a Gaussian blur over the whole line, so the name cannot be read; its
  place and orange colour still show). Also two players' name tags that show through the box's lower left, about
  (0, 432, 275, 80). That blur covers the box's own text there too: the left part of "Evasion: +4", "Jump: +2" and
  "Remaining Enhancements:" cannot be read in this crop. Its top, from the maker's line down to "Weapon Def.: +22", is whole,
  so it serves the maker's-line question but not a test of the whole description's stats.

## one-handed-axe-attack-scroll-1366-report-081802.png

- **From:** `report-item-20261214-081802`, frame `000001.png`, 1366 × 768, scale 1; cut at x 334, y 406 of the frame, 342 × 124.
  The report's frame was deleted after this crop was cut, so only this crop exists, with only a few pixels around the box.
- **The box:** about (4, 4, 332, 116), nearly the whole crop.
- **What it says:** "One-Handed Axe Attack Scroll: Intermediate" in white bold, ending at the box's right border; the scroll's
  picture; "Improves Weapon Attack on", "one-handed axes.", "Success rate: 60%, Weapon Attack", "+2". There is no stats block.
- **What main read (0cd1606c, read again from the frame before it was deleted):** no box. `descriptions` is empty, and
  `equipment_numbers` gives place (0, 0, 0, 14), `at_edge` True, everything else empty. The shop row itself read.
- **For:** `2026-12-21-windows-descriptions-find-a-use-item-s-description-a-scroll-no-stats-block-at-1366-768-whose-bold-name`.
- **Blurred:** nothing. No player's name is inside.
