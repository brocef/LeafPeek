# Spec: the verdict on a hovered item waits for two pictures

## Capability changes

None. `plugins/market-analyzer` says what the verdict shows, not how long it waits.

## Problem

A description follows the mouse one picture late (design, the section on learning the `bold14` letters). So the verdict was meant to wait until two
pictures pair the same description with the same row. `Analyzer._verdict` (`leafpeek/plugins/market_analyzer/main.py`) compared with the last
drawing instead.

The host sends its state every 0.1 seconds (`INTERVAL`, `leafpeek/host/host.py:29`) and takes 4 pictures a second (`RATE`,
`leafpeek/engine/inputs.py:21`). So one picture is usually drawn two or three times and confirmed itself. A click or typing draws it again too.

## Goals

- The verdict appears only when two pictures in a row pair the same description with the same row.
- Once shown, it stays in every further drawing of that picture, and after a click.

## Non-goals

- The shop of the player's own, done in the item before this one.
- Telling a picture that was sent again from a new one that looks the same. Plugins are not told.
- Any change to `leafpeek/platform/`, the host or what plugins are sent.

## Design

`_hover` keeps the pairing of the last drawing, and the two `read_at` times, the description's and the shop's, of the first picture that paired
them so. The verdict is drawn when the pairing is the same and both times differ from those.

**Why `read_at`, and why both:**

- The pairing needs both values: the description says what is under the mouse, and the shop says which row is there and what it costs. If only
  one of them were new, the other would be the first picture's, and would confirm itself.
- Both values are accepted at once (`ValueDefinition(..., announced=False)`, with nothing held back), so each one's `read_at` is the time of its
  picture. While both are visible, both come from the newest picture, so today the two times are always equal. Asking for both costs nothing and
  does not rest on that.
- `picture_time` is None from an older LeafPeek, and can be the last picture's beside the new one's values (`leafpeek/host/host.py:356`).

**Why the first picture's times are kept, not the last drawing's:** with the last drawing's, the second drawing of the second picture would
find nothing new, and the verdict would go out again.

**What still ends the wait,** as before:

- Every early return in `rows` and `_verdict` (no shop, no seller, the player's own shop, labels turned off, no description, no stats, a box
  at the picture's edge) drops `_hover`. A pairing from before such a drawing says nothing about the mouse now.
- A drawing that pairs the description with another row, or with none, begins the wait again with its own picture.

## Acceptance criteria

1. Through `Plugin.receive`: one picture followed three times by a click, typed text, a table page or the same state gives no verdict in any drawing.
   The same holds with `picture_time` None.
2. A second picture that pairs the same gives the verdict in its first drawing, and in every drawing after it, whatever causes the drawing.
3. The mouse moves to another row that sells an item of the same name, and one picture still holds the first item's description. No
   drawing gives a verdict at the other row until two pictures pair its own description with it.
4. With only the shop or only the description read again, there is no verdict.
5. A picture between two alike, with no description, no shop, or the mouse on another row, begins the wait again.

## Risks

- The verdict appears about a quarter of a second after the mouse comes to rest, where it was about a tenth.
- The host reads the areas just before the values (`leafpeek/host/host.py:351`), so a message can hold a new picture's values with the last one's
  areas. A pairing made from such a message differs from the next one's, which begins the wait again. If it equals the last picture's, one
  drawing can still show the verdict already shown, at the row it was shown for. That is as before.

## QA plan (for the orchestrator to post)

QA plan

- In another player's shop, rest the mouse on the empty right part of a scrolled item's row. Expected: the verdict appears below the
  description within about half a second, and does not flicker while the mouse rests or after a click in the Market Analyzer's panel.
- Move the mouse to another scrolled item. Expected: the first item's verdict goes, and the new one comes with the new item's price.
- Needs: a shop that sells scrolled equipment whose scrolls have prices recorded.
- Not tested: the late description itself in the real game, since it lasts for one picture.
