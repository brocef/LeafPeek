# What LeafPeek knows: the design, third draft

2 January 2027. It takes in three reviews of the [second draft](2027-01-02-the-design-second-draft.md): of its [evidence](2027-01-02-second-draft-review-evidence.md), its [interface](2027-01-02-second-draft-review-interface.md), and [from the plugins' side](2027-01-02-second-draft-review-plugins.md). It stands alone. The interface is written out in [interface/game.ts](interface/game.ts), with programs against it in [interface/examples.ts](interface/examples.ts); both compile. Its own [last review](2027-01-02-third-draft-review.md) is worked in. Not decided yet.

## 1. The idea

1. **Read:** `read(picture, setup)` gives a **snapshot**, what this one picture shows. It remembers nothing.
2. **Apply:** `apply(state, what came, time)` gives the new **state** and **what happened**. What came is a snapshot, or a word about the pictures themselves: still, paused, lost. Nothing else changes the state.
3. **Show:** everybody gets the same `game` and the same events: plugins, web pages, programs in other languages.

| It needs | So it belongs in |
|---|---|
| pixels | the snapshot |
| another picture, or time | the state |
| what somebody did, counted or typed | the plugin or the application |

**Three layers, one direction.** The core is used without plugins. What runs plugins is a user of the core like any other.

## 2. The snapshot

For each field of each part: `Read(value)`, `OneOf(group)`, `Empty`, `Unlisted` (in plain view, in no table), `Covered(by)` or `Unread(why)`. For each panel: `Found`, `NotFound`, `NotLookedFor` or `CannotBeRead(why)`. `NotFound` is not "closed".

**New in it,** so that nothing after it touches a pixel:

- the screen: how dark, before play, the channel list, the Cash Shop;
- marks of a player's shop wherever they stand, those of its chat's scroll bar too;
- the tip of the hand, and whether a slot's telling part is free under it;
- for a drag, the item's own pixels as text, as `dragged_item` has them today;
- a sum over all pixels, by which the state knows the same picture again.

`setup` is what comes from no earlier picture: tables, panels wanted, the letters' form, how the picture was made.

**The build holds the rule.** The state is the package `rust/known`, which depends neither on `picture` nor on `reader`. A test reads stored pictures in two orders and wants equal snapshots.

## 3. What is sure

| | Means |
|---|---|
| **sure** | seen, no sign that it changed, **and no time in which it could change unseen** |
| **was** | so when last seen. With a reason |
| **missing** | not known. With a reason |

- **Each field has its own.** An uncovered slot's count is sure again, and its name may still be "was".
- **Time unseen has a limit,** for names N seconds between two looks that both read the place. Longer counts as out of sight. N is measured in step 4; until then it is 2. Values keep today's 1.25 seconds, and the character 10.
- **The same picture again, or the word "still",** carries "seen until" forward. It is no second look and confirms nothing. Whether a browser tells a still window from one that it stopped sending is tried in step 2; if not, quiet time counts as unseen.
- **A count, a price or mesos is "was" as soon as it is not seen.**

**How a value is replaced**

- **By a plain reading:** at once. A count that reads 7 is 7.
- **By one that looks wrong** (a level that jumps, EXP that falls): a second look decides. Meanwhile the old one is "was, being checked".
- **A picture of another kind in a slot:** the old name is "was, being checked" at the first look, and gone at the second.

## 4. Lists

One function for each list: **where does this look stand in it?** Certain, likely or unknown.

| List | Where a look stands |
|---|---|
| Inventory tab | no scroll bar: the whole tab. Bar at the top: row 0, certain. Else by the bar and the tab's length. Length unknown: a **part** of its own, kept under the tab and the bar's place |
| NPC's shop, both sides | the same, once its bar is read |
| Player's shop | whole pages. Certain with up to 4 pages once their number is known, or by a row in common that stands once. Else likely |

- **The length of a tab is learned** once the looks at its parts allow one length only, mostly after one scroll from top to bottom. It **is forgotten** after the Cash Shop, at a new `stint`, and when a look contradicts the known rows in more than one place. Then there are parts again, and nothing is laid on wrong slots.
- **Bar not read:** the look is kept **apart**, one for each list, with what was pointed at in it. It joins when its place is certain and no row contradicts. It ends when one does, or when the list leaves sight.
- **Fitting by content** counts only with something that stands once in the list.
- **One opening of a shop** ends with its window, another seller, another title, or a page certain to be the same with no row in common. Nothing in a shop is sure once it is not seen, the seller too.
- **Rows of a player's shop move up** when the owner takes one out; a sold one stays. The list's function says by how many.

## 5. The name of a look-alike

A scroll's picture says "one of 52"; the mouse says which. The name then belongs to the place. **Look-alikes** are places that can hold the same picture. As long as a tab was not seen whole, its unseen part counts as a look-alike that is not read.

**When a description names a place** (today's four conditions, kept):

- two new pictures agree;
- exactly one slot can be it, by the mouse, and by the tip of the hand where two lie one above the other;
- it is not at the picture's edge;
- the list did not change or move in the last 3 looks. The game can draw the old description that long.

**When a name stops being sure**

| What happened | Becomes |
|---|---|
| 1. Another picture in the place | section 3: being checked, then gone |
| 2. Two look-alikes with different or missing names changed at times that overlap. A place not read since the change began counts as changed | both "was, could be exchanged". If the unread one then reads unchanged, and was unread for less than N seconds in all, sure again |
| 3. An equal stack (same picture, same count) whose name is different or missing | "was, could be exchanged" |
| 4. Not read for more than N seconds, or the tab out of sight | "was" |
| 5. A description names another item, by the four conditions | the new name is sure; the old one's look-alikes are "was" |

- **Changes that only touch in time do not overlap.**
- **"Was" stays until the place is pointed at again.** Only two things end a doubt without that: row 2's, and the old picture back at the second look.
- **A stack that moved** takes its name along as "was": one place emptied, one other filled, with the same picture and count.
- **Look-alikes with one and the same sure name** never cost each other anything. Merging two of them keeps the name.
- **No name is thrown away for doubt.** It is shown as "was". It goes when another picture stands there, with another `stint`, and with a look kept apart that ends.
- **Equipment:** the stats that the mouse told are kept by place in the same way, with pieces of one name as look-alikes.

## 6. Applying

```
1 time         what ends by the clock: waits, a window not seen for 2 seconds
2 values       accepted in groups, as today, or being checked
3 who, where   from 2 and the screen: character, channel, map. A doubt withholds; decided, it comes back or goes
4 openings     which windows are open; another seller or title is another opening
5 lists        where the look stands, what changed, what is new; no row in common ends the opening too
6 the mouse    a description names a place; a drag
7 what happened   from the changes, each with the time it can lie in
8 sure, was, missing   worked out last, from all of the above, with N
```

A picture between two looks, which only draws, is applied to a copy. It gives `game` with `on_screen` of that picture, and no events.

**Whoever adds a reader declares beside it:** where its values live (character, map, one opening), what tells a part, what changes without a sign, what needs two looks, what becomes of it when its window closes, and its public type. A list adds its one function.

## 7. Exceptions

**None.** No reading needs an earlier picture.

| Where there is memory in reading today | Becomes | Costs |
|---|---|---|
| the corner of the player's shop | marks in the snapshot; the state asks whether one stands where the shop stood | 1 to 3.5 ms in a browser's picture without a coin |
| the hand on a description | searched each time | 2 ms, in 8 of 10,000 pictures |
| the Cash Shop, only in a known world | looked for in each picture | 0.02 ms |
| the drag | the two pictures as text in two snapshots, compared by today's `same_item`, which reads no picture | nothing |
| the resting hand, pointing, scale, parts left out, level by EXP, labels, flicker | in the state | nothing |
| learned pictures of items | the table of all items | nothing |

**Answers kept by exact pixels** are no memory of the game: without them the same comes out, later.

## 8. The interface

All of it is in [game.ts](interface/game.ts). What it rests on:

- **One message:** `{ form, game, events, events_lost }`. What is known now comes together with all that happened since the last message. So nobody has to ask whether an event is older than the `game` beside it, also after being busy.
- **An old value is called `was`,** so a program that takes it for a certain one does not compile.
- **Whether pictures come** stands in `game.pictures`. A minimised game does not look current.
- **Every window tells everybody whether it is open,** also a plugin that did not ask for its contents.
- **LeafPeek counts, not the plugin:** `totals` has "at least", "at most" and "likely" for each item of a tab.
- **A slot says what the newest picture shows of it** (`look`), so "empty", "covered" and "cannot be read" are never mixed up.
- **A change says where, in which opening, between which times, whether it was watched,** and which changes have one cause.
- **Why a hover did not count** is told in words that the core gives, for every user alike.
- **In another language** it is the same as lines of JSON. An application gives pictures, or lets LeafPeek ask for the window; how, is settled in the item for other applications.

**Promised:** the three forms, each event once and in order or `events_lost`, `on_screen` ready to draw and of the newest picture alone, one clock. **Not promised:** how long something stays sure, and by which rule it ends.

**The newest picture alone** is called `newest`: the snapshot, for the Debugger and for finding faults. It changes with the readers.

**Versions:** `game` comes beside `values` under kit 1, marked as unfinished. It is finished once LeafPeek's four plugins live on it, and then only grows. Kit 2 takes `values` away and refuses a plugin of kit 1 in a clear sentence; its data stay.

### Where today's values and events go

| Today | In `game` |
|---|---|
| level, job, name, EXP, HP, MP; server, channel, map | `character`, `where` |
| `inventory`, `inventory_part`; `shop`; `player_shop` | `inventory`, `npc_shop`, `player_shop` |
| `descriptions`, `equipment_numbers` | `pointed_at`, and `piece` of a row |
| `to_sell`, `dragged_item` | `to_sell`, `dragged` |
| `character_info`, `seller_letters`, `seller_info` | the core uses them for `seller`; nobody else needs them |
| `gain_lines`, `gain_unread`, `minimap_edge`, `text_in_view` and other marks | `newest` |
| `value_changed`, `whereabouts_changed` | `value` |
| `exp_received`, `mesos_gained`, `item_gained`, `item_not_in_table` | `gained` |
| `death_updated` | `amended` |
| `capture_…`, `game_window_…` | `pictures_stopped`, `pictures_back`, and `game.pictures` |
| `identity_check_…` | "missing, who plays is unsure" |

## 9. What goes from the plugins

| Plugin | Goes | Stays |
|---|---|---|
| Debugger | its memory of lists and looks | draws `game`; by its setting `newest` |
| Party Quester | `stacks.ts` | stage, party, typed numbers |
| Progression Tracker | its comparison of bags, its guess whether a shop is open | sessions; which changes count as used, sold or gained |
| Market Analyzer | remembered rows, pages, hovers, the seller's letters | visits, which row is the one of yesterday, checks, prices |

**"Was" is shown plainly,** with a small sign and the reason on request. **On an ordinary evening nearly every name of a scroll is "was":** once the tab was closed, once a description lay over it for 2 seconds, or while the tab was not seen whole. Party Quester is as careful today. A plugin that hid such names would show less than now.

## 10. The cases

| Case | What is known |
|---|---|
| Two look-alikes exchanged while the mouse hides one | both "was, could be exchanged" from the first change on |
| The wheel turns under a resting mouse, and the old description stays a moment | names nothing |
| Ten minutes' pause, and everything looks as before | names "was"; the character withheld until its name reads |
| Only the top of a tab was ever seen, and a pointed stack changes | "was": the unseen part can hold its look-alike |
| A tab that grew by a row | parts again, as soon as rows contradict |
| 10 used down to 7 under a window | "10, was, covered". Then 7 sure, and a change with `watched: false` |
| Page 2 or page 3 of a shop | rows likely, until the number of pages or a row that stands once decides |
| The shop's coin hidden | a mark at its corner: open. None: unknown, and after 2 seconds closed |
| Another character | withheld at the first doubt, then another `stint` |
| The game minimised | `pictures` says so; values stay as they were at `time` |
| An application starts late | its first message has all of `game` and no events |

## 11. The way there

1. **The interface whole,** marked as unfinished: all types, the message, the way in for a plugin and for a web page, and a builder that makes sequences for tests. **The core fills all of `game` from today's values, without remembering:** in sight is sure, all else missing. HP, MP and EXP with their changes. Size and time are measured with four plugins at once. **From here on every plugin and application can be written and tested,** against the builder. With the running game they work as far as the core fills it: a character and what is in sight at once; slots, totals and the exact place of the mouse from step 4; shops from step 5.
2. **The snapshot whole,** with the test of two orders.
3. **`rust/known`** with today's rules for values behind `apply`.
4. **The inventory,** with names, totals and changes. N is measured. Debugger and Party Quester move.
5. **Shops and the mouse.** The Progression Tracker moves. Before it a collection task finds out how many pages a player's shop can have.
6. **The Market Analyzer** moves, after its own move to TypeScript has ended.
7. **Kit 2.**

Each step is merged alone. For each of the four plugins one recorded evening is played with `values` and with `game`, and the answers are compared.

## 12. What stays weak

1. **What happens between two looks less than N seconds apart is not seen.** An exchange and a use that look like nothing there stay unnoticed. No design can mend that.
2. **Equal stacks of look-alikes are never sure,** and a look-alike under a window all evening keeps others in doubt.
3. **A tab that grew and whose end shows only equal rows** is not noticed until something contradicts.
4. **Messages grow** to 200 KB in the worst case. If step 1 shows that as too slow, only what changed goes over the line, and the kit puts it together. Nobody's program changes.
5. **A wrong rule is wrong for all.** So each rule has its written sequences; the reviews' come first.
6. **Two forms side by side** until step 7.
7. **An enlarged tab** has to be scrolled through once in each session before its slots have their places.
