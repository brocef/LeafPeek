# What LeafPeek 0.4.0 sent, drew and stored

These files were made once, by the code of the released version 0.4.0 (tag `v0.4.0`, commit `b9e8378b5`), before anything was changed. Tests compare later versions with them. **Never make them anew with later code**, or they prove nothing.

Every name is made up: the player is "Hero A", the sellers are "Seller A" to "Seller E", the party's others are "Ann", "Ben" and "Cem", and every shop is called "Made-up wares". Items and maps are the game's own.

## The files

| File | What |
|---|---|
| `story.jsonl.gz` | What a made-up engine read, step by step. The other files follow from it. |
| `views.jsonl.gz` | 110 messages from the page to the overlay, one a line, as `viewMessage` of 0.4.0 made them. |
| `drawings.jsonl.gz` | What the overlay of 0.4.0 drew for them, in the same order, and 4 lines more. |
| `folder/` | What the core and the four plugins had kept at the end, without the logs, as a browser keeps it. |
| `overlay/` | `overlay.json` and `overlay-page.json`, the two files that a player's overlay keeps from one run to the next. |

## How they were made

**The core** was the one that a web page has: `host::driven::Driven`, put together as in `rust/host/src/in_browser.rs`, with all four plugins on. In the engine's place stood a stand-in that showed what the story says. No picture was read.

**The clocks** were made up too: they moved by `later` seconds with each step. So a second run gave the same bytes, those of the files that hold times included.

**The messages** were made by the page's own file, `web/library/src/overlay/less.ts` at that tag. A view that did not differ from the one before was not sent, as in the page.

**The drawings** came from `host::screen::Screen`, with nothing chosen by the player and the mouse nowhere. A text was as wide as its letters times its size times 0.6, as on the made-up canvas of `rust/leafpeek/tests/overlay.rs`. Each view was drawn every 0.05 seconds until the next one came, for 3 seconds at most. The last of these drawings is kept.

**The files** in `folder/` lay on a disk and not in memory. Only in a browser does 0.4.0 keep a database among the files in memory, and this program ran on a Mac. The code for its tables and rows is the same. The copy was made while everything still ran.

**The files** in `overlay/` were written by `overlay::settings::OverlaySettings` and `server::page_link::Keys` of 0.4.0, in a test in a copy of its source (30 December 2026). The places, the text size, the folded card and the group that is not shown are made up, and so are both keys: 32 bytes of the number 7 for `https://example.org`, and of 8 for `http://localhost:3000`.

The program itself is a comment on the work item "The overlay only draws what a fixed, checked description says" (2026-12-29).

## A step of the story

- `scene`: what it shows, in words. `later`: seconds since the step before.
- `read`: the values of this picture. One that is no longer named stays known, but is out of sight.
- `areas`: where each reader looked: x, y, width, height, and why it did not read.
- `picture`, `scale`, `reading`, `unread`, `before_play`, `taken`, `over`: what else the engine shows.
- `send` and `hand` come before the picture: what a display sent, and what the page handed to a plugin. `events` come with it.

## A line of the drawings

- `scene`; and `at`, when the view came, in seconds on the made-up clock, which began at 1000. The time of day was then 1,800,000,000 seconds after 1970, in UTC.
- `words`: all texts and buttons, in the form that `played_by_lines` of `rust/leafpeek/tests/overlay.rs` prints.
- `shapes`: all that the canvas was told, with places, sizes, colours, and what a press does.
- `pressed`: null for the 110 views. The last 4 lines are the last view with the settings window open, and with this plugin chosen in it.

## The folder

- **Market Analyzer:** 8 visits to 6 shops, one of them the player's own, with sold rows, checked pieces, and 2 sales in the player's own shop.
- **Progression Tracker:** one ended session in `sessions.jsonl`. The other still ran at the end, and `current.json` holds it as it was last saved.
- **Settings:** three were changed: `good_deal_percent`, `bad_deal_percent` and `away_after_minutes`, which the Progression Tracker no longer has. The Debugger was turned on.
- **Debugger and Party Quester** store nothing but their settings.

## What occurs in the views

**Scenes:** nothing read yet, a screen before play, a town, players' shops (with the mouse on a piece, with rows that do not read, scrolled, without a seller's name), the player's own shop, an NPC's shop, a description that does not read, the three tabs of the inventory, a hunt with gain messages, a level-up, a death, a minimised game, a party quest, and a picture with two pixels for each of the interface.

| | Occurs |
|---|---|
| Parts of a panel | `row`, `table` |
| Pieces of a row | `text`, `button` with `id`; a table's cells are texts alone |
| Shapes | `outline`, `label` |
| Tones | `good`, `bad`, `warning`, `unknown`, `info`, `neutral`, `remembered` |
| Of a label | the style `chip`, or none; the anchor `top-right`, or none; the mark `none`; `colour` with `background`; sizes 8, 10, 16 and 20 |
| Of both | `when`, with the plugins' groups |
| The view | the scales 1 and 2; `reading` in all three states; a notice with the tone `warning`; a sentence in `now` with `told_by`; `share` with `window` and `unknown` |

A plugin's entry in these messages also has `overview`, `explains`, `started` and `own_page`, and a view has `not_needed`, `silent`, `notice` and `icons`. The overlay of 0.4.0 got them and drew none of them.

## What does not occur

- **Parts:** `pairs`, `stat`, `progress`, `notice`, `section`, `chart`, `chips` and `input`. LeafPeek's own plugins use some of them on web pages, and none of them here on the game. `overview` holds `stat` too, which the overlay does not draw.
- **Shapes:** `line`.
- **In a value:** `number`, `price`, `price_range`, `time`, `spark`, `unit`, `note`, `hint`, `chip`, `item`, `strength`, and a mark other than `none`.
- **Of a label:** the style `plain` by name, a `strength`, the anchors `top-left`, `bottom-left` and `bottom-right` by name.
- **Of the view:** a plugin that is off or has a problem, choices in `earlier`, a `text_size` other than 1, a notice with the tone `info`, `missed` as true, and a share of a whole screen or a tab.
- **In the game:** the window "To sell", an item that is dragged, and a number that Party Quester read by itself.
- **In the folder:** what older versions than 0.4.0 stored, and a shop that was stocked but never opened (the table `stocked` is empty).
