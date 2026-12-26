# Descriptions: a name cut at a word by the picture's edge or another window reads as a shorter item

Where the picture's edge or another window hides the end of a description's name, and the cut falls between two words, the rest can be the name of another item. "Pink Bunny Cap" then reads as "Pink Bunny". The description gets that item's name and ID, and nothing says that it was cut.

**Wanted:** such a name is unread, not another item's. A wrong name is worse than none.

**What is known:** `_first_line` (`leafpeek/builtin/descriptions.py`) ends a name at the first 12 empty columns, or where the picture ends. It does not ask whether the description goes on there. The fault is older than the item below. It was seen in drawn names only; no stored picture is known to show it.

**Already done:** the further looks at a name (in near colours, and without a tip under the letters) take no white name where the picture ends within 12 columns after it, or where anything but the box's own colour stands there (`_goes_on`). The first look, in exact colours, does not ask that yet. Asking it there needs a comparison over the stored pictures, since a name can end right against the box's border.

**A near relative:** a glow that takes the later words more than 25 off white cuts a name in the same way ("Orange" of "Orange Striped Trainer") when the first word is exact white.

## Origin

Found in the review of 2026-12-22-descriptions-a-name-does-not-read-where-the-item-s-tall-picture-reaches-up-beside-it-as-with-crescent, 2026-12-25, by drawn names with cuts.

## References

- `leafpeek/builtin/descriptions.py`, `_first_line`, `_name` and `_goes_on`: where a name ends, and the check that the further looks make.
- The implement round 2 of the item above: how many drawn names were cut to a wrong one.
