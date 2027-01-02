# How LeafPeek keeps what it knows (design by Sonnet)

## 1. The idea

1. A picture is read into a **snapshot**: what this one picture shows, and what it does not show and why.
2. `read(observation, options, tables)` has no memory. Options come from settings and manifests, never from the state.
3. The core holds the **state**: one fact per thing in the game (a level, a slot's name, a slot's count).
4. `apply(state, snapshot) -> (state, events)` is the only thing that changes it.
5. Every fact says when it was seen, how it was learned, and one of three standings: **now**, **held**, **last**.
6. Forget on one look. Believe on two, wherever a single misreading would matter.
7. Seeing that a thing *looks* the same never renews what the look cannot show (which of 52 scrolls).
8. Each kind of thing has a short rule: its scope, what identifies it, which fields can change unseen.
9. Plugins get a public view of the state, and the snapshot beside it. Neither is the core's own structure.
10. A plugin remembers what *happened*. What *is* belongs to the core.

## 2. The snapshot

```rust
enum Seen<T> { Value(T), Empty, Covered{certain}, Unread(Code) }
enum Panel<T> { Found{area, contents: T}, NotFound, NotLooked }
struct Snapshot { picture: PictureId, time, screen: Screen,  // before play, dark, channels, scale
    status, inventory: Panel<ListView<SlotSight>>, description, ...one per panel,
    shop_marks: Vec<Place> }   // SELLER INFO, scroll arrows, wherever found
struct ListView<C> { tab: Seen<Tab>, position: Seen<ScrollMark>, cells: Vec<C> }
struct SlotSight { look: Seen<Look>, count: Seen<i64>, place,
    hand_leaves_telling_part: Option<bool>, count_under_hand: Option<i64> }
enum Look { Only(Item), OneOf(GroupId), Unknown }   // what the icon alone says
```

**What belongs:** what follows from this picture and fixed tables and a later step may need.

**Pixels read after `Analysis` today**

- `place` (dark bottom, screens before play, Cash Shop): into `screen`. The Cash Shop is then looked for in every picture, not only while a world is known.
- `name_items`: what `Pointing` cuts out becomes fields of `SlotSight`. `Learner` and `name_learned` go, since items are named from the full table.
- `keep_sample`: a development tool that writes files; it stays.

The dragged-item and description readers run only when needed. The core's rules need them whenever the inventory is needed, so the panel list declares that once. The state never switches a reader on.

## 3. The state

```rust
struct Fact<T> { value: T, seen_at: Time, since: Time, from: From, standing: Standing }
enum From { Read, Pointed, WorkedOut }
enum Standing {
    Now,   // in the newest picture
    Held,  // not in it, but nothing since can have changed it without being seen
    Last,  // it can have changed unseen
}
// Not known: no Fact.
```

Three holders cover everything: a **value** (job, map, mesos with its own time, fed by both windows that show it), a **group** accepted together (level and EXP, with today's `GroupCheck`), and a **list** of cells by position, each cell with facts of its own (`look`, `name`, `count`; in a shop `price`, `sold`, `stats`).

Standing is per field: uncovering a slot renews `look` and `count`, not a pointed name.

**Identity.** The game shows only places, so knowledge hangs on a position in a list, not on screen.

```
align(list, view):
  tab unread                      -> apply nothing
  position reads                  -> the cells from that position (the kind converts the mark)
  else exactly one offset where every cell read now and before agrees,
       at least one of them not empty -> that offset
  else                            -> floating: apply nothing to the list;
                                     keep a pointed name with this view until a position reads
```

If two or more cells then show another look than before, the list was rearranged: its pointed names and details are forgotten. One function serves all lists.

Lists are keyed by their owner: inventory by tab, NPC stock by shop window, player shop by seller. An unnamed shop lives only while in sight.

## 4. Applying

Order of `apply`:

1. **Same picture?** If the id equals the last one, refresh the times of `Now` facts and stop. Nothing is confirmed.
2. **Screen:** before play, world and channel, Cash Shop, time without pictures.
3. **Who is playing:** today's identity check.
4. **Boundaries:** end everything whose scope ended.
5. **Lower standings:** what was `Now` and is not in this snapshot becomes `Held` or `Last`, by the kind's rule.
6. **Readings:** values and groups, then lists (align, sort check, cells).
7. **Pointing:** a description plus the mouse's two points picks the one cell whose look allows that name. Two looks must agree. Stats of a shop row bind the same way.
8. **Events** from the differences.

**Who writes the rules:** whoever writes the reader, in Rust, beside it, mostly as a declaration:

```rust
list_kind!(inventory {
    scope: Character,              // ends on another character, or LeafPeek restarting
    key: tab,
    identity: look,
    drifts: [count],               // Last as soon as out of sight or covered
    bound: [name: Pointed],        // forgotten when look changes
    confirm: [name],               // two looks
});
```

**What ends knowledge:** another character (all of the character's), another map or channel (shops), another world (market things), a changed look in the cell, two changes at once, a seen drag (names of the dragged group), a restart (everything). A closed or unneeded panel ends nothing; its facts become `Last`.

**Contradictions.** What is read now wins. For a `confirm` kind, one differing reading does not replace the old value but makes it `Last` until the next look settles it. Bound knowledge is forgotten on one differing look.

**The look-alike rule.** If another cell of the tab has the same group and count, a pointed name is `Last` once the mouse leaves, never `Held`, since the two can be swapped unseen.

A picture between looks is applied to a copy, for drawing; that replaces `glance`.

## 5. The exceptions, row by row

| Row | Fate | How |
|---|---|---|
| 2 hand on a description | gone | Search every time. A cache by exact pixels only, if measured to be needed |
| 3 shop corner | moved | Snapshot lists marks found anywhere; the state asks whether one stands where the known corner says |
| 4, 11 learned pictures | gone | Full item table. Own capture is for development |
| 5, 7 slot under the hand, own capture; resting mouse | moved | Snapshot has the slot pictures, never sent to plugins; the state compares them |
| 9 slot under the hand, browser | moved | Rule 7 of `apply`; the two yes-or-no answers and the count are in `SlotSight` |
| 12 unreadable scale | moved | Snapshot says which scale was tried and failed; the state counts and words the notice |
| 13 letters of the last picture | gone | The letters are part of the observation, so "again" carries them |
| 14 parts of a picture | gone | The sender's statement is part of the observation; its senders are leaving |
| 15 areas a part left out | moved | `NotLooked` leaves facts and places as they are |
| 16 window that showed play | moved | A fact of the state |
| 17 world and channel being chosen | moved | A pending fact of the state |
| 21 level from EXP | moved | Already a group rule; the code goes from the reader's file to the rules |
| 31 `Following` | moved | A label hangs on a known row and takes its newest place; no alignment, no label |
| 32 since when a part does not read | moved | `unread_since` on the cell |
| 44, 48 pointed while the list's position or row is hidden | moved | The floating pointed name of `align`, one rule for all lists |
| 56 drag for "To sell" | moved | A `drag` fact in the state |

**Kept as exceptions: none.** Kept answers by exact pixels (row 1) are not state. The state changes how often pictures are taken, not how one is read.

**At risk:** row 3. The whole-picture search is not measured. If it cannot run at all, the state would have to tell the reader where to look; not before measuring and trying a cheap first pass.

## 6. The interface for plugins

`Known` is its own type, built by one function, so the state behind it can change.

```ts
interface State { /* today's fields: the snapshot */ known: Known }
interface Fact<T> { value: T; seen_at: number; from: "read"|"pointed"|"worked_out";
                    standing: "now"|"held"|"last" }
interface Known {            // only panels the manifest reads
  character?: {name?, level?, job?, exp?}; place?: {map?, world?, channel?}; mesos?;
  inventory: {open: boolean; tabs: Partial<Record<Tab, KnownList<KnownSlot>>>};
  npc_shop?: {open, stock, own};  player_shop?: {open, seller?, rows};
}
interface KnownList<C> {
  cells: {at: number; cell: C; place: Place|null /* on screen now */}[];
  whole_seen_at: number|null;     // last time every cell read at once
}
interface KnownSlot {
  look?: Fact<Empty | ItemRef | {one_of: GroupId} | Unknown>;
  name?: Fact<ItemRef>;           // only when more than the look says it
  count?: Fact<number>;
}
```

**Promised:** a present fact was seen; absent means not known; the meaning of the three standings; fields are only added. **Not promised:** that a cell keeps its knowledge, which rule ended it, that two looks are consecutive, or how a case is judged beyond "a rule may only become more careful".

`one_of` is a group's number; the kit's item table lists its names, so 52 names are not sent per slot. The whole of `known` is sent each time, since a busy plugin misses states.

**Older plugins:** `values` stays exactly as today, with the name under the mouse, until none of our plugins reads it. Nothing old is filled into it, so none of the "filled in" breakages happens.

**A plugin may remember** what happened, what the player typed, what a page handed over and its drawing. Never how the game is now.

**Plugin by plugin**

- **Debugger:** draws `known` (`held` and `last` in violet with age); the setting draws `values`. `memory.ts` and `between.ts` go. `unread.ts` stays.
- **Party Quester:** the `Etc` class of `stacks.ts` goes. It reads `known.inventory.tabs.etc`; "none of it" is `whole_seen_at` with no cell for it. Typed numbers, stage and party stay its own.
- **Progression Tracker:** `shopOpen` moves to `known.*_shop.open`, later slots too, with `count.seen_at` telling fresh from old. Bag counting and sessions are history and stay.
- **Market Analyzer:** stays on `values` until its move from Rust ends. Then remembered rows, page numbers, stats by slot and the seller's name come from `known`. Visits, records and sales stay.

**Kit helpers**

- Made needless by the core: `covered`, `RememberedShop`, `ShopSlots`, the mouse's points in `shop-window`.
- Stay, offered to everybody: `rates`, `stretches`, `presence`, world and channel in words.
- Belonging to one plugin: letter and name comparison goes to the Market Analyzer, except what the core needs for the seller's name.

## 7. Two walks

**A new reader for a storage window.** Write the reader and add `storage` to the snapshot; declare `list_kind!(storage { scope: Character, identity: name, drifts: [count] })`; add its public type (a command writes the kit's); test with a list of snapshots. Scrolling, sorting, covering, ages and the Debugger's drawing come from the generic list.

**A plugin that counts scrolls.**

```ts
const use = state.known.inventory.tabs.use;
for (const { cell } of use?.cells ?? []) {
  const named = cell.name?.value ?? itemOf(cell.look?.value);
  const count = cell.count;
  if (named && isScroll(named) && count) add(named.name, count.value, cell.name ?? cell.look);
  else if (isScrollGroup(cell.look?.value)) unnamed += count?.value ?? 0;
}
// "60% helmet scroll: 12 (3 as last seen 4 min ago). 5 scrolls not pointed at yet."
```

It keeps nothing; `whole_seen_at: null` means parts may never have been seen.

## 8. The cases

**a. Pointed scroll, mouse leaves.** Two looks bind `name`. Mouse gone: `held` if no other cell has the same group and count, else `last`.

**b. Sorted.** Open: two or more looks change at once, names forgotten. Closed: they became `last`; on reopening the same check runs. A sort that only exchanged identical-looking stacks shows nothing; names stay `last`.

**c. Look-alikes dragged.** A seen drag forgets the group's names. Different counts: two changes. Same counts, drag missed: invisible to any design; the names were already `last`.

**d. 10 to 7 under a window.** Covered: `count` is `last` 10. Uncovered: `now` 7. One change, same look, so the name stays.

**e. Three-page shop.** Rows sit at page × rows + row. Pointed rows get stats. Pages out of sight are `last`. A sold row reads as sold when its page returns. Page unreadable: nothing applied.

**f. Coin hidden.** A mark stands at the known corner: `open` stays true, rows are `last`. No mark for two looks: `open` false, rows kept under the seller as `last`.

**g. Another character.** During the identity check, character facts are withheld. Two looks agree on the new name: new stint, old facts end.

**h. Level misread once.** Pending; old level `last`. The next look reads the old one: `now`, no event.

**i. Tab left for 5 minutes.** Its cells are `last`. On return, looks and counts that read are `now`; pointed names stay `last`.

**j. Same picture twice; two looks lost.** Twice: only times move. Lost: nothing is inferred from them; after the gap limit drifting facts are `last`, and events say `across_gap`.

**k. Plugin started late.** Its first state has all of `known`, with ages. Nothing is replayed.

## 9. The way there

1. **Snapshot type.** Move the late pixel reads into readers; `apply` wraps today's `GameState::observe`. Same answers, apart from cost.
2. **`known` for single values**, added to the message. Plugin work goes on.
3. **Inventory list**, with pointing in `apply`; `values.inventory` filled as today.
4. **Debugger**, then **Party Quester**, each its own change, possibly by another agent meanwhile.
5. **Shops**, marks and `Following`.
6. **Tracker**, then **Market Analyzer** after its move.
7. Remove `learning.rs` and needless helpers (with their `helpers.jsonl` lines); later rename `values` to `seen`.

**Answer books:** steps 1 and 2 should answer the same. Later differences are named in `otherwise.jsonl`; new behaviour is tested as lists of snapshots.

**Market Analyzer's move:** its books go by messages, and `values` does not change, so neither work waits.

## 10. Against this design

**Three weakest points**

1. **Names of look-alikes.** Most of a scroll tab is `last` once the mouse has gone. An unseen swap shows a wrong name, marked `last`. If the owner counts that as shown as known, such names must go, which undoes this item's wish.
2. **Aligning lists.** I have not checked that the scroll mark converts into a row. If not, lists are held in parts, and matching fails on runs of identical slots.
3. **A longer message and two forms of the same thing** (`values` and `known`) for some months. The cost of sending them to a shut-in plugin is not measured.

**Costs:** new state holders, a public type beside each panel, two searches added to every picture.

**The design I nearly took:** keep no facts, only a short log of sightings for each position, and work `known` out when asked. Rules would be easy to change. Rejected because "what ends this" then hides in every query, a sort must be found again each time, and the log needs forgetting rules, which is state under another name.

Memory in the kit is out: a busy or late plugin misses states, and only the core sees every snapshot.
