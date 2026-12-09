# Implement round 1

First round. It answers no rejection.

## Names taken from the configuration and logs items

Checked against the committed code (c52861a configuration, a282a75 logs) before step 1. All match the plan:

- `KEYS` in `leafpeek/host/settings.py` (`type`, `default`, `description`, `minimum`, `maximum`, plus `restart` and
  `local`);
- `declarations(block, owner)` reads a plugin's `settings:` block;
- `Plugin.settings` is filled from `hello` and replaced by a `settings` message in `Plugin.receive`;
- `Plugin.run` points `sys.stdout` at `sys.stderr`, so a `print` reaches the plugin's log;
- `Plugin.drawing(state)` returns the `draw` message as a dict.

The logs item added `Wrong` to `leafpeek/host/plugins.py`. A bad `background` (`"white"`) now fails through that path,
as a bad `colour` does: `Text` raises `ValueError`, and `_shape` turns it into `Wrong("a text has wrong parts
(ValueError)")`. The logs item's changes to `leafpeek/overlay.py` and `leafpeek/plugin.py` are kept. The settings
window item has not landed, so the backing goes into `OverlayView._draw`.

## Steps

1. **`Text` gains `background`, carried through the host.**
   - `leafpeek/overlay.py`: `Text.background: str | None = None` is its last field. When it is set, it is checked like
     `colour`. The docstring was changed as the plan says.
   - `leafpeek/host/plugins.py`, `_shape`: a `background` of None is kept as None; every other part still goes
     through `_sound`, which is unchanged.
   - `leafpeek/plugin.py`: a new `shape_message(shape)`, used by both `Plugin.drawing` and `Drawing.to_json`, leaves
     out `background` when it is None (see departure 2). `SHAPES` and `NAMES` are unchanged. `host/plugins.py` no
     longer imports `NAMES`, since it no longer uses it.
   - Tests in `tests/test_overlay.py` (departure 1):
     - `test_text_can_have_a_solid_backing_of_a_colour_checked_like_its_own`;
     - `test_a_backing_passes_through_the_host_and_the_overlay_s_side_unchanged` (criterion 15). It covers `"#ffffff"`,
       `null` and no key at all; `Drawing.of(drawing.to_json())` giving the same shapes; `"white"` refused with `Wrong`;
       `{"size": None}` still refused; and `shape_message` of a text without a backing having no `background` key.
     - Both were red before the change.
2. **The Mac overlay draws the backing.**
   - `leafpeek/platform/mac/overlay.py`, `OverlayView._draw`: `NSBackgroundColorAttributeName` is
     `_colour(shape.background)` when it is set, and the usual black at 0.65 otherwise.
   - New `tests/test_mac_overlay.py`, skipped on other systems. It draws an `OverlayView` 200 × 40 into an
     `NSBitmapImageRep` in memory. No window is opened and the game's window is never looked at.
   - Inside the text's box, above the letters, the backing is pure white with `background="#ffffff"`. Without it the
     backing has no white pixel and is see-through.
   - The test finds the box from the drawn pixels, because the bitmap's context is not flipped. It leaves out the
     box's blended edge rows and columns.
   - Red without the change, green with it.
3. **The market price looks back a set number of days and leaves the shop's own sales out**
   (`leafpeek/plugins/market_analyzer/prices.py`).
   - `usual(..., leave_out=None, days=7)`:
     - The sales are those of the last `days`, without those whose seller is `leave_out`.
     - The windows tried are `[d for d in (1, 3, 7) if d < days] + [days]`.
     - The listings look back `days`.
     - The module docstring says the shop's own listings and sales are left out.
   - `percent(each, market) -> int`: `(each - market) * 100 / market`, with halves rounded away from zero. It never
     gives -0.
   - `WEEK` and `item` are unchanged.
   - Tests in `tests/test_market_deals.py`:
     - criterion 1 on `percent`;
     - criterion 10's store parts: 5-day-old listings at 7 and 3 days; sales over 20 days at 30 and 7 days; the
       windows for 7, 2, 30 and 1 days, each window filled just inside itself and nothing just past the lookback;
     - criterion 11, with the sellers named as the plan says;
     - criterion 16's numbers. `test_the_page_s_numbers_are_as_before` was written and run against the unchanged
       code first, and passed there, so its values are the values at 8bc3014. It includes a 12.5% row that Python's
       `round` gives as 12, and the shop's own sales counting on the page.
4. **The labels, their colour, the settings and the panel** (`main.py`, `plugin.yaml`).
   - `plugin.yaml`: the four settings, in the spec's order, with its descriptions word for word.
   - `main.py`:
     - New names: `DEFAULTS`, `GOOD_FULL`, `BAD_FULL`, `WHITE`, `GREY`, `RED`, plus `CHAT = 35`, `LETTER = 0.6` and
       `LINE = 1.2`, which name the spec's constants.
     - `deal_colour`.
     - `Analyzer.usual(name, seller, days)`, with the cache keyed by `(name, seller, days)`.
     - `_thresholds`: when the thresholds are in the wrong order it uses -10 and 10, and prints once per change of the
       wrong pair. The line in the log also names the two values given.
     - `rows(state, settings)` and `_label`. No `Box` is drawn any more.
     - The hookup is `plugin.draw(lambda state: list(analyzer.rows(state, plugin.settings)))`.
   - `tests/test_market_analyzer.py`:
     - `Game.show(..., settings=None)` passes `{}`.
     - The green-box test became `test_rows_with_a_market_price_get_a_label_and_others_do_not`, with labels `-23%` and
       `+20%` and no `Box`.
     - The three panel checks now expect `Your shop` and `Seller B's shop: 0 good deals, 0 bad deals on screen`.
   - Tests in `tests/test_market_deals.py`: criteria 1 (through the label), 2, 3, 4, 5, 6, 7, 8, 9, 10 (the plugin's
     part) and 14; the module hookup test; and the declaration test (it loads with no problems, its defaults equal
     `DEFAULTS`, and its limits are as declared).
   - Red before (the module did not import). I also broke the hookup on purpose, reading `plugin.settings` once at
     import, and its test went red.
5. **Whose shop it is, and the row under the mouse** (`main.py`).
   - `Analyzer._seller` and a `Memory` dataclass: the seller, `first_row_visible`, `last_row_visible`, and one
     `(row, place)` per place.
   - Helper functions:
     - `_same` compares name, price, items per bundle, stock and sold;
     - `_matches(memory, picture, shift)`: a shift that compares no pair counts as a match;
     - `_unmoved` checks conditions (a), (b) and (c).
   - The memory is dropped at the start of every drawing and kept again only where labels are drawn (decision 4).
   - Tests: criterion 12 (three cases), criterion 13 and its four "moved" cases, decision 3, the
     `[X, X, X, Y, Y, Y]` case, nothing read in both, a shift comparing no rows, and not crossing shops.
   - Three were red before the change. The others check that a label is withheld, which the code before this step did
     trivially. So I broke each guard on purpose:
     - dropping (c) turned the `[X, X, X, Y, Y, Y]` test and the no-pair shift test red;
     - ignoring seller and scroll values turned the `first_row_visible`, `last_row_visible` and other-shop tests red;
     - dropping (a) turned nothing red, because (c) also refuses the six-place case. I added
       `test_a_single_covered_place_keeps_no_label` (one place, so there is no other shift), which is red without (a).
6. **The web page's label.** `web/index.html`: `["Usual", ...]` became `["Usual, last 7 days", ...]`.
   `test_the_page_says_its_usual_price_is_from_the_last_7_days` was red before the change.
7. **Documents and records.**
   - `main.py`'s module docstring: its first lines, plus a paragraph on the labels, the covered seller and the covered
     row.
   - `README.md`: the Market Analyzer's sentence.
   - `docs/capabilities/plugins/market-analyzer/description.md` and `tcw-capability.yaml`: the sentence on the game;
     the name as decision 8; the Equipment gap reworded; the page gap added.
   - `docs/capabilities/apps/overlay/description.md`: text can have a solid backing of a chosen colour, from a plugin
     too.
   - `docs/plugins.md` and `docs/design.md` were not edited (the orchestrator's instruction). Their edits are under
     "Document edits waiting" below.
   - `tcw work docs`: the project declares no `work.documentation`, and `CLAUDE.md` has no Documentation Sync section.
     Its standing rule (keep `docs/design.md` up to date) is covered by the design edit waiting below.

## Departures from the plan, with reasons

1. **Tests moved out of `tests/test_plugins.py`** (the orchestrator's instruction; another item is changing that
   file). Step 1's host tests are in `tests/test_overlay.py`. `{"background": "white"}` is not added to the cases of
   `test_what_could_not_be_drawn_is_refused`; the same case is checked in
   `test_a_backing_passes_through_the_host_and_the_overlay_s_side_unchanged`.
2. **A text without a backing is sent without a `background` key.**
   - The problem: the plan said `plugin.py` needed no change because `asdict` already carries every field. But then
     every text shape of every plugin gained `"background": null`. That broke
     `tests/test_plugins.py::test_a_drawing_stays_the_same_on_its_way_to_a_display` (the message must come back from
     `to_json` unchanged) and the Debugger item's `test_with_everything_on_the_drawing_is_as_before` (its fixture
     `tests/fixtures/debugger/all-on.json`). Neither file is mine.
   - The fix, at the one point every shape is written: `shape_message` in `leafpeek/plugin.py`, used by
     `Plugin.drawing` and `Drawing.to_json`, leaves out a None `background`.
   - What stays the same: the host still accepts `"background": null` (criterion 15), so a plugin may send it, omit it,
     or send a colour. The message of a text without a backing is exactly what it was before this item.
   - The spec's "Carrying it through" says `asdict` writes `"background": null`. That remains true of `asdict`, but the
     protocol no longer sends it. The spec and plan were not edited, since the behaviour they require is unchanged.
3. **`leafpeek/host/plugins.py` was edited** (`_shape`, `to_json`, one import). It is not in my file list, but plan
   step 1 needs it. I told the orchestrator before making the change.
4. **Criterion 7's test** uses the folded name `Herl A`, with the sellers `Herl A` and `HerI A`. The plan's example
   used `Hero A` with `HerI A` as the same name, but `HerI A` with the I folded is `Herl A`, not `Hero A`.
5. **Criterion 14's log line** names the values given: `good_deal_percent (0) must be below bad_deal_percent (0);
   using -10 and 10`. The panel row is word for word as the spec says. The spec fixes only the panel row's words.
6. **`_label` returns the label and its percent together**, so the counts do not read the percent back from the text.

## What the plan or spec got wrong

- Plan step 1 ("`plugin.py`: nothing to change") missed that the new field changes the message of every text shape,
  and two existing tests compare those messages exactly. See departure 2.
- Plan step 4's criterion 7 example (`Hero A` and `HerI A`) is not one name once the I is folded. See departure 4.
- Plan step 5's tests did not include a case that needs condition (a) on its own: with six places, (c) also refuses
  every case where nothing is read in both. Added the one-place case.
- Plan step 2 expected `tests/test_mac_overlay.py` to draw the text the right way up. The bitmap's context is not
  flipped, so the test finds the box from the pixels instead. This changes nothing in the code under test.

## Records changed

- `docs/capabilities/plugins/market-analyzer/description.md`, `tcw-capability.yaml` (name, sentence, gaps).
- `docs/capabilities/apps/overlay/description.md`.
- No taxonomy changes (the spec says none). Checked against the standing records: the Debugger's capability says
  nothing about the Market Analyzer's outline, and no other record mentions "cheaper than usual".

## Results (commands run just now)

- `.venv/bin/pytest -q`: **1448 passed, 4 skipped** in 288 s.
  - In an earlier full run, `tests/test_host_settings.py::test_files_are_made_with_the_defaults` failed: line 86
    expected the Market Analyzer's settings file to hold only `started` and `shown`. I reported this to the
    orchestrator. Another agent has since changed that file to read each plugin's declared defaults (`declared(name)`),
    and it passes.
- `tests/test_market_deals.py` and `tests/test_mac_overlay.py`: 58 passed.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## Document edits waiting (for the orchestrator to apply)

**Applied 2026-12-09** to `docs/plugins.md` (all three edits, to the file as it stood after the Progression Tracker
commit 892e505) and `docs/design.md` 12.8. The spec's "Changes after plan review 1" and "Carrying it through" now
say a text with no backing is sent without a `background` key (departure 2).

### `docs/plugins.md`

1. The plugins table (line 11). Old:

   ```
   | Market Analyzer | what player shops offer and sell, and at what price; items cheaper than usual marked on the game; a web page to look an item up (its usual price, history and current listings). It waits for the player-shop reader, which is not built yet |
   ```

   New:

   ```
   | Market Analyzer | what player shops offer and sell, and at what price; how far each row of another player's shop is from the market price, on the game, green for good deals and red for bad ones; a web page to look an item up (its usual price, history and current listings). It waits for the player-shop reader, which is not built yet |
   ```

2. The shapes bullet (line 61). Old:

   ```
   - **`Box`, `Line` and `Text`** are placed on the game's picture, in its pixels.
   ```

   New:

   ```
   - **`Box`, `Line` and `Text`** are placed on the game's picture, in its pixels. A `Text` can have a `background`, a colour drawn solid behind it, instead of the usual dark see-through one; a missing or `null` background is the dark one.
   ```

3. The `draw` message's example (around line 178). Old:

   ```
   {"type": "draw", "shapes": [{"shape": "box", "x": 1, "y": 2, "width": 3, "height": 4, "colour": "#00ff00"}],
   ```

   New:

   ```
   {"type": "draw", "shapes": [{"shape": "box", "x": 1, "y": 2, "width": 3, "height": 4, "colour": "#00ff00"},
                               {"shape": "text", "x": 5, "y": 6, "text": "+8%", "colour": "#d00000", "size": 12, "right": false, "background": "#ffffff"}],
   ```

4. The Settings section names no Market Analyzer setting, so nothing changes there.

### `docs/design.md`, 12.8 "Drawing on top of the game"

The first paragraph's first sentence. Old:

```
`leafpeek.Overlay(draw).run()` shows boxes, lines, text and buttons over the game's window. `draw()` returns shapes (`leafpeek/overlay.py`) placed in pixels of the game's picture, and is called
```

New:

```
`leafpeek.Overlay(draw).run()` shows boxes, lines, text and buttons over the game's window. Text is on a dark see-through backing, or on a backing of a colour the program chooses (`Text.background`), drawn solid; a plugin can send it too (`docs/plugins.md`). `draw()` returns shapes (`leafpeek/overlay.py`) placed in pixels of the game's picture, and is called
```

## Not done here

- Criterion 17 (on the game, by hand) is for QA.
- Nothing is advanced, committed or pushed.
