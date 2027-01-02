# Running without an overlay, and showing plugins elsewhere

LeafPeek has three parts: the **core**, which reads pictures of the game; the **plugins**; and the **displays**, which show the plugins. They exchange JSON messages. On the computer with the game there must be only what takes or shares its pictures, and the overlay, which is optional.

The core and the plugins can run in these places:

- **In the player's browser:** a web page runs both. This is the way for players. LeafPeek's reader sends no picture anywhere; the page around it is its maker's, and could ([LeafPeek's reader in a page of your own](#leafpeeks-reader-in-a-page-of-your-own)). An overlay on the same computer can draw what such a page reads, if the page's maker has built that in ([below](#the-overlay-for-a-page-in-your-browser)).
- **On a developer's computer:** `leafpeek run` shows the plugins on a web page there, and with `--overlay` on the game too.
- **On a server,** from pictures that the player's browser shares, with `leafpeek host-process`. This way will be taken out (decided on 29 December 2026).

[The README](../README.md#where-each-part-runs) shows where each part is, and [for-developers.md](for-developers.md) has an example for each way.

**The examples in Python on this page are for version 0.3.** From 0.4 on LeafPeek is one program and no Python package, so there is no `leafpeek.Host` to import. A server or program of your own starts [a host in a process of its own](#a-host-in-a-process-of-its-own), `leafpeek host-process`, whatever it is written in. The view, the messages and the settings described here are the same in both.

Anyone can build such a server or page as described here. Accounts, consent, privacy and encryption are up to whoever makes it. The pictures show other players' names and chat.

## The host

One `Host` is the core and the plugins for one player and one game. Make one for each player.

```python
import leafpeek

frames = leafpeek.PushInput()
host = leafpeek.Host(frames, "players/17")     # everything it writes goes in this folder
host.start()

frames.submit(png)                               # about 4 times a second, from any thread
frames.submit(png, again=True)                   # the same picture once more: keeps values current, confirms nothing
host.view()                                      # what every display shows now
host.send({"type": "click", "plugin": "progression_tracker", "id": "Start session"})
host.stop()                                      # plugins have 2 seconds to save
```

- Pictures must be PNG and show the game's window in full size. Others blur the letters, which are one or two pixels wide.
- `Host(frames, folder, plugins=[...])` takes folders with more plugins. Several hosts can share them.
- The player's settings are kept in `<folder>/settings/` (`core.yaml`, and `plugins/<name>.yaml` for each plugin; docs/plugins.md says
  what is in them), made with the defaults when missing. `Host(..., settings_folder=...)` puts them elsewhere. Settings marked `local`
  (the data folder, how many screenshots are kept, and whether recordings and debug pictures are saved) exist only with `local=True`, which
  `leafpeek run` passes on the player's own computer.
- The setting `pictures_per_second` exists only where LeafPeek takes the pictures itself (`LocalCapture()`), and in a web page. With a `PushInput`, your program sets the pace. Hand over 5 pictures a second at most, also to `leafpeek host-process`: there every picture counts, and the rules were not tried with more. `LocalCapture(rate=3)` decides it too, and the setting is then left out.
  While the game shows "Select a world/channel", `LocalCapture` takes up to 8 a second whatever was chosen, unless that is more. The view's `settings` do not change; `reading` then says how many really come.
- `host.engine` gives the values and events themselves (design section 12.2).
- `Host(..., reads=["player_shop"])` names the panels whose values your program takes from `host.engine`, by the names in docs/plugins.md, "What your plugin reads". Then only these, the
  status bar, the minimap and what the plugins that are on need are read. `reads=()` is for a program that takes none and only shows the view. Without `reads` everything is read, as before.
  A name that LeafPeek does not know raises `ValueError`. `leafpeek run`, `browser-app`, `host-process` and the reader in a web page use `reads=()`.
- `frames.submit()` returns the pixels it took. Handed over again with `again=True`, they need no second unpacking.
- `PushInput(pictures_from="windows")`, or `"mac"`, says which computer the pictures come from, so that the game's text is read with that
  computer's letters; without it, with a Mac's. `frames.pictures_from = "mac"` changes it at any time, before the first picture from there.
  A class built on `PushInput` may name it itself, with `pictures_from = "windows"` in the class; the program can still say another.
- `frames.surface = "window"` says what a browser shares, in its own word (`track.getSettings().displaySurface`), before the first picture of each share. The view's
  `share` tells it to displays (below). Without it an overlay draws nothing on the game.
- `Host(..., checking=True)` reads the pictures and starts no plugin until `host.begin()`, which starts those whose `started` setting is on. Until then each plugin's `on` is `false`, and its `started` says whether it will start. A `turn` changes that.
  `begin()` raises `ValueError` on a host that is not checking.
- `Host(..., hide_computer=True)` is for a player who is not at this computer: the logs and the view do not say where things are on it
  ("What a player's logs hide", below).

## The view and the messages

`view()` has `elements` (below), `picture` (width and height), `scale`, `status_bar` (its top), `areas`, `minimap_right`, `minimap_bottom`, `notices`, `notice`,
`settings` (the core's settings and their values, such as `font_set`), `reading`, `now`, `not_needed`, `silent`, `values`, `declarations`, `unsaved`, `icons`, `text_size`, `earlier`, `share`, `before_play`, and `plugins`. LeafPeek's own page server adds `controls` ("LeafPeek's own controls", below). Each
plugin has `name`, `title`, `short_title` (the name for a small space such as the overlay's dock, or `null`), `from` (below), `on`, `problem`,
its `started` setting, `started_again` (how often it was started again since LeafPeek began; only for a plugin that runs shut in, and only once it was), `no_room` (true while there is no room for a file that it wanted to keep, and else left out), `no_room_for_records` (true beside it where that file is the plugin's database, so that new records are not being kept, and else left out), `not_kept` (`{"since": …}` once there was no room for what came into its database, and that is lost: what came after that moment, in seconds since 1970, or everything where it is `null`. It stays until a display sends `seen`, and is else left out), `starting` (true while a plugin that keeps a database has not begun after 3 seconds, and else left out: it opens its records, which is no problem), `settings`, `own_page`, `groups`, `explains`, and what the plugin sent: `shapes`, `panel`, `web_panel`, `overview` and `data`
(docs/plugins.md).

- `elements` is the version of the description of what can be drawn, today 1. It rises when a part, a shape, a field or a word is added ([plugins.md](plugins.md#ui-parts)). A display that reads leniently can ignore it. A host of 0.4.0 or older does not send it, and its views
  hold what version 1 has.
- `from` says where a plugin comes from: `leafpeek` for one that came with LeafPeek, `file` for any other. The core works it out by itself, and nothing that a plugin says of itself changes it, nor its name.
  A plugin chooses its title, so a display that names plugins should show which are from a file, as the overlay does with the word "file" before the title. Take a plugin with any other word there, or with none
  in a view that has `elements`, for one from a file. A host of 0.4.0 or older sends neither.
- `reading` says how reading goes: `{"state", "reason", "per_second", "missed"}`. `state` is `waiting` (no picture yet), `reading`
  (pictures arrive) or `no_picture`. `reason` says why there is no picture: `window_gone`, `minimized`, `off_screen`,
  `permission_missing`, `timed_out`, `failed` or `stream_lost`, and `null` otherwise. `per_second` is how many pictures a
  second were read over the last 5 seconds, as a whole number, or `null` until pictures have arrived for 5 seconds in a
  row. It counts every picture, also those that are read for showing alone (below). A `timed_out` or `failed` picture changes nothing until LeafPeek's own notice "No pictures of the game are
  arriving" is due, 3 seconds later, so one slow picture does not show as "no picture". `picture` stays the size of the last
  picture; `reading` is what says whether pictures still arrive. 
  `missed` is true while such a brief failure lasts, and with the first picture after it: `areas` and `now` are then empty or not complete, and what they said before still holds, so a display
  keeps its lines. An older host does not send it.
- **A plugin can be off from the first start on,** as the Debugger is (`on: false` in its `plugin.yaml`). It is in the list all the same, with `on` and `started` `false`, so
  that a display can offer to turn it on.
- `now` says what LeafPeek reads of each panel of the game, or which part of it does not read and why ("What is read now", below). `[]` unless `reading` is `reading`.
- `not_needed` names the panels that are not read, since no plugin that is on needs them: `["shop", "player_shop"]`. It changes as soon as a plugin is turned on or off. Say it in place of "not in the picture",
  since `areas` has the place of such a panel while it is open, and `now` may say only that it is in the picture. `[]` when everything is read. An older host does not send it.
- `silent` names the plugins that are on and do not say what they need, or not so that LeafPeek understands it. Everything is read because of them. `[]` when there is none; an older host does not send it.
- `values` holds what was read from the status bar, the map and the world, whichever plugins are on: `{name: {"value", "age"}}`, with the names
  `level`, `exp`, `exp_percent`, `hp`, `hp_max`, `mp`, `mp_max`, `character_name`, `character_name_folded` (the name with
  every capital I written as l, read even where `character_name` is not), `job`, `map` (the map's name, from the minimap), `channel` (the channel, a whole number; absent whenever it could have changed, until the player opens the game's window "Change Channel"; its age says when it was last read there or at login, and does not make it old; an older host does not send it) and `server` (the world chosen at login, `Windia` or `Zenith`, whose age is always the time since then and does not make it old; an older host does not send it). `value` is a number or a text, the last
  one LeafPeek accepted. `age` is `null` when it was accepted from the newest picture, and otherwise how many whole seconds
  ago it was last accepted, counted on the host's clock. It can change with each picture, also to `null` and back, so a display takes it from the newest view each time. Show a value with an age as an old one: it may even be the character's
  before this one. A value not read since this character's play began is left out, and before any picture `values` is
  `{}`. `level` is also left out while LeafPeek counts the EXP without knowing the level, so `exp` and `exp_percent` can be
  there without it. When pictures stop, ages stay `null` until LeafPeek knows it: up to 3 seconds when they come from a browser, and
  about 4 when taking them on this computer keeps failing. (In Python, compare a value's `read_at` with
  `engine.state.picture_time`.)
- **How often to ask for the view.** `leafpeek run` reads 10 pictures a second until the player chooses, and up to 20 or as many as it can. `values` (but for `server` and `channel`), `per_second` and some of the plugins' `shapes` are of the newest picture. What else is read changes at most 5 times a second, `areas` and `now` too.
  LeafPeek's own page asks again 0.05 seconds after each answer, and its overlay draws 20 times a second, or 30 with no limit. Asking less often loses nothing but time. A host that is handed its pictures, such as `leafpeek host-process`, shows only what it counts too.
- `declarations` holds every setting this host takes in a `setting` message, so that a display can build a form with no
  other request: `{"core": [...], <each plugin's name>: [...]}`, in the order of `plugins`. Each setting is `{"name",
  "type", "default", "description", "minimum", "maximum", "restart"}`, in the order its file lists them; `type` is
  `boolean`, `integer`, `number` or `text`, and `minimum` and `maximum` are `null` when it has none. A setting may also have `no_limit`, a number outside those limits that it takes as well and that means no limit: `-1` for
  `pictures_per_second`. Show it as such, and offer it only where the key is there. An older host does not send it. The core's `font_set`
  alone also has `choices` (`["auto", "crossover", "windows"]`), the only values it takes; `send()` refuses any other. A plugin's list begins with
  `started`. A setting marked `local` is listed only on a host made with `local=True`, as only that host takes
  it. Whole-number limits may be beyond what JavaScript holds exactly (2^53); read them leniently.
- `unsaved` names the settings whose values LeafPeek holds and uses but could not write to the settings file, by owner:
  `{"core": ["screenshots_kept"], "kill_counter": ["rows_shown"]}`. They are lost when LeafPeek ends. An owner without any is left out, so it is
  `{}` when every value is in its file. A name goes once a later write of that file works, or the player's own change to the file
  is taken in. `notices` says why the write failed.
- `icons` says which items' icons are ready to show, of the items that the plugins' tables name: `{"2000000": "3f9a01bc"}`, each ID with its
  icon's version. It is `null` when the player turned icons off, or this host has none ("Items' icons", below).
- A plugin's `settings` holds all its current values, `started` included; `own_page` is `true` when it brings a
  page of its own (`web/index.html`, below) and `false` when `host.page()` gives the page for any plugin, or cannot find out
  (the `web` folder cannot be opened, say; the log then says why, once until the reason changes).
- A plugin's `groups` are the drawings that a display can hide, in the order declared: `[{"name", "description", "shown"}]`. A shape, or a part at
  the top of `panel`, may have `when`, such as `{"recent_events": true, "details": false}`: draw it only while `recent_events` is shown and `details` is
  hidden. Keep the player's choices in the display; without one, a group is as its `shown` says. In the web library, `readView` does it. A plugin's own page gets the entry as it is, so it does this itself.
- A plugin's `explains` has the numbers, from 0, of the parts of its `panel` that tell the player what does not read (docs/plugins.md, "Saying yourself what does not read"). A display that shows the sentences of
  `now` beside the panel can leave them out.
- `text_size` is the size that an overlay said last (the message `text_size`), or `null` when none has since this host started, or since one said
  that it goes. An overlay that sees `null` says its own, at most once a second.
- `earlier` is what the player chose about the overlay before it kept its own settings, by owner, from names left in the settings files:
  `{"core": {"text_size": 1.2, "capture_delay": 3}, "debugger": {"shown": false, "show_shops": false}}`. `show_<group>` is given for the plugin's groups
  only. A display takes it over where it has no choice of its own. It is `{}` when there is nothing.
- `share` says what the pictures show: `null` when they come from no browser, so that a picture is the game's drawing area. From a browser it is `{"surface": "window"}`,
  `"monitor"` (a whole screen), `"browser"` (a tab) or `"unknown"` (the browser did not say, or said something else). A browser's picture of a window holds its **title bar**,
  whose height nobody tells. The kind is that of the picture that `picture` and `areas` come from, and `"unknown"` before the first. A display that draws on the game must therefore lay such a picture on the whole window, and one of anything else nowhere
  ("Where it draws", below). A web page can ignore it.
- `before_play` is true while the game shows the login, "Select a world/channel" or "Select a character", and until your character stands in the game. Only the world and the channel are read on these screens (`server` and `channel` in `values`), and the game has buttons of
  its own there, so a display that draws on the game should make itself small. They are recognised only at some window sizes ([compatibility.md](compatibility.md)); at any other it stays false. An older host does not send it. A web page can ignore it.

- `areas` holds what each reader read in the last picture, as `{name: [x, y, width, height]}`: the shops, the inventory, the gain
  messages, the status bar's texts, the minimap and the rest. The overlay keeps its own drawing clear of them.
- `minimap_right` is the minimap's real right edge, from its WORLD button, or `null` when the minimap is not found. The
  `minimap` area is wider than the minimap itself, so a display that keeps clear of the minimap uses this edge. It is there while an announcement runs across the top of the game, too, but for a browser's pictures.
- `minimap_bottom` is where the open minimap ends below, its map's picture included, or `null` when the minimap is not found or its
  lower edge was never certain. The `minimap` area ends below the title, so a display that draws under the minimap uses this edge.
  While something covers the frame's right border, the last certain edge stays. A minimized minimap ends just below its bar.
  Where pictures come in parts (`browser-share --less`), the edge is read from whole pictures only: after the minimap is opened it stays at
  the bar until the next whole one, 2 to 5 seconds later.
- `notices` are `[{"text", "tone"}]`: the core's problem as a `warning`, and each report from the settings as `warning` or `info`.
  An interface drawn at a size that LeafPeek does not read (UI Size) is no notice, though the engine gives the events `problem` and `problem_ended` for it: `now` says it at the status bar.
  `notice` is the same texts joined, kept for older displays; a display that finds no `notices` shows `notice` as one warning.
Places are in pixels of the picture. A view is plain JSON; ignore what you do not know, since there may be more later. A few keys must be
known, though ("Keys that a display must know", below).

**What is read now.** `now` has an entry for each panel in the picture:

```json
[{"panel": "descriptions", "title": "Item descriptions", "reads": null,
  "unread": [{"text": "The mouse pointer lies on the line of the name of the item, which does not read.",
              "do": "Move the mouse a little up or down.",
              "short": "The pointer is on the item's name: move it",
              "told_by": [{"plugin": "market_analyzer", "at": [[1]]}]}]},
 {"panel": "player_shop", "title": "Player shop", "reads": "The seller's name and every row in sight are read.", "unread": []}]
```

- **A panel without an entry is not in the picture.** That is no fault. One that is open but of which nothing reads, such as item details whose name the mouse pointer hides, has an entry, though `areas` has no place of it.
  Where a program sends only what changed ("Sending less"), such a panel is looked for only in whole pictures. Its entry stays until the next whole picture, up to 5 seconds, and no sentence says why nothing reads.
- `reads` says what is read of it. It is `null` while something of it does not read, and always for a panel whose reader does not say which parts fail. Say then only that it is in the picture.
- `unread` has the sentences about what does not read, the most important first. `do` is what the player can do, or `""`.
- `short` is the same in at most 48 letters. It is `""` for what is no fault, such as a row under the item details: a place with little room then says nothing.
- **The words are complete.** Show them as they are; they are in `leafpeek/reasons.yaml`. They never hold text from the game.
- **They are calm.** A part is named once it has failed for one reason for a second, and no longer with the first picture in which it does not. What comes and goes beside it does not hold it up.
  A picture that could not be taken empties `now`, and what was said before it comes back with the second picture after it; `reading` says `missed` until then.
  That rows of a shop are covered is said after five seconds, and without their numbers, since the item details cover other rows with every movement of the mouse.
- `told_by` names the plugins that run and tell all of it themselves in what they draw now. `at` has a list for each reason of the sentence, and for each stat or row that it names: the numbers, from 0, of the parts of the plugin's `panel` that tell it.
  A display that draws one part of each list leaves the sentence out, so that the player does not read it twice. A part in a hidden group, on a folded card or behind "N more" is not drawn, and the overlay's line
  then stands. LeafPeek's page shows all sentences on its Overview, and leaves the parts named in `explains` out of the plugins' cards that it makes from the panel. Beside the Overview's heading stands one `short`: the first whose `do` is not empty, else the first there is.
- An older host has no `now`. `areas` then says which panels are in the picture, and nobody says more.

**`panel` is UI parts** and **`shapes` are `outline`, `label` and `line`**, as docs/plugins.md ("UI parts") describes them.
The host has checked them, and has turned the forms from before UI parts into these: a plugin's old row is a `row` part with
`mono: true` and `mark: "none"`, its `box` an `outline` and its `text` a `label`, each with a tone where its colour has one,
or else with its own `colour`. A converted row keeps `colour` only in that case; a typed row never has one.

**`web_panel` is parts for web pages alone**: UI parts like `panel`, checked the same way, or `null` when the plugin sends none.

- A display that gives a plugin a page of its own draws `web_panel` there in place of `panel`, unless it is `null` or missing (an older host
  has no such key). An empty list is a page with nothing on it.
- A display with little room, such as an overlay, draws `panel`.
- What is clicked, typed or paged in either is sent alike: no id is in both.

**`overview` is the plugin's card among the cards of others**: UI parts, checked the same way, or `null` when the plugin sends none.

- A display that shows many plugins at once draws `overview` for each. Where it is `null` or missing (an older host has no such key), it takes something short from `panel`, as LeafPeek's page does. An empty list is a card with
  nothing on it.
- LeafPeek's page puts these cards first. While such a plugin has a `problem`, or was just turned on, its `overview` can be `null` for a moment, so the page remembers which plugins have given one, and leaves the card in its place.
- An id in it can also be in `panel` or `web_panel`, and does the same there. No part of it has a `when`.

**Reading it.** A display must still read leniently, since a newer host may send what it does not know. In TypeScript,
`readView` of the web library does it for you, and never throws, whatever it is given:

- a key it does not know is dropped, and an optional field it cannot read takes its default;
- a part of a type it does not know, or missing a field it needs, becomes `{"type": "notice", "tone": "unknown", "text":
  "Needs a newer LeafPeek"}`;
- a shape of a kind it does not know, or missing a field it needs, is left out;
- a number outside ±(2^53 − 1), or not finite, is missing; a value it cannot read is empty text, and a chart point it cannot
  read is left out;
- a tone it does not know is `neutral`, a mark `auto`, and a strength out of range 3;
- a row's `wrap` is given only when it is `true`, and left out otherwise. LeafPeek's web panel breaks such a row at the
  page's width (`white-space: pre-wrap`) and draws every other row on one line;
- `web_panel` and `overview` are `null` when they are missing or not a list;
- a value's `item` is given only when it is a whole number from 1 beside a text or a button, and left out otherwise.

**Keys that a display must know.** Ignoring most keys only leaves something out. Without these, a display shows something wrong:

| Key | What a display that ignores it shows |
|---|---|
| `when` on a shape or a part of `panel`, with the plugin's `groups` | drawings that are meant instead of one another, all at once: the Market Analyzer's labels lie on top of each other. What is hidden at first is shown too |
| the tone `remembered`, and `age` in `values` | what was read before, as if it were read now |
| `problem` | a plugin's last good drawing, as if it were a new one |
| `reading` or `notices` | the last values, as if pictures of the game still arrived |
| `share`, for a display that draws on the game | every mark too low, by the height of the title bar, or anywhere when a whole screen is shared |

`readView` in the web library handles `when`. The view has no second form for a display that does not know it.

A reader in another language passes the same cases: `tests/ui_parts/display.json` (what a reader gives for each view) and
`tests/ui_parts/formats.json` (how numbers, prices, ages and clock times are written). Count letters as Unicode code points.

**`problem`** is a crash's reason when there is one, and otherwise why the plugin's last drawing was refused, by place
(`Kill Counter's drawing was refused: panel 2, table, row 14, cell 3: a price below 0 (LeafPeek 0.2.0)`); its last good
drawing stays in the view meanwhile. Show it with the plugin.

A display can send:

| | |
|---|---|
| `{"type": "click", "plugin": …, "id": …}` | a button, a table row with an `id` or a chip of the plugin was clicked |
| `{"type": "input", "plugin": …, "id": …, "text": …}` | text was typed in an `input` part and sent (at most 200 letters) |
| `{"type": "page", "plugin": …, "id": …, "offset": …}` | another page of a paged table was asked for: `offset` is a whole number from 0 to 2^53 − 1 |
| `{"type": "setting", "owner": "core", "name": "font_set", "value": "windows"}` | change a setting, of the core (`core`) or of a plugin (its name), and write it to its file |
| `{"type": "turn", "plugin": …, "on": true}` | turn a plugin on or off; also writes its `started` setting |
| `{"type": "seen", "plugin": …}` | the player has seen the plugin's `not_kept`, which goes from the view |
| `{"type": "icons", "ids": [2000000, 2000003]}` | "I show these items and have no icon for them": 1 to 500 IDs. A host without icons takes it and does nothing |
| `{"type": "text_size", "size": 1.2}` | said by an overlay, for the labels that plugins place on the game. The host only remembers it while it runs, and writes it nowhere. With two overlays, the size said last counts. `"size": null` says that an overlay goes: the host forgets the size, and one that stays says its own |

A click on a button that the plugin has not drawn is lost, and nothing says so. Wait until `panel` has it.

A `setting` for an unknown owner or name, with a value its declaration does not allow (`7.0` or `true` for a whole number), or for a
`local` setting on a host made without `local=True`, raises `ValueError` and changes nothing. So does a `click`, `input` or `page`
for an unknown plugin, an `id` that is not text or is over 500 letters, a `text` over 200 letters, an `id` or `text` with half a
letter in it (a lone UTF-16 surrogate), or an `offset` that is negative, not whole, `true`, or above 2^53 − 1. A `setting` or `turn` that turns a
plugin on starts it even when it was turned off after crashing. `send()` raises `ValueError` for anything else too, so messages from a browser can be passed on as they are. Limit how often a browser may send them, and pictures, as for any request.

### Items' icons

A table's cell can have an `item`, the ID of the game's item it is about. The host has already looked it up: a cell whose plugin named an item without a
certain icon has no `item`, so a display needs no table of names.

1. The display draws the table. Where a cell's `item` is not in the view's `icons`, it keeps a place for the icon and sends the ID in an `icons`
   message, and again after a minute, not sooner, if it is still missing: a message can be lost. Send only the items of rows that are drawn,
   and not of what is folded: each one is a download from another web site.
2. The host looks in its folder, and downloads the icon if it is not there. This takes a while, or fails, and nothing waits for it.
3. A later view has the ID in `icons`, and the display draws the icon. A changed icon has another version.

While `icons` is `null`, draw such a table as one without items, and send nothing. When it is `null` no longer, send again what is missing: turning icons
off forgets what was asked for. So does a restart of LeafPeek, so send it again after a lost connection too.

**The web library does this.** `App` shows the icons, and a page made from `Parts` alone does with `ItemIconsProvider` around it, given `readView(view).icons` and
a way to send. Without one, names show alone.

**The overlay of `leafpeek run` does this too,** with the pixels from its own host's memory. The overlay for a page has only the views, which hold
no pictures: it shows names alone and asks for nothing.

**On `leafpeek run`'s page** an icon is at `/item-icons/<ID>-<version>.png`, and any other address there is 404. A browser may keep it for good. Requests
from another web site get 404, and asking for an address never starts a download.

An icon is at most 128 pixels on a side. The icons are the game's artwork, © Nexon: a display that shows them should say so.

**A server for several players** can keep one `ItemIcons` for all of them, which needs no `Host`, in a part that has a network. `leafpeek host-process` has none:
its views have `item` and `icons: null`. The server then takes the `icons` messages itself (`want`), puts `icons` into the views it passes on
(`versions`), answers the pictures' addresses for signed-in players (`png`), and counts those messages in its limits.

## On a web page

**Plugin pages are going** (the plugin-architecture item): `host.page()` and plugins'
`web/index.html` will be removed, and pages will draw each plugin's panel from its UI parts. New plugins should describe
their UI with UI parts.

`host.page("progression_tracker")` is an HTML file that shows the plugin: its own `web/index.html` if it has one, and otherwise one that shows the panel of any plugin (its `panel`, never its `web_panel`). It raises `OSError` when it cannot find out which. Put it in an iframe with `sandbox="allow-scripts"`, which keeps it away
from your site's cookies, and exchange these with `postMessage`:

| | |
|---|---|
| `{type: "ready"}` | from the plugin's page: send it the latest view now |
| `{type: "view", plugin: …}` | to the plugin's page: its part of the view |
| `{type: "click", id: …}` | from the plugin's page |

```html
<iframe id="tracker" sandbox="allow-scripts" src="/plugins/progression_tracker"></iframe>
<script>
  const frame = document.getElementById("tracker");
  addEventListener("message", event => {
    if (event.source !== frame.contentWindow) return;        // the only way to tell who sent it
    if (event.data.type === "ready") sendLatestView();       // frame.contentWindow.postMessage({type: "view", plugin}, "*")
    if (event.data.type === "click") sendToServer({type: "click", plugin: "progression_tracker", id: event.data.id});
  });
</script>
```

The page for any plugin, `panel.html`, takes its colours from LeafPeek's shared look through a link to `/look.css`, which
`leafpeek run` serves (the file is `leafpeek/look/look.css`); serve it beside the page. A host in a process of its own
(below) puts `look.css` inside `panel.html` instead, since a program elsewhere cannot fetch it.

LeafPeek's own page is a web app built from the web library (`@leafpeek/web`, in `web/library/`) and served from
`leafpeek/host/web/app/`. It draws every plugin's UI parts itself, so `leafpeek run` answers `/plugins/<name>` (the name
percent-encoded) only for a plugin with its own `web/index.html`, and 404 for the others; `host.page()` still gives
`panel.html` for those, for displays of your own. Beside `/look.css` it serves `/look.json`, the look's data, from which the
app takes its marks, and `/mark.svg`, LeafPeek's mark.

Send the file with the header `Content-Security-Policy: sandbox allow-scripts`. Otherwise a plugin's page that somebody opens by itself, outside the iframe, runs as a page of your site, with the player's login.

**A web app of your own can show the same pages.** `App` of `@leafpeek/web` draws the sidebar, the Overview, Settings and each plugin's page from a
`Connection`, which you write if `PollingConnection` does not fit. Import `@leafpeek/web/look.css` and `@leafpeek/web/styles.css` with it.

- **Addresses:** `route` says which page is drawn, `go` is called when the player chooses another, and `href` writes a link's address.
- **When a game first has to be shared,** let the connection's state be `not_shared` until one is. Every page then says that no game is shared, and nothing looks
  wrong. `howToShare` is what you want to stand there: a button, or a sentence.
  If the connection has a view beside that state, `App` draws the page of each plugin whose entry has `without_game: true`, with `howToShare` above it, and lists only these plugins in the sidebar. Of all else in the view nothing is drawn. So gives it a reader that looks (["Without a game"](#without-a-game)).
- **For a page of your own beside the sidebar,** give `route={null}` and the page as `App`'s children. It is drawn whatever the connection does. Put the link to it into `foot`.
  The classes `lp-page-head` (around the `h1`), `lp-card`, `lp-card-title`, `lp-card-text` and `lp-button` give it LeafPeek's look.
- **What your app itself has to say,** such as that a new version of it is out, goes into `notices`, a list of texts with a tone:
  `[{ text: "There is news.", tone: "info" }]`. They stand above every page, yours too, whatever the connection does.
- **For buttons of your own above every page,** such as one that stops a share, give them as `top`. They stand above the notices, and are never dimmed when the values below are old.
- **When the library's sentence about the connection does not fit your app,** give your own as `says`: `{ text: "Checking the window", tone: "neutral", banner: false }`. It takes that sentence's place in the
  sidebar, as the heading of the pages while no game is shared, and, with `banner: true`, above every page. Without it, or with null, the library's own stands there.
- **LeafPeek's version** stands in small text under its name when you give it as `version`: `version="0.2.0"`. Without one, `App` shows the version that the view's `controls` name, and where there are none it shows nothing.
- **How many pictures a second are read** stands under the version, such as `10 FPS`, from the view's `reading.per_second`. It counts every picture that is read. `App` changes it at most once a second, and leaves it out while
  nothing is read, while the connection is not there and while your app gives `says`. The sentence about the connection does not name it, since a screen reader speaks each change of that sentence.
- **For a page outside `App`,** `Brand` draws LeafPeek's leaf and name, with the link to its source on GitHub. It takes `version` too.

```tsx
<App connection={connection} look={look} route={route} go={go} href={href} foot={<a href="/about">About</a>} howToShare={<ShareButton />}>
  <header className="lp-page-head"><h1>About</h1></header>
</App>
```

LeafPeek's own page posts each message to `/send` as JSON. It answers `204` when the host takes it, and otherwise `400`
with plain text (`text/plain; charset=utf-8`): the host's own reason when `send()` refused it ("core's log_files_kept must
be a whole number from 0 to 20, not 99"), or "Not a message LeafPeek understands." when the body is not JSON, not UTF-8,
or has no `Content-Length` of plain digits, or one above 10,000; such a body is not read at all.

A request that stops sending for 10 seconds, such as one whose body is shorter than its `Content-Length`, is closed
without an answer, and so is an answer that takes longer than 10 seconds to write; LeafPeek's own page never does either.

The page answers at http://127.0.0.1:8770 and at http://localhost:8770, the two names for this computer. Any
other name, even one that points at this computer, is refused (403), so that no other web site can reach the page through a
name of its own; a message to `/send` is taken only from a page opened at the same name.

`leafpeek run`, `browser-app`, `browser-share` and `browser-check` do not start on a port that another program, or another LeafPeek,
already serves at 127.0.0.1 or, with `--network`, at the computer's home-network address; `--port` picks another. `run` and
`browser-app` both use 8770 unless told otherwise, so to run both on one computer, give one of them `--port`. In a program of your
own, `web_page.serve` and `web_page.listen` raise `OSError` for such a port.

### LeafPeek's own controls

The page of `leafpeek run` and `leafpeek browser-app` can also ask the program itself for things: its **Controls** page captures the
game's picture, opens the captures and LeafPeek's log, links to the issues page and shuts LeafPeek down, and each form under Settings
opens that owner's settings file and log.

**They belong to the program, not to the host.** `leafpeek host-process` refuses these messages, and its view has
no `controls`. A page whose view has none shows none of this. So a server and your own program do not have them, and `leafpeek run` does.

**The messages** go to `/send`. Each has exactly these keys, and never a path:

| Message | Does |
|---|---|
| `{"type": "control", "do": "capture", "delay": 5}` | saves the newest picture after 0 to 30 whole seconds |
| `{"type": "control", "do": "cancel_capture"}` | ends that wait |
| `{"type": "control", "do": "open", "what": "logs", "owner": "core"}` | opens a place on this computer: `logs` or `configure` of `core` or a plugin, or `screenshots` of `core` |
| `{"type": "control", "do": "shut_down"}` | shuts LeafPeek down |

`204` means that it was asked, not that it is done: the program does it a moment later, and the view says what came of it. A refusal is
`400` with its reason:

| Reason | When |
|---|---|
| "Only a page on the computer that runs LeafPeek can do this." | the connection comes from another computer, whatever its headers say |
| "This LeafPeek cannot do that." | the program does not offer it, as `browser-app` offers no Capture |
| "A capture is already under way." / "No capture is waiting." | one is counted down or written / there is none to cancel |
| "There is no plugin 'x'." | `owner` is not one of the host's |
| "Not a message LeafPeek understands." | any other key, name or number |
| "LeafPeek is shutting down." | every message of any type once it is ending, since the host would not handle it |

**The view's `controls`**:

| Key | Holds |
|---|---|
| `here` | whether the page is on the computer that runs LeafPeek |
| `can` | what is offered: `capture`, `screenshots`, `configure`, `logs`, `shut_down`; nothing elsewhere |
| `started_with`, `version`, `report` | the command LeafPeek was started with, its version, and the issues page's address |
| `captures_in` | the captures' folder, or null |
| `capture` | null, `{"state": "counting", "left": 4}`, or `{"state": "saving", "text": …}`, also with `saved` or `failed`; the overlay's own captures too. Once a new one is asked for, an earlier one is not told again, so it is null after a cancel |
| `wait` | the seconds a capture can wait, as `{"last": 5, "most": 30}`: those last asked for on a page since LeafPeek started, and the most; null without Capture. The overlay's own wait is another |
| `told` | why a place could not be opened, as `{"text", "tone"}`, each for 10 seconds |
| `stopping` | whether LeafPeek is ending, whoever asked |

A page on another computer is given no path and none of `can`, `capture`, `wait` and `told`.

**Never forward the page's connections on the computer that runs LeafPeek** (a proxy or a tunnel there, for example to give the page an
HTTPS address): every computer that used it would count as this one.

## Choosing the game's window in a page of your own

The share kit, `@leafpeek/web/share`, opens the browser's window chooser and gives your page the pictures of the window that the player chose. It takes no sound, sends nothing and
keeps nothing. Reading the pictures is not its part. It works in Chrome, and should in Edge, on a computer (`docs/compatibility.md`), on a page at `https` or on `127.0.0.1`.

**On the page.** Call `chooseWindow()` in the player's press and wait for nothing before it, since the browser opens its chooser only shortly after a press.

```ts
import { chooseWindow, missing, type Share } from "@leafpeek/web/share";

async function share(worker: Worker) {        // called in the press
  if (missing().length > 0) return;           // ["MediaStreamTrackProcessor"], say: this browser cannot share
  let share: Share;
  try {
    share = await chooseWindow();
  } catch {
    return;                                   // nothing is shared; NotAllowedError: the chooser was closed, or the system refused
  }
  worker.postMessage({ pictures: share.pictures }, [share.pictures]);
  await share.ended;                          // "page" after share.stop(), else "browser"
}
```

**In the worker,** `NewestPicture` holds the newest picture until you take it. Close each one that you take, or the browser stops giving new ones.

```ts
import { NewestPicture } from "@leafpeek/web/share";

const newest = new NewestPicture(pictures, { arrived, ended }); // arrived() after each new picture, ended(error) once
const picture = newest.take();                                  // a VideoFrame, or null
picture?.close();
```

- **The pace is yours.** About 10 pictures a second come while the window changes, and none while it stands still.
- **The size can change during a share,** when the window is made larger or goes to another screen. Each picture says its own: `displayWidth` and `displayHeight`.
- **A window's picture holds its title bar.** The kit does not say where the game begins in it.
- **`share.source()`** gives the kind of share (`window`, `monitor`, `browser` for a tab, or `unknown`) and the scale of the shared screen, 2 on a Retina screen, or null. Ask again when the size changed.
- **`share.browser`** is the text that the message `B` of `leafpeek host-process` takes (below): it names the browser, and at its end the system.
- **Call `missing()` in a press or an effect,** not while a Next.js server renders the page: a server has none of the browser's functions, so there it names them all.
- **Each call of `chooseWindow()` makes a share of its own.** A second press gives a second share beside the first, so switch the button off from the press until the share has ended.
- **If the player leaves your page's view while the chooser is open,** the share still arrives. Remember that they left, and call `share.stop()` on it at once. Closing the tab ends a share by itself.
- **The end has three parts.** After `share.ended` the browser takes no more pictures, but your worker may still be reading the last one, even after its own `ended`. What must not change while the
  game is read waits for all three: `share.ended`, the worker's `ended`, and the end of the reading under way.
- **If your worker fails,** the share goes on. Call `share.stop()`, also in the worker's `onerror`. A worker that has died sends no `ended`: end it with `worker.terminate()`, and take that as the reader's end.

**To try it,** run `npm run build` at the repository's root, then give out the folder `web/library` with any web server on this computer, at port 8790 for example, and open
<http://127.0.0.1:8790/try/share.html>. "Use a made-up picture" needs no share.

## LeafPeek's reader in a page of your own

`@leafpeek/web/reader` runs LeafPeek in the player's browser: the engine, the host and the plugins, in a worker of your page. No picture and no value leaves the browser. **With `keep`
it saves settings, records and sessions in the browser** ("Keeping a player's data", below). Without it, everything lies in the worker's memory only, and is gone when the reader ends.

**You need** the reader's files on your own site ([browser-reader.md](browser-reader.md) says how to make them and give them out), and a page at `https` or on `127.0.0.1`.

```ts
import { BrowserReader } from "@leafpeek/web/reader";
import { chooseWindow } from "@leafpeek/web/share";

const reader = new BrowserReader("/reader/<version>/worker.js"); // it begins to load at once
// <App connection={reader.connection} … /> shows the view, as with any other connection

async function share() {                                         // called in the press
  const error = await reader.read(await chooseWindow());         // settled when the share is over: null, or what went wrong
}
```

| | |
|---|---|
| `reader.connection` | The `Connection` for the library's `App`. `not_shared` before the first share. After a share the values stay, with their age. |
| `reader.current()`, `reader.subscribe(listener)` | Loading, ready, failed or ended, and why; and the numbers of the last look at the window: its picture's size, milliseconds, pictures a second, why a picture was not read. |
| `reader.read(share)` | Reads one share at a time, also one that began while the reader still loads. It is settled when nothing of the share is read any more, so then the game's window may change. It stops the share if the reading ends first. |
| `reader.begin()` | For a reader made with `{ checking: true }`: lets the plugins start ("Checking first", below). |
| `reader.lines()` | The log as a list: the last 2,000 lines that the reader wrote into the browser's console, each cut at 2,000 characters. Also after the reader has failed or ended. |
| `reader.silent()` | For how many milliseconds the reader has said nothing although it should. |
| `reader.take()` | For a reader made with `waits`: takes the player's part over from another tab (below). |
| `reader.takePicture({ after, signal })` | A picture of the shared window for somebody else, without the names that LeafPeek knows the place of ("A picture for somebody else", below). |
| `reader.hand(plugin, data, answered)` | Hands a plugin something to show that your page has from elsewhere: anything that JSON can hold, up to 4,000 bytes. The plugin draws it wherever it draws, also on an overlay (docs/plugins.md, "What a page hands a plugin"). It is written into no log and no file. A plugin has it only while it runs, so hand it over again after `begin()` and when the plugin is turned on. False when it was too large or the reader is not ready. Else `answered`, if you give it, is called once with whether the plugin has got it: null when it has, `"not running"` when no plugin of this name runs now, so that you can try again later, or `"names"` when the plugin is one that the player loaded from a file. Such a one gets nothing from a page, since other players' names can be in it, so do not let the player wait for it. LeafPeek keeps the last one for its own plugin of that name, should that take its place back. |
| `reader.plugins` | Plugins that the player loads from files ("Plugins from files", below). |
| `reader.finish()` | For a page that is about to go: ends the share and LeafPeek, whose plugins save, then saves for the last time and ends the reader. Settled with null once all is safe, or when somebody has deleted what was kept, else with the reason. The reader then stays, and `finish()` tries once more. One reason is `BROKE_AT_ITS_END`, a sentence for the player: LeafPeek had a fault while it closed, so what it noted in the last seconds can be missing. All else is saved and another tab can go on, so show it as it is, without "could not be saved"; the next `finish()` is settled with null. |
| `reader.goOn(answer)` | The player's answer when what is kept is damaged or from a newer LeafPeek: `"without the lost files"`, `"the older copy"` or `"keep nothing"` (below). |
| `reader.end()` | Ends it at once, without a save. Make a new `BrowserReader` to go on. |

- **Checking first:** `new BrowserReader(address, { checking: true })` reads the game and starts no plugin until `reader.begin()`, so that the player can first see in the view whether the game is read well. `begin()` may come while the reader still loads. It throws for a reader
  that was not made with `checking`, has begun already, or no longer runs. A later share of the same reader is not checked again.
- <a id="without-a-game"></a>**Without a game:** `new BrowserReader(address, { keep: "<part>", looking: true })` opens what the browser keeps for a player and shows it, for a page on which no game is shared. Of LeafPeek's plugins only those run that are of use without one, today the Market Analyzer.
  - **Its connection goes on saying `not_shared`,** now with a view, in which the entries of these plugins have `without_game: true`. Any other reader leaves the key out. `App` draws their pages.
  - **It takes no share:** `read()` stops it and refuses, and `begin()` throws. `looking` together with `checking` or `waits` is refused as well.
  - **The other plugins do not run,** and nobody can turn them on or change their settings meanwhile. No plugin from a file runs, and none can be loaded or removed.
  - **When the player then shares the game,** make a second reader with `{ checking: true, keep: "<part>", waits: true }`, hand it the share, call its `take()`, and `finish()` at the one that looks. Show the player what `finish()` says when it is not null, as in the next points.
  - **It has the part like any other reader,** and needs as much memory: over 800 MB with the most records that are kept. So begin it at a press and not by yourself.
  - **If your app gives the player a plugin from a file in the place of the Market Analyzer,** offer no such button: that one does not run here either, and the player would see no plugin at all.
- **One reader for each player:** with `new BrowserReader(address, { keep: "<part>" })` no two readers of a browser that name the same part run at once, in whatever tabs. The part is a name of your site's for one player: always the same for
  the same player, and another one for every other. The reader asks for it first, and loads LeafPeek once it has it. `current().keeping.state` is `opening`, `on` once the reader has it, or `elsewhere` when another reader has kept it for 5 seconds; this one then stays in line.
  A reader lets its part go only at its end, not when a share ends. What it keeps is stored under that name.
- **To take a player's part over from another tab,** make the reader with `{ keep: "<part>", waits: true }`. It loads and touches nothing. Hand it a share, and then call `reader.take()`: once it has loaded, it asks the reader that has the part to let go.
  `current().keeping.state` is `waiting` before, then `asking`, `opening` once it has the part, and `on`. When two ask at once, one gets `elsewhere`.
  - **Nobody takes a part by force.** The other reader ends its share and LeafPeek, saves, and lets the part go only when that save is confirmed. After 10 seconds the state is `unanswered`: the other one hangs or cannot save. This one stays in line, and goes on by itself when that tab is closed.
  - **The page that is asked** sees `current().leaving` become true, and `stage` become `ended` when all is saved. Call `reader.finish()` to learn how it goes: it makes no second save, and is settled with the reason when that one failed. The reader then stays with what is not saved, and `finish()` tries once more.
  - **End a reader that is not to take over any more** with `reader.end()`, for example when the player closed the chooser. Else it gets the part some day.
- **What a page can ask without a reader:** `heldElsewhere(part)` says whether a reader has the part, `whenFree(part)` is settled when none has it (look again then, since another one can stand in line), and `onTaken(part, listener)` calls you when
  a reader gets it. All three count the readers of your own page too.
- **What this browser keeps, for a page that wants to show or delete it:** `keptParts()` gives each part with the size of its files in `bytes`, counted once though there are two copies, null when that could not be read. `deleteKept(part)` deletes one and needs no reader. It is settled once all is gone, and fails when
  the browser refuses. A reader that runs lets go by itself and writes nothing back, but a tab that hangs holds the data until it is closed, so set a time after which you tell the player. End your own page's reader with `end()` first.
- **The pace** is the setting "Pictures per second", 2 without a choice, and always the newest picture. A slow computer reads fewer, since the reader rests after each picture for half the time that it took. After a minute of that,
  `current().look.slow` says so, and `SLOW` has a sentence for the player.
- **The places in the view are places in the picture,** its window's title bar included.
- **A picture that could not be read** is told in `look.problem`, and the next one is tried. That never ends the reader, however many come in a row. Only when LeafPeek itself breaks does the next point hold.
- **The reader starts again by itself** when LeafPeek breaks off, and goes on from what it had written. `current().restarted` is true for the next 5 minutes, and the view has a notice for the player meanwhile, so a page that shows the library's `App` has nothing to do. At the fourth time within 5 minutes it makes a last save and has failed ([browser-reader.md](browser-reader.md#when-it-breaks)).
- **A reader that says nothing** for 20 seconds or more hangs, or the browser has put it to sleep. Tell the player, and let them decide: ending it loses what is not saved.
- **A picture for somebody else,** such as whoever looks for a fault in what LeafPeek reads: `await reader.takePicture({ after: 5 })` takes it 5 seconds from now. The countdown goes on while your page is hidden behind the game.
  - **When there is one,** `taken` is true. `covered` holds one flat colour with only the parts that LeafPeek knows to be harmless: the level, the job, HP, MP and EXP; the rows of a player's shop; the game's own shop; and the inventory. `nearlyWhole` holds the whole picture without the names that LeafPeek
    knows the place of, for a page on which the player adds a part by hand. Both are red, green, blue and alpha, `width` × `height`. `found` is false when LeafPeek knew no part, and `view` and `look` belong to the same picture.
  - **When there is none,** `why` says it: `not a window` (only a window that is shared alone will do, since another program can lie over the game in a shared screen or tab), `share over`, `none` (no picture came yet, or the newest did not read to its end), `cancelled` (by `signal`, or by a second call),
    `late` (no answer within 10 seconds after it was due) or `not running`.
  - **Nothing of it leaves the browser by itself. A page that sends it must say so.** Show the player the very picture first, ask them to look for other players' names, and send it only at their press. A name can still be in it: LeafPeek does not know every window of the game, and in `nearlyWhole` the names
    over the characters stand as they are, so never send that one whole.
- **The log** goes to the browser's console, with one line a minute on how the reading goes, which begins with the time of day, and `reader.lines()` gives it to the page. It can hold values read from the game.
- **A policy** for `worker.js` that lets it load nothing but the files beside it stands in [browser-reader.md](browser-reader.md), "Giving them out". The browser takes the policy that `worker.js` itself is sent with, not the page's.
- **For plugins that run shut in,** as Party Quester does, the reader has your page make hidden frames. If your page has a policy, it needs `frame-src` for one file, and that file has a policy of its own ([browser-reader.md](browser-reader.md#how-a-plugin-is-shut-in)).

**Plugins from files.** Your page can let the player load plugins that other people wrote. LeafPeek shuts them in ([browser-reader.md](browser-reader.md#how-a-plugin-is-shut-in)).

```tsx
const reader = new BrowserReader(address, { keep: "<part>" });  // without `keep` they are gone when the page is closed
<App connection={reader.connection} plugins={reader.plugins} … />
```

- **With `plugins` the library's `App` has a page "Manage plugins"** at `#/plugins`, with a link in the side bar. There the player picks a file, reads what it gets before any of it runs, loads it, and later updates it, starts it again or removes it. Once it loads, or is being removed, the player can no longer say no. Without `plugins` nothing of that is shown.
- **Your page's policy** needs `frame-src` for the frame, as for every plugin that is shut in.
- **To build your own page,** use the functions. None of them fails: each is settled with `{ answer }`, or with `{ why }` in words for the player.

| | |
|---|---|
| `plugins.current()`, `plugins.subscribe(listener)` | `waits` says why nothing can be asked now, or is null; `lasts` whether what is loaded is there at the next visit. The listener is also called when something in the list has changed. |
| `plugins.list()` | `plugins`: each one that is kept, with its version, whether it is `on`, `why` not, whether it is still `starting` (only one with a database, from the third second on), what it `takes` in milliseconds, its size, and in `asks` what it would get beyond what was agreed to. `own`: LeafPeek's own, and which of them is `replaced`. `apart`: whether this browser keeps plugins apart, null before it was tried. |
| `plugins.look(file)` | What a file is and what it asks for. Nothing of it runs. `database` says whether it keeps one. `new` is what the player has not agreed to yet, `left_by` the title of an earlier plugin whose data it would get, `copy` whether it can have a copy of what LeafPeek's own plugin has kept, and `why_no_copy` why not. Not in the answer, since every plugin gets it: the player's level, job, HP, MP, EXP and name, the map, the world and the channel, and which of the game's windows are open and where. |
| `plugins.load(looked, copy)` | Loads what was looked at. **It counts as the player's leave for everything in `new`,** so show them all of it first. |
| `plugins.start(plugin)` | Starts one of the list that does not run, without its file. **It counts as leave for everything in its `asks`.** |
| `plugins.goBack(name)` | LeafPeek's own runs again in its place. |
| `plugins.remove(name, data)` | Removes it, and with `data` all that it has kept. That cannot be undone, so ask once more. |

- **Show what comes from a file as a stranger's words,** in marks or a frame: its titles, and also `why`. That can hold what the plugin's code said, and names and values out of its manifest.
- **One of the list with `there` but without a `version`** has a file that this LeafPeek does not take. `start` can only refuse it, so offer its removal and a new file.
- **Tell the player what LeafPeek cannot promise,** as its own page does before "Load": nobody has checked the plugin, and it can show wrong numbers, look like LeafPeek and slow the computer down.
- **A title is a stranger's text.** Never set it into a sentence of yours without marks around it.

**Keeping a player's data.** With `keep: "<part>"` the reader saves LeafPeek's files in the browser's own database, and the next reader of that part begins with them. Whoever can open the browser's developer tools can read them.

- **What is kept:** the settings, and what the plugins write into their data folders. Not the logs.
- **When:** a second after a change at the earliest. After a save the reader waits ten times as long as that took, but 30 seconds at most.
- **How much is written:** a file of at most 64 KB whole, and of a larger one only the parts of 4 KB that changed. So a large database is saved about as often as a small one. All of a large file is written when it is new, after a fault of LeafPeek, into a copy that missed a save, into both when one copy could not give it for the other, and once after the update from 0.4.0. A save is whole or did not happen, also when the browser is killed in the middle of it.
- **Twice, in Chrome and Edge:** a kill in the middle of a save can damage the browser's database, and Chromium then deletes all of it at its next start. So a second copy lies in the storage bucket `leafpeek-second`, and the next reader takes whichever is whole and newer. Both count for the room that your site has.
  A browser without storage buckets has one copy, and can lose everything that way: `empty` is true again.
- **If your page keeps a mark of its own** that something is kept, give `marked` beside `keep`: a function that says whether the mark is there now, or `undefined` when it cannot be read. Only a site that offered deletion before 2026-12-24 needs that. The reader calls it when one copy is gone, and waits
  3 seconds for the answer. With `false` it can tell what an old page deleted, in one copy only, from a damage.
- **To delete a player's data** use `deleteKept(part)` (above), which takes both. If you delete only one database, the reader takes it for damaged and makes it good from the other.
- **What can be lost** without `finish()`: what changed after `current().keeping.savedAt` (milliseconds since 1970), and what a plugin has not written yet. LeafPeek's own write an open shop and a running session every 10 seconds.
- **At most** 220 MB (220,000,000 bytes) and 2,200 files of LeafPeek's own (`MOST_KEPT`). Beyond that nothing new is saved until it is less. Plugins from files have 50 MB and 200 files besides, which `keeping.bytes` and `keeping.files` do not count. So there are 270 MB at most, and with two copies your site needs twice that room.
- **Large things stop earlier,** so that settings and sessions still have room: a database of LeafPeek's own plugins gets nothing new above 180 MB (`MOST_FOR_RECORDS`), and new pictures of items are not kept above 200 MB or 2,000 files ([browser-reader.md](browser-reader.md#who-gives-up-room-first)).
  - **`current().keeping.heldBack` names what is held back,** each with `what` (`databases`, `pictures` or `from files`) and `plugin`, a name or null. It is empty when all is saved, and in every `state` but `on`. In that state everything else is saved, and what was kept of it before is still there, whole. `savedAt` says nothing of what is held back.
  - **Tell the player.** Give the list to `App` as `heldBack`, and every page says what is full, what still works and what the player can do. Or show the sentences of `heldBackWords(heldBack)` yourself, all of them: the last one says that everything else is saved.
  - **It comes back by itself** once there is room.

`current().keeping` says how it stands, and is null without `keep`:

| `state` | What it means |
|---|---|
| `opening`, `elsewhere` | It waits for the part or loads the files; another reader has the part (above) |
| `waiting`, `asking`, `unanswered` | With `waits`: before `take()`; the other reader was asked to let go; it has not done so for 10 seconds (above) |
| `newer` | What is there is from a newer LeafPeek. Nothing runs and nothing is changed until `goOn("keep nothing")`, after which nothing is saved. A page that is loaded again gets the newer reader. The reader of 0.4.0 says this of everything that a later one saved: if your site goes back to 0.4.0, its players do not see their data until the later one is there again. |
| `damaged` | The files in `lost`, of `files` in all, cannot be read, or lie there without being part of the last save. Nothing runs and nothing is changed until `goOn("without the lost files")`, `goOn("the older copy")` or `goOn("keep nothing")`. To look once more, end the reader and make another. `other` says what is known of the second copy (below the table). |
| `on` | All is saved but for what `heldBack` names. `empty` says that nothing was there, until the first save. |
| `failing` | The last save failed, or has not ended after 30 seconds. `why` says how, and what was there before is still there: that there is no more room for the site, that a file is too large (`FILE_TOO_LARGE`), that the browser has not finished the last save, or else the browser's own words. With `FILE_TOO_LARGE` more room on the disk does not help. Since large files lie in parts, no browser that we tried says it any more. After a failure it tries again in 10 seconds. |
| `full` | It is more than the most |
| `off` | Nothing is kept: the browser refused, or gave no answer for 10 seconds (30 for one file), or the data were deleted while LeafPeek ran, or the player chose so. `finish()` is then settled with null at once, unless it was the one that found this out. |

**When files are damaged, the second copy may still hold them.** In the state `damaged` `keeping.other` is one of these, and null in every other state:

| `other` | What it means |
|---|---|
| `{ savedAt, newest, has }` | There is an older copy, and the reader can read every file in it: each is there with its size. The two times are when it and the newest one were saved, in milliseconds since 1970. `savedAt` can be the later one, if the computer's clock was set back. `has` names those of the `lost` files that it has |
| `"did not open"` | The browser did not open the second copy, or gave no answer. It may hold all of them. A new reader looks again |
| `null` | Nothing is known that could help |

- **`goOn("the older copy")`** takes that copy as it is, and the next save brings it into both. What is newer is gone then, and nothing of the two is mixed. Where `other` tells of no older copy, the answer does nothing and the question stays. So have that button only when `other` has the two times.
- **`goOn("without the lost files")` destroys the second copy too:** the next save overwrites it, or the next visit does if it did not open. So tell the player before the press, in both cases, that the files may still be whole there and are lost for good by it. The reader cannot know what your page shows.
- **`goOn("keep nothing")`** leaves both copies as they are, and the next visit asks again.
- **The sentences are there:** `otherCopyWords(keeping)` gives `about` for above the buttons, and `tryAgain`, `useOlder` and `goOn`, each to stand beside its button. `useOlder` is null where no older copy is offered, and all of it is null where nothing is known. Put the button that makes a new reader first.
- **If the older copy cannot be read after all,** the state is `off`, and `why` says so. Nothing was changed.

Show the player `why` in the last three states of the first table, and let the browser ask before the page is left (`beforeunload`) only in those. A browser may delete what a site keeps when the disk is full. `navigator.storage.persist()` asks it not to.

**To try it with the game,** in Chrome or Edge. It needs Rust ([browser-reader.md](browser-reader.md#making-the-files)):

```sh
npm ci && npm run build:reader-page
node tools/reader-page.mjs --open
```

It gives out a small page on this computer alone, and takes nothing back. The page has a strip with the button to share, the numbers above, what an overlay would write on the game, sentences on what is wrong, "Manage plugins", and links to the list of the reader's parts and to their licences. Below it are the library's
pages. Its source is `web/local-app/reader/`. It keeps its files in the browser under the part `small-page`, so a plugin that you loaded is there again. `--to FOLDER` writes everything into a folder for another web server.

## A host in a process of its own

**`leafpeek host-process` is for developers, and will be taken out,** since LeafPeek runs in the browser for players.

A program in any language, such as a web server in Node, can run each player's host as a process of its own:

```bash
leafpeek host-process players/17          # --plugins FOLDER adds plugins, as Host(plugins=...) does
leafpeek host-process --browser players/17  # the pictures come through a browser's screen sharing
leafpeek host-process --browser --checking players/17  # and no plugin runs until the message `S`: for a server whose players press Start
leafpeek host-process --browser --checking --less players/17  # and the pictures may hold only what changed
```

Each player's settings are in `players/17/settings/`, without the settings marked `local`. Each player's logs are in `players/17/logs/`:
`core.log`, their host's own, and `plugins/<name>.log`, one for each plugin (docs/plugins.md, "Logs", says what they hold and what they
never keep). Each file is kept to 1024 kilobytes, with 3 older parts beside it (`core.log.1`, …); `--log-file-kb N` (10 to 102400) and
`--log-files-kept N` (0 to 20) change that for every player of this process. The two settings that do this on a player's own computer,
`log_file_kb` and `log_files_kept`, are `local`, so a player cannot change them here. Warnings and errors are also written on standard
error, for the operator. Read standard error all the time: when its pipe is full, the threads that log stop.

Pass `--browser` when the pictures come from a player's browser. A browser's colours are near the game's, never exact; with it, the
inventory and shops are read with rules that tolerate that (`docs/design.md`, "Near copies from a browser"), and nothing is learned from
the pictures. Without it, only exact colours are read, as from the Mac's own capture or a capture program.

`--browser` does not say which computer the browser runs on. Send the message `B` for that: without it, pictures are read with a Mac's
letters, and a player on Windows gets no job, shops or gain messages ("Which letters the game's text has", below).

It opens no port. It talks only through its standard input and output, in messages of 4 bytes with the length of the rest (big-endian), 1 byte for the kind, and the content:

| Kind | Way | Content |
|---|---|---|
| `P` | in | a PNG picture of the game's window at full size; with `--less`, after a head ("Sending less", below) |
| `R` | in | nothing: the last picture again, since the game's window did not change; with `--less`, a head |
| `M` | in | a display message as JSON, as `send()` takes it, `setting` included (one for a `local` setting is answered with `E`) |
| `M` | in | `{"ask": n, "message": …}`: the same, to be answered with `D` |
| `S` | in | `{"ask": n}`: Start, once, for a process started with `--checking` |
| `H` | in | what changed in the picture since the last one, for a process started with `--less` ("Sending less", below) |
| `G` | in | `{"plugin": …, "id": …}`: asks for a plugin's page |
| `B` | in | `{"browser": …, "ask": n}`, each key optional: what the share page says about the player's browser |
| `V` | out | the view as JSON, whenever it changes, at most 10 times a second, and at least every 2 seconds |
| `W` | out | what the process asks the sender of the pictures for, as JSON, with `--less` only: once before any picture, then whenever it changes, at most 10 times a second |
| `G` | out | `{"id": …, "plugin": …, "html": …}` (`panel.html` with `look.css` inside it, for a plugin without a page of its own), or `{"id": …, "plugin": …, "problem": …}` |
| `D` | out | `{"ask": n, "taken": true}`, or `{"ask": n, "taken": false, "reason": …}` when the host refused the message |
| `E` | out | `{"problem": …, "about": …, "ask": n}`: something sent in was refused. `about` is its kind (`P`, `H`, `R`, `M`, `S` or `B`), and `ask` is there only when it had a valid one. The process goes on, unless there is no `about`: then it ends with 2 just after |

When its input closes, it stops (plugins have 2 seconds to save) and exits with 0; SIGTERM does the same and exits with 130. On Windows, Ctrl+Break does what SIGTERM does, when it is sent to a host started in a new process group from the same console; a program without a console closes the input instead. A message over 64 MB, or of an unknown kind, ends it with 2, and so does its output being closed. An `M`, `S` or `B` message whose JSON is nested more than 100 levels deep is refused with `E`, a `G` with a `problem`, and the process goes on. A program that closes its input should keep reading the output until the process ends; if it stops reading, the process still ends, within a few seconds, without writing its last view. Anything else that is printed goes to standard error.

### One process for each folder

A player's folder belongs to one `host-process` at a time, since two would write into the same files. **LeafPeek 0.3 does not see to that,** so there your program alone has to. From 0.4.0 on a second one is refused, also while the first one is still ending, which can take a few seconds after its input was closed: the plugins save.
The refused one writes no message. It says `LeafPeek already runs with the folder …` on standard error and exits with 1.

- **When a player comes back,** wait until the old process has ended (its exit, not the end of its output), and only then start the new one with the same folder.
- **When you do not know the old process,** as after a restart of your server, start the new one, and when it ends in this way, start it again after a second. If it is still refused after 15 seconds, the old one does not end by itself. Tell the player so, and end that process.
- **Nothing is left over to clean up.** The system gives the folder free when the process ends, also when it was killed. The file `running.lock` stays in the folder and holds nobody up. Never delete it while a process may run: the next one would make a new file, and hold that.
- **On some disks of a network nothing can be held.** There a second process is not refused, so your program alone has to see to it. After 0.4.0 the Market Analyzer and the Progression Tracker stay off there, since both keep records in the folder; the view gives the reason as each one's `problem`, and standard error has a line about the folder. The same happens while the system has no locks left; a new start tries again.
  Keep the players' folders on a disk that knows locks.

### Answers

`ask` is a whole number from 0 to 2^53 − 1 that you choose, to know which message an answer is for. Each asked message gets exactly one
answer, in the order they were sent; views and problems with pictures come in between.

- `D` means that the message was taken, in order, or refused, not that a plugin has acted on it.
- A message that is itself wrong gets `E`: no valid `ask`, a key too many or too few, or JSON that cannot be read. (A `B` may have any keys.)
- A display message with a `type` beside its `ask` is a plain one: it gets an answer only when it is refused.
- A text that quotes what was sent is cut after 1,000 letters.

### The same picture again

Send `R` when a second passes in which the game's window did not change. The values stay current, and nothing is counted twice or
confirmed by it. Without a picture or an `R` for 3 seconds, the view says that no pictures arrive.

With `--less` this is a little different: `R` names its picture, and a picture can be sent again as a `P` or an `H` too ("The number of a
picture", below).

`R` repeats the last `P` (with `--less`, the last `P` or `H`). It gets `E` before the first one, and after one that was refused, until the next is taken: send a whole
picture then. Begin each new share with a `P`, since the process cannot know that a share is new.

### Sending less

A whole picture of a 2560 × 1440 window is about 5 MB as a PNG, too much for a home's upload twice a second. With `--less`, the sender of
the pictures may send only what changed. In the pictures measured it needs 3 to 4 megabits a second instead of about 85, and the process has less to unpack.

Without `--less` nothing changes: no `W` is written, and an `H` is an unknown kind, which ends the process. Update LeafPeek before the program
that passes `--less`.

**The way, in short**

1. The process writes a first `W`, before any picture. It asks for nothing yet.
2. The sender sends one full-size `P`. The next `W` says how large the interface is drawn, and where the open panels are.
3. From then on every picture goes as an `H`. It holds the **difference** from what was sent before, at the interface's normal size: a **whole**
   (all of the picture) or a **part** (only the places `W` named, and zero elsewhere).
4. The values from an `H` are those a full-size picture of the same moment gives. A panel that a part does not name keeps its last values.

A new picture that goes as a `P` can always be taken, so a sender that cannot follow this for a moment can send one.

**Words used here.** *Interface pixels* are the pixels of the picture with the game's interface at its normal size. When the interface is drawn
at double size (`scale` 2), each is one 2 × 2 block of the full-size picture; else (`scale` 1) they are the picture's own.

#### The number of a picture

**Every `P`, `H` and `R` begins with a head:** 4 bytes with its length (big-endian), then so many bytes of JSON (at most 1,000). In each of them
`picture` is the number you gave the picture of the game.

- **`P`**: the head `{"picture": 1766430000001}`, then the PNG. **`R`**: such a head and nothing after it. The head of an `H` has more keys (below).
- **A new picture gets a new number**, also when it looks just like the last one. Any whole number from 0 to 2^53 − 1 will do. Begin with the time in
  milliseconds and count up, so that a page that was loaded anew does not go on with the last number of the old one.
- **The same picture keeps its number**, however it is sent again: as a `P`, a first whole, a whole or a part, to meet a wish or after a loss.

**Why it matters.** A value that looks wrong is believed only when a second picture shows it too. If the same picture came again under a new
number, one misread value would confirm itself. The process compares the number with that of the last picture it *took*. So you need not
know whether a picture arrived: when it was lost, its number is new to the process, and it counts as new.

**An `R` for another picture than the last one taken is refused**, and a first whole is wished, or a `P` while `scale` is `null`. That picture was lost, and
repeating the one before it would show old values as current.

#### What the process asks for: `W`

```json
{"number": 2, "full": [2560, 1440], "scale": 2, "bar": [696, 253],
 "places": [[245, 681, 573, 39], [966, 480, 314, 98], [392, 52, 528, 416], [0, 0, 568, 74]],
 "wish": null, "every": 2, "at_most": 5, "under": 0.4, "strip_every": 30}
```

| Key | What |
|---|---|
| `number` | 1 for the first a process writes, then 1 more each time |
| `full` | the last `P`'s width and height, or `null` before the first |
| `scale` | 2: halve the picture. 1: send it unhalved. `null`: send each new picture as a `P`, and no `H`; an `R` is still allowed |
| `bar` | with `scale` 2, the `[top, left]` of the status bar in the halved picture; else `null` |
| `places` | a list of `[left, top, width, height]` in interface pixels: what a part must hold |
| `wish` | `null`, or `{"number": n, "for": "P"}` (or `"first"`, or `"whole"`): wanted now, once for each new `number` |
| `every`, `at_most`, `under` | when a whole goes (below): 2 and 5 seconds, and 0.4 of the pixels |
| `strip_every` | how many seconds lie at least between two check strips (below): 30 |

- **Follow the newest `W` whose `full` is your picture's size.** While there is none, or its `scale` is `null`, send each new picture as a `P`, and no `H`. `R` may
  repeat the last `P` then too.
- **A wish that is not met gets a new number every 10 seconds.** Meet each number once. When there is no new picture, send your last one again, under
  its old number. A new number for the same wish that comes while you are still sending what meets it counts as met too.
- **Make each picture from one `W`.** A part's places and its `places` number must come from the same one. When `places` is empty, a part holds nothing: send
  it all the same, all zero.
- **A `W` whose number is not above the last one's comes from a new process.** Forget what you hold and the old wishes, and begin with a `P`.

#### What is sent: `H`

The content is the head, one PNG, and at times a second PNG, the check strip. The head has exactly these keys:

| Key | What |
|---|---|
| `picture` | the number of the picture (above) |
| `on` | the checksum of the picture this one builds on; `null` for a **first whole**, which is a difference from black and builds on nothing |
| `start` | with `scale` 2, `[down, across]`, each 0 or 1: the row and column where the 2 × 2 blocks begin. With `scale` 1, `null` |
| `exact` | `true` when each block gave its upper left pixel, `false` when it was averaged or nothing was halved |
| `places` | for a part, the `number` of the `W` whose places it holds, one of the last 8; `null` for a whole |
| `strip` | how many bytes at the end are the check strip's PNG, 0 for none. Always 0 in a part and with `scale` 1: such an `H` with a strip is refused |

- **The difference** is, for each value of each pixel, new less old, modulo 256: 5 after 250 is 11.
- **What you hold** is what you last sent, not what the screen showed, and also when it was lost or refused. After a whole that is the new picture. After a part it changes only inside
  the places. A `P` is held too, but at `scale` 2 begin with a first whole after it.
- **The checksum** is the CRC-32 that PNG and zlib use, over the picture you hold *before* the new difference: row by row, each pixel as blue, green,
  red, with nothing between and without opacity. For the two pixels (blue 10, green 20, red 30) and (40, 50, 60) it is 3250498693.
- **The PNG** has 8 bits a channel, three or four channels, and is not interlaced. Its size is the full picture's; at `scale` 2,
  `(width − across) ÷ 2` by `(height − down) ÷ 2`, rounded down. It has at most 10,000 chunks and at most 64 KB (65,536 bytes) more than its raw
  pixels (width × height × channels), and nothing after its end. The check strip's PNG has the same limits, for its own size. Draw every pixel opaque: a browser's canvas changes the colours of others.
- **Send a first whole** when `start`, `exact` or `scale` is another than in your last `H`, and when it is wished. **Send a `P`** for a new share,
  another window size, or when it is wished.
- **Send an `H` for each new picture**, also when nothing in it changed: that confirms the values. Use `R` only when there is no new picture
  and no wish to meet.
- **A `P`** has at most 16,000,000 pixels.

An example, the heads of a session after its `P`: a first whole with a check strip, a part, and a whole.

```json
{"picture": 1766430000002, "on": null, "start": [0, 0], "exact": true, "places": null, "strip": 42603}
{"picture": 1766430000003, "on": 702119355, "start": [0, 0], "exact": true, "places": 2, "strip": 0}
{"picture": 1766430000004, "on": 2695451504, "start": [0, 0], "exact": true, "places": null, "strip": 0}
```

#### When a whole goes

The sender decides, by the share of interface pixels whose blue, green or red differs from what it holds:

- less than `every` seconds since the last whole, and no `whole` wished: a part;
- after `every` seconds, or when a `whole` is wished: a whole if a smaller share than `under` changed, else a part;
- after `at_most` seconds: a whole.

A `P` and a first whole count as wholes here.

A wish for `first` or `P` is met at once, whatever changed.

A panel that opens or moves is found in the next whole, since a part holds only the places already named. So its values come up to 2 seconds late,
or up to 5 while the world behind the panels scrolls. One that closes is noticed in the next part that names it.

#### How to halve

With `scale` 2, for each picture. All divisions are rounded down.

1. **Is it an exact double?** Yes when all of this holds: the height is at least 1,440; width and height are even; in the lowest 48 rows and
   the columns from `width ÷ 2 − 790` (at least 0) up to but without `width ÷ 2 + 790`, the upper left pixel of a 2 × 2 block equals its
   lower right one in more than 95% of the blocks; and the brightest value there is above 40. Then `start` is `[0, 0]`, `exact` is
   `true`, and each block gives its upper left pixel. A browser's pictures are rarely exact.
2. **Else find where the blocks begin.** For each start `[0, 0]`, `[1, 0]`, `[0, 1]`, `[1, 1]`, take 60 rows from `2 × max(0, top − 8) + down` and 1,120
   columns from `2 × max(0, left) + across`, with `bar`'s `top` and `left`, cut at the picture's end and then to whole blocks. Add up
   `|4a − (a + b + c + d)|` for each value `a` of each block and colour, and divide by the number of values. The least counts, and the first of
   those that are equal. `exact` is `false`, and each block gives `(a + b + c + d + 2) >> 2` for each colour.

**The check strip** shows the process that this was done right. It is a PNG of the true full-size pixels: the lowest 128 rows, and 1,584 columns from
`(width − 1,584) ÷ 2`; all rows or columns when there are fewer. Send it with the first whole that follows a `P`, then with the next whole
`strip_every` seconds or more after the last. Send none with `scale` 1. When it does not fit, the `H` is refused, `W`'s `scale` becomes `null`, and a `P` is wished:

- **The player set the interface to normal size**, in a window that kept its own. The pixels fit, and only the size is another. The next `P` tells
  the new size, and `scale` is 1.
- **You halved otherwise than the process does:** other pixels, another `start` or another `exact`. Then `scale` stays `null` until the process ends, and no `H`
  is taken, only `P` and `R`. So it is too when a `P` shows a doubled interface and the next strip that shows one at all shows a normal one, twice in a row.

#### When something is lost or refused

- **Each `H` names the picture it builds on.** So after one was lost, repeated or came in the wrong order, the next is refused with an `E`. (One
  that changed no pixel can be lost or repeated without harm.)
- **After any refused `P`, `H` or `R` the process holds nothing.** Every `H` but a first whole, and every `R`, is refused until a first whole or a `P` is
  taken. `W` wishes the one it needs.
- **Nobody has to tell the sender of an `E`**: the wish does. The view keeps its last values meanwhile.
- **On a loading screen** no status bar is found. A `whole` is wished every 2 seconds, and a `P` after 5 seconds, then 10, 20, 40 and
  every 60 seconds after the last. Afterwards the values are back at the next whole: at once when the same map returns after a short
  screen, and up to about 5 seconds later on another map, since then most of the picture changed (measured on made pictures).

#### For the program between the sender and the process

- **Pass every `H` on, in order, and drop none.** When too many wait, stop reading from the sender instead. A `P` may take the place of all that wait.
- **Pass the number of each picture on** as the sender gave it, for an `R` too. When you refuse a picture yourself, you need not tell the sender: the next `H` or `R`
  does not fit, and `W` wishes what is needed.
- **Pass every `W` on, in order**, and give the newest to a page that joins later.
- **Limit what one player can send**: the bytes of an `H` to those of the raw pixels it may hold, how many come in a second, and the time
  their pictures take. A PNG made for it can keep a process busy for seconds.

### Which letters the game's text has

Windows and the Mac draw some of the game's text with different letters. `B` passes on what the share page says about the browser, and the
text is then read with the letters of the system it runs on:

```json
{"browser": "Google Chrome 159 on Win32"}
```

- `browser` is the browser's name, then ` on ` and its `navigator.platform`. Pass it on as the page sent it: it can be of any length, and
  no answer or log quotes it.
- **Send it before the first `P` of a share**, and again before the first `P` from another computer. The process need not start again.
- Each `B` replaces the last one whole. Without `browser`, or with a system other than Windows or a Mac, a Mac's letters are used, as
  when no `B` was sent. Keys that are not known are ignored.
- A player's `font_set` setting, when it is not `auto`, wins over it.
- With an `ask`, it is answered with `D`; without one, a `B` that is taken gets no answer. What is not a JSON object, a `browser` that is
  not text (`null` too), or a wrong `ask` gets `E`, and nothing changes.
- **`R` keeps the letters its picture was first read with**, so that no message is counted twice. New letters begin with the next `P` or `H`: a
  `B` sent late, while the game's window does not change, shows its effect only when it changes.

**No message says what the browser shares,** so the view's `share` is `{"surface": "unknown"}` with `--browser`. A display that draws on the game needs to know it, so write
`share` into each view yourself, from what the player's page says (`share.source().surface` of the share kit).

**Update the process first.** One from before this message ends with 2 when it gets a `B`, so LeafPeek must be updated before the server
that sends it.

### Checking, then Start

With `--checking`, pictures are read and shown in the view, and no plugin runs, so a player can first see whether the game is read
well. Settings can be changed, and plugins turned on and off for later; clicks are dropped.

`S` starts the plugins whose `started` setting is on. They get no event from before it. Its `D` comes at once, and the plugins show as on
soon after; a click sent before a plugin has drawn is lost. A second `S`, or one without `--checking`, gets `E`.

### The player's time zone

Logs and plugins use the time zone in the environment variable `TZ`, a name such as `Asia/Tokyo`. Pass only a name you know: the system
reads `TZ` before LeafPeek does, and opens a file when it holds a path.

An unknown name counts as UTC. One that cannot be used, a day or more from UTC, stops the start with 2 and a sentence on standard
error, and so does a wrong argument; starting it again does not help. On Windows, leave `TZ` unset: such names are not in the form that
Microsoft documents for it.

### What a player's logs hide

These do not name the folders LeafPeek knows on the operator's computer: the logs, the view's `notices`, each plugin's `problem` and the texts
of its `panel`, `web_panel` and `overview`, the `problem` events plugins get, and the `problem` of a `G`.

- **Known folders are written by name**, in a plugin's own lines too: `<folder>` (the player's), `<plugins>`, `<plugins 2>`, … (each
  `--plugins` folder), `leafpeek`, `<python>` (for the folder of the program), and `~` (the home folder). They are also found inside a web address, encoded up to three times
  (`?folder=%2Fdata%2F17`), and where JSON wrote signs in code (`\u300c/data/17`).
- **Not found**, since it looks like another folder:
  - a folder right after a letter (`x/data/17`), which looks like a part of a longer path;
  - one with a sign and more letters right after it, `+` for a space or `#` for a place on a page included (`/data/17+now`, `/data/17#top`). In an
    address that encodes the slashes too (`%2Fdata%2F17+now`), it is found.
- **Not found**, since the code is not read:
  - a folder in any other code, such as HTML's `&#x2F;` or base64, or in an address encoded more than three times;
  - one encoded with `+` for a space, and then encoded again (`%2B`);
  - a Windows folder with a quote or an accent in its name (`o'neil`, `Zoë`) that was quoted five times or more; any other is found however often it was quoted;
  - in a plugin's text, a Windows folder right after a sign in code, if a part of it looks like such a code itself (`\u300cD:\\x64`, `\\017`).
- **In LeafPeek's own lines, any other full path keeps only its last part**: `…/prog`. A path with a space in it and no quotes around it can
  keep more, so do not rely on this for folders LeafPeek was not told of.
- `core.log` begins with LeafPeek's version only.
- **Of a very long text only the start is there**, ending in `… (cut)`: 2,000 letters of a line, a notice or a problem, 40,000 of a traceback.

Standard error is not changed. It has the version of the system, both folders, what each name stands for, and every warning and
error whole, also why a plugin's page cannot be found or read, for a view or a `G` (once for both, until the reason changes).

**Not hidden:** any other path that a plugin writes in its log or its panel. The plugin library shows an error in a plugin's `draw` in its
panel, and one in its `web_panel` or `overview` function there, so a path in no known folder shows there too. A plugin's `shapes`, its `data`, the ids in these lists, and its own page are not looked
through at all.

## Sharing the game once, for readers that come and go

**`leafpeek browser-share` and `browser-app` are for developers, and will be taken out.**

While LeafPeek is being changed, sharing the game again for every run is tiresome. `leafpeek browser-share` keeps one share
running instead:

```bash
leafpeek browser-share                        # once: opens its page; share the game's window there, and keep the page open
leafpeek browser-check --shared --seconds 10  # the browser check's printout, from the kept share; run it as often as needed
leafpeek browser-app                          # LeafPeek and its plugins, reading the kept share, at http://127.0.0.1:8770
```

The share (port 8772, `--port`) only serves its page and holds the latest picture in memory; it reads nothing, so changing
LeafPeek never needs it restarted, and the readers can be stopped (Ctrl+C, or SIGTERM; on Windows, Ctrl+Break) and started again at any time. If the
share itself is started again, its page keeps the game shared and goes on sending. The page sends about two pictures a second
(`PACE_MS` in the page, the one place that sets it), from a worker, so that the pace holds while the page is behind the game;
it never starts a picture before the last one was sent, so a slow network or computer lowers the pace on its own. A browser that
cannot send from a worker sends from the page itself at the same pace. When the game's window does not change, the browser sends
no new picture, so the page sends the last one again each second; the check's summary says how many of those it read. Pictures
older than 5 seconds are never given out, and a reader that falls behind is given the newest one: `SharedInput` keeps only one
picture waiting for the engine, so an engine slower than the share reads the newest. Stopping gives up a picture that still
waits for its answer, and a new sharing begins to send only once the one before sends nothing more, so two never send together. The share keeps no picture that was cut off on its way.

With each picture the page tells the share how it made it, which readers get in `X-About`: `browser`, `surface` (what is shared, in the browser's word), `format`, `color_space`,
`again` (sent again unchanged), `worker` (sent from the page's worker), `visible` (the page's `visibilityState`), and in
milliseconds `frame_gap_ms` (from the frame before), `draw_ms`, `png_ms` and `send_ms` (sending the picture before).
The page says how many pictures are read each second.

`browser-app` reads the pictures as a browser's, draws no overlay, and uses the owner's plugins, but
writes only in `<data>/browser-app`, so the records of `leafpeek run` are never written from a browser's pictures. It also reads
the items that `leafpeek run` learned, in `<data>/items`, to name them in the inventory, and never changes anything there
(docs/items.md). `leafpeek host-process` does not read them: it has the pictures that come with LeafPeek, and what it learned in its own folder. Never give one player's folder to another player's
host: what one player has seen would show to the other. The page of `browser-app` is
`rust/server/src/web_page.rs`, the same as `leafpeek run` shows. Like the browser check, everything stays on this
computer unless `--network` is given (below): only this computer can connect, and no other web site can use the share through the browser. The pages of `browser-check`, `browser-share` and
`browser-app` also open at http://localhost:<port>; readers keep 127.0.0.1. A program of your own can read the
share with `SharedInput` from `leafpeek.tools.browser_share`, which follows the share when it is started again, and can be
closed and opened again at any moment, from one thread at a time: what the opening before had asked for is not handed on any more; given a
`tell` function, it also says why it cannot read the share, as `browser-app` does.

When `browser-app` cannot read the share, it prints one line saying why, starting "Reading the share at <address>:", and
prints it again only when the reason changes; once it reads again, it says "it answers again." `browser-check --shared` prints
the same line and ends when the share's first answer gives no pictures, or when the share refuses it later; what it read before
that is still reported. The reasons:

- **nothing answers on that port**: the share is not running there (or, on another computer, it was started without
  `--network`);
- **the share closed the connection without answering**: the share was stopped, or it does not let this computer in (on
  another computer, it was started with `--network` but without this computer's address);
- **it refused this reader (403)**: `--share` gave a name, where the number address the share printed is needed. The reader does
  not ask again, since the same address would be refused again: start it again with the right one
  (`SharedInput` asks again once it is opened again);
- **no answer in 4 seconds**: a wrong address, or a firewall on the share's computer;
- **this computer finds no way to that address**: a wrong address, another network, or on a Mac the Local Network permission;
- **the name could not be found**: `--share` named a computer by a name the network does not know.

### From another computer on the home network

The game and the browser can be on one computer while LeafPeek and its plugins run on another, on the same home network. For
example, the game and Chrome on a Windows PC at 192.168.1.10, and LeafPeek on a Mac at 192.168.1.20:

```bash
leafpeek browser-share --network 192.168.1.20                # on Windows: the Mac's address
leafpeek browser-app --share 192.168.1.10:8772 --network     # on the Mac: Windows' address, as the share printed it
```

Then Chrome on Windows can open the plugins' page at http://192.168.1.20:8770, the address `browser-app` prints. Both options
last for that run only; without them, nothing listens beyond this computer.

**Who can connect.** Only the computers named. `browser-share --network` takes the number address of each computer that
will read the share (one or more, after one `--network` or each after its own). `browser-app --network` lets in the
computer its `--share` names, and any address given after `--network`. Any other computer's connection is closed at once,
with no answer. An address must be an IPv4 number address on a home network: 10.x.x.x, 172.16.x.x to 172.31.x.x,
192.168.x.x, or 169.254.x.x (two computers joined by one cable). Anything else (a name such as `pc.local`, this computer's
own 127.0.0.1, or an address on the internet) stops the command with one line saying why. `--share` takes the number
address too: the share refuses a reader that names it by a name (403).

**What they can do.** A computer named to the share can only read its pictures, as a reader does: the share's page stays
at http://127.0.0.1:8772/ on the game's computer, and only that computer can open it or send it pictures. A computer named
to `browser-app` gets the whole plugins' page: it can turn plugins on or off and change their settings, and it sees the
character's name, job, level, EXP, HP and MP. It cannot shut LeafPeek down or open its files: its Controls page only links to the
issues page and says where the rest is. There is **no password**: anyone using a named computer can do this, and so can a device that takes a named computer's address on the
network. Each command prints who it lets in.

**Finding a computer's address.** On a Mac: System Settings, Wi-Fi (or Network), Details beside the connected network,
TCP/IP, "IP address"; or `ipconfig getifaddr en0` in Terminal for Wi-Fi on most Macs. On Windows: Settings, Network &
internet, the Wi-Fi or Ethernet connection's properties, "IPv4 address"; or `ipconfig` in a terminal. When a VPN
carries all of a computer's traffic, the address a command prints can be the VPN's: then find the home address in the
system's network settings, as above. `browser-app --network` can also be started first on the reading computer: it
prints that computer's address, and says it cannot read the share yet until the share starts. If the router later gives
the reading computer another address, the share no longer lets it in (`browser-app` says so) and must be started again
with the new address; most routers can be told to keep one address for a computer.

**Firewalls and permissions.** The first time a command runs with `--network`, the system may ask:

- On Windows, Windows Defender Firewall asks whether LeafPeek may communicate on private networks: choose "Allow", with
  private networks ticked. A refusal is undone under "Allow an app through Windows Firewall". A network Windows calls
  "Public" can stay closed even so: see and change it in Settings, Network & internet, the Wi-Fi or Ethernet
  connection's properties, "Network profile type", which should be "Private network" at home.
- On a Mac with its firewall on (System Settings, Network, Firewall), macOS asks whether LeafPeek may accept incoming
  connections: allow it.
- On a Mac, reaching another computer on the local network needs the Local Network permission, under System Settings,
  Privacy & Security, Local Network. It belongs to the app that started the command: Terminal or iTerm when you type it
  there, or another app that runs commands for you, such as a coding agent, even when that app itself runs inside a
  terminal. Without it, LeafPeek says it finds no way to the address. An app that is not in the list can be added by hand;
  it can take a short while to count, and an app that keeps each version in a new folder may need it again after an update.
  The Mac's own `curl` and `nc` are not held back, so they can reach the address while LeafPeek cannot.

Tried once, on 2026-12-18, with the share on Windows and `browser-app` on a Mac: the Mac needed the Local Network permission,
and Windows let the Mac in without asking, on a network it calls "Public". What each dialog shows has not been checked yet
(`docs/compatibility.md`).

## Checking a browser's pictures

Browsers share windows as video frames, which can lose the exact colours the readers need (`docs/design.md`, section 18, question 13). To see what your browser delivers, open the game and run

```bash
leafpeek browser-check
```

It opens a page in your browser on this computer only. Press **Share the game's window**, choose the game, and bring the game to the front. For 20 seconds (`--seconds`) it takes a picture each second and reads it, then shows a
summary to copy: the browser, the pixel format (Chrome and Edge tell it; `NV12` or `I420` are video formats), and how often each value was read. The pictures and readings are kept in `browser-check/` in the data folder. They show
other players' names and chat.

## The overlay's own settings

What the player chooses about the overlay belongs to the overlay alone: which plugins and which groups of their drawings it shows, the text
size, and how long Capture waits. It keeps them in `overlay.json` in the LeafPeek folder of the computer it runs on, with the places of what was
dragged and the folded cards. The core never reads that file, and the overlay changes no settings file for them.

```json
{"places": {}, "folded": [], "settings": {"text_size": 1.15, "capture_delay": 0, "shown": {"debugger": false}, "groups": {"market_analyzer": {"values": false}}}}
```

- `shown` is changed in two places, by "Show on game" in the settings window and by a click on the plugin's name in the dock. `folded` is apart from it: a folded card that is hidden and shown
  again is still folded.
- A value it cannot use costs only itself, with a line in the log. A file that is not JSON is kept beside the new one as `overlay-damaged.json`, and one
  that cannot be opened is left as it is.
- A file that cannot be written is tried again each second. The overlay says so once, and again only when it could be written in between.
- Choices for a plugin that is not there now are kept, and so are names under `settings` that this version does not know.
- **Two overlays with the same folder** each write the whole file, so the last one to save wins: what the other one chose since its start is gone
  from the file. Neither ever leaves half a file.
- **Earlier choices.** At first start it takes over what an older LeafPeek kept in the settings files (the view's `earlier`), and says nothing more about it.
  The old names stay in those files, under "Not a setting of this version". Who deletes `overlay.json` gets them again.
- **The text size** is the only one of these that the host is told, since plugins place their labels by it. The overlay for a page also tells it when it goes,
  after Close overlay or Ctrl+C.

## The overlay for a page in your browser

`leafpeek-overlay` draws what a page reads that is open in a browser on the same computer. The page is the host, and
speaks with the overlay by a WebSocket at `ws://127.0.0.1:8773/`. Nothing goes over the internet. A page takes part when its maker has built the page's
end of what follows. `@leafpeek/web/overlay` is that end, ready to use ("The page's end", below). The official web app, https://leafpeek.app, takes part.

It is a program of its own, in [`rust/overlay-program/`](../rust/overlay-program/src/lib.rs). It takes no picture, reads nothing of the game but where its window is, and speaks with no other computer. From a working copy it
is started with `cargo run -p leafpeek-overlay-program -- --page https://example.org`, in `rust/`. (Up to version 0.4.0 it was a command of `leafpeek`, which also drew views from standard input, for a host on
another computer. Nobody used that, and it is gone.)

| Option | What it does |
|---|---|
| `--page ADDRESS` | The one page that this overlay serves. `https`, or `http` at `localhost` and `127.0.0.1`. Only its scheme, name and port count. Without it, the page that this copy was built for (`LEAFPEEK_SITE` while building); a copy built for none ends and says that `--page` is needed |
| `--join` | Joins the page anew: for another browser, or when the page does not know this overlay any more. The last browser that joined counts |
| `--port NUMBER` | Another port, for tests |
| `--version`, `--help` | Prints that and ends |

**Its files** lie in the LeafPeek folder (`~/LeafPeekData`, or the folder that `LEAFPEEK_DATA` names): `overlay.json`, `overlay-page.json`, for a moment `overlay-join.html`, and its log `logs/overlay.log` with three older parts. It reads no other file there, so the
core's setting `data_folder` does not move its log any more. An overlay that was joined with version 0.4.0 stays joined.

**What it opens** in the player's browser is its own `overlay-join.html` and, after a press on Report issue, LeafPeek's issues page. It opens nothing else, whatever the page sends.

### Where it draws

This follows from the view's `share`:

| `share` | What the overlay does |
|---|---|
| `null`, or missing (an older host) | The picture lies on the game's drawing area |
| `{"surface": "window"}`, and the picture has the size of the game's whole window with its title bar | The picture lies on the whole window |
| Anything else | The dock alone, with a line that says what to share. Nothing is drawn on the game, and no card |

- **The size fits** when each side is within 2 pixels of the window's, times 2 on a Retina screen.
- **While the window is being resized** it does not fit for a moment. The drawings go at once, and the line comes only after 2 seconds.
- **`overlay.log`** then has one line with the picture's size, the window's and the screen's scale.
- **Before the first picture** nothing is said.
- **Before play** (the view's `before_play` is true) only the dock's mark and its Show button are drawn, until the player presses Show or the game is in sight.
- **While the game's window is not found** nothing is drawn at all. macOS before version 27 can keep the programs' names from the overlay, so that it cannot tell the game's window from others. It then says so once where it was started, and in its log.

**The mouse pointer's place,** which fades a card only while the pointer is not over it, is only read, and never sent anywhere.

**Its settings window** works as that of `leafpeek run`, except where the core is needed. Configure and Open logs say where these are on the page. There is no Capture, View screenshots or Open web UI. Start and Stop send `setting` messages, as every display does, and
the text size a `text_size` message, also at the first view and, with `null`, when the overlay goes. The overlay's own settings stay in its file. The last button reads Close overlay and, after a second click, ends only this program. When an address cannot be opened, the
window says why, and so does the log.

### Joining

- **The first time,** and with `--join`, the overlay makes a one-time code and opens the browser at `<page's address>/#/overlay/<code>`. It prints that
  address too. The code works once and for 10 minutes, while that overlay runs.
- **From the code both work out a lasting key,** which is never sent. The overlay keeps it in `overlay-page.json` in the LeafPeek folder, one for each
  page's address. A joining that fails leaves the old key as it was.
- **The address itself is not handed to the system,** since it could then stand in a log or in the list of running programs. The browser is given
  `overlay-join.html` in the LeafPeek folder, a small file that leads on to it. It is deleted once the page has joined, after 10 minutes, and when the
  overlay ends. On a Mac only the player can read these two files; on Windows they lie in the player's own folder.
- **The page takes the code out of its address** before it does anything else, and leaves `#/overlay`. So it stands neither in the address bar nor in the page's history any more. The browser still tells the
  page's own scripts which address was opened, and no page can change that.

### Who gets in

A connection gets 403, with nothing said about why, unless its `Host` is `127.0.0.1:8773`, its `Origin` is exactly the page's address, and its path is `/`.
A browser writes both names itself, so no other site gets further. Another program can write what it likes, so both ends then prove that they know the secret:
the code or the key.

| | From | Message |
|---|---|---|
| 1 | page | `{"type": "hello", "link": 1, "by": "code" or "key", "n": …}` |
| 2 | overlay | `{"type": "hello", "link": 1, "m": …, "proof": …}` |
| 3 | page, once the overlay's proof is right | `{"type": "proof", "proof": …}` |
| 4 | overlay, once the page's proof is right | `{"type": "joined", "leafpeek": "<its version>", "elements": 1}` |

- **`n` and `m`** are 32 random bytes each, new for every connection. Bytes are written in base64url without `=`: 43 letters.
- **A proof** is an HMAC-SHA-256 with the secret's 32 bytes as its key. It is made over six lines, joined by line feeds: `leafpeek-overlay-1`, the word `overlay` or `page` for who
  makes it, the page's address as in `Origin`, the port, `n`, and `m`.
- **The lasting key** is the same with the word `key`, from the connection in which the code was used. The overlay saves it before it says `joined`,
  and the page when it hears that. Whoever has both the code and a recording of that connection can work out the key; either alone gives nothing.
- **The page must check the overlay's proof first,** and send nothing more when it is wrong: another program may have taken the port. An
  overlay that does not know the secret greets all the same, with a proof that cannot be right.
- **Wrong or late:** a wrong proof, any other message, or no proof within 5 seconds ends the connection. The seconds count from its beginning, for all
  messages together. Until the page's proof is right
  the overlay sends its greeting alone, and draws and keeps nothing.
- **Limits:** 1 MB a message, and at most 4 connections at once that have proved nothing.

[`tests/overlay_link/examples.json`](../tests/overlay_link/examples.json) holds examples of the proofs and the key, for a page's own tests.

### After `joined`

| From | Message | |
|---|---|---|
| page | `{"type": "view", "view": …}` | A view, with `share` as above |
| page | `{"type": "same"}` | A new look at the game found nothing new: the last view holds. After `nothing` it says only that the page is there |
| page | `{"type": "nothing"}` | No game is shared. Only a new `view` draws again, so send it whole, also when it is the same one as before |
| overlay | `{"type": "send", "message": …}` | A display's message (above, "The view and the messages"), such as `setting` or `text_size` |
| overlay | `{"type": "replaced"}` | Another page has proved itself and is the overlay's now. The connection ends, and this page should not connect again by itself |

- **A page that is newer than the overlay sends less.** `elements` in `joined` is the version of the description of what can be drawn that the overlay knows. Leave out of a view what came later, and set the view's own `elements` to that number.
  An overlay of 0.4.0 says no number: send it version 1. `@leafpeek/web/overlay` does this for you ("What an older overlay gets", below).
- **Messages of an unknown type** are passed over. Anything that is not a JSON object ends the connection, and so do `NaN`, `Infinity` and a number too large
  to hold, such as `1e999`: JSON has none of them.
- **A view must fit:** `scale` from 0.25 to 16, each side of `picture` from 1 to 16,384 (or `picture` null, before the first one), and `plugins` a list of at most 200. Any other
  view is passed over like a message of an unknown type, and `overlay.log` says so once. The view before it stays, so send no `same` for it.
- **What a view may hold:** choices under `earlier` count only for plugins that the view lists, at most 1,000 in all. `short_title` is cut to 16 letters, and a label's `size` to the
  picture's height. A view that cannot be drawn is told on the game, and `overlay.log` gets the error's kind and place alone.
- **When nothing comes for 5 seconds after a view,** or the connection ends, all drawings go. So a page sends `same` for each new look, and for nothing
  else. After `nothing`, and before its first view, a page may be silent.
- **A page that takes no message for 2 seconds,** since it reads nothing any more, loses its connection. So does one for which more than 100 messages wait.
- **Ctrl+C ends the overlay cleanly,** and so do Ctrl+Break on Windows and SIGTERM elsewhere: the page hears it, and `overlay-join.html` goes. From
  0.4.0 on so do closing the console window on Windows, logging off and shutting Windows down, for which Windows gives about 5 seconds. In 0.3 those stop it by force: the file stays until the next
  start, but its code is worth nothing once the overlay has ended.
- **An overlay that is stopped by force** cannot say that it goes. So when the connection ends, the page tells its host `{"type": "text_size", "size": null}`.
- **A page should not trust all it gets** from the overlay: let through what a display needs, and no other setting.

Without a view the overlay shows its dock and one line that says what to do. When its port fails while it runs, that line says to start the overlay again; a page that is connected still draws.

### The page's end: `@leafpeek/web/overlay`

`OverlayLink` does all of the above for a page that has a `Connection`, such as `reader.connection` of the reader in the browser. It uses no React.

```ts
import { OverlayLink, SAYS, takeCodes } from "@leafpeek/web/overlay";

const connection = reader.connection;                          // a BrowserReader's
let link: OverlayLink | null = null;                           // made from the key
let fresh: OverlayLink | null = null;                          // made from a code: it waits for the press, and link works on meanwhile

function followed(made: OverlayLink): OverlayLink {
  made.subscribe(() => {
    const { stage, reached } = made.current();
    localStorage.setItem("overlay-reached", String(reached));  // before the key is kept, so that another tab finds both
    if (made === fresh && stage === "joined") [link, fresh] = [fresh, null]; // the library has ended the link before it
  });
  return made;
}
const reached = () => localStorage.getItem("overlay-reached") === "true";

function byKey(secret: string | null): void {
  link?.end();
  link = secret ? followed(new OverlayLink({ connection, by: "key", secret, reached: reached() })) : null;
}

takeCodes((code) => {                                          // before anything else of the page runs
  fresh?.end();
  fresh = followed(new OverlayLink({ connection, by: "code", secret: code, reached: reached(), keep: (key) => localStorage.setItem("overlay-key", key) }));
  // now show a button that calls fresh.connect(). Until it is pressed, and until the overlay has taken the code, nothing changes
});
byKey(localStorage.getItem("overlay-key"));
addEventListener("storage", ({ key, newValue }) => {           // another tab has joined, and the overlay knows only its key from now on
  if (key === "overlay-key") byKey(newValue);
});

let last = reader.current().look;
reader.subscribe(() => {
  const { look } = reader.current();
  if (look && look !== last) for (const each of [link, fresh]) each?.look(); // a new look, and nothing else
  last = look;
});
// when the share has ended: for (const each of [link, fresh]) each?.nothing()
```

The tab in which the player joined may be another one than the tab that reads the game. The second one hears of the new key by the event `storage`, and has the overlay from its next look on.

| | |
|---|---|
| `takeCodes(take)` | Takes a code out of the page's address and gives it to `take`: now, and when somebody pastes such an address into the open page. |
| `link.connect()` | Connects. Call it in the player's press, since the browser may ask them. |
| `link.look()` | Once for each new look at the game. Sends the view if what the overlay draws of it has changed, else `same`. Without a connection it tries for one, at most every 5 seconds, if the page has a key and the browser need not ask. |
| `link.nothing()` | No game is shared any more. The connection stays. |
| `link.end()` | Ends it for good, as when the player says so. |
| `link.current()`, `link.subscribe(listener)` | `stage`: `apart`, `connecting`, `joined` or `ended`; `why` there is no connection; the overlay's LeafPeek version; `leavesOutFiles` and `reached`, below. |
| `SAYS[why]` | A sentence for the player. |
| `permission()` | What the browser says of the permission: `granted`, `denied` or `prompt`. It asks the player nothing. |

- **What it sends:** the view without `values`, `declarations`, `settings` and `unsaved`, and each plugin without `data`, `settings` and `web_panel`, since the overlay draws none of these. No picture.
- **What an older overlay gets:** what it knows, by the number that it gave as the page joined.
  - In the place of a newer part stands the notice "Needs a newer overlay", which is shown and hidden with the part's groups. Newer parts beside each other have one notice together, and a panel has at most 20: past them a newer part is left out without one. A newer shape is left out.
  - The same happens to a part or a shape with a newer field or word in it, since the rest could say something wrong without it.
  - Only a field or word that the description calls harmless is left out alone. What is usual counts then.
  - In `now`, the places in `told_by` are those of the parts that are sent.
  - An overlay of 0.4 gets **no plugin from a file**: it has no sign for one, and would show it as LeafPeek's own. The plugin's whole entry is left out, with what `now`, `silent` and `earlier` say of it.
    `current().leavesOutFiles` is then true. Give that to `App` as `overlayTooOldForFiles`, and the page of such a plugin tells the player to get the new overlay.
- **What it lets through to the host:** a `click`, a plugin's `started`, and `text_size`. It drops all else, and tells the host `{"type": "text_size", "size": null}` when a connection ends.
- **One joined link for each page.** A link for which the player pressed ends the page's other links that were connected before, once it has joined. Until then they work on, so a wrong code costs the player nothing. A look never takes
  the overlay from another link of the page. Call `end()` on a link that you will not use any more.
- **It uses no timer** to send or to try again, since browsers slow the timers of a hidden page. One timer gives up a program that has not joined after 5 seconds. They count from the beginning where the browser says `granted`,
  else from the player's Allow or from the opened connection, whichever is first: the player may read the browser's question as long as they like.
- **The key** lets its holder take the page's place. Keep it in the browser only, and out of your logs. The link itself puts neither the code nor the key into an error, a log or its state.

**The browser's question.** Chrome and Edge ask the player whether the site may "Access other apps and services on this device". The permission is called `loopback-network`. A page on this computer itself is not asked.

**A look never brings the question up.** It connects only where the browser says `granted`, or where it says `prompt` and is known to ask nobody, as for a page at `http://localhost`. That second case is what `reached` holds: whether the
browser said `prompt` while the page was connected. Keep it beside the key after each change, true or false, and give it to the next link. When the player sets the permission back, `why` is `ask` again.

| The player | `why` | What helps |
|---|---|---|
| has not been asked yet | `ask` | a press on your button, which calls `connect()` |
| chose Block | `blocked` | only the browser's settings for the site |
| closed the question with X, **or the overlay does not run** | `unanswered` | start the overlay, and press again |
| chose Allow, and no overlay for this page runs | `none` | start the overlay |

The browser gives the page no reason: each time the connection closes with the code 1006. Block shows in the permission. The X does not differ from a closed program, since the browser asks only once something answers at the port.

If your page has a policy (`Content-Security-Policy`), its `connect-src` needs `ws://127.0.0.1:8773`. The browser does not say when that is missing: `why` is then `none` or `unanswered`, and the reason stands in its console.

### The connection's number

`link` is the number, today 1. **It rises only when an older overlay would draw something wrong,** and only when a release has an overlay with the new number
already, since a player who is told to update must find something to update to. What is only new needs no new number: the overlay passes it over.
`elements` is another number. It says which drawings an overlay knows, and never keeps a page out.

- The greetings and the proofs stay the same for every number, `leafpeek-overlay-1` included. **Both ends prove themselves first, also when the numbers differ.** So no
  stranger can make the overlay show a line on the game.
- After the page's right proof the overlay says which of the two is too old, and ends the connection without `joined`. No key is saved, and the code is not used up.
- The page knows the overlay's number from its greeting, and says the same with the command that updates LeafPeek.
