Found in the owner's report -230919 on the Windows PC, 2026-12-22: the name "Crescent Polearm" does not read in its description, while its stats do.

**Probable cause, not proved:** the item's picture is tall and reaches up beside the name's last letters.

**What it costs today:** little in a shop, since the hover still found its row by the numbers alone. Elsewhere the piece has no name.

**Wanted:** the name reads. Also find out which other items have a picture that reaches into the name, since more than this one may be affected.

The report's picture is on the Windows PC. It is a whole picture of the game, so it stays out of the repository.

## Added 2026-12-25

The owner's report `report-item-20261225-175123` (Mac, in the data folder's `reports`) shows the same with "Dark Seraphim", a Cash Shop weapon skin, and proves the cause. The item's picture has a faint glow that reaches above its panel, over the lower rows of the name. The letters "ark S" are a little off white there. The reader takes only exact white, so their last rows are missing and the name gives no text. "eraphim" reads.

Here the whole description is lost, since a box without a name makes `descriptions` unreadable. The code before today's merge does the same.

## Added 2026-12-25: Crescent Polearm has another cause

It is not a glow. The report's name was looked at on the Windows PC, pixel by pixel: the letters are whole and exact white. The tip of the item's picture is drawn solid under them, in the name's last three rows, and two of its pixels are exact white. The reader took those for ink of the name.
