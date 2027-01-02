# What remembers what today

Facts for the design, no proposals, read from the code at commit `17bf7eedd` on 2 January 2027. Nothing was run or measured.

**Paths** are short: `engine/state.rs:44` is line 44 of `rust/engine/src/state.rs`, and so for `reader`, `helpers`, `host`, `web`, `market`, `types` and `telling`. `kit/` is `web/plugin-kit/src/`, `page/` is `web/library/src/reader/`, and `plugins/` is itself. **(doc)** marks what comes from a document and was not checked in the code.

**Words used here**

- **Look:** a picture that values, events and records go by. At most 5 a second.
- **Picture between:** one between two looks, for showing alone.
- **Stint:** the time in which one character is played without a break.
- **Again:** the last picture, handed over once more because nothing new came.

## 1. The way of a picture

### From a browser's share

| Step | Where | What it hands on |
|---|---|---|
| The page keeps the newest picture of the share | `page/reading.ts:333` `wake`, `page/pace.ts` | a `VideoFrame`; 2 a second unless the player chooses otherwise, 5 at most (`host/in_browser.rs:54`) |
| The pixels go into the program | `page/reading.ts:348` `look`; `web/page.rs:303` to `313` | `Pixels` |
| The host in the browser takes them | `host/in_browser.rs:266` `picture_made`; `host/driven/mod.rs:98` `step` | `Observation`: a time, and a `Picture` or the reason why there is none (`engine/observation.rs:12` to `35`) |
| One look of the engine | `engine/engine.rs:542` `Core::process` | see below |
| One step of the host | `host/core/mod.rs:796` `step` | `State` for plugins (`types/protocol/send.rs:90`) |
| The plugins draw | `web/shut_in.rs`, the kit; the Market Analyzer still runs in Rust inside the program | a drawing |

After 1 second without a new picture the last one is read `again` (`page/reading.ts:64`).

### LeafPeek's own capture (development)

`engine/inputs.rs:185` takes the looks, and `run` (`engine/engine.rs:318`) hands them to the same `Core::process`. Pictures between come from `inputs.rs:223` and go to `Core::glance` (`engine.rs:507`). A page's pictures are all looks.

### Inside one look, in order

1. **`analyse_wanted`** (`reader/analysis.rs:117`) gives `Found`. In it is `Analysis`: a `Reading` (value, reason, unread parts) for each name, the areas, and the unread parts.
2. **The count of unreadable scales** may change the reasons (`engine.rs:635`).
3. **`name_items`** (`engine.rs:681`) puts names into the inventory, from earlier pictures.
4. **`GameState::observe`** (`engine/state.rs:217`) accepts values and makes events.
5. **`place`** (`engine.rs:794`) follows world and channel.
6. **The helpers** make level-ups, deaths and gains out of the events.
7. **`StateView::replace`** publishes `Shown`: a `Snapshot` (for each name a value, `read_at`, `visible`) and `Looked` (areas, unread parts).

### What is for showing alone

- `Showing`, `Glances` and the message `now`. Only a plugin with `every_picture: true` gets `now`, in place of `state`. That is the Debugger.
- `Following` (`host/following.rs:135`), which moves labels along with a shop's rows.
- Nothing of it changes the state or makes an event.

### `Analysis` is not the whole snapshot

- **It is given more than the picture:** whether a browser sent it, the letters of the system, which panels plugins need, how a picture in parts was made, the kept answers, and `shop_was` (`reader/analysis.rs:61` to `83`).
- **Pixels are also read after it,** in `place`: how bright the bottom is (`engine/whereabouts.rs:39`), the screens before play, and the Cash Shop. The Cash Shop is looked for only while a world is known (`engine.rs:820`).
- **`name_items` reads pixels too,** of the inventory's slots and of descriptions.

## 2. Everything that depends on an earlier picture or on time

**Classes:** (a) saves time alone. (b) reads better by an earlier picture. (c) decides what is believed. (d) keeps what is known while it is not visible. (e) history of events and numbers.

The class that weighs most comes first, a second one in brackets.

### Reader and engine

| No. | Where | What it remembers | Why, and what goes wrong without it | When it forgets | Who uses it | Class |
|---|---|---|---|---|---|---|
| 1 | `reader/kept.rs:22`, `:121` | Answers of nine slow steps, by the exact pixels | Time (design 6.4). The answers are the same without it | Oldest first, over 10 MB or a number for each step | All readers | a |
| 2 | `reader/kept.rs:147`, used at `reader/descriptions/edge.rs:195` | Whether the hand lies on a description's name or dot, while no pixel changes by more than 24 | Time, since a browser's pictures are never equal. Without it the hand is searched each time | Pixels change; 4 answers | Only the reason why a description does not read | b |
| 3 | `engine/engine.rs:437`, `:618`; `reader/player_shop.rs:157` | The corner of the player's shop | Its coin finds it. With the coin covered, an open shop would look closed (design 6.5) | Neither coin nor another mark is there | Reason `coin_hidden` | b |
| 4 | `engine/learning.rs:162` to `173`, `engine/seen.rs:152` | Item pictures with names, learned from descriptions and shops; counts of how often | Names items that the tables lack a picture of | Never; on disk | Inventory from own capture only | b (c) |
| 5 | `engine/learning.rs:175` `plain` | Pixels of each slot of the open tab before the hand covered it | The hand hides the slot that the description is of | Slot in plain view again | `under_mouse` (`:273`), own capture | b |
| 6 | `engine/learning.rs:177` `pointed` | Slot and name that the last picture said | One picture can be wrong: two must agree | A picture without it | as 5 | c |
| 7 | `engine/resting.rs:31` | Mouse at rest, the list's picture, a description that came late | Tells which of two slots one above the other is meant. A list can change under a resting mouse | Mouse moves; 3 looks after a change of the list | as 5 | c (b) |
| 8 | `engine/learning.rs:179` `given` | The name last given by a description | Pictures between would lose it | Next look | Showing alone | d |
| 9 | `engine/learning.rs:637` `Pointing.read`, `described` | The names that each slot could have when it last read | As 5, in a browser | Tab changes, inventory closes, more than one slot changed | Inventory's `name` under the mouse | b |
| 10 | `engine/learning.rs:641` `last`, `sure` | As 6 | As 6 | A new picture says otherwise | as 9 | c |
| 11 | `engine/seen.rs:457` | Pictures that another program learned | As 4, for `leafpeek browser-app`. Not set in the web page | Read anew from its folder | `name_learned` (`learning.rs:523`) | b |
| 12 | `reader/display_mode.rs:31` | Pictures in a row with an unknown scale | One odd picture would raise a warning. It also rewrites the readings' reason | Another size, or a readable bar | Notice; reasons | c |
| 13 | `engine/engine.rs:428` | The letters that the last picture was read with | A picture sent again could read otherwise | Next new picture | Readers | c |
| 14 | `engine/asking.rs:179` | The interface's size and where panels are, for pictures sent in parts | A part does not show its own scale or place | Sizes: the 8 newest | The sender of parts; not the web page | b (a) |
| 15 | `engine/engine.rs:654` to `665` | Areas and unread parts of panels that a part left out | They would vanish and come back | Next picture that looks there | Plugins, displays | d |
| 16 | `engine/before_play.rs:16` | Which window showed play already | The black pictures after a screen before play still belong to it | Another window; 2 s of something else | Recordings, `before_play` for the pages | c |
| 17 | `engine/whereabouts.rs:84`, `:102` | World and channel being chosen; how long the screen was dark | One picture shows a choice, not its result | Seconds, by `:13` to `:32` | Row 18 | c |
| 18 | `engine/whereabouts.rs:121` | World and channel in play | They are not on screen during play (design 7.4) | Login, a possible change, time without pictures | `server`, `channel`, event | d |
| 19 | `engine/state.rs:47` `accepted` | Every value's last accepted reading | The purpose of the state | New stint; nobody needs the panel | All | d |
| 20 | `engine/state.rs:54` to `58` | A change that waits for a second reading, and one that may be undone | A misread level or EXP would be told | Confirmed, taken back, or 3 undecided | Status bar's values | c |
| 21 | `reader/level_and_exp.rs:97` | The level, worked out from the EXP and the accepted one | The level is often covered when the EXP reads | With the accepted values | `level` | b |
| 22 | `engine/state.rs:115`, `:163` | The identity check: another name, away for 10 s | Another character's EXP would count as a gain | Decided, or after 30 s | All values: none is accepted meanwhile | c |
| 23 | `engine/state.rs:53`, `:160` to `162` | Gaps, pauses, number of the stint and event | Events say `across_gap` | Next reading | Events | e |
| 24 | `engine/inputs.rs:367`, `host/in_browser.rs:125` | Which picture was read last | One picture sent twice would confirm itself | Next picture | `again`, `new_picture_time` | c |
| 25 | `engine/glance.rs:36` | Values newer than the look's | Numbers would jump back at each look | A look reads them, or 1 s | Showing alone | d |
| 26 | `engine/schedule.rs`, `engine.rs:447`, `:449` | How long taking and reading last; whether channels are being chosen | The pace of pictures | Own rules | Capture | a |
| 27 | `engine/reading_status.rs:41`, `engine.rs:441` | Pictures a second; since when none comes | Status and a notice | 5 s, 3 s | Status | e |
| 28 | `helpers/exp.rs:89` | EXP gained and lost in the stint | Sums | New stint | Event `exp_progress` | e |
| 29 | `helpers/deaths.rs:30` | HP of 0, a loss still to come | A fall of EXP and HP 0 come in different pictures | Revived, new stint | `died`, `death_updated` | c (e) |
| 30 | `helpers/gains.rs:45` | The lines last on screen, how fast they move, which were told | A message stays for seconds and would count in each picture | No lines are read; new stint | Gain events | e (c) |

### Host and page

| No. | Where | What it remembers | Why, and what goes wrong without it | When it forgets | Who uses it | Class |
|---|---|---|---|---|---|---|
| 31 | `host/following.rs:135` | Shops and descriptions of the last looks, where each row stood since | A label at the wrong row could make a player buy by it | 2 s | Labels on the game | c |
| 32 | `telling/now.rs:294` | Since when each part does not read | Sentences would flicker | The part reads | "Now" on the pages | c |
| 33 | `host/core/mod.rs:162` | The interface's last scale | Pictures without a panel have none | Never | `state.scale` | d |
| 34 | `page/pace.ts`, `page/pixels.ts:92` to `104` | Times; the quickest way to copy pixels | Time | Share ends | Reader | a |

### Helpers for plugins (in Rust and in the kit, held equal by `rust/books/helpers.jsonl`)

| No. | Where | What it remembers | Why, and what goes wrong without it | When it forgets | Who uses it | Class |
|---|---|---|---|---|---|---|
| 35 | `helpers/covered.rs:104`, `kit/helpers/covered.ts` | A list's places with the time of each. The plugin keeps the memory | The state loses a covered row (design 7.3) | Key, length or any read place differs, or another shift fits too | Rows 40 and 53 | d |
| 36 | `helpers/remembered.rs:211`, `kit/helpers/remembered-shop.ts:194` | A player shop's rows, page by page | As 35, over page turns. Marked "for showing only" | Shop gone for 2 s, another shop | Debugger, Market Analyzer's page | d |
| 37 | `helpers/shop_slots.rs:110`, `kit/helpers/shop-slots.ts:82` | Which page is in sight, how many there are, the number of the list | The scroll bar's place alone does not say the page | Shop out of sight, another list | Rows 36, 40, 48 | c (d) |
| 38 | `helpers/presence.rs:46`, `kit/helpers/presence.ts:56` | The last sign of the player | Time away would count | By its owner | Progression Tracker | e |
| 39 | `helpers/rates.rs:19`, `helpers/stretches.rs:9`, `kit/helpers/rates.ts:16` | Gains of 10 minutes; times left out | Rates | Window of time | Progression Tracker | e |

### Plugins

| No. | Where | What it remembers | Why, and what goes wrong without it | When it forgets | Who uses it | Class |
|---|---|---|---|---|---|---|
| 40 | `plugins/debugger/memory.ts:40` | Inventory, NPC shop, own side of it, player's shop | Covered places stay, in violet with their age | Value not drawn: no area, a reason, or 2 s old (`items.ts:10`, `:197`) | Its drawing | d |
| 41 | `plugins/debugger/index.ts:40` to `44`, `between.ts:26` | The last look, and newer values | Marks would flicker between looks | 1 s | Its drawing | d |
| 42 | `plugins/debugger/index.ts:35`, `:38` | The last 5 events | A list | Oldest first | Its panel | e |
| 43 | `plugins/party_quester/stacks.ts:124` | For each part of the Etc tab, each slot's possible names, number, and the name once pointed at | Coupon and others look alike; only the mouse names them | Two changes at once, another name possible, leaving the quest's map, another character, stint's end | Counts | d (c) |
| 44 | `plugins/party_quester/stacks.ts:137` | What was pointed at while the scroll bar did not read | The description covers the bar, so nobody knows which part of the tab it is | The bar reads, or a slot does not fit | Row 43 | b |
| 45 | `plugins/party_quester/index.ts:42` to `50` | Quest's stage, character, typed numbers, the party handed over by the page | Stage and character are not always visible; the rest is no reading | Another map or character, party over | Its card | d |
| 46 | `plugins/progression_tracker/looks.ts:49` | When a shop was last seen; one slot that is perhaps covered | A covered coin makes a shop look closed: a sale would count as used | 5 s; 2 s | Row 47 | c |
| 47 | `plugins/progression_tracker/bag/index.ts:43`, `stretch.ts` | Each place of a tab as two pictures agreed; looks and messages since Start; what left and may come back | Gains counted by the bag as well as by messages | Places: the tab is out of sight. Counts: never | Counts of items | e (c, d) |
| 48 | `market/hovers.rs:505`, `plugins/market_analyzer/hovers.ts` | Rows read on each page, and descriptions that wait for their row | The description covers the row that it belongs to | 3 s for a hover; another list | Checks | b |
| 49 | `market/checks.rs:230` | Stats read for each slot of the shop, and from earlier visits | Each piece would have to be hovered again | The slot shows another item, price or bundle | Price groups, labels | d (c) |
| 50 | `market/visits.rs:108`, `visit.rs:94` | The open visit, its rows, rows confirmed by two pictures; the last visit of each shop | Records and sales | Shop gone for 2 s, then written | Database, sales | e (c) |
| 51 | `market/stocking.rs:99` | The own shop's whole list, put together from pages | At most six rows are in sight | A picture that nothing explains | Sales since opening | d |
| 52 | `market/looks.rs:54` | Shops whose seller does not read | Their prices count without a name | Shop gone | Prices | e |
| 53 | `market/analyzer.rs:204` to `210` | The rows labelled, the hover, places not known | Labels of covered rows | No shop with a known seller | Labels | d |
| 54 | `market/under_mouse.rs:235` | The item last under the mouse, and why a part did not read | Words would flicker | 2 s after the box closed | Panel, page | d (c) |
| 55 | `market/analyzer/window_name.rs:57`, `:77` | The seller's name by "Character Info" | The window closes, the name still holds | A picture without the shop, unless its coin is hidden; letters that contradict it twice | Visits | d (c) |
| 56 | `market/to_sell.rs:223` | The drag: description, slot and picture before it | The window "To sell" does not name its item | Window closes, or something does not fit | Prices beside it | b (c) |
| 57 | `market/analyzer/to_sell.rs:24` | Where that window was in the last picture | Lines are drawn only once it stands still | It moves | The same | c |
| 58 | `market/analyzer.rs:185` | The world whose prices count, also an assumed one | The world is mostly not known after a start | Another world | Prices | d |
| 59 | `market/analyzer.rs:200`, `:201` | Prices worked out | Time | 60 s, or a new record | Labels | a |
| 60 | `market/store.rs:72`, `plugins/progression_tracker/session.ts:13` | Records and sessions, on disk | History | By age, or by the player | Prices, panel | e |

**Left out:** memories for the log alone (`Refusals`, `Told`, `logged`), samples for development, reports and recordings, queues, templates and fonts, and where cards stand on the overlay.

## 3. Where (b) stands, closely

**Most of (b) is not in the reader.** Only rows 2 and 3 are, and both give a reason, never a value. Design 6.4 already forbids a reader such a memory.

### Already worked out from values alone: rows 21, 44, 48, 56

They compare values with earlier values, in the state layer or in a plugin. A snapshot needs nothing more for them.

### Row 2: the hand on a description

- **What lacks:** nothing. `while_alike` searches when it has no memory (`reader/kept.rs:155`).
- **Cost of leaving it out:** one search for the hand around a line of text, in each look with a description at the picture's edge or without its dot. Not measured here.

### Row 3: the hidden coin

- **What lacks:** the shop's corner. The other marks (the button SELLER INFO and two arrows of the scroll bar) are compared only at the place that the corner gives (`player_shop.rs:395`).
- **Try:** the marks stand at fixed places in the window: (142, 60), (204, 154) and (204, 380). So a mark found anywhere would give a corner. A snapshot would hold one to three places, a few numbers.
- **Price:** a search in the whole picture while no coin is found, which is most of the time. An arrow is proof only if no other window has the same. Not settled.
- **How often (doc, design 6.5):** in 9 pictures beside 2,311 the coin was hidden, and in 2 of the 9 an arrow was still there.
- **Who uses it:** one place, `market/analyzer/window_name.rs:145`. The Progression Tracker solves the same with its 5 seconds (row 46).

### Row 9: the slot under the hand, in a browser

- **What lacks:** the slot's possible names, since the hand covers it.
- **In the snapshot already:** `could_be` and `covered` for each slot, the description's name, place and `at_edge`, and both areas' corners. From these the two points where the mouse can be follow (`hovered_points`).
- **Not in it:** for a slot that did not read, whether the hand leaves the part free by which items are told apart (`names_beside_the_hand`, `learning.rs:616`, in two forms), and the count under the hand. That is two yes-or-no answers and one number for each slot.
- **So by reading,** a later stage could decide the same with these added.

### Rows 5 and 7: the same from own capture

- **What lacks:** the slot's picture from before. It is compared with the large picture in the description, pixel by pixel, not by name.
- **A snapshot would hold** each slot's picture, 32 × 32 pixels or 3 KB, so some 92 KB for 30 slots, and up to six cuts of the description's picture, 18 KB.
- **There is a precedent:** `dragged_item` carries slots' pictures as text while the hand is closed (`types/dragged_item.rs`), and row 56 compares them outside the reader.
- **Row 7 also** asks whether any slot's picture changed. A checksum of each would say that, since these pixels are exact.

### Rows 4 and 11: learned pictures

- **What lacks:** a table that grows. Given that table, a name depends on this picture alone.
- **For own capture** most lookups go by a checksum of the slot. Slots with a cooldown's band, and all pictures from a browser, need the pixels.

### Row 14: pictures in parts

The scale and the places come from an earlier whole picture, by way of the sender. The web page does not use this, and the programs that do are to be taken out (doc, 5.5).

## 4. The state layer as it is

### What a value is

- **A unit** is a single value, or a group such as level with EXP (`engine/state.rs:44`). It has one accepted content, one `read_at`, one `seen_at`.
- **Only units with a rule wait** for a second reading. The inventory, shops and descriptions have none, so they are accepted at once.
- **Lists are whole.** Design 7.3 gives two reasons: the state cannot tell which row is the same one, and filling in would change what programs count, such as sales.

### Not visible, covered, unread

| Case | What the state has |
|---|---|
| Panel closed or wholly covered | The old value, its old `read_at`, `visible` false, no area |
| A slot or row covered | A new value: the part is empty of content, with `covered` true, false or null (not certain) |
| A part that does not read | The same, and an entry in `unread` with a code |
| Value read but refused | The old value, `visible` **true**, old `read_at` |
| Identity check | All old values, none `visible` |
| Nobody needs the panel | Forgotten |

### What plugins get

- **For each value:** `value`, `read_at`, `visible` (`types/protocol.rs:50`). Nothing says that a change is held.
- **For the whole state:** `picture_time` and `new_picture_time`. A value is current when `read_at` is not before `picture_time`.
- **`lookedAt(state, name)`** is the earlier of `read_at` and `new_picture_time`.
- **Areas, `unread`, `scale`.** Other players' names are cut out for some plugins.
- **The host's own pages** have an age for 13 values of the status bar (`host/core/view.rs:19`).

### Where knowledge is lost

- **Inventory:** the other tabs, the slots scrolled away, each covered slot, and the name of a slot once the mouse leaves it, if several items share its picture.
- **Player's shop:** covered rows, other pages, and the seller when covered.
- **NPC shop:** covered rows, and what is scrolled away.
- **Descriptions:** the one before, and which slot it was of.
- **Mesos** are a field of the inventory and of the NPC shop, with no time of their own.

## 5. The same knowledge in several places

| Knowledge | Who remembers it, and for how long |
|---|---|
| Inventory slots | State: last whole value, all stint. `Pointing`: while the tab is open. `Learner.plain`: while the hand hides them. Debugger: while drawn. Party Quester: each part of the Etc tab until the quest's map is left, also over a closed window. Tracker: each tab's places while in sight, its counts for the session |
| Mesos | State: inside both lists. Debugger: as a key of the NPC shop's own side. Tracker: only the sum of messages |
| Player shop's rows | State: last value. `RememberedShop`, once in the Debugger and once in the Market Analyzer. The Market Analyzer's labels, `Places`, `Checks`, `Visit`, `Listed`, each by rules of its own. `Following`: 2 s |
| Whether a shop is open | Reader: by the coin. `RememberedShop` and visits: 2 s. `WindowName`: at once, but it knows the hidden coin. Tracker: 5 s |
| NPC shop | State: last value. Debugger: while drawn |
| Map | State. `Whereabouts`: last name in a bright picture. Party Quester: the quest's stage. Visits: where the shop stood |
| World and channel | `Whereabouts`: over stints. Market Analyzer: world for prices, also assumed, and each visit's own. Debugger: the last world told |
| Name | State: until the stint ends. Party Quester: to notice another character. Visits: who visited |
| Level, job | State alone. The level is also worked out from the EXP |
| Description, hovered item | State: last one. `Pointing`, `Learner`, `Resting`: the last picture's. `RememberedShop`, `Places`, `UnderMouse`, `to_sell`: each its own, 2 to 3 s or until it fits |
| Party quest's items | Party Quester: read, typed, and what the page hands over of others |

Four rules say when a slot may have changed unseen: `Pointing` (more than one slot changed), `covered.remember` (any read place differs), Party Quester (two changes at the same time), Tracker (a stack left its place).

## 6. What binds a design

- **Older plugins.** The protocol is at 1 (`types/protocol.rs:31`). Design 7.3 says that a plugin made with an older kit ignores a new field of the state, but fails on one of a value. **Today's code does not show that:** both the kit (`kit/fields.ts:39`) and Rust (`types/record.rs:185`) let an unknown field pass. Rust fails on a field that is missing. The sentence fits the kit for Python, which ended with version 0.3 (doc, `docs/plugins.md:1133`).
- **The answer books** hold what version 0.3 answered, and are closed. `engine.jsonl.gz` has 1,172 cases, among them 201 for the state, 224 for world and channel, 120 for the learner and 1 for `Pointing`. Another answer must be named in `rust/dev/src/otherwise.jsonl` with its reason (386 lines today).
- **Lists of observations are replayed** without pictures in `web/proof/engine.rs:245`, `rust/engine/tests/own_rules.rs`, `rust/engine/tests/glance.rs` and `rust/dev/src/played/seen.rs`. They call `GameState::observe` with readings and `Beside { again, unseen, unneeded }`.
- **Other books play whole evenings** of the Market Analyzer and the Tracker, message by message. A covered row that is filled in would change what these count.
- **Plugins are shut in.** Only the newest state waits for a busy one, so it misses states, but no events. One without an answer for 10 seconds is ended. The view waits 50 ms at most (doc).
- **Few pictures.** In a browser 2 a second as a rule, 5 at most. "Two pictures in a row" is up to a second there.
- **Memory.** The kept answers take 10 MB at most. Records stay on disk (the owner's word of 1 January 2027, doc).

### The move of the Market Analyzer (branch `market-6-store`, doc)

- It moves to TypeScript in steps and must answer as in Rust, by its books.
- Rows 48 to 52 and 54 are in TypeScript already, with their own memories. Rows 53 and 55 to 58 are to come.
- It uses no name of an inventory slot. For "To sell" it compares pictures.

### The item table (branch `icon-table`, doc)

- In a browser nearly every slot gets a name or a list, `could_be`. Scrolls of one tier stay a list of 52, so a window of them makes about 60,000 letters in each state.
- A slot that the hand covers in part can have a `name` but no `could_be`.
- **Two more rules of memory come with it:** in the Tracker an uncertain place keeps what it had until the tab closes, and Party Quester gets three cases in which a place is unchanged.

## 7. The border between the core and plugins today

The owner's measure: plugins can be worked on while the core is rebuilt.

### What a plugin sees of the core

| What | Where | What of the core shows through |
|---|---|---|
| Messages, as lines of JSON | `types/protocol/send.rs`, `types/protocol.rs`; the kit's side `kit/messages.ts` | `state` or `now`, `event`, `hello`, settings |
| Values | `kit/values.ts` | The readers' own lists: null for a covered row, `covered`, `could_be`, `text_in_view`, `scroll_position` |
| Names of panels, readers and values | `kit/panels.ts`, written by a command from the core's lists | One name for each reader, such as `exp_text` and `level_badge` |
| Areas with a reason | `kit/messages.ts:32` | Pixels of the picture; the readers' reasons, also `not_needed` |
| Unread parts | `kit/messages.ts:43` | Reader, part, code, facts, place |
| Times | `kit/messages.ts:53` | When pictures were taken, and which were sent again |
| Helpers, tables, settings, files, database | `kit/leafpeek.ts:16` | Helpers see nothing but states and events |

- **A plugin gets the values and unread parts of the panels that it names** under `reads`, and the areas of all (`host/plugins/portion.rs:1`).
- **There is no name for "what is known"** apart from what a reader gave. The value in the message is the reader's value.

### Where a plugin depends on how the core works

Two questions for each. **Inside:** does it break if the core's state is rebuilt and the messages stay as they are? **Filled in:** does it break if known parts are put into today's values, such as a covered slot with its old name?

| Plugin | It relies on | Where | Inside | Filled in |
|---|---|---|---|---|
| Party Quester | A slot with a `name` that has look-alikes is under the mouse now | `plugins/party_quester/stacks.ts:294` | no | **yes:** a kept name looks like the mouse staying there, and its own rules for a moved stack are passed over |
| Party Quester | Null, `covered` and `could_be` tell covered, unknown and "one of" apart | `plugins/party_quester/stacks.ts:306` | no | **yes** |
| Party Quester, Tracker | `inventory` and `inventory_part` are of one look; each look comes once | `plugins/party_quester/index.ts:95`, `plugins/progression_tracker/looks.ts:73` | no, if times keep their meaning | yes, if an old slot has the new time |
| Tracker | A slot without a name and not surely in view was not read, so it keeps its own memory | `plugins/progression_tracker/looks.ts:107` | no | **yes:** a covered stack would count as seen now, with its old number |
| Tracker | A shop is open while an area has its name | `plugins/progression_tracker/looks.ts:67` | no | only if areas are kept too |
| Tracker | Rows 15 and 166 of the scroll bar are a tab's top and end | `plugins/progression_tracker/bag/places.ts:36` | no | no |
| Tracker | `exp_text` and `level_badge` with an empty reason; an EXP that is `visible` but old was refused | `panel.ts:181`, `tracker.ts:293` in `plugins/progression_tracker/` | no, if refused values still show so | yes, if `visible` changes its meaning |
| Debugger | Covered parts are null, so that its own memory fills them | `plugins/debugger/memory.ts:82` | no | **yes:** old is drawn as read now |
| Debugger | Every reader's parts, codes and facts, in words of its own | `plugins/debugger/unread.ts:51` to `77` | no | no; a new code gets general words |
| Debugger | Which values a picture between may replace | `plugins/debugger/between.ts:76` | no, if `now` stays | yes |
| Market Analyzer | Null rows were not read: sales, checks and ties count read rows alone | `market/rows.rs:130`, `market/analyzer/checking.rs:75` | no | **yes:** wrong sales and ties |
| Market Analyzer | `covered`, `text_in_view` and `price_end_covered` say what lies over the list | `market/analyzer/checking.rs:77`, `shop.rs:155`, `:182` | no | **yes** |
| Market Analyzer | Codes: `coin_hidden`, and those of descriptions | `market/analyzer/window_name.rs:145`, `market/under_mouse.rs:39`, `:165` | no, if the codes stay | no |
| Market Analyzer | Two looks that agree, by `looked_at` | `market/analyzer.rs:457`, `market/analyzer/checking.rs:67` | no, if times keep their meaning | yes, if an old row has the new time |
| Market Analyzer | Places in pixels: rows 40 apart, the mouse's two points, `mouse` | `market/analyzer/checking.rs:39` to `63` | no | no |
| Market Analyzer | Item pictures in `dragged_item`, compared from look to look | `market/to_sell.rs:112` | no | yes, if kept over looks |
| Market Analyzer in Rust | Code of the reader itself: item tables, and `name_box` for letters of a name | `market/analyzer/window_name.rs:17`, `market/Cargo.toml` | **yes, while building:** it is compiled with the reader and, by `helpers`, with the engine | no |

- **The three plugins in TypeScript use the kit alone.** Nothing in them names a part of the engine. So a rebuilt state behind unchanged messages breaks none of them.
- **The Development plugin** reads no values, but is compiled with the host (`rust/development/src/panel.rs:4`).
- **Of the 17, six would break by filling in,** and six more depending on what becomes of times, areas and `visible`. Their own memories need gaps to show as gaps.
- **Hidden in the values are the readers' rules.** Another reader for the inventory that could not tell "covered" from "unknown" would change what plugins count.

### Code that stands twice, in Rust and in the kit

| Helper | Rust, lines | Kit, lines |
|---|---|---|
| `covered` | 127 | 112 |
| `RememberedShop` | 642 | 557 |
| `ShopSlots` | 263 | 249 |
| Shop's window, points of the mouse | 77 | 26 |
| `Presence` | 169 | 163 |
| `RateTracker`, `OwnRate` | 100 | 94 |
| `Stretches` | 84 | 90 |
| World and channel in words | 12 | 17 |

- `rust/books/helpers.jsonl` holds both to equal answers, so a change is made twice.
- **In Rust only the Market Analyzer uses** `covered`, `RememberedShop` and `ShopSlots`. They lie in one package with the engine's own helpers (`helpers/lib.rs:31`).
- The Market Analyzer itself stands twice until its move ends.

### Versions

- **The protocol** has the number 1, sent in `hello` (`types/protocol/send.rs:11`).
- **The kit** has the number 1 too (`kit/manifest.ts:4`, `host/plugins/package.rs:19`). A manifest names it, and a LeafPeek with a lower one refuses the plugin. It grows only when something goes or changes its meaning, not when something is added (`docs/plugins.md:91`).
- **Filling old parts into today's values changes their meaning,** and so would raise it by that rule.
- **The kit comes with LeafPeek,** not with the plugin (`page/plugins/files.ts:41`), so all plugins on a page have the same one.
- **Values have no version.** What is newer is asked for with `in` (`docs/plugins.md:93`).
- **Tests hold the kit's types to what the core sends,** by messages that `cargo dev kit-states` writes.

### Where one waits for the other already

The plugins' part of the full item table. Its rules for an uncertain item are in the Tracker and Party Quester alone, since the core does not keep what it knew (doc, the item's request).

## 8. Not settled by reading

1. Whether the arrows or the button of the player's shop also stand in other windows, and what a search for them in the whole picture costs.
2. What the hand's search costs without row 2.
3. How much longer a state with slot pictures takes on its way to a plugin.
4. Whether anybody has a plugin that speaks the messages itself, in another language, and how it takes a new field.
5. How often `Pointing` names a slot that a stage working from values alone would not. One case in the books is too few to tell.
6. What it costs to look for the Cash Shop in every picture. Today that is done only where it can end a known world.
