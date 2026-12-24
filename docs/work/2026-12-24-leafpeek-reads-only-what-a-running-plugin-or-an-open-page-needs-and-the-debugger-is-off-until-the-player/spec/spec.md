# Spec, part 2: read only what is needed

Part 1, the Debugger off at first, is in main. This is the smallest version of part 2, as decided on 2026-12-24.

**It is worth building, for one reason:** LeafPeek then reads only what somebody asked for. **It is not faster for most players:** with both plugins on, as at first, everything is still read.

**What changed against the first draft:** LeafPeek goes on *looking for* every panel, and only leaves the unneeded ones *unread*. The first draft did not look for them either. That would have let the overlay cover the open inventory, and would have needed a second list in `plugin.yaml`.

## Capability changes

In `capabilities.yaml`.

- **New:** `host/read-what-is-needed`.
- **Changed for part 2:** `host/reading-now` (it says what is not needed), `tools/plugins-web-page` (the same, on the Overview), `plugins/progression-tracker` and `reading/learned-items` (their limits, below).
- **Taxonomy:** `app/manifest` names the new line.
- The other entries there are from part 1.

## Problem

The engine reads every panel in every picture, whichever plugins are on. The owner: "if a plugin is off, stop collecting data needed only by that plugin", and "Maybe we can always read the status bar since that's easy, but I'm mainly worried about reading things like the inventory, player shops, drop/EXP gain messages, etc."

A plugin's `plugin.yaml` names its events, but not the panels whose values it uses. So LeafPeek cannot know what nobody needs.

**What it saves.** Median milliseconds for one picture, in this design (every panel looked for), on the busy Mac on 2026-12-24. Only the shares count.

| On the screen | Both plugins | Tracker alone | Market Analyzer alone | Neither |
| --- | --- | --- | --- | --- |
| grinding (16 pictures) | 11.4 | 11.1 | 7.8 | 7.8 |
| a player's shop (6, each read as a first picture) | 23.0 | 10.8 | 18.7 | 6.7 |
| the inventory (11, the same) | 25.5 | 24.7 | 7.3 | 5.9 |

The measurements on Windows and for a browser's pictures, of a version that did not look for the panels either, are in this file's history (a8d8cb6c). They show the same: nothing with both on.

## Goals

1. The inventory, NPC shops, players' shops, item descriptions and gain messages are read only while a plugin that is on needs them.
2. The status bar and the minimap are always read.
3. A plugin without the new line works as before, and its author and the player learn what that means.
4. The Overview says that a panel is not read because nobody needs it.
5. Turning a plugin on or off during play makes no number wrong.
6. A reader in a browser does the same, by the same code and the same `plugin.yaml`.

## Non-goals

- **Speed,** and any choice finer than a panel.
- **Not looking for a panel.** Its place is still found.
- **Taking less of the picture.** Pictures are taken whole, and recordings show all of the window.
- **Holding a plugin to what it named.** It gets every value that is read, also for another plugin.
- **A setting for the player.** The plugins' own switches decide.
- **Different needs in a browser** (see Risks).

## Design

### 1. What a plugin writes

```yaml
reads: [player_shop, descriptions]   # the panels whose contents it uses; `all` for every one
```

- **The names** are those the panels have in the code: `gain_messages`, `inventory`, `shop` (an NPC's), `player_shop`, `descriptions`. `status_bar` and `minimap` may stand there and change nothing. The valid names come from the built-in readers, so there is no second list.
- **No line:** everything is read while that plugin is on, as before.
- **A name that LeafPeek does not know, or something that is no list:** the same, with the reason in the log. A slip never takes anything from a plugin.
- **`reads: []`:** the status bar and the minimap are enough.
- **An event brings its panel:** a plugin with a `reads` line that asks for `exp_received`, `mesos_gained`, `item_gained` or `item_not_in_table` also gets `gain_messages`. Otherwise it would wait for events that never come.

### 2. What each plugin names

| Plugin | `reads` | Why |
| --- | --- | --- |
| Progression Tracker | `[gain_messages, inventory, shop, descriptions]` | It counts messages and the bag. Item pictures get their names from NPC shops and descriptions (section 4). |
| Market Analyzer | `[player_shop, descriptions]` | The shop's rows, and the item under the mouse. |
| Debugger | `all` | It shows everything. |
| Development | `[]` | It records pictures and uses no value. So development mode behaves as for a player. |

The Tracker also has to know that a player's shop is open, since buying and selling there is no drop (`progression_tracker/looks.py:33`). It learns that from the shop's place, which is still found.

### 3. In the engine

- **Every panel is looked for.** For one that is not needed no reader runs. Its values have the reason `not_needed`, and so has its area, which keeps its place (`engine/analysis.py`, `_analyse`).
- **What the search says of an unneeded panel is dropped,** such as "Item details do not read at this size".
- **The game state forgets the values of an unneeded panel** with the next picture (`engine/state.py`, `observe`). Nothing old is left to compare with.
- **An `Engine` by itself reads everything.** Only the host names less.

### 4. What else rests on a panel

| What | What holds then |
| --- | --- |
| **Overlay** | It keeps clear of every open panel by its place (`host/overlay_layout.py:241`), so nothing changes. |
| **Minimap** | Always read: the Overview and the visits to shops name the map, another map is a sign of the player, and the overlay's dock stands beside it. |
| **Which character plays** | Status bar only: no change. |
| **Learned item pictures and seen names** | Learned only from what is read. With the Tracker off, nothing is learned, so later it can know fewer items until they are seen again. While a description covers the inventory and is not read, no picture is learned, as `learning.py:64` already asks for "not open". |
| **Pause while away** | Windows that open and close still count as signs. With the Market Analyzer off, another page of a player's shop does not; another item under the mouse does. |
| **Recordings of level-ups and deaths** | Status bar only: no change. |
| **Debug pictures** | `not_needed` is no failure. Without that rule `host/diagnostics.py:63` would save a picture after 5 seconds of an open, unneeded panel. |
| **Development reports** | The picture is saved whole. Its readings say `not_needed`. |
| **A program with its own `Engine`,** and `leafpeek read`, `events`, `record` | Everything is read. |
| **A program that makes a `Host`** | Everything, unless it passes `reads=()`, since it can use `host.engine` directly. LeafPeek's own four pass it: `run`, `browser-app`, `host-process` and the reader in a browser. |
| **The check before sharing starts** | No plugin is on yet, so only the status bar and the minimap are read. The page shows nothing else there. |
| **Pictures in problem reports** | See section 7. |

### 5. What the player and the author are told

- **The view** gets `not_needed`, the names of the panels not read, and `silent`, the plugins that are on and have no usable `reads` line.
- **"What is read"** says of an unneeded panel, open or not, while there is a picture of the game: *"not read, since no plugin that is on needs it"*. It has the quiet mark, not the warning.
- **For a silent plugin** one line stands below the list: *"Everything is read while Kill Counter is on, since it does not say what it needs."*
- **The author** finds a line in the core's log at each start, naming the plugin and `reads`, and the section in `docs/plugins.md`.
- **The log** also says what is read and what is not, at the start and at each change.

### 6. Turning on and off while the game is read

The host works out the need in each step, after the clicks and before the plugins get their state. It goes by whether a plugin is on, so one that crashed and starts again keeps its panels.

- **Turned off:** from the next picture on its panels are not read, unless another plugin needs them.
- **Turned on:** its first drawing can come before the next picture. It then sees the panel's place and no value, which both plugins already take as "nothing to show". The next picture has the values.
- **The bag and an open shop:** the place of a shop is known all along, so the Tracker sees from its first drawing on that a shop is open, and counts nothing.
- **A session's gains:** when the gain messages have no value, their helper begins anew. The lines on the screen at that moment are told to nobody, and later ones once. **Tried on a recording** (70 pictures, not needed for 20): with the old lines kept, 5 messages were told wrongly at the first picture; begun anew, none.
- **Level, EXP and deaths** rest on the status bar and do not change.
- **A browser that sends parts:** the places stay known, so a needed panel is read with the next part. `engine/asking.py` does not change.

### 7. The reader in a browser, and pictures in reports

- **The browser** runs the same host and reads the same `plugin.yaml` files. Only `reads=()` is passed in `host/in_browser.py`.
- **Pictures in reports** (branch `report-pictures`) look for the panels in the picture itself and ask nothing of the engine (`host/showable.py`). So names stay covered, whatever is read. That must stay so: it may never take its places or its panels from what the host needs.
- **What can still be seen there:** the rows of a player's shop, without names, also with the Market Analyzer off. The player adds that picture by hand and sees it first.

### 8. What the documents may promise

`docs/privacy.md`, word for word:

> **LeafPeek reads what a plugin that is on needs.** It always reads the status bar and the minimap. It reads your inventory, NPC shops, players' shops, item descriptions and the gain messages only while a plugin that is on needs them, and "What is read" on the Overview says which are not read. It does look where these windows are, so that nothing is drawn over them.
>
> With both plugins on, as at first, everything is read. A plugin of somebody else that does not say what it needs gets everything too. The pictures themselves are always whole, and so are the recordings.

It may not say "LeafPeek does not see your inventory", nor that it becomes faster.

## Acceptance criteria

New tests are in `tests/test_needed.py` unless another file is named.

1. **Only needed readers run.** For the Tracker alone, the Market Analyzer alone, both, neither and the Debugger, exactly the readers of the panels in section 2 and of the status bar and minimap are called, on pictures in which every panel is open. By the shipped `plugin.yaml` files.
2. **Nothing else changes.** In each of these cases the areas have the same names and places as with everything read, and every value that is read is equal. For whole pictures and for parts.
3. **Old plugins go on.** Without `reads`, with an unknown name, and with something that is no list, a plugin is started and everything is read. The log names the plugin; the view's `silent` has it.
4. **Events bring their panel.** `reads: []` with `exp_received` reads the gain messages.
5. **Values go and come.** With the picture after a plugin is turned off its values are gone from the state. After it is turned on, the first value is told as a first one.
6. **No gain from before.** Messages on the screen when the gain messages are needed again are told to nobody; the next new one is told once (`tests/test_gains.py`).
7. **No wrong count beside a shop.** With a player's shop open and the Market Analyzer off, the Tracker is turned on and the bag changes: nothing is counted (`tests/test_progression_tracker.py`).
8. **No debug picture** for a panel with the reason `not_needed`, after 10 seconds.
9. **Nothing is learned** from an inventory while a description that is not read is open.
10. **The Overview** shows both sentences of section 5 word for word, and an older host's view without the new fields looks as before (`web/library/test/pages/now.test.tsx`).
11. **In a browser** criteria 1 and 5 hold for `BrowserReader` too (`tests/test_in_browser.py`), and in a real browser the sentence appears after the Tracker is turned off (`tests/test_reader_in_browser.py`).
12. **Other programs.** A `Host` made without `reads`, and an `Engine`, read everything.
13. **Report pictures.** `BrowserReader.showable()` answers the same with the Market Analyzer on and off, for a picture with a player's shop. Added by whichever of the two branches is merged second.
14. **The privacy page** has the words of section 8, and no more.

## Risks

- **Few will notice it.** Both plugins are on at first, and then nothing is left unread. The gain is a true promise for whoever turns one off.
- **The Tracker still needs four of the five panels.** Turning off the Market Analyzer leaves only players' shops unread.
- **In a browser no picture is learned,** so the Tracker's need for NPC shops there gives it nothing. One list for all was wanted; a second would be needed to change it.
- **Fewer known items** after a time with the Tracker off.
- **An author who names too little** may not notice while another plugin needs the same panel. The guide says to try the plugin alone.
- **A program that makes a `Host`** gets the saving only once it passes `reads`. The other way round it could lose values without a word.

## QA plan

**Needed:** LeafPeek run from main with its web page open, the game with a character, some items in the inventory, and one player's shop to open. No other plugins.

1. **Both plugins on.** Open the Overview. No line of "What is read" says that no plugin needs it.
2. **Turn the Market Analyzer off and open a player's shop.** "Player shop" says "not read, since no plugin that is on needs it", and the other panels are as before.
3. **Turn the Progression Tracker off too, and open the inventory.** All five panels say so. Level, EXP, HP, MP and the map go on changing.
4. **Kill something, and turn the Tracker on while its messages are still on the screen.** Resume or start a session: nothing from before is counted, and the next kill is.
5. **Turn the Market Analyzer on while the shop is open.** Its rows appear within a few seconds, without opening the shop again.

**Not tested by the owner:** plugins of others, pictures sent in parts, and the reader in a browser. Tests hold those.

## After the review (2026-12-24): these hold over the text above

1. **Samples of the letters** (`engine/samples.py`, on Windows in development mode) are taken from descriptions by a reading of their own. They pass over a panel with the reason `not_needed`.
2. **The event `new_item`** is told from NPC shops, descriptions and gain messages (`engine/learning.py`), so a plugin that asks for it gets these three panels.
3. **The words for `docs/privacy.md`,** in place of those in section 8:

   > **While it runs with its plugins, LeafPeek reads what a plugin that is on needs.** It always reads the status bar and the minimap. It reads your inventory, NPC shops, players' shops, item descriptions and the gain messages only while a plugin that is on needs them, and "What is read" on the Overview says which are not read. It does look for where these windows are, also when it does not read them: so that the overlay can keep clear of them, and so that plugins know that one is open.
   >
   > With both plugins on, as at first, everything is read. A plugin of somebody else that does not say what it needs gets everything too, and so do the commands `leafpeek read`, `events` and `record` and programs of others that use LeafPeek. The pictures themselves are always whole, and so are the recordings.

   The page also speaks for leafpeek.app, which has its reader from the last deployment. So step 3 is merged only when a deployment can follow at once, for which the owner is asked first.
4. **Criterion 5:** the values of these five panels are never announced, so no event tells them. It reads now: with the picture after a plugin is turned off its values are gone from the state; after it is turned on they are there again, and equal those of an engine that has just begun.
5. **Criteria 4, 7, 8, 12 and 13** would pass if everything were still read. The test of each also checks that a panel which nobody needs was not read, or, for 12, that a `Host` with `reads=()` leaves it unread beside one without.
6. **Debug pictures:** a panel with `not_needed` loses its time of failure. Else one bad picture after a plugin is turned on would save a debug picture at once. With a test.
7. **Parts of a picture:** what `engine/loop.py` carries over for panels that a part does not name is filtered by need as well. With a test.
8. **The sentence for a silent plugin** also has to fit a slip in `reads`: *"Everything is read while Kill Counter is on, since LeafPeek cannot tell what it needs."*
9. **Section 4, one more line:** with the gain messages unread, no debug picture of a message line that does not read is saved.
10. **Plan:** the example plugin in `docs/for-developers.md` gets `reads: []`. `tools/build_reader.py` packs three `plugin.yaml` files; the Development plugin's goes in only with `--development`.

### From the second look, on Windows

11. **`docs/privacy.md` on the small pictures of items** ("No setting turns this off") is corrected in step 3 as well: none is kept while no plugin that is on needs the inventory or NPC shops. Criterion 14 allows this change.
12. **`not_needed` is said only of a panel that was found.** One that is not open keeps `not_open`, also when nobody needs it, since item pictures are learned only while no description is open. Test, beside criterion 9: a plugin that needs only the inventory and NPC shops learns pictures while no description is open.
13. **Goal 5 has one exception,** which the spec of the pause already allows: with the Market Analyzer off, turning the pages of one player's shop is no sign of the player, so the Tracker can wait meanwhile. `docs/bundled-plugins.md` names it.
14. **Criterion 6** holds for lines that read in the first picture. An old line that did not read there can be told with the second. A Tracker that was just turned on is paused, so nothing is counted from it.
15. **Development reports** count values that nobody needs neither as read nor as unread.
