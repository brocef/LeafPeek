# Spec: the Debugger's drawings, each shown or hidden by a setting

Part of the epic "Overlay clean-up" (the parent folder). It builds on the configuration part
(`2026-12-08-configuration-for-the-core-and-each-plugin-...`, its spec at `spec/spec.md` in that folder), which this
part waits for: that part brings the way a plugin declares settings in `plugin.yaml`, the file
`settings/plugins/debugger.yaml` made with the defaults, `plugin.settings` in the Python kit, and the `shown` setting
that every plugin has. Its table "Debugger" (lines 442-453 of that spec) proposed seven settings and said this part
may group them differently; this spec settles them.

## Capability changes

- **Changed** `tools/overlay` ("See on top of the game what is being read"): as a tester, I can hide each kind of
  thing the Debugger draws (inventory, NPC shops, player shops, item descriptions, gain messages, the other read areas,
  and the list of recent events) with a setting of its own, and the change shows at once, without restarting.
- No taxonomy change: `setting` is added by the configuration part.

## Problem

The Debugger draws everything it can at once, with no way to hide part of it (`leafpeek/plugins/debugger/main.py:156`:
`plugin.draw(lambda state: [*boxes(state), *noticed(last, state.time), *items(state)])`). The owner said, after using
the overlay, that there is "too much of the overlay under the debugger", and asked for a setting for each of its
overlays: "inventory analysis overlay visible; shop analysis overlay visible; ephemeral (gain) message overlay
visible; and so on" (the epic's request). The only choice today is the whole plugin on or off.

### Everything the Debugger draws today

| What | Where in the code | Shapes on the game | Rows in its panel |
|---|---|---|---|
| Inventory: an outline and number on each item, green when named, red when not | `inventory`, `main.py:45-51` | yes | the tab and mesos, then one row per item |
| NPC shop: an outline and number on each item of the stock (or buy back) and of the player's own side | `shop`, `main.py:54-63` | yes | the stock kind, own tab and mesos, then one row per item; rows not read have no outline |
| Player shop: an outline and number on each row, in another colour when the shop is the player's own | `player_shop`, `main.py:71-86` | yes | title, seller and which part of the list is shown, then one row per item |
| Item descriptions: an outline on the description under the mouse and on the worn item beside it | `descriptions`, `main.py:89-100` | yes | the name, and for equipment its type, needs and stats |
| Gain messages: what was read in each line, written beside the game's own lines; when the area was not read, a red box with the reason instead | `boxes`, `main.py:135-140` | yes, with a box around the area, green when read and red when not (`main.py:125`), and the reason above it when not read (`main.py:129`) | no |
| Every other read area: a box, green when read and red when not, with its value or the reason above it (level, name, job, HP, MP, EXP, the map from the minimap, and the areas of any reader a player's own extension adds) | `boxes`, `main.py:119-134`, with `LABELS` at `main.py:15-24` | yes | no |
| An item area that was not read (the inventory, a shop, a player shop or the descriptions with a `reason`): a red box with the reason | `boxes`, `main.py:123` lets these through | yes | no |
| The last 5 events noticed (level-up, death, session, identity check, game window, capture, problem, new item) | `noticed`, `main.py:143-149`; kept by `main.py:152-155` | no | one row each |

The areas read by the readers that come with LeafPeek are `level_badge`, `name_text`, `name_folded_text`, `job_text`
(`leafpeek/builtin/status_bar.py:167`, `:212`, `:230`, `:201`), `hp_text`, `mp_text`, `exp_text` (`status_bar.py:151`,
`:155`, `:159`), `minimap` (`leafpeek/builtin/minimap.py:300`), `gain_lines` (`leafpeek/builtin/gain_messages.py:216`),
`inventory` (`leafpeek/builtin/inventory.py:108`), `shop` (`leafpeek/builtin/shop.py:201`), `player_shop`
(`PlayerShopReader` in `leafpeek/builtin/player_shop.py`) and `descriptions` (`leafpeek/builtin/descriptions.py:221`). A test already
fails when a reader is added and the Debugger does not draw it (`tests/test_debugger.py:76-78`).

### Does any of it belong to another plugin?

No. The owner's line is that the Debugger keeps "the outlines around items in the inventory and in shops, with the
readout of what they are", and that "what belongs to a plugin's purpose (deals, market values, session progress)"
goes to that plugin. Checked against the table above:

- **Deals and market values** are not drawn by the Debugger. The Market Analyzer already draws its own marks on rows
  cheaper than usual, and its own rows (`leafpeek/plugins/market_analyzer/main.py:84-104`); its two overlay parts
  change those.
- **Session progress** is not drawn by the Debugger; the Progression Tracker draws its own panel
  (`leafpeek/plugins/progression_tracker/main.py:213-239`).
- **The player's own shop in another colour** (`main.py:71-78`) looks like the Market Analyzer's business but is not:
  it shows whether the reader's seller name matches the character's, which is a check of reading. It stays, under
  `show_player_shops`.
- **The gain lines** feed the Progression Tracker's counts, but what the Debugger writes beside them is what was read,
  line by line: a check of reading. It stays, under `show_gain_messages`.
- **The recent events** are what the core noticed, for checking the events; no plugin's purpose. They stay.

So nothing moves out of the Debugger, and no other plugin's part needs to take anything from it.

## Goals

1. Seven settings in the Debugger's `plugin.yaml`, all booleans and on by default, so that the Debugger looks exactly
   as it does today until the player changes one.
2. Every shape and every panel row the Debugger draws falls under exactly one of them.
3. A change applies at the Debugger's next drawing (it reads `plugin.settings` where it draws), without a restart.
4. Hiding a kind of drawing hides only what is drawn: the Debugger keeps collecting the recent events while their list
   is hidden, so turning it back on shows the latest ones.

## Non-goals

- **The way settings are declared, stored, checked and passed to plugins**, and `shown`, which hides the whole
  Debugger: the configuration part.
- **The settings window** that will offer Configure and Show/Hide for the Debugger: its own part.
- **Moving anything to another plugin**: nothing needs to (above).
- **Hiding single areas** (only the HP box, say) or single events. One setting per kind of drawing, as the owner
  listed them; a list of areas would need a list type, which the configuration part left out on purpose (its
  Non-goals).
- **Changing what is drawn** when a setting is on: shapes, rows, colours and the order of the panel stay as today.
- **Whether the Debugger starts with LeafPeek by default.** Today its `plugin.yaml` has no `on`, so it starts; the
  player's choice is remembered by `started` (configuration part). See Decision.

## Design

### The settings

Declared in `leafpeek/plugins/debugger/plugin.yaml` under `settings:`, in this order (the order the file shows them
in). All are `type: boolean`, `default: true`. The descriptions are the comments the player reads in
`settings/plugins/debugger.yaml`, each one line under 200 letters:

| Setting | Description (the comment in the file) | What it covers |
|---|---|---|
| `show_inventory` | Outline each item in the inventory and list what it is. | `inventory()`; and the inventory's red box with its reason when it was not read |
| `show_shops` | Outline each item in an NPC shop and list what it is and its price. | `shop()`; and the shop's red box when not read |
| `show_player_shops` | Outline each row of a player's shop and list its item, price and count. | `player_shop()`; and the player shop's red box when not read |
| `show_descriptions` | Outline the item description under the mouse and list what was read in it. | `descriptions()`; and the descriptions' red box when not read |
| `show_gain_messages` | Write beside each gain message at the bottom right what was read in it. | the box around `gain_lines`, green when read and red when not, the reason above it when not read, and the texts beside its lines (`main.py:125`, `129`, `135-140`) |
| `show_read_areas` | Draw a box around every other area LeafPeek reads, with its value or why it was not read. | every other area's box and label: the status bar's areas, the minimap, and the areas of readers that a player's own extension adds |
| `show_recent_events` | List the last things LeafPeek noticed, such as level-ups and deaths, in the Debugger's panel. | `noticed()`'s rows |

Decided here:

- **NPC shops and player shops are two settings**, not the one "shop analysis" the owner named. They are different
  windows with different readers, and the market work is about player shops, so a tester checking the player-shop
  reader can hide the NPC shop's outlines and the other way round. Both default to on, so nothing is lost by the split.
- **An item area that was not read follows the item's own setting**, not `show_read_areas`: turning
  `show_inventory` off removes everything about the inventory, including its red box. Today `boxes()` draws these
  (`main.py:123`); after this change it leaves them to the item's setting.
- **The names are those the configuration part proposed** (its table at lines 442-453), so that the plan for the
  settings window and the documents can name them already.
- **`show_read_areas` takes in the areas of a player's own readers** (any name not in `ITEMS`, `SAME_PLACE` or
  `gain_lines`), as `boxes()` draws them today. A new kind of reader that comes with LeafPeek must be given to one of
  the seven settings; the existing test (`tests/test_debugger.py:76-78`) is extended so that it says which.

### How the Debugger follows them

- `plugin.draw` reads `plugin.settings` at each drawing and draws only what is on. No `on_settings` function is
  needed: the configuration part fills `plugin.settings` before `on_start` and changes it when the host's `settings`
  message arrives, and the Python kit draws again at every state (`leafpeek/plugin.py:152-155`).
- `items()` and `boxes()` take which kinds are on as an argument, so that the tests can call them as today and with
  some kinds off. With everything on they give exactly what they give today.
- The events list (`last`, `main.py:152-155`) keeps collecting whatever `show_recent_events` says.
- With all seven off the Debugger draws nothing: no shapes and an empty panel, so the overlay draws no panel for it
  (`leafpeek/host/screen.py:175`, a panel is drawn only when it has rows) and the web page hides its frame
  (`leafpeek/host/web_page.py:54`). It keeps running; its button on the overlay still says it is on.
- These are the Debugger's own settings, so they change its drawing wherever it is shown: on the overlay, and in the
  web page's panel (`leafpeek run --page`) and the paired overlay of a server. `shown`, by contrast, is followed by
  the overlay only (configuration part).

### On a server

Nothing of its own. The settings are not `local`: a server's player has a `debugger.yaml` in their folder with the
same seven, changed through the `setting` message like any plugin's.

**The paired overlay cannot change them.** The overlay paired with a server has a token that allows `setting`
messages for `text_size`, `started` and `shown` only (configuration part, Design, and its "Changes after spec review"
list). So on a server the seven `show_*` settings are changed from the web app only; the paired overlay follows them
(it draws what the Debugger sends) but has no way to change them.

### Documents

- `docs/plugins.md`: the Debugger's row in the table of plugins says each of its drawings can be hidden, and a short
  list of its seven settings follows the table (or sits in the section the configuration part writes about settings).
- `docs/design.md:607` ("The Debugger shows every value; a test fails when a new reader is not added to it"): add
  "under one of its settings".
- The capability record `tools/overlay`: its description says each kind of drawing can be hidden by a setting.

## Acceptance criteria

Each is checked by an automatic test unless it says otherwise. "Made states" means states built in the test, as
`tests/test_debugger.py` builds them today.

1. **Declared.** `leafpeek/plugins/debugger/plugin.yaml` declares exactly `show_inventory`, `show_shops`,
   `show_player_shops`, `show_descriptions`, `show_gain_messages`, `show_read_areas` and `show_recent_events`, in that
   order, each `type: boolean`, `default: true`, with a description of one line under 200 letters. Starting a host
   with an empty LeafPeek folder writes `settings/plugins/debugger.yaml` holding `started`, `shown` and those seven,
   all `true` (read back with `yaml.safe_load`).
2. **All on is today's drawing.** With every setting `true`, the Debugger's drawing for each made state in
   `tests/test_debugger.py` is the same list of shapes and rows as before this change (the existing tests pass
   unchanged, and one test compares the whole drawing of a state holding every kind of area, item and an event).
3. **Each setting hides only its own.** For each of the seven, with that one `false` and the rest `true`, on one made
   state holding an inventory, an NPC shop, a player shop, descriptions, gain lines, a status-bar area that was read, a
   status-bar area that was not read (with a reason), and one recent event: the drawing is the all-on drawing less
   exactly the shapes and rows the table in Design gives that setting, and nothing else. The same is checked on a
   second made state in which `gain_lines` was not read (it has a reason): `show_gain_messages: false` removes its red
   box and reason and nothing else, and every other setting off leaves them.
4. **Item areas not read.** With an `inventory` area that has a reason: `show_inventory: false` draws no box or text
   for it, and `show_read_areas: false` with `show_inventory: true` still draws its red box and reason. The same for
   `shop`, `player_shop` and `descriptions` with their own settings, and for `gain_lines` with `show_gain_messages`.
5. **A player's own reader.** An area named `my_reader` (not one of LeafPeek's) is drawn with a box under
   `show_read_areas: true` and not at all under `false`.
6. **Every reader has a setting.** The test at `tests/test_debugger.py:76` is extended: each reader name of
   `BUILT_IN_EXTENSIONS` belongs to exactly one setting's kinds (or to `SAME_PLACE`, drawn by the name's label).
7. **Events kept while hidden.** With `show_recent_events: false`, 3 events arrive; then the setting changes to
   `true`; the next drawing lists those 3.
8. **Applies without a restart.** With the Debugger running under a host, a `setting` message
   `{"owner": "debugger", "name": "show_inventory", "value": false}` makes its next drawing for a state with an
   inventory hold no inventory outline or row; the plugin was not restarted.
9. **All off.** With all seven `false`, the drawing has no shapes and an empty panel, the overlay's shapes for the
   view hold no Debugger panel or handle, and the plugin is still running (it still gets states).
10. **Documents.** `docs/plugins.md` lists the seven settings; `docs/design.md:607` says each reader is shown under
    one of the Debugger's settings; the `tools/overlay` capability record says each kind of drawing can be hidden.
11. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.
12. **QA, by hand** (the owner, with the game open): in `settings/plugins/debugger.yaml`, set `show_inventory: false`
    with the inventory open: within about 3 seconds its outlines and rows go, and everything else on the overlay
    stays visible. (A panel that was never dragged may shift sideways when the panel beside it empties or comes back;
    that is how the overlay places panels today, `leafpeek/host/screen.py:95-97` and `:174-178`, and not part of this
    change.) The same with a shop, a player shop, an item's description, a gain message, the status bar, and the
    recent events.

## Risks

- **A future reader that comes with LeafPeek has to be placed under a setting**; criterion 6 makes the test fail
  until it is.
- **The Debugger drawn the same on the web page as on the overlay**: hiding the inventory on the overlay also hides it
  on `--page`. Acceptable, since both are for checking reading and the player asked for the drawing to be hidden; a
  setting per display is not asked for.
- **Seven settings is more than the owner's three**; each is on by default and explained in its comment, so an
  untouched file behaves as today.

## Decision

1. **The Debugger stays on by default for now** (the orchestrator, 2026-12-08, deciding in the owner's place as the
   owner asked; recorded in a comment on this item). The owner said each plugin's own overlay is "shown when the
   Debugger is off", which suggests the Debugger is for checking and would be off in normal play; but the owner is
   the only player today and uses it, and turning it off once is remembered (`started`, configuration part). Its
   default is reviewed before LeafPeek is first shared with other players, beside the automatic recordings that the
   configuration part adds to design section 18. Changing it then is one line, `on: false`, in its `plugin.yaml`.

## Changes after spec review 1

- **The unread gain-messages area** (its red box at `leafpeek/plugins/debugger/main.py:125` and its reason at `:129`)
  falls under `show_gain_messages`, as the other item areas that were not read fall under their own settings. The
  table of what the Debugger draws, the settings table, and criteria 3 and 4 now say so.
- **References corrected**: the configuration spec's Debugger table is at its lines 442-453; the player-shop reader is
  named (`PlayerShopReader`) rather than given a line number, since that file has changes not yet committed.
- **The open question on the default is now a decision** (above), from the orchestrator's comment on this item.
- **QA wording**: "everything else on the overlay stays visible", since panels that were never dragged can shift
  sideways when one empties (today's behaviour, `leafpeek/host/screen.py:95-97`, `:174-178`).
- **The paired overlay**: on a server the `show_*` settings change only from the web app, because the paired token
  allows only `text_size`, `started` and `shown` (Design, On a server).
- A new QA plan comment replaces the first one.
