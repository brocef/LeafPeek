# How LeafPeek keeps what it knows (design by Fable)

Row numbers are those of the facts' table. Nothing was run.

## 1. The idea in ten lines

1. `read(picture, settings) -> Snapshot`. Nothing else goes in, nothing is kept. The settings (letters, browser or not, tables, panels wanted) are written into the snapshot.
2. A snapshot says of every part of every panel one of five things: read, empty, covered, does not read, not looked for.
3. `apply(state, snapshot or none, time) -> (state, events)` is the only thing that changes the state. It is tested with lists of snapshots, without pictures.
4. The state is a tree of **known things**. Each has a value, when it was last seen, since when it is known, from what, and whether it can have changed unseen.
5. A thing in a list is held by **its place in the game's own list** (tab and slot number, page and row), never by its place in the picture and never by "the same item".
6. What is seen now always wins. What is remembered never overrules a look, and never confirms itself.
7. Each kind of thing has one file of rules, in one fixed form: how to place it, what is "the same", what ends it.
8. Plugins get `game` (what is known) in types of its own, and `look` (the snapshot) beside it. They ask no reader and name no reader in `game`.
9. Today's `state` message stays exactly as it is, gaps as gaps, until LeafPeek's own plugins have moved. It is never filled in.
10. A plugin remembers only what it did itself: counts, sessions, the player's input. Never what is in the game now.

## 2. The snapshot

```rust
struct Snapshot { settings: Settings, picture: PictureFacts, panels: Map<PanelName, Sight<PanelValue>> }
enum Sight<T> {
    Read(T),                 // seen, with its parts
    Absent,                  // looked for; the panel is not there
    Covered(By),             // something lies over it: window, hand, description
    Unread(Code, Facts),     // there, but does not read
    NotLookedFor,            // nobody needs it, or the picture's part left it out
}
```

A list's value is `parts: Vec<Sight<Part>>`, with `Read(Empty)` for an empty slot, plus **where the window stands in the list** (`tab`, `scroll`, `page`), each a `Sight` too. Today's null, `covered` and `text_in_view` become this one form.

**The rule for what belongs in it:** a fact that this picture alone proves, and that anybody after the reader needs. Nothing after `read` touches pixels. So these move into the reader:

- **`place` (`whereabouts.rs:39`, before play, Cash Shop):** `picture.screen = Play | BeforePlay(kind) | CashShop | Dark(brightness)`, looked for in every picture.
- **`name_items`:** each slot gets a `look`: the number of its group of look-alikes from the item table (one item, or "one of 52"), or for a picture unknown to the table a checksum. Names are no longer spelled out 52 times.
- **For pointing:** the description, the two points where the mouse can be, and for a slot under the hand the `look` read from the part that the hand leaves free (today `names_beside_the_hand`).
- **For the hidden coin:** every mark of a player's shop that is found, with the corner it gives.

Pictures between looks are read the same way; `peek(state, snapshot)` shows them and changes nothing (`glance` today).

## 3. The state

```rust
struct Known<T> {
    value: T,
    seen_at: f64,          // the last look that showed it, or showed what fits it
    since: f64,            // when this value was first known
    from: Read | Pointed | WorkedOut,
    seen: bool,            // the newest new look showed it
    firm: bool,            // nothing can have changed it unseen, by its kind's rules
}
```

- **A leaf** is one `Known`: name, level, EXP, map, world, channel, mesos (its own leaf, no longer a field of two lists).
- **A list** is a map from position to part. Inventory: `(tab, slot number)`; shops: `(side, row number in the whole list)`. A part has fields that are leaves of their own: `look`, `item`, `count`, `price`. So a slot can have a firm name and a loose count.
- **Not in the map means not known.** "In doubt" is always: remove.
- **`firm` is false for anything unseen that the game can change without a sign** (counts, mesos, covered rows). Such a value is "10, seen 40 s ago", never "10".

**Identity.** Position comes from the snapshot's `scroll` or `page`. Where that does not read, `apply` looks for the one shift at which every read part fits what is known. No shift, or two: the look is not placed and changes nothing in that list. A description read meanwhile waits until a look is placed (row 44).

**The arrangement** of a list is trusted as long as each look is explained by the game's single actions: a count rises or falls, a slot empties or fills, one stack moves, two stacks change places (their looks and counts are exchanged). A look that shows anything else (two or more occupied positions with another look) breaks it: seen positions take what is seen, every unseen position and every pointed name of that list is removed.

## 4. Applying

```
apply(state, snapshot?, time):
  1. time:      no snapshot (none came, or the same picture again) -> only step 6.
                a gap over 2 s -> drop pending, firm = false on everything unseen and on pointed names
  2. character: the identity check, as today. undecided -> nothing is accepted. another -> remove all that is the character's
  3. picture:   screen, world and channel (rows 16 to 18), scale (row 12)
  4. panels:    in a fixed order, each by its kind: place, compare, end, write, hold for a second look
  5. across:    description -> slot or row (pointing); hand -> "To sell"; NPC shop's own side -> the same inventory slots
  6. ageing:    limits of time (a shop unseen for 2 s is closed)
  7. events:    from what changed between two *seen* values, with `unseen_for`
```

**Who writes the rules:** whoever adds the kind, in `rust/engine/src/kinds/<kind>.rs`, as data where possible:

```rust
pub const INVENTORY: ListRules<Slot> = ListRules {
    position: by_scroll,                 // or by_page, or fixed
    same:     |now, known| now.look == known.look,
    fields:   &[("count", Loose, Confirm(1)), ("item", Firm, Confirm(2))],
    ends:     &[OtherCharacter, ArrangementBroken],
};
```

Leaves use today's `ValueDefinition`. One engine runs all kinds; a kind may add one function for step 5.

- **What ends knowledge:** seen otherwise; arrangement broken; another character; a rule of time; nobody needs the panel.
- **Contradiction:** the look wins. An unusual change waits for a second new look that agrees (today's `held`, now for parts too). The state alone never counts as a second look.
- **Two looks confirm one:** a pending value is in the state, not in `game`. Pointing (rows 6, 10) is a field with `Confirm(2)`.

## 5. Each exception

| Row | What | Decision |
|---|---|---|
| 2 | Hand on a description, `while_alike` | **Gone.** The search runs each time. If too slow: a fixed area around the line, still by the picture alone |
| 3 | `shop_was` | **Moved.** The reader reports all marks found; the state says "open, coin hidden" when a shop was known at that corner. See below |
| 4, 11 | Learned pictures | **Moved:** a table in the state, checksum to name, filled in step 5. Own capture only, as today. Gone once the full item table is in |
| 5, 7, 9 | Slot under the hand | **Moved.** The state knows each position's `look` from before the hand came; the snapshot gives description, points and free part. |
| 14 | Pictures in parts | **Gone** with the programs that send parts (design 5.5). Until then scale and places are settings, written into the snapshot |
| 21 | Level from EXP | **Moved** to step 4, `from: WorkedOut` |
| 44 | Pointed while the bar is unread | **Moved:** pending evidence |
| 48 | Descriptions waiting for their row | **Moved:** step 5, `row.described` |
| 56 | The drag | **Moved:** `hand: Known<Part>`; stays in the Market Analyzer until its move ends |
| 12 | Unknown scale in a row | **Moved:** a counter in the state; the reason is rewritten in `game`, not in the snapshot |
| 13 | Letters of the last picture | **Gone:** a picture sent again is not read again |
| 15 | Areas of panels left out | **Moved:** `NotLookedFor` keeps what is known |
| 16, 17 | Before play; choosing a world | **Moved:** rules over `picture.screen` |
| 31 | `Following` | **Moved:** `peek` places known rows by the newest picture between |
| 32 | Since when a part does not read | **Moved:** `unread_since` on the part |

**Kept:** row 1 (class a, no state). **Possibly kept: row 3.** If the search for marks in the whole picture is too slow, or an arrow also stands in another window (facts 8.1), the state hands the reader *places to look at*, written into the snapshot as a question. The proof that there is no other way is then the measurement; I cannot give it from reading.

## 6. The interface for plugins

```ts
interface Known<T> { value: T; seenAt: number; since: number; from: "read" | "pointed" | "worked_out"; seen: boolean; firm: boolean }

interface Game {
  time: number;
  character: { name?: Known<string>; level?: Known<number>; job?: Known<string>; exp?: Known<Exp> };
  place: { map?: Known<GameMap | MapTitle>; world?: Known<string>; channel?: Known<number> };
  mesos?: Known<number>;
  inventory: { open: boolean; tabInView: Tab | null; tabs: Partial<Record<Tab, KnownList<Stack>>> };
  shop?: { stock: KnownList<ShopRow>; own: KnownList<ShopRow> };
  playerShop?: { seller?: Known<string>; rows: KnownList<PlayerRow>; coinHidden: boolean };
  hand?: Known<Stack>;
}
interface KnownList<P> { inView: [first: number, last: number] | null; parts: Part<P>[] }   // only known positions
type Part<P> = { at: number; place: Place | null; empty: Known<true> } | ({ at: number; place: Place | null; empty?: undefined } & Fields<P>);
interface Stack { look: Known<number>; item?: Known<Item>; count?: Known<number> }

leafpeek.onGame((game: Game, look: Look) => void);   // look.snapshot, look.areas, look.unread, look.again
leafpeek.items.couldBe(look: number): Item[];
```

- **Promised:** the meaning of `Known`; `seen` only for what a new look showed; positions are the game's; an absent part is not known; events come only from seen changes; the whole `game` in every message, so a plugin started late has it at once.
- **Not promised:** which rule ended something, how many looks confirm, pending values, readers' names and codes (those live in `look` only, and may grow).
- **Older plugins:** `state` keeps today's meaning: the last whole value, nulls for covered parts. It is made from the same state as a second view. So none of the 17 dependencies in the facts' section 7 breaks at any step.

**Plugin by plugin, when it moves:**

- **Party Quester:** drops `stacks.ts`; reads `tabs.etc` and counts by `item`. Its "under the mouse now" is `from === "pointed" && seen`.
- **Progression Tracker:** drops `looks.ts` and the places of `bag/`; counts a change only between two `seen` counts. Shop open is `game.shop` present. "Refused EXP" is read from `look`.
- **Debugger:** drops `memory.ts` and `between.ts`; draws `game`, violet with age where `!seen`; its setting draws `look.snapshot`. Reports hold both.
- **Market Analyzer:** counts sales and ties from rows with `seen`; `coinHidden` replaces the code; pixel places stay in `look`.

**Kit helpers.** Needless by the core: `covered`, `RememberedShop`, `ShopSlots`, `shop-window`. Stay for everybody: `Presence`, `rates`, `stretches`, `names`, world and channel in words. To the Market Analyzer: `letters`, until the state resolves a seller's name (row 55).

**What a plugin may still remember:** what it counted, recorded or was told by the player. If a second plugin could want the same answer about the game now, it belongs in the core.

## 7. Two walks

**A reader for a new panel with a list** (say storage):
1. Write the reader: it returns `Sight<Storage>` with `parts` and `scroll`.
2. Write `kinds/storage.rs`: one `ListRules` constant.
3. Run the command that writes the kit's types: `game.storage: KnownList<StorageRow>` appears.
4. Test with a list of snapshots in a file: scroll, cover, close. No picture, no plugin touched.

**A plugin that counts scrolls:**

```ts
leafpeek.onGame((game) => {
  const counts = new Map<string, number>();
  let unnamed = 0, loose = false;
  for (const part of game.inventory.tabs.use?.parts ?? []) {
    if (part.empty || !part.count) continue;
    if (!part.item) { unnamed += 1; continue; }          // not yet pointed at
    counts.set(part.item.value.name, (counts.get(part.item.value.name) ?? 0) + part.count.value);
    loose ||= !part.count.firm;
  }
  draw(counts, unnamed, loose);
});
```

It keeps nothing.

## 8. The cases

- **a.** Look 1: description X, position p, known `look` of p contains X: pending. Look 2 agrees: `item = X, from pointed`. The mouse leaves, p reads with the same `look`: `seen` stays true, `since` stays.
- **b.** Open: one look shows several occupied positions with other looks: arrangement broken, pointed names and unseen positions of the tab go. Closed: the same comparison at the first look after opening. If nothing seen differs and looks never stopped, names stay; after a gap they are not `firm`.
- **c.** Counts differ: looks and counts are exchanged, the names go with them. Counts equal and the drag not seen: nothing shows it. See weak point 1.
- **d.** Covered: count 10 with `seen` false, `firm` false, its age. Uncovered: 7 is read and wins; the name stays, since the look is the same. One event, with `unseen_for`.
- **e.** Rows are held by number over all pages. The two covered rows keep their values, not `seen`. A sold row on the page in view is read and wins. On another page it stays "seen 20 s ago" until that page is seen; no sale is told before.
- **f.** The snapshot has marks at the known corner and no coin: `coinHidden`, rows are read as ever. No marks: the shop is remembered and ends after 2 s.
- **g.** Look 1: the bar does not fit, no name: the check opens, nothing is accepted, nothing is `seen`. Look 2: another name, which needs one more look. Then all of the character is removed.
- **h.** An unusual change is pending. The next look reads the old level: dropped, never in `game`. `look` shows it.
- **i.** Each tab is a list of its own; the other one ages. Back: compared as in b.
- **j.** The same picture: no snapshot, only ageing, nothing confirmed. Two looks lost: under 2 s, nothing ends; over it, pending goes and `firm` falls.
- **k.** The whole `game` at once, with ages. No events are replayed.

## 9. The way there

0. **Measure** facts 8.1, 8.2, 8.6.
1. **One `Snapshot`:** `Analysis` plus what `place` and `name_items` read. A test reads pictures twice and in another order. Messages unchanged.
2. **`apply` around today's `GameState`:** leaves only, same answers. `state` becomes a view of it.
3. **Inventory as a list,** pointing inside it; the message `game` beside `state`; Debugger and its setting; Party Quester moves.
4. **Shops and mesos;** the Tracker moves.
5. **Picture facts:** rows 12, 16, 17, 31, 32; row 3 by the measurement.
6. **The Market Analyzer** first ends its move to TypeScript against today's `state`, held by its books. Only then it changes to `game`, as a named difference. The Rust helpers go with its Rust copy.
7. **Kit 2:** `state` goes; its values are `look.snapshot`.

**Answer books:** the books of the state (201) and of world and channel (224) must answer the same through `apply` and the old view. The learner's 120 cases and `Pointing`'s one get named differences in `otherwise.jsonl`. Every new rule is a snapshot-list test beside its kind.

## 10. Against this design

1. **Position is not proof.** Two look-alike stacks with equal counts, exchanged between two looks, or a stack used up and filled again by a look-alike with the same count, leave a wrong name that is shown as known. The sums by name stay right in the first case, not in the second. The strict cure (a pointed name holds only while its tab stays in sight) gives up the closed inventory that the owner asked for.
2. **A wrong rule is wrong for everybody.** Today a bad rule spoils one plugin. Here the kinds' rules hold knowledge of the game (what can change unseen) inside the core, and every plugin trusts `firm`.
3. **Pure reading costs time that is not measured:** marks of a shop, the hand, the Cash Shop in every picture. Row 3 may come back as a recorded question. Meanwhile two interfaces live side by side.

**Nearly taken:** hold stacks as things that move, so that a sort keeps every name. It fails on the very items that need it: look-alikes cannot be followed through a sort.
