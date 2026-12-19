# Spec: one picture of the player's own shop is taken in once

## Capability changes

None. `plugins/market-analyzer` already says that in the player's own shop a row or a change counts only once two pictures in a row read it the
same. The code did not keep to that, and now it does.

## Problem

`Analyzer.step` (`leafpeek/plugins/market_analyzer/main.py`) hands the shop to `Visits.see` at every drawing, and `Visits.see` takes each call
for a new picture. So one misread picture can confirm itself: it cuts the visit, records a sale that did not happen, or keeps a misread row.

The three open questions, answered from the code:

**1. Can the host send one picture's state twice without a click? Yes, in ordinary play.**

- The host sends its state at every step, at least every 0.1 seconds (`INTERVAL`, `leafpeek/host/host.py:29`; `Plugins.step`,
  `leafpeek/host/plugins.py:778`), and at once after anything done at a display.
- It takes 4 pictures a second (`RATE`, `leafpeek/engine/inputs.py:21`). So most pictures are drawn two or three times with no click at all.
  The fault is therefore wider than the request says.
- The browser share also sends its last picture again, about once a second. Such a picture gets a new time, for the values and for
  `picture_time` (`GameState.observe`, `leafpeek/engine/state.py:145`), and plugins are not told that it is the same one. Player shops are not
  read from a browser's pictures today (`leafpeek/builtin/player_shop.py:211`), so this does not happen there yet.

**2. What holds when `picture_time` is None?**

- With no picture arriving, every value is not visible (`GameState.no_picture`), so there is no shop to take in. Only time passes.
- From an older LeafPeek the shop is visible and only `picture_time` is missing. The value's own `read_at` is still there.

**3. Does another plugin count drawings in the same way? No.**

- The Debugger's memory of covered places gives the same answer when one picture is drawn twice (`leafpeek/helpers/covered.py`).
- The Progression Tracker and the Development plugin go by times and events.
- The Market Analyzer itself has a second place: the verdict on a hovered item waits for two drawings alike (`_verdict`, `hover`), meant
  as two pictures. That concerns other players' shops and is left for an item of its own.

## Goals

- The shop of one picture is taken in once, however often the plugin draws it.

## Non-goals

- Telling a picture that was sent again from a new one that looks the same. Plugins would have to be sent more than they are.
- The verdict on a hovered item, named above.
- Any change to `leafpeek/plugin.py`, the host or what plugins are sent.

## Design

`Analyzer.step` remembers the `read_at` of the shop it last took in. A visible shop whose seller is read and whose `read_at` is the same is not
handed on again.

- **`read_at` and not `picture_time`.** A visible `player_shop` is always accepted at once, since its definition holds nothing back
  (`leafpeek/builtin/player_shop.py:427`), so its `read_at` is the time of its picture. It is also there when `picture_time` is None.
- `picture_time` can be one picture behind the values: the host reads it first and the values after (`leafpeek/host/host.py:356`). With it, such
  a picture would count twice.
- **With no visible shop, or with the seller not read,** every drawing is still handed on. `Visits.see` then takes in no rows and only looks at
  the clock, which is what ends a visit after `GONE` seconds with no new picture.
- Everything after `step` is drawn as before, so the panel still changes at once after a click.

## Acceptance criteria

1. Through `Plugin.receive`: after one misread picture followed by a click, typed text, a table page or the same state once more, the next true
   pictures leave one visit and no sale. The same holds with `picture_time` None.
2. In the same way, a row misread in one picture, with the list scrolled down, is not kept.
3. Two pictures with the same rows and different times still confirm a change: one sale, two visit records.
4. A shop no longer visible, or whose seller is covered, ends its visit after `GONE` seconds when the same state keeps coming.
5. A message with a new picture's values and the last picture's `picture_time`, then one with both new, count as one picture.
6. A click sends a new drawing at once, with what the click changed.

## Risks

- `Visit.seen` now moves once per picture, not at every drawing, so a visit's end can be dated up to one picture earlier (about a quarter
  of a second).
- If reading one picture took longer than `GONE` seconds, a shop closed meanwhile ends at once rather than 2 seconds later.
- Two pictures in a row now truly have to agree, so a real change is recorded up to one picture later than before.

## QA plan (for the orchestrator to post)

QA plan

- Open your own shop with LeafPeek running, leave it open while something sells, and click and type in the Market Analyzer's page meanwhile.
  Expected: the sale is recorded once, and nothing is listed that your shop did not hold.
- Needs: a character with a shop of its own.
- Not tested: a misread picture in the real game, since none can be made on request.
