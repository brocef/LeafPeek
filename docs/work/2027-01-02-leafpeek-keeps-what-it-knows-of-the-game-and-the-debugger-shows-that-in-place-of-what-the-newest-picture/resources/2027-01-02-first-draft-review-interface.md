# Can people build on it? Sections 2, 4, 6, 7, 9 of the first draft

Checked by reading the design, the facts, the kit's values.ts/messages.ts/events.ts, Party Quester, the Tracker's looks.ts and bag/, the Market Analyzer's sold.ts/slot-sales.ts/stocking.ts, and portion.rs. Nothing was run.

## MUST (the design has to change)

**M1. Section 6 cannot be written against.** `Item`, `GroupId`, `Tab`, `At`, `Place`, `PartRef`, `NpcShop`, `PlayerShop`, `Picture`, `Why`, `Exp`, `Description` are not defined, and no events are shown. `game` has no HP, MP or EXP percent (`character` is name, level, job, exp). `picture`, which the Debugger and the Market Analyzer live on, is one word.
Smallest mend: a complete type file in the spec, with a table "every field of today's `Values`: where it goes (`game`, `picture`, stays, dropped)".

**M2. `last` is taken for certain by default.** `stack.count?.value` compiles and reads like a fact. Mend, which types can enforce:
`type Fact<T> = { standing: "now" | "holds"; value: T; seen_at: number } | { standing: "last"; was: T; seen_at: number }`.
`.value` then does not exist until the author has looked at `standing`. The same for lists: `complete: false | {seen_at}` in place of `whole_at: number | null`.

**M3. A slot cannot say "covered", "in view but unknown", or "no such thing here".** `Stack { item?, name?, count? }` with "missing = not known" drops `covered` and `Unlisted`, which `game` is built from in section 2. Party Quester tells "can be nothing of the quest" (`[""]`) from "covered" (null) (`stacks.ts`, `#kinds`, `#without`); the Tracker makes "unnamed" from `covered === false` (`looks.ts`, `placeOf`). Also: is `parts` all 30 slots or only the known ones? What is `{}`? Group numbers have no way back to names, so "can this be a Coupon?" cannot be asked.
Mend: each place of `parts` is always present where the list's length is known, with a `seen: "empty" | "item" | "unlisted" | "covered" | "unread"` of the newest look beside the remembered facts; `one_of` carries the names or the kit has `items.group(id)`.

**M4. No "changed while I watched" apart from "was different when I looked again".** Section 4 step 8 says events come from differences "and for how long it was not seen", but section 6 offers none, and section 4 gives lists no waiting rule. A plugin that compares two `game`s loses states when it is busy (facts 6: only the newest state waits; events are not lost). The Tracker's `left`, `fell`, `forgetCovered` (bag/look.ts) and the Market Analyzer's sales and two-picture counts (`stocking.ts`) rest on exactly this. "A sale is told when it is seen" names no event.
Mend: a promised event per changed part, `{list, at, before, after, unseen_since | null, looks_that_agree}`; or say openly that these two plugins keep following looks through `picture`, and then promise `picture` (see M5). Without one of the two, "a plugin remembers no game state" is false for them.

**M5. `picture` ties plugins to the reader.** It is the snapshot itself: `OneOf` group numbers, `Unread(why)` codes, `CannotBeRead`, marks and places in pixels, slot pictures. "The interface is not the core's own form" cannot hold for it, and step 2 changes it after step 1 "fixed" it. Yet the Market Analyzer must use it (`slot-sales.ts` needs "null = in sight and unread" apart from "not in sight", and `rows.ts`/checks count read rows only), and the Debugger draws it.
Mend: say which parts of `picture` are promised (a field's seen-state and value) and which are only for showing and may change (codes, facts, marks, pixel places); keep today's codes that plugins test (`coin_hidden`, the description codes) as a named, tested list. Step 5 moves the hidden coin into the state, so say what replaces `coin_hidden` for `window_name`.

**M6. Open, closed and unknown cannot be told apart.** `player_shop?` and `npc_shop?` "not there = not known", so closed has no form. `inventory.open: false` claims "closed" also when it was never looked for (against section 2: `NotFound` is not "closed"), and no field says which tab is open. The Tracker's whole guard against counting sales as used items is "a shop is open" for 5 seconds (`looks.ts`, `STILL_OPEN`); the core says 2 (section 8f), and the Tracker does not even name `player_shop` under `reads`: it goes by `areas`. Wrong here means wrong counts.
Mend: `window: "open" | "closed" | "unknown"` on each, with `last_seen_at` so a plugin can wait longer than the core does.

**M7. Who gets what of `game` is not said.** Today a plugin gets only the panels under `reads`, and a plugin from a file may have other players' names cut out (`host/src/plugins/portion.rs`). "The first message has all of it" contradicts both, and `game` now keeps seller names and titles longer. Before strangers write plugins: say that `game` and `picture` are cut by `reads` and the names rule, and what a cut field looks like (not the same as "not known").

**M8. The end of `values` is only planned around LeafPeek's own plugins.** Section 6 and step 7 remove `values`, `covered`, `RememberedShop`, `ShopSlots` once LeafPeek's four have moved. Strangers' plugins will be on the site by then, and `docs/plugins.md` ("What stays as it is") promises the kit number grows only on removal and that a LeafPeek with a lower number refuses the plugin; nothing says what a LeafPeek with kit 2 does with a kit 1 plugin. Mend: `values` stays for kit 1 (made from the same state), or do not publish it to strangers under a number you intend to end.

## Three people

### 1. Plugin author, against section 6 only

(a) Count of each scroll:
```ts
const use = state.game.inventory.tabs.use;            // undefined: never seen, or no scrolls? 
const counts = new Map<string, number>();
for (const { part } of use?.parts ?? []) {
  const what = part.name?.value ?? part.item?.value;  // which of the two? Item is undefined
  if (what === undefined || what === "empty") continue;
  if (typeof what === "object" && "one_of" in what) continue; // how many slots did I just leave out?
  counts.set(String(what), (counts.get(String(what)) ?? 0) + (part.count?.value ?? 0)); // `last` summed in
}
```
Open: how to know it is a scroll; `name` or `item`; is `parts` complete; does `whole_at` non-null mean the total is right now (no: things can have arrived since). Mistakes: sum of `now` and `last`; `?? 0` for unknown counts; a total from half a tab shown as the total. Types can prevent: M2, and one identity field in place of two.

(b) HP falls fast: `state.game.character.hp` does not exist. The author falls back on `state.values.hp`, which section 9 removes, or on `value_changed`, which section 6 does not mention. Even with `hp?: Fact<number>`: `since` is ambiguous (since this value? since this standing? since first known?), and a fall is "now minus what I saw before", a memory the text seems to forbid. Say: rates from `value_changed` (it has `across_gap`).

(c) Sold in my own shop: which field says it is mine (`own_open` is gone or not shown)? The natural code keeps `Set<"page:row">` of sold rows, but a taken-out row moves the rest up, so one sale is counted again; or it counts `last` rows of an earlier shop. No sale event, no row identity. Types cannot prevent this; only a core event can (M4).

(d) Label beside the cheapest row:
```ts
const rows = state.game.player_shop?.rows.parts ?? [];
const best = minBy(rows, r => r.part.price?.value);     // may be a row on another page, sold, or `last`
if (best?.place) draw(label(best.place));               // is `place` where it is now, or where it was?
```
Open: when is `place` null; may a covered or `holds` row have a place; may a row be "cheapest" while others on the page are unknown; how a drawing follows a scroll (section 5 says "a label hangs on a part of a list", section 6 has no way to name a part in a drawing; today `Following` does it from pixel places). Mend: rename to `on_screen: Place | null`, non-null only when the newest picture shows that row there, and give drawings a `beside: PartRef`.

### 2. Reader's author: is one declaration enough? No.

(a) Window with list and tabs. Missing from `list!`: how many parts a page has and the most there can be; pages or rows (`stands: by_rows` is the only value shown); whether removing one moves the rest up (shop) or leaves a hole (inventory); how open/closed is decided and how long it is forgiven; what survives closing; which events it gives; whether sorting and dragging exist; which `Game` field, public type, kit builder, `reads` cut and privacy rule it has. "The Debugger's drawing is there" does not follow: words for its codes and where to draw are per reader (`plugins/debugger/unread.ts`, 493 lines).

(b) Buffs running down. Does not fit value, group or list: no scroll bar, no fixed slot (the others move when one ends), so it must be held by what it is, which section 3 forbids ("never by the same item"); the value changes by itself with time, and "holds" is wrong since a buff can be cancelled or renewed unseen. Mend (LATER): a fourth holder "set, held by what it is", and a fact stored as `ends_at` that is dropped at that time.

### 3. Rebuilding the core while plugins go on

Still tying the two: `picture` as a whole (M5); `Why` in `cannot_read`, `CannotBeRead`, `Unread`; today's `unread` reader/part/code/facts and `areas` by reader name, on which the Debugger and `coin_hidden` rest, and of which section 6 does not say whether they go; `GroupId` numbers (say: good only within one run, never to be stored); `Place` in pixels; `under_mouse.description`, which is the reader's struct; `from: "pointed" | "worked_out"` (it describes how the core came to know, which is the thing to be free to change). `At` and `whole_at` are fine if defined. Events are part of the interface and must be listed as such.

## 4. The four plugins against `game` and `picture`

| Facts 7 dependence | Enough? |
|---|---|
| PQ: named look-alike = under the mouse now | only if `under_mouse.part` is set for look-alikes; yes in principle |
| PQ: null / covered / could_be | **no** (M3) |
| PQ, Tracker: inventory and part of one look | yes, and `parts` replaces `inventory_part` if `At` counts from the tab's top |
| Tracker: unread slot keeps own memory | only by using `standing === "now"` everywhere; "unnamed" lost (M3) |
| Tracker: shop open | **no** (M6) |
| Tracker: rows 15 and 166 | replaced by `At`; "seen, but not its end" has no form (`whole_at` is all or nothing) |
| Tracker: refused EXP visible but old | only as `last`, which also means covered; acceptable, say so |
| Debugger: covered parts null | yes via `picture`, if it keeps places |
| Debugger: reasons and codes | only if `picture` carries reader, part, code, facts, place; section 2 lists `why` alone |
| Debugger: values a picture between replaces | **not said**: what `game` and `picture` hold in a `now` message, and what `state.look: false` means for `standing` |
| MA: null rows not read | only via `picture` |
| MA: covered, text_in_view, price_end_covered | `Covered(by)` does not carry "letters in sight" or "price end covered"; name them |
| MA: codes coin_hidden etc. | **not said**, and step 5 changes the coin |
| MA: two looks agree | **no** for `game` (lists are accepted at once, confirmations not told); own memory over `picture` |
| MA: pixel places, mouse | not in `game`; only if `picture` keeps today's `mouse` and places |
| MA: dragged item pictures | "as today": say where (`picture`) |
| MA in Rust: compiled with reader | ends with the move |

Other things lost: **Party Quester** keeps a `lost` state ("point at it again"); a missing fact gives no reason why a name went. It forgets on leaving the quest's map (the items are taken away); the core keeps, so PQ must ignore facts with `seen_at` before that, and a held name's `seen_at` is old by nature. **Market sales**: a visit may count only what that visit saw, so `game`'s older pages must be filtered by `seen_at`, and `Listed`'s rule (a row still at its place means nothing before it was taken out) must be at least as good in the core or stay in the plugin. **Tracker**: "fell while seen" (M4).

## 5. Versions: what would be regretted

- "Fields are only added" while `standing`, `item`, `from` are unions: a new member breaks a plugin that handles all of them. Say whether unions are open.
- "A fact was seen" against `worked_out`.
- `holds` defined as "nothing can have changed it without being seen": at 2 pictures a second that cannot be promised. Promise "LeafPeek has no sign that it changed".
- `first message has all of it`: 5 tabs or more of 30 slots with three facts of five fields each, plus shops, at each look (facts 6: the view waits 50 ms). Unmeasured.
- Smallest first version: `game.inventory` only, additive beside `values`; per slot `item`, `count`, `seen`-state, `standing`, `seen_at`; open tab and window state. Scalars stay in `values`, which already carry `value`, `read_at`, `visible`. Marked as not yet stable (a plugin has to ask for it) until the Market Analyzer has moved.

## 6. Section 9

- **Step 1** makes types for something no core sends. `game` must be optional or the kit's tests that hold types to sent messages (facts 7, Versions) fail; a plugin written then runs on builders alone, and the builder can make states the core never will. It also freezes list types before step 4 has tried them ("only added"). Mend: step 1 = types marked unstable plus the core sending an empty `game`.
- **Step 2** changes `picture`, promised in step 1: merge types of `picture` with step 2.
- **Step 4** "the part of the item table that waits goes in here": plugin work waits on the core, which is the owner's measure failing on day one; write it down as the request asks. PQ also reads `shop` and `descriptions`, not in `game` until step 5 (or never: descriptions).
- **Step 4** Debugger setting needs `picture` for all readers while `game` has inventory only: it draws from `game`, `values` and `picture` at once. Say so.
- **Step 7** is not mergeable by itself without M8.
- Section 5 says "step 7" meaning step 7 of section 4's order; section 9 has another step 7. Name them apart.
- Answer books "hold through 2 and 3", but row 2 ("goes. Searched each time") and rows 5 to 8 (own capture goes by names) change answers; which step are they in? No step names them.

## 7. Names

Clearly better:
- `last` → `was` (or `old`). "last" reads as "latest".
- `holds` → `kept`.
- `at` → `slot` (inventory) or `index`; `at` beside `seen_at` reads as a time.
- `place` → `on_screen`.
- `whole_at` → `all_seen_at`.
- `picture` → `seen_now`; "picture" already means item pictures (`dragged_item`) and `picture_time`.
- `parts` → `slots` / `rows` per list; "part" already means a part that did not read (`Unread.part`) and a tab's `inventory_part`.
- `Stack.item` / `Stack.name`: `name` reads as a string. Use `item` for the best known identity (filled also when the picture alone says it) and `looks_like` for the group.
- The message `now` (every picture) and standing `"now"` are different things with one word.
`game` and `where` are fine (`where` → `location` is not clearly better).

## 8. What can go

- `since` and `from`: no plugin in section 6 uses them; the Debugger's age needs `seen_at`. Adding later is free, removing is not.
- `in_hand`: no named user; `dragged_item` stays as it is.
- `character`, `where`, `mesos` as a second copy of `values` in the first version.
- `standing` "holds" against "now" is needed by the Debugger only if it shows the difference; plugins want certain or not. Keep three, but make the union of M2 group the two certain ones.

## LATER
Buffs holder and `ends_at`; message size measurement; `lost` reason on a dropped name; "seen but not its end" for lists; naming; open or closed unions.

NOT DONE
