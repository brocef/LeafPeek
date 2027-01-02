# What LeafPeek knows: a design (Opus)

"Row n" is a row of the facts' table. Nothing was run.

## 1. The idea in ten lines

1. `read(picture, setup)` gives a **snapshot**: what is seen, never what it means. It has no memory.
2. `apply(state, snapshot, time)` gives the new **state**. Nothing else changes the state, and it cannot reach a pixel.
3. **Needs pixels: snapshot. Needs another picture: state.**
4. Everything known has a value and a **standing**: `read` (seen in the newest look), `holds` (not read now, but what was seen since shows it is still so), `last` (it was so then, and may have changed).
5. No value means not known, perhaps with a list of what it can be.
6. Evidence is a set of possible values. Two are intersected; if nothing is left, the newer one wins.
7. A list has parts. A part has an `id`, which stays while it is surely the same thing.
8. Every kind of thing says where it lives (character, map, one opening of a window). When that ends, it ends.
9. Plugins get `state.game` (known) and `state.picture` (the newest picture alone).
10. A plugin remembers what it counted, never what the game shows.

## 2. The snapshot

```rust
struct Snapshot { screen: Screen, panels: Map<PanelName, Panel>, marks: Vec<Mark> }
enum Panel { Found { place, scale, values: Map<Name, Seen> }, NotFound(Why), NotLookedFor }
enum Seen {
    Read(Value),
    OneOf(Vec<Value>),     // its picture is that of several items
    Empty,
    Unlisted,              // in plain view, in no table
    Covered(Hand | Other),
    Unread(Why),           // in view, or not certain: code, facts, place
}
```

- **Every field of every part has its own `Seen`:** `item: OneOf(52)`, `count: Read(10)`.
- **`NotFound` is not "closed".** That conclusion is the state's.
- **`setup`** is what does not come from earlier pictures: the tables, the panels wanted, and how the picture was made (browser, letters, parts). The last travels with the picture.
- **The rule is held by the build:** the package with `apply` does not depend on the packages `picture` and `reader`.

**What reads pixels after `Analysis` today** comes into it:

- **`place`:** `screen: { bright, before_play, choice, cash_shop }`. The Cash Shop is looked for whenever neither status bar nor book is found.
- **`name_items`:** `Unlisted` or `Covered(Hand)` for each slot, its `count`, and the two points where a description allows the mouse.
- **A drag's pictures of slots** stay, as values that can only be compared.

## 3. The state

```rust
struct Known<T> { can_be: Option<Set<T>>, standing: Standing, read_at: Time, from: Picture | Pointed | WorkedOut,
                  waiting: Option<(T, Time)> }              // read once, needs a second look
struct List { id, sheets: Map<SheetKey, Sheet>, open: Known<bool> }   // inventory: a sheet for each tab
struct Sheet { parts: Map<Number, Part>, complete: bool, watched_until: Time }
struct Part { id, number, fields: Map<Name, Known>, changed: (after, until) }
```

**Places.** Parts are numbered from the top of the whole list. `apply` finds how far it is scrolled:

- **By the bar,** if this position of it is known already.
- **Else by content:** the one shift at which all parts read now fit those known, with no other shift fitting.
- **If neither says it,** the look starts a loose sheet, which is joined when a later look fits both. Until then the list is not `complete`.

**Identity.**

1. **A covered part keeps its value only if the nearest read parts on both sides kept their distance.** A seen end of the list, or an unchanged bar, counts as a side.
2. **Rearranged:** something (its looks and its count) left one place and arrived at another, in spans of time that overlap. Or a closed hand drags over the list. Then the sheet's pointed names are dropped, and each changed part gets a new `id`. Filling an empty slot or using up a stack is none.

**Standing of a pointed name.** It `holds` while the sheet stays in sight, a slot covered for a while included, as long as its looks fit and nothing was rearranged. After the sheet was out of sight, or 2 s without pictures, it is `last` until pointed at again. An item in no table keeps no pointed name.

## 4. Applying

```
apply(old, snap, time, again):
  1 screen and window  -> which world, channel and map; what ended goes, with all that lives in it
  2 who                -> name in doubt: put the character's things aside, go to 7
  3 single values and groups (level with EXP)    -> accept, wait, or refuse
  4 lists: find the sheet, the shift, the parts; rearranged?
  5 what one panel says of another: a description names the slot or row at the mouse; a drag; "Character Info" the seller
  6 whatever was not touched -> holds or last
  7 events = the difference between old and new
```

A picture sent `again` moves times only.

**Who writes the rules.** Whoever adds the reader, as one declaration beside it: a single value, a group (today's `GroupCheck`) or a list.

```rust
ListKind {
    name: "inventory", lives_in: Character, sheet: |s| s.tab, scrolls: ByRows(6),
    same_by: ["item"],                     // what must fit
    fields: [("item", AtOnce), ("count", AtOnce)],   // or Twice
    named_by: Description,                 // step 5; always two looks
}
```

Nobody writes a memory. Step 5 is one rule for every list under a mouse.

**Settling.**

- **Evidence that contradicts:** the newer reading wins. A pointed name that proves wrong also takes the pointed names of all its look-alikes in the sheet, since they may have changed places.
- **A second look** is a new picture that says the same. Groups keep their own `resolve`.

**Pictures between two looks** are applied to a copy, which is only shown.

## 5. The exceptions

**None is kept.**

| Row | What becomes of it |
|---|---|
| 2 hand on a description | **Gone.** Searched in each such picture, or kept by exact pixels (row 1). |
| 3 shop's corner | **Moved.** With no coin found, the reader lists loose `marks` (SELLER INFO, arrows) wherever they stand. The state asks whether one stands where the shop stood. Other windows' arrows then do not matter |
| 4, 11 learned pictures | **Made a table in `setup`.** What is learned counts from the next start |
| 5, 7 | **Gone,** with 6 and 8. They serve LeafPeek's own capture, for development, which takes the browser's way, by names |
| 9 slot under the mouse | **Moved** to step 5, with 10 |
| 12 unknown scale | **Moved.** The snapshot says `another_scale`; the state counts to 20 |
| 13 letters | **Gone.** They travel with the picture, and so with one sent again |
| 14 pictures in parts | **Gone** with the programs that send them. |
| 15 parts left out | **Moved.** `NotLookedFor` leaves things as they were |
| 16, 17 before play; choice and darkness | **Moved** to step 1, rules unchanged |
| 21 level from EXP | **Is there already** (group); `from: WorkedOut` |
| 31 labels that follow a row | **Moved.** A shape names a part's `id`; step 4 says where that is now. In doubt it is hidden |
| 32 sentences that flicker | **Moved.** Each unread part has a `since` |
| 44 pointed while the bar is hidden | **Moved.** It is a loose sheet |
| 48 hover that waits for its row | **Moved** to step 5: the description's stats become a field of the row |
| 56 drag to "To sell" | **Moved.** The state knows what is in the hand |

Row 1 stays: its key is all that the answer depends on.

**One loss, not an exception:** with the coin and every mark hidden, no picture says whether the shop is open. Its rows are `last` for 2.5 s, then it counts as closed.

## 6. The interface for plugins

```ts
interface State { /* time, scale … as today */ look: number; game: Game; picture: Picture }

interface Known<T> {
  value: T | null;                                   // null: not known
  could_be: readonly T[];                            // only where value is null
  standing: "read" | "holds" | "last" | "unknown";
  read_at: number | null;
  from: "picture" | "pointed" | "worked_out" | null;
}
interface Game {
  character: { name: Known<string>; level: Known<number>; /* … */ };
  where: { map: Known<GameMap>; world: Known<string>; channel: Known<number> };
  mesos: Known<number>;
  inventory: Record<Tab, KnownList<KnownSlot>>;
  npc_shop: KnownNpcShop | null;                     // null: none is open
  player_shop: KnownPlayerShop | null;
  under_mouse: { description: Description; part: string | null } | null;
  in_hand: Known<Item> | null;
}
interface KnownList<P> { parts: readonly P[]; complete: boolean; in_sight: boolean }
interface KnownSlot { id: string; number: number; item: Known<Item | "empty">; count: Known<number>; place: Place | null }
```

`picture` has only what the newest picture gave: `values`, `areas`, `unread`. `look` rises with each new look.

**Promised**

- The standings mean what part 1 says. `holds` is as sure as `read`, but for the gap in 10.1.
- One `id` is one thing, while LeafPeek runs. Never store it.
- Any value can become unknown at any time. Fields can be added.

**Not promised:** how long something stays known, by which rule, how complete `could_be` is, and the codes in `picture.unread`.

**What a plugin may remember:** what it did, counted or was told, and its records. If it must remember what the game shows, `game` lacks something.

**Older plugins.** `state.values`, `areas` and `unread` stay with today's meaning beside `game` until LeafPeek's own plugins have moved. Taking `values` out is kit 2. Nothing known is filled into `values`, so no "filled in" case of the facts can happen.

While the core is rebuilt, no plugin changes. Then:

| Plugin | On `game` |
|---|---|
| Party Quester | `stacks.ts` becomes a sum over `inventory.etc.parts`. The mouse is `under_mouse.part`, not guessed from a name. Keeps the quest's stage, typed numbers, the party |
| Progression Tracker | Counts parts whose `count` is `read`; a covered stack is `last`, so never new. `complete` replaces the bar's rows 15 and 166; `npc_shop`/`player_shop` its 5 seconds. Keeps session, messages and sums. A refused EXP is `last` |
| Debugger | Draws `game`, or `picture` by its setting. `memory.ts` goes, `between.ts` nearly so. `unread.ts` stays, on `picture` |
| Market Analyzer | Rows, hovers, own list, seller and "To sell" from `game`. Sales compare two `read` counts of one `id`. Keeps visits, checks of earlier visits, prices, the assumed world |

**The kit's helpers**

- **Stay:** `RateTracker`, `Stretches`, `sameName`, `whereaboutsInWords`, `format`, tables. New: `sure(known)`, the value if `read` or `holds`.
- **Needless:** `covered`, `RememberedShop`, `ShopSlots`, `slotOf`, `lookedAt`, `hoveredPoints`, `shopWindow`. `compareLetters` too: the seller's letters are evidence for the state.
- **One plugin's own:** `Presence` goes to the Progression Tracker, its only user.

## 7. Two walks

**A reader for a new panel with a list, say the storage.** Write `locate` and `read`, giving a `Seen` for each field. Write one `ListKind`: lives in this opening, scrolls by rows, same by item, named by the description. Add the type to `game`. Test the reader with pictures, the rules with written snapshots. Covering, scrolling, pointing and ages come by themselves.

**How many scrolls of each kind.**

```ts
leafpeek.draw(({ game }) => {
  const { parts, complete } = game.inventory.use;
  const scrolls = parts.filter(({ item }) => isScroll(item.value));
  const unsure = parts.filter(({ item }) => item.could_be.some(isScroll));
  return lines(sumByName(scrolls), unsure.length, complete);   // "3 stacks not pointed at", "scroll to the end"
});
```

`isScroll`, `sumByName` and `lines` are its own. It remembers nothing.

## 8. The cases

- **a.** Two looks with the description: 52 ∩ {X} = X. The mouse leaves: the picture still allows X, so it `holds`. The count is `read`.
- **b.** Sorted while open: rearranged, so the slots are "one of 52" again. Sorted unseen: the same comparison finds it on return. If every slot looks as before, names are `last`.
- **c.** Counts 12 and 30 change places: rearranged, both names go. Equal counts change nothing visible. Then the closed hand ends the names, or the next description that contradicts one. See 10.
- **d.** Covered: item and count are `last`, 10. Uncovered: the looks fit, so the name `holds`, and the count is `read`, 7.
- **e.** Covered rows are `last`. If the rows below moved up by one, the distance changed: both covered rows become unknown, as either may be the sold one. Those below keep their `id`. Other pages are `last`.
- **f.** A mark where the shop stood: open `holds`, rows by their own evidence. No mark: `last`, and after 2.5 s no shop.
- **g.** The login screen ends the character: everything of theirs is unknown at once. Without it, a different name or impossible level puts the old things aside, and plugins get "unknown". The new name read twice drops them; the old name brings them back.
- **h.** The misread waits. The old level is `last` for one look, then `read` again.
- **i.** While away, the tab is `last`. Back: what reads is `read`; pointed names whose looks fit stay `last` until pointed at.
- **j.** Twice: times move, nothing is confirmed. Two lost: spans of change grow, so more overlap and more becomes unknown. Over 2 s, pointed names are `last`.
- **k.** Its first state holds the whole `game`.

## 9. The way there

1. **The interface first:** types of `game`, and a builder for tests. Plugins can then be written before the core fills it.
2. **The snapshot whole:** move the pixel questions in front; rows 2, 3, 4, 5, 7, 11, 13. The state gets its own package.
3. **One `apply`:** put today's `GameState`, `Whereabouts`, `BeforePlay` and the scale count behind it, unchanged.
4. **Single values and the inventory in `game`.** Then the Debugger with its setting, and Party Quester, which frees the waiting part of the item table.
5. **The shops and step 5's rows in `game`.** Then the Progression Tracker; labels follow an `id`.
6. **The Market Analyzer.** Its move first ends on `values`, by its books.
7. **Kit 2:** `values` and the needless helpers go, with their Rust twins.

**Answer books.** Today's engine keeps making `values` until step 7, so its books go on holding. Step 2 changes a few answers (`coin_hidden`, learned names); each is named in `otherwise.jsonl`. Lists get new tests from written snapshots, and one property: with parts covered at random, nothing is `read` or `holds` that the uncovered run denies. The plugins' evenings hold messages without `game`, so a plugin that changes over begins a new book.

## 10. Against this design

**Weakest points**

1. **Look-alikes with equal counts that change places between two looks.** If neither the closed hand nor a description falls into a look, a name `holds` and is wrong. At 2 pictures a second that can happen. The full cure, never to hold a name whose twin has the same count, would leave many scrolls unnamed. So measure 6 is not fully met here; the owner should decide.
2. **Finding the shift is the hard part.** I did not check whether a bar's position gives the exact row. Lists with many equal entries will often stay loose.
3. **Strict ends cost the player pointing.** After a closed inventory, pointed names are only `last`. Party Quester counts them today, and has to choose whether `last` is enough.

**What it costs**

- A search for loose marks in most pictures, and for the hand in some, not measured. Without marks, case f is always "no mark".
- Larger messages: six tabs, with lists of 52 names. Each different list is sent once.
- Two forms of the state from step 4 to 7.

**What I nearly took:** the state keeps the last snapshots, and every question ("what is in slot 7?") is a pure function over them. No update can go wrong. But a tab seen 20 minutes ago needs all snapshots or a summary, and a summary is the state again.
