# NOT READY: the second draft's interface (sections 6, 7, 8, 10 at d0e600d1b). Read only; nothing run or edited.

**1. The first review's eight MUST points**
- M1 complete types: PARTLY. HP and MP added ("hp: Known<Bar>; mp: Known<Bar>"), but types still have "…", and there is no table of where each of today's values goes.
- M2 old taken for certain: ANSWERED. "An old value is called `was`".
- M3 covered / unknown: PARTLY. "one_of... Empty: no idea" (finding 5).
- M4 watched changes: PARTLY. "`watched` says that no look was missed" (findings 6, 7).
- M5 snapshot ties plugins: PARTLY. "nothing to build on... a gap in `game`, and is listed as such". No list exists.
- M6 open/closed: ANSWERED. `Window {is: "open" | "closed" | "unknown"; seen_at}`.
- M7 who gets what: ANSWERED. "Who gets what" (but findings 7, 12).
- M8 end of `values`: ANSWERED. "refused in a clear sentence... Players' own plugins go online after that".

**2. Code against section 6**
```ts
// (a) EXP per hour
const game = ???;                                  // no way to get one
const e = latest(game.character.exp);              // Exp is undefined: percent? total?
rate = (e - first) / (game.time - t0);             // compiles; wrong over level-up, another `play`, old values
// (b) scrolls
for (const s of game.inventory.tabs.use.pieces.flat()) n[s.item.value] += s.count.value; // type error, good
for (...) n[latest(s.item)] += latest(s.count) ?? 0;  // compiles; counts overlaps twice, old as current
countOf(game.inventory.tabs.use, whichItem);       // how do I make an Item, or list my scrolls?
// (c) shop prices
post(game.player_shop.rows ...);                   // "rows: …": cannot be written
// (e) mark
draw(slot.on_screen);                              // which pixels, from what corner?
```
(d) Python: cannot be written at all: no message, no framing, no event form.

**Findings**

1 MUST. No entry point. "in a web page, in a plugin, and as JSON", but nothing shows how an application gets `game`, subscribes to events, gives pictures, asks for panels, or what the JSON looks like or which version it is. Section 10 has no step for it, yet says applications "can begin" after step 1. Mend: one page in section 6 with the page call, the event call, the JSON messages and a version field.

2 MUST. Not defined: Item, Tab, Exp, Bar, GameMap, SlotRef, Place, `npc_shop: …`, `rows: …`. No place at all for: descriptions and equipment stats, to_sell, dragged item, character info, own shop open, BUY ITEM, sold, per bundle, gain lines, a map title that fits several maps (values.ts `MapTitle`; party_quester/index.ts reads `map.value.id`). market_analyzer's manifest reads five such panels. Mend: the full type file, and the promised gap list with a decision for each.

3 MUST. `on_screen: Place` cannot be drawn. Today a slot's place is counted from its area's corner in the game's own pixels, and the drawer needs the area's x, y and scale (plugins/debugger/items.ts:29-31). `game` has no areas and no scale. Mend: say `on_screen` is ready to draw, in the drawing's pixels, and give the scale.

4 MUST. Counting goes wrong. A count is "was" once unseen, so it may have fallen; `countOf` returns only `{at_least, at_most}`, with no age or certainty, so "at least 12" can be false. `pieces` overlap, and `slot: number` has no meaning in a piece whose place in the tab is unknown. Python and C# get no helper and must redo this. This contradicts "one interface". Mend: the core puts totals per item in `game`: `{at_least, at_most | null, sure, seen_at}`, where at_least counts only what is sure; an unplaced piece has `slot: null`.

5 MUST. A slot cannot say covered, in view but in no table, or unreadable: all are `one_of: []`. Party Quester depends on the difference (party_quester/stacks.ts `#kinds`: `[""]` against null; `#without`). Mend: each slot has `look: "empty" | "item" | "unlisted" | "covered" | "unread" | "not_in_sight"`.

6 MUST. `Change<T> {what: string; ...}` cannot be used: no tab, slot, row, item, `play` or order number, and no word on whether a shop was open then. "A count fell": of what? Mend: a union by kind (value, slot, row) with those fields. List which of today's events stay; "another character" and the five named leave out the capture, window and whereabouts events that the Tracker and Debugger manifests ask for.

7 MUST. The Progression Tracker cannot live on this.
- Section 7: it "counts by changes that were `watched`". Potions drunk with the inventory closed are never watched. The Tracker compares looks across closings (bag/index.ts: `closed()` clears the places but keeps `stretch.sights`). Mend: either it counts unwatched changes too (then say what changes an unplaced piece gives), or it keeps its own comparison and you say what it reads.
- It does not ask for `player_shop` (plugin.yaml `reads`) and goes by `areas` (looks.ts:66). Under "missing, not asked for" the shop is unknown, so sales count as potions used. Mend: every plugin gets every `window` state.

8 MUST. "An event comes after the `game` that holds it" does not hold as a promise to a busy plugin: only the newest state waits, so the `game` it holds is newer than the event. "Each once" is also false today: `events_dropped` (rust/engine/src/subscriptions.rs:93). Mend: "your `game` is at least as new as the event; a Change carries all you need; if events were dropped you are told, and start again from `game`".

9 MUST. Nothing says that pictures stopped. Game closed or minimised: `time` stands still and level, name and map stay "sure", so an application shows them as current. Mend: `pictures: {live: boolean; since: number}`.

10 MUST. Step 1 is too small. It sends six values; inventory comes at step 4, shops at 5. So Party Quester, Tracker, Market and the item table still wait for the core (section 10 admits the last), and the builder can make states the core never will. "Plugins go on with `values`" is the owner's measure not met. Mend: step 1 has the full types, both entry points, and the core filling all of `game` from today's values with no memory (in sight: sure; else missing). Later steps only make it know more, and no plugin waits.

11 LATER. Names: `play` is today's `stint`, use that; `Window` is already a browser type and shares `is` with Known (use `Opening {state}`); `seen` the snapshot beside `seen_at` is confusing (`newest`). `latest()` throws the warning away: call it `sureOrOld`.

12 LATER. "withheld" means both "names rule" and "in doubt who plays". `window` and tabs cannot say "not asked for".

13 LATER. Times have no way to become dates for applications. `| string` swallows the listed words in TypeScript; use `(string & {})`.

14 LATER. Party Quester loses "point at it again" (`lost`), and a name pointed at before leaving the quest's map stays after it; it needs `named_at`. Market Analyzer moving to `values` and then to `game` is two moves.

What can go: nothing much in section 6; it is short of things, not long. With finding 4, `countOf` can go.

**NOT READY.** MUST: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10.
