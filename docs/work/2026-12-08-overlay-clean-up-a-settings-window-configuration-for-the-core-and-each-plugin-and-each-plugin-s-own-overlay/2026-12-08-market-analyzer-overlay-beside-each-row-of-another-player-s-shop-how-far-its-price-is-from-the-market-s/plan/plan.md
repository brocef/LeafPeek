# Plan: beside each row of another player's shop, how far its price is from the market's

Follows the spec beside this folder (`spec/spec.md`, with "Changes after spec review 1"). Criterion numbers below are
the spec's acceptance criteria. The plan is written against the tree as it is after commit 0033eb4 (the player's own
shop compared while open), with the configuration item's code uncommitted in the working tree. Line numbers are not
used; functions and sections are named instead, since several items are changing the same files.

## Before starting

- **This item starts only after the configuration item has landed**
  (`…-configuration-for-the-core-and-each-plugin-files-made-with-their-defaults-at-start-per-user-on-a-hosted`; already
  recorded as this item's blocker). It truly needs it: this item declares four settings under `settings:` in the
  Market Analyzer's `plugin.yaml` (keys `type`, `default`, `description`, `minimum`, `maximum`, checked by
  `leafpeek/host/settings.py`) and reads them through `plugin.settings`, which the host fills from the `hello`
  message and replaces on each `settings` message (`leafpeek/plugin.py`, `Plugin.receive`). None of that exists in a
  commit yet. Before step 1, read the landed code and check those names still hold; if one differs, use the landed
  name and say so in the implement notes. Do not add a second way of reading settings.
- **Files shared with other items**, called out in each step that changes them:
  - `leafpeek/overlay.py` (step 1) and `leafpeek/platform/mac/overlay.py` (step 2) are also changed by the **settings
    window** item (`…-a-movable-settings-window-on-the-overlay-…`, its plan's steps 2 and 3: a `Dialog` shape,
    `Button.detail`, the body of `OverlayView._draw` moved into a module function `_draw(shape, scale, dx=0, dy=0)`
    used by two views, and window ordering), and `leafpeek/overlay.py` by the logs item (the message when a button
    fails). These items are not blocked by one another; they must not change these files at the same time.
    **Whichever lands second keeps the other's change**: if the settings window has landed, this item's backing goes
    into its shared `_draw` function (so text inside its `Dialog` can have a backing too) and `Text` keeps its place
    in `Shape` beside `Dialog`; if this item lands first, the settings window's `_draw` must carry the `background`
    over (its plan says so). `background` is added as the **last** field of `Text`, so no positional call changes,
    whichever is first. When both have landed, the orchestrator has their combined change to these two files reviewed
    together.
  - `leafpeek/host/plugins.py` (step 1, `_sound` and `Drawing.of`) and `leafpeek/plugin.py` are changed by the
    configuration item; this item works on them as that item leaves them.
  - `leafpeek/plugins/market_analyzer/main.py` and `plugin.yaml` (steps 4 and 5) are also to be changed by the sibling
    **market value** item (`…-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-…`, still
    at request; it brings `show_market_value`). Whichever lands second keeps the other's settings and drawing.
- **New tests go in a new file**, `tests/test_market_deals.py`, so that `tests/test_market_analyzer.py`, which the
  open-shop item and the market value item also change, is touched only where its tests check today's green box and
  "cheaper than usual" (named in steps 3 and 4). It imports `Game`, `row`, `shop` and `listed` from
  `tests/test_market_analyzer.py`, as other test files import helpers from theirs.
- After every step: `.venv/bin/pytest` passes, and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Decisions this plan makes (the spec left them open)

1. **How the plugin gets its settings in tests.** `Analyzer.rows(state, settings)` takes a mapping; the module wires
   `plugin.draw(lambda state: list(analyzer.rows(state, plugin.settings)))`. A name missing from the mapping (an older
   host sends none) takes its default from `DEFAULTS` in `main.py`, a dict of the four declared defaults. A test checks
   that `DEFAULTS` equals the defaults declared in `plugin.yaml`, so the two cannot drift apart. Reason: tests can pass
   a plain dict without a running host, and no global is patched.
2. **Where each function lives.** `percent(each, market) -> int` in `prices.py` (the spec names it there).
   `deal_colour(p, good, bad) -> str` in `main.py`, since only the overlay colours anything. Both are module functions,
   tested directly.
3. **A place remembered as unread and read now does not count as the list moving.** The spec's rule for the row under
   the mouse compares "every row read now with the one remembered at its place"; it does not say what happens where
   nothing is remembered. Decision: such a place is no difference, and it takes the new reading. Reason: otherwise
   moving the mouse from one row to the next (the first row read again, the next one covered) would count as moving
   the list and drop the covered row's label, which QA item 3 would show as labels flickering off under the mouse. The
   check stays strict where both are read.
4. **The memory of rows** is kept in `Analyzer` as one small object: the seller it was taken for, the number of
   places, `first_row_visible`, `last_row_visible`, and a list with one entry per place, each a `(visits.Row, place)`
   or None. It is dropped (set to None) whenever no labels are drawn: the shop not visible, its area unknown,
   `show_deals` off, the seller unknown, or the player's own shop. So a shop opened later never takes another shop's
   memory.
5. **The log line for wrong thresholds** is a `print` (the plugin's standard output already goes to its log, see
   `Plugin.run`), written when the pair `(good, bad)` becomes wrong or changes to another wrong pair, not on every
   drawing. `Analyzer` keeps the last wrong pair it reported, and clears it when the pair is right again.
6. **The panel's red row** uses `#ff5050`, the red the host already uses for a plugin's problems.
7. **The backing check.** `Text.__post_init__` checks `background` with the same rule as `colour` when it is not None.
   `Drawing.of` passes a `null` background through as None and sends every other value through `_sound` as today; so
   `"white"` is refused by `Text`'s own check, as a bad `colour` is, and `{"size": null}` is still refused.
8. **The capability's name.** `plugins/market-analyzer`'s name "Record player shops' prices and see what is cheap"
   becomes "Record player shops' prices and see good and bad deals", since it now shows both.

## Steps

### 1. `Text` gains `background`, carried through the host (shared file: `leafpeek/overlay.py`)

- `leafpeek/overlay.py`, `Text`: a last field `background: str | None = None`; `__post_init__` checks it like `colour`
  when it is not None. The docstring: "Text on a backing: dark and see-through by default, or the colour
  `background`, drawn solid."
- `leafpeek/host/plugins.py`, `Drawing.of`: for a shape's `background` key, `None` is kept as None; every other key and
  value goes through `_sound` as today. `_sound` itself is unchanged.
- `leafpeek/plugin.py`: nothing to change (`asdict` already carries every field); check that `SHAPES` and `NAMES` are
  untouched.
- Tests:
  - `tests/test_overlay.py`: `Text(0, 0, "a", background="#ffffff")` is accepted; `background="white"` raises
    `ValueError`; `Text(0, 0, "a")` has `background` None.
  - `tests/test_plugins.py` (criterion 15): a drawing message with a `text` shape having `"background": "#ffffff"` and
    one having `"background": null` both pass `Drawing.of`; `Drawing.of(drawing.to_json())` gives the same shapes; and
    the shapes rebuilt from the view on the overlay's side (as `leafpeek/host/screen.py` does, `Drawing.of(p)` for each
    plugin of the view) are equal to the plugin's. A text shape with no `background` key passes (a plugin in another
    language). Add `{"background": "white"}` to the cases of `test_what_could_not_be_drawn_is_refused`; `{"size": None}`
    stays refused.
- Done when: those tests pass. Nothing sends a background yet, so nothing is drawn differently.

### 2. The Mac overlay draws the backing (shared file: `leafpeek/platform/mac/overlay.py`)

- `leafpeek/platform/mac/overlay.py`: where a `Text` is drawn (today `OverlayView._draw`; after the settings window item,
  its module function `_draw`), the `NSBackgroundColorAttributeName` is `_colour(shape.background)` when it is set, and
  `_colour("#000000", 0.65)` otherwise.
- `tests/test_mac_overlay.py` (made by the settings window item; create it here, with the same skip on other systems,
  if this item is first): an `OverlayView` 200 × 40 drawn into a bitmap with `Text(4, 4, "0%", "#000000", 20,
  background="#ffffff")` has pure white pixels inside the text's box, away from the letters; the same text without
  `background` has no white pixel there (the dark backing).
- Done when: that test passes on the Mac and is skipped elsewhere. Criterion 17's look on the game is checked by hand
  (Verification).

### 3. The market price looks back a set number of days and leaves the shop's own sales out (`prices.py`)

- `leafpeek/plugins/market_analyzer/prices.py`:
  - `usual(store, name, now, leave_out=None, days=7)`: the sales are `store.sales(name, now - days * DAY)` with those
    whose `seller == leave_out` removed (none when `leave_out` is None). With 10 or more left, the windows tried are
    `[d for d in (1, 3, 7) if d < days] + [days]`, the first holding 10 giving `Usual(middle(...), "sold, last N
    day(s)")`. The listings are `store.listings(name, now - days * DAY)`, as today otherwise. The docstring says what
    `days` and `leave_out` do, and the module docstring that the shop's own sales are left out of the price its rows
    are judged against, as its listings are.
  - `WEEK` stays, for `item` (the page), which calls `usual(store, name, now)` and so keeps 7 days and no leaving out.
  - `percent(each, market) -> int`: `q = (each - market) * 100 / market`; `int(math.floor(abs(q) + 0.5))` with the
    sign of `q`, giving a Python `int`, so never −0.
- `tests/test_market_deals.py`:
  - criterion 1's numbers on `percent` alone (900, 1000, 1080 against 1000; 975 and 1025; 1004 and 996; and that
    `percent(996, 1000) == 0` and `str` of it is `"0"`); 10 per bundle at 9,000 is covered in step 4 through the
    label.
  - criterion 10's store parts: sales and listings 5 days old give a price at `days=7` and none at `days=3`; 10 sales
    spread over 20 days give `"sold, last 30 days"` at `days=30` and no sales price at 7; the windows tried (checked
    through which `how` comes back for sales placed just inside each window) are 1, 3, 7 for 7, 1, 2 for 2, and 1, 3,
    7, 30 for 30.
  - criterion 11: 10 sales in the last day, 6 by "Seller A", 4 by others, and listings from 2 other shops: no price
    with `leave_out="Seller A"`, and `"sold, last 1 day"` with `leave_out="Seller B"`.
  - criterion 16's numbers: for a fixed store and time, `prices.item(...)`'s `summary["usual"]` and each listing's
    `vs_usual` are the values written into the test, worked out by hand with 7 days, Python's `round` and no sales left
    out (including one row whose `vs_usual` is a half, to show `round` is still used there).
- The existing tests in `tests/test_market_analyzer.py` that call `prices.usual` keep passing unchanged (the defaults
  give today's behaviour; none of their sales is the judged shop's own and numerous enough to matter).
- Done when: those tests pass. The overlay still draws as today (it calls `usual` without `days`).

### 4. The labels, their colour, the settings and the panel (`main.py`, `plugin.yaml`)

- `leafpeek/plugins/market_analyzer/plugin.yaml`: a `settings:` block with the four settings in the spec's table, in
  that order, with its types, defaults, limits and descriptions word for word.
- `leafpeek/plugins/market_analyzer/main.py`:
  - `DEFAULTS = {"show_deals": True, "good_deal_percent": -10, "bad_deal_percent": 10, "lookback_days": 7}`;
    `GOOD_FULL = "#008a00"`, `BAD_FULL = "#d00000"`, `WHITE = "#ffffff"`, `GREY = "#c0c0c0"`, `RED = "#ff5050"`.
  - `deal_colour(p, good, bad)`: as the spec's "The colour" (black at 0; `t = min(1, p / good)` or 1 when `good` is 0,
    likewise for `bad`; each channel `math.floor(channel * t + 0.5)`).
  - `Analyzer.usual(name, seller, days)`: the cache key becomes `(name, seller, days)`, still emptied after each write;
    it calls `prices.usual(..., leave_out=seller, days=days)`.
  - `Analyzer.rows(state, settings)`: reads the four settings (missing ones from `DEFAULTS`); if `good >= bad` uses
    −10 and 10, prints the log line (decision 5) and adds the red panel row
    `good_deal_percent must be below bad_deal_percent; using -10 and 10` after the first row. For a visible
    `player_shop` with a known area: the seller is the one read now (the seller-not-read rule comes in step 5; in this
    step a `None` seller gives no labels and the neutral row); the player's own shop draws no labels and `Your shop`
    in `OWN`; with `show_deals` off, no labels and `<seller>'s shop`. Otherwise, for each row that is read, has a
    `place`, is not sold, is not `Equip` and has a market price: `p = prices.percent(row.each, market.price)`, the text
    `f"{p:+d}%"` when `p` is not 0 and `"0%"` when it is, at the spec's place (left = `area.x + (x + w + 35) *
    area.scale`, top = `area.y + (y + h / 2) * area.scale - 0.6 * size`, size = `10 * area.scale *
    state.text_size`), coloured `deal_colour(p, good, bad)`, `background=WHITE`; drawn only if `left + len(text) * 0.6
    * size <= area.x + area.width` and `top + 1.2 * size <= area.y + area.height`. Good and bad deals are counted among
    the drawn labels by the spec's strict rule. The panel row is `<seller>'s shop: N good deal(s), M bad deal(s) on
    screen` in `GREEN`. No `Box` is yielded any more; drop the `Box` import if unused.
  - The module wires `plugin.draw(lambda state: list(analyzer.rows(state, plugin.settings)))`.
- `tests/test_market_analyzer.py`: `test_a_row_cheaper_than_usual_is_marked_on_the_game_and_others_are_not` becomes
  `test_rows_with_a_market_price_get_a_label_and_others_do_not` (no `Box`; the labels `-23%` and `+20%`, none for
  Garnet and the Equip row); the three panel checks in `test_the_overlay_calls_the_player_s_own_shop_theirs_in_another_colour`,
  `test_a_name_with_a_capital_i_or_a_lowercase_l_is_marked_too` and
  `test_the_last_known_name_marks_the_shop_while_the_status_bar_is_hidden` expect `Your shop` and
  `Seller B's shop: N good deals, M bad deals on screen` (N and M worked out from those tests' rows and stores; 0 and 0
  where no row has a market price). `Game.show` passes `{}` as the settings unless given others
  (a keyword `settings=` added to `Game.show`).
- `tests/test_market_deals.py`:
  - criterion 1 through the label: the rows of 900, 1000, 1080 and 10 per bundle at 9,000 against a market of 1000
    give `-10%`, `0%`, `+8%`, `-10%`; the 996 row reads `0%` and is `#000000`.
  - criterion 2: `deal_colour` for every case listed, including `good` 0, `bad` 0, and `good` −4 giving `#002300`.
  - criterion 3: a row at `place` (5, 196, 199, 36) in `Area(100, 50, 1024, 800, "", 2)` with text size 1 gives
    `Text(578, 466, ..., size=20, background="#ffffff")`.
  - criterion 4: a shop with a `+150%` row and a `0%` row: in an area one pixel narrower than the `+150%` label's right
    edge needs, that row has no label and is not counted as a bad deal, while the shorter `0%` label still fits and is
    drawn; and in an area one pixel shorter than the lowest row's label's bottom needs, the lowest row has no label and
    a row higher up keeps its own.
  - criterion 5: nothing drawn for a player shop is a `Box`.
  - criterion 6: no label for a `None` row (nothing remembered), a row without `place`, a sold row, an `Equip` row, and
    a row of an item with 9 sales and 2 other shops in the lookback; the shop's other rows keep theirs.
  - criterion 7: with `character_name_folded` "Hero A" and the seller "Hero A" (and "HerI A" read as the same name), no
    labels and `Your shop`; with no name known, labels and `<seller>'s shop: …`.
  - criterion 8: `show_deals` False gives no labels and `Seller D's shop`; True again at the next call gives them back
    (the plugin side of a `settings` message is `plugin.settings` being replaced, which the configuration item tests;
    here `rows` is called with the new mapping).
  - criterion 9: the three shops and their panel rows, word for word.
  - criterion 10's plugin part: with listings 5 days old, `lookback_days` 7 gives a label and 3 gives none, with no
    write to the store between the two calls; `prices.item` for the same store and time gives the same summary either
    way.
  - criterion 14: `good_deal_percent` 0 and `bad_deal_percent` 0: a `-5%` row is `#004500`, the red row is there, and
    the log line (the test's captured output; in the plugin's process `print` goes to its log) appears once over three drawings; after setting −10 and 10 and then 0 and 0
    again, it appears a second time.
  - The settings declared in `plugin.yaml` load through the configuration item's declaration reader with no problems,
    and their defaults equal `DEFAULTS`.
- Done when: those tests pass, and the existing Market Analyzer tests pass with the panel and label changes above.

### 5. Whose shop it is, and the row under the mouse (`main.py`)

The riskiest change, kept apart from the drawing it relies on, which step 4 made and tested.

- `leafpeek/plugins/market_analyzer/main.py`:
  - `Analyzer._seller(value)`: the seller read now when it is not None; otherwise, after `step`, the open visit's seller
    (`self.visits.open.seller`) when a visit is open and the title read now is None or equal to the visit's title;
    otherwise None. `rows` uses it instead of the seller read now; with None, no labels and
    `A player's shop (seller not read)` in `GREY`, and the memory is dropped (decision 4).
  - The memory of rows (decision 4): before judging, compare the picture with the memory. The list has not moved when
    the seller (as `_seller` gives it), the number of places, `first_row_visible` and `last_row_visible` (missing
    counts as None) are the same, and at every place where both the picture and the memory have a row, the two have
    the same name, price, items per bundle, stock and sold mark (decision 3 for a place remembered as unread). If it
    has not moved, each unread place with a remembered row is judged with that row and its remembered place; read
    places update the memory. If it has moved, the memory becomes the picture's rows and places (None where unread).
  - The module docstring (step 7 rewrites its first lines) says that a covered seller or row keeps its labels as above.
- `tests/test_market_deals.py`:
  - criterion 12: seller read, then `None` with the same title 0.5 seconds later: the labels stay, judged as that
    seller's (a listing of its own that would otherwise change the price is left out), and the panel names it; a `None`
    seller with no visit open (first picture), and again 2 seconds after the seller was last read: no labels and the
    neutral row; a `None` seller whose title is another title: unknown.
  - criterion 13: all rows read, then one row `None` with the rest and both scroll values the same: that row's label is
    the same (text, colour, place) and counted; separately, the same with another row reading differently, with
    `first_row_visible` changed, with `last_row_visible` changed, and with one place fewer: the `None` row has no
    label. And decision 3: the mouse moving from row 2 (row 2 `None`) to row 3 (row 2 read again, row 3 `None`) keeps
    row 3's label.
  - The memory does not cross shops: shop A read whole, then shop B with a row `None` at the same place: no label there.
- Done when: those tests pass, and all earlier ones still do.

### 6. The web page's label (`web/index.html`)

- `leafpeek/plugins/market_analyzer/web/index.html`: the first label in the summary's list becomes `Usual, last 7 days`.
  Nothing else on the page changes.
- `tests/test_market_deals.py` (criterion 16's label): the page's file contains `["Usual, last 7 days", money(s.usual)]`
  and no longer `["Usual", money(s.usual)]`. (A test of the page's text, since the page has no test runner of its own;
  it fails if the label is changed back.)
- Done when: that test passes.

### 7. Documents and records (one block, at the end)

The Documentation Sync block below. Done when every document it names says what is above, `tcw validate` passes,
`.venv/bin/pytest` passes and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Documentation Sync

The project declares no `work.documentation` entries and its `CLAUDE.md` has no Documentation Sync section; its
rules are to keep `docs/design.md` up to date and the taxonomy and capability records with each change. Each document
the spec's criterion 18 names, and what changes:

- `leafpeek/plugins/market_analyzer/main.py`, the module docstring's first lines: it shows beside each row of another
  player's shop how far its price is from the market price, green for good deals and red for bad ones (not "which
  items in an open shop are cheaper than usual").
- `docs/plugins.md`:
  - the Market Analyzer's row in the table of plugins that come with LeafPeek: "how far each row of another player's
    shop is from the market price, on the game, green for good deals and red for bad ones" in place of "items cheaper
    than usual marked on the game";
  - the bullet on `Box`, `Line` and `Text`: a `Text` can have a `background`, a colour drawn solid behind it, instead
    of the usual dark see-through one; a missing or `null` background is the dark one;
  - the `draw` message's example: a second shape, `{"shape": "text", "x": 5, "y": 6, "text": "+8%", "colour":
    "#d00000", "size": 12, "right": false, "background": "#ffffff"}`;
  - the Settings section's example, if it names Market Analyzer settings, uses the four declared names.
- `README.md`, the paragraph on the plugins that come with LeafPeek: "marks items cheaper than usual" becomes "shows
  beside each row of another player's shop how far its price is from the market price, green for good deals and red
  for bad ones".
- `docs/design.md` 12.8: text can have a backing of a colour the program chooses, drawn solid, instead of the dark one;
  it is part of what a plugin can send.
- `docs/capabilities/plugins/market-analyzer/description.md` and `tcw-capability.yaml`: the sentence on the game says
  what the spec's "Capability changes" says (the signed percent, green through black to red, on a white backing, the
  counts of good and bad deals on screen, the four settings, the outlines gone); the name as decision 8; the gap
  "Equipment is never marked cheaper, since its stats are not read" becomes "Equipment gets no percent, since its stats
  are not read"; a gap added: "The page's usual price always looks back 7 days and counts the shop's own sales, so it
  can differ from the market price beside a row".
- `docs/capabilities/apps/overlay/description.md`: text drawn on the game can have a solid backing of a colour the
  program chooses.
- No taxonomy changes (the spec says none).
- `tcw validate`, then run `tcw work docs` again to confirm no entry fires.

## Verification (what the tests cannot check)

- **On the game, by hand (criterion 17, QA plan items 1 to 9).** That the labels sit in the white chat box level with
  their rows, are readable on their white backing, and do not meet the Debugger's outlines; the colours as seen; the
  mouse over a row and over the seller's name; the text size buttons; `show_deals` and the other settings changed in
  `~/LeafPeekData/settings/plugins/market_analyzer.yaml` taking effect within about 3 seconds. The automatic tests check
  the numbers that place and colour each label, not how it looks over the game.
- **The chat box's place on other window sizes.** Measured on one capture at 1366 × 768. Tests check the arithmetic
  at scale 2; the look at other sizes is checked only if the owner plays at one (not part of the QA plan).
- **The Mac drawing in step 2** is checked by a bitmap test of the view, not of the overlay window over the game.

## Questions only the owner can answer

None that block the plan. Two things only the running game shows, both already in the QA plan: whether the white
backing reads as part of the shop window (item 1), and whether labels at the largest text size are acceptable (item 8;
the spec accepts the overlap as a limit).

## Self-review against the spec

| Criterion | Step(s) |
|---|---|
| 1 the percent | 3 (`percent`), 4 (through the label, the bundle case) |
| 2 the colour | 4 (`deal_colour`) |
| 3 the label's shape | 1 (`background`), 4 (place, size, backing) |
| 4 it must fit | 4 |
| 5 no outline | 4 |
| 6 rows with nothing | 4 (the `None` row with nothing remembered is checked again in 5) |
| 7 the player's own shop | 4 |
| 8 `show_deals` off | 4 |
| 9 the panel's counts | 4 |
| 10 lookback | 3 (the store), 4 (the plugin, the cache key, the page unchanged) |
| 11 the shop's own sales | 3 |
| 12 seller not read | 5 |
| 13 a row under the mouse | 5 |
| 14 bad thresholds | 4 |
| 15 the backing through the host | 1 |
| 16 the page | 3 (its numbers), 6 (its label) |
| 17 on the game | Verification (by hand) |
| 18 tests, rules, documents | every step's "Done when"; 7 and the Documentation Sync block |

Every step traces back to criteria above; step 2 serves criteria 3 and 17 (the backing must be drawn on the Mac to be
seen at all). Names used throughout: `background`, `percent`, `deal_colour`, `DEFAULTS`, `show_deals`,
`good_deal_percent`, `bad_deal_percent`, `lookback_days`, `tests/test_market_deals.py`. No step repeats another: the
page's numbers (3) and its label (6) are separate changes; the seller rule appears in step 4 only as its stand-in
(a `None` seller is unknown) and is completed in step 5.

## Risks

- **Two items changing `leafpeek/overlay.py` and `leafpeek/platform/mac/overlay.py`** (see "Before starting"). The
  combined review once both land is the guard.
- **The market value item changes `main.py` and `plugin.yaml` too.** It is at request; if it reaches implement first,
  this item keeps its `show_market_value` declaration and drawing when it lands second.
- **Step 4 changes what four existing Market Analyzer tests check.** They are named in step 4; any other existing test
  that fails there is a sign the change went further than the spec, and is looked at, not rewritten to pass.
