# Descriptions: the end of the reader's own area is not the picture's edge

The descriptions reader looks at an area 480 columns wide. `_box_touches_edge` takes the area's right end for the picture's edge, also where the picture goes on.

- A worn item's box ends at column 468 of that area, and the limit is 472. Four columns of scenery in the box's colour beside it, level with the name's top row, are enough to call it "at the edge".
- Since 2026-12-19 the hovered description takes this over from the worn item's box beside it, so the Market Analyzer gives no verdict. It is never a wrong one.
- A hovered box alone would need 242 such columns.

**Wanted:** the area's end counts as the picture's edge only where the area was cut there. The same for its lower end.

Two smaller things in the same code:

- **The two values can disagree.** With the stats read and the word after "Type" unread, `equipment_numbers` knows the box's width and `descriptions` does not. Beside tall scenery in the box's colour `at_edge` is then True
  in `descriptions` and False in `equipment_numbers`. Both should say the same. No plugin is harmed today.
- **A docstring** of `_box_touches_edge` says that a box whose stats are read is exactly as wide as the white line, but the code still takes the larger measured width. Either the words or the code is wrong.

## Origin

The review of the combined difference of five changes to `leafpeek/builtin/descriptions.py`, all merged on 2026-12-19. The first two were confirmed on made pictures. In the 180 real pairs that the newest change marks as at the
edge, the whole picture says the same, so no real picture shows the fault.

## References

- 2026-12-14-market-analyzer-a-worn-item-s-taller-description-can-push-both-boxes-up-together: the hovered box takes over what the worn item's box says.
- 2026-12-19-descriptions-at-edge-can-say-*: how a box's edge is measured under the pointer's hand.
