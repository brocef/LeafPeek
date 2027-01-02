# What LeafPeek knows: the design, second draft

2 January 2027. Made from the [first draft](2027-01-02-the-design-first-draft.md), two reviews that tried to break it, four sequences played by a local model, what the plugins' builders missed in it, and the [measurements](2027-01-02-what-the-design-needed-measured.md). Not decided yet. "Row n" is a row of the table in [what remembers what today](2027-01-02-what-remembers-what-today.md).

## 1. The idea

1. **Read:** `read(picture, setup)` gives a **snapshot**, what this one picture shows. It remembers nothing.
2. **Apply:** `apply(state, snapshot, time)` gives the new **state** and **what happened**. Nothing else changes the state.
3. **Show:** plugins and other people's applications get the same: `game`, what is known, and what happened.

**Where does something belong?**

| It needs | Place |
|---|---|
| pixels | the snapshot |
| another picture, or time | the state |
| what somebody did, counted or typed | the plugin or the application |

**Four rules of evidence**

- What is seen now wins.
- One look that contradicts makes it doubtful. A second one ends it.
- A look renews only what it shows. That a slot still looks like one of 52 scrolls does not say which one.
- In doubt LeafPeek says so.

## 2. The snapshot

For each field of each part: `Read(value)`, `OneOf(group)`, `Empty`, `Unlisted` (in plain view, in no table), `Covered(by)` or `Unread(why)`. For each panel: `Found`, `NotFound`, `NotLookedFor` or `CannotBeRead(why)`. `NotFound` is not "closed".

**New in it,** so that nothing after it touches a pixel:

- the screen: how dark, before play, the channel list, the Cash Shop;
- marks of a player's shop, wherever they stand, those of its chat's scroll bar too;
- of a slot under the hand, whether the telling part is free, and the count;
- of each slot 32 numbers of its picture, as the table of all items has them. So two slots are compared by numbers, and "the same picture as before" needs no picture.

`setup` is what does not come from earlier pictures: tables, panels wanted, how the picture was made. It travels with the picture.

**The build holds the rule:** the state is the package `rust/known`, which depends neither on `picture` nor on `reader`. A test reads stored pictures in two orders and wants equal snapshots.

## 3. The state

### What one known thing is

| | Means |
|---|---|
| **sure** | seen, and LeafPeek has no sign that it changed |
| **was** | so when last seen, and it can have changed. With a reason: covered, out of sight, could be exchanged, being checked |
| **missing** | not known. With a reason: never seen, does not read now, cannot be read here, not asked for, withheld |

- **Each field has its own.** An uncovered slot's count is sure again, and its name may still be "was".
- **A count, a price or mesos is "was" as soon as it is not seen.** They change without a sign.
- **The promise is "no sign that it changed".** More cannot be said: a scroll used up and one of the same look picked up between two looks leaves no trace.

### Single values and groups

As today: a group such as level with EXP is accepted together. A change that looks wrong waits for a second look, and the old value is "was, being checked" meanwhile.

### Lists

Every list answers one question by a function of its own: **where does this look stand in it?** The answer is certain, likely or unknown.

| List | Where a look stands | Measured |
|---|---|---|
| Inventory tab | whole if it has no scroll bar. Else by the bar and the tab's length, which is known once the looks at its parts allow one length only. Until then each part in sight is a piece of its own | the bar gives the exact row when the length is known. Without it, often several |
| NPC's shop | the same. Its bar has to be read first | 31 of 35 changes fit |
| Player's shop | whole pages. Certain once the number of pages is known, else likely ("7?") | 0, 62, 93, 124, 186 |

- **A part is held by its place in the list,** never by its place in the picture.
- **Fitting by content** counts only with something in common that stands once in the list. Twelve equal rows prove nothing.
- **A look whose place is unknown is kept apart,** one for each list, with what was pointed at in it. It joins when its place becomes certain and the places pointed at read. It ends when another look does not fit it, the list leaves sight, or after 30 seconds.
- **Rows of a player's shop move up** when the owner takes one out; a sold one stays. So nothing in a shop is sure once it is not seen, and a hover's stats are "was" beside an equal row.

### The name of a look-alike

A scroll's picture says "one of 52", and the mouse said which. The name then belongs to the place. A **change** of a place lies between the last look that read it and the first that reads it otherwise.

1. **The place shows another picture:** doubtful at the first look, gone at the second.
2. **Two places of look-alikes changed at times that can overlap:** they may have been exchanged, so the names of these look-alikes go. A place that only now shows one of them counts too.
3. **One changed, and another of them is not read:** "was, being checked", until all of them have read. Then it is rule 2, or the name is sure again.
4. **An equal stack of look-alikes lies beside it** (same picture, same count, not surely the same item): "was, could be exchanged". It stays so until it is pointed at again.
5. **The tab was out of sight:** "was, out of sight", until pointed at again.
6. **A description says otherwise:** what it says holds. The names of its look-alikes are "was".

## 4. Applying

```
1 time        -> endings by time run, also when the same picture comes again. That confirms nothing
2 the screen  -> world, channel, map. What ends takes with it what lived in it
3 who plays   -> in doubt, all that is the character's is withheld. Decided: it comes back, or it goes
4 values and groups
5 lists       -> where it stands, what changed, what is new
6 one panel about another -> a description names the part under the mouse; a drag; the seller's name
7 what happened -> from the changes, each with the time it can lie in
8 sure, was or missing -> worked out last, from all of the above
```

A picture between two looks is applied to a copy, which is only drawn.

**Whoever adds a reader declares its kind beside it:** where it lives (character, map, one opening), what identifies a part, what changes without a sign, what needs two looks, what becomes of it when its window closes, and its public type. A list adds the one function "where does this look stand". That makes three such functions, and no kind has a memory of its own.

## 5. The exceptions

**None.** The [measurements](2027-01-02-what-the-design-needed-measured.md) settled what was open:

| Row | What | Becomes | Costs |
|---|---|---|---|
| 3 | the corner of the player's shop | marks in the snapshot. The state asks whether one stands where the shop stood | 1 to 3.5 ms in a browser's picture without a coin |
| 2 | the hand on a description | searched each time | 2 ms, in 8 of 10,000 pictures |
| 16 to 18 | the Cash Shop, looked for only in a known world | looked for in each picture | 0.02 ms |
| 56 | the drag, by pictures of slots | compared by the 32 numbers | to be tried, step 2 |
| 4 to 8, 11 | learned pictures; the slot under the hand in LeafPeek's own capture | go with the table of all items | – |
| 9, 10, 44, 48 | pointing | step 6 of applying, and the look kept apart | – |
| 12, 15, 17, 21, 31, 32 | scale, parts left out, choosing a world, level by EXP, labels, flicker | in the state | – |
| 13, 14 | letters; pictures in parts | travel with the picture; go | – |

**Row 1,** answers kept by exact pixels, is no memory of the game: without it the same comes out, later.

**If the drag cannot be told by numbers,** it is the one exception, named here with its measurement.

## 6. The interface

**One interface, for plugins and for applications.** It belongs to the core: in a web page, in a plugin, and as JSON from a program for other languages. It needs no frame, settings or drawing.

```ts
/** Every known thing has this form. */
type Known<T> =
  | { is: "sure"; value: T; seen_at: number }
  | { is: "was"; was: T; seen_at: number; why: "covered" | "out_of_sight" | "could_be_exchanged" | "being_checked" | string }
  | { is: "missing"; why: "never_seen" | "does_not_read" | "cannot_be_read_here" | "not_asked_for" | "withheld" | string };

interface Game {
  time: number;                       // the newest look's. All times are seconds of the same clock
  play: number;                       // another number: another character or a new login, and everything belongs to it
  character: { name: Known<string>; level: Known<number>; job: Known<string>; exp: Known<Exp>; hp: Known<Bar>; mp: Known<Bar> };
  where: { map: Known<GameMap>; world: Known<string>; channel: Known<number> };
  mesos: Known<number>;
  inventory: { window: Window; open_tab: Known<Tab>; tabs: Record<Tab, Tabful> };
  npc_shop: { window: Window; … };
  player_shop: { window: Window; seller: Known<string>; title: Known<string>; rows: … };
  under_mouse: Known<{ item: Item; slot?: SlotRef }>;
}
interface Window { is: "open" | "closed" | "unknown"; seen_at: number | null }   // when it was last surely open
interface Tabful { pieces: Slot[][]; whole: boolean }                            // one piece if its place in the tab is known, else several that can overlap
interface Slot {
  slot: number;
  item: Known<Item | "empty">;
  one_of: readonly Item[];            // what it can be, while `item` is not sure. Empty: no idea
  count: Known<number>;
  on_screen: Place | null;            // where the newest picture shows it. Null: nowhere, so draw nothing there
}
```

**An old value is called `was`, so nobody takes it for a certain one by mistake:** `hp.value` is an error while writing, until `is` was asked.

**Helpers,** since most need no more: `sure(known)` is the value or null. `latest(known)` is the value, sure or old. `countOf(tab, item)` is `{ at_least, at_most }`, which takes care of pieces that overlap and of what was not pointed at.

**What happened** comes as events, each once and in order, also to a plugin that was busy. An event comes after the `game` that holds it.

```ts
interface Change<T> { what: string; before: T; after: T; not_before: number; seen_at: number; watched: boolean }
```

- **It lies between `not_before`,** when the old value was last seen, **and `seen_at`.** `watched` says that no look was missed in between: "fell while I watched" and not "was lower when seen again".
- **Of values, slots and shop rows:** a count that fell, a row that sold, a slot that filled.
- Today's events stay: EXP, mesos and items gained, level-ups, deaths, another character.

**Promised:** the three forms and their meaning, each event once, `on_screen` only of the newest picture, one meaning of time. A `why` can get new words, so handle those you do not know.

**Not promised:** how long something stays known, by which rule it ends, and that a `why` is given for ever.

**What the newest picture alone gives** is `seen`: the snapshot with readers, codes and places. It is for the Debugger and for finding faults, changes with the readers, and is nothing to build on. What LeafPeek's own plugins still need from it is a gap in `game`, and is listed as such.

**Who gets what:** a plugin gets the panels that its manifest asks for; the rest is "missing, not asked for". Sellers and titles are "missing, withheld" for a plugin that may not see names. An application gets all of it.

**Versions**

1. `game` comes beside today's `values`, marked as unfinished, under kit 1.
2. It is finished once LeafPeek's own four plugins live on it. From then on things are only added.
3. Kit 2 takes `values` away with `covered`, `RememberedShop`, `ShopSlots` and the mouse's points. A plugin of kit 1 is then refused in a clear sentence and keeps its data. Players' own plugins go online after that is settled.

**Plugins do not know the core's form.** The public types stand in `types`, and one function makes them. The kit has a builder of `game` for tests.

## 7. What goes from the plugins

| Plugin | Goes | Stays |
|---|---|---|
| Debugger | its memory of lists and looks | draws `game`; by its setting `seen` |
| Party Quester | `stacks.ts` | stage, party, typed numbers. It counts by `countOf`, and takes "was" as the player's choice allows |
| Progression Tracker | its places, its guess whether a shop is open | sessions; counts by changes that were `watched` |
| Market Analyzer | remembered rows, pages, hovers, the seller's letters | visits, checks, prices |

## 8. Two walks

- **A reader for a new window with a list:** the reader, a declaration, one function, a public type. Tested by written snapshots, without a picture. The Debugger draws it plainly; its own words are extra.
- **How many of each scroll:** `countOf(game.inventory.tabs.use, scroll)` for each. Nothing to remember, and "at least 12" where LeafPeek cannot know better.

## 9. The cases

| Case | What is known |
|---|---|
| A scroll is pointed at, the mouse leaves | sure. With an equal stack of look-alikes: was, could be exchanged |
| Two look-alikes exchanged while the mouse hides one | at the first change "being checked"; when the other reads, both names go |
| Exchanged, and one used at the same time | two changes: names go. If the counts come out equal: was, and it stays so |
| Merged by dragging one onto the other | two changes: names go |
| Sorted | pictures that differ end names at once or at the second look; look-alikes by rule 2 |
| A tab that grew by a row | the length known before no longer fits: pieces again, and nothing is laid on wrong slots |
| 10 used down to 7 under a window | 10 was, covered. Then 7 sure, and a change with `watched: false` |
| Player's shop, page 2 of an unknown number | rows at likely places. Certain when a page between shows the number |
| A row taken out while page 3 is out of sight | page 3 is "was" anyway |
| The shop's coin hidden | a mark at its corner: open. None: unknown, and after 2 seconds closed |
| Another character without a login screen | withheld at the first doubt, then `play` is another number. Until a name or a value contradicts, nothing can show it |
| A level misread once | "was, being checked" for a look |
| The same picture twice | nothing is confirmed |
| A plugin or application starts late | its first `game` has everything |

## 10. The way there

1. **Types of `game`,** unfinished, with the builder. The core sends level, EXP, HP, MP, name and map in it. Plugins and applications can begin.
2. **The snapshot whole,** with the test of two orders. The drag by numbers is tried.
3. **`rust/known`** with today's rules for values behind `apply`.
4. **The inventory,** with its changes. Debugger, then Party Quester.
5. **Shops.** Then the Progression Tracker.
6. **The Market Analyzer,** once its move has ended on `values`.
7. **Kit 2.**

Plugins go on with `values` through all of it. **Still waiting for the core:** the plugins' part of the item table, until step 4. It is written down as a gap, as the owner asked.

## 11. Weak points

1. **Scrolls that lie one to a stack** nearly all have an equal one beside them, so their names are "was, could be exchanged" from the start. They are shown, and never called certain.
2. **The length of a tab** stays unknown until its parts were looked at, and was seen only with 8 rows.
3. **Messages grow** to 200 KB with five tabs of 96 slots, 2.3 ms for each plugin and look. A shorter form on the way is possible without a change for plugins.
4. **A wrong rule is wrong for all.** So each rule has its written sequences, those of the reviews first.
5. **Two forms side by side** until step 7.
